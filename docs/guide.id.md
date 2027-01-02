# Panduan Susur

[English](guide.md) · Bahasa Indonesia · [Kembali ke README](../README.id.md)

- [Pasang](#pasang)
- [Pakai](#pakai)
- [Pengaturan](#pengaturan)
- [Pemutar](#pemutar)
- [Sumber lirik](#sumber-lirik)
- [Romanisasi](#romanisasi)
- [Hapus](#hapus)
- [Privasi](#privasi)
- [Kebijakan tanda tangan kode](#kebijakan-tanda-tangan-kode)

## Pasang

Cara yang disarankan, lewat apt, ada di [README](../README.id.md#pasang). Versi baru lalu datang lewat `sudo apt upgrade`. Setelah diperbarui, tutup Susur dan buka lagi.

### Paket .deb

Unduh `susur_…_all.deb`, dan `susur-romaji_…_all.deb` atau `susur-sudachi_…_amd64.deb` kalau perlu, dari [halaman rilis](https://github.com/madlest/susur-lyrics/releases). Klik dua kali filenya, atau:

```
sudo apt install ./susur*.deb
```

Cara ini tidak diperbarui otomatis.

### Di Windows (percobaan)

Butuh Windows 10 versi 1809 ke atas, 64-bit. Jalankan `susur-…-setup.exe`. Tambahan untuk romaji dan pinyin ([perbandingannya](#romanisasi)) bisa dicentang di sana, lalu diunduh oleh pemasangnya. Tambahan itu juga bisa dipasang nanti dengan tombol "Unduh dan pasang" di halaman "Lirik". Tidak perlu izin administrator. Kalau SmartScreen memperingatkan, pilih "More info", lalu "Run anyway".

Bedanya dengan Linux:

- Susur mengikuti pemutar di kontrol media Windows, asalkan pemutar itu melaporkan posisi lagunya. VLC 3 tidak melapor ke sana, jadi belum bisa diikuti.
- File `.lrc` di sebelah lagu tidak dipakai; [folder lirik](#sumber-lirik) tetap bisa.
- Susur memperbarui dirinya dari GitHub saat tidak ada lagu yang diputar. Ini bisa dimatikan di halaman "Pembaruan". Versi sebelum 0.4.0 harus diperbarui sendiri sekali.

### Di Wayland (percobaan)

Notch menempel ke layar lewat *layer-shell*, yang didukung Cinnamon, KDE Plasma, Sway, dan Hyprland. Paketnya `gir1.2-gtklayershell-0.1`. Tanpa itu, misalnya di GNOME, Susur berjalan lewat XWayland. Cinnamon, KDE (KWin), Sway, dan GNOME (Mutter) sudah dicoba dalam sesi uji, belum dalam pemakaian sehari-hari.

Bedanya dengan X11:

- Warna tidak bisa diambil dari layar, dan notch tidak bisa ditarik ke monitor lain.
- Selain di Cinnamon, Ctrl tidak bisa dipakai dan notch tidak menipis saat disentuh kursor. Pakai "Atur posisi notch" di menu tray atau pengaturan.
- Di Cinnamon, Ctrl baru terbaca setelah mouse bergerak.

### Dari kode sumber

```
sudo apt install git python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-wnck-3.0 gir1.2-gtklayershell-0.1
git clone https://github.com/madlest/susur-lyrics.git
cd susur-lyrics
./pasang.sh
```

Di Arch, paketnya `python-gobject python-cairo gtk3 libwnck3 gtk-layer-shell`; di Fedora, `python3-gobject python3-cairo gtk3 libwnck3 gtk-layer-shell`. Keduanya belum diuji.

`pasang.sh` memasang autostart, entri menu, serta `pykakasi` dan `pypinyin` lewat `pip` atau `uv`. Jalankan lagi kalau foldernya dipindah. Tanpa memasang, jalankan `/usr/bin/python3 susur.py`. `./pemasang/buat-deb.sh` membuat paket `.deb` di folder `dist`.

Kalau beralih dari `pasang.sh` ke paket `.deb`, hapus dulu entri lamanya:

```
rm -f ~/.config/autostart/{susur,lirik-notch}.desktop ~/.local/share/applications/{susur,lirik-notch}.desktop
```

## Pakai

Setelah baru dipasang, Susur membuka jendela sambutan berisi panduan singkat dan pilihan yang disarankan. Jendela itu hanya muncul sekali; panduannya selalu ada di halaman "Panduan" di pengaturan dan di menu tray.

Klik biasa menembus notch. Untuk mengaturnya, tahan **Ctrl** dengan kursor di atas notch; bingkai dan tombolnya baru terlihat saat itu. Atau pilih "Atur posisi notch" di menu tray atau halaman "Posisi dan ukuran". Dengan cara kedua, notch tetap tampil sampai ikon centangnya diklik.

| Tindakan | Hasil |
|---|---|
| Tarik bagian tengah | geser notch; tarik menjauh untuk melepasnya, atau ke tepi layar untuk menempelkannya |
| Tarik tepinya | ubah ukuran |
| Gulir | ubah ukuran huruf |
| Tombol di kiri | lagu sebelumnya, jeda, lagu berikutnya |
| Ikon gear | buka pengaturan |
| Ikon dua panah | sembunyikan notch; klik pegangan kecil yang tersisa untuk memunculkannya |
| Ikon pin | selalu paling atas, atau hilang saat tertutup jendela lain |
| Ikon silang | keluar dari Susur |
| Ikon centang | selesai mengatur |

Pada notch yang kecil, sebagian ikon tidak muat; semuanya juga ada di pengaturan. Pengaturan bisa dibuka dari ikon tray atau menu aplikasi.

Supaya notch tidak menutupi film atau game, centang "Sembunyikan saat layar penuh" di menu tray, atau di pengaturan bagian "Posisi dan ukuran". Notch menghilang selama ada aplikasi layar penuh di layar yang sama, lalu muncul lagi sendiri. Di GNOME Wayland pilihan ini tidak ada.

Di atas, notch menutupi panel; di sisi lain ia menghindarinya. Supaya notch menempel tepat di batas layar di semua sisi, nyalakan "Tutupi panel" (di Windows "Tutupi taskbar") di pengaturan bagian "Posisi dan ukuran". Ukuran dan posisi diingat untuk tiap sisi. Pada notch yang pendek, judul lalu romaji tidak ditampilkan supaya liriknya muat.

### Lirik lengkap

Pilih "Lirik lengkap" di menu tray, atau tekan "Buka" di pengaturan bagian "Lagu ini". Jendelanya mengikuti baris yang dinyanyikan. Klik satu baris untuk melompat ke sana; ini hanya bisa kalau pemutarnya mengizinkan. "Salin lirik" menyalin seluruh liriknya.

Selama jeda panjang, tiga titik di notch terisi pelan-pelan sampai lirik berikutnya mulai. Kalau liriknya tidak menandai jeda, Susur memperkirakannya. Matikan lewat "Hitung mundur saat jeda panjang" di halaman "Lirik".

### Kalau liriknya salah

Pilih "Lirik salah?" di menu tray, atau buka halaman "Lagu ini" di pengaturan:

- **Ganti lirik:** tekan "Cari lirik", lalu pilih yang benar.
- **Pakai file `.lrc`** dari komputer Anda, untuk lagu yang liriknya tidak ada di mana pun. Isinya disalin, jadi filenya boleh dipindah; kalau filenya diubah, pilih lagi.
- **Geser waktu** per setengah detik. Geseran di halaman "Lirik" berlaku untuk semua lagu.
- **Jangan tampilkan lirik**, misalnya untuk musik instrumental.
- **Kembalikan ke otomatis** menghapus pilihan di atas.

Pilihan ini diingat untuk lagu itu dan didahulukan dari semua sumber lain.

## Pengaturan

Semuanya ada di jendela pengaturan, dan tersimpan di `~/.config/susur/config.toml`. File itu boleh diubah langsung; perubahannya segera dipakai. Daftar isiannya ada di `SETTINGS` dalam `kode/utama.py`.

Beberapa yang sering dicari:

- **Jumlah baris lirik** (halaman "Lirik"): dari satu baris sampai sebanyak yang muat.
- **Ukuran huruf judul** dan **tinggi panel judul** (halaman "Tampilan"): mengikuti ukuran huruf lirik sampai Anda mengubahnya.
- **Buka otomatis saat masuk ke komputer** (halaman "Tampilan"): matikan kalau Anda ingin membuka Susur sendiri. Di Windows ini juga bisa dipilih saat memasang.
- **Kelengkungan sudut** (halaman "Tampilan"): 0 untuk sudut siku.

Jendela pengaturan mengikuti tema terang atau gelap di sistem. Untuk memilih sendiri, pakai "Tema jendela pengaturan" di halaman "Tampilan".

Visualizer kecil di belakang lirik bisa dinyalakan di halaman "Tampilan" (di Linux lewat `parec` dari paket `pulseaudio-utils`; di Windows masih percobaan). Batangnya memakai warna lirik yang sudah dinyanyikan dan mengikuti semua suara yang keluar dari komputer, bukan mikrofon.

Halaman "Preset gaya" berisi gaya siap pakai dan tiga slot untuk gaya Anda sendiri. Gaya siap pakai tidak mengubah ukuran dan posisi notch. Preset Anda ikut menyimpan ukuran, yang dipakai kalau arah notch-nya sama.

## Pemutar

Notch mengikuti pemutar yang terakhir mulai. Aplikasi lain masuk ke daftar saat pertama kali memutar sesuatu.

**Kalau Susur mengambil dari aplikasi yang salah,** misalnya game, pilih "Jangan ikuti …" di menu tray selama aplikasi itu yang diikuti, atau matikan di pengaturan bagian "Pemutar yang diikuti". Aplikasi itu tetap diabaikan setelah Susur dibuka ulang, sampai Anda menyalakannya lagi di pengaturan. Selama mati, Susur tidak membaca apa yang diputarnya.

**Supaya liriknya tidak berpindah** saat aplikasi lain memutar sesuatu, centang "Kunci ke …" di menu tray, atau di pengaturan bagian "Pemutar yang diikuti". Selama dikunci, pemutar lain diabaikan, juga saat lagunya dijeda. Kuncinya lepas sendiri kalau pemutarnya ditutup atau Susur dibuka ulang. Tab di browser yang sama tidak bisa dibedakan, jadi putar musiknya di aplikasi musik atau browser terpisah.

Sudah diuji: Limusic, Spotify, Rhythmbox, VLC, Celluloid, Brave, dan Firefox.

**Browser** mati secara bawaan, karena judul yang diputar dikirim ke layanan lirik. Selama mati, Susur tidak membaca apa yang diputar browser.

**Kalau liriknya tidak ada,** notch mengabarkannya selama 6 detik lalu hilang, kecuali untuk Limusic. Ini bisa diubah di "Kalau lirik tidak ditemukan". Supaya notch tidak pernah hilang, nyalakan "Selalu tampil, juga saat tidak ada lagu".

Di `config.toml`, `players = ["firefox", "-vlc"]` berarti Firefox diikuti dan VLC tidak.

## Sumber lirik

Dicari berurutan:

1. Database Limusic, kalau yang memutar Limusic.
2. File `.lrc` dengan nama yang sama di sebelah lagunya.
3. Folder lirik Anda, kalau dipilih di halaman "Layanan lirik". Nama filenya `Artis - Judul.lrc`.
4. Layanan di internet. [LRCLIB](https://lrclib.net), LyricsPlus, Unison, Netease, QQ Music, dan Kugou, semuanya menyala secara bawaan. Masing-masing bisa dimatikan dan diurutkan. Kalau Anda sudah memakai Susur sebelum versi 0.5.1, pilihan lama Anda tidak diubah.

Kalau lagunya punya waktu per kata, warna liriknya mengikuti tiap kata yang dinyanyikan. Waktu itu hanya ada di Limusic dan LyricsPlus, jadi LyricsPlus, kalau menyala, ditanya lebih dulu daripada layanan lain. Ini bisa dimatikan lewat "Utamakan lirik per kata" di halaman "Layanan lirik".

Server lain yang kompatibel dengan LRCLIB bisa ditambahkan di halaman yang sama. Alamatnya harus `https`, kecuali server di komputer sendiri.

Lagu tanpa tag dikenali dari nama filenya, misalnya `03 - Artis - Judul.mp3`. Siaran radio, rekaman di atas satu jam, video tanpa tag artis, dan apa pun di browser yang tanpa nama artis atau kanal tidak dicari, supaya nama video pribadi tidak terkirim. Iklan di aplikasi Spotify, dan apa pun yang paling lama 30 detik di browser karena biasanya iklan, juga tidak dicari. Pratinjau yang jalan sendiri di beranda YouTube diabaikan kalau browsernya melaporkan alamat halamannya, seperti Firefox di Linux. Di jendela privat, Firefox menyembunyikan judulnya, jadi liriknya tidak bisa ditampilkan. Liriknya tetap bisa dicari dengan tombol di halaman "Lagu ini".

### Penafian

Susur hanya menampilkan lirik. Liriknya milik pemegang haknya masing-masing, dan bisa salah, tidak lengkap, atau hilang sewaktu-waktu. Susur tidak berafiliasi dengan layanan di atas. Lisensi MIT berlaku untuk kode Susur, bukan untuk liriknya.

## Romanisasi

Kalau sumber liriknya tidak menyertakan cara baca, Susur membuatnya di komputer Anda, tanpa internet:

| Bahasa | Hasil | Butuh |
|---|---|---|
| Jepang | romaji: *yozora ni hoshi ga hikaru* | `susur-romaji`, `susur-sudachi`, atau `pasang.sh` |
| Mandarin | pinyin: *wǒ ài nǐ* | `susur-romaji` atau `pasang.sh` |
| Korea | menurut bunyinya: *joahae* | tidak ada, sudah di Susur |

Untuk lagu Jepang, romaji dari Netease dipakai lebih dulu selama layanan itu menyala di halaman "Layanan lirik", karena biasanya lebih cocok dengan yang dinyanyikan. Salah satu paket di atas tetap dibutuhkan.

`susur-sudachi` adalah tambahan opsional untuk lagu Jepang. Kalau keduanya terpasang, Sudachi yang dipakai. Ini bisa dimatikan lewat "Pakai Sudachi untuk romaji" di halaman "Lirik", yang hanya muncul kalau Sudachi terpasang:

| | `susur-romaji` | `susur-sudachi` |
|---|---|---|
| Ketepatan | cukup; kanji dibaca per kata, dengan koreksi untuk kata yang sering muncul di lirik | lebih tepat; kanji dibaca dari seluruh kalimat, tetapi nama dan bacaan tak lazim masih bisa salah |
| Waktu per lagu | sekitar 1 detik | sekitar 0,2 detik |
| Memori selama itu | sekitar 140 MB | sekitar 80 MB |
| Unduhan (`.deb`) | 1,6 MB | 26 MB |
| Di disk | beberapa MB | 115 MB |
| Pinyin untuk Mandarin | ya | tidak |

Keduanya bekerja tanpa internet. Paket `.deb` Sudachi hanya untuk komputer 64-bit Intel/AMD. Dari kode sumber: `./pasang.sh --sudachi`.

Hasilnya bisa keliru, terutama pada spasi, kanji, dan aksara Mandarin yang punya beberapa bacaan. Lagu Kanton ikut dibaca sebagai Mandarin.

## Hapus

Keluar dari Susur dulu, lalu:

```
sudo apt purge susur susur-romaji susur-sudachi
sudo rm -f /etc/apt/sources.list.d/susur.list /etc/apt/keyrings/susur.gpg
```

Kalau dipasang dengan `pasang.sh`:

```
rm ~/.config/autostart/susur.desktop ~/.local/share/applications/susur.desktop
```

Untuk menghapus pengaturan dan simpanan lirik juga:

```
rm -rf ~/.local/share/susur ~/.config/susur ~/.cache/susur
```

Di Windows, hapus "Susur romaji" dan "Susur Sudachi", lalu "Susur" di daftar aplikasi terpasang. Pengaturannya tertinggal di folder `.config\susur` dan `.cache\susur`.

## Privasi

Susur tidak punya akun, iklan, analitik, atau server yang menerima data Anda. Susur hanya tersambung ke:

| Tersambung ke | Kapan | Yang dikirim |
|---|---|---|
| Layanan lirik yang menyala, termasuk server tambahan; bawaannya [LRCLIB](https://lrclib.net), LyricsPlus, Unison, Netease, QQ Music, dan Kugou | saat liriknya tidak ada di komputer ini, dan saat "Cari lirik" ditekan | judul, artis, album, dan durasi lagu, atau sebagian darinya; untuk lagu tanpa tag, nama filenya atau tebakan darinya |
| Netease, selama layanan itu menyala | saat lagu Jepang tidak punya romaji, juga kalau liriknya sudah ada di komputer ini | judul dan artis lagu, atau tebakan dari nama filenya |
| GitHub, hanya di versi Windows yang dipasang | saat memasang, kalau ada tambahan yang dicentang; saat tombol "Unduh dan pasang" ditekan; lalu tidak lama setelah Susur terbuka, dua kali sehari, dan saat tombol periksa ditekan | permintaan rilis terbaru dan unduhannya; tidak ada data tentang Anda atau musik Anda |

Layanan itu bisa melihat alamat IP Anda dan punya kebijakan privasi sendiri, termasuk [GitHub](https://docs.github.com/en/site-policy/privacy-policies/github-privacy-statement). Semuanya bisa dimatikan di pengaturan. Kalau ada browser yang tidak dikenali sebagai browser, matikan di "Pemutar yang diikuti".

Visualizer, kalau dinyalakan, membaca suara yang keluar dari komputer selama lirik tampil. Suaranya langsung diubah menjadi tinggi batang: tidak disimpan dan tidak dikirim.

Pengaturan, pilihan untuk tiap lagu, dan simpanan lirik tetap di komputer Anda, di `~/.config/susur` dan `~/.cache/susur`. Isinya menunjukkan lagu yang pernah Anda putar, dan boleh dihapus kapan saja. Untuk menghapus simpanan liriknya saja, tekan "Hapus" di pengaturan bagian "Simpanan lirik", di halaman "Layanan lirik".

## Kebijakan tanda tangan kode

Pemasang Windows **belum bertanda tangan digital**. File yang mengaku rilis Susur bertanda tangan bukan dari proyek ini.

- File resmi hanya diterbitkan di [halaman rilis](https://github.com/madlest/susur-lyrics/releases), dengan hash SHA-256 dari GitHub.
- Pemasang Windows dibuat oleh [GitHub Actions](../.github/workflows/windows.yml) dari kode sumber di repositori ini.
- Pengelola kode, peninjau, dan pemberi persetujuan rilis: [Madlest](https://github.com/madlest). Perubahan dari orang lain ditinjau dulu.
- Data yang dikirim Susur dijelaskan di bagian [Privasi](#privasi).

Repositori apt ditandatangani dengan kuncinya sendiri, yang diperiksa oleh apt.
