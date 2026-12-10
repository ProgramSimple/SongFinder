# Song Finder

A desktop app that names the song playing on your computer, like Shazam or AHA Music, and suggests similar songs.
It listens to your **desktop audio**, the same source OBS Studio records as "Desktop Audio", so it hears
YouTube, Spotify, games or anything else playing through your speakers or headphones. It can also use a microphone.

- **Identify:** title, artist, album, year, genre and cover art, with links to Spotify, YouTube, Apple Music and Shazam.
- **Similar songs:** suggestions based on the identified song (from Deezer).
- **History:** every song you found, saved on your computer.
- **Auto mode:** keeps listening and saves each new song, about every 20 seconds.
- **Light and dark themes:** follows your system setting, or pick one.

Runs on **Fedora**, **Debian/Ubuntu** (22.04 or newer) and **Windows 11** (Windows 10 works too).

## How it works

1. Press the big button. Song Finder records up to 12 seconds of desktop audio (PulseAudio/PipeWire
   monitor on Linux, WASAPI loopback on Windows).
2. At 4, 8 and 12 seconds it sends an audio fingerprint to **Shazam** and stops as soon as there is a match.
3. If Shazam fails, or finds nothing and you have added an **AudD** API token, it asks AudD as a backup.
4. Similar songs come from **Deezer**'s public API.

> Shazam is accessed through the unofficial [`shazamio`](https://github.com/shazamio/ShazamIO) library.
> It is free and very accurate, but Shazam could change or block it at any time. That is why AudD
> (an official, paid API with a free trial at https://audd.io) is available as a backup.
> Check each service's terms before publishing the app.

## Install

### Fedora

```bash
sudo dnf install ./songfinder-1.0.0-1.x86_64.rpm
```

### Debian / Ubuntu

```bash
sudo apt install ./songfinder_1.0.0-1_amd64.deb
```

Start **Song Finder** from your applications menu, or run `songfinder` in a terminal.

### Windows 11

Run `SongFinder-Setup-1.0.0.exe` and follow the installer. Song Finder appears in the Start menu.

## Run from source (for development)

Needs Python 3.10 or newer.

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"        # Windows: .venv\Scripts\pip install -e ".[dev]"
.venv/bin/python -m songfinder           # the app
.venv/bin/songfinder-cli identify        # command-line version: listen once and print the result
.venv/bin/songfinder-cli sources         # list audio sources (desktop audio and microphones)
QT_QPA_PLATFORM=offscreen .venv/bin/pytest -q   # tests
```

## Build the installers

| Output | Build on | Command |
| --- | --- | --- |
| `.deb` + `.rpm` | Any Linux with podman or docker | `bash packaging/linux/build-packages.sh` |
| Windows `SongFinder-Setup-<version>.exe` | Windows 10/11 with Python 3.10+ and [Inno Setup 6](https://jrsoftware.org/isinfo.php) | `powershell -ExecutionPolicy Bypass -File packaging\windows\build.ps1` |

Both builds bundle Python and Qt with PyInstaller and run the bundled app once (`--smoke-test`) before packaging.
Results go to `dist/`.

The Linux build runs inside an Ubuntu 22.04 container, so one `.deb`/`.rpm` works on Ubuntu 22.04+,
Debian 12+ and current Fedora. `bash packaging/linux/test-packages.sh` then installs both packages in clean
Debian 12, Ubuntu 22.04/24.04 and Fedora containers and starts the app in each one, with software rendering
and with real OpenGL (the distribution's Mesa driver on a headless Wayland compositor).

On GitHub, `.github/workflows/build.yml` builds and tests all three on GitHub's Linux and Windows machines.
Start it from the **Actions** tab (**build** → **Run workflow**) or by pushing a `v*` tag
(for example `git tag v1.0.0 && git push --tags`). The installers appear as downloadable artifacts of the run.

## Troubleshooting

- **"Nothing is playing"**: check that sound actually comes out of the device chosen under
  Settings → Audio source. "Desktop audio (default output)" follows your current default speakers/headphones.
- **Linux: no audio sources listed**: Song Finder needs PulseAudio or PipeWire with `pipewire-pulse`
  (the default on Fedora, Ubuntu and Debian desktops).
- **No match**: try a louder or more recognizable part of the song. Live versions and remixes may not be known.
- **Shazam errors**: Shazam may be blocking unofficial access. Add an AudD token in Settings.

## Project layout

```
src/songfinder/
  audio/          desktop-audio capture (linux.py: PulseAudio/PipeWire, windows.py: WASAPI loopback)
  recognition/    Shazam, AudD, Deezer clients; the fallback chain (service.py); one listen (session.py)
  controller.py   bridge between Python and the QML interface
  qml/            the interface (Qt Quick)
  cli.py          songfinder-cli
packaging/        PyInstaller spec, Linux .deb/.rpm build, Windows installer
tests/            pytest suite
```

## Privacy

Audio never leaves your computer as sound. Only an audio fingerprint is sent to Shazam. If you add an
AudD token, the 4–12 second clip is sent to AudD. Your history and settings stay on your computer
(`~/.local/share/SongFinder/SongFinder/history.json` and `~/.config/SongFinder/SongFinder.conf` on Linux;
`%APPDATA%\SongFinder\SongFinder\history.json` and the registry key `HKCU\Software\SongFinder` on Windows).
The AudD token is stored in the settings file in plain text.

## License

Song Finder is released under the [MIT License](LICENSE).
