#!/bin/sh
# Installs or updates the app with its downloader for the current user, no root needed. --build compiles the downloader here, --remove takes the app away (downloads and settings stay).
set -eu
cd "$(dirname "$0")"
version=0.2.0
id=io.github.lunoriy.AniWorld
data="${XDG_DATA_HOME:-$HOME/.local/share}"; bin="$HOME/.local/bin/aniworld-app"
app="$data/aniworld-app"; icon="$data/icons/hicolor/512x512/apps/$id.png"; desktop="$data/applications/$id.desktop"; svg="$data/icons/hicolor/scalable/apps/$id.svg"
if [ "${1:-}" = "--remove" ]; then
  rm -rf "${app:?}/aniapp"; rm -f "$app/core" "$app/aniworld-rs" "$bin" "$icon" "$svg" "$desktop"; rmdir "$app" 2>/dev/null || true
  echo "The app was removed."; exit 0
fi
python3 -c 'import cairo, gi; gi.require_version("Adw","1"); from gi.repository import Adw' || {
  echo "Missing packages: sudo pacman -S python-gobject python-cairo libadwaita"; exit 1; }
command -v ffmpeg >/dev/null || echo "Note: ffmpeg is missing, downloads need it."
mkdir -p "$app" "$(dirname "$bin")" "$(dirname "$icon")" "$(dirname "$desktop")"
new="$app/core.new"; trap 'rm -f "$new"' EXIT
if [ "${1:-}" != "--build" ] && [ "$(uname -m)" = x86_64 ]; then
  echo "Downloading the downloader core ..."
  curl -fL --progress-bar -o "$new" "https://github.com/Lunoriy/aniworld-app/releases/download/v$version/aniworld-core-x86_64"
  echo "$(cat core.sha256)  $new" | sha256sum -c --quiet - || { echo "The download is damaged, nothing was installed."; exit 1; }
else
  command -v cargo >/dev/null || { echo "Rust is needed to build the core: https://rustup.rs"; exit 1; }
  (cd core && cargo build --release --locked --target-dir target)
  cp core/target/release/aniworld-core "$new"
fi
chmod +x "$new"; mv "$new" "$app/core"; rm -f "$app/aniworld-rs"
rm -rf "${app:?}/aniapp"; cp -r aniapp "$app/aniapp"; rm -rf "$app/aniapp/__pycache__"
cp aniapp/assets/icon.png "$icon"
mkdir -p "$(dirname "$svg")"; cp aniapp/assets/icon.svg "$svg"
cat > "$bin" <<END
#!/bin/sh
PYTHONPATH="$app" exec python3 -P -m aniapp "\$@"
END
chmod +x "$bin"
cat > "$desktop" <<END
[Desktop Entry]
Type=Application
Name=AniWorld
GenericName=Downloader
Comment=Search, download and watch series
Exec=$bin
Icon=$id
Categories=AudioVideo;Video;
Keywords=Anime;Series;Download;AniWorld;
StartupNotify=true
END
command -v update-desktop-database >/dev/null && update-desktop-database "$data/applications" || true
command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -qtf "$data/icons/hicolor" || true
echo "Done. Start it from the app menu (AniWorld) or with: aniworld-app"
