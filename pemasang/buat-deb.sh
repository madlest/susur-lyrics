#!/bin/bash
# Buat paket .deb di dist/: susur, susur-romaji yang berisi pykakasi, dan susur-sudachi yang berisi Sudachi.
# Tidak butuh root, dan tidak memasang apa pun. Naikkan versi di bawah sebelum membuat rilis baru.
set -eu
umask 022
versi=0.5.3
versi_romaji=2.3.0-3        # versi pykakasi, lalu nomor paketnya
# tetap selama versi_romaji tetap, supaya nomor yang sama selalu berarti file yang sama
tanggal_romaji=1798190908
versi_sudachi=0.7.0-1       # versi SudachiPy, lalu nomor paketnya
tanggal_sudachi=1798207200
pembuat='Madlest <46026019+madlest@users.noreply.github.com>'
situs=https://github.com/madlest/susur-lyrics

folder=$(dirname "$(dirname "$(readlink -f "$0")")")
dist=$folder/dist
python=/usr/bin/python3
pypi=https://files.pythonhosted.org/packages
# tanggal file di dalam paket mengikuti commit terakhir, supaya hasilnya sama kalau dibuat ulang
SOURCE_DATE_EPOCH=${SOURCE_DATE_EPOCH:-$(git -C "$folder" log -1 --format=%ct)}
export SOURCE_DATE_EPOCH

mkdir -p "$dist/unduhan"
# disusun di luar folder proyek, karena drive NTFS tidak menyimpan izin file
kerja=$(mktemp -d)
trap 'rm -rf "$kerja"' EXIT

unduh() {   # unduh ALAMAT SHA256
    local file=$dist/unduhan/${1##*/}
    if [ ! -f "$file" ] || ! echo "$2  $file" | sha256sum --check --status; then
        curl -fsSL --retry 3 -o "$file.tmp" "$1"
        echo "$2  $file.tmp" | sha256sum --check --quiet
        mv "$file.tmp" "$file"
    fi
}

kontrol() {   # kontrol PAKET VERSI [ARSITEKTUR], sisa isian dari stdin
    mkdir -p "$kerja/$1/DEBIAN"
    {
        printf 'Package: %s\nVersion: %s\nArchitecture: %s\nMaintainer: %s\nHomepage: %s\n' \
            "$1" "$2" "${3:-all}" "$pembuat" "$situs"
        echo "Installed-Size: $(du -k --apparent-size -s --exclude=DEBIAN "$kerja/$1" | cut -f1)"
        cat
    } > "$kerja/$1/DEBIAN/control"
}

bungkus() {   # bungkus PAKET VERSI [ARSITEKTUR]
    (cd "$kerja/$1" && find . -path ./DEBIAN -prune -o -type f -printf '%P\0' | LC_ALL=C sort -z \
        | xargs -0 md5sum > DEBIAN/md5sums)
    chmod -R u=rwX,go=rX "$kerja/$1"
    dpkg-deb --root-owner-group -Zxz --build "$kerja/$1" "$dist/$1_$2_${3:-all}.deb"
}

# --- susur ---
a=$kerja/susur
install -Dm644 -t "$a/usr/share/susur" "$folder"/susur.py
install -Dm644 -t "$a/usr/share/susur/kode" "$folder"/kode/{utama,sumber,lagu,gaya,pemutar,pengaturan,sambutan,panduan,mulai,bahasa,romaji,suara,tray,lengkap}.py
install -Dm644 -t "$a/usr/share/doc/susur" "$folder"/README.md "$folder"/README.id.md
install -Dm644 -t "$a/usr/share/doc/susur/docs" "$folder"/docs/guide.md "$folder"/docs/guide.id.md
install -Dm644 -t "$a/usr/share/icons/hicolor/scalable/apps" "$folder"/ikon/susur.svg
install -Dm644 -t "$a/usr/share/icons/hicolor/symbolic/apps" "$folder"/ikon/susur-symbolic.svg
{
    printf 'Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/\n'
    printf 'Upstream-Name: Susur\nSource: %s\n\nFiles: *\n' "$situs"
    grep -m1 '^Copyright' "$folder/LICENSE" | sed -E 's/^Copyright (\(c\) )?/Copyright: /'
    printf 'License: Expat\n'
    sed '1,/^Copyright/d' "$folder/LICENSE" | sed '1{/^$/d}' | sed 's/^$/./; s/^/ /'
} > "$a/usr/share/doc/susur/copyright"

mkdir -p "$a/usr/bin" "$a/usr/share/applications" "$a/etc/xdg/autostart"
cat > "$a/usr/bin/susur" <<'EOF'
#!/bin/sh
# /usr/bin/python3, bukan python3 dari PATH: conda dan sejenisnya tidak punya GTK
exec /usr/bin/python3 "$(dirname "$(readlink -f "$0")")/../share/susur/susur.py" "$@"
EOF
chmod 755 "$a/usr/bin/susur"
cat > "$a/usr/share/applications/susur.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=Susur
Comment=Synced lyrics on the edge of your screen
Comment[id]=Buka pengaturan notch lirik
Icon=susur
Exec=susur --pengaturan
Categories=AudioVideo;Audio;
EOF
# TryExec: file di /etc tetap ada setelah "apt remove", dan tanpa programnya harus diabaikan
cat > "$a/etc/xdg/autostart/susur.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=Susur
Comment=Appears when a song plays
Comment[id]=Muncul saat lagu diputar
Icon=susur
TryExec=/usr/bin/susur
Exec=susur
X-GNOME-Autostart-enabled=true
EOF
kontrol susur "$versi" <<'EOF'
Section: sound
Priority: optional
Depends: python3 (>= 3.11), python3-gi, python3-gi-cairo, gir1.2-gtk-3.0, gir1.2-wnck-3.0
Recommends: gir1.2-gtklayershell-0.1, pulseaudio-utils
Suggests: susur-romaji, susur-sudachi, gir1.2-xapp-1.0
Description: synced lyrics that sit on the edge of the screen
 Susur is a small notch that shows the lyrics of the current song in time with
 the music. It can be attached to any side of the screen, and disappears when
 the music is paused. It follows any player that supports MPRIS.
 .
 It works on X11, and experimentally on Wayland. The interface is in English or Indonesian. Install
 susur-romaji to get romaji for Japanese lyrics and pinyin for Mandarin lyrics
 that come without them. Korean romanization is built in.
 .
 Lyrics come from third parties, such as LRCLIB, and belong to their owners.
EOF
echo /etc/xdg/autostart/susur.desktop > "$a/DEBIAN/conffiles"
bungkus susur "$versi"

# --- susur-romaji ---
export SOURCE_DATE_EPOCH=$tanggal_romaji
roda_pykakasi=$pypi/0f/e8/11644fe823e05c583b330e9fb81e3e8fc5d079036512a8300fc157be349d/pykakasi-2.3.0-py3-none-any.whl
roda_jaconv=$pypi/3b/da/9657d637bcacdbaf6a914ce504000da5639f9d945f8d3552a940f021d6c0/jaconv-0.5.0-py3-none-any.whl
unduh "$roda_pykakasi" 26d21b090048ff45c6a4d8e962426b7951767216008ec30358e8a9d74af77f29
unduh "$roda_jaconv" 2914114fe761ca49fc7089e25e6ad4a400c26f262ffce84e13b176916b71610a
# kode sumber pykakasi, untuk dilampirkan di rilis bersama susur-romaji (diminta GPL)
unduh "$pypi/ad/32/2a8e213fd744459a03864af7cf4c6142ee061fc915757c8152d147b16015/pykakasi-2.3.0.tar.gz" \
    fa052a8e63f59fb8d6569abbe719a8c9f9daf15ed27a67a56ab1705f0f67b0a1
cp "$dist/unduhan/pykakasi-2.3.0.tar.gz" "$dist/"

b=$kerja/susur-romaji
lib=$b/usr/share/susur/lib
dok=$b/usr/share/doc/susur-romaji
mkdir -p "$lib" "$dok"
for roda in "$roda_pykakasi" "$roda_jaconv"; do
    "$python" -I -m zipfile -e "$dist/unduhan/${roda##*/}" "$lib"
done
mv "$lib"/pykakasi-*.dist-info/COPYING "$dok/COPYING.pykakasi"
mv "$lib"/pykakasi-*.dist-info/AUTHORS "$dok/AUTHORS.pykakasi"
mv "$lib"/jaconv-*.dist-info/licenses/LICENSE "$dok/LICENSE.jaconv"
rm -r "$lib"/*.dist-info
cat > "$dok/copyright" <<EOF
This package contains two unmodified Python libraries from PyPI, used by Susur
to write romaji for Japanese lyrics.

pykakasi 2.3.0, in /usr/share/susur/lib/pykakasi
  License: GPL-3.0-or-later, see COPYING.pykakasi in this folder.
  Authors: see AUTHORS.pykakasi in this folder.
  Source:  pykakasi-2.3.0.tar.gz, attached to the same release as this package at
           $situs/releases
           and also at https://pypi.org/project/pykakasi/2.3.0/#files

jaconv 0.5.0, in /usr/share/susur/lib/jaconv
  License: MIT, see LICENSE.jaconv in this folder.
  Source:  https://pypi.org/project/jaconv/0.5.0/#files
EOF
# susur sengaja tidak masuk Depends: pemasang yang dibuka dengan klik dua kali menolak paket ini kalau
# susur belum terpasang, padahal urutan memasangnya tidak penting
kontrol susur-romaji "$versi_romaji" <<'EOF'
Section: sound
Priority: optional
Depends: python3-deprecated, python3-pypinyin
Enhances: susur
Description: romaji and pinyin for lyrics in Susur
 Lets Susur write romaji for Japanese lyrics and pinyin for Mandarin lyrics
 when the lyrics source does not provide them. Contains the pykakasi library
 (GPL-3.0-or-later) and the jaconv library (MIT). Does nothing without the susur package.
EOF
bungkus susur-romaji "$versi_romaji"

# --- susur-sudachi ---
export SOURCE_DATE_EPOCH=$tanggal_sudachi
roda_sudachi=$pypi/1d/2d/b2c2511b3627032e81ef1626d6bce4506efacc7b698ca0e70cf6b4345e86/sudachipy-0.7.0-cp310-abi3-manylinux_2_28_x86_64.whl
roda_kamus=$pypi/a7/e3/b6e1c3869ed6278cdae6bb237b886bac92531a9081d0877e08ebaa2423d4/sudachidict_small-20261015-py3-none-any.whl
unduh "$roda_sudachi" dfc90631aa2276d2165e1995bc94b56c9f5bc27b875f43fb7d67e4a3b7346d4f
unduh "$roda_kamus" 37e4b4c15e483d84dcdfe8fb05545c9dd8fcab806fd2146eaa8c2e804b31d403
c=$kerja/susur-sudachi
lib=$c/usr/share/susur/lib
dok=$c/usr/share/doc/susur-sudachi
mkdir -p "$lib" "$dok"
for roda in "$roda_sudachi" "$roda_kamus"; do
    "$python" -I -m zipfile -e "$dist/unduhan/${roda##*/}" "$lib"
done
mv "$lib"/sudachipy-*.dist-info/licenses/LICENSE "$dok/LICENSE.sudachipy"
mv "$lib"/sudachidict_small-*.dist-info/licenses/LICENSE-2.0.txt "$dok/LICENSE.sudachidict"
cp "$lib"/sudachidict_small-*.dist-info/METADATA "$dok/README.sudachidict"
rm -r "$lib"/*.dist-info
cat > "$dok/copyright" <<EOF
This package contains two unmodified Python libraries from PyPI, used by Susur
to write romaji for Japanese lyrics. Both are by Works Applications Co., Ltd.

SudachiPy 0.7.0, in /usr/share/susur/lib/sudachipy
  License: Apache-2.0, see LICENSE.sudachipy in this folder.
  Source:  https://pypi.org/project/SudachiPy/0.7.0/#files

SudachiDict small 20261015, in /usr/share/susur/lib/sudachidict_small
  License: Apache-2.0, see LICENSE.sudachidict in this folder. It includes data
           from UniDic; see README.sudachidict for its notices.
  Source:  https://pypi.org/project/SudachiDict-small/20261015/#files
EOF
kontrol susur-sudachi "$versi_sudachi" amd64 <<'EOF'
Section: sound
Priority: optional
Depends: python3 (>= 3.10), libc6 (>= 2.28)
Enhances: susur
Description: more accurate romaji for lyrics in Susur
 Optional add-on that reads Japanese lyrics with the Sudachi analyzer, which
 picks kanji readings from the whole sentence. It replaces the reader from
 susur-romaji for Japanese; pinyin for Mandarin still needs susur-romaji.
 Takes about 115 MB of disk space. Needs a Susur version newer than 0.4.0.
EOF
bungkus susur-sudachi "$versi_sudachi" amd64
