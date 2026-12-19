"""Which building type looks most like the photos of a building?

    .venv\\Scripts\\python.exe -m backend.grammar.recognise

Tries family representatives on saved buildings outside the review set, with each type's colours matched to
the photo, so that only the layout decides. Writes ``cache/grammar/recognise.json`` and a picture.
"""
from __future__ import annotations

import json
from typing import Any, Dict, List, Tuple

import cv2
import numpy as np

from ..config import CACHE_DIR
from .compose import compose, preset
from .families import representatives, refine_candidates, scale_range
from .evidence import Judge, load_views, parallel, register, usable
from .fitter import cut_to, find_floors, fuse, preset_faces, raster, recolor, sized
from .layout import LayoutError
from .library import load_library
from .v1_run import AREAS, REVIEW, load_area


def rank(job: Tuple[str, str]) -> Dict[str, Any]:
    cv2.setNumThreads(1)
    area, name = job
    building = load_area(area)[0][name]
    views = {i: register(usable(v)) for i, v in load_views(area, name).items()}
    photos = {i: fuse(v) for i, v in views.items() if v}
    if not photos:
        return {}
    grid = find_floors(building, photos)
    lengths = {f.index: f.length for f in building.facades}
    views = {i: [sized(x, lengths[i], grid.height) for x in cut_to(v, building.height, grid.height)] for i, v in views.items()}
    judges = {i: Judge(v) for i, v in views.items()}
    judges = {i: j for i, j in judges.items() if j}
    photos = {i: fuse(views[i]) for i in judges}
    if not judges:
        return {}
    building = building.model_copy(update={"height": grid.height, "levels": grid.count})
    designs = preset_faces(load_library(), building, grid.count)
    weight = {i: lengths[i] * photos[i][1].mean() for i in judges}
    scores, flat = {}, {}
    def evaluate(key):
        try:
            faces = designs.get(key)
            if faces is None:
                spec = preset(key)
                (low, high), _ = scale_range(key,spec)
                if not 0.5 * low <= grid.count <= 1.8 * high:
                    return None
                tree = compose({**spec, "volumes": None}, building)
                faces = {f.params["index"]: f for f in tree.children[0].children if f.level == "face"}
                for face in faces.values():
                    face.palette = {**tree.palette, **face.palette}
            parts = {i: judges[i].total(raster(recolor(faces[i], *photos[i], lengths[i], grid.height), lengths[i], grid.height)) for i in judges}
        except (LayoutError, KeyError):
            return None
        return sum(parts[i] * weight[i] for i in judges) / sum(weight.values()), faces
    for key in [*designs, *representatives()]:
        result = evaluate(key)
        if result:
            scores[key], designs[key] = result
    if not scores:
        return {}
    refine_candidates(designs, scores, evaluate)
    for i, judge in judges.items():
        rgb, seen = photos[i]
        flat[i] = judge.total(np.broadcast_to(np.median(rgb[seen], 0), rgb.shape).astype(np.uint8))
    order = sorted(scores, key=lambda k: -scores[k])
    wide = max(judges, key=lambda i: weight[i])
    best = recolor(designs[order[0]][wide], *photos[wide], lengths[wide], grid.height)
    return {"area": area, "building": name, "floors": grid.count, "tried": len(scores), "best": [(k, round(scores[k], 3)) for k in order[:5]],
            "middle": round(float(np.median(list(scores.values()))), 3), "plain_wall": round(sum(flat[i] * weight[i] for i in judges) / sum(weight.values()), 3),
            "pictures": [photos[wide][0].clip(0, 255).astype(np.uint8), raster(best, lengths[wide], grid.height).astype(np.uint8)]}


def main() -> None:
    review = {name for names in REVIEW.values() for name in names}
    jobs = [(a, n) for a in AREAS for n in load_area(a)[0] if n not in review]
    found = [r for _, r in sorted(parallel(rank, jobs), key=lambda t: t[0]) if r]
    tiles = []
    for r in found:
        print(r["area"], r["building"], f"{r['floors']} floors", r["best"][:3], "typical", r["middle"], "plain", r["plain_wall"])
        tile = np.full((250, 420, 3), 255, np.uint8)
        for k, image in enumerate(r.pop("pictures")):
            scale = min(205 / image.shape[1], 205 / image.shape[0])
            small = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
            tile[32:32 + small.shape[0], k * 210:k * 210 + small.shape[1]] = small
        for line, text in enumerate((f"{r['area']} {r['building']}", f"{r['best'][0][0][:46]} {r['best'][0][1]:.2f}")):
            cv2.putText(tile, text, (2, 12 + 13 * line), 0, 0.36, (0, 0, 0), 1, cv2.LINE_AA)
        tiles.append(tile)
    (CACHE_DIR / "grammar" / "recognise.json").write_text(json.dumps(found, indent=1), encoding="utf-8")
    while len(tiles) % 4:
        tiles.append(np.full_like(tiles[0], 255))
    sheet = np.vstack([np.hstack(tiles[k:k + 4]) for k in range(0, len(tiles), 4)])
    cv2.imencode(".png", sheet[..., ::-1])[1].tofile(CACHE_DIR / "grammar" / "recognise.png")


if __name__ == "__main__":
    main()
