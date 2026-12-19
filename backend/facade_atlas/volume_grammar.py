"""Camera-local opening stacks and walls. Units are metres in the rectified plane."""
from collections import defaultdict
import math
import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks
from .architecture import runs


def hexcolor(c):
    return "#%02x%02x%02x"%tuple(np.clip(np.round(c),18,240).astype(int))


def tone(rgb,default=None):
    if len(rgb)<10:
        return default
    # Select a medoid from actual wall pixels, excluding bright glare and deep shade.
    sample=rgb[::max(1,len(rgb)//500)].astype(float)
    l=sample.mean(1)
    target=np.percentile(l,60)
    sel=sample[np.abs(l-target)<=max(9.,np.std(l)*.52)]
    return hexcolor(np.median(sel if len(sel)>6 else sample,axis=0))


def rgb(color):
    return np.array(list(bytes.fromhex(color[1:])),float)


def spans(mask,limit,gap,minimum):
    return [(x,y) for x,y in runs(mask,int(gap),max(2,int(minimum))) if y-x<=limit]


def smooth(row,sigma):
    return gaussian_filter1d(np.asarray(row,float),max(.55,sigma))


def apertures(image,valid,labels,width,height,pitch):
    """Use spatially connected parts before imposing a shared storey rhythm."""
    h,w=labels.shape
    sx,sy=w/width,h/height
    win=np.isin(labels,(3,8))
    observations=[]
    for category,mask in [("glass",win),("door",labels==4),("shop",labels==12),("deck",labels==7)]:
        binary=cv2.morphologyEx(mask.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
        for x,t,a,b,n in cv2.connectedComponentsWithStats(binary)[2][1:].tolist():
            if a<max(5,.37*sx) or b<max(5,.38*sy) or n<max(24,.32*a*b):
                continue
            y=(h-t-b)/sy
            if category in ("door","shop") and y>2.65:
                continue
            if category=="deck" and (a<1.3*sx or y<.7):
                continue
            if category=="glass" and b>pitch*sy*1.35:
                # A continuous mullioned shaft must not be reduced to standard windows.
                band=win[t:t+b,x:x+a].mean(1)
                if np.percentile(band,18)>.43 and a/sx>.62:
                    role="shaft"
                else:
                    role="glass"
            else:
                role=category
            for l,r in spans(mask[t:t+b,x:x+a].mean(0)>.23,1e9,max(2,.14*sx),.35*sx):
                for i,j in spans(mask[t:t+b,x+l:x+r].mean(1)>.3,1e9,max(2,.085*sy),.33*sy):
                    left,right=x+l,x+r
                    top,bottom=t+i,t+j
                    if valid[top:bottom,left:right].mean()<.72:
                        continue
                    if role=="glass" and (bottom-top)/sy>pitch*1.4:
                        continue
                    observations.append(dict(left=left,right=right,top=top,bottom=bottom,role=role))
    return observations


def survey(img,valid,data,width,height,pitch,prior=None):
    h,w=valid.shape
    sx,sy=w/width,h/height
    label=data[:,:,0]
    rgbimg=img[:,:,::-1]
    gray=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY).astype(np.float32)
    ok=cv2.erode(valid.astype(np.uint8),np.ones((5,5),np.uint8))>0
    gx=np.abs(cv2.Sobel(gray,cv2.CV_32F,1,0))/8
    gy=np.abs(cv2.Sobel(gray,cv2.CV_32F,0,1))/8
    wall=ok&~np.isin(label,[0,1,3,4,7,8,12])
    base=tone(rgbimg[wall],"#ada89d")
    # Keep colors of piers and floor bands independent of the glazing tint.
    observations=apertures(img,valid,label,width,height,pitch)
    tracks=[]
    for p in sorted(observations,key=lambda t:t["left"]+t["right"]):
        cx=(p["left"]+p["right"])*.5
        a=p["right"]-p["left"]
        group=next((q for q in tracks if q["role"]==p["role"] and
                abs(cx-q["cx"])<min(.5*sx,.33*min(a,q["width"])) and .4<a/q["width"]<2.4),None)
        if group is None:
            group=dict(cx=cx,width=a,role=p["role"],rows=[])
            tracks.append(group)
        group["rows"].append(p)
        group["cx"]=np.mean([.5*(r["left"]+r["right"]) for r in group["rows"]])
    # Infer pitch from repetition of the same kind of opening in the same column.
    gaps=[]
    for q in tracks:
        centers=sorted((r["top"]+r["bottom"])/2 for r in q["rows"])
        gaps.extend(d/sy for d in np.diff(centers) if 2.15<d/sy<4.6)
    if len(gaps)>=3 and np.median(abs(np.asarray(gaps)-np.median(gaps)))<.34:
        pitch=float(np.median(gaps))
    cells=[]
    axis=np.arange(w)
    density=ok.sum(0)
    usable=smooth(density,.17*sx)>max(1.05*sy,min(h*.25,1.15*pitch*sy))
    def snap(pos,signal,r):
        l,t=max(0,int(pos-r)),min(len(signal),int(pos+r+1))
        if t<=l:return int(pos)
        reward=signal[l:t]-np.abs(np.arange(l,t)-pos)*3/max(r,1)
        return l+int(reward.argmax()) if reward.max()>6 else int(pos)
    # Use the dominant camera-local boundaries as architectural joints.
    for q in tracks:
        rows=q["rows"]
        cx=q["cx"]
        role=q["role"]
        width_px=np.median([r["right"]-r["left"] for r in rows])
        for r in rows:
            l,u,t,b=[r[k] for k in ("left","right","top","bottom")]
            ix=np.s_[t:b,l:u]
            if u-l<.38*sx or b-t<.36*sy:continue
            if len(rows)>1 and role=="glass":
                l,u=[round((a+b)*.5) for a,b in [(l,cx-width_px/2),(u,cx+width_px/2)]]
            vx=smooth(gx[t:b].mean(0),.045*sx)
            vy=smooth(gy[:,l:u].mean(1),.045*sy)
            l,u=snap(l,vx,.17*sx),snap(u,vx,.17*sx)
            t,b=snap(t,vy,.15*sy),snap(b,vy,.15*sy)
            if u-l<.4*sx or b-t<.3*sy:continue
            part=rgbimg[ix][ok[ix]]
            if len(part)<12:continue
            lum=part.mean(1)
            dark=part[lum<=np.percentile(lum,38)]
            tint=hexcolor(np.clip(np.median(dark,axis=0),32,173))
            bars=find_peaks(vx[l:u],distance=max(2,.36*sx),prominence=7)[0]
            bars=[round(float(i/(u-l)),3) for i in bars if .14<i/(u-l)<.86]
            bands=find_peaks(vy[t:b],distance=max(3,.45*sy),prominence=7)[0]
            bands=[round(float(1-i/(b-t)),3) for i in bands if .1<i/(b-t)<.9]
            cells.append(dict(x=round(l/sx,3),y=round((h-b)/sy,3),w=round((u-l)/sx,3),
                         h=round((b-t)/sy,3),kind=role,tone=tint,bars=bars[:14],bands=bands[:21],
                         glass=round(float(lum.mean()),1),count=len(rows),confirmed=True))
    windows=[c for c in cells if c["kind"] in ("glass","shaft")]
    # Preserve a terrace only where the image supports a guard, a deep sill,
    # or the independent structural detector found a slab with an opening.
    decks=[c for c in cells if c["kind"]=="deck"]
    if prior:
        for p in prior.get("parts",[]):
            if not p.get("rail"):continue
            x,y,a,b=[float(p[k]) for k in ("x","y","w","h")]
            if a<1.4 or y<.9 or b<.6:continue
            region=np.s_[max(0,h-round((y+b)*sy)):h-round(y*sy),max(0,round(x*sx)):min(w,round((x+a)*sx))]
            if not ok[region].size or ok[region].mean()<.55:continue
            if (data[region][:,:,2]>45).mean()<.052:continue
            if any(abs(q["x"]+q["w"]/2-x-a/2)<.55*a and abs(q["y"]-y)<pitch*.6 for q in decks):continue
            decks.append(dict(x=x,y=y,w=a,h=b,kind="deck",tone=p.get("infill","#aea79c"),
                              bars=[],bands=[],count=1,confirmed=True,angle=p.get("angle",0)))
    # A horizontal floor band crossing a solid pier is not a balcony.
    for deck in decks:
        l=max(0,int(deck["x"]*sx))
        r=min(w,round((deck["x"]+deck["w"])*sx))
        b=h-round(deck["y"]*sy)
        t=max(0,b-round(pitch*.92*sy))
        if r-l<1.35*sx or b-t<.6*sy:continue
        region=np.s_[t:b,l:r]
        if (wall[region].mean()>.78 and data[region][:,:,2].mean()<20):continue
        deck["y"]=max(0.,deck["y"]-.08)
        deck["h"]=min(pitch*.95,max(deck["h"],pitch*.78))
        l2=max(0,b-round(.64*sy))
        deck["apron"]=tone(rgbimg[l2:b,l:r][ok[l2:b,l:r]],base)
        deck["depth"]=float(np.clip(deck["w"]*.32,.75,1.72))
        deck["guard"]=bool(np.mean(gx[l2:b,l:r]>18)>.19)
        deck["supported"]=True
    cells=[p for p in cells if p["kind"]!="deck"]+[p for p in decks if p.get("supported")]
    # Separate persistent vertical wall colors from narrow glazing and rail shadows.
    n=max(1,int(width/.19))
    sample=np.full((n,3),np.nan)
    for i,ids in enumerate(np.array_split(axis,n)):
        region=np.s_[:,ids[0]:ids[-1]+1]
        pixels=rgbimg[region][wall[region]]
        if len(pixels)>max(10,.12*h*len(ids)):
            sample[i]=np.percentile(pixels,58,axis=0)
    have=np.flatnonzero(np.isfinite(sample[:,0]))
    seams=[]
    if len(have)>1:
        field=np.stack([np.interp(np.arange(n),have,channel[have]) for channel in sample.T],1)
        diff=np.linalg.norm(field[2:]-field[:-2],axis=1)
        seams=[float((j+1)*width/n) for j in find_peaks(diff,height=37,distance=3)[0]]
    ledges=[]
    for j in find_peaks(smooth((gy*ok).sum(1)/np.maximum(ok.sum(1),1),.055*sy),height=6,distance=max(2,.35*sy))[0]:
        if j<.15*sy or j>h-.15*sy:continue
        l,r=max(0,j-round(.16*sy)),min(h,j+round(.16*sy))
        a=np.s_[l:r,:]
        if wall[a].mean()<.15:continue
        strip=rgbimg[a][wall[a]]
        color=tone(strip)
        if color and np.linalg.norm(rgb(color)-rgb(base))>24:
            ledges.append(dict(y=float((h-j)/sy),color=color))
    support=[(round(a/sx,3),round(b/sx,3)) for a,b in runs(usable,round(.46*sx),round(1.25*sx))]
    return dict(cells=cells,pitch=pitch,base=base,seams=seams,ledges=ledges,support=support,
                wallRatio=float(wall.sum()/max(1,ok.sum())),openRatio=float(np.isin(label[ok],[3,7,8]).sum()/max(1,ok.sum())))

def materials(img,valid,data,program,width,height):
    """Infer continuous piers, spandrels and reveals from masked recurring contrast."""
    h,w=valid.shape
    sx,sy=w/width,h/height
    mask=valid&np.isin(data[:,:,0],[2,5,6,9,10,11])
    image=img[:,:,::-1]
    result=[]
    for vertical in [True,False]:
        use=mask if vertical else mask.T
        scene=image if vertical else image.transpose(1,0,2)
        n=use.shape[1]
        scale=sx if vertical else sy
        signal=use.sum(0)
        good=signal>max(6,.12*use.shape[0])
        if good.sum()<10:continue
        row=np.stack([cv2.reduce((ch*use).astype(np.float32),0,cv2.REDUCE_SUM)[0] for ch in scene.transpose(2,0,1)],1)
        row=row/np.maximum(1,signal[:,None])
        ids=np.flatnonzero(good)
        row=np.stack([smooth(np.interp(np.arange(n),ids,col[ids]),.05*scale) for col in row.T],1)
        radius=max(2,round(scale*.14))
        d=np.linalg.norm(np.roll(row,radius,axis=0)-np.roll(row,-radius,axis=0),axis=1)
        d[:radius]=d[-radius:]=0
        edges=[0]+find_peaks(d,height=24,distance=max(2,scale*.16))[0].tolist()+[n]
        for a,b in zip(edges,edges[1:]):
            if b-a<max(2,scale*.10) or not good[a:b].any():continue
            occupied=use[:,a:b]
            if occupied.mean()<.14:continue
            c=tone(scene[:,a:b][occupied])
            if not c:continue
            contrast=float(np.linalg.norm(rgb(c)-rgb(program["base"])))
            if contrast<17 and b-a<scale*.7:continue
            if not vertical and (contrast<22 or b-a>scale*.64):continue
            result.append(dict(axis="x" if vertical else "y",at=round((a if vertical else n-b)/scale,3),
                         width=round((b-a)/scale,3),color=c,contrast=round(contrast,2)))
    return result


def semantic_candidate(candidate,geometry,img,valid):
    """Make the same observed stacks available to the interactive one-wall solver."""
    from .facade_regions import labels
    wall=geometry["wall"]
    if not wall.get("evidence",{}).get("regions") or not valid.any():
        return candidate
    width,height=wall["width"],wall["height"]
    pitch=candidate.get("pitch") or 3.1
    lab=labels(wall,valid)
    parts=list(candidate.get("parts",[]))
    objects=apertures(img,valid,lab,width,height,pitch)
    h,w=valid.shape
    for j,r in enumerate(objects):
        if r["role"]=="deck":continue
        x,y=r["left"]*width/w,(h-r["bottom"])*height/h
        a,b=(r["right"]-r["left"])*width/w,(r["bottom"]-r["top"])*height/h
        if a<.55 or b<.6:continue
        if any(min(x+a,p["x"]+p["w"])-max(x,p["x"])>.15 and
               min(y+b,p["y"]+p["h"])-max(y,p["y"])>.15 for p in parts):
            continue
        if r["role"]=="shaft":
            count=max(1,round(b/pitch))
        else:
            count=1
        color=tone(img[r["top"]:r["bottom"],r["left"]:r["right"],::-1].reshape(-1,3),"#48505b")
        for i in range(count):
            parts.append(dict(x=x,y=y+b*i/count,w=a,h=b/count-.045,bay=f"observed-{j}",cell=f"observed-{j}-{i}",
                              role="opening",type="window.recessed" if r["role"] in ("glass","shaft") else "ground.shop",
                              z=-.16,d=.08,angle=0,rail=False,color=color,frame="#c7c3bb",panes=max(1,min(9,round(a/.94)))))
    if len(parts)==len(candidate.get("parts",[])):return candidate
    return dict(candidate,parts=parts,wallColor=candidate.get("wallColor") or tone(img[valid][:,::-1],"#aaa59e"),
                cutoff=candidate.get("cutoff",0.),pitch=pitch,device=candidate.get("device","cuda"),agreement=candidate.get("agreement",0.))
