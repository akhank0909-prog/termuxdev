# TermuxDev

![TermuxDev — Build from your phone](assets/banner.png)

[![Tests](https://github.com/akhank0909-prog/termuxdev/actions/workflows/tests.yml/badge.svg)](https://github.com/akhank0909-prog/termuxdev/actions/workflows/tests.yml)
[![Release](https://img.shields.io/github/v/release/akhank0909-prog/termuxdev?color=24966a)](https://github.com/akhank0909-prog/termuxdev/releases/latest)
[![MIT License](https://img.shields.io/badge/license-MIT-24966a)](LICENSE)

[Quick start](#installation-termux) · [First session](docs/first-session.md) · [Watch the demo](assets/demo.mp4) · [Report a bug](https://github.com/akhank0909-prog/termuxdev/issues/new/choose) · [Contribute](CONTRIBUTING.md)

**Build websites from your phone.** TermuxDev is an independent, lightweight
Python toolkit for beginners using Termux on Android. It combines a project
workspace, static website templates, a localhost preview, Git helpers,
guided setup, GitHub publishing, credential checks and local source backups.
No third-party Python packages, root access or paid subscription are required.

**Release:** 1.0.0. Versions 0.1 and 0.2 passed automated tests
on a Poco X6 Pro. The complete 1.0 release passes 30 automated tests on
Linux/Python 3.12; Android validation passed. Live GitHub
operations and package installs are mocked in automated tests. Unofficial
project; not affiliated with Termux or GitHub.

## What you can do

| Create | Run | Learn and manage |
| --- | --- | --- |
| Five starter website templates | Localhost preview | Guided setup and command explanations |
| Dedicated project workspace | Git and GitHub helpers | Best-effort credential audit and source backups |

**31-second demo:** [Watch or download the terminal walkthrough](assets/demo.mp4). The demo uses real TermuxDev output captured on Linux, with shortened paths and annotated captions; Android validation was performed separately. 

## Installation (Termux)

    pkg install python git unzip

For GitHub publishing, install gh if needed:

    pkg install gh

Use the release archive or clone the repository from your Termux home,
not shared Android storage:

    cd ~
    git clone https://github.com/akhank0909-prog/termuxdev.git
    cd termuxdev
    bash install.sh
    termuxdev menu

Use a new folder if the repository already exists. If you downloaded the
1.0 source archive, extract it into your Termux home and run the installer
from the extracted folder. To test without changing the installed command:

    python3 termuxdev.py menu

Run "bash install.sh --update" from a trusted newer source copy to upgrade
the existing TermuxDev command. The installer checks its existing file
signature and refuses unknown files or symlinks. On generic Linux the
command installs to ~/.local/bin; the installer prints a PATH instruction
if necessary.

## Dashboard and projects

    termuxdev menu
    termuxdev projects
    termuxdev new "My Website" --workspace --template portfolio --git

The dashboard creates projects inside ~/termux-projects, so demo websites
won't get mixed into the TermuxDev repository. The CLI creates in your
current directory unless --workspace is supplied. Spaces in a project
name become hyphens; existing projects will never be overwritten.
Use the menu's project selection to switch the active directory within
TermuxDev (it does not change your parent shell directory).

Five editable static website templates:

- basic — starter HTML, CSS and JavaScript.
- portfolio — personal work and contact sections.
- business — business services and about page.
- landing — product or project introduction.
- blog — a starting layout for articles.

All templates are static starter files, not a backend, CMS, shop checkout
or hosting service.

## Preview a website

    cd ~/termux-projects/My-Website
    termuxdev serve

Open http://127.0.0.1:8080 in your phone browser. Ctrl+C stops the server.
For a different port, use "termuxdev serve --port 8081". The preview is
loopback-only, rejects hidden and common credential-named files, and blocks
directory listings and symlinks escaping the project. It is not a
production server or a sandbox. Serve only trusted public website content.

## Git and GitHub

    termuxdev git status
    termuxdev git diff
    termuxdev git add index.html
    termuxdev git diff --staged
    termuxdev git commit "Update homepage"
    termuxdev git log
    termuxdev git branch
    termuxdev git switch feature-page --create
    termuxdev git clone owner/repository --workspace
    termuxdev git remotes
    termuxdev git pull
    termuxdev git push

These commands use your installed Git. Pull uses fast-forward only, push
checks for common credentials first and does not force-push, and clone
accepts a GitHub HTTPS URL or owner/repository without embedded secrets.
Use regular Git or GitHub CLI to manage remotes and authentication.
Run Git audit and push from the repository root.

To publish a new repository, first create and review at least one commit,
ensure the working tree is clean and no remotes exist, then:

    gh auth status
    termuxdev audit
    termuxdev publish my-project

Publishing defaults to private. For a deliberate public release, use
"termuxdev publish my-project --public". Both require typing the full
authenticated account/repository name to confirm. The assistant never
auto-stages files or commits for you. All committed history and Git author
metadata may become visible. If a publish attempt partly fails, check
GitHub and "git remote" before trying again.

## Security checks

The audit command checks tracked filenames and content plus accessible Git
history for selected common credential formats. It never prints the
matched secret value. Publishing and the TermuxDev push helper stop on
recognized findings. Files/blobs over 2 MiB and data beyond the bounded
32 MiB scan budget are reported as skipped. The audit is heuristic and
may have false positives or false negatives: it is not a complete
secret scanner. Do your own review and revoke any exposed credential.
Never paste tokens in clone URLs, share secrets in screenshots, or
publish private data without authorization.

## Source backups

    termuxdev backup
    termuxdev backup --dir ~/termux-projects/My-Website
    termuxdev backup --output ~/my-project-backup.zip

This creates a local ZIP outside the project's directory (default
~/termuxdev-backups) without overwriting an existing archive. It excludes
Git history, symlinks, common credential filenames, dependencies and caches,
and recognized token patterns in small files. The snapshot is limited to
10,000 files or 256 MiB of source data. Backups may still include private
data, so keep them private; filtering is best-effort. Restore source by
extracting to a new empty folder. A source snapshot is not a full Git
or database backup.

## Setup, help and maintenance

    termuxdev doctor
    termuxdev setup
    termuxdev setup --node
    termuxdev explain git commit
    termuxdev troubleshoot
    termuxdev troubleshoot github-auth
    termuxdev guide
    termuxdev guide website

Setup runs only on Termux, lists missing packages and asks before installing.
It will not upgrade all packages, change shell startup files or store credentials.

To remove the command, from the trusted source directory run
"bash install.sh --uninstall" and type uninstall to confirm. This removes
a recognized installed command only, not project files or backups.

## Development and testing

Python 3.9+, Git for Git features, Bash for installation and maintenance.

    python3 -m unittest discover -s tests -v

Automated tests cover project/template generation, menu interaction, Git
commands, security checks, filtered backups, local preview and installation
management. Network operations and system-package changes are mocked.
For the final Android release checklist see [RELEASE-CHECKLIST.md](RELEASE-CHECKLIST.md).
For contribution guidelines see [CONTRIBUTING.md](CONTRIBUTING.md).

MIT licensed. Contributions are welcome.

## Help make TermuxDev better

New to mobile development? Please try the quick start, then share a short
[feedback report](https://github.com/akhank0909-prog/termuxdev/issues/new/choose).
Tell us your Android version, what you tried and where you got stuck. Do
not include private paths, credentials, or personal information.

Experienced developers can help with reproducible bugs, documentation,
accessibility, additional tests and device compatibility. See
[CONTRIBUTING.md](CONTRIBUTING.md) for the contribution process.

TermuxDev is an independent community project, not an official Termux tool.
