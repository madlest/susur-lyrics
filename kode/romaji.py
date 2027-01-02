#!/usr/bin/env python3
"""Tulisan Latin untuk lirik Jepang (romaji), Korea, dan Mandarin (pinyin) yang tidak disertai dari sumbernya.

Dijalankan utama.py sebagai proses terpisah, karena memuat kamus bisa menahan animasi.
Masukan dan keluaran: daftar baris lirik dalam JSON; masukannya boleh {"baris": [...], "baca": [...], "sudachi": false} kalau
ada romaji per suku kata dari Netease, yang lalu disambung per kata. Korea tidak butuh apa-apa. Jepang butuh pykakasi dan
Mandarin butuh pypinyin, dari paket susur-romaji atau dipasang sendiri di HOME:
    uv pip install --python /usr/bin/python3 --target ~/.local/share/susur/lib pykakasi pypinyin
Sudachi (paket susur-sudachi, atau sudachipy dan sudachidict-small) membaca kanji menurut kalimatnya, jadi lebih
tepat. Kalau terpasang, ia dipakai menggantikan pykakasi.
"""
import functools, importlib.util, json, os, re, sys, unicodedata

# di Windows, Susur dibungkus menjadi susur.exe
LIB = [os.path.join(os.path.dirname(sys.executable if getattr(sys, 'frozen', False) else
                                    os.path.dirname(os.path.realpath(__file__))), 'lib'),
       os.path.expanduser('~/.local/share/susur/lib')]
JEPANG = re.compile('[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff々]')
KANA = re.compile('[\u3041-\u3096\u30a1-\u30fa]')
HANGUL = re.compile('[\uac00-\ud7a3]+')
KANJI = re.compile('[\u3400-\u4dbf\u4e00-\u9fff々]')
HIRAGANA = re.compile('[\u3041-\u309fー]+')
# partikel ditulis menurut bunyinya
PARTIKEL = {'は': 'wa', 'へ': 'e', 'を': 'o'}
BACAAN = {'君': 'kimi'}      # kamus memilih "kun", padahal di lirik hampir selalu "kimi"
# bacaan pykakasi yang salah untuk lirik: tulisan lalu bacaannya
KOREKSI = """温もり ぬくもり 木漏れ日 こもれび 足跡 あしあと 行方 ゆくえ 仕合わせ しあわせ 語り部 かたりべ 寄る辺 よるべ
遠吠え とおぼえ 草葉 くさば 漁り火 いさりび 忽ち たちまち 泣き言 なきごと 雨風 あめかぜ 迷い子 まよいご 今年 ことし
月明かり つきあかり 星明かり ほしあかり 薄暗闇 うすくらやみ 薄暗 うすぐら 薄明かり うすあかり 陽だまり ひだまり
色鮮やか いろあざやか 鮮やか あざやか 惨め みじめ 愛しき いとしき 煌き きらめき 煌めき きらめき 目眩ん めくらん
花咲く はなさく 通り雨 とおりあめ 通り過ぎ とおりすぎ 通り とおり 一日 いちにち 陽炎 かげろう 掠れ かすれ 干からび ひからび
重ね かさね 重な かさな 燃え尽き もえつき 弾け はじけ 凪げ なげ 揶揄え からかえ 揶揄っ からかっ 揶揄う からかう
受け止め うけとめ 経つ たつ 経っ たっ 灯り あかり 灯る ともる 灯っ ともっ 灯す ともす 灯し ともし 棘 とげ 向い むかい
怒ら おこら 怒っ おこっ 怒る おこる 怒れ おこれ 云わ いわ 云い いい 云う いう 云え いえ 云っ いっ 尚 なお 嗚呼 ああ 鳴呼 ああ
向いて むいて 向いた むいた 醜 みにく 怯む ひるむ 真っ直ぐ まっすぐ 凡て すべて 脆い もろい 脆く もろく 花弁 はなびら
可愛い かわいい 一昨日 おととい 止まな やまな 止まらない とまらない 止まらな とまらな 奴等 やつら""".split()
# kata kerja: tulisan, bacaan, dan akhirannya dalam bentuk -a
KOREKSI_KERJA = """潜 もぐ ら 縋 すが ら 彷徨 さまよ わ 嘯 うそぶ か 嗤 わら わ 掬 すく わ 躓 つまず か 見透か みすか さ 呟 つぶや か
着飾 きかざ ら 煌め きらめ か 震わ ふるわ さ 失 うしな わ 見紛 みまが わ 微睡 まどろ ま 立ち止ま たちどま ら 滲 にじ ま
交わ かわ さ 鳴り止 なりや ま 降り止 ふりや ま 降り頻 ふりしき ら""".split()
BARIS = {b[0]: b for b in 'かきくけこい さしすせそ まみむめもん らりるれろっ わいうえおっ'.split()}
# yang bergantung pada tulisan di sekitarnya
H = '\u3400-\u4dbf\u4e00-\u9fff々'
KOREKSI_LAIN = ((f'(?<![{H}0-9])日(?![{H}])|(?<=[ぁ-ん])日(?![々本差向陰曜])', 'ひ'),
                (f'(?<![{H}0-9])月(?![{H}])', 'つき'), (f'(?<![{H}])陽(?![{H}])', 'ひ'),
                (f'(?<![{H}0-9])人(?![{H}])', 'ひと'), (f'(?<![{H}])陰(?![{H}])', 'かげ'), (f'(?<![{H}])傍(?![{H}])', 'そば'),
                (f'(?<![{H}])証(?![{H}])', 'あかし'), (f'(?<![^の \u3000、])側(?![{H}])', 'そば'),
                ('(?<=[のたるい])頃', 'ころ'), ('(?<=[のるたう])度(?=に)', 'たび'), ('(?<=[るいぬ])術', 'すべ'),
                ('(?<=この)間(?=[はにのも])', 'あいだ'), ('今日(?=は)', 'きょう'), ('(?<=[なナ][たタ])方', 'がた'),
                (f'(?<![{H}])身?体中(?![{H}])', 'からだじゅう'), ('身体(?!検査|測定|能力|機能|障害|表現|的|性|論)', 'からだ'),
                ('歪(?=な)', 'いびつ'), ('若(?=すぎ|過ぎ)', 'わか'),
                ('何時(?=か|も|まで)', 'いつ'), ('降り(?=[注続積]|しき|そそ)', 'ふり'),
                ('(?<![0-9])1人(?!前)', 'ひとり'), ('(?<![0-9])2人(?!前)', 'ふたり'))
# bacaan Sudachi yang kurang cocok untuk lirik; polanya harus tepat satu kata menurut Sudachi
KOREKSI_SUDACHI = (*KOREKSI_LAIN, *zip(*[iter("""私 わたし 貴女 あなた 明日 あした 夢 ゆめ 風 かぜ 一度 いちど 数多 あまた 春風 はるかぜ
露 つゆ 不器用 ぶきよう 抱い だい 抱か だか 抱く だく 抱き だき 抱け だけ 抱こ だこ 欠片 かけら 君 きみ 海 うみ 種 たね
世界中 せかいじゅう 言う いう 何気 なにげ""".split())] * 2), ('何(?=[もかをがよ]|一つ)', 'なに'),
                   ('不(?=器用)', 'ぶ'), ('晴(?=る)', 'は'), ('(?<=[僕君彼俺前奴])等', 'ら'),
                   ('(?<=世界)中|(?<=体)中', 'じゅう'), ('体(?=中)', 'からだ'), ('花弁', 'はなびら'),
                   ('母(?=さん|ちゃん|様)', 'かあ'), ('父(?=さん|ちゃん|様)', 'とう'),
                   ('兄(?=さん|ちゃん|様)', 'にい'), ('姉(?=さん|ちゃん|様)', 'ねえ'),
                   ('一昨(?=日)', 'おと'), ('(?<=一昨)日', 'とい'),
                   ('三本', 'さんぼん'), ('三百', 'さんびゃく'))      # nama orang menurut kamusnya
# bilangan: kamus sering membaca angka dan satuannya sendiri-sendiri, 一回 menjadi ichi + kai
ANGKA = [(re.compile(pola), ganti) for pola, ganti in (
    ('ロクヒャク', 'ロッピャク'), ('ハチヒャク', 'ハッピャク'), ('サンヒャク', 'サンビャク'), ('サンセン', 'サンゼン'),
    ('ナンヒャク', 'ナンビャク'), ('ナンセン', 'ナンゼン'),
    ('(イ|ハ)チセン', r'\1ッセン'), ('(イ|ハ)チ(?=チョウ)', r'\1ッ'), ('ジュウ(?=チョウ)', 'ジュッ'))]
SATUAN = {'本': 'ホン', '杯': 'ハイ'}          # bunyi dasarnya; kamus memilih pon dan bai
SATUAN_ASLI = {'粒', '組', '束', '切れ', '晩', '吹き'}   # 一粒 hitotsubu, bukan ichitsubu
SATUAN_LAIN = {'曲', '世紀', '客'}             # menurut Sudachi kata benda biasa
# untuk pykakasi, yang tidak menandai bilangan; 分 tidak ikut, karena 十分 biasanya juubun
DIGIT = dict(zip('一二三四五六七八九十百千万何数', 'イチ ニ サン ヨン ゴ ロク ナナ ハチ キュウ ジュウ ヒャク セン マン ナン スウ'.split()))
HITUNGAN = dict(zip(*[iter("""回 カイ 階 カイ 個 コ 本 ホン 杯 ハイ 匹 ヒキ 歩 ホ 発 ハツ 歳 サイ 曲 キョク 週間 シュウカン 点 テン 度 ド 枚 マイ
秒 ビョウ 冊 サツ 粒 ツブ ヶ月 カゲツ ケ月 カゲツ か月 カゲツ カ月 カゲツ ヵ月 カゲツ""".split())] * 2))
BILANGAN = (f'(?:(?<![{H}])|(?<=[第約]))(?!二十歳|千歳|万歳)[{"".join(DIGIT)}]+(?:{"|".join(HITUNGAN)})'
            f'目?(?![{H}])')
LUNAK = dict(zip('ハヒフヘホカキクケコ', 'バビブベボガギグゲゴ'))
LETUP = dict(zip('ハヒフヘホ', 'パピプペポ'))
GABUNG = {('いつ', 'も'), ('で', 'も'), ('か', 'な'), ('ん', 'だ'),
          ('一昨', '日'), ('居', '場所'), ('飛行', '機')}        # dua kata menurut Sudachi, biasanya ditulis satu
# kata kerja yang melengkapi kata kerja di depannya: 走り続ける hashiritsuzukeru, 歩き出せる arukidaseru
PELENGKAP = set("""出す だす 出せる だせる 続ける つづける 続く つづく 始める はじめる 終わる おわる 終える おえる 切る きる 切れる きれる
過ぎる すぎる 果てる はてる 合う あう 合える あえる 逢う 逢える 直す なおす 直せる 抜く ぬく 抜ける 尽くす つくす 尽くせる 尽きる 渡る わたる
込む こむ 込める 掛ける かける 掛かる かかる 得る える うる まくる 去る さる 上げる あげる 上がる あがる 付く つく 付ける つける
慣れる なれる 遂せる おおせる 遂げる 損ねる そこねる 損なう そこなう 忘れる かねる 兼ねる ゆく 行く 往く 逝く いく 来る""".split())
# ungkapan yang dipecah kamus, tetapi lazim ditulis satu kata: itsuka, soredemo, dakara
UNGKAPAN = {tuple(u.split('+')) for u in """いつ+か どこ+か どう+か 誰+か だれ+か 何+か なに+か なぜ+か 何故+か
それ+でも いつ+でも どこ+でも 誰+でも だれ+でも 何+でも なん+でも なん+で 何+で なん+だ なん+て なん+か どう+して どう+しても どう+しよう もし+も
何+も+か+も なに+も+か+も 何+も+かも なに+も+かも だ+から だ+けど だ+けれど だ+って と+か か+も""".split()}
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


@functools.cache
def koreksi():
    """(pola gabungan, {nomor kelompok: romaji}) dari ketiga daftar KOREKSI; を selalu partikel."""
    isi = dict(zip(KOREKSI[::2], KOREKSI[1::2]))
    for tulisan, bunyi, akhir in zip(*[iter(KOREKSI_KERJA)] * 3):
        isi |= {tulisan + a: bunyi + a for a in BARIS[akhir]}
    semua_pola = [(BILANGAN, ''), ('を', 'を'), *sorted(isi.items(), key=lambda x: -len(x[0])), *KOREKSI_LAIN]
    return (re.compile('|'.join(f'({p})' for p, _ in semua_pola)),
            {n: latin(b) for n, (_, b) in enumerate(semua_pola, 1)})


def potongan(convert, line):
    """Kata dari pykakasi, dengan koreksi di atas."""
    cari, bunyi = koreksi()
    awal = 0
    for m in [*cari.finditer(line), None]:
        for x in convert(line[awal:m.start() if m else None]) if awal < (m.start() if m else len(line)) else ():
            orig, rom = x['orig'].strip(), x['hepburn'].strip()
            if re.fullmatch(f'.*[{H}]は', orig) and rom.endswith('ha'):       # 心は, satu kata menurut kamus
                yield orig[:-1], rom[:-2].strip()
                orig, rom = 'は', 'ha'
            yield orig, rom
        if m:
            yield m[0], bunyi[m.lastindex] or baca_bilangan(m[0])
            awal = m.end()


def kata(convert, line):
    """Pasangan (tulisan asli, romaji) per kata, dengan akhiran yang sudah disambung."""
    out = []
    words = []
    for orig, rom in potongan(convert, line):
        if HIRAGANA.fullmatch(orig) and len(orig) > 1:
            bagian = pisah(orig)
            if (words and KANJI.search(words[-1][0]) and bagian[0] not in UMUM
                    and re.match('は(?![ずじしなるばがやか])', orig)):        # 喜び はめぐる
                bagian = ['は', *pisah(orig[1:])]
            for w in bagian:
                words.append((w, ''.join(y['hepburn'] for y in convert(w)).strip()))
        elif orig:
            words.append((orig, rom))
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


# ---------- romaji dari Netease: benar bacaannya, tetapi terpisah per suku kata ----------
SUKU = dict(zip('あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわゐゑをん'
                'がぎぐげござじずぜぞだぢづでどばびぶべぼぱぴぷぺぽゔぁぃぅぇぉっゃゅょゎ',
                'a i u e o ka ki ku ke ko sa shi su se so ta chi tsu te to na ni nu ne no ha hi fu he ho ma mi mu me mo '
                'ya yu yo ra ri ru re ro wa i e o n ga gi gu ge go za ji zu ze zo da ji zu de do ba bi bu be bo '
                'pa pi pu pe po vu a i u e o tsu ya yu yo wa'.split()))


def latin(kana):
    """Kana menjadi huruf Latin, tanpa kamus."""
    out = ''
    ganda = False
    for c in kana:
        c = chr(ord(c) - 96) if 'ァ' <= c <= 'ヶ' else c
        if c == 'っ':
            ganda = True
            continue
        s = out[-1:] if c == 'ー' else SUKU.get(c, '')
        if c in 'ゃゅょ' and out.endswith('i'):
            out, s = out[:-1], s[1:] if out.endswith(('shi', 'chi', 'ji')) else s
        elif c in 'ぁぃぅぇぉ' and out[-1:] in ('u', 'e', 'i', 'o'):
            out = out[:-1] if out.endswith(('fu', 'vu', 'shi', 'chi', 'ji', 'te', 'de', 'tsu')) else out
        if ganda and s:
            s, ganda = ('t' if s.startswith('ch') else s[0]) + s, False
        out += s
    return out + ('tsu' if ganda else '')


def pola(orig, rom):
    """[(huruf yang diharapkan, bobot)] untuk satu kata. Kana sudah pasti bunyinya, bacaan kanji hanya dugaan."""
    if orig in PARTIKEL:
        return [('w', 0.2), ('o', 1)] if orig == 'を' else [(c, 1) for c in PARTIKEL[orig]]
    if not KANJI.search(orig):
        pasti = 1 if KANA.search(orig) else 0.4
        return [(c, pasti) for c in re.sub('[^a-z0-9]', '', (latin(orig) if pasti == 1 else rom).lower())]
    out = []
    for s in re.findall(f'{KANJI.pattern}+|{KANA.pattern[:-1]}ー]+|[A-Za-z0-9]+', orig):
        out += ([('*', 0.4)] * len(s) if KANJI.match(s) else
                [(c, 1) for c in latin(s)] if KANA.search(s) else [(c, 0.4) for c in s.lower()])
    # dugaan kamus menggantikan * kalau kana di sekelilingnya cocok
    m = re.fullmatch('([a-z]*)(\\*+)([a-z]*)', ''.join(c for c, _ in out))
    if m and rom.startswith(m[1]) and rom.endswith(m[3]) and len(rom) > len(m[1] + m[3]):
        tengah = rom[len(m[1]):len(rom) - len(m[3])]
        out = [*((c, 1) for c in m[1]), *((c, 0.4) for c in tengah), *((c, 1) for c in m[3])]
    return out


# ejaan lain yang kadang dipakai Netease
EJAAN = ('sy', 'sh'), ('[jz]y', 'j'), ('ty', 'ch'), ('^si$', 'shi'), ('^tu$', 'tsu'), ('^hu$', 'fu')


def sambung_suku(kata_kata, baca):
    """Gabungkan suku kata dari baca menurut kata_kata [(tulisan asli, romaji dugaan)], dengan mencari pasangan
    huruf yang paling murah. None kalau keduanya terlalu berbeda, misalnya karena barisnya bukan baris yang sama."""
    suku = re.findall('[a-z0-9]+', unicodedata.normalize('NFKC', baca).lower())
    for pola_lain, baku in EJAAN:
        suku = [re.sub(pola_lain, baku, s) for s in suku]
    huruf, batas = ''.join(suku), {0}
    for s in suku:
        batas.add(max(batas) + len(s))
    harap, isi = [], []         # None di harap: batas kata
    for orig, rom in kata_kata:
        p = pola(orig, rom) if re.search(r'\w', orig) else []
        isi.append(bool(p))
        if p:
            harap += [*p, None]
    if not huruf or not harap:
        return None
    n, jauh = len(huruf), float('inf')
    biaya, asal = [0.6 * j for j in range(n + 1)], []
    for h in harap:
        if h is None:           # kata hanya boleh berakhir di ujung suku kata
            biaya = [b if j in batas else jauh for j, b in enumerate(biaya)]
            asal.append(None)
            continue
        c, bobot = h
        baru, dari = [biaya[0] + bobot], [(0, 0)]
        for j in range(1, n + 1):
            pilihan = [(biaya[j - 1] + (0.1 if c == '*' else 0 if c == huruf[j - 1] else bobot * 1.2), (1, 1)),
                       (biaya[j] + bobot, (1, 0)), (baru[j - 1] + (0.15 if c == '*' else 0.2 + bobot * 0.6), (0, 1))]
            b, d = min(pilihan)
            baru.append(b)
            dari.append(d)
        dari[0] = 1, 0
        biaya = baru
        asal.append(dari)
    if biaya[n] > 1 + 0.3 * len(harap):
        return None
    potong, j = [], n
    for k in range(len(harap) - 1, -1, -1):
        if harap[k] is None:
            potong.append(j)
            continue
        while asal[k][j] == (0, 1):
            j -= 1
        j -= asal[k][j][1]
    potong.append(0)
    potong.reverse()
    out, k, angka = [], 0, ''
    for (orig, rom), ada in zip(kata_kata, isi):
        if not ada:
            out.append(angka)
            angka = ''
            out.append(orig.translate(TANDA).strip())
            continue
        s, k = huruf[potong[k]:potong[k + 1]], k + 1
        if not s:
            return None
        depan, belakang = re.match(r'\W*', orig)[0], re.search(r'\W*$', orig)[0]
        s = PARTIKEL.get(orig) or (s if JEPANG.search(orig) or re.search('[0-9]', orig) else orig.strip())
        if orig.isdigit() and not s.isdigit():      # 2人 dibaca futari, satu kata
            angka += s
            continue
        s, angka = angka + s, ''
        out.append(s if not JEPANG.search(orig) else (depan + s + belakang).translate(TANDA))
    return ' '.join(s for s in [*out, angka] if s)


def ada(paket):
    return bool(importlib.util.find_spec(paket)) or any(os.path.isdir(os.path.join(d, paket)) for d in LIB)


def ada_kamus(sudachi=True):
    return ada('pykakasi') or sudachi and ada('sudachipy')


def bilangan(angka, satuan, kana):
    """Bunyi (angka, satuan) setelah disambung: イチ + カイ menjadi イッ + カイ, サン + ホン menjadi サン + ボン."""
    if satuan in SATUAN_ASLI:
        return {'イチ': 'ヒト', 'ニ': 'フタ'}.get(angka, angka), kana
    kana = SATUAN.get(satuan, kana)
    m, awal = re.search('(イチ|ロク|ハチ|ジュウ|ヒャク|ビャク|ピャク)$', angka), kana[0]
    if m and (awal in 'カキクケコハヒフヘホ' or awal in 'サシスセソタチツテト' and m[1] in ('イチ', 'ハチ', 'ジュウ')):
        return angka[:-1] + 'ッ', LETUP.get(awal, awal) + kana[1:]
    if re.search('(サン|ナン|セン|ゼン|マン)$', angka) and satuan in '本杯匹票' or angka[-2:] in ('サン', 'ナン') and satuan in '階軒':
        return angka, LUNAK.get(awal, awal) + kana[1:]
    if angka[-1] == 'ン' and awal in LETUP and satuan[0] in '分泊発' or angka[-2:] in ('サン', 'ナン') and satuan in '歩片品':
        return angka, LETUP.get(awal, awal) + kana[1:]
    return angka, kana


def baca_bilangan(s):
    """Romaji untuk angka kanji dan satuannya, misalnya 二十回 nijukkai."""
    s, ke = s.removesuffix('目'), 'メ' if s.endswith('目') else ''        # 何度目
    n = next(n for n, c in enumerate(s) if c not in DIGIT)
    angka = ''.join(DIGIT[c] for c in s[:n])
    for p, b in ANGKA:
        angka = p.sub(b, angka)
    return latin(''.join(bilangan(angka, s[n:], HITUNGAN[s[n:]])) + ke)


def satukan(out):
    """Sambung UNGKAPAN di antara pasangan (tulisan asli, romaji), yang terpanjang lebih dulu."""
    jadi, i = [], 0
    while i < len(out):
        n = next((n for n in (4, 3, 2) if tuple(o for o, _ in out[i:i + n]) in UNGKAPAN), 1)
        jadi.append((''.join(o for o, _ in out[i:i + n]), ''.join(r for _, r in out[i:i + n])))
        i += n
    return jadi


def menempel(lama, sebelum, jenis, orig, dasar):
    """Apakah kata ini akhiran dari kata sebelumnya, walaupun kamus menganggapnya kata sendiri?
    lama: huruf terakhir kata sebelumnya; sebelum dan jenis: bagian kalimatnya; dasar: bentuk kamus kata ini."""
    bentuk = sebelum[5]
    if sebelum[0] == '動詞' and '音便' in bentuk and orig[0] in 'だで' and jenis[0] in ('助動詞', '助詞'):     # 繋いだ, 死んだら
        return True
    if sebelum[1] == '準体助詞' and lama == 'ん' and jenis[0] == '助動詞' and orig[0] in 'だで':     # んだろう, んです; bukan のだろう
        return True
    if jenis[1] == '準体助詞' and orig == 'ん' and lama == 'な' and sebelum[0] == '助動詞':     # なんだ
        return True
    if orig == 'たって' and jenis[0] == '助詞' and sebelum[0] in ('動詞', '形容詞', '助動詞'):     # 泣いたって
        return True
    if jenis[:2] == ('形状詞', '助動詞語幹') and orig == 'そう':       # 泣きそう, 悲しそう; bukan 泣くそう
        return bentuk.startswith(('連用形', '語幹')) or sebelum[0] in ('形状詞', '接尾辞')
    return (sebelum[0] == '動詞' and bentuk.startswith('連用形') and '音便' not in bentuk
            and jenis[0] == '動詞' and dasar in PELENGKAP)


def kelompok(morfem):
    """Pasangan (tulisan asli, romaji) per kata dari hasil Sudachi. Akhiran disambung ke kata sebelumnya."""
    teks = ''.join(m.surface() for m in morfem)
    bunyi = {m.span(): b for p, b in KOREKSI_SUDACHI for m in re.finditer(p, teks)}
    out = []            # [tulisan, kana atau None untuk yang tidak perlu dibaca]
    lalu = None         # bagian kalimat dari kata sebelumnya
    for m in morfem:
        orig, jenis = m.surface(), m.part_of_speech()
        koreksi_ini = bunyi.get((m.begin(), m.end()))
        sebelum, lalu = lalu, jenis
        if not orig.strip():
            lalu = None
        elif not JEPANG.search(orig):
            if sebelum and out[-1][1] is None and (out[-1][0] + orig).isascii():        # day-by-day
                out[-1][0] += orig
            else:
                out.append([orig, None])
        elif jenis[0] == '助詞' and orig in PARTIKEL:
            out.append([orig, None])
        else:
            kana = koreksi_ini or (m.reading_form() if KANJI.search(orig) else orig)
            if jenis[1] == '数詞' and not koreksi_ini:
                for p, b in ANGKA:
                    kana = p.sub(b, kana)
            hitung = (sebelum and sebelum[1] == '数詞' and out[-1][1] and not koreksi_ini and orig != '日'
                      and (jenis[2] in ('助数詞', '助数詞可能') or jenis[0] == '接尾辞'
                           or orig in SATUAN_LAIN or orig in SATUAN_ASLI))
            if hitung:
                out[-1][1], kana = bilangan(out[-1][1], orig, kana)
            topik = jenis[0] == '助詞' and len(orig) > 1 and orig.endswith('は')         # ては, では
            if topik:
                orig, kana = orig[:-1], kana[:-1]
            sambung = sebelum and out[-1][1] is not None and (
                hitung or menempel(out[-1][0][-1], sebelum, jenis, orig, m.dictionary_form())
                or jenis[0] == '助動詞' and m.dictionary_form() not in ('だ', 'です', 'じゃ', 'らしい', 'みたい')
                or jenis[0] == '接尾辞' and not (koreksi_ini and orig in '君海')
                or jenis[1] == '接続助詞' and orig in ('て', 'で', 'ば', 'ちゃ', 'たり', 'だり')
                or sebelum[0] == '動詞' and out[-1][0][-1] == 'ん' and orig in ('で', 'だ')      # 叫んだ
                or sebelum[0] == '接頭辞' or out[-1][1][-1] in 'っッ' or (out[-1][0], orig) in GABUNG
                or jenis[2] == '助数詞可能' and (sebelum[1] == '数詞' or out[-1][0] == '何'))
            if sambung:
                out[-1][0] += orig
                out[-1][1] += kana
            else:
                out.append([orig, kana])
            if topik:
                out.append(['は', None])
    return satukan([(o, PARTIKEL.get(o) or o.translate(TANDA).strip() if k is None else latin(k)) for o, k in out])


def pemisah(pakai_sudachi=True):
    """Fungsi yang memecah satu baris menjadi [(tulisan asli, romaji)], dari Sudachi kalau ada, atau pykakasi."""
    try:
        if not pakai_sudachi:
            raise ImportError
        import sudachipy
        sudachi = sudachipy.Dictionary(dict='small').tokenizer()
        return lambda line: kelompok(sudachi.tokenize(line))
    except Exception:       # tidak terpasang, atau tidak cocok dengan versi Python ini
        import pykakasi
        return functools.partial(kata, pykakasi.kakasi().convert)


def jepang(pakai_sudachi=True):
    pisahkan = pemisah(pakai_sudachi)

    def baca(line, suku=''):
        out = pisahkan(line)
        if suku:
            jadi = sambung_suku(out, suku)
            if jadi:
                return jadi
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


def semua(lines, baca_suku=(), sudachi=True):
    """Tulisan Latin untuk satu lagu. Baris yang tidak memerlukannya, atau pustakanya tidak ada, menjadi ''.
    baca_suku: romaji per suku kata dari Netease untuk tiap baris, atau ''. sudachi: False kalau dimatikan pengguna."""
    baca_suku = list(baca_suku) if len(baca_suku) == len(lines) else [''] * len(lines)
    lines = [unicodedata.normalize('NFKC', s) for s in lines]
    lagu_jepang = berbahasa_jepang(''.join(lines))
    siap, gagal, out = {}, None, []
    for s, suku in zip(lines, baca_suku):
        if not JEPANG.search(s) and not HANGUL.search(s):
            out.append('')
            continue
        baca = korea(s)
        if JEPANG.search(baca):         # termasuk sisa baris yang bercampur dengan Korea
            buat = jepang if lagu_jepang or berbahasa_jepang(baca) else mandarin
            if buat not in siap:
                try:
                    siap[buat] = buat(sudachi) if buat is jepang else buat()
                except ImportError as e:
                    siap[buat], gagal = None, e
            if siap[buat]:
                baca = siap[buat](baca, suku) if suku and buat is jepang else siap[buat](baca)
            else:
                baca = ''
        out.append(rapikan(baca))
    if gagal and not any(out):
        raise gagal
    return out


def main():
    sys.path[:0] = LIB
    d = json.load(sys.stdin)
    json.dump(semua(d['baris'], d['baca'], d.get('sudachi', True)) if isinstance(d, dict) else semua(d), sys.stdout)


if __name__ == '__main__':
    main()
