"""Uji pembaruan otomatis di Windows (dipakai GitHub Actions), dengan rilis tiruan di komputer ini sendiri.

    python pemasang/uji_pembaruan.py SUSUR.EXE PEMASANG_BARU
"""
import ctypes, hashlib, http.server, json, os, pathlib, subprocess, sys, threading, time, winreg
from ctypes import wintypes
from PIL import ImageGrab

susur, baru = sys.argv[1], pathlib.Path(sys.argv[2])
versi = baru.name.split('-')[1]
isi = baru.read_bytes()
hash_ = '0' * 64        # mula-mula salah
user32 = ctypes.windll.user32
user32.FindWindowW.restype = wintypes.HWND
user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.c_void_p]
gagal, diunduh = [], []


class Rilis(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        if self.path == '/rilis':
            self.wfile.write(json.dumps({'assets': [{'name': baru.name, 'digest': 'sha256:' + hash_,
                                                     'browser_download_url': asal + baru.name}]}).encode())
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


server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Rilis)
asal = f'http://127.0.0.1:{server.server_port}/'
threading.Thread(target=server.serve_forever, daemon=True).start()
lingkungan = {**os.environ, 'SUSUR_UJI_RILIS': asal + 'rilis'}
awal = terpasang()
config = pathlib.Path.home() / '.config/susur/config.toml'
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
mulai = time.time()
cek('terpasang sendiri', tunggu(lambda: terpasang() == versi, 90), (awal, terpasang()))
cek('Susur lama tertutup', p.poll() is not None, p.poll())
cek('Susur terbuka lagi', tunggu(proses, 30), f'{time.time() - mulai:.0f} detik')
time.sleep(8)
cek('tetap berjalan, satu saja', len(proses()) == 1, proses())
cek('tidak diunduh berulang', len(diunduh) == 1, len(diunduh))
cek('pengaturan tetap ada', 'language = "en"' in config.read_text(encoding='utf-8'))
for pid in proses():        # yang dibuka uji ini, supaya bisa dihapus setelahnya
    subprocess.run(['taskkill', '/F', '/PID', str(pid)], capture_output=True)
sys.exit(f'gagal: {gagal}' if gagal else 0)
