"""Pilihan pengguna untuk satu lagu: lirik pengganti, geseran waktu, atau tanpa lirik. Hanya disimpan di komputer ini.

Lagu dikenali dari artis, judul, dan durasinya, jadi pilihannya berlaku di semua pemutar.
"""
import json, os, sys

from bahasa import tr

FILE = os.path.expanduser('~/.config/susur/lagu.json')
# lirik: [waktu, teks, romaji] atau None, kadang ditambah waktu per kata (lihat sumber.py). dari: nama layanannya. geser: detik, positif berarti lirik lebih cepat
KOSONG = {'lirik': None, 'dari': '', 'geser': 0.0, 'sembunyi': False}
TERJAUH = 60            # geseran terbesar (detik)
SELISIH = 2             # durasi dari VLC bisa sedikit berbeda setiap kali lagunya diputar


def benar_kata(baris):
    """Waktu per kata untuk satu baris: untuk teksnya dan untuk romajinya."""
    return len(baris) == 2 and all(k is None or k and all(
        len(x) == 3 and all(type(v) in (int, float) for v in x) and type(x[2]) is int for x in k) for k in baris)


def benar(b):
    """Periksa satu lagu dari file; isinya bisa saja diubah dengan tangan."""
    lirik = b.get('lirik')
    if lirik is not None:
        waktu, teks, romaji, *kata = lirik
        if not (len(waktu) == len(teks) == len(romaji) > 0 and all(type(w) in (int, float) for w in waktu)
                and waktu == sorted(waktu) and all(isinstance(t, str) for t in [*teks, *romaji])):
            raise ValueError(b['judul'])
        if kata and not (len(kata) == 1 and len(kata[0]) == len(waktu) and all(map(benar_kata, kata[0]))):
            raise ValueError(b['judul'])
    return {'artis': str(b['artis']), 'judul': str(b['judul']), 'durasi': int(b['durasi']), 'lirik': lirik,
            'dari': str(b.get('dari', '')), 'geser': max(-TERJAUH, min(TERJAUH, float(b.get('geser', 0)))),
            'sembunyi': b.get('sembunyi') is True}


def muat():
    try:
        with open(FILE, encoding='utf-8') as h:
            return [benar(b) for b in json.load(h)]
    except FileNotFoundError:
        return []
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        print(tr('{} tidak terbaca:').format('lagu.json'), e, file=sys.stderr)
        if os.path.exists(FILE):        # jangan sampai tertimpa saat ada pilihan baru
            os.replace(FILE, FILE + '.rusak')
        return []


def simpan():
    try:
        os.makedirs(os.path.dirname(FILE), exist_ok=True)
        # isinya menunjukkan lagu yang diputar, jadi hanya bisa dibaca pemiliknya
        with open(FILE + '.tmp', 'w', encoding='utf-8', opener=lambda f, cara: os.open(f, cara, 0o600)) as h:
            json.dump(semua, h, ensure_ascii=False, separators=(',', ':'))
        os.replace(FILE + '.tmp', FILE)
    except OSError as e:
        print(tr('{} tidak bisa disimpan:').format('lagu.json'), e, file=sys.stderr)


semua = muat()


def temukan(artis, judul, durasi):
    sama = [b for b in semua if (b['artis'], b['judul']) == (artis, judul) and abs(b['durasi'] - durasi) <= SELISIH]
    return min(sama, key=lambda b: abs(b['durasi'] - durasi), default=None)


def pilihan(artis, judul, durasi):
    """Pilihan untuk lagu ini; sama dengan KOSONG kalau semuanya otomatis."""
    b = temukan(artis, judul, durasi) or KOSONG
    return {k: b[k] for k in KOSONG}


def ubah(artis, judul, durasi, **baru):
    """Ganti sebagian pilihan untuk lagu ini. Yang kembali ke KOSONG dihapus dari file."""
    b = temukan(artis, judul, durasi)
    if b:
        semua.remove(b)
    isi = {k: (b or KOSONG)[k] for k in KOSONG} | baru
    if isi != KOSONG:
        semua.append({'artis': artis, 'judul': judul, 'durasi': durasi, **isi})
    simpan()
