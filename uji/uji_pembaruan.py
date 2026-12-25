"""Uji jendela sambutan, tombol pasang tambahan, dan pembaruan otomatis di Windows (dipakai GitHub Actions), dengan rilis
tiruan di komputer ini sendiri.

    python uji/uji_pembaruan.py SUSUR.EXE PEMASANG_BARU PEMASANG_ROMAJI
"""
import ctypes, hashlib, http.server, json, os, pathlib, subprocess, sys, threading, time, winreg
from ctypes import wintypes
from PIL import ImageGrab

susur, baru, romaji = sys.argv[1], *map(pathlib.Path, sys.argv[2:4])
versi = baru.name.split('-')[1]
isi = baru.read_bytes()
hash_ = '0' * 64        # mula-mula salah
user32 = ctypes.windll.user32
user32.FindWindowW.restype = wintypes.HWND
user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.c_void_p]
gagal, diunduh = [], []
isi_romaji = romaji.read_bytes()


class Rilis(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        if self.path == '/rilis':
            self.wfile.write(json.dumps({'assets': [{'name': baru.name, 'digest': 'sha256:' + hash_,
                                                     'browser_download_url': asal + baru.name},
                                                    {'name': romaji.name, 'size': len(isi_romaji),
                                                     'digest': 'sha256:' + hashlib.sha256(isi_romaji).hexdigest(),
                                                     'browser_download_url': asal + romaji.name}]}).encode())
        elif self.path == '/' + romaji.name:
            self.wfile.write(isi_romaji)
        else:
            diunduh.append(time.time())
            self.wfile.write(isi)

    def log_message(self, *_):
        pass


def cek(apa, ya, ket=''):
    print('LOLOS' if ya else 'GAGAL', apa, ket, flush=True)
    if not ya:
        gagal.append(apa)


def terpasang():
    kunci = r'Software\Microsoft\Windows\CurrentVersion\Uninstall\{6E0B1C55-7B0C-4E0D-9B58-5B1B6E1F5A01}_is1'
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, kunci) as k:
            return winreg.QueryValueEx(k, 'DisplayVersion')[0]
    except OSError:
        return None


def proses():
    keluaran = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq susur.exe', '/FO', 'CSV', '/NH'],
                              capture_output=True, text=True).stdout
    return [int(b.split('","')[1]) for b in keluaran.splitlines() if b.startswith('"susur.exe"')]


def tunggu(syarat, lama):
    akhir = time.time() + lama
    while time.time() < akhir:
        if syarat():
            return True
        time.sleep(0.5)
    return False


def foto(n):
    ImageGrab.grab(include_layered_windows=True).save(f'build/uji/{n}.png')


def tampak(judul):
    j = user32.FindWindowW(None, judul)
    return j if j and user32.IsWindowVisible(j) else None


def klik(x, y):
    user32.SetCursorPos(x, y)
    time.sleep(0.3)
    user32.mouse_event(2, 0, 0, 0, 0)
    user32.mouse_event(4, 0, 0, 0, 0)
    time.sleep(1)


def tombol_aksen(jendela):
    """Titik di tombol berwarna aksen yang terlebar di isi jendela pengaturan, atau None."""
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Explorer\Accent') as k:
        aksen = winreg.QueryValueEx(k, 'AccentPalette')[0][16:19]
    r = wintypes.RECT()
    user32.GetWindowRect(jendela, ctypes.byref(r))
    gambar = ImageGrab.grab((r.left + 220, r.top, r.right, r.bottom), include_layered_windows=True).convert('RGB')
    lebar, titik, kena = gambar.width * 3, gambar.tobytes(), []
    for y in range(gambar.height):      # saklar yang menyala juga berwarna aksen, tetapi lebih sempit
        x = titik[y * lebar:(y + 1) * lebar].find(aksen * 50)
        if x >= 0:
            kena.append((x // 3, y))
    return kena and (r.left + 220 + kena[0][0] + 25, r.top + (kena[0][1] + kena[-1][1]) // 2)


server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Rilis)
asal = f'http://127.0.0.1:{server.server_port}/'
threading.Thread(target=server.serve_forever, daemon=True).start()
lingkungan = {**os.environ, 'SUSUR_UJI_RILIS': asal + 'rilis'}
awal = terpasang()
config = pathlib.Path.home() / '.config/susur/config.toml'
tanda = config.with_name('pengenalan')

# baru dipasang: jendela sambutan muncul sekali saja
pustaka = pathlib.Path(susur).parent / 'lib'
with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Uninstall'
                    r'\{6E0B1C55-7B0C-4E0D-9B58-5B1B6E1F5A02}_is1') as k:
    subprocess.run(winreg.QueryValueEx(k, 'UninstallString')[0] + ' /VERYSILENT /SUPPRESSMSGBOXES /NORESTART')
cek('Susur romaji dihapus dulu', tunggu(lambda: not (pustaka / 'pykakasi').exists(), 30))
config.unlink(missing_ok=True)
tanda.unlink(missing_ok=True)
simpanan = pathlib.Path.home() / '.cache/susur'       # kalau ada isinya, dianggap pengguna lama
if simpanan.exists():
    simpanan.rename(simpanan.with_name('susur-lama'))
SAMBUTAN = 'Selamat datang di Susur', 'Welcome to Susur'
sambutan = lambda: next(filter(None, map(tampak, SAMBUTAN)), None)
p = subprocess.Popen([susur], env=lingkungan)
cek('sambutan muncul', tunggu(sambutan, 30))
time.sleep(2)
r = wintypes.RECT()
user32.GetWindowRect(sambutan(), ctypes.byref(r))
klik((r.left + r.right) // 2, r.top + 12)       # kepala jendelanya, supaya tuts masuk ke sana
for i in range(3):
    foto(f'sambutan-{i + 1}')
    user32.keybd_event(0x0D, 0, 0, 0)           # tombol Lanjut
    user32.keybd_event(0x0D, 0, 2, 0)
    time.sleep(1.5)
cek('sambutan tertutup setelah halaman terakhir', not sambutan() and p.poll() is None)
p.kill()
p.wait()

# buka otomatis: diatur seperti Task Manager, dan pilihannya tetap setelah pembaruan
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'kode'))
import mulai
mulai.POLA = str(pathlib.Path(susur).with_name('Susur.lnk'))
lnk = pathlib.Path(mulai.ENTRI)
cek('buka otomatis: bisa diatur', mulai.bisa())
cek('buka otomatis: nyala setelah dipasang', lnk.exists() and mulai.nyala())
mulai.atur(False)
cek('buka otomatis: dimatikan', lnk.exists() and not mulai.nyala())
lnk.unlink()
mulai.atur(True)
cek('buka otomatis: dinyalakan lagi', lnk.exists() and mulai.nyala())
tujuan = subprocess.run(['powershell', '-NoProfile', '-Command', f"$s = (New-Object -ComObject WScript.Shell).CreateShortcut('{lnk}'); $s.TargetPath + '|' + $s.Arguments"],
                        capture_output=True, text=True).stdout.strip()
cek('buka otomatis: menunjuk ke Susur', tujuan.lower() == str(pathlib.Path(susur)).lower() + '|', tujuan)
mulai.atur(False)

# tombol pasang di halaman Lirik
config.write_text('language = "en"\nauto_update = false\n', encoding='utf-8')
p = subprocess.Popen([susur, '--pengaturan'], env=lingkungan)
tunggu(lambda: tampak('Susur Settings'), 30)
time.sleep(3)
cek('sambutan tidak muncul lagi', not sambutan())
foto('tambahan-1')
tombol = tombol_aksen(tampak('Susur Settings'))
cek('tombol pasang Susur romaji', tombol, tombol)
if tombol:
    klik(*tombol)
    foto('tambahan-2')
    cek('Susur romaji terpasang dari pengaturan', tunggu(lambda: (pustaka / 'pypinyin').exists(), 60) and p.poll() is None)
    time.sleep(5)
    foto('tambahan-3')
p.kill()
p.wait()

config.write_text('language = "en"\n', encoding='utf-8')

p = subprocess.Popen([susur], env=lingkungan)
cek('rilis diunduh', tunggu(lambda: diunduh, 30))
time.sleep(5)
cek('hash salah tidak dipasang', terpasang() == awal and p.poll() is None, terpasang())
p.kill()
p.wait()

hash_ = hashlib.sha256(isi).hexdigest()
diunduh.clear()
p = subprocess.Popen([susur, '--pengaturan'], env=lingkungan)
tunggu(lambda: diunduh, 30)
time.sleep(4)
jendela = user32.FindWindowW(None, 'Susur Settings')
r = wintypes.RECT()
user32.GetWindowRect(jendela, ctypes.byref(r))
user32.SetCursorPos(r.left + 90, r.top + 66 + 39 * 8)
user32.mouse_event(2, 0, 0, 0, 0)
user32.mouse_event(4, 0, 0, 0, 0)
time.sleep(1.5)
ImageGrab.grab(include_layered_windows=True).save('build/uji/pembaruan.png')
cek('menunggu selama jendela pengaturan terbuka', jendela and terpasang() == awal and p.poll() is None)
user32.PostMessageW(jendela, 0x10, 0, 0)
ditutup = time.time()
cek('terpasang sendiri', tunggu(lambda: terpasang() == versi, 90), (awal, terpasang()))
cek('Susur lama tertutup', p.poll() is not None, p.poll())
cek('Susur terbuka lagi', tunggu(proses, 30), f'{time.time() - ditutup:.0f} detik')
time.sleep(8)
cek('tetap berjalan, satu saja', len(proses()) == 1, proses())
cek('tidak diunduh berulang', len(diunduh) == 1, len(diunduh))
cek('buka otomatis: tetap mati setelah pembaruan', not mulai.nyala())
cek('pengaturan tetap ada', 'language = "en"' in config.read_text(encoding='utf-8'))
for pid in proses():        # yang dibuka uji ini, supaya bisa dihapus setelahnya
    subprocess.run(['taskkill', '/F', '/PID', str(pid)], capture_output=True)
sys.exit(f'gagal: {gagal}' if gagal else 0)
