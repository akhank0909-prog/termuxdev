# TermuxDev

A lightweight, independent toolkit for beginner mobile developers using Termux.
Create a small website, preview it on your phone, learn common commands and work
with Git without installing a large framework.

**Status:** 0.1.0 prototype. Tested on Linux/Python 3.12; Android/Termux testing
passed on Poco X6 Pro (8 tests). Unofficial project; not affiliated with Termux or GitHub.

## Quick start (Android / Termux)

```bash
pkg install python git unzip
```

Extract the downloaded ZIP into your Termux home folder (not directly into shared
Android storage), enter the extracted project directory, then run:

```bash
bash install.sh
termuxdev doctor
```

If the command isn't on PATH, the installer prints the one-session PATH command.
Alternatively, use `python3 /path/to/termuxdev.py` instead of installing.

## Create your first project

```bash
cd ~
termuxdev new my-website --git
cd my-website
termuxdev serve
```

Open **http://127.0.0.1:8080** on your Android browser. Ctrl+C stops the preview.
The preview is local-only, blocks hidden paths and directory listings, and is
not a production server. Serve only trusted public website material, not a
folder containing private data. Pick a different port with `--port 8081`.

## Git helpers

```bash
termuxdev git status
termuxdev git diff
termuxdev git add index.html
termuxdev git commit "Update homepage"
termuxdev explain git push
```

`termuxdev git pull` uses fast-forward only and `termuxdev git push` uses
the configured upstream without forcing. They can change local/remote state.
Initial remote setup and authentication are still done using regular Git or
GitHub CLI. No credentials are stored by TermuxDev. Review staged files before
committing; never commit passwords, API tokens or private keys.

## Development

Python 3.9+; no third-party Python packages. Git is optional for non-Git commands.

```bash
python3 -m unittest discover -s tests -v
```

## Roadmap
- Android compatibility testing and installation improvements.
- Interactive guided setup.
- More website templates and actionable troubleshooting.
- Optional GitHub CLI setup guidance.

Contributions and feedback are welcome after public release. See CONTRIBUTING.md.
