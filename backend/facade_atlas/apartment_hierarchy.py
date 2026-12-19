"""Joint wing, structural setback, circulation, stack and roof search on a bay lattice."""
import math
import numpy as np
from .apartment_structure import roof_joints


def signals(cells):
    x = np.array([s["width"] for s in cells])
    return np.stack([x]+[np.array([s[key] for s in cells]) for key in
                          ("depth","roof","slope","ledge","blue")],axis=1)


def context(cells,peers):
    """Summarize only training buildings. Compare normalized architectural positions."""
    base = signals(cells)
    def mid(width):
        return (np.cumsum(width)-width*.5)/width.sum()
    observations = []
    for group in peers:
        a = signals(group)
        nearest = np.argmin(abs(mid(base[:,0])[:,None]-mid(a[:,0])[None,:]),axis=1)
        observations.append(a[nearest,1:])
    if observations:
        target = np.median(observations,axis=0)
        base[:,1:] = base[:,1:]*.63+target*.37
    return base


def candidates(model,values):
    """Enumerate wings, their circulation cores and connected roof surfaces."""
    pitch = model["grid"]["pitch"]
    levels = model["grid"]["levels"]
    cells = model["sections"]
    edges = np.r_[0,np.cumsum(values[:,0])]
    for start in range(len(cells)):
        for end in range(start+2,min(len(cells),start+8)+1):
            width = edges[end]-edges[start]
            if width<8 or width>30:
                continue
            w,dep,roof,slope,ledge,blue = values[start:end].T
            x = edges[start:end]-edges[start]+w*.5
            size = len(x)
            retreat = np.maximum(0,-roof-.75)*.45
            observed = dep-retreat
            if model["inferred"]:
                # A strong transfer needs comparable planes on at least two donors.
                # Weak support leaves the projected mass close to the footprint.
                agreement = np.array([s.get("planeAgreement",.5) for s in cells[start:end]])
                observed = observed*(.15+.61*agreement)
            else:
                observed = np.asarray([s.get("plane",z) for s,z in zip(cells[start:end],observed)])
            # The datum is the building's count of storeys, retained across hypotheses.
            drop = ((roof < -3.55)&(levels>4)).astype(int)
            marks = np.array([s.get("eaveAdjustment",0) for s in cells[start:end]])
            heights = (-pitch*drop+np.clip(.62*roof+pitch*drop,-.62,1.05)+marks
                       +abs(np.tan(np.clip(slope,-.24,.24)))*w/2)
            center = np.median(heights)
            gradient = np.clip(np.polyfit(x,heights,1)[0],-.16,.16)
            peak = np.argmin(abs(x-width/2))
            ridge = edges[start+max(1,min(size-1,int(peak)+1))]-edges[start]
            roofs = [
                ("stepped",heights,np.clip(slope,-.24,.24)),
                ("terrace",np.full(size,center),np.zeros(size)),
                ("shed",center+gradient*(x-width/2),np.full(size,gradient)),
                ("valley",center-.12*(width/4-abs(x-ridge)),-np.sign(ridge-x)*.12),
                ("ridge",center+.14*(width/4-abs(x-ridge)),np.sign(ridge-x)*.14)]
            centrality = abs(x/width-.5)
            cores = np.argsort(ledge+.48*centrality+.12*abs(dep))[:2]
            for core in [*cores,-1]:
                idx = np.arange(size)
                adjacent = (abs(idx-core)==1)&(core>=0)
                core_mask = idx==core
                stacks = ((ledge>.57)|((ledge>.26)&adjacent))&~core_mask
                # Carry a continuous wing datum across weak or absent observations.
                typical = float(np.median(observed))
                setback = max(1.05,min(3.2,float(np.ptp(observed))))
                gap = np.argmin(observed+.3*roof)
                low = (observed<typical-.47)|(idx==gap)
                masses = [
                    ("segmented",observed),
                    ("flush",np.full(size,typical)),
                    ("recessed link",typical+.26-low*setback),
                    ("projecting core",typical+core_mask*.95+adjacent*.38),
                    ("recessed core",typical+.26-core_mask*setback)]
                if model["inferred"] or np.ptp(observed)<.68:
                    masses = masses[1:]
                if core<0:
                    # A connector can tie two circulation wings together without
                    # inventing another street entrance or stair headhouse.
                    masses = [("connector",np.full(size,typical-.38))]
                for mass,plane in masses:
                    z = np.clip(.46*observed+.54*plane,-3.65,1.55)
                    for style,h,tilt in roofs:
                        if style=="shed" and abs(gradient)<.035:
                            continue
                        delta = np.where(h < -1.65,1,0) if levels>4 else np.zeros(size)
                        rise = abs(tilt)*w/2
                        datum = np.maximum(h-rise,-delta*pitch-pitch+2.48)
                        top = datum+rise
                        setback_top = np.maximum(0,-dep*.55)+.4*(roof<-1)
                        if model["inferred"]:
                            setback_top *= .5
                        # Per-section columns include wall and eave offsets in metres.
                        matrix = np.stack([z,top,tilt,stacks,core_mask,delta,setback_top,
                                           heights,observed,ledge,slope],axis=1)
                        prior = (.06*((width-18)/8)**2+.048*centrality[core] if core>=0
                                 else .04+.014*max(0,width-10)+.065*max(0,typical+.5))
                        # Independent planes add two parameters for each extra
                        # stack. Charge more when there is no measured skyline.
                        prior += (.28 if model["inferred"] else .17)*(1-1/size)*(style=="stepped")
                        prior += .019*(mass!="flush")
                        if mass=="segmented":
                            prior += .032*np.count_nonzero(abs(np.diff(observed))>.35)
                        if cells[start].get("joint"):
                            prior -= .029
                        yield start,end,int(core),mass,style,float(prior),matrix


def score(options,model,records,profiles):
    """Batch all wing alternatives on CUDA. Compare each camera independently."""
    import torch
    device = "cuda" if torch.cuda.is_available() else "cpu"
    def tensor(x):
        return torch.as_tensor(x,device=device,dtype=torch.float32)
    cells = model["sections"]
    w = np.array([s["width"] for s in cells])
    x = np.cumsum(w)-w*.5
    starts = np.array([s for s,*_ in options])
    lengths = np.array([e-s for s,e,*_ in options])
    indices = starts[:,None]+np.arange(8)
    mask = tensor(np.arange(8)<lengths[:,None])
    table = np.zeros((len(options),8,11),np.float32)
    for i,op in enumerate(options):
        table[i,:lengths[i]] = op[-1]
    z,h,angle,balcony,core,drop,upper,H,Z,L,A = tensor(table).unbind(-1)
    loss = (.54*(z-Z).abs()+.36*(h-H).abs()+.75*(angle-A).abs()
            +.69*(balcony-L).square()+.21*core*L)
    pitch = model["grid"]["pitch"]
    datum = .915+model["grid"]["levels"]*pitch
    idx = np.minimum(indices,len(w)-1)
    centers = tensor(x[idx])
    widths = tensor(w[idx])
    camera_loss = torch.zeros_like(loss)
    valid = torch.zeros_like(loss)
    for v in records:
        if v["face"]!=model["front"]:
            continue
        data = profiles[v["idx"],v["osm"],v["face"]]
        sky = np.array(data["sky"],float)
        good = np.isfinite(sky)
        if not good.any():
            continue
        # Camera-local samples at three positions across each tilted eave.
        scale = v["distance"]/(v["distance"]-(z-upper+torch.where(balcony.bool(),.19,torch.where(core.bool(),-.19,-.10)))).clamp_min(1.)
        for t in (-.32,0,.32):
            projected = v["eye"]+(centers+t*widths-v["eye"])*scale
            at = (projected*len(sky)/v["width"]).floor().long()
            inside = (at>=0)&(at<len(sky))
            at = at.clamp(0,len(sky)-1)
            use = inside & tensor(good)[at].bool()
            reference = tensor(v["height"]-np.nan_to_num(sky))[at]
            eye = v["camera"]["y"]
            prediction = eye+(datum+h+t*widths*angle-eye)*scale
            camera_loss += (prediction-reference).abs().clamp_max(3.5)*use
            valid += use
    loss += .79*camera_loss/valid.clamp_min(1)
    prior = tensor([op[5] for op in options])
    # Discontinuities should coincide with measured plane boundaries.
    jumps = ((z[:,1:]-z[:,:-1])-(Z[:,1:]-Z[:,:-1])).abs()
    return ((loss*mask).sum(1)+mask.sum(1)*prior+.22*(jumps*mask[:,1:]).sum(1)).cpu().tolist()


def solve(model,records=(),profiles=None,peers=()):
    """Keep the best distinct complete partitions, including connected wing transitions."""
    cells = model["sections"]
    values = context(cells,peers)
    options = list(candidates(model,values))
    if not options:
        return
    costs = score(options,model,records,profiles)
    groups = {}
    for i,(start,end,*_) in enumerate(options):
        groups.setdefault((start,end),[]).append(i)
    paths = {0:[(0.,())]}
    for end in range(2,len(cells)+1):
        pool = []
        for start in range(max(0,end-8),end-1):
            if start not in paths:
                continue
            best = sorted(groups.get((start,end),[]),key=costs.__getitem__)[:12]
            for i in best:
                a = options[i][-1][0]
                for previous,seq in paths[start]:
                    join = 0.
                    if seq and options[i][2]<0 and options[seq[-1]][2]<0:
                        continue
                    if seq:
                        b = options[seq[-1]][-1][-1]
                        join = .07*abs(a[0]-b[0])+.04*abs(a[1]-b[1])+.35*a[4]*b[4]
                    pool.append((float(previous+costs[i]+join),seq+(i,)))
        if pool:
            paths[end] = sorted(pool)[:36]
    if len(cells) not in paths:
        return
    ranked = [p for p in paths[len(cells)] if any(options[i][2]>=0 for i in p[1])]
    if not ranked:
        return
    def describe(pair):
        cost,path = pair
        wings = []
        for i in path:
            start,end,core,mass,style,_,m = options[i]
            stacks = []
            for j,row in enumerate(m):
                z,h,angle,balcony,stair,drop,upper = row[:7]
                kind = "core" if stair else "balcony" if balcony else "windows"
                overhang = .84 if balcony else .46 if stair else .55
                stacks.append(dict(section=start+j,role=kind,offset=float(z),eave=float(h),overhang=overhang,
                    tilt=float(math.atan(angle)),drop=int(drop),upperRetreat=float(upper)))
            wings.append(dict(start=start,end=end,core=start+core if core>=0 else None,mass=mass,roof=style,stacks=stacks))
        joints = roof_joints([s for wing in wings for s in wing["stacks"]],[s["width"] for s in cells])
        return dict(error=round(cost/len(cells),5),wings=wings,joints=joints)
    selected = [ranked[0]]
    for pair in ranked[1:]:
        def distinct(a,b):
            return [(options[i][1],options[i][3],options[i][4]) for i in a[1]]!=[
                   (options[i][1],options[i][3],options[i][4]) for i in b[1]]
        if all(distinct(pair,p) for p in selected):
            selected.append(pair)
        if len(selected)==3:
            break
    model["hierarchy"] = dict(tested=len(options),source="neighbors" if model["inferred"] else "observations",
                              hypotheses=[describe(p) for p in selected])


def calibrate(model,records,profiles):
    """Refine the complete roof silhouette, allowing another stack to occlude an eave."""
    import torch
    if not model.get("hierarchy"):
        return
    device = "cuda" if torch.cuda.is_available() else "cpu"
    def tensor(x):
        return torch.as_tensor(x,device=device,dtype=torch.float32)
    pitch = model["grid"]["pitch"]
    levels = model["grid"]["levels"]
    widths = tensor([s["width"] for s in model["sections"]])
    centers = widths.cumsum(0)-widths*.5
    trials = torch.linspace(-.85,.85,35,device=device)
    for proposal in model["hierarchy"]["hypotheses"]:
        stacks = [s for wing in proposal["wings"] for s in wing["stacks"]]
        z = tensor([s["offset"]-s["upperRetreat"]+s["overhang"]-.65 for s in stacks])
        y = tensor([s["eave"] for s in stacks])+.915+levels*pitch
        slope = tensor([math.tan(s["tilt"]) for s in stacks])
        scores = []
        wing_scores = [[] for _ in proposal["wings"]]
        eaves = [[] for _ in stacks]
        for v in records:
            if v["face"]!=model["front"]:
                continue
            p = profiles[v["idx"],v["osm"],v["face"]]
            sky = np.asarray(p["sky"],float)
            valid = np.isfinite(sky)
            if valid.sum()<5:
                continue
            x = tensor((np.flatnonzero(valid)+.5)*v["width"]/len(sky))
            expected = tensor(v["height"]-sky[valid])
            factor = v["distance"]/(v["distance"]-z).clamp_min(1.)
            dx = (x[:,None]-v["eye"])/factor+v["eye"]-centers
            inside = abs(dx)<=widths/2+.1
            eye = v["camera"]["y"]
            projected = eye+(y+dx*slope-eye)*factor
            tops = (projected[None,:,:]+trials[:,None,None]*factor).masked_fill(
                ~inside,-1e3).amax(2)
            observed = inside.any(1)
            error = (tops-expected).abs().clamp_max(3)
            scores.append((error*observed).sum(1)/observed.sum().clamp_min(1))
            owner = projected.masked_fill(~inside,-1e3).argmax(1)
            # Match the frontmost roof edge separately in each camera.
            # Exclude short slivers and reject large silhouette mismatches.
            residual = (expected-projected.gather(1,owner[:,None]).squeeze(1))/factor[owner]
            for i in range(len(stacks)):
                mask = observed & (owner==i) & (residual.abs()<3.)
                if mask.sum()>=3:
                    eaves[i].append(float(residual[mask].median()))
            for wing,group in zip(proposal["wings"],wing_scores):
                use = observed & (owner>=wing["start"]) & (owner<wing["end"])
                if use.sum()>=3:
                    group.append(error[:,use].mean(1))
        if scores:
            result = torch.stack(scores).mean(0)+.16*trials.square()
            correction = trials[result.argmin()]
            proposal["heightCorrection"] = round(float(correction),3)
            for wing,group in zip(proposal["wings"],wing_scores):
                if len(group)<2:
                    continue
                local = torch.stack(group).mean(0)+.33*(trials-correction).square()
                delta = float(trials[local.argmin()]-correction)
                wing["eaveViews"] = len(group)
                for stack in wing["stacks"]:
                    points = eaves[stack["section"]]
                    shift = 0.
                    if len(points)>=2:
                        median = float(np.median(points))
                        scatter = float(np.median(abs(np.asarray(points)-median)))
                        disagreement = median-float(correction)-delta
                        # Preserve fitted continuous planes except at measured seams.
                        amount = .8 if wing["roof"]=="stepped" else .4
                        shift = float(np.clip(disagreement*amount/(1+scatter),-.78,.82))
                    stack["eave"] += delta+shift
                    stack["eaveViews"] = len(points)
            for i,stack in enumerate(stacks):
                low = -(stack["drop"]+1)*pitch+2.45
                rise = abs(math.tan(stack["tilt"]))*float(widths[i])/2
                stack["eave"] = max(stack["eave"],low+rise-float(correction))
            proposal["joints"] = roof_joints(stacks,widths.tolist())

