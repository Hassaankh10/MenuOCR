#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
out="${1:?output directory required}"
version=1.0.1
mkdir -p "$out"
stage="$(mktemp -d)"
trap 'rm -rf "$stage"' EXIT
src="$stage/menuocr-$version"
mkdir -p "$src/Assets" "$src/Linux"
install -m644 "$root/LICENSE" "$src/"
install -m644 "$root/Assets/AppIcon.png" "$src/Assets/"
install -m644 "$root/Linux/"{menuocr.py,menuocr.desktop,README.md} "$src/Linux/"
epoch="${SOURCE_DATE_EPOCH:-0}"
tar -C "$stage" --sort=name --format=gnu --mtime="@$epoch" --owner=0 --group=0 --numeric-owner \
  -cf - "menuocr-$version" | gzip -n > "$out/menuocr-$version.tar.gz"
