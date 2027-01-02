"""Jendela "Lirik lengkap": seluruh lirik lagu yang sedang diputar. Klik satu baris untuk melompat ke bagian itu."""
import time

from gi.repository import GLib, Gtk

import bahasa
from bahasa import tr
from pengaturan import berkelas, tata, tersalin


class LirikLengkap(Gtk.Window):
    LEBAR, TINGGI = 460, 640
    DIAM = 5            # detik; selama itu setelah digulir sendiri, jendelanya tidak menggulir ke baris yang dinyanyikan
    REDUP = 0.55        # kepekatan baris yang tidak sedang dinyanyikan

    def __init__(self, keadaan, lompat, salin, tema):
        """keadaan(): dict judul, artis, teks, romaji (dua daftar yang diganti utuh kalau berubah), baris yang sedang
        dinyanyikan, pesan kalau tidak ada lirik, dan bisa (pemutarnya bisa dilompati).
        lompat(nomor baris). salin(dengan romaji)."""
        super().__init__(title=tr('Lirik lengkap'))
        self.keadaan, self.lompat, self.salin, self.bahasa = keadaan, lompat, salin, bahasa.kode
        self.teks = self.romaji = None
        self.kini, self.label, self.disentuh, self.gulung = None, [], 0.0, 0
        tata(self, tema)
        self.set_default_size(self.LEBAR, self.TINGGI)
        self.set_position(Gtk.WindowPosition.CENTER)     # jangan tertutup notch
        tegak = Gtk.Orientation.VERTICAL
        self.judul = berkelas(Gtk.Label(xalign=0, wrap=True, max_width_chars=30), 'bagian')
        self.artis = berkelas(Gtk.Label(xalign=0, wrap=True, max_width_chars=30), 'redup')
        nama = Gtk.Box(orientation=tegak, spacing=2)
        nama.pack_start(self.judul, False, False, 0)
        nama.pack_start(self.artis, False, False, 0)
        self.t_salin = Gtk.Button(label=tr('Salin lirik'), valign=Gtk.Align.CENTER)
        self.t_salin.connect('clicked', lambda t: (self.salin(any(self.romaji)), tersalin(t)))
        kepala = Gtk.Box(spacing=12, margin_top=16, margin_bottom=8, margin_start=20, margin_end=20)
        kepala.pack_start(nama, True, True, 0)
        kepala.pack_start(self.t_salin, False, False, 0)
        self.daftar = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, activate_on_single_click=True)
        self.daftar.connect('row-activated', self.dipilih)
        self.pesan = berkelas(Gtk.Label(wrap=True, max_width_chars=40, margin_top=40), 'redup')
        isi = Gtk.Box(orientation=tegak, margin_start=8, margin_end=8, margin_bottom=12)
        isi.pack_start(self.pesan, False, False, 0)
        isi.pack_start(self.daftar, False, False, 0)
        self.gulir = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.gulir.add(isi)
        self.isi = isi
        berkelas(self.gulir.get_child(), 'halaman')
        for w in (self.gulir, self.gulir.get_vscrollbar()):
            for sinyal in ('scroll-event', 'button-press-event'):
                w.connect(sinyal, self.digulir)
        self.catatan = berkelas(Gtk.Label(xalign=0, wrap=True, max_width_chars=50, margin_top=8, margin_bottom=12, margin_start=20,
                                          margin_end=20), 'redup')
        luar = Gtk.Box(orientation=tegak)
        luar.pack_start(kepala, False, False, 0)
        luar.pack_start(self.gulir, True, True, 0)
        luar.pack_start(self.catatan, False, False, 0)
        self.add(luar)
        luar.show_all()
        self.sync()
        nomor = GLib.timeout_add(150, self.sync)
        self.connect('destroy', lambda _: (GLib.source_remove(nomor), self.berhenti()))

    def digulir(self, *_):
        self.disentuh = time.monotonic()
        self.berhenti()
        return False

    def dipilih(self, _, baris):
        if self.bisa:
            self.disentuh = 0.0
            self.lompat(baris.get_index())

    def sync(self):
        k = self.keadaan()
        self.judul.set_text(k['judul'])
        self.artis.set_text(k['artis'])
        self.artis.set_visible(bool(k['artis']))
        if k['teks'] is not self.teks or k['romaji'] is not self.romaji:
            self.susun(k['teks'], k['romaji'])
        self.bisa = k['bisa']
        self.pesan.set_text(k['pesan'])
        self.pesan.set_visible(not k['teks'])
        self.t_salin.set_sensitive(bool(k['teks']))
        self.catatan.set_visible(bool(k['teks']))
        self.catatan.set_text(tr('Klik satu baris untuk melompat ke bagian itu.') if self.bisa else
                              tr('Pemutar ini tidak bisa dipindahkan ke bagian lain dari Susur.'))
        if k['baris'] != self.kini:
            for n, pekat in ((self.kini, self.REDUP), (k['baris'], 1)):
                if n is not None and 0 <= n < len(self.label):
                    self.label[n].set_opacity(pekat)
            self.kini = k['baris']
            self.belum = True
        if self.belum and time.monotonic() - self.disentuh > self.DIAM:
            self.belum = not self.tengahkan()
        return True

    def susun(self, teks, romaji):
        lagu_baru = teks is not self.teks
        self.teks, self.romaji, self.kini, self.label, self.belum = teks, romaji, None, [], True
        for baris in self.daftar.get_children():
            baris.destroy()
        for i, asli in enumerate(teks):
            kotak = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1, opacity=self.REDUP)
            kotak.pack_start(Gtk.Label(label=asli, xalign=0, wrap=True, max_width_chars=40), False, False, 0)
            if i < len(romaji) and romaji[i]:
                kotak.pack_start(berkelas(Gtk.Label(label=romaji[i], xalign=0, wrap=True, max_width_chars=40), 'redup'), False, False, 0)
            self.daftar.add(kotak)
            self.label.append(kotak)
        self.daftar.show_all()
        if lagu_baru:
            self.disentuh = 0.0
            self.gulir.get_vadjustment().set_value(0)

    def berhenti(self):
        if self.gulung:
            self.gulir.remove_tick_callback(self.gulung)
            self.gulung = 0

    def tengahkan(self):
        """Gulir pelan-pelan sampai baris yang dinyanyikan ada di tengah. False kalau letaknya belum diketahui."""
        if self.kini is None or not 0 <= self.kini < len(self.label):
            return True
        baris, batang = self.label[self.kini].get_parent(), self.gulir.get_vadjustment()
        letak = baris.translate_coordinates(self.isi, 0, 0) if baris.get_allocated_height() > 1 else None
        if not letak or not self.get_mapped():
            return False
        tuju = max(0, min(batang.get_upper() - batang.get_page_size(), letak[1] + baris.get_allocated_height() / 2 - batang.get_page_size() / 2))
        awal, mulai = batang.get_value(), time.monotonic()
        self.berhenti()

        def maju(*_):
            t = min(1.0, (time.monotonic() - mulai) / 0.35)
            batang.set_value(awal + (tuju - awal) * t * t * (3 - 2 * t))
            if t >= 1:
                self.gulung = 0
            return t < 1

        self.gulung = self.gulir.add_tick_callback(maju)
        return True
