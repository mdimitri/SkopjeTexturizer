"""Offline checks for the Windows installer. Never run real installers."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import setup_windows as setup


@unittest.skipUnless(sys.platform == "win32", "Windows setup")
class WindowsSetupTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.root)

    def test_existing_install_skips_downloads(self):
        with patch.dict(os.environ, ProgramFiles=str(self.root), SystemRoot=str(self.root)), \
                patch.object(setup, "install") as install:
            for name in ("Google/Chrome/Application/chrome.exe", "System32/msvcp140.dll",
                         "System32/vcruntime140_1.dll"):
                path = Path(name)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.touch()
            setup.check_prerequisites()
            install.assert_not_called()

    def test_missing_prerequisites(self):
        def fake_install(name, url, publisher, options):
            if name == "Google Chrome":
                path = Path("Google/Chrome/Application/chrome.exe")
                path.parent.mkdir(parents=True)
                path.touch()

        with patch.dict(os.environ, ProgramFiles=str(self.root), SystemRoot=str(self.root),
                        LOCALAPPDATA=str(self.root), **{"ProgramFiles(x86)": str(self.root)}), \
                patch.object(setup, "install", side_effect=fake_install) as install:
            setup.check_prerequisites()
            self.assertEqual([call.args[2] for call in install.call_args_list],
                             ["Google LLC", "Microsoft Corporation"])

    def test_invalid_installer_rejected(self):
        with patch.object(setup, "download", side_effect=lambda url, p: p.write_bytes(b"invalid")):
            with self.assertRaisesRegex(RuntimeError, "setup failed"):
                setup.install("Test", "unused", "Google LLC", "/silent")

    def test_older_windows(self):
        with patch.object(sys, "getwindowsversion", return_value=SimpleNamespace(build=9600)):
            with self.assertRaisesRegex(RuntimeError, "Windows 10"):
                setup.setup("imageCapture")

    def test_online_marked_bootstrap_without_python(self):
        # Exercise the exact installer command through its verification step.
        # Substitute a local, unsigned fixture. Remove the launch command entirely.
        bat = (setup.ROOT / "tools/setup_windows.bat").read_text()
        command = bat[bat.index("powershell.exe"):bat.index(' "$p=Start-Process')]
        command = command[:command.index(' "foreach ($n')] + (
            ' "Set-Content -LiteralPath $file -Value invalid;" ^\n'
            + command[command.index(' "$sig='):])
        command += ' "} finally {Remove-Item -LiteralPath $file -Force -ErrorAction SilentlyContinue}"\n'
        self.assertNotIn("Start-Process", command)
        self.assertNotIn("Invoke-WebRequest", command)
        Path("test.bat").write_text("@echo off\n" + command)
        Path("test.bat:Zone.Identifier").write_text("[ZoneTransfer]\nZoneId=3\n")
        result = subprocess.run(["cmd.exe", "/d", "/c", "test.bat"], timeout=30,
                                env=dict(os.environ, LOCALAPPDATA=str(self.root)),
                                capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Python installer verification failed", result.stderr)
