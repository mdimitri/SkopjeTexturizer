"""One reversible merge generation. Never infer support from model predictions."""
from collections import defaultdict
from copy import deepcopy
import math
import numpy as np
from . import cross, rules


def split(records):
    # Keep whole buildings out of both consolidation and fitting the vocabulary.
    # Also hold out shared camera sites. Tiny runs use leave-one-building-out only.
    test={r["osm"] for r in records if int(cross.digest(r["osm"])[:8],16)%5==0}
    if len({r["osm"] for r in records})<20:
        test.clear()
    sites={r["cam"] for r in records if r["osm"] in test}
    for r in records:
        r["holdout"]=r["osm"] in test or r["cam"] in sites


def features(level,graph,part):
    """Return a hard compatibility class, then a dimensionless parameter vector."""
    g=graph
    d=g["design"]
    if level==0:
        e=g["elements"][part]
        if e["kind"]=="guard":
            return ("guard",e["style"]),[e["height"]]
        bars=e["bars"] if e.get("barEvidence") else []
        return ("frame",len(bars),len(e["transoms"])),bars+e["transoms"]
    if level==1:
        a=g["assemblies"][part]
        return (a["kind"],bool(a["angle"])),[math.log(a["width"]),math.log(a["height"]),
                                              a["angle"]/40,a["depth"]/2]
    if level==2:
        if part=="pitch":
            return ("pitch",),[math.log(d["pitch"])]
        seq=d["topology"] if part=="across" else g["rhythms"][part]
        word=seq["word"]
        # A cyclic shift is a phase parameter. Never combine opposite slants.
        return (part=="across",seq["mirror"],min(tuple(word[i:]+word[:i]) for i in range(len(word)))),[]
    f=g["family"]
    values=[math.log(d["pitch"]),len(d["stations"])/g["sourceWidth"],
            sum(rules.token(d["topology"],j)=="B" for j in range(len(d["stations"])))/len(d["stations"])]
    if level==3:
        return ("layout",bool(d["ground"])),values
    return (f["name"],f["corners"]>4),values+[math.log(f["storeys"])/2]


def proposals(vocab,records,device):
    import torch
    bins=defaultdict(list)
    for i,group in enumerate(vocab):
        buckets=defaultdict(list)
        level=group["level"]
        for ident,part in group["members"]:
            tag,vector=features(level,records[ident]["graph"],part)
            buckets[tag].append(vector or [0.])
        tag=max(buckets,key=lambda t:len(buckets[t]))
        bins[level,tag].append((i,np.median(buckets[tag],axis=0)))
    matches=[]
    for (level,_),group in bins.items():
        if len(group)<2:
            continue
        vectors=torch.as_tensor(np.array([g[1] for g in group]),device=device,dtype=torch.float32)
        # Bound GPU memory even with thousands of distinct rules.
        for start in range(0,len(group),128):
            distance=torch.cdist(vectors[start:start+128],vectors,p=float("inf"))
            distance.diagonal(offset=start).fill_(float("inf"))
            values,indices=distance.topk(min(3,len(group)-1),largest=False)
            for x,(ds,js) in enumerate(zip(values.tolist(),indices.tolist())):
                for diff,j in zip(ds,js):
                    if diff>(.135,.24,.18,.19,.23)[level]:
                        continue
                    a,b=sorted((group[x+start][0],group[j][0]))
                    matches.append((round(math.exp(-diff),4),a,b))
    return sorted(set(matches),key=lambda p:(-p[0],p[1],p[2]))


def union(a,b,records):
    seen,cams=set(),set()
    members=[]
    for i,p in sorted(a["members"]+b["members"],key=lambda ip:(-records[ip[0]]["quality"],records[ip[0]]["scene"],ip[1])):
        r=records[i]
        if r["osm"] in seen or r["cam"] in cams:
            continue
        seen.add(r["osm"])
        cams.add(r["cam"])
        members.append([i,p])
    return dict(level=a["level"],key=a["key"]+" / "+b["key"],members=members,
                variants=[a["key"],b["key"]])


def verify(group,a,b,records,images,device,pool):
    """Probe a real member of each variant. Keep the two original rules on any veto."""
    from .refit import Judge,colors,compatible
    from .refit_cpu import primitives, candidate
    if len(group["members"])<3:
        return dict(accepted=False,reason="Need three independent sources",checks=0)
    # Choose the most reliable example of each variant, from distinct buildings.
    probes=[]
    for variant in (a,b):
        for i,part in variant["members"]:
            r=records[i]
            if not any(t["osm"]==r["osm"] or t["cam"]==r["cam"] for t in probes):
                probes.append(r)
                break
    if len(probes)<2:
        return dict(accepted=False,reason="Overlapping sources",checks=0)
    results=[]
    for target in probes:
        clean=[(i,p) for i,p in group["members"] if records[i]["osm"]!=target["osm"]
               and records[i]["cam"]!=target["cam"]]
        if len(clean)<2:
            break
        (i,part),_=cross.prototype(clean,records)
        geo=target["geometry"]
        photo,mask=images(target)
        judge=Judge(geo,photo,mask,device)
        if not judge.usable:
            break
        g=target["graph"]
        tones=(g["design"]["wallColor"],colors(photo,mask)[1])
        task=pool.submit(candidate,g,records[i]["graph"],dict(level=group["level"],part=part),geo,tones)
        before=primitives(g,geo)
        result=task.result()
        if result is None:
            proposed=cross.transfer(g,records[i]["graph"],dict(level=group["level"],part=part),geo,tones)
            if proposed!=g:
                break
            after=before
        else:
            after=result[1]
        if not compatible(before,after):
            break
        x,y=judge.scores([before,after])
        results.append(dict(idx=target["idx"],donor=records[i]["idx"],delta=round(y[2]-x[2],4),
                            validationDelta=round(y[1]-x[1],4)))
        if y[2]>x[2]+.0001 or y[1]>x[1]+.0001:
            return dict(accepted=False,reason="Image error increased",checks=len(results),probes=results)
    ok=len(results)==2
    return dict(accepted=ok,reason="Both variants passed" if ok else "Insufficient compatible geometry",
                checks=len(results),probes=results)
