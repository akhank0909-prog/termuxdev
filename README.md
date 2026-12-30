# TermuxDev

A lightweight, independent toolkit for beginner mobile developers using Termux.
Create a small website, preview it on your phone, learn common commands and work
with Git without installing a large framework.

**Status:** 0.2.0 preview. Version 0.1.0 passed eight tests on Poco X6 Pro.
Version 0.2.0 passed 17 Android tests and a manual website preview. Unofficial project; not affiliated with Termux or GitHub.

## Quick start (Android / Termux)

```bash
pkg install python git unzip
```

Clone the repository in your Termux home directory (not shared Android storage),
or extract the source archive there:

```bash
cd ~
git clone https://github.com/akhank0909-prog/termuxdev.git
cd termuxdev
```

Then run:

```bash
bash install.sh
termuxdev doctor
```

For a previous installation, run `bash install.sh --update` after pulling a
trusted new version. The installer refuses to replace an unrecognized file or
symlink. You can also test without upgrading: `python3 termuxdev.py menu`.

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

## Interactive menu and optional tools

```bash
termuxdev menu
termuxdev setup
termuxdev setup --node
termuxdev troubleshoot
termuxdev troubleshoot github-auth
```

Guided setup runs only on Termux and installs missing Git/GitHub CLI tools
(and optionally Node.js) only after confirmation. It does not upgrade all packages
or change shell configuration. Python is required to run TermuxDev itself.

## Website templates

Choose `basic` (default), `portfolio`, or `business`:

```bash
termuxdev new my-portfolio --template portfolio --git
termuxdev new local-business --template business
```

Templates are editable static HTML/CSS, with no backend or hosting added.

## Publish a new repository

After creating a local repository, commit only the reviewed files. From the
project's root with a clean working tree, at least one commit and no remotes:

```bash
gh auth status
termuxdev publish my-project
# Only if you intend to make the entire committed history public:
termuxdev publish my-project --public
```

The assistant uses the authenticated GitHub.com account, defaults to private,
and requires typing the full account/repository name before creating or pushing.
It does not stage or commit files, change an existing remote, or force-push.
Review history, configured Git author email and files before publication. The
basic credential-filename check is not a secret scanner and cannot guarantee
private data is absent. If publication fails part-way through, check GitHub
and `git remote -v` before attempting again.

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
- More Android versions and devices.
- Additional templates and accessibility tests.
- More Git troubleshooting and safer deployment guidance.

Contributions and feedback are welcome. See CONTRIBUTING.md.
