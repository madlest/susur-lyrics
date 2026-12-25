# Lirik Notch

Notch lirik berjalan untuk [Limusic](https://github.com/SimoHypers/limusic) di Linux Mint (Cinnamon, X11). Notch muncul saat lagu diputar, menampilkan lirik dan romaji mengikuti lagu, dan hilang saat lagu dijeda.

## Pasang

```
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-wnck-3.0
./pasang.sh
```

`pasang.sh` memasang autostart, entri "Lirik Notch" di menu aplikasi, dan `pykakasi` untuk romaji. Jalankan lagi kalau folder ini dipindah. Butuh Python 3.11 ke atas.

Untuk menjalankannya langsung: `/usr/bin/python3 lirik-notch.py`

## Pakai

Klik biasa menembus notch ke jendela di bawahnya. Tahan **Ctrl** dengan kursor di atas notch untuk mengaturnya:

| Tindakan | Hasil |
|---|---|
| Tarik tepi notch | ubah ukuran; tepi yang menempel ke layar tidak bisa ditarik |
| Tarik bagian tengah | geser notch di sepanjang sisi layar |
| Tarik bagian tengah menjauh dari sisi layar | lepaskan notch |
| Tarik notch sampai kursor di tepi layar | tempelkan ke sisi itu |
| Gulir | ubah ukuran huruf |
| Tombol di kiri | lagu sebelumnya, jeda, lagu berikutnya (lebar minimal 190) |
| Ikon gear | buka pengaturan |
| Ikon pin | selalu paling atas, atau hilang saat tertutup jendela lain |

Pengaturan juga bisa dibuka dari menu aplikasi, termasuk saat notch tidak terlihat.

Notch bisa menempel di sisi atas, bawah, kiri, atau kanan layar, atau bebas. Di atas ia menutupi panel; di sisi lain ia menghindari panel. Ukuran dan posisinya diingat untuk tiap sisi di `~/.config/lirik-notch/sisi.json`.

Pada notch yang pendek, judul lalu romaji otomatis tidak ditampilkan supaya baris lirik tetap muat.

## Pengaturan

Semua tersimpan di `~/.config/lirik-notch/config.toml` dan langsung dipakai begitu file disimpan. Nilai yang salah atau tidak ada diganti nilai bawaan. Daftar lengkapnya ada di `SETTINGS` dalam `lirik-notch.py`.

Jendela pengaturan punya tiga slot preset gaya. Preset menyimpan warna, huruf, ukuran notch, dan pilihan tampilan, tetapi tidak menyimpan posisi, sisi, pin, pemutar, dan geseran waktu. Ukuran notch hanya dipakai kalau arahnya sama, misalnya preset dari atas tidak mengubah ukuran notch di kanan. Isinya ada di `~/.config/lirik-notch/presets.json`.

## Sumber lirik

1. Database Limusic (hanya dibaca), termasuk romaji dan koreksi waktu per lagu.
2. [lrclib.net](https://lrclib.net) kalau Limusic tidak punya. Judul, artis, album, dan durasi lagu dikirim ke sana. Hasilnya disimpan di `~/.cache/conky-lirik`.

Romaji tampil di bawah baris aktif, atau menggantikan tulisan Jepang kalau "Hanya romaji" dinyalakan. Kalau lagu Jepang tidak punya romaji di Limusic, `romaji.py` membuatnya dengan `pykakasi`. Hasilnya bisa keliru, terutama pada spasi dan cara baca kanji.

## Hapus

```
rm ~/.config/autostart/lirik-notch.desktop ~/.local/share/applications/lirik-notch.desktop
rm -r ~/.local/share/lirik-notch ~/.config/lirik-notch
```
