# AniWorld App

A native window for [aniworld-rs](https://github.com/Lunoriy/aniworld-rs) in a glass look. GTK 4, libadwaita, Python.

| Search | Series | Downloads |
| --- | --- | --- |
| ![Search](images/search.jpg) | ![Series](images/series.jpg) | ![Downloads](images/downloads.jpg) |

The pictures show the invented series of `--demo`.

The app starts `aniworld-rs web` as a process of its own on a free port, only on 127.0.0.1, and uses its JSON API. Download settings are in `~/.config/aniworld-rs/web.json`, those of the window in `~/.config/aniworld-app/settings.json`.

## Install
```sh
sudo pacman -S python-gobject python-cairo libadwaita ffmpeg rust   # Arch Linux
git clone https://github.com/Lunoriy/aniworld-rs.git && (cd aniworld-rs && cargo build --release)
git clone https://github.com/Lunoriy/aniworld-app.git && cd aniworld-app
./install.sh            # install or update, --remove takes it away
aniworld-app --demo     # invented series, no network
```

Keys: Ctrl+F search, Ctrl+1/2/3 pages, Esc back, Ctrl+W close, Ctrl+Q quit. Closed while something is downloading, the app finishes in the background and then ends by itself.

Settings offer Glass, Light and Dark. The blur behind the glass comes from a desktop that provides it, such as [liquid-glass](https://github.com/Lunoriy/liquid-glass); elsewhere the window is dark.

Click through the demo and save pictures: `python3 tests/shots.py <folder> [glass|light|dark]`

Only download what you are allowed to. Not affiliated with AniWorld or SerienStream. Building blocks and style sheet come from [Pods](https://github.com/Lunoriy/Pods), hence GPL-3.0-only, see [LICENSE](LICENSE).
