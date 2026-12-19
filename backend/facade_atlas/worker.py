"""One independently running Atlas job. A stopped job never deletes previous commits."""
import importlib.metadata
import json
import os
import subprocess
import sys
import threading
import time
import traceback
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import psutil

from . import store


class Stop(Exception):
    pass


def monitor(jid, done):
    db = store.connect()
    while not done.is_set():
        metrics = dict(cpu=psutil.cpu_percent(), ram=psutil.virtual_memory().percent)
        try:
            raw = subprocess.check_output(["nvidia-smi","--id=0",
                "--query-gpu=name,utilization.gpu,memory.used,memory.total","--format=csv,noheader,nounits"],
                timeout=3, text=True, creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            name,gpu,used,total = raw.strip().split(", ")
            metrics.update(adapter=name, gpu=int(gpu), used=int(used), total=int(total))
        except (OSError,ValueError,subprocess.SubprocessError):
            pass
        try:
            with db:
                db.execute("update jobs set metrics=? where id=?", (json.dumps(metrics),jid))
        except Exception:
            traceback.print_exc()
        done.wait(2)
    db.close()


def extend_pilot(pilot, rows, reserved, scope):
    """Keep the original stratified prefix and never import holdout cameras."""
    excluded = set(reserved)
    seen = {int(r["idx"]) for r,_ in pilot}
    out = list(pilot)
    for r in sorted(rows,key=lambda r:int(r["idx"])):
        if len(out)>=scope:
            break
        idx = int(r["idx"])
        if idx not in seen and r["osm_building_id"] not in excluded:
            out.append((r,"Development"))
            seen.add(idx)
    return out


def run(db, job):
    jid, dataset = job["id"],job["dataset"]
    def report(message, **kw):
        command = db.execute("select command from jobs where id=?", (jid,)).fetchone()[0]
        if command:
            raise Stop("paused" if command=="pause" else "cancelled")
        store.update(db,jid,message,**kw)

    report("Loading geometry and image libraries",state="running")
    for key in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"):
        os.environ[key]="1"
    import cv2
    import numpy as np
    from . import survey, ownership, heights
    cv2.setNumThreads(1)
    directory = store.HOME / str(jid)
    directory.mkdir(exist_ok=True)
    frozen = store.HOME/"inputs"
    frozen.mkdir(exist_ok=True)
    hashes = {}
    previous = None
    parent = jid
    while origin := db.execute("select source from resumes where job=?",(parent,)).fetchone():
        parent = origin[0]
        inventory = store.HOME/str(parent)/"inventory.json"
        if inventory.is_file():
            previous = json.loads(inventory.read_text(encoding="utf-8"))
            break
    def snapshot(rel):
        raw = ((frozen/previous["inputs"][rel]) if previous else (store.ROOT/rel)).read_bytes()
        key = hashes[rel] = survey.digest(raw)
        if previous and key!=previous["inputs"][rel]:
            raise RuntimeError(f"Damaged frozen input: {rel}")
        out = frozen/key
        if not out.exists():
            tmp = out.with_suffix(".tmp")
            tmp.write_bytes(raw)
            tmp.replace(out)
        return raw

    report("Validating manifest, capture plan and regional OSM tiles")
    pilot, points, ways, info, reserved = survey.prepare(dataset,snapshot,report)
    info["fullSurvey"] = job.get("info",{}).get("fullSurvey",False)
    if info["fullSurvey"]:
        import csv
        raw = snapshot(f"captures/{dataset}/manifest.csv")
        pilot = [(r,"Full survey") for r in csv.DictReader(raw.decode("utf-8-sig").splitlines())]
        reserved = []
        info.update(reserved=0,pilot=len(pilot))
        report("Full survey selected. No development holdout.")
    elif job["scope"]>500:
        import csv
        report("Building the development queue · retaining reserved cameras")
        raw = snapshot(f"captures/{dataset}/manifest.csv")
        pilot = extend_pilot(pilot,csv.DictReader(raw.decode("utf-8-sig").splitlines()),reserved,job["scope"])
    if previous and previous["pilot"]!=[[r["idx"],s] for r,s in pilot]:
        raise RuntimeError("Pilot selection changed. Start a new run to reuse compatible results.")
    if not pilot:
        raise RuntimeError("No development frames available")
    selection = pilot if info["fullSurvey"] else pilot[:job["scope"]]
    report(f"Indexing {len(ways):,} OSM footprints for nearest-wall visibility")
    scene = ownership.Scene(ways,reserved)
    filtered = job.get("info",{}).get("foreground",False)
    info["foreground"] = filtered
    info.update(selected=len(selection), reused=0, mask_hits=0, seed=survey.SEED)
    inventory = directory/"inventory.tmp"
    inventory.write_text(json.dumps(dict(inputs=hashes,info=info,
        reserved=reserved,pilot=[(r["idx"],s) for r,s in pilot]),indent=2),encoding="utf-8")
    inventory.replace(directory/"inventory.json")
    with db:
        db.executemany("insert into frames(job,idx,file,osm,stratum,status) values(?,?,?,?,?,'queued')",
            [(jid,int(r["idx"]),r["file"],r["osm_building_id"],s) for r,s in selection])
    report("Checking model revision and saved results",info=json.dumps(info))
    from .. import geometry, capture_metadata
    model_key = survey.digest(store.MODEL.read_bytes())+f"/sem23-v1/{importlib.metadata.version('ultralytics')}/{cv2.__version__}"
    code_key = survey.digest(b"".join(Path(m).read_bytes() for m in
        (survey.__file__,geometry.__file__,capture_metadata.__file__,ownership.__file__,heights.__file__,ownership.envelope.__file__))+
        json.dumps([hashes,reserved],sort_keys=True).encode())
    info.update(geometry="CUDA wall ownership",scene_version=code_key)
    if filtered:
        report("Checking local foreground model · Depth Anything V2 Small")
        from . import foreground
        try:
            depth_model = foreground.Depth()
        except Exception as exc:
            raise RuntimeError("Local Depth Anything V2 Small unavailable. Turn Foreground filter off and Start, or install the cached model.") from exc
        filter_key = depth_model.version+foreground.revision()
        info.update(foreground_version=filter_key)
    geometry_ready = False
    model = None
    batch = job["batch"]
    info.update(batch=batch, cuda="Checking cache", model=model_key)
    work_start = time.monotonic()
    timing = info["seconds"] = dict(read=0, inference=0, projection=0)
    def load(r):
        path = store.ROOT/"captures"/dataset/r["file"]
        raw = path.read_bytes()
        img = cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_COLOR)
        if img is None or img.max()<5:
            raise ValueError("Unreadable or black capture")
        key = survey.digest((survey.digest(raw)+model_key).encode())
        return path,img,key

    def fail(idx, exc):
        with db:
            db.execute("update frames set status='failed',error=? where job=? and idx=?",
                       (str(exc)[:400],jid,idx))
        store.update(db,jid,f"Frame {idx} failed · {str(exc)[:200]}")

    def segment(items):
        nonlocal model,batch
        if model is None:
            report("Loading YOLO26 Cityscapes weights on CUDA device 0")
            from ultralytics import YOLO
            torch.set_num_threads(1)
            if not torch.cuda.is_available():
                raise RuntimeError("CUDA unavailable. No CPU fallback. Check PyTorch and NVIDIA driver.")
            model = YOLO(str(store.MODEL)).to("cuda:0")
            info["cuda"] = torch.cuda.get_device_name(0)
        report(f"CUDA segmentation · {len(items)} frame(s) · first #{items[0][0]}",info=json.dumps(info))
        results = model.predict([item[3] for item in items],device=0,verbose=False,save=False)
        if next(model.model.parameters()).device.type!="cuda":
            raise RuntimeError("Inference is not on CUDA")
        if len(results)!=len(items):
            raise RuntimeError("Incomplete inference batch")
        for (idx,_,_,img,key,_),res in zip(items,results):
            sem = getattr(res,"semantic_mask",None)
            if sem is None:
                sem = getattr(res,"sem",None)
            if sem is None:
                raise RuntimeError("Dense semantic output missing")
            labels = sem.data.squeeze().cpu().numpy()
            mask = cv2.resize(((labels==2)|(labels==3)).astype(np.uint8)*255,
                              (img.shape[1],img.shape[0]),interpolation=cv2.INTER_NEAREST)
            thumb = cv2.resize(img,(240,max(1,round(img.shape[0]*240/img.shape[1]))))
            with db:
                db.execute("insert or ignore into masks values(?,?,?)",
                           (key,survey.encode(".png",mask),survey.encode(".jpg",thumb)))
                db.execute("update frames set status='masked',mask_key=? where job=? and idx=?",(key,jid,idx))

    edits = {}
    for edit in db.execute("""select * from (select * from adjustments union all select * from shared_edits) where dataset=? and job<=? order by job""",(dataset,jid)):
        edits.setdefault(edit["idx"],{})[edit["osm"]] = edit
    cameras = {r["idx"]:r for r in db.execute("select * from camera_edits where dataset=? and job<=? order by job",(dataset,jid))}
    applied = {}
    info["manual_edits"] = 0
    info["stale_edits"] = 0
    pos = 0
    with ThreadPoolExecutor(job["workers"]) as pool:
        while pos<len(selection):
            report(f"Reading and hashing frames {pos+1}–{min(pos+batch,len(selection))} of {len(selection)}",
                   info=json.dumps(info))
            todo, inference, references = [], [], {}
            began = time.monotonic()
            reads = [(r,pool.submit(load,r)) for r,_ in selection[pos:pos+batch]]
            for r,future in reads:
                idx = int(r["idx"])
                try:
                    path,img,key = future.result()
                except Exception as exc:
                    fail(idx,exc)
                    continue
                applied[idx] = {}
                for name,edit in edits.get(idx,{}).items():
                    if not edit["settings"]:
                        continue
                    if edit["mask_key"]!=key or name not in ways or json.loads(edit["baseline"])!=ways[name][0]:
                        info["stale_edits"]+=1
                        continue
                    applied[idx][name] = json.loads(edit["settings"])
                    info["manual_edits"]+=1
                camera = cameras.get(idx)
                if camera and camera["settings"]:
                    if camera["mask_key"]==key:
                        applied[idx]["@camera"] = json.loads(camera["settings"])
                    else:
                        info["stale_edits"]+=1
                wall_key = survey.digest(json.dumps([key,code_key,r,points[idx],ways.get(r["osm_building_id"]),applied[idx]],
                                                      sort_keys=True).encode())
                if filtered:
                    references[idx] = wall_key
                    wall_key = survey.digest((wall_key+filter_key).encode())
                cached = db.execute("select 1 from masks where key=?", (key,)).fetchone()
                ready = cached and db.execute("select candidate from notes where key=?",(wall_key,)).fetchone()
                if cached:
                    info["mask_hits"]+=1
                    status = ("candidate" if ready[0] else "review") if ready else "masked"
                    with db:
                        db.execute("update frames set status=?, mask_key=?, result_key=? where job=? and idx=?",
                                   (status,key,wall_key if ready else None,jid,idx))
                    if ready:
                        info["reused"]+=1
                        continue
                item = (idx,r,path,img,key,wall_key)
                todo.append(item)
                if not cached:
                    inference.append(item)
            timing["read"] += time.monotonic()-began
            began = time.monotonic()
            if inference and model is None:
                report("Initialising PyTorch CUDA runtime")
                import torch
            while inference:
                n = min(len(inference),batch)
                try:
                    segment(inference[:n])
                    del inference[:n]
                except torch.cuda.OutOfMemoryError:
                    if n<=1:
                        raise RuntimeError("CUDA memory exhausted at batch 1. Free VRAM and resume.")
                    batch = info["batch"] = max(1,n//2)
                    report(f"CUDA memory pressure · reducing batch to {batch}")
                    torch.cuda.empty_cache()
            timing["inference"] += time.monotonic()-began
            began = time.monotonic()
            if todo and not geometry_ready:
                report("Initialising RTX depth and wall ownership · masks saved")
                import torch
                if not torch.cuda.is_available():
                    raise RuntimeError("CUDA unavailable for scene visibility. Resume with CUDA enabled.")
                info["geometry_device"] = torch.cuda.get_device_name(0)
                geometry_ready = True
            if todo:
                report(f"RTX geometry · {len(todo)} scenes from #{todo[0][0]} · testing camera, footprint, roof and repeats",info=json.dumps(info))
            if filtered and todo:
                report(f"Foreground filter · checking relative depth for {len(todo)} frames",info=json.dumps(info))
                predictions = foreground.predict_batch(db,depth_model,todo,report)
            pending = {}
            for idx,r,path,img,key,wall_key in todo:
                png = db.execute("select png from masks where key=?",(key,)).fetchone()[0]
                mask = cv2.imdecode(np.frombuffer(png,np.uint8),0)
                args = (path,img,mask,r,points[idx],applied[idx])
                if filtered:
                    ref = db.execute("select labels,depth from scenes where key=?",(references[idx],)).fetchone()
                    future = pool.submit(foreground.observe,scene,args,predictions[idx],ref)
                else:
                    future = pool.submit(scene.observe,*args)
                pending[idx] = (wall_key,future)
            for idx,(key,future) in pending.items():
                try:
                    overlay,wall,note,observed = future.result()
                except torch.cuda.OutOfMemoryError:
                    raise RuntimeError("CUDA visibility ran out of memory. Free VRAM and resume from saved masks.")
                except Exception as exc:
                    fail(idx,exc)
                    continue
                with db:
                    if observed:
                        if filtered:
                            db.execute("insert or ignore into foreground_masks values(?,?)",(key,observed["rejected"]))
                        db.execute("insert or ignore into scenes values(?,?,?,?,?,?)",
                            (key,observed["auto"],observed["metadata"],observed["labels"],observed["depth"],observed["ownership"]))
                        db.executemany("insert or ignore into observations values(?,?,?,?,?,?,?)",
                            [(key,m["label"],m["osm"],m["face"],json.dumps(m),crop,valid)
                             for m,crop,valid in observed["observations"]])
                    db.execute("insert or ignore into results values(?,?,?,?)",(key,overlay,wall,note))
                    db.execute("insert or ignore into notes values(?,?,?)",(key,note,int(wall is not None)))
                    db.execute("update frames set status=?,result_key=? where job=? and idx=?",
                               ("candidate" if wall else "review",key,jid,idx))
            pos += len(reads)
            timing["projection"] += time.monotonic()-began
            fresh = pos-info["reused"]
            info["rate"] = round(pos/max(0.001,time.monotonic()-work_start),2)
            info["eta"] = round((len(selection)-pos)*(time.monotonic()-work_start)/fresh) if fresh else None
            report(f"Checkpoint {pos}/{len(selection)} · {info['reused']} reused",info=json.dumps(info))
    failures = db.execute("select count(*) from frames where job=? and status='failed'",(jid,)).fetchone()[0]
    if model is None:
        info["cuda"]="Masks reused" if not failures else "No inference performed"
    store.update(db,jid,f"Finished · {failures} errors · {info['reused']} reused",
                 state="partial" if failures else "complete",info=json.dumps(info))


def main(jid):
    db = store.connect()
    db.execute("begin immediate")
    job = store.latest(db)
    # Windows venv python.exe can spawn the interpreter as its child.
    if not job or job["id"]!=jid or job["pid"] not in (os.getpid(),os.getppid()):
        raise RuntimeError("Worker no longer owns this run")
    db.execute("update jobs set pid=? where id=?", (os.getpid(),jid))
    db.commit()
    done = threading.Event()
    thread = threading.Thread(target=monitor,args=(jid,done),daemon=True)
    thread.start()
    try:
        run(db,job)
    except Stop as stop:
        store.update(db,jid,f"{str(stop).title()} · committed work retained",state=str(stop))
    except Exception as exc:
        traceback.print_exc()
        store.update(db,jid,f"{type(exc).__name__}: {str(exc)[:500]}",state="failed")
    finally:
        done.set()
        thread.join(timeout=4)
        db.close()


if __name__=="__main__":
    main(int(sys.argv[1]))
