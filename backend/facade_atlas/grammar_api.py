"""Local queue, preview and revision storage for procedural discoveries."""
import json
import os
import subprocess
import sys
import time
import zlib
from contextlib import closing
from functools import lru_cache
from typing import Literal

import psutil
from fastapi import HTTPException, Request

from . import store, grammar_worker, rules
from .fit_review import pack

current=lru_cache(maxsize=1)(grammar_worker.version)


def latest(db):
    row=db.execute("""select id,job,pid,state,done,failed,skipped,device,message,workers,
                      json_array_length(queue) total from grammar_jobs order by id desc limit 1""").fetchone()
    if not row:
        return {}
    task=dict(row)
    if task["state"] in ("running","pausing"):
        try:
            if psutil.Process(task["pid"]).cmdline()[-2:]!=["backend.facade_atlas.grammar_worker",str(task["id"])]:
                task["state"]="interrupted"
        except psutil.NoSuchProcess:
            task["state"]="interrupted"
        except psutil.AccessDenied:
            pass
    return task


def eligible(db,job,idx,label,mode):
    """Key results by scene and wall. A pin sets priority, not exclusivity."""
    rows=db.execute("""select f.idx,s.key,s.auto_label,d.action,d.label,d.result_key,
            o.label,json_extract(o.description,'$.usable')
          from frames f join scenes s on s.key=f.result_key join jobs j on f.job=j.id
          join observations o on o.key=s.key
          left join decisions d on d.revision=(select max(revision) from decisions
              where dataset=j.dataset and idx=f.idx)
          where f.job=? and (?='batch' or f.idx=?)
          order by f.idx, case when o.label=case when d.action='pin' and d.result_key=s.key
                    then d.label else s.auto_label end then 0 else 1 end,o.label""",(job,mode,idx))
    seen=set()
    for frame,key,auto,action,pin,reviewed,wall,usable in rows:
        if action in ("pin","exclude") and (reviewed!=key or action=="exclude"):
            continue
        if mode=="wall" and wall!=label:
            continue
        if usable is None:
            # Older surveys only recorded the primary wall's eligibility.
            usable=wall==(pin if action=="pin" else auto)
        if mode!="wall" and not usable:
            continue
        if (key,wall) not in seen:
            seen.add((key,wall))
            yield [frame,key,wall]


def queue(db,job,idx,label,batch,include_done=False):
    mode="batch" if batch else "wall"
    if batch=="frame":
        mode="frame"
    return [r for r in eligible(db,job,idx,label,mode)
            if include_done or not db.execute("select 1 from discoveries where version=? and scene=? and label=?",
                              (current(),r[1],r[2])).fetchone()]


def decode(blob):
    return json.loads(zlib.decompress(blob))


def register(router, require_local):
    path="/grammar/{job}/{idx}/{label}"

    @router.get(path)
    def inspect(job:int,idx:int,label:int):
        with closing(store.connect()) as db:
            row=db.execute("""select d.id,d.note,d.family from frames f join discoveries d on d.scene=f.result_key
                where f.job=? and f.idx=? and d.label=? and d.version=?""",(job,idx,label,current())).fetchone()
            return dict(task=latest(db),wall=dict(row) if row else None)

    @router.post(path)
    def launch(job:int,idx:int,label:int,request:Request,mode:Literal["wall","frame","batch","pause"]="wall"):
        require_local(request)
        with closing(store.connect()) as db,db:
            db.execute("begin immediate")
            task=latest(db)
            if task.get("state") in ("running","pausing"):
                if mode!="pause":
                    raise HTTPException(409,"Discovery already running")
                db.execute("update grammar_jobs set state='pausing' where id=?",(task["id"],))
                return dict(paused=True)
            if mode=="pause":
                raise HTTPException(409,"No active discovery")
            from . import learning_api
            learning_api.guard(db)
            items=queue(db,job,idx,label,"frame" if mode=="frame" else mode=="batch")
            if not items:
                return dict(queued=0)
            workers=db.execute("select workers from jobs where id=?",(job,)).fetchone()[0]
            sid=db.execute("""insert into grammar_jobs(job,version,state,queue,started,workers,message)
                 values(?,?,'running',?,?,?,'Starting discovery')""",
                 (job,current(),json.dumps(items),time.time(),workers)).lastrowid
            with (store.home()/f"grammar-{sid}.log").open("ab") as log:
                proc=subprocess.Popen([sys.executable,"-u","-m","backend.facade_atlas.grammar_worker",str(sid)],
                       cwd=store.ROOT,stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,
                       env={**store.worker_env(),"OPENBLAS_NUM_THREADS":"1","OMP_NUM_THREADS":"1","MKL_NUM_THREADS":"1"},
                       creationflags=subprocess.CREATE_NO_WINDOW if os.name=="nt" else 0)
            db.execute("update grammar_jobs set pid=? where id=?",(proc.pid,sid))
            return dict(queued=len(items))

    @router.get("/discovery-report/{job}")
    def report(job:int):
        with closing(store.connect()) as db:
            rows=db.execute("""select d.id,d.family,d.note,min(f.idx) idx,d.label,d.osm,
                json_extract(o.description,'$.height') height
                from discoveries d join frames f on f.result_key=d.scene and f.job=?
                join observations o on o.key=d.scene and o.label=d.label
                where d.version=? group by d.id order by idx""",(job,current())).fetchall()
            return [dict(row) for row in rows]

    @router.get("/discoveries/{job}")
    def results(job:int):
        with closing(store.connect()) as db:
            return [dict(row) for row in db.execute("""with counts as (
                  select family,count(distinct osm) support from discoveries where version=? group by family)
                  select d.id,d.family,d.osm,d.label,min(f.idx) idx,counts.support from discoveries d
                  join frames f on f.result_key=d.scene and f.job=? join counts on counts.family=d.family
                  where d.version=? group by d.id order by d.family,idx""",(current(),job,current()))]

    def read(db,ident):
        # Negative IDs keep refit revisions separate from immutable source discoveries.
        if ident<0:
            from .learning_api import model
            row,result=model(db,-ident)
            if not result["graph"]:
                raise HTTPException(404,"No accepted refit")
            return row,result
        row=db.execute("""select d.*,e.revision,e.payload from discoveries d
              left join rule_edits e on e.discovery=d.id where d.id=?""",(ident,)).fetchone()
        if not row or not row["result"]:
            raise HTTPException(404,"No supported discovery")
        return row,decode(row["result"])

    @router.get("/discovery/{ident}")
    def detail(ident:int):
        with closing(store.connect()) as db:
            row,result=read(db,ident)
            from . import origins
            summary=result.get("provenance",{})
            return dict(**result,origin=origins.read(db,result["geometry"]["wall"].get("osm")),
                        sources=origins.sources(db,summary),revision=row["revision"] or 0,edit=decode(row["payload"]) if row["payload"] else None,
                        family=row["family"],scene=row["scene"],label=row["label"])

    @router.post("/discovery/{ident}")
    def compile_rules(ident:int,body:dict,request:Request,mode:Literal["preview","save","publish"]="preview"):
        require_local(request)
        with closing(store.connect()) as db,db:
            if mode!="preview":
                db.execute("begin immediate")
            row,result=read(db,ident)
            graph=body.get("graph")
            try:
                payload=pack(graph)
                output=rules.synthesize(graph,result["geometry"])
                if mode=="preview" and not graph["design"].get("complete"):
                    from .completion import for_wall
                    output["parts"]=for_wall(db,row["scene"],row["label"],output["parts"],
                                             output["geometry"],graph["design"]["pitch"])
                pack(output)
            except (ValueError,TypeError,KeyError,IndexError,ZeroDivisionError,AttributeError) as e:
                raise HTTPException(422,f"Invalid rule · {e}") from e
            if mode=="preview":
                return output
            rev=row["revision"] or 0
            if body.get("revision")!=rev:
                raise HTTPException(409,"Newer edit exists. Reopen this discovery.")
            rev+=1
            db.execute("insert or replace into rule_edits values(?,?,?,?)",(ident,rev,time.time(),payload))
            if mode=="publish":
                f=graph["family"]
                from . import origins
                item=dict(**output,origin=origins.read(db,output["geometry"]["wall"].get("osm")),
                          sources=origins.sources(db,result.get("provenance",{})),graph=graph,name=f["name"],width=f["width"],height=f["height"],
                          footprint=output["geometry"]["footprint"],storeys=f["storeys"],kind="Family",
                          job=row["job"],idx=row["idx"],discovery=ident)
                db.execute("""insert into fit_library(name,kind,parent,scene,label,version,candidate,revision,stamp,payload)
                       values(?,?,?,?,?,?,?,?,?,?)""",(f["name"][:100],"Family","Grammar "+row["family"],
                       row["scene"],row["label"],row["version"],-1,rev,time.time(),pack(item)))
            return dict(revision=rev)
