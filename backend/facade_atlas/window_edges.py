"""Snap repeated window heads and sills using only retained image pixels."""

from collections import defaultdict
from copy import deepcopy
import numpy as np
from scipy.ndimage import gaussian_filter1d
from . import rules, setbacks
from .facade_regions import labels


def propose(graph,geometry,image,mask):
    wall=geometry["wall"]
    if not wall.get("evidence",{}).get("regions"):
        return
    valid=mask>0
    evidence=labels(wall,valid)
    h,w=valid.shape
    sx,sy=w/wall["width"],h/wall["height"]
    if min(sx,sy)<6:return
    parts=rules.synthesize(graph,geometry)["parts"]
    projected=setbacks.project(parts,geometry)
    stacks=defaultdict(list)
    for i,p in enumerate(projected):
        if p.get("type")=="window.synthesized":
            stacks[p["bay"]].append(i)
    if not stacks:return
    # A head can be bright against dark glass or dark against a blind.
    # Require the paired contrast to have opposite polarity on the same rays.
    y=image.mean(2,dtype=np.float32)
    blurred=gaussian_filter1d(y,max(.8,.044*sy),axis=0)
    gap=max(1,round(.09*sy))
    grad=np.zeros_like(y)
    grad[gap:-gap]=(blurred[2*gap:]-blurred[:-2*gap])*(valid[2*gap:]&valid[:-2*gap])
    candidate=deepcopy(graph)
    stations=candidate["design"]["stations"]
    changes=0
    for bay,ids in stacks.items():
        if len(ids)<3:continue
        station=stations[int(bay)]
        shifts=[]
        for i in ids:
            p=projected[i]
            a,b=round((p["x"]+.1*p["w"])*sx),round((p["x"]+.9*p["w"])*sx)
            if a<0 or b>w or b-a<6:continue
            u=h-p["y"]*sy
            t=u-p["h"]*sy
            if t<gap or u>=h-gap or u-t<10:continue
            mid=slice(round(t+.22*(u-t)),round(u-.22*(u-t)))
            if (evidence[mid,a:b]==3).mean()<.4:continue
            off=np.arange(-round(.32*sy),round(.32*sy)+1)
            head,sill=np.meshgrid(off,off,indexing="ij")
            top=(round(t)+head).clip(0,h-1)
            bottom=(round(u)+sill).clip(0,h-1)
            paired=-grad[top,a:b]*grad[bottom,a:b]
            score=np.minimum(45,np.sqrt(np.maximum(0,paired))).mean(2)
            score-=10*(abs(head)+abs(sill))/sy
            score[abs(head-sill)>.27*(u-t)]=-1.
            best=np.unravel_index(score.argmax(),score.shape)
            if score[best]<12 or score[best]<score[len(off)//2,len(off)//2]+5:continue
            # Reconstruct the physical size on the corresponding facade plane.
            factor=parts[i]["h"]/(u-t)
            dy=-.5*float(head[best]+sill[best])*factor
            dh=float(sill[best]-head[best])*factor
            q=parts[i]
            new=dict(q,y=q["y"]+dy-.5*dh,h=q["h"]+dh)
            if new["y"]<0 or new["y"]+new["h"]>wall["height"]:continue
            from .completion import overlaps
            if any(j!=i and x.get("role")=="opening" and overlaps(new,x) for j,x in enumerate(parts)):
                continue
            shifts.append((q,dy,dh,new,i))
        if len(shifts)<max(2,.35*len(ids)):continue
        for q,dy,dh,new,i in shifts:
            floor=q["cell"].split("-")[-1]
            offsets=station.setdefault("offsets",{})
            offset=offsets.get(floor,0.)+dy
            if abs(offset)>5.9 or not .3<=new["h"]<=8:continue
            offsets[floor]=round(offset,4)
            station.setdefault("heights",{})[floor]=round(new["h"],4)
            parts[i]=new
            changes+=1
    if changes:
        return candidate,changes


def restore_rows(graph,geometry,image,mask):
    """Recover skipped intermediate openings with an independently visible edge.

    This is distinct from completion: both jambs and the horizontal boundary
    must have image support, and a camera replay can veto the whole proposal.
    """
    wall=geometry["wall"]
    if graph.get("localOnly") or not wall.get("evidence",{}).get("regions"):return
    from .completion import overlaps
    from .architecture import paint
    parts=rules.synthesize(graph,geometry)["parts"]
    valid=mask>0
    evidence=labels(wall,valid)
    h,w=valid.shape
    sx,sy=w/wall["width"],h/wall["height"]
    if min(sx,sy)<6:return
    g=image.mean(2,dtype=np.float32)
    dx=np.abs(g[:,2:]-g[:,:-2])*(valid[:,2:]&valid[:,:-2])
    dy=np.abs(g[2:]-g[:-2])*(valid[2:]&valid[:-2])
    groups=defaultdict(list)
    for p in parts:
        if p.get("assembly") and abs(p.get("plane",0))<.25:
            groups[p["bay"]].append(p)
    new=deepcopy(graph)
    additions=[]
    for bay,group in groups.items():
        group.sort(key=lambda q:q["y"])
        if len(group)<3:continue
        station=new["design"]["stations"][int(bay)]
        if not station["unknown"]:continue
        by_floor={int(q["cell"].split("-")[-1]):q for q in group}
        for j in list(station["unknown"]):
            floor=station["start"]+j
            lo,hi=by_floor.get(floor-1),by_floor.get(floor+1)
            if not lo or not hi or lo.get("angle") or hi.get("angle"):continue
            expected=new["design"]["pitch"]*station.get("pitchScale",1.)
            pitch=(hi["y"]-lo["y"])/2
            if abs(pitch/expected-1)>.18:continue
            mid=(lo["y"]+hi["y"])/2
            p=dict(lo,y=mid)
            if any(overlaps(p,q) for q in parts+additions if q["role"]=="opening"):continue
            a,b=round(sx*p["x"]),round(sx*(p["x"]+p["w"]))
            t,u=round(h-sy*(mid+p["h"])),round(h-sy*mid)
            margin=max(2,round(sx*.16))
            if a<margin+1 or b>w-margin-2 or t<margin or u>=h-margin-2:continue
            if b-a<6 or u-t<6 or valid[t:u,a:b].mean()<.9:continue
            top=dy[t-margin:t+margin,a:b].mean(1).max()
            bottom=dy[u-margin:u+margin,a:b].mean(1).max()
            jamb=min(dx[t:u,x-margin:x+margin].mean(0).max() for x in (a,b))
            semantic=np.isin(evidence[t:u,a:b],(3,7,8)).mean()
            if max(top,bottom)<14 or jamb<10 or (semantic<.16 and min(top,bottom)<21):continue
            if p["rail"] and (bottom<18 or semantic<.13):continue
            offset=mid+.5*p["h"]-new["design"]["origin"]-floor*expected
            if abs(offset)>5:continue
            station["unknown"].remove(j)
            station["colors"][j]=paint(np.median(image[t:u,a:b,::-1],axis=(0,1)))
            station.setdefault("offsets",{})[str(floor)]=round(offset,4)
            # Make a private rule. Other bays may share this vertical rhythm.
            seq=new["design"]["sequence"]
            assembly,rule=rules.token(seq,int(bay)).split("/")
            key="gap"+bay
            if key not in new["rhythms"]:
                new["rhythms"][key]=deepcopy(new["rhythms"][rule])
                seq["exceptions"][str(bay)]=assembly+"/"+key
            new["rhythms"][key]["exceptions"][str(j)]="0"
            additions.append(p)
    if additions:
        new["observed"]+=len(additions)
        if len(rules.synthesize(new,geometry)["parts"])==len(parts)+len(additions):
            return new,len(additions)



def glazing(graph,geometry,image,mask):
    """Distinguish uninterrupted glazing from a stack of opaque parapets.

    Require window evidence and a short dark aperture bounded by two light
    spandrels on most storeys. Skip openings with a visible return or rake.
    """
    wall=geometry["wall"]
    if not wall.get("evidence",{}).get("regions"):return
    parts=rules.synthesize(graph,geometry)["parts"]
    stacks=defaultdict(list)
    for p in parts:
        if (p.get("assembly") and p["rail"] and p["style"]=="panel"
                and abs(p["plane"])<.05 and p["d"]<1.):
            stacks[p["bay"]].append(p)
    if not any(len(group)>=4 for group in stacks.values()):return
    valid=mask>0
    evidence=labels(wall,valid)
    h,w=valid.shape
    sx,sy=w/wall["width"],h/wall["height"]
    if min(sx,sy)<8:return
    g=image.mean(2,dtype=np.float32)
    new=deepcopy(graph)
    design=new["design"]
    count=0
    for bay,group in stacks.items():
        if len(group)<4 or sum(bool(p['angle']) for p in group)>.25*len(group):continue
        station=design["stations"][int(bay)]
        pitch=design["pitch"]*station.get("pitchScale",1.)
        hits=[]
        for p in group:
            if p["h"]<.74*pitch or p["angle"]:continue
            a,b=[round(sx*(p["x"]+r*p["w"])) for r in (.06,.94)]
            t,u=[round(h-sy*y) for y in (p["y"]+p["h"],p["y"])]
            pad=max(3,round(.22*sy))
            if a<0 or b>w or t<pad or u+pad>=h or b-a<10:continue
            if valid[t-pad:u+pad,a:b].mean()<.95:continue
            if (evidence[t:u,a:b]==3).mean()<.52:continue
            # Find both transitions independently. Only accept a band of
            # glass when both transitions span most of the opening width.
            signal=g[t-pad:u+pad,a:b]
            y=gaussian_filter1d(signal.mean(1),max(.8,.055*sy))
            grad=np.gradient(y)
            head=int(grad[:pad+round(.36*(u-t))].argmin())
            tail=int(grad[pad+round(.62*(u-t)):].argmax())+pad+round(.62*(u-t))
            if not .40*pitch*sy<tail-head<.735*pitch*sy:continue
            if head<pad or tail+pad>len(y) or min(-grad[head],grad[tail])<7:continue
            dark=signal[head+2:tail-2]
            rim=np.minimum(signal[head-pad:head-1].mean(0),signal[tail+1:tail+pad].mean(0))
            if ((rim-dark.mean(0))>28).mean()<.65:continue
            if np.ptp(np.percentile(dark.mean(1),[10,90]))>44:continue
            # Real vertical frame members must continue past the guard line.
            profiles=np.array([v.mean(0) for v in np.array_split(dark,3)])
            dx=profiles[:,2:]-profiles[:,:-2]
            if not ((dx.min(0)>9)|(dx.max(0)<-9)).any():continue
            hits.append((p,(tail-head)/sy,(.5*(head+tail)-pad-.5*(u-t))/sy))
        if len(hits)<max(3,.66*len(group)):continue
        heights,shifts=np.array([v[1:] for v in hits]).T
        if heights.std()>.18*pitch or shifts.std()>.13*pitch:continue
        seq=design["sequence"]
        aid,rid=rules.token(seq,int(bay)).split("/")
        key="glass"+bay
        new["assemblies"][key]=dict(new["assemblies"][aid],kind="window",guard=None,
                angle=0,depth=.08,height=round(float(np.median(heights)),3),recess=.14)
        flat="flat"+bay
        new["rhythms"][flat]=dict(word=["0"],exceptions={},mirror=False)
        seq["exceptions"][bay]=key+"/"+flat
        design["topology"]["exceptions"][bay]="W"
        for p,height,shift in hits:
            floor=p["cell"].split("-")[-1]
            offsets=station.setdefault("offsets",{})
            offsets[floor]=round(offsets.get(floor,0)-shift,4)
            station.setdefault("heights",{})[floor]=round(height,4)
        count+=len(group)
    if count and len(rules.synthesize(new,geometry)["parts"])==len(parts):
        # Rebuild the cycle so that an unused guard cannot cast a vote.
        for field in ("sequence","topology"):
            design[field]=rules.rhythm([rules.token(design[field],i) for i in range(len(design["stations"]))])
        used=[rules.token(design["sequence"],i).split("/") for i in range(len(design["stations"]))
              if rules.token(design["sequence"],i)!="?"]
        for field,keys in (("assemblies",{a for a,r in used}),("rhythms",{r for a,r in used})):
            new[field]={k:v for k,v in new[field].items() if k in keys}
        refs={a[j] for a in new["assemblies"].values() for j in ("frame","guard")}
        new["elements"]={k:v for k,v in new["elements"].items() if k in refs}
        return new,count
