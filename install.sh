#!/usr/bin/env bash
# Local install only. No network, root, or shell configuration changes.
set -eu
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
  printf 'Already exists: %s\nRemove or back it up manually before installing.\n' "$dest/termuxdev"
  exit 1
fi
install -m 755 -- "$src" "$dest/termuxdev"
printf 'Installed: %s\n' "$dest/termuxdev"
case ":$PATH:" in
  *":$dest:"*) printf '%s\n' 'Run: termuxdev doctor' ;;
  *) printf 'For this session run: export PATH="%s:$PATH"\n' "$dest" ;;
esac
