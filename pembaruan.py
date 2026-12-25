"""Pembaruan otomatis di Windows: unduh pemasang dari rilis terbaru di GitHub, periksa, lalu pasang.

Hanya untuk Susur yang dipasang dengan pemasangnya. Di Linux pembaruan datang dari apt.
"""
import ctypes, glob, hashlib, json, os, re, subprocess, sys, threading, time, urllib.request, winreg

import windows
from bahasa import tr

RILIS = 'https://api.github.com/repos/madlest/susur-lyrics/releases/latest'
UNDUHAN = 'https://github.com/madlest/susur-lyrics/releases/download/'
AWAL, JEDA, ULANG = 60, 12 * 3600, 3600     # detik: sebelum pemeriksaan pertama, di antaranya, dan setelah gagal
uji = re.fullmatch(r'(http://127\.0\.0\.1:\d+/)[\w.-]+', os.environ.get('SUSUR_UJI_RILIS', ''))
if uji:         # dipakai pemasang/uji_pembaruan.py; hanya bisa menunjuk ke komputer ini sendiri
    RILIS, UNDUHAN, AWAL = uji[0], uji[1], 3
FOLDER = os.path.expanduser('~/.cache/susur/pembaruan')
DICOBA = os.path.join(FOLDER, 'dicoba.json')
# id pemasang (AppId di pemasang/*.iss) dan nama filenya di rilis. Susur terakhir, karena setelah itu harus tertutup
PAKET = {'Susur romaji': ('{6E0B1C55-7B0C-4E0D-9B58-5B1B6E1F5A02}', r'susur-romaji-(\d[\d.-]*)-setup\.exe'),
         'Susur Sudachi': ('{0C6B4A5E-93D7-4B1F-8E52-7A9D3C1F6E48}', r'susur-sudachi-(\d[\d.-]*)-setup\.exe'),
         'Susur': ('{6E0B1C55-7B0C-4E0D-9B58-5B1B6E1F5A01}', r'susur-(\d[\d.]*)-setup\.exe')}
SENYAP = ['/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART']


def terpasang(paket, isi='DisplayVersion'):
    """Versi yang dicatat pemasang, atau None."""
    return windows.registri(rf'\Uninstall\{PAKET[paket][0]}_is1', isi)


def aktif():
    """Apakah program ini hasil pemasangan, bukan dijalankan dari kode sumber atau disalin ke folder lain?"""
    folder = getattr(sys, 'frozen', False) and terpasang('Susur') and terpasang('Susur', 'InstallLocation')
    return bool(folder) and os.path.normcase(os.path.realpath(folder)) == \
        os.path.normcase(os.path.dirname(os.path.realpath(sys.executable)))


def angka(versi):
    return [int(n) for n in re.findall(r'\d+', versi or '')]


def buka(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'susur'}), timeout=20)


def cari():
    """[(paket, versi, aset)] yang lebih baru daripada yang terpasang."""
    with buka(RILIS) as r:
        aset = json.loads(r.read(1 << 22))['assets']
    baru = []
    for paket, (_, pola) in PAKET.items():
        kini = terpasang(paket)
        for a in aset:
            m = re.fullmatch(pola, a['name'])
            if m and kini and angka(m[1]) > angka(kini):
                baru.append((paket, m[1], a))
    return baru


def unduh(aset):
    """Unduh satu pemasang. Yang isinya tidak cocok dengan catatan GitHub dibuang."""
    url, jenis, harapan = aset['browser_download_url'], *(aset.get('digest') or ':').split(':', 1)
    if not url.startswith(UNDUHAN) or jenis != 'sha256' or len(harapan) != 64:
        raise ValueError(f'{aset["name"]}: alamat atau hash tidak dikenal')
    file, hitung = os.path.join(FOLDER, aset['name']), hashlib.sha256()
    try:
        with buka(url) as r, open(file, 'wb') as h:
            while potongan := r.read(1 << 18):
                hitung.update(potongan)
                h.write(potongan)
        if hitung.hexdigest() != harapan:
            raise ValueError(f'{aset["name"]}: hash tidak cocok')
    except BaseException:
        if os.path.exists(file):
            os.remove(file)
        raise
    return file


class Pembaruan(threading.Thread):
    """otomatis(): pengaturan auto_update. boleh(): sedang tidak dipakai, jadi boleh tertutup sebentar.
    tutup(): hentikan Susur; pemasangnya membuka Susur lagi setelah selesai."""

    def __init__(self, otomatis, boleh, tutup):
        super().__init__(daemon=True)
        self.otomatis, self.boleh, self.tutup = otomatis, boleh, tutup
        self.tahap, self.nama, self.siap, self.berikut = '', '', [], time.monotonic() + AWAL
        self.diminta, self.paksa = threading.Event(), False

    def tekan(self):
        """Tombol di jendela pengaturan: pasang kalau sudah diunduh, selain itu periksa."""
        self.paksa = self.tahap == 'siap'
        self.diminta.set()

    def tulisan(self):
        """(keadaan sekarang, tulisan tombol, tombolnya bisa ditekan)"""
        teks = {'periksa': tr('Memeriksa pembaruan…'), 'unduh': tr('Mengunduh {}…').format(self.nama),
                'siap': tr('{} siap dipasang. Susur akan tertutup sebentar.').format(self.nama),
                'pasang': tr('Memasang {}…').format(self.nama),
                'terbaru': tr('Susur {} sudah yang terbaru').format(terpasang('Susur')),
                'gagal': tr('Pembaruan gagal. Susur akan mencobanya lagi nanti.')}.get(
                    self.tahap, tr('Terpasang: Susur {}').format(terpasang('Susur')))
        return (teks, tr('Pasang sekarang') if self.tahap == 'siap' else tr('Periksa sekarang'),
                self.tahap not in ('periksa', 'unduh', 'pasang'))

    def baru_dicoba(self):
        """Pemasangan versi yang sama baru saja dicoba tetapi tidak berhasil; jangan diulang terus."""
        try:
            with open(DICOBA, encoding='utf-8') as h:
                catatan = json.load(h)
            return catatan['versi'] == self.nama and 0 <= time.time() - catatan['saat'] < 24 * 3600
        except (OSError, ValueError, KeyError, TypeError):
            return False

    def run(self):
        while True:
            diminta = self.diminta.wait(1 if uji else 20)
            self.diminta.clear()
            try:
                if self.tahap == 'siap' and (
                        self.paksa or self.otomatis() and self.boleh() and not self.baru_dicoba()):
                    self.pasang()
                elif diminta or self.otomatis() and time.monotonic() > self.berikut:
                    self.periksa()
            except Exception as e:      # jaringan putus, GitHub berubah, atau pemasangnya diblokir
                print('pembaruan:', repr(e), file=sys.stderr)
                self.tahap, self.siap, self.berikut = 'gagal', [], time.monotonic() + ULANG
            self.paksa = False

    def periksa(self):
        self.tahap, self.berikut = 'periksa', time.monotonic() + JEDA
        os.makedirs(FOLDER, exist_ok=True)
        for f in glob.glob(os.path.join(FOLDER, '*.exe')):      # sisa pembaruan sebelumnya
            try:
                os.remove(f)
            except OSError:
                pass
        baru = cari()
        if baru:
            self.nama = ' + '.join(f'{paket} {versi}' for paket, versi, _ in reversed(baru))
            self.tahap = 'unduh'
            self.siap = [(paket, unduh(aset)) for paket, _, aset in baru]
        self.tahap = 'siap' if baru else 'terbaru'

    def pasang(self):
        self.tahap = 'pasang'
        with open(DICOBA, 'w', encoding='utf-8') as h:
            json.dump({'versi': self.nama, 'saat': time.time()}, h)
        # pemasang dan Susur yang dibukanya lagi tidak boleh mewarisi lingkungan dari PyInstaller
        env = {k: v for k, v in os.environ.items() if not k.startswith('_PYI')} | {'PYINSTALLER_RESET_ENVIRONMENT': '1'}
        for paket, file in self.siap:
            if paket != 'Susur':
                subprocess.run([file, *SENYAP], env=env, check=True, timeout=300)
                continue
            windows.satu_saja(False)        # pemasangnya menolak selama kunci ini dipegang
            try:
                ctypes.windll.kernel32.SetDllDirectoryW(None)
                subprocess.Popen([file, *SENYAP, f'/perbarui={os.getpid()}'], env=env)
            except OSError:
                windows.satu_saja(True)
                raise
            self.tutup()
            return
        self.tahap, self.siap = 'terbaru', []
