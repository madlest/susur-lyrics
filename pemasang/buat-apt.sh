#!/bin/bash
# Buat repositori apt dari file .deb: buat-apt.sh FOLDER_DEB FOLDER_HASIL
# Ditandatangani dengan kunci rahasia satu-satunya di GNUPGHOME. Dijalankan oleh .github/workflows/apt.yml
# setiap ada rilis; hasilnya disajikan di https://madlest.github.io/susur-lyrics
set -eu
umask 022
deb=$(readlink -f "$1") hasil=$(readlink -m "$2")
kunci=$(gpg --batch --list-secret-keys --with-colons | awk -F: '$1 == "fpr" { print $10; exit }')
[ -n "$kunci" ] || { echo 'kunci rahasia tidak ada' >&2; exit 1; }
[ ! -e "$hasil" ] || { echo "$hasil sudah ada" >&2; exit 1; }

mkdir -p "$hasil/pool"
for paket in susur_*_all susur-romaji_*_all susur-sudachi_*_amd64; do   # semua harus ada, supaya rilis yang kurang lengkap tidak menghapus salah satunya
    cp "$deb"/$paket.deb "$hasil/pool/"
done
cd "$hasil"
for cpu in amd64 arm64 armhf i386; do   # susur-sudachi hanya untuk amd64, yang lain sama untuk semuanya
    folder=dists/stable/main/binary-$cpu
    mkdir -p "$folder/by-hash/SHA256"
    apt-ftparchive --arch "$cpu" packages pool > "$folder/Packages"
    gzip -9nk "$folder/Packages"
    for f in "$folder"/Packages*; do    # supaya daftar lama di tembolok server tidak tertukar dengan yang baru
        cp "$f" "$folder/by-hash/SHA256/$(sha256sum "$f" | cut -d' ' -f1)"
    done
done
apt-ftparchive -o APT::FTPArchive::MD5=no -o APT::FTPArchive::SHA1=no -o APT::FTPArchive::SHA512=no \
    -o APT::FTPArchive::Release::Origin=Susur -o APT::FTPArchive::Release::Label=Susur \
    -o APT::FTPArchive::Release::Suite=stable -o APT::FTPArchive::Release::Codename=stable \
    -o APT::FTPArchive::Release::Components=main -o APT::FTPArchive::Release::Architectures='amd64 arm64 armhf i386' \
    -o APT::FTPArchive::Release::Acquire-By-Hash=yes release dists/stable > Release
mv Release dists/stable/
gpg --batch --yes -u "$kunci" --clearsign -o dists/stable/InRelease dists/stable/Release
gpg --batch --yes -u "$kunci" --armor --detach-sign -o dists/stable/Release.gpg dists/stable/Release
gpg --batch --export "$kunci" > susur.gpg
cat > index.html <<'HTML'
<!DOCTYPE html>
<meta charset="utf-8">
<meta http-equiv="refresh" content="0; url=https://github.com/madlest/susur-lyrics#install">
<title>Susur</title>
<a href="https://github.com/madlest/susur-lyrics#install">How to install Susur</a>
HTML
gpgv --keyring "$hasil/susur.gpg" dists/stable/InRelease
