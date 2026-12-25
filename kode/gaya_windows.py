"""Gaya jendela pengaturan di Windows: warna dan bentuknya mengikuti aplikasi Pengaturan Windows 11."""
from gi.repository import Gdk, Gtk

import windows

TERANG = dict(latar='#f3f3f3', kartu='#fbfbfb', tepi='#e5e5e5', isian='#ffffff', garis='#d1d1d1',
              sentuh='#f6f6f6', tekan='#ebebeb', teks='#1b1b1b', redup='#5d5d5d', mati='#a0a0a0',
              pilih='rgba(0,0,0,0.045)', saklar='#868686', di_aksen='#ffffff', aksen='#005fb8')
GELAP = dict(latar='#202020', kartu='#2b2b2b', tepi='#1d1d1d', isian='#373737', garis='#4a4a4a',
             sentuh='#3d3d3d', tekan='#323232', teks='#ffffff', redup='#c5c5c5', mati='#787878',
             pilih='rgba(255,255,255,0.07)', saklar='#9e9e9e', di_aksen='#000000', aksen='#60cdff')
CSS = '''
.susur, dialog { background: LATAR; color: TEKS; }
.susur, dialog, menu, tooltip { font-family: "Segoe UI Variable Text", "Segoe UI"; font-size: 10pt; }
.susur scrolledwindow, .susur viewport, .susur stack, .susur list { background: none; border: none; }
.susur .judul { font-size: 20pt; font-weight: 600; }
.susur .bagian { font-weight: 600; }
.susur .redup, .susur .dim-label { color: REDUP; opacity: 1; font-size: 9pt; }
.susur .kartu { background: KARTU; border: 1px solid TEPI; border-radius: 5px; padding: 8px 16px; min-height: 34px; }

.susur row { border-radius: 5px; padding: 8px 12px; margin: 2px 0; color: TEKS; background: none; outline: none; }
.susur row:hover, .susur row:selected { background: PILIH; color: TEKS; }
.susur row:selected { box-shadow: inset 3px 0 AKSEN; }

button, combobox button { background: ISIAN; color: TEKS; border: 1px solid GARIS; border-radius: 5px; box-shadow: none;
                          text-shadow: none; -gtk-icon-shadow: none; padding: 4px 12px; min-height: 22px; }
button:hover { background: SENTUH; }
button:active, button:checked { background: TEKAN; }
button:disabled { background: KARTU; color: MATI; border-color: TEPI; }
button.flat { background: none; border-color: transparent; padding: 4px 8px; }
button.flat:hover { background: PILIH; }
button.destructive-action, button.suggested-action { background: AKSEN; color: DI_AKSEN; border-color: AKSEN; }
button.destructive-action:hover, button.suggested-action:hover { background: alpha(AKSEN, 0.9); }
button:focus, row:focus, switch:focus { outline: 2px solid alpha(TEKS, 0.8); outline-offset: 1px; -gtk-outline-radius: 6px; }

entry, spinbutton { background: ISIAN; color: TEKS; border: 1px solid GARIS; border-radius: 5px; box-shadow: none; min-height: 30px; }
spinbutton entry { background: none; border: none; min-height: 28px; }
entry:focus, spinbutton:focus { border-color: GARIS; box-shadow: inset 0 -2px AKSEN; }
entry:disabled, spinbutton:disabled { background: KARTU; color: MATI; border-color: TEPI; }
spinbutton button { background: none; border: none; border-radius: 4px; color: REDUP; padding: 0 6px; margin: 3px 2px; min-height: 0; }
spinbutton button:hover { background: PILIH; }
spinbutton button:disabled { color: MATI; }

switch { background: none; border: 1px solid SAKLAR; border-radius: 10px; box-shadow: none; font-size: 0; color: transparent; outline-offset: 2px; }
switch slider { background: REDUP; border: none; border-radius: 6px; box-shadow: none; min-width: 12px; min-height: 12px; margin: 3px 4px; }
switch:checked { background: AKSEN; border-color: AKSEN; }
switch:checked slider { background: DI_AKSEN; }
switch:disabled { border-color: MATI; }
switch:disabled slider { background: MATI; }
switch image { color: transparent; }

scale trough { background: SAKLAR; border: none; border-radius: 2px; min-height: 4px; }
scale highlight { background: AKSEN; border: none; border-radius: 2px; min-height: 4px; }
scale slider { background: AKSEN; border: 4px solid ISIAN; border-radius: 10px; box-shadow: 0 0 0 1px GARIS; min-width: 12px; min-height: 12px; margin: -8px; }
scale value { color: REDUP; }

menu { background: KARTU; border: 1px solid GARIS; padding: 3px; }
menu menuitem { color: TEKS; border-radius: 4px; padding: 6px 12px; }
menu menuitem:hover { background: PILIH; color: TEKS; }
'''


def pasang(pilihan='auto', sebelumnya=[]):
    """Pakai tema terang atau gelap dan warna aksen Windows yang sekarang. pilihan: auto (ikut Windows), light, dark."""
    windows.paksa_gelap = {'dark': True, 'light': False}.get(pilihan)
    gelap, aksen = windows.tema()
    warna = dict(GELAP if gelap else TERANG)
    if aksen:
        warna['aksen'] = aksen
        r, g, b = (int(aksen[i:i + 2], 16) for i in (1, 3, 5))
        warna['di_aksen'] = '#000000' if r * 0.299 + g * 0.587 + b * 0.114 > 140 else '#ffffff'
    css = CSS
    for nama in sorted(warna, key=len, reverse=True):      # DI_AKSEN lebih dulu dari AKSEN
        css = css.replace(nama.upper(), warna[nama])
    Gtk.Settings.get_default().set_properties(gtk_application_prefer_dark_theme=gelap, gtk_dialogs_use_header=False)
    gaya, layar = Gtk.CssProvider(), Gdk.Screen.get_default()
    gaya.load_from_data(css.encode())
    if sebelumnya:
        Gtk.StyleContext.remove_provider_for_screen(layar, sebelumnya.pop())
    Gtk.StyleContext.add_provider_for_screen(layar, gaya, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    sebelumnya.append(gaya)


def kepala(jendela):
    """Samakan warna kepala jendela dengan isinya. Dipanggil sebelum jendela ditampilkan."""
    jendela.get_style_context().add_class('susur')
    jendela.connect_after('realize', lambda w: windows.kepala_gelap(windows.jendela(w.get_title())))
