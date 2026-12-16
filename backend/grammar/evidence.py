"""What the cameras saw of each wall, straightened to the wall's own plane and cached.

    .venv\\Scripts\\python.exe -m backend.grammar.evidence [area ...]

Uses v1's sampling (masks, occlusion by other buildings, one view per camera position). Cameras whose
photo file is missing are metadata only and contribute nothing.
"""
from __future__ import annotations

import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from concurrent.futures.process import BrokenProcessPool
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional, Sequence, Tuple

import cv2
import numpy as np

from ..config import CACHE_DIR
from ..models import BuildingPrism

OUT = CACHE_DIR / "grammar" / "evidence"
SCALE = 12.0  # pixels per metre on the wall
MAX_VIEWS = 6


@dataclass
class View:
    """One camera's straightened photo of a wall. ``weight`` is 0 where the wall was not seen."""

    camera: str
    rgb: np.ndarray
    weight: np.ndarray

    @property
    def seen(self) -> np.ndarray:
        return self.weight > 0


def wall_shape(building: BuildingPrism, facade) -> tuple:
    return max(8, round(building.height * SCALE)), max(8, round(facade.length * SCALE))


def collect_area(area: str, heights: Optional[Dict[str, float]] = None, out: Path = OUT) -> str:
    """Straighten and save the photos of every wall. ``heights`` overrides v1's height for the buildings it names,
    and then only those are collected."""
    from ..facade_reconstructor import _load_views, _wall_samples
    from ..state_store import WorkspaceState
    from .v1_run import load_area

    start = time.time()
    state = WorkspaceState()
    state.restore_session(area)
    fitted, _ = load_area(area)
    for name, height in (heights or {}).items():
        fitted[name] = fitted[name].model_copy(update={"height": height})
    # Heights as v1 finally settled them, so both fitters are judged on the same walls.
    scene = [fitted.get(b.id, b) for b in state.buildings.values()]
    folder = out / area
    folder.mkdir(parents=True, exist_ok=True)
    depth, walls = {}, 0
    for building in (b for b in fitted.values() if not heights or b.id in heights):
        views = _load_views(building, state.cameras, scene, depth, state.meta.get("facade_max_distance_m", 100.0))
        arrays, index = {}, {}
        for facade in building.facades:
            found = _wall_samples(facade, views, building.height, wall_shape(building, facade))[:MAX_VIEWS]
            found = [s for s in found if (s[3] > 0).mean() > 0.08]
            index[facade.index] = [s[1].id for s in found]
            for k, (_, _, rgb, weight) in enumerate(found):
                arrays[f"{facade.index}_{k}_rgb"] = rgb
                arrays[f"{facade.index}_{k}_weight"] = (weight / max(1e-9, float(weight.max()))).astype(np.float16)
            walls += bool(found)
        np.savez_compressed(folder / f"{building.id}.npz", **arrays)
        (folder / f"{building.id}.json").write_text(json.dumps(index), encoding="utf-8")
    return f"{area}: {walls} walls seen on {len(fitted)} buildings, {time.time() - start:.0f} s"


def load_views(area: str, building_id: str, out: Path = OUT) -> Dict[int, List[View]]:
    index = json.loads((out / area / f"{building_id}.json").read_text(encoding="utf-8"))
    with np.load(out / area / f"{building_id}.npz") as data:
        return {int(face): [View(camera, data[f"{face}_{k}_rgb"], data[f"{face}_{k}_weight"].astype(np.float32))
                            for k, camera in enumerate(cameras)] for face, cameras in index.items()}


# --- comparing a drawing with the photos ---------------------------------------------------------------

def gradients(rgb: np.ndarray) -> np.ndarray:
    """Signed brightness steps, evened out so that shade and sun count alike."""
    gray = cv2.GaussianBlur(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32), (0, 0), 1.2)
    out = np.dstack([cv2.Sobel(gray, cv2.CV_32F, 1, 0), cv2.Sobel(gray, cv2.CV_32F, 0, 1)]) / 8
    strength = np.sqrt(cv2.GaussianBlur((out ** 2).sum(-1), (0, 0), 18)) + 2.0
    return out / strength[..., None]


def squareness(view: View) -> float:
    """Share of strong edges that run level or upright. A view from a bad angle, or of something standing
    in front of the wall, comes out slanted: about 0.15 for random directions, above 0.4 for a good view."""
    gray = cv2.GaussianBlur(cv2.cvtColor(view.rgb, cv2.COLOR_RGB2GRAY).astype(np.float32), (0, 0), 1.5)
    gx, gy = cv2.Sobel(gray, cv2.CV_32F, 1, 0), cv2.Sobel(gray, cv2.CV_32F, 0, 1)
    strength = np.hypot(gx, gy) * (cv2.erode(view.seen.astype(np.uint8), np.ones((7, 7), np.uint8), borderValue=0) > 0)
    strong = strength > max(4.0, np.percentile(strength[view.seen], 70)) if view.seen.any() else strength > 1e9
    if strong.sum() < 200:
        return 0.0
    angle = np.degrees(np.arctan2(gy[strong], gx[strong])) % 90
    return float(np.average(np.minimum(angle, 90 - angle) < 7, weights=strength[strong]))


def usable(views: Sequence[View], least: float = 0.36) -> List[View]:
    return [v for v in views if v.seen.mean() > 0.12 and squareness(v) >= least]


def _matrix(q: np.ndarray) -> np.ndarray:
    tx, ty, sx, sy, kx, ky = q
    return np.array([[1 + sx, kx, tx], [ky, 1 + sy, ty]], np.float64)


def align(target: np.ndarray, target_mask: np.ndarray, moving: np.ndarray, moving_mask: np.ndarray,
          tries: int = 260) -> Tuple[float, np.ndarray]:
    """Small shift, stretch and shear that best lays ``moving`` over ``target``; both are ``gradients``.

    Shifts stay under half a storey so a drawing can't slide to the next floor. Returns the agreement and
    a 2x3 matrix in the pixels given. Works at a third of the resolution given.
    """
    k = 3
    h, w = target.shape[0] // k, target.shape[1] // k
    if h < 8 or w < 8:
        return -1.0, _matrix(np.zeros(6))
    small = lambda x: cv2.resize(x, (w, h), interpolation=cv2.INTER_AREA)
    tm, mm = small(target_mask.astype(np.float32)) > 0.5, small(moving_mask.astype(np.float32))
    t, m = small(target * target_mask[..., None]), small(moving * moving_mask[..., None])
    least = 0.4 * min(tm.sum(), (mm > 0.5).sum())
    center = np.array([w / 2, h / 2])

    def warp(q: np.ndarray) -> np.ndarray:
        matrix = _matrix(q)
        matrix[:, 2] += center - matrix[:, :2] @ center  # stretch about the middle of the wall
        return matrix

    def score(q: np.ndarray) -> float:
        matrix = warp(q)
        seen = tm & (cv2.warpAffine(mm, matrix, (w, h)) > 0.5)
        if seen.sum() < max(60, least):
            return -1.0
        x, y = t[seen], cv2.warpAffine(m, matrix, (w, h))[seen]
        return float((x * y).sum() / np.sqrt((x * x).sum() * (y * y).sum() + 1e-6))

    reach = int(1.4 * SCALE / k)
    starts = sorted(((score(np.array([x, y, 0, 0, 0, 0.0])), x, y) for x in range(-reach, reach + 1) for y in range(-reach, reach + 1)
                     if (x + y) % 2 == 0), reverse=True)[:3]
    rng = np.random.default_rng(0)
    best, at = -1.0, np.zeros(6)
    for value, x, y in starts:
        q = np.array([x, y, 0, 0, 0, 0.0])
        for n in range(tries // 3):
            size = 1.0 if n < tries // 8 else 0.35
            trial = q + rng.uniform(-1, 1, 6) * np.array([1.5, 1.5, 0.05, 0.05, 0.03, 0.03]) * size
            trial = np.clip(trial, [-reach, -reach, -0.08, -0.08, -0.05, -0.05], [reach, reach, 0.08, 0.08, 0.05, 0.05])
            new = score(trial)
            if new > value:
                value, q = new, trial
        if value > best:
            best, at = value, q
    matrix = warp(at)
    matrix[:, 2] = matrix[:, 2] * k + (k - 1) / 2 * (1 - matrix[:, :2].sum(1))
    return best, matrix


def register(views: Sequence[View], least: float = 0.2) -> List[View]:
    """Lay all photos of a wall over each other. Cameras are placed to within a metre or so, which is enough to
    smear windows together. Photos that match no other are dropped, unless none match: then the best is kept."""
    views = list(views)
    if len(views) < 2:
        return views
    edges = [gradients(v.rgb) for v in views]
    anchor = int(np.argmax([squareness(v) * np.sqrt((v.seen * v.weight).sum()) for v in views]))
    kept, moves = [views[anchor]], [np.eye(3)[:2]]
    for k, view in enumerate(views):
        if k == anchor:
            continue
        score, matrix = align(edges[anchor], views[anchor].seen, edges[k], view.seen)
        if score >= least:
            kept.append(view)
            moves.append(matrix)
    # The anchor has its own error too: the average position of all matched cameras is the better guess.
    h, w = views[anchor].rgb.shape[:2]
    corners = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1.0]])
    middle = np.mean([corners @ np.vstack([m, [0, 0, 1]]).T for m in moves], axis=0)
    back = np.linalg.solve(middle, corners).T
    out = []
    for view, move in zip(kept, moves):
        matrix = (back @ np.vstack([move, [0, 0, 1]]))[:2]
        out.append(View(view.camera, cv2.warpAffine(view.rgb, matrix, (w, h)),
                        cv2.warpAffine(view.weight, matrix, (w, h), flags=cv2.INTER_NEAREST)))
    return out


class Judge:
    """Scores drawings of one wall against a set of photos. The photo side is prepared once."""

    def __init__(self, views: Sequence[View], reach: int = 6, shrink: int = 1):
        self.reach, self.scale = max(1, reach // shrink), SCALE / shrink
        self.views = []
        for view in views:
            if shrink > 1:
                size = (max(8, view.rgb.shape[1] // shrink), max(8, view.rgb.shape[0] // shrink))
                view = View(view.camera, cv2.resize(view.rgb, size, interpolation=cv2.INTER_AREA),
                            cv2.resize(view.weight, size, interpolation=cv2.INTER_NEAREST))
            # Skip the rim of the seen area: its edges belong to whatever hides the wall.
            inner = cv2.erode(view.seen.astype(np.uint8), np.ones((5, 5), np.uint8), borderValue=0) > 0
            if inner.sum() < 400 / shrink ** 2:
                continue
            grad = gradients(view.rgb) * inner[..., None]
            self.views.append((view, inner, grad, float(np.sqrt((grad ** 2).sum()))))

    def __bool__(self) -> bool:
        return bool(self.views)

    def scores(self, image: np.ndarray) -> List[Dict[str, float]]:
        """Per photo: edge agreement (-1..1) and colour agreement (0..1), after a small shift."""
        if self.views and image.shape[:2] != self.views[0][1].shape:
            image = cv2.resize(image, self.views[0][1].shape[::-1], interpolation=cv2.INTER_AREA)
        grad, out, r = gradients(image), [], self.reach
        padded = cv2.copyMakeBorder(grad, r, r, r, r, cv2.BORDER_CONSTANT, value=0)
        squared = (padded ** 2).sum(-1)
        for view, inner, photo, norm in self.views:
            # Camera poses are a few decimetres off, so let the drawing slide a little.
            match = sum(cv2.matchTemplate(padded[..., c], photo[..., c], cv2.TM_CCORR) for c in (0, 1))
            energy = cv2.matchTemplate(squared, inner.astype(np.float32), cv2.TM_CCORR)
            ncc = match / (np.sqrt(np.maximum(energy, 1e-6)) * max(norm, 1e-6))
            _, best, _, (dx, dy) = cv2.minMaxLoc(ncc)
            shifted = np.roll(image, (r - dy, r - dx), (0, 1))
            a = cv2.GaussianBlur(view.rgb, (0, 0), 3)[inner].astype(np.float32)
            b = cv2.GaussianBlur(shifted, (0, 0), 3)[inner].astype(np.float32)
            gain = np.clip(np.median(a, axis=0).mean() / max(1.0, np.median(b, axis=0).mean()), 0.7, 1.4)
            color = 1 - min(1.0, float(np.abs(a - gain * b).mean()) / 64)
            out.append({"edge": float(best), "color": color, "weight": float(inner.sum()), "shift": (r - dx, r - dy)})
        return out

    def total(self, image: np.ndarray) -> float:
        found = self.scores(image)
        weights = np.sqrt([s["weight"] for s in found])
        return float(np.average([0.7 * s["edge"] + 0.3 * s["color"] for s in found], weights=weights))


def parallel(work: Callable[[Any], Any], jobs: Sequence[Any], workers: int = 6) -> Iterator[Tuple[int, Any]]:
    """(job number, result) as each finishes. Windows sometimes loses a worker; its jobs then run again in a new pool."""
    left = set(range(len(jobs)))
    for attempt in range(6):
        try:
            with ProcessPoolExecutor(workers) as pool:
                running = {pool.submit(work, jobs[k]): k for k in sorted(left)}
                for done in as_completed(running):
                    result = done.result()
                    left.discard(running[done])
                    yield running[done], result
            return
        except BrokenProcessPool:
            print(f"a worker was lost, {len(left)} jobs left", flush=True)
            if attempt == 5:
                raise


@lru_cache(maxsize=1)
def _areas() -> tuple:
    from .v1_run import AREAS
    return AREAS


def main() -> None:
    for area in sys.argv[1:] or _areas():
        print(collect_area(area), flush=True)


if __name__ == "__main__":
    main()
