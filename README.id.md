<div align="center">

<img src="ikon/susur.svg" width="112" alt="">

# Susur

*Satu lagi penampil lirik di internet.*

[English](README.md) · Bahasa Indonesia

<a href="https://github.com/madlest/susur-lyrics/releases"><img src="https://img.shields.io/github/v/release/madlest/susur-lyrics?label=versi&color=5b6bc0" alt="versi"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/lisensi-MIT-5b6bc0" alt="lisensi: MIT"></a>
<a href="https://trakteer.id/madlest"><img src="https://img.shields.io/badge/Trakteer-traktir%20saya-e50027?labelColor=b8001f&logo=data%3Aimage%2Fpng%3Bbase64%2CiVBORw0KGgoAAAANSUhEUgAAABEAAAAcCAQAAAAt%2BpyvAAABNUlEQVQoz3VTK3bDMBCc9fMR5ENERwgK6wGCy4z6XoAvUVpWFhRRg8CyoLIa1jzYXExToL%2Ba7IBdr%2BZp9iOD4uEGGlpajjETgRR6gqV1uqZ0AABQ4egjzAAVSksy%2Fg7jNA0tjRueCDnNJZDHRgjghBkrgF1IHOJJHwPZ8EoFYIYGANzSCQWgwpAS%2B3Tvt6y53DE2XMO33wf%2BXLXppX6LWmRfajcxhEIl9%2FC1Bh%2B7mjnJ1lPJF4ATr2hMPnAUcALN%2F60kjLQc8Wi3BQyXrtqXqr23vIAdLnLHJflMS0KmGdzYCFGFcWU7NEKy4bNm8D3OKNdyRbmEk8Qxrl1%2BDJwS6YTzg44K0lxPuq9GvnGSG6%2ByPaUAsuEs7bK4cMmvvYbTtDTitPxgbVsO9gbwBZTix2hhnKb8AQuJNSK%2BLBWUAAAAAElFTkSuQmCC" alt="Traktir saya di Trakteer"></a>

<img src="gambar/notch.gif" width="640" alt="Notch menampilkan lirik Jepang dengan romaji, bergerak mengikuti lagu">

</div>

**Berjalan di Linux** dengan desktop bersesi X11, **dan di Windows 10 dan 11** ([masih percobaan](#di-windows-percobaan)). Susur dibuat dan diuji di Linux Mint (Cinnamon); distro lain seharusnya bisa juga, tetapi belum diuji. Wayland belum didukung.

Lirik berjalan yang menempel di tepi layar. Bentuknya notch kecil yang bisa digeser menyusuri tepi ke sisi mana pun. Notch muncul saat lagu diputar, menampilkan lirik dan cara bacanya dalam huruf Latin (romaji, romanisasi Korea, dan pinyin) mengikuti lagu, dan hilang saat lagu dijeda. Bisa dipakai dengan [Limusic](https://github.com/SimoHypers/limusic), Rhythmbox, VLC, Celluloid, dan pemutar lain yang mendukung MPRIS, misalnya Spotify. Di Windows, Susur mengikuti pemutar yang muncul di kontrol media Windows.

Penampil lirik sudah banyak, dan Susur memang tidak unik. Banyak pemutar menampilkan lirik berjalan sendiri, dan proyek seperti [Pear Desktop](https://github.com/pear-devs/pear-desktop) dan [Spicy Lyrics](https://github.com/Spikerko/spicy-lyrics) sudah melakukannya dengan baik. Yang ini kebetulan saja menempel di tepi layar.

## Kritik dan saran

Ada yang janggal, kurang, atau bisa dibuat lebih baik? Ceritakan di [Issues](https://github.com/madlest/susur-lyrics/issues). Kritik, saran, dan rekomendasi sekecil apa pun saya terima dengan senang hati, dalam bahasa Indonesia atau Inggris.

## Pasang

Di Linux butuh sesi X11, GTK 3, dan Python 3.11 ke atas. Repositori apt dan paket `.deb` untuk Linux Mint 22 ke atas dan distro lain turunan Debian atau Ubuntu, misalnya Debian 12 dan Ubuntu 24.04. Di Fedora, Arch, dan lainnya, pasang [dari kode sumber](#dari-kode-sumber). Untuk Windows, lihat [Di Windows](#di-windows-percobaan).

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

Pemasangnya tidak bertanda tangan digital, jadi Windows SmartScreen mungkin memperingatkan. Pilih "More info", lalu "Run anyway". Lihat [kebijakan tanda tangan kode](#kebijakan-tanda-tangan-kode).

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

Perintah pertama untuk distro yang memakai apt. Di distro lain, pasang paket yang setara: `python-gobject python-cairo gtk3 libwnck3` di Arch, atau `python3-gobject python3-cairo gtk3 libwnck3` di Fedora. Ini belum diuji; kalau ada yang kurang, kabari lewat [Issues](https://github.com/madlest/susur-lyrics/issues).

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

Susur juga punya ikon di tray. Klik untuk membuka pengaturan, atau klik kanan untuk memperbaiki lirik yang salah, menyembunyikan notch, atau keluar. Ikon ini bisa dimatikan di bagian "Tampilan" di jendela pengaturan.

Notch bisa menempel di sisi atas, bawah, kiri, atau kanan layar, atau bebas. Di atas ia menutupi panel; di sisi lain ia menghindari panel. Ukuran dan posisinya diingat untuk tiap sisi di `~/.config/susur/sisi.json`. Di kiri dan kanan, ukuran yang lebih pendek dari 60 piksel tidak diingat.

Judul yang terlalu panjang bergeser pelan bolak-balik. Untuk menghentikannya, matikan "Judul dan baris panjang bergeser" di jendela pengaturan.

Pada notch yang pendek, judul lalu romaji otomatis tidak ditampilkan supaya baris lirik tetap muat.

### Kalau liriknya salah

Buka halaman "Lagu ini" di jendela pengaturan, atau pilih "Lirik salah?" di menu tray. Halaman ini berlaku untuk lagu yang sedang diputar:

- **Ganti lirik.** Tekan "Cari lirik" untuk melihat lirik lain dari layanan yang menyala, lalu pilih yang benar. Pencarian ini hanya berjalan saat tombolnya ditekan.
- **Geser waktu** sebanyak setengah detik setiap kali ditekan, kalau liriknya telat atau mendahului lagu. Geseran di halaman "Lirik" berlaku untuk semua lagu, dan keduanya dijumlahkan.
- **Jangan tampilkan lirik** untuk lagu itu, misalnya untuk musik instrumental.
- **Kembalikan ke otomatis** menghapus semua pilihan di atas.

Pilihan Anda diingat untuk lagu itu di semua pemutar, dan didahulukan dari semua sumber lain, termasuk Limusic dan file `.lrc`. Isinya ada di `~/.config/susur/lagu.json`.

## Pengaturan

Semua tersimpan di `~/.config/susur/config.toml` dan langsung dipakai begitu file disimpan. Nilai yang salah atau tidak ada diganti nilai bawaan. Daftar lengkapnya ada di `SETTINGS` dalam `susur.py`.

Bahasa tampilan mengikuti bahasa sistem: Indonesia kalau sistemnya berbahasa Indonesia, selain itu Inggris. Untuk memilih sendiri, pakai "Bahasa" ("Language") di jendela pengaturan, atau isi `language` dengan `"id"`, `"en"`, atau `"auto"` di `config.toml`. Terjemahannya ada di `bahasa.py`.

Lirik dan judul bisa rata kiri, tengah, atau kanan, dan judul bisa memakai huruf yang berbeda dari liriknya.

Halaman "Preset gaya" berisi gaya siap pakai yang bisa dijadikan titik awal. Gaya itu mengganti warna, huruf, jarak, dan perataan, tetapi tidak mengubah ukuran dan posisi notch. Daftarnya ada di `gaya.py`.

<p align="center"><img src="gambar/gaya.png" alt="Sembilan dari gaya siap pakai"></p>

Di bawahnya ada tiga slot untuk preset Anda sendiri. Preset menyimpan warna, huruf, ukuran notch, dan pilihan tampilan, tetapi tidak menyimpan posisi, sisi, pin, pemutar, layanan lirik, bahasa, dan geseran waktu. Ukuran notch hanya dipakai kalau arahnya sama, misalnya preset dari atas tidak mengubah ukuran notch di kanan. Isinya ada di `~/.config/susur/presets.json`.

## Pemutar

Notch mengikuti pemutar yang sedang memutar lagu. Kalau ada beberapa, yang diikuti adalah yang terakhir mulai. Tiap pemutar bisa dimatikan di jendela pengaturan. Aplikasi lain yang melapor ke kontrol media sistem (MPRIS di Linux) masuk ke daftar saat pertama kali berjalan, dan tetap di sana sampai Anda menghapusnya.

Browser mati secara bawaan, karena judul yang diputar dikirim ke layanan lirik. Selama mati, notch tidak membaca apa yang diputar browser. Browser dikenali dari mesinnya (Chromium atau Firefox) atau karena terdaftar sebagai browser di sistem, jadi yang jarang dipakai pun ikut dikenali.

Limusic selalu menampilkan notch. Untuk pemutar lain, notch muncul kalau liriknya ditemukan. Kalau tidak, notch mengabarkan "Lirik tidak ditemukan" selama 6 detik lalu menghilang, supaya tidak mengganggu saat menonton video. Di jendela pengaturan, "Kalau lirik tidak ditemukan" bisa diganti supaya notch tampil terus atau tidak muncul sama sekali (`no_lyrics` di `config.toml`: `"brief"`, `"always"`, atau `"never"`). Kalau yang muncul "Layanan lirik tidak bisa dihubungi", periksa sambungan internet; Susur mencobanya lagi beberapa kali.

Notch menghilang saat lagu dijeda atau tidak ada pemutar yang terbuka, tetapi Susur tetap berjalan di latar belakang. Supaya notch tetap terlihat, nyalakan "Selalu tampil, juga saat tidak ada lagu" (`always_show = true` di `config.toml`).

Di `config.toml`, `players = ["firefox", "-vlc"]` berarti Firefox diikuti dan VLC tidak. Isian lama `player` masih dibaca: pemutar yang disebut di sana dinyalakan, tetapi yang lain juga diikuti.

## Sumber lirik

1. Database Limusic (hanya dibaca), kalau yang memutar Limusic. Termasuk romaji dan koreksi waktu per lagu.
2. File `.lrc` dengan nama yang sama di folder lagu, kalau pemutar lain memutar file di komputer ini.
3. Folder lirik Anda sendiri, kalau dipilih di bagian "Layanan lirik" di jendela pengaturan (`lyrics_folder` di `config.toml`). Beri nama filenya `Artis - Judul.lrc`; folder di dalamnya ikut dicari. Ini berlaku untuk semua pemutar, juga di Windows.
4. Layanan lirik di internet, ditanya berurutan. Yang menyala secara bawaan hanya [LRCLIB](https://lrclib.net). LyricsPlus, Unison, Netease Cloud Music, QQ Music, dan Kugou bisa dinyalakan dan diurutkan di jendela pengaturan, atau lewat `sources` di `config.toml` (tanda `-` di depan berarti mati).

Server yang kompatibel dengan LRCLIB, misalnya yang Anda jalankan sendiri, bisa ditambahkan di bagian "Tambah server lirik". Alamatnya harus `https`, kecuali servernya ada di komputer yang sama. Di `config.toml`, tulis alamatnya di `sources`.

Judul, artis, album, dan durasi lagu dikirim ke layanan yang menyala, sampai salah satunya punya lirik. Hasilnya disimpan di `~/.cache/susur`.

Lagu tanpa tag dikenali dari nama filenya, misalnya `03 - Artis - Judul (Official Video).mp3`. Kalau artis atau durasinya tidak diketahui, lirik hanya dipakai kalau judulnya jelas milik satu artis. Siaran radio, rekaman di atas satu jam, dan video tanpa tag artis tidak dicari, jadi nama file video pribadi tidak ikut terkirim. File `.lrc` di sebelah videonya tetap dipakai, dan liriknya tetap bisa dicari dengan menekan tombol di halaman "Lagu ini".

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

## Privasi

Susur tidak punya akun, iklan, atau analitik, dan proyek ini tidak punya server yang menerima data Anda. Susur hanya tersambung ke internet untuk ini:

| Tersambung ke | Kapan | Yang dikirim |
|---|---|---|
| Layanan lirik yang Anda nyalakan, termasuk server yang Anda tambahkan; bawaannya hanya [LRCLIB](https://lrclib.net) | saat ada lagu yang liriknya tidak ada di Limusic, file `.lrc`, atau simpanan, dan saat tombol "Cari lirik" ditekan | judul, artis, album, dan durasi lagu, atau sebagian darinya; untuk lagu tanpa tag, nama filenya, atau judul dan artis yang ditebak darinya. Video tanpa tag artis tidak ikut, kecuali Anda menekan "Cari lirik" untuk video itu |
| GitHub, hanya di versi Windows yang dipasang | tidak lama setelah Susur terbuka lalu dua kali sehari, dan saat tombol periksa ditekan | permintaan rilis terbaru, dan unduhan versi baru; tidak ada data tentang Anda atau musik Anda |

Seperti sambungan internet lainnya, layanan-layanan itu bisa melihat alamat IP Anda, dan masing-masing punya kebijakan privasi sendiri. Untuk GitHub, lihat [Pernyataan Privasi GitHub](https://docs.github.com/en/site-policy/privacy-policies/github-privacy-statement). Di Linux, pembaruan datang lewat apt, bukan dari Susur sendiri.

Tiap layanan lirik bisa dimatikan di bagian "Layanan lirik", dan pembaruan otomatis di bagian "Pembaruan", di jendela pengaturan. Browser tidak diikuti kecuali Anda menyalakannya. Kalau ada browser yang tidak dikenali, matikan di bagian "Pemutar yang diikuti".

Pengaturan, daftar pemutar, pilihan untuk tiap lagu, dan simpanan lirik tetap di komputer Anda, di `~/.config/susur` dan `~/.cache/susur`. Simpanan itu dan `lagu.json` menunjukkan lagu yang pernah Anda putar, dan boleh dihapus kapan saja. Menghapus `lagu.json` berarti menghapus pilihan lirik Anda.

## Kebijakan tanda tangan kode

Pemasang Windows **belum bertanda tangan digital**. File yang mengaku rilis Susur bertanda tangan bukan dari proyek ini.

- File resmi hanya diterbitkan di [halaman rilis](https://github.com/madlest/susur-lyrics/releases) repositori ini. GitHub mencantumkan hash SHA-256 tiap file di sana.
- Pemasang Windows dibuat oleh [GitHub Actions](.github/workflows/windows.yml) dari kode sumber di repositori ini.
- Pengelola kode, peninjau, dan pemberi persetujuan rilis: [Madlest](https://github.com/madlest). Perubahan dari orang lain ditinjau dulu sebelum digabungkan.
- Data yang dikirim Susur lewat internet dijelaskan di bagian [Privasi](#privasi).

Paket `.deb` dari repositori apt terpisah dari ini: repositorinya ditandatangani dengan kuncinya sendiri, dan apt yang memeriksanya.

## Tentang proyek ini

Susur awalnya proyek pribadi, dan dibuat dengan cara *vibe coding*: kodenya ditulis oleh AI (Claude) dari arahan dan percobaan saya. Susur baru dicoba di satu komputer, jadi wajar kalau ada bagian yang janggal. Yang sudah diuji: Limusic, Rhythmbox, VLC, Celluloid, dan Brave. Spotify dan Firefox belum, dan mengambil lirik dari Kugou belum pernah berhasil saat diuji.

Silakan disalin, diubah, atau ditulis ulang sesuka Anda, tanpa perlu minta izin. Lisensinya [MIT](LICENSE): cukup sertakan isi file lisensinya kalau kodenya dibagikan lagi. Paket `susur-romaji` memuat `pykakasi`, yang lisensinya GPL-3.0-or-later; kode sumbernya dilampirkan di halaman rilis.
