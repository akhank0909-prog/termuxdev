"""Regression and integration tests for the complete 1.0 release."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import zipfile

import termuxdev

SCRIPT = Path(termuxdev.__file__).resolve()
INSTALLER = SCRIPT.parent / "install.sh"


class FinalCLI(unittest.TestCase):
    def run_cli(self, *args, cwd=None, env=None, input=None):
        return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=cwd, env=env,
                              input=input, text=True, capture_output=True, timeout=15)

    def check(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_space_normalization_and_workspace(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, HOME=tmp)
            self.check(self.run_cli("new", "demo portfolio", "--workspace", "--template", "landing", env=env))
            target = Path(tmp) / "termux-projects" / "demo-portfolio"
            self.assertTrue((target / "index.html").exists())
            self.assertIn("Key benefit", (target / "index.html").read_text())
            self.assertIn("demo-portfolio", self.check(self.run_cli("projects", env=env)))
            self.assertNotEqual(self.run_cli("new", "demo portfolio", "--workspace", env=env).returncode, 0)

    def test_blog_template(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.check(self.run_cli("new", "my-blog", "--template", "blog", cwd=tmp))
            self.assertIn("Recent posts", (Path(tmp) / "my-blog" / "index.html").read_text())

    def test_dashboard_and_guide(self):
        self.assertIn("Back up source", self.check(self.run_cli("dashboard", input="0\n")))
        self.assertIn("termuxdev audit", self.check(self.run_cli("guide", "publish")))

    def test_menu_project_inside_workspace(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, HOME=tmp)
            result = self.run_cli("menu", cwd=tmp, env=env, input="2\nDemo Site\nbusiness\nn\ny\n0\n")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((Path(tmp) / "termux-projects" / "Demo-Site" / "index.html").exists())

    def test_clone_rejects_credentials_and_options(self):
        for repo in ("https://token@github.com/a/b", "--upload-pack=foo", "https://evil.test/a/b", "a/../b"):
            with self.subTest(repo=repo):
                self.assertNotEqual(self.run_cli("git", "clone", repo).returncode, 0)

    def test_clone_plan_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp, \
             mock.patch.object(termuxdev, "workspace_path", return_value=Path(tmp)), \
             mock.patch.object(termuxdev, "run_git", return_value=0) as run:
            self.assertEqual(termuxdev.clone_project("example/test", use_workspace=True), 0)
            run.assert_called_once_with("clone", "--", "https://github.com/example/test", str(Path(tmp) / "test"))
            (Path(tmp) / "test").mkdir()
            with self.assertRaises(ValueError):
                termuxdev.clone_project("example/test", use_workspace=True)

    def test_backup_filters_and_preserves_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project = base / "website"
            project.mkdir()
            (project / "index.html").write_text("hello")
            (project / ".env").write_text("password")
            (project / "config.js").write_text("token = '" + "gh" + "p_" + "X" * 36 + "'")
            (project / ".git").mkdir()
            (project / ".git" / "config").write_text("private")
            (project / "node_modules").mkdir()
            (project / "node_modules" / "module.js").write_text("large")
            (project / "link").symlink_to(project / ".env")
            output = base / "snapshot.zip"
            self.check(self.run_cli("backup", "--dir", str(project), "--output", str(output)))
            with zipfile.ZipFile(output) as archive:
                self.assertEqual(archive.namelist(), ["index.html"])
                self.assertEqual(archive.read("index.html"), b"hello")
            self.assertEqual(output.stat().st_mode & 0o777, 0o600)
            self.assertNotEqual(self.run_cli("backup", "--dir", str(project), "--output", str(output)).returncode, 0)
            self.assertNotEqual(self.run_cli("backup", "--dir", str(project), "--output", str(project / "self.zip")).returncode, 0)
            self.assertTrue((project / ".env").exists())

    def test_preview_refuses_home(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.run_cli("serve", "--dir", tmp, env=dict(os.environ, HOME=tmp))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("home or root", result.stderr)

    @unittest.skipUnless(shutil.which("git"), "Git required")
    def test_git_branch_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.make_repo(tmp)
            self.check(self.run_cli("git", "switch", "testing", "--create", cwd=tmp))
            self.assertIn("testing", self.check(self.run_cli("git", "branch", cwd=tmp)))
            self.assertIn("Initial", self.check(self.run_cli("git", "log", cwd=tmp)))
            self.assertNotEqual(self.run_cli("git", "switch", "--", "-invalid", cwd=tmp).returncode, 0)

    @staticmethod
    def git(cwd, *args):
        return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout

    def make_repo(self, root):
        self.git(root, "init", "-b", "main")
        Path(root, "README.md").write_text("Hello\n")
        self.git(root, "add", "README.md")
        self.git(root, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-m", "Initial")

    @unittest.skipUnless(shutil.which("git"), "Git required")
    def test_audit_clean_and_historical_secret(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.make_repo(tmp)
            self.assertIn("No recognized", self.check(self.run_cli("audit", cwd=tmp)))
            token = "gh" + "p_" + "A" * 36
            target = Path(tmp, "config.txt")
            target.write_text(token)
            self.git(tmp, "add", "config.txt")
            self.git(tmp, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-m", "Fixture")
            self.git(tmp, "rm", "config.txt")
            self.git(tmp, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-m", "Remove fixture")
            result = self.run_cli("audit", cwd=tmp)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn("historical blob", result.stdout)
            self.assertNotIn(token, result.stdout + result.stderr)

    @unittest.skipUnless(shutil.which("git"), "Git required")
    def test_audit_staged_filename(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.make_repo(tmp)
            Path(tmp, ".env").write_text("not a real secret")
            self.git(tmp, "add", ".env")
            result = self.run_cli("audit", cwd=tmp)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn("credential-like filename", result.stdout)

    def test_publish_stops_before_github_when_audit_finds_secret(self):
        outputs = [str(Path.cwd()), "commit", "", "", "README.md\0"]
        with mock.patch.object(termuxdev.shutil, "which", return_value="/bin/tool"), \
             mock.patch.object(termuxdev, "git_output", side_effect=outputs), \
             mock.patch.object(termuxdev, "report_audit", return_value=1), \
             mock.patch.object(termuxdev.subprocess, "run") as run:
            with self.assertRaises(ValueError):
                termuxdev.publish("my-project", True)
            run.assert_not_called()
        with mock.patch.object(termuxdev, "report_audit", return_value=1), \
             mock.patch.object(termuxdev, "run_git") as run_git:
            with self.assertRaises(ValueError):
                termuxdev.safe_git_push()
            run_git.assert_not_called()

    @unittest.skipUnless(shutil.which("bash"), "Bash required")
    def test_installer_update_and_uninstall(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, HOME=tmp, PREFIX="")
            cmd = ["bash", str(INSTALLER)]
            self.check(subprocess.run(cmd, env=env, capture_output=True, text=True))
            target = Path(tmp) / ".local/bin/termuxdev"
            self.assertTrue(target.exists())
            self.assertNotEqual(subprocess.run(cmd, env=env, capture_output=True).returncode, 0)
            self.check(subprocess.run(cmd + ["--update"], env=env, capture_output=True, text=True))
            self.check(subprocess.run(cmd + ["--uninstall"], input="no\n", env=env, capture_output=True, text=True))
            self.assertTrue(target.exists())
            self.check(subprocess.run(cmd + ["--uninstall"], input="uninstall\n", env=env, capture_output=True, text=True))
            self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()
