"""Sumber lirik: file .lrc di sebelah lagu atau di folder lirik, dan layanan lirik di internet.

Semua fungsi di sini dipanggil dari utas terpisah, jadi boleh menunggu jaringan.
Lirik selalu berbentuk (waktu dalam detik, teks, romaji), tiga daftar yang sama panjang. Sebagian sumber menambahkan
daftar keempat, waktu per kata: untuk tiap baris (untuk teksnya, untuk romajinya), masing-masing dari per_kata().
"""
import base64, collections, concurrent.futures, functools, hashlib, json, os, re, sys, time, unicodedata
import urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

from bahasa import tr
from romaji import ada_kamus, berbahasa_jepang

CACHE = os.path.expanduser('~/.cache/susur')
LRC = re.compile(r'((?:\[\d+:\d+(?:[.:]\d+)?\]\s*)+)(.*)')
TAG = re.compile(r'\[(\d+):(\d+)(?:[.:](\d+))?\]')
OFFSET = re.compile(r'(?im)^\s*\[offset:\s*([+-]?\d+)\s*\]')
KATA = re.compile(r'<\d+:\d+(?:[.:]\d+)?>\s?')         # waktu per kata di dalam baris
KANA = re.compile('[\u3041-\u3096\u30a1-\u30fa]')     # pembeda lagu Jepang dari Mandarin
BUKAN_LATIN = re.compile('[\u3041-\u3096\u30a1-\u30fa\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7a3]')     # Jepang, Mandarin, Korea
HAN = re.compile('[\u3400-\u4dbf\u4e00-\u9fff]')
FILE_SIMPANAN = re.compile(r'[0-9a-f]{32}\.(?:lrc|\w+\.json)')       # lihat simpanan()
JEDA = 5                # detik; jeda yang lebih singkat tidak dihitung mundur
TERPANJANG = 3600       # detik; yang lebih panjang pasti bukan lagu, dan ditolak lrclib
VIDEO = re.compile(r'\.(?:mp4|m4v|mkv|webm|avi|mov|wmv|flv|mpe?g|m2ts|mts|ts|vob|ogv|3gp)(?:[?#]|$)', re.I)
SELISIH = 3             # beda durasi yang masih dianggap rekaman yang sama
BANYAK = 6              # calon dari tiap layanan yang ditawarkan ke pengguna
Lagu = collections.namedtuple('Lagu', 'artis judul album durasi')
Calon = collections.namedtuple('Calon', 'dari judul artis durasi lirik')


# ---------- membaca lirik ----------
def parse(raw):
    rows = []
    for line in raw.splitlines():
        m = LRC.match(line.strip())
        if m:
            for a, b, c in TAG.findall(m.group(1)):
                rows.append((int(a) * 60 + float(f'{b}.{c or 0}'),
                             KATA.sub('', m.group(2)).strip() or '♪'))
    rows.sort(key=lambda r: r[0])
    return [r[0] for r in rows], [r[1] for r in rows], [''] * len(rows)


def berwaktu(lirik):
    """Lirik itu sendiri kalau baris-barisnya benar-benar punya waktu, selain itu None."""
    return lirik if lirik and len(set(lirik[0])) > 1 else None


def per_kata(bagian, teks):
    """Waktu per kata untuk satu baris: [(mulai, selesai, jumlah huruf sampai akhir kata itu)] dalam detik, atau None
    kalau tidak ada atau tidak cocok dengan teks barisnya. bagian: [(kata, mulai, selesai)]."""
    if not teks.strip() or ''.join(b[0] for b in bagian) != teks:
        return None
    awal, akhir = len(teks) - len(teks.lstrip()), len(teks.strip())
    out, jumlah = [], 0
    for kata, a, b in bagian:
        if out:     # kata yang tumpang tindih disambung, supaya isiannya tidak melompat
            a = max(a, out[-1][0])
            out[-1] = out[-1][0], min(out[-1][1], a), out[-1][2]
        jumlah += len(kata)
        out.append((a, max(a, b), max(0, min(akhir, jumlah - awal))))
    return out


def ada_kata(lirik):
    """True kalau lirik itu punya waktu per kata."""
    return bool(lirik and len(lirik) > 3 and any(k[0] for k in lirik[3]))


def baca_teks(path):
    with open(path, 'rb') as h:
        data = h.read(1 << 20)
    if data[:2] in (b'\xff\xfe', b'\xfe\xff'):
        return data.decode('utf-16', 'replace')
    try:
        return data.decode('utf-8-sig')
    except UnicodeDecodeError:
        pass
    try:        # file lama dari Jepang; tanpa kana berarti salah tebak
        s = data.decode('cp932')
        if KANA.search(s):
            return s
    except UnicodeDecodeError:
        pass
    return data.decode('latin-1')


def berkas(url):
    """Letak file dari xesam:url, atau None kalau bukan file di komputer ini."""
    if url.startswith('file://'):
        return urllib.parse.unquote(urllib.parse.urlsplit(url.replace('#', '%23').replace('?', '%3F')).path)
    return url if url.startswith('/') else None


def tanpa_artis(artis):
    return not artis.strip() or artis.strip().casefold() in TAK_DIKENAL


def di_sebelah(url):
    """Lirik dari file .lrc bernama sama di folder lagunya."""
    path = berkas(url)
    for akhiran in ('.lrc', '.LRC') if path else ():
        lirik = baca_lrc(os.path.splitext(path)[0] + akhiran)
        if lirik:
            return lirik
    return None


def baca_lrc(f):
    try:
        if os.path.isfile(f):
            raw = baca_teks(f)
            waktu, teks, romaji = parse(raw)
            m = OFFSET.search(raw)
            if m:       # menurut kebiasaan LRC, positif berarti lirik lebih cepat
                waktu = [max(0.0, w - int(m[1]) / 1000) for w in waktu]
            if waktu:
                return waktu, teks, romaji
    except OSError as e:
        print(tr('Gagal membaca {}:').format(f), e, file=sys.stderr)
    return None


@functools.lru_cache(maxsize=1)
def indeks(folder, _):
    """{judul: [(artis atau '', file)]} untuk semua .lrc di folder itu dan folder di dalamnya."""
    isi, jumlah = collections.defaultdict(list), 0
    for induk, anak, file in os.walk(folder):
        anak.sort()
        for f in sorted(file):
            if f.lower().endswith('.lrc'):
                f = os.path.join(induk, f)
                for artis, judul in tebakan(Lagu('', dari_nama_file(f), '', 0)):
                    isi[inti(judul)].append((artis, f))
        jumlah += len(file) + len(anak)
        if jumlah > 100_000:        # mungkin salah pilih folder, misalnya seluruh isi disk
            break
    return isi


def di_folder(folder, lagu):
    """Lirik dari folder lirik milik pengguna, dicocokkan dengan nama filenya: "Artis - Judul.lrc"."""
    if not lagu.judul:
        return None
    isi = indeks(os.path.expanduser(folder), time.monotonic() // 30)     # dibaca ulang setiap 30 detik
    lagu = lagu._replace(artis='' if tanpa_artis(lagu.artis) else lagu.artis)
    for artis, judul in tebakan(lagu):
        calon = isi.get(inti(judul), [])
        if artis:       # nama file tanpa artis dipakai kalau tidak ada yang lebih pasti
            cocok = [f for a, f in calon if a and artis_sama(artis, a)] or [f for a, f in calon if not a]
        else:
            cocok = [f for _, f in calon] if len(calon) == 1 else []
        for f in cocok:
            lirik = baca_lrc(f)
            if lirik:
                return lirik
    return None


# ---------- mencocokkan judul ----------
HIASAN = (r'official|video|audio|lyrics?|lirik|karaoke version|mv|m/v|pv|hd|hq|4k|visuali[sz]er|remaster(?:ed)?|explicit|'
          r'feat|ft|featuring|prod|歌詞|歌ってみた|公式|full ver')
VERSI = r'live|remix|acoustic|akustik|cover|instrumental|sped|slowed|nightcore|unplugged|demo'
KURUNG = re.compile(rf'\s*[(\[（【〔](?![^)\]）】〕]*\b(?:{VERSI})\b)(?=[^)\]）】〕]*(?<![a-z])(?:{HIASAN})(?![a-z]))'
                    r'[^)\]）】〕]*[)\]）】〕]', re.I)
EKOR = re.compile(r'\s+(?:[-–—|]\s*(?:official\b|lyrics?\b|(?:\d{4}\s+)?remaster).*|(?:feat|ft)\.?\s.*)$', re.I)
PISAH = re.compile(r'\s+[-–—―]\s+')
ANTAR = re.compile(r'\s*(?:[,;&/×、・]|\bfeat\.?|\bft\.?|\bfeaturing\b|\band\b|\bx\b)\s*', re.I)
TAK_DIKENAL = {'unknown', 'unknown artist', '<unknown>', 'various artists', 'tidak diketahui',
               'tak diketahui', 'artis tidak diketahui'}


def bersih(judul):
    """Judul tanpa hiasan seperti (Official Video). Remix dan Live tetap, karena waktunya lain."""
    s = EKOR.sub('', KURUNG.sub('', unicodedata.normalize('NFKC', judul))).strip()
    return s or judul


def inti(s):
    s = unicodedata.normalize('NFKC', s).casefold()
    return re.sub(r'[\W_]+', '', s) or s.strip()


def para_artis(s):
    s = re.sub(r'\s+-\s+topic$|vevo$', '', s.strip(), flags=re.I)
    return {inti(x) for x in [s, *ANTAR.split(s)] if x.strip()}


def artis_sama(a, b):
    a, b = para_artis(a), para_artis(b)
    return bool(a & b) or any(len(x) > 3 and len(y) > 3 and (x in y or y in x) for x in a for y in b)


def dari_nama_file(url):
    """Judul dari nama file, untuk lagu tanpa tag."""
    path = berkas(url)
    if not path:
        return ''
    s = os.path.splitext(os.path.basename(path))[0]
    s = s if ' ' in s else s.replace('_', ' ')
    return re.sub(r'^(?:\d{1,3}\s*[-.)]\s*|0\d\s+)(?=\S)', '', s).strip() or s


def tebakan(lagu):
    """Pasangan (artis, judul) yang mungkin, dari yang paling masuk akal."""
    judul = bersih(lagu.judul)
    out = [] if not judul else [(lagu.artis, judul)]
    kiri, *kanan = PISAH.split(judul, maxsplit=1)
    if kanan and kiri and kanan[0]:
        belah = [(kiri, bersih(kanan[0])), (bersih(kanan[0]), kiri)]
        out = out + belah[:1] if lagu.artis else belah + out
    return out


def pilih(calon, artis, judul, durasi):
    """Isi calon yang cocok, atau None. calon: [(judul, artis, durasi, isi)].
    Lebih baik tanpa lirik daripada lirik lagu lain."""
    calon = [c for c in calon if inti(bersih(c[0] or '')) == inti(judul)]
    if durasi:
        calon = sorted((c for c in calon if c[2] and abs(c[2] - durasi) <= SELISIH),
                       key=lambda c: abs(c[2] - durasi))
    if artis:
        calon = [c for c in calon if artis_sama(artis, c[1] or '')]
    elif any(not artis_sama(calon[0][1] or '', c[1] or '') for c in calon[1:]):
        return None     # judul yang sama dipakai beberapa artis, tidak bisa dipastikan
    if calon and not durasi:    # rekaman yang paling umum
        ramai = collections.Counter(round((c[2] or 0) / 4) for c in calon).most_common(1)[0][0]
        calon = [c for c in calon if round((c[2] or 0) / 4) == ramai]
    return calon[0][3] if calon else None


def pertanyaan(lagu):
    """Seperti tebakan(), ditambah judulnya saja: pengguna yang memilih, jadi boleh lebih longgar."""
    tebak = tebakan(lagu)
    return list(dict.fromkeys([*tebak, *(('', j) for _, j in tebak)]))


def kemiripan(lagu):
    """Kunci untuk mengurutkan (judul, artis, durasi, ...) dari yang paling mirip dengan lagu ini."""
    tebak = tebakan(lagu)

    def nilai(c):
        judul, artis, durasi = c[:3]
        return (inti(bersih(judul or '')) not in [inti(j) for _, j in tebak],
                not any(a and artis_sama(a, artis or '') for a, _ in tebak),
                abs((durasi or 0) - lagu.durasi) if lagu.durasi else 0)
    return nilai


# ---------- layanan di internet ----------
# Tiap layanan punya dua fungsi. Yang pertama memilih sendiri satu lirik untuk pencarian otomatis. Yang kedua,
# calon_..., menghasilkan daftar [(judul, artis, durasi, lirik)] untuk tiap pertanyaan, dan pengguna yang memilih.
class TetapAman(urllib.request.HTTPRedirectHandler):
    """Judul lagu tidak boleh ikut dialihkan dari https ke sambungan yang bisa dibaca orang lain."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if req.full_url.startswith('https:') and not newurl.startswith('https:'):
            raise urllib.error.HTTPError(newurl, code, 'https -> http', headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


pembuka = urllib.request.build_opener(TetapAman)


def ambil(url, data=None, **kepala):
    if data is not None:
        data = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data, {'User-Agent': 'susur/0.1', **kepala})
    with pembuka.open(req, timeout=8) as r:
        return json.loads(r.read(1 << 22).decode('utf-8', 'replace'))


def query(alamat, **q):
    return alamat + '?' + urllib.parse.urlencode({k: v for k, v in q.items() if v not in ('', 0)})


def lrclib(lagu, masih, api='https://lrclib.net/api/'):
    artis, judul, album, durasi = lagu

    def cari(judul, artis):
        return [d for d in ambil(query(api + 'search', track_name=judul, artist_name=artis))
                if d.get('syncedLyrics')]

    lengkap = artis and judul and durasi
    if lengkap:
        try:
            d = ambil(query(api + 'get', track_name=judul, artist_name=artis, album_name=album,
                            duration=durasi))
            if d.get('syncedLyrics'):
                return d['syncedLyrics']
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
        hits = [d for d in cari(judul, artis) if abs((d.get('duration') or 0) - durasi) <= SELISIH]
        if hits:
            return min(hits, key=lambda d: abs(d['duration'] - durasi))['syncedLyrics']
    for a, j in tebakan(lagu):
        if lengkap and (a, j) == (artis, judul):
            continue        # baru saja dicari
        if not masih():
            return None
        dapat = pilih([(d.get('trackName'), d.get('artistName'), d.get('duration'), d['syncedLyrics'])
                       for d in cari(j, a)], a, j, durasi)
        if dapat:
            return dapat
    return None


def calon_lrclib(lagu, masih, api='https://lrclib.net/api/'):
    for a, j in pertanyaan(lagu):
        if not masih():
            return
        yield [(d.get('trackName'), d.get('artistName'), d.get('duration'), d['syncedLyrics'])
               for d in ambil(query(api + 'search', track_name=j, artist_name=a)) if d.get('syncedLyrics')]


def detik(s):
    """'1:02.5', '62.5s', atau 62.5 menjadi detik."""
    total = 0.0
    for bagian in str(s).rstrip('s').split(':'):
        total = total * 60 + float(bagian)
    return total


def satu_jawaban(tanya):
    """Layanan yang hanya memberi satu jawaban. tanya(artis, judul, lagu): (judul, artis, durasi, lirik) atau None."""
    def jawaban(lagu, masih):
        for a, j in tebakan(lagu):
            if not a or not masih():
                continue
            try:
                c = tanya(a, j, lagu)
            except urllib.error.HTTPError as e:
                if e.code != 404:
                    raise
                continue
            if c and c[3]:
                yield a, j, c

    def otomatis(lagu, masih):
        for a, j, c in jawaban(lagu, masih):
            dapat = pilih([c], a, j, lagu.durasi)
            if dapat:
                return dapat
        return None

    return otomatis, lambda lagu, masih: ([c] for _, _, c in jawaban(lagu, masih))


def sisipkan_jeda(waktu, teks, romaji, kata=()):
    """Tandai jeda panjang di tengah lagu dengan baris ♪, karena kebanyakan lirik tidak menandainya. Selesainya satu baris
    diketahui dari waktu per katanya; tanpa itu dianggap 7 detik, dan hanya untuk jeda yang jelas panjang."""
    out = []
    for i, (w, t, r) in enumerate(zip(waktu, teks, romaji)):
        k = kata[i] if kata else (None, None)
        if t == '♪' and out and out[-1][1] == '♪':      # jeda yang sama, ditandai dua kali
            continue
        out.append((w, t, r, k))
        if i + 1 == len(waktu) or t == '♪' or teks[i + 1] == '♪':
            continue
        habis = max((b for bagian in k if bagian for _, b, _ in bagian), default=None)
        mulai = max(w, habis) + 0.5 if habis is not None else w + 7
        if waktu[i + 1] - mulai >= JEDA:
            out.append((mulai, '♪', '', (None, None)))
    w, t, r, k = map(list, zip(*out)) if out else ([], [], [], [])
    return w, t, r, *([k] if kata else [])


def tanpa_kredit_awal(baris, suara, artis, judul):
    """Lirik LyricsPlus dari QQ Music diawali judul dan nama pembuat lagunya. Jabatannya, misalnya "混音" di depan titik dua,
    dianggap nama penyanyi dan dipindahkan ke suara: {kode: nama}, jadi yang tersisa di barisnya hanya nama orang."""
    sudah = set()
    for n, b in enumerate(baris):
        teks, kode = b.get('text') or '', (b.get('element') or {}).get('singer')
        nama = suara.get(kode) or ''
        jabatan = (nama and kode not in sudah and not re.fullmatch('[男女合唱齐齊]+', nama)
                   and not artis_sama(artis, nama))
        sudah.add(kode)
        if not (jabatan or KREDIT.match(teks) or not n and ' - ' in teks and inti(teks).startswith(inti(judul))):
            return baris[n:]
    return []


def lyricsplus(a, j, lagu):
    d = ambil(query('https://lyricsplus.binimum.org/v2/lyrics/get', title=j, artist=a,
                    album=lagu.album, duration=lagu.durasi))
    m = d.get('metadata') or {}
    panjang = detik(m['totalDuration']) if m.get('totalDuration') else lagu.durasi
    baris = sorted((b for b in d.get('lyrics') or [] if b.get('time') is not None), key=lambda b: b['time'])
    if not m.get('totalDuration'):
        baris = tanpa_kredit_awal(baris, {v.get('alias'): v.get('name') for v in (m.get('agents') or {}).values()}, a, j)
    teks = [(b.get('text') or '').strip() or '♪' for b in baris]
    baca = [((b.get('transliteration') or {}).get('text') or '').strip() for b in baris]
    kata = [(per_kata([(s.get('text') or '', s['time'] / 1000, (s['time'] + (s.get('duration') or 0)) / 1000)
                       for s in b.get('syllabus') or [] if s.get('time') is not None], b.get('text') or ''), None)
            for b in baris]
    # yang terakhir: True kalau durasinya diketahui, jadi pasti untuk rekaman ini; dipakai dan dibuang oleh cari()
    return m.get('title') or j, m.get('artist') or a, panjang, baris and (
        [b['time'] / 1000 for b in baris], teks, ['' if r.lower() == t.lower() else r for r, t in zip(baca, teks)],
        kata, bool(m.get('totalDuration') and lagu.durasi))


def ttml(raw):
    baris = []
    for p in ET.fromstring(raw).iter('{http://www.w3.org/ns/ttml}p'):
        if p.get('begin'):
            baris.append((detik(p.get('begin')), ' '.join(''.join(p.itertext()).split()) or '♪'))
    baris.sort(key=lambda b: b[0])
    return [b[0] for b in baris], [b[1] for b in baris], [''] * len(baris)


def unison(a, j, lagu):
    d = ambil(query('https://unison.betterlyrics.org/lyrics', song=j, artist=a, duration=lagu.durasi))['data']
    if d.get('format') == 'plain':
        return None
    return (d.get('song'), d.get('artist'), d.get('duration') or lagu.durasi,
            (ttml if d.get('format') == 'ttml' else parse)(d['lyrics']))


KREDIT = re.compile(r'\s*(?:[\u4e00-\u9fff/ ]{1,8}|\w+ by)\s*[:：]')


def tanpa_kredit(raw):
    """Buang baris seperti '作词 : ...' yang ditaruh layanan Tiongkok di awal lagu."""
    return '\n'.join(b for b in raw.splitlines()
                     if not (m := re.match(r'\s*(?:\[[\d:.]+\])+', b)) or not KREDIT.match(b, m.end()))


def katalog(cari, lirik, kata=lambda artis, judul: f'{judul} {artis}'.strip(), potongan=False):
    """Layanan yang dicari dulu daftarnya, lalu diambil liriknya dengan nomor lagu. kata: susunan kata kuncinya.
    potongan: layanannya juga berisi lirik untuk potongan lagu, yang hanya bisa dibedakan dari durasinya. Jadi tanpa
    durasi tidak ditanya otomatis, dan hanya ditawarkan ke pengguna."""
    def tanya(lagu, masih):
        if potongan and not lagu.durasi:
            return None
        for a, j in tebakan(lagu):
            if not masih():
                return None
            nomor = pilih(cari(kata(a, j), lagu.durasi), a, j, lagu.durasi)
            if nomor:
                return parse(tanpa_kredit(lirik(nomor) or ''))
        return None

    def calon(lagu, masih):
        for a, j in pertanyaan(lagu):
            if not masih():
                return
            daftar = sorted(cari(kata(a, j), lagu.durasi), key=kemiripan(lagu))[:BANYAK]
            isi, salah = [], None
            with concurrent.futures.ThreadPoolExecutor(3) as kerja:     # satu per satu bisa belasan detik
                tugas = [kerja.submit(lambda n: masih() and lirik(n), c[3]) for c in daftar]
                for c, t in zip(daftar, tugas):
                    try:
                        isi.append((*c[:3], tanpa_kredit(t.result() or '')))
                    except Exception as e:      # satu lagu yang gagal tidak menghilangkan yang lain
                        salah = e
            if salah and not isi:
                raise salah
            yield isi
    return tanya, calon


def netease_cari(q, durasi=0):
    d = ambil('https://music.163.com/api/search/get', {'s': q, 'type': 1, 'limit': 10, 'offset': 0},
              Referer='https://music.163.com/')
    return [(s.get('name'), ', '.join(a.get('name') or '' for a in s.get('artists') or []),
             (s.get('duration') or 0) / 1000, s.get('id')) for s in (d.get('result') or {}).get('songs') or []]


def netease_lirik(nomor):
    d = ambil(query('https://music.163.com/api/song/lyric', id=nomor, lv=1, kv=1, tv=-1),
              Referer='https://music.163.com/')
    return (d.get('lrc') or {}).get('lyric')


def netease_romaji(nomor):
    """[(baris asli, romaji per suku kata)]; kosong kalau Netease tidak punya romajinya."""
    d = ambil(query('https://music.163.com/api/song/lyric', id=nomor, lv=1, kv=1, tv=-1, rv=-1),
              Referer='https://music.163.com/')
    asli, baca = (parse((d.get(k) or {}).get('lyric') or '') for k in ('lrc', 'romalrc'))
    baca = dict(zip(baca[0], baca[1]))
    return [(t, baca[w]) for w, t in zip(*asli[:2]) if baca.get(w, '♪') != '♪']


def qq_cari(q, durasi=0):
    asal = {'Referer': 'https://y.qq.com/'}
    d = ambil(query('https://c.y.qq.com/splcloud/fcgi-bin/smartbox_new.fcg', format='json', key=q), **asal)
    nomor = [s['mid'] for s in ((d.get('data') or {}).get('song') or {}).get('itemlist') or [] if s.get('mid')]
    if not nomor:
        return []
    d = ambil(query('https://c.y.qq.com/v8/fcg-bin/fcg_play_single_song.fcg', format='json',
                    songmid=','.join(nomor)), **asal)
    return [(s.get('name'), ', '.join(a.get('name') or '' for a in s.get('singer') or []),
             s.get('interval'), s.get('mid')) for s in d.get('data') or []]


def qq_lirik(nomor):
    s = ambil(query('https://c.y.qq.com/lyric/fcgi-bin/fcg_query_lyric_new.fcg', songmid=nomor,
                    format='json', nobase64=1), Referer='https://y.qq.com/').get('lyric') or ''
    if '[' in s:
        return s
    try:
        return base64.b64decode(s, validate=True).decode('utf-8', 'replace')
    except ValueError:      # lirik tanpa waktu, dikirim apa adanya; tidak bisa dipakai, tetapi layanannya tidak gagal
        return ''


def kugou_cari(q, durasi=0):
    """Yang dicari langsung liriknya. Dengan durasi, lirik untuk rekaman yang tepat ada di atas."""
    d = ambil(query('https://lyrics.kugou.com/search', ver=1, man='yes', client='pc', keyword=q, duration=durasi * 1000))
    out = {}        # satu rekaman sering punya beberapa lirik yang sama; cukup yang pertama
    for c in d.get('candidates') or []:
        lama = round((c.get('duration') or 0) / 1000)
        out.setdefault((c.get('song'), c.get('singer'), lama), (c['id'], c['accesskey']))
    return [(*k, v) for k, v in out.items()]


def kugou_kata(artis, judul):
    """Susunan nama file Kugou. Dengan "judul artis" banyak lagu tidak ditemukan, misalnya 晴天 dari 周杰伦."""
    return f'{artis} - {judul}' if artis else judul


def kugou_lirik(nomor):
    d = ambil(query('https://lyrics.kugou.com/download', ver=1, client='pc', id=nomor[0], accesskey=nomor[1], fmt='lrc'))
    return base64.b64decode(d.get('content') or '').decode('utf-8', 'replace')


# kode di config.toml: (nama, fungsi, fungsi calon). Liriknya berupa teks LRC, lirik jadi, atau None.
LAYANAN = {
    'lrclib': ('LRCLIB', lrclib, calon_lrclib),
    'lyricsplus': ('LyricsPlus', *satu_jawaban(lyricsplus)),
    'unison': ('Unison', *satu_jawaban(unison)),
    'netease': ('Netease Cloud Music', *katalog(netease_cari, netease_lirik)),
    'qq': ('QQ Music', *katalog(qq_cari, qq_lirik)),
    'kugou': ('Kugou', *katalog(kugou_cari, kugou_lirik, kugou_kata, potongan=True)),
}


def server(alamat):
    """Alamat server yang kompatibel dengan LRCLIB dalam bentuk baku, atau None kalau tidak boleh dipakai.
    Harus https, kecuali yang berjalan di komputer ini sendiri."""
    alamat = alamat.strip()
    if '://' not in alamat:
        alamat = 'https://' + alamat
    try:
        u = urllib.parse.urlsplit(alamat)
        u.port      # ValueError kalau bukan angka
    except ValueError:
        return None
    aman = u.scheme == 'https' or u.scheme == 'http' and u.hostname in ('localhost', '127.0.0.1', '::1')
    if not aman or not u.hostname or not re.fullmatch(r'[\w.:\[\]-]+', u.netloc) or u.query or u.fragment \
            or re.search(r'\s', alamat):
        return None
    return f'{u.scheme}://{u.netloc.lower()}{u.path.rstrip("/").removesuffix("/api").rstrip("/")}'


def layanan(kode):
    """(nama, fungsi, fungsi calon) untuk layanan bawaan atau server yang ditambahkan pengguna."""
    return LAYANAN.get(kode) or (kode.split('://')[-1], functools.partial(lrclib, api=kode + '/api/'),
                                 functools.partial(calon_lrclib, api=kode + '/api/'))


BAWAAN = ['lrclib', 'lyricsplus', 'unison', 'netease', 'qq', 'kugou']
BAWAAN_LAMA = ['lrclib', '-lyricsplus', '-unison', '-netease', '-qq', '-kugou']       # sampai versi 0.5.0


def urutan(nilai):
    """[(kode, menyala)] menurut urutan pengguna. Yang tidak disebut ada di akhir dan mati."""
    out = {v.lstrip('-'): not v.startswith('-') for v in nilai}
    return [*out.items(), *((k, False) for k in LAYANAN if k not in out)]


# ---------- pencarian ----------
nihil = set()       # (kode, kunci) yang sudah pasti tidak ada, selama notch berjalan
mogok = {}          # kode: kapan terakhir gagal dihubungi
ISTIRAHAT = 300     # detik; selama itu layanan yang gagal tidak didahulukan, supaya tiap lagu tidak ikut menunggunya


def simpanan(kode, kunci):
    # lrclib memakai nama lama supaya simpanan yang sudah ada tetap terpakai
    nama = kode if kode in LAYANAN else hashlib.md5(kode.encode()).hexdigest()[:12]
    return os.path.join(CACHE, kunci + ('.lrc' if kode == 'lrclib' else f'.{nama}.json'))


def file_simpanan():
    """[(kunci lagu, path, ukuran)] semua lirik dan romaji yang disimpan. Isi lain di folder itu, misalnya unduhan
    pembaruan, tidak termasuk."""
    out = []
    try:
        with os.scandir(CACHE) as isi:
            for f in isi:
                if FILE_SIMPANAN.fullmatch(f.name) and f.is_file(follow_symlinks=False):
                    out.append((f.name[:32], f.path, f.stat().st_size))
    except OSError as e:
        print(CACHE, e, file=sys.stderr)
    return out


def hapus_simpanan():
    """Hapus lirik dan romaji yang disimpan. Yang tadinya tidak ditemukan juga boleh dicari lagi."""
    for _, f, _ in file_simpanan():
        try:
            os.remove(f)
        except OSError as e:        # di Windows, file yang sedang dibaca tidak bisa dihapus
            print(f, e, file=sys.stderr)
    nihil.clear()


def seirama(a, b):
    """Baris-baris yang teksnya sama juga dinyanyikan pada waktu yang sama, jadi keduanya untuk rekaman yang sama.
    Aksara Mandarin sederhana dan tradisional dianggap sama kalau setidaknya separuh hurufnya sama."""
    def isi(lirik):
        return [(w, inti(t), set(HAN.findall(t))) for w, t in zip(lirik[0], lirik[1]) if t != '♪']

    def sama(s, h, t, i):
        return s == t or min(len(h), len(i)) > 2 and len(h & i) * 2 >= max(len(h), len(i))

    lain, beda = isi(b), []
    for w, s, h in isi(a):
        jarak = [abs(w - x) for x, t, i in lain if sama(s, h, t, i)]
        beda += [min(jarak)] if jarak else []
    return len(beda) >= max(4, len(a[0]) * 0.3) and sum(d < 1 for d in beda) >= len(beda) * 0.8


def cari(nilai, kunci, lagu, masih, utamakan_kata=False):
    """Tanyai layanan yang menyala satu per satu. masih(): False kalau lagunya sudah berganti.
    utamakan_kata: LyricsPlus, kalau menyala, ditanya lebih dulu karena bisa punya waktu per kata.
    Hasil: (lirik atau None, True kalau ada layanan yang gagal dihubungi)."""
    lagu = lagu._replace(artis='' if tanpa_artis(lagu.artis) else lagu.artis)
    gagal, sudah = False, {}

    def tanya(kode):
        nonlocal gagal
        if kode in sudah:
            return sudah[kode]
        if (kode, kunci) in nihil:
            return None
        f, lama = simpanan(kode, kunci), None
        try:
            if os.path.exists(f) and os.path.getsize(f):
                with open(f, encoding='utf-8') as h:
                    lama = berwaktu(parse(h.read()) if kode == 'lrclib' else json.load(h))
                if lama and (kode != 'lyricsplus' or len(lama) > 3):    # sampai 0.5.1 disimpan tanpa waktu per kata
                    return tuple(lama)
            if not lagu.judul or lagu.durasi > TERPANJANG or not masih():
                return lama and tuple(lama)
            dapat = layanan(kode)[1](lagu, masih)
            lirik = berwaktu(parse(dapat) if isinstance(dapat, str) else dapat)
            if lirik:
                with open(f, 'w', encoding='utf-8') as h:
                    h.write(dapat) if kode == 'lrclib' else json.dump(lirik, h, ensure_ascii=False)
                return lirik
            if masih() and not lama:
                nihil.add((kode, kunci))
        except Exception as e:      # layanan bisa mati atau berubah bentuk kapan saja
            gagal, mogok[kode] = True, time.monotonic()
            print(tr('Gagal mengambil lirik dari {}:').format(layanan(kode)[0]), e, file=sys.stderr)
        return lama and tuple(lama)

    menyala = [kode for kode, nyala in urutan(nilai) if nyala]
    ragu = None
    if (utamakan_kata and 'lyricsplus' in menyala
            and time.monotonic() - mogok.get('lyricsplus', -ISTIRAHAT) >= ISTIRAHAT):
        lirik = sudah['lyricsplus'] = tanya('lyricsplus')
        if ada_kata(lirik):
            if lirik[4]:
                return lirik[:4], gagal
            ragu = lirik        # durasinya tidak diketahui, jadi dicocokkan dulu dengan lirik dari layanan lain
    for kode in menyala:
        if not masih():
            return None, gagal
        lirik = tanya(kode)
        if lirik:
            return (ragu if ragu and seirama(ragu, lirik) else lirik)[:4], gagal
    return None, gagal


def romaji(nilai, kunci, lagu, teks, masih, sudachi=True):
    """Romaji per suku kata dari Netease untuk tiap baris teks, '' untuk baris yang tidak ada di sana. None kalau
    lagunya bukan lagu Jepang, tidak ditemukan, Netease dimatikan pengguna, atau kamusnya tidak terpasang."""
    if (not dict(urutan(nilai)).get('netease') or ('romaji', kunci) in nihil or not lagu.judul
            or lagu.durasi > TERPANJANG or not berbahasa_jepang(''.join(teks))
            or not ada_kamus(sudachi)):       # tanpa kamus suku katanya tidak bisa disambung, jadi tidak perlu ditanyakan
        return None
    lagu = lagu._replace(artis='' if tanpa_artis(lagu.artis) else lagu.artis)
    f = os.path.join(CACHE, kunci + '.romaji.json')
    try:
        pasangan = None
        if os.path.exists(f) and os.path.getsize(f):
            with open(f, encoding='utf-8') as h:
                pasangan = json.load(h)
        if not pasangan:
            for a, j in tebakan(lagu):
                if not masih():
                    return None
                nomor = pilih(netease_cari(f'{j} {a}'.strip()), a, j, lagu.durasi)
                if nomor:
                    pasangan = netease_romaji(nomor)
                    break
            if not pasangan:
                nihil.add(('romaji', kunci))
                return None
            with open(f, 'w', encoding='utf-8') as h:
                json.dump(pasangan, h, ensure_ascii=False)
    except Exception as e:      # tanpa ini pun romaji masih bisa dibuat sendiri
        print(tr('Gagal mengambil romaji dari {}:').format('Netease'), e, file=sys.stderr)
        return None
    return pasangkan(teks, pasangan)


def pasangkan(teks, pasangan):
    """Romaji untuk tiap baris teks. Layanan lain sering menyatukan beberapa baris Netease menjadi satu."""
    kunci = [inti(t) for t, _ in pasangan]
    out = []
    for t in teks:
        t, dapat = inti(t), ''
        for i, awal in enumerate(kunci):
            k = i
            while awal != t and t.startswith(awal) and k + 1 < len(kunci):
                k += 1
                awal += kunci[k]
            if awal == t:
                dapat = ' '.join(b for _, b in pasangan[i:k + 1])
                break
        out.append(dapat)
    return out if any(out) else None


def kembar(a, b):
    """Teksnya sama dan waktunya hampir sama. Lirik yang sama sering terdaftar di beberapa album."""
    return (len(a[0]) == len(b[0]) and all(abs(x - y) < 0.5 for x, y in zip(a[0], b[0]))
            and [inti(t) for t in a[1]] == [inti(t) for t in b[1]])


def calon(nilai, lagu, masih):
    """Lirik yang bisa dipilih sendiri oleh pengguna, dari layanan yang menyala. Hanya dipanggil saat diminta.
    nilai(): isi sources sekarang, supaya layanan yang baru dimatikan tidak ikut ditanya.
    Menghasilkan (nama layanan, [Calon] dari yang paling mirip, True kalau gagal dihubungi)."""
    lagu = lagu._replace(artis='' if tanpa_artis(lagu.artis) else lagu.artis)
    sudah = []
    for kode, _ in urutan(nilai()):
        def boleh():
            return masih() and dict(urutan(nilai())).get(kode, False)

        if not boleh():
            continue
        nama, _, tanya = layanan(kode)
        dapat, gagal = [], False
        try:
            for isi in tanya(lagu, boleh):
                for judul, artis, durasi, lirik in sorted(isi, key=kemiripan(lagu)):
                    lirik = berwaktu(parse(lirik) if isinstance(lirik, str) else lirik)
                    # yang sama tetap ditawarkan kalau hanya ia yang punya waktu per kata
                    if lirik and not any(kembar(lirik, s) and ada_kata(s) >= ada_kata(lirik) for s in sudah):
                        sudah.append(lirik)
                        dapat.append(Calon(nama, judul or '', artis or '', round(durasi or 0), lirik[:4]))
                if len(dapat) >= BANYAK:
                    break
        except Exception as e:      # layanan bisa mati atau berubah bentuk kapan saja
            gagal = True
            print(tr('Gagal mengambil lirik dari {}:').format(nama), e, file=sys.stderr)
        if masih():
            yield nama, sorted(dapat, key=lambda c: kemiripan(lagu)(c[1:]))[:BANYAK], gagal
