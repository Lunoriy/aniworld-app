#!/bin/sh
# Installs the app for the current user. --remove takes it away again (downloads and settings stay).
set -eu
cd "$(dirname "$0")"
id=io.github.lunoriy.AniWorld
data="${XDG_DATA_HOME:-$HOME/.local/share}"; bin="$HOME/.local/bin/aniworld-app"
app="$data/aniworld-app"; icon="$data/icons/hicolor/512x512/apps/$id.png"; desktop="$data/applications/$id.desktop"; svg="$data/icons/hicolor/scalable/apps/$id.svg"
if [ "${1:-}" = "--remove" ]; then
  rm -rf "${app:?}/aniapp"; rm -f "$app/aniworld-rs" "$bin" "$icon" "$svg" "$desktop"; rmdir "$app" 2>/dev/null || true
  echo "The app was removed."; exit 0
fi
engine="${ANIWORLD_RS_BIN:-../aniworld-rs/target/release/aniworld-rs}"
[ -x "$engine" ] || { echo "Build aniworld-rs first: cd ../aniworld-rs && cargo build --release"; exit 1; }
python3 -c 'import cairo, gi; gi.require_version("Adw","1"); from gi.repository import Adw' || {
  echo "Missing packages: sudo pacman -S python-gobject python-cairo libadwaita"; exit 1; }
command -v ffmpeg >/dev/null || echo "Note: ffmpeg is missing, downloads need it."
mkdir -p "$app" "$(dirname "$bin")" "$(dirname "$icon")" "$(dirname "$desktop")"
rm -rf "${app:?}/aniapp"; cp -r aniapp "$app/aniapp"; rm -rf "$app/aniapp/__pycache__"
cp "$engine" "$app/aniworld-rs.new"; mv "$app/aniworld-rs.new" "$app/aniworld-rs"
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
Comment=Search, download and watch series with aniworld-rs
Exec=$bin
Icon=$id
Categories=AudioVideo;Video;
Keywords=Anime;Series;Download;AniWorld;
StartupNotify=true
END
command -v update-desktop-database >/dev/null && update-desktop-database "$data/applications" || true
command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -qtf "$data/icons/hicolor" || true
echo "Done. Start it from the app menu (AniWorld) or with: aniworld-app"
