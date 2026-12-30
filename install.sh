#!/usr/bin/env bash
# Local install only. No network, root, or shell configuration changes.
set -eu
update=false
uninstall=false
case "${1:-}" in
  "") ;;
  --update) update=true ;;
  --uninstall) uninstall=true ;;
  *) printf 'Usage: bash install.sh [--update|--uninstall]\n'; exit 2 ;;
esac
if [ "$#" -gt 1 ]; then
  printf 'Usage: bash install.sh [--update|--uninstall]\n'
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
if [ "$uninstall" = true ]; then
  target="$dest/termuxdev"
  if [ ! -e "$target" ] && [ ! -L "$target" ]; then
    printf 'Nothing installed at %s\n' "$target"
    exit 0
  fi
  if [ -L "$target" ] || [ ! -f "$target" ] ||
     ! grep -Fxq '"""TermuxDev: a lightweight toolkit for mobile-first web development."""' "$target"; then
    printf 'Unknown file. Refusing to remove: %s\n' "$target"
    exit 1
  fi
  printf 'Remove the command only? Projects and backups will remain.\nType uninstall to confirm: '
  read -r confirm || exit 1
  if [ "$confirm" != uninstall ]; then
    printf 'Cancelled.\n'
    exit 0
  fi
  rm -- "$target"
  printf 'TermuxDev command uninstalled. No projects or backups changed.\n'
  exit 0
fi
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
python3 "$tmp" --version >/dev/null
mv -f -- "$tmp" "$dest/termuxdev"
printf 'Installed: %s\n' "$dest/termuxdev"
case ":$PATH:" in
  *":$dest:"*) printf '%s\n' 'Run: termuxdev menu' ;;
  *) printf 'For this session run: export PATH="%s:$PATH"\n' "$dest" ;;
esac
