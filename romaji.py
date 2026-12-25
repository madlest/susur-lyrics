#!/usr/bin/env python3
"""Tulisan Latin untuk lirik Jepang (romaji), Korea, dan Mandarin (pinyin) yang tidak disertai dari sumbernya.

Dijalankan susur.py sebagai proses terpisah, karena memuat kamus bisa menahan animasi.
Masukan dan keluaran: daftar baris lirik dalam JSON. Korea tidak butuh apa-apa. Jepang butuh pykakasi dan
Mandarin butuh pypinyin, dari paket susur-romaji atau dipasang sendiri di HOME:
    uv pip install --python /usr/bin/python3 --target ~/.local/share/susur/lib pykakasi pypinyin
"""
import json, os, re, sys, unicodedata

# di Windows, Susur dibungkus menjadi susur.exe
LIB = [os.path.join(os.path.dirname(sys.executable if getattr(sys, 'frozen', False) else
                                    os.path.realpath(__file__)), 'lib'),
       os.path.expanduser('~/.local/share/susur/lib')]
JEPANG = re.compile('[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff々]')
KANA = re.compile('[\u3041-\u3096\u30a1-\u30fa]')
HANGUL = re.compile('[\uac00-\ud7a3]+')
KANJI = re.compile('[\u3400-\u4dbf\u4e00-\u9fff々]')
HIRAGANA = re.compile('[\u3041-\u309fー]+')
# partikel ditulis menurut bunyinya
PARTIKEL = {'は': 'wa', 'へ': 'e', 'を': 'o'}
BACAAN = {'君': 'kimi'}      # kamus memilih "kun", padahal di lirik hampir selalu "kimi"
# aksara Mandarin yang bacaannya bergantung pada kata di sekitarnya; yang dibetulkan aksara terakhir di pola
BACAAN_HAN = [(re.compile(pola), bunyi) for pola, bunyi in (
    (r'(.)\1地', 'de'),                                                     # 慢慢地
    (r'[^获獲不取赢贏难難只所]得(?!到|了|意|以|失|罪|知)|[舍捨记記]不得', 'de'),      # 觉得, 爱得太深
    (r'[我你他她们們]得(?!到|了|意|以|失|罪|知)', 'děi'),                          # 我得走了
    (r'[^名显顯原土睡]著(?![名作称稱])', 'zhe'),                                 # 愛著
    (r'[很好太多那这這么麼越更][长長](?!大)', 'cháng'))]
# kata hiragana yang sering muncul di lirik, untuk memisah deretan hiragana tanpa spasi
UMUM = set("""う い は が を に の へ と も で や か な ね よ わ さ ぞ し から まで より だけ しか ほど など ばかり
なら ので のに けど けれど でも だって って たって こと もの ため よう ように ような みたい みたいに みたいな まま
ほう とき ところ わけ はず そう こう どう ああ この その あの どの これ それ あれ どれ ここ そこ あそこ どこ
こんな そんな あんな どんな こんなに そんなに あんなに どんなに だれ なに なぜ いつ いつか いつも いつまでも
もう まだ また もっと ずっと きっと やっと ちょっと そっと ただ たぶん すぐ すべて みんな いま いっそ もし もしも
あなた わたし ぼく きみ おれ だ だった だろう でしょう です でした じゃ じゃない ない なく なくて なかった なる なって
なった ん んだ いる いた いて いない いたい いこう ある あった あって する した して しない しよう しまう しまった しまって
くれ くれる くれた くれて ほしい いい いう いった いって いく ゆく いけない いけ いける くる きた きて みる みて みた
おいて おく あげる もらう できる できない わかる わからない わかって さよなら ありがとう ごめん さあ ねえ ほら
て た てる てた ても たら たり たい ている ちゃう ちゃった そして だから それでも それくらい くらい ぐらい どうせ
どうか どうして どうも こそ さえ すら つつ ながら かな かも かもしれない なんて なんか なんだ ひとつ ひとり ふたり""".split())
# akhiran kata kerja dan sifat, disambung ke kata sebelumnya
AKHIRAN = re.compile('て|た(?!ち|め|だ|ら$)|ちゃ|な(?:い|く|か|き)|ら(?:れ|な)|れ|せ|し(?:て|た|な|ま)|ず|ば|ま(?:す|し|せ)|'
                     'け(?:ば|ど|な|る|て|た)|え(?:る|て|た|な)|っ|り|る|く(?:て|な)|き(?:て|た)|み(?:て|た)|べ(?:る|て|た)|め(?:る|て|た)')
TANDA = str.maketrans('、。「」『』（）！？・，．：；～〜　', ',.""""()!? ,.:;~~ ')


def pisah(s):
    """Pisah deretan hiragana memakai UMUM; bagian yang tidak dikenal dibiarkan utuh."""
    best = [(0.0, [])]      # best[i]: biaya dan potongan termurah untuk s[:i]
    for i in range(1, len(s) + 1):
        best.append(min(((best[j][0] + (1 if s[j:i] in UMUM else 1.6 + 0.7 * (i - j)),
                          best[j][1] + [s[j:i]]) for j in range(i)), key=lambda x: x[0]))
    return best[-1][1]


def kata(convert, line):
    """Pasangan (tulisan asli, romaji) per kata, dengan akhiran yang sudah disambung."""
    out = []
    words = []
    for x in convert(line):
        orig = x['orig'].strip()
        if HIRAGANA.fullmatch(orig) and len(orig) > 1:
            for w in pisah(orig):
                words.append((w, ''.join(y['hepburn'] for y in convert(w)).strip()))
        elif orig:
            words.append((orig, x['hepburn'].strip()))
    for orig, rom in words:
        if not JEPANG.search(orig):
            out.append((orig, orig.translate(TANDA).strip()))
            continue
        rom = PARTIKEL.get(orig) or BACAAN.get(orig, rom)
        if out:
            before, prev = out[-1]
            if before[-1] in 'っッ' and prev.endswith('tsu') and rom[:1].isalpha():
                # っ di ujung kata menggandakan konsonan berikutnya: matsu + te = matte
                out[-1] = before + orig, prev[:-3] + ('t' if rom.startswith('ch') else rom[0]) + rom
                continue
            if KANJI.search(before) and (orig in ('う', 'い') or before[-1] == 'ん' and orig in ('で', 'だ')):
                out[-1] = before + orig, prev + rom
                continue
            if (KANJI.search(before) and HIRAGANA.fullmatch(orig) and orig not in ('ならば', 'なら', 'まで', 'まま')
                    and AKHIRAN.match(orig)):
                out[-1] = before + orig, prev + rom
                continue
        out.append((orig, rom))
    return out


def rapikan(s):
    """Buang spasi yang tidak perlu di sekitar tanda baca."""
    s = re.sub(r'\s+([,.!?:;)])', r'\1', s)
    s = re.sub(r'\(\s+', '(', s)
    return re.sub(r'"\s*([^"]*?)\s*"', r'"\1"', re.sub(r'\s+', ' ', s)).strip()


def jepang():
    import pykakasi
    convert = pykakasi.kakasi().convert

    def baca(line):
        out = kata(convert, line)
        # kamus membaca 愛してる sebagai "itoshiteru"; itoshi hanya benar untuk 愛しい dan bentuknya
        out = [(o, re.sub('^itoshi', 'aishi', r) if re.match('愛し([てたまちなよ]|$)', o) else r) for o, r in out]
        return ' '.join(r for _, r in out if r)

    return baca


def mandarin():
    from pypinyin import Style, lazy_pinyin

    def deret(m):
        baca = lazy_pinyin(m[0], style=Style.TONE)
        if len(baca) == len(m[0]):
            for pola, bunyi in BACAAN_HAN:
                for x in pola.finditer(m[0]):
                    baca[x.end() - 1] = bunyi
        return ' ' + ' '.join(baca) + ' '

    # の di lirik Mandarin hanya gaya menulis 的
    return lambda line: re.sub(KANJI.pattern + '+', deret, line.replace('の', '的')).translate(TANDA)


# ---------- Korea: Revised Romanization, menurut bunyi dan bukan menurut ejaan ----------
AWAL = 'ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ'
AKHIR = ' ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ'
VOKAL = 'a ae ya yae eo e yeo ye o wa wae oe yo u wo we wi yu eu ui i'.split()
LATIN = dict(zip(AWAL, 'g kk n d tt r m b pp s ss - j jj ch k t p h'.split())) | {'ㅇ': ''}
PENUTUP = dict(zip('ㄱㄴㄷㄹㅁㅂㅇ', 'k n t l m p ng'.split())) | {'': ''}
GANDA = {'ㄳ': 'ㄱㅅ', 'ㄵ': 'ㄴㅈ', 'ㄶ': 'ㄴㅎ', 'ㄺ': 'ㄹㄱ', 'ㄻ': 'ㄹㅁ', 'ㄼ': 'ㄹㅂ', 'ㄽ': 'ㄹㅅ',
         'ㄾ': 'ㄹㅌ', 'ㄿ': 'ㄹㅍ', 'ㅀ': 'ㄹㅎ', 'ㅄ': 'ㅂㅅ'}
# bunyi konsonan penutup kalau tidak menyambung ke vokal berikutnya
BUNYI = {k: v for v, isi in {'ㄱ': 'ㄱㄲㅋㄳㄺ', 'ㄴ': 'ㄴㄵㄶ', 'ㄷ': 'ㄷㅅㅆㅈㅊㅌㅎ', 'ㄹ': 'ㄹㄼㄽㄾㅀ', 'ㅁ': 'ㅁㄻ',
                             'ㅂ': 'ㅂㅍㅄㄿ', 'ㅇ': 'ㅇ', '': ' '}.items() for k in isi}
HEMBUS = {'ㄱ': 'ㅋ', 'ㄷ': 'ㅌ', 'ㅂ': 'ㅍ', 'ㅈ': 'ㅊ'}         # bertemu ㅎ
SENGAU = {'ㄱ': 'ㅇ', 'ㄷ': 'ㄴ', 'ㅂ': 'ㅁ'}                   # sebelum ㄴ dan ㅁ


def sambung(akhir, awal, vokal):
    """Bunyi (penutup, pembuka) di antara dua suku kata."""
    i = vokal in ('i', 'yeo')
    sisa, ujung = GANDA.get(akhir, ('', akhir))
    if awal == 'ㅇ':
        if akhir in ' ㅇ':
            return akhir.strip(), awal
        if ujung == 'ㅎ':                       # 좋아 joa, 많아 mana
            return ('', sisa) if sisa else ('', 'ㅇ')
        if i and ujung in 'ㄷㅌ':               # 같이 gachi
            ujung = 'ㅈ' if ujung == 'ㄷ' else 'ㅊ'
        return sisa, ujung
    if awal == 'ㅎ' and akhir not in ' ㄴㄹㅁㅇ':
        if ujung == 'ㅎ':
            return sisa, awal
        if i and ujung in 'ㄷㅌ':               # 닫혀 dachyeo
            return sisa, 'ㅊ'
        if ujung in 'ㄱㅂㅈ':
            return sisa, HEMBUS[ujung]
        return ('', HEMBUS[BUNYI[akhir]]) if BUNYI[akhir] in HEMBUS else (BUNYI[akhir], awal)
    if ujung == 'ㅎ' and awal in HEMBUS:        # 좋고 joko
        return sisa, HEMBUS[awal]
    if ujung == 'ㅎ' and awal == 'ㅅ':
        return sisa, 'ㅆ'
    tutup = 'ㄹ' if akhir == 'ㄺ' and awal == 'ㄱ' else BUNYI[akhir]
    if awal == 'ㄹ' and tutup in ('ㄱ', 'ㄷ', 'ㅂ', 'ㅁ', 'ㅇ'):         # 종로 jongno
        awal = 'ㄴ'
    if awal in 'ㄴㅁ':
        tutup = SENGAU.get(tutup, tutup)
    if tutup + awal in ('ㄴㄹ', 'ㄹㄴ'):         # 신라 silla
        return 'ㄹ', 'ㄹ'
    return tutup, awal


def korea(line):
    def kata_korea(m):
        suku = [(AWAL[n // 588], VOKAL[n % 588 // 28], AKHIR[n % 28]) for n in (ord(c) - 0xac00 for c in m[0])]
        out, awal = '', suku[0][0]
        for k, (_, vokal, akhir) in enumerate(suku):
            out += ('l' if awal == 'ㄹ' and out.endswith('l') else LATIN[awal]) + vokal
            if k + 1 < len(suku):
                tutup, awal = sambung(akhir, *suku[k + 1][:2])
            else:
                tutup = BUNYI[akhir]
            out += PENUTUP[tutup]
        return out

    return HANGUL.sub(kata_korea, line).translate(TANDA)


# ---------- memilih bahasa ----------
def berbahasa_jepang(s):
    """Aksara Han saja bisa Jepang atau Mandarin. Lagu Jepang selalu banyak kananya; satu の sebagai hiasan
    di lagu Mandarin tidak dihitung."""
    kana = len(KANA.findall(s))
    return kana > 0 and kana * 10 >= len(KANJI.findall(s))


def semua(lines):
    """Tulisan Latin untuk satu lagu. Baris yang tidak memerlukannya, atau pustakanya tidak ada, menjadi ''."""
    lines = [unicodedata.normalize('NFKC', s) for s in lines]
    lagu_jepang = berbahasa_jepang(''.join(lines))
    siap, gagal, out = {}, None, []
    for s in lines:
        if not JEPANG.search(s) and not HANGUL.search(s):
            out.append('')
            continue
        baca = korea(s)
        if JEPANG.search(baca):         # termasuk sisa baris yang bercampur dengan Korea
            buat = jepang if lagu_jepang or berbahasa_jepang(baca) else mandarin
            if buat not in siap:
                try:
                    siap[buat] = buat()
                except ImportError as e:
                    siap[buat], gagal = None, e
            baca = siap[buat](baca) if siap[buat] else ''
        out.append(rapikan(baca))
    if gagal and not any(out):
        raise gagal
    return out


def main():
    sys.path[:0] = LIB
    json.dump(semua(json.load(sys.stdin)), sys.stdout)


if __name__ == '__main__':
    main()
