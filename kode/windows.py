"""Bagian khusus Windows: membaca pemutar, klik tembus, dan mencegah Susur berjalan dua kali.

Pemutar dibaca lewat System Media Transport Controls (SMTC), yang juga dipakai panel media Windows.
Isinya disajikan seperti MPRIS, supaya utama.py memperlakukan kedua sistem dengan cara yang sama.
"""
import asyncio, ctypes, functools, re, sys, threading, time, winreg
from ctypes import wintypes

from gi.repository import GLib
from winrt.windows.media import MediaPlaybackType
from winrt.windows.media.control import (
    GlobalSystemMediaTransportControlsSessionManager as Manager,
    GlobalSystemMediaTransportControlsSessionPlaybackStatus as Status)

AWALAN = 'org.mpris.MediaPlayer2.'
# potongan id aplikasi: (id, nama). Id browser harus dikenali NAMA di pemutar.py
APLIKASI = {'limusic': ('limusic', 'Limusic'), 'spotify': ('spotify', 'Spotify'),
            'msedge': ('msedge', 'Microsoft Edge'), 'firefox': ('firefox', 'Firefox'),
            'brave': ('brave', 'Brave'), 'vivaldi': ('vivaldi', 'Vivaldi'), 'opera': ('opera', 'Opera'),
            'chrome': ('chrome', 'Google Chrome'), 'zunemusic': ('mediaplayer', 'Media Player'),
            'zunevideo': ('mediaplayer', 'Media Player'), 'applemusic': ('applemusic', 'Apple Music'),
            'itunes': ('itunes', 'iTunes'), 'vlc': ('vlc', 'VLC'), 'foobar2000': ('foobar2000', 'foobar2000')}
pemutar = {}        # {nama seperti di MPRIS: keadaan terakhir}, selalu diganti utuh
loop = None


# ---------- pemutar ----------
def kenali(aumid):
    """(id, nama) dari AppUserModelID, misalnya Spotify.exe atau SpotifyAB.SpotifyMusic_zpd...!Spotify"""
    kecil = aumid.lower()
    # Firefox dan turunannya memakai hash folder pemasangannya, ditambah akhiran untuk jendela privat
    if re.match('[0-9a-f]{16}(?:;|$)', kecil):
        return APLIKASI['firefox']
    for potongan, hasil in APLIKASI.items():
        if potongan in kecil:
            return hasil
    paket, _, app = re.split(r'[\\/]', aumid)[-1].partition('!')
    nama = paket.split('_')[0].split('.')[-1] if app.lower() in ('app', 'main') else app or paket
    nama = re.sub(r'(?i)\.exe$', '', nama) or 'pemutar'
    return re.sub(r'[^\w-]+', '-', nama.lower()), nama


@functools.lru_cache(maxsize=None)
def browser(aumid):
    """Apakah aplikasi ini mendaftar sebagai browser di Windows? Dicocokkan dengan nama program dan sebutannya."""
    kata = re.findall(r'[^\W_]+', re.sub(r'(?i)\.exe$', '', aumid).lower())
    if 'browser' in aumid.lower():
        return True
    terdaftar = set()
    for akar in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(akar, r'SOFTWARE\Clients\StartMenuInternet') as k:
                for i in range(winreg.QueryInfoKey(k)[0]):
                    nama = winreg.EnumKey(k, i)
                    terdaftar.add(re.sub(r'(?i)\.exe$|-[0-9a-f]{16}$', '', nama).lower())
                    try:
                        terdaftar.add(winreg.QueryValue(k, nama).lower())
                        perintah = winreg.QueryValue(k, nama + r'\shell\open\command').lower()
                        terdaftar.update(re.findall(r'([^\\/"]+)\.exe', perintah)[:1])
                    except OSError:
                        pass
        except OSError:
            pass
    terdaftar = {re.sub(r'[\W_]+', '', n) for n in terdaftar} - {''}
    return bool(terdaftar & {*kata, ''.join(kata), ''.join(kata[:2])})


async def baca(sesi, judul):
    """judul: apakah yang diputarnya boleh dibaca."""
    info, waktu = sesi.get_playback_info(), sesi.get_timeline_properties()
    md = await sesi.try_get_media_properties_async() if judul else None
    status = {Status.PLAYING: 'Playing', Status.PAUSED: 'Paused'}.get(info.playback_status, 'Stopped')
    pos, akhir = waktu.position.total_seconds(), waktu.end_time.total_seconds()
    return {'PlaybackStatus': status, 'sesi': sesi,
            'CanSeek': bool(info.controls and info.controls.is_playback_position_enabled),
            'Metadata': {'xesam:title': md.title, 'xesam:artist': md.artist, 'xesam:album': md.album_title,
                         'mpris:length': (akhir - waktu.start_time.total_seconds()) * 1e6,
                         'susur:video': md.playback_type == MediaPlaybackType.VIDEO} if md else {},
            # tanpa posisi dan panjang berarti pemutarnya tidak melaporkan waktu
            'waktu': (pos, waktu.last_updated_time.timestamp(), info.playback_rate or 1.0, akhir)
            if pos > 0 or akhir > 0 else None}


async def pantau(boleh):
    global pemutar
    manager = await Manager.request_async()
    while True:
        baru = {}
        for sesi in manager.get_sessions():
            try:
                kode, nama = kenali(sesi.source_app_user_model_id)
                peramban = browser(sesi.source_app_user_model_id)
                isi = await baca(sesi, boleh(kode, peramban))
            except OSError:         # pemutarnya baru saja ditutup
                continue
            isi['Identity'], isi['browser'] = nama, peramban
            kunci, n = AWALAN + kode, 2
            while kunci in baru:
                kunci, n = f'{AWALAN}{kode}.instance{n}', n + 1
            baru[kunci] = isi
        pemutar = baru
        await asyncio.sleep(0.25)


def mulai(boleh):
    """Jalankan pemantau pemutar di utasnya sendiri. boleh(id, browser): apakah judul dari pemutar ini boleh dibaca."""
    def jalan():
        global loop, pemutar
        while True:
            loop = asyncio.new_event_loop()
            try:
                loop.run_until_complete(pantau(boleh))
            except Exception as e:      # layanan media Windows bisa berhenti sebentar
                print('SMTC:', repr(e), file=sys.stderr)
            loop.close()
            pemutar = {}
            time.sleep(2)

    threading.Thread(target=jalan, daemon=True).start()


def prop(name, p):
    """Pengganti Properties.Get milik MPRIS."""
    isi = pemutar.get(name)
    if not isi:
        raise GLib.Error(f'{name} tidak ada')
    if p != 'Position':
        return isi[p]
    if not isi['waktu']:
        raise GLib.Error(f'{name} tidak melaporkan posisi')
    pos, saat, laju, akhir = isi['waktu']
    if isi['PlaybackStatus'] == 'Playing' and saat > 0:     # Windows hanya mencatat posisi sesekali
        pos += max(0.0, time.time() - saat) * laju
    return (min(pos, akhir) if akhir > 0 else pos) * 1e6


def kendali(name, method):
    isi = pemutar.get(name)
    if not isi or not loop:
        return
    sesi = isi['sesi']

    async def kirim():
        await {'Previous': sesi.try_skip_previous_async, 'Next': sesi.try_skip_next_async,
               'PlayPause': sesi.try_toggle_play_pause_async}[method]()

    asyncio.run_coroutine_threadsafe(kirim(), loop)


def lompat(name, detik):
    """Pindahkan lagunya ke detik itu."""
    isi = pemutar.get(name)
    if not isi or not loop:
        return

    async def kirim():      # satuannya 100 nanodetik
        await isi['sesi'].try_change_playback_position_async(round(detik * 1e7))

    asyncio.run_coroutine_threadsafe(kirim(), loop)


# ---------- jendela ----------
user32 = ctypes.WinDLL('user32', use_last_error=True)
kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
dwmapi = ctypes.WinDLL('dwmapi')
PERIKSA = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
for f, hasil, *isi in (
        (user32.EnumWindows, wintypes.BOOL, PERIKSA, wintypes.LPARAM),
        (user32.EnumThreadWindows, wintypes.BOOL, wintypes.DWORD, PERIKSA, wintypes.LPARAM),
        (user32.GetWindowTextW, ctypes.c_int, wintypes.HWND, wintypes.LPWSTR, ctypes.c_int),
        (user32.GetClassNameW, ctypes.c_int, wintypes.HWND, wintypes.LPWSTR, ctypes.c_int),
        (user32.GetWindowLongPtrW, ctypes.c_ssize_t, wintypes.HWND, ctypes.c_int),
        (user32.SetWindowLongPtrW, ctypes.c_ssize_t, wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t),
        (user32.SetWindowPos, wintypes.BOOL, wintypes.HWND, wintypes.HWND, *[ctypes.c_int] * 4, wintypes.UINT),
        (user32.GetWindowRect, wintypes.BOOL, wintypes.HWND, ctypes.POINTER(wintypes.RECT)),
        (user32.IsWindowVisible, wintypes.BOOL, wintypes.HWND),
        (user32.GetWindow, wintypes.HWND, wintypes.HWND, wintypes.UINT),
        (user32.IsIconic, wintypes.BOOL, wintypes.HWND),
        (user32.IsZoomed, wintypes.BOOL, wintypes.HWND),
        (user32.MonitorFromPoint, wintypes.HMONITOR, wintypes.POINT, wintypes.DWORD),
        (user32.GetMonitorInfoW, wintypes.BOOL, wintypes.HMONITOR, ctypes.c_void_p),
        (user32.GetAsyncKeyState, ctypes.c_short, ctypes.c_int),
        (user32.AllowSetForegroundWindow, wintypes.BOOL, wintypes.DWORD),
        (dwmapi.DwmGetWindowAttribute, ctypes.c_long, wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD),
        (user32.CreateWindowExW, wintypes.HWND, wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
         *[ctypes.c_int] * 4, wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, ctypes.c_void_p),
        (user32.DestroyWindow, wintypes.BOOL, wintypes.HWND),
        (user32.SetForegroundWindow, wintypes.BOOL, wintypes.HWND),
        (user32.PostMessageW, wintypes.BOOL, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM),
        (user32.CreatePopupMenu, wintypes.HMENU),
        (user32.AppendMenuW, wintypes.BOOL, wintypes.HMENU, wintypes.UINT, ctypes.c_size_t, wintypes.LPCWSTR),
        (user32.TrackPopupMenuEx, ctypes.c_int, wintypes.HMENU, wintypes.UINT, ctypes.c_int, ctypes.c_int,
         wintypes.HWND, ctypes.c_void_p),
        (user32.DestroyMenu, wintypes.BOOL, wintypes.HMENU),
        (dwmapi.DwmSetWindowAttribute, ctypes.c_long, wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD),
        (kernel32.CreateMutexW, wintypes.HANDLE, ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR),
        (kernel32.CloseHandle, wintypes.BOOL, wintypes.HANDLE),
        (kernel32.CreateEventW, wintypes.HANDLE, ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR),
        (kernel32.SetEvent, wintypes.BOOL, wintypes.HANDLE),
        (kernel32.WaitForSingleObject, wintypes.DWORD, wintypes.HANDLE, wintypes.DWORD)):
    f.restype, f.argtypes = hasil, isi
EXSTYLE, TRANSPARENT, LAYERED, NOACTIVATE = -20, 0x20, 0x80000, 0x8000000
TASKBAR = {'Shell_TrayWnd', 'Shell_SecondaryTrayWnd'}
LATAR = {'Progman', 'WorkerW', *TASKBAR}      # desktop dan taskbar


def tulisan(ambil, hwnd):
    isi = ctypes.create_unicode_buffer(256)
    ambil(hwnd, isi, 256)
    return isi.value


def jendela(judul):
    """HWND milik utas ini dengan judul itu, atau None."""
    dapat = []

    def periksa(hwnd, _):
        if tulisan(user32.GetWindowTextW, hwnd) == judul:
            dapat.append(hwnd)
        return True

    user32.EnumThreadWindows(kernel32.GetCurrentThreadId(), PERIKSA(periksa), 0)
    return dapat[0] if dapat else None


def tembus(hwnd, ya):
    """Teruskan semua klik ke jendela di bawahnya, dan taruh notch di atas jendela lain."""
    lama = user32.GetWindowLongPtrW(hwnd, EXSTYLE)
    baru = (lama | TRANSPARENT if ya else lama & ~TRANSPARENT) | LAYERED | NOACTIVATE
    if baru != lama:
        user32.SetWindowLongPtrW(hwnd, EXSTYLE, baru)
    # -1: paling atas; 0x13: ukuran, letak, dan jendela aktif tidak berubah
    user32.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x13)


def atasi_taskbar(hwnd):
    """Naikkan notch lagi kalau taskbar ada di atasnya, misalnya setelah diklik. Selain itu urutannya dibiarkan, supaya
    notch tidak menutupi menu."""
    lain = user32.GetWindow(hwnd, 3)        # 3: jendela tepat di atasnya
    while lain:
        if tulisan(user32.GetClassNameW, lain) in TASKBAR and user32.IsWindowVisible(lain):
            user32.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x13)
            return
        lain = user32.GetWindow(lain, 3)


def ctrl():
    """Ctrl sedang ditekan, juga kalau jendela lain yang aktif."""
    return bool(user32.GetAsyncKeyState(0x11) & 0x8000)


def telusuri(sendiri, lihat):
    """Panggil lihat(hwnd, letak) untuk tiap jendela lain yang terlihat, dari yang paling atas, sampai hasilnya False."""
    def periksa(hwnd, _):
        if hwnd == sendiri or not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
            return True
        gaib = wintypes.DWORD()         # jendela di desktop virtual lain, atau aplikasi yang ditidurkan
        dwmapi.DwmGetWindowAttribute(hwnd, 14, ctypes.byref(gaib), 4)
        if (gaib.value or user32.GetWindowLongPtrW(hwnd, EXSTYLE) & TRANSPARENT
                or tulisan(user32.GetClassNameW, hwnd) in LATAR):
            return True
        r = wintypes.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(r))
        return lihat(hwnd, r)

    user32.EnumWindows(PERIKSA(periksa), 0)


def bersinggungan(r, kiri, atas, kanan, bawah):
    return min(r.right, kanan) - max(r.left, kiri) > 8 and min(r.bottom, bawah) - max(r.top, atas) > 8


def tertutup(sendiri, box, skala):
    """Apakah ada jendela yang menempati daerah box?"""
    bx, by, bw, bh = (v * skala for v in box)
    kena = []

    def lihat(hwnd, r):
        if bersinggungan(r, bx, by, bx + bw, by + bh):
            kena.append(hwnd)
        return not kena

    telusuri(sendiri, lihat)
    return bool(kena)


class Monitor(ctypes.Structure):        # MONITORINFO
    _fields_ = [('ukuran', wintypes.DWORD), ('layar', wintypes.RECT), ('kerja', wintypes.RECT), ('tanda', wintypes.DWORD)]


def layar_penuh(sendiri, box, skala):
    """Apakah ada aplikasi layar penuh di layar tempat box berada, tanpa jendela biasa di atasnya?"""
    x, y, w, h = box
    monitor = Monitor(ctypes.sizeof(Monitor))
    titik = wintypes.POINT(round((x + w / 2) * skala), round((y + h / 2) * skala))
    if not user32.GetMonitorInfoW(user32.MonitorFromPoint(titik, 2), ctypes.byref(monitor)):    # 2: yang terdekat
        return False
    m, kena = monitor.layar, []

    def lihat(hwnd, r):
        gaya = user32.GetWindowLongPtrW(hwnd, EXSTYLE)
        # 0x80: jendela alat. Keduanya dipakai lapisan sebesar layar yang tidak terlihat, misalnya dari kartu grafis
        if gaya & (NOACTIVATE | 0x80) or not bersinggungan(r, m.left, m.top, m.right, m.bottom):
            return True
        # kalau taskbar disembunyikan otomatis, jendela yang dimaksimalkan juga sebesar layar, tetapi masih punya bingkai
        dimaksimalkan = user32.IsZoomed(hwnd) and user32.GetWindowLongPtrW(hwnd, -16) & 0x40000
        if r.left <= m.left and r.top <= m.top and r.right >= m.right and r.bottom >= m.bottom and not dimaksimalkan:
            kena.append(hwnd)
            return False
        return bool(gaya & 8)       # yang selalu di atas, misalnya video kecil, tidak dihitung

    telusuri(sendiri, lihat)
    return bool(kena)


# ---------- tema ----------
def registri(kunci, nama):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion' + kunci) as k:
            return winreg.QueryValueEx(k, nama)[0]
    except OSError:
        return None


paksa_gelap = None      # True atau False kalau temanya dipilih sendiri di pengaturan


def tema():
    """(True kalau aplikasi memakai tema gelap, warna aksen '#rrggbb' atau None)."""
    gelap = registri(r'\Themes\Personalize', 'AppsUseLightTheme') == 0 if paksa_gelap is None else paksa_gelap
    # delapan warna RGBA dari terang ke gelap; seperti Windows 11, tema gelap memakai yang lebih terang
    palet = registri(r'\Explorer\Accent', 'AccentPalette')
    awal = 4 if gelap else 16
    return gelap, '#' + palet[awal:awal + 3].hex() if isinstance(palet, bytes) and len(palet) >= 32 else None


def kepala_gelap(hwnd):
    """Kepala jendela ikut gelap kalau temanya gelap."""
    ya = ctypes.c_int(tema()[0])
    if hwnd:        # 19: nomor yang dipakai Windows 10 sebelum versi 2004
        dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(ya), 4) and \
            dwmapi.DwmSetWindowAttribute(hwnd, 19, ctypes.byref(ya), 4)


# ---------- menu tray ----------
def menu(isi):
    """Menu asli Windows di atas kursor. isi: [(tulisan, dicentang, bisa dipilih) atau None untuk garis pemisah].
    Hasil: nomor yang dipilih, atau None. Menahan utasnya sampai menunya tertutup."""
    hwnd = user32.CreateWindowExW(0, 'Static', '', 0, 0, 0, 0, 0, None, None, None, None)
    m, letak = user32.CreatePopupMenu(), wintypes.POINT()
    for i, butir in enumerate(isi, 1):
        user32.AppendMenuW(m, 0x800 if not butir else 8 * butir[1] | (not butir[2]), i,
                           butir and butir[0].replace('&', '&&'))
    user32.GetCursorPos(ctypes.byref(letak))
    user32.SetForegroundWindow(hwnd)        # tanpa ini menunya tidak tertutup saat diklik di luarnya
    # 0x1a0: kembalikan nomornya, tanpa pesan ke jendela, tepi bawah menu di kursor
    nomor = user32.TrackPopupMenuEx(m, 0x1a0, letak.x, letak.y, hwnd, None)
    user32.PostMessageW(hwnd, 0, 0, 0)
    user32.DestroyMenu(m)
    user32.DestroyWindow(hwnd)
    return nomor - 1 if nomor else None


# ---------- satu notch saja ----------
kunci = None


def satu_saja(pegang):
    """Pegang atau lepas tanda bahwa Susur berjalan. Hasil: True kalau Susur lain sudah memegangnya."""
    global kunci
    if kunci:
        kernel32.CloseHandle(kunci)
    kunci = kernel32.CreateMutexW(None, False, 'SusurBerjalan') if pegang else None    # juga dibaca pemasangnya
    return pegang and ctypes.get_last_error() == 183


sudah_ada = satu_saja(True)
acara = kernel32.CreateEventW(None, False, False, 'SusurPengaturan')


def minta_pengaturan():
    """Suruh notch yang sudah berjalan membuka jendela pengaturan."""
    user32.AllowSetForegroundWindow(0xFFFFFFFF)     # supaya jendelanya boleh muncul paling depan
    kernel32.SetEvent(acara)


def diminta():
    return kernel32.WaitForSingleObject(acara, 0) == 0
