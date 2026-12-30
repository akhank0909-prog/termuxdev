import functools
import http.server
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock
from urllib.error import HTTPError
from urllib.request import urlopen

import termuxdev

SCRIPT = Path(termuxdev.__file__).resolve()


class CLI(unittest.TestCase):
    def call(self, *args, cwd=None):
        return subprocess.run([sys.executable, str(SCRIPT), *args],
                              cwd=cwd, text=True, capture_output=True, timeout=10)

    def test_version(self):
        self.assertEqual(self.call("--version").stdout.strip(), "1.0.0")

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


    def test_menu_exit(self):
        result = subprocess.run([sys.executable, str(SCRIPT), "menu"], input="0\n",
                                text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0)
        self.assertIn("Create website", result.stdout)

    def test_templates(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, heading in (("portfolio", "Selected work"), ("business", "Services")):
                with self.subTest(template=name):
                    result = self.call("new", name, "--template", name, cwd=tmp)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    root = Path(tmp) / name
                    self.assertIn(heading, (root / "index.html").read_text())
                    self.assertTrue((root / "style.css").is_file())
                    self.assertFalse((root / "script.js").exists())

    def test_troubleshoot(self):
        self.assertIn("8081", self.call("troubleshoot", "port").stdout)

    def test_setup_not_termux(self):
        with mock.patch.object(termuxdev, "is_termux", return_value=False):
            with mock.patch.object(termuxdev.subprocess, "run") as run:
                self.assertEqual(termuxdev.setup(), 1)
                run.assert_not_called()

    def test_setup_cancellation(self):
        with mock.patch.object(termuxdev, "is_termux", return_value=True), \
             mock.patch.object(termuxdev.shutil, "which", side_effect=lambda t: "/bin/pkg" if t == "pkg" else None), \
             mock.patch("builtins.input", return_value=""), \
             mock.patch.object(termuxdev.subprocess, "run") as run:
            self.assertEqual(termuxdev.setup(True), 0)
            run.assert_not_called()

    def test_setup_confirmed(self):
        with mock.patch.object(termuxdev, "is_termux", return_value=True), \
             mock.patch.object(termuxdev.shutil, "which", side_effect=lambda t: "/bin/pkg" if t == "pkg" else None), \
             mock.patch("builtins.input", return_value="y"), \
             mock.patch.object(termuxdev.subprocess, "run", return_value=subprocess.CompletedProcess([], 0)) as run:
            self.assertEqual(termuxdev.setup(True), 0)
            run.assert_called_once_with(["pkg", "install", "git", "gh", "nodejs"], check=False)

    def test_publish_cancelled_and_private(self):
        outputs = [str(Path.cwd()), "commit", "", "", "README.md\0"]
        account = subprocess.CompletedProcess([], 0, stdout="demo-user\n", stderr="")
        for confirmation in ("", "demo-user/my-repo"):
            with self.subTest(confirmation=confirmation), \
                 mock.patch.object(termuxdev.shutil, "which", return_value="/bin/tool"), \
                 mock.patch.object(termuxdev, "git_output", side_effect=outputs), \
                 mock.patch.object(termuxdev, "report_audit", return_value=0), \
                 mock.patch("builtins.input", return_value=confirmation), \
                 mock.patch.object(termuxdev.subprocess, "run", return_value=account) as run:
                self.assertEqual(termuxdev.publish("my-repo"), 0)
                if confirmation:
                    self.assertIn("--private", run.call_args.args[0])
                    self.assertEqual(run.call_count, 2)
                else:
                    self.assertEqual(run.call_count, 1)

    def test_publish_public_confirmed(self):
        outputs = [str(Path.cwd()), "commit", "", "", "README.md\0"]
        account = subprocess.CompletedProcess([], 0, stdout="demo-user\n", stderr="")
        with mock.patch.object(termuxdev.shutil, "which", return_value="/bin/tool"), \
             mock.patch.object(termuxdev, "git_output", side_effect=outputs), \
                 mock.patch.object(termuxdev, "report_audit", return_value=0), \
             mock.patch("builtins.input", return_value="demo-user/my-repo"), \
             mock.patch.object(termuxdev.subprocess, "run", return_value=account) as run:
            self.assertEqual(termuxdev.publish("my-repo", True), 0)
            self.assertIn("--public", run.call_args.args[0])

    def test_publish_dirty_remote_secret(self):
        cases = [
            [str(Path.cwd()), "commit", " M README.md"],
            [str(Path.cwd()), "commit", "", "origin"],
            [str(Path.cwd()), "commit", "", "", ".env.local\0"],
        ]
        for outputs in cases:
            with self.subTest(outputs=outputs), \
                 mock.patch.object(termuxdev.shutil, "which", return_value="/bin/tool"), \
                 mock.patch.object(termuxdev, "git_output", side_effect=outputs), \
                 mock.patch.object(termuxdev, "report_audit", return_value=0), \
                 mock.patch.object(termuxdev.subprocess, "run") as run:
                with self.assertRaises(ValueError):
                    termuxdev.publish("my-repo")
                run.assert_not_called()


class Preview(unittest.TestCase):
    def test_local_preview_and_hidden_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "web"
            root.mkdir()
            (root / "index.html").write_text("hello")
            (root / ".env").write_text("secret")
            (root / "private.pem").write_text("placeholder")
            (root / "credentials.json").write_text("placeholder")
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
                    for path in ("/.env", "/%2eenv", "/private.pem", "/credentials.json", "/empty/", "/outside.txt", "/hidden.txt", "/sub/"):
                        with self.subTest(path=path), self.assertRaises(HTTPError) as err:
                            urlopen(base + path, timeout=3)
                        try:
                            self.assertEqual(err.exception.code, 404)
                        finally:
                            err.exception.close()
                finally:
                    server.shutdown()
                    worker.join(timeout=3)


if __name__ == "__main__":
    unittest.main()
