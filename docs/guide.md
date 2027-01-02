# Susur guide

English · [Bahasa Indonesia](guide.id.md) · [Back to the README](../README.md)

- [Install](#install)
- [Usage](#usage)
- [Settings](#settings)
- [Players](#players)
- [Lyrics sources](#lyrics-sources)
- [Romanization](#romanization)
- [Uninstall](#uninstall)
- [Privacy](#privacy)
- [Code signing policy](#code-signing-policy)

## Install

The recommended way, through apt, is in the [README](../README.md#install). New versions then arrive with `sudo apt upgrade`. After an update, close Susur and open it again.

### The .deb package

Download `susur_…_all.deb`, and `susur-romaji_…_all.deb` or `susur-sudachi_…_amd64.deb` if you need them, from the [releases page](https://github.com/madlest/susur-lyrics/releases). Double-click the files, or run:

```
sudo apt install ./susur*.deb
```

This way doesn't update by itself.

### On Windows (experimental)

You need 64-bit Windows 10 version 1809 or newer. Run `susur-…-setup.exe`. You can tick the add-ons for romaji and pinyin there ([comparison](#romanization)), and the setup downloads them. You can also add them later with the "Download and install" button on the "Lyrics" page. No administrator rights are needed. If SmartScreen warns you, choose "More info", then "Run anyway".

Differences from Linux:

- Susur follows the players in the Windows media controls, as long as they report the position of the song. VLC 3 doesn't report to them, so Susur can't follow it yet.
- `.lrc` files next to the song are not used; a [lyrics folder](#lyrics-sources) still works.
- Susur updates itself from GitHub while no music is playing. You can turn this off on the "Updates" page. Versions before 0.4.0 have to be updated by hand once.

### On Wayland (experimental)

The notch attaches to the screen through *layer-shell*, which Cinnamon, KDE Plasma, Sway, and Hyprland support. The package is `gir1.2-gtklayershell-0.1`. Without it, for example on GNOME, Susur runs through XWayland. Cinnamon, KDE (KWin), Sway, and GNOME (Mutter) have been tried in test sessions, not yet in daily use.

Differences from X11:

- Colors can't be picked from the screen, and the notch can't be dragged to another monitor.
- Except on Cinnamon, Ctrl doesn't work and the notch doesn't fade under the pointer. Use "Arrange notch" in the tray menu or the settings.
- On Cinnamon, Ctrl is only noticed once the mouse moves.

### From source

```
sudo apt install git python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-wnck-3.0 gir1.2-gtklayershell-0.1
git clone https://github.com/madlest/susur-lyrics.git
cd susur-lyrics
./pasang.sh
```

On Arch the packages are `python-gobject python-cairo gtk3 libwnck3 gtk-layer-shell`; on Fedora, `python3-gobject python3-cairo gtk3 libwnck3 gtk-layer-shell`. Neither has been tested.

`pasang.sh` ("install") sets up autostart, a menu entry, and `pykakasi` and `pypinyin` through `pip` or `uv`. Run it again if you move the folder. To run Susur without installing, use `/usr/bin/python3 susur.py`. `./pemasang/buat-deb.sh` ("build deb") builds the `.deb` packages in the `dist` folder.

If you switch from `pasang.sh` to the `.deb` package, delete the old entries first:

```
rm -f ~/.config/autostart/{susur,lirik-notch}.desktop ~/.local/share/applications/{susur,lirik-notch}.desktop
```

## Usage

Right after installation, Susur opens a welcome window with a short guide and the recommended options. It only appears once; the guide is always available on the "Guide" page of the settings and in the tray menu.

Normal clicks pass through the notch. To control it, hold **Ctrl** with the pointer over it; its border and buttons only show then. Or choose "Arrange notch" in the tray menu or on the "Position and size" page. With the second way, the notch stays visible until you click its check mark.

| Action | Result |
|---|---|
| Drag the middle | move the notch; drag it away to detach it, or to a screen edge to attach it |
| Drag an edge | resize it |
| Scroll | change the font size |
| Buttons on the left | previous, pause, next |
| Gear icon | open the settings |
| Double-arrow icon | hide the notch; click the small handle that stays to bring it back |
| Pin icon | always stay on top, or disappear when another window covers it |
| Cross icon | quit Susur |
| Check mark icon | finish arranging |

Some icons don't fit on a small notch; everything is also in the settings. You can open the settings from the tray icon or the application menu.

To keep the notch off movies and games, check "Hide during full screen" in the tray menu, or under "Position and size" in the settings. The notch disappears while a full-screen app is on the same monitor, then comes back by itself. This option is not available on GNOME Wayland.

At the top, the notch covers the panel; on the other sides it avoids it. To keep the notch right at the edge of the screen on every side, turn on "Cover the panel" ("Cover the taskbar" on Windows) on the "Position and size" page of the settings. Its size and position are remembered for each side. On a short notch, the title and then the romaji are left out so that the lyrics fit.

### Full lyrics

Choose "Full lyrics" in the tray menu, or press "Open" on the "This song" page of the settings. The window follows the line being sung. Click a line to jump to it; this only works if the player allows it. "Copy lyrics" copies all of the lyrics.

During long breaks, three dots in the notch fill up slowly until the next line starts. If the lyrics don't mark the break, Susur estimates it. To turn this off, use "Countdown during long breaks" on the "Lyrics" page.

### When the lyrics are wrong

Choose "Wrong lyrics?" in the tray menu, or open the "This song" page in the settings:

- **Change the lyrics:** press "Search", then choose the right ones.
- **Use an `.lrc` file** from your computer, for songs whose lyrics are nowhere to be found. Its content is copied, so you can move the file; if you edit it, choose it again.
- **Shift the timing** in steps of half a second. The offset on the "Lyrics" page applies to every song.
- **Don't show lyrics**, for example for instrumental music.
- **Back to automatic** clears the choices above.

These choices are remembered for that song and take priority over every other source.

## Settings

Everything is in the settings window, and stored in `~/.config/susur/config.toml`. You can also edit that file; changes apply right away. The full list is in `SETTINGS` in `kode/utama.py`.

A few that people often look for:

- **Lines of lyrics** ("Lyrics" page): from one line to as many as fit.
- **Title size** and **title panel height** ("Appearance" page): they follow the lyrics font size until you change them.
- **Start automatically when I sign in** ("Appearance" page): turn it off if you prefer to open Susur yourself. On Windows you can also choose this during setup.
- **Corner radius** ("Appearance" page): 0 for square corners.

The settings window follows the light or dark theme of your system. To choose one yourself, use "Settings window theme" on the "Appearance" page.

You can turn on a small visualizer behind the lyrics on the "Appearance" page (on Linux through `parec` from the `pulseaudio-utils` package; still experimental on Windows). The bars use the color of sung lyrics and follow all sound the computer plays, not the microphone.

The "Style presets" page has ready-made styles and three slots for your own. The ready-made ones don't change the size or position of the notch. Your presets also store the size, which is applied when the notch has the same orientation.

## Players

The notch follows the player that started last. Other apps are added to the list the first time they play something.

**If Susur picks up the wrong app,** such as a game, choose "Don't follow …" in the tray menu while that app is being followed, or turn it off under "Players to follow" in the settings. It stays ignored after Susur restarts, until you turn it on again in the settings. While it is off, Susur doesn't read what it is playing.

**To keep the lyrics from switching** when another app plays something, check "Lock to …" in the tray menu, or under "Players to follow" in the settings. While locked, other players are ignored, even when the song is paused. The lock is released when the player is closed or Susur restarts. Tabs in the same browser can't be told apart, so play your music in a music app or a separate browser.

Tested: Limusic, Spotify, Rhythmbox, VLC, Celluloid, Brave, and Firefox.

**Browsers** are off by default, because the titles you play are sent to the lyrics services. While a browser is off, Susur doesn't read what it is playing.

**When there are no lyrics,** the notch says so for 6 seconds and then disappears, except with Limusic. You can change this under "When no lyrics are found". To keep the notch on screen at all times, turn on "Always visible, even with no music".

In `config.toml`, `players = ["firefox", "-vlc"]` means follow Firefox and ignore VLC.

## Lyrics sources

Searched in this order:

1. The Limusic database, when Limusic is the player.
2. An `.lrc` file with the same name next to the song.
3. Your lyrics folder, if you choose one on the "Lyrics services" page. Name the files `Artist - Title.lrc`.
4. Online services. [LRCLIB](https://lrclib.net), LyricsPlus, Unison, Netease, QQ Music, and Kugou, all on by default. You can turn each one off and reorder them. If you used Susur before version 0.5.1, your earlier choice is kept.

If a song has word timing, the color follows each word as it is sung. Only Limusic and LyricsPlus have it, so LyricsPlus, when it is on, is asked before the other services. You can turn this off with "Prefer word-by-word lyrics" on the "Lyrics services" page.

You can add other servers that are compatible with LRCLIB on the same page. The address must use `https`, unless the server is on your own computer.

Songs without tags are identified from their file name, such as `03 - Artist - Title.mp3`. Radio streams, recordings longer than one hour, videos without an artist tag, and anything in a browser without an artist or channel name are not looked up, so that the names of personal videos are not sent. Ads in the Spotify app, and anything up to 30 seconds long in a browser because it is usually an ad, are not looked up either. Previews that play by themselves on the YouTube home page are ignored if the browser reports the page address, as Firefox does on Linux. In private windows Firefox hides the title, so lyrics can't be shown there. You can still search for their lyrics with the button on the "This song" page.

### Disclaimer

Susur only displays lyrics. They belong to their respective owners, and can be wrong, incomplete, or disappear at any time. Susur is not affiliated with the services above. The MIT license covers Susur's code, not the lyrics.

## Romanization

When the lyrics source doesn't provide a reading, Susur generates it on your computer, without internet:

| Language | Result | Needs |
|---|---|---|
| Japanese | romaji: *yozora ni hoshi ga hikaru* | `susur-romaji`, `susur-sudachi`, or `pasang.sh` |
| Mandarin | pinyin: *wǒ ài nǐ* | `susur-romaji` or `pasang.sh` |
| Korean | by sound: *joahae* | nothing, built into Susur |

For Japanese songs, romaji from Netease is used first while that service is on under "Lyrics services", because it usually matches what is sung better. One of the packages above is still needed.

`susur-sudachi` is an optional add-on for Japanese songs. If both are installed, Sudachi is used. You can turn it off with "Use Sudachi for romaji" on the "Lyrics" page, which only appears when Sudachi is installed:

| | `susur-romaji` | `susur-sudachi` |
|---|---|---|
| Accuracy | fair; reads kanji word by word, with corrections for words common in lyrics | better; reads kanji from the whole sentence, but names and unusual readings can still be wrong |
| Time per song | about 1 second | about 0.2 seconds |
| Memory during that time | about 140 MB | about 80 MB |
| Download (`.deb`) | 1.6 MB | 26 MB |
| On disk | a few MB | 115 MB |
| Pinyin for Mandarin | yes | no |

Both work without internet. The Sudachi `.deb` is only for 64-bit Intel/AMD computers. From source: `./pasang.sh --sudachi`.

The result can be wrong, especially in word spacing, kanji, and Chinese characters with several readings. Cantonese songs are read as Mandarin too.

## Uninstall

Quit Susur first, then:

```
sudo apt purge susur susur-romaji susur-sudachi
sudo rm -f /etc/apt/sources.list.d/susur.list /etc/apt/keyrings/susur.gpg
```

If you installed with `pasang.sh`:

```
rm ~/.config/autostart/susur.desktop ~/.local/share/applications/susur.desktop
```

To delete your settings and cached lyrics too:

```
rm -rf ~/.local/share/susur ~/.config/susur ~/.cache/susur
```

On Windows, remove "Susur romaji" and "Susur Sudachi", and then "Susur", from the installed apps. The settings stay in the `.config\susur` and `.cache\susur` folders.

## Privacy

Susur has no account, no ads, no analytics, and no server that receives your data. It only connects to:

| Connects to | When | What is sent |
|---|---|---|
| The lyrics services that are on, including servers you add; by default [LRCLIB](https://lrclib.net), LyricsPlus, Unison, Netease, QQ Music, and Kugou | when the lyrics are not on this computer, and when you press "Search" | the song's title, artist, album, and duration, or part of them; for songs without tags, the file name or a guess from it |
| Netease, while it is on | when a Japanese song has no romaji, even if its lyrics are already on this computer | the song's title and artist, or a guess from the file name |
| GitHub, only in the installed Windows version | during setup, if you tick an add-on; when you press "Download and install"; then shortly after Susur starts, twice a day, and when you press the check button | a request for the latest release and its download; nothing about you or your music |

These services can see your IP address and have their own privacy policies, including [GitHub](https://docs.github.com/en/site-policy/privacy-policies/github-privacy-statement). You can turn all of them off in the settings. If a browser isn't recognized as one, turn it off under "Players to follow".

The visualizer, if you turn it on, reads the sound the computer plays while lyrics are showing. The sound is turned into bar heights right away: it is not saved or sent.

Your settings, your choices for individual songs, and the cached lyrics stay on your computer, in `~/.config/susur` and `~/.cache/susur`. They show which songs you have played, and you can delete them at any time. To delete only the cached lyrics, press "Delete" under "Saved lyrics" on the "Lyrics services" page of the settings.

## Code signing policy

The Windows installers are **not signed yet**. A file that claims to be a signed Susur release is not from this project.

- Official files are published only on the [releases page](https://github.com/madlest/susur-lyrics/releases), with SHA-256 hashes from GitHub.
- The Windows installers are built by [GitHub Actions](../.github/workflows/windows.yml) from the source code in this repository.
- Committer, reviewer, and release approver: [Madlest](https://github.com/madlest). Changes from other people are reviewed first.
- What Susur sends is described under [Privacy](#privacy).

The apt repository is signed with its own key, which apt checks.
