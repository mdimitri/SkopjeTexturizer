"""Shared Novo Lisice generators. Read numeric fits and material samples, never execute export scripts."""
import json
import logging
from functools import lru_cache
from pathlib import Path
from . import block, low, east, west, screen, bato, tower, details

HERE = Path(__file__).parent
EXPORTS = HERE.parents[2] / "overfittedExports" / "3D_data"
def _catalog():
    items = [json.loads(p.read_bytes()) for p in EXPORTS.glob("osm_*/library.json")]
    items.sort(key=lambda item:item["order"])
    return ({item["key"]:item["spec"] for item in items},
            {item["key"]:item["roofFinishes"] for item in items})

MEMBERS, FINISHES = _catalog()
ENGINES = dict(block=block, low=low, east=east, west=west, screen=screen)

def entries():
    # An incomplete import must not take down unrelated address families.
    eligible={}
    for key, spec in MEMBERS.items():
        try:
            recipe(key)
        except (ValueError, KeyError, TypeError, OSError) as exc:
            logging.getLogger(__name__).error("Survey model %s unavailable: %s",key,exc)
            continue
        eligible[key]=spec
    for key, spec in eligible.items():
        if spec["family"] != key:
            continue
        members = [dict(id=id, label=v["address"], osm=v["osm"], note=v["note"],
                        limit=limits(v), inferred=v["inferred"], size=v["size"], levels=[v["levels"]]*2)
                   for id,v in eligible.items() if v["family"] == key]
        yield dict(id=key, title=spec["title"], group="from_v1", number=spec["number"],
                   source="novo", neighbourhood=spec.get("neighbourhood","Novo Lisice"), levels=[spec["levels"]]*2, size=spec["size"], members=members,
                   residential=spec["residential"], limit=limits(spec))

@lru_cache(maxsize=128)
def recipe(key):
    spec = MEMBERS[key]
    model = json.loads((EXPORTS / spec["stem"] / "recipe.json").read_bytes())
    if model["id"] != key or model["osm"] != spec["osm"]:
        raise ValueError(f"Wrong recipe for {key}")
    from .segments import validate
    validate(model)
    kind=model["layout"]["storeys"]["generator"]
    if kind!=spec["kind"] or (spec["residential"] and kind not in {*ENGINES,"tower","bato"}):
        raise ValueError(f"Unknown or inconsistent generator for {key}")
    return model


def footprint(design, width, depth):
    from shapely.geometry import Polygon
    ring = Polygon([(x*width,y*depth) for x,y in design["outline"]])
    # Suppress sub-metre notches after a large reduction in plan dimensions.
    clean = ring.simplify(.48, preserve_topology=True)
    if not clean.is_valid or clean.area < 4:
        clean = ring.convex_hull
    return list(clean.exterior.coords)[:-1]


def limits(s):
    if not s["residential"]:
        key=next(k for k,v in MEMBERS.items() if v["osm"]==s["osm"])
        return [1, recipe(key)["layout"]["segments"]["maxLevels"]]
    minimum = 5 if s["kind"] in ("tower","bato") else 4 if s["family"]=="nl_attic" else 3
    return [min(s["levels"],minimum),50]

def storeys(s, count):
    lo,hi=limits(s)
    return max(lo,min(hi,round(count)))

def civic_storeys(rows, spec, levels):
    """Keep roof assemblies and entrances intact. Repeat the last occupied band."""
    original = spec["levels"]
    if original == levels:
        return rows
    heights = [r[4] for r in rows if r[7]=="wall"]
    pitch = max(heights, default=3.6) / original
    delta = (levels-original)*pitch
    out=[]
    for r in rows:
        tag=r[7]
        if tag=="roofMesh":
            mesh=r[11]
            mesh["xyz"][1::3]=[v+delta for v in mesh["xyz"][1::3]]
        elif (tag in ("wall","column") and r[4] > pitch*.65 or
              tag in ("mullion","portal","pier","frame") and
              r[1]-r[4]/2 < .25 and r[4] >= pitch*original-.25):
            r[1]+=delta/2
            r[4]+=delta
        elif tag=="shadow gap" and r[1]<.2:
            pass  # The portal's plinth stays at grade.
        elif r[1] > pitch*original-.55 or tag in ("fascia","coping","shadow gap","ridge","light","cross"):
            r[1]+=delta
        elif r[1] > pitch*(original-1) and tag in ("pane","frame","mullion","reveal","sill","lintel","drip"):
            if levels<original:
                continue
            if original>1 or (r[1]-r[4]*.5>.22 and tag!="drip"):
                for j in range(1,levels-original+1):
                    out.append([r[0],r[1]+pitch*j,*r[2:]])
        out.append(r)
    return out


@lru_cache(maxsize=12)
def build(id, levels, indices=()):
    spec = MEMBERS[id]
    src = EXPORTS/spec["stem"]/"source"
    kind=recipe(id)["layout"]["storeys"]["generator"]
    if not spec["residential"]:
        rows = json.loads((src.parent/(spec["stem"]+".json")).read_bytes())["boxes"]
        return civic_storeys(rows, spec, levels)
    delta=levels-spec["levels"]
    if kind=="bato":
        n=int(spec["address"].split()[1])
        pose=json.loads((src/"bato_review"/f"{n}-pose.json").read_bytes())
        params=pose["reg"]["params"]
        params[6]+=delta*(params[6]-params[7])/(spec["levels"]-1)
        return details.details(bato.build(pose,n,levels)["boxes"])
    settings=json.loads((src/"settings.json").read_bytes())
    settings["roof_finishes"] = FINISHES.get(id, {})
    n=settings["address"]
    fit=json.loads((src/f"fit{n}.json").read_bytes())
    for run in fit["runs"]:
        new=max(3,run[4]+delta) if delta else run[4]
        if kind!="west":
            run[5]+=(new-run[4])*fit["pitch"]
        run[4]=new
    if indices:
        from .segments import assemble
        assemble(settings,fit,indices)
    if kind=="tower":
        return tower.tower({"studio":{"fit":fit,"address":n}})
    model=ENGINES[kind].build(n,src,settings,fit)
    return details.details(model["boxes"])
