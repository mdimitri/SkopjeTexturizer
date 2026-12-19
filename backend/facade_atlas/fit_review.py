"""Scene-specific 3D edits and explicit, reusable Atlas library snapshots."""
import base64
import hashlib
from pathlib import Path
from threading import Lock
import json
import time
import zlib
from contextlib import closing

from fastapi import APIRouter, HTTPException, Request

from . import store


_inference = Lock()


def architectural_parts(detected,wall,resolved):
    bottom=0 if detected.get("relief") else detected["cutoff"]
    # Keep shopfronts outside the measured residential repeat.
    ground=[dict(p,h=min(p["h"],bottom-p["y"])) for p in resolved if p["y"]<bottom-.01]
    panel=dict(x=0,y=bottom,w=wall["width"],h=wall["height"]-bottom,z=0,d=.35,
               role="masonry",type="wall.cutout",bay="wall",cell="wall",color=detected["wallColor"])
    if detected.get("relief"):
        panel["relief"]=detected["relief"]
    return ground+[panel]+detected["parts"]


def architecture(key, data):
    from . import architecture as model, camera_check
    import cv2
    import numpy as np
    signature=hashlib.sha256(camera_check.sources()+b"".join(
        Path(__file__).with_name(k+".py").read_bytes()
        for k in ("fit_review","local_bays","framing","articulation","architecture","relief","setbacks","structure","massing","roof_skin","camera_check"))).hexdigest()
    cache = (*key[:3],signature)
    with _inference, closing(store.connect()) as db:
        row = db.execute("""select payload from architecture
            where version=? and scene=? and label=? and detector=?""",cache).fetchone()
        if row:
            return json.loads(zlib.decompress(row[0]))
        row = db.execute("select crop,valid from observations where key=? and label=?",key[1:3]).fetchone()
        if not row or not row["crop"] or not row["valid"]:
            raise HTTPException(404,"Wall image unavailable")
        def compare(old,new):
            wall=data["geometry"]["wall"]
            original=parts(data["candidates"][key[3]]["recipe"],wall)
            choice=camera_check.prefer(db,key[1],key[2],data["geometry"],
                [architectural_parts(x,wall,original) for x in (old,new)])
            return dict(new if choice["useStacked"] else old,comparison=choice)
        result = model.detect(cv2.imdecode(np.frombuffer(row["crop"],np.uint8),1),
                              cv2.imdecode(np.frombuffer(row["valid"],np.uint8),0),
                              data["geometry"],data["storeys"],"auto",compare=compare)
        baseline=result.pop("unframed",None)
        if baseline:
            baseline.pop("prior",None)
        result.pop("prior",None)  # Keep the more detailed option available for visual review.
        if not result["parts"]:
            from . import massing
            result=massing.preview(cv2.imdecode(np.frombuffer(row["crop"],np.uint8),1),
                    cv2.imdecode(np.frombuffer(row["valid"],np.uint8),0),data["geometry"]) or result
        if result.get("relief") or any(p.get("rail") for p in result["parts"]):
            wall=data["geometry"]["wall"]
            original=parts(data["candidates"][key[3]]["recipe"],wall)
            result,decision=camera_check.refine(db,key[1],key[2],data["geometry"],result,
                    build=lambda item:architectural_parts(item,wall,original))
            if decision:
                result["massing"]=decision
            if baseline:
                baseline,old_decision=camera_check.refine(db,key[1],key[2],data["geometry"],baseline,
                        build=lambda item:architectural_parts(item,wall,original))
                if old_decision:
                    baseline["massing"]=old_decision
                result=compare(baseline,result)
        result["detector"]=signature
        with db:
            db.execute("insert or replace into architecture values(?,?,?,?,?)",(*cache,pack(result)))
        return result


def parts(recipe, wall):
    from ..grammar.node import Node
    from ..grammar.layout import resolve
    tree = Node.from_dict(json.loads(zlib.decompress(base64.b64decode(recipe))))
    groups = {(): ("root", "root")}
    result = []
    for p in resolve(tree, wall["width"], wall["height"]):
        node = p.node
        bay, cell = groups[p.path[:-1]]
        uid = "/".join(f"{i}.{j}" for i,j in p.path)
        if node.level == "strip":
            bay = uid
        if node.level == "cell":
            cell = uid
        groups[p.path] = bay, cell
        if node.level not in ("cell","element") or p.color is None:
            continue
        result.append(dict(bay=bay, cell=cell, type=node.type, role=node.params.get("family",node.level),
                           x=p.x0, y=p.y0, w=p.width, h=p.height, z=p.depth,
                           d=max(.025,node.thickness), color="#%02x%02x%02x" % tuple(map(int,p.color[:3]))))
    return result


def pack(value):
    raw = json.dumps(value,allow_nan=False,separators=(",",":")).encode()
    if len(raw)>8_000_000:
        raise HTTPException(413,"Review too large")
    return zlib.compress(raw, 3)


def register(router, require_local):
    route = "/fit/{version}/{scene}/{label}/{candidate}"

    def lookup(db, key):
        row = db.execute("select result from drafts where version=? and key=? and label=?",key[:3]).fetchone()
        data = json.loads(row[0]) if row else {}
        # One independent working copy per wall, after all immutable search results.
        choices = data.get("candidates", [])
        if len(choices)>=2 and choices[-2]["name"]=="Free reading" and choices[-1]["name"]=="Hybrid":
            choices.append(dict(choices[-2],name="Custom photo model"))
            choices.append(dict(choices[-3],name="Architectural reconstruction"))
        if key[3]<0 and choices:
            from . import learning_api, rules
            row,model=learning_api.model(db,-key[3])
            if row["outcome"]=="retained":
                from .grammar_api import decode
                ident=model["provenance"]["discovery"]
                d=db.execute("select result from discoveries where id=? and scene=? and label=?",
                              (ident,*key[1:3])).fetchone()
                if d and d[0]:
                    model["graph"]=decode(d[0])["graph"]
                    row["family"]="Single-view discovery "+str(ident)
            if (row["scene"],row["label"])!=key[1:3] or not model["graph"]:
                raise HTTPException(404,"Unknown learned model")
            data["learned"]=dict(name=row["family"],provenance=model["provenance"],pitch=model["graph"]["design"]["pitch"],parts=rules.synthesize(model["graph"],data["geometry"])["parts"])
            return data
        if not 0 <= key[3] < len(data.get("candidates",[])):
            raise HTTPException(404,"Unknown fit")
        return data

    @router.get(route)
    def read(version:str,scene:str,label:int,candidate:int):
        key = version,scene,label,candidate
        with closing(store.connect()) as db:
            data = lookup(db,key)
            row = db.execute("select revision,payload from fit_reviews where version=? and scene=? and label=? and candidate=?",key).fetchone()
        candidate_data=data["learned"] if candidate<0 else data["candidates"][candidate]
        wall=data["geometry"]["wall"]
        resolved=candidate_data["parts"] if candidate<0 else parts(candidate_data["recipe"],wall)
        summary=None
        pitch=None
        if candidate_data["name"]=="Architectural reconstruction":
            detected=architecture(key,data)
            if not detected["parts"] and not detected.get("envelopeOnly"):
                raise HTTPException(422,detected["reason"])
            resolved=architectural_parts(detected,wall,resolved)
            summary={k:v for k,v in detected.items() if k!="parts"}
            pitch=detected.get("pitch")
        checks=None
        if candidate<0 or summary is not None:
            from .completion import for_wall
            from .structure import read as image_field
            with closing(store.connect()) as db:
                field=image_field(db,scene,label,data["geometry"])
                if field:
                    checks=field.describe(resolved)
                resolved=for_wall(db,scene,label,resolved,data["geometry"],pitch or candidate_data.get("pitch"))
        return dict(parts=resolved,architecture=summary,structure=checks,
                    revision=row[0] if row else 0, edit=json.loads(zlib.decompress(row[1])) if row else None)

    @router.post(route)
    def save(version:str,scene:str,label:int,candidate:int,body:dict,request:Request):
        require_local(request)
        key = version,scene,label,candidate
        item = body.get("publish")
        payload = pack(body["edit"])
        with closing(store.connect()) as db, db:
            db.execute("begin immediate")
            data = lookup(db,key)
            prev = db.execute("select revision from fit_reviews where version=? and scene=? and label=? and candidate=?",key).fetchone()
            rev = prev[0] if prev else 0
            if rev != body.get("revision"):
                raise HTTPException(409,"Changed in another window. Reopen to reload.")
            rev += 1
            db.execute("insert or replace into fit_reviews values(?,?,?,?,?,?,?)",(*key,rev,time.time(),payload))
            if item:
                if item["kind"] not in ("Element","Assembly","Bay","Design","Family","Extension") or not item["name"].strip() or not item["parts"]:
                    raise HTTPException(422,"Choose a name and a nonempty selection")
                parent = (data["learned"] if candidate<0 else data["candidates"][candidate])["name"]
                from . import origins
                summary=data.get("learned",{}).get("provenance",{})
                item = dict(item, geometry=data["geometry"],origin=origins.read(db,data["geometry"]["wall"].get("osm")),
                            sources=origins.sources(db,summary))
                db.execute("""insert into fit_library(name,kind,parent,scene,label,version,candidate,revision,stamp,payload)
                              values(?,?,?,?,?,?,?,?,?,?)""",
                           (item["name"][:100],item["kind"],parent,scene,label,version,candidate,rev,time.time(),pack(item)))
            return dict(revision=rev)

    router.include_router(catalog_router)


# Browsing published snapshots does not require the Atlas fitting service.
catalog_router = APIRouter()


@catalog_router.get("/fit-library")
def catalog():
    if not (store.home() / "atlas.sqlite").is_file():
        return []
    with closing(store.connect()) as db:
        return [dict(row) for row in db.execute("""select l.id,l.name,l.kind,l.parent,l.scene,l.label,l.version,l.candidate,l.revision,
                json_extract(o.description,'$.width') width,json_extract(o.description,'$.height') height
                from fit_library l left join observations o on o.key=l.scene and o.label=l.label order by l.id desc""")]


@catalog_router.get("/fit-library/{ident}")
def item(ident:int):
    if not (store.home() / "atlas.sqlite").is_file():
        raise HTTPException(404,"Unknown library item")
    with closing(store.connect()) as db:
        row = db.execute("select payload from fit_library where id=?",(ident,)).fetchone()
        if not row:
            raise HTTPException(404,"Unknown library item")
        item = json.loads(zlib.decompress(row[0]))
        if "geometry" in item:
            return item
        # Older publications referred back to the original draft.
        r = db.execute("""select d.result from fit_library l join drafts d
                  on d.key=l.scene and d.version=l.version and d.label=l.label where l.id=?""",(ident,)).fetchone()
        if r:
            item["geometry"] = json.loads(r[0])["geometry"]
        return item
