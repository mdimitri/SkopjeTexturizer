"""Single-wall library search and review-only grammar drafts."""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import base64, json, zlib
import cv2
import numpy as np
import torch

from ..geometry import build_facades
from ..models import BuildingPrism
from . import fitter
from .compose import compose, preset
from .families import representatives, scale_range, parse_variant, FAMILIES, AXES
from .node import Node
from .layout import LayoutError


def propose(meta, wall, crop, valid, report, workers=4, device="cuda"):
    w,h,index = wall["width"],wall["height"],wall["face"]
    b = meta["buildings"][wall["osm"]]
    if not wall["usable"] or wall["coverage"]<.25 or min(w,h)<2 or max(w,h)>150:
        return dict(status="Insufficient evidence or unsupported dimensions",drafts={})
    shape = (round(w*fitter.SCALE),round(h*fitter.SCALE))
    rgb = cv2.resize(crop[:,:,::-1],shape,interpolation=cv2.INTER_AREA)
    seen = cv2.resize(valid,shape,interpolation=cv2.INTER_NEAREST)>0
    if seen.mean()<.25:
        return dict(status="Too few valid pixels",drafts={})
    footprint = b["footprint"]
    model = BuildingPrism(id=wall["osm"],footprint_local=footprint,footprint_latlon=[],
        centroid_local=np.mean(footprint,axis=0).tolist(),height=h,facades=build_facades(footprint))
    front = next(f.normal for f in model.facades if f.index==index)
    n = b.get("storeys") or fitter.find_floors(model,{index:(rgb,seen)}).count
    if h/n<1 or h/n>9:
        return dict(status="Check storey count and height",drafts={})
    grid = fitter.Floors(np.linspace(0,h,n+1).tolist())
    model = model.model_copy(update={"levels":n})
    report("Reading storeys, openings and bays")
    free = fitter.read_wall(rgb,seen,w,grid)
    stored = fitter.preset_faces(fitter.load_library(),model,n)
    designs = {k:v[index] for k,v in stored.items() if index in v}
    for key in representatives():
        spec = preset(key)
        (low,high),_ = scale_range(key,spec)
        if .6*low<=n<=1.6*high:
            designs[key] = None

    def render(key, recipe=False):
        try:
            face = designs.get(key)
            if face is None:
                tree = compose({**preset(key),"volumes":None},model,front=front)
                face = next(f for f in tree.children[0].children if f.level=="face" and f.params["index"]==index)
                face.palette = {**tree.palette,**face.palette}
            face = fitter.recolor(face,rgb,seen,w,h)
            if recipe:
                return face
            return key,fitter.raster(face,w,h)
        except (LayoutError,StopIteration):
            return None

    # Compare structural residuals before any patching or borrowing.
    image = torch.as_tensor(rgb,device=device,dtype=torch.float32)
    mask = torch.as_tensor(seen,device=device)
    def score(images):
        from .structural_score import screen
        batch=torch.as_tensor(np.stack(images),device=device).float()
        structure=screen(batch.mean(-1),image.mean(-1),mask)
        error=.82*structure+.18*(batch-image).abs().mean(-1).clamp_max(80)
        return error[:,mask].mean(1).tolist()
    best,base,count = None,None,0
    losses = {}
    def evaluate(names,stage):
        nonlocal best,base,count
        for i in range(0,len(names),12):
            report(f"{stage} {i+1}–{min(i+12,len(names))}/{len(names)}")
            batch = [r for r in pool.map(render,names[i:i+12]) if r]
            if not batch:
                continue
            count += len(batch)
            for (key,pixels),loss in zip(batch,score([p for _,p in batch])):
                losses[key]=loss
                if best is None or (loss,key)<best:
                    best,base = (loss,key),pixels
    with ThreadPoolExecutor(max_workers=workers) as pool:
        evaluate(sorted(designs),"Comparing families")
        shortlist = [k for k in sorted(losses,key=losses.get) if parse_variant(k)][:3]
        for initial in shortlist:
            chosen = initial
            for pos,axis in enumerate(FAMILIES[parse_variant(initial)[0]].axes,1):
                parts = list(parse_variant(chosen))
                trials = ["_".join(parts[:pos]+[value]+parts[pos+1:]) for value in AXES[axis]]
                evaluate([k for k in trials if k not in losses],f"Tuning {axis}")
                chosen = min([chosen]+trials,key=lambda k:losses.get(k,float("inf")))
    if not best:
        return dict(status="No compatible layouts",drafts={})
    report("Measuring residuals and drafting alternatives")
    reading = fitter.raster(free,w,h)
    free_loss = score([reading])[0]
    loss,key = best
    err = np.abs(rgb.astype(float)-base).mean(-1)
    bad = (err>34)&seen
    fraction = float(bad.sum()/seen.sum())
    gap = float(err[seen].clip(max=80).mean())>19 or fraction>.20
    drafts = {}
    out = dict(status="Review residual" if gap else "Library match",families=count,closest=key,
               error=round(loss,2),free_error=round(free_loss,2),unexplained=round(fraction,3),
               storeys=n,coverage=wall["coverage"],drafts=drafts)
    def preview(pixels):
        bounded = pixels.copy()
        bounded[~seen] = [34,42,51]
        return base64.b64encode(cv2.imencode(".jpg",bounded[:,:,::-1])[1]).decode("ascii")
    out["previews"] = {"Library":preview(base),"Free reading":preview(reading)}
    report("Saving ranked 3D recipes and matching hybrid strips")
    out["geometry"] = dict(footprint=footprint,camera=meta["camera"],wall=wall)
    ranked = []
    families = set()
    for name in sorted(losses,key=lambda k:(losses[k],k)):
        family = (parse_variant(name) or [name])[0]
        if family in families:
            continue
        families.add(family)
        ranked.append((name,render(name,True),losses[name]))
        if len(ranked)==5:
            break
    strips = [(s.type,s) for _,face,_ in ranked for s in face.walk()
              if s.level=="strip" and s.layout=="column"]
    hybrid = fitter.upgrade(free,strips,rgb,seen,w,h)
    ranked.extend([("Free reading",free,free_loss),
                   ("Hybrid",hybrid,score([fitter.raster(hybrid,w,h)])[0])])
    out["candidates"] = [
        dict(name=name,error=round(value,2),recipe=base64.b64encode(zlib.compress(
            json.dumps(face.to_dict(),separators=(",",":"),allow_nan=False).encode())).decode())
        for name,face,value in ranked]
    if not gap:
        return out
    # Residual components describe possible new parts without claiming their semantics or depth.
    blobs = cv2.morphologyEx(bad.astype(np.uint8),cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
    _,ids,stats,_ = cv2.connectedComponentsWithStats(blobs)
    for i in np.argsort(-stats[1:,4])+1:
        x,y,a,d,area = map(int,stats[i])
        if area<20 or a>w*fitter.SCALE*.6 or d>h*fitter.SCALE*.6 or area/(a*d)<.4:
            continue
        colour = np.median(rgb[ids==i],axis=0).astype(int).tolist()
        before = err[y:y+d,x:x+a]
        after = np.abs(rgb[y:y+d,x:x+a].astype(float)-colour).mean(-1)
        support = seen[y:y+d,x:x+a]
        gain = float((before-after)[support].mean())
        if gain<4 or support.mean()<.8:
            continue
        part = Node("draft.panel","element",size=[a/fitter.SCALE,d/fitter.SCALE],
                    paint="surface",palette={"surface":colour},anchor=["start","start"],
                    inset=[x/fitter.SCALE,(shape[1]-y-d)/fitter.SCALE])
        drafts["element"] = dict(summary=f"Panel {a/12:.2f} × {d/12:.2f} m · depth unknown",
                                 node=part.to_dict(),local_gain=round(gain,2),box_px=[x,y,a,d],raster_px=shape)
        trial = base.copy()
        trial[y:y+d,x:x+a]=colour
        out["previews"]["Panel trial"]=preview(trial)
        break
    strips = [s for s in free.walk() if s.level=="strip" and s.provenance.confidence>=.35]
    signatures = Counter((round(s.size[0],1),tuple(c.type for c in s.children)) for s in strips)
    if signatures:
        (width,cells),repeat = signatures.most_common(1)[0]
        strip = next(s for s in strips if (round(s.size[0],1),tuple(c.type for c in s.children))==(width,cells))
        drafts["pattern"] = dict(summary=f"{width} m bay · {len(cells)} cells · {repeat} occurrence(s)",
                                 node=strip.to_dict(),occurrences=repeat)
    if free_loss+1<loss:
        free.params["index"]=index
        drafts["design"] = dict(summary=f"{n} storeys · {len(strips)} supported strips",node=free.to_dict())
        if seen.mean()>=.50 and loss-free_loss>=3:
            volume = Node("draft.volume","volume",children=[free],params={"footprint":footprint,"height":h})
            tree = Node("draft.building","building",children=[volume],params={"levels":n,"front":index})
            drafts["type"] = dict(summary=f"{n}-storey prototype · {len(footprint)} corners · unseen faces unknown",
                                  node=tree.to_dict(),axes=["storeys","bay width","opening layout"],requires_recurrence=True)
    return out
