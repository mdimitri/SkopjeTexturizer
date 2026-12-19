"""Small local control plane. No ML imports or frame processing in the UI process."""
import os
import json
import hashlib
from collections import defaultdict, deque
from typing import Literal
import subprocess
import sys
import time
from contextlib import closing

import psutil
from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from . import store, search_api, survey_view

router = APIRouter(prefix="/atlas")
survey_view.register(router)
ACTIVE = ("starting", "running")


class Pose(BaseModel):
    yaw: float = Field(ge=-15,le=15)
    pitch: float = Field(ge=-15,le=15)
    x: float = Field(ge=-10,le=10)
    z: float = Field(ge=-10,le=10)
    fov: float = Field(default=0,ge=-10,le=10)


class Adjustment(BaseModel):
    idx: int
    osm: str
    reset: bool = False
    scope: Literal["view","building","camera"] = "view"
    unlock: bool = False
    pose: Pose | None = None
    storeys: int | None = Field(default=None,ge=1,le=100)
    height: float = Field(default=12,ge=2,le=300,allow_inf_nan=False)
    footprint: list[tuple[float,float]] = Field(default_factory=list,max_length=2000)


class Options(BaseModel):
    dataset: str
    scope: int = Field(ge=1, le=10000)
    workers: int = Field(ge=1, le=8)
    batch: int = Field(ge=1, le=4)
    foreground: bool = False
    fullSurvey: bool = False
    adjustment: Adjustment | None = None


def alive(job):
    try:
        if not job["pid"]:
            return time.time()-job["started"] < 15
        proc = psutil.Process(job["pid"])
        return (proc.create_time() >= job["started"]-2 and
                proc.cmdline()[-2:] == ["backend.facade_atlas.worker",str(job["id"])])
    except psutil.NoSuchProcess:
        return False
    except psutil.AccessDenied:
        return True


@router.get("/datasets")
def available():
    return store.datasets()


def audit_sample(frames, limit=100):
    """Stable round-robin across strata and outcomes. Only sample a complete job."""
    groups = defaultdict(deque)
    for f in sorted(frames,key=lambda f:hashlib.sha256(f"atlas-audit-v1/{f['file']}".encode()).digest()):
        if f["scene"]:
            groups[(f["stratum"],f["status"],f["association"])].append(f)
    selected = 0
    while groups and selected<limit:
        for key in list(groups):
            group = groups[key]
            group.popleft()["audit"] = True
            selected += 1
            if not group:
                del groups[key]
            if selected==limit:
                break


@router.get("/status")
def status(job_id: int = 0, summary: bool = False, cursor: str = ""):
    with closing(store.connect()) as db:
        db.execute("begin")
        job = store.latest(db)
        if not job:
            return {}
        current = job["id"]
        if job_id and job_id != current:
            job = store.latest(db, job_id)
            if not job:
                raise HTTPException(404)
        job["history"] = [dict(r) for r in db.execute(
            "select id,scope,state,started from jobs order by id desc limit 40")]
        job["current"] = current
        job["search"] = search_api.latest(db)
        key = (job["id"],)
        job["age"] = round(time.time()-job["updated"], 1)
        if job["state"] in ACTIVE and not alive(job):
            job.update(state="interrupted", message="Worker exited. Resume to reuse committed results.")
        job["counts"] = dict(db.execute(
            "select status,count(*) from frames where job=? group by status", key))
        if summary:
            return job
        job["events"] = [dict(r) for r in db.execute(
            "select stamp,message from events where job=? order by stamp desc limit 50", key)]
        # A browser with the same survey, decisions and fit revision can patch
        # changed frame rows instead of decoding every saved scene every second.
        revision=db.execute("select coalesce(max(revision),0) from decisions").fetchone()[0]
        search=job["search"]
        stamp=f"{job['id']}.{job['state']}.{sum(job['counts'].values())}.{revision}.{search.get('id')}.{search.get('done')}/"
        tick=db.execute("select coalesce(max(tick),0) from frame_ticks where job=?",key).fetchone()[0]
        job["cursor"]=stamp+str(tick)
        delta=""
        if cursor.startswith(stamp) and cursor[len(stamp):].isdigit() and len(cursor)<150:
            since=int(cursor[len(stamp):])
            if since<=tick and (since==tick or job["state"] in ACTIVE):
                job["patch"] = True
                if since==tick:
                    job["frames"]=[]
                    return job
                delta=" and f.idx in (select idx from frame_ticks where job=? and tick>?)"
                key=(*key,job["id"],since)
        job["frames"] = [dict(r) for r in db.execute(
            """select f.idx,file,f.osm,stratum,status,error,note,mask_key is not null as masked,
               s.key is not null as scene, s.auto_label, d.revision,
               json_extract(s.metadata,'$.alignment.reason') in ('Boundary alignment improved','Joint geometry alignment') as pose_auto,
               json_extract(s.metadata,'$.estimate.kind')='minimum' as cropped,
               json_extract(s.metadata,'$.solution.accepted') as joint,
               json_array_length(s.metadata,'$.solution.alternatives') as proposals,
               json_extract(s.metadata,'$.camera_locked') as pose_manual,
               json_extract(s.metadata,'$.estimate.accepted') as height_auto,
               json_extract(s.metadata,'$.estimate.reason') as height_reason,
               exists(select 1 from json_each(s.metadata,'$.buildings') b
                      where json_extract(b.value,'$.manual')=1) as height_manual,
               case when s.auto_label is not null then json_extract(o.description,'$.role')
                    when s.key is not null and exists(select 1 from observations v where v.key=s.key)
                    then 'alternatives' when s.key is not null then 'no walls' end as association,
               case when d.result_key=f.result_key then d.action
                    when d.action in ('pin','exclude') then 'stale' end as decision
               from frames f join jobs j on j.id=f.job left join notes r on f.result_key=r.key
               left join scenes s on s.key=f.result_key
               left join observations o on o.key=s.key and o.label=s.auto_label
               left join decisions d on d.revision=(select max(revision) from decisions
                    where dataset=j.dataset and idx=f.idx)
               where f.job=?"""+delta+" order by f.rowid", key)]
        if job["search"]:
            found = defaultdict(list)
            for idx,label in db.execute("""select f.idx,d.label from frames f join drafts d on d.key=f.result_key
                    where f.job=? and d.version=? and json_extract(d.result,'$.status')='Review residual'""",
                    (job["id"],search_api.current())):
                found[idx].append(label)
            for item in job["frames"]:
                item["gaps"]=found.get(item["idx"],[])
        if job["state"] in ("complete","partial"):
            audit_sample(job["frames"])
        return job


class Decision(BaseModel):
    revision: int = Field(ge=0)
    action: Literal["pin","exclude","auto"]
    label: int | None = None
    reason: str = Field(default="",max_length=300)


def frame_scene(db, job, idx):
    frame = db.execute("""select dataset,result_key,auto_label,metadata from frames
        join jobs on job=id join scenes on result_key=key where job=? and idx=?""",(job,idx)).fetchone()
    if not frame:
        raise HTTPException(404,"No scene for this frame")
    return frame


def review_history(db, frame, idx):
    return [dict(r) for r in db.execute("""select revision,action,label,reason,stamp,
        result_key=? as compatible from decisions where dataset=? and idx=?
        order by revision desc limit 20""",(frame["result_key"],frame["dataset"],idx))]


@router.get("/scene/{job}/{idx}")
def scene(job: int, idx: int):
    with closing(store.connect()) as db:
        db.execute("begin")
        frame = frame_scene(db,job,idx)
        history = review_history(db,frame,idx)
        recent = history[0] if history else {}
        effective = frame["auto_label"]
        if recent.get("compatible") and recent["action"]!="auto":
            effective = recent["label"]
        walls = []
        for r in db.execute("select description from observations where key=? order by rowid",
                            (frame["result_key"],)):
            wall = json.loads(r[0])
            wall["views"] = [v[0] for v in db.execute("""select f.idx from observations o
                join frames f on o.key=f.result_key where f.job=? and f.idx<>?
                and o.osm=? and o.face=? order by f.idx""",(job,idx,wall["osm"],wall["face"]))]
            walls.append(wall)
        metadata = json.loads(frame["metadata"])
        for name,b in metadata.get("buildings",{}).items():
            others = [(i,detail) for i,_,detail in matching_views(db,job,name,b["base"]) if i!=idx]
            b["views"] = [i for i,_ in others]
            b["heights"] = {str(i):detail["height"] for i,detail in others if "height" in detail}
        return dict(metadata, walls=walls, automatic=frame["auto_label"],
                    effective=effective, history=history)


@router.post("/scene/{job}/{idx}")
def decide(job: int, idx: int, decision: Decision, request: Request):
    require_local(request)
    with closing(store.connect()) as db:
        db.execute("begin immediate")
        frame = frame_scene(db,job,idx)
        history = review_history(db,frame,idx)
        if decision.revision != (history[0]["revision"] if history else 0):
            raise HTTPException(409,"This decision changed in another window. Reload the frame.")
        if decision.action=="pin" and not db.execute(
                "select 1 from observations where key=? and label=?",
                (frame["result_key"],decision.label)).fetchone():
            raise HTTPException(422,"Choose a visible wall first")
        if job != db.execute("select max(id) from jobs").fetchone()[0]:
            raise HTTPException(409,"History is read-only. Edit the latest run.")
        db.execute("""insert into decisions(dataset,idx,result_key,action,label,reason,stamp)
            values(?,?,?,?,?,?,?)""",(frame["dataset"],idx,frame["result_key"],decision.action,
            decision.label if decision.action=="pin" else None,decision.reason.strip(),time.time()))
        db.commit()
    return scene(job,idx)


def require_local(request):
    if request.headers.get("x-atlas") != "local" or request.headers.get("host","").split(":")[0] not in ("localhost","127.0.0.1"):
        raise HTTPException(403,"Use the local library launcher")


from . import grammar_api, learning_api, multi_api
multi_api.register(router, require_local)
learning_api.register(router, require_local)
grammar_api.register(router, require_local)
search_api.register(router, require_local)


def matching_views(db,job,osm,base):
    rows = db.execute("""select f.idx,f.mask_key,s.metadata from frames f join scenes s on s.key=f.result_key
        where f.job=? and (f.osm=? or f.result_key in (select o.key from observations o where o.osm=?))
        order by f.idx""",(job,osm,osm))
    for idx,mask,metadata in rows:
        if json.loads(metadata).get("buildings",{}).get(osm,{}).get("base")==base:
            yield idx,mask,json.loads(metadata)["buildings"][osm]


def save_adjustment(db, previous, job, edit):
    import math
    from shapely.geometry import Polygon
    frame = frame_scene(db,previous,edit.idx)
    building = json.loads(frame["metadata"]).get("buildings",{}).get(edit.osm)
    if not building:
        raise HTTPException(422,"Building is not editable in this scene")
    base = building["base"]
    settings = None
    mask = db.execute("select mask_key from frames where job=? and idx=?",(previous,edit.idx)).fetchone()[0]
    if edit.reset or edit.unlock or edit.pose or edit.scope=="camera":
        if edit.pose and not edit.reset:
            camera = json.loads(frame["metadata"]).get("original_camera",{})
            if not 10<camera.get("fov",90)+edit.pose.fov<170:
                raise HTTPException(422,"Keep horizontal field of view between 10° and 170°")
        db.execute("insert into camera_edits values(?,?,?,?,?)",(job,frame["dataset"],edit.idx,mask,
            edit.pose.model_dump_json() if edit.pose and not edit.reset else None))
    if edit.scope=="camera":
        return
    if not edit.reset:
        points = edit.footprint
        if len(points)!=len(base) or any(not math.isfinite(math.dist(p,q)) or math.dist(p,q)>30
                                        for p,q in zip(points,base)):
            raise HTTPException(422,"Keep each corner within 30 m of the original footprint")
        poly = Polygon(points)
        if not poly.is_valid or not poly.exterior.is_ccw or poly.area<1:
            raise HTTPException(422,"Corners cross or the footprint has collapsed. Undo the last drag.")
        if any((math.dist(points[i-1],p)<.25)!=(math.dist(base[i-1],base[i])<.25)
               for i,p in enumerate(points)):
            raise HTTPException(422,"Preserve the existing wall count. Move the corners apart.")
        settings = json.dumps(dict(height=edit.height,footprint=points,source="manual",storeys=edit.storeys))
    if edit.scope=="building":
        for other,key,_ in matching_views(db,previous,edit.osm,base):
            if other!=edit.idx:
                db.execute("insert into shared_edits values(?,?,?,?,?,?,?,?)",
                    (job,frame["dataset"],other,edit.osm,key,json.dumps(base),settings,time.time()))
    db.execute("insert into adjustments values(?,?,?,?,?,?,?,?)",
               (job,frame["dataset"],edit.idx,edit.osm,mask,json.dumps(base),settings,time.time()))


@router.post("/{action}")
def control(action: str, request: Request, opts: Options, job_id: int = 0):
    require_local(request)
    with closing(store.connect()) as db:
        db.execute("begin immediate")
        job = store.latest(db)
        active = job and job["state"] in ACTIVE and alive(job)
        if job_id != (job["id"] if job else 0):
            raise HTTPException(409, "Run changed. Refresh the dashboard.")
        if action in ("pause", "cancel"):
            if not active:
                raise HTTPException(409, "Worker already stopped")
            db.execute("update jobs set command=? where id=?", (action, job_id))
            db.commit()
            return {"requested": action}
        learning_api.guard(db)
        if action not in ("start", "resume","adjust") or active:
            raise HTTPException(409, "Another run is active or invalid operation")
        if job and job["state"] in ACTIVE:
            db.execute("update jobs set state='interrupted' where id=?",(job_id,))
        if action in ("resume","adjust"):
            if not job:
                raise HTTPException(409, "No previous run")
            opts.dataset, opts.scope = job["dataset"], job["scope"]
            opts.fullSurvey = job["info"].get("fullSurvey",False)
            opts.foreground = job["info"].get("foreground",False)
        if action=="start" and opts.dataset not in store.datasets():
            raise HTTPException(400, "Capture folder or plan missing")
        now = time.time()
        jid = db.execute("""insert into jobs(dataset,scope,workers,batch,started,updated,state,message)
            values(?,?,?,?,?,?,'starting','Starting isolated worker')""",
            (opts.dataset, opts.scope, opts.workers, opts.batch, now, now)).lastrowid
        db.execute("update jobs set info=? where id=?", (json.dumps({"foreground":opts.foreground,"fullSurvey":opts.fullSurvey}),jid))
        if action in ("resume","adjust"):
            db.execute("insert into resumes values(?,?)",(jid,job_id))
        if action=="adjust":
            if not opts.adjustment:
                raise HTTPException(422,"Missing geometry")
            save_adjustment(db,job_id,jid,opts.adjustment)
        with (store.home() / f"{jid}.log").open("ab") as log:
            proc = subprocess.Popen([sys.executable, "-u", "-m", "backend.facade_atlas.worker", str(jid)],
                env={**store.worker_env(),"PYTHONIOENCODING":"utf-8"},
                cwd=store.ROOT, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
                start_new_session=os.name != "nt")
        db.execute("update jobs set pid=? where id=?", (proc.pid, jid))
        db.commit()
        return {"job": jid}


@router.get("/surface/{job}/{idx}/{kind}")
def surface(job: int, idx: int, kind: Literal["depth","ownership","picked","crop","valid","hit"],
            label: int = 0, u: float = 0, v: float = 0):
    import cv2
    import numpy as np
    with closing(store.connect()) as db:
        key = frame_scene(db,job,idx)["result_key"]
        if kind in ("crop","valid"):
            result = db.execute(f"select {kind} from observations where key=? and label=?",(key,label)).fetchone()
            if not result:
                raise HTTPException(404)
            return Response(result[0],media_type="image/jpeg" if kind=="crop" else "image/png")
        field = kind if kind in ("depth","ownership") else "labels"
        raw = db.execute(f"select {field} from scenes where key=?",(key,)).fetchone()[0]
        if kind=="ownership":
            return Response(raw,media_type="image/png")
        pixels = cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_UNCHANGED)
        if kind=="hit":
            if not (0<=u<1 and 0<=v<1):
                raise HTTPException(422)
            return {"label":int(pixels[int(v*pixels.shape[0]),int(u*pixels.shape[1])])}
        if kind=="depth":
            view = cv2.applyColorMap((255/(1+pixels.astype(np.float32)/2000)).astype(np.uint8),cv2.COLORMAP_TURBO)
            view[pixels==0] = 0
        else:
            data = db.execute("select overlay from results where key=?",(key,)).fetchone()[0]
            view = cv2.imdecode(np.frombuffer(data,np.uint8),cv2.IMREAD_COLOR)
            active = cv2.resize(pixels,view.shape[1::-1],interpolation=cv2.INTER_NEAREST)==label
            view[~active] //= 3
            contours,_ = cv2.findContours(active.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
            cv2.drawContours(view,contours,-1,(255,255,255),3)
        return Response(cv2.imencode(".jpg",view)[1].tobytes(),media_type="image/jpeg")


@router.get("/image/{job}/{idx}/{kind}")
def image(job: int, idx: int, kind: str):
    if kind in ("source","foreground"):
        with closing(store.connect()) as db:
            r = db.execute("select dataset,file from frames join jobs on job=id where job=? and idx=?",
                           (job,idx)).fetchone()
        if r:
            root = (store.ROOT/"captures").resolve()
            path = (root/r["dataset"]/r["file"]).resolve()
            if path.is_relative_to(root) and path.suffix.lower()==".jpg" and path.is_file():
                if kind=="foreground":
                    import cv2
                    import numpy as np
                    with closing(store.connect()) as db:
                        raw = db.execute("""select png from frames join foreground_masks
                            on key=result_key where job=? and idx=?""",(job,idx)).fetchone()
                    if not raw:
                        raise HTTPException(404,"Foreground filter was off for this frame")
                    mask = cv2.imdecode(np.frombuffer(raw[0],np.uint8),0)
                    view = cv2.imread(str(path))
                    if view is None or view.shape[:2]!=mask.shape:
                        raise HTTPException(409,"Capture missing or changed")
                    removed = mask>0
                    view[removed] = view[removed]*.30 + np.array([45,36,255])*.70
                    return Response(cv2.imencode(".jpg",view)[1].tobytes(),media_type="image/jpeg")
                return FileResponse(path)
        raise HTTPException(404)
    fields = {"thumb":"m.thumb", "mask":"m.png", "overlay":"r.overlay", "wall":"r.wall"}
    if kind not in fields:
        raise HTTPException(404)
    with closing(store.connect()) as db:
        row = db.execute(f"""select {fields[kind]} from frames f
            left join masks m on f.mask_key=m.key left join results r on f.result_key=r.key
            where job=? and idx=?""", (job, idx)).fetchone()
    if not row or not row[0]:
        raise HTTPException(404)
    return Response(row[0], media_type="image/png" if kind=="mask" else "image/jpeg",
                    headers={"Cache-Control":"private, max-age=86400"})


# Read-only renderer snapshots. Restrict serving to exported survey data and photos.
@router.get("/reviews")
def review_list():
    directory = store.ROOT/"work"/"atlas-reviews"
    return [p.parent.name for p in sorted(directory.glob("*/overview.json"),reverse=True)
            if (p.parent/"models.json").is_file()]


@router.get("/reviews/{name}/{file}")
def review_data(name:str,file:str):
    import re
    directory = store.ROOT/"work"/"atlas-reviews"
    if not re.fullmatch(r"[a-zA-Z0-9_-]+",name) or not re.fullmatch(
            r"(overview|models|(?:hidden-|previous-)?osm_[0-9]+)\.json|(?:top-osm_|osm_)?[0-9]+\.jpg",file):
        raise HTTPException(404,"Unknown review")
    path = (directory/name/file).resolve()
    if not path.is_relative_to(directory.resolve()) or not path.is_file():
        raise HTTPException(404,"Review file unavailable")
    return FileResponse(path,headers={"Cache-Control":"no-store"})

