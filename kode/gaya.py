"""Gaya siap pakai untuk notch, sebagai titik awal sebelum pengguna mengubahnya sendiri.

Isinya sama dengan preset pengguna, tetapi tanpa ukuran notch dan pilihan seperti romaji. Tiap font berupa beberapa
pilihan: yang dipakai adalah yang pertama terpasang, karena font bawaan Linux dan Windows berbeda.
"""
import functools

from gi.repository import PangoCairo


@functools.lru_cache(maxsize=1)
def terpasang():
    return {f.get_name().lower(): f.get_name() for f in PangoCairo.FontMap.get_default().list_families()}


def font(*pilihan):
    return next((terpasang()[p.lower()] for p in pilihan if p.lower() in terpasang()), pilihan[-1])


def warna(heks, pekat=1):
    return [round(int(heks[i:i + 2], 16) / 255, 3) for i in (0, 2, 4)] + [pekat]


POLOS = 'Ubuntu', 'Noto Sans', 'Segoe UI', 'Sans'
SEMPIT = 'Ubuntu Sans', 'Ubuntu', 'Bahnschrift', 'Segoe UI', 'Sans'
SERIF = 'Noto Serif', 'Georgia', 'Serif'
BUKU = 'P052', 'Palatino Linotype', 'Noto Serif', 'Serif'
MESIN = 'Ubuntu Mono', 'Cascadia Mono', 'Consolas', 'Noto Sans Mono', 'Monospace'
KODE = 'M PLUS 1 Code', 'Noto Sans Mono', 'Cascadia Mono', 'Consolas', 'Monospace'
BULAT = 'URW Gothic', 'Century Gothic', 'Candara', 'Noto Sans', 'Sans'
TEBAL = 'Noto Sans', 'Segoe UI', 'Sans'

# nama: (latar, belum dinyanyikan, sudah dinyanyikan, judul, panel judul, font, font judul,
#        ukuran, jarak baris, jarak tepi, perataan lirik, perataan judul, judul tampil)
DAFTAR = {
    'Lampu kota': (warna('081f2b', 0.9), warna('ffffff'), warna('ffa039'), warna('d66ef0'), warna('000000', 0.88),
                   KODE, KODE, 14, 22, 10, 'center', 'center', True),
    'Karaoke': (warna('150a33', 0.94), warna('9d94dc'), warna('ffd43b'), warna('ff8ac4'), warna('26124f'),
                SEMPIT, SEMPIT, 18, 34, 18, 'center', 'center', True),
    'Kertas': (warna('f7f0e1', 0.97), warna('7a6345'), warna('2a1f14'), warna('9a4a2c'), warna('ece1ca'),
               SERIF, SERIF, 15, 31, 22, 'left', 'left', True),
    'Terminal': (warna('0a100b', 0.95), warna('4a9a5b'), warna('86ff9a'), warna('e0b354'), warna('132417'),
                 MESIN, MESIN, 16, 27, 16, 'left', 'left', True),
    'Senja': (warna('2b1326', 0.94), warna('c4869c'), warna('ffdca8'), warna('ff9e78'), warna('000000', 0),
              BUKU, POLOS, 17, 33, 20, 'center', 'center', True),
    'Laut': (warna('05222b', 0.94), warna('5ea4b0'), warna('e9fffb'), warna('f4bd8a'), warna('0a3440'),
             POLOS, POLOS, 15, 30, 20, 'left', 'right', True),
    'Aurora': (warna('0b1022', 0.94), warna('8393c4'), warna('7df5c4'), warna('bda2ff'), warna('151c38'),
               SEMPIT, SEMPIT, 16, 30, 20, 'right', 'right', True),
    'Kopi': (warna('211710', 0.95), warna('ad917a'), warna('ffedd6'), warna('e0a568'), warna('000000', 0),
             SERIF, POLOS, 16, 32, 22, 'left', 'left', True),
    'Sakura': (warna('fff1f5', 0.96), warna('ad5276'), warna('6d1a3d'), warna('a94a70'), warna('000000', 0),
               BULAT, BULAT, 15, 32, 20, 'center', 'center', True),
    'Kontras tinggi': (warna('000000'), warna('a6a6a6'), warna('ffe600'), warna('ffffff'), warna('000000', 0),
                       TEBAL, TEBAL, 18, 36, 18, 'center', 'center', True),
    'Kaca': (warna('10131a', 0.55), warna('ffffff', 0.6), warna('ffffff'), warna('ffffff', 0.75), warna('000000', 0),
             POLOS, POLOS, 16, 31, 20, 'center', 'center', False),
}
KUNCI = ('background', 'text_color', 'sung_color', 'title_color', 'title_background', 'font', 'title_font',
         'size', 'line_height', 'padding', 'align', 'title_align', 'title')
OTOMATIS = {'title_size': 0, 'title_height': 0}       # ukuran judul mengikuti huruf lirik


def judul(ukuran, huruf=0, tinggi=0):
    """(ukuran huruf judul, tinggi panelnya) dalam piksel. ukuran: huruf lirik. huruf dan tinggi: 0 berarti otomatis."""
    huruf = huruf or ukuran * 0.75
    return huruf, max(tinggi, huruf * 1.35) if tinggi else huruf * 1.6 / 0.75


def siap(bawaan):
    """[(nama, gaya)], yang pertama gaya bawaan Susur. bawaan: {nama di config.toml: nilai bawaannya}."""
    out = [('Bawaan', {k: bawaan[k] for k in KUNCI} | OTOMATIS)]
    for nama, isi in DAFTAR.items():
        gaya = dict(zip(KUNCI, isi))
        gaya['font'], gaya['title_font'] = font(*gaya['font']), font(*gaya['title_font'])
        gaya |= OTOMATIS
        if gaya['title_font'] == gaya['font']:
            gaya['title_font'] = ''
        out.append((nama, gaya))
    return out
