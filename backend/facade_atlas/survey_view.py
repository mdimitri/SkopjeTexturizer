"""Read-only, run-scoped survey geometry. Never launch inference from a map request."""
from contextlib import closing
from functools import lru_cache
import hashlib
import json
import zlib

from fastapi import HTTPException, Response

from . import store


@lru_cache(maxsize=3)
def outlines(home, inventory):
    from . import survey
    hashes = json.loads(inventory)["inputs"]

    def snapshot(name):
        key = hashes[name]
        data = (home / "inputs" / key).read_bytes()
        if survey.digest(data) != key:
            raise ValueError("OSM snapshot checksum mismatch")
        return data

    ways = survey.scene(snapshot, lambda _: None)
    return json.dumps([[osm, round(height, 2), [[round(x, 2), round(z, 2)] for x, z in ring]]
                       for osm, (ring, _, height, _) in ways.items()], separators=(",", ":"))


def approved(home, job):
    if home != store.PILOT_HOME:
        return None
    return max((p.parent for p in (home/"complex"/"paired").glob("*/approved.txt")
                if p.parent.name.isdigit() and (p.parent/"end.bin").is_file()),
               default=None, key=lambda p: int(p.name))


def unpack(path):
    return json.loads(zlib.decompress(path.read_bytes()))


@lru_cache(maxsize=3)
def reviewed_walls(archive):
    manifest = archive.parents[1]/"paired206-manifest.json"
    method = archive/"method.json"
    if not manifest.is_file() or not method.is_file():
        return {}
    raw = manifest.read_bytes()
    if hashlib.sha256(raw).hexdigest() != json.loads(method.read_bytes())["manifest"]:
        return {}
    scenes = {(r["idx"],r["label"]):r["scene"] for r in json.loads(raw)["plan"]}
    return {(r["idx"],r["label"]):scenes.get((r["idx"],r["label"]))
            for r in unpack(archive/"end.bin")["rows"] if r["status"]=="modeled"}


def choices(db, job, archive, idx=None, label=None):
    """Rank revisions per observation, then let support rank distinct viewpoints."""
    params = [job]
    scope = "f.job=?"
    if idx is not None:
        scope += " and f.idx=? and o.label=?"
        params.extend([idx, label])
    rows = db.execute("""select f.idx,o.label,o.osm,o.face,f.result_key,
        json_extract(o.description,'$.score') quality,
        json_extract(o.description,'$.pixels') pixels
        from frames f join jobs j on f.job=j.id join observations o on o.key=f.result_key
        left join decisions d on d.revision=(select max(revision) from decisions
          where dataset=j.dataset and idx=f.idx)
        where coalesce(d.action,'')!='exclude' and """ + scope, params)
    records = {(r[0],r[1]): r for r in rows}
    models = {}

    def add(key, priority, source, ident, rank=0):
        if key in records and (key not in models or models[key][:2] < (priority,rank)):
            models[key] = (priority,rank,source,ident)

    # These queries use the exact scene keys, including camera and geometry revisions.
    query = """ from frames f join observations o on o.key=f.result_key """
    for r in db.execute("select f.idx,o.label,d.id,e.stamp"+query+"""
        join discoveries d on d.scene=o.key and d.label=o.label
        left join rule_edits e on e.discovery=d.id
        where d.result is not null and """+scope, params):
        add((r[0],r[1]), 6 if r[3] else 2, "Edited rules" if r[3] else "Discovery", r[2], r[3] or r[2])
    for r in db.execute("select f.idx,o.label,r.id,r.after,e.stamp"+query+"""
        join refits r on r.scene=o.key and r.label=o.label
        left join rule_edits e on e.discovery=-r.id
        where (r.outcome='improved' or e.stamp is not null) and """+scope, params):
        add((r[0],r[1]), 6 if r[4] else 3, "Edited refit" if r[4] else "Refit", -r[2], r[4] or -r[3])
    for r in db.execute("select f.idx,o.label,d.rowid"+query+"""
        join drafts d on d.key=o.key and d.label=o.label
        where json_array_length(d.result,'$.candidates')>0 and """+scope, params):
        add((r[0],r[1]), 1, "Search", r[2], r[2])
    for r in db.execute("select f.idx,o.label,e.rowid,e.stamp"+query+"""
        join fit_reviews e on e.scene=o.key and e.label=o.label where """+scope, params):
        add((r[0],r[1]), 6, "Edited fit", r[2], r[3])
    if archive:
        reviewed = reviewed_walls(archive)
        for key,row in records.items():
            if row["result_key"] and reviewed.get(key)==row["result_key"]:
                add(key, 5, "Reviewed " + archive.name, archive)
    return records, models


def city(job):
    home = store.home()
    inventory = home/str(job)/"inventory.json"
    if not inventory.is_file():
        raise HTTPException(404,"No frozen OSM snapshot for this run yet")
    try:
        buildings = outlines(home, inventory.read_bytes())
    except (OSError, KeyError, ValueError) as exc:
        raise HTTPException(409,"Cannot load the saved OSM snapshot") from exc
    with closing(store.connect()) as db:
        records, models = choices(db, job, approved(home, job))
        cameras = {r[0]:json.loads(r[1]) for r in db.execute("""
            select f.idx,json_extract(s.metadata,'$.camera') from frames f
            join scenes s on s.key=f.result_key where f.job=?""",(job,))}
    fits = []
    for key in records:
        priority,_,source,_ = models.get(key,(0,0,"Observation",None))
        idx,label,osm,face,_,quality,pixels = records[key]
        camera = cameras[idx]
        fits.append(dict(camera=[camera["x"],camera["z"],camera["y"]],idx=idx,label=label,osm=osm,face=face,source=source,
                         priority=priority,quality=quality or 0,pixels=pixels or 0))
    fits.sort(key=lambda f:(-f["priority"],-f["quality"],-f["pixels"],f["idx"]))
    return Response('{"buildings":'+buildings+',"fits":'+json.dumps(fits)+'}',
                    media_type="application/json", headers={"Cache-Control":"no-store"})


def model(job, idx, label):
    from . import grammar_api, rules, completion, fit_review
    with closing(store.connect()) as db:
        records, models = choices(db, job, approved(store.home(),job),idx,label)
        key = idx,label
        if key not in models:
            raise HTTPException(404,"Fit unavailable for this survey")
        _,_,source,ident = models[key]
        _,_,osm,face,scene,_,_ = records[key]
        parts = None
        edit = None
        if source.startswith("Reviewed"):
            data = unpack(ident/f"{idx}-{label}.bin")["data"]
        elif source in ("Search","Edited fit"):
            if source=="Edited fit":
                row = db.execute("""select e.payload,d.result from fit_reviews e join drafts d
                    on e.version=d.version and e.scene=d.key and e.label=d.label where e.rowid=?""",(ident,)).fetchone()
                if not row:
                    raise HTTPException(404,"Missing edited fit")
                data = json.loads(row["result"])
                parts = grammar_api.decode(row["payload"])["parts"]
            else:
                data = json.loads(db.execute("select result from drafts where rowid=?",(ident,)).fetchone()[0])
                best = min(data["candidates"],key=lambda c:c.get("error") if c.get("error") is not None else float("inf"))
                parts = fit_review.parts(best["recipe"],data["geometry"]["wall"])
        elif ident < 0:
            from .learning_api import model as refit
            row,data = refit(db,-ident)
            edit = row["payload"]
        else:
            row = db.execute("""select result,payload from discoveries d left join rule_edits e
                                on e.discovery=d.id where d.id=?""",(ident,)).fetchone()
            data = grammar_api.decode(row["result"])
            edit = row["payload"]
        geo = data["geometry"]
        if geo["wall"]["osm"]!=osm or geo["wall"]["face"]!=face:
            raise HTTPException(409,"The saved wall differs from the survey")
        if parts is None:
            graph = grammar_api.decode(edit) if edit else data["graph"]
            built = rules.synthesize(graph,geo)
            parts,geo = built["parts"],built["geometry"]
            if not graph["design"].get("complete"):
                parts = completion.for_wall(db,scene,label,parts,geo,graph["design"]["pitch"])
        return dict(parts=parts, geometry=dict(footprint=geo["footprint"],wall={
            k:geo["wall"][k] for k in ("face","width","height","osm")}), source=source)


def register(router):
    from fastapi.responses import FileResponse
    directory = store.ROOT / "overfittedExports" / "3D_data"
    maps = directory.parent / "renders" / "district"

    @router.get("/novo-lisice/{resource}")
    def novo(resource: str):
        return district(resource,directory,maps)

    @router.get("/jane-sandanski/{resource}")
    def jane(resource: str):
        return district(resource,directory/"Jane_Sandanski",None)

    def district(resource, directory, maps):
        if resource == "sites":
            sites = []
            for p in sorted(directory.glob("osm_*/manifest.json")):
                site = json.loads(p.read_bytes())[0]["site"]
                if site["stem"] != p.parent.name:
                    raise HTTPException(422, "Mismatched folder in " + p.parent.name)
                sites.append(site)
            if not sites:
                raise HTTPException(404, "Missing building manifests")
            xs,ys=zip(*(point for s in sites for point in s["ring"]))
            bounds = [min(xs)-195,min(ys)-195,max(xs)+195,max(ys)+195]
            layers = maps and maps / "bounds.json"
            if layers and layers.is_file():
                return {"sites":sites, **json.loads(layers.read_bytes())}
            return {"sites":sites,"bounds":bounds,"satellite":bounds}
        if maps and resource in {"map.png","satellite.jpg"}:
            path = maps / resource
        elif resource.isdigit():
            folder = next(directory.glob(f"osm_{resource}_*"),None)
            if not folder:
                raise HTTPException(404, "Unknown export")
            path = (folder / (folder.name + ".glb")).resolve()
            if not path.is_relative_to(directory.resolve()):
                raise HTTPException(404, "Unknown export")
        else:
            raise HTTPException(404, "Unknown resource")
        if not path.is_file():
            raise HTTPException(404, "Missing district export")
        return FileResponse(path, headers={"Cache-Control": "no-cache"})

    @router.get("/survey-3d/{job}")
    def overview(job:int):
        return city(job)

    @router.get("/survey-3d/{job}/{idx}/{label}")
    def detail(job:int,idx:int,label:int):
        return model(job,idx,label)
