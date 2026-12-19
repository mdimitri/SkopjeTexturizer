"""Detached GPU discovery. Each completed wall is an independent transaction."""
import hashlib
import json
import sys
import traceback
from pathlib import Path
from . import store, rules, setbacks
from .fit_review import pack


def version():
    from . import camera_check,rebuild
    from ..grammar import structural_score
    from . import massing
    return hashlib.sha256(json.dumps(rebuild.reviewed(),sort_keys=True).encode()+massing.revision().encode()+camera_check.sources()+Path(structural_score.__file__).read_bytes()+b"".join(Path(__file__).with_name(k+".py").read_bytes()
                                  for k in ("grammar_worker","completion","reconstruction","rebuild","registration","local_bays","framing","window_edges","articulation","architecture","relief","setbacks","structure","roof_skin","massing","foreground","rules","camera_check"))).hexdigest()


def profiles(image,mask,features,wall,device):
    import torch
    import torch.nn.functional as F
    img=torch.as_tensor(image,device=device,dtype=torch.float32).mean(-1)
    valid=torch.as_tensor(mask,device=device)>0
    src=torch.stack([img,valid])[None]
    rects=torch.tensor([[p["x"],p["y"],p["w"],p["h"]] for p in features],device=device,dtype=torch.float32)
    x,y,w,h=rects.T[:,:,None,None]
    u=torch.linspace(0,1,50,device=device)[None,None,:]
    v=torch.linspace(.18,.88,24,device=device)[None,:,None]
    a,b=torch.broadcast_tensors((x+u*w)*2/wall["width"]-1,1-(y+v*h)*2/wall["height"])
    samples=F.grid_sample(src,torch.stack([a,b],-1).reshape(1,-1,50,2),align_corners=True)
    lum,support=samples.reshape(2,-1,24,50)
    gradient=(lum[:,:,2:]-lum[:,:,:-2]).abs()
    gradient*=support[:,:,2:]*support[:,:,:-2]
    cross=(lum[:,2:]-lum[:,:-2]).abs()*support[:,2:]*support[:,:-2]
    return list(zip(gradient.median(1).values.cpu().tolist(),cross.median(2).values.cpu().tolist()))


def optimize(graph,geometry,photo,mask,device,workers):
    """Fit width and floor phase without erasing measured orientation exceptions."""
    import torch
    import cv2
    from copy import deepcopy
    from concurrent.futures import ThreadPoolExecutor
    wall=geometry["wall"]
    scale=min(12,512/max(wall["height"],wall["width"]))
    h,w=round(wall["height"]*scale),round(wall["width"]*scale)
    target=torch.as_tensor(cv2.resize(photo,(w,h),interpolation=cv2.INTER_AREA),device=device).float().mean(-1)
    valid=torch.as_tensor(cv2.resize(mask,(w,h),interpolation=cv2.INTER_NEAREST),device=device)>0
    trials=[]
    for shift in (0.,-.055,.055):
        for factor in (1.,.94,1.06):
            g=deepcopy(graph)
            for a in g["assemblies"].values():
                a["width"]*=factor
            g["design"]["origin"]+=shift
            trials.append(g)
    def rectangles(g):
        return [[p["x"],p["y"],p["w"],p["h"],int(p["color"][1:3],16)]
                for p in setbacks.project(rules.synthesize(g,geometry)["parts"],geometry) if p["role"]=="opening"]
    with ThreadPoolExecutor(max_workers=min(8,max(1,workers))) as pool:
        batches=list(pool.map(rectangles,trials))
    # Rasterize in bounded chunks without allocating a trials x openings x pixels tensor.
    y=(h-torch.arange(h,device=device)-.5)[:,None]/scale
    x=(torch.arange(w,device=device)+.5)[None,:]/scale
    canvas=torch.full((len(trials),h,w),float(int(graph["design"]["wallColor"][1:3],16)),device=device)
    rects=torch.tensor([[i,*p] for i,batch in enumerate(batches) for p in batch],device=device,dtype=canvas.dtype)
    if not rects.numel():
        raise ValueError("No supported apertures inside envelope")
    for chunk in rects.split(32):
        i,l,b,r,t,c=chunk.T[:,:,None,None]
        inside=(x>=l)&(x<l+r)&(y>=b)&(y<b+t)
        values=torch.where(inside,c,256.)
        canvas.scatter_reduce_(0,i.long().expand_as(values),values,reduce="amin")
    from ..grammar.structural_score import screen
    loss=screen(canvas,target,valid)[:,valid].mean(1).tolist()
    def cost(i):
        # Unobserved layout cells must not vanish just to reduce raster error.
        return loss[i]+max(0,len(batches[0])-len(batches[i]))
    best=min(range(len(trials)),key=cost)
    return trials[best],dict(error=round(loss[best],3),trials=len(loss),before=round(loss[0],3))


def fingerprint(g):
    d,f=g["design"],g["family"]
    slots=[rules.token(d["sequence"],j) for j in range(len(d["stations"]))]
    balconies=[g["assemblies"][s.split("/")[0]]["kind"]=="balcony" for s in slots]
    return [min(f["height"]/f["width"],3)/3,min(1,f["corners"]/10),
            min(1,f["storeys"]/20),min(1,d["pitch"]/6),sum(balconies)/len(slots),
            sum(a!=b for a,b in zip(balconies,balconies[1:]))/len(slots),
            len(d["sequence"]["word"])/len(slots),
            float(bool(d["ground"])),min(1,len(slots)*2/f["width"]),
            sum(a["angle"]>0 for a in g["assemblies"].values())/len(g["assemblies"])]


def match(db,ver,osm,vec,device,identity):
    import torch
    # Compare one representative per family. Additional views never vote as independent buildings.
    rows=db.execute("""select family,fingerprint from discoveries where id in
                       (select min(id) from discoveries where version=? and family is not null
                        and family not like 'local-%' and osm<>? group by family) order by id""",(ver,osm)).fetchall()
    if rows:
        scores=(1-(torch.tensor([json.loads(r[1]) for r in rows],device=device)-
                   torch.tensor(vec,device=device)).abs().mean(1)).cpu().tolist()
        i=max(range(len(scores)),key=scores.__getitem__)
        if scores[i]>=.89:
            return rows[i][0],round(scores[i],3)
    return hashlib.sha256(identity.encode()).hexdigest()[:10],None


def discover(db,job,idx,key,label,device,workers,report,ver,camera=None):
    import cv2
    import numpy as np
    from . import architecture
    row=db.execute("""select metadata,description,crop,valid from scenes join observations using(key)
                      where key=? and label=?""",(key,label)).fetchone()
    wall=json.loads(row["description"])
    meta=json.loads(row["metadata"])
    if not (2<=wall["width"]<=300 and 2<=wall["height"]<=400):
        with db:
            db.execute("""insert or ignore into discoveries(version,scene,label,osm,job,idx,note)
                          values(?,?,?,?,?,?,?)""",(ver,key,label,wall["osm"],job,idx,"Outside supported wall dimensions"))
        return True
    building=meta["buildings"][wall["osm"]]
    geometry=dict(camera=meta["camera"],footprint=building["footprint"],wall=wall)
    photo=cv2.imdecode(np.frombuffer(row["crop"],np.uint8),1)
    mask=cv2.imdecode(np.frombuffer(row["valid"],np.uint8),0)
    from . import massing
    massing.observe(db,key,wall,mask,lambda msg:report(f"#{idx} · {msg}"),device,meta)
    report(f"#{idx} · Reading openings and guard edges")
    floors=building.get("storeys") or max(1,round(wall["height"]/3.2))
    def learn(candidate):
        profiles_found=profiles(photo,mask,setbacks.project(candidate["parts"],geometry),wall,device)
        graph=rules.infer(candidate,geometry,profiles_found)
        report(f"#{idx} · Testing rhythms and facade designs")
        return optimize(graph,geometry,photo,mask,device,workers or 4)
    def compare(old,new):
        from . import camera_check
        trials=[x.get("trial") or learn(x) for x in (old,new)]
        report(f"#{idx} · Checking balcony positions against the source camera")
        choice=camera_check.prefer(db,key,label,geometry,
                     [rules.synthesize(g,geometry)["parts"] for g,_ in trials],camera)
        i=int(choice["useStacked"])
        return dict((old,new)[i],trial=trials[i],comparison=choice)
    report(f"#{idx} · Testing local bays, material changes and roof returns")
    detected=architecture.detect(photo,mask,geometry,floors,device,compare=compare)
    output=vec=family=None
    note=detected.get("reason","")
    incumbent=None
    if not detected["parts"]:
        from . import reconstruction
        report(f"#{idx} · Checking independent window registers")
        local=reconstruction.recover_register(db,key,label,geometry,photo,mask,device,camera)
        if local:
            incumbent=local
            # Keep partial registers addressable without pooling them as families.
            family="local-"+hashlib.sha256((key+str(label)).encode()).hexdigest()[:12]
            vec=fingerprint(local["graph"])
            output=pack(dict(local,similarity=None,agreement=0.))
            note="Local windows only · floor pitch unknown"
    if detected["parts"]:
        report(f"#{idx} · Learning element profiles and assemblies")
        graph,scores=detected.get("trial") or learn(detected)
        if "comparison" in detected:
            scores["cameraComparison"]=detected["comparison"]
        if graph["design"].get("relief") or any(a.get("guard") for a in graph["assemblies"].values()):
            from . import camera_check
            report(f"#{idx} · Checking individual slab edges, occlusions, setbacks and roof contours")
            graph,decision=camera_check.refine(db,key,label,geometry,graph,camera)
            if decision:
                scores["massing"]=decision
        if detected.get("unframed"):
            from . import camera_check
            before=detected["unframed"]
            alt,alt_scores=before.get("trial") or learn(before)
            alt,decision=camera_check.refine(db,key,label,geometry,alt,camera)
            if decision:
                alt_scores["massing"]=decision
            check=camera_check.prefer(db,key,label,geometry,
                [rules.synthesize(g,geometry)["parts"] for g in (alt,graph)],camera)
            accepted=check["stacked"]<=check["previous"]
            if not accepted:
                graph,scores=alt,alt_scores
            scores["frameCheck"]=dict(check,accepted=accepted)
        if detected.get("prior"):
            from . import camera_check
            report(f"#{idx} · Checking detailed proposal against the original layout")
            prior=detected["prior"]
            old,old_scores=prior.get("trial") or learn(prior)
            old,decision=camera_check.refine(db,key,label,geometry,old,camera)
            if decision:
                old_scores["massing"]=decision
            check=camera_check.prefer(db,key,label,geometry,
                [rules.synthesize(g,geometry)["parts"] for g in (old,graph)],camera)
            reject=check["stacked"]>check["previous"]+.4
            if reject:
                graph,scores=old,old_scores
            scores["details"]=dict(original=check["previous"],detailed=check["stacked"],
                                   accepted=not reject)
        if detected.get("framing") and scores.get("frameCheck",{}).get("accepted"):
            scores["framing"]=detected["framing"]
        if detected.get("localBays"):
            scores["localBays"]=detected["localBays"]
        if detected.get("localOnly"):
            graph["localOnly"]=True
            note="Local opening runs only · verify the storey grid"
        from . import window_edges,camera_check
        report(f"#{idx} · Wall {label} · Checking independent window heads and sills")
        trial=window_edges.propose(graph,geometry,photo,mask)
        if trial:
            shifted,n=trial
            models=[rules.synthesize(g,geometry)["parts"] for g in (graph,shifted)]
            if len(models[0])==len(models[1]):
                check=camera_check.prefer(db,key,label,geometry,models,camera)
                accepted=check["stacked"]+.06<check["previous"]
                if accepted:
                    graph=shifted
                scores["windowEdges"]=dict(before=check["previous"],after=check["stacked"],
                                           count=n,accepted=accepted)
        restored=window_edges.restore_rows(graph,geometry,photo,mask)
        if restored:
            candidate,count=restored
            check=camera_check.prefer(db,key,label,geometry,[rules.synthesize(g,geometry)["parts"] for g in (graph,candidate)],camera)
            if check["stacked"]+.06<check["previous"]:
                graph=candidate
                scores["restoredRows"]=count
        glass=window_edges.glazing(graph,geometry,photo,mask)
        if glass:
            candidate,count=glass
            check=camera_check.prefer(db,key,label,geometry,[rules.synthesize(g,geometry)["parts"] for g in (graph,candidate)],camera)
            if check["stacked"]+.15<check["previous"]:
                graph=candidate
                scores["glazing"]=count
        from . import registration
        from contextlib import closing, nullcontext
        report(f"#{idx} · Wall {label} · Projecting jambs, slab edges and sills")
        with (nullcontext(camera) if camera else closing(camera_check.Camera())) as renderer:
            history=registration.search(db,key,label,dict(graph=graph,geometry=geometry),photo,mask,device,renderer,report)
        if history:
            _,graph,scores["registration"]=history[-1]
        from . import reconstruction
        structural=dict(graph=graph,geometry=geometry,scores=scores)
        with (nullcontext(camera) if camera else closing(camera_check.Camera())) as renderer:
            reconstruction.compete(db,key,label,structural,photo,mask,renderer,report)
        incumbent=structural
        graph=structural["graph"]
        vec=fingerprint(graph)
        report(f"#{idx} · Comparing independent building families")
        family,similarity=match(db,ver,wall["osm"],vec,device,key+str(label))
        output=pack(dict(graph=graph,geometry=geometry,scores=scores,similarity=similarity,agreement=detected.get("agreement")))
    from . import rebuild,camera_check
    from contextlib import closing, nullcontext
    report(f"#{idx} · Wall {label} · Comparing independent full facade reconstructions")
    src=db.execute("""select dataset,file,valid from frames f join jobs j on f.job=j.id
        join observations o on o.key=f.result_key where f.result_key=? and o.label=? limit 1""",(key,label)).fetchone()
    with (nullcontext(camera) if camera else closing(camera_check.Camera())) as renderer:
        winner,trials=rebuild.compete(src,geometry,photo,mask,incumbent,device,renderer)
    if winner is not incumbent:
        winner["scores"]["architectureTrials"]=trials
        if incumbent:
            winner["priorGraph"]=incumbent["graph"]
        family="local-"+hashlib.sha256((key+str(label)).encode()).hexdigest()[:12]
        vec=fingerprint(winner["graph"])
        output=pack(dict(winner,similarity=None,agreement=0.))
        note="Independent reconstruction · local hypothesis, check hidden areas"
    with db:
        db.execute("""insert or ignore into discoveries(version,scene,label,osm,job,idx,result,fingerprint,family,note)
                  values(?,?,?,?,?,?,?,?,?,?)""",
                  (ver,key,label,wall["osm"],job,idx,output,json.dumps(vec),family,note))
    return output is None


def run(db,sid):
    task=db.execute("select * from grammar_jobs where id=?",(sid,)).fetchone()
    ver=version()
    if ver!=task["version"]:
        raise RuntimeError("Discovery code changed. Start a new run.")
    def report(message):
        with db:
            db.execute("update grammar_jobs set message=? where id=?",(message,sid))
    report("Starting CUDA and CPU workers")
    import cv2
    import numpy as np
    import torch
    from . import architecture
    cv2.setNumThreads(1)
    device="cuda" if torch.cuda.is_available() else "cpu"
    with db:
        db.execute("update grammar_jobs set device=? where id=?",
                   (torch.cuda.get_device_name(0) if device=="cuda" else "CPU fallback",sid))
    queue=json.loads(task["queue"])
    from contextlib import closing
    from . import camera_check
    with closing(camera_check.Camera()) as camera:
        for n,(idx,key,label) in enumerate(queue):
            if db.execute("select state from grammar_jobs where id=?",(sid,)).fetchone()[0]=="pausing":
                with db:
                    db.execute("update grammar_jobs set state='paused',message='Paused at wall checkpoint' where id=?",(sid,))
                return
            failed=skipped=0
            try:
                skipped=int(discover(db,task["job"],idx,key,label,device,task["workers"],report,ver,camera))
            except Exception:
                failed=1
                traceback.print_exc()
                if device=="cuda":
                    torch.cuda.empty_cache()
            with db:
                db.execute("update grammar_jobs set done=?,failed=failed+?,skipped=skipped+? where id=?",
                           (n+1,failed,skipped,sid))
    with db:
        db.execute("update grammar_jobs set state='complete',message='Finished · repeat to retry errors' where id=?",(sid,))


if __name__=="__main__":
    db=store.connect()
    sid=int(sys.argv[1])
    try:
        run(db,sid)
    except Exception as exc:
        with db:
            db.execute("update grammar_jobs set state='failed',message=? where id=?",(str(exc),sid))
        raise
