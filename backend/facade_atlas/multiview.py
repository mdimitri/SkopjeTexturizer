"""Architectural measurements stay local to each camera. Only records cross views."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
import collections
import hashlib
import json
import math
import re
import os
import time

import cv2
import numpy as np
from . import store


def write(path, data):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,allow_nan=False,separators=(",",":")),encoding="utf8")
    for attempt in range(8):
        try:
            tmp.replace(path)
            break
        except PermissionError:
            if attempt==7:raise
            time.sleep(.015*(attempt+1))


def read(path):
    return json.loads(path.read_bytes())


def rows(db,job):
    return list(db.execute("""select f.idx,f.file,s.key,o.osm,o.face,o.label,o.description,s.metadata,
        j.dataset from frames f join jobs j on j.id=f.job join scenes s on s.key=f.result_key
        join observations o on o.key=s.key
        left join decisions d on d.revision=(select max(revision) from decisions
          where dataset=j.dataset and idx=f.idx)
        where f.job=? and coalesce(d.action,'')!='exclude' order by f.idx,o.label""",(job,)))


def tone(a):
    return "#%02x%02x%02x"%tuple(np.clip(a[::-1],0,255).astype(int))


def street_register(img,ok,hor,vert,period,x,y):
    # A ground strip is useful only if a header and repeated upright jambs
    # survive in the same photograph. Shadows and signs alone cannot fill it.
    h=len(ok)
    lo=max(0,h-round(1.75*period))
    hi=h-round(.82*period)
    if hi<=lo:return
    edge=hor[lo:hi,x:y].mean(1)
    if edge.max()<.28:return
    head=lo+int(edge.argmax())
    foot=min(h,head+round(.91*period))
    area=np.s_[head+2:foot,x:y]
    m=ok[area]
    if m.mean()<.42:return
    response=vert[area].mean(0)
    posts=[]
    for j in np.argsort(-response):
        if response[j]<.29:break
        u=float(j/len(response))
        if .09<u<.91 and all(abs(u-v)>.115 for v in posts):posts.append(u)
    if len(posts)<2:return
    cross=hor[area].mean(1)
    a,b=round(len(cross)*.16),round(len(cross)*.46)
    if b<=a:return
    transom=1-(a+int(cross[a:b].argmax()))/len(cross) if cross[a:b].max()>.28 else None
    samples=img[area][m]
    return dict(posts=sorted(posts),transom=transom,frame=tone(np.percentile(samples,22,axis=0)),
                glass=tone(np.percentile(samples,56,axis=0)),quality=float(m.mean()*edge.max()))


def bay_measurements(img,ok,hor,vert,period,sy,sx):
    """Test two repeated spans separated by a continuous structural core."""
    h,w=ok.shape
    valid=ok.sum(0)>1.65*period
    def profile(channel):
        a=channel.sum(0)/np.maximum(1,ok.sum(0))
        return cv2.GaussianBlur((a*valid).reshape(1,-1),(0,1),max(1.,.09*sx)).ravel()
    slab=profile(hor)
    pier=profile(vert)
    if valid.mean()<.27:return
    q=max(.01,float(np.percentile(slab[valid],85)))
    strong=(slab>.62*q)&valid
    if strong.sum()<4*sx:return
    lo,hi=np.percentile(np.flatnonzero(strong),[2,98])
    # Score the inside of both volumes and the shared vertical boundaries.
    # Enumerate asymmetric optical centres because OSM can be displaced.
    edges=np.arange(0,w,max(1,round(.13*sx)))
    columns=edges[(pier[edges]>=np.percentile(pier[valid],63))&valid[edges]]
    if len(columns)<4:return
    outer=[]
    for bound in [lo,hi]:
        x=columns[abs(columns-bound)<1.9*sx]
        if not len(x):return
        outer.append(int(x[np.argmax(pier[x]-.09*abs(x-bound)/sx)]))
    l,r=outer
    if not 7<(r-l)/sx<32:return
    center=(l+r)/2
    inner=columns[abs(columns-center)<(r-l)*.29]
    if len(inner)<2:return
    a,b=np.meshgrid(inner,inner)
    okpair=((b-a)>max((r-l)*.092,1.3*sx))&((b-a)<(r-l)*.37)&(a<center)&(b>center)
    if not okpair.any():return
    a,b=a[okpair],b[okpair]
    score=pier[a]+pier[b]-.7*abs((a+b)*.5-center)/(r-l)
    k=score.argmax()
    a,b=int(a[k]),int(b[k])
    if min(a-l,r-b)<1.75*sx:return
    # Locate horizontal front edges by coherent long-span contrast,
    # then attach colour and enclosure observations to individual ledges.
    spans=[]
    for x,y in [(l,a),(a,b),(b,r)]:
        inset=round((y-x)*.12)
        sl=np.s_[:,x+inset:y-inset]
        m=ok[sl]
        support=m.mean(1)
        signal=hor[sl].mean(1)
        active=support>.56
        if not active.any():return
        col=img[sl][m]
        surface=tone(np.percentile(col,52,axis=0))
        marks=[]
        for j in np.argsort(-signal):
            if signal[j]<.34:break
            if not active[j] or any(abs(j-k)<period*.23 for k in marks):continue
            marks.append(int(j))
        ledges=[]
        for j in sorted(marks):
            u,v=j+round(.05*period),j+round(.29*period)
            p,t=j-round(.44*period),j-round(.07*period)
            if p<0 or v>h:continue
            material=img[sl][u:v][m[u:v]]
            over=img[sl][p:t][m[p:t]]
            if min(len(material),len(over))<sx*sy*.10:continue
            ledges.append(dict(y=(h-j)/sy,support=float(signal[j]),
                panel=tone(np.median(material,axis=0)),above=tone(np.median(over,axis=0)),
                contrast=float(np.mean(material)-np.mean(over)),
                mullions=round(float(vert[sl][p:t].mean()),3)))
        spans.append(dict(left=x/w,right=y/w,material=surface,ledges=ledges,street=street_register(img,ok,hor,vert,period,x,y)))
    return dict(spans=spans,center=center/w,span=(r-l)/w,core=(b-a)/(r-l),
                confidence=float(min(1.,min(len(spans[i]["ledges"]) for i in [0,2])/10)))


def extract(r):
    from . import registration
    wall=json.loads(r["description"])
    m=json.loads(r["metadata"])
    cam=m["camera"]
    outline=m["buildings"][r["osm"]]["footprint"]
    eye,alt,dist=registration.project(dict(wall=wall,camera=cam,footprint=outline))
    rec=dict(idx=r["idx"],label=r["label"],osm=r["osm"],face=r["face"],scene=r["key"],
             camera=cam,eye=eye,distance=dist,height=wall["height"],width=wall["width"],
             source=wall["height_source"],incidence=wall["incidence"],coverage=wall["coverage"],
             pixels=wall["pixels"],ring=outline)
    if min(wall["width"],wall["height"])<5 or dist<3 or wall["incidence"]<.26 or wall["pixels"]<6000:
        return dict(rec,skip="Insufficient projected support")
    with closing(store.connect()) as db:
        pair=db.execute("select crop,valid from observations where key=? and label=?",(r["key"],r["label"])).fetchone()
    img,mask=[cv2.imdecode(np.frombuffer(x,np.uint8),-1) for x in pair]
    v=mask>0
    h,w=v.shape
    sy=h/wall["height"]
    sx=w/wall["width"]
    gray=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY).astype(np.float32)
    if min(sx,sy)<4 or min(h,w)<24:return dict(rec,skip="Too coarse")
    # Vertical change across slab edges. Suppress mask boundaries and require
    # periodically recurring peaks with overlapping visible areas.
    a=max(1,round(.09*sy))
    b=max(1,round(.10*sx))
    ok=cv2.erode(v.astype("uint8"),np.ones((2*a+1,2*b+1),np.uint8))>0
    def changes(axis,radius):
        blur=cv2.GaussianBlur(gray,(0,0),max(.5,radius*.35))
        x,y=np.roll(blur,radius,axis),np.roll(blur,-radius,axis)
        z=np.minimum(1,abs(x-y)/(15+.17*(x+y)*.5))*ok
        return z
    hor,vert=changes(0,a),changes(1,b)
    # Detect repeat period from normalized correlation of independent strips.
    def strips(x):
        return cv2.resize(x.astype("float32"),(min(48,w),h),interpolation=cv2.INTER_AREA)
    valid=strips(ok)>.75
    f=strips(hor)
    f=(f-cv2.GaussianBlur(f,(1,0),.38*sy))*valid
    periods=np.arange(round(2.24*sy),round(4.16*sy))
    corr=[]
    for p in periods:
        z=valid[p:]&valid[:-p]
        left,right=f[p:]*z,f[:-p]*z
        corr.append(float((left*right).sum()/max(.01,np.sqrt((left**2).sum()*(right**2).sum()))))
    period=int(periods[np.argmax(corr)])
    if max(corr)<.075:return dict(rec,skip="No reliable repetition",correlation=max(corr))
    # Infer a roof bound per vertical strip. Avoid isolated pole and foliage spikes.
    good=v.sum(0)>period*1.6
    if good.sum()<1.75*sx:return dict(rec,skip="Fragment")
    tops=v.argmax(0)[good]
    top=float((h-np.percentile(tops,18))/sy)
    # Physical line intervals, with support and independent material samples.
    n=min(w,64)
    bands=np.array_split(np.arange(w),n)
    records=[]
    for xs in bands:
        msk=ok[:,xs]
        if msk.sum()<period*len(xs)*1.5:continue
        row=(hor[:,xs].sum(1)/np.maximum(1,msk.sum(1)))
        use=msk.mean(1)>.55
        if not use.any():continue
        phase=np.exp(2j*np.pi*(h-np.arange(h))/period)
        signal=(row[use]-np.mean(row[use]))@phase[use]
        material=img[:,xs][msk]
        records.append(dict(x=float(xs.mean()/w),vertical=float(vert[:,xs][msk].mean()),
            rhythm=float(abs(signal)/max(1,use.sum())),contrast=float(row[use].std()) if use.any() else 0.,
            edge=float(row[use].mean()) if use.any() else 0.,color=tone(np.median(material,axis=0)),
            support=float(use.mean())))
    if not records:return dict(rec,skip="No measured bays")
    # Long horizontal lines are per-camera landmarks, not a resampled facade texture.
    line=hor.sum(1)/np.maximum(1,ok.sum(1))
    line[ok.sum(1)<2.4*sx]=0
    peaks=[]
    for j in np.argsort(-line):
        if line[j]<.29:break
        if all(abs(j-y)>.18*period for y in peaks):peaks.append(int(j))
    # Detect storey-specific changes and local colours along each horizontal ledge.
    slabs=[]
    for j in sorted(peaks):
        if j<.3*period or j+.18*period>=h:continue
        def panel(l,r):
            area=np.s_[l:r,:]
            values=img[area][ok[area]]
            return tone(np.median(values,axis=0)) if len(values) else None
        slabs.append(dict(y=(h-j)/sy,support=float(line[j]),
            below=panel(j+1,j+round(.16*period)),above=panel(j-round(.18*period),j)))
    return dict(rec,pitch=period/sy,correlation=max(corr),top=top,cropped=bool(np.mean(tops<3)>.15),
                strips=records,lines=slabs,bays=bay_measurements(img,ok,hor,vert,period,sy,sx))


def evidence(job,root,workers,report):
    with closing(store.connect()) as db:items=rows(db,job)
    cv2.setNumThreads(1)
    rev=hashlib.sha256(Path(__file__).read_bytes().split(b"def evidence(")[0]).hexdigest()[:12]
    def measured(r):
        path=root/"observations"/rev/f"{r['idx']}-{r['key']}-{r['label']}.json"
        if path.exists():return read(path)
        result=extract(r)
        write(path,result)
        return result
    views=[]
    with ThreadPoolExecutor(workers) as pool:
        for i,v in enumerate(pool.map(measured,items),1):
            views.append(v)
            if i%5==0 or i==len(items):report("Measuring individual photographs",i,len(items))
    return views

def weighted(items):
    values=sorted(items)
    half=sum(w for _,w in values)*.5
    for x,w in values:
        half-=w
        if half<=0:return float(x)
    return float(values[-1][0])


def quality(v):
    return float(v["incidence"]**1.5*min(1,v["coverage"]*2.7)*min(1,max(.15,(v["pitch"]-2.2)*3))*min(1,v["correlation"]*3)*
                 min(1,math.sqrt(v["pixels"]/50000))*(.4+.6*v["bays"]["confidence"]))


def distinct(views):
    # One vote per wall per physical standpoint, regardless of recrops or headings.
    selected=[]
    for v in sorted(views,key=quality,reverse=True):
        if any(v["face"]==a["face"] and math.hypot(*(v["camera"][k]-a["camera"][k] for k in ("x","z")))<2
               for a in selected):continue
        selected.append(v)
    return selected


def descriptor(ring):
    a=np.asarray(ring)
    edges=np.roll(a,-1,axis=0)-a
    widths=np.linalg.norm(edges,axis=1)
    if len(a)!=4 or min(widths)<8 or max(widths)>1.65*min(widths):return
    if np.max(abs((edges*np.roll(edges,-1,axis=0)).sum(1)/widths/np.roll(widths,-1)))>.18:return
    return dict(center=a.mean(0).tolist(),widths=widths.tolist(),angle=math.atan2(edges[0,1],edges[0,0]))


def peers(profiles,osm):
    p=profiles[osm]
    result=[]
    for other,d in profiles.items():
        if other==osm:continue
        distance=math.dist(d["center"],p["center"])
        if distance>450:continue
        # Cyclic and reflected footprint matching. Use world orientation to break ties.
        costs=[]
        for flip in (1,-1):
            for shift in range(4):
                order=[(shift+flip*i)%4 for i in range(4)]
                delta=np.log(np.array(d["widths"])[order]/p["widths"])
                heading=d["angle"]+shift*np.pi/2-p["angle"]
                costs.append((float(abs(delta).mean()+.04*(1-math.cos(heading))+.01*(flip<0)),order))
        error,order=min(costs)
        if error>.2:continue
        result.append(dict(osm=other,metres=round(distance,1),order=order,
                           similarity=round(math.exp(-distance/240-4*error),3)))
    return sorted(result,key=lambda r:-r["similarity"])[:6]


def solve_grid(views,widths):
    """Score physical hypotheses per view. Repeated bays are matched in order with gaps."""
    import torch
    # Compare level and stepped tops on both pairs of opposite elevations.
    counts=[v["top"]/v["pitch"] for v in views]
    anchor=weighted([(x,quality(v)) for x,v in zip(counts,views)])
    trials=[[n,p/100,step,base/100] for n in range(max(4,round(anchor)-3),round(anchor)+5)
            for p in range(255,341,3) for step in (-1,0,1) for base in (1,18,35)]
    batch=torch.tensor(trials,dtype=torch.float32,device="cuda")
    n,p,step,base=batch.T
    weights=torch.tensor([quality(v) for v in views],device="cuda")
    scores=[]
    for v in views:
        levels=n-torch.relu(step if v["face"]%2 else -step)
        # Local geometry scale can drift with wall position. Bound its correction.
        scale=(p/v["pitch"]).clamp(.85,1.15)
        high=(levels+base+.14)*p
        gap=(high-v["top"]*scale)/p
        sky=torch.relu(-gap) if v["cropped"] else gap.abs()
        lines=[l["y"] for l in v["lines"]]
        if lines:
            y=torch.tensor(lines,device="cuda")[:,None]*scale/p
            residual=(y-base-(y-base).round()).abs()
            match=torch.minimum(residual,(residual-.34).abs()).mean(0)
        else:match=.15
        scores.append(sky.clamp(max=1.6)+.28*gap.abs().clamp(max=1.2)+
                      1.65*(p/v["pitch"]-1).abs()+1.1*match)
    errors=torch.stack(scores)
    losses=(errors*weights[:,None]).sum(0)/weights.sum()+.045*step.abs()+.22*(p-2.9).abs()
    order=losses.argsort().cpu().tolist()
    ranked=[]
    for i in order:
        num,pitch,step,base=trials[i]
        if any((num,step)==(r["levels"],r["step"]) for r in ranked):continue
        ranked.append(dict(levels=num,pitch=pitch,step=step,base=base,error=float(losses[i]),
            residuals=[round(x,4) for x in errors[:,i].tolist()]))
        if len(ranked)==4:break
    return ranked


def observed_face(views):
    w=[quality(v) for v in views]
    def med(key):
        return weighted([(v["bays"][key],q) for v,q in zip(views,w)])
    span,core=med("span"),med("core")
    aligned=[v for v in views if abs(v["bays"]["core"]-core)<.115 and abs(v["bays"]["span"]-span)<.21]
    # Per-view attributes remain distinct. A discrete best-supported observation
    # supplies material for each panel; never average colour across photographs.
    material=aligned[0]["bays"]["spans"][1]["material"]
    rgb=bytes.fromhex(material[1:])
    brick=rgb[0]>rgb[1]*1.17
    return dict(span=span,core=core,brick=brick,source="corroborated" if len(aligned)>1 else "single",
                views=[v["idx"] for v in aligned],confidence=round(sum(quality(v) for v in aligned),3))


def register_levels(v,levels):
    # Fractional phase of high-contrast fascia tops; ambiguity is retained as gaps.
    bins=np.linspace(-.19,.25,23)
    best=[]
    for offset in bins:
        matches={}
        for i in [0,2]:
            for l in v["bays"]["spans"][i]["ledges"]:
                y=l["y"]/v["pitch"]-.34-offset
                floor=round(y)
                if not 1<=floor<levels or abs(y-floor)>.18:continue
                q=l["support"]+float(np.clip(l["contrast"]/100,-.4,.4))-abs(y-floor)
                if q>matches.get((i,floor),(-1,None))[0]:matches[i,floor]=(q,l)
        best.append((sum(x[0] for x in matches.values()),offset,matches))
    return max(best,key=lambda item:item[0])


def complete_face(face,views,levels):
    observations=collections.defaultdict(list)
    for v in views:
        if v["idx"] not in face["views"]:continue
        _,offset,matches=register_levels(v,levels)
        for (i,floor),(q,l) in matches.items():
            observations[f"{i}-{floor}"].append((quality(v)*q,v["idx"],l,offset))
    panels={}
    for key,proposals in observations.items():
        q,idx,l,offset=max(proposals,key=lambda x:x[0])
        if q<.08:continue
        panels[key]=dict(photo=idx,material=l["panel"],above=l["above"],contrast=l["contrast"],
                         enclosed=l["mullions"]>.39 and l["contrast"]<32,
                         views=[x[1] for x in proposals],phase=round(float(offset),3))
    street={}
    for i in [0,2]:
        candidates=[]
        for v in views:
            if v["idx"] not in face["views"]:continue
            base=v["bays"]["spans"][i]["street"]
            if base:candidates.append((base["quality"]*quality(v),v["idx"],base))
        if candidates:
            q,photo,base=max(candidates,key=lambda t:t[0])
            if q>.08:street[str(i)]=dict(base,photo=photo)
    return dict(face,levels=levels,panels=panels,street=street)


def align_faces(views):
    """Align rotated start indices of independently corrected CCW outlines.
    Reject inconsistent normals, topology changes and ambiguous associations.
    """
    groups=collections.defaultdict(list)
    for v in views:
        if v.get("bays"):groups[v["osm"]].append(v)
    for group in groups.values():
        reference=np.array(max(group,key=quality)["ring"])
        if len(reference)!=4:continue
        for v in group:
            a=np.array(v["ring"])
            if len(a)!=len(reference):
                v.update(skip="Different footprint topology",bays=None)
                continue
            u=a-a.mean(0)
            target=reference-reference.mean(0)
            # Existing per-camera corrections can independently change metric scale.
            size=np.linalg.norm(u)
            if size<1.e-6:
                v.update(skip="Degenerate footprint",bays=None)
                continue
            u*=np.linalg.norm(target)/size
            costs=[np.linalg.norm(np.roll(u,-j,axis=0)-target,axis=1).mean() for j in range(len(a))]
            j=int(np.argmin(costs))
            if costs[j]>.24*np.linalg.norm(target,axis=1).mean() or sorted(costs)[1]<costs[j]*1.3:
                v.update(skip="Ambiguous physical wall",bays=None)
                continue
            v["originalFace"]=v["face"]
            v["face"]=(v["face"]-j)%len(a)
            v["ring"]=np.roll(a,-j,axis=0).tolist()


def patches(p,settings):
    """Explicit draft constraints. Never replace immutable observations."""
    if not settings:return
    g=p["grid"]
    delta=settings.get("levels",g["levels"])-g["levels"]
    g["levels"]+=delta
    g["pitch"]=settings.get("pitch",g["pitch"])
    for f in p["faces"]:f["levels"]+=delta
    for key,edit in settings.get("faces",{}).items():
        f=p["faces"][int(key)]
        f.update(edit,manual=True)
    p["manual"]=settings


def paired_support(v):
    """Repeated bright front edges below dark recesses on both sides.
    Rhythmic glazing alone is insufficient to infer stacked loggias.
    """
    for index in (0,2):
        marks=v["bays"]["spans"][index]["ledges"]
        qualified=[l["y"] for l in marks if l["support"]>.46 and l["contrast"]>32]
        if len(qualified)<3 or max(qualified)-min(qualified)<1.5*v["pitch"]:return False
    return True


def fit_buildings(views,report,cache=None,validate=False):
    groups=collections.defaultdict(list)
    for v in views:
        if v.get("bays") and quality(v)>.045 and v["bays"]["confidence"]>.25:
            groups[v["osm"]].append(v)
    profiles={}
    for osm,group in groups.items():
        if not re.fullmatch(r"osm_[0-9]+",osm):continue
        selected=distinct(group)
        desc=descriptor(selected[0]["ring"])
        if not desc or len(selected)<2 or max(map(quality,selected))<.2:continue
        # Hold out an independent physical camera, including its other wall labels.
        test=[]
        if validate and len(selected)>=5:
            check=next((v for v in selected[1:] if quality(v)>.2 and
                sum(a["face"]==v["face"] for a in selected)>=3),None)
            if check:
                test=[v for v in selected if math.hypot(*(v["camera"][k]-check["camera"][k] for k in ("x","z")))<2]
        train=[v for v in selected if v not in test]
        if not any(paired_support(v) for v in train):continue
        reference=max(train,key=quality)
        desc=descriptor(reference["ring"])
        if not desc:continue
        token=hashlib.sha256(Path(__file__).read_bytes()+json.dumps([(v["scene"],v["label"]) for v in train]).encode()).hexdigest()
        path=cache/(token+".json") if cache else None
        if path and path.is_file():scores=read(path)
        else:
            scores=solve_grid(train,desc["widths"])
            if path:write(path,scores)
        observed={}
        for i in range(4):
            support=[v for v in train if v["face"]==i and quality(v)>.105]
            if support:observed[i]=observed_face(support)
        if not observed:continue
        profiles[osm]=dict(desc,osm=osm,observed=observed,grid=scores[0],alternatives=scores[1:],
            train=[(v["idx"],v["face"]) for v in train],holdout=[(v["idx"],v["face"]) for v in test])
        report("RTX floor grid and roof alternatives",len(profiles),len(groups))
    for osm,p in profiles.items():
        p["neighbors"]=peers(profiles,osm)
        p["faces"]=[]
        for i in range(4):
            found=p["observed"].get(i)
            options=[]
            for neighbor in p["neighbors"]:
                d=profiles[neighbor["osm"]]
                if abs(p["grid"]["pitch"]-d["grid"]["pitch"])>.45:continue
                donor=d["observed"].get(neighbor["order"][i])
                if donor:
                    options.append((neighbor["similarity"]*min(1,donor["confidence"]),
                                    dict(donor,source="neighbor",donor=d["osm"],views=[])))
            opposite=p["observed"].get((i+2)%4)
            if opposite:options.append((.33,dict(opposite,source="opposite",views=[])))
            if not found:
                found=max(options,key=lambda x:x[0])[1] if options else dict(span=.65,core=.2,brick=False,
                         views=[],source="unknown",confidence=0)
            g=p["grid"]
            levels=g["levels"]-max(0,g["step"] if i%2 else -g["step"])
            f=complete_face(found,[v for v in groups[osm] if v["face"]==i and (v["idx"],i) in p["train"]],levels)
            p["faces"].append(f)
    for index,(osm,p) in enumerate(profiles.items(),1):
        report("RTX footprint and shared bay registration",index,len(profiles))
        fit_pose(p,groups[osm])
    return profiles


def geometry(model,lod=0):
    from .element_check import apply
    boxes=apply(model,raw_geometry(model,lod))
    if model.get("edgeCorrection") and not model.get("manual") and not model.get("alternative"):
        from .connected_roof import adjust_edge
        boxes=adjust_edge(model,boxes)
    if model.get("connected") and not model.get("manual") and not model.get("alternative"):
        from .connected_roof import assemble
        boxes=assemble(model,boxes,lod)
    if model.get("volumes") and not model.get("manual") and not model.get("alternative"):
        from .volumes import assemble as volume_geometry
        boxes=volume_geometry(model,boxes,lod)
    if model.get("volumeFinish") and not model.get("manual") and not model.get("alternative"):
        from .volumes import tint
        boxes=tint(model,boxes)
    if model.get("surfaceRefit") and not model.get("manual") and not model.get("alternative"):
        from .surface_refit import assemble
        boxes=assemble(model,boxes,lod)
    return boxes


def raw_geometry(model,lod=0):
    """One local, Y-up shell with recessed facade modules in metres."""
    if model.get("family")=="wall-runs":
        from .wall_runs import geometry as walls
        return walls(model,lod)
    if model.get("family")=="apartment-slab":
        from .block_context import geometry as slab
        return slab(model,lod)
    width,depth=[(model["widths"][j]+model["widths"][j+2])*.5 for j in range(2)]
    g=model["grid"]
    pitch=g["pitch"]
    base=g["base"]*pitch
    levels=g["levels"]
    roof=base+pitch*levels
    faces=model["faces"]
    boxes=[]
    concrete="#b4a898";warm="#c6b89f";light="#e1dfd5";dark="#413f3a";glass="#505251";brick="#a75b46"
    def put(x,y,z,w,h,d,c,tag="structure"):
        if min(w,h,d)<.002:return
        boxes.append([*(round(float(a),4) for a in (x,y,z,w,h,d)),c,tag,side])
    side=-1
    # Inset rear wall behind every loggia, with a continuous central envelope.
    setback=min(3.9,min(width,depth)*.148)
    inner=roof-max(0,abs(g["step"]))*pitch
    put(0,inner/2,0,width-2*setback,inner,depth-2*setback,concrete)
    put(0,inner+.06,0,width-2*setback+.08,.12,depth-2*setback+.08,"#787571","roof")
    # Close the raised portion between opposite stepped wings.
    if roof>inner:
        long_axis=g["step"]>0
        cap=min(faces[i]["span"] for i in ([0,2] if long_axis else [1,3]))
        cw=min(width*cap,width-2*setback) if long_axis else width-2*setback
        cd=depth-2*setback if long_axis else min(depth*cap,depth-2*setback)
        put(0,(inner+roof)/2,0,cw,roof-inner,cd,concrete,"roof")
        put(0,roof+.1,0,cw+.16,.20,cd+.16,"#716e69","roof")
    for side,f in enumerate(faces):
        length,across=(width,depth) if side%2==0 else (depth,width)
        z0=across/2
        def block(x,y,z,w,h,d,c,tag="structure"):
            z+=z0
            if side==0:put(x,y,z,w,h,d,c,tag)
            elif side==1:put(z,y,-x,d,h,w,c,tag)
            elif side==2:put(-x,y,-z,w,h,d,c,tag)
            else:put(-z,y,x,d,h,w,c,tag)
        span=min(length-2*setback-.1,length*min(.84,max(.42,f["span"])))
        core=span*f["core"]
        n=f["levels"]
        high=n*pitch+base
        landing=base+pitch
        if f["source"]=="unknown" and not f.get("manual"):continue
        recess=min(f.get("recess",1.7),setback-.55)
        concrete=f.get("paint","#b4a898")
        color=brick if f["brick"] else f.get("panelPaint",concrete)
        bay=(span-core)*.5
        # The outer piers and mid core continue past the last slabs.
        block(0,high*.5,-setback+.16,span,high,.34,concrete)
        block(0,high*.5,-(setback+recess)/2,span,high,setback-recess,"#595452")
        block(0,high*.5,-setback*.5-.04,core,high,setback-.04,color)
        for sign in (-1,1):
            for edge in (core/2,span/2):
                block(sign*edge,high*.5+.42,-setback*.5+.13,.23,high+.84,setback+.41,warm,"pier")
            # Face the tall side returns with panel joints and a narrow inner reveal.
            block(sign*(span*.5+.119),high*.5,-setback+.35,.065,high,.67,"#83675b","return")
            for j in range(1,n):
                block(sign*(span*.5+.165),j*pitch+base+pitch*.53,-setback+.35,
                      .05,.84,.53,glass,"return")
            # Visible side returns at the ends of each projecting wing.
            for k in range(1,n):
                block(sign*(span*.5+.103),k*pitch+base,-setback*.5,.02,.046,setback,"#887d70","joint")
        block(0,high+.09,-setback*.5,span+.27,.18,setback+.32,"#80796e","roof")
        block(0,high+.27,-.015,span,.34,.14,warm,"roof")
        block(0,high+.48,-.01,span+.25,.08,.23,dark,"roof")
        def glazing(x,y,z,w,h,panes,tag="window"):
            block(x,y,z,w,h,.10,glass if tag!="shop" else "#334353",tag)
            if lod:return
            for j in range(panes+1):
                block(x+w*(j/panes-.5),y,z+.07,.057,h+.07,.085,light,"frame")
            for j in [-1,1]:
                block(x,y+j*h*.5,z+.07,w+.08,.07,.095,light,"frame")
            block(x,y-h*.5-.08,z+.065,w+.17,.115,.26,concrete,"sill")
        # No claim of observed tenant or exact use. Ground completion is separately tagged.
        for sign in (-1,1):
            x=sign*(core+bay)/2
            shop=f.get("street",{}).get("0" if sign<0 else "2")
            sill=-recess+.12
            if shop:
                block(x,landing*.46,sill,bay-.25,landing*.84,.12,shop["glass"],"shop")
                for u in [0,*shop["posts"],1]:
                    block(x+(u-.5)*(bay-.25),landing*.46,sill+.11,.12,landing*.84,.14,shop["frame"],"shop")
                if shop["transom"]:
                    block(x,landing*(.04+shop["transom"]*.84),sill+.12,bay-.25,.12,.17,shop["frame"],"shop")
            else:
                block(x,landing*.46,sill,bay-.18,landing*.90,.17,concrete,"podium")
                glazing(x,landing*.55,sill+.16,bay*.65,landing*.47,3,"shop")
            block(x,landing-.3,-.24,bay-.12,.46,.32,dark,"canopy")
            for dx in (-.38,.38):
                block(x+dx*bay,landing*.46,-.28,.22,landing*.92,.37,concrete,"column")
        if not f.get("street"):
            glazing(0,landing*.44,-.02,min(2.35,core*.78),landing*.85,2,"entry")
        else:
            glazing(0,landing*.64,-.02,core*.68,landing*.27,2,"entry")
        block(0,landing*.92,.36,core,.16,1.08,"#756f66","canopy")
        # Repeated stair towers continue above the adjacent balcony coping.
        if core>3.1:
            block(0,high+.54,-setback*.48,core*.78,1.08,setback*.87,concrete,"roof")
            block(0,high+1.12,-setback*.48,core*.86,.13,setback*.94,"#68635d","roof")
            for sign in (-1,1):
                block(sign*core*.25,high+.57,-.09,.5,.38,.16,dark,"roof")
        for floor in range(1,n):
            y=base+pitch*floor
            # Repeated stair light flanked by narrower recessed service strips.
            wide=core>3.6 and not f["brick"]
            win=min(core*.55,2.38 if wide else 1.14)
            glazing(0,y+.54*pitch,.02,win,.48*pitch,3 if wide else 1)
            if wide:
                for sign in [-1,1]:
                    block(sign*core*.39,y+pitch*.5,.012,core*.16,pitch-.035,.115,"#544e44","reveal")
                    block(sign*core*.39,y+pitch*.28,.08,core*.16,.86,.09,"#805246","panel")
                    block(sign*core*.30,y+pitch*.5,.27,.15,pitch,.62,warm,"pier")
                    block(sign*core*.39,y+pitch*.63,.11,core*.15,.74,.07,"#252c30","reveal")
            if not lod:block(0,y,-.023,core-.13,.055,.16,"#83756c","joint")
            for i,sign in [(0,-1),(2,1)]:
                x=sign*(core+bay)/2
                panel=f["panels"].get(f"{i}-{floor}")
                finish=light
                if panel:
                    rgb=bytes.fromhex(panel["material"][1:])
                    if min(rgb)>122 or max(rgb)-min(rgb)>28:finish=panel["material"]
                block(x,y,-setback/2+.065,bay,.155,setback+.25,concrete,"slab")
                block(x,y-.07,.165,bay,.075,.08,"#675e54","slab")
                rear=-recess+.09
                enclosed=bool(panel and panel["enclosed"])
                block(x,y+pitch-.19,rear,bay-.12,.27,.25,"#504942","soffit")
                glazing(x if enclosed else x-sign*.13*bay,y+pitch*.59,
                        -.1 if enclosed else rear,bay*(.94 if enclosed else .55),pitch*.63,
                        max(2,round(bay/(1.1 if enclosed else 1.6))))
                if not enclosed:
                    block(x+sign*.32*bay,y+pitch*.5,rear-.025,bay*.32,pitch-.18,.105,
                          (brick if not panel or panel["above"][1:3]>panel["above"][3:5] else "#948b77"),"panel")
                block(x,y+.49,.025,bay-.18,.86,.16,finish,"parapet")
                if not enclosed:
                    block(x,y+pitch-.26,-.64,bay-.19,.28,1.24,"#514a44","soffit")
                    block(x,y+pitch*.72,rear+.182,bay*.94,.11,.21,"#a79a87","lintel")
                    if panel and panel["contrast"]>28:
                        # Recessed sun protection. Its observed hue stays local to this floor.
                        block(x,y+pitch*.81,-.13,bay-.31,.51,.06,panel["above"],"shade")
                block(x,y+.96,.04,bay-.17,.057,.15,dark,"rail")
                if panel and not enclosed and panel["contrast"]>63:
                    block(x,y+pitch-.24,-.35,bay-.24,.26,1.08,panel["material"],"awning")
                if not lod:
                    for j in range(1,max(2,round(bay/1.45))):
                        block(x+bay*(j/round(bay/1.45)-.5),y+.49,.111,.022,.78,.02,"#8b8981","panel")
                    for dx in [-.46,0,.46]:
                        block(x+dx*bay,y+.99,.038,.042,.21,.045,dark,"rail")
                    block(x,y+1.09,.04,bay-.16,.045,.055,dark,"rail")
    return boxes


def fit_pose(model,views):
    """Project independent bay boundaries and repeat intervals back to each view.
    Unknown camera offsets remain nuisance residuals rather than shared features.
    """
    import torch
    from scipy.stats import qmc
    train=[v for v in views if (v["idx"],v["face"]) in model["train"]]
    hold=[v for v in views if (v["idx"],v["face"]) in model["holdout"]]
    if not train:return
    q=qmc.Halton(7,scramble=False).random(4096)[1:]*2-1
    moves=torch.tensor(np.vstack([np.zeros(7),q]),device="cuda",dtype=torch.float32)
    dx,dz,yaw,sx,sz,wide,short=moves.T
    cx,cz=model["center"]
    theta=model["angle"]+yaw*.064
    x=cx+dx*3.2
    z=cz+dz*3.2
    width,depth=model["widths"][:2]
    w=width*(1+sx*.15)
    d=depth*(1+sz*.15)
    def residual(v):
        face=v["face"]
        a=np.array(v["ring"][face])
        tangent=(np.array(v["ring"][(face+1)%4])-a)/v["width"]
        cam=np.array([v["camera"]["x"],v["camera"]["z"]])
        direction=theta+face*math.pi/2
        u,t=torch.cos(direction),torch.sin(direction)
        length,across,adjust=(d,w,short) if face%2 else (w,d,wide)
        factor=(model["faces"][face]["span"]*(1+.19*adjust)).clamp(.42,.84)
        setback=(torch.minimum(w,d)*.148).clamp(max=3.9)
        factor=torch.minimum(factor,1-(2*setback+.1)/length)
        # Camera ray intersection against the independently rectified wall plane.
        costs=[]
        for side in (-.5,0,.5):
            rx=x+t*across*.5+side*u*length*factor-cam[0]
            rz=z-u*across*.5+side*t*length*factor-cam[1]
            distance=(rz*tangent[0]-rx*tangent[1]).clamp(min=1.)
            scale=v["distance"]/distance
            pred=v["eye"]+scale*(rx*tangent[0]+rz*tangent[1])
            target=v["width"]*(v["bays"]["center"]+side*v["bays"]["span"])
            costs.append((pred-target).abs().clamp(max=4.))
            if not side:repeat=(model["grid"]["pitch"]*scale-v["pitch"]).abs()
        return sum(costs)/3+2*repeat.clamp(max=1.)
    weights=torch.tensor([quality(v) for v in train],device="cuda")
    errors=torch.stack([residual(v) for v in train])
    mean=(errors*weights[:,None]).sum(0)/weights.sum()
    loss=mean+.28*moves.square().mean(1)+.14*yaw.abs()
    i=int(loss.argmin())
    if mean[i]>mean[0]-.06:i=0
    model["pose"]=dict(before=float(mean[0]),after=float(mean[i]),trial=i,
        holdout=[dict(idx=v["idx"],face=v["face"],before=float(e[0]),after=float(e[i]))
                 for v in hold for e in [residual(v)]])
    model["alternativesPose"]=[dict(error=round(float(mean[k]),4),angle=float(theta[k]),center=[float(x[k]),float(z[k])],
        width=float(w[k]),depth=float(d[k])) for k in loss.topk(3,largest=False).indices.tolist()]
    model.update(center=[float(x[i]),float(z[i])],angle=float(theta[i]),
                 widths=[float(w[i]),float(d[i])]*2)
    for j,f in enumerate(model["faces"]):
        f["span"]*=1+.19*float((short if j%2 else wide)[i])


def run(job):
    from . import tower_asset
    from .multi_api import fingerprint
    root=store.home()/"multi"/str(job)
    device="starting CUDA"
    def report(stage,done,total,state="running"):
        print(stage,done,total,flush=True)
        write(root/"status.json",dict(pid=os.getpid(),stage=stage,done=done,total=total,state=state,
                                      device=device,updated=time.time()))
        if state=="running" and (root/"pause").exists():raise InterruptedError
    try:
        report("Starting",0,1)
        import torch
        if not torch.cuda.is_available():raise RuntimeError("CUDA unavailable")
        device=torch.cuda.get_device_name()
        version=fingerprint(job)
        output=root/version
        workers=min(6,os.cpu_count() or 2)
        views=evidence(job,root,workers,report)
        raw_views=views
        views=[dict(v) for v in views]
        align_faces(views)
        controls=read(root/"constraints.json") if (root/"constraints.json").exists() else {}
        usable=views
        write(output/"inventory.json",[dict(idx=v["idx"],label=v["label"],osm=v["osm"],face=v["face"],
            status=v.get("skip","measured" if v.get("bays") else "no paired bays")) for v in views])
        if (output/"solution.json").is_file():models=read(output/"solution.json")
        else:
            report("Matching buildings and viewpoints",0,1)
            validation=fit_buildings(usable,report,root/"solves",validate=True)
            write(output/"validation.json",validation)
            report("Refitting with all independent cameras",0,1)
            models=fit_buildings(usable,report,root/"solves")
            from . import block_context
            models.update(block_context.solve(job,raw_views,models,report,output))
            from . import wall_runs
            models.update(wall_runs.solve(job,raw_views,models,report,output,workers))
            for osm,p in models.items():
                p["validation"]=validation.get(osm,{}).get("pose",{})
                patches(p,controls.get(osm))
            from . import element_check
            element_check.run(models,raw_views,job,output,workers,report)
            from . import vertical_assembly
            vertical_assembly.run(models,raw_views,job,output,workers,report)
            from . import wall_partition
            wall_partition.run(models,raw_views,job,output,workers,report)
            wall_partition.finish_roofs(models,raw_views,job,output,workers,report)
            wall_partition.connect_roofs(models,raw_views,job,output,workers,report)
            from . import connected_roof
            connected_roof.run(models,raw_views,job,output,workers,report)
            from . import volumes
            volumes.run(models,raw_views,job,output,workers,report)
            write(output/"solution.json",models)
        meta={}
        for i,(osm,p) in enumerate(models.items()):
            report("Exporting "+osm,i,len(models))
            path=output/(osm+".json")
            if not path.exists():
                boxes=geometry(p)
                proxy=[b for b in boxes if b[7] in ("structure","roofMesh")]
                assets=[]
                for name,blocks in [("LOD0",boxes),("LOD1",geometry(p,1)),("collision",proxy)]:
                    assets.append(tower_asset.export(output/f"{osm}-{name}.glb",blocks))
                write(path,dict(p,boxes=boxes,assets=assets))
            meta[osm]=dict(support=p.get("support"),blindDonor=p.get("blindDonor"),levels=p["grid"]["levels"],pitch=p["grid"]["pitch"],
                           views=len(p["train"]),holdout=p["validation"].get("holdout",[]))
        if fingerprint(job)!=version:raise RuntimeError("Survey changed during solve. Resume to refresh.")
        write(root/"current.json",dict(version=version,models=meta,total=len(views),device=device))
        report("Review ready",len(models),len(models),"complete")
    except InterruptedError:
        report("Paused at checkpoint",0,0,"paused")
    except Exception as exc:
        report(str(exc),0,0,"failed")
        raise


if __name__=="__main__":
    import sys
    run(int(sys.argv[1]))
