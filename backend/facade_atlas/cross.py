"""Frozen, order-independent library of observed facade rules and their donors."""
import hashlib
import json
import math
from collections import defaultdict
from copy import deepcopy
from statistics import median

import numpy as np

from . import rules

LEVELS = ("Element", "Assembly", "Rhythm", "Design", "Family")


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),
                                     allow_nan=False).encode()).hexdigest()


def context(geometry, graph=None):
    wall = geometry["wall"]
    width,height = wall["width"],wall["height"]
    pitch = graph["design"]["pitch"] if graph else 3.2
    return [math.log(width)/3,math.log(height)/3,math.log(width/height)/2,
            min(12,len(geometry["footprint"]))/12,pitch/4]


def units(g, cropped=False):
    """Canonical keys omit colours, identifiers, fitted exceptions and hidden slots."""
    d=g["design"]
    for key,e in sorted(g["elements"].items()):
        if e["kind"]=="guard":
            yield 0,"guard-"+e["style"],key
        elif e.get("barEvidence") or e["transoms"]:
            # Fallback evenly spaced mullions never count as a measurement.
            bars=len(e["bars"]) if e.get("barEvidence") else "?"
            offset=e["bars"] if e.get("barEvidence") else e["transoms"]
            yield 0,f"frame-{bars}-{len(e['transoms'])}-{round(median(offset)*4)}",key
    for key,a in sorted(g["assemblies"].items()):
        yield 1,f"{a['kind']}-{round(a['width']*2)}-{round(a['height']*2)}-{bool(a['angle'])}",key
    seq=d["topology"]
    if len(d["stations"])>=2:
        yield 2,"".join(seq["word"])+("-mirror" if seq["mirror"] else ""), "across"
    for key,r in sorted(g["rhythms"].items()):
        if "?" not in r["word"] and any(s in ("+","-") for s in r["word"]):
            yield 2,"vertical-"+"".join(r["word"])+str(r["mirror"]),key
    if d["rows"]>=2:
        yield 2,"pitch-"+str(round(d["pitch"]*2)),"pitch"
    density=len(d["stations"])/g["sourceWidth"]
    yield 3,f"{round(d['pitch'])}-{round(density*4)}-{bool(d['ground'])}","layout"
    if not cropped:
        f=g["family"]
        band="low" if f["storeys"]<5 else "mid" if f["storeys"]<10 else "high"
        yield 4,f"{f['name']}-{band}-{'simple' if f['corners']<=4 else 'articulated'}","family"


def limitations(rec):
    """Scale-independent evidence gates, shared by donor admission and review."""
    wall=rec["geometry"]["wall"]
    reasons=[]
    if wall.get("coverage",1)<.25:
        reasons.append("under 25% of wall visible")
    if wall.get("support",1)<.5:
        reasons.append("under 50% semantic support")
    if wall.get("incidence",1)<.4:
        reasons.append("grazing camera")
    if rec["graph"] and rec["graph"].get("localOnly"):
        reasons.append("local opening runs only")
    if rec["graph"] and rec["graph"]["observed"]<6:
        reasons.append("fewer than six readings")
    if rec["conflict"]:
        reasons.append("conflicting height evidence")
    return reasons


def freeze(records):
    """One vote per independent OSM/camera per bucket. Stable source tiebreak."""
    groups=defaultdict(list)
    for rec in sorted(records,key=lambda r:(-r["quality"],r["scene"],r["label"])):
        if not rec.get("graph") or rec.get("holdout") or limitations(rec) or rec["graph"].get("derivedFrom"):
            continue
        for level,key,part in units(rec["graph"],rec["cropped"] or rec.get("uncertainHeight",False)):
            groups[level,key].append((rec,part))
    vocab=[]
    for (level,key),items in sorted(groups.items()):
        seen,cameras=set(),set()
        members=[]
        for rec,part in items:
            if rec["osm"] in seen or rec["cam"] in cameras:
                continue
            seen.add(rec["osm"])
            cameras.add(rec["cam"])
            members.append([rec["id"],part])
        vocab.append(dict(level=level,key=key,members=members))
    return vocab


def prototype(members,by_id):
    # Context medoid, interpolated parameters are never used as new evidence.
    features=np.asarray([by_id[i]["context"] for i,_ in members])
    center=np.median(features,axis=0)
    m=int(np.abs(features-center).sum(1).argmin())
    return members[m],center.tolist()


class Library:
    def __init__(self,vocab,records,device):
        import torch
        self.device=device
        self.records={r["id"]:r for r in records}
        self.groups=[v for v in vocab if len(v["members"])>=2]
        self.centers=[]
        self.representatives=[]
        self.affects=defaultdict(set)
        for k,v in enumerate(self.groups):
            exemplar,center=prototype(v["members"],self.records)
            self.centers.append(center)
            self.representatives.append(exemplar)
            for i,_ in v["members"]:
                for field in ("osm","cam"):
                    self.affects[field,self.records[i][field]].add(k)
        self.bank=torch.tensor(self.centers,device=device,dtype=torch.float32)

    def shortlist(self,target,limit=5):
        import torch
        if not self.groups:
            return []
        excluded=self.affects["osm",target["osm"]]|self.affects["cam",target["cam"]]
        replace={}
        query=torch.tensor(target["context"],device=self.device,dtype=torch.float32)
        # Recompute every affected representative without the target or its camera.
        bank=self.bank.clone()
        changes=[]
        for j in sorted(excluded):
            clean=[(i,p) for i,p in self.groups[j]["members"]
                   if self.records[i]["osm"]!=target["osm"] and self.records[i]["cam"]!=target["cam"]]
            if len(clean)<2:
                replace[j]=None
                continue
            exemplar,center=prototype(clean,self.records)
            replace[j]=(exemplar,len(clean))
            changes.append((j,center))
        if changes:
            bank[[j for j,_ in changes]]=torch.tensor([c for _,c in changes],device=self.device)
        dist=(bank-query).abs().sum(1).cpu().tolist()
        available=defaultdict(list)
        for k,v in enumerate(self.groups):
            pair=replace.get(k,(self.representatives[k],len(v["members"])))
            if not pair:
                continue
            (i,part),support=pair
            donor=self.records[i]
            level=v["level"]
            if level==4:
                src=donor["graph"]["family"]
                wall=target["geometry"]["wall"]
                vertical=src["height"]/wall["height"]
                horizontal=src["width"]/wall["width"]
                if not (.67<=vertical<=1.5 and .48<=horizontal<=2.1 and .57<=vertical/horizontal<=1.75):
                    continue
                if target["graph"] and abs(math.log(src["storeys"]/target["graph"]["family"]["storeys"]))>.47:
                    continue
            rank=dist[k]*(.3 if level<3 else 1)-.10*math.log(min(30,support))
            available[level].append((rank,v["key"],dict(level=level,key=v["key"],id=i,part=part,
                support=support,idx=donor["idx"],label=donor.get("label"),osm=donor["osm"],scene=donor["scene"])))
        return [r for level in range(5) for _,_,r in sorted(available[level])[:limit]]


def adapt_family(source,geo,colors,base=None):
    """Transfer the floor module and bay organisation, retaining the surveyed parcel."""
    g=deepcopy(source)
    d=g["design"]
    w,h=geo["wall"]["width"],geo["wall"]["height"]
    pitch=d["pitch"]
    if h<pitch*.65 or not 1.8<pitch<6:
        return
    wall,glass=colors
    # Trim or tile horizontal modules to fit, without stretching individual windows.
    ratio=w/g["sourceWidth"]
    rows=max(1,round(h/pitch))
    stations=d["stations"]
    slots=max(1,round(len(stations)*ratio))
    if slots>96 or rows>100 or slots*rows>1200:
        return
    dx=g["sourceWidth"]/len(stations)
    start=d["origin"]%pitch
    if start<pitch*.35:
        start+=pitch
    if start>h*.8:
        start=h*.5
    rows=max(1,1+math.floor((h-start-pitch*.28)/pitch))
    expanded=[]
    pairs=[]
    kinds=[]
    for j in range(slots):
        pos=j%len(stations)
        pair=rules.token(d["sequence"],pos)
        a=g["assemblies"][pair.split("/")[0]]
        offset=stations[pos]["x"]-(pos+.5)*dx
        offset=max(-dx*.2,min(dx*.2,offset))
        x=(j+.5)*w/slots+offset
        if a["width"]>w or x<0 or x>w:
            continue
        expanded.append(dict(x=x,start=0,count=rows,unknown=[],colors=[glass]*rows))
        pairs.append(pair)
        kinds.append("B" if a["kind"]=="balcony" else "W")
    if not pairs:
        return
    d.pop("relief",None)
    d.update(stations=expanded,sequence=rules.rhythm(pairs),topology=rules.rhythm(kinds),
             origin=start,rows=rows,wallColor=wall,ground=[],complete=False)
    if base:
        d["ground"]=deepcopy(base["design"]["ground"])
        if d["ground"]:
            top=max(p["y"]+p["h"] for p in d["ground"])
            if start-pitch*.4<top:
                d["origin"]+=pitch
    for e in g["elements"].values():
        if e["kind"]=="frame":
            e["color"]=wall
    g.update(sourceWidth=w,sourceHeight=h,observed=base["observed"] if base else 0)
    g["family"].update(width=w,height=h,corners=len(geo["footprint"]),depthScale=1,storeys=max(1,round(h/pitch)))
    return g


def transfer(base,source,ref,geometry,colors):
    level,key=ref["level"],ref["part"]
    if level==4:
        return adapt_family(source,geometry,colors,base)
    if not base:
        return
    g=deepcopy(base)
    d,other=g["design"],source["design"]
    if level==0:
        src=source["elements"][key]
        matching=[e for e in g["elements"].values() if e["kind"]==src["kind"]]
        if not matching:
            return
        for e in matching:
            if e["kind"]=="guard":
                e["style"]=src["style"]
            else:
                if src.get("barEvidence"):
                    e["bars"]=src["bars"][:]
                if src["transoms"]:
                    e["transoms"]=src["transoms"][:]
    elif level==1:
        src=source["assemblies"][key]
        group=[a for a in g["assemblies"].values() if a["kind"]==src["kind"]]
        if not group:
            return
        for a in group:
            if not .55<=src["width"]/a["width"]<=1.65:
                continue
            for k in ("width","height","depth","angle"):
                a[k]=src[k]
            for link in ("frame","guard"):
                if a[link] and src[link]:
                    el=g["elements"][a[link]]
                    donor=source["elements"][src[link]]
                    for field in ("style","bars","transoms"):
                        if field in donor and (field!="bars" or donor.get("barEvidence")):
                            el[field]=deepcopy(donor[field])
    elif level==2:
        if key=="across":
            pairs={}
            for j in range(len(d["stations"])):
                pair=rules.token(d["sequence"],j)
                pairs["B" if g["assemblies"][pair.split("/")[0]]["kind"]=="balcony" else "W"]=pair
            kinds=[rules.token(other["topology"],j) for j in range(len(d["stations"]))]
            if any(k not in pairs for k in kinds):
                return
            d["sequence"]=rules.rhythm([pairs[k] for k in kinds])
            d["topology"]=rules.rhythm(kinds)
        elif key=="pitch":
            d["pitch"]=other["pitch"]
        else:
            for j in range(len(d["stations"])):
                aid,rid=rules.token(d["sequence"],j).split("/")
                if g["assemblies"][aid]["kind"]=="balcony":
                    g["rhythms"][rid]=deepcopy(source["rhythms"][key])
    else:
        # Preserve local assemblies and exceptions. Fit the donor's bay spacing
        # and ground-to-upper transition to the measured extent of this wall.
        stations=d["stations"]
        positions=[s["x"] for s in other["stations"]]
        if len(positions)>=2 and len(stations)>=2:
            sampled=np.interp(np.linspace(0,1,len(stations)),np.linspace(0,1,len(positions)),positions)
            x0,x1=stations[0]["x"],stations[-1]["x"]
            for s,x in zip(stations,sampled):
                s["x"]=x0+(x1-x0)*float((x-sampled[0])/max(.01,sampled[-1]-sampled[0]))
        d["origin"]+=max(-.8,min(.8,other["origin"]-d["origin"]))
        d["pitch"]=(d["pitch"]+other["pitch"])/2
    return g
