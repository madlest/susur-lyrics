"""Pemutar yang pernah terlihat, dan mana di antaranya yang browser.

Browser mati kecuali dinyalakan, karena judul yang diputar dikirim ke layanan lirik. Hampir semua browser
memakai mesin Chromium atau Firefox, jadi yang dikenali mesinnya, bukan nama tiap browser.
"""
import json, os, re, sys

from gi.repository import Gio

from bahasa import tr
WINDOWS = sys.platform == 'win32'

FILE = os.path.expanduser('~/.config/susur/pemutar.json')
NAMA = re.compile(r'chrom|firefox|brave|vivaldi|browser|kdeconnect|\b(?:ms)?edge\b|\bopera\b')
# hanya ada di folder browser, tidak di aplikasi lain yang memakai Chromium seperti Spotify atau VS Code
MESIN = 'MEIPreload', 'browser/omni.ja'
ACAK = re.compile(r'kdeconnect\.mpris_[0-9a-f]+')
sebutan = {}        # {id acak dari KDE Connect: id yang tetap}


def kenali(pid, nama):
    """KDE Connect membuat id baru tiap kali pemutar di HP muncul, jadi yang dipakai nama pemutar dan HP-nya."""
    tetap = re.sub(r'\W+', '-', nama.lower()).strip('-')
    if tetap and ACAK.fullmatch(pid):
        sebutan[pid] = 'kdeconnect.' + tetap
    return sebutan.get(pid, pid)


def muat():
    try:
        with open(FILE, encoding='utf-8') as h:
            return {kenali(str(k), str(v['nama'])): (str(v['nama']), v['browser'] is True) for k, v in json.load(h).items()}
    except FileNotFoundError:
        return {}
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        print(tr('{} tidak terbaca:').format('pemutar.json'), e, file=sys.stderr)
        return {}


def simpan():
    try:
        os.makedirs(os.path.dirname(FILE), exist_ok=True)
        with open(FILE + '.tmp', 'w', encoding='utf-8') as h:
            json.dump({k: {'nama': n, 'browser': b} for k, (n, b) in ingat.items()}, h, ensure_ascii=False, indent=1)
        os.replace(FILE + '.tmp', FILE)
    except OSError as e:
        print(tr('{} tidak bisa disimpan:').format('pemutar.json'), e, file=sys.stderr)


ingat = muat()          # {id: (nama, browser)}
ketahuan = {k for k, (_, b) in ingat.items() if b}      # id browser yang tidak terlihat dari namanya


def browser(pid):
    return bool(NAMA.search(pid)) or pid in ketahuan


def periksa(pid, proses, desktop):
    """Kenali browser di Linux dari programnya. proses: nomor prosesnya. desktop: DesktopEntry dari MPRIS."""
    if browser(pid):
        return
    try:
        folder = os.path.dirname(os.readlink(f'/proc/{proses}/exe'))
        # lewat root milik prosesnya, supaya yang berjalan di dalam wadah juga terbaca
        mesin = any(os.path.exists(f'/proc/{proses}/root{folder}/{f}') for f in MESIN)
    except OSError:
        mesin = False
    if mesin or NAMA.search(desktop.lower()) or {pid, desktop.lower()} & terdaftar():
        ketahuan.add(pid)


def terdaftar():
    """Id semua aplikasi yang mendaftar sebagai browser di sistem ini."""
    return {a.get_id().lower().removesuffix('.desktop') for a in Gio.AppInfo.get_all()
            if a.get_id() and 'WebBrowser' in (a.get_categories() or '').split(';')}


def catat(berjalan):
    """Ingat pemutar yang baru terlihat, supaya tetap ada di daftar setelah ditutup."""
    baru = {k: (n, browser(k)) for k, n in berjalan.items()}
    if any(ingat.get(k) != v for k, v in baru.items()):
        ingat.update(baru)
        simpan()


def lupakan(pid):
    if ingat.pop(pid, None):
        simpan()
