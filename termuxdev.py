#!/usr/bin/env python3
"""TermuxDev: a lightweight toolkit for mobile-first web development."""
import argparse
import functools
import html
import http.server
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.parse import unquote, urlsplit

VERSION = "0.2.0"
TEMPLATES = ("basic", "portfolio", "business")
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")


def run_git(*args):
    if not shutil.which("git"):
        print("Git is missing. In Termux: pkg install git", file=sys.stderr)
        return 1
    return subprocess.run(["git", *args], check=False).returncode


def is_termux():
    return "com.termux" in os.environ.get("PREFIX", "") or bool(os.environ.get("TERMUX_VERSION"))


def doctor():
    termux = is_termux()
    print(f"TermuxDev {VERSION} — {'Termux detected' if termux else 'Generic shell'}")
    print(f"Python: {sys.version.split()[0]}")
    for tool in ("git", "gh", "node", "npm"):
        location = shutil.which(tool)
        print(f"{tool:5} {'OK' if location else 'not installed (optional)'}")
    print(f"Working directory: {Path.cwd()}")
    print(f"Available storage: {shutil.disk_usage(Path.cwd()).free // (1024 ** 2)} MiB")
    if termux:
        print("Install only what you need: pkg install git gh nodejs")
    return 0


def new_project(name, use_git=False, template="basic"):
    if template not in TEMPLATES:
        raise ValueError("Choose basic, portfolio or business.")
    if not NAME.fullmatch(name):
        raise ValueError("Name must use 1–64 letters, digits, underscores or hyphens; start with a letter or digit.")
    root = Path.cwd() / name
    root.mkdir()  # never overwrite an existing directory
    title = html.escape(name.replace("-", " ").replace("_", " ").title())
    files = {
        "index.html": f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<main><h1>{title}</h1><p>Your website is ready to build.</p>
<button id="hello">Try me</button><p id="message" aria-live="polite"></p></main>
<script src="script.js"></script>
</body>
</html>
""",
        "style.css": """* { box-sizing: border-box; }
body { margin: 0; font-family: system-ui, sans-serif; background: #f0f4f1; color: #17372c; }
main { min-height: 100vh; display: grid; place-content: center; text-align: center; padding: 2rem; }
button { padding: 0.85rem 1rem; background: #17372c; color: white; border: 0; border-radius: 0.5rem; cursor: pointer; font: inherit; }
""",
        "script.js": """document.querySelector('#hello').addEventListener('click', () => {
  document.querySelector('#message').textContent = 'Hello from your new website!';
});
""",
        "README.md": f"# {title}\n\nCreated with TermuxDev. Run a local preview from this directory.\n",
        ".gitignore": ".env\n.env.*\n!.env.example\n*.pem\n*.key\nnode_modules/\n__pycache__/\n",
    }
    if template != "basic":
        headings = {
            "portfolio": ("Selected work", "About me", "Contact", "A personal website to share your work."),
            "business": ("Services", "About us", "Contact", "A simple website for your business."),
        }
        work, about, contact, tagline = headings[template]
        files["index.html"] = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<header><a class="brand" href="#home">{title}</a><nav aria-label="Main navigation">
<a href="#work">{work}</a><a href="#about">{about}</a><a href="#contact">{contact}</a></nav></header>
<main id="home">
<section class="hero"><h1>{title}</h1><p>{tagline}</p><a class="button" href="#work">Explore</a></section>
<section id="work"><h2>{work}</h2><div class="cards"><article><h3>First project</h3><p>Describe your work here.</p></article><article><h3>Second project</h3><p>Add another project or service.</p></article></div></section>
<section id="about"><h2>{about}</h2><p>Tell visitors about your background and what you do.</p></section>
<section id="contact"><h2>{contact}</h2><p>Add your preferred public contact details here.</p></section>
</main><footer>{title}</footer>
</body></html>
"""
        files["style.css"] = """* { box-sizing: border-box; }
body { margin: 0; font-family: system-ui, sans-serif; color: #19342b; background: #faf8f2; line-height: 1.6; }
header { display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:1rem; padding:1rem 6vw; border-bottom:1px solid #d8dfd5; }
a { color:inherit; text-decoration:underline; text-underline-offset:0.2em; }
.brand { font-weight:700; }
nav { display:flex; flex-wrap:wrap; gap:1rem; }
section { padding:3rem 6vw; }
.hero { background:#dfe9db; padding:clamp(3rem,10vw,8rem) 6vw; }
h1 { font-size:clamp(2.4rem,8vw,4.5rem); letter-spacing:-0.04em; line-height:1.1; margin:0; }
.button { display:inline-block; padding:0.7rem 1.2rem; background:#19342b; color:#fff; border-radius:0.4rem; }
.cards { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr)); gap:1rem; }
article { background:white; border:1px solid #d8dfd5; padding:1.5rem; border-radius:0.5rem; }
footer { padding:2rem 6vw; border-top:1px solid #d8dfd5; }
"""
        # The extra templates use normal links and do not require JavaScript.
        del files["script.js"]
    for rel, contents in files.items():
        (root / rel).write_text(contents, encoding="utf-8")
    print(f"Created {root} ({template} template)")
    if use_git:
        if not shutil.which("git"):
            print("Git not installed; project files were still created.")
            return 1
        result = subprocess.run(["git", "init", "-b", "main", str(root)], check=False)
        if result.returncode:
            print("Git initialization failed; project files were still created.")
            return result.returncode
    print(f"Next: cd {name}")
    print("Preview: termuxdev serve")
    return 0


class StaticHandler(http.server.SimpleHTTPRequestHandler):
    """Serve normal static files only, without listing folders or exposing dotfiles."""
    def _safe(self):
        path = unquote(urlsplit(self.path).path)
        parts = path.split("/")
        if any(p.startswith(".") for p in parts if p) or "\\" in path or "\x00" in path:
            self.send_error(404)
            return False
        root = Path(self.directory).resolve()
        target = Path(self.translate_path(self.path))
        try:
            resolved = target.resolve()
            relative = resolved.relative_to(root)
            if any(part.startswith(".") for part in relative.parts):
                raise ValueError("hidden")
            # Check symlinked index files as well.
            if resolved.is_dir():
                index = resolved / "index.html"
                if index.is_file():
                    actual = index.resolve().relative_to(root)
                    if any(p.startswith(".") for p in actual.parts):
                        raise ValueError("hidden index")
                    # The base class also tries index.htm, so allow only index.html.
                else:
                    self.send_error(404)
                    return False
        except (ValueError, OSError, RuntimeError):
            self.send_error(404)
            return False
        return True

    def do_GET(self):
        if self._safe():
            super().do_GET()

    def do_HEAD(self):
        if self._safe():
            super().do_HEAD()

    def list_directory(self, path):
        self.send_error(404)
        return None

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()


def serve(directory, port):
    root = Path(directory).resolve()
    if not root.is_dir():
        raise ValueError("Preview directory does not exist.")
    handler = functools.partial(StaticHandler, directory=str(root))
    with http.server.ThreadingHTTPServer(("127.0.0.1", port), handler) as server:
        print(f"Preview: http://127.0.0.1:{server.server_port}", flush=True)
        print(f"Serving {root} — press Ctrl+C to stop.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nPreview stopped.")
    return 0


def explain(command):
    definitions = {
        "pwd": "Print the current working directory.",
        "ls": "List files and folders.",
        "cd": "Change directory. Example: cd my-project",
        "cat": "Display a text file without editing it.",
        "mv": "Move or rename a file. It can overwrite a destination.",
        "rm": "Delete files. Use rm -i to confirm each deletion; there may be no trash.",
        "git status": "See changed and staged files.",
        "git diff": "Show unstaged edits; git diff --staged shows staged edits.",
        "git add": "Stage selected files for the next commit.",
        "git commit": "Save staged changes in your local Git history.",
        "git pull": "Fetch and integrate changes from your remote repository.",
        "git push": "Upload your commits to a remote repository.",
    }
    key = command.strip().lower()
    if key not in definitions:
        print("Available topics: " + ", ".join(definitions))
        return 1
    print(f"{key}: {definitions[key]}")
    return 0


def setup(include_node=False):
    """Install missing packages only after a clear confirmation."""
    if not is_termux() or not shutil.which("pkg"):
        print("Automatic setup is only available in Termux. Use your system package manager.")
        return 1
    candidates = [("git", "git"), ("gh", "gh")]
    if include_node:
        candidates.append(("node", "nodejs"))
    missing = [package for command, package in candidates if not shutil.which(command)]
    if include_node and "nodejs" not in missing and not shutil.which("npm"):
        print("Node exists but npm is unavailable. Check your Termux Node package manually.")
    if not missing:
        print("Requested tools are installed.")
        return 0
    print("Command: pkg install " + " ".join(missing))
    print("This downloads and installs packages through Termux's package manager.")
    if input("Install these packages? [y/N] ").strip().lower() != "y":
        print("Cancelled. Nothing installed.")
        return 0
    return subprocess.run(["pkg", "install", *missing], check=False).returncode


TROUBLESHOOT = {
    "git-identity": 'Set identity for the current repo: git config user.name "Your Name"; git config user.email "YOUR_GITHUB_NOREPLY_EMAIL".',
    "github-auth": "Run gh auth status; if needed, gh auth login, then gh auth setup-git. Never share tokens.",
    "port": "If another service is using port 8080, try termuxdev serve --port 8081.",
    "storage": "On Termux run termux-setup-storage and grant permission. Keep Git projects in the Termux home directory.",
    "command": "Use command -v termuxdev to check installation. If not found, run python3 /path/to/termuxdev.py --help.",
    "conflict": "Run git status, inspect the conflicted files, and resolve them before committing. Do not force-push.",
}


def troubleshoot(topic=None):
    if not topic:
        print("Topics: " + ", ".join(TROUBLESHOOT))
        return 0
    advice = TROUBLESHOOT.get(topic)
    if advice is None:
        print("Unknown topic. Topics: " + ", ".join(TROUBLESHOOT))
        return 1
    print(advice)
    return 0


def git_output(*args):
    result = subprocess.run(["git", *args], capture_output=True, text=True, check=False)
    if result.returncode:
        raise ValueError("Git check failed: " + (result.stderr.strip() or " ".join(args)))
    return result.stdout.strip()


def publish(name, public=False):
    """Create a new GitHub repo only from a clean, committed local repository."""
    if not NAME.fullmatch(name):
        raise ValueError("Repository name must use letters, digits, underscores or hyphens.")
    if not all(shutil.which(t) for t in ("git", "gh")):
        raise ValueError("Git and GitHub CLI are needed. Run termuxdev doctor.")
    root = Path(git_output("rev-parse", "--show-toplevel")).resolve()
    if Path.cwd().resolve() != root:
        raise ValueError("Run publish from your project root.")
    git_output("rev-parse", "--verify", "HEAD")
    if git_output("status", "--porcelain"):
        raise ValueError("Working tree is not clean. Review and commit intended files first.")
    if git_output("remote"):
        raise ValueError("This repository already has a remote. Use Git push instead.")
    # Basic filename check, not a full secret scanner. Public history may still contain secrets.
    tracked = git_output("ls-files", "-z").split("\0")
    for entry in tracked:
        file = Path(entry).name.lower()
        if (file.startswith(".env") and file != ".env.example") or file.endswith((".pem", ".key")):
            raise ValueError("Potential credential file tracked: " + entry)
    account = subprocess.run(["gh", "api", "--hostname", "github.com", "user", "--jq", ".login"],
                             capture_output=True, text=True, check=False)
    login = account.stdout.strip()
    if account.returncode != 0 or not re.fullmatch(r"[A-Za-z0-9-]+", login):
        raise ValueError("No usable GitHub login. Run gh auth status or gh auth login.")
    visibility = "public" if public else "private"
    full_name = f"{login}/{name}"
    print(f"Create {visibility} repository: {full_name}")
    print("All committed history will be uploaded. Review it for credentials and private information.")
    if public:
        print("PUBLIC means anyone can access the code and commit metadata.")
    if input(f"Type {full_name} to confirm publication: ").strip() != full_name:
        print("Cancelled. No repository created.")
        return 0
    env = dict(os.environ, GH_HOST="github.com")
    return subprocess.run(["gh", "repo", "create", full_name, f"--{visibility}", "--source=.",
                           "--remote=origin", "--push"], env=env, check=False).returncode


def menu():
    while True:
        print(f"\nTermuxDev {VERSION} | {Path.cwd()}\n"
              "  1. Check environment\n  2. Create website\n  3. Preview website\n"
              "  4. Learn commands\n  5. Guided setup\n  6. Troubleshoot\n"
              "  7. Publish to GitHub\n  0. Exit")
        try:
            choice = input("Choose an option: ").strip()
            if choice == "0":
                return 0
            if choice == "1":
                doctor()
            elif choice == "2":
                name = input("Project folder: ").strip()
                template = input("Template [basic/portfolio/business] (basic): ").strip() or "basic"
                use_git = input("Initialize Git? [y/N] ").strip().lower() == "y"
                new_project(name, use_git, template)
            elif choice == "3":
                directory = input("Website folder [.]: ").strip() or "."
                port = int(input("Port [8080]: ").strip() or "8080")
                serve(directory, port)
            elif choice == "4":
                explain(input("Command (e.g. git status): "))
            elif choice == "5":
                setup(input("Include Node.js? [y/N] ").strip().lower() == "y")
            elif choice == "6":
                troubleshoot()
                topic = input("Topic (enter to return): ").strip()
                if topic:
                    troubleshoot(topic)
            elif choice == "7":
                name = input("New repository name: ").strip()
                public = input("Make it PUBLIC? [y/N; default private] ").strip().lower() == "y"
                publish(name, public)
            else:
                print("Choose a number from 0 to 7.")
        except (EOFError, KeyboardInterrupt):
            print("\nMenu closed.")
            return 0
        except (OSError, ValueError, OverflowError) as exc:
            print(f"TermuxDev: {exc}", file=sys.stderr)


def parser():
    p = argparse.ArgumentParser(prog="termuxdev", description=__doc__)
    p.add_argument("--version", action="version", version=VERSION)
    s = p.add_subparsers(dest="command")
    s.add_parser("doctor", help="Check your development environment")
    s.add_parser("menu", help="Open an interactive terminal menu")
    setup_parser = s.add_parser("setup", help="Install missing tools with confirmation (Termux only)")
    setup_parser.add_argument("--node", action="store_true", help="Include Node.js")
    repair = s.add_parser("troubleshoot", help="Get help with common development errors")
    repair.add_argument("topic", nargs="?", choices=tuple(TROUBLESHOOT))
    pub = s.add_parser("publish", help="Create and push a new GitHub repository (private by default)")
    pub.add_argument("name")
    pub.add_argument("--public", action="store_true", help="Publish openly after confirmation")
    n = s.add_parser("new", help="Create a static website in a new folder")
    n.add_argument("name")
    n.add_argument("--template", choices=TEMPLATES, default="basic")
    n.add_argument("--git", action="store_true", help="Initialize a local Git repository")
    v = s.add_parser("serve", help="Start a localhost-only static preview")
    v.add_argument("--port", type=int, default=8080)
    v.add_argument("--dir", default=".")
    e = s.add_parser("explain", help="Explain a terminal or Git command")
    e.add_argument("topic", nargs="+")
    g = s.add_parser("git", help="Simple Git shortcuts")
    gs = g.add_subparsers(dest="action", required=True)
    gs.add_parser("status")
    d = gs.add_parser("diff")
    d.add_argument("--staged", action="store_true")
    a = gs.add_parser("add")
    a.add_argument("files", nargs="+", help="Files to stage explicitly")
    c = gs.add_parser("commit")
    c.add_argument("message", help="Commit message in quotes")
    gs.add_parser("pull", help="Fast-forward only")
    gs.add_parser("push", help="Push to the configured upstream")
    return p


def main(argv=None):
    p = parser()
    args = p.parse_args(argv)
    try:
        if args.command is None:
            p.print_help()
            return 0
        if args.command == "doctor":
            return doctor()
        if args.command == "new":
            return new_project(args.name, args.git, args.template)
        if args.command == "menu":
            return menu()
        if args.command == "setup":
            return setup(args.node)
        if args.command == "troubleshoot":
            return troubleshoot(args.topic)
        if args.command == "publish":
            return publish(args.name, args.public)
        if args.command == "serve":
            return serve(args.dir, args.port)
        if args.command == "explain":
            return explain(" ".join(args.topic))
        if args.command == "git":
            if args.action == "status":
                return run_git("status", "--short", "--branch")
            if args.action == "diff":
                return run_git("diff", *(["--staged"] if args.staged else []))
            if args.action == "add":
                return run_git("add", "--", *args.files)
            if args.action == "commit":
                return run_git("commit", "-m", args.message)
            if args.action == "pull":
                return run_git("pull", "--ff-only")
            if args.action == "push":
                return run_git("push", "--no-force")
    except (EOFError, KeyboardInterrupt):
        print("\nCancelled.")
        return 1
    except (OSError, ValueError, OverflowError) as exc:
        print(f"TermuxDev: {exc}", file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
