"""Jendela pengaturan notch. Setiap perubahan langsung dipakai dan disimpan."""
from gi.repository import Gtk, Gdk

# (judul bagian, [(nama di config.toml, tulisan, jenis, *batas dan langkah)])
BAGIAN = [
    ('Lirik', [
        ('title', 'Judul lagu di atas', 'saklar'),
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
        ('background', 'Warna latar', 'warna'),
        ('hover_alpha', 'Kepekatan saat disentuh kursor', 'geser'),
        ('anim', 'Lama pergantian baris (detik)', 'angka', 0.05, 3, 0.05, 2),
        ('padding', 'Jarak teks dari tepi', 'angka', 0, 500, 1, 0),
    ]),
    ('Posisi dan ukuran', [
        ('pinned', 'Selalu paling atas', 'saklar'),
        ('movable', 'Bisa digeser (Ctrl + tarik)', 'saklar'),
        ('x', 'Dari kiri layar', 'angka', -30000, 30000, 1, 0),
        ('y', 'Dari atas layar', 'angka', -30000, 30000, 1, 0),
        ('width', 'Lebar', 'angka', 120, 10000, 5, 0),
        ('height', 'Tinggi', 'angka', 60, 10000, 5, 0),
    ]),
]


class Pengaturan(Gtk.Window):
    def __init__(self, get, set_, defaults):
        """get(): nilai sekarang (dict). set_(nama, nilai): pakai dan simpan."""
        super().__init__(title='Pengaturan Lirik Notch')
        self.get, self.set_, self.busy = get, set_, False
        self.set_resizable(False)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_icon_name('preferences-system')
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, border_width=18)
        self.add(box)
        self.isi = {}
        for judul, baris in BAGIAN:
            label = Gtk.Label(xalign=0, margin_top=6)
            label.set_markup(f'<b>{judul}</b>')
            box.pack_start(label, False, False, 0)
            grid = Gtk.Grid(column_spacing=24, row_spacing=6, margin_start=12)
            box.pack_start(grid, False, False, 0)
            for i, (nama, tulisan, jenis, *batas) in enumerate(baris):
                grid.attach(Gtk.Label(label=tulisan, xalign=0, hexpand=True), 0, i, 1, 1)
                w = self.buat(nama, jenis, *batas)
                w.set_halign(Gtk.Align.END)
                grid.attach(w, 1, i, 1, 1)
        tombol = Gtk.Button(label='Kembalikan ke bawaan', margin_top=12)
        tombol.connect('clicked', lambda _: [set_(k, v) for k, v in defaults.items()])
        box.pack_start(tombol, False, False, 0)
        self.sync()
        box.show_all()

    def buat(self, nama, jenis, lo=0, hi=1, langkah=1, desimal=0):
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
            w = Gtk.ColorButton(use_alpha=True, title='Warna latar')
            w.connect('color-set', lambda w: kirim([round(c, 3) for c in w.get_rgba()]))
            tampil = lambda v: w.set_rgba(Gdk.RGBA(*v))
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
