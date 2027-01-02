"""Ikon Susur di tray: jalan ke pengaturan dan tombol keluar, juga saat notch tidak terlihat."""
import os, sys, threading

import gi
from gi.repository import Gdk, GLib, Gtk
XApp = None
if sys.platform == 'win32':
    import windows
else:
    try:        # ikon tray Cinnamon, MATE, dan Xfce di Mint; tanpa itu dipakai ikon tray GTK yang lama
        gi.require_version('XApp', '1.0')
        from gi.repository import XApp
    except (ImportError, ValueError):
        pass

import bahasa
from bahasa import tr

def ikon(nama):
    """Nama ikon kalau sudah terpasang di tema (paket .deb), selain itu letak filenya di folder ikon."""
    file = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), 'ikon', nama + '.svg')
    return nama if Gtk.IconTheme.get_default().has_icon(nama) or not os.path.exists(file) else file


GAMBAR = os.path.join(getattr(sys, '_MEIPASS', ''), 'susur.png')      # dibuat pemasang/ikon.py untuk Windows


class Tray:
    def __init__(self, buka, tersembunyi, sembunyikan, keluar, salah, lengkap, diatur, atur, panduan, terkunci, kunci, abaikan, penuh,
                 periksa=None):
        """buka(waktu): jendela pengaturan. tersembunyi() dan sembunyikan(ya): notch.
        salah(waktu): halaman untuk lirik yang salah. lengkap(waktu): jendela seluruh lirik. diatur() dan atur(ya): mode atur tanpa Ctrl.
        terkunci(): (pemutar, namanya, dikunci). kunci(pemutar): hanya ikuti pemutar itu, None untuk melepasnya.
        abaikan(pemutar): jangan ikuti pemutar itu lagi.
        penuh: (keadaan, atur(ya)) untuk bersembunyi saat layar penuh, atau None kalau tidak bisa di sini.
        panduan(waktu): halaman panduan. periksa(): cari pembaruan, kalau Susur bisa memperbarui dirinya."""
        self.buka, self.tersembunyi, self.sembunyikan = buka, tersembunyi, sembunyikan
        self.keluar, self.salah, self.lengkap, self.periksa = keluar, salah, lengkap, periksa
        self.diatur, self.atur, self.panduan = diatur, atur, panduan
        self.terkunci, self.kunci, self.abaikan, self.penuh = terkunci, kunci, abaikan, penuh
        self.bahasa, self.busy = None, False
        self.terlihat = None
        if XApp:
            self.ikon = XApp.StatusIcon()
            self.ikon.set_name('susur')
            self.ikon.set_icon_name(ikon('susur-symbolic'))
            self.ikon.connect('activate', lambda _, tombol, waktu: tombol == Gdk.BUTTON_PRIMARY and buka(waktu))
        else:
            self.ikon = Gtk.StatusIcon()
            gambar = GAMBAR if os.path.exists(GAMBAR) else ikon('susur')
            (self.ikon.set_from_file if os.path.isabs(gambar) else self.ikon.set_from_icon_name)(gambar)
            self.ikon.connect('activate', lambda _: buka(Gtk.get_current_event_time()))
            self.ikon.connect('popup-menu', self.popup)
        self.ikon.set_tooltip_text('Susur')
        self.sync()

    def tampil(self, ya):
        if ya != self.terlihat:
            self.terlihat = ya
            self.ikon.set_visible(ya)

    def butir(self):
        """[(tulisan, yang dilakukan, keadaan)], None untuk garis pemisah. Tanpa yang dilakukan: tidak bisa dipilih.
        keadaan(): untuk yang bisa dicentang; yang dilakukan lalu menerima keadaan barunya."""
        pemutar, nama, dikunci = self.terkunci()
        return [(tr('Pengaturan'), lambda: self.buka(Gtk.get_current_event_time()), None),
                (tr('Lirik salah?'), lambda: self.salah(Gtk.get_current_event_time()), None),
                (tr('Lirik lengkap'), lambda: self.lengkap(Gtk.get_current_event_time()), None),
                (tr('Sembunyikan notch'), self.sembunyikan, self.tersembunyi),
                *([(tr('Sembunyikan saat layar penuh'), self.penuh[1], self.penuh[0])] if self.penuh else []),
                (tr('Atur posisi notch'), self.atur, self.diatur),
                (tr('Kunci ke {}').format(nama) if pemutar else tr('Kunci ke pemutar'),
                 pemutar and (lambda ya: self.kunci(pemutar if ya else None)), lambda: dikunci),
                (tr('Jangan ikuti {}').format(nama) if pemutar else tr('Jangan ikuti pemutar'),
                 pemutar and (lambda: self.abaikan(pemutar)), None),
                *([(tr('Periksa pembaruan'), self.periksa, None)] if self.periksa else []),
                (tr('Panduan'), lambda: self.panduan(Gtk.get_current_event_time()), None),
                None, (tr('Keluar dari Susur'), self.keluar, None)]

    def sync(self):
        """Samakan menunya dengan bahasa dan keadaan notch sekarang."""
        if sys.platform == 'win32':     # dibuat setiap kali dibuka
            return
        if self.bahasa != bahasa.kode:
            self.bahasa = bahasa.kode
            self.menu, self.baris = Gtk.Menu(), []
            for i, isi in enumerate(self.butir()):
                if not isi:
                    w = Gtk.SeparatorMenuItem()
                elif not isi[2]:
                    w = Gtk.MenuItem(label=isi[0])
                    w.connect('activate', lambda _, i=i: self.kini[i][1]())
                else:
                    w = Gtk.CheckMenuItem(label=isi[0])
                    w.connect('toggled', lambda w, i=i: self.busy or self.kini[i][1](w.get_active()))
                if isi:
                    self.baris.append((w, i))
                self.menu.append(w)
            self.menu.show_all()
            if XApp:
                self.ikon.set_secondary_menu(self.menu)
        self.busy, self.kini = True, self.butir()
        for w, i in self.baris:        # tulisannya bisa berubah, misalnya nama pemutar
            tulisan, lakukan, keadaan = self.kini[i]
            w.set_label(tulisan)
            w.set_sensitive(bool(lakukan))
            if keadaan:
                w.set_active(keadaan())
        self.busy = False

    def popup(self, ikon, tombol, waktu):
        if sys.platform != 'win32':
            self.menu.popup(None, None, Gtk.StatusIcon.position_menu, ikon, tombol, waktu)
        elif not self.busy:
            self.busy = True
            butir = self.butir()
            nyala = [bool(b and b[2] and b[2]()) for b in butir]
            threading.Thread(target=self.menu_windows, args=(butir, nyala), daemon=True).start()

    def menu_windows(self, butir, nyala):
        """Menu GTK terpotong di dekat taskbar, jadi dipakai menu Windows. Di utas sendiri, supaya liriknya tetap jalan."""
        try:
            nomor = windows.menu([b and (b[0], n, bool(b[1])) for b, n in zip(butir, nyala)])
            if nomor is not None:
                _, lakukan, keadaan = butir[nomor]
                GLib.idle_add(lambda: (lakukan(not nyala[nomor]) if keadaan else lakukan()) and False)
        finally:
            self.busy = False
