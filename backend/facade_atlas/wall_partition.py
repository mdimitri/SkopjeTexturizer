"""Whole-wall segmentation. Combine camera-local scores only, never the crops themselves."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from copy import deepcopy
import math
import numpy as np
from . import roof_tiles, element_check as ec, vertical_assembly as va, wall_runs, store


def cuts(cells,width):
    """Alternative endpoints in metres. Include the input path even for very short spans."""
    base=np.r_[0.,np.cumsum([c["fraction"] for c in cells])]*width
    base[-1]=width
    nodes=set(base)
    for j,c in enumerate(cells):
        a,b=base[j:j+2]
        if b-a>4.1 and not c.get("entry"):
            nodes.add((a+b)/2)
        if j and not (c.get("entry") or cells[j-1].get("entry")):
            offset=min(.81,.22*min(b-a,a-base[j-1]))
            if offset>.22:
                nodes.update([a-offset,a+offset])
    return base,sorted(nodes)


def intervals(cells,width):
    base,nodes=cuts(cells,width)
    for i,a in enumerate(nodes[:-1]):
        for j in range(i+1,len(nodes)):
            b=nodes[j]
            overlap=np.maximum(0,np.minimum(b,base[1:])-np.maximum(a,base[:-1]))
            parent=int(np.argmax(overlap))
            c=cells[parent]
            exact=a==base[parent] and b==base[parent+1]
            if not exact:
                if b-a>8.6 or b-a<1.6 or overlap[parent]<.49*(b-a):
                    continue
                touched=[cells[q] for q in np.flatnonzero(overlap>.01)]
                if len(touched)>2 or any(p.get("entry") for p in touched):
                    continue
                # A continuous painted pier or inhabited balcony may move but cannot
                # disappear inside a wider neighbouring window bay.
                if any((p["kind"]!=c["kind"] or p.get("solid")!=c.get("solid")) and
                       s>.42*p["fraction"]*width for p,s in zip(cells,overlap)):
                    continue
            if exact:
                yield i,j,a,b,c,True
            if b-a<1.55 or c.get("entry"):
                continue
            template=dict(c,fraction=float((b-a)/width))
            template.pop("assembly",None)
            if not exact:
                yield i,j,a,b,template,False
            wide=b-a>3.9
            if c["kind"]=="glazing" and wide:
                n=c.get("openings",max(c["counts"],round((b-a)/2.95)))
                yield i,j,a,b,dict(template,openings=2 if n!=2 else 1),False
            # A setback is relative to the adjacent occupied masses. The inner
            # face stays outside the solid footprint, even for a deep loggia.
            for plane in (0.,.85,1.75,2.7):
                if abs(plane-c["plane"])<.28 or plane>min(3.,(b-a)*.86):
                    continue
                trial=dict(template,plane=plane)
                if plane>.6:
                    trial["portal"]=min(plane,.68)
                else:
                    trial.pop("portal",None)
                yield i,j,a,b,trial,False
            if 2.25<=b-a<=6.5 and c["kind"]=="glazing" and c.get("slabViews",0):
                yield i,j,a,b,dict(template,kind="loggia",deckDepth=1.36,hood=True),False


def evidence(m,i,arcs,views,pool,device):
    """Project every possible span at its own depth. Score full stacks in a single batch."""
    boxes=[]
    indices=[]
    for n,(_,_,a,b,c,_) in enumerate(arcs):
        parts=va.parts(m,i,c,a)
        boxes.extend(parts)
        indices.extend([n]*len(parts))
    if not boxes:
        return
    idx=np.array(indices)
    kinds=np.array([ec.kind(b) for b in boxes])
    weights=np.array([b[3] for b in boxes])
    def mean(signal,mask):
        total=np.bincount(idx,weights=mask*weights,minlength=len(arcs))
        value=np.bincount(idx,weights=signal*mask*weights,minlength=len(arcs))
        return value/np.maximum(.001,total),total
    for v,ch in pool.map(ec.evidence,views):
        r=va.project(boxes,v,m)
        values=np.vstack([ec.score(r[n:n+4096],ch,v,device,central=True) for n in range(0,len(r),4096)])
        ok=(values[:,0]>.64)&(values[:,8]>.68)
        opening,count=mean(values[:,1],ok&(kinds=="window"))
        slab,decks=mean(values[:,2],ok&(kinds=="balcony"))
        edge,surface=mean(np.minimum(1,values[:,4]*7),ok&(kinds=="material"))
        texture,_=mean(values[:,3],ok&(kinds=="material"))
        # Penalize cropping rather than rewarding a proposal that moves hard
        # features behind an occlusion. Blank piers vote on smoothness.
        possible=np.bincount(idx,weights=weights*(kinds=="material"),minlength=len(arcs))
        cov=np.minimum(1,surface/np.maximum(.1,possible))
        solid=np.array([a[4]["kind"]=="pier" for a in arcs])
        active=(cov>.23)&((count>0)|solid)
        value=np.where(solid,.47-np.minimum(.4,texture),opening)
        value+=.27*(edge-.45)+.1*cov
        value+=np.where(decks>0,.41*(slab-.44),0)
        yield v["idx"],value,active,opening,edge,slab


def paths(arcs,observations,width,prior=None):
    ids,quality,valid,openings,edges,slabs=map(np.asarray,zip(*observations))
    duration=np.array([b-a for _,_,a,b,_,_ in arcs])
    standard=np.array([n for n,arc in enumerate(arcs) if arc[5]])
    x=np.array([arcs[n][2] for n in standard])
    end=np.r_[x[1:],width]
    starts=np.array([arc[2] for arc in arcs])
    overlap=np.maximum(0,np.minimum((starts+duration)[:,None],end)-np.maximum(starts[:,None],x))
    share=overlap/duration[:,None]
    baseline=quality[:,standard]@share.T
    eligible=(valid[:,standard]@share.T)>.67
    joint=eligible&valid
    delta=np.where(joint,quality-baseline,np.where(eligible,-.12,0))
    n=eligible.sum(0)
    gains=delta.sum(0)/np.maximum(1,n)
    # The original zero-change path is always available. New edges on a
    # single observation are too ambiguous for automatic mass changes.
    allowed=(joint.sum(0)>=2)&((delta>.008).sum(0)>=2)&(delta.min(0)>-.135)
    allowed[standard]=True
    if prior is not None:
        overhead=prior-share@prior[standard]
        gains+=overhead
        allowed|=(overhead>.025)&(n>=2)&(joint.sum(0)>=2)&(delta.min(0)>-.075)&(delta.mean(0)>-.014)
    gains[standard]=0
    before=np.array([a[4]["plane"] for a in arcs])
    depth_delta=abs(before-share@before[standard])
    costs=.011+.009*depth_delta+.025/np.maximum(1,duration)
    costs[standard]=0
    # Solve the full partition DAG under alternative continuity priors.
    # An internal boundary is shared by the two flanking intervals.
    results=[]
    for penalty in (.015,.055,.12):
        incoming=defaultdict(list)
        for k,(i,j,a,b,c,fixed) in enumerate(arcs):
            if not allowed[k]:
                continue
            score=(gains[k]-costs[k])*duration[k]
            if i==0:
                incoming[j].append((score,[k]))
                continue
            best=None
            for total,path in incoming[i]:
                last=path[-1]
                extra=0 if fixed and arcs[last][5] else penalty*min(2,abs(before[last]-before[k]))
                proposal=total+score-extra
                if best is None or proposal>best[0]:
                    best=proposal,path+[k]
            if best:
                incoming[j].append(best)
        finalists=incoming[max(a[1] for a in arcs)]
        score,path=max(finalists,key=lambda q:q[0])
        if score<=.01 or path in [p["path"] for p in results]:
            continue
        voted=delta[:,path]@duration[path]/width
        if (voted>0).sum()<2 or voted.min()<-.038:
            continue
        # Require window support to hold across the new widths.
        def change(signal):
            now=np.where(joint,signal-signal[:,standard]@share.T,0)
            return float((now[:,path]@duration[path]).mean()/width)
        if change(openings)<-.006 or change(edges)<-.022 or change(slabs)<-.01:
            continue
        results.append(dict(path=path,gain=float(voted.mean()),photos=ids[voted>0].tolist()))
    return results


def propose(m,i,views,pool,device):
    f=m["faces"][i]
    width=m["widths"][i]
    arcs=list(intervals(f["program"],width))
    measurements=list(evidence(m,i,arcs,views,pool,device))
    if not measurements:
        return
    sat=m.get("overhead",{})
    prior=sat.get('weight',0)*roof_tiles.depth_votes(sat["edges"][i],arcs) if sat.get("registered") else None
    options=paths(arcs,measurements,width,prior)
    info=dict(compared=len(arcs),layouts=len(options)+1,previous=len(f["program"]),gain=0,photos=[])
    f["partitionReview"]=info
    if options:
        trial=max(options,key=lambda o:o["gain"])
        cells=[dict(arcs[n][4]) for n in trial["path"]]
        change=dict(info,gain=round(trial["gain"],5),photos=trial["photos"])
        return dict(f,program=cells,partitionReview=change,originalProgram=f["program"])


def observations(group,files):
    from . import multiview as mv
    from .roof_projection import landmarks
    result=[]
    for v in sorted(group,key=lambda v:-v["pixels"]*v["incidence"]):
        if not v.get("pitch") or v["pixels"]<12000 or v["incidence"]<.4:
            continue
        path=files.get(v["scene"]+"-"+str(v["label"])+".json")
        if path:
            xy=landmarks(v,mv.read(path))
            if xy is not None:
                result.append((v,xy))
    return result[:24]


def choose(m,proposals,obs,renderer):
    if not proposals:
        return
    full=dict(m,faces=[proposals.get(i,f) for i,f in enumerate(m["faces"])])
    setback=dict(m,faces=[dict(proposals[i],keepCrown=True) if i in proposals else f for i,f in enumerate(m["faces"])])
    if not obs:
        m["faces"]=setback["faces"]
        return
    candidates=[m,full,setback]
    if len(proposals)>1:
        for i in proposals:
            faces=list(m["faces"])
            faces[i]=dict(proposals[i],keepCrown=True)
            candidates.append(dict(m,faces=faces))
    scores=renderer.compare(candidates,obs)
    def gain(j):
        if (scores[j]-scores[0]).max()>.03:
            return -1
        return sum(f.get("partitionReview",{}).get("gain",0) for f in candidates[j]["faces"])
    best=max(range(len(scores)),key=gain)
    m["faces"]=candidates[best]["faces"]


def refine(m,group,obs,pool,renderer,device):
    from . import multiview as mv
    proposals={}
    for i,f in enumerate(m["faces"]):
        if not f.get("views") or not f.get("program") or len(f["program"])>100:
            continue
        chosen=wall_runs.independent([v for v in group if v["face"]==i and v["incidence"]>=.4 and v["pixels"]>=12000])[:6]
        if len(chosen)<2:
            continue
        trial=propose(m,i,chosen,pool,device)
        if trial:
            proposals[i]=trial
    if proposals:
        original=list(m["faces"])
        choose(m,proposals,obs,renderer)
        if any(f.get("originalProgram") for f in m["faces"]):
            trial=ec.verify(m,group,mv.raw_geometry(m),pool,device)
            def support(review,i):
                votes=[r for k,r in review["items"].items() if k.startswith(str(i)+"/") and r["action"]!="blank"]
                return {tag:[r["after"] for r in votes if r["kind"]==tag] for tag in ("window","balcony","material","entry")}
            restored=False
            for i,f in enumerate(m["faces"]):
                if not f.get("originalProgram"):
                    continue
                a,b=support(m["elementReview"],i),support(trial,i)
                if any(x and (len(b[tag])<len(x)*.74 or np.mean(b[tag])+.019<np.mean(x)) for tag,x in a.items()):
                    m["faces"][i]=original[i]
                    restored=True
            m["elementReview"]=ec.verify(m,group,mv.raw_geometry(m),pool,device) if restored else trial


def run(models,views,job,output,workers,report,device="cuda"):
    from . import multiview as mv,survey
    root=store.home()/"multi"/str(job)
    files={p.name:p for p in (root/"profiles").glob("*/*.json")}
    groups=defaultdict(list)
    for v in views:
        if v["pixels"]>=6000:
            groups[v["osm"]].append(v)
    survey_models=dict(models)
    if any(not m.get("ring") for m in models.values()):
        ways=survey.scene(lambda p:(store.ROOT/p).read_bytes(),lambda x:None)
        for k,m in models.items():
            if not m.get("ring") and k in ways:
                survey_models[k]=dict(m,ring=ways[k][0])
    with ThreadPoolExecutor(workers) as pool, closing(va.Silhouettes()) as renderer:
        fields=roof_tiles.prepare(survey_models,root/"sat-reg",pool,report)
        lean=roof_tiles.local_lean(survey_models,fields)
        for index,(k,m) in enumerate(models.items()):
            report("Competing facade partitions "+k,index,len(models))
            cache=output/"partition"/(k+".json")
            if cache.exists():
                models[k]=mv.read(cache)
                continue
            if k in fields:
                m["overhead"]=roof_tiles.measure(survey_models[k],fields[k],lean[k])
            if not m.get("manual") and m.get("family")=="wall-runs" and m.get("use")!="roof" and m.get("train"):
                group=groups[k]
                obs=observations(group,files)
                refine(m,group,obs,pool,renderer,device)
            mv.write(cache,m)


def finish_roofs(models,views,job,output,workers,report,device="cuda"):
    """Keep illumination proposals only when the rendered shell passes all measured skies."""
    from . import multiview as mv
    root=store.home()/"multi"/str(job)
    files={p.name:p for p in (root/"profiles").glob("*/*.json")}
    groups=defaultdict(list)
    for v in views:
        if v["pixels"]>=6000:
            groups[v["osm"]].append(v)
    with ThreadPoolExecutor(workers) as pool, closing(va.Silhouettes()) as renderer:
        for index,(k,m) in enumerate(models.items()):
            report("Checking roof lighting and skylines "+k,index,len(models))
            cache=output/"roof-joints"/(k+".json")
            if cache.exists():
                models[k]=mv.read(cache)
                continue
            if m.get("manual") or m.get("use")=="roof":
                continue
            roof_tiles.roof_light(m)
            if m.get("family")!="wall-runs":
                mv.write(cache,m)
                continue
            breaks=roof_tiles.ridge_options(m)
            obs=observations(groups[k],files)
            choices=[m]
            if breaks:
                choices.append(dict(m,roofBreaks=breaks))
                for side in (0,1):
                    alt=[dict(r,pitch=r["bounds"][side]) for r in breaks]
                    choices.append(dict(m,roofBreaks=alt))
            if len(obs)>=2 and m.get("heightSource")!="OSM" and m.get("train") and not m.get("splitRoof"):
                for dz in (-.58,-.26,.26,.58):
                    choices.append(dict(m,capLift=dz))
                    if breaks:
                        choices.append(dict(m,capLift=dz,roofBreaks=breaks))
            if len(choices)>1:
                if obs:
                    scores=renderer.compare(choices,obs)
                    gain=scores[0]-scores
                    def rank(j):
                        if gain[j].min()<-.01:
                            return -1e5
                        option=choices[j]
                        return float(gain[j].mean())+.18*bool(option.get("roofBreaks"))-.2*abs(option.get("capLift",0))
                    best=max(range(len(choices)),key=rank)
                else:
                    best=1 if breaks else 0
                candidate=choices[best]
                if candidate.get("capLift"):
                    candidate["elementReview"]=ec.verify(candidate,groups[k],mv.raw_geometry(candidate),pool,device)
                    # Re-evaluate the exact edited mesh, including moved openings.
                    final=renderer.compare([candidate],obs)[0]
                    if (final>scores[0]+.01).any():
                        candidate=m
                candidate["roofFit"]=dict(choices=len(choices),cameras=len(obs),
                    angles="estimated from lighting" if candidate.get("roofBreaks") else "unchanged")
                models[k]=candidate
            mv.write(cache,models[k])



def connect_roofs(models,views,job,output,workers,report):
    from . import multiview as mv
    root=store.home()/"multi"/str(job)
    files={p.name:p for p in (root/"profiles").glob("*/*.json")}
    with closing(va.Silhouettes()) as renderer:
        for i,(k,m) in enumerate(models.items()):
            if m.get("manual") or len(m.get("roofBreaks",[]))<2:
                continue
            joined=roof_tiles.join_ridges(m)
            if len(joined)==len(m["roofBreaks"]):
                continue
            report("Checking continuous ridges "+k,i,len(models))
            candidate=dict(m,roofBreaks=joined)
            obs=observations([v for v in views if v["osm"]==k],files)
            if obs:
                old,new=renderer.compare([m,candidate],obs)
                if (new>old+.01).any():
                    continue
            models[k]=candidate
