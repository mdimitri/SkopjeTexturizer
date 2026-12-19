"""Whole-wall challengers. Observed cells alone enter the grammar.
Geometry is compared twice, before and after context completion.
"""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from math import isfinite
import cv2
import numpy as np
from . import rules, completion, reconstruction as rec, registration



def signature(geo,parts):
    """Review belongs to this projection and mesh, never to a camera index."""
    import hashlib,json
    key=[geo["camera"],geo["footprint"],geo["wall"]["face"],geo["wall"]["warp"],parts]
    return hashlib.sha256(json.dumps(key,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def rejection_file():
    from . import store
    return store.home()/"reviewed_geometry.json"


def reviewed():
    import json
    path=rejection_file()
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def apertures(e):
    # Independently rectify architectural regions and require photo boundaries.
    # A segmented balcony alone may be a sign, painted band or vegetation.
    def components(kind):
        mask=((e.semantic==kind)&e.valid).astype('uint8')
        result=[]
        for x,y,w,h,area in cv2.connectedComponentsWithStats(mask)[2][1:].tolist():
            rail=kind==7
            if area<.47*w*h or min(w,h)<7:continue
            if not (.48<w/e.sx<(7 if rail else 4.5) and .56<h/e.sy<3.6):continue
            if min(x,y,e.w-x-w,e.h-y-h)<3:continue
            patch=e.gray[y-3:y+h+3,x-3:x+w+3].astype(float)
            valid=e.valid[y-3:y+h+3,x-3:x+w+3]
            if valid.mean()<.85:continue
            def border(a,m):
                dif=abs(a[3:-3,:5]-a[3:-3,3:8])
                return float(np.mean(((dif>15)&m[3:-3,:5]&m[3:-3,3:8]).any(1)))
            edges=[border(a,m) for a,m in ((patch,valid),(patch[:,::-1],valid[:,::-1]),
                    (patch.T,valid.T),(patch.T[:,::-1],valid.T[:,::-1]))]
            if sorted(edges)[1]<.38 or np.mean(edges)<.51:continue
            core=patch[3:-3,3:-3]
            if rail:
                guard=(abs(core[2:]-core[:-2])>14).mean(1)
                if (guard>.46).sum()<2 or w/e.sx<1.45:continue
            color=rec.tone(np.median(e.image[y:y+h,x:x+w][mask[y:y+h,x:x+w]>0],axis=0))
            result.append(dict(x=x/e.sx,y=(e.h-y-h)/e.sy,w=w/e.sx,h=h/e.sy,rail=rail,
                angle=0,role="opening",color=color,frame="#cecbc2",type="balcony.loggia" if rail else "window.recessed",
                z=-.45 if rail else -.15,d=.88 if rail else .08,panes=max(1,round(w/e.sx/.88)),
                style="pickets",infill=color,railHeight=min(1.,.75*h/e.sy)))
        return result
    with ThreadPoolExecutor(2) as pool:
        windows,terraces=pool.map(components,(3,7))
    cells=[]
    for p in sorted(terraces+windows,key=lambda a:-a["w"]*a["h"]):
        if not any(completion.overlaps(p,q) for q in cells):cells.append(p)
    return cells


def lattice(e,device):
    from .grammar_worker import profiles
    if e.distance<2 or min(e.sx,e.sy)<5:return
    cells=apertures(e)
    if not 3<=len(cells)<=350:return
    cx,cy=completion.center,completion.middle
    tracks=[]
    for p in sorted(cells,key=cx):
        track=next((group for group in tracks if abs(cx(group[0])-cx(p))<.24 and
            group[0]["rail"]==p["rail"] and abs(group[0]["w"]-p["w"])<.34),None)
        if track is None:tracks.append([p])
        else:track.append(p)
    gaps=[]
    for track in tracks:
        track.sort(key=cy)
        gaps.extend(cy(b)-cy(a) for a,b in zip(track,track[1:]) if 2.15<cy(b)-cy(a)<4.45)
    # A repeated row across bays corroborates a single-storey frontage.
    pitch=float(np.median(gaps)) if gaps else 3.2
    keep=[]
    for j,track in enumerate(tracks):
        for p in track:
            if len(track)==1 and not any(q is not p and abs(cy(q)-cy(p))<.27 for q in cells):continue
            p["bay"]=str(j)
            keep.append(p)
    if len(keep)<3:return
    surface=e.valid&(e.semantic==2)
    if surface.sum()<100:surface=e.valid
    paint=rec.tone(np.percentile(e.image[surface],60,axis=0))
    relief=dict(base=0.,baseColor=paint,details=[],strips=[dict(x=0.,w=e.wall["width"],projection=0.,color=paint)])
    proposal=dict(parts=keep,wallColor=paint,pitch=pitch,relief=relief)
    graph=rules.infer(proposal,e.geo,profiles(e.image,e.valid.astype("uint8"),keep,e.wall,device))
    if sum(s["count"]-len(s["unknown"]) for s in graph["design"]["stations"])!=len(keep):return
    graph["localOnly"]=True
    graph["design"]["pitchAssumed"]=not bool(gaps)
    return graph


def volume(e,graph):
    """Infer a piecewise 3D envelope from independently fitted bay boundaries."""
    g=deepcopy(graph)
    mesh=rules.synthesize(g,e.geo)["parts"]
    d=g["design"]
    groups={}
    for p in mesh:
        if p.get("assembly"):groups.setdefault(p["bay"],[]).append(p)
    if not groups:return
    strips=[]
    centers=sorted((float(np.median([completion.center(p) for p in group])),key) for key,group in groups.items())
    if any(b-a<.4 for (a,_),(b,_) in zip(centers,centers[1:])):return
    l=0.
    for j,(center,key) in enumerate(centers):
        group=groups[key]
        p=group[0]
        r=.5*(center+centers[j+1][0]) if j+1<len(centers) else e.wall["width"]
        lo,hi=round(l*e.sx),round(r*e.sx)
        visible=(e.semantic[:,lo:hi]==2)&e.valid[:,lo:hi]
        if visible.sum()>80:
            color=rec.tone(np.percentile(e.image[:,lo:hi][visible],60,axis=0))
        else:color=d["wallColor"]
        # Recessed terrace with flush guard versus projecting platform.
        z=-p["d"] if p["rail"] else 0.
        d["stations"][int(key)]["plane"]=z
        strips.append(dict(x=l,w=r-l,color=color,projection=z))
        l=r
    d["relief"]["strips"]=strips
    return g



def retain_shell(e,old,graph):
    """Refit measured apertures in world space on independently recovered planes."""
    prior=old["graph"]["design"]
    if not prior.get("relief"):return
    new=deepcopy(graph)
    d=new["design"]
    d["relief"]=deepcopy(prior["relief"])
    d["ground"]=deepcopy(prior["ground"])
    new["observed"]+=len(d["ground"])
    for j,s in enumerate(d["stations"]):
        strip=next((v for v in d["relief"]["strips"] if v["x"]<=s["x"]<v["x"]+v["w"]),None)
        if not strip:return
        z=strip["projection"]
        aid=rules.token(d["sequence"],j).split("/")[0]
        a=new["assemblies"][aid]
        k=1-(z+(a["depth"] if a["guard"] else 0))/e.distance
        if not .72<k<1.3:return
        s["plane"]=z
        s["x"]=e.eye+(s["x"]-e.eye)*k
        for key,v in s["offsets"].items():
            y=d["origin"]+int(key)*d["pitch"]+v
            s["offsets"][key]=v+(y-e.alt)*(k-1)
        clone="plane"+str(j)
        new["assemblies"][clone]=dict(a,width=a["width"]*k,height=a["height"]*k)
        d["sequence"]["exceptions"][str(j)]=clone+"/"+rules.token(d["sequence"],j).split("/")[1]
    return new


def combine(e,old,graph):
    """Fuse the newly measured window field with existing structural wings and terraces."""
    new=deepcopy(old["graph"])
    existing=rules.synthesize(new,e.geo)["parts"]
    proposed=rules.synthesize(graph,e.geo)["parts"]
    strips=new["design"].get("relief",{}).get("strips",[])
    blocked=[p for p in existing if p["role"]=="opening"]
    for p in proposed:
        if p["role"]!="opening" or p.get("rail"):continue
        x,y=completion.center(p),completion.middle(p)
        strip=next((v for v in strips if v["x"]<=x<v["x"]+v["w"]),{})
        z=strip.get("projection",0)
        k=1-z/e.distance
        if not .75<k<1.25:continue
        x,y=e.eye+(x-e.eye)*k,e.alt+(y-e.alt)*k
        w,h=p["w"]*k,p["h"]*k
        test=dict(x=x-w/2,y=y-h/2,w=w,h=h)
        if any(completion.overlaps(test,q) for q in blocked):continue
        count=new["observed"]
        rec.insert(new,[(x,y,w,h,p["color"])],"field",p["bars"],p["transoms"],p["frame"])
        if count!=new["observed"]:
            new["design"]["stations"][-1]["plane"]=z
            blocked.append(test)
    if new["observed"]>old["graph"]["observed"]:return new

REVISION="podium_wings"


def frontage(e):
    """Recover a common header, structural piers and the openings between them."""
    from .architecture import runs
    valid=e.valid
    fg=np.isin(e.semantic,(4,12))&valid
    if e.distance<2 or fg.sum()<.5*e.sx*e.sy or min(e.sx,e.sy)<6:return []
    lo=max(0,e.h-round(3.9*e.sy))
    hi=e.h-round(.18*e.sy)
    if hi-lo<1.6*e.sy:return []
    # Collapse support across scales, rejecting signs suspended above the sill.
    anchored=fg[e.h-round(1.48*e.sy):hi].sum(0)>.38*e.sy
    clusters=runs(anchored,round(.36*e.sx),round(.5*e.sx))
    if not clusters:return []
    shade=e.gray.astype(np.float32)
    def gradient(m):
        span=max(1,round(m*e.sx))
        filt=cv2.GaussianBlur(shade,(0,0),max(.5,.4*span))
        dev=cv2.blur(abs(filt-cv2.blur(filt,(span*7,span*7))),(span*7,span*7))
        def axis(k):
            a,b=np.roll(filt,span,k),np.roll(filt,-span,k)
            ok=np.roll(valid,span,k)&np.roll(valid,-span,k)&valid
            return ok&(abs(a-b)>np.maximum(7,dev*1.25))
        return axis(0),axis(1)
    with ThreadPoolExecutor(3) as pool:
        pairs=list(pool.map(gradient,(.04,.10,.18)))
    gh,gv=[np.sum(s,axis=0)>=2 for s in zip(*pairs)]
    supported=[]
    for a,b in clusters:
        # A long horizontal break at a plausible ground-floor ceiling.
        t=lo+int(np.argmax(gh[lo:e.h-round(1.9*e.sy),a:b].mean(1)))
        if gh[t,a:b].mean()<.34:continue
        if fg[t:hi,a:b].mean()<.22 or valid[t:hi,a:b].mean()<.62:continue
        supported.append((t,a,b))
    if not supported:return []
    head=max(supported,key=lambda p:sum(b-a for t,a,b in supported if abs(p[0]-t)<.3*e.sy))[0]
    resp=gv[head+2:hi].mean(0)
    # Continuous vertical supports identify each frame. Isolated text strokes
    # occupy only a small portion of this height and are discarded.
    result=[]
    for a,b in clusters:
        if valid[head:hi,a:b].mean()<.6 or fg[head:hi,a:b].mean()<.22:continue
        def jamb(x):
            rad=round(.42*e.sx)
            cols=np.arange(max(1,x-rad),min(e.w-1,x+rad))
            return int(cols[np.argmax(resp[cols]-.14*abs(cols-x)/rad)])
        l,r=jamb(a),jamb(b)
        if min(resp[l],resp[r])<.24 or not .72<(r-l)/e.sx<6.2:continue
        if any(l<q["x"]*e.sx+q["w"]*e.sx+2 for q in result):continue
        support=valid[head:hi,l:r]
        if support.mean()<.68:continue
        posts=[]
        for j in np.argsort(-resp[l:r])+l:
            if resp[j]<.46:break
            if min(abs(j-i) for i in [l,r,*posts])>.52*e.sx:posts.append(int(j))
        pane=e.image[head:hi,l:r][support]
        key="front"+str(l)
        door=(e.semantic[head:hi,l:r]==4).mean()>.26
        result.append(dict(bay=key,cell=key,role="opening",type="ground.entry" if door else "ground.glazing",
             x=l/e.sx,y=.09,w=(r-l)/e.sx,h=(e.h-head)/e.sy-.09,z=-.48 if door else -.22,d=.08,
             angle=0,rail=False,color=rec.tone(np.median(pane,axis=0)),frame="#514f4c",
             bars=[(i-l)/(r-l) for i in sorted(posts)],panes=1+len(posts),transoms=[]))
    return result


def pitched_envelope(e,relief):
    """Raise an inferred ridge behind the measured cornice. Preserve the drip edge."""
    s=relief["strips"][0]
    roof=s.get("roof",{})
    if not roof.get("cover") or e.wall.get("height_source")!="assumed":return False
    top=e.valid.argmax(0)
    supported=e.valid.sum(0)>1.2*e.sy
    if supported.sum()<4*e.sx:return False
    # Suppress isolated peaks at two physical scales. Refuse cropped skylines
    # and taller structures inconsistent with a single pitched shop volume.
    profile=(e.h-top[supported])/e.sy
    if np.percentile(profile,98)>=e.wall["height"]-.15:return False
    peaks=[]
    for scale in (.35,.85):
        n=max(1,round(scale*e.sx))
        peaks.append(np.median(np.lib.stride_tricks.sliding_window_view(profile,n),axis=1).max())
    high=max(float(np.percentile(profile,97)),min(peaks))
    if high-roof["top"]>1.65:return False
    # Bring the visible front up to the silhouette including pixel uncertainty.
    # A gentle further rise to the ridge is inferred, never a training target.
    lift=max(0.,high-roof["top"])+max(.10,2/e.sy)
    if roof["top"]+lift+.5>e.wall["height"]:return False
    roof["top"]+=lift
    roof["cover"]["drop"]+=lift
    relief["proxyHeight"]=roof["top"]
    relief["pitchRise"]=min(.8,roof["cover"]["drop"]*.32)
    relief["pitchInferred"]=True
    for p in relief["rearEaves"]:p["h"]=roof["top"]
    return True


def retail_roof(e,relief,head):
    """Test the actual pixels above a stable ownership boundary for open sky."""
    if e.wall.get("height_source")!="assumed" or not hasattr(e,"source"):return
    from . import store
    root=(store.ROOT/"captures").resolve()
    path=(root/e.source["dataset"]/e.source["file"]).resolve()
    if not path.is_relative_to(root) or path.suffix.lower()!=".jpg":return
    photo=cv2.imread(str(path))
    if photo is None:return
    top=e.valid.argmax(0)
    cols=np.flatnonzero(e.valid.any(0)&(top>1.3*e.sy)&(top<e.h-(head+.6)*e.sy))
    if len(cols)<3.5*e.sx:return
    center=int(np.median(top[cols]))
    cols=cols[abs(top[cols]-center)<.26*e.sy]
    if len(cols)<3.5*e.sx:return
    image=cv2.warpPerspective(photo,np.array(e.wall["warp"],float),(e.w,e.h),flags=cv2.WARP_INVERSE_MAP|cv2.INTER_LINEAR)
    above=image[center-round(e.sy):center-round(.35*e.sy),cols].astype(float)
    if np.mean((above[:,:,0]>150)&(above[:,:,0]+10>above[:,:,2]))<.68:return
    height=(e.h-center)/e.sy
    t=center+round(.45*e.sy)
    color=rec.tone(np.median(image[t,cols],axis=0))
    roof=dict(top=height,band=.18,lip=.12,color=color,source="measured shop eave")
    # A continuous colour break below a tiled cap gives its visible drop.
    edge=np.abs(np.diff(e.gray[:,cols].astype(float),axis=0))
    first=center+round(.62*e.sy)
    last=min(e.h-round((head+.22)*e.sy),center+round(2.4*e.sy))
    if last>first and (edge[first:last]>15).mean(1).max()>.42:
        drop=(first+int(np.argmax((edge[first:last]>15).mean(1)))-center)/e.sy
        roof["cover"]=dict(drop=drop,outset=.44,color=color,spacing=.34,inferred=True)
    relief["strips"][0]["roof"]=roof
    relief["rearEaves"]=[dict(x=x,h=height,inferred=True) for x in (0.,e.wall["width"])]


def shop_hypotheses(e,old,device):
    from .grammar_worker import profiles
    group=frontage(e)
    if not group:return
    if old:
        g=deepcopy(old["graph"])
        previous=rules.synthesize(g,e.geo)["parts"]
        occupied=[p for p in previous if p.get("role")=="opening"]
        extra=[p for p in group if not any(completion.overlaps(p,q) for q in occupied)]
        if extra:
            g["design"]["ground"].extend(extra)
            g["observed"]+=len(extra)
            g["localOnly"]=True
            yield "Independent street-level register",g
    if len(group)<2:return
    # One measured frontage is sufficient. There is no statistical claim about
    # storeys above it. Use a single local row with its actual mullion positions.
    upper=[dict(p,type="window.recessed") for p in group]
    surface=e.image[e.valid&(e.semantic==2)]
    if not len(surface):return
    paint=rec.tone(np.percentile(surface,55,axis=0))
    relief=dict(base=0.,baseColor=paint,details=[],strips=[dict(x=0.,w=e.wall["width"],projection=0.,color=paint)])
    retail_roof(e,relief,max(p["y"]+p["h"] for p in group))
    proposal=dict(parts=upper,wallColor=paint,pitch=3.2,relief=relief)
    graph=rules.infer(proposal,e.geo,profiles(e.image,e.valid.astype("uint8"),upper,e.wall,device))
    graph["localOnly"]=True
    graph["design"]["pitchAssumed"]=True
    for j,p in enumerate(group):
        a,b=rules.token(graph["design"]["sequence"],j).split("/")
        ident="display"+str(j)
        graph["elements"][ident]=dict(graph["elements"][graph["assemblies"][a]["frame"]],bars=p["bars"],transoms=[])
        graph["assemblies"][ident]=dict(graph["assemblies"][a],frame=ident)
        graph["design"]["sequence"]["exceptions"][str(j)]=ident+"/"+b
    yield "Shared lintel and recessed storefronts",graph
    pitched=deepcopy(graph)
    if pitched_envelope(e,pitched["design"]["relief"]):
        yield "Shared lintel and pitched volume",pitched




def vertical_witness(e):
    """Metric-scale line votes, normalized by local contrast and valid ray support."""
    data=e.gray.astype(np.float32)
    # A coarse projected pixel can span several rectified samples on a distant wall.
    warp=np.asarray(e.wall["warp"],float)
    v=np.array([[[e.w*.5,e.h*.5],[e.w*.5+1,e.h*.5]]],float)
    rays=cv2.perspectiveTransform(v,warp)[0]
    pixel=1/max(.15,float(np.linalg.norm(rays[0]-rays[1])))
    def response(metres):
        span=max(1,round(max(pixel,metres*e.sx)))
        if span*4>=e.w:return np.zeros(e.w)
        smooth=cv2.GaussianBlur(data,(0,0),max(.55,span*.48))
        change=abs(smooth[:,span*2:]-smooth[:,:-span*2])
        size=(span*5+1,max(3,round(1.4*e.sy)))
        mean=cv2.blur(data,size)
        variance=np.maximum(0,cv2.blur(data*data,size)-mean*mean)
        valid=cv2.erode(e.valid.astype("uint8"),np.ones((3,2*span+1),np.uint8))[:,span:-span]>0
        vote=(change>np.maximum(6,.65*np.sqrt(variance[:,span:-span])))&valid
        # Require separate vertical regions to agree, suppressing single lintels.
        bands=np.array_split(vote,5,axis=0)
        score=np.sort([band.mean(axis=0) for band in bands],axis=0)
        return np.pad(.5*(score[-2]+score[-3]),span)
    with ThreadPoolExecutor(3) as pool:
        return np.median(list(pool.map(response,(.06,.17,.36))),axis=0)


def wing_fields(e,g):
    """Partition a wall into depth plateaus, with the original opening rays held fixed."""
    d=g["design"]
    relief=d.get("relief",{})
    strips=relief.get("strips",[])
    profile=np.array(e.wall.get("evidence",{}).get("depth",[]),float)
    if len(strips)<2 or np.isfinite(profile).sum()<10 or e.distance<6 or min(e.w,e.h)<40:return
    if relief.get("overhang") or d.get("mirror") or d.get("stagger"):return
    width=e.wall["width"]
    step=width/len(profile)
    xs=(np.arange(len(profile))+.5)*step
    edges=vertical_witness(e)
    seams=[]
    # Robust signed steps across short and long windows distinguish a return
    # from a single dark opening. Missing depth samples never vote.
    for i in range(1,len(strips)):
        x=strips[i]["x"]
        if min(x,width-x)<1.25:continue
        jumps=[]
        for radius in (1.45,2.7,4.5):
            a=profile[(xs>=x-radius)&(xs<x)&np.isfinite(profile)]
            b=profile[(xs<=x+radius)&(xs>=x)&np.isfinite(profile)]
            if min(len(a),len(b))>=2:jumps.append(float(np.median(b)-np.median(a)))
        if len(jumps)<2 or abs(np.median(jumps))<.026 or min(jumps)*max(jumps)<=0:continue
        z=strips[i]["projection"]
        k=1-z/e.distance
        pos=round((e.eye+(x-e.eye)/k)*e.sx)
        rad=max(2,round(.36*e.sx))
        if pos<rad or pos+rad>=e.w:continue
        support=float(edges[pos-rad:pos+rad+1].max())
        if support<.23:continue
        seams.append((i,x,float(np.median(jumps)),support))
    if not seams:return
    # Compare independently bounded wings with one joint massing solution.
    spans=[]
    for i,x,jump,s in seams:
        for j,y,other,t in seams:
            if j<=i or not 1.65<y-x<16 or jump*other>=0:continue
            inside=profile[(xs>=x)&(xs<y)&np.isfinite(profile)]
            flank=profile[((abs(xs-x)<2.5)&(xs<x)|(abs(xs-y)<2.5)&(xs>=y))&np.isfinite(profile)]
            if min(len(inside),len(flank))<4:continue
            delta=float(np.median(inside)-np.median(flank))
            if delta*jump<=0 or abs(delta)<.035:continue
            reference=.5*(strips[i-1]["projection"]+strips[j]["projection"])
            target=reference+float(np.clip(delta*e.distance,-2.8,1.85))
            old=float(np.median([p["projection"] for p in strips[i:j]]))
            shift=target-old
            if abs(shift)<.38 or abs(shift)>3:continue
            spans.append((abs(delta)*min(s,t),i,j,x,y,shift))
    chosen=[]
    for item in sorted(spans,reverse=True):
        if all(item[2]<=q[1] or item[1]>=q[2] for q in chosen):chosen.append(item)
        if len(chosen)>=3:break
    for blocks in [[q] for q in chosen]+([chosen] if len(chosen)>1 else []):
        new=deepcopy(g)
        design=new["design"]
        shape=design["relief"]
        possible=True
        for strength,i,j,l,r,shift in blocks:
            for strip in shape["strips"][i:j]:
                strip["projection"]+=shift
            for piece in shape.get("details",[]):
                if l<=piece["x"]+.5*piece["w"]<r and piece["kind"]!="plinth":piece["z"]+=shift
            for index,station in enumerate(design["stations"]):
                if not l<=station["x"]<r:continue
                token=rules.token(design["sequence"],index)
                if token=="?":continue
                aid,rid=token.split("/")
                a=new["assemblies"][aid]
                z=station.get("plane",0)+(a["depth"] if a.get("guard") else 0)
                k=1-shift/(e.distance-z)
                x=e.eye+(station["x"]-e.eye)*k
                if not .76<k<1.24 or x-.5*a["width"]*k<l-.08 or x+.5*a["width"]*k>r+.08:
                    possible=False
                    break
                station["x"]=x
                station["plane"]=station.get("plane",0)+shift
                period=design["pitch"]*station.get("pitchScale",1)
                for f in range(station["start"],station["start"]+station["count"]):
                    kf=str(f)
                    off=station.setdefault("offsets",{}).get(kf,0)
                    station["offsets"][kf]=off+(design["origin"]+period*f+off-e.alt)*(k-1)
                for f in station.get("heights",{}):station["heights"][f]*=k
                ident="wing"+str(index)
                new["assemblies"][ident]=dict(a,width=a["width"]*k,height=a["height"]*k)
                design["sequence"]["exceptions"][str(index)]=ident+"/"+rid
            if not possible:break
        if possible:
            new["localOnly"]=True
            yield "Full height depth wings",new


def podium_break(e,parts):
    """Find a long, locally contrasting coping line in a gap between storeys."""
    if min(e.sx,e.sy)<5 or e.distance<6 or e.wall["height"]<6:return
    low=max(0,e.h-round(min(8.,e.wall["height"]-.95)*e.sy))
    high=e.h-round(2.65*e.sy)
    rows=np.arange(low,high)
    for p in parts:
        y=(e.h-rows)/e.sy
        rows=rows[(y<p["y"]-.14)|(y>p["y"]+p["h"]+.34)]
    if not len(rows):return
    gray=e.gray.astype(np.float32)
    def score(scale):
        r=max(1,round(scale*e.sy))
        a,b=rows-r,rows+r
        ok=e.valid[a]&e.valid[b]&e.valid[rows]
        delta=gray[a]-gray[b]
        changed=ok&(np.abs(delta)>np.maximum(9,.12*(gray[a]+gray[b])*.5))
        n=np.maximum(1,ok.sum(1))
        strong=np.maximum((changed&(delta>0)).sum(1),(changed&(delta<0)).sum(1))
        return np.where(n>max(.28*e.w,3.8*e.sx),strong/n,0.)
    with ThreadPoolExecutor(3) as pool:
        votes=np.stack(list(pool.map(score,(.08,.22,.52))))
    strength=np.median(votes,axis=0)
    i=int(strength.argmax())
    if strength[i]<.37:return
    line=int(rows[i])
    y=(e.h-line)/e.sy
    if not any(p["y"]>y for p in parts):return
    def paint(a,b):
        surface=e.valid[a:b]&(e.semantic[a:b]==2)
        if surface.sum()<max(24,e.sx*e.sy*.6):return
        return rec.tone(np.percentile(e.image[a:b][surface],58,axis=0))
    base=paint(line+max(1,round(.24*e.sy)),e.h)
    upper=paint(0,line-max(1,round(.25*e.sy)))
    if not base or not upper:return
    return y,base,upper,float(strength[i])


def podium_fields(e,graph):
    relief=graph["design"].get("relief") or {}
    strips=relief.get("strips",[])
    if not strips or relief.get("overhang") or relief.get("podium") or relief.get("upperSurvey"):return
    if any(s.get("roof",{}).get("cover") for s in strips):return
    parts=rules.synthesize(graph,e.geo)["parts"][1:]
    if not parts:return
    step=podium_break(e,parts)
    if not step:return
    y,base,upper,confidence=step
    if any(p.get("rail") for p in parts if p["y"]<y):return
    if any(p["kind"] not in ("plinth","course") and p["y"]<y for p in relief.get("details",[])):return
    if any(s.get("roof",{}).get("top",999)<y+.45 for s in strips):return
    front=max(s["projection"] for s in strips)
    back=min(0.,min(s["projection"] for s in strips))
    if back< -2.7:return
    # Compare shallow projecting storefront and deep podium alternatives.
    # Position observed openings on the same camera rays as the source plane.
    for depth in (.48,1.65):
        if depth>.16*e.distance or depth<front+.08:continue
        g=deepcopy(graph)
        shape=g["design"]["relief"]
        k=1-depth/e.distance
        h=e.alt+(y-e.alt)*k
        if h<2.35 or h>y+.12:continue
        shape.update(base=h,baseColor=base,podium=dict(depth=depth,scale=k,
                     anchorX=e.eye,anchorY=e.alt,inferred=True,edgeSupport=confidence,back=back))
        if len(strips)==1:shape["strips"][0]["color"]=upper
        shape["details"]=[p for p in shape.get("details",[]) if p["y"]>=y and p["kind"]!="plinth"]+[dict(kind="coping",x=0.,y=h-.14,z=back-.025,
            w=e.wall["width"],h=.14,d=depth+.14-back,color=base)]
        g["localOnly"]=True
        yield "Projecting podium and setback upper facade",g


def variants(e,device,old):
    if old:yield from podium_fields(e,old["graph"])
    yield from shop_hypotheses(e,old,device)
    if old:yield from wing_fields(e,old["graph"])
    g=lattice(e,device)
    if not g:return
    yield "Independent aperture lattice",g
    yield from podium_fields(e,g)
    other=volume(e,g)
    if other:
        yield "Bay planes and inset terraces",other
        yield from wing_fields(e,other)
    if old:
        retained=retain_shell(e,old,g)
        if retained:yield "Rebuilt field on prior relief",retained
        merged=combine(e,old,g)
        if merged:yield "Independent windows with structural wings",merged


def decide(a,b):
    """Positive gains favor the candidate. Missing evidence cannot win a vote."""
    gains={}
    for key in ("openingError","balconyError","depthError","skylineError","roofError"):
        if a.get(key) is None:continue
        if b.get(key) is None:return False,-100,"lost evidence"
        gains[key]=a[key]-b[key]
    if not all(isfinite(x) for x in [*gains.values(),a["loss"],b["loss"],a["iou"],b["iou"]]):
        return False,-100,"invalid"
    if b["missing"]>a["missing"]+.05:return False,-100,"lost support"
    if a["loss"]+1.25<b["loss"] or a["iou"]-b["iou"]>.025:return False,-100,"secondary limit"
    if any(v<(-2 if k in ("skylineError","roofError") else -4) for k,v in gains.items()):
        return False,-100,"structural loss"
    w=dict(openingError=.22,balconyError=.27,depthError=.25,skylineError=.16,roofError=.10)
    geo=sum(w[k]*v for k,v in gains.items())
    edge=100*(b["shape"]-a["shape"])
    if edge < -3:return False,-100,"lost physical edge alignment"
    gain=geo+.20*edge+.12*(a["loss"]-b["loss"])+8*(b["iou"]-a["iou"])
    trade=b["loss"]>a["loss"]+.0001 or b["iou"]<a["iou"]-.00001
    if trade and (geo<.85 or (edge<.5 and sum(v>.6 for v in gains.values())<2)):
        return False,gain,"uncorroborated trade"
    if geo<.15 or gain<.35:return False,gain,"no structural gain"
    return True,gain,"trade" if trade else "improved"


def compete(src,geo,image,mask,old,device,cam,keep=False):
    e=rec.Evidence(geo,image,mask)
    e.source=src
    options=[]
    if not 2<=e.wall["width"]<=300 or not 2<=e.wall["height"]<=400:return old,[]
    try:
        for name,g in variants(e,device,old):
            try:built=rules.synthesize(g,geo)
            except ValueError:continue
            raw=built["parts"]
            if built["skipped"] or registration.collisions(raw):continue
            filled=completion.complete(raw,geo,g["design"]["pitch"],mask)
            if registration.collisions(filled):continue
            if any(not all(isfinite(p[k]) for k in ("x","y","w","h","d","z")) or
                   min(p["w"],p["h"],p["d"])<=0 for p in filled):continue
            options.append((name,g,raw,filled))
    except ValueError as ex:
        if keep:return old,[dict(reason=str(ex),accepted=False)]
        return old,[]
    if not options:return old,[]
    if old:
        g=old["graph"]
        raw=rules.synthesize(g,geo)["parts"]
        filled=completion.complete(raw,geo,g["design"]["pitch"],mask)
    else:
        raw=[dict(options[0][2][0])]
        raw[0].pop("relief",None)
        filled=raw
    models=[raw,filled]+[p for _,_,x,y in options for p in (x,y)]
    values=cam.compare(src,geo,models,detailed=True)
    for result,parts in zip(values,models):
        result["iou"]=e.overlap(parts)
    vetoes=reviewed()
    best=0
    winner=old
    trials=[]
    for j,(name,g,raw,filled) in enumerate(options):
        now=values[2*j+2:2*j+4]
        checks=[decide(a,b) for a,b in zip(values,now)]
        gain=min(c[1] for c in checks)
        allowed=all(c[0] for c in checks)
        if old:
            prior=old["graph"]["design"].get("relief",{})
            if prior!=g["design"]["relief"] and (prior.get("upperSurvey") or any(s.get("roof",{}).get("cover") for s in prior.get("strips",[]))) and not g["design"]["relief"].get("upperSurvey"):
                allowed=False
                checks.append((False,0,"unverified roof replacement"))
            if any(sum(bool(p.get("rail")) for p in a)<sum(bool(p.get("rail")) for p in b) for a,b in [(raw,models[0]),(filled,models[1])]):
                allowed=False
                checks.append((False,0,"lost terraces"))
            if len(filled)<.85*len(models[1]):
                allowed=False
                checks.append((False,0,"lost facade coverage"))
        elif name.startswith("Shared lintel and "):
            # Use explicitly labeled door/shop pixels for street-level coverage.
            # Keep the original window IoU in the audit for historical comparison.
            glass=np.isin(e.semantic,(4,12))&e.valid
            footprint=e.footprint(raw)
            evidence=float((glass&footprint).sum()/max(1,(glass|footprint).sum()))
            now[0]["storefrontIoU"]=evidence
            if evidence<.26 or gain<1.5 or now[0]["shape"]<.12:
                allowed=False
                checks.append((False,0,"uncertain frontage"))
        elif now[0]["iou"]<.2 or gain<1.5 or now[0]["shape"]<.12:
            allowed=False
            checks.append((False,0,"partial outline only"))
        if vetoes and signature(geo,raw) in vetoes:
            allowed=False
            checks.append((False,0,"visually rejected mesh"))
        trial=dict(name=name,gain=gain,accepted=False,before=values[:2],after=now,reasons=[c[2] for c in checks])
        if keep:trial["graph"]=g
        trials.append(trial)
        if allowed and gain>best:
            winner=dict(graph=g,geometry=geo,scores=dict(structuralRecovery=dict(source=name,gain=gain)))
            best=gain
            for t in trials:t["accepted"]=False
            trial["accepted"]=True
    return winner,trials
