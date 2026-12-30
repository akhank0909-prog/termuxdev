#!/usr/bin/env bash
# Local install only. No network, root, or shell configuration changes.
set -eu
update=false
case "${1:-}" in
  "") ;;
  --update) update=true ;;
  *) printf 'Usage: bash install.sh [--update]\n'; exit 2 ;;
esac
if [ "$#" -gt 1 ]; then
  printf 'Usage: bash install.sh [--update]\n'
  exit 2
fi
src="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/termuxdev.py"
if ! command -v python3 >/dev/null; then
  printf '%s\n' 'Python 3 is required. On Termux run: pkg install python'
  exit 1
fi
dest="${HOME}/.local/bin"
case "${PREFIX:-}" in
  */com.termux/files/usr) dest="$PREFIX/bin" ;;
esac
mkdir -p -- "$dest"
if [ -e "$dest/termuxdev" ] || [ -L "$dest/termuxdev" ]; then
  if [ "$update" != true ]; then
    printf 'Already exists: %s\nTo update a known TermuxDev install, run bash install.sh --update.\n' "$dest/termuxdev"
    exit 1
  fi
  if [ -L "$dest/termuxdev" ] || [ ! -f "$dest/termuxdev" ] ||
     ! grep -Fxq '"""TermuxDev: a lightweight toolkit for mobile-first web development."""' "$dest/termuxdev"; then
    printf 'Unknown existing file. Refusing to overwrite: %s\n' "$dest/termuxdev"
    exit 1
  fi
fi
tmp="$(mktemp "$dest/.termuxdev.XXXXXXXX")"
trap 'rm -f -- "$tmp"' EXIT
install -m 755 -- "$src" "$tmp"
mv -f -- "$tmp" "$dest/termuxdev"
printf 'Installed: %s\n' "$dest/termuxdev"
case ":$PATH:" in
  *":$dest:"*) printf '%s\n' 'Run: termuxdev doctor' ;;
  *) printf 'For this session run: export PATH="%s:$PATH"\n' "$dest" ;;
esac
