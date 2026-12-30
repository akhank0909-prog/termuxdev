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

VERSION = "0.1.0"
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")


def run_git(*args):
    if not shutil.which("git"):
        print("Git is missing. In Termux: pkg install git", file=sys.stderr)
        return 1
    return subprocess.run(["git", *args], check=False).returncode


def doctor():
    termux = "com.termux" in os.environ.get("PREFIX", "") or bool(os.environ.get("TERMUX_VERSION"))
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


def new_project(name, use_git=False):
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
    for rel, contents in files.items():
        (root / rel).write_text(contents, encoding="utf-8")
    print(f"Created {root}")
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


def parser():
    p = argparse.ArgumentParser(prog="termuxdev", description=__doc__)
    p.add_argument("--version", action="version", version=VERSION)
    s = p.add_subparsers(dest="command")
    s.add_parser("doctor", help="Check your development environment")
    n = s.add_parser("new", help="Create a static website in a new folder")
    n.add_argument("name")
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
            return new_project(args.name, args.git)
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
    except (OSError, ValueError, OverflowError) as exc:
        print(f"TermuxDev: {exc}", file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
