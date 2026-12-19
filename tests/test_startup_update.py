"""Exercise the launcher against disposable local Git repositories."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from tools import startup_update as updater


class StartupUpdateTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.origin = Path(temp.name) / "origin"
        self.local = Path(temp.name) / "app folder"
        self.git(self.origin.parent, "init", "-b", "main", "origin")
        self.commit("first")
        self.git(self.origin.parent, "clone", "origin", self.local.name)
        root = patch.object(updater, "ROOT", self.local)
        root.start()
        self.addCleanup(root.stop)

    def git(self, cwd, *args):
        subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.com",
                        *args], cwd=cwd, check=True, capture_output=True)

    def commit(self, value):
        (self.origin / "version").write_text(value)
        self.git(self.origin, "add", ".")
        self.git(self.origin, "commit", "-m", value)

    def test_skip_then_update(self):
        self.assertIsNone(updater.check())
        self.commit("second")
        update = updater.check()
        self.assertEqual(update, updater.check())
        self.assertEqual((self.local / "version").read_text(), "first")
        updater.sync(update)
        self.assertEqual((self.local / "version").read_text(), "second")
        self.assertIsNone(updater.check())

    def test_local_edit(self):
        self.commit("second")
        version = self.local / "version"
        version.write_text("mine")
        with self.assertRaises(subprocess.CalledProcessError):
            updater.sync(updater.check())
        self.assertEqual(version.read_text(), "mine")

    def test_branch_moved(self):
        self.commit("second")
        update = updater.check()
        self.commit("third")
        with self.assertRaises(RuntimeError):
            updater.sync(update)
        self.assertEqual((self.local / "version").read_text(), "first")

    @unittest.skipUnless(sys.platform == "win32", "Windows launchers")
    def test_entry_points(self):
        source = Path(__file__).resolve().parents[1]
        (self.local / "tools").mkdir()
        shutil.copy(source / "tools/setup_windows.bat", self.local / "tools")
        (self.local / "tools/setup_windows.py").write_text(
            "import sys\nwith open('calls','a') as f: print(sys.argv[1], file=f)\n")
        def mark_download(path):
            Path(str(path) + ":Zone.Identifier").write_text("[ZoneTransfer]\nZoneId=3\n")
        for path in (self.local / "tools").iterdir():
            mark_download(path)
        for app in updater.APPS:
            bat = app + ".bat"
            exe = app + ".exe"
            prefix = (source / bat).read_text().split('set "SKOPJE_LAUNCH_CHECKED="')[0]
            (self.local / bat).write_text(prefix + "echo launched>>calls\n")
            shutil.copy(source / exe, self.local)
            mark_download(self.local / bat)
            mark_download(self.local / exe)
            for entry in [bat, exe]:
                calls = self.local / "calls"
                calls.unlink(missing_ok=True)
                subprocess.run(["cmd", "/d", "/c", entry], cwd=self.local,
                               timeout=45, check=True, stdin=subprocess.DEVNULL)
                for _ in range(50):
                    if calls.exists() and "launched" in calls.read_text():
                        break
                    time.sleep(.1)
                self.assertEqual(calls.read_text().splitlines(), [app, "launched"])
