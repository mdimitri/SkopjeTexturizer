"""Optional Windows startup update, using only Python's standard library."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__:
    from . import zip_update
else:
    # The launchers use isolated Python (-I), which excludes the script directory.
    sys.path.insert(0, str(ROOT / "tools"))
    import zip_update
APPS = {"imageCapture": ("Image Capture", "#0856bd"),
        "libraryExplorer": ("Library Explorer", "#56299a")}


def git(*args, timeout=6):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="Never",
               GIT_MERGE_AUTOEDIT="no")
    env.setdefault("GIT_SSH_COMMAND", "ssh -o BatchMode=yes")
    return subprocess.run(
        ["git", *args], cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
        capture_output=True, text=True, errors="replace", timeout=timeout,
        check=True,
    ).stdout.strip()


@dataclass(frozen=True)
class Update:
    branch: str
    remote: str
    ref: str
    current: str
    target: str
    archive: bool = False


def check():
    if not (ROOT / ".git").exists():
        current = zip_update.installed(ROOT)
        target = zip_update.latest(current)
        if target == current:
            return None
        return Update("main", "GitHub", "refs/heads/main", current, target, True)
    branch = git("symbolic-ref", "--short", "HEAD")
    remote = git("config", "--get", f"branch.{branch}.remote")
    ref = git("config", "--get", f"branch.{branch}.merge")
    if remote == "." or not ref.startswith("refs/heads/"):
        return None
    current = git("rev-parse", "HEAD")
    line = git("ls-remote", "--refs", "--exit-code", "--", remote, ref)
    target, found = line.split()
    if found != ref or target == current:
        return None
    # A local branch ahead of its upstream needs no update.
    try:
        git("merge-base", "--is-ancestor", target, current)
        return None
    except subprocess.CalledProcessError:
        # The new commit usually isn't downloaded yet.
        return Update(branch, remote, ref, current, target)


def sync(update):
    if update.archive:
        return zip_update.sync(ROOT, update.current, update.target)
    git("fetch", "--no-tags", "--no-recurse-submodules", "--",
        update.remote, update.ref, timeout=600)
    if (git("rev-parse", "FETCH_HEAD") != update.target
            or git("symbolic-ref", "--short", "HEAD") != update.branch
            or git("rev-parse", "HEAD") != update.current):
        raise RuntimeError("The branch changed during the update. Try again on the next launch.")
    try:
        git("merge-base", "--is-ancestor", update.current, update.target)
    except subprocess.CalledProcessError as exc:
        raise RuntimeError("Local and remote history differ. Sync manually with Git.") from exc
    # Let Git reject overlapping edits. Never reset, stash or discard ignored files.
    git("merge", "--ff-only", "--no-autostash", "--no-overwrite-ignore",
        update.target, timeout=None)


def prompt(app, update):
    import tkinter as tk
    from tkinter import ttk

    title, accent = APPS[app]
    window = tk.Tk()
    window.title(f"{title}  |  SkopjeTexturizer")
    window.resizable(False, False)
    window.configure(bg="white", padx=28, pady=24)
    icon = ROOT / "assets" / (app + ".ico")
    if icon.exists():
        window.iconbitmap(str(icon))

    def label(text, size, color, weight="normal"):
        widget = tk.Label(window, text=text, font=("Segoe UI", size, weight),
                          bg="white", fg=color, justify="left", anchor="w")
        widget.pack(fill="x", pady=(0, 10))
        return widget

    label(title.upper(), 10, accent, "bold")
    heading = label("An update is available", 18, "#172338", "bold")
    body = label("Update both apps in this folder before opening " + title +
                 "?\nIf you skip it, we'll ask again next time.", 11, "#384960")
    width = body.winfo_reqwidth()
    body.configure(wraplength=width)
    versions = label(f"{update.remote}/{update.ref[11:]}    "
                     f"{update.current[:8]}  →  {update.target[:8]}", 10, "#52637a")
    versions.configure(wraplength=width)
    actions = tk.Frame(window, bg="white")
    actions.pack(fill="x", pady=(12, 0))

    def close(event=None):
        window.destroy()

    def finish(future):
        if not future.done():
            window.after(100, finish, future)
            return
        progress.stop()
        progress.destroy()
        try:
            future.result()
        except Exception as exc:
            print(getattr(exc, "stderr", None) or exc)
            heading.configure(text="Couldn't finish the update")
            body.configure(text=(str(exc) if isinstance(exc, RuntimeError) else
                           "Check your connection and close other app windows. See the command window for details."))
            versions.configure(text="You can try again on the next launch.")
            skip.configure(text="Continue to " + title)
            skip.pack(side="right")
            window.protocol("WM_DELETE_WINDOW", close)
            window.bind("<Escape>", close)
            return
        heading.configure(text="Update complete")
        body.configure(text="Opening " + title + "...")
        window.after(900, close)

    def start():
        window.protocol("WM_DELETE_WINDOW", lambda: None)
        window.unbind("<Escape>")
        accept.pack_forget()
        skip.pack_forget()
        heading.configure(text="Updating both apps...")
        body.configure(text=title + " will open automatically when the sync finishes.")
        progress.pack(fill="x")
        progress.start()
        finish(worker.submit(sync, update))

    progress = ttk.Progressbar(actions, mode="indeterminate")
    style = dict(font=("Segoe UI", 10, "bold"), relief="flat", padx=16, pady=9,
                 cursor="hand2", borderwidth=0)
    accept = tk.Button(actions, text="Update and sync", command=start,
                       bg=accent, fg="white", **style)
    accept.pack(side="right")
    skip = tk.Button(actions, text="Use current version", command=close,
                     bg="#eaf0f6", fg="#182b45", **style)
    skip.pack(side="right", padx=(0, 12))
    window.bind("<Escape>", close)
    window.update_idletasks()
    x = (window.winfo_screenwidth() - window.winfo_reqwidth()) // 2
    y = (window.winfo_screenheight() - window.winfo_reqheight()) // 2
    window.geometry(f"+{max(x, 0)}+{max(y, 0)}")
    window.lift()
    skip.focus_set()
    with ThreadPoolExecutor(max_workers=1) as worker:
        window.mainloop()


if __name__ == "__main__":
    print("Checking for updates...", flush=True)
    try:
        if not (ROOT / ".git").exists():
            zip_update.recover(ROOT)
        update = check()
        if update:
            prompt(sys.argv[1], update)
    except Exception as exc:
        # A missing Git installation, network or desktop must never block launch.
        print(f"Update check unavailable ({exc}).")
    if (ROOT / zip_update.PENDING).exists() and not (ROOT / ".git").exists():
        print("Recovery incomplete. Close both apps and retry before continuing.")
        sys.exit(2)
