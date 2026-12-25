<div align="center">

<img src="ikon/susur.svg" width="112" alt="">

# Susur

*Yet another lyrics viewer on the internet.*

English · [Bahasa Indonesia](README.id.md)

<a href="https://github.com/madlest/susur-lyrics/releases"><img src="https://img.shields.io/github/v/release/madlest/susur-lyrics?label=version&color=5b6bc0" alt="version"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-5b6bc0" alt="license: MIT"></a>
<a href="https://trakteer.id/madlest"><img src="https://img.shields.io/badge/Trakteer-buy%20me%20a%20treat-e50027?labelColor=b8001f&logo=data%3Aimage%2Fpng%3Bbase64%2CiVBORw0KGgoAAAANSUhEUgAAABEAAAAcCAQAAAAt%2BpyvAAABNUlEQVQoz3VTK3bDMBCc9fMR5ENERwgK6wGCy4z6XoAvUVpWFhRRg8CyoLIa1jzYXExToL%2Ba7IBdr%2BZp9iOD4uEGGlpajjETgRR6gqV1uqZ0AABQ4egjzAAVSksy%2Fg7jNA0tjRueCDnNJZDHRgjghBkrgF1IHOJJHwPZ8EoFYIYGANzSCQWgwpAS%2B3Tvt6y53DE2XMO33wf%2BXLXppX6LWmRfajcxhEIl9%2FC1Bh%2B7mjnJ1lPJF4ATr2hMPnAUcALN%2F60kjLQc8Wi3BQyXrtqXqr23vIAdLnLHJflMS0KmGdzYCFGFcWU7NEKy4bNm8D3OKNdyRbmEk8Qxrl1%2BDJwS6YTzg44K0lxPuq9GvnGSG6%2ByPaUAsuEs7bK4cMmvvYbTtDTitPxgbVsO9gbwBZTix2hhnKb8AQuJNSK%2BLBWUAAAAAElFTkSuQmCC" alt="Buy me a treat on Trakteer"></a>

<img src="gambar/notch.gif" width="640" alt="The notch showing Japanese lyrics with romaji, moving in time with the song">

</div>

**Runs on Linux** desktops with an X11 session, **and on Windows 10 and 11** ([experimental](#on-windows-experimental)). It is made and tested on Linux Mint (Cinnamon); other distributions should work too, but have not been tested. Wayland is not supported.

Synced lyrics that sit on the edge of your screen. Susur is a small notch that you can slide along the screen edge to any side. It appears when a song plays, shows the lyrics and their reading in Latin letters (romaji, Korean romanization, and pinyin) in time with the music, and disappears when you pause. It works with [Limusic](https://github.com/SimoHypers/limusic), Rhythmbox, VLC, Celluloid, and other players that support MPRIS, such as Spotify. On Windows it follows the players that appear in the Windows media controls.

There are plenty of lyrics viewers already, and Susur doesn't do anything unique. Many players show synced lyrics themselves, and projects such as [Pear Desktop](https://github.com/pear-devs/pear-desktop) and [Spicy Lyrics](https://github.com/Spikerko/spicy-lyrics) do it well. This one just happens to sit on the edge of your screen.

*Susur* is Indonesian for moving along an edge. The interface is in English or Indonesian, depending on your system language. You can also choose it in the settings.

## Feedback

Found something odd, missing, or that could work better? Tell me in the [issues](https://github.com/madlest/susur-lyrics/issues). Criticism, suggestions, and recommendations of any size are welcome, in English or Indonesian.

## Install

On Linux you need an X11 session, GTK 3, and Python 3.11 or later. The apt repository and the `.deb` are for Linux Mint 22 or newer and other distributions based on Debian or Ubuntu, such as Debian 12 and Ubuntu 24.04. On Fedora, Arch, and others, install [from source](#from-source). For Windows, see [On Windows](#on-windows-experimental).

### With apt (recommended)

Add the Susur repository once, then install from it:

```
sudo wget -qO /etc/apt/keyrings/susur.gpg https://madlest.github.io/susur-lyrics/susur.gpg
echo "deb [signed-by=/etc/apt/keyrings/susur.gpg] https://madlest.github.io/susur-lyrics stable main" | sudo tee /etc/apt/sources.list.d/susur.list
sudo apt update
sudo apt install susur susur-romaji
```

New versions then arrive through `sudo apt upgrade` or your Update Manager, like other apps. Leave out `susur-romaji` if you don't need romaji for Japanese lyrics and pinyin for Mandarin lyrics that come without them; Korean romanization is built in.

Susur starts by itself from your next login. To use it right away, open "Susur" from the application menu. After an update, close Susur and open it again. The package applies to every user on the computer.

### With a downloaded .deb package

Download `susur_…_all.deb` from the [releases page](https://github.com/madlest/susur-lyrics/releases). Also download `susur-romaji_…_all.deb` if you want romaji for Japanese lyrics and pinyin for Mandarin lyrics that come without them; Korean romanization is built in. Double-click each file and choose "Install Package". The order doesn't matter.

Or install them from a terminal in the download folder:

```
sudo apt install ./susur*_all.deb
```

This way doesn't update by itself. To update, delete the old `.deb` files from the download folder, download the new ones, and install them the same way. You can also add the repository above at any time; it takes over from there.

Did you install with `pasang.sh` before? The entries it created in your home folder take priority over the ones from the package, so the old copy would still open. Close Susur, then delete those entries:

```
rm -f ~/.config/autostart/{susur,lirik-notch}.desktop ~/.local/share/applications/{susur,lirik-notch}.desktop
```

Your settings, presets, and cached lyrics are kept. The `pykakasi` that `pasang.sh` installed also keeps working, but Mandarin pinyin needs `susur-romaji`.

### On Windows (experimental)

Windows 10 version 1809 or newer, 64-bit. Run `susur-…-setup.exe`; it installs for your account only and doesn't need administrator rights. Also run `susur-romaji-…-setup.exe` if you want romaji for Japanese lyrics and pinyin for Mandarin lyrics that come without them.

The installers aren't signed, so Windows SmartScreen may warn you. Choose "More info", then "Run anyway". See the [code signing policy](#code-signing-policy).

Differences from Linux:

- Susur follows the players that appear in the Windows media controls. Players that don't report the position of the song are not shown.
- `.lrc` files next to the song are not used, because Windows doesn't tell Susur which file is playing.
- Susur updates itself. It asks GitHub for the latest release shortly after it starts and then twice a day, checks the installer against the hash listed on GitHub, and installs it while no music is playing. You can turn this off or check right away under "Updates" in the settings window. Versions before 0.4.0 don't have this yet, so download 0.4.0 yourself once.
- The settings window follows the look of Windows, including dark mode and the accent color, and has no button to pick a color from the screen.

To uninstall, close Susur and remove "Susur romaji" and then "Susur" in the Windows settings, under installed apps. Your settings stay in the `.config\susur` and `.cache\susur` folders inside your user folder.

### From source

```
sudo apt install git python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-wnck-3.0
git clone https://github.com/madlest/susur-lyrics.git
cd susur-lyrics
./pasang.sh
```

The first command is for distributions with apt. On others, install the equivalent packages: `python-gobject python-cairo gtk3 libwnck3` on Arch, or `python3-gobject python3-cairo gtk3 libwnck3` on Fedora. These have not been tested yet; if something is missing, please open an [issue](https://github.com/madlest/susur-lyrics/issues).

`pasang.sh` ("install") sets up autostart, a "Susur" entry in the application menu, `pykakasi` for romaji, and `pypinyin` for pinyin. Installing them needs `pip` or `uv`; without them, Susur still runs, but romaji and pinyin only appear when the lyrics source provides them. Run the script again if you move the folder.

The menu entry starts Susur if it is not running and opens the settings window. To run it without opening the settings, use `/usr/bin/python3 susur.py`, or `susur` if you installed the package.

`./buat-deb.sh` ("build deb") builds both `.deb` packages in the `dist` folder. It downloads `pykakasi` and `jaconv` from PyPI and doesn't install anything.

## Usage

Normal clicks pass through the notch to the window underneath. Hold **Ctrl** with the pointer over the notch to control it:

| Action | Result |
|---|---|
| Drag an edge of the notch | resize it; the edge attached to the screen can't be dragged |
| Drag the middle | slide it along the side of the screen |
| Drag the middle away from the side | detach it |
| Drag it until it touches a screen edge | attach it to that side |
| Slide it along a side and past the corner | move it to the adjacent side |
| Scroll | change the font size |
| Buttons on the left | previous, pause, next (the notch must be at least 190 pixels wide); dragging them moves the notch |
| Gear icon | open the settings |
| Double-arrow icon | hide the notch; a small handle stays on the side of the screen, and clicking it without Ctrl brings the notch back |
| Cross icon | quit Susur entirely; open it again from the application menu |
| Pin icon | always stay on top, or disappear when another window covers it |

You can also open the settings from the application menu, even when the notch isn't visible. The settings window has a "Hide notch" switch and a "Quit Susur entirely" button, for notches too small to fit the icons.

Susur also has an icon in the tray. Click it to open the settings, or right-click it to fix wrong lyrics, hide the notch, or quit. You can turn the icon off under "Appearance" in the settings window.

The notch can be attached to the top, bottom, left, or right of the screen, or float freely. At the top it covers the panel; on the other sides it avoids the panel. Its size and position are remembered for each side in `~/.config/susur/sisi.json`. On the left and right, sizes shorter than 60 pixels are not remembered.

A title that is too long for the notch slides slowly from side to side. To stop this, turn off "Scroll long titles and lines" in the settings window.

On a short notch, the title and then the romaji are left out so that the lyric line still fits.

### When the lyrics are wrong

Open "This song" in the settings window, or choose "Wrong lyrics?" in the tray menu. The page applies to the song that is playing:

- **Change the lyrics.** Press "Search" to see other lyrics from the services that are on, then choose the right ones. This search only runs when you press the button.
- **Shift the timing** by half a second per press, if the lyrics are late or run ahead. The offset on the "Lyrics" page applies to every song, and the two are added together.
- **Don't show lyrics** for that song, for example for instrumental music.
- **Back to automatic** clears all of the above.

Your choices are remembered for that song in every player, and take priority over every other source, including Limusic and `.lrc` files. They are stored in `~/.config/susur/lagu.json`.

## Settings

Everything is stored in `~/.config/susur/config.toml`, and changes apply as soon as you save the file. Invalid or missing values fall back to the defaults. The full list is in `SETTINGS` in `susur.py`.

The interface follows your system language: Indonesian if the system is in Indonesian, English otherwise. To choose one yourself, use "Language" in the settings window, or set `language` to `"en"`, `"id"`, or `"auto"` in `config.toml`. The translations are in `bahasa.py`.

Lyrics and title can each be aligned left, center, or right, and the title can use a different font from the lyrics.

The "Style presets" page has ready-made styles to start from. They change the colors, fonts, spacing, and alignment, but not the size or position of the notch. The list is in `gaya.py`.

<p align="center"><img src="gambar/gaya.png" alt="Nine of the ready-made styles"></p>

Below them are three slots for your own presets. A preset stores the colors, font, notch size, and display options. It does not store the position, side, pin, players, lyrics services, language, or time offset. The notch size is only applied when the orientation matches: a preset saved at the top won't resize a notch on the right. Presets are stored in `~/.config/susur/presets.json`.

## Players

The notch follows whichever player is playing. If several are playing, it follows the one that started last. You can turn each player off in the settings window under "Players to follow". Any other app that reports to the system media controls (MPRIS on Linux) is added to the list the first time it runs, and stays there until you remove it.

Browsers are off by default, because the titles you play are sent to the lyrics services. While a browser is off, Susur doesn't read what it is playing. Browsers are recognized by their engine (Chromium or Firefox) or because they are registered as a browser on your system, so uncommon ones are included too.

The notch always appears for Limusic. For other players it appears when lyrics are found. When there are none, it says "Lyrics not found" for 6 seconds and then disappears, so it stays out of the way while you watch videos. With "When no lyrics are found" in the settings window, you can keep the notch visible or not show it at all (`no_lyrics` in `config.toml`: `"brief"`, `"always"`, or `"never"`). If it says "Can't reach the lyrics services", check your internet connection; Susur tries again a few times.

The notch disappears while the music is paused or no player is open, but Susur keeps running in the background. To keep the notch on screen, turn on "Always visible, even with no music" (`always_show = true` in `config.toml`).

In `config.toml`, `players = ["firefox", "-vlc"]` means follow Firefox and ignore VLC.

## Lyrics sources

1. The Limusic database (read only), when Limusic is the player. This includes its romaji and per-song time corrections.
2. An `.lrc` file with the same name in the song's folder, when another player is playing a file on this computer.
3. Your own lyrics folder, if you choose one under "Lyrics services" in the settings window (`lyrics_folder` in `config.toml`). Name the files `Artist - Title.lrc`; subfolders are searched too. This works for any player, also on Windows.
4. Online lyrics services, asked in order. Only [LRCLIB](https://lrclib.net) is on by default. You can turn on and reorder LyricsPlus, Unison, Netease Cloud Music, QQ Music, and Kugou in the settings window under "Lyrics services", or with `sources` in `config.toml` (a leading `-` means off).

You can also add a server that is compatible with LRCLIB, such as one you run yourself, under "Add a lyrics server". Its address must use `https`, unless the server is on the same computer. In `config.toml`, put the address in `sources`.

The song's title, artist, album, and duration are sent to the services that are on, one after another, until one of them has lyrics. Results are cached in `~/.cache/susur`.

Songs without tags are identified from their file name, for example `03 - Artist - Title (Official Video).mp3`. If the artist or duration is unknown, lyrics are only used when the title clearly belongs to a single artist. Radio streams, recordings longer than one hour, and videos without an artist tag are not looked up, so the file name of a personal video is not sent. An `.lrc` file next to the video still works, and you can still search for lyrics with the button on the "This song" page.

### Disclaimer: lyrics come from third parties

Susur only displays lyrics. It doesn't write, own, or host them. They come from the third-party services above, from Limusic, or from your own `.lrc` files, and the rights belong to their respective owners. Lyrics and timing can be wrong, incomplete, or disappear at any time.

Susur is not affiliated with any of these services, and each has its own terms of use. The MIT license covers Susur's code, not the lyrics.

## Romanization

The reading in Latin letters appears below the current line, or replaces the original text if you turn on "Romanization only". When the lyrics source doesn't provide it, `romaji.py` generates it on your computer, without internet:

| Language | Result | Made with |
|---|---|---|
| Japanese | Hepburn romaji: *yozora ni hoshi ga hikaru* | `pykakasi`, from `susur-romaji` or `pasang.sh` |
| Korean | Revised Romanization, by sound: *joahae* | built into Susur |
| Mandarin | pinyin with tone marks: *wǒ ài nǐ* | `pypinyin`, from `susur-romaji` or `pasang.sh` |

A song counts as Japanese if its lyrics use enough kana; otherwise Chinese characters are read as Mandarin, also in Cantonese songs. The result can be wrong, especially in word spacing, kanji readings, and Chinese characters with several readings.

## Uninstall

Quit Susur first with the cross icon or the "Quit Susur entirely" button in the settings window.

If you installed with apt or the `.deb`:

```
sudo apt purge susur
```

If you installed `susur-romaji`, remove it with `sudo apt purge susur-romaji`. With `apt remove susur`, the autostart file stays in `/etc/xdg/autostart`, but it doesn't start anything.

If you added the repository, remove it with:

```
sudo rm /etc/apt/sources.list.d/susur.list /etc/apt/keyrings/susur.gpg
```

If you installed with `pasang.sh`:

```
rm ~/.config/autostart/susur.desktop ~/.local/share/applications/susur.desktop
```

After that, you can delete the `susur-lyrics` folder.

Both ways leave your settings and cached lyrics in your home folder. To delete those too, along with the `pykakasi` from `pasang.sh`:

```
rm -rf ~/.local/share/susur ~/.config/susur ~/.cache/susur
```

## Privacy

Susur has no account, no ads, and no analytics, and the project runs no server that receives your data. It connects to the internet only for these:

| Connects to | When | What is sent |
|---|---|---|
| The lyrics services you have turned on, including servers you add; only [LRCLIB](https://lrclib.net) by default | a song plays that has no lyrics in Limusic, an `.lrc` file, or the cache, and when you press "Search" on the "This song" page | the song's title, artist, album, and duration, or part of them; for a song without tags, its file name, or the title and artist guessed from it. Videos without an artist tag are left out, unless you press "Search" for that video |
| GitHub, only in the installed Windows version | shortly after Susur starts and then twice a day, and when you press the check button | a request for the latest release, and the download of a new version; nothing about you or your music |

As with any connection, these services can see your IP address, and each has its own privacy policy. For GitHub, see the [GitHub Privacy Statement](https://docs.github.com/en/site-policy/privacy-policies/github-privacy-statement). On Linux, updates come through apt, not from Susur itself.

You can turn off each lyrics service under "Lyrics services" and automatic updates under "Updates" in the settings window. Browsers are not followed unless you turn them on. If one isn't recognized as a browser, turn it off under "Players to follow".

Your settings, the list of players, your choices for individual songs, and the cached lyrics stay on your computer, in `~/.config/susur` and `~/.cache/susur`. The cache and `lagu.json` show which songs you have played; you can delete them at any time. Deleting `lagu.json` also deletes your lyrics choices.

## Code signing policy

The Windows installers are **not signed yet**. A file that claims to be a signed Susur release is not from this project.

- Official files are published only on the [releases page](https://github.com/madlest/susur-lyrics/releases) of this repository. GitHub lists the SHA-256 hash of each file there.
- The Windows installers are built by [GitHub Actions](.github/workflows/windows.yml) from the source code in this repository.
- Committer, reviewer, and release approver: [Madlest](https://github.com/madlest). Changes from other people are reviewed before they are merged.
- What Susur sends over the internet is described under [Privacy](#privacy).

The `.deb` packages from the apt repository are covered separately: the repository is signed with its own key, which apt checks.

## About this project

Susur started as a personal project and is vibe-coded: the code was written by an AI (Claude), based on my directions and testing. It has only been tried on one computer, so expect some rough edges. Limusic, Rhythmbox, VLC, Celluloid, and Brave have been tested. Spotify and Firefox have not, and fetching lyrics from Kugou has not worked in testing so far.

Feel free to copy it, change it, or rewrite it, no permission needed. It is under the [MIT license](LICENSE): just include the license file if you share the code. The `susur-romaji` package contains `pykakasi`, which is under GPL-3.0-or-later; its source code is attached to the release.
