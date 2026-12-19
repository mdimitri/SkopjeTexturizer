"""Offline tests for the Windows setup script. Never run real installers."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


@unittest.skipUnless(sys.platform == "win32", "Windows PowerShell")
class WindowsSetupTests(unittest.TestCase):
    def run_setup(self, script):
        with tempfile.TemporaryDirectory() as directory:
            tools = Path(directory) / "tools"
            tools.mkdir()
            shutil.copy(Path(__file__).resolve().parents[1] / "tools/setup_windows.ps1", tools)
            result = subprocess.run(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                 r". .\tools\setup_windows.ps1 libraryExplorer; " + script],
                cwd=directory, text=True, capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_older_windows(self):
        self.run_setup(r"""
            function Get-ItemProperty { [pscustomobject]@{ CurrentBuildNumber=9600; InstallationType='Client' } }
            try {
                Test-WindowsSupport
                throw 'Expected an unsupported Windows error'
            } catch {
                if ("$_" -notlike '*64-bit Windows 10*') { throw }
            }
            function Get-ItemProperty { [pscustomobject]@{ CurrentBuildNumber=19045; InstallationType='Client' } }
            Test-WindowsSupport
        """)

    def test_existing_install_skips_downloads(self):
        self.run_setup(r"""
            function Test-Interpreter { return $true }
            function Test-ChromeInstalled { return $true }
            function Install-SignedProgram { throw 'Unexpected installer' }
            function Get-SetupDownload { throw 'Unexpected download' }
            function Initialize-Packages { Write-Output 'packages' }
            function Invoke-UpdateStub { }
            $python = 'Invoke-UpdateStub'
            New-Item yolo26s-sem.pt -ItemType File
            $env:windir = "$PWD"
            New-Item System32 -ItemType Directory
            New-Item System32\msvcp140.dll,System32\vcruntime140_1.dll -ItemType File
            Start-Setup
        """)

    def test_missing_prerequisites(self):
        self.run_setup(r"""
            $script:installed = @()
            function Install-SignedProgram($name) { $script:installed += $name }
            function Test-Interpreter { return ($script:installed -contains 'Python 3.12') }
            function Test-ChromeInstalled { return ($script:installed -contains 'Google Chrome') }
            function Initialize-Packages { $script:installed += 'packages' }
            function Initialize-Model { $script:installed += 'model' }
            function New-ProjectEnvironment { $script:installed += 'venv' }
            function Invoke-UpdateStub { }
            $python = 'Invoke-UpdateStub'
            $env:windir = "$PWD"
            $env:LOCALAPPDATA = "$PWD"
            Start-Setup
            if (($script:installed -join ',') -ne 'Python 3.12,venv,Google Chrome,Microsoft Visual C++ x64,packages,model') {
                throw "Unexpected setup order $script:installed"
            }
        """)

    def test_invalid_installer_rejected(self):
        self.run_setup(r"""
            function Get-SetupDownload($url, $file) { Set-Content $file 'invalid' }
            function Start-Process { throw 'Unverified installer ran' }
            try {
                Install-SignedProgram 'Test' 'unused' 'Google LLC' '/silent'
                throw 'Expected verification failure'
            } catch {
                if ("$_" -notlike '*verify the signature*') { throw }
                Write-Output 'Unverified installer blocked'
            }
        """)
