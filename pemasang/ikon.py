"""Ikon Susur: huruf S dari tiga baris lirik yang bersambung, separuhnya sudah dinyanyikan, di dalam notch.

Menulis ikon/*.svg (untuk Linux dan README), build/susur.ico (untuk Windows), dan build/susur.png (untuk tray Windows).
"""
import io, math, os, struct
import gi      # supaya DLL cairo ditemukan
import cairo

LATAR, NYANYI, BELUM = (0.09, 0.09, 0.14), (1, 1, 1), (0.55, 0.61, 0.9)
# pada kanvas 32x32: ujung kiri dan kanan garis, tinggi ketiga barisnya, dan setengah tebalnya
KIRI, KANAN, BARIS, TEBAL = 13, 19, (8.6, 15.8, 23), 2.05
UJUNG = 3               # baris atas dan bawah lebih panjang di ujungnya
PUTAR = (BARIS[1] - BARIS[0]) / 2


def notch(cr):
    cr.move_to(2, 2)
    cr.line_to(30, 2)
    cr.arc(21, 21, 9, 0, math.pi / 2)
    cr.arc(11, 21, 9, math.pi / 2, math.pi)
    cr.close_path()


def huruf(cr):
    """Garis luar huruf S sebagai satu bidang, karena ikon simbolis GTK hanya mewarnai bidang."""
    a, b, c = BARIS
    luar, dalam, pi = PUTAR + TEBAL, PUTAR - TEBAL, math.pi
    cr.new_path()
    cr.arc(KANAN + UJUNG, a, TEBAL, -pi / 2, pi / 2)
    cr.arc_negative(KIRI, a + PUTAR, dalam, -pi / 2, pi / 2)
    cr.arc(KANAN, b + PUTAR, luar, -pi / 2, pi / 2)
    cr.arc(KIRI - UJUNG, c, TEBAL, pi / 2, 3 * pi / 2)
    cr.arc_negative(KANAN, b + PUTAR, dalam, pi / 2, -pi / 2)
    cr.arc(KIRI, a + PUTAR, luar, pi / 2, 3 * pi / 2)
    cr.close_path()


def gambar(cr):
    notch(cr)
    cr.set_source_rgb(*LATAR)
    cr.fill()
    huruf(cr)
    cr.set_source_rgb(*BELUM)
    cr.fill()
    tengah = (KIRI + KANAN) / 2         # dari baris atas sampai pertengahan baris kedua
    cr.rectangle(0, 0, 32, BARIS[1] - PUTAR)
    cr.rectangle(0, BARIS[1] - PUTAR, tengah, PUTAR + TEBAL)
    cr.clip()
    huruf(cr)
    cr.set_source_rgb(*NYANYI)
    cr.fill()


class Jalur:
    """Mencatat garis dengan perintah yang sama seperti cairo, sebagai path SVG."""

    def __init__(self):
        self.d = []

    def titik(self, x, y):
        self.d.append(f'{"L" if self.d else "M"}{x:.4g} {y:.4g}')

    move_to = line_to = titik

    def new_path(self):
        self.d.clear()

    def busur(self, x, y, r, a, b, arah):
        self.titik(x + r * math.cos(a), y + r * math.sin(a))
        self.d.append(f'A{r:.4g} {r:.4g} 0 0 {arah} {x + r * math.cos(b):.4g} {y + r * math.sin(b):.4g}')

    def arc(self, *isi):
        self.busur(*isi, 1)

    def arc_negative(self, *isi):
        self.busur(*isi, 0)

    def close_path(self):
        self.d.append('Z')


def jalur(bentuk):
    j = Jalur()
    bentuk(j)
    return ''.join(j.d)


def heks(warna):
    return '#' + ''.join(f'{round(c * 255):02x}' for c in warna)


def svg(nama, ukuran, isi):
    with open(f'ikon/{nama}.svg', 'w', encoding='utf-8', newline='\n') as h:
        h.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{ukuran}" height="{ukuran}" viewBox="0 0 32 32">\n{isi}</svg>\n')


os.makedirs('ikon', exist_ok=True)
os.makedirs('build', exist_ok=True)
s, tengah = jalur(huruf), (KIRI + KANAN) / 2
svg('susur', 128, f'''<clipPath id="n"><path d="M0 0H32V{BARIS[1] - PUTAR:.4g}H{tengah:.4g}V{BARIS[1] + TEBAL:.4g}H0Z"/></clipPath>
<path fill="{heks(LATAR)}" d="{jalur(notch)}"/>
<path fill="{heks(BELUM)}" d="{s}"/>
<path fill="{heks(NYANYI)}" clip-path="url(#n)" d="{s}"/>
''')
svg('susur-symbolic', 16, f'<path fill="#2e3436" transform="translate(16 16) scale(1.45) translate(-16 -15.8)" d="{s}"/>\n')

isi = []
for n in (16, 32, 48, 256):
    kanvas = cairo.ImageSurface(cairo.FORMAT_ARGB32, n, n)
    cr = cairo.Context(kanvas)
    cr.scale(n / 32, n / 32)
    gambar(cr)
    png = io.BytesIO()
    kanvas.write_to_png(png)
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
