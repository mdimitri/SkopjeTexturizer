"""Local measurements in the rectified camera plane.

A global storey grid is optional. Only repeated, owned openings can seed a
new model. Local estimate-only fits cannot donate rules to other buildings.
"""
from collections import defaultdict
from copy import deepcopy
from statistics import median

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks

from .architecture import runs, paint
from .articulation import Survey


def period(centres, reference):
    """Fit independent repeat spacing while allowing missing storeys."""
    spans=np.diff(sorted(centres))
    direct=spans[(spans>.66*reference)&(spans<1.38*reference)]
    if not len(direct):
        return
    step=float(np.median(direct))
    count=np.clip(np.rint(spans/step),1,3)
    good=np.abs(spans-count*step)<.16*step
    if good.sum()<max(1,.55*len(spans)):
        return
    return float(np.median((spans/count)[good]))


def columns(s):
    # Repeated windows can be joined in the semantic raster. Look for actual
    # piers inside them before falling back to long, mullioned ribbon windows.
    scale=s.sx
    support=s.v.sum(0)
    density=s.open.sum(0)/np.maximum(support,1.5*s.pitch)
    density=gaussian_filter1d(density,max(.75,.05*scale))
    groups=runs(density>.18,round(.13*scale),.51*scale)
    for a,b in groups:
        if b-a<4.3*scale:
            yield a,b
            continue
        minima=find_peaks(-density,prominence=.115,distance=.82*scale)[0]
        cuts=[a]+[int(x) for x in minima if a+.6*scale<x<b-.6*scale and density[x]<.4]+[b]
        for l,r in zip(cuts,cuts[1:]):
            if r-l<=6*scale:
                yield l,r
                continue
            # A band of uninterrupted glass needs structural divisions, not
            # a single forty-metre opening. Demand real vertical boundaries.
            while r-l>6*scale:
                options=[int(x) for x in s.xedges if l+2*scale<x<min(r-.9*scale,l+6*scale)]
                if not options:
                    break
                x=max(options,key=lambda k:s.strength[k]-.025*abs(k-l-4*scale))
                yield l,x
                l=x
            if r-l<6*scale:
                yield l,r


def measurements(s):
    """Measure separate window runs, including on wings with different phases."""
    for left,right in columns(s):
        a,b=s.snap(left,.26),s.snap(right,.26)
        if b-a<.48*s.sx or b>s.limit or b-a<5:
            continue
        cover=s.v[:,a:b].mean(1)
        prob=s.open[:,a:b].mean(1)
        edge=gaussian_filter1d(s.dy[:,a:b].mean(1),max(.65,.015*s.pitch))
        def strength(y):
            return float(edge[max(0,y-round(.11*s.pitch)):y+round(.11*s.pitch)+1].max(initial=0))
        possible=[]
        for t,u in runs((prob>.43)&(cover>.73),round(.045*s.pitch),.24*s.pitch):
            if t<1 or u>=s.end or u-t>1.02*s.pitch:
                continue
            if prob[t:u].mean()<.57 or min(strength(t),strength(u))<6:
                continue
            if s.g[t:u,a:b].std()<7:
                continue
            possible.append((t,u))
        if len(possible)<2:
            continue
        pitch=period([.5*(t+u) for t,u in possible],s.pitch)
        if not pitch or pitch/s.sy<1.8 or pitch/s.sy>5.1:
            continue
        if not .52<pitch/s.pitch<1.46:
            continue
        rail=median(float((s.label[t:u,a:b]==7).mean()) for t,u in possible)>.27
        if rail and b-a<1.15*s.sx:
            continue
        # A long glass ribbon is not a balcony without independent rail evidence.
        if not rail and median((u-t)/pitch for t,u in possible)>.87 and b-a<3*s.sx:
            continue
        cells=[]
        for t,u in possible:
            if u-t<.24*pitch or u-t>1.04*pitch:
                continue
            if rail:
                t=max(0,u-round(.86*pitch))
            p=s.aperture(a,b,t,u,rail,.54,key="measured",localPitch=pitch/s.sy)
            if p:
                cells.append(p)
        if len(cells)>=2:
            yield cells


def intersects(a,b):
    def common(x,w):
        return max(0,min(a[x]+a[w],b[x]+b[w])-max(a[x],b[x]))
    return common("x","w")*common("y","h")/min(a["w"]*a["h"],b["w"]*b["h"])


def supplement(s):
    """Prefer existing detailed bays. Require local support for every insertion."""
    added=0
    for stack in measurements(s):
        first=stack[0]
        mid=first["x"]+.5*first["w"]
        existing=[p for p in s.parts if p["x"]-.12<mid<p["x"]+p["w"]+.12]
        if any(p.get("rail") for p in existing) or any(abs(p.get("plane",0))>.35 for p in existing):
            continue
        # Preserve horizontal separation between a doublet of narrow windows.
        replace=[p for p in existing if not p["type"].startswith("ground")
                 and abs(p["x"]+.5*p["w"]-mid)<.33*first["w"] and p["w"]<1.25*first["w"]]
        swapped=len(stack)>len(replace)+1 and len(stack)>=3
        rest=[p for p in s.parts if p not in replace] if swapped else s.parts
        keep=[]
        for p in stack:
            if any(intersects(p,q)>.12 for q in rest+keep):
                continue
            keep.append(p)
        if len(keep)<2 or (swapped and len(keep)<=len(replace)):
            continue
        if len(rest)+len(keep)>550:
            break
        s.parts[:]=rest+keep
        added+=len(keep)
    return added


def fallback(image,valid,geometry,reason):
    """Permit a local-only preview if the global floor grid failed."""
    wall=geometry["wall"]
    if not wall.get("evidence",{}).get("regions") or valid.mean()<.12:
        return
    if wall["height"]<5 or min(valid.shape)<40:
        return
    color=paint(np.percentile(image[valid][:,::-1],75,axis=0))
    candidate=dict(parts=[],cutoff=0.,pitch=3.15,agreement=0.,wallColor=color,
        localOnly=True,reason=reason,relief=dict(base=0.,baseColor=color,
        strips=[dict(x=0.,w=wall["width"],projection=0.,color=color)]))
    s=Survey(image,valid,geometry,candidate)
    if s.sx<6 or s.sy<6 or not s.open.any():
        return
    supplement(s)
    shadow_stacks(s)
    islands(s)
    bays=defaultdict(list)
    for p in s.parts:
        if p["type"].startswith("ground"):continue
        bays[p["bay"]].append(p)
    if sum(map(len,bays.values()))<3 or (len(bays)<2 and len(s.parts)<5):
        return
    pitch=float(median([p["localPitch"] for p in s.parts if "localPitch" in p] or [3.15]))
    # The grammar stores relative periods within [0.5, 1.5]. A distant
    # secondary wing must not invalidate all other measured runs.
    s.parts[:]=[p for p in s.parts if .51<p.get("localPitch",pitch)/pitch<1.49]
    if sum(not p["type"].startswith("ground") for p in s.parts)<3:
        return
    s.pitch=pitch*s.sy
    candidate["pitch"]=pitch
    s.materials()
    return candidate

def improve(item,image,valid,geometry):
    wall=geometry["wall"]
    if not item["parts"]:
        return fallback(image,valid,geometry,item.get("reason","")) or item
    if not wall.get("evidence",{}).get("regions"):
        return item
    draft=deepcopy(item)
    relief=draft.setdefault("relief",dict(base=0.,baseColor=item["wallColor"],
             strips=[dict(x=0.,w=wall["width"],projection=0.,color=item["wallColor"])]))
    details=relief.get("details",[])
    s=Survey(image,valid,geometry,draft)
    s.panel["details"]=s.details=details
    if min(s.sx,s.sy)<5 or s.pitch<12 or s.panel.get("skins") or s.panel.get("joint"):
        return item
    additions=shadow_stacks(s)+supplement(s)
    if not additions:
        return item
    for p in s.parts:
        if str(p["bay"]).startswith(("measured-","shadow-")):
            mid=p["x"]+.5*p["w"]
            p["plane"]=next((q["projection"] for q in relief["strips"] if q["x"]<=mid<q["x"]+q["w"]),0.)
    draft.pop("trial",None)
    draft.pop("prior",None)
    return draft

def islands(s):
    """Use aligned semantic components without assuming repeated floor spacing."""
    import cv2
    candidates=[]
    for category in (7,3,4,12):
        count,_,boxes,_=cv2.connectedComponentsWithStats((s.label==category).astype(np.uint8))
        for x,y,w,h,area in boxes[1:]:
            x,y,w,h=map(int,(x,y,w,h))
            if not (.53*s.sx<w<7*s.sx and .57*s.sy<h<4.2*s.sy and area>.55*w*h):
                continue
            if min(x,y)<2 or x+w>=s.limit-1 or y+h>=s.h-1:continue
            if category in (4,12) and (y+h)<s.h-2.2*s.sy:continue
            if category==3 and w>4.5*s.sx:continue
            if category==7 and (w<1.38*s.sx or h<.62*s.sy):continue
            a,b=s.snap(x,.2),s.snap(x+w,.2)
            if b-a<.48*s.sx or s.v[y:y+h,a:b].mean()<.91:continue
            # Verify image support independently of classifier confidence.
            step=max(2,round(.16*s.sy))
            def high(bound):
                return s.dy[max(0,bound-step):bound+step,a:b].mean(1).max(initial=0)
            def upright(bound):
                return s.dx[y:y+h,max(0,bound-step):bound+step].mean(0).max(initial=0)
            if min(high(y),high(y+h))<6 or min(upright(a),upright(b))<6:continue
            if s.g[y:y+h,a:b].std()<9:continue
            rail=category==7
            t=y
            if rail:
                t=max(0,min(y,round(y+h-.78*s.pitch)))
                if s.v[t:y+h,a:b].mean()<.83:continue
            p=s.aperture(a,b,t,y+h,rail,.65,key=f"island-{y}",ground=category in (4,12))
            if p:candidates.append(p)
    # Independent openings must share a vertical or horizontal alignment.
    for p in candidates:
        if not any((abs(q["y"]-p["y"])<.34 or abs(q["y"]+q["h"]-p["y"]-p["h"])<.34
                   or abs(q["x"]+.5*q["w"]-p["x"]-.5*p["w"])<.28)
                   and q is not p for q in candidates+s.parts):
            continue
        if not any(intersects(p,q)>.1 for q in s.parts) and len(s.parts)<400:
            s.parts.append(p)


def shadow_stacks(s):
    """Recover stacked slabs where separate risers merge into one segment.

    A broad rhythmic shadow needs a sustained bright horizontal fascia. Do
    not use the silhouette of the ownership mask as a balcony edge.
    """
    from scipy.ndimage import uniform_filter1d,minimum_filter1d
    if s.h<5*s.pitch or s.sx<6 or s.pitch<15:return 0
    safe=minimum_filter1d(s.v.astype(np.uint8),round(.5*s.pitch),axis=0)
    fine=gaussian_filter1d(s.g,s.pitch*.03,axis=0)
    high=fine-gaussian_filter1d(s.g,s.pitch*.145,axis=0)
    power=(high**2*safe).sum(0)/np.maximum(safe.sum(0),.33*s.h)
    contrast=uniform_filter1d(power,max(2,round(s.sx*.43)))
    added=0
    for a,b in runs(contrast>13**2,round(s.sx*.14),1.8*s.sx):
        if b>s.limit or b-a>7*s.sx:continue
        region=s.v[:,a:b].mean(1)>.91
        if region.sum()<3.75*s.pitch:continue
        signal=high[:,a:b].mean(1)*region
        peaks=find_peaks(signal,distance=.65*s.pitch,height=10,prominence=16)[0]
        if len(peaks)<4:continue
        lags=np.arange(round(.69*s.pitch),round(1.34*s.pitch)+1)
        phases=(peaks[:,None,None]-peaks[None,:,None])/lags
        err=abs(phases-phases.round())
        quality=np.maximum(0,1-(err/.2)**2).sum(1)-.5*abs(lags/s.pitch-1)
        anchor,k=np.unravel_index(quality.argmax(),quality.shape)
        pitch=float(lags[k])
        rows=peaks[err[anchor,:,k]<.19]
        if len(rows)<4 or len(rows)<.65*len(peaks):continue
        # The visible extent and origin of each edge are measured separately.
        # Reject spandrels between conventional rows of glass.
        glass=(s.label[region,a:b]==3).mean()
        rails=(s.label[region,a:b]==7).mean()
        if glass+rails<.035 or glass>.48 and rails<.02:continue
        old=[q for q in s.parts if a<(q["x"]+.5*q["w"])*s.sx<b]
        if any(abs(q.get("plane",0))>.35 or q.get("angle") for q in old):continue
        if sum(bool(q.get("rail")) for q in old)>=len(rows)-1:continue
        if b-a<3.6*s.sx and rails<.03:continue
        # A long transverse return to the side of a slab is allowed to be
        # oblique. Limit the front to columns that agree in vertical phase.
        agree=(high[rows,a:b]>7).mean(0)
        spans=runs(agree>.45,round(.33*s.sx),1.6*s.sx)
        if not spans:continue
        l,r=max(spans,key=lambda t:t[1]-t[0])
        if r-l<.48*(b-a):continue
        l,r=a+l,a+r
        if (s.g[region,l:r].mean()>150 and rails<.04) or r-l<1.7*s.sx:continue
        cells=[]
        for y in rows:
            t,u=round(y-.79*pitch),round(y+.06*pitch)
            if t<0 or u>=s.end or not region[t:u].mean()>.87:continue
            if np.percentile(s.g[t:u,l:r],22)>s.g[y,l:r].mean()-26:continue
            p=s.aperture(l,r,t,u,True,.85,key="shadow",localPitch=pitch/s.sy,
                         railEvidence="independent slab rhythm and repeated deep shadow")
            if p:
                p.update(style="panel",infill=s.tone(l,r,y-3,y+3,67) or p["infill"])
                cells.append(p)
        collisions=[q for q in s.parts if any(intersects(p,q)>.16 for p in cells)]
        if len(cells)>=4 and len(collisions)<.65*len(cells) and not any(q["rail"] for q in collisions):
            s.parts[:]=[q for q in s.parts if q not in collisions]+cells
            added+=len(cells)
    return added
