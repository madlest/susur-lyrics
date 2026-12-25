"""Jendela sambutan: panduan singkat dan pilihan yang disarankan. Muncul sekali, setelah Susur baru dipasang."""
from gi.repository import Gdk, Gtk

import bahasa, mulai, panduan, pengaturan, romaji, sumber
from bahasa import tr
from panduan import pilih
from pengaturan import JUMLAH_BARIS, WINDOWS, berkelas


class Sambutan(Gtk.Window):
    LEBAR, TINGGI = 600, 660        # dikecilkan kalau layarnya tidak cukup

    def __init__(self, get, set_, buka_pengaturan, tambahan):
        """get(): nilai sekarang (dict). set_(nama, nilai): pakai dan simpan. buka_pengaturan(halaman).
        tambahan: Tambahan dari pembaruan.py kalau Susur bisa memasang dan memperbarui dirinya, atau None."""
        super().__init__(title=tr('Selamat datang di Susur'), resizable=False)
        self.get, self.set_, self.buka_pengaturan, self.tambahan = get, set_, buka_pengaturan, tambahan
        pengaturan.tata(self, get()['theme'])
        layar = Gdk.Display.get_default()
        layar = (layar.get_primary_monitor() or layar.get_monitor(0)).get_workarea()
        self.set_size_request(self.LEBAR, min(self.TINGGI, layar.height - 60))     # 60: kepala jendela dan jarak
        self.set_position(Gtk.WindowPosition.CENTER)
        self.nomor = 0
        self.susun()

    def susun(self):
        """Buat ulang isinya, juga setelah bahasanya diganti."""
        if self.get_child():
            self.get_child().destroy()
        tegak = Gtk.Orientation.VERTICAL
        luar = Gtk.Box(orientation=tegak)
        self.tumpukan = Gtk.Stack(transition_type=Gtk.StackTransitionType.SLIDE_LEFT_RIGHT)
        for i, halaman in enumerate((self.selamat_datang, self.disarankan, self.cara_memakai)):
            box = Gtk.Box(orientation=tegak, spacing=6, margin_top=22, margin_bottom=12, margin_start=28, margin_end=28)
            halaman(box)
            gulir = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
            gulir.add(box)
            berkelas(gulir.get_child(), 'halaman')
            self.tumpukan.add_named(gulir, str(i))
        self.banyak = i + 1
        luar.pack_start(self.tumpukan, True, True, 0)
        bawah = Gtk.Box(spacing=8, margin_top=8, margin_bottom=18, margin_start=28, margin_end=28)
        self.letak = berkelas(Gtk.Label(), 'redup')
        self.t_kembali, self.t_lanjut = Gtk.Button(label=tr('Kembali')), berkelas(Gtk.Button(), 'suggested-action')
        self.t_kembali.connect('clicked', lambda _: self.pindah(self.nomor - 1))
        self.t_lanjut.connect('clicked', lambda _: self.pindah(self.nomor + 1))
        bawah.pack_start(self.letak, False, False, 0)
        bawah.pack_end(self.t_lanjut, False, False, 0)
        bawah.pack_end(self.t_kembali, False, False, 0)
        luar.pack_start(bawah, False, False, 0)
        self.add(luar)
        luar.show_all()
        self.pindah(self.nomor)

    def pindah(self, nomor):
        if nomor >= self.banyak:
            self.destroy()
            return
        self.nomor = nomor
        self.tumpukan.set_visible_child_name(str(nomor))
        self.letak.set_text(f'{nomor + 1} / {self.banyak}')
        self.t_kembali.set_sensitive(nomor > 0)
        self.t_lanjut.set_label(tr('Mulai pakai Susur') if nomor == self.banyak - 1 else tr('Lanjut'))
        self.t_lanjut.grab_focus()

    @staticmethod
    def label(teks, *kelas, lebar=62, **lain):
        return berkelas(Gtk.Label(label=teks, xalign=0, wrap=True, max_width_chars=lebar, **lain), *kelas)

    def kartu(self, box, tulisan, penjelasan, alat=None):
        kartu, isi = berkelas(Gtk.Box(spacing=20), 'kartu'), Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        isi.pack_start(self.label(tulisan, *([] if alat else ['bagian']), lebar=44), False, False, 0)
        isi.pack_start(self.label(penjelasan, 'redup', lebar=44), False, False, 0)
        isi.set_margin_top(4)
        isi.set_margin_bottom(4)
        kartu.pack_start(isi, True, True, 0)
        if alat:
            alat.set_valign(Gtk.Align.CENTER)
            kartu.pack_start(alat, False, False, 0)
        box.pack_start(kartu, False, False, 0)

    def saklar(self, nyala, kirim):
        s = Gtk.Switch(active=nyala)
        s.connect('notify::active', lambda s, _: kirim(s.get_active()))
        return s

    def daftar(self, isi, sekarang, kirim):
        w = Gtk.ComboBoxText()
        for kode, sebutan in isi:
            w.append(str(kode), tr(sebutan))
        w.set_active_id(str(sekarang))
        w.connect('changed', lambda w: kirim(w.get_active_id()))
        w.connect('scroll-event', lambda w, _: w.stop_emission_by_name('scroll-event'))
        return w

    # ---------- halaman ----------
    def selamat_datang(self, box):
        box.pack_start(self.label(tr('Selamat datang di Susur'), 'judul'), False, False, 0)
        box.pack_start(self.label(pilih(
            'Susur menampilkan lirik lagu yang sedang diputar di tepi layar, baris demi baris.',
            'Susur shows the lyrics of the song that is playing at the edge of your screen, line by line.'),
            margin_bottom=10), False, False, 0)
        for judul, isi in (
                (pilih('1.  Putar lagu', '1.  Play a song'), pilih(
                    'Pakai pemutar yang biasa Anda pakai, misalnya Spotify, {}, atau bahkan browser.',
                    'Use the player you already have, such as Spotify, {}, or even your browser.').format(
                        'Media Player' if WINDOWS else 'VLC')),       # VLC 3 tidak melapor ke kontrol media Windows
                (pilih('2.  Liriknya muncul sendiri', '2.  The lyrics appear by themselves'), pilih(
                    'Notch muncul di tepi atas layar, dan hilang saat lagunya dijeda.',
                    'The notch appears at the top of the screen, and disappears when you pause.')),
                (pilih('3.  Lanjutkan pekerjaan Anda', '3.  Carry on with your work'), pilih(
                    'Klik biasa menembus notch ke jendela di bawahnya.',
                    'Normal clicks go through the notch to the window underneath.')),
                (pilih('4.  Tahan Ctrl untuk berinteraksi dengan Susur', '4.  Hold Ctrl to interact with Susur'), pilih(
                    'Arahkan kursor ke notch dan tahan tombol Ctrl. Bingkai dan tombolnya baru muncul, dan notch bisa digeser '
                    'atau diubah ukurannya. Lepas Ctrl kalau sudah selesai.',
                    'Point at the notch and hold the Ctrl key. Its border and buttons only appear then, and you can move or '
                    'resize the notch. Let go of Ctrl when you are done.')) if pengaturan.CTRL else
                (pilih('4.  Atur lewat ikon Susur', '4.  Arrange it from the Susur icon'), pilih(
                    'Pilih "Atur posisi notch" di menu ikon Susur untuk menggeser notch atau mengubah ukurannya.',
                    'Choose "Arrange notch" in the Susur icon\'s menu to move or resize the notch.'))):
            self.kartu(box, judul, isi)

        def ganti(kode):
            self.set_('language', kode)
            self.set_title(tr('Selamat datang di Susur'))
            self.susun()

        baris = Gtk.Box(spacing=12, margin_top=12)
        baris.pack_start(self.label(tr('Bahasa')), True, True, 0)
        baris.pack_start(self.daftar(bahasa.NAMA, self.get()['language'], ganti), False, False, 0)
        box.pack_start(baris, False, False, 0)

    def disarankan(self, box):
        kini = self.get()
        box.pack_start(self.label(pilih('Yang disarankan', 'Recommended'), 'judul'), False, False, 0)
        box.pack_start(self.label(pilih('Semua ini bisa diubah lagi kapan saja di pengaturan.',
                                        'You can change all of this later in the settings.'), margin_bottom=10), False, False, 0)
        lain = [k for k in sumber.LAYANAN if k != 'lrclib']
        nyala = dict(sumber.urutan(kini['sources']))

        def semua_layanan(ya):
            self.set_('sources', [k if v and k not in lain or ya and k in lain else '-' + k
                                  for k, v in sumber.urutan(self.get()['sources'])])

        self.kartu(box, pilih('Cari di semua layanan lirik', 'Search all lyrics services'), pilih(
            'Disarankan, supaya lebih banyak lirik yang ketemu. Judul, artis, album, dan durasi lagu dikirim ke {}. '
            'Kalau dimatikan, hanya LRCLIB yang dipakai.',
            'Recommended, so that more lyrics are found. The song\'s title, artist, album, and duration are sent to {}. '
            'If you turn this off, only LRCLIB is used.').format(', '.join(v[0] for v in sumber.LAYANAN.values())),
            self.saklar(any(nyala.get(k) for k in lain), semua_layanan))
        latin = pilih('Disarankan kalau Anda mendengarkan lagu Jepang, Korea, atau Mandarin.',
                      'Recommended if you listen to Japanese, Korean, or Mandarin songs.')
        if not romaji.ada('pykakasi'):
            latin += ' ' + pilih('Untuk Jepang dan Mandarin perlu tambahan "Susur romaji"{}.',
                                 'Japanese and Mandarin need the "Susur romaji" add-on{}.').format(
                pilih(' di bawah ini', ' below') if self.tambahan else ': sudo apt install susur-romaji')
        self.kartu(box, tr('Romanisasi (romaji, pinyin)'), latin,
                   self.saklar(kini['romaji'], lambda ya: self.set_('romaji', ya)))
        for paket in pengaturan.TAMBAHAN if self.tambahan else ():
            if not self.tambahan.ada(paket):
                pengaturan.kartu_tambahan(box, self.tambahan, paket)
        self.kartu(box, tr('Selalu tampil, juga saat tidak ada lagu'), pilih(
            'Disarankan di awal, supaya notch mudah ditemukan dan diatur walaupun belum ada lagu.',
            'Recommended at first, so that the notch is easy to find and arrange even with no music.'),
            self.saklar(kini['always_show'], lambda ya: self.set_('always_show', ya)))
        if mulai.bisa():
            self.kartu(box, tr('Buka otomatis saat masuk ke komputer'), pilih(
                'Terserah Anda. Kalau dimatikan, buka Susur sendiri dari menu {}.',
                'It is up to you. If you turn this off, open Susur yourself from the {} menu.').format(
                    'Start' if WINDOWS else pilih('aplikasi', 'application')),
                self.saklar(kini['autostart'], lambda ya: self.set_('autostart', ya)))
        self.kartu(box, tr('Jumlah baris lirik'), pilih(
            'Pilih sedikit kalau Anda suka tampilan yang ringkas.', 'Choose fewer lines for a simpler look.'),
            self.daftar(JUMLAH_BARIS, kini['lines'], lambda n: self.set_('lines', int(n))))
        if self.tambahan:
            self.kartu(box, tr('Perbarui otomatis'), pilih(
                'Disarankan. Rilis baru dari GitHub dipasang saat tidak ada lagu yang diputar.',
                'Recommended. New releases from GitHub are installed while no music is playing.'),
                self.saklar(kini['auto_update'], lambda ya: self.set_('auto_update', ya)))
        if not WINDOWS:
            self.kartu(box, tr('Visualizer kecil di belakang lirik'), pilih(
                'Opsional, hanya untuk hiasan.', 'Optional, just for looks.'),
                self.saklar(kini['visualizer'], lambda ya: self.set_('visualizer', ya)))
        box.pack_start(self.label(pilih(
            'Mendengarkan lewat YouTube atau browser? Browser mati secara bawaan. Putar satu lagu di sana, lalu nyalakan '
            'browsernya di pengaturan, halaman "Pemutar yang diikuti".',
            'Do you listen on YouTube or in a browser? Browsers are off by default. Play a song there, then turn the browser '
            'on in the settings, under "Players to follow".'), 'redup', margin_top=10), False, False, 0)

    def cara_memakai(self, box):
        box.pack_start(self.label(pilih('Cara memakai', 'How to use it'), 'judul', margin_bottom=10), False, False, 0)
        kunci, daftar = panduan.cara(pengaturan.CTRL)
        self.kartu(box, pilih('Tahan Ctrl untuk mengatur notch', 'Hold Ctrl to arrange the notch') if pengaturan.CTRL else
                   tr('Atur posisi notch'), kunci)
        for judul, isi in daftar:
            self.kartu(box, judul, isi)
        tombol = Gtk.Box(spacing=8, margin_top=12)
        for tulisan, halaman in ((tr('Buka pengaturan'), 'Lirik'), (tr('Baca panduan'), 'Panduan')):
            t = Gtk.Button(label=tulisan)
            t.connect('clicked', lambda _, h=halaman: self.buka_pengaturan(h))
            tombol.pack_start(t, False, False, 0)
        box.pack_start(tombol, False, False, 0)
