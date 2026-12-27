#!/bin/sh
# Copies Alaca into a root folder; shared by the RPM and the DEB.
set -e
src=$(cd "$(dirname "$0")/.." && pwd)
root=$1
lib=$root/usr/share/alaca
for f in alaca.py goals.py i18n.py report.py; do install -Dm644 "$src/$f" "$lib/$f"; done
install -Dm644 "$src/data/bell.wav" "$lib/data/bell.wav"
for f in "$src"/fonts/*.ttf; do install -Dm644 "$f" "$root/usr/share/fonts/alaca/$(basename "$f")"; done
install -Dm644 "$src/data/io.github.canyorg.Alaca.desktop" "$root/usr/share/applications/io.github.canyorg.Alaca.desktop"
install -Dm644 "$src/data/hicolor/scalable/apps/io.github.canyorg.Alaca.svg" \
    "$root/usr/share/icons/hicolor/scalable/apps/io.github.canyorg.Alaca.svg"
install -Dm644 "$src/data/hicolor/scalable/actions/alaca-urgent-symbolic.svg" \
    "$root/usr/share/icons/hicolor/scalable/actions/alaca-urgent-symbolic.svg"
mkdir -p "$root/usr/bin"
printf '#!/bin/sh\nexec /usr/bin/python3 /usr/share/alaca/alaca.py "$@"\n' > "$root/usr/bin/alaca"
chmod 755 "$root/usr/bin/alaca"
