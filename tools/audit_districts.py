"""Run from the repository root with python -m tools.audit_districts."""
import argparse
import itertools
import json
import math
import os
import traceback
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch

from backend.grammar import estates

from shapely import Polygon, STRtree, box, union_all

from backend.grammar.districts import PLANS, LOCAL, OPEN
from backend.grammar.massing import PATTERNS
from backend.grammar.studio import generate

PROFILES = ("original", "avenue", "crest", "terraces")
CASES = {
    "mixed": ("blue_metal_crown_tower", 11, 25, 15, "detached_family_house", dict(mix=.5, placement="interleave")),
    "reversed": ("detached_family_house", 3, 12, 9, "blue_metal_crown_tower", dict(mix=.33, placement="edge", district_fit="paired")),
    "wide": ("blue_metal_crown_tower", 11, 45, 17, "detached_family_house",
             dict(pattern="shared_green_parallel",plot_types="211")),
    "podium": ("courtyard_ring_block", 6, 58, 48, "mixed_use_tower_with_podium",
               dict(mix=.5, placement="centre", district_fit="aligned")),
    "manual": ("plaza_attic_tower_axial", 10, 21, 18, "detached_family_house",
               dict(pattern="garden_plots_enclave", plot_types="1221", district_rows=2, district_fit="aligned")),
}


def check(plan, case, skyline, parking):
    primary, levels, width, depth, secondary, settings = CASES[case]
    root, blocks, _ = generate(primary, levels, width, depth, 0, False, 4,
                               district=plan, skyline=skyline, secondary=secondary,
                               simplified=True, street_detail=0, green=0, tree_spacing=16, parking_ratio=parking, **settings)
    errors = []
    ids = [b.id for b in blocks]
    if len(set(ids)) != len(ids):
        errors.append("duplicate IDs")
    if any(not (b.height > 0 and math.isfinite(b.height) and b.levels >= 1) for b in blocks):
        errors.append("invalid heights")
    rows = PLANS[plan].split("/")
    if root.params["plan"] != rows or root.params["skyline"] != skyline:
        errors.append("wrong plan or skyline")
    # A stepped building can have several prisms with one plot ID.
    lots = {b.id.partition("#")[0] for b in blocks}
    for j,row in enumerate(rows):
        for i,zone in enumerate(row):
            group = [key for key in lots if key.startswith(f"{i}-{j}-")]
            if zone not in LOCAL:
                if bool(group) == (zone in OPEN):
                    errors.append(f"wrong occupancy {i},{j}")
                continue
            n = PATTERNS[settings.get("pattern",LOCAL[zone])]["plots"] * settings.get("district_rows",1)
            mask = settings.get("plot_types")
            expected = mask.count("2") * (n//len(mask)) if mask else max(1,min(n-1,int(n*settings["mix"]+.5)))
            if len(group) != n or sum(secondary+"-plot-" in key for key in group) != expected:
                errors.append(f"wrong mix {i},{j}")
            if mask:
                for key in group:
                    index = int(key.rsplit("-plot-",1)[1])
                    if (mask[index%len(mask)]=="2") != (secondary+"-plot-" in key):
                        errors.append("wrong assignment "+key)
    rings = [Polygon(b.footprint_local) for b in blocks]
    if any(not p.is_valid or p.area <= 0 for p in rings):
        errors.append("invalid footprint")
    left,right = STRtree(rings).query(rings,predicate="intersects")
    for i,j in zip(left,right):
        if i<j and ids[i].partition("#")[0]!=ids[j].partition("#")[0] and rings[i].intersection(rings[j]).area>1e-6:
            errors.append(f"overlap {ids[i]} {ids[j]}")
    # The default 7 m margin reserves at least 74% between groups.
    left,right = STRtree(rings).query(rings,predicate="dwithin",distance=7*.74-1e-6)
    for i,j in zip(left,right):
        if i<j and ids[i].split("-",2)[:2]!=ids[j].split("-",2)[:2]:
            errors.append(f"clearance {ids[i]} {ids[j]}")
    site = root.params["site"]
    layers = {k:union_all([Polygon(r[0],r[1:]) for r in site[k]]) for k in ("road","parking","walk","plazas")}
    layers["buildings"] = union_all(rings)
    layers["courts"] = union_all([box(x-w/2,y-d/2,x+w/2,y+d/2)
        for (x,y,_,w,d,*_), (tag,_) in zip(site["furniture"],site["parts"]) if tag=="apron"])
    for a,b in itertools.combinations(layers,2):
        area = layers[a].intersection(layers[b]).area
        if area>1e-5:
            errors.append(f"{a}/{b} {area:.6f}")
    if parking:
        info = site["parking_summary"]
        if info["provided"] > info["requested"] or sum(r["provided"] for r in site["building_stats"]) != info["provided"]:
            errors.append("parking totals")
    geometry = {b.id: (b.footprint_local, b.levels) for b in blocks}
    return errors,geometry


def run(job):
    plan,case,parking = job
    # With parking disabled the site surfaces depend on the plan-view geometry
    # alone. Reuse them only for exactly coincident footprints in this one job.
    surfaces = {}
    original_estate = estates.estate
    def ground(blocks, options, parks, district):
        if parking:
            return original_estate(blocks, options, parks, district)
        key = (tuple(parks), tuple((b.id, tuple(map(tuple,b.footprint_local))) for b in blocks))
        if key not in surfaces:
            surfaces[key] = original_estate(blocks, options, parks, district)
        return surfaces[key]
    baseline = None
    for_profile = {}
    for skyline in PROFILES:
        try:
            with patch.object(estates,"estate",ground):
                errors,geometry = check(plan,case,skyline,parking)
            if baseline is None:
                baseline = geometry
            elif baseline.keys()!=geometry.keys() or any(baseline[key][0]!=value[0] for key,value in geometry.items()):
                errors.append("skyline changed footprint")
            for_profile[skyline] = dict(errors=errors, buildings=len(geometry),
                changed=sum(key in baseline and baseline[key][1]!=value[1] for key,value in geometry.items()))
        except Exception:
            for_profile[skyline] = dict(errors=[traceback.format_exc()])
    return dict(plan=plan,case=case,parking=parking,profiles=for_profile)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers",type=int,default=8)
    parser.add_argument("--plans",nargs="+",default=list(PLANS))
    parser.add_argument("--cases",nargs="+",choices=CASES,default=["mixed","reversed","manual"])
    parser.add_argument("--parking",type=float,default=0)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    jobs=list(itertools.product(args.plans,args.cases,[args.parking]))
    os.environ["OPENBLAS_NUM_THREADS"]="1"
    failures=0
    with args.output.open("x",encoding="utf8") as log, ProcessPoolExecutor(args.workers) as pool:
        for i,result in enumerate(pool.map(run,jobs),1):
            print(json.dumps(result),file=log,flush=True)
            failures+=sum(bool(p["errors"]) for p in result["profiles"].values())
            if i%50==0 or i==len(jobs):
                print(f"{i*4}/{len(jobs)*4} cases, {failures} failures",flush=True)
    raise SystemExit(bool(failures))
