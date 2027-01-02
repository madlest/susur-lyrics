<div align="center">

<img src="ikon/susur.svg" width="112" alt="">

# Susur

*Satu lagi penampil lirik di internet.*

[English](README.md) · Bahasa Indonesia

**Situs resmi Susur hanya [susur.madlest.my.id](https://susur.madlest.my.id).** Situs lain yang mengaku sebagai Susur bukan dari proyek ini.

<a href="https://github.com/madlest/susur-lyrics/releases"><img src="https://img.shields.io/github/v/release/madlest/susur-lyrics?label=versi&color=5b6bc0" alt="versi"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/lisensi-MIT-5b6bc0" alt="lisensi: MIT"></a>
<a href="https://trakteer.id/madlest"><img src="https://img.shields.io/badge/Trakteer-traktir%20saya-e50027?labelColor=b8001f&logo=data%3Aimage%2Fpng%3Bbase64%2CiVBORw0KGgoAAAANSUhEUgAAABEAAAAcCAQAAAAt%2BpyvAAABNUlEQVQoz3VTK3bDMBCc9fMR5ENERwgK6wGCy4z6XoAvUVpWFhRRg8CyoLIa1jzYXExToL%2Ba7IBdr%2BZp9iOD4uEGGlpajjETgRR6gqV1uqZ0AABQ4egjzAAVSksy%2Fg7jNA0tjRueCDnNJZDHRgjghBkrgF1IHOJJHwPZ8EoFYIYGANzSCQWgwpAS%2B3Tvt6y53DE2XMO33wf%2BXLXppX6LWmRfajcxhEIl9%2FC1Bh%2B7mjnJ1lPJF4ATr2hMPnAUcALN%2F60kjLQc8Wi3BQyXrtqXqr23vIAdLnLHJflMS0KmGdzYCFGFcWU7NEKy4bNm8D3OKNdyRbmEk8Qxrl1%2BDJwS6YTzg44K0lxPuq9GvnGSG6%2ByPaUAsuEs7bK4cMmvvYbTtDTitPxgbVsO9gbwBZTix2hhnKb8AQuJNSK%2BLBWUAAAAAElFTkSuQmCC" alt="Traktir saya di Trakteer"></a>

<img src="gambar/notch.gif" width="800" alt="Notch di atas desktop mewarnai lirik Jepang dan romajinya kata demi kata. Dengan Ctrl ia ditarik ke tepi kanan, ke bawah, lalu kembali ke atas, menghilang selama musik dijeda, dan memudar sehingga kotak centang di bawahnya bisa diklik. Lalu jendela lirik lengkap dibuka dari menu tray, dan klik pada satu baris melompat ke sana">

</div>

Lirik berjalan di tepi layar, mengikuti lagu yang sedang diputar. Notch-nya muncul saat musik mulai dan hilang saat dijeda. Notch memudar saat kursor berada di atasnya, dan klik menembus ke jendela di bawahnya.

Namanya dari kata *susur*, bergerak di sepanjang tepi, karena notch-nya bisa digeser menyusuri sisi layar mana pun.

- Bisa dipakai dengan [Limusic](https://github.com/SimoHypers/limusic), Spotify, Rhythmbox, VLC (hanya di Linux), Celluloid, dan pemutar lain yang mendukung MPRIS (Linux) atau kontrol media sistem (Windows)
- Bisa juga mengikuti browser, misalnya untuk YouTube Music, kalau dinyalakan
- Aplikasi yang tidak perlu diikuti, seperti game, bisa diabaikan dari menu tray
- Warna lirik mengikuti tiap kata yang dinyanyikan, untuk lagu yang punya waktu per kata
- Romaji, pinyin, dan romanisasi Korea di bawah lirik aslinya
- Gaya siap pakai, atau atur sendiri warna, huruf, dan ukurannya
- Jumlah baris lirik bisa diatur, sampai satu baris saja
- Jendela berisi lirik lengkap; klik satu baris untuk melompat ke sana, kalau pemutarnya mengizinkan
- Hitung mundur saat jeda panjang, dan visualizer kecil di belakang lirik kalau dinyalakan
- Lirik yang salah bisa diganti atau digeser waktunya untuk tiap lagu

**Berjalan di** Linux (dibuat dan diuji di Linux Mint; distro lain seharusnya bisa) dan Windows 10/11 (percobaan). Dukungan [Wayland](docs/guide.id.md#di-wayland-percobaan) masih percobaan.

<p align="center"><img src="gambar/gaya.png" alt="Sembilan dari gaya siap pakai"></p>

<p align="center"><img src="gambar/baris.png" alt="Notch yang sama dengan satu baris dan sudut bulat, dengan tiga baris, dan dengan lima baris, sudut siku, dan judul yang lebih besar"></p>

## Kritik, saran, dan dukungan

Kritik, saran, dan rekomendasi sekecil apa pun saya terima dengan senang hati di [Issues](https://github.com/madlest/susur-lyrics/issues).

Susur gratis dan akan selalu gratis. Kalau suka dan ingin mendukung, silakan traktir saya di [Trakteer](https://trakteer.id/madlest).

## Pasang

**Linux Mint 22 ke atas, Ubuntu 24.04, Debian 12, dan turunannya:**

```
sudo wget -qO /etc/apt/keyrings/susur.gpg https://madlest.github.io/susur-lyrics/susur.gpg
echo "deb [signed-by=/etc/apt/keyrings/susur.gpg] https://madlest.github.io/susur-lyrics stable main" | sudo tee /etc/apt/sources.list.d/susur.list
sudo apt update
sudo apt install susur susur-romaji
```

Lalu buka "Susur" dari menu aplikasi. Mulai login berikutnya, Susur terbuka sendiri; ini bisa dimatikan di jendela sambutan atau di pengaturan.

**Windows:** unduh `susur-…-setup.exe` dari [halaman rilis](https://github.com/madlest/susur-lyrics/releases). Tambahan untuk romaji bisa dicentang saat memasang. Pemasangnya belum bertanda tangan digital, jadi Windows mungkin memperingatkan.

**Fedora, Arch, dan lainnya:** pasang [dari kode sumber](docs/guide.id.md#dari-kode-sumber).

`susur-romaji` menambahkan romaji untuk lirik Jepang dan pinyin untuk lirik Mandarin. Romanisasi Korea sudah ada di Susur, jadi paket ini boleh dilewati kalau hanya itu yang dibutuhkan. Untuk romaji yang lebih tepat, tambahkan `susur-sudachi` (opsional, sekitar 115 MB di disk). Cara lain dan cara menghapusnya ada di [panduan](docs/guide.id.md#pasang).

## Pakai

<p align="center"><img src="gambar/atur.gif" width="560" alt="Selama Ctrl ditahan, huruf notch diperbesar, notch ditinggikan, dipindah ke tepi kanan, lalu dikembalikan ke atas"></p>

Tombol-tombol notch baru terlihat saat **Ctrl** ditahan. Tahan Ctrl dengan kursor di atas notch (di X11, Windows, dan Cinnamon Wayland), atau pilih "Atur posisi notch" di menu tray, lalu:

- tarik notch untuk memindahkannya ke sisi mana pun, atau tarik tepinya untuk mengubah ukuran
- gulir untuk mengubah ukuran huruf
- klik ikonnya untuk memutar, menjeda, menyembunyikan notch, atau membuka pengaturan

Liriknya salah? Pilih "Lirik salah?" di menu tray. Saat pertama kali dibuka, Susur menampilkan panduan singkat, yang bisa dibaca lagi di halaman "Panduan" di pengaturan. Selebihnya ada di [panduan lengkap](docs/guide.id.md#pakai).

<p align="center"><img src="gambar/jendela.id.png" alt="Jendela sambutan dan jendela pengaturan"></p>

## Privasi

Susur tidak punya akun, iklan, atau analitik. Untuk mencari lirik, judul, artis, album, dan durasi lagu dikirim ke layanan lirik yang menyala; bawaannya [LRCLIB](https://lrclib.net), LyricsPlus, Unison, Netease, QQ Music, dan Kugou, dan masing-masing bisa dimatikan. Browser tidak diikuti kecuali Anda menyalakannya. [Selengkapnya](docs/guide.id.md#privasi)

Liriknya berasal dari pihak ketiga, milik pemegang haknya masing-masing, dan bisa saja salah.

## Kebijakan tanda tangan kode

Pemasang Windows belum bertanda tangan digital. Pemasang itu dibuat oleh GitHub Actions dari repositori ini. File resmi hanya ada di [halaman rilis](https://github.com/madlest/susur-lyrics/releases) dan di repositori apt Susur. [Selengkapnya](docs/guide.id.md#kebijakan-tanda-tangan-kode)

## Tentang proyek ini

Penampil lirik sudah banyak, dan Susur memang tidak unik. Ini proyek pribadi yang dibuat dengan cara *vibe coding*: kodenya ditulis oleh AI (Claude) dari arahan dan percobaan saya, dan baru dicoba di beberapa komputer.

Silakan disalin, diubah, atau ditulis ulang. Lisensinya [MIT](LICENSE); paket `susur-romaji` memuat `pykakasi`, yang lisensinya GPL-3.0-or-later dan kode sumbernya dilampirkan di halaman rilis; `susur-sudachi` memuat Sudachi, yang lisensinya Apache-2.0.
