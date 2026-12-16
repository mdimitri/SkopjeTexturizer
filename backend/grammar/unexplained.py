"""Group the wall patches that no library part explained, to show which parts the library is missing.

    .venv\\Scripts\\python.exe -m backend.grammar.unexplained

Reads the fits written by ``run`` and writes ``cache/grammar/unexplained.json`` and a contact sheet,
largest group first. A group that keeps coming back on several buildings is a candidate for a new part.
"""
from __future__ import annotations

import json
from typing import Any, Dict, List

import cv2
import numpy as np

from ..config import CACHE_DIR
from .run import READING


def features(patch: Dict[str, Any]) -> np.ndarray:
    """What it looks like (with overall brightness taken out), its colour, and its size."""
    picture = np.array(patch["picture"], np.uint8).reshape(12, 12, 3)
    lab = cv2.cvtColor(picture, cv2.COLOR_RGB2LAB).astype(np.float32)
    pattern = cv2.resize(lab[..., 0] - lab[..., 0].mean(), (6, 6), interpolation=cv2.INTER_AREA).ravel() / 25
    tone = (lab.reshape(-1, 3).mean(0) - 128) / 30
    size = [np.log2(patch["width"]) * 0.8, np.log2(patch["height"]) * 0.8, 1.5 * float(patch["above_ground"] < 1.0)]
    return np.concatenate([pattern / 2, tone, size])


def group(patches: List[Dict[str, Any]], distance: float = 2.2) -> List[List[int]]:
    """Average-linkage groups, largest first."""
    if len(patches) < 2:
        return [[k] for k in range(len(patches))]
    from scipy.cluster.hierarchy import fcluster, linkage
    labels = fcluster(linkage(np.array([features(p) for p in patches]), "average"), distance, "distance")
    found = [np.flatnonzero(labels == k).tolist() for k in np.unique(labels)]
    return sorted(found, key=lambda g: (-len({patches[k]["building"] for k in g}), -len(g)))


def main() -> None:
    patches = [p for path in sorted(READING.glob("*.json")) for b in json.loads(path.read_text(encoding="utf-8")) for p in b["patches"]]
    groups = group(patches)
    rows, report = [], []
    for g in groups:
        mine = [patches[k] for k in g]
        report.append({"patches": len(g), "buildings": len({p["building"] for p in mine}), "areas": sorted({p["area"] for p in mine}),
                       "width": float(np.median([p["width"] for p in mine])), "height": float(np.median([p["height"] for p in mine])),
                       "members": [{k: p[k] for k in ("area", "building", "wall", "width", "height", "above_ground", "error")} for p in mine]})
    for g, info in list(zip(groups, report))[:14]:
        row = np.full((70, 1010, 3), 255, np.uint8)
        cv2.putText(row, f"{info['patches']} on {info['buildings']} bldgs", (4, 30), 0, 0.45, (0, 0, 0), 1, cv2.LINE_AA)
        cv2.putText(row, f"{info['width']:.1f} x {info['height']:.1f} m", (4, 50), 0, 0.45, (0, 0, 0), 1, cv2.LINE_AA)
        for n, k in enumerate(g[:13]):
            picture = np.array(patches[k]["picture"], np.uint8).reshape(12, 12, 3)
            row[3:67, 170 + n * 64 + 1:170 + n * 64 + 63] = cv2.resize(picture, (62, 64), interpolation=cv2.INTER_NEAREST)
        rows.append(row)
    (CACHE_DIR / "grammar" / "unexplained.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    if rows:
        cv2.imencode(".png", np.vstack(rows)[..., ::-1])[1].tofile(CACHE_DIR / "grammar" / "unexplained.png")
    repeated = [r for r in report if r["buildings"] >= 3]
    print(f"{len(patches)} unexplained patches in {len(groups)} groups; {len(repeated)} groups appear on three or more buildings")


if __name__ == "__main__":
    main()
