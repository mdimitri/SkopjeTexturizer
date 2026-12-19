"""ZIP installs must work without Git and keep user data through failures."""
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import startup_update as launcher, zip_update as archive
from tools.zip_update import latest as actual_latest


class ZipTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.old = "1" * 40
        self.new = "2" * 40
        self.put(archive.VERSION, self.old.encode())
        self.before = {"frontend/app.js": b"old", "backend/removed.py": b"retired",
                       "tools/shared.py": b"shared"}
        self.after = {"frontend/app.js": b"new", "backend/added.py": b"added",
                      "tools/shared.py": b"shared"}
        for name, value in self.before.items():
            self.put(name, value)
        self.mock(launcher, "ROOT", self.root)
        self.mock(launcher, "git", side_effect=AssertionError("Git must not run"))
        self.latest = self.mock(archive, "latest", return_value=self.new)
        self.mock(archive, "tree", side_effect=self.tree)
        self.network = self.mock(archive, "request", side_effect=self.request)

    def mock(self, module, name, *args, **kwargs):
        p = patch.object(module, name, *args, **kwargs)
        self.addCleanup(p.stop)
        return p.start()

    def tree(self, commit):
        files = {self.old: self.before, self.new: self.after}[commit]
        return {name: archive.blob(data) for name, data in files.items()}

    def request(self, url, timeout):
        base = f"https://raw.githubusercontent.com/{archive.REPO}/{self.new}/"
        self.assertTrue(url.startswith(base))
        return io.BytesIO(self.after[url[len(base):]])

    def put(self, name, value):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(value)

    def snapshot(self):
        return {p.relative_to(self.root).as_posix(): p.read_bytes()
                for p in self.root.rglob("*") if p.is_file()}

    def test_skip_then_apply_once(self):
        for name in ("saved_sessions/my.json", "captures/a.jpg", ".venv/custom",
                     "exports/a", "work/facade_atlas/db", "tools/shared.py",
                     "frontend/custom.js", "settings.ini", "yolo26s-sem.pt"):
            self.put(name, b"personal")
        before = self.snapshot()
        update = launcher.check()
        self.assertTrue(update.archive)
        self.assertEqual(update, launcher.check())
        self.network.assert_not_called()
        self.assertEqual(before, self.snapshot())
        launcher.sync(update)
        self.assertIsNone(launcher.check())
        self.assertEqual(self.network.call_count, 2)
        del before["backend/removed.py"]
        before.update({"backend/added.py": b"added", "frontend/app.js": b"new",
                       archive.VERSION: (self.new + "\n").encode()})
        self.assertEqual(before, self.snapshot())

    def test_collision_and_local_edit(self):
        for name in ("frontend/app.js", "backend/added.py"):
            self.put(name, b"mine")
            before = self.snapshot()
            with self.assertRaisesRegex(RuntimeError, "Local changes"):
                launcher.sync(launcher.check())
            self.assertEqual(before, self.snapshot())
            self.put("frontend/app.js", b"old")

    def test_bad_download(self):
        before = self.snapshot()
        self.network.side_effect = lambda *args: io.BytesIO(b"corrupt")
        with self.assertRaisesRegex(RuntimeError, "verification failed"):
            launcher.sync(launcher.check())
        self.assertEqual(before, self.snapshot())

    def test_stale_branch_response_cannot_downgrade(self):
        self.latest.side_effect = actual_latest
        self.network.side_effect = [
            io.BytesIO(('{"object":{"sha":"' + self.new + '"}}').encode()),
            io.BytesIO(b'{"status":"behind"}'),
        ]
        self.assertIsNone(launcher.check())

    def interrupt(self, error):
        replace = os.replace

        def fail(src, dst):
            if dst == self.root / "frontend/app.js":
                raise error
            return replace(src, dst)

        with patch.object(os, "replace", fail), self.assertRaises(type(error)):
            launcher.sync(launcher.check())

    def test_locked_file_rolls_back(self):
        before = self.snapshot()
        self.interrupt(PermissionError())
        self.assertEqual(before, self.snapshot())

    def test_interrupted_install_recovers_offline(self):
        before = self.snapshot()
        self.interrupt(KeyboardInterrupt())
        self.assertTrue((self.root / archive.PENDING).is_dir())
        self.network.side_effect = OSError("offline")
        archive.recover(self.root)
        self.assertEqual(before, self.snapshot())

    def test_unsafe_paths(self):
        for name in ("tools/../settings", "tools/CON.txt", "frontend/x:stream",
                     "backend/C:/file", "tools/x\\file", "saved_sessions/data"):
            with self.assertRaises(RuntimeError):
                archive.local(self.root, name)
