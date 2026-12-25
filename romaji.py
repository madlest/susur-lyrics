#!/usr/bin/env python3
"""Romaji untuk lirik Jepang yang tidak disertai romaji dari sumbernya.

Dijalankan susur.py sebagai proses terpisah, karena memuat kamus bisa menahan animasi.
Masukan dan keluaran: daftar baris lirik dalam JSON. Butuh pykakasi, dari paket susur-romaji
(folder lib di sebelah file ini) atau dipasang sendiri di HOME:
    uv pip install --python /usr/bin/python3 --target ~/.local/share/susur/lib pykakasi
"""
import json, os, re, sys, unicodedata

# di Windows, Susur dibungkus menjadi susur.exe
LIB = [os.path.join(os.path.dirname(sys.executable if getattr(sys, 'frozen', False) else
                                    os.path.realpath(__file__)), 'lib'),
       os.path.expanduser('~/.local/share/susur/lib')]
JEPANG = re.compile('[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff々]')
KANJI = re.compile('[\u3400-\u4dbf\u4e00-\u9fff々]')
HIRAGANA = re.compile('[\u3041-\u309fー]+')
# partikel ditulis menurut bunyinya
PARTIKEL = {'は': 'wa', 'へ': 'e', 'を': 'o'}
BACAAN = {'君': 'kimi'}      # kamus memilih "kun", padahal di lirik hampir selalu "kimi"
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


def romaji(convert, line):
    if not JEPANG.search(line):
        return ''
    line = unicodedata.normalize('NFKC', line)
    s = ' '.join(r for _, r in kata(convert, line) if r)
    s = re.sub(r'\s+([,.!?:;)])', r'\1', s)
    s = re.sub(r'\(\s+', '(', s)
    return re.sub(r'"\s*([^"]*?)\s*"', r'"\1"', re.sub(r'\s+', ' ', s)).strip()


def main():
    sys.path[:0] = LIB
    import pykakasi
    convert = pykakasi.kakasi().convert
    json.dump([romaji(convert, s) for s in json.load(sys.stdin)], sys.stdout)


if __name__ == '__main__':
    main()
