#!/usr/bin/env python3
"""Notch lirik untuk Limusic (X11). Lirik dari lrclib.net."""
import bisect, hashlib, json, math, os, re, signal, sys, threading, time, tomllib
import urllib.error, urllib.parse, urllib.request
from types import SimpleNamespace
import gi
gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')
gi.require_version('PangoCairo', '1.0')
from gi.repository import Gtk, Gdk, GLib, Gio, Pango, PangoCairo
import cairo

CONFIG = os.path.expanduser('~/.config/lirik-notch/config.toml')


def teks(v):
    return isinstance(v, str) and v.strip() != ''


def bulat(lo, hi):
    return lambda v: type(v) is int and lo <= v <= hi


def angka(lo, hi):      # nan dan inf ikut tertolak oleh batasnya
    return lambda v: type(v) in (int, float) and lo <= v <= hi


def warna(v):
    return isinstance(v, list) and len(v) == 4 and all(map(angka(0, 1), v))


# nama di config.toml: (nilai bawaan, pemeriksa isi)
SETTINGS = {
    'player': ('limusic', teks),
    'x': (1095, bulat(-30000, 30000)),      # jarak dari kiri layar
    'y': (0, bulat(-30000, 30000)),         # jarak dari atas layar
    'width': (365, bulat(40, 10000)),
    'height': (100, bulat(40, 10000)),
    'font': ('M PLUS 1 Code', teks),
    'size': (15, angka(1, 500)),            # ukuran huruf baris aktif (piksel)
    'offset': (0.0, angka(-600, 600)),      # naikkan jika lirik telat, turunkan jika mendahului
    'background': ([0, 0, 0, 0.92], warna),
    'hover_alpha': (0.12, angka(0, 1)),     # sisa kepekatan saat kursor di atas notch
    'line_height': (29, angka(1, 1000)),    # jarak antar baris
    'anim': (0.30, angka(0.01, 10)),        # lama pergantian baris (detik)
    'padding': (18, angka(0, 5000)),        # jarak teks dari tepi kiri dan kanan
}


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
    if vals['padding'] * 2 >= vals['width']:
        print('config.toml: padding tidak muat di width, keduanya memakai nilai bawaan',
              file=sys.stderr)
        vals['padding'], vals['width'] = SETTINGS['padding'][0], SETTINGS['width'][0]
    return SimpleNamespace(**vals)


cfg = load_config()     # selalu diganti utuh, jadi aman dibaca dari utas watch()
CACHE = os.path.expanduser('~/.cache/conky-lirik')
os.makedirs(CACHE, exist_ok=True)
LRC = re.compile(r'((?:\[\d+:\d+(?:\.\d+)?\])+)(.*)')
TAG = re.compile(r'\[(\d+):(\d+(?:\.\d+)?)\]')
bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
st = dict(status='', name=None, key=None, artist='', title='',
          times=[], texts=[], idx=-1, anim=0.0)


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
    return [r[0] for r in rows], [r[1] for r in rows]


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


def fetch(key, *track):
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
    GLib.idle_add(apply, key, raw)


def apply(key, raw):
    if st['key'] == key:
        st['times'], st['texts'] = parse(raw)
        st['idx'] = -1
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


def watch():
    """Utas terpisah: menanyai pemutar tanpa menahan animasi."""
    name, info, last = None, None, 0.0
    while True:
        try:
            if time.monotonic() - last > 0.4 or not name:
                name = find_player()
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
        time.sleep(0.1 if info and info[0] == 'Playing' else 0.4)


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
            st.update(key=key, artist=artist, title=title, times=[], texts=[], idx=-1)
            threading.Thread(target=fetch, args=(key, artist, title, album, dur), daemon=True).start()
        if status == 'Playing':
            clock.feed(pos, when)
    win.refresh()
    return False


class Notch(Gtk.Window):
    def __init__(self):
        super().__init__(type=Gtk.WindowType.POPUP)   # POPUP: tampil di atas panel
        self.set_default_size(cfg.width, cfg.height)
        self.set_app_paintable(True)
        self.set_accept_focus(False)
        vis = self.get_screen().get_rgba_visual()
        if vis:
            self.set_visual(vis)
        self.connect('draw', self.on_draw)
        self.connect('realize', lambda w: w.input_shape_combine_region(cairo.Region()))
        self.cur, self.alpha = 0.0, 1.0
        self.pointer = Gdk.Display.get_default().get_default_seat().get_pointer()
        self.move(cfg.x, cfg.y)
        self.prev, self.layouts = 0.0, {}
        self.add_tick_callback(self.tick)     # mengikuti refresh layar

    def reconfigure(self):
        self.layouts.clear()
        self.resize(cfg.width, cfg.height)
        self.move(cfg.x, cfg.y)
        self.queue_draw()

    def refresh(self):
        playing = st['status'] == 'Playing'
        if playing and not self.get_visible():
            self.show()
            self.move(cfg.x, cfg.y)
        elif not playing:
            self.hide()

    def tick(self, *_):
        _, px, py = self.pointer.get_position()
        inside = cfg.x <= px < cfg.x + cfg.width and cfg.y <= py < cfg.y + cfg.height
        self.alpha += ((cfg.hover_alpha if inside else 1.0) - self.alpha) * 0.25
        now = time.monotonic()
        # selisih kecil dikejar pelan-pelan, bukan dilompati
        dt, self.prev = now - self.prev, now
        target = clock.now(now) + cfg.offset
        err = target - (self.cur + dt)
        if abs(err) > 1 or dt > 1:
            self.cur = target
        else:
            self.cur += dt * (1 + max(-0.5, min(0.5, err * 3)))
        i = bisect.bisect_right(st['times'], self.cur) - 1
        if i != st['idx']:
            st['idx'], st['anim'] = i, now
        self.queue_draw()
        return True

    def text(self, cr, s, y, scale, dim, prog=None):
        room = cfg.width - 2 * cfg.padding
        full = prog is not None
        if (s, full) not in self.layouts:
            if len(self.layouts) > 40:
                self.layouts.clear()
            lay = self.create_pango_layout(s)
            fd = Pango.FontDescription(cfg.font + ' Bold')
            fd.set_absolute_size(cfg.size * Pango.SCALE)
            lay.set_font_description(fd)
            if not full and lay.get_pixel_size()[0] * 0.8 > room:
                lay.set_width(int(room / 0.8 * Pango.SCALE))
                lay.set_ellipsize(Pango.EllipsizeMode.END)
            self.layouts[s, full] = lay, *lay.get_pixel_size()
        lay, lw, lh = self.layouts[s, full]
        x = (cfg.width - lw * scale) / 2
        if full and lw * scale > room:      # baris panjang bergeser mengikuti isiannya
            over = lw * scale - room
            x = cfg.padding - min(over, max(0, lw * scale * prog - room / 2))
        cr.save()
        cr.rectangle(cfg.padding - 4, 0, room + 8, cfg.height)
        cr.clip()
        cr.translate(x, y - lh * scale / 2)
        cr.scale(scale, scale)
        cr.set_source_rgba(*dim)
        PangoCairo.show_layout(cr, lay)
        if prog:
            cr.rectangle(0, 0, lw * prog, lh)
            cr.clip()
            cr.set_source_rgba(1, 1, 1, 1)
            cr.move_to(0, 0)
            PangoCairo.show_layout(cr, lay)
        cr.restore()

    def on_draw(self, w, cr):
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)
        cr.push_group()
        r = 20
        cr.move_to(0, 0)
        cr.line_to(cfg.width, 0)
        cr.arc(cfg.width - r, cfg.height - r, r, 0, math.pi / 2)
        cr.arc(r, cfg.height - r, r, math.pi / 2, math.pi)
        cr.close_path()
        cr.set_source_rgba(*cfg.background)
        cr.fill_preserve()
        cr.clip()
        self.content(cr)
        cr.pop_group_to_source()
        cr.paint_with_alpha(self.alpha)
        return True

    def content(self, cr):
        times, texts, idx = st['times'], st['texts'], st['idx']
        if not times:
            self.text(cr, '♪ ' + st['title'], cfg.height / 2 - 12, 1.0, (1, 1, 1, 1))
            self.text(cr, st['artist'], cfg.height / 2 + 14, 0.8, (0.62, 0.68, 0.95, 0.9))
            return
        t = min(1.0, (time.monotonic() - st['anim']) / cfg.anim)
        shift = (1 - t) ** 3
        for off in (-2, -1, 0, 1, 2):
            k = idx + off
            if not (0 <= k < len(texts) or k == -1):
                continue
            s = '♪ ' + st['title'] if k == -1 else texts[k]
            po = off + shift
            d = abs(po)
            alpha = max(0.0, 1.0 - 0.45 * d)
            prog = None
            if off == 0:
                a = times[k] if k >= 0 else 0
                b = times[k + 1] if k + 1 < len(times) else a + 4
                # jeda panjang: isian tidak perlu merayap sampai baris berikutnya
                prog = max(0.0, min(1.0, (self.cur - a) / max(0.1, min((b - a) * 0.88, 6))))
            self.text(cr, s, cfg.height / 2 + po * cfg.line_height, 1.0 - 0.2 * min(d, 1.0),
                      (0.55, 0.61, 0.9, alpha), prog)


def reload_config():
    global cfg, pending
    pending = 0
    new = load_config()
    if new != cfg:
        cfg = new
        win.reconfigure()
    return False


def config_changed(*_):
    """Editor bisa menulis bertahap; tunggu sampai tenang dulu."""
    global pending
    if pending:
        GLib.source_remove(pending)
    pending = GLib.timeout_add(200, reload_config)


signal.signal(signal.SIGINT, signal.SIG_DFL)
Gtk.init(None)
win = Notch()
pending = 0
# realpath: kalau config.toml berupa symlink, yang berubah adalah file tujuannya
monitor = Gio.File.new_for_path(os.path.realpath(CONFIG)).monitor_file(Gio.FileMonitorFlags.WATCH_MOVES, None)
monitor.connect('changed', config_changed)
threading.Thread(target=watch, daemon=True).start()
Gtk.main()
