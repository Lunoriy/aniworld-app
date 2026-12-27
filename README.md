# AniWorld App

Search, download and watch series in one native glass window for Linux. GTK 4, libadwaita and Python, with a fast downloader core in Rust. One install, everything included.

| Search | Series | Downloads |
| --- | --- | --- |
| ![Search](images/search.jpg) | ![Series](images/series.jpg) | ![Downloads](images/downloads.jpg) |

The pictures show the invented series of `--demo`.

## Install
```sh
sudo pacman -S --needed git curl python-gobject python-cairo libadwaita ffmpeg   # Arch Linux
git clone https://github.com/Lunoriy/aniworld-app.git && cd aniworld-app
./install.sh            # install or update, --remove takes it away
```
Then start **AniWorld** from the app menu, or `aniworld-app` in a terminal. `aniworld-app --demo` shows invented series without network.

The script needs no root. It downloads the finished core from the release and checks it against `core.sha256`. With `--build` it is compiled on your computer instead, which needs Rust.

Keys: Ctrl+F search, Ctrl+1/2/3 pages, Esc back, Ctrl+W close, Ctrl+Q quit. Closed while something is downloading, the app finishes in the background and then ends by itself.

Settings offer Glass, Light and Dark. The blur behind the glass comes from a desktop that provides it, such as [liquid-glass](https://github.com/Lunoriy/liquid-glass); elsewhere the window is dark.

The core in `core/` runs as a process of its own, only on 127.0.0.1, and ends with the app. Settings are in `~/.config/aniworld-app/`; those of an earlier aniworld-rs are taken over at the first start.

Click through the demo and save pictures: `python3 tests/shots.py <folder> [glass|light|dark]`

Only download what you are allowed to. Not affiliated with AniWorld or SerienStream. Building blocks and style sheet come from [Pods](https://github.com/Lunoriy/Pods), hence GPL-3.0-only, see [LICENSE](LICENSE). The core is under the MIT license, see [core/LICENSE](core/LICENSE).
