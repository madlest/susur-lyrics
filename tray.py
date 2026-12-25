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
    """Nama ikon kalau sudah terpasang di tema (paket .deb), selain itu letak filenya di folder ini."""
    file = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'ikon', nama + '.svg')
    return nama if Gtk.IconTheme.get_default().has_icon(nama) or not os.path.exists(file) else file


GAMBAR = os.path.join(getattr(sys, '_MEIPASS', ''), 'susur.png')      # dibuat pemasang/ikon.py untuk Windows


class Tray:
    def __init__(self, buka, tersembunyi, sembunyikan, keluar, salah, periksa=None):
        """buka(waktu): jendela pengaturan. tersembunyi() dan sembunyikan(ya): notch.
        salah(waktu): halaman untuk lirik yang salah. periksa(): cari pembaruan, kalau Susur bisa memperbarui dirinya."""
        self.buka, self.tersembunyi, self.sembunyikan = buka, tersembunyi, sembunyikan
        self.keluar, self.salah, self.periksa = keluar, salah, periksa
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
        """[(tulisan, yang dilakukan)], None untuk garis pemisah."""
        return [(tr('Pengaturan'), lambda: self.buka(Gtk.get_current_event_time())),
                (tr('Lirik salah?'), lambda: self.salah(Gtk.get_current_event_time())),
                (tr('Sembunyikan notch'), None),
                *([(tr('Periksa pembaruan'), self.periksa)] if self.periksa else []),
                None, (tr('Keluar dari Susur'), self.keluar)]

    def sync(self):
        """Samakan menunya dengan bahasa dan keadaan notch sekarang."""
        if sys.platform == 'win32':     # dibuat setiap kali dibuka
            return
        if self.bahasa != bahasa.kode:
            self.bahasa = bahasa.kode
            self.menu = Gtk.Menu()
            for isi in self.butir():
                if not isi:
                    w = Gtk.SeparatorMenuItem()
                elif isi[1]:
                    w = Gtk.MenuItem(label=isi[0])
                    w.connect('activate', lambda _, lakukan=isi[1]: lakukan())
                else:
                    w = self.saklar = Gtk.CheckMenuItem(label=isi[0])
                    w.connect('toggled', lambda w: self.busy or self.sembunyikan(w.get_active()))
                self.menu.append(w)
            self.menu.show_all()
            if XApp:
                self.ikon.set_secondary_menu(self.menu)
        self.busy = True
        self.saklar.set_active(self.tersembunyi())
        self.busy = False

    def popup(self, ikon, tombol, waktu):
        if sys.platform != 'win32':
            self.menu.popup(None, None, Gtk.StatusIcon.position_menu, ikon, tombol, waktu)
        elif not self.busy:
            self.busy = True
            threading.Thread(target=self.menu_windows, args=(self.butir(), self.tersembunyi()), daemon=True).start()

    def menu_windows(self, butir, tersembunyi):
        """Menu GTK terpotong di dekat taskbar, jadi dipakai menu Windows. Di utas sendiri, supaya liriknya tetap jalan."""
        try:
            nomor = windows.menu([b and (b[0], not b[1] and tersembunyi) for b in butir])
            if nomor is not None:
                lakukan = butir[nomor][1] or (lambda: self.sembunyikan(not tersembunyi))
                GLib.idle_add(lambda: lakukan() and False)
        finally:
            self.busy = False
