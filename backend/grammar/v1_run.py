"""Runs v1 over the saved work areas and records which of its fitters produced each wall.

    .venv\\Scripts\\python.exe -m backend.grammar.v1_run [area ...]

v1 is called as it is; its functions are only wrapped to note their names. Results go to
``cache/grammar/v1/<area>.json`` and nothing else is written.
"""
from __future__ import annotations

import functools
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict, Iterator, List, Tuple

from ..config import CACHE_DIR, SESSIONS_DIR
from ..models import BuildingPrism

OUT = CACHE_DIR / "grammar" / "v1"
AREAS = ("Asnom_kuli", "Biser_kuli", "Ivana_staro_maalo", "Jane_kafeni", "Kenef", "aeroderom_zeleni", "bato_kuli",
         "karposh_kibriti", "novo_lisice_blokovi", "tri_biseri", "vlae_piramidi")
# The two buildings per area that the review sheets show.
REVIEW = {
    "Asnom_kuli": ("osm_38004421", "osm_38004422"), "Biser_kuli": ("osm_136173361", "osm_136173362"),
    "Ivana_staro_maalo": ("osm_127517683", "osm_127517710"), "Jane_kafeni": ("osm_38003230", "osm_38003238"),
    "Kenef": ("osm_37997017", "osm_38004418"), "aeroderom_zeleni": ("osm_127328372", "osm_38003215"),
    "bato_kuli": ("osm_38004600", "osm_38004601"), "karposh_kibriti": ("osm_121219870", "osm_121219872"),
    "novo_lisice_blokovi": ("osm_127317976", "osm_127317977"), "tri_biseri": ("osm_38002608", "osm_44660204"),
    "vlae_piramidi": ("osm_134206349", "osm_134206392"),
}
BUILDING_FITTERS = {
    "facade_tower_types": ("_paint_blue_crown_face", "_paint_jane_recessed_wing_tower_face", "_paint_jane_gable_brick_tower_face",
                           "_paint_brown_loggia_tower_face", "_paint_diagonal_brick_corner_subface", "_paint_green_split_tower_face"),
    "facade_blocks": ("_fit_terraced_mall", "_fit_arched_pavilion", "_fit_stepped_two_block", "_fit_zigzag_brick_block",
                      "_fit_green_wing_block"),
    "facade_reconstructor": ("fit_unclassified", "fit_compact", "fit_wings", "fit_stacks", "fit_layout", "fit_repetition",
                             "frontage", "fit_end"),
    "facade_estate": ("fit_estate",),
}


def trace(log: List[Tuple[str, List[int]]]) -> None:
    """Wrap v1's fitters so each success is noted as (name, faces it touched)."""
    import importlib

    def faces(result: Any, args: tuple) -> List[int]:
        found = []

        def look(value: Any, depth: int = 0) -> None:
            face = getattr(value, "face", None)
            if face is not None:
                found.append(face.index)
            elif hasattr(value, "index") and hasattr(value, "p0"):
                found.append(value.index)
            elif isinstance(value, (list, tuple)) and depth < 3:
                for item in value:
                    look(item, depth + 1)
        look(result)
        if not found:
            look(list(args))
        return sorted(set(found))

    for module_name, names in BUILDING_FITTERS.items():
        module = importlib.import_module(f"backend.{module_name}")
        for name in names:
            original = getattr(module, name)

            def wrapped(*args: Any, _original=original, _name=name, **kwargs: Any) -> Any:
                result = _original(*args, **kwargs)
                if result or _name.startswith("_paint"):  # painters return nothing
                    log.append((_name.lstrip("_"), faces(result, args)))
                return result
            setattr(module, name, functools.wraps(original)(wrapped))


def run_area(area: str) -> str:
    from ..facade_neighbors import complete_neighbors
    from ..facade_reconstructor import reconstruct_building_facades
    from ..facade_roof import reconstruct_roof_details
    from ..state_store import WorkspaceState

    start = time.time()
    log: List[Tuple[str, List[int]]] = []
    trace(log)
    state = WorkspaceState()
    state.restore_session(area)
    targets = [b.id for b in state.buildings.values() if b.status == "reconstructed"]
    scene, cache, branches = list(state.buildings.values()), {}, {}
    for name in targets:
        log.clear()
        state.buildings[name] = reconstruct_building_facades(
            state.buildings[name], state.cameras, scene, cache, state.meta.get("facade_max_distance_m", 100.0))
        branches[name] = list(log)
    for building in complete_neighbors(list(state.buildings.values()), set(targets)):
        reconstruct_roof_details(building, state.cameras)
        branches[building.id].append(("complete_neighbors", []))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{area}.json").write_text(json.dumps({
        "area": area, "branches": branches, "buildings": [state.buildings[name].model_dump() for name in targets],
    }), encoding="utf-8")
    return f"{area}: {len(targets)} buildings in {time.time() - start:.0f} s"


def load_area(area: str) -> Tuple[Dict[str, BuildingPrism], Dict[str, list]]:
    data = json.loads((OUT / f"{area}.json").read_text(encoding="utf-8"))
    return {b["id"]: BuildingPrism(**b) for b in data["buildings"]}, data["branches"]


def review_buildings() -> Iterator[Tuple[str, BuildingPrism, list]]:
    for area, names in REVIEW.items():
        buildings, branches = load_area(area)
        for name in names:
            yield area, buildings[name], branches[name]


def main() -> None:
    areas = sys.argv[1:] or [a for a in AREAS if (SESSIONS_DIR / f"{a}.json").exists()]
    with ProcessPoolExecutor(4) as pool:
        for line in pool.map(run_area, areas):
            print(line, flush=True)


if __name__ == "__main__":
    main()
