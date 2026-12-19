"""Shared setup after the batch launcher has found or installed Python."""
from contextlib import contextmanager
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen
import uuid

ROOT = Path(__file__).resolve().parents[1]
PYTHON = ROOT / ".venv/Scripts/python.exe"
MODULES = ("torch torchvision ultralytics cv2 scipy numpy PIL psutil fastapi uvicorn "
           "shapely httpx playwright py_straight_skeleton python_multipart transformers huggingface_hub")
MODEL = "yolo26s-sem.pt"
MODEL_HASH = "bc3e2152329831303de83e1af91d4b57d547e8794de8bb6edb1f2a622d1d5435"


@contextmanager
def setup_lock():
    import msvcrt
    folder = ROOT / "cache"
    folder.mkdir(exist_ok=True)
    with (folder / "windows-setup.lock").open("a+b") as lock:
        lock.seek(0)
        for attempt in range(3600):
            try:
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                if not attempt:
                    print("Waiting for the other launcher to finish setup...", flush=True)
                time.sleep(1)
        else:
            raise RuntimeError("Another setup is still running. Close it and retry.")
        yield  # Closing the file releases the lock, including on process exit.


def download(url, dest):
    for attempt in range(3):
        try:
            with urlopen(url, timeout=120) as source, dest.open("wb") as file:
                shutil.copyfileobj(source, file)
            return
        except OSError:
            if attempt == 2:
                raise
            print("Download interrupted. Retrying...", flush=True)
            time.sleep(2)


def install(name, url, publisher, options):
    print(f"Installing {name}...", flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "installer.exe"
        download(url, path)
        # Windows checks Authenticode and launches signed vendor installers with UAC.
        command = r"""
        $ErrorActionPreference='Stop'
        $env:PSModulePath=$PSHOME+'\Modules'
        $sig=Get-AuthenticodeSignature -LiteralPath $env:INSTALLER_PATH
        if ($sig.Status -ne 'Valid' -or
            $sig.SignerCertificate.GetNameInfo('SimpleName',$false) -ne $env:INSTALLER_PUBLISHER) {
            throw 'Installer signature verification failed'
        }
        $p=Start-Process -FilePath $env:INSTALLER_PATH -ArgumentList $env:INSTALLER_OPTIONS -Wait -PassThru -WindowStyle Hidden
        exit $p.ExitCode
        """
        result = subprocess.run(
            [str(Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"),
             "-NoProfile", "-NonInteractive", "-Command", command],
            env=dict(os.environ, INSTALLER_PATH=str(path), INSTALLER_PUBLISHER=publisher,
                     INSTALLER_OPTIONS=options))
        if result.returncode == 3010:
            raise RuntimeError(f"Restart Windows to finish installing {name}, then launch again.")
        if result.returncode:
            raise RuntimeError(f"{name} setup failed ({result.returncode}). Install {name} and retry.")


def initialize_python():
    if Path(sys.executable) == PYTHON:
        return
    # Another launcher may have created the environment while we waited.
    if PYTHON.is_file():
        try:
            probe = ("import sys,venv,tkinter,ensurepip,pip; "
                     "sys.exit(not (sys.maxsize > 2**32 and (3,10) <= sys.version_info[:2] <= (3,13)))")
            if subprocess.run([PYTHON, "-I", "-c", probe]).returncode == 0:
                return
        except OSError:
            pass
    if Path(".venv").exists():
        backup = ".venv-backup-" + uuid.uuid4().hex
        print(f"Saving the unusable environment as {backup}", flush=True)
        Path(".venv").rename(backup)
    print("Creating a private Python environment...", flush=True)
    subprocess.run([sys.executable, "-I", "-m", "venv", ".venv"], check=True)


def check_prerequisites():
    def chrome():
        return any((Path(os.environ[key]) / "Google/Chrome/Application/chrome.exe").is_file()
                   for key in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA") if key in os.environ)
    if not chrome():
        install("Google Chrome", "https://dl.google.com/chrome/install/latest/chrome_installer.exe",
                "Google LLC", "/silent /install")
        if not chrome():
            raise RuntimeError("Chrome was not found after setup. Install Google Chrome and retry.")
    system = Path(os.environ["SystemRoot"]) / "System32"
    if not all((system / dll).is_file() for dll in ("msvcp140.dll", "vcruntime140_1.dll")):
        install("Microsoft Visual C++ x64", "https://aka.ms/vs/17/release/vc_redist.x64.exe",
                "Microsoft Corporation", "/install /quiet /norestart")


def packages():
    stamp = Path(".venv/skopje-requirements.txt")
    digest = hashlib.sha256(Path("requirements.txt").read_bytes()).hexdigest()
    probe = ("import importlib.util as u,sys; "
             f"sys.exit(not all(u.find_spec(n) for n in {MODULES!r}.split()))")
    if (stamp.exists() and stamp.read_bytes().strip().lower() == digest.encode()
            and subprocess.run([PYTHON, "-I", "-c", probe]).returncode == 0):
        return
    print("Installing missing packages. The first run may take several minutes.", flush=True)
    pip = [PYTHON, "-I", "-m", "pip", "install", "--prefer-binary", "--no-compile",
           "--timeout", "60", "--retries", "4"]
    smi = shutil.which("nvidia-smi.exe")
    if smi and not Path(".venv/Lib/site-packages/torch").exists():
        output = subprocess.run([smi], capture_output=True, text=True, errors="replace").stdout
        match = re.search(r"CUDA Version:\s*(\d+)\.(\d+)", output)
        if match and (version := tuple(map(int, match.groups()))) >= (12, 6):
            build = "cu128" if version >= (12, 8) else "cu126"
            if subprocess.run(pip + ["torch", "torchvision", "--index-url",
                                     f"https://download.pytorch.org/whl/{build}"]).returncode:
                print("GPU download failed. Continuing with standard packages.")
    subprocess.run(pip + ["-r", "requirements.txt"], check=True)
    subprocess.run([PYTHON, "-I", "-m", "pip", "check"], check=True)
    subprocess.run([PYTHON, "-I", "-c", "import torch, torchvision, cv2, scipy, shapely, "
                    "fastapi, uvicorn, playwright.sync_api, py_straight_skeleton"], check=True)
    stamp.write_text(digest, encoding="ascii")


def model():
    if Path(MODEL).is_file():
        return
    print("Downloading the building segmentation model...", flush=True)
    part = Path(".venv/yolo26s-sem.part")
    download(f"https://github.com/ultralytics/assets/releases/download/v8.4.0/{MODEL}", part)
    if hashlib.sha256(part.read_bytes()).hexdigest() != MODEL_HASH:
        raise RuntimeError("Model verification failed.")
    part.rename(MODEL)


def setup(app):
    windows = sys.getwindowsversion()
    if windows.build < 10240:
        raise RuntimeError("Setup requires Windows 10 x64 or later.")
    if windows.product_type == 1 and windows.build < 22000:
        print("Windows 10 detected. Street View automation may require Windows 11.")
    initialize_python()
    subprocess.run([PYTHON, "-I", "tools/startup_update.py", app], check=True)
    if Path(".skopje-pending").exists():
        raise RuntimeError("Recovery incomplete. Close both apps and retry. Keep .skopje-pending.")
    print("[2/4] Checking Chrome and Windows libraries...", flush=True)
    check_prerequisites()
    print("[3/4] Checking Python packages...", flush=True)
    packages()
    print("[4/4] Checking model files...", flush=True)
    try:
        model()
    except Exception as exc:
        print(f"Segmentation unavailable. Will retry next time. {exc}")
    print(f"Ready. Opening {app}...")


if __name__ == "__main__":
    os.chdir(ROOT)
    os.environ.update(PIP_DISABLE_PIP_VERSION_CHECK="1", PIP_NO_INPUT="1")
    try:
        with setup_lock():
            setup(sys.argv[1])
    except Exception as exc:
        sys.exit(f"Setup stopped. {exc}")
