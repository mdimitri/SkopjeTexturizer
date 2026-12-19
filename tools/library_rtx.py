"""Run the Library and Facade Atlas together in high-performance Chrome."""

import os
import subprocess
import threading
import time
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Depends
from fastapi.staticfiles import StaticFiles

from backend.grammar.api import router
from backend.facade_atlas import api as atlas

ROOT = Path(__file__).resolve().parents[1]
# A stable origin preserves the explorer's saved designs between launches.
PORT = 8175
URL = f"http://127.0.0.1:{PORT}/static/grammar/explorer.html?build=novo-recipes-1"


def create_app():
    os.environ.setdefault("SKOPJE_RTX_DISTRICTS","1")
    app = FastAPI()
    atlas.store.init()
    app.include_router(atlas.router)
    # One server, one Chrome profile. The optional archived pilot has its own
    # immutable survey IDs, manual revisions, caches and worker logs.
    pilot = (atlas.store.PILOT_HOME / "atlas.sqlite").is_file() and atlas.store.HOME != atlas.store.PILOT_HOME
    if pilot:
        with atlas.store.use_pilot():
            atlas.store.init()
        app.include_router(atlas.router,prefix="/pilot",dependencies=[Depends(atlas.store.pilot_workspace)])

    @app.get("/atlas-workspaces")
    def workspaces():
        return {"pilot": pilot}
    app.include_router(router)
    class LibraryFiles(StaticFiles):
        async def get_response(self, path, scope):
            response = await super().get_response(path, scope)
            if path.endswith((".html", ".js", ".css")):
                response.headers["Cache-Control"] = "no-cache, must-revalidate"
            return response

    app.mount("/static", LibraryFiles(directory=ROOT / "frontend"))
    return app


def launch(*, check=False):
    app = create_app()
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
