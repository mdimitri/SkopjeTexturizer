"""Local-only asynchronous reconstruction controls, isolated from accepted single views."""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import threading
import time

from fastapi import HTTPException, Request, Response
from pydantic import BaseModel, Field, ConfigDict
import psutil

from . import store

lock=threading.Lock()


def fingerprint(job):
    h=hashlib.sha256()
    controls=store.home()/"multi"/str(job)/"constraints.json"
    if controls.exists():h.update(controls.read_bytes())
    for file in ("satellite/tiles/index.json","backend/grammar/data/50_satellite.json","backend/grammar/satellite.py","backend/satellite_tiles.py"):
        path=store.ROOT/file
        if path.is_file():
            h.update(path.read_bytes())
    h.update((store.ROOT/"frontend"/"grammar"/"multiview.js").read_bytes())
    for name in ("multiview.py","volumes.py","surface_refit.py","volume_parts.py","volume_scan.py","volume_read.py","volume_grammar.py","facade_regions.py","architecture.py","discovery.py","facade_detail.py","roof_projection.py","split_roof.py","element_check.py","vertical_assembly.py","wall_partition.py","roof_tiles.py","connected_roof.py","roof_review.py","wing_geometry.py","wall_runs.py","tower_asset.py","registration.py","block_context.py","apartment_family.py","apartment_hierarchy.py","apartment_structure.py","massing.py","foreground.py"):
        h.update(Path(__file__).with_name(name).read_bytes())
    with closing(store.connect()) as db:
        from . import discovery
        for previous,dataset in discovery.sources(db,job):
            h.update(dataset.encode())
            h.update(discovery.revision(db,previous).encode())
        data=db.execute("""select f.idx,f.result_key,d.action from frames f join jobs j on j.id=f.job
        left join decisions d on d.revision=(select max(revision) from decisions
          where dataset=j.dataset and idx=f.idx) where f.job=? order by f.idx""",(job,)).fetchall()
    if not data:raise HTTPException(404,"Unknown survey")
    h.update(json.dumps([tuple(row) for row in data]).encode())
    return h.hexdigest()[:24]


def status(job):
    path=store.home()/"multi"/str(job)/"status.json"
    if not path.exists():return dict(state="idle")
    data=json.loads(path.read_bytes())
    if data["state"]=="running":
        try:
            proc=psutil.Process(data["pid"])
            if proc.cmdline()[-2:]!=["backend.facade_atlas.multiview",str(job)]:
                data.update(state="interrupted")
        except psutil.NoSuchProcess:data.update(state="interrupted")
    return data


def current(job):
    path=store.home()/"multi"/str(job)/"current.json"
    if path.exists():
        data=json.loads(path.read_bytes())
        if data["version"]==fingerprint(job):return data
    return dict(models={})


class Edit(BaseModel):
    model_config=ConfigDict(extra="forbid")
    face:int=Field(ge=0,le=10000)
    levels:int=Field(ge=1,le=100)
    pitch:float=Field(ge=2,le=4.5)
    span:float=Field(ge=.42,le=.84)
    core:float=Field(ge=.09,le=.40)
    recess:float=Field(ge=.6,le=2.4)
    brick:bool
    reset:bool=False
    version:str


def register(router,require_local):
    @router.post("/multi/{job}/{osm}")
    def revise(job:int,osm:str,edit:Edit,request:Request):
        require_local(request)
        with lock:
            data=current(job)
            if status(job)["state"]=="running":raise HTTPException(409,"Wait for the current pass")
            if osm not in data["models"] or data["version"]!=edit.version:
                raise HTTPException(409,"Refresh this draft before making changes")
            root=store.home()/"multi"/str(job)
            model=json.loads((root/data["version"]/(osm+".json")).read_bytes())
            if not edit.reset and model.get("family")!="wall-runs" and edit.levels<4:
                raise HTTPException(422,"Minimum four levels for this family")
            if not edit.reset and (edit.face>=len(model["faces"]) or
                (model.get("family")=="apartment-slab" and edit.face not in model["sides"][::2])):
                raise HTTPException(422,"Choose a supported wall")
            path=root/"constraints.json"
            items=json.loads(path.read_bytes()) if path.is_file() else {}
            if edit.reset:items.pop(osm,None)
            else:
                item=items.setdefault(osm,{"faces":{}})
                item.update(levels=edit.levels,pitch=edit.pitch)
                item["faces"][str(edit.face)]=dict(span=edit.span,core=edit.core,recess=edit.recess,brick=edit.brick)
            tmp=path.with_suffix(".tmp")
            tmp.write_text(json.dumps(items,sort_keys=True))
            tmp.replace(path)
        return start(job,request)

    @router.get("/multi/{job}")
    def inspect(job:int):
        return dict(**current(job),status=status(job))

    @router.post("/multi/{job}")
    def start(job:int,request:Request,pause:bool=False):
        require_local(request)
        root=store.home()/"multi"/str(job)
        with lock:
            if status(job)["state"]=="running":
                if pause:(root/"pause").touch()
                return status(job)
            if pause:return status(job)
            fingerprint(job)
            root.mkdir(exist_ok=True,parents=True)
            (root/"pause").unlink(missing_ok=True)
            with (root/"worker.log").open("ab") as log:
                proc=subprocess.Popen([sys.executable,"-u","-m","backend.facade_atlas.multiview",str(job)],
                    cwd=store.ROOT,env=store.worker_env(),stdout=log,stderr=subprocess.STDOUT,
                    creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            path=root/"status.json"
            tmp=root/"starting.tmp"
            tmp.write_text(json.dumps(dict(pid=proc.pid,state="running",stage="Starting",done=0,total=1,
                                           updated=time.time())))
            tmp.replace(path)
            return status(job)

    @router.get("/multi/{job}/{osm}")
    def detail(job:int,osm:str,blind:bool=False,alternative:int=0):
        data=current(job)
        if osm not in data["models"]:raise HTTPException(404,"No current building hypothesis")
        path=store.home()/"multi"/str(job)/data["version"]/(osm+".json")
        if blind or alternative:
            if blind and not data["models"][osm].get("blindDonor"):
                raise HTTPException(404,"No held-out prediction")
            from .apartment_family import geometry
            model=json.loads((path.with_name("blind-"+osm+".json") if blind else path).read_bytes())
            if not 0<=alternative<len(model.get("hierarchy",{}).get("hypotheses",[None])):
                raise HTTPException(422,"Unknown architectural hypothesis")
            model["alternative"]=alternative
            model.pop("assets",None)
            return Response(json.dumps(dict(model,boxes=geometry(model))),media_type="application/json",
                            headers={"Cache-Control":"no-store"})
        return Response(path.read_bytes(),media_type="application/json",headers={"Cache-Control":"no-store"})
