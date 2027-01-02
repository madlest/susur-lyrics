"""Uji Susur di Windows (dipakai GitHub Actions). Memakai mouse dan keyboard, jadi jangan dijalankan di komputer yang dipakai.

    python uji/uji.py NAMA PERINTAH...     misalnya: uji.py sumber python susur.py
Tangkapan layar masuk ke build/uji.
"""
import ctypes, hashlib, http.server, json, os, pathlib, subprocess, sys, threading, time, urllib.parse, winreg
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
    user32.SetCursorPos(r.left + 90, r.top + 66 + 39 * nomor)
    time.sleep(0.2)
    user32.mouse_event(2, 0, 0, 0, 0)
    user32.mouse_event(4, 0, 0, 0, 0)
    time.sleep(0.8)


def tuts(*kode):
    """Tekan beberapa tuts bersamaan, misalnya Shift+Tab."""
    for k in kode:
        user32.keybd_event(k, 0, 0, 0)
    for k in reversed(kode):
        user32.keybd_event(k, 0, 2, 0)
    time.sleep(0.4)


def tombol_aksen(hwnd):
    """Titik tengah tombol berwarna aksen di isi jendela pengaturan, atau None."""
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Explorer\Accent') as k:
        aksen = winreg.QueryValueEx(k, 'AccentPalette')[0][16:19]
    r = kotak(hwnd)
    gambar = ImageGrab.grab((r.left + 220, r.top, r.right, r.bottom), include_layered_windows=True).convert('RGB')
    lebar, isi, kena = gambar.width * 3, gambar.tobytes(), []
    for y in range(gambar.height):      # saklar yang menyala juga berwarna aksen, tetapi lebih sempit
        x = isi[y * lebar:(y + 1) * lebar].find(aksen * 50)
        if x >= 0:
            kena.append((x // 3, y))
    return kena and (r.left + 220 + kena[0][0] + 25, r.top + (kena[0][1] + kena[-1][1]) // 2)


class Lrclib(http.server.BaseHTTPRequestHandler):
    """Server lirik tiruan. Yang tepat sengaja tidak ditaruh paling atas."""
    diminta = []

    def do_GET(self):
        self.diminta.append(self.path)
        jawab = [{'trackName': 'Uji', 'artistName': artis, 'duration': durasi, 'syncedLyrics': ''.join(
            f'[00:{i * 5:02}.00]{teks} {i + 1}\n' for i in range(12))}
            for artis, durasi, teks in (('Orang Lain', 240, 'Lirik lagu lain'), ('Tes', 180, 'Lirik pilihan'))]
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(jawab).encode())

    def log_message(self, *_):
        pass


def tema(terang):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Themes\Personalize') as k:
        winreg.SetValueEx(k, 'AppsUseLightTheme', 0, winreg.REG_DWORD, int(terang))


# lirik ditaruh di simpanan, supaya uji ini tidak bergantung pada jaringan
simpanan = pathlib.Path.home() / '.cache/susur'
simpanan.mkdir(parents=True, exist_ok=True)
SERVER = 'http://127.0.0.1:47831'
kunci = hashlib.md5('Tes|Uji|180'.encode()).hexdigest()
(simpanan / f'{kunci}.{hashlib.md5(SERVER.encode()).hexdigest()[:12]}.json').write_text(json.dumps(
    [[0.5, 60, 120], ['夜空に星が光る', 'あなたに会いたい', 'さよならは言わない'], ['', '', '']]), encoding='utf-8')
threading.Thread(target=http.server.HTTPServer(('127.0.0.1', 47831), Lrclib).serve_forever, daemon=True).start()
config = pathlib.Path.home() / '.config/susur/config.toml'
config.parent.mkdir(parents=True, exist_ok=True)
config.write_text(f'x = 300\nsources = ["-lrclib", "{SERVER}"]\n', encoding='utf-8')
pilihan = config.with_name('lagu.json')
pilihan.unlink(missing_ok=True)


def lagu_ini():
    """(baris pertama lirik pilihan, geseran, disembunyikan) dari lagu.json, atau None kalau otomatis."""
    isi = json.loads(pilihan.read_text(encoding='utf-8')) if pilihan.exists() else []
    return (isi[0]['lirik'] and isi[0]['lirik'][1][0], isi[0]['geser'], isi[0]['sembunyi']) if isi else None


if nama == 'sumber':        # browser dikenali dari pendaftarannya di Windows, bukan dari namanya
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r'Software\Clients\StartMenuInternet\Aneh\shell\open\command') as k:
        winreg.SetValueEx(k, None, 0, winreg.REG_SZ, r'"C:\Program Files\Aneh\aneh.exe"')
    r = subprocess.run([sys.executable, '-c', 'import windows as w; print(w.browser("Aneh.ABC123"), w.browser("Uji.Pemutar"), '
                        'w.browser("Spotify.exe"), w.kenali("308046B0AF4A39CB;PrivateBrowsingAUMID")[0])'],
                       capture_output=True, text=True, timeout=30, env={**os.environ, 'PYTHONPATH': 'kode'})
    cek('mengenali browser', r.stdout.split() == ['True', 'False', 'False', 'firefox'], (r.stdout, r.stderr[-500:]))
    # di GitHub Actions tidak ada speaker; yang teruji lalu hanya sampai Windows menjawab bahwa speakernya tidak ada
    r = subprocess.run([sys.executable, '-c', '''
import suara
try:
    for n, data in zip(range(5), suara.rekam_windows()):
        print('suara', len(data or ()))
except OSError as e:
    print('tanpa speaker' if e.winerror == -2147023728 else repr(e))
'''], capture_output=True, text=True, timeout=30, env={**os.environ, 'PYTHONPATH': 'kode'})
    cek('visualizer: WASAPI', r.stdout.startswith(('suara', 'tanpa speaker')), (r.stdout, r.stderr[-500:]))
log = open(hasil / f'{nama}.log', 'w', encoding='utf-8')
putar = subprocess.Popen([sys.executable, 'uji/uji_pemutar.py'], stdout=subprocess.PIPE, stderr=log, text=True)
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
    # layar penuh: latar notch gelap, jendela di bawahnya putih
    semula, tepi = config.read_text(encoding='utf-8'), (r.left + 6, tengah.y)
    film = subprocess.Popen([sys.executable, '-c', 'import tkinter; t = tkinter.Tk(); t.configure(bg="white"); '
                             't.attributes("-fullscreen", True); t.after(60000, t.destroy); t.mainloop()'])
    time.sleep(4)
    warna = ImageGrab.grab(include_layered_windows=True).getpixel(tepi)
    cek('layar penuh: notch tetap tampil secara bawaan', max(warna) < 90, warna)
    config.write_text(semula + 'hide_fullscreen = true\n', encoding='utf-8')
    time.sleep(2)
    foto('1-layar-penuh')
    warna = ImageGrab.grab(include_layered_windows=True).getpixel(tepi)
    cek('layar penuh: notch menghilang', min(warna) > 200, warna)
    film.kill()
    time.sleep(1.5)
    warna = ImageGrab.grab(include_layered_windows=True).getpixel(tepi)
    foto('1-layar-penuh-selesai')
    cek('layar penuh selesai: notch kembali', max(warna) < 90, warna)
    # taskbar: dihindari secara bawaan, ditutupi kalau diminta, juga setelah taskbarnya naik lagi
    taskbar = user32.FindWindowW('Shell_TrayWnd', None)
    user32.GetWindow.argtypes, user32.GetWindow.restype = [wintypes.HWND, wintypes.UINT], wintypes.HWND
    user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, *[ctypes.c_int] * 4, wintypes.UINT]

    def di_atas(atas, bawah):
        while bawah := user32.GetWindow(bawah, 3):
            if bawah == atas:
                return True
        return False

    dasar, t = user32.GetSystemMetrics(1), kotak(taskbar)
    for tutupi in (False, True):
        config.write_text(semula + f'edge = "bottom"\nover_panel = {str(tutupi).lower()}\n', encoding='utf-8')
        time.sleep(2)
        foto(f'1-taskbar-{tutupi}')
        cek(f'taskbar {"ditutupi" if tutupi else "dihindari"}', abs(kotak(notch).bottom - (dasar if tutupi else t.top)) <= 1,
            (kotak(notch).bottom, t.top, dasar))
    user32.SetWindowPos(taskbar, -1, 0, 0, 0, 0, 0x13)
    naik = di_atas(taskbar, notch)
    time.sleep(1)
    cek('notch kembali ke atas taskbar', di_atas(notch, taskbar), f'taskbar sempat di atas: {naik}')
    config.write_text(semula, encoding='utf-8')
    time.sleep(1)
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
    for i in (2, 3, 4, 7):
        halaman(atur, i)
        foto(f'3-halaman-{i}')
    # halaman "Lagu ini"; setelah satu klik, tombol lain dicapai dengan Tab supaya tidak bergantung pada letaknya
    TAB, SPASI, SHIFT = 0x09, 0x20, 0x10
    halaman(atur, 1)
    foto('3-lagu-1')
    cek('tidak ada yang ditanya sebelum tombol cari ditekan', not Lrclib.diminta, Lrclib.diminta)
    cari = tombol_aksen(atur)
    cek('tombol cari lirik', cari, cari)
    if cari:
        user32.SetCursorPos(*cari)
        time.sleep(0.3)
        user32.mouse_event(2, 0, 0, 0, 0)
        user32.mouse_event(4, 0, 0, 0, 0)
        time.sleep(3)
        foto('3-lagu-2-calon')
        cek('mencari saat tombol ditekan', Lrclib.diminta and all(
            urllib.parse.urlsplit(p).path == '/api/search' for p in Lrclib.diminta), Lrclib.diminta)
        tuts(TAB)
        tuts(SPASI)
        time.sleep(1.5)
        foto('3-lagu-3-dipilih')
        cek('lirik pilihan disimpan, yang paling mirip di atas', lagu_ini() == ('Lirik pilihan 1', 0, False), lagu_ini())
        for _ in range(3):      # tombol cari, saklar, lalu +0,5
            tuts(SHIFT, TAB)
        tuts(SPASI)
        tuts(SPASI)
        tuts(SHIFT, TAB)
        tuts(SPASI)
        cek('geser waktu untuk lagu ini', lagu_ini() == ('Lirik pilihan 1', 0.5, False), lagu_ini())
        tuts(TAB)
        tuts(TAB)
        tuts(SPASI)
        time.sleep(1.5)
        foto('3-lagu-4-sembunyi')
        cek('lirik lagu ini disembunyikan', lagu_ini() == ('Lirik pilihan 1', 0.5, True)
            and not user32.IsWindowVisible(notch), lagu_ini())
        tuts(SPASI)
        time.sleep(1.5)
        cek('lirik lagu ini tampil lagi', lagu_ini() == ('Lirik pilihan 1', 0.5, False)
            and user32.IsWindowVisible(notch), lagu_ini())
        for _ in range(3):
            tuts(SHIFT, TAB)
        tuts(SPASI)
        time.sleep(1.5)
        foto('3-lagu-5-otomatis')
        cek('kembali ke otomatis', lagu_ini() is None, lagu_ini())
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
    halaman(atur, 5)
    foto('5-gelap')
    r = kotak(atur)
    warna = ImageGrab.grab(include_layered_windows=True).getpixel((r.right - 40, r.bottom - 40))
    cek('tema gelap', max(warna) < 90, warna)
    for pilihan, cocok in (('light', lambda w: min(w) > 200), ('dark', lambda w: max(w) < 90)):     # dipilih sendiri, tanpa membuka ulang
        config.write_text(''.join(b for b in config.read_text(encoding='utf-8').splitlines(True)
                                  if not b.startswith('theme')) + f'theme = "{pilihan}"\n', encoding='utf-8')
        time.sleep(2.5)
        foto(f'5-tema-{pilihan}')
        warna = ImageGrab.grab(include_layered_windows=True).getpixel((r.right - 40, r.bottom - 40))
        cek(f'tema dipilih: {pilihan}', cocok(warna), warna)
    tema(True)
    cek('masih berjalan', susur.poll() is None, susur.poll())
    if nama == 'terpasang':     # susur-romaji dan susur-sudachi ikut dipasang
        sudachi = pathlib.Path(perintah[0]).parent / 'lib/sudachipy'
        lain = sudachi.with_name('sudachipy-lain')
        for apa, baris, harapan in (('Sudachi', '\u660e\u65e5\u5341\u6642\u306b', 'ashita juuji ni'),
                                    ('Sudachi: bilangan', '\u3082\u3046\u4e00\u56de', 'mou ikkai'),
                                    ('Sudachi: spasi', '\u8d70\u308a\u7d9a\u3051\u305f\u3044\u3060\u3051\u306a\u3093\u3060', 'hashiritsuzuketai dake nanda'),
                                    ('pykakasi', '\u591c\u7a7a\u306b\u661f\u304c\u5149\u308b', 'yozora ni hoshi ga hikaru'),
                                    ('pykakasi: bilangan', '\u4e8c\u5341\u56de\u306e', 'nijukkai no')):
            if apa == 'pykakasi':       # dipakai kalau Sudachi tidak ada
                sudachi.rename(lain)
            r = subprocess.run([*perintah, '--romaji'], input=json.dumps([baris]), capture_output=True, text=True, timeout=30)
            cek(f'romaji {apa}', r.stdout == json.dumps([harapan]), (r.stdout, r.stderr[-500:]))
        lain.rename(sudachi)
        r = subprocess.run([*perintah, '--romaji'], input=json.dumps({'baris': ['\u660e\u65e5\u5341\u6642\u306b'], 'baca': [], 'sudachi': False}),
                           capture_output=True, text=True, timeout=30)
        cek('romaji: Sudachi dimatikan', r.stdout == '["ashita totoki ni"]', (r.stdout, r.stderr[-500:]))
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
            klik(r.left + 60, r.top + 36)       # baris kedua: halaman "Lagu ini"
            foto('7-lirik-salah')
            atur = user32.FindWindowW(None, 'Pengaturan Susur')
            cek('menu tray membuka halaman "Lagu ini"', atur)
            user32.PostMessageW(atur, 0x10, 0, 0)
            time.sleep(1)
            klik_tray(0x204)
            klik(r.left + 60, r.top + 80)       # baris keempat: sembunyikan notch
            cek('menu tray menyembunyikan notch', 'collapsed = true' in config.read_text(encoding='utf-8'))
            klik_tray(0x204)
            foto('7-tray-tercentang')
            klik(r.left + 60, r.top + 80)
            cek('menu tray memunculkan notch', 'collapsed = false' in config.read_text(encoding='utf-8'))
            klik_tray(0x204)
            klik(r.left + 60, r.top + 102)      # baris kelima: sembunyikan saat layar penuh
            cek('menu tray: sembunyikan saat layar penuh', 'hide_fullscreen = true' in config.read_text(encoding='utf-8'))
            klik_tray(0x204)
            klik(r.left + 60, r.top + 124)      # baris keenam: atur posisi, tanpa lagu dan tanpa Ctrl
            notch = user32.FindWindowW(None, 'susur')
            foto('7-atur-posisi')
            cek('mode atur menampilkan notch tanpa lagu', user32.IsWindowVisible(notch))
            n = kotak(notch)
            x, y = (n.left + n.right) // 2, n.top + (n.bottom - n.top) * 2 // 3
            cek('mode atur: notch menerima klik tanpa Ctrl', user32.WindowFromPoint(wintypes.POINT(x, y)) == notch)
            user32.SetCursorPos(x, y)
            time.sleep(0.3)
            user32.mouse_event(2, 0, 0, 0, 0)
            for i in range(12):
                user32.SetCursorPos(x + 10 * i, y)
                time.sleep(0.05)
            user32.mouse_event(4, 0, 0, 0, 0)
            time.sleep(1)
            cek('mode atur: digeser tanpa Ctrl', kotak(notch).left - n.left > 80, kotak(notch).left - n.left)
            n = kotak(notch)
            klik(n.right - 26, n.top + 15)      # ikon centang
            cek('ikon centang mengakhiri mode atur', not user32.IsWindowVisible(notch))
            # kunci pemutar: judul dari pemutar kedua baru ditanyakan ke server lirik setelah kuncinya dilepas
            catat = open(hasil / f'{nama}-pemutar.txt', 'w+', encoding='utf-8')
            dua = [subprocess.Popen([sys.executable, 'uji/uji_pemutar.py'], stdout=catat, stderr=log)]
            time.sleep(5)
            klik_tray(0x204)
            klik(r.left + 60, r.top + 58)       # baris ketiga: lirik lengkap
            penuh = user32.FindWindowW(None, 'Lirik lengkap')
            foto('7-lirik-lengkap')
            cek('jendela lirik lengkap', penuh)
            cek('lirik lengkap tidak tertutup notch', penuh and kotak(penuh).top >= kotak(notch).bottom)
            if penuh:
                w = kotak(penuh)
                klik(w.left + 100, w.top + 200)     # salah satu barisnya
                foto('7-lirik-lengkap-lompat')
                cek('klik baris: pemutar berpindah', 'posisi' in (hasil / f'{nama}-pemutar.txt').read_text(encoding='utf-8'))
                user32.PostMessageW(penuh, 0x10, 0, 0)
                time.sleep(1)
            klik_tray(0x204)
            klik(r.left + 60, r.top + 146)      # baris ketujuh: kunci ke pemutar yang sekarang
            dua.append(subprocess.Popen([sys.executable, 'uji/uji_pemutar.py', 'Kedua.Musik', 'Lagukedua'],
                                        stdout=subprocess.DEVNULL, stderr=log))
            time.sleep(6)
            cek('kunci pemutar: tidak berpindah', not any('Lagukedua' in p for p in Lrclib.diminta), Lrclib.diminta)
            klik_tray(0x204)
            foto('7-terkunci')
            klik(r.left + 60, r.top + 146)
            time.sleep(5)
            cek('kunci pemutar dilepas: berpindah', any('Lagukedua' in p for p in Lrclib.diminta), Lrclib.diminta)
            klik_tray(0x204)
            foto('7-jangan-ikuti')
            klik(r.left + 60, r.top + 168)      # baris kedelapan: jangan ikuti pemutar yang sekarang
            cek('jangan ikuti: tersimpan', '"-kedua-musik"' in config.read_text(encoding='utf-8'), config.read_text(encoding='utf-8'))
            dua.pop().kill()
            time.sleep(2)
            dua.append(subprocess.Popen([sys.executable, 'uji/uji_pemutar.py', 'Kedua.Musik', 'Laguketiga'],
                                        stdout=subprocess.DEVNULL, stderr=log))
            time.sleep(6)
            cek('jangan ikuti: judulnya tidak dicari', not any('Laguketiga' in p for p in Lrclib.diminta), Lrclib.diminta)
            for p in dua:
                p.kill()
            time.sleep(2)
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
