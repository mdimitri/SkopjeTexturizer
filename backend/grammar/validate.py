"""Checks a derivation against the library after every edit."""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Tuple

from .layout import LayoutError, resolve
from .library import Context, Library
from .node import Node


@dataclass(frozen=True)
class Issue:
    rule: str
    path: Tuple[int, ...]
    message: str


def is_generic(node: Node) -> bool:
    return node.type.startswith("generic")


def validate(root: Node, library: Library, context: Context = Context(), width: Optional[float] = None,
             height: Optional[float] = None) -> List[Issue]:
    """Everything that breaks a rule, or an empty list."""
    issues: List[Issue] = []

    def visit(node: Node, path: Tuple[int, ...], above: Tuple[str, ...]) -> None:
        known = node.type in library.types
        if not known:
            issues.append(Issue("type", path, f"{node.type} is not in the library"))
        elif not is_generic(node):
            check_spec(node, path)
        gate = {**(library.spec(node.type).get("gate", {}) if known else {}), **node.gate}
        if not context.allows(gate):
            issues.append(Issue("gate", path, f"{node.type} does not belong to {context.era} / {context.building_class}"))
        family = {name for child in node.children for name in library.ancestors(child.type)}
        above = above + tuple(library.ancestors(node.type))
        for i, child in enumerate(node.children):
            here = path + (i,)
            if not library.may_contain(node, child):
                issues.append(Issue("parent", here, f"{child.type} cannot sit in {node.type}"))
            for edge in library.related(child.type, "requires"):
                if edge["b"] not in family and edge["b"] not in above:
                    issues.append(Issue("requires", here, f"{child.type} needs {edge['b']}"))
            for other in node.children[i + 1:]:
                edge = library.relation(child.type, "excludes", other.type)
                if edge and node.layout == "layers":
                    issues.append(Issue("excludes", here, f"{child.type} cannot share a place with {other.type}"))
        if node.layout != "layers":
            # A repeated part also touches its own copies.
            run = []
            for i, child in enumerate(node.children):
                run += [(i, child)] * (2 if child.count > 1 or "repeat" in child.stretch else 1)
            for (_, left), (j, right) in zip(run, run[1:]):
                check_neighbours(left, right, path + (j,))
        for i, child in enumerate(node.children):
            visit(child, path + (i,), above)

    def check_spec(node: Node, path: Tuple[int, ...]) -> None:
        spec = library.spec(node.type)
        if spec["level"] != node.level:
            issues.append(Issue("level", path, f"{node.type} is a {spec['level']}, not a {node.level}"))
        for key, rule in spec.get("params", {}).items():
            value = node.params.get(key)
            if isinstance(rule, dict) and isinstance(value, (int, float)):
                if not rule.get("min", value) - 1e-6 <= value <= rule.get("max", value) + 1e-6:
                    issues.append(Issue("range", path, f"{node.type}.{key} = {value:.2f} is outside its range"))

    def check_neighbours(left: Node, right: Node, path: Tuple[int, ...]) -> None:
        if is_generic(left) or is_generic(right):
            return
        if library.relation(left.type, "excludes", right.type):
            issues.append(Issue("excludes", path, f"{right.type} cannot be next to {left.type}"))
            return
        # A type marked "closed" only tolerates the neighbours that the graph lists.
        for a, b in ((left, right), (right, left)):
            closed = library.spec(a.type).get("constraints", {}).get("closed")
            if closed and not library.relation(a.type, "next-to", b.type):
                issues.append(Issue("next-to", path, f"{b.type} is not a listed neighbour of {a.type}"))

    visit(root, (), ())
    try:
        placed = resolve(root, width, height)
    except LayoutError as exc:
        return issues + [Issue("layout", (), str(exc))]
    for part in placed:
        if is_generic(part.node) or part.node.type not in library.types:
            continue
        rules = library.spec(part.node.type).get("constraints", {})
        path = tuple(i for i, _ in part.path)
        for name, value in (("width", part.width), ("height", part.height)):
            low, high = rules.get(name, (0.0, float("inf")))
            if not low - 0.005 <= value <= high + 0.005:
                issues.append(Issue("size", path, f"{part.node.type} {name} {value:.2f} m is outside {low}-{high} m"))
        low, high = rules.get("depth", (-float("inf"), float("inf")))
        if not low - 1e-6 <= part.depth <= high + 1e-6:
            issues.append(Issue("depth", path, f"{part.node.type} sits {part.depth:.2f} m from the wall"))
    return list(dict.fromkeys(issues))
