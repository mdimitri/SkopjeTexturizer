"""Offline OSM provenance. Never use a panorama position as a building address."""
import json
from concurrent.futures import ProcessPoolExecutor
from . import store


def tags_in_tile(args):
    path,wanted=args
    result={}
    for e in json.loads(path.read_bytes())["elements"]:
        if e["type"]=="way" and e["id"] in wanted:
            result["osm_"+str(e["id"])]={k:v for k,v in e.get("tags",{}).items() if k.startswith("addr:")}
    return result


def locate(poly,tags,places,addresses):
    point=poly.representative_point()
    area=tags.get("addr:neighbourhood") or tags.get("addr:suburb")
    origin=dict(neighbourhood=area,areaSource="address tag" if area else None,
                street=tags.get("addr:street"),number=tags.get("addr:housenumber"),
                addressSource="building tags" if tags.get("addr:street") or tags.get("addr:housenumber") else None)
    if not area:
        candidates=[]
        for item,shape in places:
            inside="polygon" in item and shape.covers(point)
            if inside or ("point" in item and point.distance(shape)<850):
                candidates.append(((0,shape.area) if inside else (1,point.distance(shape)),item))
        if candidates:
            (estimated,value),item=min(candidates,key=lambda x:x[0])
            origin.update(neighbourhood=item["name"],areaSource="nearby label" if estimated else "boundary",
                          placeId=item["id"],placeKind=item["kind"],distanceM=round(value) if estimated else None)
    if addresses and (not origin["number"] or not origin["street"]):
        tree,nodes=addresses
        options={(nodes[i][2],nodes[i][3]) for i in tree.query(poly,predicate="covers")
                 if nodes[i][2] and (not origin["street"] or nodes[i][2]==origin["street"])
                 and (not origin["number"] or nodes[i][3]==origin["number"])}
        if len(options)==1:
            origin["street"],origin["number"]=options.pop()
            origin["addressSource"]="address node in footprint"
        elif options:
            origin["alternatives"]=sorted(options)
    return origin


def index(db,records,workers,report,checkpoint):
    from shapely import Point, Polygon, STRtree
    from ..geometry import LocalProjection
    from ..osm_client import _tile_region_bounds
    import hashlib
    bounds=json.loads((store.ROOT/"work/regions/skopje-global.json").read_bytes())["bounds"]
    paths=[]
    for tile in _tile_region_bounds(tuple(bounds[k] for k in ("south","west","north","east"))):
        key=hashlib.sha256(",".join(f"{n:.5f}" for n in tile).encode()).hexdigest()[:16]
        paths.append(store.ROOT/f"cache/osm/osm_buildings_{key}.json")
    file=store.ROOT/"cache/osm/skopje_places.json"
    files=[*paths,store.ROOT/"backend/facade_atlas/origins.py"]+([file] if file.exists() else [])
    version=hashlib.sha256(str([p.stat().st_mtime_ns if p.exists() else None for p in files]).encode()).hexdigest()
    existing={r[0] for r in db.execute("select osm from asset_origins where version=?",(version,))}
    pending={r["osm"]:r["geometry"]["footprint"] for r in records if r["osm"] not in existing}
    if not pending:
        return
    wanted={int(k[4:]) for k in pending if k.startswith("osm_") and k[4:].isdigit()}
    tags={}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for i,chunk in enumerate(pool.map(tags_in_tile,((p,wanted) for p in paths if p.exists()),chunksize=4)):
            if i%12==0:
                checkpoint()
                report(f"Reading OSM addresses · tile {i+1}/{len(paths)}")
            tags.update(chunk)
    data=json.loads(file.read_bytes()) if file.exists() else {}
    projection=LocalProjection(42,21.43)
    def xy(lon,lat):
        return projection.to_local(lat,lon)
    places=[(p,Point(xy(*p["point"])) if "point" in p else Polygon([xy(*v) for v in p["polygon"]]))
            for p in data.get("places",[])]
    nodes=data.get("addresses",[])
    addresses=(STRtree([Point(xy(*e[:2])) for e in nodes]),nodes) if nodes else None
    batch=[]
    for i,(osm,footprint) in enumerate(pending.items()):
        if i%128==0:
            checkpoint()
            report(f"Locating source buildings · {i}/{len(pending)}")
        origin=locate(Polygon(footprint),tags.get(osm,{}),places,addresses)
        batch.append((osm,version,json.dumps(origin,ensure_ascii=False)))
        if len(batch)==128 or i+1==len(pending):
            with db:
                db.executemany("insert or replace into asset_origins values(?,?,?)",batch)
            batch.clear()


def read(db,osm):
    row=db.execute("select data from asset_origins where osm=?",(osm,)).fetchone()
    origin=json.loads(row[0]) if row else {}
    override=db.execute("select data from origin_edits where osm=?",(osm,)).fetchone()
    if override:
        origin.update(json.loads(override[0]),manual=True)
    return dict(osm=osm,**origin)


def sources(db,summary):
    return [dict(level=ref["level"],key=ref["key"],idx=ref["idx"],support=ref["support"],
                 origin=read(db,ref["osm"])) for ref in summary.get("path",[])]
