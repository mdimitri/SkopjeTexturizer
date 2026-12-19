"""Discover, freeze, retrieve and refit. Only immutable image discoveries vote."""
import hashlib
import json
import os
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from . import store, grammar_worker, camera_check
from contextlib import closing
from .fit_review import pack


def version():
    return hashlib.sha256(grammar_worker.version().encode()+camera_check.sources()+b"".join(
        Path(__file__).with_name(k+".py").read_bytes() for k in ("learning_worker","cross","refit","refit_cpu","consolidate","camera_check"))).hexdigest()


class Paused(Exception):
    pass


def update(db,rid,**fields):
    fields["updated"]=time.time()
    with db:
        db.execute("update learning_runs set "+",".join(f"{k}=?" for k in fields)+" where id=?",
                   (*fields.values(),rid))


def checkpoint(db,rid):
    if db.execute("select state from learning_runs where id=?",(rid,)).fetchone()[0]=="pausing":
        raise Paused()


def record(db,key,label,idx,ver):
    from . import cross
    from .grammar_api import decode
    row=db.execute("""select d.id,d.osm,d.result,d.note,s.metadata,o.description
        from discoveries d join scenes s on s.key=d.scene join observations o on o.key=d.scene and o.label=d.label
        where d.version=? and d.scene=? and d.label=?""",(ver,key,label)).fetchone()
    if not row:
        return
    meta=json.loads(row["metadata"])
    wall=json.loads(row["description"])
    camera=meta.get("original_camera",meta["camera"])
    loc=f"{camera['x']:.2f},{camera['z']:.2f}"
    geometry=dict(camera=meta["camera"],wall=wall,footprint=meta["buildings"][row["osm"]]["footprint"])
    source=decode(row["result"]) if row["result"] else {}
    geometry=source.get("geometry",geometry)
    graph=source.get("graph")
    if not graph:
        from .massing import revision
        evidence=db.execute("select payload from massing_observations where scene=? and label=? and revision=?",
                            (key,label,revision()+"cuda")).fetchone()
        if evidence:
            wall["evidence"]=json.loads(evidence[0])
    estimate=meta.get("estimate",{}) if row["osm"]==meta.get("target") else {}
    return dict(id=row["id"],osm=row["osm"],cam=loc,graph=graph,context=cross.context(geometry,graph),
                quality=wall["support"]*wall["coverage"],scene=key,label=label,idx=idx,
                cropped=estimate.get("kind")=="minimum",
                uncertainHeight="assumed" in wall.get("height_source","") or "disagreement" in estimate.get("reason","").lower(),
                conflict=bool(estimate.get("conflict")),
                geometry=geometry,note=row["note"])


def run(db,rid):
    db.execute("begin immediate")
    db.commit()
    task=db.execute("select * from learning_runs where id=?",(rid,)).fetchone()
    if task["version"]!=version():
        raise RuntimeError("Learning code changed. Start a new pass.")
    from . import cross, refit, consolidate
    from .grammar_api import decode
    import torch
    import numpy as np
    import cv2
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA unavailable. Restore the NVIDIA device and resume.")
    device="cuda:0"
    cv2.setNumThreads(1)
    torch.set_num_threads(1)
    queue=json.loads(task["manifest"])
    ver=grammar_worker.version()
    workers=task["workers"]
    stats=dict(discovered=0,weak=0,reusedDiscovery=0,improved=0,review=0,provisional=0,retained=0,unsupported=0,
               skipped=0,checks=0,cameraChecks=0,cameraVeto=0,wins=[0]*5,attempted=[0]*5,delta=0)
    records=[]
    failures=0
    def report(message,**kw):
        update(db,rid,message=message,stats=json.dumps(stats),failed=failures,**kw)
    def failed(idx,phase,exc):
        nonlocal failures
        failures+=1
        traceback.print_exc()
        with db:
            db.execute("insert or replace into learning_errors values(?,?,?,?)",(rid,phase,idx,str(exc)[:350]))
        if isinstance(exc,torch.cuda.OutOfMemoryError):
            torch.cuda.empty_cache()
            raise RuntimeError("GPU memory exhausted. Free VRAM and resume from checkpoints.") from exc
    report("Checking wall discoveries",device=torch.cuda.get_device_name(0),phase="discover")
    with closing(camera_check.Camera()) as detector_camera:
        for pos,(idx,key,label) in enumerate(queue):
            checkpoint(db,rid)
            try:
                item=record(db,key,label,idx,ver)
                if item:
                    stats["reusedDiscovery"]+=1
                else:
                    grammar_worker.discover(db,task["job"],idx,key,label,device,workers,report,ver,detector_camera)
                    item=record(db,key,label,idx,ver)
                records.append(item)
                stats["discovered" if item["graph"] else "weak"]+=1
            except Exception as exc:
                failed(idx,"discover",exc)
            if pos%8==0 or pos+1==len(queue):
                report(f"#{idx} · Reading source walls",done=pos+1)
    checkpoint(db,rid)
    if failures:
        raise RuntimeError("Some discoveries failed. Retry before freezing the library.")
    report("Consolidating independent buildings and cameras",phase="freeze",done=0)
    from . import origins
    try:
        origins.index(db,records,workers,report,lambda:checkpoint(db,rid))
    except (OSError,ValueError,KeyError) as err:
        stats["originWarning"]=str(err)[:160]
    blocked=set(map(tuple,db.execute("select scene,label from frozen_blocks where run=?",(rid,))))
    for rec in records:
        rec["blocked"]=(rec["scene"],rec["label"]) in blocked
    stats["blocked"]=sum(r["blocked"] for r in records)
    consolidate.split(records)
    stats["held"]=dict(total=sum(r["holdout"] for r in records),improved=0,review=0,provisional=0,retained=0,unsupported=0,skipped=0,delta=0)
    stats["sources"]=len({r["osm"] for r in records if r["graph"] and not r["holdout"] and not r["blocked"] and not cross.limitations(r)})
    snapshot=cross.digest([task["version"],sorted((r["scene"],r["label"],r["blocked"]) for r in records)])
    cached=db.execute("select data,summary from vocabularies where snapshot=?",(snapshot,)).fetchone()
    if cached:
        vocab=decode(cached[0])
        summary=json.loads(cached[1])
    else:
        vocab=cross.freeze([r for r in records if not r["blocked"]])
        summary=[dict(level=level,shared=sum(v["level"]==k and len(v["members"])>=2 for v in vocab),
                      rare=sum(v["level"]==k and len(v["members"])==1 for v in vocab))
                 for k,level in enumerate(cross.LEVELS)]
        import zlib
        with db:
            db.execute("insert or ignore into vocabularies values(?,?,?,?,?)",
                       (snapshot,task["version"],time.time(),json.dumps(summary),zlib.compress(json.dumps(vocab).encode())))
    stats["levels"]=summary
    lib=cross.Library(vocab,records,device)
    report("Frozen vocabulary · retrieving independent prototypes",snapshot=snapshot,phase="refit")
    def images(target):
        row=db.execute("select crop,valid from observations where key=? and label=?",
                       (target["scene"],target["label"])).fetchone()
        return [cv2.imdecode(np.frombuffer(b,np.uint8),mode) for b,mode in zip(row,(1,0))]

    def evaluate(target,library,refs,signature):
        prior=db.execute("select id,summary from refits where signature=?",(signature,)).fetchone()
        if prior:
            cached=json.loads(prior[1])
            if cached.get("renderer"):
                stats["renderer"]=cached["renderer"]
            return prior[0],cached,True
        photo,mask=images(target)
        result=refit.fit(target,library,refs,target["geometry"],photo,mask,device,pool)
        if result["path"]:
            result["camera"]=camera.check(db,task["job"],target,result)
            stats["renderer"]=result["renderer"]=camera.device
            change=result["camera"][0]-result["camera"][1]
            if change<=.01:
                result.update(cameraVeto=True,outcome="retained" if target["graph"] else "unsupported",
                              reason="3D camera check rejected the proposed transfer",path=[],graph=None,
                              after=result["before"],validation=[result["validation"][0]]*2)
            elif target["graph"]:
                reasons=cross.limitations(target)
                if change<max(.1,.003*result["camera"][0]) or result["before"]-result["after"]<.1:
                    reasons.append("small error change")
                if reasons:
                    result.update(outcome="review",reason="Review only · "+", ".join(reasons))
        result.update(idx=target["idx"],osm=target["osm"],discovery=target["id"],label=target["label"],
                      holdout=target["holdout"])
        if target["note"]:
            result.setdefault("reason",target["note"])
        payload=pack(dict(graph=result.pop("graph",None),trials=result.pop("trials",[])))
        with db:
            refid=db.execute("""insert into refits(signature,scene,label,version,outcome,before,after,checks,summary,payload)
                values(?,?,?,?,?,?,?,?,?,?)""",(signature,target["scene"],target["label"],task["version"],result["outcome"],
                result.get("before"),result.get("after"),result["checks"],json.dumps(result),payload)).lastrowid
        return refid,result,False

    def tally(result,sign):
        stats[result["outcome"]]+=sign
        if "camera" in result:
            stats["cameraChecks"]+=sign
            if result.get("cameraVeto"):
                stats["cameraVeto"]+=sign
        if result["holdout"]:
            stats["held"][result["outcome"]]+=sign
        if result["outcome"]=="improved":
            diff=result["before"]-result["after"]
            stats["delta"]+=sign*diff
            if result["holdout"]:
                stats["held"]["delta"]+=sign*diff
        for step in result["path"]:
            stats["wins"][step["level"]]+=sign

    saved={}
    def refit_all(library,final=False):
        reused=0
        for pos,target in enumerate(records):
            checkpoint(db,rid)
            idx,key,label=target["idx"],target["scene"],target["label"]
            try:
                refs=library.shortlist(target)
                signature=cross.digest([task["version"],key,label,target["holdout"],refs])
                old=saved.get((key,label))
                if old and old[0]==signature:
                    reused+=1
                else:
                    if pos%4==0:
                        report(f"#{idx} · Testing {len(refs)} rules on {target['osm']}",done=pos,reused=reused)
                    refid,result,hit=evaluate(target,library,refs,signature)
                    reused+=int(hit)
                    stats["checks"]+=result["checks"]
                    for k,attempts in enumerate(result["attempted"]):
                        stats["attempted"][k]+=attempts
                    if final:
                        stats["retested"]+=1
                    # A merge may broaden retrieval but may never displace a better fit.
                    if not old or (result["path"] and result["after"]<old[1].get("after",float("inf"))
                                   and (old[1]["outcome"]!="improved" or result["outcome"]=="improved")
                                   and (not old[1]["path"] or result["camera"][1]<=old[1]["camera"][1])
                                   and result["validation"][1]<=old[1].get("validation",[0,float("inf")])[1]):
                        if old:
                            tally(old[1],-1)
                            stats["postMergeWins"]+=1
                        saved[key,label]=(signature,result)
                        with db:
                            db.execute("insert or replace into learning_wall_results values(?,?,?,?)",(rid,idx,label,refid))
                        tally(result,1)
            except Exception as exc:
                failed(idx,"refit",exc)
            if pos%4==0 or pos+1==len(records):
                report(f"#{idx} · Wall {label} saved",done=pos+1,reused=reused)
        stats["reusedFinal" if final else "reusedFirst"]=reused

    with closing(camera_check.Camera()) as camera, ProcessPoolExecutor(max_workers=workers) as pool:
        refit_all(lib)
        checkpoint(db,rid)
        if failures:
            report("Retry failed walls",state="partial")
            return
        stats.update(merged=0,mergeChecks=0,retested=0,postMergeWins=0)
        report("Checking similar prototypes",phase="merge",done=0,reused=0)
        pairs=consolidate.proposals(vocab,lib.records,device)
        stats["pairs"]=len(pairs)
        used=set()
        merged=[]
        audit=[]
        for pos,(similarity,i,j) in enumerate(pairs):
            checkpoint(db,rid)
            if i not in used and j not in used:
                a,b=vocab[i],vocab[j]
                union=consolidate.union(a,b,lib.records)
                key=cross.digest([task["version"],a,b])
                prev=db.execute("select summary from merge_tests where signature=?",(key,)).fetchone()
                if prev:
                    test=json.loads(prev[0])
                else:
                    test=consolidate.verify(union,a,b,lib.records,images,device,pool)
                    with db:
                        db.execute("insert or replace into merge_tests values(?,?)",(key,json.dumps(test)))
                audit.append(dict(**test,level=a["level"],keys=union["variants"],similarity=similarity,
                                  support=len(union["members"])))
                stats["mergeChecks"]+=test["checks"]
                if test["accepted"]:
                    used.update([i,j])
                    merged.append(union)
                    stats["merged"]+=1
            if pos%4==0 or pos+1==len(pairs):
                report(f"Verified {len(audit)} pairs · {len(merged)} merges",done=pos+1)
        compact=[v for i,v in enumerate(vocab) if i not in used]+merged
        final_id=cross.digest([snapshot,compact])
        for k,counts in enumerate(summary):
            counts["compact"]=sum(v["level"]==k and len(v["members"])>=2 for v in compact)
            counts["merged"]=sum(v["level"]==k for v in merged)
        import zlib
        with db:
            db.execute("insert or ignore into vocabularies values(?,?,?,?,?)",
                       (final_id,task["version"],time.time(),json.dumps(summary),zlib.compress(json.dumps(compact).encode())))
            db.execute("insert or replace into consolidation values(?,?,?)",(rid,final_id,json.dumps(audit)))
        checkpoint(db,rid)
        if merged:
            report("Refitting changed shortlists · keep the best result",phase="verify",done=0,reused=0)
            refit_all(cross.Library(compact,records,device),True)
    report("Retry failed walls" if failures else "Finished · original fits retained",
           phase="finished",state="partial" if failures else "complete",done=len(records),
           reused=stats["reusedFirst"])


if __name__=="__main__":
    db=store.connect()
    rid=int(sys.argv[1])
    try:
        run(db,rid)
    except Paused:
        update(db,rid,state="paused",message="Paused · checkpoints saved")
    except Exception as exc:
        update(db,rid,state="failed",message=str(exc)[:400])
        raise
    finally:
        db.close()
