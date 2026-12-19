"""Fits grammar trees to photos of a building.

For each wall: find the floors, propose trees (stored presets, and a template-free reading of the photo),
score every proposal against all photos, keep the best, then explain what is left with observed patches.
Walls that no camera saw borrow from the most similar wall of the same building.
"""
from __future__ import annotations

import math
import warnings
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

import cv2
import numpy as np

from ..models import BuildingPrism
from .convert import from_v1
from .evidence import SCALE, Judge, View, gradients, register, usable
from .layout import LayoutError, resolve
from .library import Library, load_library
from .node import Node, Provenance
from .presets import apply_preset, roles, set_floors, simplify_colors
from .tidy import dress, tidy

FOLD = 6.0             # pixels per metre while reading the wall structure
NOISE = 22.0           # colour levels that count as one unit of error
STRIP_COST = 5.0       # description cost of one more strip, and of one more band in it
BAND_COST = 2.0
LOG_PARTS = 0.004      # score lost per doubling of the number of parts
PATCH_ERROR = 34.0     # a cell whose colours are further off than this gets an observed patch
LIBRARY_LOSS = 0.01    # score a wall may lose overall in exchange for proper library parts
LEAST_SEEN = 0.25      # share of a wall that photos must cover before it is fitted on its own
BEAM = 3               # proposals per wall that get refined
LIBRARY_MARGIN = -0.01  # how much better (or worse, if negative) a library strip must match to replace a read one
DESIGN_BONUS = 0.05     # what a whole building type may score below a tidied wall and still be preferred
HOUSING = {"point_tower", "long_slab_block", "contemporary_residential", "compact_walk_up", "perimeter_urban_block", "stepped_section_block",
           "prefab_panel_block", "slender_slab_tower", "mega_slab_city_wall_type", "zigzag_sawtooth_block", "detached_house", "row_semi_detached_house"}
NAMED_BONUS = 0.01     # a known type is a little more believable than a fresh reading


@dataclass
class WallFit:
    face: Node
    origin: str                              # preset name, "read", "borrowed" or "plain"
    score: float = float("nan")              # on the photos used for fitting
    alternatives: List[Tuple[str, float]] = field(default_factory=list)
    unexplained: List[Dict[str, Any]] = field(default_factory=list)
    floors: int = 0


# --- drawing -------------------------------------------------------------------------------------------

def raster(face: Node, width: float, height: float, scale: float = SCALE) -> np.ndarray:
    """Straight-on colour drawing of a face tree."""
    rows, cols = max(8, round(height * scale)), max(8, round(width * scale))
    image = np.full((rows, cols, 3), 170, np.uint8)
    placed = resolve(face, width, height)
    walls = [p for p in placed if p.node.level == "cell"]
    parts = sorted((p for p in placed if p.node.level == "element"), key=lambda p: p.depth + p.node.thickness)
    for p in walls + parts:
        color = p.color
        if color is None:
            continue
        y0, y1 = max(0, round((height - p.y1) * scale)), max(0, round((height - p.y0) * scale))
        x0, x1 = max(0, round(p.x0 * scale)), max(0, round(p.x1 * scale))
        image[y0:y1, x0:x1] = color
    return image


# --- reading structure from a photo ----------------------------------------------------------------------

def fuse(views: Sequence[View]) -> Tuple[np.ndarray, np.ndarray]:
    """The clearest photo, with its gaps filled from the others after matching brightness."""
    order = sorted(views, key=lambda v: -float((v.seen * np.sqrt(v.weight)).sum()))
    rgb, seen = order[0].rgb.astype(np.float32).copy(), order[0].seen.copy()
    for view in order[1:]:
        both, new = seen & view.seen, view.seen & ~seen
        if new.any():
            gain = np.clip(np.median(rgb[both], 0) / np.maximum(np.median(view.rgb[both], 0), 1), 0.6, 1.6) if both.sum() > 200 else 1.0
            rgb[new] = np.clip(view.rgb[new] * gain, 0, 255)
            seen |= new
    return rgb, seen


@dataclass
class Floors:
    """Heights of the floor seams above the ground, for one whole building."""

    lines: List[float]
    measured: bool = False   # spacing seen in the photos, not just height divided by storeys

    @property
    def count(self) -> int:
        return len(self.lines) - 1

    @property
    def height(self) -> float:
        return self.lines[-1]


def fold(rgb: np.ndarray, seen: np.ndarray, lines: Sequence[float], rows: int = 18) -> Tuple[np.ndarray, np.ndarray]:
    """Floors cut out and stacked: (floor, row, column, colour) and what was seen of them. Row 0 is the top."""
    scale = rgb.shape[0] / lines[-1]
    cols = max(4, round(rgb.shape[1] * FOLD / SCALE))
    colors, masks = [], []
    for low, high in zip(lines, lines[1:]):
        y0, y1 = round((lines[-1] - high) * scale), round((lines[-1] - low) * scale)
        part, mask = rgb[y0:y1], seen[y0:y1].astype(np.float32)
        weight = cv2.resize(mask, (cols, rows), interpolation=cv2.INTER_AREA)
        color = cv2.resize(part * mask[..., None], (cols, rows), interpolation=cv2.INTER_AREA)
        colors.append(color / np.maximum(weight, 1e-3)[..., None])
        masks.append(weight > 0.6)
    return np.array(colors), np.array(masks)


def floor_score(rgb: np.ndarray, seen: np.ndarray, lines: Sequence[float], top: float) -> float:
    """How alike the floors are, against how much each varies from bottom to top (higher is better).

    ``top`` is the height that the picture covers; floors above it don't count.
    """
    scale = rgb.shape[0] / top
    bodies, masks = [], []
    for low, high in zip(lines[1:], lines[2:]):
        if high > top + 0.2:
            break
        at = rgb.shape[0] - (low + (np.arange(14) + 0.5) / 14 * (high - low)) * scale
        rows = np.clip(at.astype(int), 0, rgb.shape[0] - 1)
        bodies.append(rgb[rows])
        masks.append(seen[rows])
    if len(bodies) < 3:
        return 0.0
    mask = np.array(masks)
    if (mask.sum(0) >= 2).sum() < 30:
        return 0.0
    body = np.where(mask[..., None], np.array(bodies, np.float32), np.nan)
    with np.errstate(all="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        rows = body - np.nanmean(body, axis=1, keepdims=True)  # ignore shade and material between columns
        typical = np.nanmean(rows, axis=0)
        few = np.maximum(mask.sum(0), 1)[..., None]
        within = np.nanmean((rows - typical) ** 2)
        between = np.nanmean(typical ** 2) - np.nanmean(np.nanvar(rows, axis=0) / few)  # chance agreement
    return float(max(0.0, between) / (max(0.0, between) + within + 1e-6)) if np.isfinite(between + within) else 0.0


def find_floors(building: BuildingPrism, walls: Dict[int, Tuple[np.ndarray, np.ndarray]]) -> Floors:
    """Storey seams for the whole building: spacing and first seam voted on by every seen wall.

    The building's own height is often a guess, so the spacing seen in the photos may correct it.
    """
    stated = max(1, round(building.levels)) if building.levels else None
    total = building.height
    plain = stated or max(1, round(total / 2.95))
    default = Floors([total * k / plain for k in range(plain + 1)])
    small = []
    for rgb, seen in walls.values():
        size = (max(6, rgb.shape[1] // 5), max(8, rgb.shape[0] // 2))
        small.append((cv2.resize(rgb, size, interpolation=cv2.INTER_AREA), cv2.resize(seen.astype(np.uint8), size, interpolation=cv2.INTER_NEAREST) > 0,
                      math.sqrt(float(seen.sum()))))
    if not small or plain < 4:
        return default
    weight = [w for *_, w in small]
    # Storeys that can be seen count even when OSM states fewer; hidden ones are taken from OSM.
    tops = [float(np.flatnonzero(seen.mean(1) > 0.25).min()) if (seen.mean(1) > 0.25).any() else len(seen) for _, seen, _ in small]
    visible = max(total * (1 - t / len(seen)) for t, (_, seen, _) in zip(tops, small))

    def vote(lines: Sequence[float]) -> float:
        return float(np.average([floor_score(rgb, seen, lines, total) for rgb, seen, _ in small], weights=weight))

    def lines_for(pitch: float, first: float) -> List[float]:
        count = max(2, int((total - first) / pitch + 0.45) + 1)
        if stated:
            count = min(count, max(stated, int((visible - first) / pitch + 0.3) + 1))
            count = max(count, stated)
        return [0.0] + [first + pitch * k for k in range(count)]

    best = (vote(default.lines) + 0.04, None)
    for pitch in np.arange(2.55, 3.75, 0.04):
        # Skopje storeys are usually 2.8 to 3.1 m; the photo has to argue for anything else.
        unlikely = 0.25 * max(0.0, abs(pitch - 2.95) - 0.15)
        for first in np.arange(0.8 * pitch, 1.8 * pitch, 0.2):
            lines = lines_for(pitch, first)
            score = vote(lines) - unlikely - 0.1 * max(0.0, abs(lines[-1] - total) / total - 0.1)
            if score > best[0]:
                best = (score, lines)
    return Floors([round(float(v), 3) for v in best[1]], True) if best[1] else default


def sized(view: View, width: float, height: float) -> View:
    """The same photo at exactly the size that ``raster`` draws this wall."""
    rows, cols = max(8, round(height * SCALE)), max(8, round(width * SCALE))
    if view.rgb.shape[:2] == (rows, cols):
        return view
    return View(view.camera, cv2.resize(view.rgb, (cols, rows), interpolation=cv2.INTER_AREA),
                cv2.resize(view.weight, (cols, rows), interpolation=cv2.INTER_NEAREST))


def cut_to(views: Sequence[View], old: float, new: float) -> List[View]:
    """Photos of a wall ``old`` metres high, recut to ``new`` metres from the same ground line."""
    out = []
    for v in views:
        rows = round(v.rgb.shape[0] * new / old)
        extra = rows - v.rgb.shape[0]
        if extra <= 0:
            out.append(View(v.camera, v.rgb[-extra:], v.weight[-extra:]))
        else:
            out.append(View(v.camera, np.pad(v.rgb, ((extra, 0), (0, 0), (0, 0))), np.pad(v.weight, ((extra, 0), (0, 0)))))
    return out


def split_zones(colors: np.ndarray, masks: np.ndarray, cost: float = 25.0) -> List[Tuple[int, int]]:
    """Runs of floors that share one layout, such as balconies below and plain windows above."""
    n = len(colors)
    body = np.where(masks[..., None], colors, np.nan)
    sight = masks.reshape(n, -1).mean(1)
    best, back = [0.0] + [math.inf] * n, [0] * (n + 1)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for end in range(1, n + 1):
            for start in range(end):
                if end - start < 2 and n > 1:
                    continue
                part = body[start:end]
                gap = np.abs(part - np.nanmedian(part, axis=0)).mean(-1)
                # A group this small partly explains itself; scale its error up to what a large group would show.
                each = np.nan_to_num(np.nanmean(np.minimum(gap, 70).reshape(end - start, -1), axis=1))
                price = float((each * sight[start:end]).sum()) * (1 + 1.2 / (end - start)) + cost
                if best[start] + price < best[end]:
                    best[end], back[end] = best[start] + price, start
    out, end = [], n
    while end > 0:
        out.append((back[end], end))
        end = back[end]
    return out[::-1]


def strips_by_cutting(color: np.ndarray, mask: np.ndarray, floors_seen: float, strip_cost: float = STRIP_COST) -> List[Tuple[int, ...]]:
    """Best cut of one typical floor into strips: (left, right, a, b, c) with rows counted from the top.

    A strip is plain (a = b = c), has an opening (rows a-b), or an opening with a band below it (rows b-c).
    The cut with the least error plus description cost is found exactly by dynamic programming.
    """
    rows, cols = mask.shape
    w = mask.astype(np.float64)
    # Running sums over rows and columns make any rectangle's error a few look-ups.
    sums = [np.pad(x, ((1, 0), (1, 0))).cumsum(0).cumsum(1) for x in
            (w, *(w * color[..., c] for c in range(3)), w * (color.astype(np.float64) ** 2).sum(-1))]
    table = np.stack(sums)  # (count, r, g, b, squares)
    scale = min(4.0, math.sqrt(max(1.0, floors_seen))) / NOISE ** 2 / FOLD
    steps = list(range(0, rows + 1, 2))
    bands = [(0, 0, 0)] + [(a, b, b) for a in steps for b in steps if 4 <= b - a < rows]
    bands += [(a, b, c) for a in steps for b in steps for c in steps if b - a >= 4 and c - b >= 4]
    cuts = np.array(bands)
    extra = np.array([0.0 if a == c else BAND_COST if b == c else 1.6 * BAND_COST for a, b, c in bands])
    longest, shortest = min(cols, int(8 * FOLD)), min(cols, 4)
    best = np.full(cols + 1, np.inf)
    best[0] = 0.0
    back: List[Tuple[int, ...]] = [(0, 0, 0, 0)] * (cols + 1)

    def error(box: np.ndarray) -> np.ndarray:
        return box[4] - (box[1:4] ** 2).sum(0) / np.maximum(box[0], 1e-6)

    costs = np.full((longest + 1, cols + 1), np.inf)
    picks = np.zeros((longest + 1, cols + 1), np.int32)
    for length in range(shortest, longest + 1):
        strip = table[:, :, length:] - table[:, :, :-length]       # (5, rows + 1, places)
        whole = strip[:, -1][:, None]                              # (5, 1, places)
        upper = strip[:, cuts[:, 1]] - strip[:, cuts[:, 0]]        # (5, bands, places)
        lower = strip[:, cuts[:, 2]] - strip[:, cuts[:, 1]]
        price = (error(whole - upper - lower) + error(upper) + error(lower)) * scale + extra[:, None]
        choice = price.argmin(0)
        costs[length, length:] = price[choice, np.arange(price.shape[1])]
        picks[length, length:] = choice
    for end in range(shortest, cols + 1):
        lengths = np.arange(shortest, min(longest, end) + 1)
        totals = best[end - lengths] + costs[lengths, end] + strip_cost
        k = int(totals.argmin())
        if np.isfinite(totals[k]):
            best[end] = totals[k]
            back[end] = (end - int(lengths[k]), *bands[picks[lengths[k], end]])
    out, end = [], cols
    while end > 0:
        out.append((back[end][0], end, *back[end][1:]))
        end = back[end][0]
    return out[::-1]


def zones(colors: Sequence[Optional[List[int]]], weights: Sequence[float], cost: float = 4.0) -> List[List[int]]:
    """One colour per floor with as few changes going up as the photo allows. Unseen floors follow their zone."""
    n = len(colors)
    known = [k for k in range(n) if colors[k] is not None]
    best, back = [0.0] + [math.inf] * n, [(0, [0, 0, 0])] * (n + 1)
    for end in range(1, n + 1):
        for start in range(end):
            inside = [k for k in known if start <= k < end]
            if not inside and not (start == 0 and end == n):
                continue
            mid = np.median([colors[k] for k in inside], axis=0) if inside else np.array([190, 185, 176])
            price = sum(weights[k] * np.abs(np.subtract(colors[k], mid)).mean() for k in inside) / NOISE
            if best[start] + price + cost < best[end]:
                best[end] = best[start] + price + cost
                back[end] = (start, [int(round(v)) for v in mid])
    out: List[List[int]] = [[0, 0, 0]] * n
    end = n
    while end > 0:
        start, mid = back[end]
        out[start:end] = [mid] * (end - start)
        end = start
    return out


def median_color(color: np.ndarray, mask: np.ndarray) -> Optional[List[int]]:
    return [int(round(v)) for v in np.median(color[mask], axis=0)] if mask.sum() >= 4 else None


def read_wall(rgb: np.ndarray, seen: np.ndarray, width: float, floors: Floors, strip_cost: float = STRIP_COST) -> Node:
    """Template-free tree: zones of floors, then strips and openings, found in the photo alone."""
    colors, masks = fold(rgb, seen, floors.lines)
    overall = median_color(rgb, seen) or [190, 185, 176]
    first = 1 if floors.count > 2 else 0   # the ground floor is nearly always different
    zones_found = [(a + first, b + first) for a, b in split_zones(colors[first:], masks[first:])]
    if first:
        if masks[0].mean() > 0.5:
            zones_found.insert(0, (0, 1))
        else:
            zones_found[0] = (0, zones_found[0][1])
    rows = []
    for a, b in zones_found:
        lines = [v - floors.lines[a] for v in floors.lines[a:b + 1]]
        rows.append(Node("generic_row", "row", size=[width, lines[-1]], layout="row", stretch=["scale", "scale"], min_size=[0.0, 0.0],
                         children=read_zone(colors[a:b], masks[a:b], lines, width, strip_cost, overall, skip=1 if a == 0 and b > 2 else 0)))
    simplify_colors([cell for row in rows for strip in row.children for cell in strip.children], 8)
    if len(rows) == 1:
        return Node("generic_face", "face", size=[width, floors.height], layout="row", children=rows[0].children)
    return Node("generic_face", "face", size=[width, floors.height], layout="column", children=rows)


def read_zone(colors: np.ndarray, masks: np.ndarray, lines: Sequence[float], width: float, strip_cost: float,
              overall: List[int], skip: int = 0) -> List[Node]:
    """Strips of a run of floors that share a layout. Colours are shared too, unless a well seen floor differs."""
    floors, rows, height = len(colors), colors.shape[1], lines[-1]
    stack = np.where(masks[skip:][..., None], colors[skip:], np.nan)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        typical = np.nanmedian(stack, axis=0)
    mask = np.isfinite(typical[..., 0])
    typical = np.nan_to_num(typical)
    cuts = strips_by_cutting(typical, mask, float(masks[skip:].reshape(len(stack), -1).mean(1).sum()), strip_cost)
    per_col = width / colors.shape[2]
    strips = []
    for left, right, a, b, c in cuts:
        w = (right - left) * per_col
        area, see = colors[:, :, left:right], masks[:, :, left:right]
        sight = see.reshape(floors, -1).mean(1)
        rest = np.ones(rows, bool)
        rest[a:c] = False
        if rest.sum() < 2:
            rest[:] = True

        def by_floor(picked: np.ndarray) -> List[Optional[List[int]]]:
            return [median_color(area[f][picked], see[f][picked]) if see[f][picked].mean() > 0.4 else None for f in range(floors)]

        wall = zones(by_floor(rest), sight)
        bands = []
        for low, high in ((a, b), (b, c)):
            if high > low:
                picked = np.zeros(rows, bool)
                picked[low:high] = True
                found = by_floor(picked)
                shared = zones(found, sight, 5.0)
                # A flat may have its own enclosure, parapet or blind: keep it when it is plain to see.
                bands.append([found[f] if found[f] and sight[f] > 0.8 and np.abs(np.subtract(found[f], shared[f])).mean() > 30
                              else shared[f] for f in range(floors)])
        cells = []
        for floor in range(floors):
            h = lines[floor + 1] - lines[floor]
            observed = sight[floor] > 0.4
            cell = Node("generic_wall", "cell", size=[w, h], min_size=[0.0, 0.0], stretch=["scale", "scale"], paint="wall",
                        palette={"wall": wall[floor]}, provenance=Provenance("observed" if observed else "inferred", [], float(sight[floor])))
            if b > a and w >= 0.35:
                add_opening(cell, bands[0][floor], (rows - b) / rows * h, (rows - a) / rows * h, w, h, observed)
            if c > b and w >= 0.35:
                y0, y1 = (rows - c) / rows * h, (rows - b) / rows * h
                cell.palette["parapet"] = bands[1][floor]
                cell.children.append(Node(
                    "element.balcony_parts.parapet_panel", "element", size=[w, y1 - y0], anchor=["stretch", "start"],
                    inset=[[0.0, 0.0], y0], depth=0.0, thickness=0.08, paint="parapet", params={"family": "projection"},
                    provenance=Provenance("observed" if observed else "inferred", [], float(sight[floor]))))
                if w >= 1.4:
                    cell.type = "balcony.closed_terrace"
            cells.append(cell)
        kind = "generic_strip"
        if b > a:
            kind = "strip.recessed_terrace_loggia_strip" if c > b and w >= 1.4 else "strip.window_wing"
        strips.append(Node(kind, "strip", size=[w, height], layout="column", stretch=["scale", "scale"],
                           children=cells, provenance=Provenance("observed", [], float(mask[:, left:right].mean()))))
    return strips


def add_opening(cell: Node, color: List[int], y0: float, y1: float, w: float, h: float, observed: bool) -> None:
    """Turn a band into a window, or a coloured panel, by its height and colour."""
    wall = np.array(cell.palette["wall"], float)
    shade = np.array(color, float)
    proof = Provenance("observed" if observed else "inferred", [], cell.provenance.confidence)

    def part(kind: str, slot: str, size: Sequence[float], x: float, y: float, rgb: Any, depth: float, thickness: float, family: str) -> None:
        wide = size[0] >= 0.9 * w
        cell.palette[slot] = [int(v) for v in np.clip(rgb, 0, 255)]
        cell.children.append(Node(
            kind, "element", size=list(size), anchor=["stretch" if wide else "center", "start"],
            inset=[[(w - size[0]) / 2] * 2 if wide else x, y], depth=depth, thickness=thickness, paint=slot,
            params={"family": family}, provenance=proof))

    tall = y1 - y0
    if shade.mean() > wall.mean() - 8 and np.abs(shade - wall).mean() > 8 or tall < 0.5:
        cell.type = "solid.recessed_panel"
        part("generic_element", "trim", (w, tall), 0.0, y0, shade, 0.0, 0.05, "trim")
        return
    opening = max(0.3, w - 0.06)
    frame = np.clip(0.5 * shade + 0.5 * np.maximum(wall, shade), 0, 235)
    part("element.window_parts.frame", "frame", (opening, tall), 0.0, y0, frame, -0.12, 0.05, "window")
    part("element.window_parts.glass_pane", "glass", (max(0.2, opening - 0.14), tall - 0.14), 0.0, y0 + 0.07, shade, -0.09, 0.04, "trim")
    panes = max(1, round(opening / 0.85))
    for k in range(1, panes):
        part("element.window_parts.mullion", "frame", (0.06, tall - 0.1), opening * (k / panes - 0.5), y0 + 0.05, frame, -0.05, 0.04, "trim")
    cell.type = ("window.single", "window.twin", "window.triple", "window.quad")[min(panes, 4) - 1]


# --- presets against photos ------------------------------------------------------------------------------

def recolor(face: Node, rgb: np.ndarray, seen: np.ndarray, width: float, height: float) -> Node:
    """Give every colour of a tree the median photo colour of the places it covers."""
    face = face.copy()
    rows, cols = seen.shape
    sx, sy = cols / width, rows / height
    owner = np.full(seen.shape, -1, np.int32)
    names: Dict[tuple, int] = {}
    nodes: List[Tuple[Node, str]] = []
    placed = resolve(face, width, height)
    for p in sorted(placed, key=lambda p: (p.node.level == "element", p.depth + p.node.thickness)):
        if p.node.paint is None or p.node.level not in ("cell", "element"):
            continue
        key = (tuple(i for i, _ in p.path), p.node.paint)
        owner_node = face.at(key[0])
        if key not in names:
            names[key] = len(nodes)
            nodes.append((owner_node, p.node.paint))
        owner[max(0, round(rows - p.y1 * sy)):max(0, round(rows - p.y0 * sy)), max(0, round(p.x0 * sx)):max(0, round(p.x1 * sx))] = names[key]
    flat_owner, flat_seen = owner.ravel(), seen.ravel()
    use = (flat_owner >= 0) & flat_seen
    order = np.argsort(flat_owner[use], kind="stable")
    ids, pixels = flat_owner[use][order], rgb.reshape(-1, 3)[use][order]
    edges = np.searchsorted(ids, np.arange(len(nodes) + 1))
    found = [np.median(pixels[a:b], axis=0) if b - a >= 12 else None for a, b in zip(edges, edges[1:])]
    # One strip shares its colours; a floor only departs from them when it is plain to see.
    groups: Dict[tuple, List[int]] = {}
    for (path, slot), k in names.items():
        depth = next((d for d in range(1, len(path)) if face.at(path[:d]).level == "strip"), 1)
        groups.setdefault((path[:depth], slot.split("#")[0]), []).append(k)
    for slot in {g[1] for g in groups}:
        seen_ones = [found[k] for g, ks in groups.items() if g[1] == slot for k in ks if found[k] is not None]
        everywhere = np.median(seen_ones, axis=0) if seen_ones else None
        for members in (ks for g, ks in groups.items() if g[1] == slot):
            known = [found[k] for k in members if found[k] is not None]
            shared = np.median(known, axis=0) if len(known) >= 2 else everywhere
            if shared is None:
                continue
            if slot == "wall":
                shades = zones([found[k] for k in members], [1.0] * len(members))
                if not known:
                    shades = [shared] * len(members)
            else:
                shades = [found[k] if found[k] is not None and slot != "trim" and edges[k + 1] - edges[k] > 60
                          and np.abs(found[k] - shared).mean() > 30 else shared for k in members]
            for k, shade in zip(members, shades):
                node, name = nodes[k]
                node.palette = {**node.palette, name: [int(v) for v in shade]}
                node.pattern = [r for r in node.pattern if r.get("slot") != name]
    simplify_colors([n for n in face.walk() if n.palette], 7)
    return face


def preset_faces(library: Library, building: BuildingPrism, floors: int, exclude: Sequence[str] = ()) -> Dict[str, Dict[int, Node]]:
    """Every stored preset laid out on the building's walls: name -> wall index -> face."""
    target = building.model_copy(update={"levels": floors})
    out: Dict[str, Dict[int, Node]] = {}
    for name, preset in library.presets.items():
        if name in exclude or "faces" not in preset:
            continue
        low, high = preset.get("levels", (1, 40))
        if not 0.5 * low <= floors <= 1.8 * high:
            continue
        try:
            tree = apply_preset(preset, target)
            out[name] = {n.params["index"]: n for n in tree.children[0].children if n.level == "face"}
        except LayoutError:
            continue
    return out


def housing_faces(building: BuildingPrism, floors: int, front=None, score=None) -> Dict[str, Dict[int, Node]]:
    """Shortlist by family, then tune the strongest street-facing matches."""
    from .compose import compose, preset
    from .families import representatives, refine_candidates, scale_range
    target, out = building.model_copy(update={"levels": floors}), {}
    # Keep every family eligible but shortlist added variants by scale before rasterizing.
    span = max(f.length for f in building.facades)
    candidates = []
    for name in representatives():
        spec = preset(name)
        (low, high), size = scale_range(name,spec)
        if spec.get("class") not in HOUSING or not 0.7 * low <= floors <= 1.4 * high:
            continue
        distance = abs(math.log(span/max(size))) + abs(math.log(floors/((low+high)*.5)))
        candidates.append((distance, name, spec))
    def faces_for(spec):
        tree = compose({**spec, "volumes": None}, target,front=front)
        faces = {f.params["index"]: f for f in tree.children[0].children if f.level == "face"}
        for face in faces.values():
            face.palette = {**tree.palette, **face.palette}
        return faces

    for _, name, spec in sorted(candidates)[:32]:
        try:
            out[name] = faces_for(spec)
        except LayoutError:
            continue
    if score:
        def evaluate(key):
            try:
                faces = faces_for(preset(key))
                return score(faces), faces
            except LayoutError:
                return None
        refine_candidates(out, {k:score(f) for k,f in out.items()}, evaluate)
    return out


def refine(judge: Judge, quick: Judge, face: Node, rgb: np.ndarray, seen: np.ndarray, width: float, height: float, rounds: int = 2) -> Tuple[Node, float]:
    """Improve a face a step at a time: strips that already agree with the photo stay locked, the rest may
    move their edges, swap places, take a neighbour's design or disappear."""
    placed = [p for p in resolve(face, width, height) if len(p.path) == 1]
    if face.layout != "row" or len(placed) < 2 or len(placed) > 80:
        return face, value(judge, face, width, height)
    strips = []
    for p in placed:
        strip = p.node.copy()
        strip.count, strip.size = 1, [p.width, height]
        strip.min_size, strip.stretch[0] = [0.0, 0.0], "scale"
        strips.append(strip)

    def build(parts: Sequence[Node]) -> Node:
        return Node(face.type, "face", size=[width, height], layout="row", children=list(parts), params=dict(face.params))

    def score(parts: Sequence[Node]) -> float:
        try:
            return value(quick, build(parts), width, height)
        except LayoutError:
            return -1.0

    best = score(strips)
    start = face
    for _ in range(rounds):
        before = best
        error = column_error(raster(build(strips), width, height), rgb, seen)
        edges = np.cumsum([0.0] + [s.size[0] for s in strips])
        cols = [error[int(a * SCALE):max(int(a * SCALE) + 1, int(b * SCALE))] for a, b in zip(edges, edges[1:])]
        pain = np.array([np.nanmean(c) if np.isfinite(c).any() else 0.0 for c in cols])
        free = sorted(np.argsort(-pain)[: max(3, min(12, len(strips) // 2))], reverse=True)
        for k in (int(k) for k in free):
            if k >= len(strips):
                continue
            trials = []
            for step in (0.6, 0.25, -0.25, -0.6):
                if k + 1 < len(strips) and min(strips[k].size[0] + step, strips[k + 1].size[0] - step) > 0.3:
                    trial = list(strips)
                    trial[k], trial[k + 1] = strips[k].copy(), strips[k + 1].copy()
                    trial[k].size[0] += step
                    trial[k + 1].size[0] -= step
                    trials.append(trial)
            for other in {k - 1, k + 1, len(strips) - 1 - k} - {k}:
                if 0 <= other < len(strips):
                    copy = strips[other].copy()
                    copy.size = list(strips[k].size)
                    trials.append([*strips[:k], copy, *strips[k + 1:]])
            if len(strips) > 2:
                into = k - 1 if k else 1
                trial = [s.copy() for s in strips]
                trial[into].size[0] += trial[k].size[0]
                del trial[k]
                trials.append(trial)
            ranked = max(((score(t), n) for n, t in enumerate(trials)), default=(-1.0, 0))
            if ranked[0] > best + 5e-4:
                best, strips = ranked[0], trials[ranked[1]]
        if best - before < 0.002:
            break
    final = recolor(build(strips), rgb, seen, width, height)
    options = [start, build(strips), final]
    scores = [value(judge, o, width, height) for o in options]
    return options[int(np.argmax(scores))], max(scores)


def strip_library(library: Library, exclude: Sequence[str] = ()) -> List[Tuple[str, Node]]:
    """Every distinct strip with an opening in the stored types, with the type it came from."""
    found: Dict[tuple, Tuple[str, Node]] = {}
    for name, preset in library.presets.items():
        if name in exclude:
            continue
        for face in preset.get("faces", {}).values():
            face = face if isinstance(face, Node) else Node.from_dict(face)
            for strip in (n for n in face.walk() if n.level == "strip"):
                cells = [c for c in strip.walk() if c.level == "cell"]
                parts = max((len(c.children) for c in cells), default=0)
                if parts and 0.8 <= strip.size[0] <= 9:
                    found.setdefault((strip.type, round(strip.size[0] * 2), parts, len({c.type for c in cells})), (name, strip))
    return list(found.values())


def upgrade(face: Node, parts: Sequence[Tuple[str, Node]], rgb: np.ndarray, seen: np.ndarray, width: float, height: float) -> Node:
    """Swap strips read from the photo for library strips wherever these match the photo at least as well.

    The library strip keeps its design and takes the photo's colours and the read strip's width.
    """
    face = face.copy()
    target = gradients(rgb) * seen[..., None]
    total = seen.shape[0]
    for p in [q for q in resolve(face, width, height) if q.node.level == "strip" and q.node.layout == "column"]:
        path = tuple(i for i, _ in p.path)
        holder, k = face.at(path[:-1]), path[-1]
        strip, floors = holder.children[k], len(p.node.children)
        a, b = round(p.x0 * SCALE), round(p.x1 * SCALE)
        y0, y1 = max(0, total - round(p.y1 * SCALE)), total - round(p.y0 * SCALE)
        if b - a < 0.8 * SCALE or seen[y0:y1, a:b].mean() < 0.3 or not any(c.children for c in strip.children):
            continue
        photo, mask, crop = target[y0:y1, a:b], seen[y0:y1, a:b], rgb[y0:y1, a:b]
        rows, tall = mask.shape[0], p.height

        def match(node: Node) -> float:
            image = cv2.resize(gradients(raster(node, p.width, tall)), (b - a, rows)) * mask[..., None]
            lags = [float((np.roll(image, (dy, dx), (0, 1)) * photo).sum()) for dy in (-4, 0, 4) for dx in (-3, 0, 3)]
            return max(lags) / (float(np.sqrt((image ** 2).sum() * (photo ** 2).sum())) + 1e-6)

        def alone(node: Node) -> Node:
            return Node("generic_face", "face", size=[p.width, tall], layout="row", children=[node])

        best, chosen = match(alone(strip.copy())) + LIBRARY_MARGIN, None
        for name, part in parts:
            if not 0.7 <= part.size[0] / p.width <= 1.45:
                continue
            new = part.copy()
            set_floors(new, floors)
            new.size, new.count, new.min_size = [p.width, tall], 1, [0.0, 0.0]
            for cell in new.children:
                cell.min_size = [0.0, 0.0]
            new.stretch = ["scale", "scale"]
            trial = alone(new)
            try:
                trial = recolor(trial, crop.astype(np.float32), mask, p.width, tall)
                score = match(trial)
            except LayoutError:
                continue
            if score > best:
                best, chosen = score, (name, trial.children[0])
        if chosen:
            name, new = chosen
            new.size = list(strip.size)
            new.params = {**new.params, "from_preset": name}
            new.provenance = Provenance("observed", [], float(mask.mean()), "library strip")
            holder.children[k] = new
    return face


def column_error(image: np.ndarray, rgb: np.ndarray, seen: np.ndarray) -> np.ndarray:
    """Mean colour difference in each pixel column, NaN where nothing was seen."""
    gap = np.where(seen, np.abs(cv2.GaussianBlur(image, (0, 0), 2).astype(np.float32) - cv2.GaussianBlur(rgb, (0, 0), 2)).mean(-1), np.nan)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return np.nanmean(gap, axis=0)


def value(judge: Judge, face: Node, width: float, height: float) -> float:
    """Photo agreement minus the cost of describing the tree."""
    return judge.total(raster(face, width, height, judge.scale)) - LOG_PARTS * math.log2(1 + face.complexity())


def patch_unexplained(fit: WallFit, rgb: np.ndarray, seen: np.ndarray, width: float, height: float) -> None:
    """Where a seen cell is far from the photo, show the photo's colours as a coarse patch and log it."""
    image = raster(fit.face, width, height).astype(np.float32)
    gain = np.clip(np.median(rgb[seen], 0) / np.maximum(1, np.median(image[seen], 0)), 0.75, 1.3) if seen.any() else 1.0
    error = np.abs(cv2.GaussianBlur(rgb, (0, 0), 4) - cv2.GaussianBlur(image * gain, (0, 0), 4)).mean(-1)
    rows = seen.shape[0]
    patches = []
    for p in resolve(fit.face, width, height):
        if p.node.level != "cell" or p.width < 0.8 or p.height < 0.8:
            continue
        box = np.s_[max(0, round(rows - p.y1 * SCALE)):round(rows - p.y0 * SCALE), round(p.x0 * SCALE):round(p.x1 * SCALE)]
        if seen[box].size < 60 or seen[box].mean() < 0.75 or error[box].mean() < PATCH_ERROR:
            continue
        across, up = max(1, min(4, round(p.width / 0.8))), max(1, min(4, round(p.height / 0.8)))
        small = cv2.resize(rgb[box], (across, up), interpolation=cv2.INTER_AREA)
        for i in range(up):
            for j in range(across):
                w, h = p.width / across, p.height / up
                patches.append(Node(
                    "generic_element", "element", size=[w, h], anchor=["start", "start"],
                    inset=[p.x0 + j * w, p.y1 - (i + 1) * h], depth=p.depth, thickness=0.06, paint="patch",
                    palette={"patch": [int(v) for v in small[i, j]]}, params={"family": "trim", "observed_patch": True},
                    provenance=Provenance("observed", [], 0.5)))
        fit.unexplained.append({"x0": p.x0, "x1": p.x1, "y0": p.y0, "y1": p.y1, "error": float(error[box].mean())})
    if patches:
        base = fit.face
        base.anchor = ["stretch", "stretch"]
        params, base.params = base.params, {}
        fit.face = Node("generic_face", "face", size=[width, height], children=[base, *patches], params=params)


# --- whole building --------------------------------------------------------------------------------------

def fit_building(building: BuildingPrism, views: Dict[int, List[View]], library: Optional[Library] = None,
                 exclude: Sequence[str] = (), use_presets: bool = True, seed: Optional[BuildingPrism] = None,
                 grid: Optional[Floors] = None, registered: bool = False, clean: bool = False,
                 ) -> Tuple[Node, Dict[int, WallFit]]:
    """Grammar tree for a building, and how each wall was decided.

    ``seed`` is an earlier result for the same building (v1's) that competes with the other proposals.
    ``grid`` fixes the storeys, for a volume that shares them with its neighbours.
    ``clean`` asks for a design instead of a close reading: tidied walls compete with whole building types, and
    nothing is patched or nudged towards single photos.
    """
    if not registered:
        views = {i: register(usable(v)) for i, v in views.items()}
    judges = {i: Judge(v) for i, v in views.items()}
    photos = {i: fuse(v) for i, v in views.items() if judges[i]}
    photos = {i: p for i, p in photos.items() if p[1].mean() >= LEAST_SEEN}
    grid = grid or find_floors(building, photos)
    floors = grid.count
    if abs(grid.height - building.height) > 0.05:
        views = {i: cut_to(v, building.height, grid.height) for i, v in views.items()}
        building = building.model_copy(update={"height": grid.height})
    lengths = {f.index: f.length for f in building.facades}
    views = {i: [sized(x, lengths[i], building.height) for x in v] for i, v in views.items()}
    judges = {i: Judge(v) for i, v in views.items()}
    photos = {i: fuse(views[i]) for i in photos if judges[i]}
    stored = preset_faces(library or load_library(), building, floors, exclude) if use_presets and photos else {}
    if clean and use_presets and photos:
        street = max((f for f in building.facades if f.index in photos),key=lambda f: photos[f.index][1].sum())
        def street_score(faces):
            index = street.index
            face = recolor(faces[index], *photos[index], street.length, building.height)
            return value(judges[index], face, street.length, building.height)
        stored.update(housing_faces(building, floors, street.normal, street_score))
    facades = {f.index: f for f in building.facades}
    parts = strip_library(library or load_library(), exclude) if use_presets and photos and not clean else []
    beams: Dict[int, Dict[str, Tuple[float, Node]]] = {}
    for index, (rgb, seen) in photos.items():
        width, height = facades[index].length, building.height
        beam: Dict[str, Tuple[float, Node]] = {}
        for cost in (STRIP_COST, 2 * STRIP_COST, 5 * STRIP_COST):
            face = read_wall(rgb, seen, width, grid, cost)
            if clean:
                cleaned = tidy(face.copy())
                if value(judges[index],cleaned,width,height) >= value(judges[index],face,width,height)-LIBRARY_LOSS:
                    face = cleaned
            beam["read"] = max(beam.get("read", (-9.0, face)), (value(judges[index], face, width, height), face), key=lambda t: t[0])
        for name, faces in stored.items():
            face = recolor(faces[index], rgb, seen, width, height)
            face = dress(face) if clean else face
            face.params = {**face.params, "from_preset": name}
            beam[name] = (value(judges[index], face, width, height), face)
        if seed is not None:
            for face in (n for n in from_v1(seed).children[0].children if n.level == "face" and n.params["index"] == index):
                beam["v1"] = (value(judges[index], face, width, height), face)
        top = max(score for score, _ in beam.values())
        kept = {n for n in sorted(beam, key=lambda n: -beam[n][0])[:BEAM] if beam[n][0] > top - 0.08} | {"read"}
        quick = Judge(views[index], shrink=2)
        for name in (kept - {"v1"} if not clean else ()):
            face, score = refine(judges[index], quick, beam[name][1], rgb, seen, width, height)
            beam[name] = (score, face)
        if parts:
            face = upgrade(beam["read"][1], parts, rgb, seen, width, height)
            score = value(judges[index], face, width, height)
            if score > beam["read"][0] - LIBRARY_LOSS:
                beam["read"] = (score, face)
        beams[index] = beam
    # Walls of one building belong to one family: pick the preset that serves all of them best, and let
    # single walls fall back to the plain reading. Wide, well seen walls count most.
    weight = {i: math.sqrt(photos[i][1].sum()) for i in photos}

    def choose(beam: Dict[str, Tuple[float, Node]], name: Optional[str]) -> Tuple[float, str]:
        return max((score + ((DESIGN_BONUS if clean else NAMED_BONUS) if n not in ("read", "v1") else 0.0), n)
                   for n, (score, _) in beam.items() if n in ("read", "v1", name))

    family = max([None, *stored], key=lambda n: sum(weight[i] * choose(b, n)[0] for i, b in beams.items())) if beams else None
    fits: Dict[int, WallFit] = {}
    for index, beam in beams.items():
        _, name = choose(beam, family)
        ranked = sorted(((n, round(s, 4)) for n, (s, _) in beam.items()), key=lambda t: -t[1])
        fits[index] = WallFit(beam[name][1], name, beam[name][0], ranked[:5], floors=floors)
    for index, (rgb, seen) in (photos.items() if not clean else ()):
        patch_unexplained(fits[index], rgb, seen, facades[index].length, building.height)
    if family in stored and any(f.origin==family for f in fits.values()):
        for i, template in stored[family].items():
            if i not in fits and template.params.get("role") in ("side","back"):
                face = template.copy()
                for node in face.walk():
                    node.provenance = Provenance("inferred", [], .25, "unseen "+template.params["role"])
                face.params["from_preset"] = family
                fits[i] = WallFit(face,"inferred",floors=floors)
    fill_unseen(building, fits, floors)
    volume = Node("volume.core", "volume", size=[max(f.length for f in building.facades), building.height])
    for facade in building.facades:
        face = fits[facade.index].face
        face.params = {**face.params, "index": facade.index}
        face.size = [facade.length, building.height]
        volume.children.append(face)
    root = Node("generic_building", "building", size=list(volume.size), children=[volume], params={"levels": floors, "height": round(building.height, 3), "floor_lines": grid.lines, "floors_measured": grid.measured})
    return root, fits


def fill_unseen(building: BuildingPrism, fits: Dict[int, WallFit], floors: int) -> None:
    """Give walls without photos the tree of the most similar seen wall, marked as borrowed."""
    role = roles(building)
    seen = [f for f in building.facades if f.index in fits]
    for facade in building.facades:
        if facade.index in fits:
            continue
        donors = sorted(seen, key=lambda f: (role[f.index] != role[facade.index], abs(math.log(f.length / facade.length))))
        if not donors:
            wall = Node("generic_wall", "cell", min_size=[0, 0], stretch=["scale", "scale"], paint="wall",
                        palette={"wall": list(facade.main_color_rgb or [190, 185, 176])})
            fits[facade.index] = WallFit(Node("generic_face", "face", layout="row", children=[wall]), "plain", floors=floors)
            continue
        face = borrow(fits[donors[0].index].face, facade.length, building.height, f"wall {donors[0].index}")
        fits[facade.index] = WallFit(face, "borrowed", floors=floors)


def borrow(face: Node, length: float, height: float, note: str, floors: Optional[int] = None) -> Node:
    """A copy of a wall for another one: more repeats when longer, fewer strips when shorter, marked as borrowed.

    ``floors`` changes the storey count, using the zone with the most floors.
    """
    face = face.copy()
    if face.layout == "layers":
        face = face.children[0]  # patches belong to the wall they were seen on
    if floors is not None:
        if face.layout == "column":
            face.children, face.layout = max(face.children, key=lambda z: len(z.children[0].children) if z.children else 0).children, "row"
        set_floors(face, floors)
        for strip in (n for n in face.walk() if n.level == "strip"):
            strip.size[1], strip.min_size = height, [0.0, 0.0]
            for cell in strip.children:
                cell.min_size = [0.0, 0.0]
    face.params = {}
    for node in face.walk():
        node.provenance = Provenance("borrowed", [], node.provenance.confidence * 0.5, note)
    for holder in (face.children if face.layout == "column" else [face]):
        width = sum(s.size[0] * s.count for s in holder.children)
        times = round(length / max(width, 1e-6))
        if times > 1:  # a longer wall shows the pattern more often, not wider windows
            holder.children = [Node("generic_row", "row", size=[width, holder.size[1]], layout="row", stretch=["scale", "scale"],
                                    children=holder.children, count=times)]
        elif length < 0.75 * width:
            keep, run = [], 0.0
            for strip in holder.children:
                if run + 0.5 * strip.size[0] > length and keep:
                    break
                keep.append(strip)
                run += strip.size[0]
            holder.children = keep
    for node in face.walk():
        if node.level in ("strip", "row"):
            node.min_size, node.stretch[0] = [0.0, 0.0], "scale"
    face.size = [length, height]
    resolve(face, length, height)
    return face
