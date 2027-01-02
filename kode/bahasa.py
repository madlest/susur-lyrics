"""Bahasa tampilan. Teks di kode ditulis dalam bahasa Indonesia dan sekaligus menjadi kunci terjemahannya.

Untuk menambah bahasa: buat kamus seperti INGGRIS, lalu daftarkan di KAMUS dan NAMA.
"""
from gi.repository import GLib

INGGRIS = {
    # jendela pengaturan
    'Pengaturan Susur': 'Susur Settings',
    'Lirik': 'Lyrics',
    'Tampilkan panel judul': 'Show title panel',
    'Kelengkungan sudut': 'Corner radius',
    'Jumlah baris lirik': 'Lines of lyrics',
    'Sebanyak yang muat': 'As many as fit',
    '1 baris': '1 line',
    '2 baris': '2 lines',
    '3 baris': '3 lines',
    '5 baris': '5 lines',
    '7 baris': '7 lines',
    'Baris lainnya disembunyikan. Ukuran notch tidak ikut berubah.': 'The other lines are hidden. The size of the notch stays the same.',
    'Ukuran huruf judul': 'Title size',
    'Tinggi panel judul': 'Title panel height',
    'Ikuti ukuran huruf lirik': 'Follow the lyrics size',
    'Panduan': 'Guide',
    'Buka panduan lengkap di internet': 'Open the full guide online',
    'Selamat datang di Susur': 'Welcome to Susur',
    'Kembali': 'Back',
    'Lanjut': 'Next',
    'Mulai pakai Susur': 'Start using Susur',
    'Buka pengaturan': 'Open the settings',
    'Baca panduan': 'Read the guide',
    'Perataan lirik': 'Lyrics alignment',
    'Perataan judul': 'Title alignment',
    'Tengah': 'Center',
    'Judul lagu': 'Song title',
    'Contoh ': 'Sample ',
    'lirik': 'lyrics',
    'Romanisasi (romaji, pinyin)': 'Romanization (romaji, pinyin)',
    'Hanya romanisasi, tanpa tulisan asli': 'Romanization only, no original text',
    'Pakai Sudachi untuk romaji': 'Use Sudachi for romaji',
    'Tidak berlaku sekarang, karena "Selalu tampil, juga saat tidak ada lagu" menyala di halaman "Posisi dan ukuran".':
        'Has no effect right now, because "Always visible, even with no music" is on under "Position and size".',
    'Buka otomatis saat masuk ke komputer': 'Start automatically when I sign in',
    'Tidak bisa mengatur pembukaan otomatis:': 'Could not change automatic startup:',
    'Tambahan: {}': 'Add-on: {}',
    'Romaji untuk lagu Jepang dan pinyin untuk lagu Mandarin. Unduhannya sekitar 5 MB.':
        'Romaji for Japanese songs and pinyin for Mandarin songs. The download is about 5 MB.',
    'Membaca kanji lagu Jepang dengan lebih tepat. Unduhannya sekitar 30 MB, dan butuh 115 MB di disk.':
        'Reads the kanji in Japanese songs more accurately. The download is about 30 MB, and it takes 115 MB on disk.',
    'Unduh dan pasang': 'Download and install',
    'Mengunduh… {}%': 'Downloading… {}%',
    'Memasang…': 'Installing…',
    'Terpasang': 'Installed',
    'Coba lagi': 'Try again',
    'Gagal dipasang. Periksa koneksi internet, lalu coba lagi.':
        'Could not be installed. Check your internet connection, then try again.',
    'Cara cepat: arahkan kursor ke notch, lalu tahan tombol Ctrl. Bingkai dan tombolnya baru terlihat saat itu. '
    'Tarik notch untuk memindahkannya, tarik tepinya untuk mengubah ukuran, dan gulir untuk ukuran huruf. '
    'Saklar ini menyalakannya tanpa Ctrl, sampai ikon centang di notch diklik.':
        'Quick way: point at the notch and hold the Ctrl key. Its border and buttons only show then. Drag the notch to move '
        'it, drag its edges to resize it, and scroll for the font size. This switch does the same without Ctrl, until you '
        'click the check mark on the notch.',
    'Sudachi membaca kanji dengan lebih tepat. Kalau dimatikan, romaji dibuat oleh paket Susur romaji; '
    'tanpa paket itu, lirik Jepang tampil tanpa romaji.':
        'Sudachi reads kanji more accurately. If you turn it off, the Susur romaji package writes the romaji; '
        'without that package, Japanese lyrics have no romaji.',
    'Judul dan baris panjang bergeser': 'Scroll long titles and lines',
    'Kalau lirik tidak ditemukan': 'When no lyrics are found',
    'Kabarkan sebentar': 'Tell me briefly',
    'Tampilkan terus': 'Keep showing',
    'Sembunyikan notch': 'Hide notch',
    'Sembunyikan saat layar penuh': 'Hide during full screen',
    'Notch menghilang selama ada aplikasi layar penuh di layar yang sama, misalnya film atau game, lalu '
    'muncul lagi sendiri.':
        'The notch disappears while a full-screen app, such as a movie or a game, is on the same monitor, then comes back '
        'by itself.',
    'Geser waktu lirik (detik)': 'Lyrics time offset (seconds)',
    'Huruf': 'Font',
    'Jenis huruf lirik': 'Lyrics font',
    'Jenis huruf judul': 'Title font',
    'Samakan dengan huruf lirik': 'Use the lyrics font',
    'Ukuran': 'Size',
    'Jarak antar baris': 'Line spacing',
    'Tampilan': 'Appearance',
    'Bahasa': 'Language',
    'Otomatis': 'Automatic',
    'Visualizer kecil di belakang lirik': 'Small visualizer behind the lyrics',
    'Batangnya mengikuti semua suara yang keluar dari komputer ini, dengan warna lirik yang sudah dinyanyikan. '
    'Suaranya tidak disimpan dan tidak dikirim ke mana pun.':
        'The bars follow all sound this computer plays, in the color of sung lyrics. The sound is not saved or sent anywhere.',
    'Visualizer tidak bisa membaca suara:': 'The visualizer cannot read the sound:',
    'Tema jendela pengaturan': 'Settings window theme',
    'Terang': 'Light',
    'Gelap': 'Dark',
    'Ikon di tray': 'Tray icon',
    'Kepekatan saat disentuh kursor': 'Opacity under the pointer',
    'Lama pergantian baris (detik)': 'Line change duration (seconds)',
    'Jarak teks dari tepi': 'Text padding',
    'Warna': 'Colors',
    'Lirik belum dinyanyikan': 'Lyrics not yet sung',
    'Lirik sudah dinyanyikan': 'Lyrics already sung',
    'Tulisan judul': 'Title text',
    'Panel judul': 'Title panel',
    'Latar notch': 'Notch background',
    'Posisi dan ukuran': 'Position and size',
    'Atur posisi notch': 'Arrange notch',
    'Atur posisi notch dengan mouse': 'Arrange the notch with the mouse',
    'Tarik notch untuk memindahkannya, tarik tepinya untuk mengubah ukuran, dan gulir untuk ukuran '
    'huruf. Kalau sudah selesai, klik ikon centang di notch.':
        'Drag the notch to move it, drag its edges to resize it, and scroll to change the font size. '
        'When you are done, click the check mark on the notch.',
    'Menempel di': 'Attach to',
    'Atas': 'Top',
    'Bawah': 'Bottom',
    'Kiri': 'Left',
    'Kanan': 'Right',
    'Bebas': 'None (floating)',
    'Selalu paling atas': 'Always on top',
    'Selalu tampil, juga saat tidak ada lagu': 'Always visible, even with no music',
    'Bisa digeser (Ctrl + tarik)': 'Movable (Ctrl + drag)',
    'Dari kiri layar': 'From left of screen',
    'Dari atas layar': 'From top of screen',
    'Lebar': 'Width',
    'Tinggi': 'Height',
    'Pilih warna': 'Choose a color',
    'Ambil warna dari layar (Esc untuk batal)': 'Pick a color from the screen (Esc to cancel)',
    'Pemutar yang diikuti': 'Players to follow',
    'Matikan aplikasi yang tidak boleh diambil lagunya, misalnya game; apa yang diputarnya lalu tidak dibaca. '
    'Aplikasi lain muncul di sini setelah memutar sesuatu, kalau ia melapor ke kontrol media sistem. '
    'Browser mati secara bawaan, karena judul yang diputar dikirim ke layanan lirik yang menyala.':
        'Turn off apps that Susur should ignore, such as games; what they play is then not read. '
        'Other apps appear here after they play something, if they report to the system media controls. '
        'Browsers are off by default, because the titles you play are sent to the lyrics services that are on.',
    'Kunci pemutar': 'Player lock',
    'Kunci ke {}': 'Lock to {}',
    'Kunci ke pemutar': 'Lock to player',
    'Jangan ikuti {}': "Don't follow {}",
    'Jangan ikuti pemutar': "Don't follow player",
    'Selama dikunci, lirik tidak berpindah ke pemutar lain, juga saat lagunya dijeda. Kuncinya lepas sendiri '
    'kalau pemutarnya ditutup atau Susur dibuka ulang. Tab di browser yang sama dihitung satu pemutar.':
        'While locked, the lyrics do not switch to another player, even when the song is paused. The lock is released when '
        'the player is closed or Susur restarts. Tabs in the same browser count as one player.',
    'Layanan lirik': 'Lyrics services',
    'Ditanya dari atas kalau lirik tidak ada di Limusic atau di file .lrc. Judul, artis, '
    'album, dan durasi lagu dikirim ke layanan yang menyala. Liriknya milik pihak ketiga, bukan '
    'dari Susur, dan bisa saja salah atau tidak lengkap.':
        'Asked from the top when Limusic or an .lrc file has no lyrics. The title, artist, '
        'album, and duration of the song are sent to the services that are on. Lyrics come from '
        'third parties, not from Susur, and may be wrong or incomplete.',
    'Hapus dari daftar': 'Remove from the list',
    'Tambah server lirik': 'Add a lyrics server',
    'Untuk server yang kompatibel dengan LRCLIB, misalnya yang Anda jalankan sendiri. '
    'Alamatnya harus https, kecuali server di komputer ini.':
        'For servers compatible with LRCLIB, such as one you run yourself. '
        'The address must use https, unless the server is on this computer.',
    'Tambahkan': 'Add',
    'Tambahkan {}?': 'Add {}?',
    'Judul, artis, album, dan durasi lagu yang diputar akan dikirim ke server ini, dan pengelolanya '
    'bisa melihat alamat IP Anda. Tambahkan hanya server yang Anda percayai.':
        'The title, artist, album, and duration of the songs you play will be sent to this server, and whoever '
        'runs it can see your IP address. Only add servers you trust.',
    'Server ini sudah ada di daftar.': 'This server is already in the list.',
    'Alamat ini tidak bisa dipakai. Contoh yang benar: https://lirik.example.com':
        "This address can't be used. A correct example: https://lyrics.example.com",
    'Lirik per kata': 'Word-by-word lyrics',
    'Utamakan lirik per kata': 'Prefer word-by-word lyrics',
    'Warnanya mengikuti tiap kata yang dinyanyikan, bukan rata sepanjang baris. LyricsPlus ditanya lebih '
    'dulu, di mana pun urutannya, dan hanya kalau ia menyala. Tidak semua lagu punya waktu per kata.':
        'The color follows each word as it is sung, instead of moving evenly across the line. LyricsPlus is asked '
        'first, wherever it is in the list, and only if it is on. Not every song has word timing.',
    'per kata': 'word by word',
    'Folder lirik': 'Lyrics folder',
    'Folder berisi file .lrc': 'Folder with .lrc files',
    'Pilih folder…': 'Choose a folder…',
    'Jangan pakai folder': "Don't use a folder",
    'Beri nama filenya "Artis - Judul.lrc". Folder ini dicari sebelum layanan di internet, dan '
    'tidak ada yang dikirim ke mana pun.':
        'Name the files "Artist - Title.lrc". This folder is searched before the online services, and '
        'nothing is sent anywhere.',
    'Tanyai lebih dulu': 'Ask earlier',
    'Tanyai belakangan': 'Ask later',
    # halaman "Lagu ini"
    'Lagu ini': 'This song',
    'Kembalikan ke otomatis': 'Back to automatic',
    'Geser waktu untuk lagu ini': 'Time offset for this song',
    '{} detik': '{} s',
    'Jangan tampilkan lirik untuk lagu ini': "Don't show lyrics for this song",
    'Tambah kalau lirik telat, kurangi kalau mendahului lagu.':
        'Increase it if the lyrics are late, decrease it if they run ahead.',
    'Ganti lirik': 'Change the lyrics',
    'Cari lirik': 'Search',
    'Cari lirik lain untuk lagu ini': 'Look for other lyrics for this song',
    'Mencari lirik…': 'Looking for lyrics…',
    'Pilih lirik yang benar.': 'Choose the right lyrics.',
    'Pakai file .lrc dari komputer ini': 'Use an .lrc file from this computer',
    'Pilih file…': 'Choose a file…',
    'Pilih file .lrc untuk "{}"': 'Choose an .lrc file for "{}"',
    'Lirik (.lrc)': 'Lyrics (.lrc)',
    'Semua file': 'All files',
    'Hanya untuk lagu ini. Isinya disalin dan tidak dikirim ke mana pun. Kalau filenya diubah, pilih lagi.':
        'Only for this song. Its content is copied and never sent anywhere. If you edit the file, choose it again.',
    '{} tidak bisa dipakai: tidak ada baris yang punya waktu, misalnya [00:12.50].':
        '{} cannot be used: none of its lines have a time, such as [00:12.50].',
    'Tidak ada lirik lain yang ditemukan.': 'No other lyrics found.',
    'Tidak bisa dihubungi: {}': "Can't reach: {}",
    'Dipakai': 'In use',
    'Liriknya tidak ditampilkan.': 'Lyrics are not shown.',
    'Memakai lirik pilihan Anda dari {}.': 'Using the lyrics you chose from {}.',
    'Memakai lirik yang dipilih otomatis.': 'Using automatically chosen lyrics.',
    'Lirik lagu ini tidak dicari otomatis.': 'Lyrics for this song are not looked up automatically.',
    'Siaran radio tidak melaporkan waktu lagunya, jadi liriknya tidak bisa diikuti.':
        "Radio streams don't report the position of the song, so lyrics can't follow it.",
    'Tidak ada layanan lirik yang menyala. Nyalakan di halaman "Layanan lirik".':
        'No lyrics service is on. Turn one on under "Lyrics services".',
    'Saat tombol ini ditekan, judul, artis, album, dan durasi lagu ini dikirim ke: {}.':
        'When you press this button, the title, artist, album, and duration of this song are sent to: {}.',
    # menu tray
    'Lirik salah?': 'Wrong lyrics?',
    'Pengaturan': 'Settings',
    'Periksa pembaruan': 'Check for updates',
    # pembaruan di Windows
    'Pembaruan': 'Updates',
    'Perbarui otomatis': 'Update automatically',
    'Susur memeriksa rilis baru di GitHub dua kali sehari, dan memasangnya saat tidak ada lagu yang diputar.':
        'Susur checks GitHub for a new release twice a day, and installs it while no music is playing.',
    'Memeriksa pembaruan…': 'Checking for updates…',
    'Mengunduh {}…': 'Downloading {}…',
    'Memasang {}…': 'Installing {}…',
    '{} siap dipasang. Susur akan tertutup sebentar.': '{} is ready to install. Susur will close for a moment.',
    'Susur {} sudah yang terbaru': 'Susur {} is up to date',
    'Pembaruan gagal. Susur akan mencobanya lagi nanti.': 'The update failed. Susur will try again later.',
    'Terpasang: Susur {}': 'Installed: Susur {}',
    'Pasang sekarang': 'Install now',
    'Periksa sekarang': 'Check now',
    # di notch
    'Tidak ada lagu yang diputar': 'No music is playing',
    'Lirik tidak ditemukan': 'Lyrics not found',
    'Layanan lirik tidak bisa dihubungi': "Can't reach the lyrics services",
    # preset
    'Preset gaya': 'Style presets',
    'Gaya siap pakai': 'Ready-made styles',
    'Preset Anda': 'Your presets',
    'Klik satu gaya untuk memakainya, lalu ubah sesuka Anda di halaman lain. Ukuran dan posisi '
    'notch tidak berubah. Simpan dulu gaya Anda sekarang di bawah kalau tidak ingin hilang.':
        "Click a style to use it, then change it as you like on the other pages. The notch keeps its size and "
        "position. Save your current style below first if you don't want to lose it.",
    'Bawaan': 'Default',
    'Lampu kota': 'City lights',
    'Aurora': 'Aurora',
    'Kopi': 'Coffee',
    'Karaoke': 'Karaoke',
    'Kertas': 'Paper',
    'Terminal': 'Terminal',
    'Senja': 'Sunset',
    'Laut': 'Ocean',
    'Sakura': 'Sakura',
    'Kontras tinggi': 'High contrast',
    'Kaca': 'Glass',
    'kosong': 'empty',
    'Pakai': 'Apply',
    'Simpan': 'Save',
    'Simpan gaya sekarang di slot ini': 'Save the current style in this slot',
    'Kosongkan slot ini': 'Clear this slot',
    'Timpa "{}"?': 'Overwrite "{}"?',
    'Gaya yang tersimpan di slot ini diganti dengan gaya notch sekarang.':
        'The style saved in this slot will be replaced with the current notch style.',
    'Timpa': 'Overwrite',
    'Hapus "{}"?': 'Delete "{}"?',
    'Slot ini dikosongkan. Tampilan notch sekarang tidak berubah.':
        'This slot will be cleared. The notch keeps its current look.',
    'Hapus': 'Delete',
    'Tutupi taskbar': 'Cover the taskbar',
    'Tutupi panel': 'Cover the panel',
    'Notch menempel tepat di batas layar di semua sisi, di atas taskbar. Klik biasa tetap sampai ke taskbar.':
        'The notch sits right at the edge of the screen on every side, on top of the taskbar. Normal clicks still reach the '
        'taskbar.',
    'Notch menempel tepat di batas layar di semua sisi, di atas panel. Di sisi atas ini selalu berlaku. Klik biasa tetap '
    'sampai ke panel.':
        'The notch sits right at the edge of the screen on every side, on top of the panel. At the top this is always the '
        'case. Normal clicks still reach the panel.',
    # lirik lengkap, salin, dan hitung mundur
    'Lirik lengkap': 'Full lyrics',
    'Lirik lagu ini': 'Lyrics of this song',
    'Lihat seluruh liriknya di satu jendela': 'See all of the lyrics in one window',
    'Buka': 'Open',
    'Salin lirik': 'Copy lyrics',
    'Lirik saja': 'Lyrics only',
    'Dengan romanisasi': 'With romanization',
    'Disalin': 'Copied',
    'Klik satu baris untuk melompat ke bagian itu.': 'Click a line to jump to that part.',
    'Pemutar ini tidak bisa dipindahkan ke bagian lain dari Susur.': "Susur can't move this player to another part of the song.",
    'Hitung mundur saat jeda panjang': 'Countdown during long breaks',
    'Tiga titik terisi pelan-pelan selama tidak ada yang dinyanyikan, sampai lirik berikutnya mulai.':
        'Three dots fill up slowly while nothing is being sung, until the next line starts.',
    # simpanan lirik
    'Simpanan lirik': 'Saved lyrics',
    '{} lagu, {}': '{} songs, {}',
    'Belum ada yang disimpan': 'Nothing saved yet',
    'Lirik yang sudah ditemukan disimpan di komputer ini, supaya tidak perlu diunduh lagi. Isinya juga menunjukkan lagu yang '
    'pernah diputar.':
        'Lyrics that were found are saved on this computer, so they don\'t have to be downloaded again. They also show '
        'which songs were played.',
    'Hapus simpanan lirik?': 'Delete saved lyrics?',
    'Liriknya akan dicari lagi di internet saat lagunya diputar. Pilihan di halaman "Lagu ini", file .lrc Anda, dan '
    'pengaturan tidak ikut terhapus.':
        'The lyrics will be looked up on the internet again when the songs play. Your choices on the "This song" page, your '
        '.lrc files, and the settings are not deleted.',
    # tombol dan konfirmasi
    'Batal': 'Cancel',
    'Kembalikan ke bawaan': 'Restore defaults',
    'Kembalikan ke bawaan?': 'Restore defaults?',
    'Warna, huruf, posisi, ukuran notch, pemutar, layanan lirik, dan bahasa kembali seperti semula. '
    'Preset yang tersimpan dan pilihan untuk tiap lagu tidak ikut terhapus.':
        'Colors, font, position, notch size, players, lyrics services, and language go back to how they '
        'were. Saved presets and your choices for individual songs are not deleted.',
    'Kembalikan': 'Restore',
    'Keluar dari Susur': 'Quit Susur entirely',
    'Keluar dari Susur?': 'Quit Susur entirely?',
    'Susur berhenti sepenuhnya, termasuk prosesnya di latar belakang. Buka lagi dari menu aplikasi.':
        'Susur stops completely, including its background process. Open it again from the application menu.',
    'Susur berhenti sepenuhnya, termasuk prosesnya di latar belakang. Buka lagi dari menu Start.':
        'Susur stops completely, including its background process. Open it again from the Start menu.',
    'Keluar': 'Quit',
    # pemberitahuan
    'Susur ditutup': 'Susur is closed',
    'Untuk membukanya lagi, cari "Susur" di menu aplikasi.':
        'To open it again, look for "Susur" in the application menu.',
    # pesan di terminal
    'Susur sudah berjalan': 'Susur is already running',
    'Lirik Notch versi lama masih berjalan, tutup dulu':
        'The old version, Lirik Notch, is still running; close it first',
    '{} tidak bisa dipindah:': '{} could not be moved:',
    '{} tidak terbaca:': '{} could not be read:',
    '{} tidak bisa disimpan:': '{} could not be saved:',
    'config.toml tidak terbaca, memakai nilai bawaan:': 'config.toml could not be read, using the defaults:',
    'config.toml: {} tidak dikenal, diabaikan': 'config.toml: {} is unknown, ignored',
    'config.toml: {} = {!r} salah, memakai {!r}': 'config.toml: {} = {!r} is invalid, using {!r}',
    'config.toml: padding tidak muat di width, keduanya memakai nilai bawaan':
        "config.toml: padding doesn't fit in width, using the defaults for both",
    'susunan file tidak dikenali': 'file structure not recognized',
    'Gagal membaca lirik Limusic:': 'Could not read the Limusic lyrics:',
    'Gagal membuat romanisasi:': 'Could not generate romanization:',
    'MPRIS: posisi {} tidak terbaca:': 'MPRIS: could not read the position of {}:',
    'Gagal membaca {}:': 'Could not read {}:',
    'Gagal mengambil romaji dari {}:': 'Could not get romaji from {}:',
    'Gagal mengambil lirik dari {}:': 'Could not get lyrics from {}:',
}
KAMUS = {'en': INGGRIS, 'id': {}}
NAMA = [('auto', 'Otomatis'), ('en', 'English'), ('id', 'Bahasa Indonesia')]
kode = 'en'


def pilih(nilai):
    """nilai: 'en', 'id', atau 'auto' untuk mengikuti bahasa sistem. Selain Indonesia, pakai Inggris."""
    global kode
    if not isinstance(nilai, str) or nilai not in KAMUS:
        nilai = 'id' if GLib.get_language_names()[0].split('_')[0].split('.')[0] == 'id' else 'en'
    kode = nilai


def tr(teks):
    return KAMUS[kode].get(teks, teks)


pilih('auto')
