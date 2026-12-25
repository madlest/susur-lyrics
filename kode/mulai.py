"""Buka Susur otomatis saat masuk ke komputer, atau tidak.

Yang diatur adalah entri milik sistemnya sendiri, bukan config.toml, supaya cocok dengan daftar aplikasi startup di
pengaturan sistem dan pilihannya tidak hilang setelah Susur diperbarui.
"""
import os, re, shutil, struct, sys, time

WINDOWS = sys.platform == 'win32'
if WINDOWS:
    import winreg
    NAMA = 'Susur.lnk'
    ENTRI = os.path.join(os.environ.get('APPDATA', ''), r'Microsoft\Windows\Start Menu\Programs\Startup', NAMA)
    POLA = os.path.join(os.path.dirname(os.path.realpath(sys.executable)), NAMA)      # disalin ke sana; dibuat pemasangnya
    DISETUJUI = r'Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\StartupFolder'     # dipakai Task Manager
else:
    NAMA = 'autostart/susur.desktop'
    ENTRI = os.path.join(os.environ.get('XDG_CONFIG_HOME') or os.path.expanduser('~/.config'), NAMA)
    SISTEM = [os.path.join(d, NAMA) for d in (os.environ.get('XDG_CONFIG_DIRS') or '/etc/xdg').split(':') if d]


def bisa():
    """False di Windows kalau Susur tidak dipasang dengan pemasangnya."""
    return not WINDOWS or os.path.exists(POLA)


# ---------- Linux: file .desktop; yang di HOME menggantikan yang di /etc ----------
def ambil(teks, kunci):
    m = re.search(rf'(?m)^{kunci}\s*=\s*(.*?)\s*$', teks)
    return m[1] if m else ''


def entri():
    """Isi entri yang berlaku, atau '' kalau tidak ada atau programnya sudah dihapus."""
    for file in (ENTRI, *SISTEM):
        try:
            with open(file, encoding='utf-8') as h:
                teks = h.read()
        except (OSError, ValueError):
            continue
        coba = ambil(teks, 'TryExec')
        return teks if ambil(teks, 'Exec') and (not coba or shutil.which(coba)) else ''
    return ''


def baru():
    kutip = lambda s: '"' + re.sub(r'(["`$\\])', r'\\\\\1', s).replace('%', '%%') + '"'
    program = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), 'susur.py')
    return ('[Desktop Entry]\nType=Application\nName=Susur\nComment=Appears when a song plays\n'
            f'Comment[id]=Muncul saat lagu diputar\nIcon=susur\nExec={kutip(sys.executable)} {kutip(program)}\n')


# ---------- keduanya ----------
def nyala():
    if WINDOWS:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, DISETUJUI) as k:
                mati = winreg.QueryValueEx(k, NAMA)[0][0] & 1       # 2: nyala, 3: dimatikan
        except (OSError, IndexError, TypeError):
            mati = False
        return os.path.exists(ENTRI) and not mati
    teks = entri()
    return bool(teks) and ambil(teks, 'Hidden').lower() != 'true' and ambil(teks, 'X-GNOME-Autostart-enabled').lower() != 'false'


def atur(ya):
    """Nyalakan atau matikan. OSError kalau tidak bisa ditulis."""
    if WINDOWS:
        if ya and not os.path.exists(ENTRI):
            shutil.copyfile(POLA, ENTRI)
        saat = 0 if ya else int((time.time() + 11644473600) * 10 ** 7)      # kapan dimatikan, dalam FILETIME
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, DISETUJUI) as k:
            winreg.SetValueEx(k, NAMA, 0, winreg.REG_BINARY, struct.pack('<IQ', 2 if ya else 3, saat))
        return
    teks = re.sub(r'(?m)^(Hidden|X-GNOME-Autostart-enabled)\s*=.*\n?', '', entri() or baru()).rstrip('\n')
    isi = f'Hidden={str(not ya).lower()}\nX-GNOME-Autostart-enabled={str(bool(ya)).lower()}\n'
    teks = re.sub(r'(?m)^\[Desktop Entry\]\s*?\n', lambda m: m[0] + isi, teks, count=1) + '\n'
    file = os.path.realpath(ENTRI)
    os.makedirs(os.path.dirname(file), exist_ok=True)
    with open(file + '.baru', 'w', encoding='utf-8') as h:
        h.write(teks)
    os.replace(file + '.baru', file)
