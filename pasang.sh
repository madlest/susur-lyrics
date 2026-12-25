#!/bin/bash
# Pasang Susur: autostart, entri menu, pykakasi, dan pypinyin. Aman dijalankan berulang kali,
# dan perlu dijalankan lagi kalau folder ini dipindah. Pengaturan yang ada tidak diubah.
#   ./pasang.sh --sudachi   juga memasang Sudachi, romaji yang lebih tepat (sekitar 115 MB)
set -eu
folder=$(dirname "$(readlink -f "$0")")
python=/usr/bin/python3
data=$HOME/.local/share/susur
lib=$data/lib

# dulu namanya lirik-notch
if [ -d "$HOME/.local/share/lirik-notch" ] && [ ! -e "$data" ]; then
    mv "$HOME/.local/share/lirik-notch" "$data"
fi

if ! "$python" -c 'import tomllib, gi, cairo; gi.require_version("Gtk", "3.0"); from gi.repository import Gtk' 2>/dev/null; then
    echo 'Butuh Python 3.11 ke atas dan GTK 3. Pasang dulu dengan:'
    echo '  sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-wnck-3.0 gir1.2-gtklayershell-0.1'
    exit 1
fi

if [ -d "$lib/pykakasi" ] && [ -d "$lib/pypinyin" ]; then
    echo 'pykakasi dan pypinyin sudah ada'
else
    mkdir -p "$lib"
    if command -v uv >/dev/null; then
        uv pip install --quiet --python "$python" --target "$lib" pykakasi pypinyin || gagal=1
    else
        "$python" -m pip install --quiet --target "$lib" pykakasi pypinyin || gagal=1
    fi
    if [ -n "${gagal:-}" ]; then
        echo 'pykakasi dan pypinyin gagal dipasang. Notch tetap jalan, tetapi romaji dan pinyin hanya ada kalau sumber liriknya punya.'
    fi
fi

if [ "${1:-}" = --sudachi ] && [ ! -d "$lib/sudachidict_small" ]; then
    if command -v uv >/dev/null; then
        uv pip install --quiet --python "$python" --target "$lib" sudachipy sudachidict-small || gagal_sudachi=1
    else
        "$python" -m pip install --quiet --target "$lib" sudachipy sudachidict-small || gagal_sudachi=1
    fi
    if [ -n "${gagal_sudachi:-}" ]; then
        echo 'Sudachi gagal dipasang. Romaji tetap dibuat dengan pykakasi.'
    fi
fi

tulis() {   # tulis FILE KETERANGAN_INGGRIS KETERANGAN PERINTAH BARIS_TAMBAHAN
    mkdir -p "$(dirname "$1")"
    printf '[Desktop Entry]\nType=Application\nName=Susur\nComment=%s\nComment[id]=%s\nIcon=%s\nExec=%s\n%s\n' \
        "$2" "$3" "$folder/ikon/susur.svg" "$4" "$5" > "$1"
    echo "ditulis: $1"
}
# yang sudah dimatikan di pengaturan Susur tetap mati
mati=
grep -qs '^Hidden=true' "$HOME/.config/autostart/susur.desktop" && mati=$'\nHidden=true'
tulis "$HOME/.config/autostart/susur.desktop" 'Appears when a song plays' \
    'Muncul saat lagu diputar' "$python \"$folder/susur.py\"" \
    "X-GNOME-Autostart-enabled=$([ -n "$mati" ] && echo false || echo true)$mati"
tulis "$HOME/.local/share/applications/susur.desktop" 'Synced lyrics on the edge of your screen' \
    'Buka pengaturan notch lirik' "$python \"$folder/susur.py\" --pengaturan" \
    'Categories=AudioVideo;Audio;'
# entri dari nama lama menunjuk ke file yang sudah tidak ada
rm -f "$HOME/.config/autostart/lirik-notch.desktop" "$HOME/.local/share/applications/lirik-notch.desktop"
