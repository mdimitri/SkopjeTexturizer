"""One part of a building: anything from the whole volume to a window sill."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field, fields
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple

LEVELS = ("district", "neighbourhood", "building", "volume", "roof", "surroundings", "face", "row", "strip", "cell", "element", "detail")
LAYOUTS = ("layers", "row", "column")  # children overlap, run left to right, or run bottom to top
STRETCH = ("fixed", "scale", "repeat")
SOURCES = ("observed", "inferred", "borrowed", "generated")
FORMAT_VERSION = 1


def plain_copy(value: Any) -> Any:
    """Copy nested lists and dicts; much faster than ``copy.deepcopy`` for plain data."""
    if isinstance(value, dict):
        return {key: plain_copy(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain_copy(item) for item in value]
    return value


@dataclass
class Provenance:
    source: str = "generated"
    camera_ids: List[str] = field(default_factory=list)
    confidence: float = 0.0
    note: str = ""

    def __post_init__(self) -> None:
        if self.source not in SOURCES:
            raise ValueError(f"Unknown source {self.source!r}")


@dataclass
class Node:
    """Sizes are metres, x runs right, y runs up, positive depth comes out of the wall.

    In a ``row`` the children share the width according to ``stretch[0]``; in a ``column`` they
    share the height according to ``stretch[1]``. In ``layers`` each child is placed by ``anchor``.
    """

    type: str
    level: str
    size: List[float] = field(default_factory=lambda: [1.0, 1.0])
    min_size: Optional[List[float]] = None
    max_size: Optional[List[float]] = None
    layout: str = "layers"
    stretch: List[str] = field(default_factory=lambda: ["fixed", "fixed"])
    children: List["Node"] = field(default_factory=list)
    count: int = 1                      # consecutive copies along the parent's running axis
    required: bool = True
    drop_priority: int = 0              # among optional parts, the highest goes first
    anchor: List[str] = field(default_factory=lambda: ["center", "center"])  # start|center|end|stretch
    # Distance from the anchor. For "stretch": the margin on both sides, or a [start, end] pair.
    inset: List[Any] = field(default_factory=lambda: [0.0, 0.0])
    depth: float = 0.0                  # relative to the parent's plane
    thickness: float = 0.0
    mirrored: bool = False
    flipped: bool = False
    rotation: int = 0                   # quarter turns already applied, for the record
    skew: float = 0.0                   # rise per metre of width
    curve: float = 0.0                  # bulge at mid-width, metres
    clip: Optional[List[float]] = None  # highest y at the left and right edge, e.g. under a gable
    palette: Dict[str, Any] = field(default_factory=dict)   # slot -> colour or other slot
    paint: Optional[str] = None         # slot that colours this part
    params: Dict[str, Any] = field(default_factory=dict)
    pattern: List[Dict[str, Any]] = field(default_factory=list)  # alternate / stagger rules
    gate: Dict[str, List[str]] = field(default_factory=dict)     # era and class this part fits
    cues: List[str] = field(default_factory=list)
    bind: Dict[str, str] = field(default_factory=dict)           # field -> "label.field"
    label: Optional[str] = None
    locked: List[str] = field(default_factory=list)              # fields the fitter must not change
    provenance: Provenance = field(default_factory=Provenance)
    seed: int = 0

    def __post_init__(self) -> None:
        if self.level not in LEVELS:
            raise ValueError(f"Unknown level {self.level!r}")
        if self.layout not in LAYOUTS:
            raise ValueError(f"Unknown layout {self.layout!r}")
        if any(rule not in STRETCH for rule in self.stretch):
            raise ValueError(f"Unknown stretch rule in {self.stretch}")
        if self.count < 1:
            raise ValueError("count must be at least 1")

    def limits(self, axis: int) -> Tuple[float, float]:
        """Allowed size range. Fixed parts keep their natural size."""
        size = self.size[axis]
        if self.stretch[axis] == "fixed":
            return size, size
        scale = self.stretch[axis] == "scale"
        low = self.min_size[axis] if self.min_size else size * 0.65
        high = self.max_size[axis] if self.max_size else (float("inf") if scale else size * 1.35)
        return min(low, size), max(high, size)

    def walk(self) -> Iterator["Node"]:
        yield self
        for child in self.children:
            yield from child.walk()

    def find(self, test: Callable[["Node"], bool]) -> Optional["Node"]:
        return next((node for node in self.walk() if test(node)), None)

    def at(self, path: Tuple[int, ...]) -> "Node":
        node = self
        for index in path:
            node = node.children[index]
        return node

    def copy(self) -> "Node":
        clone = Node.__new__(Node)
        for name, value in self.__dict__.items():
            if name == "children":
                value = [child.copy() for child in value]
            elif name == "provenance":
                value = Provenance(value.source, list(value.camera_ids), value.confidence, value.note)
            else:
                value = plain_copy(value)
            clone.__dict__[name] = value
        return clone

    def complexity(self) -> int:
        """Description length in parts. A repeated part is paid for once."""
        return sum(1 for _ in self.walk())

    def to_dict(self) -> Dict[str, Any]:
        """Plain data without default values."""
        out: Dict[str, Any] = {"type": self.type, "level": self.level}
        for name, default in _DEFAULTS.items():
            value = getattr(self, name)
            if value == default:
                continue
            if name == "children":
                out["children"] = [child.to_dict() for child in value]
            else:
                out[name] = asdict(value) if name == "provenance" else plain_copy(value)
        return out

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Node":
        data = dict(data)
        unknown = set(data) - {item.name for item in fields(cls)}
        if unknown:
            raise ValueError(f"Unknown node fields: {sorted(unknown)}")
        children = [cls.from_dict(child) for child in data.pop("children", [])]
        data = plain_copy(data)
        if "provenance" in data:
            data["provenance"] = Provenance(**data["provenance"])
        return cls(**data, children=children)


_DEFAULTS = {name: value for name, value in Node("", "element").__dict__.items() if name not in ("type", "level")}


def dumps(node: Node, **kwargs: Any) -> str:
    return json.dumps({"version": FORMAT_VERSION, "root": node.to_dict()}, ensure_ascii=False, **kwargs)


def loads(text: str) -> Node:
    data = json.loads(text)
    if data.get("version") != FORMAT_VERSION:
        raise ValueError(f"Unsupported derivation version {data.get('version')!r}")
    return Node.from_dict(data["root"])
