"""Jendela pengaturan notch. Setiap perubahan langsung dipakai dan disimpan."""
from gi.repository import Gtk, Gdk

# dua kolom, tiap kolom: (judul bagian, [(nama di config.toml, tulisan, jenis, *batas dan langkah)])
KOLOM = [[
    ('Lirik', [
        ('title', 'Tampilkan panel judul', 'saklar'),
        ('romaji', 'Romaji', 'saklar'),
        ('scroll', 'Baris panjang bergeser mengikuti lagu', 'saklar'),
        ('offset', 'Geser waktu lirik (detik)', 'angka', -600, 600, 0.1, 2),
        ('player', 'Nama pemutar', 'teks'),
    ]),
    ('Huruf', [
        ('font', 'Jenis huruf', 'huruf'),
        ('size', 'Ukuran', 'angka', 8, 60, 1, 0),
        ('line_height', 'Jarak antar baris', 'angka', 8, 200, 1, 0),
    ]),
    ('Tampilan', [
        ('hover_alpha', 'Kepekatan saat disentuh kursor', 'geser'),
        ('anim', 'Lama pergantian baris (detik)', 'angka', 0.05, 3, 0.05, 2),
        ('padding', 'Jarak teks dari tepi', 'angka', 0, 500, 1, 0),
    ]),
], [
    ('Warna', [
        ('text_color', 'Lirik belum dinyanyikan', 'warna'),
        ('sung_color', 'Lirik sudah dinyanyikan', 'warna'),
        ('title_color', 'Tulisan judul', 'warna'),
        ('title_background', 'Panel judul', 'warna'),
        ('background', 'Latar notch', 'warna'),
    ]),
    ('Posisi dan ukuran', [
        ('pinned', 'Selalu paling atas', 'saklar'),
        ('movable', 'Bisa digeser (Ctrl + tarik)', 'saklar'),
        ('x', 'Dari kiri layar', 'angka', -30000, 30000, 1, 0),
        ('y', 'Dari atas layar', 'angka', -30000, 30000, 1, 0),
        ('width', 'Lebar', 'angka', 120, 10000, 5, 0),
        ('height', 'Tinggi', 'angka', 20, 10000, 1, 0),
    ]),
]]


class Warna(Gtk.Box):
    """Contoh warna yang membuka pemilih, dan eyedropper untuk mengambil warna dari layar."""

    def __init__(self, judul, kirim):
        super().__init__(spacing=6)
        self.judul, self.kirim, self.nilai, self.dialog = judul, kirim, [0, 0, 0, 1], None
        self.contoh = Gtk.DrawingArea(width_request=44, height_request=18)
        self.contoh.connect('draw', self.gambar)
        pilih = Gtk.Button(tooltip_text='Pilih warna')
        pilih.add(self.contoh)
        pilih.connect('clicked', self.pilih)
        ambil = Gtk.Button.new_from_icon_name('color-select-symbolic', Gtk.IconSize.BUTTON)
        ambil.set_tooltip_text('Ambil warna dari layar (Esc untuk batal)')
        ambil.connect('clicked', self.ambil)
        self.pack_start(pilih, False, False, 0)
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


class Pengaturan(Gtk.Window):
    def __init__(self, get, set_, defaults):
        """get(): nilai sekarang (dict). set_(nama, nilai): pakai dan simpan."""
        super().__init__(title='Pengaturan Lirik Notch')
        self.get, self.set_, self.busy = get, set_, False
        # dialog: tidak ditata otomatis oleh penata jendela seperti Cortile, jadi bisa dipindah
        self.set_type_hint(Gdk.WindowTypeHint.DIALOG)
        self.set_resizable(False)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_icon_name('preferences-system')
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK)
        luar = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, border_width=18)
        self.add(luar)
        kolom = Gtk.Box(spacing=36)
        luar.pack_start(kolom, False, False, 0)
        self.isi = {}
        for bagian in KOLOM:
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            kolom.pack_start(box, True, True, 0)
            self.isi_kolom(box, bagian)
        tombol = Gtk.Button(label='Kembalikan ke bawaan', margin_top=12)
        tombol.connect('clicked', self.tanya_bawaan, defaults)
        luar.pack_start(tombol, False, False, 0)
        self.sync()
        luar.show_all()

    def tanya_bawaan(self, _, defaults):
        d = Gtk.MessageDialog(transient_for=self, modal=True, message_type=Gtk.MessageType.QUESTION,
                              text='Kembalikan semua pengaturan ke bawaan?')
        d.format_secondary_text('Warna, huruf, posisi, dan ukuran notch yang sudah Anda atur akan hilang.')
        d.add_button('Batal', Gtk.ResponseType.CANCEL)
        d.add_button('Kembalikan', Gtk.ResponseType.OK).get_style_context().add_class('destructive-action')
        d.set_default_response(Gtk.ResponseType.CANCEL)

        def jawab(_, jawaban):
            d.destroy()
            if jawaban == Gtk.ResponseType.OK:
                for k, v in defaults.items():
                    self.set_(k, v)

        d.connect('response', jawab)
        d.show()

    def isi_kolom(self, box, bagian):
        for judul, baris in bagian:
            label = Gtk.Label(xalign=0, margin_top=6)
            label.set_markup(f'<b>{judul}</b>')
            box.pack_start(label, False, False, 0)
            grid = Gtk.Grid(column_spacing=24, row_spacing=6, margin_start=12)
            box.pack_start(grid, False, False, 0)
            for i, (nama, tulisan, jenis, *batas) in enumerate(baris):
                grid.attach(Gtk.Label(label=tulisan, xalign=0, hexpand=True), 0, i, 1, 1)
                w = self.buat(nama, tulisan, jenis, *batas)
                w.set_halign(Gtk.Align.END)
                grid.attach(w, 1, i, 1, 1)

    def buat(self, nama, tulisan, jenis, lo=0, hi=1, langkah=1, desimal=0):
        """Buat satu isian dan catat cara mengisinya kembali."""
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
        elif jenis == 'geser':
            w = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 1, 0.01)
            w.set_size_request(180, -1)
            w.set_value_pos(Gtk.PositionType.LEFT)
            w.connect('value-changed', lambda w: kirim(round(w.get_value(), 2)))
            tampil = w.set_value
        elif jenis == 'warna':
            w = Warna(tulisan, kirim)
            tampil = w.tampil
        elif jenis == 'huruf':
            w = Gtk.FontButton(level=Gtk.FontChooserLevel.FAMILY, show_size=False, title='Jenis huruf')
            w.connect('font-set', lambda w: kirim(w.get_font_family().get_name()))
            tampil = lambda v: w.set_font(v + ' 12')
        else:
            w = Gtk.Entry(width_chars=16)
            selesai = lambda w: w.get_text().strip() and w.get_text().strip() != self.get()[nama] \
                and kirim(w.get_text().strip())
            w.connect('activate', selesai)
            w.connect('focus-out-event', lambda w, _: selesai(w) and False)
            tampil = w.set_text
        self.isi[nama] = tampil
        return w

    def sync(self):
        """Samakan isian dengan nilai sekarang, misalnya setelah notch ditarik dengan mouse."""
        self.busy = True
        for nama, nilai in self.get().items():
            self.isi[nama](nilai)
        self.busy = False
