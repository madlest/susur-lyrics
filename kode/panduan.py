"""Isi halaman "Panduan" dan jendela sambutan, dalam bahasa Indonesia dan Inggris.

Ditulis berpasangan di sini, bukan di bahasa.py, karena panjang dan hanya dipakai sekali.
"""
import sys

import bahasa

WINDOWS = sys.platform == 'win32'
LENGKAP = 'https://github.com/madlest/susur-lyrics/blob/master/docs/guide'


def pilih(id_, en):
    return id_ if bahasa.kode == 'id' else en


def alamat():
    """Panduan lengkap di GitHub."""
    return LENGKAP + pilih('.id.md', '.md')


def cara(ctrl=True):
    """(kunci untuk mengatur notch, [(yang ingin dilakukan, caranya)]).
    ctrl: False kalau di sini tombol Ctrl tidak diketahui (sebagian Wayland)."""
    kunci = pilih(
        'Arahkan kursor ke notch, lalu tahan tombol Ctrl. Bingkai dan tombol-tombolnya baru terlihat saat Ctrl ditahan. '
        'Selama itu notch bisa diatur; kalau Ctrl dilepas, klik kembali menembusnya.',
        'Point at the notch and hold the Ctrl key. Its border and buttons only show while you hold Ctrl. You can arrange the '
        'notch during that time; when you let go, clicks pass through it again.') if ctrl else pilih(
        'Klik kanan ikon Susur di dekat jam, lalu pilih "Atur posisi notch". Bingkai dan tombol-tombolnya baru terlihat '
        'setelah itu. Klik ikon centang di notch kalau sudah selesai.',
        'Right-click the Susur icon near the clock and choose "Arrange notch". Its border and buttons only show after that. '
        'Click the check mark on the notch when you are done.')
    sambil = pilih('Sambil menahan Ctrl, ', 'While holding Ctrl, ') if ctrl else ''
    kalimat = lambda id_, en: (lambda t: sambil + t if sambil else t[0].upper() + t[1:])(pilih(id_, en))
    return kunci, [
        (pilih('Memindahkan atau mengubah ukuran', 'Move or resize'), kalimat(
            'tarik bagian tengah notch untuk memindahkannya, atau tarik tepinya untuk mengubah ukurannya.',
            'drag the middle of the notch to move it, or drag an edge to resize it.')),
        (pilih('Mengubah ukuran huruf', 'Change the text size'), kalimat(
            'gulir roda mouse di atas notch.', 'scroll over the notch.')),
        (pilih('Lirik salah atau telat', 'Wrong or late lyrics'), pilih(
            'Klik kanan ikon Susur di dekat jam, lalu pilih "Lirik salah?".',
            'Right-click the Susur icon near the clock and choose "Wrong lyrics?".')),
        (pilih('Butuh bantuan', 'Need help'), pilih('Pilih "Panduan" di menu yang sama.', 'Choose "Guide" in the same menu.'))]


def bab(ctrl=True, penuh=True):
    """[(judul, [paragraf])] untuk halaman Panduan. penuh: bisa bersembunyi saat layar penuh."""
    menu = pilih('menu Start' if WINDOWS else 'menu aplikasi', 'the Start menu' if WINDOWS else 'the application menu')
    tahan = pilih('Tahan Ctrl dengan kursor di atas notch, atau pilih "Atur posisi notch" di menu ikon Susur. Lalu:',
                  'Hold Ctrl with the pointer over the notch, or choose "Arrange notch" in the Susur icon\'s menu. Then:') \
        if ctrl else pilih('Pilih "Atur posisi notch" di menu ikon Susur. Lalu:',
                           'Choose "Arrange notch" in the Susur icon\'s menu. Then:')
    return [
        (pilih('Memulai', 'Getting started'), [
            pilih('Putar lagu di pemutar musik. Notch muncul sendiri di tepi layar dan mengikuti lagunya, lalu hilang '
                  'saat lagunya dijeda.',
                  'Play a song in your music player. The notch appears at the edge of the screen, follows the song, and '
                  'disappears when you pause.'),
            pilih('Klik biasa menembus notch ke jendela di bawahnya, jadi notch tidak menghalangi pekerjaan Anda.',
                  'Normal clicks go through the notch to the window underneath, so it stays out of your way.'),
            pilih('Ikon Susur ada di dekat jam. Klik untuk membuka pengaturan, atau klik kanan untuk menunya.',
                  'The Susur icon is near the clock. Click it to open the settings, or right-click it for its menu.')]),
        (pilih('Memindahkan dan mengubah ukuran notch', 'Moving and resizing the notch'), [
            tahan,
            pilih('•  tarik bagian tengah untuk memindahkannya; dekatkan ke tepi layar supaya menempel\n'
                  '•  tarik tepinya untuk mengubah ukurannya\n•  gulir untuk mengubah ukuran huruf',
                  '•  drag the middle to move it; bring it to a screen edge to attach it\n'
                  '•  drag an edge to resize it\n•  scroll to change the text size'),
            pilih('Kalau memakai "Atur posisi notch", klik ikon centang di notch setelah selesai.',
                  'If you used "Arrange notch", click the check mark on the notch when you are done.')]),
        (pilih('Tombol di notch', 'Buttons on the notch'), [
            pilih('Tombolnya baru terlihat saat notch sedang diatur, seperti di atas. Di kiri: lagu sebelumnya, jeda, dan lagu '
                  'berikutnya. Di kanan:', 'The buttons only show while you arrange the notch, as above. On the left: previous, '
                  'pause, and next. On the right:'),
            pilih('•  gerigi: buka pengaturan\n•  dua panah: sembunyikan notch; klik pegangan kecilnya untuk memunculkannya lagi\n'
                  '•  pin: selalu di atas jendela lain, atau tidak\n•  silang: keluar dari Susur\n•  centang: selesai mengatur',
                  '•  gear: open the settings\n•  double arrow: hide the notch; click its small handle to bring it back\n'
                  '•  pin: stay above other windows, or not\n•  cross: quit Susur\n•  check mark: finish arranging'),
            pilih('Di notch yang sempit, sebagian tombol tidak ditampilkan. Semuanya juga ada di pengaturan.',
                  'A narrow notch leaves some buttons out. Everything is also in the settings.')]),
        (pilih('Lirik tidak muncul', 'No lyrics appear'), [
            pilih('•  Pastikan pemutarnya menyala di halaman "Pemutar yang diikuti". Pemutar baru muncul di sana setelah '
                  'memutar lagu.\n•  Pastikan ada layanan yang menyala di halaman "Layanan lirik".\n•  Tidak semua lagu punya '
                  'lirik berwaktu. Coba "Cari lirik" di halaman "Lagu ini", atau pilih file .lrc Anda sendiri di sana.\n•  Siaran radio, rekaman lebih dari satu jam, dan '
                  'video tanpa nama artis tidak dicari otomatis.',
                  '•  Check that the player is on under "Players to follow". New players appear there after they play a song.\n'
                  '•  Check that a service is on under "Lyrics services".\n•  Not every song has timed lyrics. Try "Search" on '
                  'the "This song" page, or choose your own .lrc file there.\n•  Radio streams, recordings longer than an hour, and videos without an artist name '
                  'are not looked up automatically.')]),
        (pilih('Lirik salah, telat, atau terlalu cepat', 'Lyrics are wrong, late, or early'), [
            pilih('Buka halaman "Lagu ini" saat lagunya diputar. Di sana Anda bisa memilih lirik lain, menggeser waktunya, atau '
                  'menyembunyikan liriknya. Pilihan itu diingat untuk lagu itu saja.',
                  'Open the "This song" page while the song is playing. You can pick other lyrics, shift their timing, or hide '
                  'them. Your choice is remembered for that song only.'),
            pilih('Kalau semua lagu telat, ubah "Geser waktu lirik" di halaman "Lirik".',
                  'If every song is late, change "Lyrics time offset" on the "Lyrics" page.')]),
        (pilih('Lirik berpindah ke aplikasi lain', 'Lyrics jump to another app'), [
            pilih('Notch mengikuti pemutar yang terakhir mulai. Supaya tidak berpindah, klik kanan ikon Susur di dekat jam lalu '
                  'centang "Kunci ke" dengan nama pemutarnya. Kuncinya lepas sendiri kalau pemutar itu ditutup.',
                  'The notch follows the player that started last. To keep it from switching, right-click the Susur icon near the '
                  'clock and check "Lock to" with the name of the player. The lock is released when that player is closed.'),
            pilih('Kalau Susur mengambil dari aplikasi yang salah, misalnya game, pilih "Jangan ikuti" di menu yang sama selama '
                  'aplikasi itu yang diikuti. Untuk mengikutinya lagi, nyalakan di halaman "Pemutar yang diikuti".',
                  'If Susur picks up the wrong app, such as a game, choose "Don\'t follow" in the same menu while that app is '
                  'being followed. To follow it again, turn it on under "Players to follow".'),
            pilih('Kunci ini tidak membedakan tab di browser yang sama. Kalau sering membuka video lain, putar musiknya di '
                  'aplikasi musik atau di browser terpisah.',
                  'The lock cannot tell tabs in the same browser apart. If you often open other videos, play your music in a '
                  'music app or in a separate browser.')]),
        (pilih('YouTube dan musik di browser', 'YouTube and music in a browser'), [
            pilih('Browser mati secara bawaan, karena judul yang diputar dikirim ke layanan lirik. Untuk memakainya, putar satu '
                  'lagu di browser, lalu nyalakan browsernya di halaman "Pemutar yang diikuti".',
                  'Browsers are off by default, because the titles you play are sent to the lyrics services. To use one, play a '
                  'song in it, then turn the browser on under "Players to follow".')]),
        (pilih('Romaji, pinyin, dan romanisasi Korea', 'Romaji, pinyin, and Korean romanization'), [
            pilih('Tulisan Latin tampil di bawah lirik aslinya. Untuk Korea sudah tersedia di Susur. Untuk Jepang dan Mandarin '
                  'pasang tambahan "Susur romaji"; tambahan "Susur Sudachi" membaca kanji dengan lebih tepat. ',
                  'Latin text is shown below the original lyrics. Korean is built into Susur. For Japanese and Mandarin, install '
                  'the "Susur romaji" add-on; the "Susur Sudachi" add-on reads kanji more accurately. ') + (pilih(
                'Keduanya bisa diunduh dan dipasang di halaman "Lirik".', 'You can download and install both on the "Lyrics" page.')
                if WINDOWS else pilih(
                'Pasang dengan: sudo apt install susur-romaji susur-sudachi', 'To install: sudo apt install susur-romaji susur-sudachi')),
            pilih('Bacaannya dibuat oleh komputer, jadi kadang salah.', 'A computer writes the readings, so they are sometimes wrong.')]),
        (pilih('Tampilan yang lebih ringkas', 'A simpler look'), [
            pilih('•  Kurangi "Jumlah baris lirik" di halaman "Lirik", misalnya menjadi satu baris.\n'
                  '•  Matikan "Tampilkan panel judul" di halaman yang sama, atau kecilkan judulnya di halaman "Tampilan".\n'
                  '•  Kecilkan notchnya. Kalau tingginya kecil, judul lalu romaji disembunyikan supaya liriknya muat.\n'
                  '•  Pilih gaya lain di halaman "Preset gaya".',
                  '•  Lower "Lines of lyrics" on the "Lyrics" page, for example to one line.\n'
                  '•  Turn off "Show title panel" on the same page, or make the title smaller on the "Appearance" page.\n'
                  '•  Make the notch smaller. If it is short, the title and then the romaji are left out so that the lyrics fit.\n'
                  '•  Pick another look on the "Style presets" page.')]),
        (pilih('Privasi', 'Privacy'), [
            pilih('Susur tidak punya akun, iklan, atau analitik. Untuk mencari lirik, judul, artis, album, dan durasi lagu dikirim ke '
                  'layanan yang menyala. Layanan yang Anda matikan tidak dihubungi sama sekali.',
                  'Susur has no account, ads, or analytics. To find lyrics, it sends the song\'s title, artist, album, and duration to '
                  'the services that are on. Services you turn off are never contacted.')]),
        (pilih('Menyembunyikan, menutup, dan membuka lagi', 'Hiding, quitting, and opening again'), [
            *([] if not penuh else [
                pilih('Supaya notch tidak menutupi film atau game, centang "Sembunyikan saat layar penuh" di menu ikon Susur.',
                      'To keep the notch off movies and games, check "Hide during full screen" in the Susur icon\'s menu.')]),
            pilih(f'"Sembunyikan notch" di menu ikon Susur menyisakan pegangan kecil di tepi layar. "Keluar dari Susur" '
                  f'menghentikannya sepenuhnya; buka lagi dari {menu}. Susur juga terbuka sendiri setiap Anda masuk ke komputer, '
                  f'kecuali kalau "Buka otomatis saat masuk ke komputer" dimatikan di halaman "Tampilan".',
                  f'"Hide notch" in the Susur icon\'s menu leaves a small handle at the edge of the screen. "Quit Susur entirely" stops it '
                  f'completely; open it again from {menu}. Susur also starts by itself when you sign in, '
                  f'unless you turn off "Start automatically when I sign in" on the "Appearance" page.')])]
