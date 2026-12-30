#!/usr/bin/env python3
"""TermuxDev: a lightweight toolkit for mobile-first web development."""
import argparse
from datetime import datetime
import functools
import html
import http.server
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile
from urllib.parse import unquote, urlsplit

VERSION = "1.0.0"
TEMPLATES = ("basic", "portfolio", "business", "landing", "blog")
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


def new_project(name, use_git=False, template="basic", workspace=False):
    if template not in TEMPLATES:
        raise ValueError("Choose one of: " + ", ".join(TEMPLATES))
    name = normalized_name(name)
    parent = workspace_path() if workspace else Path.cwd()
    parent.mkdir(parents=True, exist_ok=True)
    root = parent / name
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
            "landing": ("Features", "Overview", "Get in touch", "Introduce a product or idea."),
            "blog": ("Recent posts", "About the author", "Contact", "A space to share your writing."),
        }
        work, about, contact, tagline = headings[template]
        card1, card2, desc1, desc2 = {
            "portfolio": ("First project", "Second project", "Describe your work here.", "Add another project."),
            "business": ("First service", "Second service", "Describe what you offer.", "Add another service."),
            "landing": ("Key benefit", "Another feature", "Describe the problem it solves.", "Explain what makes it useful."),
            "blog": ("First article", "Second article", "Write an introduction here.", "Add your next article."),
        }[template]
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
<section id="work"><h2>{work}</h2><div class="cards"><article><h3>{card1}</h3><p>{desc1}</p></article><article><h3>{card2}</h3><p>{desc2}</p></article></div></section>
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
    print(f"Next: cd {root}")
    print("Preview: termuxdev serve")
    return 0


class StaticHandler(http.server.SimpleHTTPRequestHandler):
    """Serve normal static files only, without listing folders or exposing dotfiles."""
    def _safe(self):
        try:
            path = unquote(urlsplit(self.path).path)
        except ValueError:
            self.send_error(404)
            return False
        parts = path.split("/")
        if any(p.startswith(".") or sensitive_name(p) for p in parts if p) or "\\" in path or "\x00" in path:
            self.send_error(404)
            return False
        root = Path(self.directory).resolve()
        target = Path(self.translate_path(self.path))
        try:
            resolved = target.resolve()
            relative = resolved.relative_to(root)
            if any(part.startswith(".") or sensitive_name(part) for part in relative.parts):
                raise ValueError("hidden")
            # Check symlinked index files as well.
            if resolved.is_dir():
                index = resolved / "index.html"
                if index.is_file():
                    actual = index.resolve().relative_to(root)
                    if any(p.startswith(".") or sensitive_name(p) for p in actual.parts):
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
    if root in (Path.home().resolve(), Path("/").resolve()):
        raise ValueError("Select a website project folder, not your home or root directory.")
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


def normalized_name(name):
    """Convert ordinary spaces and typographic dashes into safe folder names."""
    candidate = re.sub(r"[\s\u2010-\u2015]+", "-", name.strip())
    if not NAME.fullmatch(candidate):
        raise ValueError("Use 1–64 letters, digits, underscores or hyphens. Spaces become hyphens.")
    return candidate


def workspace_path(directory=None):
    return Path(directory or (Path.home() / "termux-projects")).expanduser().resolve()


def project_entries(directory=None):
    root = workspace_path(directory)
    if not root.exists():
        return []
    if not root.is_dir():
        raise ValueError("Workspace is not a directory.")
    return sorted(
        (p for p in root.iterdir()
         if p.is_dir() and not p.is_symlink() and not p.name.startswith(".")
         and ((p / "index.html").is_file() or (p / ".git").exists())),
        key=lambda p: p.name.lower(),
    )


def projects(directory=None):
    root = workspace_path(directory)
    entries = project_entries(root)
    print(f"Workspace: {root}")
    if not entries:
        print("No website or Git projects found. Use termuxdev new NAME --workspace.")
    for i, item in enumerate(entries, 1):
        kinds = []
        if (item / "index.html").is_file():
            kinds.append("website")
        if (item / ".git").exists():
            kinds.append("git")
        print(f"{i:2}. {item.name} ({', '.join(kinds)})")
    return 0


def choose_project(directory=None):
    entries = project_entries(directory)
    projects(directory)
    if not entries:
        return None
    selection = input("Project number (Enter to cancel): ").strip()
    if not selection:
        return None
    if not selection.isdigit() or not 1 <= int(selection) <= len(entries):
        raise ValueError("Choose an existing project number.")
    return entries[int(selection) - 1]


def clone_project(repository, name=None, use_workspace=False):
    """Clone public or authenticated GitHub HTTPS repos without embedded secrets."""
    if re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", repository):
        repository = "https://github.com/" + repository
    parts = urlsplit(repository)
    if (parts.scheme != "https" or parts.netloc.lower() != "github.com"
            or parts.query or parts.fragment or
            not re.fullmatch(r"/[A-Za-z0-9-]+/[A-Za-z0-9_.-]+/?", parts.path)):
        raise ValueError("Use owner/repo or https://github.com/owner/repo (no tokens in URLs).")
    repo = parts.path.rstrip("/").split("/")[-1]
    if repo.endswith(".git"):
        repo = repo[:-4]
    if name is None:
        name = repo
    name = normalized_name(name)
    root = workspace_path() if use_workspace else Path.cwd()
    root.mkdir(parents=True, exist_ok=True)
    destination = root / name
    if destination.exists() or destination.is_symlink():
        raise ValueError(f"Destination already exists: {destination}")
    print(f"Cloning {repository} into {destination}")
    return run_git("clone", "--", repository, str(destination))


def git_switch(name, create=False):
    if not name or name.startswith("-") or name == "HEAD" or name == "@":
        raise ValueError("Use a valid Git branch name.")
    if run_git("check-ref-format", "--branch", name):
        raise ValueError("Git rejected the branch name.")
    if create:
        return run_git("switch", "-c", name)
    return run_git("switch", name)


# Content and filename heuristics are deliberately bounded. This is not a
# comprehensive secret scanner; never report the matched secret itself.
SECRET_PATTERNS = (
    ("GitHub token", re.compile(rb"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})\b")),
    ("AWS access key", re.compile(rb"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b")),
    ("Private key", re.compile(rb"-----BEGIN (?:[A-Z0-9]+ )?PRIVATE KEY-----")),
    ("OpenAI-style API key", re.compile(rb"\bsk-(?:proj-)?[A-Za-z0-9_-]{32,}\b")),
    ("Slack token", re.compile(rb"\bxox[baprs]-[A-Za-z0-9-]{20,}\b")),
    ("Google API key", re.compile(rb"\bAIza[0-9A-Za-z_-]{35}\b")),
)
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".cache", ".termuxdev"}
MAX_SCAN_FILE = 2 * 1024 * 1024
MAX_SCAN_BYTES = 32 * 1024 * 1024
MAX_SCAN_BLOBS = 4000
MAX_BACKUP_BYTES = 256 * 1024 * 1024
MAX_BACKUP_FILES = 10000


def sensitive_name(path):
    name = Path(path).name.lower()
    return (
        (name.startswith(".env") and name not in {".env.example", ".env.sample", ".env.template"})
        or name.endswith((".pem", ".key", ".p12", ".pfx", ".jks"))
        or name in {"id_rsa", "id_ed25519", "credentials.json", "secrets.json",
                    "service-account.json", "service_account.json", "hosts.yml", ".npmrc",
                    ".netrc", ".pypirc", ".git-credentials", "token.json"}
    )


def secret_kinds(data):
    return [label for label, pattern in SECRET_PATTERNS if pattern.search(data)]


def git_bytes(*args, data=None):
    result = subprocess.run(["git", *args], input=data, capture_output=True, check=False)
    if result.returncode:
        raise ValueError("Git audit failed: " + result.stderr.decode("utf-8", "replace").strip())
    return result.stdout


def audit_repository():
    """Scan tracked files and bounded Git history; return findings and caveats."""
    root = Path(git_output("rev-parse", "--show-toplevel")).resolve()
    if Path.cwd().resolve() != root:
        raise ValueError("Run audit from the repository root.")
    findings = set()
    warnings = set()
    tracked = git_bytes("ls-files", "-z").split(b"\0")
    total = 0
    for raw in tracked:
        if not raw:
            continue
        relative = os.fsdecode(raw)
        if sensitive_name(relative):
            findings.add(f"Tracked credential-like filename: {relative!r}")
        path = root / relative
        try:
            if path.is_symlink() or not path.is_file():
                continue
            path.resolve().relative_to(root)
            size = path.stat().st_size
            if size > MAX_SCAN_FILE or total + size > MAX_SCAN_BYTES:
                warnings.add("Some working-tree files exceeded the size budget.")
                continue
            with path.open("rb") as stream:
                data = stream.read(MAX_SCAN_FILE + 1)
            if len(data) > MAX_SCAN_FILE:
                warnings.add("Some working-tree files changed or exceeded the size limit.")
                continue
            total += len(data)
            for kind in secret_kinds(data):
                findings.add(f"{kind} pattern in tracked file {relative!r}")
        except (ValueError, OSError):
            warnings.add("Some tracked paths could not be safely read.")
    # An empty repository can still be audited, but has no commits to inspect.
    head = subprocess.run(["git", "rev-parse", "--verify", "HEAD"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    if head.returncode:
        warnings.add("No HEAD commit; only tracked working-tree files were checked.")
        return sorted(findings), sorted(warnings)
    names = git_bytes("log", "--all", "HEAD", "--format=", "--name-only", "-z")
    for item in names.split(b"\0"):
        name = os.fsdecode(item).strip("\n")
        if name and sensitive_name(name):
            findings.add(f"Credential-like filename in history: {name!r}")
    ids = git_bytes("rev-list", "--objects", "--all", "HEAD", "--no-object-names").splitlines()
    if len(ids) > MAX_SCAN_BLOBS * 4:
        warnings.add("History exceeded the object-count budget; only part was checked.")
        ids = ids[:MAX_SCAN_BLOBS * 4]
    if ids:
        metadata = git_bytes("cat-file", "--batch-check=%(objectname) %(objecttype) %(objectsize)",
                             data=b"\n".join(ids) + b"\n")
        selected = []
        blob_bytes = 0
        for line in metadata.splitlines():
            fields = line.split()
            if len(fields) != 3 or fields[1] != b"blob":
                continue
            size = int(fields[2])
            if size > MAX_SCAN_FILE or blob_bytes + size > MAX_SCAN_BYTES or len(selected) >= MAX_SCAN_BLOBS:
                warnings.add("Some historical blobs exceeded scan limits.")
                continue
            selected.append((fields[0], size))
            blob_bytes += size
        if selected:
            payload = git_bytes("cat-file", "--batch", data=b"\n".join(oid for oid, _ in selected) + b"\n")
            offset = 0
            for oid, size in selected:
                end = payload.find(b"\n", offset)
                if end < 0 or payload[offset:end].split() != [oid, b"blob", str(size).encode()]:
                    raise ValueError("Unexpected Git history audit response.")
                content = payload[end + 1:end + 1 + size]
                if len(content) != size:
                    raise ValueError("Incomplete Git history audit response.")
                offset = end + 1 + size + 1
                for kind in secret_kinds(content):
                    findings.add(f"{kind} pattern in historical blob {oid.decode()[:12]}")
    return sorted(findings), sorted(warnings)


def report_audit():
    findings, warnings = audit_repository()
    for item in findings:
        print(f"REVIEW: {item}")
    for item in warnings:
        print(f"LIMIT: {item}")
    if not findings:
        print("No recognized credential patterns or filenames in the checked data.")
    print("Heuristic only: review the entire committed history and private information yourself.")
    return 1 if findings else 0


def safe_git_push():
    if report_audit():
        raise ValueError("Push blocked by audit findings. Review files and history first.")
    return run_git("push", "--no-force")


def backup_project(directory, output=None):
    """Save a private local source archive without credentials/history/dependencies."""
    root = Path(directory).expanduser().resolve()
    if not root.is_dir():
        raise ValueError("Project directory does not exist.")
    if root == Path.home().resolve() or root == Path("/").resolve():
        raise ValueError("Back up a specific project, not your whole home or root directory.")
    if output:
        requested = Path(output).expanduser()
        if requested.exists() or requested.is_symlink():
            raise ValueError("Backup destination already exists.")
        target = requested.resolve()
        if target.suffix.lower() != ".zip":
            raise ValueError("Backup filename must end in .zip.")
    else:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        target = Path.home() / "termuxdev-backups" / f"{root.name}-{stamp}.zip"
        target = target.resolve()
    if root == target or root in target.parents:
        raise ValueError("Choose a backup location outside the project folder.")
    files = []
    skipped = 0
    bytes_total = 0
    for base, dirs, names in os.walk(root, followlinks=False):
        folder = Path(base)
        kept = [d for d in dirs if d not in SKIP_DIRS and not (folder / d).is_symlink()]
        skipped += len(dirs) - len(kept)
        dirs[:] = kept
        for name in names:
            path = folder / name
            relative = path.relative_to(root)
            if name in SKIP_DIRS or sensitive_name(relative) or path.is_symlink() or not path.is_file():
                skipped += 1
                continue
            size = path.stat().st_size
            if len(files) >= MAX_BACKUP_FILES or bytes_total + size > MAX_BACKUP_BYTES:
                raise ValueError("Backup exceeds 10,000 files or 256 MiB. Choose a smaller project.")
            # Check small source/text files for known secret patterns.
            if size <= MAX_SCAN_FILE:
                with path.open("rb") as stream:
                    if secret_kinds(stream.read(MAX_SCAN_FILE + 1)):
                        skipped += 1
                        continue
            bytes_total += size
            files.append((path, relative))
    target.parent.mkdir(parents=True, exist_ok=True)
    # O_EXCL prevents replacing an existing backup, and mode 0600 protects it
    # on filesystems that support POSIX permissions (e.g. Termux home).
    fd = os.open(str(target), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        with os.fdopen(fd, "wb") as stream, zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
            for path, relative in files:
                archive.write(path, relative.as_posix())
    except BaseException:
        target.unlink(missing_ok=True)
        raise
    print(f"Backup: {target}")
    print(f"{len(files)} files included; {skipped} files/folders skipped.")
    print("Source snapshot only, not full history. Keep it private; secret filtering is best-effort.")
    return 0


GUIDES = {
    "website": (
        "1. termuxdev new my-site --workspace --template portfolio --git\n"
        "2. cd ~/termux-projects/my-site\n"
        "3. termuxdev serve\n"
        "4. Open http://127.0.0.1:8080 in your phone browser. Ctrl+C stops it."
    ),
    "git": (
        "1. termuxdev git status\n2. termuxdev git add index.html\n"
        "3. termuxdev git diff --staged\n4. termuxdev git commit \"Update homepage\"\n"
        "5. termuxdev git log\nOnly stage files you intend to share."
    ),
    "publish": (
        "1. Review all files and commits. Run termuxdev audit.\n"
        "2. Run gh auth status, then gh auth setup-git if needed.\n"
        "3. termuxdev publish my-site creates a private repo after confirmation.\n"
        "4. Use --public only when you intentionally want anyone to see your history."
    ),
    "backup": "Run termuxdev backup from a project root. It makes a private ZIP inside ~/termuxdev-backups. Extract into a new empty folder to recover source files; Git history and common secrets are excluded.",
}


def guide(topic=None):
    if not topic:
        print("Available guides: " + ", ".join(GUIDES))
        return 0
    print(GUIDES[topic])
    return 0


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
    # Fast preflight; the bounded scan below also checks tracked source and history.
    tracked = git_output("ls-files", "-z").split("\0")
    for entry in tracked:
        if sensitive_name(entry):
            raise ValueError("Potential credential file tracked: " + entry)
    if report_audit():
        raise ValueError("Publication blocked by audit findings. Review files and history first.")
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
    """Interactive dashboard; the selected folder applies only to this process."""
    while True:
        print(f"\nTermuxDev {VERSION} | {Path.cwd()}\n"
              "  1. Check environment     2. Create website\n"
              "  3. Preview website        4. Learn commands\n"
              "  5. Guided setup           6. Troubleshoot\n"
              "  7. Publish to GitHub      8. Switch workspace project\n"
              "  9. Clone GitHub repo     10. Git tools\n"
              " 11. Audit credentials     12. Back up source\n"
              " 13. Beginner guides        0. Exit")
        try:
            choice = input("Choose an option: ").strip()
            if choice == "0":
                return 0
            if choice == "1":
                doctor()
            elif choice == "2":
                name = input("Project name: ").strip()
                template = input("Template [" + "/".join(TEMPLATES) + "] (basic): ").strip() or "basic"
                use_git = input("Initialize Git? [y/N] ").strip().lower() == "y"
                new_project(name, use_git, template, workspace=True)
                name = normalized_name(name)
                if input("Switch to the new project in this menu? [y/N] ").strip().lower() == "y":
                    os.chdir(workspace_path() / name)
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
            elif choice == "8":
                selected = choose_project()
                if selected:
                    os.chdir(selected)
                    print(f"Selected {selected}")
            elif choice == "9":
                clone_project(input("GitHub owner/repo or URL: ").strip(), use_workspace=True)
            elif choice == "10":
                print("1. Status  2. Diff  3. Log  4. Branches  5. Switch branch")
                print("6. Stage file  7. Commit  8. Pull  9. Push  0. Return")
                action = input("Git action: ").strip()
                simple = {"1": ("status", "--short", "--branch"), "2": ("diff",),
                          "3": ("log", "-10", "--oneline"), "4": ("branch",)}
                if action in simple:
                    run_git(*simple[action])
                elif action == "5":
                    branch = input("Branch name: ").strip()
                    create = input("Create new branch? [y/N] ").strip().lower() == "y"
                    git_switch(branch, create)
                elif action == "6":
                    file = input("Exact file path to stage: ").strip()
                    if file and input(f"Stage {file!r}? [y/N] ").strip().lower() == "y":
                        run_git("add", "--", file)
                elif action == "7":
                    message = input("Commit message: ").strip()
                    if message:
                        run_git("diff", "--cached", "--stat")
                        if input("Commit the staged changes? [y/N] ").strip().lower() == "y":
                            run_git("commit", "-m", message)
                elif action == "8":
                    if input("Pull (fast-forward only)? [y/N] ").strip().lower() == "y":
                        run_git("pull", "--ff-only")
                elif action == "9":
                    if input("Push commits to the configured remote? [y/N] ").strip().lower() == "y":
                        safe_git_push()
            elif choice == "11":
                report_audit()
            elif choice == "12":
                directory = input("Project to back up [.]: ").strip() or "."
                backup_project(directory)
            elif choice == "13":
                guide()
                topic = input("Guide (Enter to return): ").strip()
                if topic in GUIDES:
                    guide(topic)
            else:
                print("Choose a number from 0 to 13.")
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
    s.add_parser("menu", aliases=["dashboard"], help="Open an interactive terminal dashboard")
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
    n.add_argument("--workspace", action="store_true", help="Create inside ~/termux-projects")
    project_parser = s.add_parser("projects", help="List projects in the managed workspace")
    project_parser.add_argument("--dir", help="Override the workspace directory")
    backup = s.add_parser("backup", help="Create a filtered local ZIP source snapshot")
    backup.add_argument("--dir", default=".")
    backup.add_argument("--output", help="New ZIP path outside the project")
    s.add_parser("audit", help="Check Git files and history for common credential patterns")
    guides = s.add_parser("guide", help="Read step-by-step beginner guides")
    guides.add_argument("topic", nargs="?", choices=tuple(GUIDES))
    n.add_argument("--git", action="store_true", help="Initialize a local Git repository")
    v = s.add_parser("serve", help="Start a localhost-only static preview")
    v.add_argument("--port", type=int, default=8080)
    v.add_argument("--dir", default=".")
    e = s.add_parser("explain", help="Explain a terminal or Git command")
    e.add_argument("topic", nargs="+")
    g = s.add_parser("git", help="Simple Git shortcuts")
    gs = g.add_subparsers(dest="action", required=True)
    gs.add_parser("status")
    gs.add_parser("branch", help="List local branches")
    gs.add_parser("remotes", help="List remote names without exposing embedded URL credentials")
    log = gs.add_parser("log", help="Show the latest ten commits")
    sw = gs.add_parser("switch", help="Switch or create a branch")
    sw.add_argument("name")
    sw.add_argument("--create", action="store_true")
    cl = gs.add_parser("clone", help="Clone a GitHub repo")
    cl.add_argument("repository")
    cl.add_argument("--name")
    cl.add_argument("--workspace", action="store_true")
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
            return new_project(args.name, args.git, args.template, args.workspace)
        if args.command in {"menu", "dashboard"}:
            return menu()
        if args.command == "setup":
            return setup(args.node)
        if args.command == "troubleshoot":
            return troubleshoot(args.topic)
        if args.command == "publish":
            return publish(args.name, args.public)
        if args.command == "projects":
            return projects(args.dir)
        if args.command == "backup":
            return backup_project(args.dir, args.output)
        if args.command == "audit":
            return report_audit()
        if args.command == "guide":
            return guide(args.topic)
        if args.command == "serve":
            return serve(args.dir, args.port)
        if args.command == "explain":
            return explain(" ".join(args.topic))
        if args.command == "git":
            if args.action == "branch":
                return run_git("branch")
            if args.action == "remotes":
                return run_git("remote")
            if args.action == "log":
                return run_git("log", "-10", "--oneline")
            if args.action == "switch":
                return git_switch(args.name, args.create)
            if args.action == "clone":
                return clone_project(args.repository, args.name, args.workspace)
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
                return safe_git_push()
    except (EOFError, KeyboardInterrupt):
        print("\nCancelled.")
        return 1
    except (OSError, ValueError, OverflowError) as exc:
        print(f"TermuxDev: {exc}", file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
