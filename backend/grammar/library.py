"""Part types, alternatives and the combination graph. All content lives in ``data/*.json``.

Three structures share the same type names:
- composition: which parts a type may contain (``parents`` of each type, or its level by default)
- choices: for each slot, the alternatives with prior weights, gated by era and building class
- edges: weighted relations between types (see ``EDGE_KINDS``)
"""
from __future__ import annotations

import json
import math
import random
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from .node import LEVELS, Node

DATA_DIR = Path(__file__).parent / "data"
EDGE_KINDS = ("next-to", "replaces", "merges-with", "splices-into", "implies", "excludes", "requires", "inherits-from")
SYMMETRIC = {"next-to", "merges-with", "excludes"}
# A part may contain parts of its own level (recursion) or of a finer level.
PARENT_LEVELS = {
    "district": (),
    "neighbourhood": ("district",),
    "building": ("neighbourhood",),
    "detail": ("element",),
    "volume": ("building", "volume"),
    "roof": ("building", "volume", "roof"),
    "surroundings": ("building", "surroundings"),
    "face": ("volume", "face", "strip", "cell"),
    "row": ("face", "row", "strip", "cell"),
    "strip": ("face", "row", "strip"),
    "cell": ("face", "row", "strip", "cell"),
    "element": ("volume", "roof", "surroundings", "face", "row", "strip", "cell", "element"),
}
# Entries of a type definition that describe the type itself rather than a default part.
META = ("inherits", "parents", "params", "constraints", "title", "section", "origin", "notes", "group")


@dataclass
class Context:
    """What is known about the building while choosing parts."""

    era: Optional[str] = None
    building_class: Optional[str] = None

    def allows(self, gate: Dict[str, List[str]]) -> bool:
        for key, value in (("era", self.era), ("class", self.building_class)):
            if value is not None and gate.get(key) and value not in gate[key]:
                return False
        return True


@dataclass
class Library:
    types: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    choices: Dict[str, List[Dict[str, Any]]] = field(default_factory=dict)
    edges: Dict[Tuple[str, str, str], Dict[str, Any]] = field(default_factory=dict)
    presets: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    lists: Dict[str, List[Dict[str, Any]]] = field(default_factory=dict)  # eras, classes, materials...

    _by_kind: dict = field(default_factory=dict,init=False,repr=False,compare=False)

    def add(self, data: Dict[str, Any], origin: str = "") -> None:
        self._by_kind.clear()
        for name, spec in data.get("types", {}).items():
            if name in self.types:
                raise ValueError(f"{origin}: type {name!r} is defined twice")
            if spec.get("level") not in LEVELS and not spec.get("inherits"):
                raise ValueError(f"{origin}: type {name!r} has unknown level {spec.get('level')!r}")
            self.types[name] = spec
        for slot, options in data.get("choices", {}).items():
            self.choices.setdefault(slot, []).extend(options)
        for edge in data.get("edges", []):
            if edge["kind"] not in EDGE_KINDS:
                raise ValueError(f"{origin}: unknown relation {edge['kind']!r}")
            self.edges[edge["a"], edge["kind"], edge["b"]] = edge
        for name, items in data.get("lists", {}).items():
            self.lists.setdefault(name, []).extend(items)
        for name, spec in data.get("details", {}).items():
            # Sizes and limits for types that another file introduced.
            if name not in self.types:
                raise ValueError(f"{origin}: details for unknown type {name!r}")
            self.types[name] = {**self.types[name], **spec}
        for name, preset in data.get("presets", {}).items():
            if name in self.presets:
                raise ValueError(f"{origin}: preset {name!r} is defined twice")
            self.presets[name] = preset

    def check(self) -> None:
        """Every name used by a choice, relation or parent list must exist."""
        used = {o["type"] for options in self.choices.values() for o in options}
        used |= {name for a, _, b in self.edges for name in (a, b)}
        for spec in self.types.values():
            used |= set(spec.get("parents", [])) | ({spec["inherits"]} if spec.get("inherits") else set())
        missing = used - set(self.types)
        if missing:
            raise ValueError(f"Names without a type: {sorted(missing)}")
        for name in self.types:
            self.ancestors(name)

    def ancestors(self, name: str) -> List[str]:
        """The type and everything it inherits from, nearest first."""
        chain: List[str] = []
        while name:
            if name in chain:
                raise ValueError(f"Inheritance loop at {name!r}")
            chain.append(name)
            name = self.types.get(name, {}).get("inherits")
        return chain

    def spec(self, name: str) -> Dict[str, Any]:
        """Type definition with inherited values filled in."""
        out: Dict[str, Any] = {}
        for ancestor in reversed(self.ancestors(name)):
            for key, value in self.types.get(ancestor, {}).items():
                merge = isinstance(value, dict) and isinstance(out.get(key), dict)
                out[key] = {**out[key], **value} if merge else value
        return out

    def relation(self, a: str, kind: str, b: str) -> Optional[Dict[str, Any]]:
        """Nearest relation between two types, looking through inheritance."""
        for x in self.ancestors(a):
            for y in self.ancestors(b):
                found = self.edges.get((x, kind, y)) or (self.edges.get((y, kind, x)) if kind in SYMMETRIC else None)
                if found:
                    return found
        return None

    def related(self, a: str, kind: str) -> Iterable[Dict[str, Any]]:
        names = set(self.ancestors(a))
        # Index the shared, read-only catalogue once. In particular, validation
        # must not scan thousands of replacement edges per child for "requires".
        if self._by_kind:
            for x,y in self._by_kind.get(kind,()):
                if x in names or (kind in SYMMETRIC and y in names):
                    yield self.edges[x,kind,y]
        else:
            for (x,k,y),edge in self.edges.items():
                if k==kind and (x in names or (kind in SYMMETRIC and y in names)):
                    yield edge

    def may_contain(self, parent: Node, child: Node) -> bool:
        parents = self.spec(child.type).get("parents")
        if parents and not parent.type.startswith("generic"):
            return bool(set(self.ancestors(parent.type)) & set(parents))
        return parent.level in PARENT_LEVELS[child.level]

    def options(self, slot: str, context: Context = Context()) -> List[Tuple[str, float]]:
        """Alternatives allowed in this context, as (type, probability)."""
        allowed = []
        for option in self.choices.get(slot, []):
            gate = {**self.spec(option["type"]).get("gate", {}), **option.get("gate", {})}
            if context.allows(gate):
                allowed.append((option["type"], float(option.get("weight", 1.0))))
        total = sum(weight for _, weight in allowed)
        return [(name, weight / total) for name, weight in allowed] if total > 0 else []

    def log_prior(self, slot: str, name: str, context: Context = Context()) -> float:
        return math.log(max(dict(self.options(slot, context)).get(name, 0.0), 1e-9))

    def make(self, name: str, rng: Optional[random.Random] = None, **overrides: Any) -> Node:
        """A part with its typical proportions, or a random draw from its ranges when given ``rng``."""
        spec = self.spec(name)
        if not spec:
            raise KeyError(f"Unknown part type {name!r}")
        values = {key: value for key, value in spec.items() if key not in META}
        values["params"] = {key: draw(rule, rng) for key, rule in spec.get("params", {}).items()}
        values["type"] = name
        node = Node.from_dict(values)
        for key, value in overrides.items():
            if key not in Node.__dataclass_fields__:
                raise ValueError(f"Unknown node field {key!r}")
            setattr(node, key, value)
        return node


def draw(rule: Any, rng: Optional[random.Random] = None) -> Any:
    """A parameter value: its mean, or a normal draw kept inside its limits."""
    if not isinstance(rule, dict) or "mean" not in rule:
        return rule
    if rng is None:
        return rule["mean"]
    value = rng.gauss(rule["mean"], rule.get("spread", 0.0))
    return min(rule.get("max", math.inf), max(rule.get("min", -math.inf), value))


def read_library(directory: Path = DATA_DIR) -> Library:
    library = Library()
    for path in sorted(directory.glob("*.json")):
        library.add(json.loads(path.read_text(encoding="utf-8")), path.name)
    if directory == DATA_DIR:
        from .atlas import register
        register(library)
    library.check()
    return library


@lru_cache(maxsize=1)
def load_library() -> Library:
    """The shipped library. Shared, so treat it as read-only."""
    library=read_library()
    for x,k,y in library.edges:
        library._by_kind.setdefault(k,[]).append((x,y))
    return library
