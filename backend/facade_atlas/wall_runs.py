"""Survey-local wall prototypes. Only independent camera descriptors enter the bank."""
import math
import json
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

import numpy as np
from . import store, survey


def independent(records):
    chosen = []
    for v in sorted(records, key=lambda a: -a["pixels"]*a["incidence"]*a.get("correlation",0)):
        if not v.get("pitch") or len(v["strips"]) < 6:
            continue
        if any(math.dist([v["camera"][x] for x in ("x","z")],
                         [p["camera"][x] for x in ("x","z")]) < 2 for p in chosen):
            continue
        chosen.append(v)
    return chosen


def measure(pair):
    (osm, face), views = pair
    chosen = independent(views)
    if not chosen:
        return
    features = []
    for v in chosen:
        s = v["strips"]
        rgb = np.array([list(bytes.fromhex(t["color"][1:])) for t in s])
        horizontal = np.array([t["edge"] for t in s])
        vertical = np.array([t["vertical"] for t in s])
        light = rgb.mean(1)
        # Camera-local hypotheses for opening centres and projecting slab stacks.
        contrast = (np.percentile(light,75)-light)/40
        strength = contrast + 3*(horizontal-horizontal.mean()) + 2*(vertical-vertical.mean())
        features.append((v, strength, rgb, horizontal, vertical))
    return osm, face, features


def signatures(batch):
    """Compete over metric bay counts and phase. Combine scores, never pixels."""
    import torch
    data = np.zeros((len(batch),64,3),np.float32)
    for i,(v,s,*_) in enumerate(batch):
        data[i,:len(s)] = np.column_stack(([t["x"] for t in v["strips"]],s-s.mean(),
                                            [t["support"] for t in v["strips"]]))
    x, signal, weight = torch.as_tensor(data,device="cuda").unbind(-1)
    count = torch.arange(1,81,device="cuda")
    theta = x[:,None,:]*count[None,:,None]*(2*math.pi)
    z = torch.polar(torch.ones_like(theta),theta)
    a = (z*(signal*weight)[:,None,:]).sum(2)
    norm = (weight*signal.abs()).sum(1).clamp(min=1)
    return (a/norm[:,None]).cpu().numpy()


def descriptor(item,scores,width):
    osm,face,features = item
    n = np.arange(1,81)
    step = width/n
    power = np.mean(abs(scores),axis=0)
    # Downweight aliases above the sampling resolution of the strip detector.
    limit = max(len(v["strips"])/max(.1,np.ptp([r["x"] for r in v["strips"]])) for v,*_ in features)
    valid = (step>=1.55)&(step<=5.4)&(n<=limit*.45)
    if not valid.any():
        return
    i = int(np.argmax(np.where(valid,power-.09*abs(np.log(step/3)), -1)))
    best = int(np.argmax(abs(scores[:,i])))
    v,s,rgb,horiz,vert = features[best]
    phase = float(np.angle(scores[best,i])/(2*math.pi)%1)
    phase = phase if .2<phase<.8 else .5
    x = np.array([r["x"] for r in v["strips"]])
    # Each camera votes once for each stack, using repeated, connected slab fronts.
    ledges = []
    for a,*_ in features:
        events = a.get("slabs",[])
        ledges.append([(e["x0"]/a["width"],e["x1"]/a["width"],e)
                       for e in events if e["x1"]-e["x0"]>=1.65])
    stacks, blank = [], []
    for j in range(i+1):
        m = abs(x*(i+1)-j-phase)<.48
        center = (j+phase)/(i+1)
        support = 0
        for shots in ledges:
            matching = [e for left,right,e in shots if left<center<right and right-left>.48/(i+1)]
            if len(matching)>=2 and np.ptp([e["y"] for e in matching])>1.8:
                support += 1
        if support>=2 or (support and m.any() and horiz[m].mean()>horiz.mean() and s[m].max()>.1):
            stacks.append(j)
        elif m.sum()>=2 and s[m].max()<.03 and vert[m].mean()<.085:
            blank.append(j)
    def tone(q):
        return "#%02x%02x%02x"%tuple(np.percentile(rgb,q,axis=0).astype(int))
    return dict(osm=osm,face=face,step=float(step[i]),phase=phase,pitch=float(np.median(
        [a["pitch"] for a,*_ in features])),strength=round(float(power[i]),3),
        color=tone(78),shade=tone(15),stacks=stacks,blank=blank,count=i+1,
        views=[a["idx"] for a,*_ in features],reference=v["idx"],width=width)


def shape(way):
    ring, use, height, source = way
    pts = np.asarray(ring)
    edges = np.roll(pts,-1,0)-pts
    widths = np.linalg.norm(edges,axis=1)
    direction = edges[widths.argmax()]/max(.001,max(widths))
    extent = np.ptp(pts @ np.array([direction,[-direction[1],direction[0]]]).T,axis=0)
    return dict(ring=ring,use=use,height=height,heightSource=source,center=pts.mean(0).tolist(),
                widths=widths.tolist(),extent=sorted(extent.tolist()))


def draft(key,shapes,bank,prototypes):
    b = shapes[key]
    local = [r for (k,_),r in bank.items() if k==key]
    levels = max(1,round((b["height"]-1)/3.3))
    nominal = (b["height"]-.45)/levels
    pitch = float(np.median([r["pitch"] for r in local])) if local else nominal
    pitch = round(float(np.clip(.75*nominal+.25*pitch,2.4,4.4)),2)
    faces, donors = [], {}
    for j,width in enumerate(b["widths"]):
        own = bank.get((key,j))
        candidates = []
        for r in prototypes:
            other = r.get("shape") or shapes[r["osm"]]
            distance = math.dist(b["center"],other["center"])
            if other["use"]!=b["use"] or (distance>300 and b["use"]=="yes"):
                continue
            ratio = lambda a,c: abs(math.log(max(.1,a)/max(.1,c)))
            shape_error = sum(map(ratio,b["extent"],other["extent"]))
            if shape_error>.95 or ratio(width,r["width"])>.65:
                continue
            distance_cost = min(distance/180,1.8+math.log1p(distance/1500)*.35)
            cost = shape_error+distance_cost+ratio(width,r["width"])+ratio(pitch,r["pitch"])+.6*ratio(b["height"],other["height"])
            if distance>300 and (shape_error>.48 or ratio(width,r["width"])>.31 or ratio(b["height"],other["height"])>.5):
                continue
            candidates.append((cost,r))
        peer = min(candidates,key=lambda x:x[0])[1] if candidates else None
        r = own or peer
        source = ("corroborated" if len(own["views"])>1 else "single") if own else (
            ("opposite" if peer["osm"]==key else "neighbor") if peer else "unknown")
        if source=="neighbor":
            donors[peer["osm"]] = round(math.dist(b["center"],(peer.get("shape") or shapes[peer["osm"]])["center"]))
        count = max(1,round(width/(r["step"] if r else 3.2)))
        def adapt(field):
            return [i for i in range(count) if int((i+.5)*r["count"]/count) in r[field]] if r else []
        faces.append(dict(source=source,levels=levels,views=own["views"] if own else [],
            donor=peer["osm"] if peer and not own else None,prototype=[r["osm"],r["face"]] if r else None,
            count=count,phase=r["phase"] if r else .5,stacks=adapt("stacks"),blank=adapt("blank"),
            color=r["color"] if r else (local[0]["color"] if local else "#b8b2a7"),
            strength=own["strength"] if own else None,span=.58,core=.16,recess=1.1,brick=False))
        if r and r.get("program"):
            from .discovery import transfer
            transfer(faces[-1],r,width,own is not None)
    observed = [r["eaves"] for r in local if r.get("eaves") and r["roofViews"]]
    if observed and b["heightSource"]!="OSM":
        candidate = float(np.median(observed))/levels
        pitch = round(float(np.clip(candidate,max(2.4,pitch-.38),min(4.4,pitch+.38))),2)
    status = "partial" if local else "borrowed" if donors else "prior"
    return dict(**b,osm=key,angle=0,family="wall-runs",support=status,faces=faces,
        inferred=not local,grid=dict(levels=levels,pitch=pitch),pose=dict(holdout=[]),
        neighbors=[dict(osm=k,metres=d) for k,d in donors.items()],
        train=[[i,r["face"]] for r in local for i in r["views"]])


def learn(job,views,report,output,workers):
    from .multiview import read,write
    manifest = read(store.home()/str(job)/"inventory.json")
    inventory = manifest["inputs"]
    def snapshot(key):
        return (store.home()/"inputs"/inventory[key]).read_bytes()
    with closing(store.connect()) as db:
        dataset = db.execute("select dataset from jobs where id=?",(job,)).fetchone()[0]
    plan = f"cache/capture_plans/{dataset}.json"
    targets = {p.get("osm_building_id") for p in json.loads(snapshot(plan))["points"]} if plan in inventory else {v["osm"] for v in views}
    targets.difference_update(manifest.get("reserved",[]))
    ways = survey.scene(snapshot,lambda _:None)
    shapes = {k:shape(ways[k]) for k in sorted(targets & ways.keys())}
    groups = defaultdict(list)
    for v in views:
        if v["osm"] not in shapes or not v.get("pitch"):
            continue
        ring = np.array(shapes[v["osm"]]["ring"])
        ends = np.array(v["ring"])[[v["face"],(v["face"]+1)%len(v["ring"])]]
        costs = np.maximum(np.linalg.norm(ring-ends[0],axis=1),np.linalg.norm(np.roll(ring,-1,0)-ends[1],axis=1))
        if min(costs)<5:
            groups[v["osm"],int(costs.argmin())].append(v)
    cache = output/"wall-bank.json"
    if not cache.exists():
        records = []
        with ThreadPoolExecutor(workers) as pool:
            items = [r for r in pool.map(measure,groups.items()) if r]
        from . import apartment_structure, apartment_family, discovery
        active = [v for _,_,features in items for v,*_ in features]
        profiles = apartment_family.measure(job,active,report)
        apartment_structure.prepare(job,active,profiles,report)
        for v in active:
            v["slabs"] = profiles[v["idx"],v["osm"],v["face"]]["slabs"]
        for i in range(0,len(items),64):
            report("Learning independent wall rhythms",i,len(items))
            chunk = items[i:i+64]
            scores = signatures([f for _,_,fs in chunk for f in fs])
            for item in chunk:
                k,j,fs = item
                r = descriptor(item,scores[:len(fs)],shapes[k]["widths"][j])
                scores = scores[len(fs):]
                if r:
                    levels = max(1,round((shapes[k]["height"]-1)/3.3))
                    discovery.learn_program(r,[v for v,*_ in fs],profiles,levels)
                    records.append(r)
        from . import facade_detail
        facade_detail.enrich(records,groups,workers,report)
        discovery.identify(job,records,views,shapes,dataset,workers)
        write(cache,records)
    bank = {(r["osm"],r["face"]):r for r in read(cache)}
    return shapes,bank


def solve(job,views,existing,report,output,workers):
    from . import discovery
    from .multiview import write
    shapes,bank = learn(job,views,report,output,workers)
    from . import facade_detail
    for model in existing.values():
        facade_detail.specialist(model,bank)
    history = discovery.historical(job,report,workers)
    records = list(bank.values())+history
    write(output/"transfer.json",history)
    write(output/"catalogue.json",discovery.catalogue(records))
    prototypes = [r for r in records if discovery.eligible(r)]
    from . import roof_projection, apartment_family
    by_building=defaultdict(list)
    for v in views:
        if v["osm"] in shapes and v["osm"] not in existing and v.get("pitch") and v["pixels"]>=12000 and v["incidence"]>=.4:
            by_building[v["osm"]].append(v)
    profiles=apartment_family.measure(job,[v for group in by_building.values() for v in group],report)
    models = {}
    for i,k in enumerate(sorted(shapes.keys()-existing.keys())):
        report("Adapting wall patterns "+k,i,len(shapes.keys()-existing.keys()))
        models[k] = draft(k,shapes,bank,prototypes)
        roof_projection.refine(models[k],by_building[k],profiles)
    return models


def canopy(boxes,height,lod):
    """Trim the scan-converted OSM roof to its soffit. Infer a sparse post grid inside it."""
    fascia=min(.68,height*.13)
    underside=height-fascia
    result=[]
    posts=[]
    for box in boxes:
        x,y,z,w,h,d,color,tag,face,tilt,yaw=box
        if tag=="roof":
            result.append(box)
        elif tag=="wall" and y+h/2>=height-.01:
            result.append([x,height-fascia/2,z,w,fascia,d,color,"fascia",face,0,yaw])
            if not lod:
                result.append([x,underside+.055,z,w,.11,d+.055,"#e4e0d6","trim",face,0,yaw])
        elif tag=="structure" and y-h/2<underside:
            result.append([x,height-fascia/2,z,w,fascia,d,"#d7d4ca","structure",face,0,yaw])
            if face!=-1 or min(w,d)<.6:
                continue
            nx,nz=math.ceil(w/8),math.ceil(d/8)
            for i in range(nx):
                for j in range(nz):
                    a,b=w*((i+.5)/nx-.5),d*((j+.5)/nz-.5)
                    px=x+a*math.cos(yaw)+b*math.sin(yaw)
                    pz=z-a*math.sin(yaw)+b*math.cos(yaw)
                    if any(math.hypot(px-u,pz-v)<3.6 for u,v in posts):
                        continue
                    posts.append((px,pz))
                    result.append([px,underside/2,pz,.38,underside,.38,"#c9c6bf","structure",-1,0,yaw])
    return result


def geometry(model,lod=0):
    """Preserve concavities with oriented wall runs and a scan-converted solid core."""
    boxes = []
    ring = np.asarray(model["ring"])-model["center"]
    edges = np.roll(ring,-1,0)-ring
    levels,pitch = model["grid"]["levels"],model["grid"]["pitch"]
    height = levels*pitch
    def add(pos,y,w,h,d,color,tag,face,yaw):
        boxes.append([float(pos[0]),y,float(-pos[1]),w,h,d,color,tag,face,0,yaw])
    axis = edges[np.argmax(model["widths"])]/max(model["widths"])
    normal = np.array([-axis[1],axis[0]])
    yaw = math.atan2(axis[1],axis[0])
    a = ring@np.stack([axis,normal]).T
    ends = np.roll(a,-1,0)
    # Subdivide where oblique boundaries move; axis-aligned spans need one solid.
    bounds = sorted(set(a[:,1]))
    for lo,hi in zip(bounds,bounds[1:]):
        if hi-lo<.001:
            continue
        mid = (lo+hi)/2
        cross = (a[:,1]>mid)!=(ends[:,1]>mid)
        start = a[cross]
        delta = ends[cross]-start
        slopes = delta[:,0]/delta[:,1]
        steps = min(128,max(1,math.ceil(max(abs(slopes),default=0)*(hi-lo)/.22)))
        depth = (hi-lo)/steps
        for t in range(steps):
            z = lo+depth*(t+.5)
            xs = np.sort(start[:,0]+(z-start[:,1])*slopes)
            for x1,x2 in zip(xs[::2],xs[1::2]):
                if x2-x1>.001:
                    add(axis*((x1+x2)/2)+normal*z,height/2,x2-x1,height,depth,"#827b72","structure",-1,yaw)
    for j,(start,e,f,w) in enumerate(zip(ring,edges,model["faces"],model["widths"])):
        if w<.05:
            continue
        u = e/w
        out = np.array([u[1],-u[0]])
        angle = math.atan2(u[1],u[0])
        def block(x,y,z,width,h,d,color,tag,tilt=0):
            add(start+u*x+out*z,y,width,h,d,color,tag,j,angle)
            boxes[-1][9] = tilt
        if f.get("program") and w>=1.6:
            from .wing_geometry import facade
            if f.get("keepCrown") and levels>1:
                cut=height-pitch
                def portion(upper):
                    def emit(x,y,z,bw,bh,bd,color,tag,tilt=0):
                        if (y>=cut)==upper:
                            block(x,y,z,bw,bh,bd,color,tag,tilt)
                    return emit
                facade(portion(False),f,w,pitch,levels,lod)
                facade(portion(True),dict(f,program=f["originalProgram"]),w,pitch,levels,lod)
                left=0.
                for cell in f["program"]:
                    span=w*cell["fraction"]
                    depth=cell["plane"]+.25
                    block(left+span/2,cut-.07,depth/2,span,.14,depth,"#ada79c","soffit")
                    left+=span
            else:
                facade(block,f,w,pitch,levels,lod)
            continue
        wall = "#a36b54" if f["brick"] else f["color"]
        block(w/2,height/2,0,w,height,.26,wall,"wall")
        block(w/2,height+.16,0,w+.12,.32,.38,"#777471","roof")
        if w<1.6 or (model["use"] in ("roof","construction","church") and not f["views"]):
            continue
        bay = w/f["count"]
        for col in range(f["count"]):
            if col in f["blank"]:
                continue
            x = bay*(col+(.5 if col in f["stacks"] else f["phase"]))
            glass = min(bay*f["span"],1.8*min(x,w-x))
            for level in range(levels):
                balcony = level>0 and col in f["stacks"]
                y = pitch*level
                h = pitch*(.71 if balcony else .49)
                cy = y+pitch*(.41 if balcony else .53)
                block(x,cy,.16,glass,h,.08,"#505150","window")
                if not lod:
                    block(x,cy,.23,.065,h,.10,"#ddd9cb","frame")
                    block(x,cy-h/2,.22,glass+.09,.10,.26,"#d1cdc0","sill")
                if balcony:
                    depth = f["recess"]
                    block(x,y+.09,depth/2,bay*.94,.18,depth,"#beb9ae","slab")
                    block(x,y+.59,depth,bay*.94,.89,.11,wall,"parapet")
                    block(x,y+1.12,depth,bay*.94,.07,.08,"#514d48","rail")
                    for side in (-1,1):
                        block(x+side*bay*.45,y+.6,depth/2,bay*f["core"]*.3,.9,depth,wall,"return")
    if model.get("use")=="roof" and not model.get("manual"):
        return canopy(boxes,height,lod)
    from .split_roof import build
    from .roof_tiles import skins
    return skins(model,build(model,boxes,lod),lod)

