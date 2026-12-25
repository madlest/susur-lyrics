"""Uji Susur di Windows (dipakai GitHub Actions). Memakai mouse dan keyboard, jadi jangan dijalankan di komputer yang dipakai.

    python pemasang/uji.py NAMA PERINTAH...     misalnya: uji.py sumber python susur.py
Tangkapan layar masuk ke build/uji.
"""
import ctypes, hashlib, os, pathlib, subprocess, sys, time, winreg
from ctypes import wintypes
from PIL import ImageGrab

nama, perintah = sys.argv[1], sys.argv[2:]
hasil = pathlib.Path('build/uji')
hasil.mkdir(parents=True, exist_ok=True)
user32 = ctypes.windll.user32
user32.WindowFromPoint.argtypes, user32.WindowFromPoint.restype = [wintypes.POINT], wintypes.HWND
user32.FindWindowW.restype = wintypes.HWND
user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.c_void_p]
user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
gagal = []


def cek(apa, ya, ket=''):
    print('LOLOS' if ya else 'GAGAL', apa, ket, flush=True)
    if not ya:
        gagal.append(apa)


def foto(n):
    ImageGrab.grab(include_layered_windows=True).save(hasil / f'{nama}-{n}.png')


def kotak(hwnd):
    r = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    return r


def halaman(hwnd, nomor):
    """Klik satu baris di menu kiri jendela pengaturan."""
    r = kotak(hwnd)
    user32.SetCursorPos(r.left + 90, r.top + 68 + 42 * nomor)
    time.sleep(0.2)
    user32.mouse_event(2, 0, 0, 0, 0)
    user32.mouse_event(4, 0, 0, 0, 0)
    time.sleep(0.8)


def tema(terang):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Themes\Personalize') as k:
        winreg.SetValueEx(k, 'AppsUseLightTheme', 0, winreg.REG_DWORD, int(terang))


# lirik ditaruh di simpanan, supaya uji ini tidak bergantung pada jaringan
simpanan = pathlib.Path.home() / '.cache/susur'
simpanan.mkdir(parents=True, exist_ok=True)
kunci = hashlib.md5('Tes|Uji|180'.encode()).hexdigest()
(simpanan / f'{kunci}.lrc').write_text(
    '[00:00.50]夜空に星が光る\n[01:00.00]あなたに会いたい\n[02:00.00]さよならは言わない\n', encoding='utf-8')
config = pathlib.Path.home() / '.config/susur/config.toml'
config.parent.mkdir(parents=True, exist_ok=True)
config.write_text('x = 300\n', encoding='utf-8')
if nama == 'sumber':        # browser dikenali dari pendaftarannya di Windows, bukan dari namanya
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r'Software\Clients\StartMenuInternet\Aneh\shell\open\command') as k:
        winreg.SetValueEx(k, None, 0, winreg.REG_SZ, r'"C:\Program Files\Aneh\aneh.exe"')
    r = subprocess.run([sys.executable, '-c', 'import windows as w; print(w.browser("Aneh.ABC123"), w.browser("Uji.Pemutar"), '
                        'w.browser("Spotify.exe"), w.kenali("308046B0AF4A39CB;PrivateBrowsingAUMID")[0])'],
                       capture_output=True, text=True, timeout=30, env={**os.environ, 'PYTHONPATH': '.'})
    cek('mengenali browser', r.stdout.split() == ['True', 'False', 'False', 'firefox'], (r.stdout, r.stderr[-500:]))
log = open(hasil / f'{nama}.log', 'w', encoding='utf-8')
putar = subprocess.Popen([sys.executable, 'pemasang/uji_pemutar.py'], stdout=subprocess.PIPE, stderr=log, text=True)
susur = None
try:
    cek('pemutar tiruan', putar.stdout.readline().strip() == 'mulai')
    susur = subprocess.Popen(perintah, stdout=log, stderr=log)
    time.sleep(10)
    foto('1-notch')
    cek('berjalan', susur.poll() is None, susur.poll())
    notch = user32.FindWindowW(None, 'susur')
    cek('notch tampil', notch and user32.IsWindowVisible(notch))
    r = wintypes.RECT()
    user32.GetWindowRect(notch, ctypes.byref(r))
    print('letak', r.left, r.top, r.right, r.bottom)
    tengah = wintypes.POINT((r.left + r.right) // 2, (r.top + r.bottom) // 2)
    cek('klik tembus', user32.WindowFromPoint(tengah) != notch)
    user32.SetCursorPos(tengah.x, tengah.y)
    time.sleep(1)
    user32.keybd_event(0x11, 0, 0, 0)       # tahan Ctrl
    time.sleep(1)
    foto('2-ctrl')
    cek('Ctrl: notch menerima klik', user32.WindowFromPoint(tengah) == notch)
    user32.SetCursorPos(r.left + 54, r.top + 15)
    time.sleep(0.5)
    user32.mouse_event(2, 0, 0, 0, 0)       # klik tombol jeda
    user32.mouse_event(4, 0, 0, 0, 0)
    time.sleep(1.5)
    cek('tombol jeda sampai ke pemutar', putar.poll() is None)
    user32.mouse_event(2, 0, 0, 0, 0)       # putar lagi
    user32.mouse_event(4, 0, 0, 0, 0)
    time.sleep(0.5)
    user32.SetCursorPos(tengah.x, tengah.y)
    time.sleep(0.3)
    user32.mouse_event(2, 0, 0, 0, 0)       # geser ke kanan
    for i in range(12):
        user32.SetCursorPos(tengah.x + 10 * i, tengah.y)
        time.sleep(0.05)
    user32.mouse_event(4, 0, 0, 0, 0)
    time.sleep(0.3)
    user32.keybd_event(0x11, 0, 2, 0)
    time.sleep(1)
    r2 = wintypes.RECT()
    user32.GetWindowRect(notch, ctypes.byref(r2))
    cek('digeser dengan mouse', r2.left - r.left > 80, r2.left - r.left)
    user32.SetCursorPos(5, 700)
    kedua = subprocess.run([*perintah, '--pengaturan'], timeout=20)
    time.sleep(3)
    foto('3-pengaturan')
    cek('perintah kedua keluar sendiri', kedua.returncode == 0)
    atur = user32.FindWindowW(None, 'Susur Settings')
    cek('jendela pengaturan', atur)
    r, layar, n = kotak(atur), wintypes.RECT(), kotak(notch)
    user32.SystemParametersInfoW(0x30, 0, ctypes.byref(layar), 0)       # layar tanpa taskbar
    cek('jendela pengaturan muat di layar', r.top >= layar.top and r.bottom <= layar.bottom + 8
        and r.left >= layar.left - 8 and r.right <= layar.right + 8, (r.left, r.top, r.right, r.bottom, layar.bottom))
    cek('tidak tertutup notch', r.top >= n.bottom, (r.top, n.bottom))
    for i in (1, 2, 5):
        halaman(atur, i)
        foto(f'3-halaman-{i}')
    config.write_text(config.read_text(encoding='utf-8') + 'language = "id"\n', encoding='utf-8')
    time.sleep(2.5)
    foto('4-indonesia')
    atur = user32.FindWindowW(None, 'Pengaturan Susur')
    cek('ganti bahasa', atur)
    user32.PostMessageW(atur, 0x10, 0, 0)       # tutup, lalu buka lagi dengan tema gelap
    time.sleep(1)
    cek('jendela pengaturan ditutup', not user32.FindWindowW(None, 'Pengaturan Susur'))
    tema(False)
    subprocess.run([*perintah, '--pengaturan'], timeout=20)
    time.sleep(2)
    atur = user32.FindWindowW(None, 'Pengaturan Susur')
    halaman(atur, 3)
    foto('5-gelap')
    r = kotak(atur)
    warna = ImageGrab.grab(include_layered_windows=True).getpixel((r.right - 40, r.bottom - 40))
    cek('tema gelap', max(warna) < 90, warna)
    tema(True)
    cek('masih berjalan', susur.poll() is None, susur.poll())
    if nama == 'terpasang':     # susur-romaji ikut dipasang
        r = subprocess.run([*perintah, '--romaji'], input='["\\u591c\\u7a7a\\u306b\\u661f\\u304c\\u5149\\u308b", "\\uc0ac\\ub791\\ud574", "\\u6211\\u7231\\u4f60\\u4eec\\u5927\\u5bb6\\u7684\\u5fc3\\u591c\\u7a7a"]',
                           capture_output=True, text=True, timeout=30)
        # kalimat ketiga tanpa kana, tetapi satu lagu dengan kalimat Jepang; jadi pinyin diuji terpisah
        cek('romaji dan Korea', r.stdout.startswith('["yozora ni hoshi ga hikaru", "saranghae"'), (r.stdout, r.stderr[-500:]))
        r = subprocess.run([*perintah, '--romaji'], input='["\\u6211\\u7231\\u4f60"]', capture_output=True, text=True, timeout=30)
        cek('pinyin', r.stdout == '["w\\u01d2 \\u00e0i n\\u01d0"]', (r.stdout, r.stderr[-500:]))
finally:
    putar.kill()
    print('tombol yang diterima pemutar:', putar.stdout.read().split('\n'))
    if susur:
        time.sleep(2)
        cek('notch hilang setelah pemutar ditutup', not user32.IsWindowVisible(user32.FindWindowW(None, 'susur')))
        # klik ikon tray, lewat pesan yang dikirim Windows ke GTK; ikonnya sendiri ada di laci taskbar
        ikon = user32.FindWindowW('gtkstatusicon-observer', None)
        cek('ikon tray', ikon)

        def klik_tray(tombol):
            user32.SetCursorPos(900, 715)
            for pesan in (tombol, tombol + 1):
                user32.PostMessageW(ikon, 0x401, 0, pesan)
            time.sleep(1.5)

        def klik(x, y):
            user32.SetCursorPos(x, y)
            time.sleep(0.3)
            user32.mouse_event(2, 0, 0, 0, 0)
            user32.mouse_event(4, 0, 0, 0, 0)
            time.sleep(1.5)

        def menu():
            m = user32.FindWindowW('#32768', None)
            return m if m and user32.IsWindowVisible(m) else None

        atur = user32.FindWindowW(None, 'Pengaturan Susur')
        user32.PostMessageW(atur, 0x10, 0, 0)
        time.sleep(1)
        klik_tray(0x204)
        foto('6-tray')
        cek('menu tray terbuka', menu())
        if menu():
            r = kotak(menu())
            cek('menu tray di atas taskbar', r.bottom <= 720 and r.bottom - r.top > 60, (r.left, r.top, r.right, r.bottom))
            klik(300, 400)
            cek('menu tray tertutup saat diklik di luarnya', not menu())
            klik_tray(0x204)
            klik(r.left + 60, r.top + 36)       # baris kedua: sembunyikan notch
            cek('menu tray menyembunyikan notch', 'collapsed = true' in config.read_text(encoding='utf-8'))
            klik_tray(0x204)
            foto('7-tray-tercentang')
            klik(r.left + 60, r.top + 36)
            cek('menu tray memunculkan notch', 'collapsed = false' in config.read_text(encoding='utf-8'))
        klik_tray(0x201)
        cek('klik kiri tray membuka pengaturan', user32.FindWindowW(None, 'Pengaturan Susur'))
        if susur.poll() is None and nama == 'terpasang':      # tombol keluar: prosesnya harus benar-benar hilang
            subprocess.run([*perintah, '--pengaturan'], timeout=20)
            time.sleep(2)
            r = kotak(user32.FindWindowW(None, 'Pengaturan Susur'))
            user32.SetCursorPos(r.left + 100, r.bottom - 40)
            time.sleep(0.3)
            user32.mouse_event(2, 0, 0, 0, 0)
            user32.mouse_event(4, 0, 0, 0, 0)
            time.sleep(1.5)
            foto('8-keluar')
            for tombol in (0x09, 0x0D):     # Tab ke tombol Keluar, lalu Enter
                user32.keybd_event(tombol, 0, 0, 0)
                user32.keybd_event(tombol, 0, 2, 0)
                time.sleep(0.3)
            try:
                kode = susur.wait(5)
            except subprocess.TimeoutExpired:
                kode = 'masih berjalan'
            daftar = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq susur.exe'], capture_output=True, text=True).stdout
            cek('keluar sepenuhnya', kode == 0 and 'susur.exe' not in daftar, (kode, daftar))
        susur.kill()
    log.close()
    print((hasil / f'{nama}.log').read_text(encoding='utf-8', errors='replace')[-3000:])
sys.exit(f'gagal: {gagal}' if gagal else 0)
