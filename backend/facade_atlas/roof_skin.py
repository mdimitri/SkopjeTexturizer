"""Identify roof skins interrupted by a row of openings in the source image."""
import cv2
import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import find_peaks


def measure(gray,top,sx,sy,sky):
    from .architecture import runs
    w=len(top)
    if sx<10 or sy<10 or sky.sum()<sx*2:
        return []
    # Height-align the skyline. A possible standing-seam panel has fine
    # vertical texture BOTH above and below a contrasting opening band.
    r=max(3,round(.58*sx))
    cols=np.arange(w)
    rows=top[None]+np.arange(0,4,.04)[:,None]*sy
    sample=gray[rows.round().astype(int).clip(0,len(gray)-1),cols]
    edge=uniform_filter1d(abs(sample[2:]-sample[:-2]),2*r+1,axis=1)
    sig=uniform_filter1d(sample,2*r+1,axis=1)
    waves=abs(sample-uniform_filter1d(sample,max(3,round(.22*sx)),axis=1))
    across=abs(np.diff(sample,axis=0))
    def seam(a,b):
        high=uniform_filter1d(waves[a:b].mean(0),2*r+1)
        cross=uniform_filter1d(across[a:b-1].mean(0),2*r+1)
        return (high>1.6)&(high>cross*.83)
    head=sig[6:20].mean(0)
    candidate=seam(6,20)&(sig[6:20].std(0)<11)&(head<158)&sky
    candidate&=(edge[21:35].max(0)>15)&(edge[36:51].max(0)>12)
    if not candidate.any():
        return []
    result=[]
    for i in range(52,85):
        tail=sig[i-15:i-4]
        consistent=seam(i-16,i-4)&(abs(head-tail.mean(0))<17)&(tail.std(0)<11)
        strength=edge[i-1]
        result.append(np.where(consistent&candidate&(strength>17)&(rows[i]<len(gray)-1),strength,0))
    votes=np.stack(result)
    sections=[]
    for a,b in runs(votes.max(0)>0,round(.42*sx),1.25*sx):
        value=votes[:,a:b]
        peak=uniform_filter1d(value.sum(1),5).argmax()
        support=value[max(0,peak-3):peak+4].max(0)>0
        if support.sum()<sx*1.1:
            continue
        indices=np.flatnonzero(support)
        x=int(a+indices[0])
        u=int(a+indices[-1])+1
        if u-x<1.3*sx or support.sum()<.46*(u-x):
            continue
        # A local transition in the central row supports a punched opening.
        # Estimate its repetition from the signal, never copy a front-floor count.
        mid=sample[23:47,x:u]
        vertical=abs(np.diff(mid,axis=1)).mean(0)
        markers=find_peaks(uniform_filter1d(vertical,3),prominence=2,distance=max(3,.8*sx))[0]
        if len(markers)==0:
            continue
        first=21+int(edge[21:35,x:u].mean(1).argmax())
        last=36+int(edge[36:51,x:u].mean(1).argmax())
        sections.append(dict(l=x/sx,r=u/sx,drop=round((52+int(peak))*.04,2),
            start=round(first*.04,2),end=round(last*.04,2),edges=[float((x+p)/sx) for p in markers],
            color="#%02x%02x%02x"%tuple(np.clip(np.median(head[x:u])*np.array([.97,.99,1.05]),42,185).astype(int))))
    return sections


def panels(strips,parts,measurements,eye,distance):
    # Clip each section to the visible upper bays. An open terrace interrupts
    # the cladding even if its rail shares the same horizontal edge.
    sections=[]
    for m in measurements:
        left,right=m["l"],m["r"]
        ranges=[(left,right)]
        for p in parts:
            if not p.get("rail"):
                continue
            z=p.get("plane",0)+p["d"]
            factor=distance/max(.5*distance,distance-z)
            a=eye+(p["x"]-eye)*factor-.10
            b=a+p["w"]*factor+.20
            ranges=[r for l,u in ranges for r in [(l,min(a,u)),(max(b,l),u)] if r[1]-r[0]>1.45]
        for a,b in ranges:
            # Infer a bounded slope from the observed drop. Exact pitch and
            # seam spacing cannot be measured reliably in a single view.
            span=b-a
            matched=[s for s in strips if s.get("roof") and s["x"]<b and s["x"]+s["w"]>a]
            if not matched or any(s.get("estimated") for s in matched):
                continue
            markers=[v for v in m["edges"] if a<=v<=b]
            if not markers:
                continue
            dx=np.diff(markers)
            pitch=float(np.median(dx[(dx>1.10)&(dx<2.1)])) if np.any((dx>1.10)&(dx<2.1)) else 1.55
            # Discount seam peaks near the outer return or an adjoining balcony.
            usable=[v for v in markers if a+.53<v<b-.12]
            count=max(1,min(9,len(usable) or 1,round(span/pitch)))
            if len(markers)==2 and span>=2 and markers[1]-markers[0]>1.05:
                count=2
            # Divide the measured band between the pier edges. The internal
            # frame size is a prior. Keep cheeks, jambs and sill three dimensional.
            width=span/count
            if width<.82:
                continue
            center=eye+((a+b)*.5-eye)*(1-.56/distance)
            span=min(span,2*(center-min(s["x"] for s in matched)),
                     2*(max(s["x"]+s["w"] for s in matched)-center))
            if span<.75*count:
                continue
            sections.append(dict(x=center-span/2,w=span,count=count,drop=m["drop"],
                        start=m["start"],end=max(m["start"]+.64,m["end"]),color=m["color"],
                        slope=.48,source="aligned upper/lower seam bands",estimated=True))
    return sections


def covering(gray,colors,top,sky,sx,sy):
    """Measure the first eave break separately from the deeper window surround."""
    if sy<10 or sx<10:
        return []
    from .architecture import runs
    y=top[None]+np.arange(0,1.8,.04)[:,None]*sy
    x=np.arange(len(top))
    samples=gray[y.round().astype(int).clip(0,len(gray)-1),x]
    rows=samples[5:19]
    width=max(5,round(.83*sx))
    rib=abs(rows-uniform_filter1d(rows,max(3,round(.22*sx)),axis=1))
    texture=uniform_filter1d(rib.mean(0),width)
    cross=uniform_filter1d(abs(np.diff(rows,axis=0)).mean(0),width)
    line=uniform_filter1d(abs(samples[2:]-samples[:-2]),width,axis=1)
    peak=line[17:36].max(0)
    where=line[17:36].argmax(0)+18
    confident=sky&(texture>1.55)&(texture>cross*.79)&(peak>16)&(rows.mean(0)<170)
    result=[]
    for a,b in runs(confident,round(sx*.64),sx*1.1):
        ids=np.flatnonzero(confident[a:b])+a
        if not len(ids):
            continue
        drop=float(np.median(where[ids]))
        ids=ids[abs(where[ids]-drop)<5]
        if len(ids)<.54*(b-a):
            continue
        tint=np.median(colors[y[7:17,ids].round().astype(int).clip(0,len(gray)-1),ids],axis=(0,1))
        result.append(dict(l=a/sx,r=b/sx,drop=round(drop*.04,2),
                           color="#%02x%02x%02x"%tuple(np.clip(tint,35,194).astype(int))))
    return result


def link(strips,segments,skins,eye,distance):
    """Close small gaps in an observed, repeating upper band, including returns."""
    if not segments:
        return
    total=sum(v["r"]-v["l"] for v in segments)
    # Isolated short highlights and parapet edges do not establish cladding.
    if not skins and (total<5 or max(s["r"]-s["l"] for s in segments)<2.8):
        return
    median=float(np.median([v["drop"] for v in segments]))
    for s in strips:
        roof=s.get("roof")
        if not roof:
            continue
        scale=distance/max(.5*distance,distance-s["projection"])
        l=eye+(s["x"]-eye)*scale
        r=l+s["w"]*scale
        nearby=min(segments,key=lambda q:max(0,q["l"]-r,l-q["r"]))
        gap=max(0,nearby["l"]-r,l-nearby["r"])
        direct=gap<=.2 and min(r,nearby["r"])-max(l,nearby["l"])>.28*(r-l)
        if not direct:
            # At a recessed edge a dark, oblique return can hide the seam
            # signal. Require evidence on both flanks before spanning that gap.
            bracket=any(q["l"]<l for q in segments) and any(q["r"]>r for q in segments)
            if not (skins and bracket and gap<3.6 and r-l<6.5) and gap>.48:
                continue
        roof["cover"]=dict(drop=nearby["drop"] if direct else median,
                           color=nearby["color"],inferred=not direct,
                           outset=.48,source="upper rib and eave profile" if direct else "linked adjacent eaves")


def finishes(strips,skins):
    """Share one standing-seam specification across a connected roof run.

    Depth steps, opening cutouts and highlights do not split the material.
    Leave a new run across unsupported gaps or a strong colour boundary.
    """
    runs=[]
    for s in sorted(strips,key=lambda v:v["x"]):
        cover=s.get("roof",{}).get("cover")
        if not cover:
            continue
        rgb=np.array(list(bytes.fromhex(cover["color"][1:])),float)
        if (not runs or s["x"]>runs[-1]["right"]+.025 or
                np.max(abs(rgb-runs[-1]["first"]))>58):
            runs.append(dict(left=s["x"],first=rgb,tones=[]))
        run=runs[-1]
        run["right"]=s["x"]+s["w"]
        if not cover["inferred"]:
            run["tones"].append(rgb)
        cover["finish"]=len(runs)-1
    results=[]
    for i,run in enumerate(runs):
        tint=np.median(run["tones"] or [run["first"]],axis=0)
        # Pitch and physical seam spacing remain editable priors.
        results.append(dict(color="#%02x%02x%02x"%tuple(tint.astype(int)),
                            runPerDrop=.17,spacing=.205,estimated=True))
        for skin in skins:
            if run["left"]<=skin["x"]+.5*skin["w"]<run["right"]:
                skin["finish"]=i
    return results

def edge_profiles(mask,warp,top,sky,extra,sx,sy):
    """Trace the side silhouette beyond the surveyed rectangle at both ends."""
    if sx<9 or sy<9 or sky.sum()<4*sx:
        return []
    width=len(top)
    pad=round(2.6*sx)
    transform=warp.copy()
    transform[:,2]-=pad*warp[:,0]+extra*warp[:,1]
    result=[]
    extended=cv2.warpPerspective(mask,transform,(width+2*pad,extra+round(6*sy)),
                                 flags=cv2.WARP_INVERSE_MAP|cv2.INTER_NEAREST)>127
    for side in (-1,1):
        ids=np.flatnonzero(sky)
        edge=ids[0 if side<0 else -1]
        y0=int(np.median(top[ids[abs(ids-edge)<1.5*sx]]))
        col=pad+edge
        outer=np.arange(-round(2.2*sx),round(1.7*sx))
        rows=y0+np.rint(np.arange(0,5.6,.08)*sy).astype(int)
        at=extended[rows.clip(0,len(extended)-1)[:,None],col+side*outer]
        hit=at[:,::-1].argmax(1)
        if (hit==0).mean()>.2 or at.mean(1).min()<.15:
            continue
        x=uniform_filter1d(outer[::-1][hit]/sx,5)
        shoulder=16+int(x[16:32].argmin())
        end=32+int(x[32:57].argmax())
        gain=x[end]-max(x[shoulder],np.median(x[-9:]))
        if gain<.28 or end-shoulder<9:
            continue
        result.append(dict(side=side,x=round(float(edge/sx),3),drop=round(end*.08,3),
                           flare=round(float(np.clip(x[end]-x[shoulder],.32,1.5)),3)))
    return result


def wraps(panel,profiles):
    if not panel["skins"]:
        return
    zones=[s for s in panel["strips"] if s.get("roof",{}).get("cover")]
    if not zones:
        return
    for p in profiles:
        side=p["side"]
        s=zones[0 if side<0 else -1]
        edge=s["x"]+(s["w"] if side>0 else 0)
        if abs(edge-p["x"])>1.3:
            continue
        cover=s["roof"]["cover"]
        if p["drop"]>cover["drop"]+.7:
            cover["wrap"]=dict(side=side,drop=p["drop"],flare=p["flare"],
                               length=round(min(4,p["drop"]*.85),2),source="side silhouette",estimated=True)
