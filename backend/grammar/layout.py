"""Turns a tree of parts plus a wall size into exact rectangles."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from .node import Node

EPS = 1e-6


class LayoutError(ValueError):
    """The required parts cannot fit the space."""


@dataclass
class Placed:
    """A part at its final position, in metres from the root's lower-left corner."""

    node: Node
    path: Tuple[Tuple[int, int], ...]  # (child index, copy number) from the root
    x0: float
    y0: float
    x1: float
    y1: float
    depth: float
    mirrored: bool
    flipped: bool
    palette: Dict[str, Any]
    shear: Tuple[float, float] = (0.0, 0.0)               # (slope, x at which it is zero)
    bulge: Tuple[float, float, float] = (0.0, 0.0, 1.0)   # (height, x0, x1)
    ceilings: Tuple[Tuple[float, float], ...] = ()        # lines (slope, y at x = 0) to stay under

    @property
    def width(self) -> float:
        return self.x1 - self.x0

    @property
    def height(self) -> float:
        return self.y1 - self.y0

    @property
    def color(self) -> Any:
        """Follow the paint slot through the inherited palette."""
        slot, seen = self.node.paint, set()
        while isinstance(slot, str) and slot in self.palette and slot not in seen:
            seen.add(slot)
            slot = self.palette[slot]
        return None if isinstance(slot, str) else slot

    def outline(self, steps: int = 8) -> List[Tuple[float, float, float]]:
        """Corner points (x, y, depth), trimmed by ceilings and subdivided on curves."""
        height, left, right = self.bulge
        count = steps if height else 1
        base = [self.x0 + self.width * i / count for i in range(count + 1)]
        points = [(x, self.y0) for x in base] + [(x, self.y1) for x in reversed(base)]
        for slope, start in self.ceilings:
            points = _below(points, slope, start)
        rise, pivot = self.shear

        def bend(x: float) -> float:
            t = (x - left) / (right - left) if height else 0.0
            return self.depth + 4 * height * t * (1 - t)

        return [(x, y + rise * (x - pivot), bend(x)) for x, y in points]


def _below(points: List[Tuple[float, float]], slope: float, start: float) -> List[Tuple[float, float]]:
    """Cut a convex outline along a line and keep what is under it."""
    out: List[Tuple[float, float]] = []
    for a, b in zip(points, points[1:] + points[:1]):
        over_a, over_b = a[1] - (start + slope * a[0]), b[1] - (start + slope * b[0])
        if over_a <= EPS:
            out.append(a)
        if (over_a < -EPS and over_b > EPS) or (over_a > EPS and over_b < -EPS):
            t = over_a / (over_a - over_b)
            out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
    return out


def split(children: List[Node], axis: int, total: float) -> List[Tuple[int, int, float]]:
    """Share ``total`` metres among children: (child index, copies, size of each copy).

    Fixed parts keep their size. Repeating parts change their count first, then stretch within their
    limits. Optional parts are dropped, highest ``drop_priority`` first, until the rest fits.
    """
    keep = list(range(len(children)))
    while True:
        repeating = [i for i in keep if children[i].stretch[axis] == "repeat"]
        counts = {i: 1 if i in repeating else children[i].count for i in keep}
        needed = sum(counts[i] * children[i].limits(axis)[0] for i in keep)
        if needed <= total + EPS:
            break
        optional = [i for i in keep if not children[i].required]
        if not optional:
            raise LayoutError(f"Needs at least {needed:.2f} m, only {total:.2f} m available")
        keep.remove(max(optional, key=lambda i: (children[i].drop_priority, i)))

    if repeating:
        others = [i for i in keep if i not in repeating]
        # Flexible filler gives way to repeats, so size the rest at its natural width but at most once.
        rest = sum(counts[i] * children[i].size[axis] for i in others)
        low_rest = sum(counts[i] * children[i].limits(axis)[0] for i in others)
        unit = sum(children[i].size[axis] for i in repeating)
        low_unit = sum(children[i].limits(axis)[0] for i in repeating)
        wanted = max(1, round((total - rest) / unit)) if unit > EPS else 1
        most = max(1, math.floor((total - low_rest + EPS) / low_unit)) if low_unit > EPS else wanted
        for i in repeating:
            counts[i] = min(wanted, most)

    # Spread the difference in proportion to size. Parts that reach a limit stop there.
    sizes = {i: children[i].size[axis] for i in keep}
    free = {i for i in keep if children[i].stretch[axis] != "fixed"}
    for _ in range(2 * len(keep) + 2):
        gap = total - sum(counts[i] * sizes[i] for i in keep)
        weights = {i: max(sizes[i], 1e-3) for i in free}
        base = sum(counts[i] * weights[i] for i in free)
        if abs(gap) <= EPS or base <= 0:
            break
        for i in list(free):
            low, high = children[i].limits(axis)
            target = sizes[i] + gap * weights[i] / base
            sizes[i] = min(high, max(low, target))
            if (gap > 0 and target >= high) or (gap < 0 and target <= low):
                free.discard(i)
    used = sum(counts[i] * sizes[i] for i in keep)
    if used > total + 1e-4:
        raise LayoutError(f"Parts take {used:.2f} m, only {total:.2f} m available")
    return [(i, counts[i], sizes[i]) for i in keep]


def slack(node: Node, total: float) -> float:
    """Metres a row or column leaves empty because nothing in it may grow."""
    axis = 0 if node.layout == "row" else 1
    return total - sum(copies * size for _, copies, size in split(node.children, axis, total))


def margins(inset: Any) -> Tuple[float, float]:
    return (inset[0], inset[1]) if isinstance(inset, (list, tuple)) else (inset, inset)


def _place(node: Node, axis: int, total: float) -> Tuple[float, float]:
    """Start and size of a layered child on one axis."""
    anchor, inset, size = node.anchor[axis], node.inset[axis], node.size[axis]
    if anchor == "stretch":
        start, end = margins(inset)
        return start, max(0.0, total - start - end)
    if node.stretch[axis] != "fixed":
        size = max(node.limits(axis)[0], min(size, total - abs(inset)))
    if anchor == "start":
        return inset, size
    if anchor == "end":
        return total - size - inset, size
    if anchor == "center":
        return (total - size) / 2 + inset, size
    raise LayoutError(f"Unknown anchor {anchor!r}")


def _with(node: Node, **changes: Any) -> Node:
    """Shallow copy for drawing; never edited."""
    clone = Node.__new__(Node)
    clone.__dict__.update(node.__dict__)
    clone.__dict__.update(changes)
    return clone


def _patterned(node: Node, copy_number: int) -> Tuple[Node, float, float]:
    """Apply rhythm rules: (part to draw, extra depth, shift across the running axis)."""
    depth = shift = 0.0
    for rule in node.pattern:
        value = rule["values"][(copy_number + rule.get("phase", 0)) % len(rule["values"])]
        if rule["kind"] == "color" and value is not None:
            node = _with(node, palette={**node.palette, rule["slot"]: value})
        elif rule["kind"] == "depth":
            depth += value or 0.0
        elif rule["kind"] == "stagger":
            shift += value or 0.0
        elif rule["kind"] == "mirror" and value:
            node = _with(node, mirrored=not node.mirrored)
    return node, depth, shift


def resolve(root: Node, width: Optional[float] = None, height: Optional[float] = None) -> List[Placed]:
    """Place every part for a wall of ``width`` x ``height`` metres, parents before children."""
    out: List[Placed] = []

    def visit(node: Node, path, x, y, w, h, parent: Placed) -> None:
        depth = parent.depth + node.depth
        mirrored, flipped = parent.mirrored ^ node.mirrored, parent.flipped ^ node.flipped
        palette = {**parent.palette, **node.palette} if node.palette else parent.palette
        shear, bulge, ceilings = parent.shear, parent.bulge, parent.ceilings
        if node.skew:
            shear = (shear[0] + node.skew, shear[1] if shear[0] else x)
        if node.curve:
            bulge = (node.curve, x, x + w)
        if node.clip:
            left, right = reversed(node.clip) if mirrored else node.clip
            slope = (right - left) / w
            ceilings += ((slope, y + left - slope * x),)
        if any(max(s * x + c, s * (x + w) + c) <= y + EPS for s, c in ceilings):
            return  # entirely above a sloped edge
        here = Placed(node, path, x, y, x + w, y + h, depth, mirrored, flipped, palette, shear, bulge, ceilings)
        out.append(here)

        boxes = []
        if node.layout == "layers":
            for i, child in enumerate(node.children):
                drawn, extra, shift = _patterned(child, 0)
                cx, cw = _place(drawn, 0, w)
                cy, ch = _place(drawn, 1, h)
                boxes.append((i, 0, drawn, cx, cy + shift, cw, ch, extra))
        else:
            across = node.layout == "row"
            cursor = 0.0
            for i, copies, size in split(node.children, 0 if across else 1, w if across else h):
                for k in range(copies):
                    drawn, extra, shift = _patterned(node.children[i], k)
                    boxes.append((i, k, drawn, cursor, shift, size, h, extra) if across
                                 else (i, k, drawn, shift, cursor, w, size, extra))
                    cursor += size
        for i, k, child, cx, cy, cw, ch, extra in boxes:
            if mirrored:
                cx = w - cx - cw
            if flipped:
                cy = h - cy - ch
            if extra:
                child = _with(child, depth=child.depth + extra)
            visit(child, path + ((i, k),), x + cx, y + cy, cw, ch, here)

    width = root.size[0] if width is None else width
    height = root.size[1] if height is None else height
    visit(root, (), 0.0, 0.0, width, height, Placed(root, (), 0, 0, 0, 0, 0.0, False, False, {}))
    return out
