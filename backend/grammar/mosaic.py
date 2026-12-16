"""Review sheet of the 22 review buildings: photo, v1 and the new fit, in 3D and as a flat elevation.

    .venv\\Scripts\\python.exe -m backend.grammar.mosaic

Writes ``cache/grammar/22-grammar.jpg`` and one picture per area beside it. Needs the saved photos and fits.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Sequence

import cv2
import numpy as np

from ..config import CACHE_DIR
from ..models import BuildingPrism
from .draw import draw_wall
from .evidence import SCALE, load_views, register, usable
from .run import load_fit, prisms
from .v1_run import REVIEW, load_area

OUT = CACHE_DIR / "grammar"
CELL = (500, 380)
SOURCES = {"recognised": "v1 design kept", "redesigned": "new design", "terraces": "new design, terraced blocks"}
DARK, LIGHT = (21, 31, 46), (235, 235, 235)


def elevation(blocks: Sequence[BuildingPrism], wall: Any, height: float) -> np.ndarray:
    """Every block's walls that lie on one wall of the building, side by side where they stand."""
    along = (np.array(wall.p1) - wall.p0) / wall.length
    canvas = np.full((round(height * SCALE), round(wall.length * SCALE), 3), LIGHT, np.uint8)
    for block in blocks:
        for face in block.facades:
            start, end = np.array(face.p0) - wall.p0, np.array(face.p1) - wall.p0
            if np.dot(face.normal, wall.normal) < 0.99 or max(abs(start @ np.array(wall.normal)), abs(end @ np.array(wall.normal))) > 0.3:
                continue
            picture = draw_wall(block, face, SCALE)[0].clip(0, 255).astype(np.uint8)
            left = max(0, round(float(min(start @ along, end @ along)) * SCALE))
            picture = picture[-canvas.shape[0]:, :canvas.shape[1] - left]
            top = canvas.shape[0] - picture.shape[0]
            canvas[top:, left:left + picture.shape[1]] = picture
    return canvas


def fit_in(image: np.ndarray) -> np.ndarray:
    out = np.full((CELL[1], CELL[0], 3), LIGHT, np.uint8)
    s = min(CELL[0] / image.shape[1], CELL[1] / image.shape[0])
    small = cv2.resize(image, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)[:CELL[1], :CELL[0]]
    y, x = (CELL[1] - small.shape[0]) // 2, (CELL[0] - small.shape[1]) // 2
    out[y:y + small.shape[0], x:x + small.shape[1]] = small
    return out


def tile(title: str, note: str, pictures: List[np.ndarray]) -> np.ndarray:
    gap, head, label = 10, 62, 24
    out = np.full((head + 2 * (label + CELL[1] + gap), 3 * (CELL[0] + gap) + gap, 3), DARK, np.uint8)
    cv2.putText(out, title, (gap, 26), cv2.FONT_HERSHEY_DUPLEX, 0.8, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.putText(out, note, (gap, 51), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (150, 205, 235), 1, cv2.LINE_AA)
    names = ("Photo", "v1, 3D", "New result, 3D", "Photo, straightened", "v1, elevation", "New result, elevation")
    for k, (name, picture) in enumerate(zip(names, pictures)):
        y, x = head + (k // 3) * (label + CELL[1] + gap), gap + (k % 3) * (CELL[0] + gap)
        cv2.putText(out, name, (x, y + 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
        out[y + label:y + label + CELL[1], x:x + CELL[0]] = fit_in(picture)
    return out


def photo_of(cameras: Dict[str, Any], name: str) -> np.ndarray:
    path = Path(cameras[name].image_path)
    return cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)[..., ::-1]


def main() -> None:
    from ..state_store import WorkspaceState
    from .shoot import Camera, facing
    rows = []
    with Camera(2 * CELL[0], 2 * CELL[1]) as camera:
        for area, names in REVIEW.items():
            state = WorkspaceState()
            state.restore_session(area)
            v1, fits, pair = load_area(area)[0], load_fit(area), []
            for name in names:
                building, blocks = v1[name], prisms(area, name)
                views = {i: usable(v) for i, v in load_views(area, name).items()}
                # The wall with the most photographed area, in its clearest photo.
                index = max(views, key=lambda i: max((v.seen.mean() * v.seen.size for v in views[i]), default=0))
                wall = next(f for f in building.facades if f.index == index)
                view = max(register(views[index]), key=lambda v: v.seen.mean())
                straight = np.where(view.seen[..., None], view.rgb, 205).clip(0, 255).astype(np.uint8)
                angle = facing(building.model_copy(update={"facades": [wall]}))
                height = max(b.height for b in blocks)
                how = fits[name]["how"]
                types = sorted({w.replace("read", "tidied photo reading").replace("_", " ") for w in how["walls"].values()} - {"v1"})
                note = f"{name}  wall {index}   {SOURCES[how['source']]}" + (f": {', '.join(types)}" if types and how["source"] == "redesigned" else "")
                copies = sorted(i for i, w in how["walls"].items() if w.startswith("copy"))
                note += f", patchy walls replaced: {' '.join(copies)}" if copies else ""
                pair.append(tile(area.replace("_", " "), note, [
                    photo_of(state.cameras, view.camera), camera.shoot([building], angle, 14, 1.35), camera.shoot(blocks, angle, 14, 1.35),
                    straight, elevation([building], wall, building.height), elevation(blocks, wall, height)]))
                print(note, flush=True)
            rows.append(np.hstack(pair))
            cv2.imencode(".jpg", rows[-1][..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tofile(OUT / f"22-{area}.jpg")
        cv2.imencode(".jpg", np.vstack(rows)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 85])[1].tofile(OUT / "22-grammar.jpg")
        print("saved", OUT / "22-grammar.jpg", flush=True)
        os._exit(0)  # Chrome can take a minute to close here


if __name__ == "__main__":
    main()
