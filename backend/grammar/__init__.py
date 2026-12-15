"""Facade grammar: a reusable tree of architectural parts that snaps to any wall.

- ``node``       the parts and their provenance
- ``layout``     sizing rules: what stays fixed, what stretches, what repeats, what drops out
- ``operations`` edits on any part or sub-tree
- ``library``    part types, alternatives (choice tree) and the combination graph, loaded from data
- ``validate``   checks a derivation against the library
"""
from .layout import LayoutError, Placed, resolve
from .library import Library, load_library
from .node import Node, Provenance
from .validate import Issue, validate

__all__ = ["Issue", "LayoutError", "Library", "Node", "Placed", "Provenance", "load_library", "resolve", "validate"]
