"""Endpoints for the library explorer (``/static/grammar/explorer.html``).

    GET /api/grammar/library      everything the page lists
    GET /api/grammar/preview      one building type on a rectangle, ready for the 3D viewer
"""
from __future__ import annotations

import inspect
import json
import re
from collections import Counter
from functools import lru_cache
from typing import Any, Dict, List, Optional, Tuple

from fastapi import Depends, APIRouter, HTTPException, Query
from fastapi.responses import Response

from ..models import BuildingPrism
from .compose import compose, outline, preset, recipes, stand
from .designs import full_name, parse, source
from .library import PARENT_LEVELS, load_library
from .modifications import catalogue, modify
from .node import Node
from .operations import OPERATIONS
from .presets import apply_preset
from .surroundings import catalogue as around, surround
from .volumes import to_prisms
from .craft import FINISH, TREATMENTS, DETAILS
from .skyline import CROWNS, METALS, REFERENCES
from .massing import PATTERNS
from .cancellation import checkpoint, monitor_preview
from .constellations import OUTLINES
from .estates import ROUTES
from .assemblies import KITS, PROFILES, components
from .studio import generate
from .materials import intent
from .districts import PLANS, ZONES, valid_zones
from .commons import YARDS
from .programmes import REGISTERS
from .massing import MODES, STEPPING
from .atlas import FINISHES
from .observations import MOTIFS,SOURCES

router = APIRouter(prefix="/api/grammar", tags=["grammar"])
SHOWN = {"id", "footprint_local", "fitted_footprint_local", "height", "osm_height", "facades", "facade_elements", "fitted_axes", "centroid_local"}


def patterns(spec: Dict[str, Any]) -> List[str]:
    """Every wall pattern of a recipe, its extra volumes included."""
    return [v[k]["pattern"] for v in [spec, *(spec.get("volumes") or [])] for k in ("front", "side", "back") if isinstance(v.get(k), dict)]


def names_of(token: str) -> List[str]:
    """Library names in one pattern token, without colour, width and mirror marks."""
    return [full_name(n.lstrip("~")) for n in re.split(r"[:=]", token)[0].split("/")]


def learned_neighbours() -> List[Dict[str, Any]]:
    """Strips and bays that stand side by side in the building types, counted over types."""
    pairs: Counter = Counter()
    for name in recipes():
        found = set()
        for pattern in patterns(preset(name)):
            flat: List[str] = []
            for item in parse(pattern):
                tokens = [item] if isinstance(item, str) else item[1] * 2
                flat += [names_of(t)[0] for t in tokens]
            found |= {tuple(sorted(p)) for p in zip(flat, flat[1:]) if p[0] != p[1] and "@" not in "".join(p)}
        pairs.update(found)
    return [{"a": a, "kind": "next-to", "b": b, "used": n} for (a, b), n in pairs.items()]


@lru_cache(maxsize=1)
def library_json() -> str:
    library = load_library()
    shapes = source()
    drawings={}
    for kit in KITS:
        for profile in PROFILES:
            key=kit+"."+profile
            drawings[key]={"width":3,"parts":[[key,*[v*3 for v in part["uv"]],.018,part["thick"],part["color"]] for part in components(kit,profile)]}
    shapes={**shapes,"cells":{**shapes["cells"],**drawings}}
    used: Dict[str, List[str]] = {}
    types = []
    for name, item in {p["id"]: p for p in library.lists["presets"]}.items():
        entry = {"id": name, "number": item["number"], "title": item["title"], "group": item["group"]}
        if name in recipes():
            spec = preset(name)
            entry.update({k: spec.get(k) for k in ("era", "class", "levels", "size", "storey", "front", "side", "back", "volumes", "roof", "colors")},
                         like=recipes()[name].get("like"), source="recipe")
            parts = {n for p in patterns(spec) for i in parse(p) for t in ([i] if isinstance(i, str) else i[1]) for n in names_of(t)}
            walls = [v[k] for v in [spec, *(spec.get("volumes") or [])] for k in ("front", "side", "back") if isinstance(v.get(k), dict)]
            parts |= {f"row.ground.{w['ground']}" for w in walls if w.get("ground")} | {f"row.crown.{w['crown']}" for w in walls if w.get("crown")}
            for v in [spec, *(spec.get("volumes") or [])]:
                roofs = v.get("roof") or []
                parts |= {f"roof.{r}" for r in ([roofs] if isinstance(roofs, str) else roofs)} | ({v["type"]} if v.get("type") else set())
            for part in sorted(parts):
                used.setdefault(part, []).append(name)
        elif name in library.presets:
            learned = library.presets[name]
            entry.update(levels=learned["levels"], source="v1", learned_from=len(learned["learned_from"]), note=learned.get("note"),
                         size=[round(learned["faces"]["front"]["size"][0], 1) if "front" in learned["faces"] else 22, 14])
            for part in sorted({n.type for f in learned["faces"].values() for n in Node.from_dict(f).walk()}):
                used.setdefault(part, []).append(name)
        types.append(entry)
    declared = [dict(e) for e in library.edges.values()]
    known = {(e["a"], e["b"]) for e in declared} | {(e["b"], e["a"]) for e in declared}
    edges = declared + [e for e in learned_neighbours() if (e["a"], e["b"]) not in known]
    rules = catalogue()["modifications"]
    titles = {f"{m['section']}.{m['id']}": m["title"] for m in library.lists["modifications"]}
    changes = [{"id": n, "title": titles.get(n, n), "section": n.rsplit(".", 1)[0], **{k: r.get(k) for k in ("on", "scope", "rate", "choice", "excludes", "requires", "needs", "era")},
                "parts": len(r.get("parts", [])) + (1 if r.get("box") else 0), "colours": sum(r.get("paint", {}).values(), [])} for n, r in rules.items()]
    data = {
        "outlines":OUTLINES,"routes":list(ROUTES),"kits":list(KITS),"profiles":PROFILES,"zones":ZONES,"districts":PLANS,"yards":YARDS,"registers":REGISTERS,"modes":MODES,"motifs":MOTIFS, "studies":SOURCES,"sectionsOfWork":FINISHES,"references":REFERENCES, "patterns":PATTERNS, "crowns":CROWNS, "metals":METALS, "finishes":FINISH, "treatments":TREATMENTS, "details":DETAILS,
        "parts": {n: {k: v for k, v in library.spec(n).items() if k in ("level", "title", "section", "gate", "constraints")} | (
            {"used": used[n]} if n in used else {}) for n in library.types},
        "shapes": shapes, "types": types, "edges": edges, "choices": library.choices, "changes": changes, "implies": catalogue()["implies"],
        "surroundings": around(), "levels": PARENT_LEVELS,
        "operations": [{"name": n, "does": inspect.getdoc(f) or "", "arguments": [p for p in arguments(f)]} for n, f in OPERATIONS.items()],
        "eras": library.lists["eras"], "classes": library.lists["classes"], "flexibility": library.lists["flexibility_rules"],
        "sections": {"10.2": "Balcony enclosures", "10.3": "Windows and doors", "10.4": "Added volume", "10.5": "New finishes",
                     "10.6": "Equipment and clutter", "10.7": "Shops", "10.8": "Decay","10.9":"Resident add-ons"},
    }
    return json.dumps(data, ensure_ascii=False, default=list)


def arguments(function: Any) -> List[str]:
    """Named settings of an operation, read from its first lines of documentation or signature."""
    inner = inspect.getclosurevars(function).nonlocals.get("function", function)
    return [p for p in inspect.signature(inner).parameters if p not in ("root", "path", "library", "context", "rng")]


@router.get("/library")
def library_endpoint() -> Response:
    return Response(library_json(), media_type="application/json")


def build(name: str, levels: Optional[int] = None, width: Optional[float] = None, depth: Optional[float] = None, changes: float = 0.0,
          around_it: bool = False, seed: int = 0) -> Tuple[Node, List[BuildingPrism], List[Dict[str, Any]]]:
    """A building type on its usual footprint, or one of another size."""
    library = load_library()
    if name in recipes():
        spec = preset(name)
        size = [width or spec["size"][0], depth or spec["size"][1]]
        count = levels or round(sum(spec["levels"]) / 2)
        building = stand(outline(spec.get("plan", "bar"), *size), count * spec.get("storey", 3.0), count, name)
        tree, era, kind = compose(spec, building), spec["era"], spec["class"]
    elif name in library.presets:
        learned = library.presets[name]
        natural = max(learned["faces"]["front"]["size"][0] if "front" in learned["faces"] else 22.0, 8.0)
        count = levels or round(sum(learned["levels"]) / 2)
        building = stand(outline("bar", width or natural, depth or min(natural, 16.0)), count * 3.0, count, name)
        tree, era, kind = apply_preset(learned, building), "late_socialist", "point_tower"
    else:
        raise KeyError(name)
    records: List[Dict[str, Any]] = []
    if changes > 0:
        tree, records = modify(tree, building, library, era=era, building_class=kind, intensity=changes, seed=seed)
    if around_it:
        tree, placed = surround(tree, building, library, kind, seed)
        records = records + placed
    return tree, to_prisms(tree, building), records


@router.get("/preview", dependencies=[Depends(monitor_preview)])
def preview(type: str, levels: Optional[int] = Query(None, ge=1, le=50), width: Optional[float] = Query(None, ge=3, le=140),
            depth: Optional[float] = Query(None, ge=3, le=80), changes: float = Query(0, ge=0, le=4), around: bool = False,
            seed: int = Query(0, ge=0, le=9999), revision:int=Query(0,ge=0,le=9999), mode:str="mixed",
            stepping:str="natural", intensity:int=Query(2,ge=1,le=10), roof:str="", rise:float=Query(1,ge=.5,le=2),finish:str="graphite",
            detail:int=Query(0,ge=0,le=4),joinery:str="original",treatment:str="baseline",site:str="baseline",
            kit:str="",profile:str="slim",interval:int=Query(1,ge=1,le=20),pattern:str="",simplified:bool=False,mix:float=Query(0,ge=0,le=1),density:float=Query(1,ge=0,le=2),
            coherence:float=Query(.2,ge=0,le=1), secondary:str="",rear:str="",side:str="",construction:str="",
            front_angle:Optional[float]=Query(None,ge=0,le=360),spacing:float=Query(1,ge=.1,le=3),
            streets:float=Query(1,ge=.1,le=3),rotation:float=Query(0,ge=0,le=360),stagger:float=Query(0,ge=-20,le=20),
            height_mix:float=Query(1,ge=0,le=1.5),scatter:float=Query(0,ge=0,le=10),repeat:int=Query(1,ge=1,le=4),
            angle_mix:float=Query(0,ge=0,le=45),scale_mix:float=Query(0,ge=0,le=.4),
            motif:str="",study_face:int=Query(-1,ge=-1,le=48),bays:float=Query(1,ge=.5,le=2),relief:float=Query(1,ge=.3,le=2),
            breadth:float=Query(1,ge=.35,le=1.6),projection:float=Query(1,ge=.2,le=2),
            annex_height:float=Query(0,ge=0,le=1.5),face_start:int=Query(0,ge=0,le=20),
            road:float=Query(6,ge=2,le=20),walk:float=Query(1.8,ge=.6,le=5),green:float=Query(.4,ge=0,le=1),
            zones:str=Query("",max_length=32),spine:int=Query(0,ge=0,le=4),cross_axis:float=Query(1,ge=1,le=3),
            access:str="",edge:str="contour",parking:int=Query(0,ge=0,le=120),garage:int=Query(0,ge=0,le=6),outbuildings:int=Query(0,ge=0,le=24),
            links:int=Query(2,ge=0,le=6),plaza:float=Query(0,ge=0,le=50),grade:float=Query(0,ge=-1,le=1),bend:float=Query(0,ge=-1,le=1),
            district:str="",boulevard:float=Query(18,ge=10,le=36),median:float=Query(3,ge=0,le=10),
            service:float=Query(5,ge=3,le=9),margin:float=Query(7,ge=4,le=25),stretch:float=Query(1,ge=1,le=2),
            amenity:str="",yard_detail:int=Query(5,ge=1,le=5),yard_scale:float=Query(1,ge=.8,le=1.5),
            lift:float=Query(0,ge=0,le=6),register:str="",tiers:int=Query(5,ge=1,le=5),
            modules:int=Query(2,ge=1,le=8),setback:float=Query(.12,ge=.05,le=.36),
            street_detail:int=Query(1,ge=0,le=3),tree_spacing:float=Query(8,ge=4,le=16)) -> Response:
    options = locals().copy()
    options["name"] = options.pop("type")
    for value in (type,secondary or type):
        if value not in recipes() and value not in load_library().presets:
            raise HTTPException(404, f"No building type {value!r}")
    for value,allowed in ((access,["",*ROUTES]),(edge,["contour","forest","river","rectangle","ridge"]),(kit,["",*KITS]),(profile,PROFILES),(mode,MODES),(stepping,STEPPING),(district,["",*PLANS]),(amenity,["","off",*YARDS]),(register,["",*REGISTERS]),(joinery,FINISH),(construction,["",*FINISHES]),(treatment,TREATMENTS),
                          (motif,["",*MOTIFS]),(site,TREATMENTS),(finish,METALS),(pattern,["",*PATTERNS]),
                          (roof,["",*CROWNS,*(n[5:] for n in source()["roofs"])]),
                          (rear,["",*source()["strips"]]),(side,["",*source()["strips"]])):
        if value not in allowed:
            raise HTTPException(422, f"Unknown design option {value!r}")
    if not valid_zones(district,zones):
        raise HTTPException(422,"Keep at least one housing or civic plot and match the district grid.")
    adjustments=[]
    tree,blocks,records = generate(**options,adjustments=adjustments)
    def serialized():
        for b in blocks:
            checkpoint()
            yield b.model_dump_json(include=SHOWN)
    buildings = ",".join(serialized())
    counts = Counter(r["id"] for r in records)
    meta = dict(material_intent=intent(blocks),parts=tree.complexity(),changes=counts.most_common(),summary={**tree.params,"adjustments":adjustments})
    return Response('{"buildings":['+buildings+'],'+json.dumps(meta)[1:],media_type="application/json")
