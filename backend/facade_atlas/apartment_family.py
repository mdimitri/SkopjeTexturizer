"""Camera-local apartment relief measurements and leave-one-building-out transfer."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from collections import defaultdict
import hashlib
import json
import math
import cv2
import numpy as np
from . import store, massing, foreground, apartment_hierarchy, apartment_structure


def measure(job, records, report):
    from .multiview import read, write
    try:
        model = massing.estimator()
    except (ImportError, OSError):
        model = None
    version = massing.revision() + (model.version if model else "silhouette")
    cache = store.home()/"multi"/str(job)/"profiles"/hashlib.sha256(version.encode()).hexdigest()[:16]
    def path(v):
        return cache/(v["scene"]+"-"+str(v["label"])+".json")
    def load(v):
        with closing(store.connect()) as db:
            row = db.execute("""select f.file,j.dataset,f.mask_key,m.png,o.description,o.valid
                from frames f join jobs j on f.job=j.id join masks m on m.key=f.mask_key
                join observations o on o.key=f.result_key where f.job=? and f.idx=? and o.label=?""",
                (job,v["idx"],v["label"])).fetchone()
        root = (store.ROOT/"captures").resolve()
        src = (root/row["dataset"]/row["file"]).resolve()
        if not src.is_relative_to(root) or src.suffix.lower()!=".jpg":
            raise ValueError("Invalid source image")
        img = cv2.imread(str(src))
        decode = lambda x:cv2.imdecode(np.frombuffer(x,np.uint8),0)
        return v,img,row["mask_key"],decode(row["png"]),json.loads(row["description"]),decode(row["valid"])
    todo = [v for v in records if not path(v).exists()]
    def process(item):
        v,img,_,mask,wall,valid = item
        data = massing.measure(img,mask,depth.get(v["idx"]),wall,valid)
        write(path(v),dict(sky=data["sky"],depth=data["depth"],warp=wall["warp"],shape=data["shape"]))
    with ThreadPoolExecutor(max_workers=4) as pool, closing(store.connect()) as db:
        for i in range(0,len(todo),4):
            report("Measuring apartment relief and eaves",i,len(todo))
            batch = list(pool.map(load,todo[i:i+4]))
            inputs = {v["idx"]:(v["idx"],None,None,img,key,None) for v,img,key,*_ in batch}
            depth = foreground.predict_batch(db,model,list(inputs.values()),lambda s:report(s,i,len(todo))) if model else {}
            list(pool.map(process,batch))
    return {(v["idx"],v["osm"],v["face"]):dict(read(path(v)),depthKey=model.version if model else None) for v in records}


def station(v):
    return tuple(round(v["camera"][a],1) for a in ("x","z"))


def features(v, profile):
    """Trace roof planes and relative relief inside one view, without filling censored sky."""
    sky = np.asarray(profile["sky"],float)
    z = np.asarray(profile["depth"],float)*v["distance"]
    z[abs(z)>5] = np.nan
    w = v["width"]
    x = (np.arange(len(sky))+.5)*w/len(sky)
    points = []
    for field in (sky,z):
        valid = np.flatnonzero(np.isfinite(field))
        for a,b in zip(valid,valid[1:]):
            if x[b]-x[a] < 1.3 and abs(field[b]-field[a])>.95:
                points.append((float((x[a]+x[b])/2),min(3.,float(abs(field[b]-field[a])))))
    # Only the relative differences along each observed skyline are portable.
    if np.isfinite(sky).sum()>=5:
        sky = np.nanpercentile(sky,25)-sky
    else:
        sky[:] = np.nan
    return x,sky,z,points


def sections(width, records, profiles):
    """Find a nonuniform partition with repeated step evidence and bounded bay widths."""
    observations = []
    peaks = []
    for v in records:
        x,sky,z,points = features(v,profiles[v["idx"],v["osm"],v["face"]])
        strips = v["strips"]
        sx = np.array([s["x"] for s in strips])*width
        edge = np.array([s["vertical"] for s in strips])
        pulse = np.array([s["rhythm"] for s in strips])
        color = np.array([list(bytes.fromhex(s["color"][1:])) for s in strips],float)
        for i in np.flatnonzero(edge>np.quantile(edge,.76)):
            peaks.append((sx[i],.5))
        peaks.extend(points)
        observations.append((x,sky,z,sx,pulse,color))
    grid = np.linspace(0,width,round(width/.24)+1)
    votes = np.zeros_like(grid)
    for p,strength in peaks:
        votes += strength*np.exp(-((grid-p)/.67)**2)
    votes /= max(1,len(records))
    cost = np.full(len(grid),np.inf)
    cost[0] = 0
    prev = np.zeros(len(grid),int)
    for j in range(1,len(grid)):
        lengths = grid[j]-grid[:j]
        loss = cost[:j]+.14*(lengths-3.95)**2+.57-min(1.7,votes[j])
        loss[(lengths<2.1)|(lengths>6.1)] = np.inf
        prev[j] = loss.argmin()
        cost[j] = loss[prev[j]]
    cuts = [len(grid)-1]
    while cuts[-1]:
        cuts.append(prev[cuts[-1]])
    result = []
    for left,right in zip(cuts[::-1],cuts[-2::-1]):
        a,b = grid[left],grid[right]
        stats = defaultdict(list)
        for x,sky,z,sx,pulse,color in observations:
            inside = (x>=a)&(x<b)
            roof = inside&np.isfinite(sky)
            if roof.sum()>=2:
                stats["roof"].append(np.median(sky[roof]))
                if np.ptp(x[roof])>1.3:
                    slope = np.polyfit(x[roof],sky[roof],1)[0]
                    if abs(slope)<.48:
                        stats["slope"].append(slope)
            if np.isfinite(z[inside]).sum()>=2:
                stats["depth"].append(np.nanmedian(z[inside]))
            use = (sx>=a)&(sx<b)
            if use.any():
                stats["ledge"].append(np.mean(pulse[use]>np.median(pulse)))
                stats["blue"].append(np.mean(color[use,2]-color[use,0]>13))
        def value(key,default):
            return float(np.median(stats[key])) if stats[key] else default
        roof = float(np.clip(value("roof",0),-5.8,1.35))
        depth = float(np.clip(value("depth",0),-3.3,1.5))
        # Roof setback is ambiguous in a single photo. Split the drop between
        # retreat and height, increasing retreat only with supporting depth.
        result.append(dict(width=float(b-a),roof=roof,slope=value("slope",0),
            depth=depth,ledge=value("ledge",.5),blue=value("blue",.2),
            support={k:len(v) for k,v in stats.items()}))
    return result


def discover(layouts):
    """Ward clustering of architectural sections. Retain observed order per building."""
    from scipy.cluster.hierarchy import linkage, fcluster
    cells = [s for layout in layouts.values() for s in layout if s["support"].get("ledge")]
    keys = ["width","roof","depth","slope","ledge","blue"]
    scales = np.array([1.6,2.,1.4,.22,.38,.45])
    def vector(s):
        return np.array([s.get("plane",s[k]) if k=="depth" else s[k] for k in keys])
    if len(cells)<2:
        return [],{}
    samples = np.stack([vector(s) for s in cells])
    labels = fcluster(linkage(samples/scales,method="ward"),t=3.6,criterion="distance")
    prototypes = [dict(zip(keys,np.median(samples[labels==i],axis=0).tolist()),
                       occurrences=int((labels==i).sum())) for i in sorted(set(labels))]
    centers = np.stack([vector(s) for s in prototypes])
    sequences = {k:[int(np.argmin(np.linalg.norm((centers-vector(s))/scales,axis=1)))
                   if s["support"].get("ledge") else None for s in layout] for k,layout in layouts.items()}
    return prototypes,sequences


def transfer(block, candidates, layouts, blocks):
    """Select a motif chain by spatial and footprint compatibility, using no target view."""
    candidates = [k for k in candidates if math.dist(blocks[k]["center"],block["center"])<=250
                  and abs(blocks[k]["widths"][1]-block["widths"][1])<=7]
    prototypes, sequences = discover({k:layouts[k] for k in candidates})
    if not prototypes:
        return
    w,d = block["widths"][:2]
    types = building_types({k:layouts[k] for k in candidates})
    choices = []
    for k in candidates:
        a = blocks[k]
        length,depth = a["widths"][:2]
        distance = math.dist(a["center"],block["center"])
        if distance>250 or abs(depth-d)>7:
            continue
        overlap = abs(math.cos(block["angle"]-a["angle"]))
        loss = distance/130+abs(depth-d)/5+abs(math.log(w/length))+.8*(1-overlap)
        choices.append((loss,k))
    if not choices:
        return
    choices.sort()
    # Reweight spatial neighbors within the nearest compatible building family.
    family = types[choices[0][1]]
    choices = [(loss+(.45 if types[k]!=family else 0),k) for loss,k in choices]
    # Learned transition counts complete gaps between disconnected observed sections.
    edges = np.full((len(prototypes),len(prototypes)),.05)
    for loss,k in choices:
        chain = sequences[k]
        for i,j in zip(chain,chain[1:]):
            if i is not None and j is not None:
                edges[i,j] += math.exp(-loss)
    donor = choices[0][1]
    # Compare chains from all local donors in normalized facade coordinates.
    # The hidden building contributes only its footprint and level count.
    total = sum(math.exp(-loss) for loss,k in choices)
    step = sum(math.exp(-loss)*blocks[k]["widths"][0]/len(sequences[k]) for loss,k in choices)/total
    count = max(3,round(w/step))
    votes = np.full((count,len(prototypes)),.025)
    for loss,k in choices:
        chain = sequences[k]
        centers = (np.cumsum([s["width"] for s in layouts[k]])-
                   .5*np.array([s["width"] for s in layouts[k]]))/blocks[k]["widths"][0]
        for x,code in zip(centers,chain):
            if code is None:
                continue
            delta = ((np.arange(count)+.5)/count-x)*min(count,len(chain))
            votes[:,code] += np.exp(-loss-1.6*delta**2)/total
    votes /= votes.sum(1,keepdims=True)
    transitions = edges/edges.sum(1,keepdims=True)
    # Keep alternatives with different run lengths. A weak continuity penalty
    # discourages a single uncertain symbol taking over a whole elevation.
    beam = [(0.,(),0)]
    for row in votes:
        trials = []
        for cost,sequence,run in beam:
            for i,p in enumerate(prototypes):
                repeated = sequence and (p["ledge"]>.46)==(prototypes[sequence[-1]]["ledge"]>.46)
                length = run+1 if repeated else 1
                loss = cost-math.log(row[i])+.78*max(0,length-2)**2
                if sequence:
                    loss -= .34*math.log(transitions[sequence[-1],i])
                trials.append((loss,sequence+(i,),length))
        beam = sorted(trials)[:48]
    plan = []
    for row,code in zip(votes,beam[0][1]):
        p = dict(prototypes[code],code=code,agreement=float(row[code]))
        # Shrink uncorroborated extreme steps toward the cohort's skyline.
        p["roof"] *= .42+.58*p["agreement"]
        p["depth"] *= .58+.42*p["agreement"]
        plan.append(p)
    length = sum(s["width"] for s in plan)
    for s in plan:
        s["width"] *= w/length
    # Estimate between-building agreement at the same relative frontage.
    # This transfers broad massing only, never individual donor pixels.
    positions = np.cumsum([s["width"] for s in plan]) / w
    samples = []
    for _,k in choices:
        cells = layouts[k]
        widths = np.array([s["width"] for s in cells])
        centers = (np.cumsum(widths)-.5*widths)/widths.sum()
        planes = np.array([s.get("plane",s["depth"]) for s in cells])
        samples.append(np.interp(positions-[.5*s["width"]/w for s in plan],centers,planes-np.median(planes)))
    for s,values in zip(plan,np.asarray(samples).T):
        typical = float(np.median(values))
        spread = float(np.median(abs(values-typical)))
        agreement = float(np.mean(abs(values-typical)<.8)/(1+spread)) if len(values)>=2 else 0.
        s["depth"] = typical*agreement+.35*s["depth"]*(1-agreement)
        s["planeAgreement"] = agreement
    return dict(sections=plan,donor=donor,buildingType=family,sourceTypes=types,prototypes=prototypes,sequences=sequences,
                sources=[k for _,k in choices])



def layout(b,records,profiles):
    face = max(b["sides"][::2],key=lambda f:sum(v["pixels"] for v in records if v["face"]==f))
    records = [v for v in records if v["face"]==face]
    cells = sections(b["widths"][0],records,profiles)
    apartment_structure.analyze(cells,records,profiles,b["widths"][0],b["levels"])
    return cells,face


def blind(target,blocks,groups,views,profiles):
    from .block_context import independent
    forbidden = {station(v) for v in views if v["osm"]==target}
    allowed = {}
    layouts = {}
    for k,records in groups.items():
        if k==target or math.dist(blocks[k]["center"],blocks[target]["center"])>250:
            continue
        usable = independent(blocks[k],[v for v in records if station(v) not in forbidden])
        if len(usable)>=2:
            allowed[k] = usable
            layouts[k],_ = layout(blocks[k],usable,profiles)
    b = blocks[target]
    proposal = transfer(b,list(layouts),layouts,blocks)
    if not proposal:
        return
    donor = proposal["donor"]
    pitch = float(np.median([np.median([v["pitch"] for v in allowed[k]]) for k in proposal["sources"]]))
    g = dict(levels=b["levels"],pitch=round(.65*float(np.clip(pitch,2.75,3.3))+.35*3.1,2))
    faces = [dict(source="neighbor",recess=1.6,span=.66,core=.26,brick=False,
                  levels=b["levels"],views=[],donor=donor) for _ in b["ring"]]
    model = dict(**b,**proposal,osm=target,grid=g,faces=faces,train=[],inferred=True,neighbors=[],
                family="apartment-slab",front=b["sides"][0],excludedStations=sorted(forbidden),
                training={k:[v["idx"] for v in obs] for k,obs in allowed.items()})
    # Estimate physical height from independent donor roof fits. Preserve
    # the original pitch for a paired comparison against the regular baseline.
    pitches = []
    for k in proposal["sources"]:
        obs = allowed[k]
        front = max(blocks[k]["sides"][::2],key=lambda f:sum(v["pixels"] for v in obs if v["face"]==f))
        if not all((v["idx"],k,v["face"]) in profiles for v in obs):
            continue
        donor_grid = dict(levels=blocks[k]["levels"],pitch=round(.65*float(np.clip(
            np.median([v["pitch"] for v in obs]),2.75,3.3))+.35*3.1,2))
        candidate = dict(grid=donor_grid,sections=[dict(s) for s in layouts[k]],front=front)
        projected_eaves(candidate,obs,profiles)
        if sum(s.get("roofViews",0)>0 for s in candidate["sections"])>=3:
            pitches.append(donor_grid["pitch"])
    if pitches:
        model["baselinePitch"] = g["pitch"]
        # A neighbor's apparent pitch absorbs its registration error. Limit
        # that bias with the independent repetitive-storey estimate.
        roof_pitch = float(np.median(pitches))
        spread = float(np.median(np.abs(np.asarray(pitches)-roof_pitch)))
        weight = .5*min(1,len(pitches)/2)/(1+spread)
        model["pitchEvidence"] = dict(roof=roof_pitch,repetition=g["pitch"],roofWeight=weight)
        g["pitch"] = round(g["pitch"]+weight*(roof_pitch-g["pitch"]),2)
    apartment_hierarchy.solve(model,peers=[layouts[k] for k in proposal["sources"]])
    return model


def build(job,models,blocks,groups,views,report,output):
    from .block_context import independent
    from .multiview import write,read
    if not models:
        return
    records = {k:[v for v in groups[k] if independent(b,[v])] for k,b in blocks.items()}
    active = [v for group in records.values() for v in group]
    profiles = measure(job,active,report)
    apartment_structure.prepare(job,active,profiles,report)
    layouts = {}
    for k,p in models.items():
        if not p["inferred"]:
            local = independent(blocks[k],records[k])
            layouts[k],p["front"] = layout(blocks[k],local,profiles)
            p["sections"] = layouts[k]
            projected_eaves(p,local,profiles)
            report("Testing wings and roof systems "+k,len(layouts),len(models))
            apartment_hierarchy.solve(p,local,profiles)
            apartment_hierarchy.calibrate(p,local,profiles)
    types = building_types(layouts)
    for k in layouts:
        models[k]["buildingType"] = types[k]
    for j,(k,p) in enumerate(models.items()):
        if p["inferred"]:
            candidates = [n["osm"] for n in p["neighbors"] if n["osm"] in layouts]
            proposal = transfer(blocks[k],candidates,layouts,blocks)
            if proposal:
                p.update(proposal,front=p["sides"][0])
                apartment_hierarchy.solve(p,peers=[layouts[j] for j in proposal["sources"]])
            continue
        report("Holding out "+k,j,len(models))
        path = output/("blind-"+k+".json")
        fold = read(path) if path.exists() else blind(k,blocks,records,views,profiles)
        if fold:
            if not path.exists():
                write(path,fold)
            p["blindDonor"] = fold["donor"]
    learned,chains = discover(layouts)
    write(output/"families.json",dict(prototypes=learned,sequences=chains,buildingTypes=types))


def geometry(model,lod=0):
    """Build stepped half-depth volumes with independent eaves, slab returns and window stacks."""
    boxes = []
    w,d = model["widths"][:2]
    n,pitch = model["grid"]["levels"],model["grid"]["pitch"]
    ivory,slate,glass,frame = "#e1ddcf","#51687d","#364759","#bdbab1"
    def put(x,y,z,a,b,c,color,tag="structure",tilt=0):
        if min(a,b,c)>.004:
            boxes.append([*(round(float(v),4) for v in (x,y,z,a,b,c)),color,tag,face,round(float(tilt),5)])
    sign = 1 if model["front"]==model["sides"][0] else -1
    cells = model["sections"]
    hierarchy = model.get("hierarchy")
    stacks = {}
    if hierarchy:
        hypothesis = hierarchy["hypotheses"][model.get("alternative",0)]
        stacks = {t["section"]:(t,wing) for wing in hypothesis["wings"] for t in wing["stacks"]}
    for side,face in zip((1,-1),model["sides"][::2]):
        f = model["faces"][face]
        def slab(x,y,z,a,b,c,col,tag="structure",tilt=0):
            put(x,y,side*z,a,b,c,col,tag,tilt)
        def window(x,y,z,a,b,tag="window"):
            slab(x,y,z+.046,a,b,.1,s.get("glass","#505152") if side==sign else "#505152",tag)
            if not lod:
                slab(x,y-b/2,z+.11,a+.12,.095,.24,frame,"sill")
                slab(x+.15*a,y,z+.11,.06,b,.06,frame,"frame")
                if a>1.3:
                    slab(x,y+.22*b,z+.11,a,.055,.06,frame,"frame")
        offset = -w/2
        run = 0
        last = None
        for i,s in enumerate(cells if sign==1 else reversed(cells)):
            a = s["width"]
            x = offset+a/2
            offset += a
            depth = s["depth"]
            retreat = max(0,-s["roof"]-.75)*.45
            z = d/2-.65+depth-retreat
            ledge = s["ledge"]>.46
            if ledge==last and run>=2 and .24<s["ledge"]<.83:
                ledge = not ledge
            run = run+1 if ledge==last else 1
            last = ledge
            shrink = int(s["roof"]<-3.55 and n>4)
            floors = n-shrink
            pitchTop = .55+pitch*floors
            top = pitchTop+float(np.clip(s["roof"]*.62+shrink*pitch,-.62,1.05))
            top += s.get("eaveAdjustment",0)
            top = max(top,pitchTop-pitch+2.45)
            angle = sign*float(np.clip(s["slope"],-.24,.24))
            if abs(angle)<.045:
                angle = 0
            setback = max(0,-depth*.55)+(.4 if s["roof"]<-1 else 0)
            core = False
            if stacks:
                section = i if sign==1 else len(cells)-1-i
                stack,wing = stacks[section]
                core = stack["role"]=="core"
                ledge = stack["role"]=="balcony"
                floors = n-stack["drop"]
                setback = stack["upperRetreat"]
                retreat = max(0,-stack["offset"])
                z = d/2-.65+stack["offset"]
                angle = sign*stack["tilt"]
                top = .55+n*pitch+stack["eave"]+hypothesis.get("heightCorrection",0)-abs(math.tan(angle))*a/2
                top = max(top,.55+(floors-1)*pitch+2.45)
            cap = max(1,min(3,round(floors*.27)))
            split = .55+(floors-cap)*pitch
            blue = s["blue"]>.27 or retreat>.55 or not ledge and abs(angle)<.045
            col = "#9c654f" if f["brick"] else slate if blue else ivory
            paint = s.get("paint") if not f["brick"] else None
            if paint:
                col = s.get("upper",paint)
            elif not f["brick"]:
                col = ivory
            wall = max(1.25,z-(f["recess"] if ledge else 0))
            setback = min(setback,wall-.95)
            slab(x,split/2,wall/2,a,split,wall,paint or ("#656e79" if blue and ledge else "#aba595" if ledge else ivory))
            end = wall-setback
            slab(x,(top+split)/2,end/2,a,top-split,end,col)
            if setback>.1:
                slab(x,split,wall-setback/2,a,.15,setback+.18,frame,"roof")
            for j in range(floors):
                y = .55+j*pitch
                plane = wall if j<floors-cap else end
                if j==0 and side==sign and s.get("entry"):
                    door=s["entry"]
                    span=min(a-.2,max(1.1,door["width"]))
                    window(x,1.21,plane,span,2.42,"entry")
                    slab(x,2.6,plane+.55,span+.18,.13,1.2,frame,"canopy")
                elif core:
                    if j==0:
                        window(x,1.3,plane,min(a*.74,2.4),2.6,"entry")
                        slab(x,2.79,plane+.74,min(a,3.3),.15,1.55,slate,"canopy")
                        if not lod:
                            for q in (-1,1):
                                slab(x+q*min(a*.42,1.45),1.35,plane+.89,.14,2.7,.19,frame,"column")
                    else:
                        window(x,y+1.18,plane,min(.94,a*.29),1.34)
                        if not lod:
                            slab(x-a*.31,y+pitch/2,plane+.06,.1,pitch,.15,frame,"joint")
                elif ledge:
                    evidence = s.get("slabs",{}).get(str(j),{}) if side==sign else {}
                    y += evidence.get("phase",0)*pitch
                    span = min(a-.06,a*(.43+.75*f["span"]))
                    reach = f["recess"]+.36
                    window(x,y+1.19,plane,.73*span,2.29)
                    slab(x,y,plane+reach/2,span,.19,reach,ivory,"balcony")
                    slab(x,y+.41,plane+reach-.06,span,.59,.13,(s.get("apron") if side==sign else None) or paint or ivory,"balcony")
                    if not lod:
                        slab(x,y+.74,plane+reach-.05,span,.06,.17,"#ab8959","rail")
                        slab(x+span*.43,y+pitch/2,plane+reach-.18,.14,pitch,.24,ivory)
                    if evidence.get("state")=="enclosed":
                        window(x,y+.74+(pitch-.97)*.5,plane+reach-.12,span-.22,pitch-.97,"glazing")
                        if not lod:
                            for q in (-.3,0,.3):
                                slab(x+q*span,y+.74+(pitch-.97)*.5,plane+reach+.01,.065,pitch-.97,.08,frame,"frame")
                    else:
                        slab(x,y+1.04,plane+reach-.06,span,.065,.09,"#574d40","rail")
                    for direction in (-1,1):
                        slab(x+direction*(span/2-.065),y+.51,plane+reach/2,.12,.94,reach,ivory,"balcony")
                    if not lod:
                        for t in (-.48,0,.48):
                            slab(x+t*span,y+.89,plane+reach-.06,.04,.32,.06,frame,"rail")
                elif not stacks and j==0 and (i==1 or i%5==2):
                    window(x,1.29,plane,min(a*.78,2.52),2.56,"entry")
                    slab(x,2.77,plane+.68,a*.87,.16,1.48,slate,"canopy")
                else:
                    count = 2 if a>3.9 else 1
                    for t in range(count):
                        window(x+a*((t+.5)/count-.5),y+1.42,plane,
                               min(1.63,a/count*(.39+f["core"])),1.44)
            # Stepped infill under a continuous tilted overhang, including the side returns.
            reach = end+(f["recess"] if ledge else 0)+(stack.get("overhang",.64) if stacks else .64)
            rise = abs(math.tan(angle))*a/2
            steps = 7 if angle else 1
            for t in range(steps):
                dx = a*((t+.5)/steps-.5)
                h = .12+rise+math.tan(angle)*dx
                slab(x+dx,top+h/2,end/2,a/steps,h,end,col,"roof")
            slab(x,top+.17+rise,reach/2,a/math.cos(angle)+.13,.22,reach,ivory,"roof",angle)
            slab(x,top+.32+rise,reach/2,a/math.cos(angle)+.18,.09,reach+.1,slate,"roof",angle)
            if stacks:
                if section<len(cells)-1 and not lod and hypothesis.get("joints"):
                    joint = hypothesis["joints"][section]
                    edge = x+sign*a/2
                    lip = top+rise+math.tan(angle)*sign*a/2+.39
                    if joint["kind"]=="step":
                        height = abs(joint["gap"])
                        slab(edge,lip+joint["gap"]/2,end/2,.095,height,end,col,"roof")
                    elif joint["kind"] in ("ridge","valley"):
                        ridge = joint["kind"]=="ridge"
                        slab(edge,lip+.04 if ridge else lip,reach/2,.26 if ridge else .34,
                             .14 if ridge else .08,reach,frame if ridge else "#343e47","roof")
                if wing["roof"]=="terrace":
                    slab(x,top+.51,reach-.2,a,.31,.14,frame,"roof")
                if core and side==sign:
                    # One shared stair enclosure over the center of the wing.
                    boxw = min(2.85,a*.77)
                    depth = min(2.65,end*.51)
                    y0 = top+rise+.27
                    slab(x,y0+.39,0.,boxw,1.1,depth,col,"roof")
                    slab(x,y0+.99,0.,boxw+.26,.14,depth+.26,slate,"roof")
                if not lod:
                    slab(x,top+.13+rise,reach,a/math.cos(angle),.19,.11,frame,"roof",angle)
            if i in (0,len(cells)-1):
                edge = -1 if i==0 else 1
                faceId = model["sides"][1 if edge<0 else 3]
                for j in range(floors):
                    for z0 in (end*.28,end*.75):
                        put(edge*w/2,1.96+j*pitch,side*z0,.16,1.44,1.29,glass,"window")
                        boxes[-1][8] = faceId
    return boxes



def building_types(layouts):
    """Cluster buildings by composition, variation and adjacency, independent of length."""
    from scipy.cluster.hierarchy import linkage,fcluster
    vectors = []
    for cells in layouts.values():
        ledge = np.asarray([s["ledge"]>.46 for s in cells])
        roof = np.asarray([s["roof"] for s in cells])
        vectors.append([ledge.mean(),np.mean(ledge[1:]!=ledge[:-1]),np.mean(roof<-3),
                        np.std(roof)/5,np.mean(abs(np.diff(roof)))/4,
                        np.mean([s["blue"] for s in cells]),
                        np.mean([abs(s["slope"])>.07 for s in cells])])
    if len(vectors)<2:
        return {k:1 for k in layouts}
    labels = fcluster(linkage(vectors,method="average"),t=.55,criterion="distance")
    return dict(zip(layouts,map(int,labels)))


def projected_eaves(model, records, profiles):
    """Test storey pitch and each overhang against camera-local skyline landmarks.

    Search only the measured face. The model's roof front is displaced from the
    OSM plane, so the apparent elevation also varies with camera distance.
    """
    import torch
    data = []
    levels = model["grid"]["levels"]
    cells = model["sections"]
    start = 0.
    landmarks = []
    for v in records:
        if v["face"]!=model["front"]:
            continue
        p = profiles[v["idx"],v["osm"],v["face"]]
        sky = np.asarray(p["sky"],float)
        x = (np.arange(len(sky))+.5)*v["width"]/len(sky)
        landmarks.append((v,x,v["height"]-sky))
    for section in cells:
        center = start+section["width"]/2
        roof = section["roof"]
        depth = section["depth"]
        angle = float(np.clip(section["slope"],-.24,.24))
        if abs(angle)<.045:
            angle = 0.
        drop = int(roof<-3.55 and levels>4)
        offset = depth-.01-max(0,-roof-.75)*.45-max(0,-depth*.55)-(.4 if roof<-1 else 0)
        obs = []
        for v,x,y in landmarks:
            distance = v["distance"]
            factor = distance/(distance-offset)
            projected = v["eye"]+(center-v["eye"])*factor
            mask = (abs(x-projected)<section["width"]*.42*factor)&np.isfinite(y)
            if mask.sum()<2:
                continue
            edge = v["camera"]["y"]
            aligned = edge+(y[mask]-edge)/factor-(x[mask]-projected)/factor*math.tan(angle)
            obs.append(float(np.median(aligned)))
        start += section["width"]
        landmarks_n = len(obs)
        landmarks_median = float(np.median(obs)) if obs else 0.
        section["roofViews"] = landmarks_n
        data.append([levels-drop,drop,roof,.915+abs(math.tan(angle))*section["width"]/2,
                     landmarks_median,min(3,landmarks_n)])
    if sum(t[-1]>0 for t in data)<3:
        return
    floors,drop,roof,extra,actual,weight = torch.tensor(data,device="cuda").T
    base = model["grid"]["pitch"]
    pitches = torch.linspace(max(2.62,base-.29),min(3.55,base+.29),59,device="cuda")[:,None]
    predicted = floors*pitches+extra+(roof*.62+drop*pitches).clamp(-.62,1.05)
    loss = ((predicted-actual).abs().clamp_max(3.5)*weight).sum(1)/weight.sum()
    best = int((loss+2.7*(pitches[:,0]-base)**2).argmin())
    model["grid"]["pitch"] = round(float(pitches[best,0]),2)
    adjust = (actual-predicted[best]).clamp(-.58,.85)*weight/(weight+1)
    for section,value in zip(cells,adjust.tolist()):
        section["eaveAdjustment"] = value

