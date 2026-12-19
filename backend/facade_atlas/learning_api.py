"""Local Atlas learning control, progress, provenance and versioned results."""
from contextlib import closing
from functools import lru_cache
import json
import os
import subprocess
import sys
import time
from typing import Literal

from fastapi import HTTPException, Request
import psutil

from . import origins, store, grammar_api, search_api, learning_worker

current=lru_cache(maxsize=1)(learning_worker.version)
ACTIVE=("running","pausing")


def latest(db,job=0):
    row=db.execute("""select id,job,version,state,phase,pid,started,updated,message,workers,
        device,total,done,reused,failed,snapshot,stats from learning_runs
        where ?=0 or job=? order by id desc limit 1""",(job,job)).fetchone()
    if not row:
        return {}
    task=dict(row)
    if task["state"] in ACTIVE:
        try:
            if psutil.Process(task["pid"]).cmdline()[-2:]!=["backend.facade_atlas.learning_worker",str(task["id"])]:
                task.update(state="interrupted",message="Worker stopped. Resume to reuse checkpoints.")
        except psutil.NoSuchProcess:
            task.update(state="interrupted",message="Worker stopped. Resume to reuse checkpoints.")
        except psutil.AccessDenied:
            pass
    task["stats"]=json.loads(task["stats"])
    task["stale"]=task["version"]!=current()
    task["errors"]=[dict(r) for r in db.execute("""select idx,phase,message from learning_errors
        where run=? order by rowid desc limit 5""",(task["id"],))]
    return task


def guard(db):
    task=latest(db)
    if task.get("state") in ACTIVE:
        raise HTTPException(409,f"Learning is active on survey {task['job']}. Pause it first.")


def learned(db,job,scene,label):
    # Only expose an exact match from the most recent complete generation.
    row=db.execute("""select r.id,r.summary from refits r join all_learning_results l on l.refit=r.id
        where l.run=(select max(id) from learning_runs where job=? and state='complete' and version=?)
        and r.scene=? and r.label=? and (r.outcome in ('improved','provisional')
            or (r.outcome='retained' and exists(select 1 from discoveries d
                where d.id=json_extract(r.summary,'$.discovery') and d.scene=r.scene
                and d.label=r.label and d.result is not null)))
        and not exists(select 1 from learning_feedback f where f.refit=r.id and f.verdict='reject')""",
        (job,current(),scene,label)).fetchone()
    if row:
        return dict(id=row[0],**json.loads(row[1]))


def model(db,ident):
    row=db.execute("""select r.*,s.metadata,o.description,l.idx,t.job,e.revision,e.payload as edit
        from refits r join all_learning_results l on l.refit=r.id join learning_runs t on t.id=l.run
        join scenes s on s.key=r.scene join observations o on o.key=r.scene and o.label=r.label
        left join rule_edits e on e.discovery=-r.id
        where r.id=? order by t.id desc limit 1""",(ident,)).fetchone()
    if not row:
        raise HTTPException(404,"Unknown refit")
    result=grammar_api.decode(row["payload"])
    meta=json.loads(row["metadata"])
    wall=json.loads(row["description"])
    geo=dict(camera=meta["camera"],wall=wall,footprint=meta["buildings"][wall["osm"]]["footprint"])
    discovery=json.loads(row["summary"]).get("discovery")
    original=db.execute("select result from discoveries where id=?",(discovery,)).fetchone()
    if original and original[0]:
        geo=grammar_api.decode(original[0]).get("geometry",geo)
    data=dict(row)
    data.update(payload=row["edit"],family="Refit "+str(ident))
    return data,dict(graph=result["graph"],geometry=geo,provenance=json.loads(row["summary"]))


def register(router,require_local):
    @router.get("/learning-coverage")
    def coverage():
        import csv
        capabilities={
            "01":"Repeated rectangular apertures. Opening mechanism and sash type unknown.",
            "02":"Frame divisions and transoms from image edges. Frame thickness and fallback bars are assumptions.",
            "04":"Ground-level glazing only. Shop details and use are unknown.",
            "05":"Slab edges, signed angles and balcony groupings. Projection depth remains an estimate.",
            "09":"Recesses drawn from aperture detections. No measured reveal depth.",
            "21":"Rail and infill hypotheses from edge profiles. Guard dimensions are estimates.",
            "23":"Visible roofline, stepped roof caps and estimated eaves. Rear slope and gutters are unknown.",
        }
        groups={}
        with (store.ROOT/"assets/facade_element_categories.csv").open(encoding="utf-8-sig") as file:
            for row in csv.DictReader(file):
                group=row["group"]
                item=groups.setdefault(group,dict(name=group,scope=capabilities.get(group[:2]),categories=[]))
                item["categories"].append(row["label"])
        return list(groups.values())

    @router.get("/learning/{job}")
    def progress(job:int):
        with closing(store.connect()) as db:
            return latest(db,job)

    @router.post("/learning/{job}")
    def control(job:int,request:Request,mode:Literal["start","resume","pause"]="start"):
        require_local(request)
        from .api import alive, ACTIVE as SURVEY_ACTIVE
        with closing(store.connect()) as db,db:
            db.execute("begin immediate")
            previous=latest(db,job)
            if mode=="pause":
                if previous.get("state") not in ACTIVE:
                    raise HTTPException(409,"Learning has already stopped")
                db.execute("update learning_runs set state='pausing' where id=?",(previous["id"],))
                return dict(pausing=True)
            guard(db)
            survey=store.latest(db,job)
            if not survey or survey["state"] not in ("complete","partial"):
                raise HTTPException(409,"Finish the survey before learning")
            active=store.latest(db)
            if ((active["state"] in SURVEY_ACTIVE and alive(active)) or
                    any(t.get("state") in ACTIVE for t in (grammar_api.latest(db),search_api.latest(db)))):
                raise HTTPException(409,"Pause the active survey, search or grammar worker first")
            items=grammar_api.queue(db,job,0,0,True,True)
            if not items:
                raise HTTPException(422,"No eligible walls. Check associations, exclusions and support.")
            manifest=json.dumps(items)
            if mode=="resume":
                if not previous or previous["stale"] or manifest!=db.execute(
                        "select manifest from learning_runs where id=?",(previous["id"],)).fetchone()[0]:
                    raise HTTPException(409,"Survey decisions or code changed. Start a new pass to reuse matching results.")
            stamp=time.time()
            rid=db.execute("""insert into learning_runs(job,version,state,phase,started,updated,workers,total,manifest,message)
                values(?,?,'running','discover',?,?,?,?,?,'Starting GPU worker')""",
                (job,current(),stamp,stamp,survey["workers"],len(items),manifest)).lastrowid
            if mode=="resume":
                db.execute("insert into frozen_blocks select ?,scene,label from frozen_blocks where run=?",
                           (rid,previous["id"]))
            else:
                db.execute("insert into frozen_blocks select ?,scene,label from teaching_blocks",(rid,))
            with (store.home()/f"learning-{rid}.log").open("ab") as log:
                proc=subprocess.Popen([sys.executable,"-u","-m","backend.facade_atlas.learning_worker",str(rid)],
                    cwd=store.ROOT,stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,
                    env={**store.worker_env(),"OPENBLAS_NUM_THREADS":"1","OMP_NUM_THREADS":"1","MKL_NUM_THREADS":"1"},
                    creationflags=subprocess.CREATE_NO_WINDOW if os.name=="nt" else 0)
            db.execute("update learning_runs set pid=? where id=?",(proc.pid,rid))
            return dict(id=rid,queued=len(items))

    @router.get("/learning-run/{rid}/walls")
    def results(rid:int):
        with closing(store.connect()) as db:
            rows=[dict(refit=r[0],verdict=r[2],note=r[3],blocked=bool(r[4]),**json.loads(r[1])) for r in db.execute("""
                select r.id,r.summary,f.verdict,f.note,b.scene from all_learning_results l join refits r on l.refit=r.id
                left join learning_feedback f on f.refit=r.id
                left join teaching_blocks b on b.scene=r.scene and b.label=r.label
                where l.run=? order by (r.before-r.after) desc,l.idx,r.label""",(rid,))]

            for item in rows:
                item["origin"]=origins.read(db,item["osm"])
            return rows

    @router.post("/learning-feedback/{ident}")
    def feedback(ident:int,body:dict,request:Request):
        require_local(request)
        verdict=body.get("verdict","unreviewed")
        if verdict not in ("unreviewed","useful","uncertain","reject"):
            raise HTTPException(422,"Unknown feedback")
        with closing(store.connect()) as db,db:
            db.execute("begin immediate")
            row=db.execute("select scene,label from refits where id=?",(ident,)).fetchone()
            if not row:
                raise HTTPException(404,"Unknown fit")
            note=str(body.get("note",""))[:800]
            db.execute("insert or replace into learning_feedback values(?,?,?,?)",(ident,verdict,note,time.time()))
            if body.get("blocked"):
                db.execute("insert or ignore into teaching_blocks values(?,?)",tuple(row))
            else:
                db.execute("delete from teaching_blocks where scene=? and label=?",tuple(row))
            return dict(verdict=verdict,note=note,blocked=bool(body.get("blocked")))

    @router.post("/origin/{osm}")
    def edit_origin(osm:str,body:dict,request:Request):
        require_local(request)
        with closing(store.connect()) as db,db:
            if not db.execute("select 1 from discoveries where osm=?",(osm,)).fetchone():
                raise HTTPException(404,"Unknown source building")
            if body.get("reset"):
                db.execute("delete from origin_edits where osm=?",(osm,))
            else:
                edits={key:str(body.get(key) or "").strip()[:150] or None for key in ("street","neighbourhood","number")}
                edits.update(areaSource="manual",addressSource="manual")
                db.execute("insert or replace into origin_edits values(?,?)",(osm,json.dumps(edits)))
            return origins.read(db,osm)

    @router.get("/learning-run/{rid}/library")
    def groups(rid:int):
        with closing(store.connect()) as db:
            row=db.execute("""select v.data,c.report,v.snapshot from learning_runs t
                left join consolidation c on c.run=t.id
                join vocabularies v on v.snapshot=coalesce(c.snapshot,t.snapshot) where t.id=?""",(rid,)).fetchone()
            if not row:
                return dict(groups=[],audit=[])
            groups=grammar_api.decode(row[0])
            labels={i:(idx,osm,label) for i,idx,osm,label in db.execute("""select d.id,d.idx,d.osm,d.label from discoveries d
                   join learning_runs l on l.id=? join frames f on f.job=l.job and f.result_key=d.scene
                   where d.version=?""",(rid,grammar_api.current()))}
            transfers={}
            for result, in db.execute("""select r.summary from all_learning_results l join refits r on r.id=l.refit
                                      where l.run=? and r.outcome='improved'""",(rid,)):
                summary=json.loads(result)
                if summary.get("holdout"):
                    continue
                for step in summary["path"]:
                    transfers.setdefault((step["level"],step["key"]),set()).add(summary["osm"])
            for v in groups:
                uses=set()
                for key in [v["key"],*v.get("variants",[])]:
                    uses.update(transfers.get((v["level"],key),set()))
                v["transfers"]=len(uses)
                members=v.pop("members")
                v["support"]=len(members)
                v["examples"]=[dict(idx=labels[i][0],osm=labels[i][1],label=labels[i][2],part=p,id=i)
                               for i,p in members if i in labels]
                for example in v["examples"]:
                    example["origin"]=origins.read(db,example["osm"])
            return dict(groups=groups,audit=json.loads(row[1] or "[]"),snapshot=row[2])

    @router.get("/learning-result/{ident}")
    def result(ident:int):
        from . import rules
        with closing(store.connect()) as db:
            row,data=model(db,ident)
            summary=data["provenance"]
            source=db.execute("select result from discoveries where id=?",(summary["discovery"],)).fetchone()
            original=grammar_api.decode(source[0])["graph"] if source and source[0] else None
            def synth(graph):
                if not graph:
                    return []
                from .completion import for_wall
                built=rules.synthesize(graph,data["geometry"])
                return for_wall(db,row["scene"],row["label"],built["parts"],built["geometry"],graph["design"]["pitch"])
            if data["graph"] and not original and summary.get("plainColor"):
                wall=data["geometry"]["wall"]
                before=[dict(x=0,y=0,z=0,w=wall["width"],h=wall["height"],d=.35,role="masonry",
                             type="wall.cutout",color=summary["plainColor"],bay="wall",cell="wall")]
            else:
                before=synth(original)
            comparison=db.execute("select results from learning_comparisons where refit=? and search_version=?",
                                  (ident,search_api.current())).fetchone()
            return dict(summary=summary,sources=origins.sources(db,summary),geometry=data["geometry"],
                        comparison=json.loads(comparison[0]) if comparison else None,
                        before=before,after=synth(data["graph"]))
