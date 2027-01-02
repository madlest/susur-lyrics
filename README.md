<div align="center">

<img src="ikon/susur.svg" width="112" alt="">

# Susur

*Yet another lyrics viewer on the internet.*

English · [Bahasa Indonesia](README.id.md)

**The only official website is [susur.madlest.my.id](https://susur.madlest.my.id).** Other sites claiming to be Susur are not from this project.

<a href="https://github.com/madlest/susur-lyrics/releases"><img src="https://img.shields.io/github/v/release/madlest/susur-lyrics?label=version&color=5b6bc0" alt="version"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-5b6bc0" alt="license: MIT"></a>
<a href="https://trakteer.id/madlest"><img src="https://img.shields.io/badge/Trakteer-buy%20me%20a%20treat-e50027?labelColor=b8001f&logo=data%3Aimage%2Fpng%3Bbase64%2CiVBORw0KGgoAAAANSUhEUgAAABEAAAAcCAQAAAAt%2BpyvAAABNUlEQVQoz3VTK3bDMBCc9fMR5ENERwgK6wGCy4z6XoAvUVpWFhRRg8CyoLIa1jzYXExToL%2Ba7IBdr%2BZp9iOD4uEGGlpajjETgRR6gqV1uqZ0AABQ4egjzAAVSksy%2Fg7jNA0tjRueCDnNJZDHRgjghBkrgF1IHOJJHwPZ8EoFYIYGANzSCQWgwpAS%2B3Tvt6y53DE2XMO33wf%2BXLXppX6LWmRfajcxhEIl9%2FC1Bh%2B7mjnJ1lPJF4ATr2hMPnAUcALN%2F60kjLQc8Wi3BQyXrtqXqr23vIAdLnLHJflMS0KmGdzYCFGFcWU7NEKy4bNm8D3OKNdyRbmEk8Qxrl1%2BDJwS6YTzg44K0lxPuq9GvnGSG6%2ByPaUAsuEs7bK4cMmvvYbTtDTitPxgbVsO9gbwBZTix2hhnKb8AQuJNSK%2BLBWUAAAAAElFTkSuQmCC" alt="Buy me a treat on Trakteer"></a>

<img src="gambar/notch.gif" width="800" alt="The notch at the top of a desktop, coloring Japanese lyrics and romaji word by word. It is dragged with Ctrl to the right edge, the bottom, and back to the top, disappears while the music is paused, and fades so that a checkbox under it can be clicked. Then the full lyrics window is opened from the tray menu, and clicking a line jumps to it">

</div>

Synced lyrics on the edge of your screen, following the song that is playing. The notch appears when the music starts and disappears when you pause. It fades when your pointer is over it, and clicks pass through to the window underneath.

*Susur* is Indonesian for moving along an edge, which is what the notch does: you can slide it along any side of the screen.

- Works with [Limusic](https://github.com/SimoHypers/limusic), Spotify, Rhythmbox, VLC (Linux only), Celluloid, and other players that support MPRIS (Linux) or the system media controls (Windows)
- Can follow your browser too, for example for YouTube Music, if you turn it on
- Apps you don't want followed, such as games, can be ignored from the tray menu
- The color follows each word as it is sung, for songs that have word timing
- Romaji, pinyin, and Korean romanization below the original lyrics
- Ready-made styles, or set your own colors, fonts, and size
- As many or as few lines as you like, down to a single one
- A window with the full lyrics; click a line to jump to it, if the player allows it
- A countdown during long breaks, and an optional small visualizer behind the lyrics
- Wrong lyrics can be replaced or shifted in time, song by song

**Runs on** Linux (made and tested on Linux Mint; other distributions should work) and Windows 10/11 (experimental). [Wayland](docs/guide.md#on-wayland-experimental) support is experimental.

<p align="center"><img src="gambar/gaya.png" alt="Nine of the ready-made styles"></p>

<p align="center"><img src="gambar/baris.png" alt="The same notch with one line and round corners, with three lines, and with five lines, square corners, and a larger title"></p>

## Feedback and support

Criticism, suggestions, and recommendations of any size are welcome in the [issues](https://github.com/madlest/susur-lyrics/issues).

Susur is free and always will be. If you like it and want to support it, you can buy me a treat on [Trakteer](https://trakteer.id/madlest).

## Install

**Linux Mint 22 or newer, Ubuntu 24.04, Debian 12, and distributions based on them:**

```
sudo wget -qO /etc/apt/keyrings/susur.gpg https://madlest.github.io/susur-lyrics/susur.gpg
echo "deb [signed-by=/etc/apt/keyrings/susur.gpg] https://madlest.github.io/susur-lyrics stable main" | sudo tee /etc/apt/sources.list.d/susur.list
sudo apt update
sudo apt install susur susur-romaji
```

Then open "Susur" from the application menu. From your next login it starts by itself; you can turn that off in the welcome window or in the settings.

**Windows:** download `susur-…-setup.exe` from the [releases page](https://github.com/madlest/susur-lyrics/releases). You can tick the romaji add-ons during setup. The installer isn't signed yet, so Windows may warn you.

**Fedora, Arch, and others:** install [from source](docs/guide.md#from-source).

`susur-romaji` adds romaji for Japanese and pinyin for Mandarin. Korean romanization is already built into Susur, so you can leave the package out if you only need that. For more accurate romaji, add `susur-sudachi` (optional, about 115 MB on disk). Other ways to install, and how to uninstall, are in the [guide](docs/guide.md#install).

## Usage

<p align="center"><img src="gambar/atur.gif" width="560" alt="While Ctrl is held, the notch is given larger text, made taller, moved to the right edge, and put back at the top"></p>

The notch only shows its buttons while you hold **Ctrl**. Hold it with the pointer over the notch (on X11, Windows, and Cinnamon Wayland), or choose "Arrange notch" in the tray menu, then:

- drag the notch to move it to any side, or drag its edges to resize it
- scroll to change the font size
- click its icons to play, pause, hide the notch, or open the settings

Wrong lyrics? Choose "Wrong lyrics?" in the tray menu. The first time it runs, Susur shows a short guide, which you can find again on the "Guide" page of the settings. Everything else is in the [full guide](docs/guide.md#usage).

<p align="center"><img src="gambar/jendela.png" alt="The welcome window and the settings window"></p>

## Privacy

Susur has no account, no ads, and no analytics. To find lyrics, it sends the song's title, artist, album, and duration to the lyrics services that are on; by default those are [LRCLIB](https://lrclib.net), LyricsPlus, Unison, Netease, QQ Music, and Kugou, and you can turn each one off. Browsers are not followed unless you turn them on. [Details](docs/guide.md#privacy)

Lyrics come from third parties, belong to their respective owners, and can be wrong.

## Code signing policy

The Windows installers are not signed yet. They are built by GitHub Actions from this repository. Official files are only on the [releases page](https://github.com/madlest/susur-lyrics/releases) and in the Susur apt repository. [Details](docs/guide.md#code-signing-policy)

## About this project

There are plenty of lyrics viewers already, and Susur doesn't do anything unique. It is a personal, vibe-coded project: the code was written by an AI (Claude), based on my directions and testing, and it has only been tried on a couple of computers.

Feel free to copy it, change it, or rewrite it. It is under the [MIT license](LICENSE); the `susur-romaji` package contains `pykakasi`, which is under GPL-3.0-or-later; its source code is attached to the release. `susur-sudachi` contains Sudachi, which is under Apache-2.0.
