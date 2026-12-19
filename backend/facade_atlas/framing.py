"""Photo-supported side returns, vertical fins, and repeated masonry courses."""
from copy import deepcopy
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks
from .architecture import paint
from .articulation import Survey
from .local_bays import period


def intervals(s):
    """Vertical sections bounded by persistent edges, independent of materials."""
    xs=[int(x) for x in s.xedges if s.strength[x]>=14 and x<s.limit]
    for a,b in zip(xs,xs[1:]):
        if not .65*s.sx<b-a<8*s.sx:
            continue
        inside=np.s_[:,a:b]
        valid=s.v[inside].mean(1)>.91
        if valid.sum()<3*s.pitch or s.open[inside][valid].mean()>.095:
            continue
        field=s.rgb[inside][valid].reshape(-1,3)
        tone=np.percentile(field,[45,78],axis=0)
        yield a,b,tone,valid


def pieces(s,a,b):
    return [q for q in s.panel["strips"] if a<=(q["x"]+.5*q["w"])*s.sx<b]


def fins(s,bands):
    # A shadowed side wall by itself does not imply a fin. Look for paired
    # uninterrupted, nearly neutral wings with comparable lit surfaces.
    if s.h<6*s.pitch:
        return 0
    pair=[]
    for a,b,tone,ok in bands:
        if (b-a<1.28*s.sx or b-a>4.5*s.sx or tone[1].mean()<167 or
            np.ptp(tone[1])>25 or s.open[ok,a:b].mean()>.04):
            continue
        if s.dy[ok,a:b].mean()>10:
            continue
        pair.append((a,b,tone))
    count=0
    for j,(a,b,tones) in enumerate(pair):
        for l,r,other in pair[j+1:]:
            if not (.67<(b-a)/(r-l)<1.5 and 3.8*s.sx<l-b<20*s.sx):
                continue
            if abs(tones[1].mean()-other[1].mean())>29 or max(
                tones[1].mean()-tones[0].mean(),other[1].mean()-other[0].mean())<26:
                continue
            if s.open[:,b:l].sum()<.16*s.v[:,b:l].sum():
                continue
            if any(q.get("estimated") or q["projection"]<0 for q in pieces(s,a,b)+pieces(s,l,r)):
                continue
            depth=round(float(np.clip(.29*min(b-a,r-l)/s.sx,.41,1.05)),3)
            for x,u,t in [(a,b,tones),(l,r,other)]:
                for q in pieces(s,x,u):
                    q.update(shadedColor=q["color"],color=paint(t[1]),projection=depth,
                             source="paired upright with shadow",estimated=True)
            count+=2
            break
    return count


def course_rows(s,a,b,valid,z=0.,back=0.):
    """Vote on horizontal edges after compensating return-face foreshortening."""
    distance=s.wall["evidence"].get("distance",0)
    signal=s.g[:,a:b]
    if z!=back and distance>2:
        horizon=s.h-s.camera["y"]*s.sy
        scale=distance/(distance-np.linspace(z,back,b-a))
        yy=horizon+(np.arange(s.h)[:,None]-horizon)*scale
        xy=(np.rint(yy).astype(int).clip(0,s.h-1),np.arange(b-a))
        valid=(s.v[:,a:b][xy].mean(1)>.95)&(yy.min(1)>0)&(yy.max(1)<s.h-1)
        signal=signal[xy]
    high=signal-gaussian_filter1d(signal,.087*s.pitch,axis=0)
    response=np.median(high,axis=1)
    # Discard peaks abutting the mask, where the edge is usually a tree.
    from scipy.ndimage import minimum_filter1d
    support=minimum_filter1d(valid.astype(np.uint8),max(3,round(.24*s.pitch)))
    indices=find_peaks(response*support,height=9,prominence=11,distance=.55*s.pitch)[0]
    if len(indices)<3:return []
    step=period(indices,s.pitch)
    if not step:return []
    phase=indices[:,None]-indices
    err=abs(phase-np.rint(phase/step)*step)
    aligned=err<.135*step
    good=indices[aligned[aligned.sum(1).argmax()]]
    if len(good)<3:return []
    return [(int(y),float(np.percentile(signal[y],72))) for y in good]


def courses(s,bands):
    count=0
    for a,b,tones,ok in bands:
        zone=pieces(s,a,b)
        if not zone or tones[1,0]-tones[1,2]<25 or any(q.get("estimated") for q in zone):
            continue
        rows=course_rows(s,a,b,ok)
        if not rows:continue
        # Stay attached to the wall in the amplitude ablations. Avoid
        # speculative narrow projections across a whole brick pier.
        z=min(.18,max(0.,max(q["projection"] for q in zone)))
        for q in zone:
            q.update(projection=z,color=paint(tones[1]))
        s.details[:]=[d for d in s.details if d["kind"]!="course" or
                       not a<=(d["x"]+d["w"]*.5)*s.sx<b]
        for y,gray in rows:
            shade=np.clip(gray,95,228)
            s.detail("course",a,b,y-.045*s.pitch,y+.045*s.pitch,.105,
                     paint(np.array([1.,.98,.94])*shade),z=z-.01)
        count+=len(rows)
    return count


def returns(s,bands):
    """Place a return between an observed recess and its foreground jamb.

    Require transverse bands converging toward the calibrated vanishing point
    *and* a separately estimated depth step. Reproject the aperture from its
    rectified location onto the rear plane to avoid doubling the parallax.
    """
    distance=s.wall["evidence"].get("distance",0)
    if distance<4:return 0
    count=0
    for a,b,tones,ok in bands:
        if b-a>2.8*s.sx or tones[1,0]-tones[1,2]<24:continue
        eye=s.eye*s.sx
        if a-s.sx<eye<b+s.sx:continue
        sign=1 if eye>b else -1
        near,far=(a,b) if sign>0 else (b,a)
        # Rays for a perpendicular return must hit the same lateral position.
        depth=distance*(b-a)/abs(eye-far)
        if not .55<depth<4.4:continue
        edge=far/s.sx
        adj=next((q for q in s.panel["strips"] if q["x"]<=edge+sign*.16<q["x"]+q["w"]),None)
        if not adj or not adj.get("estimated") or adj["projection"]>-.5:continue
        if not .5<depth/-adj["projection"]<1.85:continue
        rows=course_rows(s,a,b,ok,0 if sign>0 else -depth,-depth if sign>0 else 0)
        if not rows:continue
        far_edge=far
        for q in sorted(s.panel["strips"],key=lambda q:q["x"]*sign):
            if q["projection"]>-.48:continue
            u,v=q["x"]*s.sx,(q["x"]+q["w"])*s.sx
            if min(abs(far_edge-u),abs(far_edge-v))<.32*s.sx:
                far_edge=v if sign>0 else u
        lo,hi=sorted([far,far_edge])
        if hi-lo<.8*s.sx:continue
        affected=[p for p in s.parts if lo<=(p["x"]+p["w"]*.5)*s.sx<hi]
        if len(affected)<3 or not any(p.get("rail") for p in affected):continue
        factor=1+depth/distance
        def position(p):
            x=s.eye+(p["x"]-s.eye)*factor
            y=s.camera["y"]+(p["y"]-s.camera["y"])*factor
            return dict(x=x,w=p["w"]*factor,y=y,h=p["h"]*factor)
        moved=[position(p) for p in affected]
        if any(q["y"]<0 or q["y"]+q["h"]>s.wall["height"] or
               q["x"]<0 or q["x"]+q["w"]>s.wall["width"] for q in moved):
            continue
        zones=pieces(s,min(near,far_edge),max(near,far_edge))
        if not zones:continue
        # The front of the side wall shares the colour of the return.
        side=next((q for q in s.panel["strips"] if q["x"]<=(near-sign*3)/s.sx<q["x"]+q["w"]),None)
        if not side:continue
        for p,q in zip(affected,moved):
            p.update(q,plane=-depth)
        for q in zones:
            q.update(projection=-depth,source="course vanishing point and depth",estimated=True)
        for y,tone in rows:
            if len(s.details)>=316:break
            x=near/s.sx
            s.detail("course",(x-.04)*s.sx,(x+.04)*s.sx,y-.025*s.pitch,y+.025*s.pitch,
                     depth+.03,paint(np.full(3,np.clip(tone,104,235))),z=-depth,returnFacing=True)
        # A thin vertical facing on the exposed side avoids painting its
        # adjoining front strip with the material of the perpendicular wall.
        s.detail("return",(near/s.sx-.019)*s.sx,(near/s.sx+.019)*s.sx,0,s.end,
                 depth,paint(tones[0]*1.18),z=-depth,returnFacing=True)
        count+=1
    return count


def adjust(item,geometry,image,valid):
    panel=item.get("relief")
    if not panel or panel.get("skins") or panel.get("joint") or panel.get("overhang"):
        return item
    draft=deepcopy(item)
    panel=draft["relief"]
    existing=panel.get("details",[])
    s=Survey(image,valid,geometry,draft)
    s.panel["details"]=s.details=existing
    if min(s.sx,s.sy)<6 or s.h<3*s.pitch:
        return item
    bands=list(intervals(s))
    changes=dict(fins=fins(s,bands),returns=returns(s,bands),courses=courses(s,bands))
    if not changes["fins"] and not changes["returns"]:
        changes["wings"]=projecting_wing(s,bands)
    if not any(changes.values()):return item
    draft.pop("trial",None)
    draft["framing"]=changes
    return draft

def projecting_wing(s,bands):
    """Test a foreground wing when a depth profile is missing or unreliable.

    Two jambs can be the projection of one physical corner. Back-project
    transverse courses into each hypothesis. Require at least five inliers
    on a perpendicular side and significantly fewer on a flat painted pier.
    """
    distance=s.wall["evidence"].get("distance",0)
    if distance<5 or any(q.get("roof",{}).get("cover") for q in s.panel["strips"]):
        return 0
    eye=s.eye*s.sx
    for a,b,tones,ok in bands:
        if not .88*s.sx<b-a<3.6*s.sx or a<2.1*s.sx or b>s.w-2.1*s.sx:
            continue
        if a-s.sx<=eye<=b+s.sx or tones[1].mean()>152:
            continue
        sign=1 if eye>b else -1
        near,far=(a,b) if sign>0 else (b,a)
        depth=distance*(b-a)/abs(eye-near)
        if not .55<depth<2.75 or depth>.18*distance:continue
        rows=course_rows(s,a,b,ok,depth if sign>0 else 0,0 if sign>0 else depth)
        if len(rows)<5 or len(rows)<2+len(course_rows(s,a,b,ok)):continue
        # Keep the far wing fixed. Move the nearer openings on their camera
        # rays, so no band or window changes image position when depth moves.
        def near_side(x):
            return (x*s.sx-near)*sign<=0
        def at(x):
            return s.eye+(x-s.eye)*(1-depth/distance)
        front=[q for q in s.parts if near_side(q["x"]+.5*q["w"])]
        if len(front)<3 or len(s.parts)-len(front)<3:continue
        if any(abs(q.get("plane",0))>.35 or q["type"].startswith("ground") for q in front):continue
        if any(q["x"]*s.sx<b-3 and (q["x"]+q["w"])*s.sx>a+3 for q in s.parts):
            continue
        original=s.panel["strips"]
        if any(q.get("estimated") for q in original):continue
        # Do not impose this model on an existing overhang, hood or entrance.
        if any(q["kind"]!="course" for q in s.details):continue
        new=[]
        k=1-depth/distance
        def point(y):
            return s.camera["y"]+(y-s.camera["y"])*k
        for q in original:
            x,r=q["x"],q["x"]+q["w"]
            if sign>0:
                u,v=x,min(r,a/s.sx)
                l,t=max(x,b/s.sx),r
            else:
                u,v=max(x,b/s.sx),r
                l,t=x,min(r,a/s.sx)
            if v-u>.001:
                new.append(dict(q,x=at(u),w=(v-u)*k,projection=depth,
                                source="converging transverse courses",estimated=True))
                if q.get("roof"):
                    new[-1]["roof"]=dict(q["roof"],top=point(q["roof"]["top"]))
            if t-l>.001:
                new.append(dict(q,x=l,w=t-l))
        if not new:continue
        new.sort(key=lambda q:q["x"])
        if sign>0:
            new[0].update(w=new[0]["w"]+new[0]["x"],x=0.)
        else:
            new[-1]["w"]=s.wall["width"]-new[-1]["x"]
        for p in front:
            p.update(x=at(p["x"]),w=k*p["w"],y=point(p["y"]),h=k*p["h"],plane=depth,
                     localPitch=p.get("localPitch",s.pitch/s.sy)*k)
        s.panel["strips"]=new
        s.details[:]=[q for q in s.details if ((q["x"]+q["w"]*.5)*s.sx-far)*sign>=0]
        color=paint(tones[0])
        x=far/s.sx
        s.detail("return",(x-.025)*s.sx,(x+.025)*s.sx,0,s.end,depth,color,returnFacing=True)
        for y,tone in rows:
            shade=paint(np.full(3,np.clip(tone,104,235)))
            s.detail("course",(x-.055)*s.sx,(x+.055)*s.sx,y-.04*s.pitch,y+.04*s.pitch,
                     depth+.03,shade,returnFacing=True)
        return 1
    return 0
