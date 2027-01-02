"""Jendela pengaturan notch. Setiap perubahan langsung dipakai dan disimpan."""
import math, os, re, sys, webbrowser

from gi.repository import Gdk, GLib, Gtk, Pango, PangoCairo

import bahasa, gaya, mulai, panduan, romaji, sumber, tray
from bahasa import tr
WINDOWS = sys.platform == 'win32'
WAYLAND = not WINDOWS and bool(os.environ.get('WAYLAND_DISPLAY'))      # juga kalau Susur lewat XWayland
# butuh Ctrl atau letak kursor, yang di Wayland hanya diketahui di Cinnamon
CTRL = not WAYLAND or 'Cinnamon' in os.environ.get('XDG_CURRENT_DESKTOP', '')
TANPA_WAYLAND = () if 'Cinnamon' in os.environ.get('XDG_CURRENT_DESKTOP', '') else ('movable', 'hover_alpha')
SEMBUNYI = TANPA_WAYLAND if WAYLAND and not WINDOWS else ()     # isian yang tidak berlaku di sini
if WAYLAND and type(Gdk.Display.get_default()).__name__ != 'GdkWaylandDisplay':     # lewat XWayland
    SEMBUNYI = *SEMBUNYI, 'hide_fullscreen'
if not mulai.bisa():
    SEMBUNYI = *SEMBUNYI, 'autostart'
if WINDOWS:
    import gaya_windows, windows

RATA = [('left', 'Kiri'), ('center', 'Tengah'), ('right', 'Kanan')]
JUMLAH_BARIS = [(0, 'Sebanyak yang muat'), (1, '1 baris'), (2, '2 baris'), (3, '3 baris'), (5, '5 baris'), (7, '7 baris')]
# judul bagian: [(nama di config.toml, tulisan, jenis, *batas dan langkah)]
ISIAN = dict([
    ('Lirik', [
        ('title', 'Tampilkan panel judul', 'saklar'),
        ('lines', 'Jumlah baris lirik', 'pilihan', JUMLAH_BARIS),
        ('align', 'Perataan lirik', 'pilihan', RATA),
        ('title_align', 'Perataan judul', 'pilihan', RATA),
        ('romaji', 'Romanisasi (romaji, pinyin)', 'saklar'),
        ('romaji_only', 'Hanya romanisasi, tanpa tulisan asli', 'saklar'),
        ('sudachi', 'Pakai Sudachi untuk romaji', 'saklar'),
        ('countdown', 'Hitung mundur saat jeda panjang', 'saklar'),
        ('scroll', 'Judul dan baris panjang bergeser', 'saklar'),
        ('no_lyrics', 'Kalau lirik tidak ditemukan', 'pilihan', [
            ('brief', 'Kabarkan sebentar'), ('always', 'Tampilkan terus'), ('never', 'Sembunyikan notch')]),
        ('offset', 'Geser waktu lirik (detik)', 'angka', -600, 600, 0.1, 2),
    ]),
    ('Huruf', [
        ('font', 'Jenis huruf lirik', 'huruf'),
        ('title_font', 'Jenis huruf judul', 'huruf', True),
        ('size', 'Ukuran', 'angka', 8, 60, 1, 0),
        ('line_height', 'Jarak antar baris', 'angka', 8, 200, 1, 0),
        ('title_size', 'Ukuran huruf judul', 'otomatis', 6, 60),
        ('title_height', 'Tinggi panel judul', 'otomatis', 8, 200),
    ]),
    ('Tampilan', [
        ('language', 'Bahasa', 'pilihan', bahasa.NAMA),
        ('theme', 'Tema jendela pengaturan', 'pilihan', [('auto', 'Otomatis'), ('light', 'Terang'), ('dark', 'Gelap')]),
        ('autostart', 'Buka otomatis saat masuk ke komputer', 'saklar'),
        ('tray', 'Ikon di tray', 'saklar'),
        ('visualizer', 'Visualizer kecil di belakang lirik', 'saklar'),
        ('hover_alpha', 'Kepekatan saat disentuh kursor', 'geser'),
        ('anim', 'Lama pergantian baris (detik)', 'angka', 0.05, 3, 0.05, 2),
        ('padding', 'Jarak teks dari tepi', 'angka', 0, 500, 1, 0),
        ('radius', 'Kelengkungan sudut', 'angka', 0, 60, 1, 0),
    ]),
    ('Warna', [
        ('text_color', 'Lirik belum dinyanyikan', 'warna'),
        ('sung_color', 'Lirik sudah dinyanyikan', 'warna'),
        ('title_color', 'Tulisan judul', 'warna'),
        ('title_background', 'Panel judul', 'warna'),
        ('background', 'Latar notch', 'warna'),
    ]),
    ('Posisi dan ukuran', [
        ('arrange', 'Atur posisi notch dengan mouse', 'saklar'),
        ('edge', 'Menempel di', 'pilihan', [('top', 'Atas'), ('bottom', 'Bawah'), ('left', 'Kiri'),
                                            ('right', 'Kanan'), ('free', 'Bebas')]),
        ('collapsed', 'Sembunyikan notch', 'saklar'),
        ('hide_fullscreen', 'Sembunyikan saat layar penuh', 'saklar'),
        ('over_panel', 'Tutupi taskbar' if WINDOWS else 'Tutupi panel', 'saklar'),
        ('pinned', 'Selalu paling atas', 'saklar'),
        ('always_show', 'Selalu tampil, juga saat tidak ada lagu', 'saklar'),
        ('movable', 'Bisa digeser (Ctrl + tarik)', 'saklar'),
        ('x', 'Dari kiri layar', 'angka', -30000, 30000, 1, 0),
        ('y', 'Dari atas layar', 'angka', -30000, 30000, 1, 0),
        ('width', 'Lebar', 'angka', 120, 10000, 5, 0),
        ('height', 'Tinggi', 'angka', 20, 10000, 1, 0),
    ]),
    ('Kunci pemutar', [
        ('lock', 'Kunci ke pemutar', 'saklar'),     # tulisannya diganti dengan nama pemutarnya
    ]),
    ('Lirik per kata', [
        ('word_timing', 'Utamakan lirik per kata', 'saklar'),
    ]),
    ('Folder lirik', [
        ('lyrics_folder', 'Folder berisi file .lrc', 'folder'),
    ]),
    ('Pembaruan', [
        ('auto_update', 'Perbarui otomatis', 'saklar'),
    ]),
])


CATATAN = {     # menurut judul bagian atau nama isian
    'lines': 'Baris lainnya disembunyikan. Ukuran notch tidak ikut berubah.',
    'countdown': 'Tiga titik terisi pelan-pelan selama tidak ada yang dinyanyikan, sampai lirik berikutnya mulai.',
    'sudachi': 'Sudachi membaca kanji dengan lebih tepat. Kalau dimatikan, romaji dibuat oleh paket Susur romaji; '
               'tanpa paket itu, lirik Jepang tampil tanpa romaji.',
    'no_lyrics': 'Tidak berlaku sekarang, karena "Selalu tampil, juga saat tidak ada lagu" menyala di halaman "Posisi dan ukuran".',
    'visualizer': 'Batangnya mengikuti semua suara yang keluar dari komputer ini, dengan warna lirik yang sudah '
                  'dinyanyikan. Suaranya tidak disimpan dan tidak dikirim ke mana pun.',
    'hide_fullscreen': 'Notch menghilang selama ada aplikasi layar penuh di layar yang sama, misalnya film atau game, lalu '
                       'muncul lagi sendiri.',
    'over_panel': 'Notch menempel tepat di batas layar di semua sisi, di atas taskbar. Klik biasa tetap sampai ke taskbar.'
                  if WINDOWS else 'Notch menempel tepat di batas layar di semua sisi, di atas panel. Di sisi atas ini selalu '
                  'berlaku. Klik biasa tetap sampai ke panel.',
    'arrange': 'Cara cepat: arahkan kursor ke notch, lalu tahan tombol Ctrl. Bingkai dan tombolnya baru terlihat saat itu. '
               'Tarik notch untuk memindahkannya, tarik tepinya untuk mengubah ukuran, dan gulir untuk ukuran huruf. '
               'Saklar ini menyalakannya tanpa Ctrl, sampai ikon centang di notch diklik.' if CTRL else
               'Tarik notch untuk memindahkannya, tarik tepinya untuk mengubah ukuran, dan gulir untuk ukuran '
               'huruf. Kalau sudah selesai, klik ikon centang di notch.',
    'Kunci pemutar': 'Selama dikunci, lirik tidak berpindah ke pemutar lain, juga saat lagunya dijeda. Kuncinya lepas sendiri '
                     'kalau pemutarnya ditutup atau Susur dibuka ulang. Tab di browser yang sama dihitung satu pemutar.',
    'Lirik per kata': 'Warnanya mengikuti tiap kata yang dinyanyikan, bukan rata sepanjang baris. LyricsPlus ditanya lebih '
                      'dulu, di mana pun urutannya, dan hanya kalau ia menyala. Tidak semua lagu punya waktu per kata.',
    'Folder lirik': 'Beri nama filenya "Artis - Judul.lrc". Folder ini dicari sebelum layanan di internet, dan '
                    'tidak ada yang dikirim ke mana pun.',
}


# halaman: (judul, ikon, [judul bagian])
HALAMAN = [
    ('Lirik', 'audio-x-generic-symbolic', ['Lirik']),
    ('Lagu ini', 'document-edit-symbolic', ['Lagu ini']),
    ('Tampilan', 'preferences-desktop-font-symbolic', ['Tampilan', 'Huruf']),
    ('Preset gaya', 'starred-symbolic', ['Gaya siap pakai', 'Preset Anda']),
    ('Warna', 'applications-graphics-symbolic', ['Warna']),
    ('Posisi dan ukuran', 'view-fullscreen-symbolic', ['Posisi dan ukuran']),
    ('Pemutar yang diikuti', 'media-playback-start-symbolic', ['Pemutar yang diikuti', 'Kunci pemutar']),
    ('Layanan lirik', 'network-workgroup-symbolic', ['Layanan lirik', 'Lirik per kata', 'Tambah server lirik', 'Folder lirik',
                                                            'Simpanan lirik']),
]
HALAMAN_PANDUAN = ('Panduan', 'help-browser-symbolic', ['Panduan'])
HALAMAN_PEMBARUAN = ('Pembaruan', 'view-refresh-symbolic', ['Pembaruan'])     # hanya di Windows


# di Linux warna dan bentuk alatnya mengikuti tema desktop; ini hanya untuk susunannya
GAYA_LINUX = b'''
.susur list, .susur .halaman { background: none; }
.susur .judul { font-size: 150%; font-weight: bold; }
.susur .bagian { font-weight: bold; }
.susur .redup { opacity: 0.7; }
.susur .kartu { background-color: @theme_base_color; border: 1px solid alpha(currentColor, 0.13); border-radius: 6px; padding: 6px 14px; min-height: 34px; }
.susur row { padding: 8px 10px; border-radius: 6px; margin: 1px 0; }
'''


TAMBAHAN = {     # yang bisa dipasang dari sini, hanya di Windows; di Linux lewat apt
    'Susur romaji': 'Romaji untuk lagu Jepang dan pinyin untuk lagu Mandarin. Unduhannya sekitar 5 MB.',
    'Susur Sudachi': 'Membaca kanji lagu Jepang dengan lebih tepat. Unduhannya sekitar 30 MB, dan butuh 115 MB di disk.',
}


def kartu_tambahan(box, tambahan, paket, lebar=44):
    """Kartu dengan tombol untuk mengunduh dan memasang satu tambahan. tambahan: Tambahan dari pembaruan.py."""
    kartu, isi = berkelas(Gtk.Box(spacing=20), 'kartu'), Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
    isi.set_margin_top(4)
    isi.set_margin_bottom(4)
    isi.pack_start(Gtk.Label(label=tr('Tambahan: {}').format(paket), xalign=0), False, False, 0)
    isi.pack_start(berkelas(Gtk.Label(label=tr(TAMBAHAN[paket]), xalign=0, wrap=True, max_width_chars=lebar), 'redup'),
                   False, False, 0)
    keadaan = Gtk.Label(xalign=0, wrap=True, max_width_chars=lebar, no_show_all=True)
    isi.pack_start(keadaan, False, False, 0)
    tombol = Gtk.Button(valign=Gtk.Align.CENTER)
    if paket == 'Susur romaji':      # yang disarankan
        berkelas(tombol, 'suggested-action')
    tombol.connect('clicked', lambda _: (tambahan.pasang(paket), segarkan()))
    kartu.pack_start(isi, True, True, 0)
    kartu.pack_start(tombol, False, False, 0)
    box.pack_start(kartu, False, False, 0)

    def segarkan():
        teks, tulisan, bisa = tambahan.tulisan(paket)
        keadaan.set_text(teks)
        keadaan.set_visible(bool(teks))
        tombol.set_label(tulisan)
        tombol.set_sensitive(bisa)
        return True

    segarkan()
    nomor = GLib.timeout_add(400, segarkan)
    kartu.connect('destroy', lambda _: GLib.source_remove(nomor))


def tema_linux(pilihan):
    """Pakai versi terang atau gelap dari tema desktop, misalnya Mint-Y-Aqua dan Mint-Y-Dark-Aqua. auto: ikut sistem."""
    atur = Gtk.Settings.get_default()
    for sifat in ('gtk-theme-name', 'gtk-application-prefer-dark-theme'):
        atur.reset_property(sifat)
    if pilihan == 'auto':
        return
    nama = atur.get_property('gtk-theme-name')
    dasar = re.sub('-dark(er)?(?=-|$)', '', nama, flags=re.I)
    calon = [dasar]
    if pilihan == 'dark':
        bagian = dasar.split('-')
        calon = ['-'.join(bagian[:i] + [d] + bagian[i:]) for i in range(len(bagian), 0, -1) for d in ('Dark', 'dark')]
    folder = [os.path.expanduser('~/.themes'), *(os.path.join(d, 'themes') for d in
                                                 [GLib.get_user_data_dir(), *GLib.get_system_data_dirs()])]
    ada = [c for c in calon if any(os.path.exists(os.path.join(f, c, 'gtk-3.0')) for f in folder)]
    # Adwaita selalu ada di GTK, dan punya kedua versinya
    atur.set_property('gtk-theme-name', ada[0] if ada else 'Adwaita')
    atur.set_property('gtk-application-prefer-dark-theme', pilihan == 'dark')


def tata(jendela, tema, css=[]):
    """Warna, bentuk, dan ikon untuk satu jendela Susur. Dipanggil sebelum ditampilkan."""
    if WINDOWS:
        gaya_windows.pasang(tema)
        gaya_windows.kepala(jendela)
        return
    tema_linux(tema)
    # dialog: tidak ditata otomatis oleh penata jendela seperti Cortile, jadi bisa dipindah
    jendela.set_type_hint(Gdk.WindowTypeHint.DIALOG)
    gambar = tray.ikon('susur')
    (jendela.set_icon_from_file if os.path.isabs(gambar) else jendela.set_icon_name)(gambar)
    berkelas(jendela, 'susur')
    if not css:
        css.append(Gtk.CssProvider())
        css[0].load_from_data(GAYA_LINUX)
        Gtk.StyleContext.add_provider_for_screen(jendela.get_screen(), css[0], Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)


def berkelas(w, *kelas):
    for k in kelas:
        w.get_style_context().add_class(k)
    return w


def tanya(induk, judul, penjelasan, tombol, lanjut, merusak=True):
    """Kotak konfirmasi. lanjut() dipanggil hanya kalau pengguna setuju."""
    d = Gtk.Dialog(title='Susur', transient_for=induk, modal=True, resizable=False)
    if WINDOWS:
        gaya_windows.kepala(d)
    isi = d.get_content_area()
    isi.set_property('border-width', 0)
    kotak = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin_top=22,
                    margin_bottom=20, margin_start=24, margin_end=24)
    kepala = Gtk.Label(xalign=0, wrap=True, max_width_chars=38)
    kepala.set_markup(f'<span weight="bold" size="large">{GLib.markup_escape_text(judul)}</span>')
    kotak.pack_start(kepala, False, False, 0)
    kotak.pack_start(Gtk.Label(label=penjelasan, xalign=0, wrap=True, width_chars=44,
                               max_width_chars=44), False, False, 0)
    baris = Gtk.Box(spacing=10, homogeneous=True, margin_top=10)
    batal, ya = Gtk.Button(label=tr('Batal')), Gtk.Button(label=tombol)
    ya.get_style_context().add_class('destructive-action' if merusak else 'suggested-action')
    batal.connect('clicked', lambda _: d.response(Gtk.ResponseType.CANCEL))
    ya.connect('clicked', lambda _: d.response(Gtk.ResponseType.OK))
    baris.pack_start(batal, True, True, 0)
    baris.pack_start(ya, True, True, 0)
    kotak.pack_start(baris, False, False, 0)
    isi.pack_start(kotak, True, True, 0)

    def jawab(_, jawaban):
        d.destroy()
        if jawaban == Gtk.ResponseType.OK:
            lanjut()

    d.connect('response', jawab)
    d.show_all()
    batal.grab_focus()      # Enter yang tidak sengaja berarti batal
    return d


def tersalin(tombol):
    """Kabarkan di tombolnya sebentar bahwa liriknya sudah disalin."""
    tulisan = tombol.get_label()
    if tulisan == tr('Disalin'):
        return
    tombol.set_label(tr('Disalin'))
    nomor = GLib.timeout_add(1500, lambda: tombol.disconnect(batal) or tombol.set_label(tulisan) and False)
    batal = tombol.connect('destroy', lambda _: GLib.source_remove(nomor))


def contoh_gaya(w, cr, gaya):
    """Notch kecil dengan judul dan satu baris lirik dalam gaya itu. gaya kosong: slot yang belum diisi."""
    lebar, tinggi = w.get_allocated_width(), w.get_allocated_height()
    cr.arc(8, 8, 8, math.pi, 1.5 * math.pi)
    cr.arc(lebar - 8, 8, 8, 1.5 * math.pi, 0)
    cr.arc(lebar - 8, tinggi - 8, 8, 0, 0.5 * math.pi)
    cr.arc(8, tinggi - 8, 8, 0.5 * math.pi, math.pi)
    cr.close_path()
    if not gaya:
        cr.set_source_rgba(0.5, 0.5, 0.5, 0.18)
        cr.fill()
        warna = w.get_style_context().get_color(Gtk.StateFlags.INSENSITIVE)
        tulisan = [(tinggi / 2, 13, 'Sans', 'center', [(tr('kosong'), [*warna])])]
    else:
        cr.set_source_rgba(*gaya.get('background', [0, 0, 0, 1]))
        cr.fill_preserve()
        if gaya.get('title') and gaya.get('title_background', [0, 0, 0, 0])[3]:
            cr.save()
            cr.clip()
            cr.rectangle(0, 0, lebar, 21)
            cr.set_source_rgba(*gaya['title_background'])
            cr.fill()
            cr.restore()
        cr.new_path()
        font = gaya.get('font', 'Sans')
        tulisan = [(37 if gaya.get('title') else tinggi / 2, 13, font, gaya.get('align'), [
            (tr('Contoh '), gaya.get('sung_color', [1, 1, 1, 1])), (tr('lirik'), gaya.get('text_color', [1, 1, 1, 1]))])]
        if gaya.get('title'):
            besar = 13 * gaya['title_size'] / gaya['size'] if gaya.get('title_size') and gaya.get('size') else 10
            tulisan.append((12, max(7, min(15, besar)), gaya.get('title_font') or font, gaya.get('title_align'), [
                (tr('Judul lagu'), gaya.get('title_color', [1, 1, 1, 1]))]))
    for y, ukuran, font, rata, potongan in tulisan:
        tata = []
        for teks, warna in potongan:
            lay = w.create_pango_layout(teks)
            fd = Pango.FontDescription(font + (' Bold' if gaya else ''))
            fd.set_absolute_size(ukuran * Pango.SCALE)
            lay.set_font_description(fd)
            tata.append((lay, warna, *lay.get_size()))
        sisa = lebar - 20 - sum(t[2] for t in tata) / Pango.SCALE
        x = 10 + sisa * {'left': 0, 'right': 1}.get(rata, 0.5)
        for lay, warna, lw, lh in tata:
            cr.move_to(x, y - lh / Pango.SCALE / 2)
            cr.set_source_rgba(*warna)
            PangoCairo.show_layout(cr, lay)
            x += lw / Pango.SCALE


def gaya_siap(daftar, pakai):
    """Contoh gaya siap pakai, tiga sebaris. daftar: [(nama, gaya)]. pakai(gaya): dipanggil saat diklik."""
    kisi = Gtk.Grid(column_spacing=12, row_spacing=12, column_homogeneous=True)
    for i, (nama, gaya) in enumerate(daftar):
        kotak = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin_top=4)
        contoh = Gtk.DrawingArea(height_request=56)
        contoh.connect('draw', lambda w, cr, g=gaya: contoh_gaya(w, cr, g))
        kotak.pack_start(contoh, False, False, 0)
        kotak.pack_start(Gtk.Label(label=tr(nama)), False, False, 0)
        tombol = Gtk.Button(hexpand=True)
        tombol.add(kotak)
        tombol.connect('clicked', lambda _, g=gaya: pakai(g))
        kisi.attach(tombol, i % 3, i // 3, 1, 1)
    return kisi


class Preset(Gtk.Box):
    """Satu slot preset: contoh gaya, nama, dan tombol pakai, simpan, hapus."""

    def __init__(self, nomor, data, ambil_gaya, pakai, berubah):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.nomor, self.data = nomor, data
        self.ambil_gaya, self.pakai, self.berubah = ambil_gaya, pakai, berubah
        self.contoh = Gtk.DrawingArea(height_request=56)
        self.contoh.connect('draw', self.gambar)
        self.nama = Gtk.Entry(width_chars=14, max_length=30)
        self.nama.connect('activate', self.ganti_nama)
        self.nama.connect('focus-out-event', lambda *_: self.ganti_nama() or False)
        tombol = Gtk.Box(spacing=6)
        self.t_pakai = Gtk.Button(label=tr('Pakai'))
        self.t_simpan = Gtk.Button(label=tr('Simpan'), tooltip_text=tr('Simpan gaya sekarang di slot ini'))
        self.t_hapus = Gtk.Button.new_from_icon_name('user-trash-symbolic', Gtk.IconSize.BUTTON)
        self.t_hapus.set_tooltip_text(tr('Kosongkan slot ini'))
        self.t_pakai.connect('clicked', lambda _: self.pakai(self.data))
        self.t_simpan.connect('clicked', self.simpan)
        self.t_hapus.connect('clicked', self.hapus)
        tombol.pack_start(self.t_pakai, True, True, 0)
        tombol.pack_start(self.t_simpan, True, True, 0)
        tombol.pack_start(self.t_hapus, False, False, 0)
        for w in (self.contoh, self.nama, tombol):
            self.pack_start(w, False, False, 0)
        self.tampil()

    def tampil(self):
        ada = bool(self.data)
        self.nama.set_text(self.data['nama'] if ada else '')
        self.nama.set_placeholder_text(f'Preset {self.nomor}')
        self.t_pakai.set_sensitive(ada)
        self.t_hapus.set_sensitive(ada)
        self.contoh.queue_draw()

    def gambar(self, w, cr):
        contoh_gaya(w, cr, self.data['isi'] if self.data else {})

    def ganti_nama(self, *_):
        nama = self.nama.get_text().strip()
        if self.data and nama and nama != self.data['nama']:
            self.data['nama'] = nama
            self.berubah()

    def simpan(self, _):
        nama = self.nama.get_text().strip() or f'Preset {self.nomor}'

        def lanjut():
            self.data = {'nama': nama, **self.ambil_gaya()}
            self.tampil()
            self.berubah()

        if self.data:
            tanya(self.get_toplevel(), tr('Timpa "{}"?').format(self.data['nama']),
                  tr('Gaya yang tersimpan di slot ini diganti dengan gaya notch sekarang.'), tr('Timpa'), lanjut)
        else:
            lanjut()

    def hapus(self, _):
        def lanjut():
            self.data = None
            self.tampil()
            self.berubah()

        tanya(self.get_toplevel(), tr('Hapus "{}"?').format(self.data['nama']),
              tr('Slot ini dikosongkan. Tampilan notch sekarang tidak berubah.'), tr('Hapus'), lanjut)


class Warna(Gtk.Box):
    """Contoh warna yang membuka pemilih, dan eyedropper untuk mengambil warna dari layar."""

    def __init__(self, judul, kirim):
        super().__init__(spacing=6)
        self.judul, self.kirim, self.nilai, self.dialog = judul, kirim, [0, 0, 0, 1], None
        self.contoh = Gtk.DrawingArea(width_request=44, height_request=18)
        self.contoh.connect('draw', self.gambar)
        pilih = Gtk.Button(tooltip_text=tr('Pilih warna'))
        pilih.add(self.contoh)
        pilih.connect('clicked', self.pilih)
        ambil = Gtk.Button.new_from_icon_name('color-select-symbolic', Gtk.IconSize.BUTTON)
        ambil.set_tooltip_text(tr('Ambil warna dari layar (Esc untuk batal)'))
        ambil.connect('clicked', self.ambil)
        self.pack_start(pilih, False, False, 0)
        if not (WINDOWS or WAYLAND):     # di sana klik di jendela lain tidak bisa ditangkap
            self.pack_start(ambil, False, False, 0)

    def tampil(self, nilai):
        self.nilai = list(nilai)
        self.contoh.queue_draw()

    def gambar(self, w, cr):
        lebar, tinggi = w.get_allocated_width(), w.get_allocated_height()
        for i in range(0, lebar, 6):        # kotak-kotak di belakang warna tembus pandang
            for j in range(0, tinggi, 6):
                cr.set_source_rgb(*[0.75 if (i + j) // 6 % 2 else 0.45] * 3)
                cr.rectangle(i, j, 6, 6)
                cr.fill()
        cr.set_source_rgba(*self.nilai)
        cr.paint()

    def pilih(self, _):
        awal = self.nilai
        d = self.dialog = Gtk.ColorChooserDialog(title=self.judul, transient_for=self.get_toplevel(),
                                                 modal=True, use_alpha=True)
        # yang tembus pandang penuh dibuka pekat, supaya warna pilihannya terlihat
        d.set_rgba(Gdk.RGBA(*awal[:3], awal[3] or 1))
        if WINDOWS:
            gaya_windows.kepala(d)
        d.set_property('show-editor', True)     # langsung ke warna yang sedang dipakai

        def berubah(*_):
            baru = [round(c, 3) for c in d.get_rgba()]
            if baru != self.nilai:
                self.kirim(baru)

        def selesai(_, jawaban):
            if jawaban == Gtk.ResponseType.OK:
                berubah()
            else:
                self.kirim(awal)
            self.dialog = None
            d.destroy()

        d.connect('notify::rgba', berubah)
        d.connect('response', selesai)
        d.show()

    def ambil(self, _):
        """Tunggu satu klik di mana saja, lalu pakai warna piksel di situ."""
        jendela = self.get_toplevel()
        seat = self.get_display().get_default_seat()
        sinyal, terambil = [], []

        def lepas():
            seat.ungrab()
            for s in sinyal:
                jendela.disconnect(s)
            sinyal.clear()

        def tekan(_, e):
            if e.button == 1 and e.type == Gdk.EventType.BUTTON_PRESS:
                terambil.append(True)
                titik = Gdk.pixbuf_get_from_window(Gdk.get_default_root_window(),
                                                   int(e.x_root), int(e.y_root), 1, 1)
                if titik:       # kepekatan tetap, kecuali warnanya tadi tidak terlihat sama sekali
                    rgb = [round(c / 255, 3) for c in titik.get_pixels()[:3]]
                    self.kirim(rgb + [self.nilai[3] or 1])
            return True

        def lepas_tombol(*_):
            # tunggu tombol dilepas supaya klik tidak bocor; pelepasan dari klik ikon ini diabaikan
            if terambil:
                lepas()
            return True

        def tuts(_, e):
            if e.keyval == Gdk.KEY_Escape:
                lepas()
            return True

        hasil = seat.grab(jendela.get_window(), Gdk.SeatCapabilities.ALL, False,
                          Gdk.Cursor.new_from_name(self.get_display(), 'crosshair'), None, None)
        if hasil == Gdk.GrabStatus.SUCCESS:
            sinyal += [jendela.connect('button-press-event', tekan),
                       jendela.connect('button-release-event', lepas_tombol),
                       jendela.connect('key-press-event', tuts)]


class Daftar(Gtk.Grid):
    """Daftar bersaklar. isi(): [(kode, nama, menyala, bisa dihapus)]. saklar(kode, menyala): dipanggil saat diubah.
    hapus(kode): untuk baris yang bisa dihapus.
    pindah(kode, langkah): kalau ada, tiap baris punya tombol untuk naik dan turun."""

    RINGKAS = Gtk.CssProvider()
    RINGKAS.load_from_data(b'button { padding: 0 4px; min-height: 22px; }')

    def __init__(self, isi, saklar, hapus, pindah=None):
        super().__init__(column_spacing=6, row_spacing=12)
        self.isi, self.saklar, self.hapus, self.pindah, self.kini = isi, saklar, hapus, pindah, None
        self.sync()

    def sync(self):
        baru = self.isi()
        nama = [(*b[:2], b[3]) for b in baru]
        if nama == self.kini:       # cukup samakan saklarnya
            self.busy = True
            for s, (_, _, nyala, _) in zip(self.sakelar, baru):
                s.set_active(nyala)
            self.busy = False
            return
        self.kini, self.sakelar, self.busy = nama, [], False
        for w in self.get_children():
            w.destroy()
        for i, (kode, nama, nyala, bisa_dihapus) in enumerate(baru):
            self.attach(Gtk.Label(label=nama, xalign=0, hexpand=True, max_width_chars=24,
                                  ellipsize=Pango.EllipsizeMode.END, tooltip_text=nama), 0, i, 1, 1)
            if self.pindah:
                for kolom, (langkah, gambar, tip) in enumerate((
                        (-1, 'go-up-symbolic', tr('Tanyai lebih dulu')),
                        (1, 'go-down-symbolic', tr('Tanyai belakangan'))), 1):
                    t = self.tombol(gambar, tip, lambda _, k=kode, n=langkah: self.pindah(k, n))
                    t.set_sensitive(0 <= i + langkah < len(baru))
                    self.attach(t, kolom, i, 1, 1)
            if bisa_dihapus:
                self.attach(self.tombol('user-trash-symbolic', tr('Hapus dari daftar'),
                                        lambda _, k=kode: self.hapus(k)), 3, i, 1, 1)
            s = Gtk.Switch(active=nyala, valign=Gtk.Align.CENTER, halign=Gtk.Align.END)
            s.connect('notify::active', lambda s, _, k=kode: self.busy or self.saklar(k, s.get_active()))
            self.sakelar.append(s)
            self.attach(s, 4, i, 1, 1)
        self.show_all()

    def tombol(self, gambar, tip, tekan):
        t = Gtk.Button.new_from_icon_name(gambar, Gtk.IconSize.BUTTON)
        t.set_relief(Gtk.ReliefStyle.NONE)
        t.get_style_context().add_provider(self.RINGKAS, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        t.set_tooltip_text(tip)
        t.connect('clicked', tekan)
        return t


class LaguIni(Gtk.Box):
    """Halaman "Lagu ini": untuk lirik yang salah. Isinya mengikuti lagu yang sedang diputar.
    lagu: Song dari utama.py; state() memberi keadaannya, yang lain dipanggil saat tombolnya ditekan."""

    LANGKAH = 0.5       # detik

    def __init__(self, lagu):
        tegak = Gtk.Orientation.VERTICAL
        super().__init__(orientation=tegak, spacing=4)
        self.lagu, self.busy, self.baris = lagu, False, []      # baris: [(calon, kartu, tombol)]
        self.lebar = Gtk.SizeGroup(mode=Gtk.SizeGroupMode.HORIZONTAL)

        def label(*kelas, **lain):
            return berkelas(Gtk.Label(xalign=0, wrap=True, max_width_chars=50, **lain), *kelas)

        def kartu(*alat):
            k = berkelas(Gtk.Box(spacing=12), 'kartu')
            for i, w in enumerate(alat):
                w.set_valign(Gtk.Align.CENTER)
                k.pack_start(w, not i, not i, 0)
            self.isi.pack_start(k, False, False, 0)

        def tombol(tulisan, tekan):
            t = Gtk.Button(label=tulisan)
            t.connect('clicked', lambda _: tekan())
            return t

        self.tanpa_lagu = label('redup', label=tr('Tidak ada lagu yang diputar'))
        self.isi = Gtk.Box(orientation=tegak, spacing=4)
        self.judul, self.artis, self.keadaan = label('bagian'), label('redup'), label('redup')
        nama = Gtk.Box(orientation=tegak, spacing=2)
        for w in (self.judul, self.artis, self.keadaan):
            nama.pack_start(w, False, False, 0)
        self.t_otomatis = tombol(tr('Kembalikan ke otomatis'), lagu.automatic)
        kartu(nama, self.t_otomatis)
        self.geseran = Gtk.Label(width_chars=9)
        self.t_kurang = tombol(self.angka(-self.LANGKAH), lambda: lagu.nudge(-self.LANGKAH))
        self.t_tambah = tombol(self.angka(self.LANGKAH), lambda: lagu.nudge(self.LANGKAH))
        geser = Gtk.Box(orientation=tegak, spacing=2)
        geser.pack_start(label(label=tr('Geser waktu untuk lagu ini')), False, False, 0)
        geser.pack_start(label('redup', label=tr('Tambah kalau lirik telat, kurangi kalau mendahului lagu.')), False, False, 0)
        kartu(geser, self.t_kurang, self.geseran, self.t_tambah)
        self.sembunyi = Gtk.Switch()
        self.sembunyi.connect('notify::active', lambda s, _: self.busy or lagu.hide(s.get_active()))
        kartu(label(label=tr('Jangan tampilkan lirik untuk lagu ini')), self.sembunyi)
        self.isi.pack_start(label('bagian', margin_top=14, margin_bottom=4, label=tr('Ganti lirik')), False, False, 0)
        self.hasil = label()
        self.t_cari = berkelas(tombol(tr('Cari lirik'), lagu.search), 'suggested-action')
        kartu(self.hasil, self.t_cari)
        self.daftar = Gtk.Box(orientation=tegak, spacing=4)
        self.isi.pack_start(self.daftar, False, False, 0)
        self.catatan = label('redup', margin_top=8)
        self.isi.pack_start(self.catatan, False, False, 0)
        dari_file = Gtk.Box(orientation=tegak, spacing=2, margin_top=2)
        self.file = label('redup')
        for w in (label(label=tr('Pakai file .lrc dari komputer ini')), self.file):
            dari_file.pack_start(w, False, False, 0)
        self.t_file = tombol(tr('Pilih file…'), self.pilih_file)
        kartu(dari_file, self.t_file)
        self.isi.pack_start(label('bagian', margin_top=14, margin_bottom=4, label=tr('Lirik lagu ini')), False, False, 0)
        self.t_lengkap = tombol(tr('Buka'), lagu.full)
        kartu(label(label=tr('Lihat seluruh liriknya di satu jendela')), self.t_lengkap)
        self.t_salin = tombol(tr('Lirik saja'), lambda: self.salin(self.t_salin, False))
        self.t_salin_romaji = tombol(tr('Dengan romanisasi'), lambda: self.salin(self.t_salin_romaji, True))
        kartu(label(label=tr('Salin lirik')), self.t_salin, self.t_salin_romaji)
        for w in (self.tanpa_lagu, self.isi):
            w.show_all()
            w.set_no_show_all(True)     # yang tampil hanya salah satunya
            self.pack_start(w, False, False, 0)

    def pilih_file(self):
        k, untuk = self.lagu.state(), self.lagu.playing()
        if not k:
            return
        d = Gtk.FileChooserNative.new(tr('Pilih file .lrc untuk "{}"').format(k['judul']), self.get_toplevel(),
                                      Gtk.FileChooserAction.OPEN, None, None)
        for nama, *pola in ((tr('Lirik (.lrc)'), '*.lrc', '*.LRC'), (tr('Semua file'), '*')):
            saring = Gtk.FileFilter()
            saring.set_name(nama)
            for p in pola:
                saring.add_pattern(p)
            d.add_filter(saring)
        if k['folder']:
            d.set_current_folder(k['folder'])
        if d.run() == Gtk.ResponseType.ACCEPT and d.get_filename():
            self.lagu.load(d.get_filename(), untuk)
        d.destroy()

    def salin(self, tombol, romaji):
        self.lagu.copy(romaji)
        tersalin(tombol)

    @staticmethod
    def angka(detik):
        s = f'{abs(detik):.1f}'
        return ('+' if detik > 0 else '\u2212' if detik < 0 else '') + (s.replace('.', ',') if bahasa.kode == 'id' else s)

    def sync(self):
        k = self.lagu.state()
        self.tanpa_lagu.set_visible(not k)
        self.isi.set_visible(bool(k))
        if not k:
            return
        self.busy = True
        self.judul.set_text(k['judul'])
        self.artis.set_text(self.rincian(k['artis'], k['durasi']))
        self.artis.set_visible(bool(self.artis.get_text()))
        self.keadaan.set_text(
            tr('Liriknya tidak ditampilkan.') if k['sembunyi'] else
            tr('Memakai lirik pilihan Anda dari {}.').format(k['dari']) if k['dari'] else
            tr('Memakai lirik yang dipilih otomatis.') if k['ada'] else
            tr('Lirik lagu ini tidak dicari otomatis.') if k['dilewati'] else
            tr('Layanan lirik tidak bisa dihubungi') if k['kosong'] == 'failed' else
            tr('Lirik tidak ditemukan') if k['kosong'] else tr('Mencari lirik…'))
        self.t_otomatis.set_sensitive(k['diubah'])
        self.t_salin.set_sensitive(k['ada'])
        self.t_salin_romaji.set_sensitive(k['ada'] and k['romaji'])
        self.geseran.set_text(tr('{} detik').format(self.angka(k['geser'])))
        self.sembunyi.set_active(k['sembunyi'])
        self.t_cari.set_sensitive(bool(k['layanan']) and not k['radio'])
        hasil = (tr('Mencari lirik…') if k['mencari'] else
                 tr('Pilih lirik yang benar.') if k['calon'] else
                 tr('Tidak ada lirik lain yang ditemukan.') if k['sudah'] else tr('Cari lirik lain untuk lagu ini'))
        if k['gagal']:
            hasil += '\n' + tr('Tidak bisa dihubungi: {}').format(', '.join(k['gagal']))
        self.hasil.set_text(hasil)
        self.t_file.set_sensitive(not k['radio'])
        self.file.set_text(
            tr('{} tidak bisa dipakai: tidak ada baris yang punya waktu, misalnya [00:12.50].').format(k['salah_file'])
            if k['salah_file'] else
            tr('Hanya untuk lagu ini. Isinya disalin dan tidak dikirim ke mana pun. Kalau filenya diubah, pilih lagi.'))
        self.catatan.set_text(
            tr('Siaran radio tidak melaporkan waktu lagunya, jadi liriknya tidak bisa diikuti.') if k['radio'] else
            tr('Tidak ada layanan lirik yang menyala. Nyalakan di halaman "Layanan lirik".') if not k['layanan'] else
            tr('Saat tombol ini ditekan, judul, artis, album, dan durasi lagu ini dikirim ke: {}.').format(
                ', '.join(k['layanan'])))
        if [b[0] for b in self.baris] != k['calon'][:len(self.baris)]:      # pencarian baru
            for _, kartu, _ in self.baris:
                kartu.destroy()
            self.baris = []
        for c in k['calon'][len(self.baris):]:
            self.tambah(c)
        for (_, _, tombol), dipakai in zip(self.baris, k['dipakai']):
            tombol.set_label(tr('Dipakai') if dipakai else tr('Pakai'))
        self.busy = False

    @staticmethod
    def rincian(artis, durasi, *lain):
        return ' · '.join(x for x in (artis, durasi and f'{durasi // 60}:{durasi % 60:02}', *lain) if x)

    def tambah(self, c):
        """Satu calon: judul, artis, durasi, nama layanan, dan baris pertama liriknya."""
        kartu = berkelas(Gtk.Box(spacing=12), 'kartu')
        tulisan = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, valign=Gtk.Align.CENTER)
        pertama = next((t for t in c.lirik[1] if t != '♪'), '♪')
        for isi, kelas in ((c.judul, 'bagian'), (self.rincian(c.artis, c.durasi, c.dari, sumber.ada_kata(c.lirik) and tr('per kata')), 'redup'), (f'“{pertama}”', '')):
            w = Gtk.Label(label=isi, xalign=0, max_width_chars=50, ellipsize=Pango.EllipsizeMode.END, tooltip_text=isi)
            tulisan.pack_start(berkelas(w, *kelas.split()), False, False, 0)
        tombol = Gtk.Button(valign=Gtk.Align.CENTER)
        tombol.connect('clicked', lambda _: self.lagu.use(c))
        self.lebar.add_widget(tombol)
        kartu.pack_start(tulisan, True, True, 0)
        kartu.pack_start(tombol, False, False, 0)
        kartu.show_all()
        self.daftar.pack_start(kartu, False, False, 0)
        self.baris.append((c, kartu, tombol))


class Pengaturan(Gtk.Window):
    LEBAR, TINGGI = 860, 620        # dikecilkan kalau layarnya tidak cukup
    terakhir = 0                    # halaman yang terakhir dibuka

    def __init__(self, get, set_, bawaan, ambil_gaya, pakai_gaya, presets, simpan_presets,
                 siap, pakai_siap, pemutar, ikuti, layanan, tutup, lupakan, pembaruan, lagu, tambahan=None):
        """get(): nilai sekarang (dict). set_(nama, nilai): pakai dan simpan.
        bawaan(): kembalikan semuanya. ambil_gaya() dan pakai_gaya(preset): untuk slot preset.
        siap: [(nama, gaya)] siap pakai. pakai_siap(gaya).
        pemutar(): [(id, nama, diikuti, bisa dihapus)]. ikuti(id, menyala). lupakan(id): hapus dari daftar.
        layanan(): [(kode, menyala)].
        tutup(): hentikan Susur. pembaruan: utas dari pembaruan.py, atau None. lagu: Song dari utama.py.
        tambahan: Tambahan dari pembaruan.py, atau None."""
        super().__init__(title=tr('Pengaturan Susur'))
        self.pembaruan, self.lagu, self.tambahan = pembaruan, LaguIni(lagu), tambahan
        self.bahasa = bahasa.kode       # teksnya tetap; ganti bahasa berarti buat jendela baru
        self.get, self.set_, self.bawaan, self.busy = get, set_, bawaan, False
        self.tema = get()['theme']
        tata(self, self.tema)
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK)
        self.isi, self.alat = {}, {}

        def simpan_layanan(daftar):
            set_('sources', [k if nyala else '-' + k for k, nyala in daftar])

        def saklar_layanan(kode, nyala):
            simpan_layanan([(k, nyala if k == kode else v) for k, v in layanan()])

        def pindah_layanan(kode, langkah):
            daftar = layanan()
            i = [k for k, _ in daftar].index(kode)
            daftar.insert(i + langkah, daftar.pop(i))
            simpan_layanan(daftar)

        def hapus_layanan(kode):
            simpan_layanan([b for b in layanan() if b[0] != kode])

        def tambah_layanan(_):
            alamat = sumber.server(self.alamat.get_text())
            sudah = alamat in ('https://lrclib.net', *(k for k, _ in layanan()))
            self.salah.set_text('' if alamat and not sudah else tr('Server ini sudah ada di daftar.') if sudah else
                                tr('Alamat ini tidak bisa dipakai. Contoh yang benar: https://lirik.example.com'))
            if alamat and not sudah:
                tanya(self, tr('Tambahkan {}?').format(sumber.layanan(alamat)[0]),
                      tr('Judul, artis, album, dan durasi lagu yang diputar akan dikirim ke server ini, dan pengelolanya '
                         'bisa melihat alamat IP Anda. Tambahkan hanya server yang Anda percayai.'), tr('Tambahkan'),
                      lambda: (self.alamat.set_text(''), simpan_layanan([*layanan(), (alamat, True)])), merusak=False)

        self.pemutar = Daftar(pemutar, ikuti, lupakan)
        self.layanan = Daftar(lambda: [(k, sumber.layanan(k)[0], v, k not in sumber.LAYANAN) for k, v in layanan()],
                              saklar_layanan, hapus_layanan, pindah_layanan)
        self.alamat = Gtk.Entry(hexpand=True, placeholder_text='https://', max_length=300)
        self.salah = Gtk.Label(xalign=0, wrap=True, max_width_chars=50, no_show_all=True)
        self.salah.connect('notify::label', lambda w, _: w.set_visible(bool(w.get_text())))
        t_tambah = Gtk.Button(label=tr('Tambahkan'))
        for w, sinyal in ((self.alamat, 'activate'), (t_tambah, 'clicked')):
            w.connect(sinyal, tambah_layanan)
        self.alamat.connect('changed', lambda _: self.salah.set_text(''))
        baris = Gtk.Box(spacing=10)
        baris.pack_start(self.alamat, True, True, 0)
        baris.pack_start(t_tambah, False, False, 0)
        tambah = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        tambah.pack_start(baris, False, False, 0)
        tambah.pack_start(self.salah, False, False, 0)
        self.isi['players'] = lambda _: self.pemutar.sync()
        self.isi['sources'] = lambda _: self.layanan.sync()
        self.daftar = (
                (tr('Pemutar yang diikuti'), self.pemutar, tr(
                    'Matikan aplikasi yang tidak boleh diambil lagunya, misalnya game; apa yang diputarnya lalu tidak dibaca. '
                    'Aplikasi lain muncul di sini setelah memutar sesuatu, kalau ia melapor ke kontrol media sistem. '
                    'Browser mati secara bawaan, karena judul yang diputar dikirim ke layanan lirik yang menyala.')),
                (tr('Layanan lirik'), self.layanan, tr(
                    'Ditanya dari atas kalau lirik tidak ada di Limusic atau di file .lrc. Judul, artis, '
                    'album, dan durasi lagu dikirim ke layanan yang menyala. Liriknya milik pihak ketiga, bukan '
                    'dari Susur, dan bisa saja salah atau tidak lengkap.')),
                (tr('Tambah server lirik'), tambah, tr(
                    'Untuk server yang kompatibel dengan LRCLIB, misalnya yang Anda jalankan sendiri. '
                    'Alamatnya harus https, kecuali server di komputer ini.')))
        self.kotak_siap = gaya_siap(siap, pakai_siap)
        self.presets = [Preset(i + 1, data, ambil_gaya, pakai_gaya,
                               lambda: simpan_presets([p.data for p in self.presets]))
                        for i, data in enumerate(presets)]
        self.kotak_preset = Gtk.Box(spacing=18, homogeneous=True)
        for p in self.presets:
            self.kotak_preset.pack_start(p, True, True, 0)
        self.t_bawaan = Gtk.Button(label=tr('Kembalikan ke bawaan'))
        self.t_bawaan.connect('clicked', self.tanya_bawaan)
        self.t_tutup = Gtk.Button(label=tr('Keluar dari Susur'))
        self.t_tutup.connect('clicked', lambda _: tanya(
            self, tr('Keluar dari Susur?'),
            tr('Susur berhenti sepenuhnya, termasuk prosesnya di latar belakang. Buka lagi dari menu Start.')
            if WINDOWS else
            tr('Susur berhenti sepenuhnya, termasuk prosesnya di latar belakang. Buka lagi dari menu aplikasi.'),
            tr('Keluar'), tutup))
        luar = self.susun_halaman()
        self.add(luar)
        self.sync()
        luar.show_all()
        # baru bisa dipilih setelah ditampilkan
        self.menu.select_row(self.menu.get_row_at_index(Pengaturan.terakhir))

    def susun_halaman(self):
        """Menu di kiri dan satu halaman di kanan, supaya muat di layar kecil."""
        tegak = Gtk.Orientation.VERTICAL
        daftar = {judul: (isi, catatan) for judul, isi, catatan in self.daftar}
        self.menu, tumpukan = Gtk.ListBox(), Gtk.Stack()
        self.halaman = [*HALAMAN, *[HALAMAN_PEMBARUAN] * bool(self.pembaruan), HALAMAN_PANDUAN]
        for nomor, (nama, ikon, bagian) in enumerate(self.halaman):
            baris = Gtk.Box(spacing=12)
            baris.pack_start(Gtk.Image.new_from_icon_name(ikon, Gtk.IconSize.MENU), False, False, 0)
            baris.pack_start(Gtk.Label(label=tr(nama), xalign=0), True, True, 0)
            self.menu.add(baris)
            box = Gtk.Box(orientation=tegak, spacing=4, margin_top=16, margin_bottom=20, margin_start=12, margin_end=24)
            box.pack_start(berkelas(Gtk.Label(label=tr(nama), xalign=0, margin_bottom=10), 'judul'), False, False, 0)
            for judul in bagian:
                if judul == 'Lagu ini':
                    box.pack_start(self.lagu, False, False, 0)
                    continue
                if judul == 'Panduan':
                    self.isi_panduan(box)
                    continue
                if judul != nama:
                    box.pack_start(berkelas(Gtk.Label(label=tr(judul), xalign=0, margin_top=14, margin_bottom=4),
                                            'bagian'), False, False, 0)
                if judul == 'Simpanan lirik':
                    self.kartu_simpanan(box)
                    continue
                if judul in ISIAN:
                    sembunyi = SEMBUNYI if romaji.ada('sudachipy') else (*SEMBUNYI, 'sudachi')
                    for isi in ISIAN[judul]:
                        if isi[0] == 'sudachi' and self.tambahan:
                            for paket in TAMBAHAN:
                                if not self.tambahan.ada(paket):
                                    kartu_tambahan(box, self.tambahan, paket)
                        kartu = self.kartu(*isi)
                        box.pack_start(kartu, False, False, 0)
                        bagiannya = [kartu, *[self.catatan(box, tr(CATATAN[k]), 12) for k in isi[:1] if k in CATATAN]]
                        for w in bagiannya:     # disembunyikan, bukan dibuang: sync() tetap mengisi nilainya
                            w.set_no_show_all(isi[0] in sembunyi)
                        if isi[0] == 'sudachi':
                            self.soal_sudachi = bagiannya
                        elif isi[0] == 'no_lyrics':     # hanya tampil selama tidak berlaku, lihat sync()
                            self.tak_berlaku = bagiannya[1]
                            self.tak_berlaku.set_no_show_all(True)
                    if judul == 'Pembaruan':
                        self.kartu_pembaruan(box)
                    if judul in CATATAN:
                        self.catatan(box, tr(CATATAN[judul]))
                    continue
                if judul == 'Gaya siap pakai':
                    isi, catatan = self.kotak_siap, tr(
                        'Klik satu gaya untuk memakainya, lalu ubah sesuka Anda di halaman lain. Ukuran dan posisi '
                        'notch tidak berubah. Simpan dulu gaya Anda sekarang di bawah kalau tidak ingin hilang.')
                else:
                    isi, catatan = daftar.get(tr(judul), (self.kotak_preset, ''))
                kartu = berkelas(Gtk.Box(orientation=tegak), 'kartu')
                isi.set_margin_top(6)
                isi.set_margin_bottom(6)
                kartu.pack_start(isi, False, False, 0)
                box.pack_start(kartu, False, False, 0)
                if catatan:
                    self.catatan(box, catatan)
            gulir = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
            gulir.add(box)
            berkelas(gulir.get_child(), 'halaman')
            tumpukan.add_named(gulir, str(nomor))

        def pindah(_, baris):
            if baris:
                Pengaturan.terakhir = baris.get_index()
                tumpukan.set_visible_child_name(str(baris.get_index()))

        self.menu.connect('row-selected', pindah)
        samping = Gtk.Box(orientation=tegak, spacing=8, margin_top=16, margin_bottom=16, margin_start=12, margin_end=8)
        samping.pack_start(self.menu, True, True, 0)
        samping.pack_start(self.t_bawaan, False, False, 0)
        samping.pack_start(self.t_tutup, False, False, 0)
        luar = Gtk.Box()
        luar.pack_start(samping, False, False, 0)
        luar.pack_start(tumpukan, True, True, 0)
        return luar

    def catatan(self, box, teks, bawah=0):
        label = berkelas(Gtk.Label(label=teks, xalign=0, wrap=True, margin_top=8, margin_bottom=bawah, max_width_chars=60), 'redup')
        box.pack_start(label, False, False, 0)
        return label

    def tambahan_terpasang(self):
        """Saklar Sudachi ditampilkan begitu Sudachi selesai dipasang."""
        if romaji.ada('sudachipy'):
            for w in self.soal_sudachi:
                w.set_no_show_all(False)
                w.show_all()

    def buka(self, nama):
        """Pindah ke halaman dengan judul itu."""
        self.menu.select_row(self.menu.get_row_at_index([h[0] for h in self.halaman].index(nama)))

    def isi_panduan(self, box):
        """Panduan per topik; yang pertama terbuka."""
        for i, (judul, isi) in enumerate(panduan.bab(CTRL, 'hide_fullscreen' not in SEMBUNYI)):
            kartu = berkelas(Gtk.Box(), 'kartu')
            topik = Gtk.Expander(expanded=not i, label_widget=Gtk.Label(label=judul, xalign=0, margin_start=6), hexpand=True,
                                 valign=Gtk.Align.CENTER)
            tulisan = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_top=10, margin_bottom=8, margin_start=6)
            for paragraf in isi:
                tulisan.pack_start(Gtk.Label(label=paragraf, xalign=0, wrap=True, max_width_chars=62), False, False, 0)
            topik.add(tulisan)
            kartu.pack_start(topik, True, True, 0)
            box.pack_start(kartu, False, False, 0)
        lengkap = Gtk.Button(label=tr('Buka panduan lengkap di internet'), halign=Gtk.Align.START, margin_top=12)
        lengkap.set_tooltip_text(panduan.alamat())
        lengkap.connect('clicked', lambda _: webbrowser.open(panduan.alamat()))
        box.pack_start(lengkap, False, False, 0)

    def buka_pembaruan(self):
        self.buka('Pembaruan')
        if self.pembaruan.tahap != 'siap':      # yang sudah siap menunggu tombolnya ditekan
            self.pembaruan.tekan()

    def kartu_pembaruan(self, box):
        """Keadaan pembaruan dan tombol untuk memeriksa atau memasangnya sekarang."""
        kartu = berkelas(Gtk.Box(spacing=24), 'kartu')
        keadaan, tombol = Gtk.Label(xalign=0, wrap=True, max_width_chars=50), Gtk.Button(valign=Gtk.Align.CENTER)
        kartu.pack_start(keadaan, True, True, 0)
        kartu.pack_start(tombol, False, False, 0)
        tombol.connect('clicked', lambda _: self.pembaruan.tekan())
        box.pack_start(kartu, False, False, 0)
        box.pack_start(berkelas(Gtk.Label(label=tr(
            'Susur memeriksa rilis baru di GitHub dua kali sehari, dan memasangnya saat tidak ada lagu yang diputar.'),
            xalign=0, wrap=True, margin_top=8, max_width_chars=60), 'redup'), False, False, 0)

        def segarkan():
            teks, tulisan, bisa = self.pembaruan.tulisan()
            keadaan.set_text(teks)
            tombol.set_label(tulisan)
            tombol.set_sensitive(bisa)
            return True

        segarkan()
        nomor = GLib.timeout_add(400, segarkan)
        self.connect('destroy', lambda _: GLib.source_remove(nomor))

    def kartu_simpanan(self, box):
        """Jumlah lirik yang disimpan dan tombol untuk menghapusnya."""
        kartu = berkelas(Gtk.Box(spacing=24), 'kartu')
        keadaan, tombol = Gtk.Label(xalign=0), Gtk.Button(label=tr('Hapus'), valign=Gtk.Align.CENTER)
        kartu.pack_start(keadaan, True, True, 0)
        kartu.pack_start(tombol, False, False, 0)
        box.pack_start(kartu, False, False, 0)
        self.catatan(box, tr('Lirik yang sudah ditemukan disimpan di komputer ini, supaya tidak perlu diunduh lagi. Isinya juga '
                             'menunjukkan lagu yang pernah diputar.'))

        def segarkan(*_):
            file = sumber.file_simpanan()
            besar = sum(b for _, _, b in file)
            ukuran = f'{max(1, round(besar / 1000))} KB' if besar < 999500 else f'{besar / 1e6:.1f} MB'
            if bahasa.kode == 'id':
                ukuran = ukuran.replace('.', ',')
            keadaan.set_text(tr('{} lagu, {}').format(len({k for k, _, _ in file}), ukuran) if file else
                             tr('Belum ada yang disimpan'))
            tombol.set_sensitive(bool(file))

        tombol.connect('clicked', lambda _: tanya(
            self, tr('Hapus simpanan lirik?'),
            tr('Liriknya akan dicari lagi di internet saat lagunya diputar. Pilihan di halaman "Lagu ini", file .lrc Anda, '
               'dan pengaturan tidak ikut terhapus.'), tr('Hapus'), lambda: (sumber.hapus_simpanan(), segarkan())))
        kartu.connect('map', segarkan)      # dihitung tiap kali halamannya dibuka
        segarkan()

    def kartu(self, nama, tulisan, jenis, *batas):
        """Satu isian: tulisannya di kiri, alatnya di kanan."""
        tulisan = tr(tulisan)
        kartu = berkelas(Gtk.Box(spacing=24), 'kartu')
        label = Gtk.Label(label=tulisan, xalign=0)
        kartu.pack_start(label, True, True, 0)
        if nama == 'lock':
            label.set_ellipsize(Pango.EllipsizeMode.END)
            self.isi['lock_player'] = lambda n: label.set_text(tr('Kunci ke {}').format(n) if n else tulisan)
        w = self.buat(nama, tulisan, jenis, *batas)
        w.set_valign(Gtk.Align.CENTER)
        if jenis in ('angka', 'otomatis', 'pilihan', 'geser'):      # roda mouse menggulir halaman, bukan mengubah isian
            for alat in [w, *(w.get_children() if jenis in ('pilihan', 'otomatis') else [])]:
                alat.connect('scroll-event', lambda alat, _: alat.stop_emission_by_name('scroll-event'))
        kartu.pack_start(w, False, False, 0)
        return kartu

    def tanya_bawaan(self, _):
        tanya(self, tr('Kembalikan ke bawaan?'),
              tr('Warna, huruf, posisi, ukuran notch, pemutar, layanan lirik, dan bahasa kembali seperti semula. '
                 'Preset yang tersimpan dan pilihan untuk tiap lagu tidak ikut terhapus.'),
              tr('Kembalikan'), self.bawaan)

    def buat(self, nama, tulisan, jenis, lo=0, hi=1, langkah=1, desimal=0):
        """Buat satu isian dan catat cara mengisinya kembali. Untuk pilihan, lo berisi daftarnya.
        Untuk huruf, lo berarti boleh kosong, yaitu sama dengan huruf lirik."""
        def kirim(nilai):
            if not self.busy:
                self.set_(nama, nilai)

        if jenis == 'saklar':
            w = Gtk.Switch()
            w.connect('notify::active', lambda w, _: kirim(w.get_active()))
            tampil = w.set_active
        elif jenis == 'angka':
            w = Gtk.SpinButton.new_with_range(lo, hi, langkah)
            w.set_digits(desimal)
            w.set_width_chars(8)
            w.connect('value-changed', lambda w: kirim(
                round(w.get_value(), desimal) if desimal else w.get_value_as_int()))
            tampil = w.set_value
        elif jenis == 'otomatis':       # angka yang mengikuti huruf lirik (0) sampai diubah
            putar = Gtk.SpinButton.new_with_range(lo, hi, 1)
            putar.set_width_chars(8)
            putar.connect('value-changed', lambda p: kirim(p.get_value_as_int()))
            ikuti = Gtk.Button.new_from_icon_name('edit-clear-symbolic', Gtk.IconSize.BUTTON)
            ikuti.set_tooltip_text(tr('Ikuti ukuran huruf lirik'))
            ikuti.connect('clicked', lambda _: kirim(0))
            w = Gtk.Box(spacing=6)
            w.pack_start(putar, False, False, 0)
            w.pack_start(ikuti, False, False, 0)

            def tampil(v):
                kini = self.get()
                putar.set_value(round(gaya.judul(kini['size'], kini['title_size'], kini['title_height'])[nama == 'title_height']))
                ikuti.set_sensitive(bool(v))
        elif jenis == 'pilihan':
            w = Gtk.ComboBoxText()
            for kode, sebutan in lo:
                w.append(str(kode), tr(sebutan))
            w.connect('changed', lambda w: kirim(type(lo[0][0])(w.get_active_id())))
            tampil = lambda v: w.set_active_id(str(v))
        elif jenis == 'geser':
            w = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 1, 0.01)
            w.set_size_request(180, -1)
            w.set_value_pos(Gtk.PositionType.LEFT)
            w.connect('value-changed', lambda w: kirim(round(w.get_value(), 2)))
            tampil = w.set_value
        elif jenis == 'warna':
            w = Warna(tulisan, kirim)
            tampil = w.tampil
        elif jenis == 'folder':
            w = Gtk.Box(spacing=6)
            pilih, kosongkan = Gtk.Button(), Gtk.Button.new_from_icon_name('edit-clear-symbolic', Gtk.IconSize.BUTTON)
            pilih.add(Gtk.Label(max_width_chars=22, ellipsize=Pango.EllipsizeMode.MIDDLE))
            kosongkan.set_tooltip_text(tr('Jangan pakai folder'))
            w.pack_start(pilih, False, False, 0)
            w.pack_start(kosongkan, False, False, 0)

            def buka(_):
                d = Gtk.FileChooserNative.new(tulisan, self, Gtk.FileChooserAction.SELECT_FOLDER, None, None)
                if self.get()[nama]:
                    d.set_filename(os.path.expanduser(self.get()[nama]))
                if d.run() == Gtk.ResponseType.ACCEPT and d.get_filename():
                    kirim(d.get_filename())
                d.destroy()

            def tampil(v):
                pilih.get_child().set_text(os.path.basename(v.rstrip('/\\')) or v or tr('Pilih folder…'))
                pilih.set_tooltip_text(v or None)
                kosongkan.set_sensitive(bool(v))

            pilih.connect('clicked', buka)
            kosongkan.connect('clicked', lambda _: kirim(''))
        else:       # huruf
            huruf = w = Gtk.FontButton(level=Gtk.FontChooserLevel.FAMILY, show_size=False, title=tulisan)
            huruf.connect('font-set', lambda h: kirim(h.get_font_family().get_name()))
            ada = lambda v: gaya.terpasang().get(v.lower(), 'Sans') + ' 12'      # yang tidak terpasang diganti Sans oleh Pango
            tampil = lambda v: huruf.set_font(ada(v))
            if lo:
                w, samakan = Gtk.Box(spacing=6), Gtk.Button.new_from_icon_name('edit-clear-symbolic', Gtk.IconSize.BUTTON)
                samakan.set_tooltip_text(tr('Samakan dengan huruf lirik'))
                samakan.connect('clicked', lambda _: kirim(''))
                w.pack_start(huruf, False, False, 0)
                w.pack_start(samakan, False, False, 0)

                def tampil(v):
                    huruf.set_font(ada(v or self.get()['font']))
                    samakan.set_sensitive(bool(v))
        self.isi[nama], self.alat[nama] = tampil, w
        return w

    def sync(self):
        """Samakan isian dengan nilai sekarang, misalnya setelah notch ditarik dengan mouse."""
        self.busy = True
        for nama, nilai in self.get().items():
            self.isi[nama](nilai)
        kini = self.get()
        if kini['theme'] != self.tema:
            self.tema = kini['theme']
            if WINDOWS:
                gaya_windows.pasang(self.tema)
                windows.kepala_gelap(windows.jendela(self.get_title()))
            else:
                tema_linux(self.tema)
        self.alat['lock'].set_sensitive(bool(kini['lock_player']))
        self.alat['romaji_only'].set_sensitive(kini['romaji'])
        self.alat['sudachi'].set_sensitive(kini['romaji'])
        self.alat['word_timing'].set_sensitive('lyricsplus' in kini['sources'])
        for nama in ('title_size', 'title_height', 'title_font', 'title_align'):
            self.alat[nama].set_sensitive(kini['title'])
        self.alat['no_lyrics'].set_sensitive(not kini['always_show'])     # tetap tampil juga tanpa lirik
        self.tak_berlaku.set_visible(kini['always_show'])
        # di sisi yang menempel, hanya letak di sepanjang sisi itu yang bisa diatur
        self.alat['x'].set_sensitive(kini['edge'] not in ('left', 'right'))
        self.alat['y'].set_sensitive(kini['edge'] in ('left', 'right', 'free'))
        self.busy = False
        self.lagu.sync()
