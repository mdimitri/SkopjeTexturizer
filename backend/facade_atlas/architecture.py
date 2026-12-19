"""Single-view architectural hypotheses, in metres in the rectified wall frame.

Recover a repeated floor pitch and phase, split apertures by their profiles across
storeys, then fit a bank of projected rail / slab edges on the actual observations.
Depth is a bounded prior unless parallax supports a slope. Never infer a hidden bay.
"""
from concurrent.futures import ThreadPoolExecutor
import math
import warnings

import cv2
import numpy as np


def runs(binary, gap, minimum):
    signal = np.asarray(binary, np.uint8)[None]
    signal = cv2.morphologyEx(signal, cv2.MORPH_CLOSE, np.ones((1, max(1, gap)), np.uint8))
    limits = np.flatnonzero(np.diff(np.r_[0,signal[0],0]))
    return [(int(a),int(b)) for a,b in limits.reshape(-1,2) if b-a >= minimum]


def grid(gray, valid, floors):
    h,w = gray.shape
    expected = h/floors
    if floors<2 or expected<12 or w<24:
        return
    # Contrast across a small vertical span, ignoring mask boundaries.
    span = max(1, round(expected*.035))
    edge = np.zeros_like(gray)
    edge[span:-span] = (gray[:-2*span]-gray[2*span:])*(valid[:-2*span]&valid[2*span:])
    edge = np.sign(edge)*np.maximum(0,np.abs(edge)-14)
    lags = range(max(8,round(expected*.84)),round(expected*1.16)+1)
    def agreement(i):
        a,b = edge[i:],edge[:-i]
        return (a*b).sum()/max(1,math.sqrt(float((a*a).sum())*float((b*b).sum())))
    with ThreadPoolExecutor(max_workers=4) as pool:
        scores = list(pool.map(agreement,lags))
    i = int(np.argmax(scores))
    if scores[i]<.06:
        return
    pitch = lags[i]
    if 0<i<len(scores)-1:
        a,b,c=scores[i-1:i+2]
        pitch += .5*(a-c)/min(-1.e-6,a+c-2*b)
    # Vote for pairs of horizontal lines with opposite polarity on the same columns.
    period = round(pitch)
    rows = np.arange(h)
    phase = np.rint(rows/pitch*period).astype(int)%period
    up = np.bincount(phase, np.maximum(edge,0).sum(axis=1),minlength=period)
    down = np.bincount(phase, np.maximum(-edge,0).sum(axis=1),minlength=period)
    _,top,tall = max((up[t]+down[(t+dh)%period],t,dh) for t in range(period)
                      for dh in range(round(.34*period),round(.73*period)))
    centers = np.arange((top+tall/2)*pitch/period-pitch,h,pitch)
    centers=centers[(centers>.43*pitch)&(centers<h-1.22*pitch)]
    if not len(centers):
        return
    return pitch,centers,tall/period,round(float(scores[i]),3)


def median(values, axis=0):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore",RuntimeWarning)
        return np.nanmedian(values,axis=axis)


def columns(gray,valid,pitch,centers,tall,scale):
    h,w=gray.shape
    offsets=np.linspace(-.46,.46,47)
    rows=np.clip(np.rint(centers[:,None]+pitch*offsets).astype(int),0,h-1)
    stack=np.where(valid[rows],gray[rows],np.nan)
    typical=median(stack)
    def band(lo,hi):
        return median(typical[(offsets>=lo)&(offsets<=hi)])
    mid=band(-.16,.16)
    above=band(-.45,-tall/2-.025)
    below=band(tall/2+.025,.45)
    cover=np.isfinite(stack).mean(axis=1)
    supported=(cover>.72).sum(axis=0)>=min(2,len(centers))
    wall=float(np.percentile(gray[valid],85))
    contrast=max(18,.17*wall)
    window = (above-mid>contrast)&(below-mid>contrast*.62)&supported
    window &= (above>wall-contrast*1.15)&(below>wall-contrast*1.15)
    head=band(-tall/2-.09,-tall/2-.015)-band(-tall/2+.015,-tall/2+.09)
    sill=band(tall/2+.015,tall/2+.09)-band(tall/2-.09,tall/2-.015)
    window &= (head+sill>contrast*1.25)
    def clean(binary):
        return cv2.medianBlur(binary.astype(np.uint8)[None],max(3,round(.055*scale)*2+1))[0].astype(bool)
    wins = runs(clean(window),round(scale*.17),scale*.51)
    extended=(mid<wall-contrast)&((below<wall-contrast*.87)|(above<wall-contrast*1.2))&supported
    for a,b in wins:
        extended[a:b]=False
    balconies = runs(clean(extended),round(scale*.22),scale*1.27)
    # Repeated, narrow horizontal highlights across the middle of a dark bay
    # are an independent cue for open metal rails above a solid parapet.
    strength=np.zeros(gray.shape,np.float32)
    strength[1:-1]=np.maximum(0,gray[1:-1]-np.maximum(gray[:-2],gray[2:]))
    strength *= valid
    span=max(3,round(.77*scale))
    averaged=cv2.blur(strength,(span,1))
    peak=np.array([averaged[round(y-.16*pitch):round(y+.13*pitch)+1].max(0) for y in centers])
    rail_support=(peak>19).sum(0)>=max(2,round(len(centers)*.32))
    rails=runs(rail_support&supported,round(.24*scale),1.05*scale)
    rails=[(max(0,a-round(scale*.18)),min(w,b+round(scale*.18))) for a,b in rails if b-a<6*scale]
    def separate(interval):
        a,b=interval
        return not any(x<b and y>a for x,y in rails)
    return list(filter(separate,wins)),list(filter(separate,balconies)),wall,rails


def rail_edges(gray,valid,regions,pitch,device):
    """Match coherent dark-to-light fascia edges at different slopes in parallel."""
    import torch
    import torch.nn.functional as F
    if not regions:
        return []
    h,w=gray.shape
    image=torch.as_tensor(np.stack([gray,valid]),device=device,dtype=torch.float32)[None]
    slopes=torch.linspace(-.38,.38,31,device=device)[None,:,None,None]
    offsets=torch.linspace(.065,.48,34,device=device)[None,None,:,None]
    axis=torch.linspace(-.42,.42,23,device=device)[None,None,None,:]
    output=[]
    for start in range(0,len(regions),48):
        a,b,y=torch.as_tensor(regions[start:start+48],device=device,dtype=torch.float32).T[:,:,None,None,None]
        x=(a+b)*.5+axis*(b-a)
        row=y+pitch*offsets+(b-a)*axis*slopes
        def sample(d):
            points=torch.stack([x.expand_as(row)*2/(w-1)-1,(row+d*pitch)*2/(h-1)-1],-1)
            return F.grid_sample(image,points.reshape(1,-1,23,2),align_corners=True).reshape(2,*row.shape)
        top,m1=sample(-.028)
        base,m2=sample(.035)
        inside,m3=sample(-.16)
        response=((base-top)*.8+(base-inside)*.2).clamp(-25,120)
        votes=(response*m1*m2*m3).mean(-1)-slopes[...,0].abs()*18
        best=votes.amax(-1)
        slope=best.argmax(1)
        idx=torch.arange(len(slope),device=device)
        offset=votes[idx,slope].argmax(1)
        output.extend(torch.stack([slopes.flatten()[slope],offsets.flatten()[offset],
                                   best[idx,slope],best[idx,slope]-best[:,15]],1).cpu().tolist())
    return output


def paint(rgb):
    return "#%02x%02x%02x" % tuple(np.clip(rgb,0,255).astype(int))



def shifted_windows(gray, valid, pitch, centers, sx, occupied):
    """Also vote independently for wings whose window heads have a different phase."""
    h,w=gray.shape
    period=round(pitch)
    rows=np.arange(h)
    phase=np.rint((rows-centers[0])/pitch*period).astype(int)%period
    allowed=rows<centers[-1]+.45*pitch
    # Fold all observed storeys to a single profile per column.
    profile=np.array([median(np.where(valid[idx],gray[idx],np.nan)) if idx.any() else np.full(w,np.nan)
                      for idx in [(phase==k)&allowed for k in range(period)]])
    blurred=cv2.GaussianBlur(np.nan_to_num(profile,nan=180).astype(np.float32),(3,3),0)
    head=np.roll(blurred,max(1,round(period*.06)),axis=0)-np.roll(blurred,-max(1,round(period*.06)),axis=0)
    votes=[]
    for ratio in (.39,.45,.51,.57,.63):
        offset=round(period*ratio/2)
        top,bottom=np.roll(head,offset,axis=0),-np.roll(head,-offset,axis=0)
        votes.append(np.minimum(top,bottom)*.7+(top+bottom)*.15)
    votes=np.array(votes)
    good=(votes.max(axis=(0,1))>22)&(valid[allowed].sum(axis=0)>pitch*1.6)
    for a,b in occupied:
        good[max(0,a-2):b+2]=False
    for a,b in runs(good,round(.16*sx),.52*sx):
        if b-a>4*sx:
            continue
        scores=votes[:,:,a:b].mean(axis=-1)
        level,phase=np.unravel_index(scores.argmax(),scores.shape)
        if scores[level,phase]>22:
            shift=phase if phase<period/2 else phase-period
            yield a,b,float(shift),float(.39+level*.06)


def ground_front(rgb,gray,valid,limit,sx,sy):
    """Derive lower glazing runs from persistent vertical breaks and lintel colour."""
    h,w=gray.shape
    y0=round(h-limit*sy)
    if limit<2.2 or limit>6.5:
        return []
    lo,hi=round(y0+.24*(h-y0)),round(y0+.8*(h-y0))
    keep=valid[lo:hi].mean(0)>.72
    edge=np.abs(np.diff(gray[lo:hi],axis=1))
    response=(edge>24).mean(0)
    out=[]
    for a,b in runs(keep,2,1.4*sx):
        breaks=[a]
        for x in sorted(range(a+1,b-1),key=lambda x:-response[x]):
            if response[x]<.4:
                break
            if min(abs(x-t) for t in breaks+[b])>.58*sx:
                breaks.append(x)
        if len(breaks)<3:
            continue
        line=sorted(breaks+[b])
        for x,u in zip(line,line[1:]):
            if (u-x)/sx>6.5:
                continue
            tone=np.median(rgb[lo:hi,x:u],axis=(0,1))
            lintel=rgb[round(y0+(h-y0)*.15):lo,x:u]
            fascia=paint(np.median(lintel,axis=(0,1)))
            depth=.7 if np.mean(tone)<80 else .13
            key=f"entry-{x}"
            out.append(dict(bay=key,cell=key,role="opening",type="ground.glazing",frame="#433f3a",
                            x=x/sx,y=.12,w=(u-x)/sx,h=limit*.85,z=-depth,d=.1,angle=0,rail=False,
                            color=paint(tone),fascia=fascia,panes=max(1,round((u-x)/sx/1.65))))
    return out

def detect(image, mask, geometry, floors, device="cuda", compare=None):
    from .articulation import enhance
    item=_detect(image,mask,geometry,floors,device,compare)
    output=enhance(item,geometry,image,mask>0)
    if output is not item and compare:
        output["prior"]=item
    from .local_bays import improve
    local=improve(output,image,mask>0,geometry)
    if local is not output and output["parts"] and compare:
        # Keep the original solution available for the final camera veto.
        selected=compare(output,local)
        if "prior" in output:
            selected["prior"]=output["prior"]
        selected["localBays"]=selected["comparison"]
    else:
        selected=local
    if selected["parts"] and geometry["wall"].get("evidence",{}).get("regions"):
        from .framing import adjust
        framed=adjust(selected,geometry,image,mask>0)
        if framed is not selected and compare:
            framed["unframed"]=selected
        return framed
    return selected


def _detect(image, mask, geometry, floors, device="cuda", compare=None):
    rgb=image[:,:,::-1]
    gray=cv2.cvtColor(image,cv2.COLOR_BGR2GRAY).astype(np.float32)
    valid=mask>0
    h,w=gray.shape
    wall=geometry["wall"]
    sx,sy=w/wall["width"],h/wall["height"]
    grid_fit=grid(gray,valid,floors)
    if not grid_fit:
        return dict(parts=[],reason="No reliable repeated storey spacing")
    pitch,centers,tall,agreement=grid_fit
    wins,bal,light,rails=columns(gray,valid,pitch,centers,tall,sx)
    facade=paint(np.percentile(rgb[valid],85,axis=0))
    cam=geometry["camera"]
    outline=geometry["footprint"]
    a,b=outline[wall["face"]],outline[(wall["face"]+1)%len(outline)]
    dx,dz=np.subtract(b,a)/wall["width"]
    distance=abs((cam["x"]-a[0])*dz-(cam["z"]-a[1])*dx)
    def seen(left,right,y):
        return valid[round(y-.37*pitch):round(y+.37*pitch),left:right].mean()>.73
    regions=[(a,b,float(y)) for a,b in bal if (b-a)/sx<8 for y in centers if seen(a,b,y)]
    if device=="auto":
        import torch
        device="cuda" if torch.cuda.is_available() else "cpu"
    edges=rail_edges(gray,valid,regions,pitch,device)
    evidence=dict(zip(regions,edges))
    features=[]
    def opening(a,b,y,index,terrace,edge=None):
        width=(b-a)/sx
        rise=pitch/sy
        center=(h-y)/sy
        height=rise*(.89 if terrace else tall)
        bottom=center-height*.5
        pane=rgb[round(y-.16*pitch):round(y+.14*pitch),a:b]
        tone=np.median(pane,axis=(0,1))
        bay=f"arch-{a}"
        item=dict(bay=bay,cell=f"{bay}-{index}",role="opening",type="window.recessed",
                  x=a/sx,y=bottom,w=width,h=height,z=-.16,d=.08,angle=0,rail=False,
                  color=paint(tone),frame=facade,panes=max(1,min(6,round(width/.85))))
        if terrace:
            slope,offset,strength,gain=edge
            # A horizontal edge at variable depth projects to a sloping line.
            # Near the horizon the inversion is ill-conditioned. Keep it straight.
            above=bottom-cam["y"]
            depth=.68
            if above>3:
                projected=center-offset*rise-cam["y"]
                depth=float(np.clip(distance*(1-above/max(.01,projected)),.38,1.3))
            angle=0
            if above>2 and gain>2 and abs(slope)>.045:
                tangent=slope*distance/max(above,3.)
                limit=min(.52,1.75*depth/width)
                angle=math.degrees(math.atan(np.clip(tangent,-limit,limit)))
            # Look for a rail line above the fascia and a contrasting infill.
            yy=round(y+pitch*offset)
            strip=gray[max(0,yy-round(.32*pitch)):yy,a:b]
            rail_light=np.median(strip)
            bars=np.abs(np.diff(strip,axis=1)).mean(0)
            style="pickets" if (bars>23).sum()>=max(5,width*3) else "panel"
            item.update(type="balcony.angled" if angle else "balcony.loggia",z=-.78,d=depth,
                        angle=angle,rail=True,style=style,railEvidence="inferred from slab and infill",railHeight=float(min(1.05,rise*.31)),
                        infill=paint(np.array([.88,.97,1.12])*np.clip(rail_light,65,190)),
                        edge=round(strength,1),slope=round(slope,3))
        for k in ("x","y","w","h","d","angle"):
            item[k]=round(float(item[k]),4)
        return item

    for a,b in rails:
        for i,y in enumerate(centers):
            if not seen(a,b,y):
                continue
            item=opening(a,b,y,i,True,(0.,.39,0.,0.))
            # The bright repeated rail tops are a separate signal from the slab slope.
            item.update(style="horizontal",railHeight=1.04,railEvidence="repeated horizontal edges",
                        infill=paint(np.median(rgb[round(y+.17*pitch):round(y+.32*pitch),a:b],axis=(0,1))))
            features.append(item)
    for a,b in bal:
        supported=[e for (x,_,_),e in evidence.items() if x==a and e[2]>24 and e[1]>.255]
        # A narrow, flat, low-contrast band is more likely a window than a terrace.
        if len(supported)<2 or ((b-a)/sx<1.95 and
            sum(abs(e[0])>.065 and e[3]>4 for e in supported)<max(2,len(supported)*.35)):
            continue
        for i,y in enumerate(centers):
            e=evidence.get((a,b,float(y)))
            if e and e[2]>19 and e[1]>.24:
                features.append(opening(a,b,y,i,True,e))
    for a,b in wins:
        if (b-a)/sx>6:
            continue
        for i,y in enumerate(centers):
            if not seen(a,b,y):
                continue
            patch=gray[round(y-.18*pitch):round(y+.18*pitch),a:b]
            if np.median(patch)>light-17:
                continue
            features.append(opening(a,b,y,i,False))
    occupied=[(round(p["x"]*sx),round((p["x"]+p["w"])*sx)) for p in features]
    for a,b,shift,tall in shifted_windows(gray,valid,pitch,centers,sx,occupied):
        for i,y in enumerate(centers+shift):
            if y<.4*pitch or not seen(a,b,y):
                continue
            if np.median(gray[round(y-.14*pitch):round(y+.14*pitch),a:b])<light-20:
                features.append(opening(a,b,y,i,False))
    # Narrow shadows beside a loggia often come from fixtures or return walls.
    terraces=[p for p in features if p["rail"]]
    def side_shadow(p):
        return p["type"]=="window.recessed" and p["w"]<.49*p["h"] and any(
            abs(b["y"]-p["y"])<1 and min(abs(p["x"]+p["w"]-b["x"]),abs(p["x"]-b["x"]-b["w"]))<.3
            for b in terraces)
    features=[p for p in features if not side_shadow(p)]
    from .relief import reconstruct
    from .massing import resolve
    structured=reconstruct(rgb,gray,valid,geometry,grid_fit,device,features)
    if structured:
        structured=resolve(structured,geometry)
    if len(features)<2 and structured:
        return structured
    if len(features)<2:
        return dict(parts=[],reason="No supported repeated apertures")
    cutoff=max(0.,float((h-centers[-1]-.5*pitch)/sy))
    ground=ground_front(rgb,gray,valid,cutoff,sx,sy)
    if ground:
        features.extend(ground)
        cutoff=0.
    original=dict(parts=features,wallColor=facade,cutoff=round(cutoff,4),
                pitch=round(float(pitch/sy),3),agreement=agreement,device=device)
    original=resolve(original,geometry)
    if structured and compare:
        return compare(original,structured)
    return structured or original
