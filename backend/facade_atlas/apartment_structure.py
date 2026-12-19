"""Camera-local structural landmarks. Never align or combine image rasters."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
import math
import hashlib
import cv2
import numpy as np
from scipy.signal import find_peaks
from . import store


def landmarks(v,image,valid):
    """Extract persistent uprights, repeated slab fronts and vertical glazing bars."""
    h,w = valid.shape
    sx,sy = w/v["width"],h/v["height"]
    pitch = v["pitch"]
    grey = cv2.GaussianBlur(cv2.cvtColor(image,cv2.COLOR_BGR2GRAY),(3,3),0).astype(float)
    ok = cv2.erode((valid>0).astype("uint8"),np.ones((5,5),np.uint8))>0
    dx = np.abs(cv2.Sobel(grey,cv2.CV_64F,1,0))/8
    dy = np.abs(cv2.Sobel(grey,cv2.CV_64F,0,1))/8
    upright = (dx>10)&(dx>1.45*dy)&ok
    cross = (dy>9)&(dy>1.4*dx)&ok
    # Long upright runs carry more information than isolated window jambs.
    long = cv2.morphologyEx(upright.astype("uint8"),cv2.MORPH_CLOSE,
                            np.ones((max(2,round(.23*sy)),1),np.uint8))
    long = cv2.morphologyEx(long,cv2.MORPH_OPEN,np.ones((max(2,round(.95*sy)),1),np.uint8))
    signal = ((.42*upright+.58*long)*ok).sum(0)/np.maximum(2*sy*pitch,ok.sum(0))
    peaks,_ = find_peaks(signal,distance=max(1,sx*.37),height=.13)
    verticals = [[round(float(i/sx),3),round(float(min(1,signal[i]*2)),3)] for i in peaks]
    slabs = []
    # Connected horizontal edges, with separate tests for bars above a slab.
    mask = cv2.morphologyEx(cross.astype("uint8"),cv2.MORPH_CLOSE,
                             np.ones((1,max(2,round(.22*sx))),np.uint8))
    mask = cv2.morphologyEx(mask,cv2.MORPH_OPEN,np.ones((1,max(3,round(1.05*sx))),np.uint8))
    for j in np.flatnonzero(mask.any(1)):
        breaks = np.flatnonzero(np.diff(np.r_[0,mask[j],0]))
        for l,r in breaks.reshape(-1,2):
            if (r-l)/sx<1.38 or ok[j,l:r].mean()<.8:
                continue
            strength = float(cross[j,l:r].mean())
            if strength>.43:
                slabs.append((int(j),int(l),int(r),strength))
    keep = []
    for j,l,r,strength in sorted(slabs,key=lambda t:-(t[2]-t[1])*t[3]):
        if any(abs(j-k)<.26*sy and min(b,r)-max(a,l)>.5*min(r-l,b-a) for k,a,b,_ in keep):
            continue
        keep.append((j,l,r,strength))
    events = []
    for j,l,r,strength in keep:
        repeats = set()
        for k,a,b,_ in keep:
            n = round((j-k)/(pitch*sy))
            if n and abs((j-k)/(pitch*sy)-n)<.13 and min(b,r)-max(a,l)>.55*min(r-l,b-a):
                repeats.add(n)
        if not repeats:
            continue
        high,low = max(0,j-round(.82*pitch*sy)),max(0,j-round(.33*pitch*sy))
        bars = None
        if low-high>.85*sy and ok[high:low,l:r].mean()>.75:
            column = upright[high:low,l:r].mean(0)
            marks,_ = find_peaks(column,height=.39,distance=max(1,.32*sx))
            bars = len(marks)/((r-l)/sx)
        events.append(dict(x0=l/sx,x1=r/sx,y=(h-j)/sy,repeats=len(repeats),
                           bars=bars,strength=strength))
    return dict(verticals=verticals,slabs=events)


def prepare(job,records,profiles,report):
    from .multiview import read,write
    version = next(iter(profiles.values()),{}).get("depthKey") or "no-depth"
    revision = hashlib.sha256(Path(__file__).read_bytes()+version.encode()).hexdigest()[:14]
    root = store.home()/"multi"/str(job)/"structural"/revision
    def load(v):
        path = root/(v["scene"]+"-"+str(v["label"])+".json")
        if not path.exists():
            with closing(store.connect()) as db:
                row = db.execute("select crop,valid from observations where key=? and label=?",
                                 (v["scene"],v["label"])).fetchone()
            image,valid = [cv2.imdecode(np.frombuffer(x,np.uint8),-1) for x in row]
            marks = landmarks(v,image,valid)
            profile = profiles[v["idx"],v["osm"],v["face"]]
            if profile.get("depthKey"):
                with closing(store.connect()) as db:
                    hit = db.execute("""select d.png from frames f join relative_depth d
                        on d.key=f.mask_key||? where f.job=? and f.idx=?""",
                        (profile["depthKey"],job,v["idx"])).fetchone()
                if hit:
                    depth = cv2.imdecode(np.frombuffer(hit[0],np.uint8),-1)
                    marks["ranges"] = relative_planes(v["camera"],profile,depth,valid)
            write(path,marks)
        return read(path)
    with ThreadPoolExecutor(max_workers=5) as pool:
        for i in range(0,len(records),10):
            report("Tracing uprights and balcony slabs",i,len(records))
            batch = records[i:i+10]
            for v,marks in zip(batch,pool.map(load,batch)):
                profiles[v["idx"],v["osm"],v["face"]].update(marks)


def boundary_tracks(width,records,profiles):
    """Triangulate vertical landmarks by camera reprojection with independent votes."""
    import torch
    if len(records)<2:
        return []
    device = "cuda" if torch.cuda.is_available() else "cpu"
    def tensor(x):
        return torch.as_tensor(x,device=device,dtype=torch.float32)
    x = torch.linspace(0,width,round(width/.2)+1,device=device)[:,None]
    z = torch.linspace(-5,2,36,device=device)[None,:]
    votes,angles = [],[]
    for v in records:
        p = profiles[v["idx"],v["osm"],v["face"]]
        marks = list(p.get("verticals",[]))
        for s in p.get("slabs",[]):
            if s["repeats"]>=2:
                marks.extend([(s["x0"],.45),(s["x1"],.45)])
        if not marks:
            continue
        rays = v["eye"]+(x-v["eye"])*v["distance"]/(v["distance"]-z)
        # Sorted nearest neighbors avoid a camera x hypothesis x landmark volume.
        pos,weight = tensor(sorted(marks,key=lambda a:a[0])).T.contiguous()
        hi = torch.searchsorted(pos,rays).clamp_max(len(pos)-1)
        def support(index):
            return weight[index]*torch.exp(-((rays-pos[index])/.32)**2)
        votes.append(torch.maximum(support(hi),support((hi-1).clamp_min(0))))
        angles.append((x-v["eye"])/v["distance"])
    if len(votes)<2:
        return []
    votes = torch.stack(votes)
    valid = votes>.27
    angles = torch.stack(angles)
    spread = torch.where(valid,angles,-100).amax(0)-torch.where(valid,angles,100).amin(0)
    score = votes.sum(0)*spread.clamp(0,1)
    score = score.masked_fill(valid.sum(0)<2,0)
    ranks = score/(1+.012*z.square())
    high,zi = ranks.max(1)
    quality = high.cpu().numpy()
    peaks,_ = find_peaks(quality,distance=4,height=.83)
    result = []
    for i in peaks:
        j = int(zi[i])
        alternative = ranks[i][(z[0]-z[0,j]).abs()>1.1].max()
        margin = float(high[i]-alternative)
        if margin<.09:
            continue
        result.append(dict(x=float(x[i,0]),z=float(z[0,j]),score=float(high[i]),
                           margin=margin,views=int(valid[:,i,j].sum())))
    return result


def plane_chain(cells,tracks):
    """Piecewise-constant mass profile. Admit a jump when it explains a run of bays."""
    widths = np.array([s["width"] for s in cells])
    centers = np.cumsum(widths)-widths*.5
    states = np.arange(-4.5,2.01,.25)
    unary = []
    support = []
    for x,w,s in zip(centers,widths,cells):
        nearby = [t for t in tracks if abs(t["x"]-x)<.66*w and t["margin"]>.16
                  and t["views"]>=3 and -4.95<t["z"]<1.95]
        evidence = min(1.,s["support"].get("depth",0)/3)
        prior = s["depth"]-.4*max(0,-s["roof"]-1)
        # Repeated windows can line up by chance. Bound the total influence of
        # parallax and retain relative depth as an independent term.
        z = np.array([t["z"] for t in nearby])
        err = .32*abs(states-prior)+evidence*.54*np.minimum(abs(states-s["depth"]),2.5)
        if len(z):
            mode = np.exp(-.5*((states[:,None]-z)/.78)**2).mean(1)
            err += min(1.55,.56*len(z))*(1-mode)
        if "relief" in s:
            err += s["reliefWeight"]*abs(states-s["relief"])
        unary.append(err)
        support.append(len(z))
    costs = unary[0]
    prev = []
    delta = abs(states[:,None]-states)
    for i,err in enumerate(unary[1:],1):
        a,b = cells[i-1:i+1]
        change = min(1.,abs(a["roof"]-b["roof"])/3+abs(a["depth"]-b["depth"])/2)
        transition = np.minimum(.88*delta,.71-.49*change+.07*delta)
        matrix = costs[:,None]+transition
        prev.append(matrix.argmin(0))
        costs = err+matrix.min(0)
    path = [costs.argmin()]
    for p in reversed(prev):
        path.append(p[path[-1]])
    result = states[path[::-1]]
    for i,s in enumerate(cells):
        s.update(plane=float(result[i]),parallaxTracks=support[i],
                 joint=bool(i and abs(result[i]-result[i-1])>=.75))
    return result


def repeat_groups(cells):
    """Find both local reflections and translated runs. Leave exceptions explicit."""
    features = np.array([[s["width"]/2,s["roof"]/2,s["depth"],s["ledge"]*2,s["blue"]]
                         for s in cells])
    supported = [s.get("support",{}).get("ledge",0)>0 for s in cells]
    matches = []
    for length in range(min(7,len(cells)//2),1,-1):
        for i in range(len(cells)-2*length+1):
            for j in range(i+length,len(cells)-length+1):
                for mirror in (False,True):
                    pairs = [(i+t,j+(length-1-t if mirror else t)) for t in range(length)]
                    if sum(supported[a] and supported[b] for a,b in pairs)<max(2,.65*length):
                        continue
                    differences = [float(np.mean(abs(features[a]-features[b]))) for a,b in pairs]
                    if np.median(differences)>.48:
                        continue
                    exceptions = [a for (a,b),diff in zip(pairs,differences) if diff>.71]
                    matches.append(dict(start=i,other=j,length=length,mirror=mirror,
                        exceptions=exceptions,cost=float(np.mean(differences))))
    chosen = []
    used = set()
    for entry in sorted(matches,key=lambda r:r["cost"]-.12*r["length"]):
        i,j,n = entry["start"],entry["other"],entry["length"]
        if any(a in used for a in range(i,i+n)) or any(a in used for a in range(j,j+n)):
            continue
        chosen.append(entry)
        for t in range(n):
            a,b = i+t,j+(n-1-t if entry["mirror"] else t)
            if a in entry["exceptions"] or a in used or b in used:
                continue
            used.update([a,b])
            for dest,src in ((a,b),(b,a)):
                cell = cells[dest]
                cell["repeatOf"] = src
                if not supported[dest] and supported[src]:
                    for key in ("ledge","blue","depth","plane"):
                        cell[key] = cells[src][key]
                elif abs(cell["ledge"]-.5)<.14 and supported[src]:
                    cell["ledge"] = .74*cell["ledge"]+.26*cells[src]["ledge"]
    return chosen


def slab_evidence(cells,records,profiles,levels):
    edge = 0.
    for cell in cells:
        width = cell["width"]
        center = edge+width/2
        edge += width
        strength = []
        floors = {}
        for v in records:
            p = profiles[v["idx"],v["osm"],v["face"]]
            scale = v["distance"]/(v["distance"]-cell["plane"])
            middle = v["eye"]+(center-v["eye"])*scale
            scores = {}
            for e in p.get("slabs",[]):
                x0,x1 = e["x0"],e["x1"]
                shared = min(x1,middle+width*scale/2)-max(x0,middle-width*scale/2)
                coverage = shared/(scale*width)
                if coverage<.48 or shared/scale<1.65:
                    continue
                floor = round((e["y"]-.55)/v["pitch"])
                if not 0<=floor<levels:
                    continue
                error = (e["y"]-.55)/v["pitch"]-floor
                value = coverage*e["strength"]*min(1,e["repeats"]/2)*math.exp(-3*error**2)
                if floor not in scores or scores[floor][0]<value:
                    scores[floor] = (value,error,e["bars"])
            if len(scores)<2:
                continue
            strength.append(np.median([s[0] for s in scores.values()]))
            for floor,(val,offset,bars) in scores.items():
                if val>.22:
                    floors.setdefault(floor,[]).append((offset,bars))
        if strength:
            estimate = float(np.clip((np.median(strength)-.17)/.54,0,1))
            amount = min(.52,len(strength)*.19)
            cell["ledge"] = cell["ledge"]*(1-amount)+estimate*amount
        cell["slabViews"] = len(strength)
        cell["slabs"] = {}
        for floor,events in floors.items():
            phase = np.median([e[0] for e in events])
            bars = [e[1] for e in events if e[1] is not None]
            glazed = sum(b>=.9 for b in bars)
            state = "unknown"
            if len(bars)>=2:
                if glazed/len(bars)>=.66:
                    state = "enclosed"
                elif glazed/len(bars)<=.25:
                    state = "open"
            cell["slabs"][str(floor)] = dict(views=len(events),state=state,
                phase=float(np.clip(phase,-.075,.075)) if len(events)>=2 else 0.)


def analyze(cells,records,profiles,width,levels):
    tracks = boundary_tracks(width,records,profiles)
    solve_relief(cells,records,profiles)
    plane_chain(cells,tracks)
    slab_evidence(cells,records,profiles,levels)
    cells[0]["repeats"] = repeat_groups(cells)
    cells[0]["tracks"] = tracks


def roof_joints(stacks,widths):
    """Classify a meeting by signed slopes and actual end heights."""
    joints = []
    for i,(l,r) in enumerate(zip(stacks,stacks[1:])):
        a,b = math.tan(l["tilt"]),math.tan(r["tilt"])
        left = l["eave"]+widths[i]*a*.5
        right = r["eave"]-widths[i+1]*b*.5
        gap = right-left
        kind = ("step" if abs(gap)>.28 else "ridge" if a>.04 and b<-.04
                else "valley" if a<-.04 and b>.04 else "seam")
        joints.append(dict(section=i,kind=kind,gap=float(gap)))
    return joints



def relative_planes(camera,profile,depth,valid):
    """Estimate plane ranges before any affine drift subtraction can erase wings."""
    w,h = profile["shape"]
    warp = np.asarray(profile["warp"])
    mat = np.diag([depth.shape[1]/camera["width"],depth.shape[0]/camera["height"],1])@warp
    raw = cv2.warpPerspective(depth,mat,(w,h),flags=cv2.WARP_INVERSE_MAP|cv2.INTER_LINEAR)
    denom = warp[2,0]*np.arange(w)+warp[2,1]*np.arange(h)[:,None]+warp[2,2]
    inv = raw*denom
    ok = (cv2.erode(valid,np.ones((9,9),np.uint8))>0)&(inv>0)&(denom>.5)
    anchors = []
    for cols in np.array_split(np.arange(w),len(profile["sky"])):
        use = ok[:,cols]
        if use.mean()<.095:
            continue
        samples = inv[:,cols][use]
        q1,q2,q3 = np.percentile(samples,[25,50,75])
        if (q3-q1)/q2<.24:
            anchors.append([float(cols.mean()/w),float(q2)])
    return anchors


def solve_relief(cells,records,profiles):
    """Fit differences of bay ranges. Camera-specific zero points cancel in each pair."""
    widths = np.array([s["width"] for s in cells])
    bounds = np.r_[0,np.cumsum(widths)]
    observations = {}
    for v in records:
        anchors = np.asarray(profiles[v["idx"],v["osm"],v["face"]].get("ranges",[]))
        if len(anchors)<5:
            continue
        x = anchors[:,0]*bounds[-1]
        inv = anchors[:,1]
        ref = np.median(inv)
        med = {}
        for j,(a,b) in enumerate(zip(bounds,bounds[1:])):
            local = inv[(x>a)&(x<b)]
            if len(local)>=2:
                med[j] = v["distance"]*(1-ref/np.median(local))
        for i,z in med.items():
            for j in range(i+1,min(i+5,len(cells))):
                if j in med and abs(z-med[j])<9:
                    observations.setdefault((i,j),[]).append(z-med[j])
    n = len(cells)
    eye = np.eye(n)
    rows,values,weights = [],[],[]
    confidence = np.zeros(n)
    for (i,j),diff in observations.items():
        median = float(np.median(diff))
        mad = float(np.median(abs(np.array(diff)-median)))
        weight = min(len(diff),4)/(1+mad**2)
        if len(diff)==1:
            weight *= .26
        rows.append(eye[i]-eye[j])
        values.append(np.clip(median,-5,5))
        weights.append(weight)
        confidence[[i,j]] += weight
    if not rows:
        return
    for i,c in enumerate(cells):
        rows.append(eye[i])
        values.append(c["depth"]-.36*max(0,-c["roof"]-1))
        weights.append(.43)
    matrix = np.array(rows)
    target = np.array(values)
    w = np.sqrt(weights)
    for _ in range(4):
        solution = np.linalg.lstsq(matrix*w[:,None],target*w,rcond=None)[0]
        w = np.sqrt(weights/np.maximum(1,abs(matrix@solution-target)/.85))
    for cell,z,weight in zip(cells,solution,confidence):
        cell["relief"] = float(np.clip(z,-4.5,1.8))
        cell["reliefWeight"] = float(min(1.6,weight/3))

