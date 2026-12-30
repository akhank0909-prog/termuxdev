import functools
import http.server
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import urlopen

import termuxdev

SCRIPT = Path(termuxdev.__file__).resolve()


class CLI(unittest.TestCase):
    def call(self, *args, cwd=None):
        return subprocess.run([sys.executable, str(SCRIPT), *args],
                              cwd=cwd, text=True, capture_output=True, timeout=10)

    def test_version(self):
        self.assertEqual(self.call("--version").stdout.strip(), "0.1.0")

    def test_doctor(self):
        result = self.call("doctor")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Python:", result.stdout)

    def test_explain(self):
        self.assertIn("local Git history", self.call("explain", "git", "commit").stdout)

    def test_create_and_preserve(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.call("new", "my-project", cwd=tmp)
            self.assertEqual(result.returncode, 0, result.stderr)
            target = Path(tmp) / "my-project"
            self.assertIn("My Project", (target / "index.html").read_text())
            (target / "index.html").write_text("mine")
            self.assertNotEqual(self.call("new", "my-project", cwd=tmp).returncode, 0)
            self.assertEqual((target / "index.html").read_text(), "mine")

    def test_invalid_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertNotEqual(self.call("new", "../escape", cwd=tmp).returncode, 0)
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_git_new_and_status(self):
        import shutil
        if not shutil.which("git"):
            self.skipTest("git missing")
        with tempfile.TemporaryDirectory() as tmp:
            result = self.call("new", "demo", "--git", cwd=tmp)
            self.assertEqual(result.returncode, 0, result.stderr)
            root = Path(tmp) / "demo"
            self.assertTrue((root / ".git").exists())
            result = self.call("git", "add", "index.html", cwd=root)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("A  index.html", self.call("git", "status", cwd=root).stdout)

    def test_port_error(self):
        self.assertNotEqual(self.call("serve", "--port", "99999").returncode, 0)


class Preview(unittest.TestCase):
    def test_local_preview_and_hidden_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "web"
            root.mkdir()
            (root / "index.html").write_text("hello")
            (root / ".env").write_text("secret")
            (root / "empty").mkdir()
            (Path(tmp) / "outside.txt").write_text("outside")
            (root / "outside.txt").symlink_to(Path(tmp) / "outside.txt")
            (root / "hidden.txt").symlink_to(root / ".env")
            (root / "sub").mkdir()
            (root / "sub" / "index.html").symlink_to(Path(tmp) / "outside.txt")
            handler = functools.partial(termuxdev.StaticHandler, directory=str(root))
            with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
                worker = threading.Thread(target=server.serve_forever, daemon=True)
                worker.start()
                try:
                    base = f"http://127.0.0.1:{server.server_port}"
                    with urlopen(base, timeout=3) as response:
                        self.assertEqual(response.read(), b"hello")
                        self.assertEqual(response.headers["Cache-Control"], "no-store")
                    for path in ("/.env", "/%2eenv", "/empty/", "/outside.txt", "/hidden.txt", "/sub/"):
                        with self.subTest(path=path), self.assertRaises(HTTPError) as err:
                            urlopen(base + path, timeout=3)
                        self.assertEqual(err.exception.code, 404)
                finally:
                    server.shutdown()
                    worker.join(timeout=3)


if __name__ == "__main__":
    unittest.main()
