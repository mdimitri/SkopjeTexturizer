"""Seek independent floor rhythms behind the principal facade plane."""
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.signal import find_peaks


def bands(gray,valid,sx,pitch,lo,end,device,weak=False):
    """Vote for repeated parapet ridges without copying the front floor phase."""
    import torch
    import torch.nn.functional as F
    from .architecture import runs
    # Crop before all shifts so masked/border pixels cannot complete a cycle.
    y0=max(0,lo-round(.24*pitch))
    y1=min(len(gray),end+round(.31*pitch))
    image=torch.as_tensor(gray[y0:y1],dtype=torch.float32,device=device)
    mask=torch.as_tensor(valid[y0:y1],device=device).float()
    r=max(1,round(.19*sx))
    def avg(x):
        return F.avg_pool1d(x[None],2*r+1,1,r)[0]
    mass=avg(mask)
    p=avg(image*mask)/mass.clamp_min(.01)
    y=torch.arange(len(p),device=device)[:,None]
    ok=(y>=lo-y0)&(y<end-y0)&(mass>.86)
    def sample(t):
        k=round(t*pitch)
        ok.logical_and_((y+k>=0)&(y+k<len(p))&(mass.roll(-k,0)>.86))
        return p.roll(-k,0)
    lip=p-torch.maximum(sample(-.08),sample(.08))
    apron=(sample(.25)+sample(.30)-sample(.10)-sample(-.10))*.5
    strength=lip*.65+apron*.35
    score=torch.where(ok&(lip>(6 if weak else 11))&(apron>16)&(strength>(15 if weak else 24)),strength,0.)
    # One column may vote once per level, even for a thick bright slab.
    dist=max(1,round(.11*pitch))
    peaks=F.max_pool1d(score.T[None],2*dist+1,1,dist)[0].T.clamp_max(65)
    quorum=torch.zeros(score.shape[1],dtype=torch.bool,device=device)
    for lag in np.unique(np.rint(np.arange(.72,.965,.025)*pitch).astype(int)):
        if len(p)<=3*lag:
            continue
        votes=F.pad(peaks,(0,0,0,int(lag))).unfold(0,int(4*lag+1),1)[:,:,::int(lag)]
        quorum|=(((votes>0).sum(-1)>=(3 if weak else 4))&(votes.sum(-1)>(100 if weak else 150))).any(0)
    ranges=runs(quorum.cpu().numpy(),max(2,round(.16*sx)),max(5,.25*sx))
    if not ranges:
        return []
    score=score.cpu().numpy()
    def fit(interval):
        a,b=interval
        if b-a>1.8*sx:
            return
        signal=score[:,a:b].mean(1)
        hits=find_peaks(signal,distance=.51*pitch,height=12)[0]
        if len(hits)<3:
            return
        best=None
        for start in hits:
            for step in np.arange(.72*pitch,.97*pitch,1):
                levels=np.rint((hits-start)/step)
                good=np.abs(hits-start-levels*step)<.125*pitch
                if good.sum()<3 or len(np.unique(levels[good]))!=good.sum() or np.diff(levels[good]).max()>2:
                    continue
                rows=hits[good]
                slope,offset=np.polyfit(levels[good],rows,1)
                if not .69*pitch<slope<.96*pitch:
                    continue
                value=signal[rows].clip(max=60).sum()-3*np.abs(rows-offset-slope*levels[good]).sum()
                if best is None or value>best[0]:
                    best=value,float(slope),rows+y0
        if best:
            return a,b,best[1],best[2]
    with ThreadPoolExecutor(max_workers=4) as pool:
        return [r for r in pool.map(fit,ranges) if r]


def deepen(features,panel,gray,valid,geometry,pitch,lo,end,device,band,tint,frame):
    wall=geometry["wall"]
    cam=geometry["camera"]
    outline=geometry["footprint"]
    h,w=gray.shape
    sx,sy=w/wall["width"],h/wall["height"]
    j=wall["face"]
    a=np.asarray(outline[j])
    unit=(np.asarray(outline[(j+1)%len(outline)])-a)/wall["width"]
    delta=np.array([cam["x"],cam["z"]])-a
    distance=float(abs(unit[0]*delta[1]-unit[1]*delta[0]))
    eye=float(unit@delta)
    if distance<2 or end-lo<3.6*pitch:
        return
    tracks=bands(gray,valid,sx,pitch,lo,end,device)
    evidence=wall.get("evidence",{})
    depths=evidence.get("depth",[])
    if tracks and depths:
        # Only relax a weak bay if a strong neighbour, its phase, and a
        # separately estimated depth depression agree. Never mirror a blind gap.
        strong=list(tracks)
        for t in bands(gray,valid,sx,pitch,lo,end,device,weak=True):
            x,u,step,rows=t
            if any(x<r and u>l for l,r,_,_ in tracks):
                continue
            near=[s for s in strong if abs(s[2]-step)<pitch*.055
                  and .16*sx<max(s[0]-u,x-s[1])<1.6*sx
                  and (np.abs(rows[:,None]-s[3]).min(1)<.115*pitch).sum()>=3]
            if not near:
                continue
            z=depths[min(len(depths)-1,int((x+u)*.5/w*len(depths)))]
            if z is not None and z<-.018:
                tracks.append(t)
        tracks.sort(key=lambda t:t[0])
    # A reduced period on a single dark window is ambiguous. Require corroboration
    # in adjacent columns, a separating pier and co-visible horizontal edges.
    groups=[]
    for track in tracks:
        x,u,step,rows=track
        if groups:
            l,r,previous,hits=groups[-1][-1]
            aligned=(np.abs(rows[:,None]-hits).min(1)<.135*pitch).sum()
            if .16*sx<x-r<1.6*sx and abs(previous-step)<pitch*.085 and aligned>=3:
                groups[-1].append(track)
                continue
        groups.append([track])
    for group in groups:
        if len(group)<2:
            continue
        ratio=float(pitch/np.median([t[2] for t in group]))
        setback=distance*(ratio-1)
        if not .45<setback<min(9.,wall["height"]*.5):
            continue
        def world(pixel):
            return eye+(pixel/sx-eye)*ratio
        # Carve the union of back and front intervals. A cut at the back
        # alone lets the near return occlude the very stack we observed.
        left=min(world(group[0][0]),group[0][0]/sx)-.19
        right=max(world(group[-1][1]),group[-1][1]/sx)+.19
        if left<0 or right>wall["width"]:
            continue
        def overlaps(p):
            return (not p["type"].startswith("ground") and p["x"]<right
                    and p["x"]+p["w"]>left)
        if any(p["rail"] and overlaps(p) for p in features):
            continue
        # The depth comes from relative pitch assuming equal physical floor height.
        # It is never a measured distance. Preserve only observed guard rows.
        rise=pitch/sy
        guard=min(1.,.35*rise)
        deck=min(.57,.21*rise)
        plane=-setback-deck
        items=[]
        for x,u,step,rows in group:
            # Search adjacent levels for partial, enclosed or low-contrast guards.
            # Only project rows with a local dark/light transition in the owned mask.
            observed=list(rows)
            if evidence:
                line=gray[:,x:u].mean(1)
                for guess in np.arange(rows[0]-step,0,-step).tolist()+list(np.arange(rows[0],end,step)):
                    if guess<.43*step or guess>end-.3*step or min(abs(guess-r) for r in observed)<.55*step:
                        continue
                    a,b=round(guess-.17*step),round(guess+.35*step)
                    if b>=h or valid[a:b,x:u].mean()<.86:
                        continue
                    q=np.arange(round(guess-.10*step),round(guess+.10*step)+1)
                    dark=line[q+round(.15*step)]
                    contrast=np.maximum(line[q]-dark,line[q+round(.28*step)]-dark)
                    # A shallow top rail can be weaker than the apron below.
                    # Require an aligned second rail before using a wider phase.
                    if guess<rows[0] and contrast.max()<=31:
                        y=np.arange(round(guess-.17*step),round(guess+.22*step)+1)
                        def response(col):
                            return col[y]-col[y+round(.15*step)]
                        local=response(line)
                        paired=np.zeros_like(local)
                        for nx,nu,_,_ in group:
                            if nx!=x and valid[a:b,nx:nu].mean()>.86:
                                paired=np.maximum(paired,response(gray[:,nx:nu].mean(1)))
                        if np.max(np.minimum(local,paired))>21 and max(local)>26 and max(paired)>26:
                            observed.append(int(y[np.argmax(np.minimum(local,paired))]))
                            continue
                    if contrast.max()>31 and np.ptp(line[a:b])>46:
                        observed.append(int(q[contrast.argmax()]))
            for k,cy in enumerate(sorted(observed)):
                bottom=cam["y"]+((h-cy)/sy-cam["y"])*ratio-guard-.06
                high=min(rise*.77,wall["height"]-bottom-.05)
                if bottom<panel["base"]+.02 or high<guard+.22 or any(p["bay"]==f"inset-{x}" and abs(p["y"]-bottom)<rise*.65 for p in items):
                    continue
                width=world(u)-world(x)+.16
                if width<.48:
                    continue
                fill=tint(band(x,u,int(cy+.2*step),int(cy+.36*step)),70,1.12)
                color=tint(band(x,u,int(cy-.21*step),cy),32,.89)
                items.append(dict(x=world(x)-.08,y=bottom,w=width,h=high,z=-.26,d=deck,
                    angle=0.,plane=plane,type="balcony.recessed",role="opening",rail=True,
                    bay=f"inset-{x}",cell=f"inset-{x}-{k}",frame=frame,panes=max(1,round(width/.73)),
                    color=color,railHeight=guard,style="horizontal",infill=fill,
                    railEvidence="aligned guard bands on a shorter projected floor repeat"))
        if any(sum(p["bay"]==f"inset-{x}" for p in items)<3 for x,_,_,_ in group):
            continue
        strips=[]
        for s in panel["strips"]:
            l=s["x"]
            r=l+s["w"]
            if l<left:
                strips.append(dict(s,w=min(left,r)-l))
            if r>right:
                strips.append(dict(s,x=max(right,l),w=r-max(right,l)))
        tone=tint(band(group[0][0],group[-1][1],lo,end),50,1.09)
        strips.append(dict(x=left,w=right-left,color=tone,projection=plane,
            estimated=True,pitchRatio=round(1/ratio,3),stacks=len(group)))
        panel["strips"]=sorted(strips,key=lambda s:s["x"])
        features[:]=[p for p in features if not overlaps(p)]+items


def project(parts,geometry):
    """Project back-plane apertures into the image used for profile sampling."""
    if not any(p.get("plane",0)<0 for p in parts):
        return parts
    wall=geometry["wall"]
    cam=geometry["camera"]
    outline=geometry["footprint"]
    j=wall["face"]
    a=np.asarray(outline[j])
    unit=(np.asarray(outline[(j+1)%len(outline)])-a)/wall["width"]
    delta=np.array([cam["x"],cam["z"]])-a
    distance=float(abs(unit[0]*delta[1]-unit[1]*delta[0]))
    eye=float(unit@delta)
    def rectify(p):
        z=p.get("plane",0)
        if z>=0:
            return p
        f=distance/max(.01,distance-z)
        return dict(p,x=eye+(p["x"]-eye)*f,y=cam["y"]+(p["y"]-cam["y"])*f,w=p["w"]*f,h=p["h"]*f)
    return [rectify(p) for p in parts]
