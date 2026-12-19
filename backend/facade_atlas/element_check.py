"""Camera-local checks against actual exported element positions, with censored votes."""
from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import math
import cv2
import numpy as np
from . import store


def evidence(v):
    with closing(store.connect()) as db:
        pair=db.execute("select crop,valid from observations where key=? and label=?",(v["scene"],v["label"])).fetchone()
    image,valid=[cv2.imdecode(np.frombuffer(x,np.uint8),-1) for x in pair]
    lum=cv2.cvtColor(image,cv2.COLOR_BGR2GRAY).astype(np.float32)
    lab=cv2.cvtColor(image,cv2.COLOR_BGR2LAB).astype(np.float32)
    mask=cv2.erode((valid>0).astype(np.uint8),np.ones((5,5),np.uint8))
    def edges(dx,dy):
        d=np.abs(cv2.Sobel(lum,cv2.CV_32F,dx,dy))/8.
        return cv2.dilate(np.clip(d/25,0,1)*mask,np.ones((3,3),np.uint8))
    return v,np.stack([mask,edges(1,0),edges(0,1),lum/255,lab[:,:,1]/128,lab[:,:,2]/128])


def kind(b):
    tag=b[7]
    if tag in ("window","glazing"):
        return "window"
    if tag in ("entry","shop") and b[4]>1.45:
        return "entry"
    if tag in ("slab","balcony") and b[4]<.38 and max(b[3],b[5])>1.3:
        return "balcony"
    if tag in ("band","wall","panel","parapet") and max(b[3],b[5])>1:
        return "material"


def key(b):
    return str(b[8])+"/"+b[7]+"/"+",".join(str(round(float(x),3)) for x in b[:6])


def rectangles(model,boxes,v):
    """Project box fronts by ray intersection on this camera's rectification plane."""
    i=v["face"]
    ring=np.asarray(v["ring"])
    origin=ring[i]
    unit=ring[(i+1)%len(ring)]-origin
    unit=unit/np.linalg.norm(unit)
    normal=np.array([unit[1],-unit[0]])
    a=model["angle"]
    rotation=np.array([[math.cos(a),math.sin(a)],[math.sin(a),-math.cos(a)]])
    axes=rotation@np.stack([unit,normal]).T
    out=[]
    for b in boxes:
        x,y,z,w,h,d=b[:6]
        yaw=b[10] if len(b)>10 else 0
        local=np.array([[math.cos(yaw),-math.sin(yaw)],[math.sin(yaw),math.cos(yaw)]])@axes
        width,depth=np.array([w,d])@abs(local)
        across,front=(np.array([x,z])@rotation+model["center"]-origin)@np.stack([unit,normal]).T
        scale=v["distance"]/max(1,v["distance"]-front-depth*.5)
        cx=v["eye"]+(across-v["eye"])*scale
        cy=v["camera"]["y"]+(y-v["camera"]["y"])*scale
        out.append([cx,cy,width*scale,h*scale,scale])
    return out


OFFSETS=[(0,0),(-.28,0),(.28,0),(0,-.24),(0,.24),(-.14,0),(.14,0),(0,-.12),(0,.12)]


def score(rects,channels,v,device,central=False):
    import torch
    import torch.nn.functional as F
    tensor=lambda val:torch.as_tensor(val,dtype=torch.float32,device=device)
    x,y,w,h,scale=tensor(rects).T[:,:,None,None]
    offsets=OFFSETS[:1] if central else OFFSETS
    dx,dy=tensor(offsets).T[:,None,:,None]
    t=torch.linspace(-.4,.4,9,device=device)
    u=torch.ones_like(t)*.5
    inner=torch.linspace(-.32,.32,5,device=device)
    xx,yy=torch.meshgrid(inner,inner,indexing="ij")
    ax=torch.cat([-u,u,t,t,xx.flatten(),-u-.07,u+.07])
    ay=torch.cat([t,t,-u,u,yy.flatten(),t,t])
    px=2*(x+dx*scale+w*ax)/v["width"]-1
    py=1-2*(y+dy*scale+h*ay)/v["height"]
    grid=torch.stack([px,py],-1)
    data=F.grid_sample(tensor(channels)[None],grid.reshape(1,len(rects),-1,2),align_corners=False)
    valid,gx,gy,lum,a,b=data[0].reshape(len(channels),len(rects),len(offsets),-1)
    ok=valid>.95
    valid=ok.float()
    def mean(signal,sl):
        return (signal[...,sl]*valid[...,sl]).sum(-1)/valid[...,sl].sum(-1).clamp_min(1)
    left,right=mean(gx,slice(0,9)),mean(gx,slice(9,18))
    jamb=.45*(left+right)+.1*torch.minimum(left,right)
    sill=mean(gy,slice(18,27))
    head=mean(gy,slice(27,36))
    opening=.55*jamb+.25*head+.2*sill
    slab=torch.maximum(head,sill)
    inside=slice(36,61)
    texture=mean(torch.maximum(gx,gy),inside)
    cover=valid[...,:36].mean(-1)
    # Compare interior and exterior samples on both vertical boundaries.
    def contrast(start,stop):
        return torch.stack([abs(mean(q,slice(start,start+9))-mean(q,slice(stop,stop+9)))
                            for q in (lum,a,b)]).norm(dim=0)
    color=torch.maximum(contrast(0,61),contrast(9,70))
    chroma=torch.stack([mean(q,inside) for q in (a,b)]).norm(dim=0)
    if central:
        return torch.stack([cover,opening,slab,texture,color,mean(lum,inside),
            mean(a,inside),mean(b,inside),valid[...,inside].mean(-1)],-1)[:,0].cpu().numpy()
    return torch.stack([cover,opening,slab,texture,color,mean(lum,inside),chroma,
        valid[...,inside].mean(-1),valid[...,61:].mean(-1)],-1).cpu().numpy()


def decide(tag,rows):
    data=np.asarray([a for idx,a in rows])
    col={"window":1,"entry":1,"balcony":2,"material":4}[tag]
    valid=(data[:,:,0]>.64)&(data[:,:,7]>.68)
    if tag=="material":
        valid&=data[:,:,8]>.66
    if not valid[:,0].any():
        return
    keep=valid[:,0]
    values=data[keep,:,col]
    support=valid[keep]
    scores=np.where(support,values,values[:,0:1]).mean(0)
    if tag=="material":
        scores=np.minimum(1,scores*7)
    penalty=np.array([math.hypot(x,y) for x,y in OFFSETS])*.38
    best=int(np.argmax(scores-penalty))
    seen=int(keep.sum())
    selected=0
    if seen>=2 and scores[best]-scores[0]>.14 and support[:,best].all() and (values[:,best]>values[:,0]+.05).sum()>=2:
        selected=best
    action="keep"
    if tag=="window" and seen>=2 and scores.max()<.27 and np.median(data[keep,0,3])<.13:
        action="blank"
    elif selected and scores[best]>.46 and tag in ("window","entry","balcony"):
        move=OFFSETS[selected]
        if (tag=="window" or (tag=="entry" and not move[1]) or (tag=="balcony" and not move[0])):
            action="move"
    if action!="move":
        selected=0
    return dict(kind=tag,views=[idx for (idx,_),yes in zip(rows,keep) if yes],action=action,
        support=round(float(scores[0]),3),after=round(float(scores[selected]),3),offset=OFFSETS[selected])


def verify(model,views,boxes,pool,device="cuda"):
    targets=defaultdict(list)
    for b in boxes:
        if b[8]>=0 and kind(b):
            targets[b[8]].append(b)
    rows=defaultdict(list)
    selected=[]
    for v in sorted(views,key=lambda r:-r["pixels"]*r["incidence"]):
        face=v["face"]
        if face not in targets or v["pixels"]<12000 or v["incidence"]<.4:
            continue
        peers=[r for r in selected if r["face"]==face]
        if len(peers)>=8 or any(math.dist([v["camera"][a] for a in ("x","z")],[r["camera"][a] for a in ("x","z")])<2 for r in peers):
            continue
        selected.append(v)
    for v,channels in pool.map(evidence,selected):
        items=targets[v["face"]]
        rects=rectangles(model,items,v)
        for start in range(0,len(items),256):
            result=score(rects[start:start+256],channels,v,device)
            for box,s in zip(items[start:start+256],result):
                rows[key(box)].append((v["idx"],s))
    verified={}
    counts=Counter()
    for items in targets.values():
        for b in items:
            k=key(b)
            r=decide(kind(b),rows[k]) if k in rows else None
            if r:
                verified[k]=r
                counts[r["kind"]]+=1
                counts[r["action"]]+=1
            else:
                counts["unobserved"]+=1
    return dict(items=verified,counts=dict(counts))


def apply(model,boxes):
    """Move frames with their opening and rails with their slab. Never move a hidden hypothesis."""
    review=model.get("elementReview",{}).get("items",{})
    if not review or model.get("alternative") or model.get("manual"):
        return boxes
    output=[]
    group=None
    for b in boxes:
        r=review.get(key(b)) if kind(b) else None
        if b[7] in ("window","glazing","entry","shop","slab","balcony"):
            group=r
        elif b[7] not in ("sill","frame","lintel","rail","return","parapet","canopy","step"):
            group=None
        if group and group["action"]=="blank":
            continue
        if group and group["action"]=="move":
            dx,dy=group["offset"]
            angle=b[10] if len(b)>10 else 0.
            if model.get("family")=="apartment-slab":
                dx*=1 if b[8]==model["sides"][0] else -1
            elif model.get("family")!="wall-runs":
                angle=math.pi*b[8]/2
            b[0]+=dx*math.cos(angle)
            b[2]-=dx*math.sin(angle)
            b[1]+=dy
        output.append(b)
    return output


def partition(model,views,pool):
    """Separate broad uninterrupted piers from narrow opening stacks using run lengths."""
    if model.get("family")!="wall-runs":
        return
    from scipy.ndimage import uniform_filter1d, binary_closing
    from .wall_runs import independent
    for face,f in enumerate(model["faces"]):
        parts=f.get("program",[])
        if not parts or not f.get("views"):
            continue
        width=model["widths"][face]
        candidates=independent([v for v in views if v["face"]==face and v["incidence"]>.5 and v["pixels"]>18000])
        runs=[]
        if len(candidates)<2:
            continue
        samples=list(pool.map(evidence,candidates[:5]))
        original=[dict(c) for c in parts]
        for v,c in samples:
            mask=c[0]
            valid=mask.mean(0)>.36
            n=len(valid)
            if valid.mean()<.4:
                continue
            density=((c[1]+c[2])*mask).sum(0)/np.maximum(1,mask.sum(0))*.5
            step=max(1,round(n*.48/width))
            signal=uniform_filter1d(density,step)
            if np.percentile(signal[valid],85)<.24:
                continue
            solid=binary_closing((signal<.14)&valid,structure=np.ones(max(1,step//2)))
            edges=np.flatnonzero(np.diff(np.r_[False,solid,False].astype(int)))
            for l,r in edges.reshape(-1,2):
                if (r-l)*width/n<1.6:
                    continue
                m=mask[:,l:r]>0
                a,b=np.median(c[4,:,l:r][m]),np.median(c[5,:,l:r][m])
                light=np.percentile(c[3,:,l:r][m],65)
                lab=np.uint8([[[light*255,a*128,b*128]]])
                rgb=cv2.cvtColor(lab,cv2.COLOR_LAB2RGB)[0,0]
                runs.append((l/n,r/n,v["idx"],"#%02x%02x%02x"%tuple(rgb)))
        accepted=[]
        for l,r,idx,color in runs:
            peers=[x for x in runs if min(x[1],r)-max(x[0],l)>.53*min(x[1]-x[0],r-l)]
            if len({x[2] for x in peers})<2:
                continue
            a,b=np.median([x[:2] for x in peers],axis=0)
            if any(min(b,y)>max(a,x) for x,y,_ in accepted):
                continue
            a=0 if a*width<1.45 else a
            b=1 if (1-b)*width<1.45 else b
            accepted.append((float(a),float(b),color))
        if not accepted:
            continue
        bounds=np.cumsum([p["fraction"] for p in parts])
        cuts={0.,1.}
        for a,b,color in accepted:
            cuts.update([a,b])
        for x in bounds[:-1]:
            if min(abs(x-t) for t in cuts)*width>1.75 and not any(l<x<r for l,r,_ in accepted):
                cuts.add(float(x))
        rebuilt=[]
        for a,b in zip(sorted(cuts),sorted(cuts)[1:]):
            x=(a+b)/2
            c=parts[min(int(np.searchsorted(bounds,x)),len(parts)-1)]
            cell=dict(c,fraction=b-a,counts=max(1,round(c["counts"]*(b-a)/c["fraction"])))
            for l,r,color in accepted:
                if l<=x<=r and not c.get("entry") and c.get("slabViews",0)<2:
                    cell.update(kind="pier",paint=color,upper=color,solid=True)
                    cell.pop("lintel",None)
                    cell.pop("lintelViews",None)
            rebuilt.append(cell)
        if any(c.get("solid") for c in rebuilt):
            f["program"]=rebuilt
        else:
            adjust_joints(f,width,samples)
            if parts!=original:
                protect_joints(model,face,original,candidates,pool)


def protect_joints(model,face,original,views,pool):
    """A paint edge can be a shadow. Reproject the affected bays before moving it."""
    from . import multiview as mv
    wall=model["faces"][face]
    proposal=wall["program"]
    def evaluate(program):
        wall["program"]=program
        boxes=[b for b in mv.geometry(model) if b[8]==face]
        result=verify(model,views,boxes,pool)
        return [r for r in result["items"].values()]
    before=evaluate(original)
    after=evaluate(proposal)
    def summary(rows,kinds):
        scores=[r["support"] for r in rows if r["kind"] in kinds]
        return len(scores),sum(scores)/max(1,len(scores))
    for tags in (("material",),("window","entry","balcony")):
        n,base=summary(before,tags)
        m,trial=summary(after,tags)
        if m<n*.95 or trial<base+(.005 if tags==("material",) else -.01):
            wall["program"]=original
            return


def run(models,views,job,output,workers,report):
    from . import multiview as mv,split_roof
    groups=defaultdict(list)
    for v in views:
        if v["pixels"]>=6000:
            groups[v["osm"]].append(v)
    root=store.home()/"multi"/str(job)
    files={p.name:p for p in (root/"profiles").glob("*/*.json")}
    with ThreadPoolExecutor(workers) as pool:
        for i,k in enumerate(models):
            report("Checking openings, material edges and roof planes "+k,i,len(models))
            m=models[k]
            if m.get("inferred") or not m.get("train") or m.get("manual"):
                continue
            cache=output/"verified"/(k+".json")
            if cache.exists():
                models[k]=mv.read(cache)
                continue
            group=groups[k]
            if m.get("family")=="wall-runs":
                profiles={}
                for v in group:
                    f=files.get(v["scene"]+"-"+str(v["label"])+".json")
                    if f and v.get("pitch"):
                        profiles[v["idx"],k,v["face"]]=mv.read(f)
                partition(m,group,pool)
                split_roof.calibrate(m,group,profiles)
            boxes=mv.geometry(m)
            m["elementReview"]=verify(m,group,boxes,pool)
            mv.write(cache,m)



def adjust_joints(face,width,measurements):
    """Move a shared material boundary only on repeatable chromatic contrast."""
    parts=face["program"]
    bounds=np.cumsum([0]+[p["fraction"] for p in parts])
    offsets=np.linspace(-.48,.48,9)
    for i in range(1,len(parts)):
        first,second=parts[i-1:i+1]
        def rgb(c):
            return np.array(list(bytes.fromhex(c.get("paint",c["color"])[1:])),float)
        if np.linalg.norm(rgb(first)-rgb(second))<24:
            continue
        votes=[]
        for v,channels in measurements:
            n=channels.shape[2]
            centers=np.rint((bounds[i]+offsets/width)*n).astype(int)
            radius=max(1,round(n*.15/width))
            l,r=centers-radius,centers+radius
            if min(l)<0 or max(r)>=n:
                continue
            valid=(channels[0][:,l]>0)&(channels[0][:,r]>0)
            if valid.mean(0).min()<.24:
                continue
            delta=channels[3:,:,l]-channels[3:,:,r]
            delta[0]*=.32
            contrasts=np.minimum(.23,np.linalg.norm(delta,axis=0))
            votes.append((contrasts*valid).sum(0)/valid.sum(0))
        if len(votes)<2:
            continue
        values=np.asarray(votes)
        scores=np.median(values,axis=0)-.025*abs(offsets)
        j=int(np.argmax(scores))
        if scores[j]<.055 or (values[:,j]-values[:,len(offsets)//2]>.025).sum()<2:
            continue
        shift=float(offsets[j])/width
        if min(first["fraction"]+shift,second["fraction"]-shift)*width<1.6:
            continue
        first["fraction"]+=shift
        second["fraction"]-=shift
        first["boundaryShift"]=float(offsets[j])

