"""The 30 edits. Each returns a new tree and leaves the one it was given alone.

Use ``edit()`` to run one by name and have the result checked against the library.
"""
from __future__ import annotations

import random
from collections import Counter
from typing import Any, Callable, Dict, List, Sequence, Tuple

from .layout import margins, resolve, split
from .library import Context, Library
from .node import Node, Provenance
from .validate import Issue, validate

Path = Tuple[int, ...]
OPERATIONS: Dict[str, Callable[..., Node]] = {}


class EditError(ValueError):
    """The edit makes no sense here, or its result breaks a rule."""

    def __init__(self, message: str, issues: Sequence[Issue] = ()):
        super().__init__(message)
        self.issues = list(issues)


def operation(function: Callable[..., None]) -> Callable[..., Node]:
    """Register an in-place edit as an operation that works on a copy."""
    def run(root: Node, path: Path = (), **args: Any) -> Node:
        root = root.copy()
        try:
            function(root, tuple(path), **args)
        except (IndexError, KeyError, AttributeError) as exc:
            raise EditError(f"{function.__name__}: no such part or field ({exc})") from exc
        return root

    run.__name__, run.__doc__ = function.__name__, function.__doc__
    OPERATIONS[function.__name__] = run
    return run


def edit(root: Node, name: str, path: Path = (), *, library: Library, context: Context = Context(), **args: Any) -> Node:
    """Run an operation, refresh bound values, and reject a result that breaks a new rule."""
    # Edits move parts around, so compare problems by what they say and how often, not by path.
    before = Counter((i.rule, i.message) for i in validate(root, library, context))
    result = OPERATIONS[name](root, path, **args)
    apply_bindings(result)
    after = validate(result, library, context)
    fresh = Counter((i.rule, i.message) for i in after) - before
    if fresh:
        raise EditError(f"{name} rejected: " + "; ".join(message for _, message in fresh),
                        [i for i in after if (i.rule, i.message) in fresh])
    return result


def _axis(node: Node) -> int:
    if node.layout == "layers":
        raise EditError(f"{node.type} has overlapping children, not a row or column")
    return 0 if node.layout == "row" else 1


def _parent(root: Node, path: Path) -> Tuple[Node, int]:
    if not path:
        raise EditError("The root has no siblings")
    parent = root.at(path[:-1])
    parent.children[path[-1]]
    return parent, path[-1]


def _swap(root: Node, path: Path, node: Node) -> None:
    if path:
        parent, index = _parent(root, path)
        parent.children[index] = node
    else:
        root.__dict__.update(node.__dict__)


def filler(axis: int, size: float = 0.3) -> Node:
    """Plain wall that takes whatever room is left."""
    box = [1.0, 1.0]
    box[axis] = size
    return Node("generic_wall", "cell", size=box, min_size=[0.0, 0.0], stretch=["scale", "scale"], paint="wall")


def _placed_size(root: Node, path: Path) -> Tuple[float, float]:
    """Laid-out size of the first copy of a part."""
    wanted = tuple((i, 0) for i in path)
    for part in resolve(root):
        if part.path == wanted:
            return part.width, part.height
    raise EditError("The part was dropped from the layout")


def expanded(node: Node, total: float) -> List[Node]:
    """Children as separate copies with their laid-out sizes."""
    axis, out = _axis(node), []
    for index, copies, size in split(node.children, axis, total):
        for k in range(copies):
            child = node.children[index].copy()
            child.count, child.size[axis] = 1, size
            if child.stretch[axis] == "repeat":
                child.stretch[axis] = "scale"
            # A rhythm runs over the copies, so each one keeps its place in the cycle.
            for rule in child.pattern:
                rule["phase"] = rule.get("phase", 0) + k
            out.append(child)
    return out


# --- size and repetition ---------------------------------------------------------------------------

@operation
def repeat(root, path, count=None):
    """Repeat a part a set number of times, or as often as the wall allows."""
    parent, index = _parent(root, path)
    node, axis = parent.children[index], _axis(parent)
    if count is None:
        node.count, node.stretch[axis] = 1, "repeat"
        return
    if count < 1:
        raise EditError("count must be at least 1")
    node.count = count
    if node.stretch[axis] == "repeat":
        node.stretch[axis] = "scale"


@operation
def stretch(root, path, width=None, height=None):
    """Resize by adding or removing repeats first; fixed parts keep their size."""
    node = root.at(path)
    for axis, value in enumerate((width, height)):
        if value is not None:
            if value <= 0:
                raise EditError("Size must be positive")
            node.size[axis] = value


@operation
def scale(root, path, x=1.0, y=1.0):
    """Scale a part within its own limits."""
    node = root.at(path)
    for axis, factor in enumerate((x, y)):
        low, high = node.limits(axis)
        target = node.size[axis] * factor
        if factor != 1 and not low - 1e-6 <= target <= high + 1e-6:
            raise EditError(f"{node.type} may only be {low:.2f}-{high:.2f} m on that axis")
        node.size[axis] = target


@operation
def distribute(root, path):
    """Put equal flexible gaps between the children and at both ends."""
    node = root.at(path)
    axis = _axis(node)
    out = [filler(axis)]
    for child in expanded(node, _placed_size(root, path)[axis]):
        if child.type != "generic_wall":
            child.stretch[axis] = "fixed"
            out += [child, filler(axis)]
    node.children = out


@operation
def justify(root, path, to="center", fill=None):
    """Push the children to one end, or centre them. ``fill`` names the strips that absorb the rest."""
    node = root.at(path)
    axis = _axis(node)
    if to not in ("start", "center", "end"):
        raise EditError(f"Unknown side {to!r}")
    if fill:
        for child in node.children:
            child.stretch[axis] = "scale" if child.type in fill else "fixed"
            if child.type in fill:
                child.min_size = child.max_size = None
        return
    while len(node.children) > 1 and node.children[0].type == "generic_wall":
        node.children.pop(0)
    while len(node.children) > 1 and node.children[-1].type == "generic_wall":
        node.children.pop()
    if to != "start":
        node.children.insert(0, filler(axis))
    if to != "end":
        node.children.append(filler(axis))


# --- orientation and shape -------------------------------------------------------------------------

@operation
def mirror(root, path):
    """Swap left and right."""
    node = root.at(path)
    node.mirrored = not node.mirrored


@operation
def flip(root, path):
    """Swap top and bottom."""
    node = root.at(path)
    node.flipped = not node.flipped


@operation
def rotate(root, path, quarters=1):
    """Turn a part in steps of 90 degrees, anticlockwise."""
    def turn(node: Node) -> None:
        for name in ("size", "min_size", "max_size", "stretch"):
            value = getattr(node, name)
            if value:
                setattr(node, name, [value[1], value[0]])
        node.mirrored, node.flipped = node.flipped, node.mirrored
        for child in node.children:
            turn(child)
            # A point (x, y) moves to (height - y, x).
            ax, ay = child.anchor
            child.anchor = [{"start": "end", "end": "start"}.get(ay, ay), ax]
            across = child.inset[1]
            if ay == "center":
                across = -across
            elif isinstance(across, list):
                across = across[::-1]
            child.inset = [across, child.inset[0]]
        node.layout = {"row": "column", "column": "row"}.get(node.layout, node.layout)
        if node.layout == "row":
            node.children.reverse()

    node = root.at(path)
    if any(part.skew or part.curve or part.clip or part.pattern for part in node.walk()):
        raise EditError("Rotate before adding slopes, curves or rhythms")
    for _ in range(quarters % 4):
        turn(node)
    node.rotation = (node.rotation + quarters) % 4


@operation
def skew(root, path, rise=0.0):
    """Follow a slope: metres up per metre along the wall."""
    if abs(rise) > 1:
        raise EditError("Slope is steeper than 45 degrees")
    root.at(path).skew = rise


@operation
def curve(root, path, bulge=0.0):
    """Bow a part out of the wall (or into it) by ``bulge`` metres at its middle."""
    if abs(bulge) > _placed_size(root, path)[0] / 2 + 1e-6:
        raise EditError("Bulge is more than a half circle")
    root.at(path).curve = bulge


@operation
def offset(root, path, depth=0.0):
    """Move a part out of the wall (positive) or into it."""
    root.at(path).depth += depth


@operation
def inset(root, path, by=0.1):
    """Shrink a part on all sides; negative values grow it."""
    if path and _parent(root, path)[0].layout != "layers":
        raise EditError("Only overlapping parts can be inset; resize strips instead")
    node = root.at(path)
    for axis in (0, 1):
        if node.anchor[axis] == "stretch":
            node.inset[axis] = [value + by for value in margins(node.inset[axis])]
            continue
        size = node.size[axis] - 2 * by
        if size <= 0:
            raise EditError("Nothing is left after the inset")
        node.size[axis] = size
        if node.anchor[axis] in ("start", "end"):
            node.inset[axis] += by
        for limits in (node.min_size, node.max_size):
            if limits:
                limits[axis] = max(0.0, limits[axis] - 2 * by)


# --- cutting and joining ---------------------------------------------------------------------------

@operation
def cut(root, path, at=0.0, keep="start", tolerance=0.3):
    """Cut a row or column at the nearest seam and keep one side."""
    node = root.at(path)
    axis = _axis(node)
    total = _placed_size(root, path)[axis]
    parts, seams, run = expanded(node, total), [], 0.0
    for part in parts[:-1]:
        run += part.size[axis]
        seams.append(run)
    if not seams:
        raise EditError("There is no seam to cut")
    best = min(range(len(seams)), key=lambda i: abs(seams[i] - at))
    if abs(seams[best] - at) > tolerance:
        raise EditError(f"The nearest seam is at {seams[best]:.2f} m; a cut at {at:.2f} m would split a part")
    node.children = parts[:best + 1] if keep == "start" else parts[best + 1:]
    node.size[axis] = seams[best] if keep == "start" else total - seams[best]


@operation
def clip(root, path, left=None, right=None):
    """Keep only what lies under a straight line, given its height at the left and right edge."""
    if left is None or right is None or min(left, right) < 0:
        raise EditError("Give the line's height at both edges")
    root.at(path).clip = [float(left), float(right)]


@operation
def merge(root, path, first=0, last=1, into=None, library=None):
    """Join neighbouring children into one part as wide as all of them."""
    node = root.at(path)
    axis = _axis(node)
    group = node.children[first:last + 1]
    if not 0 <= first < last < len(node.children):
        raise EditError("Merging needs at least two neighbours")
    if library is not None:
        for a, b in zip(group, group[1:]):
            if a.type != b.type and not library.relation(a.type, "merges-with", b.type):
                raise EditError(f"{a.type} does not merge with {b.type}")
    total = sum(child.count * child.size[axis] for child in group)
    merged = group[0].copy()
    grown = total - merged.size[axis]
    merged.type, merged.count = into or merged.type, 1
    merged.size[axis] = total
    merged.min_size = merged.max_size = None
    if merged.layout == "layers":
        # Openings grow with the merged part instead of staying one bay wide.
        for child in merged.children:
            if child.anchor[axis] != "stretch":
                child.size[axis] += grown
                child.min_size = child.max_size = None
    node.children[first:last + 1] = [merged]


@operation
def splice(root, path, part=None, index=0):
    """Insert a part between the children of a row or column."""
    node = root.at(path)
    _axis(node)
    if not 0 <= index <= len(node.children):
        raise EditError("No such position")
    node.children.insert(index, part.copy())


@operation
def replace(root, path, part=None, keep_size=True):
    """Swap a part for another in the same place."""
    old, new = root.at(path).copy(), part.copy()
    if old.level != new.level:
        raise EditError(f"A {new.level} cannot take the place of a {old.level}")
    keep = ["count", "stretch", "anchor", "inset", "required", "drop_priority", "label"]
    for name in keep + (["size", "min_size", "max_size"] if keep_size else []):
        setattr(new, name, getattr(old, name))
    new.palette = {**old.palette, **new.palette}
    _swap(root, path, new)


@operation
def substitute(root, path, slot="", library=None, context=Context(), rng=None):
    """Swap a part for the alternative that fits this era and class."""
    options = [(name, weight) for name, weight in library.options(slot, context) if name != root.at(path).type]
    if not options:
        raise EditError(f"No alternative for {slot!r} in this era and class")
    if rng:
        name = rng.choices([n for n, _ in options], [w for _, w in options])[0]
    else:
        name = max(options, key=lambda option: option[1])[0]
    _swap(root, path, OPERATIONS["replace"](root, path, part=library.make(name)).at(path))


# --- snapping and alignment ------------------------------------------------------------------------

@operation
def snap_to_floors(root, path, pitch=3.0, ground=None):
    """Round the rows of a column to whole storeys. ``ground`` sets a different first storey."""
    node = root.at(path)
    if node.layout != "column":
        raise EditError("Only a column of rows has floors")
    rows = expanded(node, _placed_size(root, path)[1])
    for i, row in enumerate(rows):
        row.size[1] = ground if i == 0 and ground else max(1, round(row.size[1] / pitch)) * pitch
        row.stretch[1] = "fixed"
    node.children, node.size[1] = rows, sum(row.size[1] for row in rows)


@operation
def snap_to_edges(root, path, edges=(), tolerance=0.35):
    """Move the seams of a row or column onto measured edges that are close enough."""
    node = root.at(path)
    axis = _axis(node)
    parts = expanded(node, _placed_size(root, path)[axis])
    seams = [0.0]
    for part in parts:
        seams.append(seams[-1] + part.size[axis])
    for i in range(1, len(seams) - 1):
        near = [e for e in edges if abs(e - seams[i]) <= tolerance]
        if near:
            target = min(near, key=lambda e: abs(e - seams[i]))
            if seams[i - 1] + 0.02 < target < seams[i + 1] - 0.02:  # never cross a neighbour
                seams[i] = target
    for part, low, high in zip(parts, seams, seams[1:]):
        part.size[axis], part.stretch[axis] = high - low, "fixed"
    node.children = parts


@operation
def snap_to_corner(root, path, corner="start", axis=0, gap=0.0):
    """Anchor a layered part to an edge of its parent, so it stays there when the wall grows."""
    parent, index = _parent(root, path)
    if parent.layout != "layers":
        raise EditError("Use justify for rows and columns")
    if corner not in ("start", "center", "end"):
        raise EditError(f"Unknown side {corner!r}")
    node = parent.children[index]
    node.anchor[axis], node.inset[axis] = corner, gap


@operation
def align(root, path, to=(), tolerance=0.6):
    """Give a column the same floor lines as another one, for example around a corner."""
    node, model = root.at(path), root.at(tuple(to))
    axis = _axis(node)
    if _axis(model) != axis:
        raise EditError("A row cannot be aligned to a column")
    size = _placed_size(root, tuple(to))[axis]
    wanted = [part.size[axis] for part in expanded(model, size)]
    parts = expanded(node, _placed_size(root, path)[axis])
    if len(parts) != len(wanted):
        raise EditError(f"{len(parts)} parts cannot follow {len(wanted)}")
    if any(abs(part.size[axis] - value) > tolerance for part, value in zip(parts, wanted)):
        raise EditError("The lines are too far apart to be the same floors")
    for part, value in zip(parts, wanted):
        part.size[axis], part.stretch[axis] = value, "fixed"
    node.children, node.size[axis] = parts, size


@operation
def wrap(root, path, onto=(), width=1.0, side="start"):
    """Continue a strip around the corner onto the next face."""
    strip, face = root.at(path).copy(), root.at(tuple(onto))
    if face.layout != "row":
        raise EditError("The next face must be a row of strips")
    strip.count, strip.size[0], strip.stretch[0] = 1, width, "fixed"
    strip.mirrored = not strip.mirrored
    strip.params["wraps_from"] = list(path)
    face.children.insert(0 if side == "start" else len(face.children), strip)


@operation
def stack(root, path, part=None, at="top"):
    """Add a part above or below the others in a column."""
    node = root.at(path)
    if node.layout != "column":
        raise EditError("Stacking needs a column")
    node.children.insert(len(node.children) if at == "top" else 0, part.copy())
    node.size[1] += part.count * part.size[1]


# --- rhythm ------------------------------------------------------------------------------------------

@operation
def alternate(root, path, kind="color", values=(), slot="wall", phase=0):
    """Cycle a colour, depth or mirroring over the copies of a repeated part."""
    if kind not in ("color", "depth", "mirror"):
        raise EditError(f"Cannot alternate {kind!r}")
    if not values:
        raise EditError("Alternating needs values")
    rule = {"kind": kind, "values": list(values), "phase": phase}
    if kind == "color":
        rule["slot"] = slot
    root.at(path).pattern.append(rule)


@operation
def stagger(root, path, by=0.0, period=2, phase=0):
    """Shift every ``period``-th copy across the running direction."""
    if period < 2:
        raise EditError("period must be at least 2")
    root.at(path).pattern.append({"kind": "stagger", "values": [0.0] * (period - 1) + [by], "phase": phase})


@operation
def randomise(root, path, library=None, seed=0, amount=1.0):
    """Vary parameters inside their ranges. The same seed always gives the same result."""
    for number, node in enumerate(root.at(path).walk()):
        rng = random.Random(f"{seed}:{number}:{node.type}")
        node.seed = seed
        for key, rule in library.spec(node.type).get("params", {}).items():
            if isinstance(rule, dict) and "mean" in rule and f"params.{key}" not in node.locked:
                value = node.params.get(key, rule["mean"]) + rng.gauss(0.0, rule.get("spread", 0.0)) * amount
                node.params[key] = min(rule.get("max", value), max(rule.get("min", value), value))


# --- evidence and change over time -------------------------------------------------------------------

@operation
def fill_hidden(root, path, donor=(), note="sibling"):
    """Copy a seen part over one that no camera saw, and say so."""
    target, source = root.at(path).copy(), root.at(tuple(donor)).copy()
    if any(node.provenance.source == "observed" for node in target.walk()):
        raise EditError("This part was observed; it must not be overwritten")
    for node in source.walk():
        seen = node.provenance
        node.provenance = Provenance("borrowed", seen.camera_ids, seen.confidence * 0.5, note)
    for name in ("size", "count", "anchor", "inset", "stretch"):
        setattr(source, name, getattr(target, name))
    _swap(root, path, source)


@operation
def degrade(root, path, kind="wear", intensity=0.5, part=None):
    """Record a change made after construction, optionally adding the part that came with it."""
    if not 0 <= intensity <= 1:
        raise EditError("intensity runs from 0 to 1")
    node = root.at(path)
    if part is not None and node.layout != "layers":
        raise EditError("Additions go on a cell, not on a row of parts")
    node.params.setdefault("modifications", []).append({"kind": kind, "intensity": intensity})
    if part is not None:
        node.children.append(part.copy())


@operation
def bind(root, path, field="size.0", to=""):
    """Tie a value to the same value of a labelled part, so both change together."""
    root.at(path).bind[field] = to
    apply_bindings(root)


def _get(node: Node, field: str) -> Any:
    name, _, key = field.partition(".")
    value = getattr(node, name)
    return value[int(key) if isinstance(value, list) else key] if key else value


def _set(node: Node, field: str, value: Any) -> None:
    name, _, key = field.partition(".")
    if not key:
        setattr(node, name, value)
        return
    target = getattr(node, name)
    target[int(key) if isinstance(target, list) else key] = value


def apply_bindings(root: Node) -> None:
    """Copy bound values from their source, in place. Chains settle in a few passes."""
    bound = [(node, field, source) for node in root.walk() for field, source in node.bind.items()]
    if not bound:
        return
    labels = {node.label: node for node in root.walk() if node.label}
    sources = {f"{node.label}.{field}": source for node, field, source in bound if node.label}
    for _, _, source in bound:
        if source.partition(".")[0] not in labels:
            raise EditError(f"No part is labelled {source.partition('.')[0]!r}")
        seen = set()
        while source in sources:
            if source in seen:
                raise EditError(f"Bound values form a loop at {source}")
            seen.add(source)
            source = sources[source]
    for _ in bound:  # a chain of n values settles in at most n passes
        for node, field, source in bound:
            label, _, remote = source.partition(".")
            _set(node, field, _get(labels[label], remote))

from .assemblies import install
install(operation)
