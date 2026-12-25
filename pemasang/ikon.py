"""Buat build/susur.ico: notch dengan satu baris lirik yang separuhnya sudah dinyanyikan."""
import io, math, struct
import gi      # supaya DLL cairo ditemukan
import cairo

isi = []
for n in (16, 32, 48, 256):
    gambar = cairo.ImageSurface(cairo.FORMAT_ARGB32, n, n)
    cr = cairo.Context(gambar)
    cr.scale(n / 32, n / 32)
    cr.move_to(1, 4)
    cr.line_to(31, 4)
    cr.arc(24, 21, 7, 0, math.pi / 2)
    cr.arc(8, 21, 7, math.pi / 2, math.pi)
    cr.close_path()
    cr.set_source_rgb(0.09, 0.09, 0.14)
    cr.fill()
    cr.set_line_width(3)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for x1, x2, y, warna in ((10, 22, 10, (0.36, 0.40, 0.62)), (7, 25, 17, (0.55, 0.61, 0.9)), (7, 16, 17, (1, 1, 1)),
                             (11, 21, 23.5, (0.36, 0.40, 0.62))):
        cr.set_source_rgb(*warna)
        cr.move_to(x1, y)
        cr.line_to(x2, y)
        cr.stroke()
    png = io.BytesIO()
    gambar.write_to_png(png)
    isi.append((n, png.getvalue()))
with open('build/susur.png', 'wb') as h:       # untuk tray
    h.write(isi[1][1])
letak = 6 + 16 * len(isi)
with open('build/susur.ico', 'wb') as h:
    h.write(struct.pack('<HHH', 0, 1, len(isi)))
    for n, png in isi:
        h.write(struct.pack('<BBBBHHII', n % 256, n % 256, 0, 0, 1, 32, len(png), letak))
        letak += len(png)
    for _, png in isi:
        h.write(png)
