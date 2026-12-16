"""Pictures of buildings in the app's own 3D viewer, without starting the app.

Needs Playwright and Chrome (both only for this tool).
"""
from __future__ import annotations

import io
import json
import mimetypes
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np

from ..models import BuildingPrism

FRONTEND = Path(__file__).resolve().parents[2] / "frontend"
KEEP = {"id", "footprint_local", "fitted_footprint_local", "height", "osm_height", "facades", "facade_elements", "fitted_axes", "centroid_local",
        "status"}


class Camera:
    """Keep one open while taking many pictures."""

    def __init__(self, width: int = 640, height: int = 640):
        self.size = {"width": width, "height": height}

    def __enter__(self) -> "Camera":
        from playwright.sync_api import sync_playwright
        self.tool = sync_playwright().start()
        self.browser = self.tool.chromium.launch(channel="chrome", args=["--use-angle=d3d11", "--enable-gpu"])
        self.page = self.browser.new_page(viewport=self.size)
        self.errors: List[str] = []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.route("http://preview.localhost/**", self._serve)
        self.page.goto("http://preview.localhost/static/grammar/stage.html")
        self.page.wait_for_function("window.stage")
        return self

    def __exit__(self, *_: Any) -> None:
        # Chrome can take a minute to close on some machines, so save pictures before leaving the ``with`` block.
        self.browser.close()
        self.tool.stop()

    @staticmethod
    def _serve(route: Any) -> None:
        path = FRONTEND / route.request.url.split("/static/")[-1].split("?")[0]
        if path.is_file():
            kind = "text/javascript" if path.suffix in (".js", ".mjs") else mimetypes.guess_type(path.name)[0] or "text/plain"
            route.fulfill(body=path.read_bytes(), content_type=kind)
        else:
            route.fulfill(status=404, body="")

    def shoot(self, buildings: Sequence[BuildingPrism], azimuth: float = 215, elevation: float = 24, zoom: float = 1.0) -> np.ndarray:
        """RGB picture; ``azimuth`` is the compass direction to look from."""
        from PIL import Image
        data = [json.loads(b.model_dump_json(include=KEEP)) for b in buildings]
        self.page.evaluate(
            """([b, a, e, z]) => new Promise((resolve, reject) => {
              stage.show(b, null, null, {
                onError: reject,
                onComplete() {
                  stage.look(a, e, z);
                  requestAnimationFrame(() => requestAnimationFrame(() => resolve(true)));
                }
              });
            })""",
            [data, azimuth, elevation, zoom],
        )
        if self.errors:
            raise RuntimeError(self.errors[0])
        return np.asarray(Image.open(io.BytesIO(self.page.screenshot(timeout=120_000))).convert("RGB"))


def facing(building: BuildingPrism, turn: float = 30.0) -> float:
    """Compass direction that shows the longest wall, a little from the side."""
    wall = max(building.facades, key=lambda f: f.length)
    return float(np.degrees(np.arctan2(wall.normal[0], wall.normal[1]))) + turn
