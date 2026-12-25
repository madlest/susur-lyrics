"""Ikon Susur di tray: jalan ke pengaturan dan tombol keluar, juga saat notch tidak terlihat."""
import os, sys

import gi
from gi.repository import Gdk, Gtk
XApp = None
if sys.platform == 'win32':
    import gaya_windows
else:
    try:        # ikon tray Cinnamon, MATE, dan Xfce di Mint; tanpa itu dipakai ikon tray GTK yang lama
        gi.require_version('XApp', '1.0')
        from gi.repository import XApp
    except (ImportError, ValueError):
        pass

import bahasa
from bahasa import tr

GAMBAR = os.path.join(getattr(sys, '_MEIPASS', ''), 'susur.png')      # dibuat pemasang/ikon.py untuk Windows


class Tray:
    def __init__(self, buka, tersembunyi, sembunyikan, keluar, periksa=None):
        """buka(waktu): jendela pengaturan. tersembunyi() dan sembunyikan(ya): notch.
        periksa(): cari pembaruan, kalau Susur bisa memperbarui dirinya."""
        self.buka, self.tersembunyi, self.sembunyikan = buka, tersembunyi, sembunyikan
        self.keluar, self.periksa, self.bahasa, self.busy = keluar, periksa, None, False
        self.terlihat = None
        if XApp:
            self.ikon = XApp.StatusIcon()
            self.ikon.set_name('susur')
            self.ikon.set_icon_name('audio-x-generic-symbolic')
            self.ikon.connect('activate', lambda _, tombol, waktu: tombol == Gdk.BUTTON_PRIMARY and buka(waktu))
        else:
            self.ikon = Gtk.StatusIcon()
            if os.path.exists(GAMBAR):
                self.ikon.set_from_file(GAMBAR)
            else:
                self.ikon.set_from_icon_name('audio-x-generic')
            self.ikon.connect('activate', lambda _: buka(Gtk.get_current_event_time()))
            self.ikon.connect('popup-menu', self.popup)
        self.ikon.set_tooltip_text('Susur')
        self.sync()

    def tampil(self, ya):
        if ya != self.terlihat:
            self.terlihat = ya
            self.ikon.set_visible(ya)

    def sync(self):
        """Samakan menunya dengan bahasa dan keadaan notch sekarang."""
        if self.bahasa != bahasa.kode:
            self.bahasa = bahasa.kode
            self.menu = Gtk.Menu()
            self.saklar = Gtk.CheckMenuItem(label=tr('Sembunyikan notch'))
            self.saklar.connect('toggled', lambda w: self.busy or self.sembunyikan(w.get_active()))
            for isi in (self.butir(tr('Pengaturan'), lambda: self.buka(Gtk.get_current_event_time())), self.saklar,
                        self.periksa and self.butir(tr('Periksa pembaruan'), self.periksa),
                        Gtk.SeparatorMenuItem(), self.butir(tr('Keluar dari Susur'), self.keluar)):
                if isi:
                    self.menu.append(isi)
            self.menu.show_all()
            if XApp:
                self.ikon.set_secondary_menu(self.menu)
        self.busy = True
        self.saklar.set_active(self.tersembunyi())
        self.busy = False

    @staticmethod
    def butir(tulisan, lakukan):
        w = Gtk.MenuItem(label=tulisan)
        w.connect('activate', lambda _: lakukan())
        return w

    def popup(self, ikon, tombol, waktu):
        if sys.platform == 'win32':
            gaya_windows.pasang()
        self.menu.popup(None, None, Gtk.StatusIcon.position_menu, ikon, tombol, waktu)
