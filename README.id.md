# Susur

[English](README.md)

Lirik berjalan yang menempel di tepi layar, untuk Linux Mint (Cinnamon, X11). Bentuknya notch kecil yang bisa digeser menyusuri tepi ke sisi mana pun. Notch muncul saat lagu diputar, menampilkan lirik dan romaji mengikuti lagu, dan hilang saat lagu dijeda. Bisa dipakai dengan [Limusic](https://github.com/SimoHypers/limusic), Rhythmbox, VLC, Celluloid, dan pemutar lain yang mendukung MPRIS, misalnya Spotify.

## Pasang

```
sudo apt install git python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-wnck-3.0
git clone https://github.com/madlest/susur-lyrics.git
cd susur-lyrics
./pasang.sh
```

`pasang.sh` memasang autostart, entri "Susur" di menu aplikasi, dan `pykakasi` untuk romaji. Memasang `pykakasi` butuh `pip` atau `uv`; tanpa itu Susur tetap jalan, tetapi romaji hanya ada kalau sumber liriknya punya. Jalankan lagi kalau folder ini dipindah. Butuh Python 3.11 ke atas.

Dulu namanya Lirik Notch. Pengaturan, preset, dan simpanan lirik dari versi itu dipindahkan sendiri saat Susur pertama dijalankan; jalankan `./pasang.sh` sekali lagi supaya entri menu dan autostart ikut berganti.

Untuk menjalankannya langsung: `/usr/bin/python3 susur.py`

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
| Ikon silang | tutup notch; buka lagi dari menu aplikasi |
| Ikon pin | selalu paling atas, atau hilang saat tertutup jendela lain |

Pengaturan juga bisa dibuka dari menu aplikasi, termasuk saat notch tidak terlihat. Di sana juga ada saklar sembunyi dan tombol tutup, untuk notch yang terlalu kecil untuk memuat ikonnya.

Notch bisa menempel di sisi atas, bawah, kiri, atau kanan layar, atau bebas. Di atas ia menutupi panel; di sisi lain ia menghindari panel. Ukuran dan posisinya diingat untuk tiap sisi di `~/.config/susur/sisi.json`. Di kiri dan kanan, ukuran yang lebih pendek dari 60 piksel tidak diingat.

Pada notch yang pendek, judul lalu romaji otomatis tidak ditampilkan supaya baris lirik tetap muat.

## Pengaturan

Semua tersimpan di `~/.config/susur/config.toml` dan langsung dipakai begitu file disimpan. Nilai yang salah atau tidak ada diganti nilai bawaan. Daftar lengkapnya ada di `SETTINGS` dalam `susur.py`.

Jendela pengaturan punya tiga slot preset gaya. Preset menyimpan warna, huruf, ukuran notch, dan pilihan tampilan, tetapi tidak menyimpan posisi, sisi, pin, pemutar, layanan lirik, dan geseran waktu. Ukuran notch hanya dipakai kalau arahnya sama, misalnya preset dari atas tidak mengubah ukuran notch di kanan. Isinya ada di `~/.config/susur/presets.json`.

## Pemutar

Notch mengikuti pemutar yang sedang memutar lagu. Kalau ada beberapa, yang diikuti adalah yang terakhir mulai. Tiap pemutar bisa dimatikan di jendela pengaturan; pemutar yang belum ada di daftar muncul di sana selama ia berjalan.

Browser mati secara bawaan, karena judul yang diputar dikirim ke layanan lirik. Selama mati, notch tidak membaca apa yang diputar browser.

Limusic selalu menampilkan notch. Untuk pemutar lain, notch hanya muncul kalau liriknya ditemukan, supaya tidak mengganggu saat menonton video.

Di `config.toml`, `players = ["firefox", "-vlc"]` berarti Firefox diikuti dan VLC tidak. Isian lama `player` masih dibaca: pemutar yang disebut di sana dinyalakan, tetapi yang lain juga diikuti.

## Sumber lirik

1. Database Limusic (hanya dibaca), kalau yang memutar Limusic. Termasuk romaji dan koreksi waktu per lagu.
2. File `.lrc` dengan nama yang sama di folder lagu, kalau pemutar lain memutar file di komputer ini.
3. Layanan lirik di internet, ditanya berurutan. Yang menyala secara bawaan hanya [LRCLIB](https://lrclib.net). LyricsPlus, Unison, Netease Cloud Music, QQ Music, dan Kugou bisa dinyalakan dan diurutkan di jendela pengaturan, atau lewat `sources` di `config.toml` (tanda `-` di depan berarti mati).

Judul, artis, album, dan durasi lagu dikirim ke layanan yang menyala, sampai salah satunya punya lirik. Hasilnya disimpan di `~/.cache/susur`.

Lagu tanpa tag dikenali dari nama filenya, misalnya `03 - Artis - Judul (Official Video).mp3`. Kalau artis atau durasinya tidak diketahui, lirik hanya dipakai kalau judulnya jelas milik satu artis. Siaran radio dan rekaman di atas satu jam tidak dicari.

Romaji tampil di bawah baris aktif, atau menggantikan tulisan Jepang kalau "Hanya romaji" dinyalakan. Kalau lirik Jepang dari sumber mana pun tidak punya romaji, `romaji.py` membuatnya dengan `pykakasi`. Hasilnya bisa keliru, terutama pada spasi dan cara baca kanji.

## Hapus

Tutup dulu Susur dengan ikon silang atau tombol "Tutup notch", lalu jalankan:

```
rm ~/.config/autostart/susur.desktop ~/.local/share/applications/susur.desktop
rm -r ~/.local/share/susur ~/.config/susur ~/.cache/susur
```

## Tentang proyek ini

Susur awalnya proyek pribadi, dan dibuat dengan cara *vibe coding*: kodenya ditulis oleh AI (Claude) dari arahan dan percobaan saya. Susur baru dicoba di satu komputer, jadi wajar kalau ada bagian yang janggal. Yang sudah diuji: Limusic, Rhythmbox, VLC, Celluloid, dan Brave. Spotify dan Firefox belum, dan mengambil lirik dari Kugou belum pernah berhasil saat diuji.

Silakan disalin, diubah, atau ditulis ulang sesuka Anda, tanpa perlu minta izin. Lisensinya [MIT](LICENSE): cukup sertakan isi file lisensinya kalau kodenya dibagikan lagi.
