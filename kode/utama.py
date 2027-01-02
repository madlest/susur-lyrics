#!/usr/bin/env python3
"""Susur: notch lirik untuk pemutar musik apa pun yang mendukung MPRIS (Linux) atau SMTC (Windows). Sumber liriknya ada di sumber.py.

Tahan Ctrl dengan kursor di atas notch untuk mengatur: tarik tepi kiri, kanan, atau bawah
untuk mengubah ukuran, tarik bagian lain untuk menggeser atau menempelkannya ke sisi layar, gulir untuk ukuran huruf, klik ikon pin untuk selalu di atas atau tidak,
klik ikon gear untuk semua pengaturan, ikon dua panah untuk menyembunyikan, dan ikon silang untuk menutup. Di kiri ada tombol sebelumnya, jeda, dan berikutnya.
"Atur posisi notch" di menu tray atau di pengaturan menyalakan mode yang sama tanpa Ctrl, sampai ikon centang diklik.
Di Wayland hanya itu caranya, karena di sana notch yang tembus klik tidak tahu letak kursor dan tombol Ctrl; kecuali di Cinnamon, yang bisa ditanyai.

susur.py --pengaturan (atau --settings) membuka jendela pengaturan, juga kalau notch sudah berjalan.
"""
import bisect, collections, hashlib, itertools, json, math, os, re, signal, sqlite3, subprocess, sys, threading, time
import pathlib, tomllib
from types import SimpleNamespace
WINDOWS = sys.platform == 'win32'
PROGRAM = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), 'susur.py')      # pembukanya
BUKA_PENGATURAN = not {'--pengaturan', '--settings'}.isdisjoint(sys.argv)
if '--romaji' in sys.argv:      # dipanggil make_romaji() di Windows, karena susur.exe tidak bisa menjalankan file .py
    import romaji
    sys.exit(romaji.main())
if WINDOWS:     # kepala jendela asli Windows, bukan buatan GTK
    os.environ['GTK_CSD'] = '0'
import gi
gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')
if not WINDOWS:
    gi.require_version('GdkX11', '3.0')
    from gi.repository import GdkX11
gi.require_version('PangoCairo', '1.0')
from gi.repository import Gtk, Gdk, GLib, Gio, Pango, PangoCairo
import cairo
WAYLAND = not WINDOWS and type(Gdk.Display.get_default()).__name__ == 'GdkWaylandDisplay'
if WAYLAND:     # notch menempel ke layar lewat layer-shell; GNOME tidak punya, jadi di sana lewat XWayland
    try:
        gi.require_version('GtkLayerShell', '0.1')
        from gi.repository import GtkLayerShell
        layer_shell = GtkLayerShell.is_supported()
    except (ImportError, ValueError):
        layer_shell = False
    if not layer_shell:
        if 'GDK_BACKEND' in os.environ or not os.environ.get('DISPLAY'):
            sys.exit('Susur butuh layer-shell (gir1.2-gtklayershell-0.1) atau XWayland.')
        os.environ['GDK_BACKEND'] = 'x11'
        os.execv(sys.executable, [sys.executable, PROGRAM, *sys.argv[1:]])
    GLib.set_prgname('susur')       # supaya jendela pengaturan memakai ikon dari susur.desktop
XWAYLAND = not WINDOWS and not WAYLAND and bool(os.environ.get('WAYLAND_DISPLAY'))
try:
    gi.require_version('Wnck', '3.0')
    from gi.repository import Wnck
except (ImportError, ValueError):       # hanya dipakai saat pin dilepas
    Wnck = None
import bahasa, gaya, lagu, mulai, pemutar, sumber, tray
import suara
if WINDOWS:
    import pembaruan, windows
from bahasa import tr
from lengkap import LirikLengkap
from pengaturan import Pengaturan
from romaji import HANGUL
from sambutan import Sambutan

CONFIG = os.path.expanduser('~/.config/susur/config.toml')


def call(dest, path, iface, method, args, rtype):
    return bus.call_sync(dest, path, iface, method, args, GLib.VariantType(rtype),
                         Gio.DBusCallFlags.NO_AUTO_START, 300, None).unpack()


def teks(v):
    return isinstance(v, str) and v.strip() != ''


def bulat(lo, hi):
    return lambda v: type(v) is int and lo <= v <= hi


def angka(lo, hi):      # nan dan inf ikut tertolak oleh batasnya
    return lambda v: type(v) in (int, float) and lo <= v <= hi


def saklar(v):
    return type(v) is bool


def rata(v):
    return v in ('left', 'center', 'right')


def sisi(v):
    return v in ('top', 'left', 'right', 'bottom', 'free')


def warna(v):
    return isinstance(v, list) and len(v) == 4 and all(map(angka(0, 1), v))


def daftar(v):
    return isinstance(v, list) and all(map(teks, v))


def layanan(v):         # tiap layanan paling banyak sekali
    kode = [x.lstrip('-') for x in v] if daftar(v) else [None]
    return len(set(kode)) == len(kode) and all(k in sumber.LAYANAN or k and sumber.server(k) == k for k in kode)


# nama di config.toml: (nilai bawaan, pemeriksa isi)
SETTINGS = {
    'players': ([], daftar),                # "vlc": diikuti, "-vlc": tidak; lainnya lihat enabled()
    'sources': (sumber.BAWAAN, layanan),    # layanan lirik menurut urutan, "-" di depan: mati; alamat https: server sendiri
    'word_timing': (True, saklar),          # LyricsPlus ditanya lebih dulu, karena bisa punya waktu per kata
    'lyrics_folder': ('', lambda v: isinstance(v, str)),    # folder berisi "Artis - Judul.lrc"
    'language': ('auto', lambda v: v in [k for k, _ in bahasa.NAMA]),     # auto: ikut sistem, en, id
    'theme': ('auto', lambda v: v in ('auto', 'light', 'dark')),    # warna jendela pengaturan; auto: ikut sistem
    'edge': ('top', sisi),                  # sisi layar tempat notch menempel, free: bebas
    'x': (1095, bulat(-30000, 30000)),      # jarak dari kiri layar
    'y': (0, bulat(-30000, 30000)),         # jarak dari atas layar
    'width': (365, bulat(40, 10000)),
    'height': (128, bulat(16, 10000)),
    'font': ('Segoe UI' if WINDOWS else 'M PLUS 1 Code', teks),
    'title_font': ('', lambda v: isinstance(v, str)),       # font judul; kosong: sama dengan font lirik
    'size': (15, angka(1, 500)),            # ukuran huruf baris aktif (piksel)
    'title_size': (0, angka(0, 500)),       # ukuran huruf judul; 0: mengikuti size
    'title_height': (0, angka(0, 1000)),    # tinggi panel judul; 0: mengikuti ukuran huruf judul
    'lines': (0, lambda v: type(v) is int and 0 <= v <= 99),       # baris lirik yang tampil; 0: sebanyak yang muat
    'offset': (0.0, angka(-600, 600)),      # naikkan jika lirik telat, turunkan jika mendahului
    'background': ([0, 0, 0, 0.92], warna),                 # merah, hijau, biru, kepekatan
    'text_color': ([0.55, 0.61, 0.9, 1], warna),            # lirik yang belum dinyanyikan
    'sung_color': ([1, 1, 1, 1], warna),                    # lirik yang sudah dinyanyikan
    'title_color': ([0.62, 0.68, 0.95, 0.9], warna),        # tulisan judul dan artis
    'title_background': ([0, 0, 0, 0], warna),              # panel judul, di atas background
    'hover_alpha': (0.12, angka(0, 1)),     # sisa kepekatan saat kursor di atas notch
    'line_height': (29, angka(1, 1000)),    # jarak antar baris
    'anim': (0.30, angka(0.01, 10)),        # lama pergantian baris (detik)
    'padding': (18, angka(0, 5000)),        # jarak teks dari tepi kiri dan kanan
    'radius': (20, angka(0, 1000)),         # kelengkungan sudut notch (piksel); sudut di sisi yang menempel tetap siku
    'title': (True, saklar),                # judul lagu di bagian atas notch
    'align': ('center', rata),              # perataan lirik: left, center, right
    'title_align': ('center', rata),        # perataan judul, artis, dan kabar tentang lirik
    'romaji': (True, saklar),               # romaji, romanisasi Korea, atau pinyin di bawah baris aktif
    'romaji_only': (False, saklar),         # hanya itu yang tampil, tanpa tulisan aslinya
    'sudachi': (True, saklar),              # Sudachi, kalau terpasang, menggantikan pykakasi
    'countdown': (True, saklar),            # titik yang terisi selama jeda panjang, sampai lirik berikutnya
    'scroll': (True, saklar),               # judul dan baris panjang bergeser; False: dipotong atau mengecil agar muat
    'movable': (True, saklar),              # bisa digeser dengan Ctrl + tarik
    'no_lyrics': ('brief', lambda v: v in ('brief', 'always', 'never')),    # kabar kalau lirik tidak ditemukan
    'collapsed': (False, saklar),           # disembunyikan: tinggal pegangan kecil di sisi layar
    'hide_fullscreen': (False, saklar),     # menghilang selama ada aplikasi layar penuh di layar yang sama
    'over_panel': (False, saklar),          # menempel tepat di batas layar di semua sisi, di atas taskbar atau panel
    'pinned': (True, saklar),               # False: menghilang saat tertutup jendela lain
    'tray': (True, saklar),                 # ikon di tray
    'visualizer': (False, saklar),          # batang kecil di belakang lirik yang mengikuti suara
    'always_show': (False, saklar),         # tetap tampil saat dijeda, tanpa lagu, atau tanpa lirik
}


# yang ikut disimpan dalam preset gaya; posisi, pin, pemutar, dan geseran waktu tidak
DIPERBARUI = WINDOWS and pembaruan.aktif()      # di Linux lewat apt
if DIPERBARUI:
    SETTINGS['auto_update'] = True, saklar
GAYA = ('width', 'height', 'font', 'title_font', 'size', 'line_height', 'padding', 'background', 'text_color',
        'sung_color', 'title_color', 'title_background', 'hover_alpha', 'anim', 'title', 'align', 'title_align',
        'romaji', 'romaji_only', 'scroll', 'title_size', 'title_height', 'lines',
        'radius')
GAYA_LAMA = {'align': 'center', 'title_align': 'center', 'title_font': '', 'title_size': 0, 'title_height': 0, 'lines': 0,
             'radius': 20}      # untuk preset sebelum ada pilihannya
PRESETS = os.path.expanduser('~/.config/susur/presets.json')


def load_presets():
    """Tiga slot, masing-masing None atau {'nama', 'sisi', 'isi': {pengaturan gaya}}."""
    slots = [None] * 3
    try:
        with open(PRESETS, encoding='utf-8') as h:
            data = json.load(h)
        for i, p in enumerate(data[:3]):
            if p:
                slots[i] = {'nama': str(p['nama']), 'sisi': p.get('sisi', 'top'), 'isi': GAYA_LAMA | {
                    k: v for k, v in p['isi'].items() if k in GAYA and SETTINGS[k][1](v)}}
    except FileNotFoundError:
        pass
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        print(tr('{} tidak terbaca:').format('presets.json'), e, file=sys.stderr)
        if os.path.exists(PRESETS):     # jangan sampai tertimpa saat menyimpan preset baru
            os.replace(PRESETS, PRESETS + '.rusak')
    return slots


def save_presets(slots):
    try:
        os.makedirs(os.path.dirname(PRESETS), exist_ok=True)
        with open(PRESETS + '.tmp', 'w', encoding='utf-8') as h:
            json.dump(slots, h, ensure_ascii=False, indent=1)
        os.replace(PRESETS + '.tmp', PRESETS)
    except OSError as e:
        print(tr('{} tidak bisa disimpan:').format('presets.json'), e, file=sys.stderr)


TEGAK = ('left', 'right')
SIDES = os.path.expanduser('~/.config/susur/sisi.json')


def load_sides():
    """Ukuran dan posisi terakhir di tiap sisi: {'right': [lebar, tinggi, x, y], ...}"""
    try:
        with open(SIDES, encoding='utf-8') as h:
            return {k: v for k, v in json.load(h).items() if sisi(k) and len(v) == 4 and all(
                SETTINGS[n][1](a) for n, a in zip(('width', 'height', 'x', 'y'), v))}
    except FileNotFoundError:
        return {}
    except (OSError, ValueError, TypeError, AttributeError) as e:
        print(tr('{} tidak terbaca:').format('sisi.json'), e, file=sys.stderr)
        return {}


def save_sides():
    try:
        os.makedirs(os.path.dirname(SIDES), exist_ok=True)
        with open(SIDES + '.tmp', 'w', encoding='utf-8') as h:
            json.dump(sides, h)
        os.replace(SIDES + '.tmp', SIDES)
    except OSError as e:
        print(tr('{} tidak bisa disimpan:').format('sisi.json'), e, file=sys.stderr)


def load_config():
    """Isi config.toml; yang tidak ada atau salah diganti nilai bawaan."""
    vals = {k: default for k, (default, _) in SETTINGS.items()}
    try:
        with open(CONFIG, 'rb') as h:
            data = tomllib.load(h)
    except FileNotFoundError:
        data = {}
    except (OSError, ValueError) as e:      # ValueError: TOML atau UTF-8 rusak
        print(tr('config.toml tidak terbaca, memakai nilai bawaan:'), e, file=sys.stderr)
        data = {}
    bahasa.pilih(data.get('language'))
    lama = data.pop('player', None)     # sebelum ada players, hanya satu pemutar yang diikuti
    if teks(lama) and 'players' not in data and not enabled(lama.lower(), []):
        vals['players'] = [lama.lower()]
    for k, v in data.items():
        if k not in SETTINGS:
            print(tr('config.toml: {} tidak dikenal, diabaikan').format(k), file=sys.stderr)
        elif not SETTINGS[k][1](v):
            print(tr('config.toml: {} = {!r} salah, memakai {!r}').format(k, v, vals[k]), file=sys.stderr)
        else:
            vals[k] = v
    if 'edge' not in data and vals['y'] != 0:   # config lama yang notch-nya tidak di tepi atas
        vals['edge'] = 'free'
    if vals['padding'] * 2 >= vals['width']:
        print(tr('config.toml: padding tidak muat di width, keduanya memakai nilai bawaan'),
              file=sys.stderr)
        vals['padding'], vals['width'] = SETTINGS['padding'][0], SETTINGS['width'][0]
    return SimpleNamespace(**vals)


def save_config(changes):
    """Tulis nilai ke config.toml tanpa membuang komentar dan isi lain."""
    path = os.path.realpath(CONFIG)
    try:
        raw = ''
        if os.path.exists(path):
            with open(path, encoding='utf-8') as h:
                raw = h.read()
        # hanya bagian sebelum tabel pertama; kunci di dalam tabel bukan milik kita
        m = re.search(r'(?m)^\s*\[', raw)
        raw, tail = (raw[:m.start()], raw[m.start():]) if m else (raw, '')
        for k, v in changes.items():
            v = json.dumps(v, ensure_ascii=False)       # untuk nilai kita, JSON juga sah sebagai TOML
            isi = r'''(?:"(?:\\.|[^"\\\n])*"|'[^'\n]*'|[^#\n"'])*?'''
            raw, n = re.subn(rf'(?m)^(\s*{k}\s*=\s*){isi}(\s*(?:#.*)?)$',
                             lambda m: m[1] + v + m[2], raw, count=1)
            if not n:
                raw += ('\n' if raw and not raw.endswith('\n') else '') + f'{k} = {v}\n'
        raw += tail
        data = tomllib.loads(raw)
        if any(data.get(k) != v for k, v in changes.items()):
            raise ValueError(tr('susunan file tidak dikenali'))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + '.tmp', 'w', encoding='utf-8') as h:
            h.write(raw)
        os.replace(path + '.tmp', path)
    except (OSError, ValueError) as e:
        print(tr('{} tidak bisa disimpan:').format('config.toml'), e, file=sys.stderr)


MPRIS = 'org.mpris.MediaPlayer2.'
# selalu ada di daftar pengaturan kalau terpasang; yang lain muncul saat berjalan
PEMUTAR = {'limusic': ('Limusic', 'limusic'), 'spotify': ('Spotify', 'spotify'),
           'rhythmbox': ('Rhythmbox', 'org.gnome.Rhythmbox3'), 'vlc': ('VLC', 'vlc'),
           'io.github.celluloid_player.celluloid': ('Celluloid', 'io.github.celluloid_player.Celluloid'),
           'firefox': ('Firefox', 'firefox'), 'brave': ('Brave', 'brave-browser')}


def player_id(name):
    """org.mpris.MediaPlayer2.brave.instance123 menjadi brave."""
    pid = re.sub(r'\.instance.*$', '', name[len(MPRIS):].lower())
    return pemutar.sebutan.get(pid, pid)


def enabled(pid, players):
    chosen = {p.lower() for p in players}
    return '-' + pid not in chosen and (pid in chosen or not pemutar.browser(pid))


def only_one():
    """Keluar kalau notch lain sudah berjalan, termasuk yang masih memakai nama lama."""
    if WINDOWS:
        if windows.sudah_ada:
            if BUKA_PENGATURAN:
                windows.minta_pengaturan()
            sys.exit()
        return
    for name in (NAMA, NAMA_LAMA):
        # 4 = jangan antre; jawaban 1 = nama didapat, berarti belum ada notch lain
        if call('org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus', 'RequestName',
                GLib.Variant('(su)', (name, 4)), '(u)')[0] != 1:
            if not BUKA_PENGATURAN:
                load_config()       # untuk bahasanya
                sys.exit(tr('Susur sudah berjalan') if name == NAMA else
                         tr('Lirik Notch versi lama masih berjalan, tutup dulu'))
            bus.emit_signal(None, '/', name, 'OpenSettings', None)
            bus.flush_sync(None)
            sys.exit()


def move_old_data():
    """Dulu namanya lirik-notch; pengaturan, pykakasi, dan simpanan lirik dari masa itu tetap dipakai."""
    for old in ('~/.config/lirik-notch', '~/.local/share/lirik-notch', '~/.cache/conky-lirik'):
        old = os.path.expanduser(old)
        new = os.path.join(os.path.dirname(old), 'susur')
        if os.path.isdir(old) and not os.path.exists(new):
            try:
                os.rename(old, new)
            except OSError as e:
                print(tr('{} tidak bisa dipindah:').format(old), e, file=sys.stderr)


def first_run():
    """True hanya saat Susur baru dipasang. Yang sudah memakainya sebelum layanan lirik menyala semua tidak diubah:
    lagu mereka tetap hanya dikirim ke LRCLIB sampai mereka menyalakan yang lain."""
    tanda = os.path.join(os.path.dirname(CONFIG), 'pengenalan')
    if os.path.exists(tanda):
        return False
    lama = os.path.exists(CONFIG) or os.path.isdir(sumber.CACHE) and bool(os.listdir(sumber.CACHE))
    try:
        if lama:
            try:
                with open(CONFIG, 'rb') as h:
                    ada = 'sources' in tomllib.load(h)
            except FileNotFoundError:
                ada = False
            if not ada:
                save_config({'sources': sumber.BAWAAN_LAMA})
        os.makedirs(os.path.dirname(tanda), exist_ok=True)
        with open(tanda, 'w', encoding='utf-8') as h:
            h.write('Susur sudah pernah dibuka.\n')
    except (OSError, ValueError) as e:      # config.toml yang rusak dilaporkan oleh load_config()
        print(tr('{} tidak bisa disimpan:').format('pengenalan'), e, file=sys.stderr)
    return not lama


NAMA, NAMA_LAMA = 'io.github.susur', 'io.github.lirik_notch'     # nama di D-Bus
bus = None if WINDOWS else Gio.bus_get_sync(Gio.BusType.SESSION, None)
only_one()
move_old_data()
pertama = first_run()
sides = load_sides()
cfg = load_config()     # selalu diganti utuh, jadi aman dibaca dari utas watch()
os.makedirs(sumber.CACHE, exist_ok=True)
if not WINDOWS:     # isinya sama dengan riwayat lagu; di Windows folder pengguna sudah tertutup untuk akun lain
    try:
        os.chmod(sumber.CACHE, 0o700)
    except OSError as e:
        print(sumber.CACHE, e, file=sys.stderr)
LIMUSIC_DB = os.path.join(os.environ.get('APPDATA', '') if WINDOWS else os.path.expanduser('~/.local/share'),
                          'com.limusic.desktop', 'limusic.sqlite')
ROMAJI = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'romaji.py')
st = dict(status='', name=None, key=None, track=None, artist='', title='', searching=False,
          player=None, lock=None,           # pemutar yang sedang tampil; yang dikunci. Hanya diubah di utas utama
          loading=False, blank=0.0,         # lirik lagu ini belum selesai dicari; sejak kapan judulnya kosong
          shift=0.0,                        # geseran waktu untuk lagu ini saja
          missing='', missing_at=0.0,       # lirik tidak ada: 'none', 'failed' kalau layanannya tidak bisa dihubungi
          got=None,                         # lirik lagu ini sebelum jeda panjangnya ditandai, lihat apply()
          can_seek=False,                   # pemutarnya bisa dilompati; hanya dibaca selama jendela lirik lengkap terbuka
          times=[], texts=[], romaji=[], words=[], idx=-1, anim=0.0, turn=0)
running = {}        # pemutar yang sedang berjalan: {id: nama}
Track = collections.namedtuple('Track', 'pid artist title album dur url video')


def prop(name, p, iface='org.mpris.MediaPlayer2.Player'):
    if WINDOWS:
        return windows.prop(name, p)
    return call(name, '/org/mpris/MediaPlayer2', 'org.freedesktop.DBus.Properties', 'Get',
                GLib.Variant('(ss)', (iface, p)), '(v)')[0]


def word_times(words, text, shift):
    """Waktu per kata dari Limusic untuk satu baris, dalam bentuk sumber.per_kata()."""
    try:
        return sumber.per_kata([(w['text'], (w['start_ms'] + shift) / 1000, (w['end_ms'] + shift) / 1000)
                                for w in words or ()], text)
    except (KeyError, TypeError):
        return None


def per_suku(texts, roman):
    """Apakah romanisasi Korea ini dipisah per suku kata (neo ui i reum), bukan per kata seperti aslinya (neoui ireum)?"""
    if any(map(sumber.KANA.search, texts)):
        return False
    pairs = [(len(t.split()), len(r.split())) for t, r in zip(texts, roman) if r and HANGUL.search(t)]
    return sum(r for _, r in pairs) > 1.3 * sum(t for t, _ in pairs)


def limusic_lyrics(artist, title, dur):
    """Lirik yang disimpan Limusic: (waktu, teks, romaji, waktu per kata), atau None kalau belum ada.
    Waktu per kata tiap baris: (untuk teksnya, untuk romajinya), masing-masing dari word_times()."""
    if not os.path.exists(LIMUSIC_DB):
        return None
    db = sqlite3.connect(pathlib.Path(LIMUSIC_DB).as_uri() + '?mode=ro', uri=True, timeout=1)
    try:
        # MPRIS tidak memberi id lagu, jadi dicari lewat antrean putar
        rows = db.execute('''
            SELECT e.value ->> 'video_id', e.value ->> 'artists',
                   e.value ->> 'duration',
                   e.key = (SELECT value ->> 'current' FROM settings WHERE key = 'queue_index')
            FROM settings s, json_each(s.value, '$.items') e
            WHERE s.key = 'queue_json' AND e.value ->> 'title' = ?''', (title,)).fetchall()
        best = None
        for vid, a, d, cur in rows:
            secs = 0
            for part in (d or '0').split(':'):
                secs = secs * 60 + int(part)
            rank = ((a or '') == artist, abs(secs - dur) <= 2, bool(cur))
            if best is None or rank > best[0]:
                best = rank, vid
        row = best and db.execute('SELECT lyrics FROM lyrics_cache WHERE video_id = ?',
                                  (best[1],)).fetchone()
    finally:
        db.close()
    if not row or not row[0]:
        return None
    data = json.loads(row[0])
    if not data.get('synced'):
        return None
    lines = sorted((x for x in data['lines'] if x.get('time_ms') is not None),
                   key=lambda x: x['time_ms'])
    if not lines:
        return None
    texts = [x['text'].strip() or '♪' for x in lines]
    roman = [(x.get('romanized') or '').strip() for x in lines]
    shift = data.get('offset_ms') or 0      # koreksi per lagu di Limusic; positif = lebih lambat
    words = [(word_times(x.get('words'), x['text'], shift),
              word_times(x.get('romanized_words'), x.get('romanized') or '', shift)) for x in lines]
    if per_suku(texts, roman):      # dibuat sendiri nanti, di fetch()
        roman, words = [''] * len(roman), [(asli, None) for asli, _ in words]
    return ([(x['time_ms'] + shift) / 1000 for x in lines], texts,
            ['' if r.lower() == t.lower() else r for r, t in zip(roman, texts)], words)


def followed(track):
    return track.pid == 'limusic' or enabled(track.pid, cfg.players)


def radio(track):
    """Posisi siaran dihitung sejak tersambung, bukan sejak lagunya mulai, jadi liriknya pasti meleset."""
    return not track.dur and track.url.startswith('http') and not pemutar.browser(track.pid)


def advert(track):
    """Iklan. Di aplikasi Spotify dikenali dari alamatnya, atau dari artis dan album yang kosong karena Windows tidak memberi
    alamatnya. Di YouTube hanya durasinya yang berbeda, jadi yang dikenali hanya iklan pendek."""
    if pemutar.browser(track.pid):
        return 0 < track.dur <= 30
    return track.pid == 'spotify' and ('open.spotify.com/ad/' in track.url or
                                       not track.album and track.artist.strip().lower() in ('', 'spotify'))


# halaman YouTube yang bukan halaman video. YouTube Music tidak termasuk, karena lagunya tetap jalan di halaman mana pun
BERANDA = re.compile(r'https?://(?:www|m)\.youtube\.com/(?!watch|shorts/|live/|embed/|clip/)')
opened = {}         # {id browser: judul terakhir yang diputar di luar halaman seperti itu}; diisi scout()


def preview(track):
    """Video yang jalan sendiri saat kursor melewatinya di YouTube. Yang dipindah ke pemutar mini tetap diikuti.
    Hanya dikenali kalau browsernya melaporkan alamatnya, seperti Firefox di Linux."""
    return bool(BERANDA.match(track.url)) and opened.get(track.pid) != track.title


def private(track):
    """Yang tidak dikirim ke layanan lirik, kecuali pengguna sendiri yang menekan tombol cari di halaman "Lagu ini":
    video dan apa pun di browser yang tanpa artis, karena bisa berupa rekaman atau jendela pribadi, iklan, dan pratinjau."""
    return bool((track.video or pemutar.browser(track.pid)) and sumber.tanpa_artis(track.artist)
                or advert(track) or preview(track))


def skipped(track):
    """Yang tidak dicari otomatis, jadi juga tidak perlu dikabarkan tidak ditemukan."""
    return radio(track) or private(track) or not track.title or track.dur > sumber.TERPANJANG


def fetch(turn, key, track, settle, choice):
    """Cari lirik untuk satu lagu. Limusic bisa baru menyimpan lirik setelah lagu mulai, dan lirik
    atau koreksi waktunya bisa diganti di tengah lagu, jadi terus dicek sesekali. Begitu juga .lrc.
    settle: tunggu sebentar sebelum bertanya ke internet, siapa tahu metadatanya masih berubah.
    choice: pilihan pengguna untuk lagu ini dari lagu.py; menang atas semua sumber."""
    def current():
        return st['turn'] == turn and followed(track)

    if choice['sembunyi']:
        GLib.idle_add(searched, turn, False)
        return
    shown, made, failed, told = None, False, not (radio(track) or private(track)), ''
    for n, wait in enumerate(itertools.chain((0, 1.5, 3, 5), itertools.repeat(10))):
        time.sleep(wait)
        if not current():
            return
        got = choice['lirik']
        if got:
            pass        # sumber lain tidak dibaca sama sekali
        elif track.pid == 'limusic':
            try:
                got = limusic_lyrics(track.artist, track.title, track.dur)
            except (sqlite3.Error, ValueError, KeyError, TypeError, AttributeError) as e:
                print(tr('Gagal membaca lirik Limusic:'), e, file=sys.stderr)
        elif track.url:
            got = sumber.di_sebelah(track.url)
        if not got and cfg.lyrics_folder and not radio(track) and not advert(track):
            got = sumber.di_folder(cfg.lyrics_folder, sumber.Lagu(*track[1:5]))
        if not got and not shown and failed and n < 8:      # yang gagal dihubungi dicoba lagi
            if settle and not n:
                time.sleep(0.8)
            got, failed = sumber.cari(cfg.sources, key, sumber.Lagu(*track[1:5]), current, cfg.word_timing)
        if got and got[0] and got != shown:
            shown, made = got, False
            GLib.idle_add(apply, turn, got)
        if not n:
            GLib.idle_add(searched, turn, bool(shown))
        if n >= (3 if track.pid == 'limusic' else 0):       # Limusic mungkin masih mengambil liriknya sendiri
            missing = '' if shown or skipped(track) else 'failed' if failed else 'none'
            if missing != told:
                told = missing
                GLib.idle_add(report, turn, missing)
        if (shown and cfg.romaji and not made and not any(shown[2])
                and any(map(sumber.BUKAN_LATIN.search, shown[1]))):
            made = True
            suku = None if radio(track) or private(track) else \
                sumber.romaji(cfg.sources, key, sumber.Lagu(*track[1:5]), shown[1], current, cfg.sudachi)
            roman = make_romaji(shown[1], suku)
            if roman:
                GLib.idle_add(apply, turn, (shown[0], shown[1], roman, *shown[3:]))


def make_romaji(texts, suku=None):
    """Romaji, romanisasi Korea, atau pinyin buatan sendiri, di proses terpisah supaya animasi tidak tertahan.
    suku: romaji per suku kata dari Netease, kalau ada."""
    try:
        if WINDOWS:
            command = [sys.executable, *([] if getattr(sys, 'frozen', False) else [PROGRAM]), '--romaji']
            extra = {'creationflags': subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NO_WINDOW}
        else:
            command, extra = ['nice', sys.executable, ROMAJI], {}
        r = subprocess.run(command, input=json.dumps({'baris': texts, 'baca': suku or [], 'sudachi': cfg.sudachi}),
                           capture_output=True, text=True, timeout=30, check=True, **extra)
        roman = json.loads(r.stdout)
        return roman if len(roman) == len(texts) else None
    except subprocess.CalledProcessError as e:
        print(tr('Gagal membuat romanisasi:'), e.stderr.strip()[-200:], file=sys.stderr)
    except (OSError, subprocess.TimeoutExpired, ValueError) as e:
        print(tr('Gagal membuat romanisasi:'), e, file=sys.stderr)
    return None


def apply(turn, got):
    if st['turn'] == turn:
        st['got'] = got
        st['times'], st['texts'], st['romaji'], *words = sumber.sisipkan_jeda(*got) if cfg.countdown else got
        st['words'] = words[0] if words else []     # hanya sebagian sumber yang punya
        win.marks.clear()
        st['missing'] = ''
        song.changed()
    return False


def report(turn, missing):
    """Kabarkan di notch bahwa liriknya tidak ada."""
    if st['turn'] == turn:
        st.update(missing=missing, missing_at=time.monotonic())
        song.changed()
    return False


def searched(turn, found):
    """Pencarian pertama selesai."""
    if st['turn'] == turn:
        st['searching'] = st['loading'] = False
        if not found:
            st.update(times=[], texts=[], romaji=[], got=None)
        song.changed()
    return False


class Song:
    """Isi dan tombol halaman "Lagu ini" di jendela pengaturan, untuk lagu yang sedang diputar."""
    def __init__(self):
        self.turn, self.searching = 0, False
        self.found, self.failed, self.asked = [], [], False     # calon lirik, layanan yang gagal, sudah pernah dicari
        self.unusable = ''      # nama file .lrc yang tadi dipilih tetapi tidak bisa dipakai

    def changed(self):
        if settings:
            settings.lagu.sync()

    def forget(self):
        """Lagunya berganti: hentikan pencarian dan buang hasilnya."""
        self.turn += 1
        self.searching, self.found, self.failed, self.asked, self.unusable = False, [], [], False, ''
        self.changed()

    def state(self):
        t = st['track']
        if not t:
            return None
        choice = lagu.pilihan(t.artist, t.title, t.dur)
        return {'judul': t.title, 'artis': t.artist, 'durasi': t.dur, 'geser': choice['geser'],
                'sembunyi': choice['sembunyi'], 'dari': choice['dari'] if choice['lirik'] else '',
                'diubah': choice != lagu.KOSONG, 'radio': radio(t), 'dilewati': skipped(t),
                'ada': bool(st['texts']), 'kosong': st['missing'],
                'layanan': [sumber.layanan(k)[0] for k, on in sumber.urutan(cfg.sources) if on],
                'mencari': self.searching, 'sudah': self.asked, 'gagal': self.failed, 'calon': self.found,
                'salah_file': self.unusable, 'folder': self.folder(t),
                'dipakai': [self.same(c.lirik) for c in self.found], 'romaji': any(st['romaji'])}

    def same(self, lirik):
        """Apakah lirik ini yang sedang dipakai?"""
        return bool(st['got']) and [list(x) for x in lirik[:2]] == [list(x) for x in st['got'][:2]]

    def copy(self, romaji):
        """Salin lirik lagu ini ke papan klip; jeda menjadi baris kosong."""
        if not st['got']:
            return
        _, texts, roman = st['got'][:3]
        lines = []
        for t, r in zip(texts, roman):
            if t == '♪':
                lines += [''] * bool(lines and lines[-1])
            else:
                lines += [t, r] if romaji and r else [t]
        board = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        board.set_text('\n'.join(lines).strip() + '\n', -1)
        board.store()       # tetap ada setelah Susur ditutup

    def full(self):
        open_lyrics(Gtk.get_current_event_time())

    def search(self):
        t = st['track']
        if not t or self.searching or radio(t):
            return
        self.forget()
        self.searching = self.asked = True
        turn = self.turn

        def current():
            return self.turn == turn and followed(t)

        def add(found, failed):
            if self.turn == turn:
                self.found = self.found + found
                self.failed = self.failed + failed
                self.changed()
            return False

        def done():
            if self.turn == turn:
                self.searching = False
                self.changed()
            return False

        def run():
            for name, found, failed in sumber.calon(lambda: cfg.sources, sumber.Lagu(*t[1:5]), current):
                GLib.idle_add(add, found, [name] if failed else [])
            GLib.idle_add(done)

        threading.Thread(target=run, daemon=True).start()
        self.changed()

    def set(self, again=True, track=None, **new):
        """Simpan pilihan, lalu pakai sekarang juga. again: liriknya ikut berubah, bukan hanya waktunya.
        track: untuk lagu itu, yang mungkin sudah tidak diputar."""
        t = track or st['track']
        if t:
            lagu.ubah(t.artist, t.title, t.dur, **new)
            if t != st['track']:
                pass
            elif again:
                start_fetch(False)
            else:
                st['shift'] = lagu.pilihan(t.artist, t.title, t.dur)['geser']
            self.changed()

    def use(self, c):
        self.unusable = ''
        self.replace(c.lirik, c.dari)

    def replace(self, lirik, dari, track=None):
        same = track in (None, st['track']) and self.same(lirik)
        # geseran yang lama untuk lirik yang lama
        self.set(track=track, lirik=[list(x) for x in lirik], dari=dari, sembunyi=False, **({} if same else {'geser': 0.0}))

    def folder(self, t):
        """Tempat mulai mencari file .lrc: folder lagunya, kalau bukan folder lirik."""
        path = sumber.berkas(t.url)
        return next((f for f in (path and os.path.dirname(path), os.path.expanduser(cfg.lyrics_folder))
                     if f and os.path.isdir(f)), None)

    def playing(self):
        """Lagu yang sekarang, untuk load(): lagunya bisa berganti selama file dipilih."""
        return st['track']

    def load(self, path, track):
        """Pakai file .lrc ini untuk lagu itu. Isinya disalin, jadi filenya boleh dipindah atau dihapus."""
        lirik = sumber.berwaktu(sumber.baca_lrc(path))
        if track == st['track']:
            self.unusable = '' if lirik else os.path.basename(path)
        if lirik:
            self.replace(lirik, os.path.basename(path), track)
        else:
            self.changed()

    def nudge(self, step):
        old = self.state()
        if old:
            self.set(again=False, geser=max(-lagu.TERJAUH, min(lagu.TERJAUH, round(old['geser'] + step, 2))))

    def hide(self, on):
        self.set(sembunyi=on)

    def automatic(self):
        self.set(**lagu.KOSONG)


song = Song()


class Clock:
    """Memperkirakan posisi lagu dari laporan pemutar yang bisa jarang atau telat."""
    def __init__(self):
        # laporan tidak berubah selama ini = tersendat, lirik ditahan. Tidak ikut direset: pemutar yang
        # jarang melapor tetap begitu di lagu berikutnya
        self.stall, self.paused = 3.5, None
        self.reset()

    def reset(self):
        self.last, self.seen, self.samples, self.base = None, 0.0, [], None
        self.left = None        # (posisi lama dikurangi jam, sampai kapan diabaikan), lihat jump()

    def pause(self, now):
        """Ingat posisi saat dijeda, karena laporan pertama setelah dilanjutkan bisa masih yang lama."""
        self.paused = None if self.base is None else self.now(now)

    def feed(self, pos, now):
        if pos == self.last:
            return
        if self.left:
            if now < self.left[1] and abs(pos - now - self.left[0]) < 1.2 < abs(self.base - self.left[0]):
                self.last, self.seen = pos, now
                return
            self.left = None
        gap, self.last, self.seen = now - self.seen, pos, now
        if self.base is None:
            if self.paused is not None and 0 < self.paused - pos < 4:
                pos = self.paused
            self.paused = None
        d = pos - now
        if self.base is None or abs(d - self.base) > 1.2 or gap > self.stall and d < self.base - 0.3:
            self.samples, self.base = [(now, d)], d     # lagu baru, digeser, atau tersendat
            return
        # sesuaikan dengan seberapa sering pemutar melapor; Limusic hanya tiap 2 sampai 3 detik
        stall = min(8.0, max(1.2, min(3.0, 2.5 * gap), 1.4 * gap))
        self.stall = max(stall, self.stall + (stall - self.stall) * 0.3)
        # laporan hanya bisa telat, jadi yang paling maju dalam 4 detik paling tepat
        self.samples = [x for x in self.samples if now - x[0] < 4] + [(now, d)]
        self.base += (max(x[1] for x in self.samples) - self.base) * (1 if gap > 0.8 else 0.3)

    def jump(self, pos, now):
        """Lagunya baru dipindahkan dari sini. Pemutar bisa masih melaporkan posisi lama beberapa saat, jadi itu diabaikan."""
        self.left = None if self.base is None else (self.base, now + 4.5)
        self.samples, self.base, self.seen, self.paused = [(now, pos - now)], pos - now, now, None

    def now(self, now):
        if self.base is None:
            return 0.0
        return self.base + min(now, self.seen + self.stall)


clock = Clock()
sound = suara.Suara()       # untuk visualizer; baru membaca suara kalau diminta


def ease(t):
    """0 ke 1 dengan awal dan akhir yang halus."""
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def check_browser(name):
    """Sebelum apa yang diputar dibaca, pastikan dulu ini bukan browser."""
    if WINDOWS:
        if windows.pemutar.get(name, {}).get('browser'):
            pemutar.ketahuan.add(player_id(name))
        return
    try:
        desktop = str(prop(name, 'DesktopEntry', 'org.mpris.MediaPlayer2'))
    except GLib.Error:      # boleh tidak ada
        desktop = ''
    try:
        process = call('org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus',
                       'GetConnectionUnixProcessID', GLib.Variant('(s)', (name,)), '(u)')[0]
    except GLib.Error:      # baru saja ditutup
        process = 0
    pemutar.periksa(player_id(name), process, desktop)


def scout():
    """Utas terpisah: mencari pemutar yang harus diikuti, yaitu yang terakhir mulai memutar.
    Pemutar yang macet hanya menahan utas ini, bukan pembacaan posisi di watch()."""
    names, status, start, stop = {}, {}, {}, {}
    lost = 0.0          # sejak kapan pemutar yang dikunci tidak terlihat
    while True:
        try:
            found = list(windows.pemutar) if WINDOWS else [
                     n for n in call('org.freedesktop.DBus', '/org/freedesktop/DBus',
                                     'org.freedesktop.DBus', 'ListNames', None, '(as)')[0]
                     # playerctld hanya meneruskan pemutar lain, termasuk yang dimatikan di sini
                     if n.startswith(MPRIS) and player_id(n) != 'playerctld']
        except GLib.Error as e:
            print('MPRIS:', e.message, file=sys.stderr)
            time.sleep(1)
            continue
        for d in (names, status, start, stop):
            for n in d.keys() - set(found):
                del d[n]
        for n in found:
            if n not in names:
                try:
                    name = str(prop(n, 'Identity', 'org.mpris.MediaPlayer2'))
                    pemutar.kenali(player_id(n), name)
                    names[n] = name or player_id(n)
                except GLib.Error:      # belum siap; ditanya lagi nanti
                    pass
                check_browser(n)
            if not enabled(player_id(n), cfg.players):
                status.pop(n, None)
                continue
            try:
                new = prop(n, 'PlaybackStatus')
                track = read_track(n, prop(n, 'Metadata')) if not WINDOWS and pemutar.browser(player_id(n)) else None
            except GLib.Error:          # sedang sibuk: anggap belum berubah
                continue
            if track and preview(track):        # jangan sampai menggeser pemutar yang sedang diikuti
                status.pop(n, None)
                continue
            if track and not BERANDA.match(track.url):
                opened[track.pid] = track.title
            now, old = time.monotonic(), status.get(n)
            # berhenti sekejap di antara dua lagu tidak dihitung mulai lagi
            if new == 'Playing' != old and now - stop.get(n, -9) > 1.5:
                start[n] = now
            elif old == 'Playing' != new:
                stop[n] = now
            status[n] = new
        lock = st['lock']
        mine = lock and locked(lock, status)
        if not lock or mine:
            lost = 0.0
            if mine != lock:
                GLib.idle_add(set_lock, mine, lock)
        elif not enabled(player_id(lock), cfg.players) or lost and time.monotonic() - lost > RELEASE:
            GLib.idle_add(set_lock, None, lock)
            lock, lost = None, 0.0
        else:
            # yang masih berjalan, misalnya browser yang sedang memutar pratinjau, belum hilang
            lost = 0.0 if locked(lock, found) else lost or time.monotonic()
        st['name'] = mine if lock else pick(st['name'], status, start, stop)
        now_running = {player_id(n): names.get(n, player_id(n)) for n in found}
        if now_running != running:
            GLib.idle_add(players_changed, now_running)
        time.sleep(0.4)


RELEASE = 5     # pemutar yang dikunci dianggap ditutup setelah hilang selama ini (detik); browser bisa hilang di antara dua lagu


def locked(lock, status):
    """Pemutar yang dikunci di antara yang diikuti, atau None. Namanya bisa berganti setelah dibuka ulang."""
    return lock if lock in status else next((n for n in status if player_id(n) == player_id(lock)), None)


def set_lock(name, old=None):
    """Hanya ikuti pemutar ini; None: lepas. old: hanya kalau yang dikunci masih ini."""
    if (old is None or st['lock'] == old) and st['lock'] != name:
        st['lock'] = name
        lock_changed()
    return False


def lock_changed():
    icon.sync()
    if settings:
        settings.sync()


def lock_target():
    """(pemutar yang dikunci atau bisa dikunci, namanya untuk ditampilkan), atau (None, '')."""
    name = st['lock'] or st['player']
    pid = name and player_id(name)
    return name, running.get(pid) or pemutar.ingat.get(pid, (pid,))[0] if name else ''


def pick(cur, status, start, stop):
    """Pemutar yang diikuti. cur: yang sekarang; tetap dipakai kalau tidak ada yang memutar."""
    playing = [n for n in status if status[n] == 'Playing']
    if not playing:
        return cur if cur in status else next((n for n in status if status[n] == 'Paused'), None)
    best = max(playing, key=lambda n: start.get(n, 0))
    if cur in status and status[cur] != 'Playing' and cur in stop:
        # mungkin hanya berganti lagu; pemutar lain yang sudah jalan dari tadi menunggu sebentar
        if time.monotonic() - stop[cur] < 1 and start.get(best, 0) < stop[cur]:
            return cur
    return best


def watch():
    """Utas terpisah: menanyai pemutar tanpa menahan animasi."""
    name, info, last, complaint, before = None, None, 0.0, None, 0.0
    while True:
        try:
            if time.monotonic() - last > 0.4 or st['name'] != name:
                name = st['name']
                info = (name, prop(name, 'PlaybackStatus'), prop(name, 'Metadata')) if name else None
                last = time.monotonic()
                if lyrics and name:
                    try:
                        st['can_seek'] = bool(prop(name, 'CanSeek'))
                    except (GLib.Error, KeyError):
                        st['can_seek'] = False
            pos = when = None
            if info and info[1] == 'Playing':
                a = time.monotonic()
                try:
                    pos = prop(name, 'Position') / 1e6
                    when = (a + time.monotonic()) / 2
                    if pos < before - 1.5:      # mundur: mungkin lagunya baru berganti, jadi judulnya dibaca lagi
                        info = (name, prop(name, 'PlaybackStatus'), prop(name, 'Metadata'))
                        last = time.monotonic()
                    before = pos
                except (GLib.Error, TypeError) as e:    # ada pemutar yang tidak melaporkannya
                    if complaint != name:
                        complaint = name
                        print(tr('MPRIS: posisi {} tidak terbaca:').format(name), e, file=sys.stderr)
            GLib.idle_add(update, info, pos, when)
        except GLib.Error as e:
            if complaint != e.message:
                complaint = e.message
                print('MPRIS:', e.message, file=sys.stderr)
            last = 0.0
        time.sleep(0.1 if info and info[1] == 'Playing' else 0.4)


def control(method):
    """Kirim perintah ke pemutar tanpa menunggu jawabannya."""
    if st['name'] and WINDOWS:
        windows.kendali(st['name'], method)
    elif st['name']:
        bus.call(st['name'], '/org/mpris/MediaPlayer2', 'org.mpris.MediaPlayer2.Player', method,
                 None, None, Gio.DBusCallFlags.NO_AUTO_START, 2000, None, None)


def seek(k):
    """Lompat ke baris k di lagu yang sedang diputar."""
    name, now = st['name'], time.monotonic()
    if not name or not 0 <= k < len(st['times']):
        return
    target = max(0.0, st['times'][k] - cfg.offset - st['shift'])
    if st['status'] == 'Playing':
        clock.jump(target, now)
    else:       # posisi yang diingat saat dijeda tidak berlaku lagi
        clock.paused = None
    win.cur = st['times'][k]
    win.refresh()
    if WINDOWS:
        windows.lompat(name, target)
        return

    def run():
        try:
            path = str(prop(name, 'Metadata').get('mpris:trackid') or '')
            if GLib.Variant.is_object_path(path) and not path.endswith('/NoTrack'):
                args = 'SetPosition', GLib.Variant('(ox)', (path, round(target * 1e6)))
            else:       # tanpa id lagu hanya bisa maju atau mundur dari posisi sekarang
                args = 'Seek', GLib.Variant('(x)', (round(target * 1e6) - prop(name, 'Position'),))
            call(name, '/org/mpris/MediaPlayer2', 'org.mpris.MediaPlayer2.Player', *args, '()')
        except GLib.Error as e:
            print('MPRIS:', e.message, file=sys.stderr)

    threading.Thread(target=run, daemon=True).start()


def read_track(name, md):
    """Metadata MPRIS yang bisa tidak lengkap atau salah jenis, menjadi Track."""
    if not isinstance(md, dict):
        md = {}

    def text(k):
        v = md.get(k)
        return ', '.join(str(x) for x in v if x) if isinstance(v, (list, tuple)) else str(v or '')

    try:
        dur = max(0, round(float(md.get('mpris:length') or 0) / 1e6))
    except (TypeError, ValueError, OverflowError):
        dur = 0
    url = text('xesam:url')
    return Track(player_id(name), text('xesam:artist'),
                 text('xesam:title') or sumber.dari_nama_file(url), text('xesam:album'), dur, url,
                 bool(md.get('susur:video') or sumber.VIDEO.search(url)))


def start_fetch(settle):
    st['turn'] += 1
    t = st['track']
    choice = lagu.pilihan(t.artist, t.title, t.dur)
    st['shift'] = choice['geser']
    threading.Thread(target=fetch, args=(st['turn'], st['key'], t, settle, choice), daemon=True).start()


def update(info, pos, when):
    old = st['track']
    status = info[1] if info else ''
    if st['player'] != (info and info[0]):
        st['player'] = info and info[0]
        lock_changed()
    new = read_track(info[0], info[2]) if info else None
    if new and not new.title:       # belum ada lagu, misalnya sedang dimuat
        st['blank'] = st['blank'] or time.monotonic()
        same = old and old.pid == new.pid
        # di antara dua lagu judulnya bisa kosong sekejap; yang lama dipertahankan supaya notch tidak berkedip
        new = old if same and (status != 'Playing' or time.monotonic() - st['blank'] < GAP) else None
        pos = None
    else:
        st['blank'] = 0.0
    # durasi dari VLC terus berubah sedikit selama lagu berjalan
    if new and old and (new.pid, new.artist, new.title, new.url) == (old.pid, old.artist, old.title, old.url) \
            and abs(new.dur - old.dur) <= 2:
        new = old
    if new != old:
        clock.reset()
        clock.paused = None
    elif status != st['status']:
        if st['status'] == 'Playing':
            clock.pause(time.monotonic())
        clock.reset()
    st['status'] = status
    if new != old:
        key = new and hashlib.md5(f'{new.artist}|{new.title}|{new.dur}'.encode()).hexdigest()
        st.update(key=key, track=new, artist=new.artist if new else '', title=new.title if new else '',
                  times=[], texts=[], romaji=[], words=[], got=None, idx=-1, missing='', loading=bool(new),
                  # di antara dua lagu dari pemutar yang sama notch tidak perlu hilang dulu
                  searching=bool(new and old and new.pid == old.pid and win.get_visible()))
        if new:
            start_fetch(new.pid != 'limusic')
        else:
            st['turn'] += 1     # hentikan pencarian yang masih berjalan
        song.forget()
    if status == 'Playing' and pos is not None:
        clock.feed(pos, when)
    win.refresh()
    return False


GAP = 0.7       # berhenti sesingkat ini dianggap jeda di antara dua lagu (detik)
BRIEF = 6       # lama kabar lirik tidak ditemukan (detik)


def worth_showing():
    """Limusic selalu tampil. Pemutar lain juga dipakai untuk video, jadi hanya kalau ada liriknya
    dan posisinya diketahui, atau untuk mengabarkan bahwa liriknya tidak ada."""
    if not st['track']:
        return False
    if st['track'].pid == 'limusic' or st['searching']:
        return True
    if st['missing']:
        return cfg.no_lyrics == 'always' or (cfg.no_lyrics == 'brief'
                                             and time.monotonic() - st['missing_at'] < BRIEF)
    stuck = clock.last == 0 and time.monotonic() - clock.seen > 4
    return bool(st['texts']) and clock.base is not None and not stuck


class Cinnamon:
    """Letak kursor, tombol Ctrl, daerah layar tanpa panel, dan layar penuh di Cinnamon Wayland, ditanyakan lewat D-Bus.
    Di Wayland aplikasi biasa tidak diberi tahu."""
    POINTER = 'global.get_pointer()'
    SCREENS = ('Main.layoutManager.monitors.map((m, i) => { let a = global.workspace_manager'
               '.get_active_workspace().get_work_area_for_monitor(i);'
               ' return [m.x, m.y, m.width, m.height, a.x, a.y, a.width, a.height,'
               ' global.display.get_monitor_in_fullscreen(i)]; })')

    def __init__(self, changed):
        """changed(): dipanggil kalau letak panel atau layarnya berubah."""
        self.changed, self.waiting, self.screens_at = changed, False, 0.0
        self.pointer, self.areas = None, []     # (x, y, tombol yang ditekan), [(layar, daerah tanpa panel, layar menurut Cinnamon)]
        self.filled = set()         # letak layar yang sedang dipakai aplikasi layar penuh

    def ask(self):
        if not self.waiting:        # jawaban sebelumnya ditunggu dulu
            self.waiting, now = True, time.monotonic()
            screens = not self.areas or now - self.screens_at > 1       # letak panel jarang berubah
            if screens:
                self.screens_at = now
            code = f'[{self.POINTER}, {self.SCREENS if screens else "null"}]'
            bus.call('org.Cinnamon', '/org/Cinnamon', 'org.Cinnamon', 'Eval', GLib.Variant('(s)', (code,)),
                     GLib.VariantType('(bs)'), Gio.DBusCallFlags.NO_AUTO_START, 1000, None, self.answer)

    def answer(self, _, result):
        self.waiting = False
        try:
            ok, text = bus.call_finish(result).unpack()
            (x, y, mods), screens = json.loads(text) if ok else ((0, 0, 0), [])
        except (GLib.Error, ValueError, TypeError):
            self.pointer = None
            return
        if screens is not None:
            self.measure(screens)
        self.pointer = None
        for full, _, (mx, my, mw, mh) in self.areas:
            if mx <= x < mx + mw and my <= y < my + mh:
                k = full.width / mw
                self.pointer = full.x + (x - mx) * k, full.y + (y - my) * k, mods

    def measure(self, screens):
        """Cinnamon menghitung dalam piksel layar, GTK dalam piksel yang sudah dibagi skala."""
        display = Gdk.Display.get_default()
        mine = sorted((display.get_monitor(i).get_geometry() for i in range(display.get_n_monitors())),
                      key=lambda g: (g.x, g.y))
        areas, self.filled = [], set()
        for full, (mx, my, mw, mh, ax, ay, aw, ah, filled) in zip(mine, sorted(screens)):
            k = full.width / mw
            if filled:
                self.filled.add((full.x, full.y))
            free = Gdk.Rectangle()
            free.x, free.y = round(full.x + (ax - mx) * k), round(full.y + (ay - my) * k)
            free.width, free.height = round(aw * k), round(ah * k)
            areas.append((full, free, (mx, my, mw, mh)))
        numbers = [[(r.x, r.y, r.width, r.height) for r in area[:2]] for area in areas]
        if numbers != [[(r.x, r.y, r.width, r.height) for r in area[:2]] for area in self.areas]:
            self.areas = areas
            self.changed()

    def free(self, full):
        """Daerah tanpa panel di layar itu."""
        return next((free for g, free, _ in self.areas if (g.x, g.y) == (full.x, full.y)), full)


def bersinggungan(a, b):
    """Apakah dua kotak (x, y, lebar, tinggi) bertumpuk? Sedikit di tepi belum dihitung."""
    return (min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]) > 8
            and min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]) > 8)


class Notch(Gtk.Window):
    EDGE = 12       # lebar daerah tarik di tepi, saat mode atur
    CURSORS = {'l': 'ew-resize', 'r': 'ew-resize', 'b': 'ns-resize', 't': 'ns-resize',
               'lb': 'nesw-resize', 'rb': 'nwse-resize', 'lt': 'nwse-resize',
               'rt': 'nesw-resize', 'pin': 'pointer', 'gear': 'pointer', '': 'default',
               'hide': 'pointer', 'show': 'pointer', 'close': 'pointer', 'done': 'pointer',
               'Previous': 'pointer', 'PlayPause': 'pointer', 'Next': 'pointer'}
    TAB = 48, 14    # panjang dan tebal pegangan saat notch disembunyikan
    SMALLEST = 0.6  # pengecilan terjauh untuk baris panjang
    SNAP, PULL = 24, 60     # jarak ke tepi untuk menempel, dan tarikan untuk melepasnya
    TOUCH = 8       # jarak notch ke tepi yang sudah dianggap menyentuh
    SWAY, REST = 18, 2.0    # judul panjang: piksel per detik, dan lama berhenti di tiap ujung
    THIN = 60       # tinggi terkecil yang diingat untuk sisi kiri dan kanan
    FADE = 0.22     # lama memudar (detik)
    PELAN = 0.026   # jarak antar gambar isian dan visualizer: kira-kira 30 kali per detik, di layar secepat apa pun

    def __init__(self):
        super().__init__(type=Gtk.WindowType.TOPLEVEL if WAYLAND else Gtk.WindowType.POPUP)   # POPUP: tampil di atas panel
        if WAYLAND:
            GtkLayerShell.init_for_window(self)
            GtkLayerShell.set_namespace(self, 'susur')
        self.wide, self.monitor = False, None       # lihat attach()
        self.desktop = Cinnamon(self.place) if WAYLAND and 'Cinnamon' in os.environ.get('XDG_CURRENT_DESKTOP', '') else None
        self.set_title('susur')
        self.set_default_size(cfg.width, cfg.height)
        self.set_app_paintable(True)
        self.set_accept_focus(False)
        vis = self.get_screen().get_rgba_visual()
        if vis:
            self.set_visual(vis)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK |
                        Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.SCROLL_MASK)
        self.connect('draw', self.on_draw)
        self.connect('realize', lambda w: w.clickable(False))
        self.connect('button-press-event', self.on_press)
        self.connect('button-release-event', self.on_release)
        self.connect('motion-notify-event', self.on_motion)
        self.connect('scroll-event', self.on_scroll)
        self.cur, self.alpha = 0.0, 1.0
        self.goal, self.fade_from, self.fade_at = 1.0, 1.0, 0.0
        self.hidden = False         # lihat blocked()
        self.windows = None         # daftar jendela, baru dimuat kalau diperlukan
        self.edit, self.drag, self.cursor = False, None, None
        self.arrange = False        # mode atur tanpa Ctrl, lihat set_arrange()
        self.pressed = None         # tombol yang sedang ditekan: (tombol, x, y)
        self.inside, self.done = False, {}      # done: kapan tiap pekerjaan terakhir dilakukan, lihat due()
        self.unsaved, self.save_timer = {}, 0
        self.grabbed = False
        self.seat = Gdk.Display.get_default().get_default_seat()
        self.pointer = self.seat.get_pointer()
        self.root = None if WAYLAND else self.get_screen().get_root_window()
        self.box = 0, 0, cfg.width, cfg.height
        # tanpa hinting, huruf bisa bergerak di sela piksel dan tidak bergetar saat bergeser
        opts = cairo.FontOptions()
        opts.set_hint_style(cairo.HINT_STYLE_NONE)
        opts.set_hint_metrics(cairo.HINT_METRICS_OFF)
        self.pango = self.create_pango_context()
        PangoCairo.context_set_font_options(self.pango, opts)
        self.pango.set_round_glyph_positions(False)
        self.now = self.prev = 0.0
        self.moving, self.canvas = False, None
        self.layouts, self.drawn, self.fill = {}, None, 0
        self.marks = {}         # letak akhir tiap kata di barisnya, lihat progress()
        self.played = 0.0       # terakhir kali ada yang perlu ditampilkan
        self.head, self.head_at = None, 0.0     # judul yang tampil, dan sejak kapan
        self.bars, self.levels = (), []     # visualizer: tinggi batang (piksel), dan kuat tiap pita (0 sampai 1)
        self.swaying, self.swayed = [], None    # [(kelebihan lebar, y, tinggi)] tulisan judul yang bergeser
        self.napping = 0            # timer pengganti tick() selama tidak ada yang bergerak, lihat resting()
        self.place()
        self.add_tick_callback(self.tick)     # mengikuti refresh layar

    def clickable(self, on):
        """on: notch menerima klik. Kalau tidak, semua klik tembus ke jendela di bawahnya."""
        if WINDOWS:
            windows.tembus(windows.jendela(self.get_title()), not on)
        elif WAYLAND:
            self.place()
        else:
            # di XWayland kursor di atas jendela yang tembus klik tidak diketahui, jadi pegangannya selalu bisa diklik
            self.input_shape_combine_region(None if on or XWAYLAND and cfg.collapsed else cairo.Region())

    def area(self, over_panel=None):
        """(layar, daerah yang boleh ditempati) di layar tempat notch berada. Daerahnya tanpa panel, kecuali over_panel;
        kalau tidak disebut, menurut pengaturan."""
        m = self.monitor if WAYLAND and self.drag else Gdk.Display.get_default().get_monitor_at_point(
            cfg.x + cfg.width // 2, cfg.y + cfg.height // 2)
        full = m.get_geometry()
        if cfg.over_panel if over_panel is None else over_panel:
            return full, full
        return full, self.desktop.free(full) if self.desktop else m.get_workarea()

    def place(self):
        """Tempatkan notch. Di sisi atas ia menutupi panel; di sisi lain ia menghindarinya, kecuali cfg.over_panel."""
        self.x, self.y = cfg.x, cfg.y
        if cfg.edge != 'free':
            full, free = self.area()
            if cfg.edge in TEGAK:
                self.x = full.x if cfg.edge == 'left' else full.x + full.width - cfg.width
                self.y = max(free.y, min(free.y + free.height - cfg.height, cfg.y))
            else:
                self.x = max(full.x, min(full.x + full.width - cfg.width, cfg.x))
                self.y = full.y if cfg.edge == 'top' else free.y + free.height - cfg.height
        old, self.box = self.box, (self.x, self.y, cfg.width, cfg.height)       # letak jendela sebenarnya
        if cfg.collapsed:
            long, thick = self.TAB
            w, h = (thick, long) if cfg.edge in TEGAK else (long, thick)
            x, y = self.x + (cfg.width - w) // 2, self.y + (cfg.height - h) // 2
            self.box = {'left': self.x, 'right': self.x + cfg.width - w}.get(cfg.edge, x), \
                {'top': self.y, 'bottom': self.y + cfg.height - h}.get(cfg.edge, y), w, h
        if WAYLAND:
            self.attach(old)
            return
        self.resize(*self.box[2:])
        self.move(*self.box[:2])
        if XWAYLAND and self.get_realized():
            self.clickable(self.edit)

    def attach(self, old):
        """place() untuk Wayland. Saat diatur, jendelanya selebar layar dan notch digambar di dalamnya:
        letak kursor hanya diketahui di dalam jendela, jadi jendelanya tidak boleh ikut bergerak saat ditarik."""
        monitor = self.monitor if self.drag else Gdk.Display.get_default().get_monitor_at_point(
            self.box[0] + self.box[2] // 2, self.box[1] + self.box[3] // 2)
        if monitor != self.monitor:
            self.monitor = monitor
            GtkLayerShell.set_monitor(self, monitor)
        full, (x, y, w, h) = monitor.get_geometry(), self.box
        if self.wide:
            self.repaint(*[a - b for a, b in zip(old[:2], self.box)], *old[2:])
            self.repaint()
        self.wide, low = self.edit, cfg.edge == 'bottom'
        side = GtkLayerShell.Edge
        for edge, on, gap in ((side.LEFT, True, x - full.x), (side.RIGHT, self.wide, 0),
                              (side.TOP, self.wide or not low, y - full.y), (side.BOTTOM, self.wide or low, 0)):
            GtkLayerShell.set_anchor(self, edge, on)
            GtkLayerShell.set_margin(self, edge, 0 if self.wide else gap)
        # -1: menutupi panel. Di bawah notch menghindarinya, dan hanya desktopnya yang tahu letak panel
        GtkLayerShell.set_exclusive_zone(self, 0 if low and not self.wide and not cfg.over_panel else -1)
        # pin dilepas: di bawah semua jendela, jadi hilang sendiri saat tertutup
        # TOP: di bawah aplikasi layar penuh, tetapi di atas jendela lain; Cinnamon bisa ditanyai, lihat fullscreen()
        layer = GtkLayerShell.Layer
        layer = (layer.BOTTOM if not cfg.pinned and not self.edit else
                 layer.TOP if cfg.hide_fullscreen and not self.desktop and not self.edit else layer.OVERLAY)
        old_layer = GtkLayerShell.get_layer(self)
        GtkLayerShell.set_layer(self, layer)
        if layer > old_layer and self.get_visible() and not self.edit:
            # yang tertutup tidak diberi giliran menggambar, jadi tidak akan naik sendiri; dipasang ulang
            self.hide()
            self.show()
        self.set_size_request(*(-1, -1) if self.wide else (w, h))
        self.resize(*(1, 1) if self.wide else (w, h))
        rect = (x - full.x, y - full.y, w, h) if self.wide else (0, 0, w, h)
        self.input_shape_combine_region(cairo.Region(cairo.RectangleInt(*rect))
                                        if self.edit or cfg.collapsed else cairo.Region())

    def shift(self):
        """Letak notch di dalam jendelanya."""
        if not self.wide:
            return 0, 0
        full = self.monitor.get_geometry()
        return self.box[0] - full.x, self.box[1] - full.y

    def repaint(self, x=0, y=0, w=None, h=None):
        """Gambar ulang satu bagian notch, atau semuanya."""
        dx, dy = self.shift()
        self.queue_draw_area(x + dx, y + dy, w or self.box[2], h or self.box[3])

    def where(self, e):
        """Letak kursor: (x, y di layar, x, y di notch)."""
        if not WAYLAND:
            return e.x_root, e.y_root, e.x, e.y
        dx, dy = self.shift()
        return self.box[0] + e.x - dx, self.box[1] + e.y - dy, e.x - dx, e.y - dy

    def remember(self):
        """Catat ukuran dan posisi untuk sisi yang sekarang."""
        now = [cfg.width, cfg.height, self.x, self.y]
        if sides.get(cfg.edge) != now:
            sides[cfg.edge] = now
            save_sides()

    def dock(self, edge, at=None):
        """Pindah ke sisi lain dengan ukuran terakhir di sana.
        at: (kursor x, y, letak kursor di dalam notch 0..1) saat ditarik dengan mouse."""
        full, free = self.area()
        old = cfg.width, cfg.height, self.x, self.y
        twin = {'left': 'right', 'right': 'left', 'top': 'bottom', 'bottom': 'top'}.get(edge)
        # di kiri dan kanan, ukuran setipis notch atas tidak dipakai lagi: hampir tidak terbaca di sana
        known = {k: v for k, v in sides.items() if k not in TEGAK or v[1] >= self.THIN}
        if edge in known:
            w, h, x, y = sides[edge]
        else:
            if edge == 'free':
                w, h = old[:2]
            elif twin in known:
                w, h = sides[twin][:2]
            else:
                w, h = (260, 400) if edge in TEGAK else (SETTINGS['width'][0], SETTINGS['height'][0])
            x = old[2] + (old[0] - w) // 2
            y = free.y + (free.height - h) // 2 if edge in TEGAK else old[3]
            if edge == 'free' and not at:       # geser sedikit supaya terlihat sudah lepas
                x += {'left': 40, 'right': -40}.get(cfg.edge, 0)
                y += {'top': 40, 'bottom': -40}.get(cfg.edge, 0)
        if at:
            px, py, fx, fy = at
            x, y = round(px - w * fx), round(py - h * fy)
            if edge == 'free':      # beri jarak dari tepi, supaya tidak langsung menempel lagi
                x = max(full.x + 30, min(full.x + full.width - w - 30, x))
                y = max(full.y + 30, min(free.y + free.height - h - 30, y))
        new = {'edge': edge, 'width': max(w, math.ceil(cfg.padding * 2) + 40), 'height': h,
               'x': x, 'y': y}
        change(**new)
        self.save_later(new)

    def near(self, px, py):
        """Sisi layar yang sedang didekati kursor, atau None."""
        full, free = self.area()
        gaps = {'top': py - full.y, 'bottom': free.y + free.height - py,
                'left': px - full.x, 'right': full.x + full.width - 1 - px}
        edge = min(gaps, key=gaps.get)
        return edge if gaps[edge] <= self.SNAP else None

    def touching(self, x, y):
        """Sisi layar yang disentuh notch bebas di x, y, atau None."""
        full, free = self.area()
        gaps = {}
        if cfg.width < full.width * 0.8:        # yang hampir selebar layar selalu dekat ke tepi
            gaps['left'], gaps['right'] = x - full.x, full.x + full.width - x - cfg.width
        if cfg.height < free.height * 0.8:
            gaps['top'], gaps['bottom'] = y - full.y, free.y + free.height - y - cfg.height
        edge = min(gaps, key=gaps.get, default=None)
        return edge if edge and gaps[edge] <= self.TOUCH else None

    def reconfigure(self):
        if cfg.collapsed:       # pegangannya tidak bisa diatur
            self.arrange = False
        self.layouts.clear()
        self.marks.clear()
        self.drawn = None
        self.place()
        self.repaint()

    def refresh(self):
        playing = cfg.always_show or st['status'] == 'Playing' and worth_showing()
        now = time.monotonic()
        if playing:
            self.played = now
        elif not self.arrange and st['track'] and st['status'] != 'Playing' and now - self.played < GAP:
            return      # mungkin hanya berganti lagu
        shown = playing or self.arrange
        if shown and not self.get_visible():
            self.hidden = self.blocked()
            if self.hidden:     # jangan sampai terlihat sekejap di atas film
                self.goal = self.fade_from = self.alpha = 0.0
            self.show()
            self.place()
            if WINDOWS:     # GTK bisa mengatur ulang gaya jendela saat ditampilkan
                self.clickable(self.edit)
        elif not shown and self.get_visible() and not self.edit:   # Ctrl ditahan: bisa dilanjutkan
            self.set_edit(False)
            self.hide()
        self.wake()

    # ---------- mode atur (Ctrl, atau set_arrange) ----------
    def grab(self):
        """Ambil alih mouse. Tanpa ini klik di daerah panel ditangkap Cinnamon,
        walaupun notch tergambar di atas panel."""
        if WINDOWS or WAYLAND:
            return
        self.grabbed = self.seat.grab(self.get_window(), Gdk.SeatCapabilities.ALL_POINTING, True,
                                      None, None, None) == Gdk.GrabStatus.SUCCESS

    def set_arrange(self, on):
        """Mode atur yang tetap menyala tanpa Ctrl sampai dimatikan. Selama itu notch selalu tampil."""
        self.arrange = on
        if on and cfg.collapsed:
            change(collapsed=False)
            self.save_later({'collapsed': False})
        self.refresh()      # setelah dimatikan, tick() yang mengakhiri mode aturnya
        icon.sync()
        if settings:
            settings.sync()

    def set_edit(self, on, grab=False):
        """grab: mouse sedang dipakai di notch. Selain itu dilepas, supaya jendela lain tetap bisa diklik."""
        if grab and not self.grabbed:     # bisa gagal kalau program lain sedang memegang mouse
            self.grab()
        elif not grab and self.grabbed:
            self.seat.ungrab()
            self.grabbed = False
        if on == self.edit:
            return
        self.edit = on
        if not on:
            self.drag = self.pressed = None
        self.clickable(on)
        if not on:
            GLib.idle_add(self.refresh)     # mungkin lagunya tadi dijeda dari sini

    def covered(self):
        """Pin dilepas: apakah ada jendela yang menempati daerah notch?"""
        if cfg.pinned or WAYLAND:       # di Wayland diatur desktopnya, lihat attach()
            return False
        if WINDOWS:
            return windows.tertutup(windows.jendela(self.get_title()), self.box, self.get_scale_factor())
        return any(bersinggungan(kotak, self.box) for _, kotak in self.others())

    def fullscreen(self):
        """Apakah ada aplikasi layar penuh di layar tempat notch berada, tanpa jendela biasa di atasnya?"""
        if not cfg.hide_fullscreen or XWAYLAND:     # lewat XWayland, jendela aplikasi Wayland tidak terlihat
            return False
        if WINDOWS:
            return windows.layar_penuh(windows.jendela(self.get_title()), self.box, self.get_scale_factor())
        full = self.area()[0]
        if WAYLAND:     # selain di Cinnamon diatur desktopnya, lihat attach()
            return bool(self.desktop) and (full.x, full.y) in self.desktop.filled
        k = self.get_scale_factor()
        layar = X, Y, W, H = full.x * k, full.y * k, full.width * k, full.height * k
        for w, kotak in self.others():
            if w.get_window_type() != Wnck.WindowType.NORMAL or not bersinggungan(kotak, layar):
                continue
            x, y, ww, wh = kotak
            # sebagian game hanya memakai jendela tanpa bingkai sebesar layar
            if w.is_fullscreen() or (x <= X and y <= Y and x + ww >= X + W and y + wh >= Y + H and not w.is_maximized()):
                return True
            if not w.is_above():
                return False
        return False

    def blocked(self):
        """Notch sedang tidak boleh terlihat: tertutup jendela, atau ada aplikasi layar penuh."""
        return self.covered() or self.fullscreen()

    def others(self):
        """Jendela lain yang terlihat di X11, dari yang paling atas: (jendela, letaknya)."""
        if not Wnck:
            return
        if not self.windows:
            self.windows = Wnck.Screen.get_default()
        space = self.windows.get_active_workspace()
        for w in reversed(self.windows.get_windows_stacked()):
            if not (w.get_window_type() in (Wnck.WindowType.DESKTOP, Wnck.WindowType.DOCK)
                    or w.is_minimized() or w.is_below()
                    or space and not w.is_visible_on_workspace(space)):
                yield w, w.get_geometry()

    @property
    def button_scale(self):
        """Ukuran tombol mode atur: penuh mulai tinggi 60, mengecil sampai 3/4 pada notch yang lebih pendek."""
        return min(1, max(0.75, cfg.height / 60), (cfg.height / 2 - 1) / 11)

    def buttons(self):
        """Tombol mode atur: {nama: (pusat x, baris)}. Pada notch sempit sembunyi dan tutup turun
        ke baris kedua, atau hanya ada di pengaturan kalau baris itu tidak muat.
        Tanpa Ctrl, tombol selesai selalu ada di pojok dan tombol tutup tidak ada, supaya tidak tertukar."""
        k = self.button_scale
        w = cfg.width / k       # dihitung dalam ukuran penuh, lalu dikecilkan bersama jaraknya
        player = cfg.width >= 190       # pada notch sempit, tulisannya lebih perlu tempat
        out = {'pin': (w - 26, 0), 'gear': (w - 54, 0)}
        if w >= (224 if player else 136):
            out.update(hide=(w - 82, 0), close=(w - 110, 0))
        elif cfg.height >= 62:
            out.update(hide=(w - 54, 1), close=(w - 26, 1))
        if self.arrange:
            out['done'] = out.pop('pin')
            if 'close' in out:
                out['pin'] = out.pop('close')
        if player:
            out.update(Previous=(26, 0), PlayPause=(54, 0), Next=(82, 0))
        return {name: (x * k, row) for name, (x, row) in out.items()}

    def zone(self, x, y):
        if cfg.collapsed:
            return 'show'
        low = y >= cfg.height - min(self.EDGE, cfg.height // 4) and cfg.edge != 'bottom'
        if not low or cfg.height >= 40:     # pada notch pendek, tombol jangan menutupi tepi bawah
            k = self.button_scale
            for name, (bx, row) in self.buttons().items():
                if abs(x - bx) <= 14 * k and row * 28 * k <= y < (row + 1) * 28 * k:
                    return name
        # sisi yang menempel ke layar tidak bisa ditarik
        side = ('l' if x < self.EDGE and cfg.edge != 'left' else
                'r' if x >= cfg.width - self.EDGE and cfg.edge != 'right' else '')
        if low:
            return side + 'b'
        return side + ('t' if y < min(8, cfg.height // 4) and cfg.edge != 'top' else '')

    def on_press(self, _, e):
        if e.type != Gdk.EventType.BUTTON_PRESS or e.button != 1:
            return True
        px, py, x, y = self.where(e)
        z = self.zone(x, y)
        if z == 'show' or z in self.buttons():      # baru dijalankan saat dilepas; kalau ditarik, notch yang bergeser
            self.pressed = z, px, py
        elif z or cfg.movable or self.arrange:
            self.hold(z, e)
        return True

    def push(self, z, when):
        if z == 'pin':
            change(pinned=not cfg.pinned)
            self.save_later({'pinned': cfg.pinned})
        elif z == 'gear':
            self.set_edit(False)        # lepaskan mouse untuk jendela pengaturan
            open_settings(when)
        elif z in ('hide', 'show'):
            change(collapsed=z == 'hide')
            self.save_later({'collapsed': cfg.collapsed})
        elif z == 'close':
            close_notch()
        elif z == 'done':
            self.set_arrange(False)
        else:
            control(z)

    def hold(self, z, e):
        self.remember()
        self.drag = z, *self.where(e)[:2], self.x, self.y, cfg.width, cfg.height

    def on_motion(self, _, e):
        mx, my, nx, ny = self.where(e)
        if self.pressed:
            _, x0, y0 = self.pressed
            if (cfg.movable or self.arrange) and not cfg.collapsed and max(abs(mx - x0), abs(my - y0)) > 6:
                self.pressed = None
                self.hold('', e)
            return True
        if not self.drag:
            z = self.zone(nx, ny)
            if z != self.cursor:
                self.cursor = z
                self.get_window().set_cursor(
                    Gdk.Cursor.new_from_name(self.get_display(), 'move' if not z and (cfg.movable or self.arrange)
                                             else self.CURSORS[z]))
            return True
        z, x0, y0, x, y, w, h = self.drag
        dx, dy = round(mx - x0), round(my - y0)
        least = max(120, math.ceil(cfg.padding * 2) + 40)
        new = {}
        if not z:
            px, py = round(mx), round(my)
            edge, near = cfg.edge, self.near(px, py)
            pull = {'top': dy, 'bottom': -dy, 'left': dx, 'right': -dx}.get(edge, 0)
            # seberapa jauh notch didorong melewati ujung sisi yang ditempelinya
            full, free = self.area()
            past = {'left': full.x - x - dx, 'right': x + dx + w - full.x - full.width,
                    'top': free.y - y - dy, 'bottom': y + dy + h - free.y - free.height}
            if edge == 'free':
                edge = near or self.touching(x + dx, y + dy) or edge
            elif pull > self.PULL:
                edge = near if near != edge and near else 'free'
            elif near and near != edge and past[near] > 4:
                edge = near     # disusuri sampai lewat pojok: pindah ke sisi sebelahnya
            if edge != cfg.edge:
                # titik yang dipegang sejak awal, supaya notch tidak tertinggal dari kursor
                at = [min(1, max(0, (x0 - x) / w)), min(1, max(0, (y0 - y) / h))]
                self.dock(edge, (px, py, *at))
                # tarikan berikutnya dihitung dari keadaan yang baru
                self.drag = z, mx, my, cfg.x, cfg.y, cfg.width, cfg.height
                return True
            if WAYLAND:     # jendelanya hanya selebar layar yang ini
                new['x'] = max(full.x, min(full.x + full.width - w, x + dx))
                new['y'] = max(full.y, min(full.y + full.height - h, y + dy))
            else:           # sebagian notch selalu tersisa di layar
                new['x'] = min(self.root.get_width() - 40, max(40 - w, x + dx))
                new['y'] = min(self.root.get_height() - 40, max(0, y + dy))
        if 'r' in z:
            new['width'] = min(10000, max(least, w + dx))
        if 'l' in z:
            new['width'] = min(10000, max(least, w - dx))
            new['x'] = x + w - new['width']
        if 'b' in z:
            new['height'] = min(10000, max(20, h + dy))
        if 't' in z:
            new['height'] = min(y + h, max(20, h - dy))
            new['y'] = y + h - new['height']
        change(**new)
        self.save_later(new)
        return True

    def on_release(self, _, e):
        if e.button == 1:
            pressed, self.pressed, self.drag = self.pressed, None, None
            if pressed and self.zone(*self.where(e)[2:]) == pressed[0]:
                self.push(pressed[0], e.time)
        return True

    def on_scroll(self, _, e):
        step = {Gdk.ScrollDirection.UP: 1, Gdk.ScrollDirection.DOWN: -1}.get(e.direction, 0)
        size = min(60, max(8, cfg.size + step))
        if step and size != cfg.size:
            self.save_later(set_size(size))
        return True

    def save_later(self, new):
        self.unsaved.update(new)
        if self.save_timer:
            GLib.source_remove(self.save_timer)
        self.save_timer = GLib.timeout_add(500, self.save_now)

    def save_now(self):
        self.save_timer = 0
        if self.drag:       # masih ditarik
            self.save_later({})
        elif self.unsaved:
            if self.unsaved.keys() & {'x', 'y'}:       # simpan letak sebenarnya, bukan titik kursor
                new = {'x': self.x, 'y': self.y}
                change(**new)
                self.unsaved.update(new)
            save_config(self.unsaved)
            self.unsaved = {}
            self.remember()
        return False

    # ---------- gambar ----------
    def tick(self, _, frames):
        # waktu bingkai layar lebih rata daripada waktu saat fungsi ini kebetulan dipanggil
        self.step(frames.get_frame_time() / 1e6)
        if self.resting():      # pegangan yang disembunyikan harus cepat bisa diklik saat kursor datang
            self.napping = GLib.timeout_add(50 if cfg.collapsed else 100, self.nap)
            return False
        return True

    def nap(self):
        """Pengganti tick() selama tidak ada yang bergerak: hanya melihat apakah ada yang berubah."""
        if self.get_visible():
            self.step(GLib.get_monotonic_time() / 1e6)
        if self.resting():
            return True
        self.napping = 0
        self.add_tick_callback(self.tick)
        return False

    def wake(self):
        if self.napping and not self.resting():
            GLib.source_remove(self.napping)
            self.napping = 0
            self.add_tick_callback(self.tick)

    def resting(self):
        """Tidak ada yang bergerak, jadi tidak perlu mengikuti refresh layar. Jendela yang tidak tampil
        sudah diistirahatkan oleh GTK."""
        if (self.inside or self.edit or self.arrange or self.drag or self.pressed or not self.get_visible()
                or abs(self.alpha - self.goal) > 1e-6):
            return False
        if cfg.collapsed or not self.alpha:
            return True
        return not (st['status'] == 'Playing' and st['texts'] or self.bars or self.swaying
                    or self.now - st['anim'] < cfg.anim + 0.05)

    def due(self, what, every):
        """Sudah waktunya? Dihitung dengan jam, bukan jumlah bingkai, karena laju layar berbeda-beda."""
        if self.now - self.done.get(what, -9) < every:
            return False
        self.done[what] = self.now
        return True

    def step(self, now):
        """Satu langkah: baca kursor, majukan lirik, lalu gambar ulang yang berubah."""
        now = self.now = max(now, self.now)
        if WAYLAND:
            ctrl = False
            if self.desktop:
                if self.due('kursor', 0.045 if self.inside else 0.095):
                    self.desktop.ask()
                px, py, mods = self.desktop.pointer or (-1, -1, 0)
                x, y, w, h = self.box
                self.inside = self.desktop.pointer is not None and x <= px < x + w and y <= py < y + h
                ctrl = bool(mods & Gdk.ModifierType.CONTROL_MASK)
            self.set_edit(bool(self.arrange or self.drag or self.pressed and not cfg.collapsed
                               or self.inside and ctrl and not cfg.collapsed))
        elif self.due('kursor', 0.012 if self.inside else 0.045):      # bertanya ke server X itu lambat
            _, px, py, mods = self.root.get_device_position(self.pointer)
            x, y, w, h = self.box
            self.inside = x <= px < x + w and y <= py < y + h
            ctrl = windows.ctrl() if WINDOWS else bool(mods & Gdk.ModifierType.CONTROL_MASK)
            # yang sedang hilang tidak ikut mencegat klik
            used = bool(self.drag or self.pressed) or (
                self.inside and (ctrl or cfg.collapsed or self.arrange) and (self.edit or not self.hidden))
            self.set_edit(used or self.arrange, used)
        if self.due('tertutup', 0.19):
            self.hidden = self.blocked()
            if WINDOWS and cfg.over_panel and cfg.pinned:
                windows.atasi_taskbar(windows.jendela(self.get_title()))
        goal = 1.0 if self.edit else 0.0 if self.hidden else 0.7 if cfg.collapsed else cfg.hover_alpha if self.inside else 1.0
        if goal != self.goal:
            self.goal, self.fade_from, self.fade_at = goal, self.alpha, now
        self.alpha = self.fade_from + (goal - self.fade_from) * ease((now - self.fade_at) / self.FADE)
        if cfg.collapsed:       # liriknya tidak terlihat, cukup pegangannya
            if self.drawn != self.alpha:
                self.repaint()
                self.drawn = self.alpha
            return
        # selisih kecil dikejar pelan-pelan, bukan dilompati
        dt, self.prev = now - self.prev, now
        if st['status'] == 'Playing':
            target = clock.now(now) + cfg.offset + st['shift']
            err = target - (self.cur + dt)
            if abs(err) > 1 or dt > 1:
                self.cur = target
            else:
                self.cur += dt * (1 + max(-0.5, min(0.5, err * 3)))
        # baris bergeser lebih dulu, supaya sudah di tempatnya tepat saat dinyanyikan
        i = bisect.bisect_right(st['times'], self.cur + min(cfg.anim, 0.5)) - 1
        if i != st['idx']:
            st['idx'], st['anim'] = i, now
        if self.head != (st['title'], st['artist']):
            self.head, self.head_at = (st['title'], st['artist']), now
        bars = ()
        if cfg.visualizer and st['status'] == 'Playing' and st['texts'] and self.alpha:
            sound.perlu()
            bars = sound.tinggi
        # gambar ulang hanya kalau ada yang berubah
        moving = now if now - st['anim'] < cfg.anim + 0.05 else 0
        fill = round(self.progress(i) * cfg.width * 8)
        state = (i, moving, self.alpha, self.edit, st['title'], st['artist'], id(st['texts']),
                 id(st['romaji']), st['status'], st['missing'], st['loading'], bahasa.kode)
        if state != self.drawn:
            self.repaint()
            self.drawn, self.fill = state, fill
        elif fill != self.fill and self.due('isian', self.PELAN):
            # hanya isian yang maju: cukup jalur baris aktif, dan cukup 30 kali per detik
            _, gap, mid = self.rows()
            y = int(mid - cfg.size)
            self.repaint(0, y, cfg.width, math.ceil(mid + cfg.size + gap * 1.3) - y)
            self.fill = fill
        if (bars or self.bars) and self.due('batang', self.PELAN):      # cukup 30 kali per detik, dihaluskan di antara data yang masuk
            old = self.levels if len(self.levels) == len(bars) else [0.0] * len(bars)
            self.levels = [a + (b - a) * 0.4 for a, b in zip(old, bars)]
            bars = self.bar_heights()
            if bars != self.bars:
                self.bars = bars
                self.repaint(0, cfg.height - self.bars_room(), cfg.width, self.bars_room())
        if self.swaying and self.alpha:
            swayed = [round(self.sway(over) * 2) for over, _, _ in self.swaying]    # cukup per setengah piksel
            if swayed != self.swayed:
                self.swayed = swayed
                for _, y, h in self.swaying:
                    self.repaint(0, int(y), cfg.width, math.ceil(h) + 1)
        if not moving:
            self.warm(i)

    def bars_room(self):
        """Tinggi terbesar batang visualizer: separuh notch, dan tidak lebih dari 40 piksel."""
        return int(min(40, cfg.height * 0.5))

    def bar_heights(self):
        """Tinggi tiap batang dalam piksel bulat; kira-kira satu batang tiap 7 piksel."""
        many, room = len(self.levels), self.bars_room()
        n = int((cfg.width - 2 * cfg.padding) / 7) if many else 0
        out = []
        for k in range(n):
            at = k * (many - 1) / max(1, n - 1)
            i = min(int(at), many - 2)
            out.append(max(1, round((self.levels[i] + (self.levels[i + 1] - self.levels[i]) * (at - i)) * room)))
        return tuple(out)

    def draw_bars(self, cr):
        """Batang tipis dari tepi bawah, sewarna lirik yang sudah dinyanyikan, di belakang tulisan."""
        x = round((cfg.width - 7 * len(self.bars) + 3) / 2)
        for k, h in enumerate(self.bars):
            cr.rectangle(x + 7 * k, cfg.height - h, 4, h)
        r, g, b, a = cfg.sung_color
        cr.set_source_rgba(r, g, b, a * 0.2)
        cr.set_antialias(cairo.ANTIALIAS_NONE)      # tepinya sudah pas di piksel, jadi jauh lebih murah
        cr.fill()
        cr.set_antialias(cairo.ANTIALIAS_DEFAULT)

    def rows(self):
        """Batas atas daerah lirik, tempat romaji di bawah baris aktif, dan tengah baris aktif."""
        # notch pendek: judul lalu romaji mengalah supaya baris aktif tetap muat
        huruf, top = gaya.judul(cfg.size, cfg.title_size, cfg.title_height)
        room = cfg.height - cfg.size * 1.5
        if cfg.title_size or cfg.title_height:      # yang diatur sendiri dipersempit dulu sebelum disembunyikan
            top = max(huruf * 1.35, min(top, room))
        top = round(top) if cfg.title and top <= room else 0
        roomy = cfg.height - top >= cfg.size * 2.2
        gap = cfg.size if cfg.romaji and not cfg.romaji_only and roomy and any(st['romaji']) else 0
        # jumlah barisnya genap: naik sedikit, supaya baris aktif dan berikutnya bersama-sama di tengah
        space = cfg.height - top - gap
        up = 0 if cfg.lines % 2 or not cfg.lines else max(0, min(cfg.line_height, space - cfg.size * 1.5) / 2)
        return top, gap, (top + cfg.height - gap) / 2 - up

    def pause(self, k):
        """(mulai, selesai) kalau baris k adalah jeda panjang sebelum lirik berikutnya, selain itu None. -1: sebelum lirik pertama."""
        times = st['times']
        if not cfg.countdown or not -1 <= k < len(times) - 1 or (st['texts'][k] != '♪' if k >= 0 else not self.rows()[0]):
            return None
        a, b = times[k] if k >= 0 else 0.0, times[k + 1]
        return (a, b) if b - a >= sumber.JEDA else None

    def only_romaji(self, k):
        """Baris k tampil sebagai romaji saja, tanpa tulisan aslinya."""
        return bool(k >= 0 and cfg.romaji and cfg.romaji_only and st['romaji'][k])

    def timed(self, k, roman=False):
        """Waktu per kata untuk baris k atau romajinya, atau None."""
        return st['words'][k][roman] if 0 <= k < len(st['words']) else None

    def progress(self, k, roman=None):
        """Seberapa jauh baris k sudah dinyanyikan, 0 sampai 1 dari lebarnya. roman: untuk romaji di bawahnya."""
        times = st['times']
        if not times:
            return 0.0
        pause = self.pause(k)
        if pause:       # dibulatkan, supaya notch tidak digambar ulang terus selama jeda
            return round(60 * max(0.0, min(1.0, (self.cur - pause[0]) / (pause[1] - pause[0])))) / 60
        if roman is None:
            roman = self.only_romaji(k)
        if not self.timed(k, roman):      # romaji buatan sendiri tidak punya waktu per kata, jadi ikut tulisan aslinya
            roman = False
        words = self.timed(k, roman)
        if words:
            if (k, roman) not in self.marks:
                s = st['romaji' if roman else 'texts'][k]
                lay = self.layout(s, True, 1.0, 0.8, cfg.font)[0]
                width = max(1, lay.get_size()[0])
                self.marks[k, roman] = [lay.index_to_pos(len(s[:n].encode())).x / width for _, _, n in words]
            done = 0.0
            for (a, b, _), mark in zip(words, self.marks[k, roman]):
                if self.cur < a:
                    break
                if self.cur < b:
                    return done + (mark - done) * (self.cur - a) / (b - a)
                done = mark
            return done
        a = times[k] if k >= 0 else 0
        b = times[k + 1] if k + 1 < len(times) else a + 4
        # jeda panjang: isian tidak perlu merayap sampai baris berikutnya
        return max(0.0, min(1.0, (self.cur - a) / max(0.1, min((b - a) * 0.88, 6))))

    def layout(self, s, full, size, fit, font):
        """[tata letak, lebar, tinggi, gambar siap tempel atau None]"""
        key = s, full, size, font
        if key not in self.layouts:
            if len(self.layouts) > 120:
                del self.layouts[next(iter(self.layouts))]      # yang paling lama
            room = cfg.width - 2 * cfg.padding
            lay = Pango.Layout.new(self.pango)
            lay.set_text(s, -1)
            fd = Pango.FontDescription(font + ' Bold')
            if WINDOWS:     # tanpa ini Windows bisa memilih huruf serif untuk Jepang, Mandarin, dan Korea
                cjk = ['Yu Gothic UI', 'Microsoft YaHei UI', 'Malgun Gothic']
                if not any(map(sumber.KANA.search, st['texts'])):
                    cjk[:2] = cjk[1::-1]
                fd.set_family(','.join([fd.get_family() or 'Segoe UI', *cjk]))
            fd.set_absolute_size(cfg.size * size * Pango.SCALE)
            lay.set_font_description(fd)
            if not full and lay.get_pixel_size()[0] * fit > room:
                lay.set_width(int(room / fit * Pango.SCALE))
                lay.set_ellipsize(Pango.EllipsizeMode.END)
            self.layouts[key] = [lay, *lay.get_pixel_size(), None]
        return self.layouts[key]

    def picture(self, item):
        """Teks sebagai gambar. Saat animasi skalanya berubah terus; menempel gambar jauh lebih
        ringan daripada membentuk ulang setiap huruf."""
        if not item[3]:
            lay, lw, lh, _ = item
            k = self.get_scale_factor()
            surf = cairo.ImageSurface(cairo.FORMAT_A8, (lw + 8) * k, (lh + 8) * k)
            surf.set_device_scale(k, k)
            cr = cairo.Context(surf)
            cr.translate(4, 4)
            PangoCairo.show_layout(cr, lay)
            pat = cairo.SurfacePattern(surf)
            pat.set_filter(cairo.FILTER_BILINEAR)
            pat.set_matrix(cairo.Matrix(x0=4, y0=4))
            item[3] = pat
        return item[3]

    def line(self, k):
        if self.pause(k):
            return '●  ●  ●'
        if self.only_romaji(k):
            return st['romaji'][k]
        return st['texts'][k] if k >= 0 else '♪' if self.rows()[0] else '♪ ' + st['title']

    def warm(self, i):
        """Siapkan satu gambar untuk pergantian baris berikutnya, selagi tidak ada animasi."""
        n = len(st['texts'])
        if i + 1 >= n:
            return
        want = [(self.line(i + 1), True, 1.0), (self.line(i), True, 1.0)]
        want += [(st['romaji'][k], True, 0.75) for k in (i, i + 1)
                 if cfg.romaji and not cfg.romaji_only and k >= 0 and st['romaji'][k]]
        reach = self.reach()
        want += [(self.line(k), False, 1.0) for k in range(max(-1, i - reach), min(n, i + reach + 2))]
        for s, full, size in want:
            item = self.layout(s, full, size, 0.8, cfg.font)
            if not item[3]:
                self.picture(item)
                return

    def reach(self):
        """Berapa baris yang mungkin terlihat di atas dan di bawah baris aktif."""
        reach = math.ceil((cfg.height - self.rows()[0]) / 2 / cfg.line_height) + 1 + (cfg.lines % 2 == 0 < cfg.lines)
        return min(reach, cfg.lines // 2 + 1) if cfg.lines else reach

    def sway(self, over):
        """Geseran judul sekarang: diam, pelan-pelan ke ujung, diam, lalu kembali."""
        trip = over / self.SWAY
        t = max(0.0, self.now - self.head_at) % (2 * (self.REST + trip))
        if t > self.REST + trip:
            return over * (1 - ease((t - 2 * self.REST - trip) / trip))
        return over * ease((t - self.REST) / trip)

    def text(self, cr, s, y, scale, color, alpha=1.0, prog=None, size=1.0, fit=0.8, sway=False,
             lyric=False):
        """lyric: pakai font dan perataan lirik, bukan judul. size: ukuran huruf terhadap cfg.size. fit: skala saat menghitung pemotongan.
        sway: kalau terlalu panjang, bergeser bolak-balik."""
        room = cfg.width - 2 * cfg.padding
        full = prog is not None
        sway = sway and cfg.scroll
        font, align = (cfg.font, cfg.align) if lyric else (cfg.title_font or cfg.font, cfg.title_align)
        item = self.layout(s, full or sway, size, fit, font)
        if not cfg.scroll and fit < 1:      # kecilkan agar muat; yang terlalu panjang tetap dipotong
            whole = self.layout(s, True, size, fit, font)
            shrink = room / max(1, whole[1])
            if full or shrink >= self.SMALLEST:
                item, scale = whole, min(scale, max(self.SMALLEST, shrink))
        lay, lw, lh, _ = item
        if self.moving:
            pat = self.picture(item)
            show = lambda: cr.mask(pat)
        else:
            show = lambda: PangoCairo.show_layout(cr, lay)
        x = cfg.padding + (room - lw * scale) * {'left': 0, 'right': 1}.get(align, 0.5)
        if full and lw * scale > room + 0.5:      # baris panjang bergeser mengikuti isiannya
            over = lw * scale - room
            x = cfg.padding - min(over, max(0, lw * scale * prog - room / 2))
        elif sway and lw * scale > room + 0.5:
            over = lw * scale - room
            x = cfg.padding - self.sway(over)
            self.swaying.append((over, y - lh * scale / 2, lh * scale))
        _, y1, _, y2 = cr.clip_extents()
        if y + lh * scale / 2 < y1 or y - lh * scale / 2 > y2:
            return      # di luar bagian yang digambar ulang
        cr.save()
        cr.rectangle(cfg.padding - 4, 0, room + 8, cfg.height)
        cr.clip()
        cr.translate(x, y - lh * scale / 2)
        cr.scale(scale, scale)
        cr.set_source_rgba(*color[:3], color[3] * alpha)
        show()
        if prog:
            cr.rectangle(0, 0, lw * prog, lh)
            cr.clip()
            cr.set_source_rgba(*cfg.sung_color[:3], cfg.sung_color[3] * alpha)
            cr.move_to(0, 0)
            show()
        cr.restore()

    def on_draw(self, w, cr):
        """Gambar di memori lalu tempel sekali. Menggambar huruf langsung lewat server X
        bisa puluhan milidetik per bingkai, tergantung driver."""
        k = self.get_scale_factor()
        size = self.box[2] * k, self.box[3] * k
        if not self.canvas or (self.canvas.get_width(), self.canvas.get_height()) != size:
            self.canvas = cairo.ImageSurface(cairo.FORMAT_ARGB32, *size)
            self.canvas.set_device_scale(k, k)
        cr.translate(*self.shift())
        x1, y1, x2, y2 = cr.clip_extents()
        mem = cairo.Context(self.canvas)
        mem.rectangle(x1, y1, x2 - x1, y2 - y1)
        mem.clip()
        self.paint(mem)
        self.canvas.flush()
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_surface(self.canvas)
        cr.paint()
        return True

    def paint(self, cr):
        W, H = self.box[2:]
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)
        faded = self.alpha < 1      # lapisan tambahan hanya perlu saat memudar
        if faded:
            cr.push_group()
        cr.save()
        r = min(cfg.radius, W / 2, H / 2)
        # sudut membulat hanya di seberang sisi yang menempel; searah jarum jam dari kiri atas
        for i, (x, y, cx, cy, touching) in enumerate((
                (0, 0, r, r, ('top', 'left')), (W, 0, W - r, r, ('top', 'right')),
                (W, H, W - r, H - r, ('bottom', 'right')), (0, H, r, H - r, ('bottom', 'left')))):
            if cfg.edge in touching:
                cr.line_to(x, y)
            else:
                cr.arc(cx, cy, r, (i + 2) * math.pi / 2, (i + 3) * math.pi / 2)
        cr.close_path()
        cr.set_source_rgba(*cfg.background)
        cr.fill_preserve()
        if self.edit and not cfg.collapsed:
            cr.set_source_rgba(0.62, 0.68, 0.95, 0.9)
            cr.set_line_width(3)
            cr.stroke_preserve()
        cr.clip()
        cr.save()
        if cfg.collapsed:
            cr.translate(W / 2, H / 2)
            cr.set_source_rgba(*cfg.sung_color)
            self.arrows(cr, opening=True)
        else:
            if self.bars:
                self.draw_bars(cr)
            self.content(cr)
        cr.restore()
        if self.edit and not cfg.collapsed:
            for name, (x, row) in self.buttons().items():
                self.icon(cr, name, x, row)
        cr.restore()
        if faded:
            cr.pop_group_to_source()
            cr.paint_with_alpha(self.alpha)

    def arrows(self, cr, opening):
        """Dua panah ke arah sisi yang ditempeli, atau ke arah sebaliknya untuk membuka."""
        cr.save()
        turn = {'left': 2, 'right': 0, 'bottom': 1}.get(cfg.edge, 3) + (2 if opening else 0)
        cr.rotate(turn * math.pi / 2)
        for x in (-4.5, 0.5):
            cr.move_to(x, -4)
            cr.line_to(x + 4, 0)
            cr.line_to(x, 4)
        cr.set_line_width(1.8)
        cr.stroke()
        cr.restore()

    def icon(self, cr, name, x, row):
        """Satu tombol mode atur; mengecil kalau notch pendek."""
        def triangle(x, w):
            cr.move_to(x, -4.5)
            cr.line_to(x + w, 0)
            cr.line_to(x, 4.5)
            cr.close_path()

        cr.save()
        k = self.button_scale
        cr.translate(x, min(15 * k, cfg.height / 2) + row * 28 * k)
        cr.scale(k, k)
        cr.arc(0, 0, 11, 0, 2 * math.pi)
        cr.set_source_rgba(*((0.36, 0.42, 0.85, 1) if name == 'pin' and cfg.pinned else
                             (0.16, 0.56, 0.35, 1) if name == 'done' else (0.25, 0.25, 0.3, 1)))
        cr.fill()
        cr.set_source_rgba(1, 1, 1, 1)
        if name == 'pin':
            if not cfg.pinned:
                cr.rotate(math.pi / 4)
            cr.rectangle(-2.5, -6, 5, 6)
            cr.rectangle(-4.5, 0, 9, 1.8)
            cr.rectangle(-0.6, 1.8, 1.2, 5)
        elif name == 'gear':
            cr.set_line_width(2.6)
            for n in range(8):
                a = n * math.pi / 4
                cr.move_to(4 * math.cos(a), 4 * math.sin(a))
                cr.line_to(7 * math.cos(a), 7 * math.sin(a))
            cr.stroke()
            cr.arc(0, 0, 3.7, 0, 2 * math.pi)
            cr.stroke()
        elif name == 'hide':
            self.arrows(cr, opening=False)
        elif name == 'close':
            cr.set_line_width(2)
            for y in (-4, 4):
                cr.move_to(-4, y)
                cr.line_to(4, -y)
            cr.stroke()
        elif name == 'done':
            cr.set_line_width(2)
            cr.move_to(-4.5, 0.5)
            cr.line_to(-1.5, 3.5)
            cr.line_to(4.5, -3.5)
            cr.stroke()
        elif name == 'PlayPause':
            if st['status'] == 'Playing':
                cr.rectangle(-4, -4.5, 3, 9)
                cr.rectangle(1, -4.5, 3, 9)
            else:
                triangle(-3, 7.5)
        else:
            if name == 'Previous':
                cr.scale(-1, 1)
            triangle(-4, 6)
            cr.rectangle(2.5, -4.5, 2, 9)
        cr.fill()
        cr.restore()

    def content(self, cr):
        W, H = cfg.width, cfg.height
        texts, romaji, idx = st['texts'], st['romaji'], st['idx']
        t = (self.now - st['anim']) / cfg.anim
        self.moving = bool(texts) and 0 <= t < 1
        self.swaying = []
        if not st['track']:
            self.text(cr, tr('Tidak ada lagu yang diputar'), H / 2, 0.8, cfg.title_color)
            return
        head = ' — '.join(x for x in (st['title'], st['artist']) if x)
        note = {'none': tr('Lirik tidak ditemukan'),
                'failed': tr('Layanan lirik tidak bisa dihubungi')}.get(st['missing'], '')
        if not texts and note:
            if H < cfg.size * 3:
                self.text(cr, note, H / 2, 0.8, cfg.sung_color)
            elif H < cfg.size * 5 or not st['artist']:
                self.text(cr, '♪ ' + head, H / 2 - cfg.size * 0.8, 0.9, cfg.sung_color, sway=True)
                self.text(cr, note, H / 2 + cfg.size * 0.9, 0.8, cfg.title_color)
            else:
                self.text(cr, '♪ ' + st['title'], H / 2 - cfg.size * 1.7, 1.0, cfg.sung_color, sway=True)
                self.text(cr, st['artist'], H / 2, 0.8, cfg.title_color, sway=True)
                self.text(cr, note, H / 2 + cfg.size * 1.8, 0.8, cfg.text_color)
            return
        top, gap, mid = self.rows()
        waiting = st['loading'] and top     # judulnya tetap di atas, liriknya menyusul
        if not texts and not waiting and H < cfg.size * 3:
            self.text(cr, '♪ ' + head, H / 2, 0.8, cfg.sung_color, sway=True)
            return
        if not texts and not waiting:
            self.text(cr, '♪ ' + st['title'], H / 2 - 12, 1.0, cfg.sung_color, sway=True)
            self.text(cr, st['artist'], H / 2 + 14, 0.8, cfg.title_color, sway=True)
            return
        if top:
            if cfg.title_background[3]:
                cr.rectangle(0, 0, W, top)
                cr.set_source_rgba(*cfg.title_background)
                cr.fill()
            huruf = gaya.judul(cfg.size, cfg.title_size)[0]
            self.text(cr, head, top / 2 + 2, 1.0, cfg.title_color, size=huruf / cfg.size, fit=1.0, sway=True)
            cr.rectangle(0, top, W, H - top)
            cr.clip()
        lh = min(cfg.line_height, H - top)      # notch pendek: baris berikutnya langsung menyusul
        shift = 1 - ease(t)
        # makin tinggi notch, makin banyak baris yang terlihat
        half = (H - top) / 2 / lh
        fade = min(0.45, 1 / (half + 0.9))
        reach = self.reach()
        for off in range(-reach, reach + 1):
            k = idx + off
            if not (0 <= k < len(texts) or k == -1):
                continue
            s = self.line(k)
            po = off + shift
            d = abs(po)
            alpha = max(0.0, 1.0 - fade * d)
            if cfg.lines:       # di luar jumlah baris yang diminta: memudar selagi bergeser
                alpha *= max(0.0, min(1.0, 1 + po + (cfg.lines - 1) // 2, 1 - po + cfg.lines // 2))
            y = mid + po * lh + gap * max(0.0, min(1.0, po))
            if off:     # memudar di tepi, tidak terpotong separuh huruf
                alpha *= max(0.0, min(1.0, min(y - top, H - y) / (cfg.size * 0.6)))
            if not alpha:
                continue
            scale = 1.0 - 0.2 * min(d, 1.0)
            prog = self.progress(k) if off == 0 else None
            leaving = off == -1 and shift > 0.01     # baris lama memudar, tidak langsung padam
            self.text(cr, s, y, scale, cfg.text_color, alpha * (1 - shift if leaving else 1), prog,
                      lyric=True)
            if leaving:
                self.text(cr, s, y, scale, cfg.text_color, alpha * shift, self.progress(k) if self.timed(k) else 1.0, lyric=True)
            if gap and k >= 0 and romaji[k] and d < 1:      # memudar bersama barisnya
                sung = self.progress(k, True) if off == 0 or off < 0 and self.timed(k) else float(off < 0)
                self.text(cr, romaji[k], y + (lh + gap) * 0.41 * scale, scale,
                          cfg.text_color, 1 - d, sung, size=0.75, lyric=True)


def change(**new):
    """Ganti sebagian pengaturan sekarang juga."""
    global cfg
    cfg = SimpleNamespace(**{**vars(cfg), **new})
    bahasa.pilih(cfg.language)
    reconfigure()


def reconfigure():
    global asked, sudachi_lama, countdown_lama
    win.reconfigure()
    if cfg.countdown != countdown_lama and st['got']:
        apply(st['turn'], st['got'])
    countdown_lama = cfg.countdown
    if (cfg.sources, cfg.word_timing, cfg.lyrics_folder) != asked:       # cari ulang lagu yang sekarang dengan sumber yang baru
        asked = cfg.sources, cfg.word_timing, cfg.lyrics_folder
        if st['track']:
            start_fetch(True)
    elif cfg.sudachi != sudachi_lama and st['track'] and sumber.berbahasa_jepang(''.join(st['texts'])):
        start_fetch(False)      # liriknya dari simpanan, hanya romajinya yang dibuat ulang
    sudachi_lama = cfg.sudachi
    icon.tampil(cfg.tray)
    icon.sync()
    if settings:
        settings.sync()
        if settings.bahasa != bahasa.kode:
            GLib.idle_add(retranslate)      # nanti, karena isian bahasanya sendiri ikut dibuang
    if lyrics and lyrics.bahasa != bahasa.kode:
        lyrics.destroy()
        open_lyrics()


def retranslate():
    """Buka ulang jendela pengaturan dalam bahasa yang baru, di tempat yang sama."""
    if settings and settings.bahasa != bahasa.kode:
        place, size = settings.get_position(), settings.get_size()
        settings.destroy()
        open_settings()
        settings.move(*place)
        settings.resize(*size)
    return False


def players_changed(new):
    running.clear()
    running.update(new)
    pemutar.catat(new)
    lock_changed()      # nama pemutarnya baru diketahui
    return False


def list_players():
    """[(id, nama, diikuti, bisa dihapus)] untuk jendela pengaturan."""
    out, fixed = {}, set(running)
    for pid, (name, desktop) in PEMUTAR.items():
        try:        # di Windows hanya yang sedang berjalan yang didaftar
            installed = not WINDOWS and bool(Gio.DesktopAppInfo.new(desktop + '.desktop'))
        except TypeError:
            installed = False
        if installed or pid in running:
            out[pid] = name
            fixed.add(pid)
    for pid, name in sorted(running.items()):
        out.setdefault(pid, name)
    for pid, (name, _) in sorted(pemutar.ingat.items()):
        out.setdefault(pid, name)
    for p in cfg.players:
        out.setdefault(p.lower().lstrip('-'), p.lstrip('-'))
    return [(pid, name, enabled(pid, cfg.players), pid not in fixed) for pid, name in out.items()]


def follow(pid, on):
    """Isi baru untuk players setelah satu pemutar dinyalakan atau dimatikan."""
    rest = [p for p in cfg.players if p.lower().lstrip('-') != pid]
    return rest if enabled(pid, rest) == on else rest + [pid if on else '-' + pid]


def unfollow(name):
    """Dari menu tray: pemutar ini tidak diikuti lagi, sampai dinyalakan di pengaturan."""
    players = follow(player_id(name), False)
    change(players=players)
    win.save_later({'players': players})


def readable(pid, browser):
    """Di Windows, dipanggil dari utas pembaca pemutar: bolehkah judul yang diputarnya dibaca?"""
    if browser:
        pemutar.ketahuan.add(pid)
    return enabled(pid, cfg.players)


def forget(pid):
    """Hapus pemutar yang tidak berjalan dari daftar. Kalau dibuka lagi, ia muncul lagi."""
    pemutar.lupakan(pid)
    rest = [p for p in cfg.players if p.lower().lstrip('-') != pid]
    if rest != cfg.players:
        change(players=rest)
        win.save_later({'players': rest})
    elif settings:
        settings.sync()


def close_notch():
    """Berhenti sepenuhnya. Notch terbuka lagi dari menu aplikasi, atau saat masuk lagi."""
    icon.tampil(False)      # di Windows ikonnya bisa tertinggal kalau prosesnya langsung hilang
    win.set_edit(False)
    win.drag = None
    if win.save_timer:
        GLib.source_remove(win.save_timer)
        win.save_now()
    try:
        WINDOWS or call('org.freedesktop.Notifications', '/org/freedesktop/Notifications', 'org.freedesktop.Notifications',
             'Notify', GLib.Variant('(susssasa{sv}i)', (
                 'Susur', 0, tray.ikon('susur'), tr('Susur ditutup'),
                 tr('Untuk membukanya lagi, cari "Susur" di menu aplikasi.'), [], {}, 8000)), '(u)')
    except GLib.Error:      # tidak ada yang menampilkan pemberitahuan
        pass
    Gtk.main_quit()


def set_size(size):
    """Ganti ukuran huruf; jarak baris ikut menyesuaikan."""
    new = {'size': size, 'line_height': max(1, round(cfg.line_height * size / cfg.size))}
    change(**new)
    return new


def beside_notch(window):
    """Taruh jendela pengaturan atau lirik lengkap di tengah daerah layar yang tidak ditempati notch."""
    free = win.area(False)[1]
    x1, y1, x2, y2 = free.x, free.y, free.x + free.width, free.y + free.height
    x, y, w, h = win.box
    if cfg.edge == 'top':
        y1 = max(y1, y + h)
    elif cfg.edge == 'bottom':
        y2 = min(y2, y)
    elif cfg.edge == 'left':
        x1 = max(x1, x + w)
    elif cfg.edge == 'right':
        x2 = min(x2, x)
    w, h = min(window.LEBAR, x2 - x1 - 24), max(320, min(window.TINGGI, y2 - y1 - 56))    # 56: kepala jendela dan jarak
    window.set_default_size(w, h)
    window.move(x1 + (x2 - x1 - w) // 2, max(free.y, y1 + (y2 - y1 - h - 32) // 2))


def open_settings(when=0):
    """when: waktu klik; tanpa itu jendela bisa muncul di belakang jendela lain."""
    global settings

    def closed(_):
        global settings
        settings = None

    def put(k, v):
        if k == 'edge':
            win.remember()
            win.dock(v)
            return
        if k == 'arrange':      # keadaan sesaat, tidak ikut disimpan
            win.set_arrange(v)
            return
        if k == 'lock':
            set_lock(lock_target()[0] if v else None)
            return
        if k == 'autostart':
            set_autostart(v)
            return
        if k == 'size':
            new = set_size(v)
        else:
            if k == 'width':
                v = max(v, math.ceil(cfg.padding * 2) + 40)
            elif k == 'padding':
                v = min(v, (cfg.width - 40) // 2)
            new = {k: v}
            change(**new)
        win.save_later(new)

    def put_all(values):
        """Pakai banyak nilai sekaligus, tanpa saling menyesuaikan di tengah jalan."""
        new = {**vars(cfg), **values}
        if new['padding'] * 2 + 40 > new['width']:
            values = {**values, 'padding': (new['width'] - 40) // 2}
        change(**values)
        win.save_later(values)

    def reset():
        sides.clear()
        put_all({k: v for k, (v, _) in SETTINGS.items()})

    def take_style():
        return {'sisi': cfg.edge, 'isi': {k: vars(cfg)[k] for k in GAYA}}

    def use_style(preset):
        """Ukuran hanya ikut kalau arahnya sama: 360x20 dari atas tidak cocok di kanan."""
        same = (preset['sisi'] in TEGAK) == (cfg.edge in TEGAK)
        put_all({k: v for k, v in preset['isi'].items() if same or k not in ('width', 'height')})

    def use_ready(style):
        """Pakai gaya siap pakai. Pada notch pendek hurufnya tidak ikut membesar, supaya judulnya tetap muat."""
        fits = cfg.height >= style['size'] * 3.1
        put_all({k: v for k, v in style.items() if fits or k not in ('size', 'line_height')})

    if not settings:
        settings = Pengaturan(lambda: {**vars(cfg), 'arrange': win.arrange, 'autostart': mulai.nyala(),
                                       'lock': bool(st['lock']), 'lock_player': lock_target()[1]}, put, reset, take_style, use_style,
                              load_presets(), save_presets, gaya.siap({k: v for k, (v, _) in SETTINGS.items()}), use_ready,
                              list_players,
                              lambda pid, on: put('players', follow(pid, on)), lambda: sumber.urutan(cfg.sources),
                              close_notch, forget, updater, song, addons)
        settings.connect('destroy', closed)
        beside_notch(settings)
    settings.realize()
    if WINDOWS or WAYLAND:
        settings.present()
    else:
        settings.present_with_time(when or GdkX11.x11_get_server_time(settings.get_window()))


def reload_config():
    global cfg, pending
    pending = 0
    new = load_config()
    vars(new).update(win.unsaved)       # yang baru diubah dan belum tersimpan tetap dipakai
    if new != cfg:
        cfg = new
        reconfigure()
    return False


def config_changed(*_):
    """Editor bisa menulis bertahap; tunggu sampai tenang dulu."""
    global pending
    if pending:
        GLib.source_remove(pending)
    pending = GLib.timeout_add(200, reload_config)


sys.setswitchinterval(0.001)     # utas lain cepat memberi giliran ke animasi
signal.signal(signal.SIGINT, signal.SIG_DFL)
Gtk.init(None)
settings, sambutan, asked, updater, addons = None, None, (cfg.sources, cfg.word_timing, cfg.lyrics_folder), None, None
sudachi_lama, countdown_lama, lyrics = cfg.sudachi, cfg.countdown, None
win = Notch()
pending = 0


def hide_notch(on):
    change(collapsed=on)
    win.save_later({'collapsed': on})


def hide_on_fullscreen(on):
    change(hide_fullscreen=on)
    win.save_later({'hide_fullscreen': on})


def check_update():
    """Dari menu tray: hasilnya terlihat di halaman Pembaruan."""
    open_settings()
    settings.buka_pembaruan()


def open_song(when=0):
    open_settings(when)
    settings.buka('Lagu ini')


def open_lyrics(when=0):
    """Jendela berisi seluruh lirik lagu yang sedang diputar."""
    global lyrics

    def closed(w):
        global lyrics
        if lyrics is w:
            lyrics = None

    def state():
        found = bool(st['texts'])
        roman = st['romaji'] if cfg.romaji else nothing
        if cfg.romaji_only and any(roman):
            if only[:2] != [st['texts'], roman]:        # dibuat sekali saja, karena jendelanya disusun ulang kalau daftarnya baru
                only[:] = st['texts'], roman, [r or t for t, r in zip(st['texts'], roman)]
            texts, roman = only[2], nothing
        else:
            texts = st['texts']
        return {'judul': st['title'] or tr('Tidak ada lagu yang diputar'), 'artis': st['artist'], 'teks': texts, 'romaji': roman,
                'baris': line_now(), 'bisa': st['can_seek'],
                'pesan': '' if found or not st['track'] else tr('Lirik tidak ditemukan') if st['missing'] == 'none' else
                tr('Layanan lirik tidak bisa dihubungi') if st['missing'] else
                tr('Lirik lagu ini tidak dicari otomatis.') if skipped(st['track']) else
                tr('Liriknya tidak ditampilkan.') if lagu.pilihan(st['artist'], st['title'], st['track'].dur)['sembunyi'] else
                tr('Mencari lirik…')}

    nothing, only = [], [None, None, None]
    if not lyrics:
        lyrics = LirikLengkap(state, seek, song.copy, cfg.theme)
        lyrics.connect('destroy', closed)
        beside_notch(lyrics)
    lyrics.realize()
    if WINDOWS or WAYLAND or not when:
        lyrics.present()
    else:
        lyrics.present_with_time(when)


def line_now():
    """Baris yang sedang dinyanyikan, juga selama notch disembunyikan. -1: belum ada."""
    if st['status'] == 'Playing' and clock.base is not None:
        return bisect.bisect_right(st['times'], clock.now(time.monotonic()) + cfg.offset + st['shift']) - 1
    return bisect.bisect_right(st['times'], win.cur) - 1


def open_guide(when=0):
    open_settings(when)
    settings.buka('Panduan')


def set_autostart(on):
    """Milik sistem, jadi tidak ikut disimpan di config.toml."""
    try:
        mulai.atur(on)
    except OSError as e:
        print(tr('Tidak bisa mengatur pembukaan otomatis:'), e, file=sys.stderr)
    if settings:
        settings.sync()


def addon_installed():
    """Romaji atau pinyin lagu yang sekarang dibuat dengan tambahan yang baru dipasang."""
    if st['track']:
        start_fetch(False)
    if settings:        # saklar Sudachi baru muncul setelah terpasang
        settings.tambahan_terpasang()


def welcome():
    """Jendela sambutan, hanya sekali setelah dipasang."""
    global sambutan

    def closed(_):
        global sambutan
        sambutan = None

    def put(k, v):
        if k == 'autostart':
            set_autostart(v)
            return
        change(**{k: v})
        win.save_later({k: v})

    def go(page):
        open_settings(Gtk.get_current_event_time())
        settings.buka(page)

    sambutan = Sambutan(lambda: {**vars(cfg), 'autostart': mulai.nyala()}, put, go, addons)
    sambutan.connect('destroy', closed)
    sambutan.present()


icon = tray.Tray(open_settings, lambda: cfg.collapsed, hide_notch, close_notch, open_song, open_lyrics,
                 lambda: win.arrange, win.set_arrange, open_guide,
                 lambda: (*lock_target(), bool(st['lock'])), set_lock, unfollow,
                 None if XWAYLAND else (lambda: cfg.hide_fullscreen, hide_on_fullscreen),
                 check_update if DIPERBARUI else None)
icon.tampil(cfg.tray)
if WINDOWS:     # folder yang belum ada tidak bisa dipantau di sana
    os.makedirs(os.path.dirname(CONFIG), exist_ok=True)
# realpath: kalau config.toml berupa symlink, yang berubah adalah file tujuannya
monitor = Gio.File.new_for_path(os.path.realpath(CONFIG)).monitor_file(Gio.FileMonitorFlags.WATCH_MOVES, None)
monitor.connect('changed', config_changed)
win.get_screen().connect('monitors-changed', lambda *_: win.place())
if WINDOWS:
    windows.mulai(readable)
    GLib.timeout_add(300, lambda: windows.diminta() and open_settings() or True)
    if DIPERBARUI:      # dipasang saat tidak ada lagu, supaya liriknya tidak mendadak hilang
        updater = pembaruan.Pembaruan(lambda: cfg.auto_update,
                                      lambda: st['status'] != 'Playing' and not settings and not sambutan and not lyrics and not win.edit,
                                      lambda: GLib.idle_add(close_notch))
        updater.start()
        addons = pembaruan.Tambahan(lambda: GLib.idle_add(addon_installed))
else:
    bus.signal_subscribe(None, NAMA, 'OpenSettings', '/', None, Gio.DBusSignalFlags.NONE,
                         lambda *_: open_settings())
if pertama:
    GLib.idle_add(welcome)
elif BUKA_PENGATURAN:
    GLib.idle_add(open_settings)
renamed = list(dict.fromkeys(('-' if p.startswith('-') else '') + pemutar.sebutan.get(p.lower().lstrip('-'), p.lstrip('-'))
                             for p in cfg.players))
if renamed != cfg.players:      # pilihan lama untuk KDE Connect, yang masih memakai id acaknya
    cfg.players = renamed
    win.save_later({'players': renamed})
threading.Thread(target=scout, daemon=True).start()
threading.Thread(target=watch, daemon=True).start()
Gtk.main()
sys.stderr and sys.stderr.flush()
os._exit(0)     # langsung hilang dari daftar proses, tanpa menunggu utas yang masih bertanya ke pemutar atau internet
