"""Experimental apartment slab drafts. Only architectural descriptors leave a camera."""
from collections import defaultdict
from contextlib import closing
import json
import math
import numpy as np
from . import store, survey


def outline(way):
    ring, use, height, source = way
    if use != "apartments" or source != "levels" or not 4 <= len(ring) <= 6:
        return
    a = np.asarray(ring)
    edges = np.roll(a, -1, 0) - a
    lengths = np.linalg.norm(edges, axis=1)
    if min(lengths) < .1:
        return
    direction = edges[lengths.argmax()] / max(lengths)
    axes = np.array([direction, [direction[1], -direction[0]]])
    local = a @ axes.T
    width, depth = np.ptp(local, axis=0)
    area = abs(np.sum(a[:,0]*edges[:,1]-a[:,1]*edges[:,0])) / 2
    levels = round((height-1)/3.3)
    if (width < 1.62*depth or not 14 <= depth <= 26 or not 29 <= width <= 135
            or area < .88*width*depth or not 4 <= levels <= 15):
        return
    center = ((local.max(0)+local.min(0))/2) @ axes
    # Match the four dominant OSM edges, ignoring small chamfers.
    sides = [int(np.argmax(edges @ v)) for v in (*axes, *(-axes))]
    if len(set(sides)) != 4:
        return
    return dict(center=center.tolist(), angle=math.atan2(direction[1], direction[0]),
                widths=[float(width),float(depth)]*2, sides=sides, levels=levels,
                ring=ring, height=height)


def independent(block, records):
    result = []
    for v in sorted(records, key=lambda x:-x.get("pixels",0)):
        if (not v.get("pitch") or v["pixels"] < 30000 or v["correlation"] < .12
                or len(v["strips"]) < 24 or v["incidence"] < .5):
            continue
        a = np.array(v["ring"])
        i = v["face"]
        ends = a[[i,(i+1)%len(a)]]
        for j in block["sides"][::2]:
            b = np.array(block["ring"])
            if np.linalg.norm(ends-b[[j,(j+1)%len(b)]],axis=1).max() < 5:
                break
        else:
            continue
        c = v["camera"]
        if any(math.hypot(c["x"]-r["camera"]["x"], c["z"]-r["camera"]["z"]) < 2 for r in result):
            continue
        result.append(dict(v,face=j))
    return result[:24]


def rhythm(width, records):
    """Score paired loggia stacks and narrow piers against each view separately."""
    import torch
    trials = [(n,s,c) for n in range(2,11) if 11 <= width/n <= 21
              for s in (.50,.58,.66,.74) for c in (.21,.28,.35)]
    n,s,c = torch.tensor(trials,device="cuda").T[:,:,None,None]
    shifts = torch.linspace(-1.6,1.6,9,device="cuda")[None,:,None]
    scores, cool, neutral = [], [], []
    for v in records:
        strips = v["strips"]
        x,edge,repeat,support = torch.tensor([
            [r["x"],r["vertical"],r["rhythm"],r["support"]] for r in strips],device="cuda").T
        rgb = np.array([list(bytes.fromhex(r["color"][1:])) for r in strips],float)
        cool.append(float(np.mean(rgb[:,2]-rgb[:,0] > 10)))
        neutral.append(float(np.mean(np.ptp(rgb,axis=1)<25)))
        d = abs(((x+shifts/width)*n)%1-.5)
        jamb = torch.exp(-((torch.minimum(abs(d-s/2),abs(d-s*c/2))*width/n)/.95)**2)
        ledge = ((d < s/2) & (d > s*c/2)).float()
        def corr(a,b):
            def norm(r):
                z = (r-(r*support).sum(-1,True)/support.sum().clamp_min(.01))*support.sqrt()
                return z/z.norm(dim=-1,keepdim=True).clamp_min(.001)
            return (norm(a)*norm(b)).sum(-1)
        scores.append((.6*corr(jamb,edge)+.4*corr(ledge,repeat)-.04*shifts.squeeze(-1)**2).amax(1))
    score = torch.stack(scores).mean(0)-.007*(width/n.flatten()-15.5)**2
    best = score.topk(3).indices.tolist()
    count,span,core = trials[best[0]]
    return dict(count=count,step=width/count,span=span,core=core,
                alternatives=[trials[i] for i in best[1:]],cool=float(np.median(cool)),
                neutral=float(np.median(neutral)),pitch=float(np.median([v["pitch"] for v in records])))


def nearby(key, blocks, donors):
    b = blocks[key]
    w,d = b["widths"][:2]
    choices = []
    for other in donors:
        if key == other:
            continue
        a = blocks[other]
        distance = math.dist(a["center"], b["center"])
        length, depth = a["widths"][:2]
        alignment = abs(math.cos(a["angle"]-b["angle"]))
        if distance > 150 or alignment < .95 or abs(depth-d)>6 or max(length/w,w/length)>(3.2 if key in donors else 2.3):
            continue
        cost = distance/100 + abs(depth-d)/6 + abs(math.log(length/w)) + 6*(1-alignment)
        choices.append(dict(osm=other,metres=round(distance),similarity=round(math.exp(-cost),4)))
    return sorted(choices,key=lambda a:-a["similarity"])[:3]


def solve(job, views, existing, report, output):
    manifest = json.loads((store.home()/str(job)/"inventory.json").read_bytes())
    inventory = manifest["inputs"]
    def snapshot(key):
        return (store.home()/"inputs"/inventory[key]).read_bytes()
    with closing(store.connect()) as db:
        dataset = db.execute("select dataset from jobs where id=?",(job,)).fetchone()[0]
    plan = f"cache/capture_plans/{dataset}.json"
    if plan not in inventory:
        return {}
    targets = {p.get("osm_building_id") for p in json.loads(snapshot(plan))["points"]}
    targets.difference_update(manifest.get("reserved",[]))
    ways = survey.scene(snapshot,lambda _:None)
    blocks = {k:b for k in sorted(targets & ways.keys()-existing.keys()) if (b:=outline(ways[k]))}
    groups = defaultdict(list)
    for v in views:
        groups[v["osm"]].append(v)
    evidence, donors, models = {}, {}, {}
    for i,(k,b) in enumerate(blocks.items()):
        report("Checking apartment rhythm "+k,i,len(blocks))
        records = independent(b,groups[k])
        evidence[k] = records
        if len(records) >= 3:
            r = rhythm(b["widths"][0],records)
            # Palette informs materials only. It cannot disprove repeated geometry.
            donors[k] = r
    for k,b in blocks.items():
        neighbors = nearby(k,blocks,donors)
        inferred = k not in donors
        if inferred and (evidence[k] or len(neighbors)<2):
            continue
        peers = [donors[t["osm"]] for t in neighbors]
        if inferred and (max(p["step"] for p in peers)/min(p["step"] for p in peers)>1.45
                         or min(blocks[t["osm"]]["levels"] for t in neighbors)<b["levels"]):
            continue
        prior = {field:float(np.average([p[field] for p in peers],
                     weights=[t["similarity"] for t in neighbors])) for field in ("step","span","core","pitch","cool")} if peers else None
        r = donors.get(k,prior)
        width = b["widths"][0]
        levels = b["levels"]
        # A levels tag is a count, not a measured height. Bound single-view scale drift.
        pitch = .65*float(np.clip(r["pitch"],2.75,3.3)) + .35*3.1
        grid = dict(levels=levels,pitch=round(pitch,2),
                    step=r["step"],count=r.get("count",max(2,round(width/r["step"]))))
        faces = []
        for j in range(len(b["ring"])):
            ids = [v["idx"] for v in evidence[k] if v["face"]==j]
            source = "neighbor" if inferred else "corroborated" if len(ids)>1 else "single" if ids else "opposite" if j in b["sides"][::2] else "unknown"
            faces.append(dict(source=source,views=ids,levels=levels,span=r["span"],core=r["core"],
                              brick=False,recess=1.6))
        models[k] = dict(**b,osm=k,family="apartment-slab",inferred=inferred,
            neighbors=neighbors,grid=grid,faces=faces,descriptor=r,
            train=[[v["idx"],v["face"]] for v in evidence[k]],pose=dict(holdout=[]),
            peerPrediction=prior)
    from . import apartment_family
    apartment_family.build(job,models,blocks,groups,views,report,output)
    return models


def geometry(model,lod=0):
    """Metre-scale assemblies. Change repeats with the envelope, keep human details fixed."""
    if model.get("sections"):
        from . import apartment_family
        return apartment_family.geometry(model,lod)
    w,d = model["widths"][:2]
    g = model["grid"]
    pitch,n,count = g["pitch"],g["levels"],g["count"]
    top = .65+n*pitch
    step = w/count
    boxes = []
    ivory, slate, frame, glass = "#ded9cb","#50667b","#c2c1b6","#384758"
    def put(x,y,z,a,b,c,color,tag="structure",tilt=0):
        if min(a,b,c) < .005:
            return
        boxes.append([*(round(float(v),4) for v in (x,y,z,a,b,c)),color,tag,face,tilt])
    face = -1
    put(0,top/2,0,w-.12,top,d-4,"#aba698")
    put(0,.35,0,w,.7,d-3.7,"#77736d")
    for direction, face in zip((1,-1),model["sides"][::2]):
        f = model["faces"][face]
        span = step*f["span"]
        core = span*f["core"]
        bay = (span-core)/2
        wall = d/2-2
        end = wall+f["recess"]+.48
        def slab(x,y,z,a,b,c,color,tag="structure",tilt=0):
            put(x,y,direction*z,a,b,c,color,tag,tilt)
        def window(x,y,z,width,height,tag="window"):
            slab(x,y,z+.04,width,height,.09,glass,tag)
            if not lod:
                slab(x,y-height/2,z+.11,width+.12,.09,.24,frame,"sill")
                if width>1:
                    slab(x+.12*width,y,z+.10,.055,height,.06,frame,"frame")
                    slab(x,y+.24*height,z+.10,width,.05,.06,frame,"frame")
        for i in range(count):
            x = -w/2+(i+.5)*step
            accent = "#975947" if f["brick"] else slate if model["descriptor"]["cool"]>.25 and i%2 else ivory
            slab(x,top/2+.35,(wall+end)/2,core,top+.70,end-wall+.04,accent)
            slab(x,top+.32,wall-1,core,.64,2.1,accent,"roof")
            slab(x,top+.69,wall-1,core+.4,.16,2.5,slate,"roof")
            trim = (step-span)/2
            for sign in (-1,1):
                bx = x+sign*(core+bay)/2
                wx = x+sign*(span+trim)/2
                slab(wx,top/2,wall+.17,trim,top,.36,ivory)
                cap = min(3,max(1,n//3))*pitch
                slab(wx,top-cap/2,wall+.37,trim,cap,.06,slate,"panel")
                slab(bx,top/2,wall+.12,bay,top,.28,"#a49d90")
                slab(x+sign*(span/2-.08),top/2,wall+.55,.16,top,1.1,ivory)
                for j in range(n):
                    y = .65+j*pitch
                    window(wx,y+1.6,wall+.4,min(trim*.69,1.85),1.55)
                    window(bx,y+1.24,wall+.27,bay*.77,2.38)
                    slab(bx,y,end-f["recess"]/2,bay,.20,f["recess"]+.45,ivory,"balcony")
                    panel = "#ad9d77" if j%4==2 and i%2 else ivory
                    slab(bx,y+.44,end+.16,bay,.63,.14,panel,"balcony")
                    slab(bx,y+1.04,end+.16,bay,.07,.08,"#524e45","rail")
                    if not lod:
                        for t in (-.47,-.15,.15,.47):
                            slab(bx+bay*t,y+.89,end+.16,.04,.32,.06,"#514a44","rail")
                        slab(bx+sign*(bay/2-.06),y+.52,end-.7,.12,.87,1.7,ivory,"balcony")
                slope = -.16*sign
                slab(bx,top+.06,wall+.48,bay,.34,1.3,slate,"roof")
                slab(bx,top+.42,(wall+end)/2,bay+.4,.25,end-wall+.94,ivory,"roof",slope)
                slab(bx,top+.57,(wall+end)/2,bay+.46,.09,end-wall+1,slate,"roof",slope)
                slab(wx,top+.1,wall+.25,trim,.22,.85,slate,"roof")
            for j in range(1,n):
                window(x,.65+j*pitch+1.44,end+.02,min(.85,.45*core),1.23)
            window(x,1.32,end+.02,min(core*.86,2.3),2.64,"entry")
            slab(x,2.85,end+.65,core+.45,.15,1.65,slate,"canopy")
            slab(x,top+.78,end-1,core+.44,.28,3.2,accent,"roof",.15)
            slab(x,top+.96,end-1,core+.57,.1,3.35,slate,"roof",.15)
    for sign,face in zip((-1,1),model["sides"][1::2]):
        for j in range(n):
            for z in (-.26*d,0,.26*d):
                put(sign*w/2,2.12+j*pitch,z,.16,1.45,1.3,glass,"window")
                if not lod:
                    put(sign*(w/2+.04),2.12+j*pitch,z,.12,1.45,.07,frame,"frame")
    put(0,top+.08,0,w+.34,.2,d-3.4,slate,"roof")
    for sign in (-1,1):
        put(0,top+.24,sign*(d/2-2),w,.21,.18,frame,"roof")
        put(sign*w/2,top+.24,0,.18,.21,d-4,frame,"roof")
    return boxes

