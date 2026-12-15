"""Tests whether presets carry over: learn a type without one building, then apply it to that building.

    .venv\\Scripts\\python.exe -m backend.grammar.transfer

Compares with v1's own result for the building that was left out. v1 is the yardstick here, not the photos.
"""
from __future__ import annotations

from typing import Dict, List

import cv2
import numpy as np

from ..config import CACHE_DIR
from ..models import BuildingPrism
from .convert import to_v1
from .draw import draw_wall
from .layout import LayoutError
from .presets import apply_preset, collect, learn


def agreement(a: BuildingPrism, b: BuildingPrism) -> Dict[str, float]:
    """Overlap of openings, and how many windows b has per window of a."""
    both = either = 0
    count = lambda x: max(1, sum(e.family == "window" and e.mount == "facade" for e in x.facade_elements))
    for f, g in zip(a.facades, b.facades):
        x, y = draw_wall(a, f, 10)[1] == 1, draw_wall(b, g, 10)[1] == 1
        both, either = both + int((x & y).sum()), either + int((x | y).sum())
    return {"overlap": both / max(1, either), "windows": count(b) / count(a)}


def main() -> None:
    sheet: List[np.ndarray] = []
    for name, buildings in collect().items():
        for held in buildings if len(buildings) > 1 else []:
            preset = learn([b for b in buildings if b is not held])
            try:
                result = to_v1(apply_preset(preset, held), held)
            except LayoutError as exc:
                print(f"{name:45}{held.id:15} does not fit: {exc}", flush=True)
                continue
            r = agreement(held, result)
            print(f"{name:45}{held.id:15} window overlap {r['overlap']:.2f}  window count {r['windows']:.2f}x", flush=True)
            if held is buildings[0]:
                wall = max(held.facades, key=lambda f: f.length).index
                pair = [draw_wall(b, b.facades[wall], 12)[0] for b in (held, result)]
                tile = np.full((420, 1000, 3), 255, np.uint8)
                for k, image in enumerate(pair):
                    s = min(380 / image.shape[0], 480 / image.shape[1])
                    small = cv2.resize(image, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
                    tile[30:30 + small.shape[0], 10 + 495 * k:10 + 495 * k + small.shape[1]] = small
                cv2.putText(tile, f"{name}: v1 | preset from its siblings", (10, 20), 0, 0.5, (0, 0, 0), 1, cv2.LINE_AA)
                sheet.append(tile)
    if len(sheet) % 2:
        sheet.append(np.full_like(sheet[0], 255))
    image = np.vstack([np.hstack(sheet[i:i + 2]) for i in range(0, len(sheet), 2)])
    cv2.imwrite(str(CACHE_DIR / "grammar" / "transfer.png"), image[..., ::-1])


if __name__ == "__main__":
    main()
