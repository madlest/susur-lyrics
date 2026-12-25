# Susur

[English](README.md)

*Satu lagi penampil lirik di internet.*

Lirik berjalan yang menempel di tepi layar, untuk Linux Mint (Cinnamon, X11). Bentuknya notch kecil yang bisa digeser menyusuri tepi ke sisi mana pun. Notch muncul saat lagu diputar, menampilkan lirik dan cara bacanya dalam huruf Latin (romaji, romanisasi Korea, dan pinyin) mengikuti lagu, dan hilang saat lagu dijeda. Bisa dipakai dengan [Limusic](https://github.com/SimoHypers/limusic), Rhythmbox, VLC, Celluloid, dan pemutar lain yang mendukung MPRIS, misalnya Spotify.

Penampil lirik sudah banyak, dan Susur memang tidak unik. Banyak pemutar menampilkan lirik berjalan sendiri, dan proyek seperti [Pear Desktop](https://github.com/pear-devs/pear-desktop) dan [Spicy Lyrics](https://github.com/Spikerko/spicy-lyrics) sudah melakukannya dengan baik. Yang ini kebetulan saja menempel di tepi layar.

## Pasang

Butuh Python 3.11 ke atas, misalnya Linux Mint 22 atau yang lebih baru.

### Lewat apt (disarankan)

Daftarkan repositori Susur sekali saja, lalu pasang dari sana:

```
sudo wget -qO /etc/apt/keyrings/susur.gpg https://madlest.github.io/susur-lyrics/susur.gpg
echo "deb [signed-by=/etc/apt/keyrings/susur.gpg] https://madlest.github.io/susur-lyrics stable main" | sudo tee /etc/apt/sources.list.d/susur.list
sudo apt update
sudo apt install susur susur-romaji
```

Setelah itu versi baru datang lewat `sudo apt upgrade` atau Manajer Pembaruan, seperti aplikasi lain. `susur-romaji` boleh dilewati kalau tidak butuh romaji untuk lirik Jepang dan pinyin untuk lirik Mandarin yang tidak menyertakannya; romanisasi Korea sudah ada di Susur.

Susur jalan sendiri mulai login berikutnya. Untuk langsung memakainya, buka "Susur" dari menu aplikasi. Setelah diperbarui, tutup Susur lalu buka lagi. Paket ini berlaku untuk semua pengguna di komputer itu.

### Lewat unduhan paket .deb

Unduh `susur_…_all.deb` dari [halaman rilis](https://github.com/madlest/susur-lyrics/releases). Unduh juga `susur-romaji_…_all.deb` kalau ingin romaji untuk lirik Jepang dan pinyin untuk lirik Mandarin yang tidak menyertakannya; romanisasi Korea sudah ada di Susur. Klik dua kali tiap file, lalu pilih "Install Package" (atau "Pasang Paket"). Urutannya bebas.

Atau lewat terminal, di folder unduhannya:

```
sudo apt install ./susur*_all.deb
```

Cara ini tidak diperbarui otomatis. Untuk memperbarui, hapus file `.deb` lama dari folder unduhan, unduh yang baru, dan pasang dengan cara yang sama. Repositori di atas juga bisa didaftarkan kapan saja; pembaruan berikutnya datang dari sana.

Pernah memasang dengan `pasang.sh`? Entri yang dibuatnya di folder home didahulukan daripada entri dari paket, jadi yang terbuka tetap salinan lama. Tutup Susur, lalu hapus entri itu:

```
rm -f ~/.config/autostart/{susur,lirik-notch}.desktop ~/.local/share/applications/{susur,lirik-notch}.desktop
```

Pengaturan, preset, dan simpanan lirik tetap dipakai. `pykakasi` yang sudah dipasang `pasang.sh` juga tetap dipakai, tetapi pinyin Mandarin baru ada kalau `susur-romaji` dipasang.

### Di Windows (percobaan)

Windows 10 versi 1809 ke atas, 64-bit. Jalankan `susur-…-setup.exe`; pemasangannya hanya untuk akun Anda dan tidak butuh izin administrator. Jalankan juga `susur-romaji-…-setup.exe` kalau ingin romaji untuk lirik Jepang dan pinyin untuk lirik Mandarin yang tidak menyertakannya.

Pemasangnya tidak bertanda tangan digital, jadi Windows SmartScreen mungkin memperingatkan. Pilih "More info", lalu "Run anyway".

Bedanya dengan Linux:

- Susur mengikuti pemutar yang muncul di kontrol media Windows. Pemutar yang tidak melaporkan posisi lagunya tidak ditampilkan.
- File `.lrc` di sebelah lagu tidak dipakai, karena Windows tidak memberi tahu file mana yang diputar.
- Susur memperbarui dirinya sendiri. Rilis terbaru ditanyakan ke GitHub tidak lama setelah Susur terbuka, lalu dua kali sehari. Pemasangnya dicocokkan dengan hash yang tercatat di GitHub, dan dijalankan saat tidak ada lagu yang diputar. Ini bisa dimatikan, atau diperiksa saat itu juga, di bagian "Pembaruan" di jendela pengaturan. Versi sebelum 0.4.0 belum bisa, jadi unduh 0.4.0 sendiri sekali.
- Jendela pengaturan mengikuti gaya Windows, termasuk mode gelap dan warna aksen, tetapi tidak punya tombol untuk mengambil warna dari layar.

Untuk menghapusnya, tutup Susur, lalu hapus "Susur romaji" dan kemudian "Susur" di pengaturan Windows, bagian aplikasi terpasang. Pengaturan Anda tertinggal di folder `.config\susur` dan `.cache\susur` di dalam folder pengguna.

### Dari kode sumber

```
sudo apt install git python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-wnck-3.0
git clone https://github.com/madlest/susur-lyrics.git
cd susur-lyrics
./pasang.sh
```

`pasang.sh` memasang autostart, entri "Susur" di menu aplikasi, `pykakasi` untuk romaji, dan `pypinyin` untuk pinyin. Memasang keduanya butuh `pip` atau `uv`; tanpa itu Susur tetap jalan, tetapi romaji dan pinyin hanya ada kalau sumber liriknya punya. Jalankan lagi kalau folder ini dipindah.

Dulu namanya Lirik Notch. Pengaturan, preset, dan simpanan lirik dari versi itu dipindahkan sendiri saat Susur pertama dijalankan; jalankan `./pasang.sh` sekali lagi supaya entri menu dan autostart ikut berganti.

Untuk menjalankannya langsung: `/usr/bin/python3 susur.py`

`./buat-deb.sh` membuat kedua paket `.deb` di folder `dist`. Skrip ini mengunduh `pykakasi` dan `jaconv` dari PyPI, dan tidak memasang apa pun.

## Pakai

Klik biasa menembus notch ke jendela di bawahnya. Tahan **Ctrl** dengan kursor di atas notch untuk mengaturnya:

| Tindakan | Hasil |
|---|---|
| Tarik tepi notch | ubah ukuran; tepi yang menempel ke layar tidak bisa ditarik |
| Tarik bagian tengah | geser notch di sepanjang sisi layar |
| Tarik bagian tengah menjauh dari sisi layar | lepaskan notch |
| Tarik notch sampai menyentuh tepi layar | tempelkan ke sisi itu |
| Geser notch di sepanjang sisi sampai melewati pojok | pindahkan ke sisi sebelahnya |
| Gulir | ubah ukuran huruf |
| Tombol di kiri | lagu sebelumnya, jeda, lagu berikutnya (lebar minimal 190); kalau ditarik, notch yang bergeser |
| Ikon gear | buka pengaturan |
| Ikon dua panah | sembunyikan notch; yang tersisa pegangan kecil di sisi layar, klik tanpa Ctrl untuk memunculkannya lagi |
| Ikon silang | keluar dari Susur sepenuhnya; buka lagi dari menu aplikasi |
| Ikon pin | selalu paling atas, atau hilang saat tertutup jendela lain |

Pengaturan juga bisa dibuka dari menu aplikasi, termasuk saat notch tidak terlihat. Di sana juga ada saklar "Sembunyikan notch" dan tombol "Keluar dari Susur", untuk notch yang terlalu kecil untuk memuat ikonnya.

Susur juga punya ikon di tray. Klik untuk membuka pengaturan, atau klik kanan untuk menyembunyikan notch atau keluar. Ikon ini bisa dimatikan di bagian "Tampilan" di jendela pengaturan.

Notch bisa menempel di sisi atas, bawah, kiri, atau kanan layar, atau bebas. Di atas ia menutupi panel; di sisi lain ia menghindari panel. Ukuran dan posisinya diingat untuk tiap sisi di `~/.config/susur/sisi.json`. Di kiri dan kanan, ukuran yang lebih pendek dari 60 piksel tidak diingat.

Pada notch yang pendek, judul lalu romaji otomatis tidak ditampilkan supaya baris lirik tetap muat.

## Pengaturan

Semua tersimpan di `~/.config/susur/config.toml` dan langsung dipakai begitu file disimpan. Nilai yang salah atau tidak ada diganti nilai bawaan. Daftar lengkapnya ada di `SETTINGS` dalam `susur.py`.

Bahasa tampilan mengikuti bahasa sistem: Indonesia kalau sistemnya berbahasa Indonesia, selain itu Inggris. Untuk memilih sendiri, pakai "Bahasa" ("Language") di jendela pengaturan, atau isi `language` dengan `"id"`, `"en"`, atau `"auto"` di `config.toml`. Terjemahannya ada di `bahasa.py`.

Jendela pengaturan punya tiga slot preset gaya. Preset menyimpan warna, huruf, ukuran notch, dan pilihan tampilan, tetapi tidak menyimpan posisi, sisi, pin, pemutar, layanan lirik, bahasa, dan geseran waktu. Ukuran notch hanya dipakai kalau arahnya sama, misalnya preset dari atas tidak mengubah ukuran notch di kanan. Isinya ada di `~/.config/susur/presets.json`.

## Pemutar

Notch mengikuti pemutar yang sedang memutar lagu. Kalau ada beberapa, yang diikuti adalah yang terakhir mulai. Tiap pemutar bisa dimatikan di jendela pengaturan; pemutar yang belum ada di daftar muncul di sana selama ia berjalan.

Browser mati secara bawaan, karena judul yang diputar dikirim ke layanan lirik. Selama mati, notch tidak membaca apa yang diputar browser.

Limusic selalu menampilkan notch. Untuk pemutar lain, notch muncul kalau liriknya ditemukan. Kalau tidak, notch mengabarkan "Lirik tidak ditemukan" selama 6 detik lalu menghilang, supaya tidak mengganggu saat menonton video. Di jendela pengaturan, "Kalau lirik tidak ditemukan" bisa diganti supaya notch tampil terus atau tidak muncul sama sekali (`no_lyrics` di `config.toml`: `"brief"`, `"always"`, atau `"never"`). Kalau yang muncul "Layanan lirik tidak bisa dihubungi", periksa sambungan internet; Susur mencobanya lagi beberapa kali.

Notch menghilang saat lagu dijeda atau tidak ada pemutar yang terbuka, tetapi Susur tetap berjalan di latar belakang. Supaya notch tetap terlihat, nyalakan "Selalu tampil, juga saat tidak ada lagu" (`always_show = true` di `config.toml`).

Di `config.toml`, `players = ["firefox", "-vlc"]` berarti Firefox diikuti dan VLC tidak. Isian lama `player` masih dibaca: pemutar yang disebut di sana dinyalakan, tetapi yang lain juga diikuti.

## Sumber lirik

1. Database Limusic (hanya dibaca), kalau yang memutar Limusic. Termasuk romaji dan koreksi waktu per lagu.
2. File `.lrc` dengan nama yang sama di folder lagu, kalau pemutar lain memutar file di komputer ini.
3. Layanan lirik di internet, ditanya berurutan. Yang menyala secara bawaan hanya [LRCLIB](https://lrclib.net). LyricsPlus, Unison, Netease Cloud Music, QQ Music, dan Kugou bisa dinyalakan dan diurutkan di jendela pengaturan, atau lewat `sources` di `config.toml` (tanda `-` di depan berarti mati).

Judul, artis, album, dan durasi lagu dikirim ke layanan yang menyala, sampai salah satunya punya lirik. Hasilnya disimpan di `~/.cache/susur`.

Lagu tanpa tag dikenali dari nama filenya, misalnya `03 - Artis - Judul (Official Video).mp3`. Kalau artis atau durasinya tidak diketahui, lirik hanya dipakai kalau judulnya jelas milik satu artis. Siaran radio dan rekaman di atas satu jam tidak dicari.

### Penafian: lirik berasal dari pihak ketiga

Susur hanya menampilkan lirik, tidak menulis, memiliki, atau menyimpannya di server sendiri. Liriknya berasal dari layanan pihak ketiga di atas, dari Limusic, atau dari file `.lrc` Anda sendiri, dan haknya milik pemegang haknya masing-masing. Isi dan waktunya bisa salah, tidak lengkap, atau hilang sewaktu-waktu.

Susur tidak berafiliasi dengan layanan-layanan itu, dan masing-masing punya ketentuan sendiri. Lisensi MIT berlaku untuk kode Susur, bukan untuk liriknya.

## Romanisasi

Cara baca dalam huruf Latin tampil di bawah baris aktif, atau menggantikan tulisan aslinya kalau "Hanya romanisasi" dinyalakan. Kalau sumber liriknya tidak menyertakannya, `romaji.py` membuatnya di komputer Anda, tanpa internet:

| Bahasa | Hasil | Dibuat dengan |
|---|---|---|
| Jepang | romaji Hepburn: *yozora ni hoshi ga hikaru* | `pykakasi`, dari `susur-romaji` atau `pasang.sh` |
| Korea | Revised Romanization menurut bunyinya: *joahae* | sudah ada di Susur |
| Mandarin | pinyin bernada: *wǒ ài nǐ* | `pypinyin`, dari `susur-romaji` atau `pasang.sh` |

Lagu dianggap berbahasa Jepang kalau liriknya cukup banyak memakai kana; tanpa itu, aksara Han dibaca sebagai Mandarin, termasuk pada lagu Kanton. Hasilnya bisa keliru, terutama pada spasi, cara baca kanji, dan aksara Mandarin yang punya beberapa bacaan.

## Hapus

Tutup dulu Susur dengan ikon silang atau tombol "Keluar dari Susur" di jendela pengaturan.

Kalau dipasang lewat apt atau `.deb`:

```
sudo apt purge susur
```

Kalau `susur-romaji` terpasang, hapus dengan `sudo apt purge susur-romaji`. Dengan `apt remove susur`, file autostart-nya tertinggal di `/etc/xdg/autostart`, tetapi tidak menjalankan apa pun.

Kalau repositorinya pernah didaftarkan, hapus dengan:

```
sudo rm /etc/apt/sources.list.d/susur.list /etc/apt/keyrings/susur.gpg
```

Kalau dipasang dengan `pasang.sh`:

```
rm ~/.config/autostart/susur.desktop ~/.local/share/applications/susur.desktop
```

Kedua cara itu menyisakan pengaturan dan simpanan lirik di folder home. Untuk menghapusnya juga, termasuk `pykakasi` dari `pasang.sh`:

```
rm -rf ~/.local/share/susur ~/.config/susur ~/.cache/susur
```

## Tentang proyek ini

Susur awalnya proyek pribadi, dan dibuat dengan cara *vibe coding*: kodenya ditulis oleh AI (Claude) dari arahan dan percobaan saya. Susur baru dicoba di satu komputer, jadi wajar kalau ada bagian yang janggal. Yang sudah diuji: Limusic, Rhythmbox, VLC, Celluloid, dan Brave. Spotify dan Firefox belum, dan mengambil lirik dari Kugou belum pernah berhasil saat diuji.

Silakan disalin, diubah, atau ditulis ulang sesuka Anda, tanpa perlu minta izin. Lisensinya [MIT](LICENSE): cukup sertakan isi file lisensinya kalau kodenya dibagikan lagi. Paket `susur-romaji` memuat `pykakasi`, yang lisensinya GPL-3.0-or-later; kode sumbernya dilampirkan di halaman rilis.
