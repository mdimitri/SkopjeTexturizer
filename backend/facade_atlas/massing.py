"""Photo evidence frozen before evaluating any 3D candidate.

The depth network predicts relative inverse depth. Remove the perspective trend
of the surveyed plane and compare local depth differences, never absolute ranges.
"""
from functools import lru_cache
from pathlib import Path
import hashlib
import json
import cv2
import numpy as np
from scipy.ndimage import median_filter

from . import store


@lru_cache(maxsize=1)
def estimator():
    from .foreground import Depth
    return Depth()


@lru_cache(maxsize=1)
def revision():
    from .facade_regions import checkpoint
    return hashlib.sha256(str(checkpoint()).encode()+b"".join(Path(__file__).with_name(k+".py").read_bytes()
                          for k in ("massing","roof_skin","foreground","facade_regions","volume_parts"))).hexdigest()


def observe(db,key,wall,valid,report,device,meta):
    from .foreground import predict_batch
    db.execute("""create table if not exists massing_observations(
        scene text,label integer,revision text,payload text,primary key(scene,label,revision))""")
    ident=(key,wall["label"],revision()+device)
    cached=db.execute("select payload from massing_observations where scene=? and label=? and revision=?",ident).fetchone()
    if cached:
        wall["evidence"]=json.loads(cached[0])
        return
    row=db.execute("""select f.idx,f.mask_key,f.file,j.dataset,m.png from frames f
        join jobs j on j.id=f.job join masks m on m.key=f.mask_key
        where f.result_key=? limit 1""",(key,)).fetchone()
    if not row:
        return
    root=(store.ROOT/"captures").resolve()
    src=(root/row["dataset"]/row["file"]).resolve()
    if not src.is_relative_to(root) or src.suffix.lower()!=".jpg":
        raise ValueError("Invalid source image")
    report("Measuring skyline and relative depth")
    image=cv2.imread(str(src))
    mask=cv2.imdecode(np.frombuffer(row["png"],np.uint8),0)
    prediction=None
    if device.startswith("cuda"):
        try:
            model=estimator()
        except (ImportError,OSError):
            report("Local depth model unavailable · silhouette only")
        else:
            idx=row["idx"]
            prediction=predict_batch(db,model,[(idx,None,None,image,row["mask_key"],None)],
                    lambda msg:report("RTX massing · "+msg.replace("foreground ","")))[idx]
    wall["evidence"]=measure(image,mask,prediction,wall,valid)
    from . import facade_regions
    if device.startswith("cuda") and facade_regions.checkpoint() and valid.size and valid.mean()>18:
        data=db.execute("select crop from observations where key=? and label=?",ident[:2]).fetchone()
        if data and data[0]:
            report("RTX · Locating openings, railings and shopfronts")
            from .volume_parts import single_image
            wall["evidence"]["regions"]=single_image(cv2.imdecode(np.frombuffer(data[0],np.uint8),1),valid)
    outline=meta["buildings"][wall["osm"]]["footprint"]
    j=wall["face"]
    a=np.asarray(outline[j])
    unit=(np.asarray(outline[(j+1)%len(outline)])-a)/wall["width"]
    delta=np.array([meta["camera"]["x"],meta["camera"]["z"]])-a
    wall["evidence"]["distance"]=round(float(abs(unit[0]*delta[1]-unit[1]*delta[0])),4)
    if prediction is not None or not device.startswith("cuda"):
        with db:
            db.execute("insert or replace into massing_observations values(?,?,?,?)",
                       (*ident,json.dumps(wall["evidence"],allow_nan=False)))


def measure(image,mask,prediction,wall,valid):
    h,w=valid.shape
    scale=h/wall["height"]
    warp=np.array(wall["warp"],dtype=np.float64)
    extra=min(round(h*.32),round(5*scale))
    transform=warp.copy()
    transform[:,2]-=extra*warp[:,1]
    def rectify(img,flags=cv2.INTER_LINEAR):
        return cv2.warpPerspective(img,transform,(w,h+extra),flags=flags|cv2.WARP_INVERSE_MAP)
    # Search past the surveyed rectangle, but only where the image actually exists.
    allowed=rectify(np.ones(mask.shape,np.uint8),cv2.INTER_NEAREST)>0
    building=rectify(mask,cv2.INTER_NEAREST)>127
    rgb=rectify(image)[:,:,::-1]
    valid=valid>0
    limit=extra+int(.38*h)
    margin=max(4,round(.31*scale))
    signal=cv2.morphologyEx(building[:limit].astype(np.uint8),cv2.MORPH_OPEN,
                          np.ones((max(3,round(.32*scale)),3),np.uint8))
    top=signal.argmax(0)
    x=np.arange(w)
    sky=(top>=margin)&(top<limit-margin)&allowed[np.maximum(0,top-margin),x]
    sky&=valid[:int(h*.50)].mean(0)>.28
    # Require a measurable photo edge across the silhouette.
    tone=rgb.astype(np.float32).mean(2)
    span=max(2,round(.17*scale))
    step=np.abs(tone[(top-span).clip(0),x]-tone[(top+span).clip(0,h+extra-1),x])
    sky&=step>12
    # One sample per 30–50 cm. Use medians over the central wall to suppress
    # stray vegetation, cars, roof boundaries and individual window reveals.
    n=int(np.clip(round(wall["width"]/.36),18,162))
    cuts=np.rint(np.linspace(0,w,n+1)).astype(int)
    profile=np.full(n,np.nan)
    roof=np.full(n,np.nan)
    colors=[""]*n
    if prediction is not None:
        direct=rectify(cv2.resize(prediction,image.shape[1::-1]))[extra:]
        denom=warp[2,0]*x+warp[2,1]*np.arange(h)[:,None]+warp[2,2]
        adjusted=direct*denom
    for i,(l,r) in enumerate(zip(cuts,cuts[1:])):
        good=sky[l:r]
        if len(good) and good.mean()>.56:
            y=int(np.median(top[l:r][good]))
            roof[i]=(y-extra)/scale
            band=rgb[y+1:y+1+max(2,round(.43*scale)),l:r]
            colors[i]="#%02x%02x%02x"%tuple(np.median(band,axis=(0,1)).astype(int))
        if prediction is None:
            continue
        region=np.s_[int(.19*h):int(.73*h),l:r]
        ok=valid[region]
        if ok.size and ok.mean()>.65:
            profile[i]=np.median(adjusted[region][ok])
    supported=np.flatnonzero(np.isfinite(profile)&(profile>0))
    if len(supported)>7:
        # A robust affine correction removes linear drift on oblique views.
        baseline=np.median(profile[supported])
        rel=profile[supported]/baseline
        inliers=np.abs(rel-1)<.18
        for _ in range(3):
            if inliers.sum()<6:
                break
            slope,bias=np.polyfit(supported[inliers],rel[inliers],1)
            trend=np.clip(slope*supported+bias,.6,1.4)
            inliers=np.abs(rel-trend)<.085
        if inliers.sum()>=6:
            profile[supported]=1-trend/np.maximum(rel,.2)
            profile[np.abs(profile)>.45]=np.nan
        else:
            profile[:]=np.nan
    else:
        profile[:]=np.nan
    def clean(x):
        return [round(float(v),4) if np.isfinite(v) else None for v in x]
    from .roof_skin import measure as skins,covering,edge_profiles
    return dict(depth=clean(profile),sky=clean(roof),colors=colors,shape=[w,h],
                lateral=lateral(mask,warp,w,h,scale),
                ends=edge_profiles(mask,warp,top,sky,extra,w/wall['width'],scale),
                cover=covering(tone,rgb,top,sky,w/wall["width"],scale),skins=skins(tone,top,w/wall["width"],scale,sky))


def runs(values,step,threshold):
    """Piecewise coherent sections, keeping unknown image intervals separate."""
    good=np.flatnonzero(np.isfinite(values))
    if not len(good):
        return
    filled=np.interp(np.arange(len(values)),good,values[good])
    smooth=median_filter(filled,3,mode="nearest")
    breaks=np.flatnonzero(np.diff(good)>max(2,.8/step))+1
    for group in np.split(good,breaks):
        start=group[0]
        for j in group[1:]:
            if abs(smooth[j]-np.median(smooth[start:j]))>threshold:
                if (j-start)*step>=1.15:
                    yield int(start),int(j),float(np.median(smooth[start:j]))
                start=j
        end=group[-1]+1
        if (end-start)*step>=1.15:
            yield int(start),int(end),float(np.median(smooth[start:end]))


def resolve(candidate,geometry):
    """Infer attached volumes only where a section is supported by the photo."""
    wall=geometry["wall"]
    e=wall.get("evidence")
    if not e:
        return candidate
    width,height=wall["width"],wall["height"]
    camera=geometry["camera"]
    outline=geometry["footprint"]
    j=wall["face"]
    a=np.asarray(outline[j])
    direction=(np.asarray(outline[(j+1)%len(outline)])-a)/width
    delta=np.array([camera["x"],camera["z"]])-a
    distance=float(abs(direction[0]*delta[1]-direction[1]*delta[0]))
    eye=float(direction@delta)
    e["distance"]=round(distance,4)
    if distance<2:
        return candidate
    sky=np.array(e["sky"],float)
    depth=np.array(e["depth"],float)
    step=width/len(sky)
    panel=candidate.get("relief") or dict(base=0.,baseColor=candidate["wallColor"],
             strips=[dict(x=0.,w=width,projection=0.,color=candidate["wallColor"])])
    existing=panel["strips"]
    intervals=[]
    # Distinguish metric priors from relative evidence. Require coherent width,
    # a contrast to another supported plane and no large perspective correction.
    good=np.flatnonzero(np.isfinite(depth))
    for l,r,z in runs(depth,step,.048):
        if len(good)<12 or abs(z)<.042 or abs(z)>.32 or (r-l)*step<1.6:
            continue
        if l<=good[0]+1 or r>=good[-1]:
            continue
        edge=np.r_[depth[max(0,l-7):l],depth[r:r+7]]
        edge=edge[np.isfinite(edge)]
        if len(edge)<3 or (z-float(np.median(edge)))*np.sign(z)<.042:
            continue
        plane=float(np.clip(z*distance*.78,-min(6,height*.32),min(2.,height*.14)))
        if abs(plane)<.32:
            continue
        left,right=l*step,r*step
        if any(s.get("estimated") and s["x"]<right and s["x"]+s["w"]>left for s in existing):
            continue
        if abs((left+right)*.5-eye)*abs(plane)/distance>min(1.35,(right-left)*.45):
            continue
        intervals.append((left,right,plane))
    strips=[]
    # Keep narrow masonry returns distinct from the main wing. Split the whole
    # volume at level changes without smoothing across a deep observed setback.
    roofs=[]
    for l,r,offset in runs(sky,step,.43):
        if abs(offset)>min(.26*height,6.) or r-l<3:
            continue
        colors=[list(bytes.fromhex(c[1:])) for c in e["colors"][l:r] if c]
        if not colors:
            continue
        color="#%02x%02x%02x"%tuple(np.clip(np.median(colors,axis=0),30,215).astype(int))
        roofs.append((l*step,r*step,offset,color))
    for s in existing:
        cuts={s["x"],s["x"]+s["w"]}
        for l,r,*_ in intervals+roofs:
            for v in (l,r):
                if s["x"]+.03<v<s["x"]+s["w"]-.03 and not s.get("estimated"):
                    cuts.add(v)
        cuts=sorted(cuts)
        for l,r in zip(cuts,cuts[1:]):
            strip=dict(s,x=l,w=r-l)
            mid=(l+r)*.5
            for x,u,plane in intervals:
                if x<=mid<u and not s.get("estimated"):
                    strip.update(projection=plane,estimated=True,source="relative depth",group=round(x,3))
            if s.get("estimated"):
                strip.update(source="repeat spacing",group=round(s["x"],3))
            strips.append(strip)
    if not (roofs or intervals or candidate.get("relief")):
        return candidate
    for p in candidate["parts"]:
        if p["type"].startswith("ground"):
            continue
        mid=p["x"]+p["w"]*.5
        sec=next((s for s in strips if s["x"]<=mid<s["x"]+s["w"]),None)
        if sec and sec.get("source")=="relative depth":
            p["plane"]=sec["projection"]
    for s in strips:
        l,r=s["x"],s["x"]+s["w"]
        dz=s["projection"]
        # Map back to the ray through the visible front. An inset roof behind
        # the eave should not be lowered twice by perspective.
        mid=eye+((l+r)*.5-eye)*distance/max(1.,distance-dz)
        match=next((v for v in roofs if v[0]<=mid<v[1]),None)
        if not match:
            continue
        _,_,offset,color=match
        lip=.12
        # Small differences between pier projections do not imply a sawtooth
        # roof. Fit one eave per contiguous wing above its individual returns.
        roof_plane=dz if s.get("estimated") else .1
        rise=camera["y"]+(height-offset-camera["y"])*(1-(roof_plane+lip)/distance)
        if not .76*height<rise<height+min(4.5,height*.3):
            continue
        # Keep openings intact even where the segmentation bites into the roof.
        highest=max((p["y"]+p["h"] for p in candidate["parts"] if
                    p["x"]<r and p["x"]+p["w"]>l),default=0.)
        top=max(rise,highest+.10,panel["base"]+.20)
        thick=min(.96,max(.12,top-highest-.04),.19+.57*min(1.,abs(offset)))
        s["roof"]=dict(top=round(top,3),band=round(thick,3),lip=lip,color=color)
    from .roof_skin import panels,link,finishes,wraps
    panel.update(strips=strips,skins=panels(strips,candidate["parts"],e.get("skins",[]),eye,distance))
    link(strips,e.get("cover",[]),panel["skins"],eye,distance)
    panel["finishes"]=finishes(strips,panel["skins"])
    wraps(panel,e.get("ends",[]))
    candidate["relief"]=panel
    return candidate


def preview(photo,mask,geometry):
    """A low-detail envelope is allowed even without repeated apertures."""
    if not np.any(mask) or not geometry["wall"].get("evidence"):
        return
    rgb=photo[mask>0][:,::-1]
    color="#%02x%02x%02x"%tuple(np.median(rgb,axis=0).astype(int))
    result=resolve(dict(parts=[],wallColor=color,cutoff=0.,envelopeOnly=True,
        reason="Envelope only · insufficient repeated openings"),geometry)
    if any(s.get("estimated") or s.get("roof") for s in result.get("relief",{}).get("strips",[])):
        return result

def lateral(mask,warp,w,h,scale):
    """Check for detached slab tips outside an OSM edge. Wall ownership
    is unchanged. Record only narrow connected contours at a repeated pitch."""
    from scipy.ndimage import gaussian_filter1d
    from scipy.signal import find_peaks
    pad=int(4*scale)
    if pad<20:return []
    transform=warp.copy()
    transform[:,2]-=pad*warp[:,0]
    extended=cv2.warpPerspective(mask,transform,(w+2*pad,h),flags=cv2.WARP_INVERSE_MAP)>127
    found=[]
    for side,band in [(-1,extended[:,:pad+3][:,::-1]),(1,extended[:,w+pad-3:])]:
        length=(~band).argmax(1)
        length[band.all(1)]=0
        z=gaussian_filter1d(length.astype(float),1.6)
        peaks=find_peaks(z,distance=1.6*scale,prominence=.48*scale)[0]
        if len(peaks)<3:continue
        for p in peaks:
            if z[p]>1.05*scale:
                found.append(dict(side=side,at=int(p),width=round(float(z[p]/scale),3)))
    return found
