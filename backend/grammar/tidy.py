"""Turn a wall read from photos into a clean design: what a builder would have drawn, not what each pixel shows.

A wall read floor by floor follows shadows, curtains and reflections. Here every strip keeps one wall colour per zone of
floors, openings become real windows with one glass tone and shared sill and head lines, neighbouring strips that differ
only by light are joined, and a band is only kept when it clearly differs from its wall.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

from .node import Node, Provenance

SAME_WALL = 26.0      # mean RGB difference below which two wall colours are one paint in different light
CLEAR_BAND = 22.0     # a parapet or panel must differ from its wall by this much
GLASS = np.array([74.0, 88.0, 98.0])


def gap(a: Sequence[float], b: Sequence[float]) -> float:
    return float(np.abs(np.subtract(a, b, dtype=float)).mean())


def typical(colors: List[Sequence[float]], weights: Optional[List[float]] = None) -> Optional[np.ndarray]:
    """Weighted median per channel."""
    if not colors:
        return None
    c, w = np.array(colors, float), np.array(weights or [1.0] * len(colors)) + 1e-6
    out = []
    for k in range(3):
        order = np.argsort(c[:, k])
        out.append(c[order, k][np.searchsorted(np.cumsum(w[order]), w.sum() / 2)])
    return np.array(out)


class Strip:
    """What matters of one strip of cells: wall colour, opening rows and band."""

    def __init__(self, node: Node):
        self.node, self.width = node, node.size[0]
        cells = node.children
        self.heights = [c.size[1] for c in cells]
        trust = [0.2 + c.provenance.confidence for c in cells]
        self.wall = typical([c.palette["wall"] for c in cells], trust)
        self.open: Optional[Tuple[float, float]] = None
        self.band: Optional[Tuple[float, float]] = None
        self.band_color = self.glass = None
        glass, rows, bands, tones = [], [], [], []
        for c in cells:
            for e in c.children:
                span = (e.inset[1] if not isinstance(e.inset[1], list) else e.inset[1][0], e.size[1])
                if e.type == "element.window_parts.frame":
                    rows.append((span[0], span[0] + span[1]))
                elif e.type == "element.window_parts.glass_pane":
                    glass.append(c.palette["glass"])
                elif e.type == "element.balcony_parts.parapet_panel":
                    bands.append((span[0], span[0] + span[1]))
                    tones.append(c.palette["parapet"])
                elif e.type == "generic_element" and e.params.get("family") == "trim":
                    bands.append((span[0], span[0] + span[1]))
                    tones.append(c.palette["trim"])
        n = len(cells)
        if len(rows) > n / 2:
            self.open, self.glass = tuple(np.median(rows, axis=0)), typical(glass)
            if self.glass.mean() > self.wall.mean() - 14 and self.glass.mean() > 120:  # as bright as the wall: no window
                self.open = None
        if len(bands) > n / 2:
            tone = typical(tones)
            if gap(tone, self.wall) > CLEAR_BAND:
                self.band, self.band_color = tuple(np.median(bands, axis=0)), tone


def join(strips: List[Strip]) -> List[Strip]:
    """Merge neighbours that are one thing: two slices of one wall, or of one window."""
    out: List[Strip] = []
    for s in strips:
        last = out[-1] if out else None
        near = last is not None and gap(last.wall, s.wall) < SAME_WALL
        plain = last is not None and not (last.open or last.band or s.open or s.band)
        one_opening = (last is not None and last.open and s.open and abs(last.open[0] - s.open[0]) < 0.45 and abs(last.open[1] - s.open[1]) < 0.45
                       and bool(last.band) == bool(s.band) and (last.width < 1.0 or s.width < 1.0) and last.width + s.width < 4.6)
        sliver = last is not None and min(last.width, s.width) < 0.45
        if (near and plain) or one_opening or sliver:
            big = last if last.width >= s.width else s
            part = last.width / (last.width + s.width)
            if not sliver:
                big.wall = part * last.wall + (1 - part) * s.wall
            big.width = last.width + s.width
            out[-1] = big
        else:
            out.append(s)
    return out


def settle(values: List[float], weights: List[float], reach: float) -> Dict[float, float]:
    """Pull nearly equal numbers to one shared value."""
    order = sorted(range(len(values)), key=lambda k: values[k])
    groups: List[List[int]] = []
    for k in order:
        if groups and values[k] - values[groups[-1][0]] <= reach:
            groups[-1].append(k)
        else:
            groups.append([k])
    out = {}
    for g in groups:
        mid = float(np.average([values[k] for k in g], weights=[weights[k] for k in g]))
        out.update({values[k]: mid for k in g})
    return out


def cluster(colors: List[np.ndarray], weights: List[float], reach: float) -> List[np.ndarray]:
    """Few shared paints: each colour joins the heaviest one within reach."""
    centers: List[np.ndarray] = []
    for k in np.argsort(weights)[::-1]:
        if all(gap(colors[k], c) > reach for c in centers):
            centers.append(colors[k])
    owner = [int(np.argmin([gap(c, m) for m in centers])) for c in colors]
    means = [np.average([colors[k] for k in range(len(colors)) if owner[k] == i], axis=0, weights=[weights[k] for k in range(len(colors)) if owner[k] == i])
             for i in range(len(centers))]
    return [means[o] for o in owner]


def window(cell: Node, x: float, y0: float, y1: float, w: float, glass: List[int], frame: List[int], proof: Provenance, depth: float = -0.12) -> None:
    def part(kind: str, slot: str, width: float, height: float, dx: float, y: float, d: float, t: float, family: str) -> None:
        cell.children.append(Node(kind, "element", size=[width, height], anchor=["center", "start"], inset=[x + dx, y], depth=d, thickness=t,
                                  paint=slot, params={"family": family}, provenance=proof))

    tall = y1 - y0
    cell.palette.update(glass=glass, frame=frame)
    part("element.window_parts.frame", "frame", w, tall, 0.0, y0, depth, 0.05, "window")
    part("element.window_parts.glass_pane", "glass", w - 0.14, tall - 0.14, 0.0, y0 + 0.07, depth + 0.03, 0.04, "trim")
    panes = max(1, round(w / 0.85))
    for k in range(1, panes):
        part("element.window_parts.mullion", "frame", 0.07, tall - 0.1, w * (k / panes - 0.5), y0 + 0.05, depth + 0.07, 0.04, "trim")


def tidy_zone(zone: List[Node]) -> List[Node]:
    strips = join(join([Strip(s) for s in zone]))
    weights = [s.width for s in strips]
    walls = cluster([s.wall for s in strips], weights, SAME_WALL)
    banded = [s for s in strips if s.band]
    tones = cluster([s.band_color for s in banded], [s.width for s in banded], SAME_WALL) if banded else []
    for s, tone in zip(banded, tones):
        s.band_color = tone
    opened = [s for s in strips if s.open]
    if opened:
        wide = [s.width for s in opened]
        low, high = settle([s.open[0] for s in opened], wide, 0.4), settle([s.open[1] for s in opened], wide, 0.4)
        for s in opened:
            s.open = (low[s.open[0]], high[s.open[1]])
        tone = typical([s.glass for s in opened], wide)
        glass = [int(v) for v in np.clip(0.5 * GLASS + 0.5 * np.minimum(tone, 120), 30, 125)]
    out = []
    for s, wall in zip(strips, walls):
        cells = []
        paint = [int(v) for v in wall]
        for old, h in zip(s.node.children, s.heights):
            proof = Provenance(old.provenance.source, [], old.provenance.confidence)
            cell = Node("solid.blind_wall", "cell", size=[s.width, h], min_size=[0.0, 0.0], stretch=["scale", "scale"], paint="wall",
                        palette={"wall": paint}, provenance=proof)
            if s.open and s.width >= 0.6:
                y0, y1 = max(0.0, s.open[0]), min(h - 0.12, max(s.open[1], s.open[0] + 0.7))
                margin = 0.1 if s.band else max(0.1, 0.09 * s.width)
                w = max(0.45, s.width - 2 * margin)
                frame = [226, 226, 222] if wall.mean() < 215 else [196, 196, 192]
                window(cell, 0.0, y0, y1, w, glass, frame, proof, -0.35 if s.band and s.width >= 1.8 else -0.12)
                cell.type = ("window.single", "window.twin", "window.triple", "window.quad")[min(max(1, round(w / 0.85)), 4) - 1]
            if s.band:
                y0, y1 = max(0.0, s.band[0]), min(h, s.band[1])
                balcony = bool(s.open) and s.width >= 1.8 and y1 - y0 > 0.5
                cell.palette["parapet"] = [int(v) for v in s.band_color]
                cell.children.append(Node(
                    "element.balcony_parts.parapet_panel" if s.open else "generic_element", "element", size=[s.width, y1 - y0], anchor=["stretch", "start"],
                    inset=[[0.0, 0.0], y0], depth=0.0, thickness=0.1 if balcony else 0.05, paint="parapet",
                    params={"family": "projection" if s.open else "trim"}, provenance=proof))
                if balcony:
                    cell.type = "balcony.closed_terrace"
            cells.append(cell)
        kind = "strip.recessed_terrace_loggia_strip" if s.open and s.band and s.width >= 1.8 else "strip.window_wing" if s.open else "strip.blind_wall_strip"
        out.append(Node(kind, "strip", size=[s.width, s.node.size[1]], layout="column", stretch=["scale", "scale"], min_size=[0.0, 0.0],
                        children=cells, provenance=Provenance("observed", [], s.node.provenance.confidence)))
    return out


def tidy(face: Node) -> Node:
    """Clean version of a face made by ``fitter.read_wall``."""
    face = face.copy()
    if face.layout == "column":
        for row in face.children:
            row.children = tidy_zone(row.children)
    else:
        face.children = tidy_zone(face.children)
    return face


def dress(face: Node) -> Node:
    """Calm the colours of a building type that was painted from a photo: few shared paints, glass that reads as glass."""
    uses: Dict[str, List[Tuple[Node, str]]] = {}
    for node in face.walk():
        for key, color in node.palette.items():
            if isinstance(color, (list, tuple)):
                uses.setdefault(key.split("#")[0], []).append((node, key))
    walls: List[np.ndarray] = []
    for slot, places in sorted(uses.items(), key=lambda item: item[0] != "wall"):
        colors = [np.array(n.palette[k], float) for n, k in places]
        if slot == "glass":
            tone = typical(colors)
            shared = [np.clip(0.5 * GLASS + 0.5 * np.minimum(tone, 120), 30, 125)] * len(colors)
        elif slot == "frame":
            light = not walls or np.mean(walls) < 205
            shared = [np.array([226.0, 226.0, 222.0] if light else [186.0, 186.0, 182.0])] * len(colors)
        else:
            # Equal paints are counted together first: a wall has thousands of cells but few colours.
            kinds = sorted({tuple(c) for c in colors})
            count = {k: 0 for k in kinds}
            for c in colors:
                count[tuple(c)] += 1
            joined = dict(zip(kinds, cluster([np.array(k) for k in kinds], [count[k] for k in kinds], SAME_WALL)))
            shared = [joined[tuple(c)] for c in colors]
            if slot == "wall":
                walls = shared
        for (node, key), color in zip(places, shared):
            node.palette[key] = [int(v) for v in color]
    return face
