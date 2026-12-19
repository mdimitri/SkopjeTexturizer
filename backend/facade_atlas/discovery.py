"""Camera-independent architectural programs. Never promote generated geometry."""
import hashlib
import math
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
import numpy as np
from . import store


def sources(db, job):
    # One immutable training partition per previous survey. Never import pilot data.
    return list(db.execute("""select max(id), dataset from jobs where state='complete'
        and id<? and dataset<>(select dataset from jobs where id=?) group by dataset order by dataset""",
        (job,job)))


def revision(db,job):
    rows = db.execute("""select f.idx,f.result_key,d.revision from frames f join jobs j on j.id=f.job
        left join decisions d on d.revision=(select max(revision) from decisions
          where dataset=j.dataset and idx=f.idx) where f.job=? order by f.idx""",(job,))
    h = hashlib.sha256()
    for r in rows:
        h.update(repr(tuple(r)).encode())
    from pathlib import Path
    for name in ("discovery","facade_detail","wall_runs","multiview","apartment_family","apartment_structure","massing","foreground"):
        h.update(Path(__file__).with_name(name+".py").read_bytes())
    return h.hexdigest()[:20]


def historical(job,report,workers):
    from . import wall_runs as wr,multiview as mv
    records = []
    with closing(store.connect()) as db:
        for previous,dataset in sources(db,job):
            root = store.home()/"multi"/str(previous)
            cache = store.home()/"architecture"/str(previous)/revision(db,previous)
            report("Loading measured architecture "+dataset,0,1)
            if not (cache/"wall-bank.json").exists():
                observations = mv.evidence(previous,root,workers,report)
                wr.learn(previous,observations,report,cache,workers)
            records.extend(mv.read(cache/"wall-bank.json"))
    return records


def identify(job,records,views,shapes,dataset,workers):
    with closing(store.connect()) as db:
        files = dict(db.execute("select idx,file from frames where job=?",(job,)))
    ids = sorted({i for r in records for i in r["views"]})
    def digest(i):
        path = store.ROOT/"captures"/dataset/files[i]
        return hashlib.sha256(path.read_bytes()).hexdigest()
    with ThreadPoolExecutor(workers) as pool:
        hashes = dict(zip(ids,pool.map(digest,ids)))
    cams = {v["idx"]:[round(v["camera"][a],1) for a in ("x","z")] for v in views}
    for r in records:
        b = shapes[r["osm"]]
        r.update(dataset=dataset,job=job,shape={k:b[k] for k in ("use","height","extent","center")},
                 hashes=[hashes[i] for i in r["views"]],stations=[cams[i] for i in r["views"]])


def learn_program(r,group,profiles,levels):
    from . import apartment_family as af, apartment_structure as st
    width = r["width"]
    cells = af.sections(width,group,profiles)
    st.analyze(cells,group,profiles,width,levels)
    roofs = []
    for v in group:
        sky = np.asarray(profiles[v["idx"],v["osm"],v["face"]]["sky"],float)
        if np.isfinite(sky).sum()>=5:
            roofs.append(v["height"]-float(np.nanpercentile(sky,25)))
    r["eaves"] = float(np.median(roofs)) if roofs else None
    r["roofViews"] = len(roofs)
    # Compare measured depth offsets, parallax and change points with a regular facade.
    planes = np.array([s["plane"] for s in cells])
    planes -= np.median(planes)
    signal = np.array([s.get("relief",s["depth"]) for s in cells])
    signal -= np.median(signal)
    confidence = np.array([min(1.,.32*s["support"].get("depth",0)+.33*s["parallaxTracks"]) for s in cells])
    candidates = {"flat":np.zeros_like(planes),"wings":planes,"stepped":np.round(signal*2)/2}
    errors = {}
    for key,p in candidates.items():
        errors[key] = round(float(np.sum(confidence*np.minimum(2,abs(signal-p)))+
                             .24*np.sum(abs(np.diff(p))>.35)+.06*np.sum(abs(p))),4)
    winner = min(errors,key=errors.get)
    relief = candidates[winner]
    relief = np.clip(relief-relief.min(),0,3.8)
    result = []
    offset = 0.
    for i,c in enumerate(cells):
        a,b = offset/width,(offset+c["width"])/width
        offset += c["width"]
        shades = []
        for v in group:
            rgb = [list(bytes.fromhex(t["color"][1:])) for t in v["strips"] if a<=t["x"]<b]
            if rgb:
                shades.append(np.percentile(rgb,78,axis=0))
        color = "#%02x%02x%02x"%tuple(np.median(shades,axis=0).astype(int)) if shades else r["color"]
        cols = [j for j in range(r["count"]) if a<=(j+.5)/r["count"]<b]
        balcony = c["slabViews"]>=2 or (c["slabViews"] and any(j in r["stacks"] for j in cols))
        kind = "loggia" if balcony and relief[i]<relief.max()-.5 else "balcony" if balcony else (
            "pier" if cols and all(j in r["blank"] for j in cols) else "glazing")
        roof = float(np.clip(c["roof"],-2.8,1.3)) if c["support"].get("roof") else 0.
        result.append(dict(fraction=c["width"]/width,kind=kind,color=color,plane=float(relief[i]),
            roof=roof,slope=c["slope"],slabs=c["slabs"],counts=len(cols),support=c["support"],
            slabViews=c["slabViews"],parallax=c["parallaxTracks"]))
    r.update(program=result,competition=errors,winner=winner,repeats=cells[0].get("repeats",[]))


def eligible(r):
    return len(r["views"])>=2 and r["strength"]>=.25 and r["count"]>=2 and bool(r.get("program"))


def catalogue(records):
    # Stable motif IDs across jobs. Keep real exemplars and source IDs, not generated averages.
    families = defaultdict(list)
    for r in records:
        if not eligible(r):
            continue
        def token(c):
            return (c["kind"],round(c["plane"]),round(c["roof"]),round(c["fraction"]*r["width"]))
        runs = [token(c) for c in r["program"]]
        key = (r["shape"]["use"],round(r["pitch"]*2),tuple(min(runs,runs[::-1])))
        uid = hashlib.sha256(repr(key).encode()).hexdigest()[:16]
        families[uid].append([r["dataset"],r["osm"],r["face"]])
    return dict(families=families,measured=len(records),eligible=sum(map(eligible,records)))


def transfer(face,r,width,own):
    from copy import deepcopy
    parts = deepcopy(r.get("program",[]))
    if not parts:
        return
    scale = width/r["width"]
    # Preserve the measured bay size when extending repeated sequences on a longer wall.
    if not own and len(parts)>=3 and abs(scale-1)>.16:
        count = max(2,round(len(parts)*scale))
        parts = [deepcopy(parts[min(len(parts)-1,int((i+.5)*len(parts)/count))]) for i in range(count)]
    total = sum(c["fraction"] for c in parts)
    for c in parts:
        c["fraction"] /= total
        if not own:
            c["slabs"] = {}
            c.pop("entry",None)
    face.update(program=parts,survey=r["dataset"],winner=r["winner"],errors=r["competition"])
