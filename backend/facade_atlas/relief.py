"""Extract visible, repeated vertical stacks in the rectified wall plane."""
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks


def signals(gray, valid, pitch, centers, sx, device):
    # Sample the same relative heights on each floor. Require evidence on
    # multiple floors and keep the mask separate during box averaging.
    import torch
    import torch.nn.functional as F
    rows=np.rint(centers[:,None]+pitch*np.linspace(-.48,.48,49)).astype(int)
    ok=(rows>=0)&(rows<len(gray))
    rows=rows.clip(0,len(gray)-1)
    image=torch.as_tensor(gray,device=device)
    mask=torch.as_tensor(valid,device=device)
    at=torch.as_tensor(rows,device=device)
    m=(mask[at]&torch.as_tensor(ok,device=device)[...,None]).float()
    r=max(1,round(.19*sx))
    def avg(a):
        return F.avg_pool1d(a,2*r+1,1,r)
    mass=avg(m)
    layers=avg(m*image[at])/mass.clamp_min(.01)
    usable=mass.mean(1)>.82
    support=usable.sum(0)
    weights=usable.float()[:,None,:]/support.clamp_min(1)
    profile=(layers*weights).sum(0)
    # Detect a lit guard top between two darker bands and a lower fascia.
    peak=layers[:,16:30]-torch.maximum(layers[:,11:25],layers[:,21:35])
    lip=(peak.clamp(-30,60)*weights).sum(0).amax(0)
    apron=profile[36:46].mean(0)-profile[25:35].mean(0)
    contrast=profile.amax(0)-profile.amin(0)
    shade=(profile[:8].mean(0)+profile[-8:].mean(0))*.5-profile[12:34].mean(0)
    return torch.stack([support,lip,apron,contrast,shade,profile.mean(0)]).cpu().numpy(),profile.cpu().numpy()


def tracks(gray,valid,pitch,centers,sx,device):
    from .architecture import runs
    (n,lip,apron,contrast,shade,mean),profile=signals(gray,valid,pitch,centers,sx,device)
    ok=n>=max(2,len(centers)*.45)
    if not ok.any():
        return [],[]
    # A mildly dark return without horizontal repetition is kept as solid.
    full=np.percentile(mean[ok],85)
    baseline=max(15,min(35,full*.16))
    active=ok&(contrast>baseline)&((shade>baseline*.38)|(contrast>baseline*1.65))
    guards=ok&(apron>baseline*.78)&(lip>baseline*.68)&(contrast>baseline*1.9)
    rails=[]
    for a,b in runs(guards,round(sx*.35),sx*.84):
        if b-a>sx*5.6:
            continue
        while a>0 and active[a-1] and apron[a-1]>baseline*.65 and mean[a-1]<full*.97:
            a-=1
        while b<len(ok) and active[b] and apron[b]>baseline*.65 and mean[b]<full*.97:
            b+=1
        if b-a>=sx*1.14 and b-a<sx*6 and not any(a<y and b>x for x,y in rails):
            rails.append((a,b))
    for a,b in rails:
        active[max(0,a-round(.15*sx)):b+round(.15*sx)]=False
    end=max(1,int(centers[-1]+.45*pitch))
    start=max(0,int(centers[0]-.45*pitch))
    block=gray[start:end]
    diff=np.abs(np.diff(block,axis=1))* (valid[start:end,1:]&valid[start:end,:-1])
    edges=gaussian_filter1d(np.minimum(diff,48).mean(0),max(1,sx*.063))
    windows=[]
    for a,b in runs(active,round(sx*.15),sx*.56):
        if any(a<y and b>x for x,y in rails):
            continue
        # Split broad bands only at persistent vertical frame or pier edges.
        peaks=find_peaks(edges[a:b],prominence=2,distance=max(2,sx*.72))[0]+a
        cuts=[a,b]
        for x in sorted(peaks,key=lambda p:-edges[p]):
            left=max(c for c in cuts if c<x)
            right=min(c for c in cuts if c>x)
            if right-left>sx*2.35 and min(x-left,right-x)>sx*.66:
                cuts.append(int(x))
        cuts.sort()
        for x,u in zip(cuts,cuts[1:]):
            if u-x>sx*4.8:
                continue
            signal=profile[:,x:u].mean(1)
            if np.ptp(signal)>baseline*.82:
                windows.append((x,u))
    return windows,rails


def reconstruct(rgb,gray,valid,geometry,grid,device,previous):
    """Fit stacks only when the image supports a coherent repeat over multiple bays."""
    from .architecture import runs,paint,rail_edges
    wall=geometry["wall"]
    h,w=gray.shape
    sx,sy=w/wall["width"],h/wall["height"]
    pitch,centers,tall,agreement=grid
    pitch=float(pitch)
    if len(centers)<3 or not 1.95<=pitch/sy<=5.4 or pitch<22:
        return
    # A lower level with a different rhythm should not vote for a balcony stack.
    keep=valid.mean(1)
    strength=np.mean(np.minimum(80,np.abs(np.diff(gray,axis=0)))*(valid[1:]&valid[:-1]),axis=1)
    end=int(centers[-1]+.5*pitch)
    last=int(centers[-1])
    search=np.arange(max(0,last-round(.57*pitch)),min(h-1,last-round(.1*pitch)))
    cut=False
    if len(search) and len(centers)>=4:
        line=int(search[strength[search].argmax()])
        floor=gray[last-int(.26*pitch):last+int(.26*pitch)]
        above=gray[last-int(.26*pitch)-round(pitch):last+int(.26*pitch)-round(pitch)]
        if (strength[line]>max(9,np.median(strength)*2.5) and floor.size and above.shape==floor.shape
            and np.abs(floor-above).mean()>np.percentile(np.abs(gray[round(pitch):]-gray[:-round(pitch)]),64)):
            centers=centers[:-1]
            end=line
            cut=True
    if not cut:
        end=round(centers[-1]+.5*pitch)
    windows,rails=tracks(gray,valid,pitch,centers,sx,device)
    if not rails or len(windows)<2 or len(windows)+len(rails)>100:
        return
    occupied=sorted((a,b,False) for a,b in windows)+[(a,b,True) for a,b in rails]
    occupied.sort()
    if sum(b-a for a,b,_ in occupied)<.34*np.sum(valid.mean(0)>.4):
        return
    # A cropped side is never replicated to fill the rest of the footprint.
    lo=max(0,round(centers[0]-.48*pitch))
    height=wall["height"]
    rise=pitch/sy
    base=(h-end)/sy
    cam=geometry["camera"]
    outline=geometry["footprint"]
    j=wall["face"]
    a=np.asarray(outline[j])
    unit=(np.asarray(outline[(j+1)%len(outline)])-a)/wall["width"]
    delta=np.array([cam["x"],cam["z"]])-a
    distance=max(2.,abs(unit[0]*delta[1]-unit[1]*delta[0]))
    eye=float(unit@delta)
    def tint(values,percent=50,scale=1.):
        return paint(np.clip(np.percentile(values,percent,axis=0)*scale,15,243))
    def band(x,u,top,bottom):
        pixels=rgb[top:bottom,x:u][valid[top:bottom,x:u]]
        return pixels if len(pixels) else np.array([[135,135,135]])
    pixels=rgb[lo:end][valid[lo:end]]
    if not len(pixels):
        return
    light=float(np.percentile(gray[lo:end][valid[lo:end]],75))
    frame=tint(pixels,89,1.18)
    facade=tint(pixels,66,1.10)
    zones=[]
    # Distinct persistent solid piers are extruded separately from glazed stacks.
    left=0
    for start,stop,deck in occupied+[(w,w,False)]:
        if start>left:
            patch=band(left,start,lo,end)
            depth=.28 if sx*.13<start-left<sx*1.7 and len(patch)>.6*(end-lo)*(start-left) else 0
            zones.append([left,start,tint(patch,58,1.14) if depth else facade,depth])
        if stop>start:
            patch=band(start,stop,lo,end)
            tone=float(np.median(patch))
            # Positive returns are hypotheses, never measured depth.
            depth=.22 if tone>light*.89 or deck else 0.
            zones.append([start,stop,tint(patch,78,1.10),depth])
        left=stop
    def support(x,u,cy):
        return valid[max(0,round(cy-.41*pitch)):round(cy+.4*pitch),x:u].mean()>.78
    regions=[(x,u,float(cy)) for x,u in rails for cy in centers if support(x,u,cy)]
    if not regions:
        return
    edges=dict(zip(regions,rail_edges(gray,valid,regions,pitch,device)))
    def stack(triple):
        x,u,deck=triple
        z=next(z for l,r,_,z in zones if l==x and r==u)
        output=[]
        levels=list(centers)
        if deck and wall.get("evidence"):
            # A cropped upper opening can still expose a complete guard and slab.
            y=centers[0]-pitch
            if y>.12*pitch and valid[:round(y+.42*pitch),x:u].mean()>.78:
                levels.append(y)
        for k,cy in enumerate(levels):
            if not support(x,u,cy):
                continue
            # Refine the individual sill or parapet against a local horizontal profile.
            patch=gray[:,x:u]
            margin=max(1,int((u-x)*.12))
            band_mask=valid[:,x+margin:u-margin]
            line=(patch[:,margin:-margin]*band_mask).sum(1)/np.maximum(1,band_mask.sum(1))
            apron=round(cy+.275*pitch)
            if deck:
                r=max(1,round(.06*pitch))
                row=np.arange(max(r,round(cy-.155*pitch)),round(cy+.135*pitch))
                ridge=line[row]-np.maximum(line[row-r],line[row+r])
                ok=band_mask.mean(1)>.65
                ridge[~(ok[row]&ok[row-r]&ok[row+r])]=-np.inf
                if not np.isfinite(ridge).any():
                    continue
                at=int(np.argmax(ridge))
                partial=k>=len(centers)
                if partial and np.ptp(line[max(0,round(cy-.22*pitch)):round(cy+.55*pitch)])<35:
                    continue
                if not partial and ridge[at]<9 and line[apron:apron+r].mean()-line[round(cy+.1*pitch):apron].mean()<12:
                    continue
                lip=float(row[at]) if ridge[at]>=9 else float(cy)
                slope,offset,strength,gain=edges.get((x,u,float(cy)),(0,0,0,0))
                # At oblique sightlines an unconstrained projection pushes the
                # front into a neighbouring bay. Bound it by the observed span.
                lateral=abs((x+u)/(2*sx)-eye)/distance
                front=float(np.clip(.135*(u-x)/sx/max(.05,lateral)-z,.13,min(1.,.28*rise)))
                ratio=1-(front+z)/distance
                guard=min(1.09,rise*.39)
                bottom=cam["y"]+((h-lip)/sy-cam["y"])*ratio-guard-.06
                # Avoid accidental overlaps from shadows in the next storey.
                bottom=float(np.clip(bottom,(h-cy-.68*pitch)/sy,(h-cy-.32*pitch)/sy))
                high=min(rise*.81,height-bottom)
                angle=0.
                if abs(slope)>.045 and gain>4 and strength>24 and bottom>cam["y"]+2:
                    angle=float(np.degrees(np.arctan(np.clip(slope*distance/(bottom-cam["y"]),-.34,.34))))
            else:
                front=.08
                ratio=1-z/distance
                guard=angle=0.
                high=rise*min(.69,max(.43,tall))
                bottom=cam["y"]+((h-cy)/sy-cam["y"])*ratio-high*.5
            width=(u-x)/sx*max(.8,ratio)-.075
            pos=eye+((u+x)/2/sx-eye)*ratio-width/2
            pos=min(max(pos,x/sx+.025),u/sx-width-.025)
            if bottom<0 or high<.5 or bottom+high>height+.01 or width<.37:
                continue
            gl=band(x+margin,u-margin,max(0,round(cy-.21*pitch)),round(cy+.16*pitch))
            value=tint(gl,32 if deck else 35,.85)
            feature=dict(role="opening",bay=f"track-{x}",cell=f"track-{x}-{k}",
                type="balcony.stacked" if deck else "window.recessed",x=pos,y=bottom,w=width,h=high,
                z=-.46 if deck else -.18,d=front,rail=deck,angle=angle,frame=frame,color=value,
                panes=max(1,min(6,round(width/.81))),plane=z)
            if deck:
                infill=band(x,u,apron,round(cy+.405*pitch))
                feature.update(railHeight=guard,style="horizontal",infill=tint(infill,67,1.18),
                    railEvidence="stacked parapet and local edges")
            output.append(feature)
        return output if len(output)>=2 else []
    with ThreadPoolExecutor(max_workers=4) as pool:
        stacks=list(pool.map(stack,occupied))
    features=[o for batch in stacks for o in batch]
    if sum(p["rail"] for p in features)<3 or len(features)<max(8,.8*len(previous)):
        return
    # Infer a separate base from the strongest coherent lower transition.
    lower=np.arange(end+round(.28*pitch),min(h-1,end+round(1.65*pitch)))
    if not len(lower):
        return
    line=int(lower[strength[lower].argmax()])
    if strength[line]<max(8,np.median(strength)*1.8):
        line=end
    visible=np.flatnonzero(keep>.25)
    stop=min(h,visible[-1]+1) if len(visible) else h
    if line>stop-.32*pitch:
        line=end
    def glazing(top,bottom,shop):
        if bottom-top<.25*pitch:
            return
        y1=top+max(1,round((bottom-top)*.09))
        y2=bottom-max(1,round((bottom-top)*.09))
        region=gray[y1:y2]
        edge=np.mean(np.abs(np.diff(region,axis=1))>17,axis=0)
        for x,u in runs(valid[y1:y2].mean(0)>.7,2,.8*sx):
            cuts=[x,u]
            for i in np.argsort(-edge[x:u])+x:
                if edge[i]<.24:
                    break
                if min(abs(c-i) for c in cuts)>.82*sx:
                    cuts.append(int(i))
            cuts.sort()
            for l,r in zip(cuts,cuts[1:]):
                span=(r-l)/sx
                if span>6.5 or np.std(region[:,l:r])<12:
                    continue
                color=tint(band(l,r,y1,y2),40)
                key=f"entry-{top}-{l}"
                features.append(dict(bay=key,cell=key,role="opening",type="ground.glazing",frame=frame if not shop else "#655f57",
                    x=l/sx+.08,y=max(.04,height-bottom/sy+.06),w=span-.16,h=(bottom-top)/sy-.16,
                    z=-.55 if shop else -.16,d=.08,angle=0,rail=False,color=color,panes=max(1,round(span/.9))))
    if line>end:
        glazing(end,min(line,round(end+.55*pitch)),False)
    glazing(line,stop,True)
    panel=dict(base=base,strips=[dict(x=x/sx,w=(u-x)/sx,color=color,projection=z) for x,u,color,z in zones],
               baseColor=tint(band(0,w,end,min(stop,end+round(pitch))),65,1.09))
    from .setbacks import deepen
    deepen(features,panel,gray,valid,geometry,pitch,lo,end,device,band,tint,frame)
    if wall.get("evidence"):
        recover_neighbors(features,gray,valid,geometry,panel,device)
    return dict(parts=features,wallColor=facade,cutoff=0.,pitch=round(rise,3),agreement=agreement,
                relief=panel,device=device)


def recover_neighbors(features,gray,valid,geometry,panel,device):
    """Match measured guard stacks with partially obscured copies on the same wall."""
    from .architecture import runs
    from collections import defaultdict
    import torch
    import torch.nn.functional as F
    groups=defaultdict(list)
    for p in features:
        if p["type"]=="balcony.stacked":
            groups[p["bay"]].append(p)
    if not groups:
        return
    h,w=gray.shape
    wall=geometry["wall"]
    sx=w/wall["width"]
    end=round(h*(1-panel["base"]/wall["height"]))
    y0,y1=int(.12*h),int(end-.06*h)
    if y1-y0<60:
        return
    region=gray[y0:y1]
    mask=torch.as_tensor(valid[y0:y1],device=device).float()
    image=torch.as_tensor(region,device=device)
    def blur(t,r):
        return F.avg_pool1d(t[None],2*r+1,1,r,count_include_pad=False)[0]
    width=max(1,round(.34*sx))
    signal=blur(image*mask,width)/blur(mask,width).clamp_min(.1)
    def highpass(t):
        return t-blur(t.T,width).T
    signal=highpass(signal)
    choices=[]
    for group in sorted(groups.values(),key=len,reverse=True)[:3]:
        if len(group)<4:
            continue
        p=group[0]
        a,b=round(p["x"]*sx),round((p["x"]+p["w"])*sx)
        if b-a<10 or valid[y0:y1,a:b].mean()<.82:
            continue
        template=highpass(image[:,a+3:b-3].mean(1,keepdim=True))
        jitter=min(10,max(2,round(.24*sx)))
        offsets=torch.arange(-jitter,jitter+1,device=device)
        shifts=torch.arange(len(template),device=device)[None,:]-offsets[:,None]
        # Never wrap evidence from the first observed level onto the last.
        bank=template[shifts.clamp(0,len(template)-1),0]*((shifts>=0)&(shifts<len(template)))
        corr=(bank@(signal*mask))/((bank.square()@mask)*(signal.square()*mask).sum(0)).clamp_min(1).sqrt()
        score,lag=corr.max(0)
        conf=score.cpu().numpy()
        pix=offsets[lag].cpu().numpy()
        ok=(conf>.44)&(valid[y0:y1].mean(0)>.55)
        for l,r in runs(ok,round(.29*sx),.75*sx):
            if not .65<(r-l)/(b-a)<1.9 or np.median(conf[l:r])<.475:
                continue
            choices.append((float(np.median(conf[l:r])),l,r,int(np.median(pix[l:r])),group))
    for value,l,r,dy,group in sorted(choices,reverse=True,key=lambda v:v[0]):
        def overlaps(p):
            return not p["type"].startswith("ground") and p["x"]*sx<r and (p["x"]+p["w"])*sx>l
        if any(p.get("rail") and overlaps(p) for p in features):
            continue
        x=l/sx+.05
        span=(r-l)/sx-.10
        plane=next((s["projection"] for s in panel["strips"] if s["x"]<=x+span/2<s["x"]+s["w"]),0.)
        if plane<0:
            continue
        candidates=[]
        for k,p in enumerate(group):
            y=p["y"]-dy*wall["height"]/h
            start=round(h*(1-(y+p["h"])/wall["height"]))
            stop=round(h*(1-y/wall["height"]))
            if start<0 or y<panel["base"]-.12 or valid[start:stop,l:r].mean()<.78:
                continue
            line=gray[start:stop,l:r].mean(1)
            if np.ptp(line)<27 or (np.abs(np.diff(line))>10).sum()<3:
                continue
            candidates.append(dict(p,bay=f"echo-{l}",cell=f"echo-{l}-{k}",x=x,w=span,y=y,
                                 plane=plane,angle=0.,color=p["color"],panes=max(1,round(span/.81)),
                                 railEvidence="aligned guard profile across visible floors"))
        if len(candidates)>=3:
            features[:]=[p for p in features if not overlaps(p)]+candidates
