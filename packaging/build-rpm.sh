#!/bin/sh
# Usage: packaging/build-rpm.sh [output folder]
set -e
src=$(cd "$(dirname "$0")/.." && pwd); out=${1:-$src/dist}; top=$(mktemp -d)
rpmbuild -bb "$src/packaging/alaca.spec" --define "srcdir $src" --define "_topdir $top" \
    --define "_binary_payload w9.gzdio" --define "_binary_filedigest_algorithm 8" >/dev/null 2>"$top/log" || { cat "$top/log"; exit 1; }
mkdir -p "$out"; cp "$top"/RPMS/noarch/*.rpm "$out/"; ls "$out"/*.rpm
