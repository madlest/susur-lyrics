#!/usr/bin/env python3
"""Notch lirik untuk Limusic (X11). Lirik dan romaji dari Limusic, cadangannya lrclib.net.

Tahan Ctrl dengan kursor di atas notch untuk mengatur: tarik tepi kiri, kanan, atau bawah
untuk mengubah ukuran, tarik bagian lain untuk menggeser atau menempelkannya ke sisi layar, gulir untuk ukuran huruf, klik ikon pin untuk selalu di atas atau tidak,
klik ikon gear untuk semua pengaturan. Di kiri ada tombol sebelumnya, jeda, dan berikutnya.

lirik-notch.py --pengaturan membuka jendela pengaturan, juga kalau notch sudah berjalan.
"""
import bisect, hashlib, itertools, json, math, os, re, signal, sqlite3, subprocess, sys, threading, time, tomllib
import urllib.error, urllib.parse, urllib.request
from types import SimpleNamespace
import gi
gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')
gi.require_version('GdkX11', '3.0')
gi.require_version('PangoCairo', '1.0')
from gi.repository import Gtk, Gdk, GdkX11, GLib, Gio, Pango, PangoCairo
import cairo
try:
    gi.require_version('Wnck', '3.0')
    from gi.repository import Wnck
except (ImportError, ValueError):       # hanya dipakai saat pin dilepas
    Wnck = None
from pengaturan import Pengaturan

CONFIG = os.path.expanduser('~/.config/lirik-notch/config.toml')


def teks(v):
    return isinstance(v, str) and v.strip() != ''


def bulat(lo, hi):
    return lambda v: type(v) is int and lo <= v <= hi


def angka(lo, hi):      # nan dan inf ikut tertolak oleh batasnya
    return lambda v: type(v) in (int, float) and lo <= v <= hi


def saklar(v):
    return type(v) is bool


def sisi(v):
    return v in ('top', 'left', 'right', 'bottom', 'free')


def warna(v):
    return isinstance(v, list) and len(v) == 4 and all(map(angka(0, 1), v))


# nama di config.toml: (nilai bawaan, pemeriksa isi)
SETTINGS = {
    'player': ('limusic', teks),
    'edge': ('top', sisi),                  # sisi layar tempat notch menempel, free: bebas
    'x': (1095, bulat(-30000, 30000)),      # jarak dari kiri layar
    'y': (0, bulat(-30000, 30000)),         # jarak dari atas layar
    'width': (365, bulat(40, 10000)),
    'height': (128, bulat(16, 10000)),
    'font': ('M PLUS 1 Code', teks),
    'size': (15, angka(1, 500)),            # ukuran huruf baris aktif (piksel)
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
    'title': (True, saklar),                # judul lagu di bagian atas notch
    'romaji': (True, saklar),               # romaji dari Limusic di bawah baris aktif
    'romaji_only': (False, saklar),         # romaji menggantikan tulisan Jepang
    'scroll': (True, saklar),               # baris panjang bergeser; False: mengecil agar muat
    'movable': (True, saklar),              # bisa digeser dengan Ctrl + tarik
    'pinned': (True, saklar),               # False: menghilang saat tertutup jendela lain
}


# yang ikut disimpan dalam preset gaya; posisi, pin, pemutar, dan geseran waktu tidak
GAYA = ('width', 'height', 'font', 'size', 'line_height', 'padding', 'background', 'text_color',
        'sung_color', 'title_color', 'title_background', 'hover_alpha', 'anim', 'title', 'romaji',
        'romaji_only', 'scroll')
PRESETS = os.path.expanduser('~/.config/lirik-notch/presets.json')


def load_presets():
    """Tiga slot, masing-masing None atau {'nama', 'sisi', 'isi': {pengaturan gaya}}."""
    slots = [None] * 3
    try:
        with open(PRESETS, encoding='utf-8') as h:
            data = json.load(h)
        for i, p in enumerate(data[:3]):
            if p:
                slots[i] = {'nama': str(p['nama']), 'sisi': p.get('sisi', 'top'), 'isi': {
                    k: v for k, v in p['isi'].items() if k in GAYA and SETTINGS[k][1](v)}}
    except FileNotFoundError:
        pass
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        print('presets.json tidak terbaca:', e, file=sys.stderr)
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
        print('presets.json tidak bisa disimpan:', e, file=sys.stderr)


TEGAK = ('left', 'right')
SIDES = os.path.expanduser('~/.config/lirik-notch/sisi.json')


def load_sides():
    """Ukuran dan posisi terakhir di tiap sisi: {'right': [lebar, tinggi, x, y], ...}"""
    try:
        with open(SIDES, encoding='utf-8') as h:
            return {k: v for k, v in json.load(h).items() if sisi(k) and len(v) == 4 and all(
                SETTINGS[n][1](a) for n, a in zip(('width', 'height', 'x', 'y'), v))}
    except FileNotFoundError:
        return {}
    except (OSError, ValueError, TypeError, AttributeError) as e:
        print('sisi.json tidak terbaca:', e, file=sys.stderr)
        return {}


def save_sides():
    try:
        os.makedirs(os.path.dirname(SIDES), exist_ok=True)
        with open(SIDES + '.tmp', 'w', encoding='utf-8') as h:
            json.dump(sides, h)
        os.replace(SIDES + '.tmp', SIDES)
    except OSError as e:
        print('sisi.json tidak bisa disimpan:', e, file=sys.stderr)


def load_config():
    """Isi config.toml; yang tidak ada atau salah diganti nilai bawaan."""
    vals = {k: default for k, (default, _) in SETTINGS.items()}
    try:
        with open(CONFIG, 'rb') as h:
            data = tomllib.load(h)
    except FileNotFoundError:
        data = {}
    except (OSError, ValueError) as e:      # ValueError: TOML atau UTF-8 rusak
        print('config.toml tidak terbaca, memakai nilai bawaan:', e, file=sys.stderr)
        data = {}
    for k, v in data.items():
        if k not in SETTINGS:
            print(f'config.toml: {k} tidak dikenal, diabaikan', file=sys.stderr)
        elif not SETTINGS[k][1](v):
            print(f'config.toml: {k} = {v!r} salah, memakai {vals[k]!r}', file=sys.stderr)
        else:
            vals[k] = v
    if 'edge' not in data and vals['y'] != 0:   # config lama yang notch-nya tidak di tepi atas
        vals['edge'] = 'free'
    if vals['padding'] * 2 >= vals['width']:
        print('config.toml: padding tidak muat di width, keduanya memakai nilai bawaan',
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
            isi = r'''(?:"(?:\\.|[^"\\\n])*"|'[^'\n]*'|[^#\n"']*?)'''
            raw, n = re.subn(rf'(?m)^(\s*{k}\s*=\s*){isi}(\s*(?:#.*)?)$',
                             lambda m: m[1] + v + m[2], raw, count=1)
            if not n:
                raw += ('\n' if raw and not raw.endswith('\n') else '') + f'{k} = {v}\n'
        raw += tail
        data = tomllib.loads(raw)
        if any(data.get(k) != v for k, v in changes.items()):
            raise ValueError('susunan file tidak dikenali')
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + '.tmp', 'w', encoding='utf-8') as h:
            h.write(raw)
        os.replace(path + '.tmp', path)
    except (OSError, ValueError) as e:
        print('config.toml tidak bisa disimpan:', e, file=sys.stderr)


sides = load_sides()
cfg = load_config()     # selalu diganti utuh, jadi aman dibaca dari utas watch()
CACHE = os.path.expanduser('~/.cache/conky-lirik')
os.makedirs(CACHE, exist_ok=True)
NAMA = 'io.github.lirik_notch'       # nama di D-Bus, supaya hanya ada satu notch
LIMUSIC_DB = os.path.expanduser('~/.local/share/com.limusic.desktop/limusic.sqlite')
ROMAJI = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'romaji.py')
KANA = re.compile('[\u3041-\u3096\u30a1-\u30fa]')     # pembeda lagu Jepang dari Mandarin
LRC = re.compile(r'((?:\[\d+:\d+(?:\.\d+)?\])+)(.*)')
TAG = re.compile(r'\[(\d+):(\d+(?:\.\d+)?)\]')
bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
st = dict(status='', name=None, key=None, artist='', title='',
          times=[], texts=[], romaji=[], idx=-1, anim=0.0, turn=0)


def call(dest, path, iface, method, args, rtype):
    return bus.call_sync(dest, path, iface, method, args, GLib.VariantType(rtype),
                         Gio.DBusCallFlags.NO_AUTO_START, 300, None).unpack()


def find_player():
    names = call('org.freedesktop.DBus', '/org/freedesktop/DBus',
                 'org.freedesktop.DBus', 'ListNames', None, '(as)')[0]
    want = 'org.mpris.mediaplayer2.' + cfg.player.lower()
    return next((n for n in names if n.lower().startswith(want)), None)


def prop(name, p):
    return call(name, '/org/mpris/MediaPlayer2', 'org.freedesktop.DBus.Properties', 'Get',
                GLib.Variant('(ss)', ('org.mpris.MediaPlayer2.Player', p)), '(v)')[0]


def parse(raw):
    rows = []
    for line in raw.splitlines():
        m = LRC.match(line.strip())
        if m:
            for a, b in TAG.findall(m.group(1)):
                rows.append((int(a) * 60 + float(b), m.group(2).strip() or '♪'))
    rows.sort(key=lambda r: r[0])
    return [r[0] for r in rows], [r[1] for r in rows], [''] * len(rows)


def limusic_lyrics(artist, title, dur):
    """Lirik yang disimpan Limusic: (waktu, teks, romaji), atau None kalau belum ada."""
    if not os.path.exists(LIMUSIC_DB):
        return None
    db = sqlite3.connect('file:' + urllib.parse.quote(LIMUSIC_DB) + '?mode=ro', uri=True, timeout=1)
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
    return ([(x['time_ms'] + shift) / 1000 for x in lines], texts,
            ['' if r.lower() == t.lower() else r for r, t in zip(roman, texts)])


def get_json(path, **q):
    req = urllib.request.Request(f'https://lrclib.net/api/{path}?' + urllib.parse.urlencode(q),
                                 headers={'User-Agent': 'lirik-notch/0.1'})
    with urllib.request.urlopen(req, timeout=8) as r:
        return json.load(r)


def download(artist, title, album, dur):
    try:
        d = get_json('get', track_name=title, artist_name=artist, album_name=album, duration=dur)
        if d.get('syncedLyrics'):
            return d['syncedLyrics']
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
    hits = [d for d in get_json('search', track_name=title, artist_name=artist)
            if d.get('syncedLyrics') and abs((d.get('duration') or 0) - dur) <= 3]
    hits.sort(key=lambda d: abs(d['duration'] - dur))
    return hits[0]['syncedLyrics'] if hits else ''


def fetch(turn, key, artist, title, album, dur):
    """Limusic dulu. Ia bisa baru menyimpan lirik setelah lagu mulai, dan lirik atau koreksi
    waktunya bisa diganti di tengah lagu, jadi terus dicek sesekali."""
    shown, made = None, False
    for n, wait in enumerate(itertools.chain((0, 1.5, 3, 5), itertools.repeat(10))):
        time.sleep(wait)
        if st['turn'] != turn:
            return
        try:
            got = limusic_lyrics(artist, title, dur)
        except (sqlite3.Error, ValueError, KeyError, TypeError, AttributeError) as e:
            print('Gagal membaca lirik Limusic:', e, file=sys.stderr)
            got = None
        if not got and n == 0:
            got = parse(lrclib(key, artist, title, album, dur))
        if got and got[0] and got != shown:
            shown, made = got, False
            GLib.idle_add(apply, key, got)
        if (shown and cfg.romaji and not made and not any(shown[2])
                and any(map(KANA.search, shown[1]))):
            made = True
            roman = make_romaji(shown[1])
            if roman:
                GLib.idle_add(apply, key, (shown[0], shown[1], roman))


def make_romaji(texts):
    """Romaji buatan sendiri, di proses terpisah supaya animasi tidak tertahan."""
    try:
        r = subprocess.run(['nice', sys.executable, ROMAJI], input=json.dumps(texts),
                           capture_output=True, text=True, timeout=30, check=True)
        roman = json.loads(r.stdout)
        return roman if len(roman) == len(texts) else None
    except subprocess.CalledProcessError as e:
        print('Gagal membuat romaji:', e.stderr.strip()[-200:], file=sys.stderr)
    except (OSError, subprocess.TimeoutExpired, ValueError) as e:
        print('Gagal membuat romaji:', e, file=sys.stderr)
    return None


def lrclib(key, *track):
    f = os.path.join(CACHE, key + '.lrc')
    raw = ''
    try:
        if os.path.exists(f) and os.path.getsize(f):
            with open(f, encoding='utf-8') as h:
                raw = h.read()
        else:
            raw = download(*track)
            if raw:
                with open(f, 'w', encoding='utf-8') as h:
                    h.write(raw)
    except Exception as e:
        print('Gagal mengambil lirik:', e, file=sys.stderr)
    return raw


def apply(key, got):
    if st['key'] == key:
        st['times'], st['texts'], st['romaji'] = got
    return False


class Clock:
    """Memperkirakan posisi lagu dari laporan pemutar yang bisa jarang atau telat."""
    def __init__(self):
        self.reset()

    def reset(self):
        self.last, self.seen, self.samples, self.base = None, 0.0, [], None
        self.stall = 2.0    # laporan tidak berubah selama ini = tersendat, lirik ditahan

    def feed(self, pos, now):
        if pos == self.last:
            return
        first = self.last is None
        stalled = not first and now - self.seen > self.stall
        if not first and not stalled:   # sesuaikan dengan seberapa sering pemutar melapor
            self.stall += (min(3.0, max(1.2, 2.5 * (now - self.seen))) - self.stall) * 0.3
        self.last, self.seen = pos, now
        d = pos - now
        if first or stalled or abs(d - self.base) > 1.2:    # lagu baru, digeser, tersendat
            self.samples, self.base = [(now, d)], d
            return
        # laporan hanya bisa telat, jadi yang paling maju dalam 4 detik paling tepat
        self.samples = [x for x in self.samples if now - x[0] < 4] + [(now, d)]
        self.base += (max(x[1] for x in self.samples) - self.base) * 0.3

    def now(self, now):
        if self.base is None:
            return 0.0
        return self.base + min(now, self.seen + self.stall)


clock = Clock()


def ease(t):
    """0 ke 1 dengan awal dan akhir yang halus."""
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def watch():
    """Utas terpisah: menanyai pemutar tanpa menahan animasi."""
    name, info, last = None, None, 0.0
    while True:
        try:
            if time.monotonic() - last > 0.4 or not name:
                name = st['name'] = find_player()
                info = (prop(name, 'PlaybackStatus'), prop(name, 'Metadata')) if name else None
                last = time.monotonic()
            if info:
                a = time.monotonic()
                pos = prop(name, 'Position') / 1e6
                GLib.idle_add(update, info, pos, (a + time.monotonic()) / 2)
            else:
                GLib.idle_add(update, None, 0, 0)
        except GLib.Error as e:
            print('MPRIS:', e.message, file=sys.stderr)
            last = 0.0
        time.sleep(0.1 if info and info[0] == 'Playing' else 0.4 if name else 1.0)


def control(method):
    """Kirim perintah ke pemutar tanpa menunggu jawabannya."""
    if st['name']:
        bus.call(st['name'], '/org/mpris/MediaPlayer2', 'org.mpris.MediaPlayer2.Player', method,
                 None, None, Gio.DBusCallFlags.NO_AUTO_START, 2000, None, None)


def update(info, pos, when):
    if not info:
        st['status'] = ''
    else:
        status, md = info
        artist = ', '.join(md.get('xesam:artist', []))
        title, album = md.get('xesam:title', ''), md.get('xesam:album', '')
        dur = round(md.get('mpris:length', 0) / 1e6)
        key = hashlib.md5(f'{artist}|{title}|{dur}'.encode()).hexdigest()
        if key != st['key'] or status != st['status']:
            clock.reset()
        st['status'] = status
        if key != st['key']:
            st.update(key=key, turn=st['turn'] + 1, artist=artist, title=title,
                      times=[], texts=[], romaji=[], idx=-1)
            threading.Thread(target=fetch, args=(st['turn'], key, artist, title, album, dur), daemon=True).start()
        if status == 'Playing':
            clock.feed(pos, when)
    win.refresh()
    return False


class Notch(Gtk.Window):
    EDGE = 12       # lebar daerah tarik di tepi, saat mode atur
    CURSORS = {'l': 'ew-resize', 'r': 'ew-resize', 'b': 'ns-resize', 't': 'ns-resize',
               'lb': 'nesw-resize', 'rb': 'nwse-resize', 'lt': 'nwse-resize',
               'rt': 'nesw-resize', 'pin': 'pointer', 'gear': 'pointer', '': 'default',
               'Previous': 'pointer', 'PlayPause': 'pointer', 'Next': 'pointer'}
    SMALLEST = 0.6  # pengecilan terjauh untuk baris panjang
    SNAP, PULL = 24, 60     # jarak ke tepi untuk menempel, dan tarikan untuk melepasnya
    FADE = 0.22     # lama memudar (detik)

    def __init__(self):
        super().__init__(type=Gtk.WindowType.POPUP)   # POPUP: tampil di atas panel
        self.set_title('lirik-notch')
        self.set_default_size(cfg.width, cfg.height)
        self.set_app_paintable(True)
        self.set_accept_focus(False)
        vis = self.get_screen().get_rgba_visual()
        if vis:
            self.set_visual(vis)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK |
                        Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.SCROLL_MASK)
        self.connect('draw', self.on_draw)
        self.connect('realize', lambda w: w.input_shape_combine_region(cairo.Region()))
        self.connect('button-press-event', self.on_press)
        self.connect('button-release-event', self.on_release)
        self.connect('motion-notify-event', self.on_motion)
        self.connect('scroll-event', self.on_scroll)
        self.cur, self.alpha = 0.0, 1.0
        self.goal, self.fade_from, self.fade_at = 1.0, 1.0, 0.0
        self.hidden = False         # pin dilepas dan ada jendela di atas notch
        self.windows = None         # daftar jendela, baru dimuat kalau pin dilepas
        self.edit, self.drag, self.cursor = False, None, None
        self.inside, self.frame = False, 0
        self.unsaved, self.save_timer = {}, 0
        self.grabbed = False
        self.seat = Gdk.Display.get_default().get_default_seat()
        self.pointer = self.seat.get_pointer()
        self.root = self.get_screen().get_root_window()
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
        self.place()
        self.add_tick_callback(self.tick)     # mengikuti refresh layar

    def area(self):
        """(layar, layar tanpa panel) tempat notch berada."""
        m = Gdk.Display.get_default().get_monitor_at_point(cfg.x + cfg.width // 2,
                                                           cfg.y + cfg.height // 2)
        return m.get_geometry(), m.get_workarea()

    def place(self):
        """Tempatkan notch. Di sisi atas ia menutupi panel, di sisi lain ia menghindarinya."""
        self.x, self.y = cfg.x, cfg.y
        if cfg.edge != 'free':
            full, free = self.area()
            if cfg.edge in TEGAK:
                self.x = full.x if cfg.edge == 'left' else full.x + full.width - cfg.width
                self.y = max(free.y, min(free.y + free.height - cfg.height, cfg.y))
            else:
                self.x = max(full.x, min(full.x + full.width - cfg.width, cfg.x))
                self.y = full.y if cfg.edge == 'top' else free.y + free.height - cfg.height
        self.move(self.x, self.y)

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
        if edge in sides:
            w, h, x, y = sides[edge]
        else:
            if edge == 'free':
                w, h = old[:2]
            elif twin in sides:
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

    def reconfigure(self):
        self.layouts.clear()
        self.drawn = None
        self.resize(cfg.width, cfg.height)
        self.place()
        self.queue_draw()

    def refresh(self):
        playing = st['status'] == 'Playing'
        if playing and not self.get_visible():
            self.show()
            self.place()
        elif not playing and self.get_visible() and not self.edit:   # Ctrl ditahan: bisa dilanjutkan
            self.set_edit(False)
            self.hide()

    # ---------- mode atur (Ctrl) ----------
    def grab(self):
        """Ambil alih mouse. Tanpa ini klik di daerah panel ditangkap Cinnamon,
        walaupun notch tergambar di atas panel."""
        self.grabbed = self.seat.grab(self.get_window(), Gdk.SeatCapabilities.ALL_POINTING, True,
                                      None, None, None) == Gdk.GrabStatus.SUCCESS

    def set_edit(self, on):
        if on and not self.grabbed:     # bisa gagal kalau program lain sedang memegang mouse
            self.grab()
        elif not on and self.grabbed:
            self.seat.ungrab()
            self.grabbed = False
        if on == self.edit:
            return
        self.edit = on
        if not on:
            self.drag = None
        # di luar mode atur semua klik tembus ke jendela di bawahnya
        self.input_shape_combine_region(None if on else cairo.Region())
        if not on:
            GLib.idle_add(self.refresh)     # mungkin lagunya tadi dijeda dari sini

    def covered(self):
        """Pin dilepas: apakah ada jendela yang menempati daerah notch?"""
        if cfg.pinned or not Wnck:
            return False
        if not self.windows:
            self.windows = Wnck.Screen.get_default()
        space = self.windows.get_active_workspace()
        for w in self.windows.get_windows():
            if (w.get_window_type() in (Wnck.WindowType.DESKTOP, Wnck.WindowType.DOCK)
                    or w.is_minimized() or w.is_below()
                    or space and not w.is_visible_on_workspace(space)):
                continue
            x, y, ww, wh = w.get_geometry()
            # bersinggungan sedikit di tepi belum dianggap menutupi
            if (min(x + ww, self.x + cfg.width) - max(x, self.x) > 8
                    and min(y + wh, self.y + cfg.height) - max(y, self.y) > 8):
                return True
        return False

    def zone(self, x, y):
        if cfg.width - 40 <= x < cfg.width - self.EDGE and y < 28:
            return 'pin'
        if cfg.width - 68 <= x < cfg.width - 40 and y < 28:
            return 'gear'
        if cfg.width >= 190 and 12 <= x < 96 and y < 28:
            return ('Previous', 'PlayPause', 'Next')[int(x - 12) // 28]
        # sisi yang menempel ke layar tidak bisa ditarik
        side = ('l' if x < self.EDGE and cfg.edge != 'left' else
                'r' if x >= cfg.width - self.EDGE and cfg.edge != 'right' else '')
        if y >= cfg.height - min(self.EDGE, cfg.height // 4) and cfg.edge != 'bottom':
            return side + 'b'
        return side + ('t' if y < min(8, cfg.height // 4) and cfg.edge != 'top' else '')

    def on_press(self, _, e):
        if e.type != Gdk.EventType.BUTTON_PRESS or e.button != 1:
            return True
        z = self.zone(e.x, e.y)
        if z == 'pin':
            change(pinned=not cfg.pinned)
            self.save_later({'pinned': cfg.pinned})
        elif z == 'gear':
            self.set_edit(False)        # lepaskan mouse untuk jendela pengaturan
            open_settings(e.time)
        elif z in ('Previous', 'PlayPause', 'Next'):
            control(z)
        elif z or cfg.movable:
            self.remember()
            self.drag = z, e.x_root, e.y_root, self.x, self.y, cfg.width, cfg.height
        return True

    def on_motion(self, _, e):
        if not self.drag:
            z = self.zone(e.x, e.y)
            if z != self.cursor:
                self.cursor = z
                self.get_window().set_cursor(
                    Gdk.Cursor.new_from_name(self.get_display(), 'move' if not z and cfg.movable
                                             else self.CURSORS[z]))
            return True
        z, x0, y0, x, y, w, h = self.drag
        dx, dy = round(e.x_root - x0), round(e.y_root - y0)
        least = max(120, math.ceil(cfg.padding * 2) + 40)
        new = {}
        if not z:
            px, py = round(e.x_root), round(e.y_root)
            edge, near = cfg.edge, self.near(px, py)
            pull = {'top': dy, 'bottom': -dy, 'left': dx, 'right': -dx}.get(edge, 0)
            if edge == 'free':
                edge = near or edge
            elif pull > self.PULL:
                edge = near if near != edge and near else 'free'
            if edge != cfg.edge:
                at = [min(1, max(0, (px - self.x) / cfg.width)),
                      min(1, max(0, (py - self.y) / cfg.height))]
                self.dock(edge, (px, py, *at))
                # tarikan berikutnya dihitung dari keadaan yang baru
                self.drag = z, e.x_root, e.y_root, cfg.x, cfg.y, cfg.width, cfg.height
                return True
            # sebagian notch selalu tersisa di layar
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
            self.drag = None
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
        self.frame += 1
        if self.inside or self.frame % 3 == 0:      # bertanya ke server X itu lambat
            _, px, py, mods = self.root.get_device_position(self.pointer)
            self.inside = (self.x <= px < self.x + cfg.width
                           and self.y <= py < self.y + cfg.height)
            ctrl = bool(mods & Gdk.ModifierType.CONTROL_MASK)
            # yang sedang hilang tertutup tidak ikut mencegat klik
            self.set_edit(bool(self.drag) or
                          (self.inside and ctrl and (self.edit or not self.hidden)))
        if self.frame % 12 == 0 or cfg.pinned:
            self.hidden = self.covered()
        # waktu bingkai layar lebih rata daripada waktu saat fungsi ini kebetulan dipanggil
        now = self.now = frames.get_frame_time() / 1e6
        goal = 1.0 if self.edit else 0.0 if self.hidden else cfg.hover_alpha if self.inside else 1.0
        if goal != self.goal:
            self.goal, self.fade_from, self.fade_at = goal, self.alpha, now
        self.alpha = self.fade_from + (goal - self.fade_from) * ease((now - self.fade_at) / self.FADE)
        # selisih kecil dikejar pelan-pelan, bukan dilompati
        dt, self.prev = now - self.prev, now
        if st['status'] == 'Playing':
            target = clock.now(now) + cfg.offset
            err = target - (self.cur + dt)
            if abs(err) > 1 or dt > 1:
                self.cur = target
            else:
                self.cur += dt * (1 + max(-0.5, min(0.5, err * 3)))
        i = bisect.bisect_right(st['times'], self.cur) - 1
        if i != st['idx']:
            st['idx'], st['anim'] = i, now
        # gambar ulang hanya kalau ada yang berubah
        moving = now if now - st['anim'] < cfg.anim + 0.05 else 0
        fill = round(self.progress(i) * cfg.width * 8)
        state = (i, moving, self.alpha, self.edit, st['title'], st['artist'], id(st['texts']),
                 id(st['romaji']), st['status'])
        if state != self.drawn:
            self.queue_draw()
            self.drawn, self.fill = state, fill
        elif fill != self.fill and self.frame % 2:
            # hanya isian yang maju: cukup jalur baris aktif, dan cukup 30 kali per detik
            _, gap, mid = self.rows()
            y = int(mid - cfg.size)
            self.queue_draw_area(0, y, cfg.width, math.ceil(mid + cfg.size + gap * 1.3) - y)
            self.fill = fill
        if not moving:
            self.warm(i)
        return True

    def rows(self):
        """Batas atas daerah lirik, tempat romaji di bawah baris aktif, dan tengah baris aktif."""
        # notch pendek: judul lalu romaji mengalah supaya baris aktif tetap muat
        top = round(cfg.size * 1.6) if cfg.title and cfg.height >= cfg.size * 3.1 else 0
        roomy = cfg.height - top >= cfg.size * 2.2
        gap = cfg.size if cfg.romaji and not cfg.romaji_only and roomy and any(st['romaji']) else 0
        return top, gap, (top + cfg.height - gap) / 2

    def progress(self, k):
        """Seberapa jauh baris k sudah dinyanyikan, 0 sampai 1."""
        times = st['times']
        if not times:
            return 0.0
        a = times[k] if k >= 0 else 0
        b = times[k + 1] if k + 1 < len(times) else a + 4
        # jeda panjang: isian tidak perlu merayap sampai baris berikutnya
        return max(0.0, min(1.0, (self.cur - a) / max(0.1, min((b - a) * 0.88, 6))))

    def layout(self, s, full, size, fit):
        """[tata letak, lebar, tinggi, gambar siap tempel atau None]"""
        key = s, full, size
        if key not in self.layouts:
            if len(self.layouts) > 120:
                del self.layouts[next(iter(self.layouts))]      # yang paling lama
            room = cfg.width - 2 * cfg.padding
            lay = Pango.Layout.new(self.pango)
            lay.set_text(s, -1)
            fd = Pango.FontDescription(cfg.font + ' Bold')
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
        if k >= 0 and cfg.romaji and cfg.romaji_only and st['romaji'][k]:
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
            item = self.layout(s, full, size, 0.8)
            if not item[3]:
                self.picture(item)
                return

    def reach(self):
        """Berapa baris yang mungkin terlihat di atas dan di bawah baris aktif."""
        return math.ceil((cfg.height - self.rows()[0]) / 2 / cfg.line_height) + 1

    def text(self, cr, s, y, scale, color, alpha=1.0, prog=None, size=1.0, fit=0.8):
        """size: ukuran huruf terhadap cfg.size. fit: skala saat menghitung pemotongan."""
        room = cfg.width - 2 * cfg.padding
        full = prog is not None
        item = self.layout(s, full, size, fit)
        if not cfg.scroll and fit < 1:      # kecilkan agar muat; yang terlalu panjang tetap dipotong
            whole = self.layout(s, True, size, fit)
            shrink = room / max(1, whole[1])
            if full or shrink >= self.SMALLEST:
                item, scale = whole, min(scale, max(self.SMALLEST, shrink))
        lay, lw, lh, _ = item
        if self.moving:
            pat = self.picture(item)
            show = lambda: cr.mask(pat)
        else:
            show = lambda: PangoCairo.show_layout(cr, lay)
        x = (cfg.width - lw * scale) / 2
        if full and lw * scale > room + 0.5:      # baris panjang bergeser mengikuti isiannya
            over = lw * scale - room
            x = cfg.padding - min(over, max(0, lw * scale * prog - room / 2))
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
        size = cfg.width * k, cfg.height * k
        if not self.canvas or (self.canvas.get_width(), self.canvas.get_height()) != size:
            self.canvas = cairo.ImageSurface(cairo.FORMAT_ARGB32, *size)
            self.canvas.set_device_scale(k, k)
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
        W, H = cfg.width, cfg.height
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)
        faded = self.alpha < 1      # lapisan tambahan hanya perlu saat memudar
        if faded:
            cr.push_group()
        cr.save()
        r = min(20, W / 2, H / 2)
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
        if self.edit:
            cr.set_source_rgba(0.62, 0.68, 0.95, 0.9)
            cr.set_line_width(3)
            cr.stroke_preserve()
        cr.clip()
        cr.save()
        self.content(cr)
        cr.restore()
        if self.edit:
            self.pin_icon(cr)
            self.gear_icon(cr)
            if cfg.width >= 190:
                self.player_icons(cr)
        cr.restore()
        if faded:
            cr.pop_group_to_source()
            cr.paint_with_alpha(self.alpha)

    def icon_place(self, cr, x):
        """Pusat ikon; mengecil kalau notch pendek."""
        cr.translate(x, min(15, cfg.height / 2))
        k = min(1, (cfg.height / 2 - 1) / 11)
        cr.scale(k, k)

    def pin_icon(self, cr):
        cr.save()
        self.icon_place(cr, cfg.width - 26)
        cr.arc(0, 0, 11, 0, 2 * math.pi)
        cr.set_source_rgba(*((0.36, 0.42, 0.85, 1) if cfg.pinned else (0.25, 0.25, 0.3, 1)))
        cr.fill()
        if not cfg.pinned:
            cr.rotate(math.pi / 4)
        cr.set_source_rgba(1, 1, 1, 1)
        cr.rectangle(-2.5, -6, 5, 6)
        cr.rectangle(-4.5, 0, 9, 1.8)
        cr.rectangle(-0.6, 1.8, 1.2, 5)
        cr.fill()
        cr.restore()

    def gear_icon(self, cr):
        cr.save()
        self.icon_place(cr, cfg.width - 54)
        cr.arc(0, 0, 11, 0, 2 * math.pi)
        cr.set_source_rgba(0.25, 0.25, 0.3, 1)
        cr.fill()
        cr.set_source_rgba(1, 1, 1, 1)
        cr.set_line_width(2.6)
        for n in range(8):
            a = n * math.pi / 4
            cr.move_to(4 * math.cos(a), 4 * math.sin(a))
            cr.line_to(7 * math.cos(a), 7 * math.sin(a))
        cr.stroke()
        cr.arc(0, 0, 3.7, 0, 2 * math.pi)
        cr.stroke()
        cr.restore()

    def player_icons(self, cr):
        def triangle(x, w):
            cr.move_to(x, -4.5)
            cr.line_to(x + w, 0)
            cr.line_to(x, 4.5)
            cr.close_path()

        for x, kind in ((26, 'prev'), (54, 'play'), (82, 'next')):
            cr.save()
            self.icon_place(cr, x)
            cr.arc(0, 0, 11, 0, 2 * math.pi)
            cr.set_source_rgba(0.25, 0.25, 0.3, 1)
            cr.fill()
            cr.set_source_rgba(1, 1, 1, 1)
            if kind == 'prev':
                cr.scale(-1, 1)
            if kind != 'play':
                triangle(-4, 6)
                cr.rectangle(2.5, -4.5, 2, 9)
            elif st['status'] == 'Playing':
                cr.rectangle(-4, -4.5, 3, 9)
                cr.rectangle(1, -4.5, 3, 9)
            else:
                triangle(-3, 7.5)
            cr.fill()
            cr.restore()

    def content(self, cr):
        W, H = cfg.width, cfg.height
        texts, romaji, idx = st['texts'], st['romaji'], st['idx']
        t = (self.now - st['anim']) / cfg.anim
        self.moving = bool(texts) and 0 <= t < 1
        head = ' — '.join(x for x in (st['title'], st['artist']) if x)
        if not texts and H < cfg.size * 3:
            self.text(cr, '♪ ' + head, H / 2, 0.8, cfg.sung_color)
            return
        if not texts:
            self.text(cr, '♪ ' + st['title'], H / 2 - 12, 1.0, cfg.sung_color)
            self.text(cr, st['artist'], H / 2 + 14, 0.8, cfg.title_color)
            return
        top, gap, mid = self.rows()
        if top:
            if cfg.title_background[3]:
                cr.rectangle(0, 0, W, top)
                cr.set_source_rgba(*cfg.title_background)
                cr.fill()
            self.text(cr, head, top / 2 + 2, 1.0, cfg.title_color, size=0.75, fit=1.0)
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
            y = mid + po * lh + gap * max(0.0, min(1.0, po))
            if off:     # memudar di tepi, tidak terpotong separuh huruf
                alpha *= max(0.0, min(1.0, min(y - top, H - y) / (cfg.size * 0.6)))
            if not alpha:
                continue
            scale = 1.0 - 0.2 * min(d, 1.0)
            prog = self.progress(k) if off == 0 else None
            leaving = off == -1 and shift > 0.01     # baris lama memudar, tidak langsung padam
            self.text(cr, s, y, scale, cfg.text_color, alpha * (1 - shift if leaving else 1), prog)
            if leaving:
                self.text(cr, s, y, scale, cfg.text_color, alpha * shift, 1.0)
            if gap and k >= 0 and romaji[k] and d < 1:
                self.text(cr, romaji[k], y + (lh + gap) * 0.41 * scale, scale,
                          cfg.text_color, 1 - d, 1.0 if off < 0 else prog or 0.0, size=0.75)


def change(**new):
    """Ganti sebagian pengaturan sekarang juga."""
    global cfg
    cfg = SimpleNamespace(**{**vars(cfg), **new})
    reconfigure()


def reconfigure():
    win.reconfigure()
    if settings:
        settings.sync()


def set_size(size):
    """Ganti ukuran huruf; jarak baris ikut menyesuaikan."""
    new = {'size': size, 'line_height': max(1, round(cfg.line_height * size / cfg.size))}
    change(**new)
    return new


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

    if not settings:
        settings = Pengaturan(lambda: vars(cfg), put, reset, take_style, use_style,
                              load_presets(), save_presets)
        settings.connect('destroy', closed)
    settings.realize()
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
# 4 = jangan antre; jawaban 1 = nama didapat, berarti belum ada notch lain
if call('org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus', 'RequestName',
        GLib.Variant('(su)', (NAMA, 4)), '(u)')[0] != 1:
    if '--pengaturan' not in sys.argv:
        sys.exit('lirik-notch sudah berjalan')
    bus.emit_signal(None, '/', NAMA, 'OpenSettings', None)
    bus.flush_sync(None)
    sys.exit()
Gtk.init(None)
settings = None
win = Notch()
pending = 0
# realpath: kalau config.toml berupa symlink, yang berubah adalah file tujuannya
monitor = Gio.File.new_for_path(os.path.realpath(CONFIG)).monitor_file(Gio.FileMonitorFlags.WATCH_MOVES, None)
monitor.connect('changed', config_changed)
win.get_screen().connect('monitors-changed', lambda *_: win.place())
bus.signal_subscribe(None, NAMA, 'OpenSettings', '/', None, Gio.DBusSignalFlags.NONE,
                     lambda *_: open_settings())
if '--pengaturan' in sys.argv:
    GLib.idle_add(open_settings)
threading.Thread(target=watch, daemon=True).start()
Gtk.main()
