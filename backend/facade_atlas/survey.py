"""Reproducible development subset and provisional target-wall projections."""
import csv
import hashlib
import json
import random

import cv2
import numpy as np
from shapely.geometry import Polygon

from ..capture_metadata import matches_image_pose, resolved_capture_pose, screenshot_horizontal_fov
from ..geometry import LocalProjection, build_facades, ensure_ccw, project_points
from ..osm_client import _tile_region_bounds, _parse_height_tag
from .store import ROOT

PROJ = LocalProjection(42, 21.43)
SEED = 20261217


def digest(data):
    return hashlib.sha256(data).hexdigest()


def scene(snapshot, report):
    bounds = json.loads(snapshot("work/regions/skopje-global.json"))["bounds"]
    tiles = _tile_region_bounds(tuple(bounds[k] for k in ("south","west","north","east")))
    ways = {}
    for i, tile in enumerate(tiles, 1):
        report(f"Reading OSM footprints · tile {i}/{len(tiles)}")
        key = digest(",".join(f"{n:.5f}" for n in tile).encode())[:16]
        data = json.loads(snapshot(f"cache/osm/osm_buildings_{key}.json"))["elements"]
        nodes = {e["id"]:PROJ.to_local(e["lat"],e["lon"]) for e in data if e["type"]=="node"}
        for e in data:
            if e["type"]!="way" or "building" not in e.get("tags",{}):
                continue
            if len(e["nodes"])>=4 and all(k in nodes for k in e["nodes"]):
                tags = e["tags"]
                height, levels = _parse_height_tag(tags)
                source = "OSM" if tags.get("height") or tags.get("building:height") else (
                    "levels" if levels else "assumed")
                ways[f"osm_{e['id']}"] = (ensure_ccw([nodes[k] for k in e["nodes"]]),
                                         tags["building"], height, source)
    return ways


def select(rows, points, ways):
    # Exclude reserved grid cells and propagate exclusions across shared camera
    # positions and OSM IDs. Incidental views still require a later leakage audit.
    reserved, cameras = set(), set()
    for r in rows:
        mid = points[int(r["idx"])]["facade_mid"]
        x,z = PROJ.to_local(mid["lat"],mid["lon"])
        if int(digest(f"{SEED}/{x//400}/{z//400}".encode())[:8],16)%100 < 15:
            reserved.add(r["osm_building_id"])
    def camera(r):
        return r["pano_lat"],r["pano_lng"]
    while True:
        cameras.update(camera(r) for r in rows if r["osm_building_id"] in reserved)
        before = len(reserved)
        reserved.update(r["osm_building_id"] for r in rows if camera(r) in cameras)
        if len(reserved)==before:
            break
    pool = [r for r in rows if r["osm_building_id"] not in reserved]
    random.Random(SEED).shuffle(pool)
    picked = [(r,"Random") for r in pool[:200]]
    seen = {r["osm_building_id"] for r,_ in picked}
    candidates = []
    for r in pool[200:]:
        osm = r["osm_building_id"]
        if osm in seen or osm not in ways:
            continue
        seen.add(osm)
        poly = Polygon(ways[osm][0])
        candidates.append((r,ways[osm][1],poly.area,poly.area/max(poly.convex_hull.area,1),
                           points[int(r["idx"])]["building_height_m"]))
    residential = {"apartments","residential","house","detached","semidetached_house","terrace"}
    other = {"retail","commercial","industrial","office","school","hospital","warehouse","public"}
    groups = [picked]
    for name,n,score,eligible in [
        ("Large residential",75,lambda c:-c[2],residential),
        ("Small residential",75,lambda c:c[2],residential),
        ("Tall candidate",50,lambda c:-c[4],None),
        ("Irregular plan",50,lambda c:c[3],None),
        ("Non-residential",50,lambda c:0,other)]:
        matches = sorted((c for c in candidates if not eligible or c[1] in eligible),key=score)[:n]
        used = {c[0]["idx"] for c in matches}
        candidates = [c for c in candidates if c[0]["idx"] not in used]
        groups.append([(c[0],name) for c in matches])
    groups.append([(c[0],"Quota fallback") for c in candidates[:500-sum(map(len,groups))]])
    # Interleave strata so the short benchmark exercises a range of geometry.
    pilot = [g[i] for i in range(200) for g in groups if i<len(g)]
    return pilot, sorted(reserved)


def prepare(dataset, snapshot, report):
    raw = snapshot(f"captures/{dataset}/manifest.csv")
    rows = sorted(csv.DictReader(raw.decode("utf-8-sig").splitlines()),key=lambda r:int(r["idx"]))
    plan = json.loads(snapshot(f"cache/capture_plans/{dataset}.json"))["points"]
    points = {p["idx"]:p for p in plan}
    if len(points)!=len(plan) or len({int(r["idx"]) for r in rows})!=len(rows):
        raise ValueError("Duplicate capture indices")
    if len({r["file"] for r in rows})!=len(rows):
        raise ValueError("Duplicate filenames")
    for r in rows:
        if (ROOT / r["file"]).name!=r["file"] or points[int(r["idx"])]["osm_building_id"]!=r["osm_building_id"]:
            raise ValueError("Manifest and capture plan disagree")
    ways = scene(snapshot, report)
    report("Grouping reserved cameras and selecting pilot strata")
    pilot, reserved = select(rows, points, ways)
    files = {p.name for p in (ROOT/"captures"/dataset).glob("*.jpg")}
    targets = {r["osm_building_id"] for r in rows}
    return pilot, points, ways, dict(frames=len(rows), buildings=len(targets), planned=len(plan),
        reserved=len(reserved), missing=sum(r["file"] not in files for r in rows),
        missing_osm=len(targets-ways.keys()), pilot=len(pilot)), reserved


def encode(ext, image):
    ok, buf = cv2.imencode(ext,image)
    if not ok:
        raise ValueError("Could not encode preview")
    return buf.tobytes()


def rectify(path, image, mask, row, point, way):
    h,w = image.shape[:2]
    overlay = image.copy()
    overlay[mask>0] = overlay[mask>0]*0.64 + np.array([146,208,38])*0.36
    def reject(why):
        return encode(".jpg",overlay),None,why
    pose = resolved_capture_pose(row["final_url"])
    if not pose or not matches_image_pose(path,pose):
        return reject("Missing or inconsistent camera pose")
    if not way:
        return reject("Target absent from regional OSM tiles")
    x,z = PROJ.to_local(pose["pano_lat"],pose["pano_lng"])
    cam = dict(x=x,y=2.5,z=z,yaw=pose["pano_heading"],pitch=pose["pano_pitch"],roll=0,
               width=w,height=h,fov=screenshot_horizontal_fov(pose["pano_fov"],w,h))
    faces = build_facades(way[0])
    i = point["facade_index"]
    if i<0 or i>=len(faces):
        return reject("Wall index unavailable")
    face = faces[i]
    a,b = np.array(face.p0),np.array(face.p1)
    mid = point["facade_mid"]
    p = np.array(PROJ.to_local(mid["lat"],mid["lon"]))
    closest = a+np.clip((p-a)@(b-a)/face.length**2,0,1)*(b-a)
    if np.linalg.norm(closest-p)>1:
        return reject("Planned point differs from cached wall by over 1 m")
    if (np.array([x,z])-a)@face.normal<=0:
        return reject("Camera behind planned wall")
    height = point["building_height_m"]
    corners = np.array([[u,y,v] for (u,v),y in ((a,height),(b,height),(b,0),(a,0))])
    uv,depth = project_points(corners,cam)
    if depth.min()<0.25:
        return reject("Wall crosses camera plane")
    src = uv.astype(np.float32)
    cv2.polylines(overlay,[np.rint(src).astype(np.int32)],True,(0,196,255),3,cv2.LINE_AA)
    scale = min(24,1280/max(height,face.length))
    width,rows = round(face.length*scale),round(height*scale)
    if min(width,rows)<6 or cv2.contourArea(src)<400:
        return reject("Insufficient projected area")
    dst = np.float32([[0,0],[width-1,0],[width-1,rows-1],[0,rows-1]])
    warp = cv2.getPerspectiveTransform(src,dst)
    valid = cv2.warpPerspective(mask,warp,(width,rows),flags=cv2.INTER_NEAREST)>0
    if valid.mean()<0.08:
        return reject("Under 8% projected wall support")
    wall = cv2.warpPerspective(image,warp,(width,rows))
    wall[~valid] = (51,42,34)
    return encode(".jpg",overlay),encode(".jpg",wall),f"Wall {i} · {valid.mean():.0%} semantic support · unverified"
