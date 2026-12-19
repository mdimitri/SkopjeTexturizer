"""GitHub source ZIP updates. No Git client, credentials or installed packages."""
import hashlib
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path, PureWindowsPath
import re
import stat
import time
from tempfile import TemporaryDirectory
from urllib.parse import quote
from urllib.request import Request, urlopen

REPO = "mdimitri/SkopjeTexturizer"
API = f"https://api.github.com/repos/{REPO}"
VERSION = ".skopje-version.txt"
PENDING = ".skopje-pending"
PROGRAMS = {"run.py", "requirements.txt", "README.md", "imageCapture.bat",
            "imageCapture.exe", "libraryExplorer.bat", "libraryExplorer.exe"}
FOLDERS = {"backend", "frontend", "tools", "assets", "overfittedExports"}


def revision(value):
    if not re.fullmatch("[0-9a-f]{40}", value):
        raise RuntimeError("The ZIP version is missing or invalid. Extract a fresh GitHub ZIP.")
    return value


def request(url, timeout):
    return urlopen(Request(url, headers={"User-Agent": "SkopjeTexturizer-updater"}), timeout=timeout)


def latest(current):
    # A cached branch response can lag behind a freshly downloaded ZIP.
    with request(f"{API}/git/ref/heads/main?t={int(time.time())}", 8) as response:
        target = revision(json.load(response)["object"]["sha"])
    if target != current:
        url = f"{API}/compare/{revision(current)}...{target}?per_page=1"
        with request(url, 8) as response:
            if json.load(response)["status"] != "ahead":
                return current
    return target


def installed(root):
    return revision((root / VERSION).read_text(encoding="ascii").strip())


def managed(name):
    return name in PROGRAMS or name.partition("/")[0] in FOLDERS


def local(root, name):
    parts = name.split("/")
    path = root
    if not managed(name) and name != VERSION:
        raise RuntimeError("Unexpected update path.")
    for part in parts:
        if (not part or part.endswith((".", " ")) or PureWindowsPath(part).is_reserved()
                or re.search(r'[\\:*?"<>|\x00-\x1f]', part)):
            raise RuntimeError("Invalid Windows path in update.")
        path /= part
        try:
            info = path.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise RuntimeError(f"Update stopped at a linked file or folder: {name}")
    return path


def tree(commit):
    with request(f"{API}/git/trees/{revision(commit)}?recursive=1", 30) as response:
        data = json.load(response)
    if data["truncated"]:
        raise RuntimeError("GitHub returned an incomplete file list. Try again later.")
    result = {}
    for entry in data["tree"]:
        name = entry["path"]
        if entry["type"] == "tree" or not managed(name):
            continue
        if entry["mode"] not in ("100644", "100755"):
            raise RuntimeError(f"Unsupported file type: {name}")
        result[name] = revision(entry["sha"])
    if not PROGRAMS.issubset(result) or len({n.casefold() for n in result}) != len(result):
        raise RuntimeError("The release is incomplete or has conflicting Windows filenames.")
    return result


def blob(data):
    # GitHub's tree API identifies file contents using Git blob IDs.
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def file_id(path):
    if not path.exists():
        return None
    if not path.is_file():
        raise RuntimeError(f"A folder is in the way: {path.name}")
    return blob(path.read_bytes())


def download(commit, name, dest, expected):
    url = f"https://raw.githubusercontent.com/{REPO}/{revision(commit)}/{quote(name)}"
    with request(url, 90) as response:
        data = response.read()
    if blob(data) != expected:
        raise RuntimeError(f"Download verification failed for {name}. Please retry.")
    dest.write_bytes(data)


def conflict(name):
    return RuntimeError(f"Local changes to {name} were kept. Move or back up your edits before retrying.")


def recover(root):
    """Undo an interrupted transaction before checking the network, even offline."""
    pending = root / PENDING
    if not pending.exists():
        return
    info = pending.lstat()
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
        raise RuntimeError("The recovery folder is a link. Cannot restore safely.")
    plan = json.loads((pending / "plan.json").read_text(encoding="utf-8"))
    if not plan or plan[-1][0] != VERSION:
        raise RuntimeError("Invalid update journal.")
    expected = {"plan.json"} | {f"{i}.{ext}" for i in range(len(plan)) for ext in ("new", "old")}
    if any(p.name not in expected or not p.is_file() for p in pending.iterdir()):
        raise RuntimeError("Unexpected files in the recovery folder.")
    with TemporaryDirectory(dir=root) as tmp:
        for i in reversed(range(len(plan))):
            name, before, after = plan[i]
            path = local(root, name)
            current = file_id(path)
            if current == before:
                continue
            if (pending / f"{i}.new").exists():
                # This replacement never ran. Preserve edits made during download.
                continue
            if current != after:
                raise conflict(name)
            if before is None:
                path.unlink()
            else:
                saved = pending / f"{i}.old"
                if file_id(saved) != before:
                    raise RuntimeError(f"Backup unavailable for {name}.")
                restore = Path(tmp) / "restore"
                restore.write_bytes(saved.read_bytes())
                os.replace(restore, path)
        pending.rename(Path(tmp) / "recovered")


def sync(root, current, target):
    if installed(root) != current:
        raise RuntimeError("The installed version changed. Launch again to retry.")
    old, new = tree(current), tree(target)
    with TemporaryDirectory(dir=root) as tmp:
        stage = Path(tmp) / "stage"
        stage.mkdir()
        plan = []
        for name in sorted(old.keys() | new.keys()):
            before, after = old.get(name), new.get(name)
            if before == after:
                continue
            # Keep retired library data and all user-created files.
            if after is None and name.startswith("overfittedExports/"):
                continue
            path = local(root, name)
            existing = file_id(path)
            if existing == after:
                continue
            if existing != before:
                raise conflict(name)
            plan.append((name, before, after))

        version = local(root, VERSION)
        stamp = (target + "\n").encode("ascii")
        plan.append((VERSION, file_id(version), blob(stamp)))
        downloads = []
        for i, (name, before, after) in enumerate(plan):
            path = local(root, name)
            if before is not None:
                saved = stage / f"{i}.old"
                saved.write_bytes(path.read_bytes())
                if file_id(saved) != before:
                    raise conflict(name)
            dest = stage / f"{i}.new"
            if name == VERSION:
                dest.write_bytes(stamp)
            elif after is not None:
                downloads.append((target, name, dest, after))
        with ThreadPoolExecutor(max_workers=4) as pool:
            for job in [pool.submit(download, *args) for args in downloads]:
                job.result()

        # Publish the complete rollback journal before changing any program file.
        (stage / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
        pending = root / PENDING
        stage.rename(pending)
        try:
            for i, (name, before, after) in enumerate(plan):
                path = local(root, name)
                if file_id(path) != before:
                    raise conflict(name)
                if after is None:
                    path.unlink()
                else:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    os.replace(pending / f"{i}.new", path)
            pending.rename(stage)
        except Exception:
            recover(root)
            raise
