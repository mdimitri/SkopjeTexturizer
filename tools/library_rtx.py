"""Run just the building explorer in its own high-performance Chrome process."""

import os
import subprocess
import threading
import time
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from backend.grammar.api import router

ROOT = Path(__file__).resolve().parents[1]
# A stable origin preserves the explorer's saved designs between launches.
PORT = 8175
URL = f"http://127.0.0.1:{PORT}/static/grammar/explorer.html"


def launch(*, check=False):
    app = FastAPI()
    app.include_router(router)
    app.mount("/static", StaticFiles(directory=ROOT / "frontend"))
    server = uvicorn.Server(
        uvicorn.Config(app, host="127.0.0.1", port=PORT, log_level="warning")
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    try:
        while not server.started:
            if not thread.is_alive():
                raise SystemExit(
                    f"Could not start the explorer on port {PORT}. Check for another open library window."
                )
            time.sleep(0.05)
        chrome = next(
            (
                exe
                for key in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")
                if key in os.environ
                and (
                    exe := Path(os.environ[key])
                    / "Google/Chrome/Application/chrome.exe"
                ).is_file()
            ),
            None,
        )
        if not chrome:
            raise SystemExit("Install Google Chrome to use the RTX launcher.")
        args = [
            "--force_high_performance_gpu",
            "--no-first-run",
            "--disable-background-mode",
        ]
        if check:
            from playwright.sync_api import sync_playwright

            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=chrome, args=args)
                page = browser.new_page()
                page.goto(URL)
                page.wait_for_selector(
                    "#download[href]", state="attached", timeout=60000
                )
                page.wait_for_selector(
                    "#preview-progress", state="hidden", timeout=60000
                )
                print(page.text_content("#gpu-status"))
                print(page.text_content("#stats"))
                browser.close()
        else:
            profile = (
                Path(os.environ["LOCALAPPDATA"]) / "SkopjeTexturizer" / "LibraryChrome"
            )
            print("Close the explorer window to stop this local server.")
            # A dedicated process prevents an already-running Chrome from ignoring
            # the GPU flag. Native Chrome handles Save As and downloaded assets.
            subprocess.run(
                [
                    chrome,
                    *args,
                    f"--user-data-dir={profile}",
                    f"--app={URL}",
                    "--start-maximized",
                ],
                check=True,
            )
    finally:
        server.should_exit = True
        thread.join(timeout=5)


if __name__ == "__main__":
    launch()
