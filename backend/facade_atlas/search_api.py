import json
import os
import subprocess
import sys
import time
from contextlib import closing
from functools import lru_cache
from typing import Literal

import psutil
from fastapi import HTTPException, Request

from . import store, search

current = lru_cache(maxsize=1)(search.version)


def latest(db):
    row = db.execute("""select id,job,pid,state,started,message,done,total,failed
                        from searches order by id desc limit 1""").fetchone()
    if not row:
        return {}
    s = dict(row)
    if s["state"] in ("running","pausing"):
        try:
            if psutil.Process(s["pid"]).cmdline()[-2:]!=["backend.facade_atlas.search",str(s["id"])]:
                s.update(state="interrupted")
        except psutil.NoSuchProcess:
            s.update(state="interrupted")
        except psutil.AccessDenied:
            pass
    return s


def register(router, require_local):
    from . import fit_review
    fit_review.register(router, require_local)

    @router.get("/search/{job}/{idx}/{label}")
    def inspect(job:int,idx:int,label:int):
        with closing(store.connect()) as db:
            row = db.execute("""select d.result,d.key from frames f join drafts d on f.result_key=d.key
                        where f.job=? and f.idx=? and d.label=? and version=?""",(job,idx,label,current())).fetchone()
            result = json.loads(row[0]) if row else None
            if result and result.get("candidates"):
                from . import learning_api
                result["learned"]=learning_api.learned(db,job,row[1],label)
                result["has_custom"] = bool(db.execute("""select 1 from fit_reviews
                    where version=? and scene=? and label=? and candidate=?""",
                    (current(),row[1],label,len(result["candidates"]))).fetchone())
                result["has_architecture"] = bool(db.execute("""select 1 from fit_reviews
                    where version=? and scene=? and label=? and candidate=?""",
                    (current(),row[1],label,len(result["candidates"])+1)).fetchone())
            return dict(task=latest(db),result=result,
                        version=current(),scene=row[1] if row else None)

    @router.post("/search/{job}/{idx}/{label}")
    def launch(job:int,idx:int,label:int,request:Request,mode:Literal["wall","frame","batch","pause"]="wall"):
        require_local(request)
        with closing(store.connect()) as db:
            db.execute("begin immediate")
            task = latest(db)
            if task.get("state") in ("running","pausing"):
                if mode!="pause":
                    raise HTTPException(409,"A search is already running")
                db.execute("update searches set state='pausing' where id=?",(task["id"],))
                db.commit()
                return {"paused":True}
            if mode=="pause":
                raise HTTPException(409,"No search running")
            if db.execute("select state from jobs where id=?",(job,)).fetchone() is None:
                raise HTTPException(404,"Unknown run")
            from . import learning_api
            learning_api.guard(db)
            from .grammar_api import eligible
            queue=[r for r in eligible(db,job,idx,label,mode)
                   if not db.execute("select 1 from drafts where key=? and label=? and version=?",
                                      (r[1],r[2],current())).fetchone()]
            if not queue:
                return {"queued":0}
            sid=db.execute("""insert into searches(job,version,queue,started,state,message,total)
                values(?,?,?,?,'running','Starting RTX fitter',?)""",
                (job,current(),json.dumps(queue),time.time(),len(queue))).lastrowid
            with (store.home()/f"search-{sid}.log").open("ab") as log:
                proc=subprocess.Popen([sys.executable,"-u","-m","backend.facade_atlas.search",str(sid)],
                    cwd=store.ROOT,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,
                    env={**store.worker_env(),"OMP_NUM_THREADS":"1","OPENBLAS_NUM_THREADS":"1","MKL_NUM_THREADS":"1"},
                    creationflags=subprocess.CREATE_NO_WINDOW if os.name=="nt" else 0)
            db.execute("update searches set pid=? where id=?",(proc.pid,sid))
            db.commit()
            return {"queued":len(queue)}
