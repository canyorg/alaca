#!/bin/sh
# Usage: packaging/build-deb.sh [output folder]
set -e
src=$(cd "$(dirname "$0")/.." && pwd); out=${1:-$src/dist}; root=$(mktemp -d); chmod 755 "$root"
version=$(sed -n 's/^VERSION = "\(.*\)"/\1/p' "$src/alaca.py")
sh "$src/packaging/install.sh" "$root"
doc=$root/usr/share/doc/alaca; mkdir -p "$doc" "$root/DEBIAN"
{ cat "$src/LICENSE"; for f in "$src"/fonts/OFL-*.txt; do printf '\n\n----- %s -----\n\n' "$(basename "$f")"; cat "$f"; done; } > "$doc/copyright"
cat > "$root/DEBIAN/control" <<C
Package: alaca
Version: $version
Section: utils
Priority: optional
Architecture: all
Maintainer: Can Yorgancıoğlu <194302998+canyorg@users.noreply.github.com>
Homepage: https://github.com/canyorg/alaca
Depends: python3 (>= 3.10), python3-gi, python3-gi-cairo, gir1.2-gtk-4.0 (>= 4.12), gir1.2-adw-1 (>= 1.5), libx11-6, librsvg2-common, pipewire-bin | pulseaudio-utils | alsa-utils
Recommends: xwayland
Description: to-do list where the sun sets as you finish your tasks
 The sun in the landscape sets as today's tasks get done, and the light in
 the house comes on when everything is finished.
 English, Turkish, German and Russian.
C
mkdir -p "$out"; dpkg-deb --root-owner-group -Zxz --build "$root" "$out/alaca_${version}_all.deb"
