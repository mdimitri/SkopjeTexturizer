"""The building that goes into the city: one clean design, chosen from three sources.

1. Terraced buildings (slabs found in the satellite shadow) become one block per slab with tidied walls.
2. Where v1 recognised the building its own design is kept, roofs included, as a grammar tree. Single walls that it only
   guessed are replaced by a copy of the building's best wall.
3. Where v1 fell back to coloured panels, a building type of the library or the tidied photo reading takes its place.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from ..models import BuildingPrism
from .convert import from_v1
from .evidence import View
from .fitter import borrow, fit_building
from .node import Node
from .tidy import cluster
from .volumes import fit_stepped

WORST = 6.5     # a single wall with more paints than this is guesswork even if the rest of the building is not
PATCHY = 4.3    # clearly different wall paints per wall; recognised buildings of the saved areas stay at 4.0 or less


def paints(building: BuildingPrism, wall: Optional[int] = None) -> float:
    """How many clearly different paints a wall has, averaged over walls by length. Designs have few, guesswork many."""
    found = []
    for face in (f for f in building.facades if wall is None or f.index == wall):
        panels = [(np.array(p.color_rgb, float), (p.u1 - p.u0) * (p.v1 - p.v0)) for p in face.pieces if p.color_rgb]
        if face.length >= 5 and panels:
            shared = cluster([c for c, _ in panels], [max(a, 1e-6) for _, a in panels], 12.0)
            found.append((len({tuple(np.round(c)) for c in shared}), face.length))
    return sum(n * w for n, w in found) / sum(w for _, w in found) if found else 99.0


def recognised(building: BuildingPrism) -> bool:
    """v1 gave this building a design, at least on a good part of its walls."""
    if paints(building) <= PATCHY:
        return True
    walls = [f for f in building.facades if f.length >= 5]
    good = sum(f.length for f in walls if paints(building, f.index) <= PATCHY)
    return good >= 0.35 * sum(f.length for f in walls)


def mend(tree: Node, building: BuildingPrism) -> Dict[str, str]:
    """Replace single patchy walls of a recognised building by its best wall of similar length. Returns each wall's origin."""
    faces = {n.params["index"]: k for k, n in enumerate(tree.children[0].children) if n.level == "face"}
    lengths = {f.index: f.length for f in building.facades}
    count = {i: paints(building, i) for i in faces if lengths[i] >= 5}
    good = [i for i, n in count.items() if n <= PATCHY]
    from .presets import roles
    role = roles(building)
    origin = {str(i): "v1" for i in faces}
    for index in (i for i, n in count.items() if n > WORST):
        compatible = [i for i in good if role[i]==role[index]]
        if compatible:
            donor = min(compatible, key=lambda i: abs(math.log(lengths[i] / lengths[index])) + 0.1 * count[i])
            face = borrow(tree.children[0].children[faces[donor]], lengths[index], building.height, f"wall {donor}")
            face.params = {"index": index}
            tree.children[0].children[faces[index]] = face
            origin[str(index)] = f"copy of wall {donor}"
    return origin


def finish(building: BuildingPrism, views: Dict[int, List[View]], slabs: Sequence[Dict[str, float]] = (),
           **options: Any) -> Tuple[Node, Dict[str, Any]]:
    """Tree of the final building and where its design came from. For a terraced building pass its taller photos."""
    if slabs:
        tall = building.model_copy(update={"height": max(s["height"] for s in slabs) + 2.0})
        tree, decided = fit_stepped(tall, views, slabs, clean=True, **{"use_presets": False, **options})
        return tree, {"source": "terraces", "walls": {f"{part}:{i}": f.origin for part, fits in decided.items() for i, f in fits.items()}}
    count = paints(building)
    if recognised(building):
        tree = from_v1(building)
        tree.params.setdefault("height", building.height)
        return tree, {"source": "recognised", "paints": round(count, 1), "walls": mend(tree, building)}
    tree, fits = fit_building(building, views, clean=True, **options)
    # Penthouses, chimneys and roof shapes come from v1 either way: no wall photo says anything about them.
    tree.children[0].children += [n for n in from_v1(building).children[0].children if n.level != "face"]
    return tree, {"source": "redesigned", "paints": round(count, 1), "walls": {str(i): f.origin for i, f in fits.items()}}
