"""Competing topology hypotheses, validated on projected, visible evidence."""
from copy import deepcopy
import cv2
import numpy as np
from . import rules, registration
from .facade_regions import labels


class Evidence:
    def __init__(self,geo,image,mask):
        self.geo=geo
        self.image=image
        self.valid=mask>0
        self.h,self.w=mask.shape
        self.wall=geo["wall"]
        self.sx=self.w/self.wall["width"]
        self.sy=self.h/self.wall["height"]
        self.semantic=labels(self.wall,self.valid)
        self.target=np.isin(self.semantic,(3,7))
        self.eye,self.alt,self.distance=registration.project(geo)
        self.gray=cv2.cvtColor(image,cv2.COLOR_BGR2GRAY)

    def footprint(self,parts):
        canvas=np.zeros_like(self.gray)
        for p in parts:
            if p.get("role")!="opening":continue
            z=p.get("plane",0)+(p["d"] if p.get("rail") else 0)
            k=self.distance/max(.1,self.distance-z)
            x=self.eye+(p["x"]-self.eye)*k
            y=self.alt+(p["y"]-self.alt)*k
            cv2.rectangle(canvas,(round(x*self.sx),round(self.h-y*self.sy)),
               (round((x+k*p["w"])*self.sx),round(self.h-(y+k*p["h"])*self.sy)),1,-1)
        return canvas.astype(bool)&self.valid

    def overlap(self,parts):
        m=self.footprint(parts)
        return float((m&self.target).sum()/max(1,(m|self.target).sum()))


def tone(rgb):
    return "#%02x%02x%02x"%tuple(np.clip(rgb[::-1],0,255).astype(int))


def insert(g,rows,tag,bars=(),transoms=(),frame="#a4a5a2"):
    """Install a new stack without overwriting shared assemblies or rhythms."""
    design=g["design"]
    stations=design["stations"]
    pitch=design["pitch"]
    x,width,height=map(float,np.median([[a,c,d] for a,b,c,d,e in rows],axis=0))
    floors={round((b-design["origin"])/pitch):(b,d,e) for a,b,c,d,e in rows}
    first,last=min(floors),max(floors)
    if first<0 or last>=160 or len(floors)!=len(rows):return
    ids=range(first,last+1)
    item=dict(x=x,start=first,count=len(ids),unknown=[j-first for j in ids if j not in floors],
              colors=[floors[j][2] if j in floors else None for j in ids],
              offsets={str(j):b-design["origin"]-pitch*j for j,(b,d,e) in floors.items()},
              heights={str(j):d for j,(b,d,e) in floors.items()})
    key=tag+str(len(stations))
    g["elements"][key]=dict(kind="frame",bars=list(bars),transoms=list(transoms),thickness=.065,
                            color=frame,barEvidence=False)
    g["assemblies"][key]=dict(kind="window",frame=key,guard=None,width=width,height=height,
                              recess=.14,depth=.08,angle=0)
    g["rhythms"][key]=rules.rhythm(["?" if j not in floors else "0" for j in ids])
    for name,value in (("sequence",key+"/"+key),("topology","W")):
        seq=design[name]
        if not seq["word"]:seq["word"]=[value]
        seq["exceptions"][str(len(stations))]=value
        seq["length"]=len(stations)+1
    stations.append(item)
    design["rows"]=max(design["rows"],last+1)
    g["observed"]+=len(rows)
    g["localOnly"]=True


def residual_stacks(e,g,parts):
    """Segment unseen bays before assuming the original per-floor grid."""
    occ=e.footprint(parts)
    boxes=[]
    binary=(e.semantic==3).astype(np.uint8)
    for x,y,w,h,area in cv2.connectedComponentsWithStats(binary)[2][1:].tolist():
        if not (.45<w/e.sx<4.6 and .55<h/e.sy<2.8 and area>.54*w*h):continue
        if min(x,y,e.w-x-w,e.h-y-h)<3:continue
        if occ[y:y+h,x:x+w].mean()>.035 or e.valid[y-2:y+h+2,x-2:x+w+2].mean()<.94:continue
        patch=e.gray[y-2:y+h+2,x-2:x+w+2].astype(float)
        def boundary(a):
            grad=np.abs(a[:,2:]-a[:,:-2]).mean(0)
            return min(grad[:4].max(),grad[-4:].max())
        if min(boundary(patch),boundary(patch.T))<9:continue
        boxes.append(((x+w/2)/e.sx,(e.h-y-h/2)/e.sy,w/e.sx,h/e.sy,
                      tone(np.median(e.image[y:y+h,x:x+w],axis=(0,1)))))
    groups=[]
    for box in sorted(boxes):
        for group in groups:
            a,b,c,d,_=group[0]
            x,y,w,h,_=box
            if abs(a-x)<min(.35,.25*w) and .65<c/w<1.55 and .6<d/h<1.7:
                group.append(box)
                break
        else:groups.append([box])
    for minimum in (3,2):
        candidate=deepcopy(g)
        for group in groups:
            if len(group)<minimum:continue
            gaps=np.diff(sorted(q[1] for q in group))/g["design"]["pitch"]
            if np.max(abs(gaps-np.rint(gaps)))>.26 or np.min(gaps)<.7:continue
            insert(candidate,group,"residual")
        if candidate["observed"]>g["observed"]:
            yield "Independent window stacks",candidate


METHODS=[residual_stacks]


def compete(db,key,label,data,image,mask,camera,progress,methods=None):
    e=Evidence(data["geometry"],image,mask)
    if e.distance<3 or min(e.sx,e.sy)<5:return []
    results=[]
    for method in (METHODS if methods is None else methods):
        g=data["graph"]
        if getattr(method,"upper",False):
            if e.wall.get("height_source")!="assumed" or e.wall.get("role")!="neighbour":continue
            if not hasattr(e,"upper"):
                progress(f"Wall {label} · Checking the skyline above the assumed height")
                e.upper=upper_context(db,key,e)
            if e.upper is None:continue
        parts=rules.synthesize(g,e.geo)["parts"]
        original=e.overlap(parts)
        trials=[]
        for name,candidate in method(e,g,parts):
            if any(previous==candidate for _,previous,_,_ in trials):continue
            try:new=rules.synthesize(candidate,e.geo)["parts"]
            except ValueError:continue
            if len(new)-len(parts)!=candidate["observed"]-g["observed"]:continue
            if method is stable_insertions:
                existing=collision_areas(parts)
                if any(area>existing.get(pair,0)+1e-8 for pair,area in collision_areas(new).items()):continue
            elif registration.collisions(new)-registration.collisions(parts):continue
            overlap=e.overlap(new)
            if method is shifted_parapets:
                bay=next((q["bay"] for q in new if q.get("assembly","").startswith("phase")),None)
                if bay is None or overlap<original-.055 or panel_alignment(e,new,bay)-panel_alignment(e,parts,bay)<3:continue
            elif method is visible_behind_parapets:
                if overlap<original-.035 or exposed_glazing(e,new)<exposed_glazing(e,parts):continue
            elif method is divided_reveals:
                if overlap<original-.025 or jamb_area(g,new)>=jamb_area(g,parts):continue
            elif overlap<original-.005:
                if method not in (arc_openings,sister_terraces) or overlap<original-.03 or rim_support(e,new,"sister" if method is sister_terraces else "arc")<.52:continue
            trials.append((name,candidate,new,overlap))
        if not trials:continue
        progress(f"Wall {label} · Comparing {len(trials)} structural alternatives with current geometry")
        src=db.execute("""select dataset,file,valid from frames f join jobs j on f.job=j.id
            join observations o on o.key=f.result_key where f.result_key=? and o.label=? limit 1""",(key,label)).fetchone()
        costs=camera.compare(src,e.geo,[parts]+[t[2] for t in trials])
        gains=[costs[0]-cost+35*(t[3]-original) if cost<=costs[0]+.25 else -100
               for cost,t in zip(costs[1:],trials)]
        if method in (arc_openings,sister_terraces):
            # Segmentation often labels a solid parapet as masonry. Limit
            # that ambiguity to independently witnessed runs of curved rims.
            gains=[gain+3*max(0,rim_support(e,t[2],"sister" if method is sister_terraces else "arc")-.27) for gain,t in zip(gains,trials)]
        if method in (storey_clearance,coordinated_reveals):
            # Price floor intersections in world area, capped so a repair
            # still needs a plausible appearance and aperture outline.
            original_area=sum(collision_areas(parts).values())
            gains=[gain+min(1.5,2*(original_area-sum(collision_areas(t[2]).values())))
                   for gain,t in zip(gains,trials)]
        if method in (witnessed_slabs,common_slab_depth):
            # Front overlap is invariant under this ray-preserving move.
            # Limit any appearance loss to 4% and require local edge evidence.
            gains=[costs[0]-cost+2*side_witness(e,parts,t[2])
                   if cost<=costs[0]+min(1.25,.04*costs[0]) else -100
                   for cost,t in zip(costs[1:],trials)]
        if method is shifted_parapets:
            def alignment(candidate):
                bay=next(p["bay"] for p in candidate if p.get("assembly","").startswith("phase"))
                return panel_alignment(e,candidate,bay)-panel_alignment(e,parts,bay)
            gains=[costs[0]-cost+min(2.,.35*alignment(t[2]))+15*(t[3]-original)
                   if cost<=costs[0]+1. else -100 for cost,t in zip(costs[1:],trials)]
        if method is visible_behind_parapets:
            glass=exposed_glazing(e,parts)
            gains=[costs[0]-cost+35*(exposed_glazing(e,t[2])-glass)
                   if cost<=costs[0] else -100 for cost,t in zip(costs[1:],trials)]
        if method in (divided_reveals,casing_register):
            area=jamb_area(g,parts)
            gains=[costs[0]-cost+min(1.2,.25*(area-jamb_area(g,t[2])))+12*(t[3]-original)
                   if cost<=costs[0]+.5 else -100 for cost,t in zip(costs[1:],trials)]
        if method in (perimeter_pairs,recessed_vacancies):
            gains=[gain+min(.65,.018*sum(perimeter_contrast(e,p) for p in extra_panes(parts,t[2])))
                   for gain,t in zip(gains,trials)]
        if method is scored_returns:
            gains=[costs[0]-cost+20*(t[3]-original)+side_course_gain(e,g,t[1])
                   if cost<=costs[0]+min(1.,.03*costs[0]) else -100
                   for cost,t in zip(costs[1:],trials)]
        if method is scored_bands:
            gains=[gain+band_witness(e,g,t[1]) for gain,t in zip(gains,trials)]
        if method is crossed_lettering:
            # Keep full-frame costs for the audit. Compare the same two
            # geometries on rays outside the measured lettering as well.
            blocked=np.logical_or.reduce(list(lettered_obstructions(e)))
            valid=e.valid&~cv2.dilate(blocked.astype(np.uint8),np.ones((5,5),np.uint8)).astype(bool)
            if valid.sum()<.5*e.valid.sum():continue
            region=dict(src)
            region["valid"]=cv2.imencode(".png",valid.astype(np.uint8)*255)[1].tobytes()
            external=camera.compare(region,e.geo,[parts]+[t[2] for t in trials])
            gains=[external[0]-cost+.10*min(5,len(parts)-len(t[2])) if cost<=external[0]+.25 else -100
                   for cost,t in zip(external[1:],trials)]
        if method in (terminal_roofs,eave_alignment):
            gains=[gain+.12 if cost<=costs[0]+.02 else -100 for cost,gain in zip(costs[1:],gains)]
        if method is roof_steps:
            # At least 0.35 m reduction in capped skyline discrepancy.
            gains=[gain+.2 for gain in gains]
        if method is guard_planes:
            gains=[gain+guard_support(e,g,t[1]) for gain,t in zip(gains,trials)]
        if method in (upper_stacks,glass_runs,matched_upper,upper_terraces):
            gains=[gain+min(.45,.04*(t[1]["observed"]-g["observed"])) for gain,t in zip(gains,trials)]
        if method in (recurring_ledges,brick_courses):
            gains=[gain+min(.42,.045*sum(p.get("upper",False) for p in t[1]["design"]["relief"]["details"]))
                   for gain,t in zip(gains,trials)]
        if method is masonry_piers:
            gains=[gain+.15 for gain in gains]
        if method is upper_steps:
            gains=[gain+min(.75,.3*t[1]["design"]["relief"]["upperSurvey"]["skylineGain"])
                   for gain,t in zip(gains,trials)]
        if method is upper_reprojection:
            gains=[gain+min(.45,.1*(g["observed"]-t[1]["observed"])) for gain,t in zip(gains,trials)]
        if method is cross_floor_jambs:
            validation=[t[1]["design"]["relief"]["upperSurvey"]["jambValidation"] for t in trials]
            gains=[gain+min(.45,v["median"]*.02) for v,gain in zip(validation,gains)]
        if method is tiered_neighbours:
            def evidence(trial):
                survey=trial[1]["design"]["relief"]["upperSurvey"]
                return survey["correlation"]*min(1.,3*survey["columns"]/e.w)
            gains=[gain+evidence(t) for gain,t in zip(gains,trials)]
        if method is hidden_returns:
            # Award a continuity prior only for entirely unobserved returns.
            gains=[.09 if abs(cost-costs[0])<.01 and abs(original-t[3])<1e-6 else -100
                   for cost,t in zip(costs[1:],trials)]
        if getattr(method,"protected",False):
            from . import completion
            def fill(mesh,graph):
                return completion.complete(mesh,e.geo,graph["design"]["pitch"],mask)
            baseline=fill(parts,g)
            filled=[fill(t[2],t[1]) for t in trials]
            final=camera.compare(src,e.geo,[baseline]+filled)
            def stable(a,b):
                existing=collision_areas(a)
                return all(area<=existing.get(pair,0)+1e-8 for pair,area in collision_areas(b).items())
            for j,t in enumerate(trials):
                if (costs[j+1]>costs[0] or final[j+1]>final[0] or t[3]<original or
                    e.overlap(filled[j])<e.overlap(baseline) or not stable(parts,t[2]) or not stable(baseline,filled[j])):
                    gains[j]=-100
                elif method is enclosed_platforms:
                    # Each measured return has a continuous exposed edge independent
                    # of the camera cost. Count new supported edges only.
                    details=t[1]["design"]["relief"]["details"]
                    gains[j]+=.1*(len(details)-len(g["design"]["relief"].get("details",[])))
                elif method is skyline_envelope:
                    gains[j]+=.5/(1+t[1]["design"]["relief"]["skylineEnvelope"]["validationError"])
        i=int(np.argmax(gains))
        name,new,mesh,overlap=trials[i]
        accepted=gains[i]>.06
        record=dict(name=name,method=method.__name__,options=len(trials),accepted=accepted,
                    before=costs[0],after=costs[i+1],iouBefore=original,iouAfter=overlap,
                    added=len(mesh)-len(parts))
        if method in (witnessed_slabs,common_slab_depth):
            record["sideSupport"]=side_witness(e,parts,mesh)
        if method is crossed_lettering:
            record.update(outsideBefore=external[0],outsideAfter=external[i+1])
        if method is visible_behind_parapets:
            record.update(glazingBefore=glass,glazingAfter=exposed_glazing(e,mesh))
        if method is cross_floor_jambs:record["jambValidation"]=validation[i]
        if method is shifted_parapets:record["extraAlignedFaces"]=alignment(mesh)
        results.append(record)
        if accepted:data["graph"]=new
        data["scores"].setdefault("structuralTrials",[]).append(record)
    return results


def enclosed_apertures(e,g,parts):
    """Repeated dark apertures inside bright wall frames"""
    occupancy=e.footprint(parts)
    pitch=g["design"]["pitch"]
    aperture=cv2.morphologyEx(e.gray,cv2.MORPH_BLACKHAT,cv2.getStructuringElement(
        cv2.MORPH_RECT,(max(3,round(2.4*e.sx)),max(3,round(2.4*e.sy)))))
    binary=(aperture>39).astype(np.uint8)
    binary=cv2.morphologyEx(binary,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
    groups=[]
    for x,y,w,h,area in cv2.connectedComponentsWithStats(binary)[2][1:].tolist():
        if not (.48<w/e.sx<3.7 and .7<h/e.sy<2.85 and area>.64*w*h and .26<w/h<2.6):continue
        if min(x,y,e.w-x-w,e.h-y-h)<3:continue
        if occupancy[y:y+h,x:x+w].mean()>.04 or not e.valid[y-2:y+h+2,x-2:x+w+2].all():continue
        centre=e.gray[y:y+h,x:x+w].mean()
        if min(e.gray[y-2:y,x:x+w].mean(),e.gray[y+h:y+h+2,x:x+w].mean(),
               e.gray[y:y+h,x-2:x].mean(),e.gray[y:y+h,x+w:x+w+2].mean())<centre+12:continue
        p=((x+w/2)/e.sx,(e.h-y-h/2)/e.sy,w/e.sx,h/e.sy,tone(np.median(e.image[y:y+h,x:x+w],axis=(0,1))))
        for group in groups:
            a,b,c,d,_=group[0]
            if abs(a-p[0])<.24*c and .63<c/p[2]<1.6 and .69<d/p[3]<1.45:
                group.append(p)
                break
        else:groups.append([p])
    options=[]
    for group in groups:
        if len(group)<2:continue
        gaps=np.diff(sorted(q[1] for q in group))/pitch
        if min(gaps)<.71 or max(abs(gaps-np.rint(gaps)))>.24:continue
        if len(group)==2 and max(gaps)>1.2:continue
        options.append(group)
    for count in (3,2):
        new=deepcopy(g)
        for group in options:
            if len(group)>=count:
                insert(new,group,"aperture",bars=[.5] if np.median([q[2] for q in group])>1.45 else [])
        if new["observed"]>g["observed"]:yield "Enclosed window group",new

METHODS.append(enclosed_apertures)


def curtain_wall(e,g,parts):
    """Continuous glazed bays with structural mullions"""
    from scipy.ndimage import gaussian_filter1d
    from scipy.signal import find_peaks
    valid=e.valid
    if e.target.sum()<.32*valid.sum() or (e.semantic==7).sum()>.05*valid.sum():return
    # The seed may have hallucinated balconies on dark glass.
    if e.target.sum()<.46*valid.sum() and sum(bool(p.get("rail")) for p in parts)>.18*len(parts):return
    pitch=g["design"]["pitch"]
    period=pitch*e.sy
    support=valid.sum(0)
    fraction=(e.semantic==3).sum(0)/np.maximum(1,support)
    stripe=(gaussian_filter1d(fraction,.13*e.sx)>.54)&(support>1.45*period)
    starts=np.flatnonzero(np.diff(np.r_[False,stripe,False])).reshape(-1,2)
    if len(starts)<2:return
    grad=np.abs(cv2.Sobel(e.gray,cv2.CV_32F,0,1,ksize=3))
    ok=cv2.erode(valid.astype(np.uint8),np.ones((5,5),np.uint8))
    profile=(grad*ok).sum(1)/np.maximum(ok.sum(1),.18*e.w)
    centres=[e.h-(p["y"]+p["h"]/2)*e.sy for p in parts if p.get("assembly")]
    if not centres:return
    phases=np.arange(round(period))
    votes=[profile[int(y)::round(period)].sum() for y in phases]
    for phase in (int(np.argmax(votes)),round(float(np.median(np.mod(centres,period)))-period/2)):
        new=deepcopy(g)
        d=new["design"]
        d.update(stations=[],sequence=rules.rhythm([]),topology=rules.rhythm([]))
        new.update(assemblies={},elements={},rhythms={},observed=len(d["ground"]))
        for a,b in starts:
            if b-a<1.1*e.sx:continue
            for edges in np.array_split(np.arange(a,b),int(np.ceil((b-a)/(6*e.sx)))):
                l,r=int(edges[0]),int(edges[-1])
                rows=[]
                for top in np.arange(phase-period,e.h,period):
                    t,u=round(top+.035*period),round(top+.965*period)
                    if t<0 or u>=e.h or valid[t:u,l:r].mean()<.72:continue
                    if e.target[t:u,l:r].mean()<.39:continue
                    rows.append(((l+r)/2/e.sx,(e.h-(t+u)/2)/e.sy,(r-l)/e.sx,(u-t)/e.sy,
                                tone(np.median(e.image[t:u,l:r][valid[t:u,l:r]],axis=0))))
                if not rows:continue
                lum=e.gray[:,l:r].astype(float)
                strength=(np.abs(np.diff(lum,axis=1))*ok[:,l:r-1]).mean(0)
                peaks=find_peaks(strength,distance=max(2,.58*e.sx),prominence=3)[0]
                bars=[float(x/(r-l)) for x in peaks if .14<x/(r-l)<.86][:8]
                insert(new,rows,"grid",bars,[.38,.70],"#343839")
        if len(d["stations"])>=3 and new["observed"]>=.55*g["observed"]:
            yield "Glazed curtain with transoms",new

def transom_support(e,pitch):
    """Measure recurrent thin dark members crossing independently lit bays."""
    gap=max(1,round(.18*e.sy))
    gray=e.gray.astype(np.float32)
    ridge=np.minimum(gray[2*gap:],gray[:-2*gap])-gray[gap:-gap]
    v=e.valid[2*gap:]&e.valid[:-2*gap]&e.valid[gap:-gap]
    cross=cv2.dilate(((ridge>12)&v).astype(np.uint8),np.ones((3,1),np.uint8))
    profile=(cross*v).sum(1)/np.maximum(1,v.sum(1))
    candidates=np.flatnonzero((profile>.35)&(v.sum(1)>.55*v.sum(1).max()))
    return any(np.any(abs(candidates-y-pitch*e.sy)<.14*pitch*e.sy) for y in candidates)

def supported_curtain(e,g,parts):
    """Glazing constrained by recurring transoms"""
    if transom_support(e,g["design"]["pitch"]):
        yield from curtain_wall(e,g,parts)


METHODS.append(supported_curtain)


def slab_lattice(e,g,parts):
    """Floor slabs and recessed loggia stacks"""
    from scipy.signal import find_peaks
    from scipy.ndimage import gaussian_filter1d
    pitch=g["design"]["pitch"]*e.sy
    if e.h<5*pitch or e.target.sum()<.14*e.valid.sum():return
    # Detect repeating bright fasciae independently of the current bays.
    valid=cv2.erode(e.valid.astype(np.uint8),np.ones((3,3),np.uint8))
    gap=max(2,round(.23*pitch))
    lum=e.gray.astype(np.float32)
    ridge=lum[gap:-gap]-.5*(lum[:-2*gap]+lum[2*gap:])
    support=valid[gap:-gap]*valid[:-2*gap]*valid[2*gap:]
    weights=support.sum(1)
    strength=(ridge.clip(-30,60)*support).sum(1)/weights.clip(min=.3*weights.max()+1)
    peaks=find_peaks(strength,height=9,distance=.65*pitch,prominence=12)[0]+gap
    if len(peaks)<4:return
    steps=np.diff(peaks)
    direct=steps[(steps>.8*pitch)&(steps<1.17*pitch)]
    if len(direct)<3:return
    period=float(np.median(direct))
    phase=(peaks[:,None]-peaks[None,:])/period
    matches=np.abs(phase-np.rint(phase))<.13
    levels=peaks[matches[matches.sum(1).argmax()]]
    if len(levels)<4:return
    # Each storey votes separately on the lateral extent of its piers.
    observations=[]
    for base in levels:
        upper=round(base-.8*period)
        lower=round(base-.15*period)
        if upper<0:continue
        middle=lum[upper:lower]
        ok=valid[upper:lower].mean(0)>.94
        diffuse=np.percentile(middle,46,axis=0)
        ref=cv2.dilate(diffuse[None],np.ones((1,max(3,round(3.8*e.sx))),np.uint8))[0]
        dark=gaussian_filter1d(ref-diffuse,max(.55,.055*e.sx))
        observations.append((int(base),ok,dark))
    if len(observations)<4:return
    observed=np.array([v for _,v,_ in observations])
    dark=np.array([d for _,_,d in observations])
    quorum=((dark>21)&observed).sum(0)>=np.maximum(3,.58*observed.sum(0))
    boundaries=np.flatnonzero(np.diff(np.r_[False,quorum,False])).reshape(-1,2)
    stacks=[]
    for a,b in boundaries.tolist():
        width=(b-a)/e.sx
        if not .48<width<4.4:continue
        rows=[]
        for j,(base,ok,d) in enumerate(observations):
            if ok[a:b].mean()<.95 or d[a:b].mean()<17:continue
            t,u=round(base-.8*period),round(base-.15*period)
            rows.append(((a+b)/2/e.sx,(e.h-base+.47*period)/e.sy,width,.72*period/e.sy,
                         tone(np.median(e.image[t:u,a:b],axis=(0,1)))))
        if len(rows)>=3:stacks.append(rows)
    count=sum(map(len,stacks))
    if count<max(15,.68*g["observed"]) or len(stacks)<4:return
    for loggia in (False,True):
        new=deepcopy(g)
        d=new["design"]
        d.update(stations=[],sequence=rules.rhythm([]),topology=rules.rhythm([]),
                 origin=min(p[1] for stack in stacks for p in stack),pitch=period/e.sy,
                 rows=1)
        new.update(assemblies={},elements={},rhythms={},observed=len(d["ground"]))
        for rows in stacks:
            w=rows[0][2]
            j=len(d["stations"])
            insert(new,rows,"pier",bars=[.5] if w>1.3 else [])
            if loggia and w>1.8 and len(d["stations"])>j:
                k="pier"+str(j)
                guard="parapet"+str(j)
                new["elements"][guard]=dict(kind="guard",height=.98,style="horizontal",
                    thickness=.05,color="#737878")
                new["assemblies"][k].update(kind="balcony",recess=.85,depth=.24,guard=guard)
                d["topology"]["exceptions"][str(j)]="B"
        if len(d["stations"])>=4:
            yield ("Recessed loggias" if loggia else "Window lattice"),new

METHODS.append(slab_lattice)


def mixed_glazing(e,g,parts):
    """Inset curtain panels on mixed use elevations"""
    from scipy.signal import find_peaks
    if e.sx<10 or e.target.mean()<.08:return
    # Link crossings of long dark horizontal and vertical bars into panes.
    def bars(lum,scale):
        r=max(2,round(.23*scale))
        v=cv2.morphologyEx(lum,cv2.MORPH_BLACKHAT,np.ones((1,2*r+1),np.uint8))
        mask=((v>19)&(lum<155)).astype(np.uint8)
        return cv2.morphologyEx(mask,cv2.MORPH_OPEN,np.ones((round(.75*scale),1),np.uint8))
    vertical=bars(e.gray,e.sx)
    horizontal=bars(e.gray.T,e.sy).T
    # Closed panes need four frame members, not just nearby parallel edges.
    binary=cv2.dilate((vertical|horizontal)*e.valid.astype(np.uint8),np.ones((3,3),np.uint8))
    candidates=[]
    pitch=g["design"]["pitch"]*e.sy
    for a,t,w,h,area in cv2.connectedComponentsWithStats(binary)[2][1:].tolist():
        if not (3*e.sx<w<20*e.sx and h>1.65*pitch and .06*w*h<area<.65*w*h):continue
        region=np.s_[t:t+h,a:a+w]
        if e.valid[region].mean()<.92 or e.target[region].mean()<.43:continue
        x=find_peaks(vertical[region].mean(0),height=.38,distance=.39*e.sx)[0]
        y=find_peaks(horizontal[region].mean(1),height=.43,distance=.38*e.sy)[0]
        if len(x)<5 or len(y)<4:continue
        if np.median(np.diff(x))>1.8*e.sx or np.median(np.diff(y))>.78*pitch:continue
        l,r=a+int(x[0]),a+int(x[-1])
        top,base=t+int(y[0]),t+int(y[-1])
        if r-l<.65*w or base-top<1.6*pitch:continue
        count=round((base-top)/pitch)
        period=(base-top)/count
        if abs(period/pitch-1)>.14:continue
        fields=[float((k-x[0])/(x[-1]-x[0])) for k in x[1:-1]]
        if len(fields)>12:continue
        rows=[]
        for j in range(count):
            u,v=round(top+j*period),round(top+(j+1)*period)
            rows.append(((l+r)/2/e.sx,(e.h-(u+v)/2)/e.sy,(r-l)/e.sx,(v-u-1)/e.sy,
                         tone(np.median(e.image[u:v,l:r],axis=(0,1)))))
        candidates.append((rows,fields))
    for replace in (False,True):
        new=deepcopy(g)
        for rows,fields in candidates:
            x,y,w,h,_=rows[0]
            bottom=rows[-1][1]-.5*rows[-1][3]
            conflicts=[p for p in parts if p.get("assembly") and
                       p["x"]<x+w/2 and p["x"]+p["w"]>x-w/2 and
                       p["y"]<y+h/2 and p["y"]+p["h"]>bottom]
            if conflicts and not replace:continue
            if any(not x-w/2<p["x"]+p["w"]/2<x+w/2 for p in conflicts):continue
            count=new["observed"]
            insert(new,rows,"mullion",fields,[.5],"#373b42")
            if new["observed"]==count:continue
            for p in conflicts:
                station=new["design"]["stations"][int(p["bay"])]
                cell=int(p["cell"].split("-")[-1])-station["start"]
                if cell not in station["unknown"]:
                    station["unknown"].append(cell)
                    new["observed"]-=1
        if len(new["design"]["stations"])>len(g["design"]["stations"]):
            yield "Local glazing with measured mullions",new

METHODS.append(mixed_glazing)


def repeated_glazing(e,g,parts):
    """Match partial glazing to neighbouring frame grids"""
    templates={}
    for p in parts:
        if str(p.get("assembly","")).startswith("mullion"):
            templates.setdefault(p["bay"],[]).append(p)
    if not templates:return
    occ=e.footprint(parts)
    new=deepcopy(g)
    for group in templates.values():
        group.sort(key=lambda q:q["y"])
        if len(group)<2:continue
        model=group[0]
        if len(model["bars"])<4:continue
        width=round(model["w"]*e.sx)
        top=round(e.h-(group[-1]["y"]+group[-1]["h"])*e.sy)
        base=round(e.h-model["y"]*e.sy)
        if top<0 or width>=e.w or base>e.h:continue
        # The grid must share horizontal transoms and independently located jambs.
        lum=e.gray[top:base].astype(np.float32)
        r=max(2,round(.23*e.sx))
        ridge=cv2.morphologyEx(lum,cv2.MORPH_BLACKHAT,np.ones((1,2*r+1),np.uint8))
        profile=((ridge>18)&e.valid[top:base]).mean(0)
        edges=np.rint(np.array([0,*model["bars"],1])*width).astype(int)
        phase=np.arange(e.w-width)
        score=profile[phase[:,None]+edges].mean(1)
        for a in np.argsort(-score):
            if score[a]<.27:break
            region=np.s_[top:base,a:a+width]
            if occ[region].mean()>.26 or e.target[region].mean()<.51:continue
            if e.valid[region].mean()<.89:continue
            l,r=int(a)/e.sx,(int(a)+width)/e.sx
            conflicts=[p for p in parts if p.get("assembly") and p["x"]<r and p["x"]+p["w"]>l
                       and e.h-p["y"]*e.sy>top and e.h-(p["y"]+p["h"])*e.sy<base]
            if any(not l<p["x"]+p["w"]/2<r for p in conflicts):continue
            rows=[]
            for q in group:
                t=round(e.h-(q["y"]+q["h"])*e.sy)
                u=round(e.h-q["y"]*e.sy)
                rows.append(((l+r)/2,q["y"]+.5*q["h"],r-l,q["h"],
                             tone(np.median(e.image[t:u,a:a+width],axis=(0,1)))))
            previous=new["observed"]
            insert(new,rows,"matched",model["bars"],model["transoms"],model["frame"])
            if previous==new["observed"]:continue
            for q in conflicts:
                station=new["design"]["stations"][int(q["bay"])]
                cell=int(q["cell"].split("-")[-1])-station["start"]
                if cell not in station["unknown"]:
                    station["unknown"].append(cell)
                    new["observed"]-=1
            occ[region]=True
            break
    if len(new["design"]["stations"])>len(g["design"]["stations"]):
        yield "Repeated glazing panel",new

METHODS.append(repeated_glazing)


def curves(e):
    m=cv2.GaussianBlur(e.gray,(5,5),.9)
    edges=cv2.Canny(m,16,40)
    edges*=cv2.erode(e.valid.astype(np.uint8),np.ones((7,7),np.uint8))
    for cnt in cv2.findContours(edges,cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)[0]:
        x,y,w,h=cv2.boundingRect(cnt)
        if not 1.45*e.sx<w<5.2*e.sx or h<.22*e.sy:continue
        samples=np.full(w,10000)
        np.minimum.at(samples,cnt[:,0,0]-x,cnt[:,0,1])
        u=np.linspace(-1,1,w)
        a,b,c=np.polyfit(u,samples,2)
        err=np.abs(samples-(a*u*u+b*u+c))
        if a<.16*w or a>.48*w or abs(b)>.68*a or np.mean(err)>max(1.55,.038*w):continue
        yield x+w/2,float(c),w,float(a)

def arc_stacks(e,pitch):
    """Distinguish repeated underside arcs from isolated arches."""
    if e.sx<10 or e.h<4*pitch:return []
    clusters=[]
    for x,y,w,rise in curves(e):
        if y>e.h-e.alt*e.sy-1.6*pitch:continue
        for group in clusters:
            u,_,v,_=group[0]
            if abs(x-u)<.2*v and .70<w/v<1.38:
                if all(abs(y-row[1])>.17*pitch for row in group):
                    group.append((x,y,w,rise))
                break
        else:clusters.append([(x,y,w,rise)])
    out=[]
    for group in clusters:
        if len(group)<3:continue
        xs,ys,widths,rises=np.array(group).T
        if np.ptp(ys)<1.9*pitch:continue
        x,w=np.median(xs),np.median(widths)
        horizon=e.h-e.alt*e.sy
        depth=float(np.median(e.distance*rises/(horizon-ys)))
        if not .14*w/e.sx<depth<.88*w/e.sx:continue
        # Independently sample the centre on either side of every candidate rim.
        profile=e.gray[:,round(x-.16*w):round(x+.16*w)].mean(1)
        from scipy.signal import find_peaks
        gap=max(1,round(.09*pitch))
        delta=np.roll(profile,-gap)-np.roll(profile,gap)
        candidates=find_peaks(delta,height=16,distance=.65*pitch)[0]
        candidates=candidates[(candidates>gap)&(candidates<horizon-pitch)]
        matches=[]
        for y in candidates:
            z=(y-ys)/pitch
            if np.min(abs(z))>1.3:continue
            if (abs(z*2-np.rint(z*2))<.22).sum()<3:continue
            if not e.valid[y-gap:y+gap,round(x-.3*w):round(x+.3*w)].all():continue
            matches.append(int(y))
        if len(matches)<3:continue
        aligned=[y for y in matches if sum(abs((y-t)/pitch-round((y-t)/pitch))<.17 for t in matches)>=3]
        if len(aligned)<3:continue
        matches=aligned
        out.append((float(x),float(w),depth,matches))
    return out

def rim_support(e,mesh,prefix="arc"):
    """Sample signed dark-to-light transitions across the projected guard lip."""
    values=[]
    u=np.linspace(-.9,.9,27)
    for p in mesh:
        if not str(p.get("assembly","")).startswith(prefix):continue
        z=p["d"]*(.18+.82*np.sqrt(1-u*u) if p["style"]=="bow" else np.ones_like(u))
        f=e.distance/(e.distance-z)
        x=np.rint((e.eye+(p["x"]+p["w"]*(u+1)*.5-e.eye)*f)*e.sx).astype(int)
        y=np.rint(e.h-(e.alt+(p["y"]+.06+p["railHeight"]-e.alt)*f)*e.sy).astype(int)
        pad=max(2,round(.16*e.sy))
        ok=(x>=0)&(x<e.w)&(y>=pad)&(y<e.h-pad)
        if ok.sum()<20:continue
        x,y=x[ok],y[ok]
        contrast=e.gray[y+pad,x].astype(float)-e.gray[y-pad,x]
        values.append(float(np.mean((contrast>15)&e.valid[y+pad,x]&e.valid[y-pad,x])))
    return float(np.mean(values)) if len(values)>=3 else 0.


def arc_openings(e,g,parts):
    """Replace false windows with open curved balconies"""
    pitch=g["design"]["pitch"]
    clusters=arc_stacks(e,e.sy*pitch)
    if not clusters:return
    for rounded in (True,False):
        new=deepcopy(g)
        d=new["design"]
        for x,w,depth,rims in clusters:
            local_pitch=float(np.median(np.diff(rims)))
            if local_pitch>1.18*pitch*e.sy:continue
            radius=w/e.sx/2
            front=min(1.35*radius,depth*1.35)
            k=1-front/e.distance
            spacing=local_pitch*k/e.sy
            center=e.eye+(x/e.sx-e.eye)*k
            height=.90*spacing
            high=min(1.35,.42*spacing)
            # Follow the same pitch only while both horizontal boundaries
            # remain visible. Intermediate curtains can suppress one edge.
            col=e.gray[:,round(x-.22*w):round(x+.22*w)].mean(1)
            rows=[]
            guards=[]
            for j in range(-1,round((rims[-1]-rims[0])/local_pitch)+2):
                expected=round(rims[0]+j*local_pitch)
                gap=max(2,round(.13*local_pitch))
                if expected<3*gap or expected+3*gap>=len(col):continue
                band=np.arange(expected-gap,expected+gap+1)
                contrast=col[band+gap]-col[band-gap]
                y=int(band[contrast.argmax()])
                if contrast.max()<11 or not e.valid[y-gap:y+gap,round(x-w*.35):round(x+w*.35)].all():continue
                rim=e.alt+((e.h-y)/e.sy-e.alt)*k
                base=rim-high-.06
                if base<0 or base+height>e.wall["height"]:continue
                guards.append(np.median(e.image[y+gap:y+2*gap,round(x-.3*w):round(x+.3*w)],axis=(0,1)))
                rows.append((center,base+height/2,2*radius*k,height,
                    tone(np.median(e.image[y-2*gap:y-gap,round(x-.3*w):round(x+.3*w)],axis=(0,1)))))
            if len(rows)<3:continue
            index=len(d["stations"])
            insert(new,rows,"arc",frame=tone(np.median(guards,axis=0)))
            if len(d["stations"])==index:continue
            key="arc"+str(index)
            guard="bowGuard"+str(index)
            new["elements"][guard]=dict(kind="guard",height=high,style="bow" if rounded else "panel",
                    thickness=.07,color=tone(np.median(guards,axis=0)))
            new["assemblies"][key].update(kind="balcony",recess=.50,depth=front,guard=guard)
            d["topology"]["exceptions"][str(index)]="B"
            for p in parts:
                if not p.get("assembly") or abs(p["x"]+p["w"]/2-center)>radius:continue
                if all(abs(p["y"]+p["h"]/2-y)>.5*(height+p["h"]) for _,y,*_ in rows):continue
                station=d["stations"][int(p["bay"])]
                cell=int(p["cell"].split("-")[-1])-station["start"]
                if cell not in station["unknown"]:
                    station["unknown"].append(cell)
                    new["observed"]-=1
        if len(d["stations"])>len(g["design"]["stations"]):
            yield ("Bowed" if rounded else "Rectangular")+" balcony stack",new

METHODS.append(arc_openings)


def lower_terraces(e,g,parts):
    """Continue curved terraces across a change in floor spacing"""
    from collections import defaultdict
    clusters=defaultdict(list)
    for p in parts:
        if p.get("style")=="bow" and p.get("assembly"):
            clusters[p["bay"]].append(p)
    for group in clusters.values():
        if len(group)<4:continue
        group.sort(key=lambda p:p["y"])
        anchor=group[0]
        pitch=g["design"]["pitch"]
        depth=anchor["d"]
        plane=anchor["plane"]
        k=e.distance/(e.distance-depth-plane)
        center=anchor["x"]+.5*anchor["w"]
        x=(e.eye+(center-e.eye)*k)*e.sx
        half=anchor["w"]*k*e.sx/2
        a,b=round(x-.7*half),round(x+.7*half)
        if a<0 or b>=e.w or b-a<10:continue
        first=anchor["y"]+.06+anchor["railHeight"]
        expected=(e.h-(e.alt+(first-e.alt)*k)*e.sy)
        step=pitch*k*e.sy
        base=g["design"].get("relief",{}).get("base",0)
        gray=e.gray[:,a:b].astype(float)
        rows=[]
        for _ in range(min(80,int(first/pitch))):
            gap=max(2,round(step*.11))
            at=round(expected+step)
            if at+4*gap>=e.h:break
            sample=np.arange(at-2*gap,at+2*gap+1)
            lower=gray[sample+gap]
            upper=gray[sample-gap]
            # Require both a light parapet and a sustained shadow. A horizontal
            # seam or a single blind cannot alone imply another balcony.
            ridge=lower-upper
            votes=(ridge>18).mean(1)
            strength=votes+.25*(ridge.clip(0,55).mean(1)/55)-abs(sample-at)/step
            rim=int(sample[strength.argmax()])
            if not e.valid[rim-2*gap:rim+2*gap,a:b].all():break
            if (rim-expected)/step<.78:break
            expected=.6*rim+.4*at
            if votes[strength.argmax()]<.61:continue
            if gray[rim+gap:rim+3*gap].mean()<gray[rim-2*gap:rim-gap].mean()+13:continue
            y=e.alt+((e.h-rim)/e.sy-e.alt)/k-anchor["railHeight"]-.06
            if y<base or y<.6*pitch:break
            if (e.semantic[rim-gap:rim+gap,a:b]==8).mean()>.4:break
            if rows and rows[-1][1]-y-anchor["h"]*.5<anchor["h"]:break
            if any(abs(q["x"]+.5*q["w"]-center)<.45*(q["w"]+anchor["w"])
                   and q["y"]<y+anchor["h"] and q["y"]+q["h"]>y for q in parts if q.get("assembly")):break
            rows.append((center,y+anchor["h"]*.5,anchor["w"],anchor["h"],
                         tone(np.median(e.image[rim-2*gap:rim-gap,a:b],axis=(0,1)))))
        if len(rows)<2:continue
        for style in ("bow","panel"):
            candidate=deepcopy(g)
            design=candidate["design"]
            idx=len(design["stations"])
            insert(candidate,rows,"continuation",frame=anchor["frame"])
            if len(design["stations"])==idx:continue
            aid="continuation"+str(idx)
            guard="continuationGuard"+str(idx)
            candidate["elements"][guard]=dict(g["elements"][anchor["guard"]],style=style)
            candidate["assemblies"][aid].update(kind="balcony",recess=.50,depth=depth,guard=guard)
            design["stations"][idx]["plane"]=plane
            design["topology"]["exceptions"][str(idx)]="B"
            yield ("Bowed" if style=="bow" else "Straight")+" lower terraces",candidate

METHODS.append(lower_terraces)


def sister_terraces(e,g,parts):
    """Match a second terrace run from independently observed slab lips"""
    from scipy.signal import find_peaks
    donors=[p for p in parts if p.get("style")=="bow" and p.get("assembly")]
    if len(donors)<4:return
    donor=donors[0]
    depth=donor["d"]
    k=1-depth/e.distance
    sx,sy=e.sx,e.sy
    pitch=g["design"]["pitch"]*sy/k
    # Compare phases over several openings rather than copying the donor.
    rims=[round(e.h-(e.alt+(p["y"]+.06+p["railHeight"]-e.alt)/k)*sy) for p in donors]
    tested=[]
    for x,y,w,rise in curves(e):
        width=w*k/sx
        if not .75<width/donor["w"]<1.38 or any(abs(x-t)<.5*w for t in tested):continue
        center=e.eye+(x/sx-e.eye)*k
        if any(abs(q["x"]+.5*q["w"]-center)<width for q in donors):continue
        tested.append(x)
        l,r=round(x-.30*w),round(x+.30*w)
        gap=max(2,round(.10*pitch))
        col=e.gray[:,l:r].astype(float)
        contrast=np.roll(col,-gap,axis=0)-np.roll(col,gap,axis=0)
        edges=find_peaks(contrast.mean(1),height=16,distance=.65*pitch)[0]
        anchored=[u for u in edges if min(abs(u-t) for t in rims)<.15*pitch and abs(u-y)<2.7*pitch]
        if len(anchored)<2:continue
        rows=[]
        for edge in edges.tolist():
            if not min(anchored)<=edge<=max(anchored):continue
            if edge not in anchored and not all(abs((edge-u)/pitch-round((edge-u)/pitch))<.15 for u in anchored):continue
            if edge<2*gap or edge+2*gap>=e.h or not e.valid[edge-gap:edge+gap,l:r].all():continue
            if (contrast[edge]>13).mean()<.63:continue
            if col[edge+gap:edge+2*gap].mean()<col[edge-2*gap:edge-gap].mean()+13:continue
            base=e.alt+((e.h-edge)/sy-e.alt)*k-donor["railHeight"]-.06
            if base<0 or base+donor["h"]>e.wall["height"]:continue
            rows.append((center,base+donor["h"]*.5,width,donor["h"],
                         tone(np.median(e.image[edge-2*gap:edge-gap,l:r],axis=(0,1)))))
        if len(rows)<3:continue
        for style in ("bow","panel"):
            candidate=deepcopy(g)
            d=candidate["design"]
            idx=len(d["stations"])
            insert(candidate,rows,"sister",frame=donor["frame"])
            if idx==len(d["stations"]):continue
            key,guard="sister"+str(idx),"sideGuard"+str(idx)
            candidate["elements"][guard]=dict(g["elements"][donor["guard"]],style=style)
            candidate["assemblies"][key].update(kind="balcony",recess=.50,depth=depth,guard=guard)
            d["topology"]["exceptions"][str(idx)]="B"
            for p in parts:
                if not p.get("assembly") or abs(p["x"]+p["w"]/2-center)>.55*width:continue
                if all(abs(p["y"]+p["h"]/2-y)>=.5*(p["h"]+h) for _,y,_,h,_ in rows):continue
                station=d["stations"][int(p["bay"])]
                cell=int(p["cell"].split("-")[-1])-station["start"]
                if cell not in station["unknown"]:
                    station["unknown"].append(cell)
                    candidate["observed"]-=1
            yield ("Bowed" if style=="bow" else "Rectangular")+" secondary run",candidate

METHODS.append(sister_terraces)


def framed_podium(e,g,parts):
    """Double-height ground glazing from continuous vertical mullions"""
    from scipy.signal import find_peaks
    pitch=g["design"]["pitch"]
    if e.sy<9 or e.wall["height"]<3*pitch:return
    top=max(0,e.h-round(min(6.6,2.25*pitch)*e.sy))
    mask=(e.semantic==3).astype(np.uint8)
    mask[:top]=0
    options=[]
    for a,t,w,h,area in cv2.connectedComponentsWithStats(mask)[2][1:].tolist():
        if not (2.3*e.sx<w<12*e.sx and 1.15*pitch*e.sy<h and area>.58*w*h):continue
        if e.h-t-h>1.3*e.sy:continue
        b=a+w
        u=t+h
        patch=e.gray[t:u,a:b]
        delta=max(1,round(.16*e.sx))
        ridges=cv2.morphologyEx(patch,cv2.MORPH_BLACKHAT,np.ones((1,2*delta+1),np.uint8))
        profile=((ridges>14)&e.valid[t:u,a:b]).mean(0)
        peaks=find_peaks(profile,height=.33,distance=.40*e.sx)[0]
        if len(peaks)<3 or np.ptp(peaks)<.4*w:continue
        # Determine the head from where several mullions start together,
        # separating tall display glazing from apartments directly above.
        lines=np.max([ridges[:,np.clip(peaks+j,0,w-1)] for j in (-1,0,1)],axis=0)
        confidence=cv2.blur((lines>12).mean(1).astype(np.float32)[:,None],(1,9))[:,0]
        strong=np.flatnonzero(confidence>.45)
        if len(strong)<.75*e.sy:continue
        cuts=np.split(strong,np.flatnonzero(np.diff(strong)>.55*e.sy)+1)
        bottom=max(cuts,key=lambda row:len(row))
        start=t+int(bottom[0])
        if u-start<1.12*e.sy*pitch or bottom[-1]<h-.9*e.sy:continue
        if any(q["x"]*e.sx<b and (q["x"]+q["w"])*e.sx>a and
               e.h-q["y"]*e.sy>start and e.h-(q["y"]+q["h"])*e.sy<u
               for q in parts if q["role"]=="opening"):continue
        bars=[float(k/w) for k in peaks if .05<k/w<.95]
        if not 2<=len(bars)<=10:continue
        key="podium-glass-"+str(a)
        options.append(dict(x=a/e.sx,y=(e.h-u)/e.sy,w=w/e.sx,h=(u-start)/e.sy,role="opening",
             type="ground.glazing",bay=key,cell=key,angle=0.,d=.08,z=-.23,rail=False,
             color=tone(np.median(e.image[start:u,a:b],axis=(0,1))),
             frame=tone(np.percentile(e.image[start:u,a:b],12,axis=(0,1))),bars=bars,
             panes=len(bars)+1,transoms=[.54,.81]))
    if options:
        trial=deepcopy(g)
        trial["design"]["ground"].extend(options)
        trial["observed"]+=len(options)
        trial["localOnly"]=True
        yield "Framed double-height podium",trial

METHODS.append(framed_podium)


def adjacent_lobbies(e,g,parts):
    """Align neighbouring lobby bays to the measured storefront head"""
    ground=g["design"]["ground"]
    glazed=[p for p in ground if p["type"]=="ground.glazing" and p["w"]>=2.2]
    if not glazed:return
    occ=e.footprint(parts)
    options=[]
    for a,t,w,h,area in cv2.connectedComponentsWithStats((e.semantic==3).astype(np.uint8))[2][1:].tolist():
        if not (1.3<w/e.sx<4.2 and .5<h/e.sy<2.8 and area>.5*w*h):continue
        x=a/e.sx
        for anchor in glazed:
            span=max(x-anchor["x"]-anchor["w"],anchor["x"]-x-w/e.sx)
            if not .2<span<3.6:continue
            u=round(e.h-e.sy*anchor["y"])
            top=round(u-e.sy*anchor["h"])
            if abs(top-t)>.3*e.sy or (u-t)/e.sy<2.1:continue
            valid=e.valid[t:u,a:a+w]
            if valid.mean()<.53 or occ[t:u,a:a+w].mean()>.04:continue
            if any(p.get("role")=="opening" and p["x"]<x+w/e.sx and p["x"]+p["w"]>x
                   and p["y"]<anchor["y"]+anchor["h"] and p["y"]+p["h"]>anchor["y"] for p in parts):continue
            field=e.gray[t:u,a:a+w]
            gap=max(1,round(.13*e.sx))
            contrast=cv2.morphologyEx(field,cv2.MORPH_BLACKHAT,np.ones((1,gap*2+1),np.uint8))
            from scipy.signal import find_peaks
            profile=((contrast>13)&valid).sum(0)/valid.sum(0).clip(min=.65*len(valid))
            peaks=find_peaks(profile,height=.24,distance=.40*e.sx)[0]
            if len(peaks)<2 or np.ptp(peaks)<.27*w:continue
            swatch=e.image[t:u,a:a+w][valid]
            key="lobby-"+str(a)
            panel=dict(anchor,x=x,w=w/e.sx,bay=key,cell=key,panes=len(peaks)+1,
                       bars=[float(k/w) for k in peaks],color=tone(np.median(swatch,axis=0)),
                       transoms=[.57])
            options.append(panel)
            break
    for portal in options[:3]:
        for entry in (False,True):
            candidate=deepcopy(g)
            candidate["design"]["ground"].append(dict(portal,type="ground.entry" if entry else "ground.glazing",
                                                   z=-.45 if entry else -.18))
            candidate["observed"]+=1
            candidate["localOnly"]=True
            yield ("Recessed entry" if entry else "Adjacent display"),candidate

METHODS.append(adjacent_lobbies)


def vertical_votes(e,g,parts):
    """Recover missing levels by matching measured neighbours"""
    from collections import defaultdict
    from .completion import overlaps
    groups=defaultdict(list)
    for p in parts:
        if p.get("assembly") and not p["angle"] and p["style"]!="bow":
            groups[p["bay"]].append(p)
    new=deepcopy(g)
    d=new["design"]
    occupied=[p for p in parts if p["role"]=="opening"]
    for bay,group in groups.items():
        if len(group)<3:continue
        station=d["stations"][int(bay)]
        p=group[0]
        period=d["pitch"]*station.get("pitchScale",1.)
        k=e.distance/max(.1,e.distance-p["plane"]-(p["d"] if p["rail"] else 0))
        cx=(e.eye+(station["x"]-e.eye)*k)*e.sx
        half=round(.5*p["w"]*k*e.sx)
        height=float(np.median([q["h"] for q in group]))
        hh=round(.5*height*k*e.sy)
        pitch=period*k*e.sy
        if min(half,hh)<5 or hh*2>.92*pitch or half>2.9*e.sx:continue
        margin=max(2,round(.13*e.sx))
        a,b=round(cx)-half-margin,round(cx)+half+margin
        if a<0 or b>e.w:continue
        h=hh+margin
        donors=[]
        old={}
        for q in group:
            y=q["y"]+.5*q["h"]
            floor=int(q["cell"].split("-")[-1])
            old[floor]=y
            mid=round(e.h-(e.alt+(y-e.alt)*k)*e.sy)
            if mid-h<0 or mid+h>e.h or not e.valid[mid-h:mid+h,a:b].all():continue
            patch=e.gray[mid-h:mid+h,a:b]
            if patch.std()>12:donors.append(patch)
        if len(donors)<2:continue
        first,last=min(old),max(old)
        donors=donors[::max(1,len(donors)//5)][:6]
        candidates=[]
        for j in range(max(0,first-3),min(160,last+4)):
            if j in old:continue
            anchor=min(old,key=lambda z:abs(z-j))
            y0=old[anchor]+(j-anchor)*period
            if y0<1.17*d["pitch"] or y0+height*.5>e.wall["height"]:continue
            at=round(e.h-(e.alt+(y0-e.alt)*k)*e.sy)
            pad=round(pitch*.24)
            t,u=max(0,at-h-pad),min(e.h,at+h+pad)
            if u-t<2*h:continue
            strip=e.gray[t:u,a:b]
            scores=np.array([cv2.matchTemplate(strip,v,cv2.TM_CCOEFF_NORMED)[:,0] for v in donors])
            second=np.sort(scores,axis=0)[-2]
            off=int(np.argmax(second))
            center=t+off+h
            if not e.valid[center-h:center+h,a:b].all():continue
            support=e.target[center-hh:center+hh,a+margin:b-margin].mean()
            if second[off]<.51 or (support<.32 and second[off]<.76):continue
            y=e.alt+((e.h-center)/e.sy-e.alt)/k
            offset=y-d["origin"]-j*period
            if abs(offset)>5.9:continue
            test=dict(p,y=y-.5*height,h=height)
            if any(overlaps(test,q) for q in occupied):continue
            occupied.append(test)
            color=tone(np.median(e.image[center-hh:center+hh,a+margin:b-margin],axis=(0,1)))
            candidates.append((j,offset,color))
        if not candidates:continue
        index=int(bay)
        seq=d["sequence"]
        aid,rid=rules.token(seq,index).split("/")
        low=station["start"]
        high=low+station["count"]-1
        word=[rules.token(g["rhythms"][rid],t) for t in range(station["count"])]
        start=min(low,candidates[0][0])
        end=max(high,candidates[-1][0])
        word=["?"]*(low-start)+word+["?"]*(end-high)
        colors=[None]*(low-start)+station["colors"]+[None]*(end-high)
        missing=set(range(start,end+1))-set(old)
        for j,offset,color in candidates:
            word[j-start]="0"
            colors[j-start]=color
            station.setdefault("offsets",{})[str(j)]=offset
            station.setdefault("heights",{})[str(j)]=height
            missing.discard(j)
        station.update(start=start,count=len(colors),unknown=sorted(j-start for j in missing),colors=colors)
        key="visible"+bay
        new["rhythms"][key]=rules.rhythm(word)
        seq["exceptions"][bay]=aid+"/"+key
        d["rows"]=max(d["rows"],end+1)
        new["observed"]+=len(candidates)
    if new["observed"]>g["observed"]:
        new["localOnly"]=True
        yield "Two independent visual matches",new

METHODS.append(vertical_votes)


def sibling_stacks(e,g,parts):
    """Recover lateral twins by independent storey correspondences"""
    from collections import defaultdict
    from scipy.signal import find_peaks
    donors=defaultdict(list)
    for p in parts:
        if p.get("assembly") and not p["angle"] and not p["rail"]:
            donors[p["bay"]].append(p)
    occupied=e.footprint(parts).astype(np.uint8)
    proposals=[]
    for group in donors.values():
        if len(group)<2:continue
        samples=[]
        for p in group[::max(1,len(group)//7)][:8]:
            k=1-p["plane"]/e.distance
            if k<.6:continue
            u=round((e.eye+(p["x"]+.5*p["w"]-e.eye)/k)*e.sx)
            v=round(e.h-(e.alt+(p["y"]+.5*p["h"]-e.alt)/k)*e.sy)
            w,h=round(.5*p["w"]*e.sx/k),round(.5*p["h"]*e.sy/k)
            m=max(2,round(.14*e.sx))
            if min(w,h)<6 or min(u-w,e.w-u-w,v-h,e.h-v-h)<m:continue
            band=e.gray[v-h-m:v+h+m]
            template=band[:,u-w-m:u+w+m]
            if template.std()<17 or not e.valid[v-h-m:v+h+m,u-w-m:u+w+m].all():continue
            response=cv2.matchTemplate(band,template,cv2.TM_CCOEFF_NORMED)[0]
            for at in find_peaks(response,height=.53,distance=2*w)[0]:
                x=int(at)+w+m
                if abs(x-u)<2*w:continue
                region=np.s_[v-h:v+h,x-w:x+w]
                if not e.valid[region].all() or occupied[region].any():continue
                if e.target[region].mean()<.36 and response[at]<.78:continue
                samples.append((x,v,w,p,region,float(response[at]),k))
        for x,v,w,p,region,score,k in samples:
            peers=[q for q in samples if abs(q[0]-x)<=max(2,.25*w)]
            if len(peers)<2:continue
            proposals.append((sum(q[5] for q in peers),peers))
    new=deepcopy(g)
    for _,peers in sorted(proposals,key=lambda a:-a[0]):
        peers=[q for q in peers if not occupied[q[4]].any()]
        if len(peers)<2:continue
        rows=[(e.eye+(x/e.sx-e.eye)*k,p["y"]+p["h"]*.5,p["w"],p["h"],
               tone(np.median(e.image[region],axis=(0,1)))) for x,v,w,p,region,score,k in peers]
        p=peers[0][3]
        before=new["observed"]
        frame=g["elements"][g["assemblies"][p["assembly"]]["frame"]]
        insert(new,rows,"twin",frame["bars"],frame["transoms"],p["frame"])
        if new["observed"]==before:continue
        new["design"]["stations"][-1]["plane"]=p["plane"]
        for q in peers:occupied[q[4]]=1
    if new["observed"]>g["observed"]:
        yield "Independent lateral correspondences",new

METHODS.append(sibling_stacks)


def slab_bridges(e,g,parts):
    """Bridge terrace gaps with paired top and underside edges"""
    from collections import defaultdict
    from .completion import overlaps
    groups=defaultdict(dict)
    for p in parts:
        if p.get("assembly") and p["rail"] and not p["angle"]:
            groups[p["bay"]][int(p["cell"].split("-")[-1])]=p
    new=deepcopy(g)
    d=new["design"]
    occupied=[p for p in parts if p["role"]=="opening"]
    for bay,known in groups.items():
        s=d["stations"][int(bay)]
        if len(known)<3 or not s["unknown"]:continue
        aid,rid=rules.token(d["sequence"],int(bay)).split("/")
        word=[rules.token(g["rhythms"][rid],t) for t in range(s["count"])]
        changed=False
        for slot in list(s["unknown"]):
            j=slot+s["start"]
            if not min(known)<j<max(known):continue
            i=max(t for t in known if t<j)
            n=min(t for t in known if t>j)
            if n-i>5:continue
            p,q=known[i],known[n]
            if p["assembly"]!=q["assembly"]:continue
            period=(q["y"]-p["y"])/(n-i)
            if not p["h"]<=period<=1.65*p["h"]:continue
            k=1-(p["plane"]+p["d"])/e.distance
            if k<.6:continue
            x=(e.eye+(s["x"]-e.eye)/k)*e.sx
            hw=round(.32*p["w"]*e.sx/k)
            l,r=round(x)-hw,round(x)+hw
            if l<0 or r>e.w or hw<6:continue
            base=p["y"]+(j-i)*period
            y=round(e.h-(e.alt+(base-e.alt)/k)*e.sy)
            pitch=period*e.sy/k
            pad=max(2,round(.06*pitch))
            t,b=y-round(.34*pitch),y+round(.24*pitch)
            if t<pad or b+pad>e.h or y-round(.72*pitch)<0:continue
            if not e.valid[y-round(.72*pitch):b,l:r].all():continue
            strip=e.gray[t-pad:b+pad,l:r].astype(float)
            diff=strip[2*pad:]-strip[:-2*pad]
            best=0
            for gap in range(pad,3*pad+1):
                both=np.minimum(diff[:-gap],-diff[gap:])
                best=max(best,float(np.median(both,axis=1).max()))
            if best<19:continue
            test=dict(p,y=base)
            if any(overlaps(test,a) for a in occupied):continue
            occupied.append(test)
            s["unknown"].remove(slot)
            s["colors"][slot]=tone(np.median(e.image[y-round(.7*pitch):t,l:r],axis=(0,1)))
            s.setdefault("offsets",{})[str(j)]=base+p["h"]/2-d["origin"]-j*d["pitch"]*s.get("pitchScale",1.)
            s.setdefault("heights",{})[str(j)]=p["h"]
            word[slot]="0"
            changed=True
            new["observed"]+=1
        if changed:
            key="bridge"+bay
            new["rhythms"][key]=rules.rhythm(word)
            d["sequence"]["exceptions"][bay]=aid+"/"+key
    if new["observed"]>g["observed"]:
        new["localOnly"]=True
        yield "Slab edges between known terraces",new

METHODS.append(slab_bridges)


def stack_envelopes(e,g,parts):
    """Infer shared head and sill phases across shuttered storeys"""
    from collections import defaultdict
    groups=defaultdict(list)
    for p in parts:
        if p.get("assembly") and not p["angle"] and not p["rail"]:
            groups[p["bay"]].append(p)
    new=deepcopy(g)
    d=new["design"]
    for bay,group in groups.items():
        if len(group)<4:continue
        station=d["stations"][int(bay)]
        k=1-group[0]["plane"]/e.distance
        if k<.6:continue
        pitch=d["pitch"]*station.get("pitchScale",1)*e.sy/k
        if pitch<25:continue
        radius=round(.3*pitch)
        offsets=np.arange(-radius,radius+1)
        votes=[]
        for p in group:
            u=(e.eye+(p["x"]+.5*p["w"]-e.eye)/k)*e.sx
            hw=round(.36*p["w"]*e.sx/k)
            l,r=round(u)-hw,round(u)+hw
            if hw<5 or l<0 or r>e.w:continue
            base=round(e.h-(e.alt+(p["y"]-e.alt)/k)*e.sy)
            head=base-round(p["h"]*e.sy/k)
            if head-radius<2 or base+radius>=e.h-2:continue
            if not e.valid[head-radius-2:base+radius+2,l:r].all():continue
            def signal(ys):
                delta=e.gray[ys+2,l:r].astype(float)-e.gray[ys-2,l:r]
                return np.clip(np.abs(np.median(delta,axis=1)),0,55)
            votes.append((p,signal(head+offsets),signal(base+offsets)))
        if len(votes)<4:continue
        top=np.stack([a for p,a,b in votes])
        bottom=np.stack([b for p,a,b in votes])
        def robust(values):
            return .6*np.median(values,axis=0)+.4*values.mean(0)-15*abs(offsets)/pitch
        scores=robust(top)[:,None]+robust(bottom)[None,:]
        change=offsets[None,:]-offsets[:,None]
        height=np.median([p["h"] for p in group])*e.sy/k+change
        scores[(height<.37*pitch)|(height>.88*pitch)]=-100
        i,j=np.unravel_index(scores.argmax(),scores.shape)
        if scores[i,j]<32 or scores[i,j]<scores[radius,radius]+12:continue
        if min(robust(top)[i],robust(bottom)[j])<10:continue
        for row,(p,a,b) in enumerate(votes):
            if a[i]+b[j]<a[radius]+b[radius]+4:continue
            floor=p["cell"].split("-")[-1]
            h=float(p["h"]+change[i,j]*k/e.sy)
            off=station.get("offsets",{}).get(floor,0)-float(offsets[i]+offsets[j])*.5*k/e.sy
            station.setdefault("offsets",{})[floor]=off
            station.setdefault("heights",{})[floor]=h
    if new!=g:
        new["localOnly"]=True
        yield "Coherent frame envelope",new

METHODS.append(stack_envelopes)


def continuous_piers(e,g,parts):
    """Test coplanar piers against fragmented wall depth"""
    from collections import defaultdict
    strips=g["design"].get("relief",{}).get("strips",[])
    if not strips:return
    groups=defaultdict(list)
    for p in parts:
        if p.get("assembly") and not p["angle"] and not p["rail"]:
            groups[p["bay"]].append(p)
    options=[]
    for bay,group in groups.items():
        if len(group)<3:continue
        p=group[0]
        x,r=p["x"],p["x"]+p["w"]
        inside=[i for i,q in enumerate(strips) if x-.08<q["x"]+.5*q["w"]<r+.08]
        if not inside or min(inside)==0 or max(inside)==len(strips)-1:continue
        if any(strips[i].get("estimated") or strips[i]["w"]>1.3*p["w"] for i in inside):continue
        if any(q.get("assembly") and q["bay"]!=bay and q["x"]<r and q["x"]+q["w"]>x for q in parts):continue
        sides=[strips[min(inside)-1],strips[max(inside)+1]]
        a,b=[s["projection"] for s in sides]
        if abs(a-b)>.1 or any(s.get("estimated") for s in sides):continue
        plane=(a+b)*.5
        if abs(plane-p["plane"])>.6:continue
        if all(abs(strips[i]["projection"]-plane)<.06 for i in inside) and abs(p["plane"]-plane)<.06:continue
        options.append((int(bay),inside,plane))
    if not options:return
    for preserve in (False,True):
        new=deepcopy(g)
        d=new["design"]
        for index,inside,z in options:
            station=d["stations"][index]
            prev=station.get("plane",0.)
            station["plane"]=z
            if preserve:
                # Translate the aperture along its camera ray, preserving
                # both measured jambs even if the supporting plane moves.
                k=(e.distance-z)/max(.1,e.distance-prev)
                station["x"]=e.eye+(station["x"]-e.eye)*k
                aid,rid=rules.token(d["sequence"],index).split("/")
                key="pier"+str(index)
                a=g["assemblies"][aid]
                new["assemblies"][key]=dict(a,width=a["width"]*k)
                d["sequence"]["exceptions"][str(index)]=key+"/"+rid
                for p in groups[str(index)]:
                    floor=p["cell"].split("-")[-1]
                    dy=(k-1)*(p["y"]+.5*p["h"]-e.alt)
                    station.setdefault("offsets",{})[floor]=station.get("offsets",{}).get(floor,0)+dy
                    station.setdefault("heights",{})[floor]=p["h"]*k
            for i in inside:
                q=d["relief"]["strips"][i]
                if q.get("roof"):
                    factor=(e.distance-z)/max(.1,e.distance-q["projection"])
                    q["roof"]["top"]=e.alt+(q["roof"]["top"]-e.alt)*factor
                q.update(projection=z,source="continuous flanking piers",estimated=True)
        new["localOnly"]=True
        yield ("Preserve image rays" if preserve else "Preserve grid")+" on common pier",new

METHODS.append(continuous_piers)


def fascia_tracks(e,period):
    """Trace bright parapet fronts between two shadowed volumes."""
    from scipy.signal import find_peaks
    from scipy.ndimage import uniform_filter1d
    gap=round(.24*period)
    if gap<4 or e.h<2*period:return
    img=e.gray.astype(np.float32)
    vertical=max(3,round(.09*period))
    horizontal=max(3,round(.4*e.sx))
    smooth=uniform_filter1d(img,vertical,axis=0)
    ridge=np.minimum(smooth[gap:-gap]-smooth[2*gap:],smooth[gap:-gap]-smooth[:-2*gap])
    # Cover the full support of both filters before finding local maxima.
    kernel=np.ones((2*(gap+vertical//2)+1,2*(horizontal//2)+1),np.uint8)
    valid=cv2.erode(e.valid.astype(np.uint8),kernel,borderType=cv2.BORDER_CONSTANT,borderValue=0)
    signal=uniform_filter1d(ridge.clip(-35,70),horizontal,axis=1)*valid[gap:-gap]
    levels=[]
    for col in range(0,e.w,max(3,round(.43*e.sx))):
        for y in find_peaks(signal[:,col],distance=.67*period,height=24)[0]:
            line=signal[max(0,y-gap//3):y+gap//3+1].max(0)
            a=b=col
            while a>0 and line[a-1]>14:a-=1
            while b<e.w and line[b]>14:b+=1
            if not 1.65*e.sx<b-a<6.7*e.sx:continue
            if not valid[y+gap,a:b].all():continue
            levels.append((int(y)+gap,a,b,float(signal[y,col])))
    used=[]
    for t,l,r,score in sorted(levels,key=lambda v:-v[-1]):
        if any(abs(t-y)<.42*period and min(r,b)>max(l,a) for y,a,b in used):continue
        matched={}
        for y,a,b,s in levels:
            if min(b,r)-max(l,a)<.63*max(b-a,r-l):continue
            j=round((y-t)/period)
            if abs(y-t-j*period)>.17*period:continue
            if j not in matched or matched[j][-1]<s:matched[j]=(y,a,b,s)
        if len(matched)<3 or not any(j+1 in matched for j in matched):continue
        run=sorted((y,a,b) for y,a,b,s in matched.values())
        if any(abs(v-y)<.42*period and min(q,b)>max(u,a) for y,a,b in used for v,u,q in run):continue
        used.extend(run)
        yield run


def panel_loggias(e,g,parts):
    """Compare local solid parapets against fragmented glazing"""
    period=g["design"]["pitch"]*e.sy
    for run in fascia_tracks(e,period):
        l,r=np.median([v[1:] for v in run],axis=0)
        x=float((l+r)*.5/e.sx)
        w=float((r-l)/e.sx)
        detail=g["design"].get("relief",{})
        plane=next((q["projection"] for q in detail.get("strips",[]) if q["x"]<=x<q["x"]+q["w"]),0)
        k=1-(plane+.18)/e.distance
        if not .65<k<1.4:continue
        height=.84*period*k/e.sy
        rows=[]
        shades=[]
        for y,a,b in run:
            t=round(y-.6*period)
            if t<0 or not e.valid[t:y,a:b].all():continue
            base=e.alt+((e.h-y)/e.sy-e.alt)*k-.43
            if base<.6 or base+height>e.wall["height"]:continue
            rows.append((e.eye+(x-e.eye)*k,base+.5*height,w*k,height,
                         tone(np.median(e.image[t:round(y-.2*period),a:b],axis=(0,1)))))
            shades.append(np.median(e.image[y-1:y+2,a:b],axis=(0,1)))
        if len(rows)<3:continue
        new=deepcopy(g)
        d=new["design"]
        idx=len(d["stations"])
        insert(new,rows,"loggia",bars=[.5])
        if len(d["stations"])==idx:continue
        key,guard="loggia"+str(idx),"lip"+str(idx)
        new["elements"][guard]=dict(kind="guard",height=.94,style="panel",thickness=.06,
                                     color=tone(np.median(shades,axis=0)))
        new["assemblies"][key].update(kind="balcony",recess=1.1,depth=.18,guard=guard)
        d["topology"]["exceptions"][str(idx)]="B"
        d["stations"][idx]["plane"]=plane
        for p in parts:
            if not p.get("assembly"):continue
            if abs(p["x"]+.5*p["w"]-rows[0][0])>.5*w*k:continue
            if min(abs(p["y"]+.5*p["h"]-u) for _,u,_,_,_ in rows)>.48*height:continue
            station=d["stations"][int(p["bay"])]
            slot=int(p["cell"].split("-")[-1])-station["start"]
            if slot not in station["unknown"]:
                station["unknown"].append(slot)
                new["observed"]-=1
        yield "Independent panel-fronted loggia",new

def supported_loggias(e,g,parts):
    """Distinguish soffits from opaque window aprons"""
    period=g["design"]["pitch"]*e.sy
    for name,new in panel_loggias(e,g,parts):
        d=new["design"]
        idx=len(d["stations"])-1
        station=d["stations"][idx]
        key="loggia"+str(idx)
        a=new["assemblies"][key]
        displaced=[p for p in parts if p.get("assembly") and
                   int(p["cell"].split("-")[-1])-d["stations"][int(p["bay"])]["start"]
                   in d["stations"][int(p["bay"])]["unknown"]]
        # Existing curved fronts and independent neighbouring jambs have
        # their own support. A bright strip alone cannot erase either.
        if any(p["angle"] or p["style"]=="bow" for p in displaced):continue
        if len(set(p["bay"] for p in displaced))>1:continue
        k=1-(station["plane"]+a["depth"])/e.distance
        x=round((e.eye+(station["x"]-e.eye)/k)*e.sx)
        hw=round(.36*a["width"]*e.sx/k)
        l,r=x-hw,x+hw
        if hw<4 or l<0 or r>e.w:continue
        votes=[]
        for j,h in station["heights"].items():
            base=d["origin"]+int(j)*d["pitch"]+station["offsets"][j]-.5*h
            y=round(e.h-(e.alt+(base+.43-e.alt)/k)*e.sy)
            t,b=y+round(.18*period),y+round(.36*period)
            if b>e.h or y<2 or not e.valid[y-2:b,l:r].all():continue
            under=e.gray[t:b,l:r].astype(float)
            # A projecting floor has a broad, relatively smooth underside.
            # Shutters often show a thin sill then the next window mullions.
            shadow=(e.gray[y-1:y+2,l:r].mean(0)-under.mean(0)>14).mean()
            smooth=np.abs(np.diff(under,axis=1)).mean()
            votes.append(shadow>.7 and smooth<10)
        if displaced and not any(p["rail"] for p in displaced):
            if sum(votes)<max(2,.5*len(votes)):continue
        yield "Supported recessed terrace",new
        if not displaced or any(p["rail"] for p in displaced):continue
        # Compare a subdivided, shallow frame on exactly the same rays.
        flat=deepcopy(new)
        fd=flat["design"]
        fd["stations"][idx]["plane"]+=a["depth"]
        fd["topology"]["exceptions"][str(idx)]="W"
        flat["assemblies"][key].update(kind="window",guard=None,recess=.14,depth=.08)
        flat["elements"][key].update(transoms=[.66],bars=displaced[0]["bars"])
        flat["elements"].pop(a["guard"])
        yield "Glazed frame with lower division",flat

def sill_or_terrace(e,g,parts):
    """Distinguish a sill shadow from a deep soffit"""
    period=g["design"]["pitch"]*e.sy
    for name,new in supported_loggias(e,g,parts):
        if name.startswith("Glazed"):
            yield name,new
            continue
        d=new["design"]
        idx=len(d["stations"])-1
        station=d["stations"][idx]
        a=new["assemblies"]["loggia"+str(idx)]
        displaced=[p for p in parts if p.get("assembly") and
                   int(p["cell"].split("-")[-1])-d["stations"][int(p["bay"])]["start"]
                   in d["stations"][int(p["bay"])]["unknown"]]
        if len(displaced)<2 or any(p["rail"] for p in displaced):
            yield name,new
            continue
        k=1-(station["plane"]+a["depth"])/e.distance
        x=round((e.eye+(station["x"]-e.eye)/k)*e.sx)
        hw=round(.36*a["width"]*e.sx/k)
        l,r=x-hw,x+hw
        votes=[]
        for j,h in station["heights"].items():
            base=d["origin"]+int(j)*d["pitch"]+station["offsets"][j]-.5*h
            y=round(e.h-(e.alt+(base+.43-e.alt)/k)*e.sy)
            b=y+round(.45*period)
            if b>e.h or y<2 or not e.valid[y:b,l:r].all():continue
            votes.append(cv2.resize(e.gray[y:b,l:r],(12,10),interpolation=cv2.INTER_AREA).mean(1))
        if len(votes)<2:
            yield name,new
            continue
        profile=np.median(votes,axis=0)
        low=int(profile[2:7].argmin())+2
        recovery=profile[low+1:].max()-profile[low]
        if recovery<20 or recovery<.36*(profile[0]-profile[low]):
            yield name,new
            continue
        # A narrow dark seam that immediately brightens again supports a
        # shallow sill under the existing frame, not a metre of recess.
        draft=deepcopy(g)
        relief=draft["design"].get("relief")
        if not relief:continue
        details=relief.setdefault("details",[])
        for p in displaced:
            if p["y"]<.14:continue
            if any(q["kind"]=="course" and abs(q["y"]-p["y"])<.2 and
                   q["x"]<p["x"]+p["w"] and q["x"]+q["w"]>p["x"] for q in details):continue
            details.append(dict(kind="course",x=p["x"]-.05,w=p["w"]+.1,
                y=p["y"]-.12,h=.12,z=p["plane"],d=.15,estimated=True,
                color=new["elements"][a["guard"]]["color"]))
        if draft!=g:
            draft["localOnly"]=True
            yield "Projecting sill under existing frame",draft

def visible_facets(e,g,parts):
    """Check aperture and fascia ownership at both depths"""
    for name,new in sill_or_terrace(e,g,parts):
        if len(new["design"]["stations"])==len(g["design"]["stations"]):
            yield name,new
            continue
        d=new["design"]
        s=d["stations"][-1]
        a=new["assemblies"]["loggia"+str(len(d["stations"])-1)]
        def clear(z,y0,y1):
            k=1-z/e.distance
            if k<=0:return False
            mid=(e.eye+(s["x"]-e.eye)/k)*e.sx
            hw=.5*a["width"]*e.sx/k
            l,r=round(mid-hw),round(mid+hw)
            t,b=[round(e.h-(e.alt+(y-e.alt)/k)*e.sy) for y in (y1,y0)]
            return 0<=l<r<=e.w and 0<=t<b<=e.h and e.valid[t:b,l:r].mean()>.95
        seen=True
        for j,h in s["heights"].items():
            y=d["origin"]+int(j)*d["pitch"]+s["offsets"][j]-.5*h
            if not clear(s["plane"]-a["recess"],y,y+h):
                seen=False
                break
            if a["guard"] and not clear(s["plane"]+a["depth"],y,y+.94):
                seen=False
                break
        if seen:yield name,new

METHODS.append(visible_facets)


def return_joints(e,g,parts):
    """Expose blocked returns at the actual rear plane"""
    relief=g["design"].get("relief",{})
    for wall in relief.get("details",[]):
        if wall["kind"]!="return" or not wall.get("returnFacing"):continue
        x=wall["x"]+.5*wall["w"]
        sign=1 if e.eye>x else -1
        back=wall["z"]
        front=back+wall["d"]
        if e.distance<=front+.5:continue
        new=deepcopy(g)
        r=new["design"]["relief"]
        strips=r["strips"]
        near=next((q for q in strips if q["x"]<=x-sign*.05<q["x"]+q["w"]),None)
        if not near or abs(near["projection"]-front)>.2:continue
        top=near.get("roof",{}).get("top",e.wall["height"])
        # A thin surface fitted at an intermediate depth can cover the
        # transverse courses between the two measured planes.
        edge=x
        for q in sorted(strips,key=lambda q:sign*q["x"]):
            a=q["x"]
            b=a+q["w"]
            if abs((a if sign>0 else b)-edge)>.04:continue
            if not back+.08<q["projection"]<front-.08 or q.get("estimated"):break
            if any(p.get("assembly") and a<=p["x"]+.5*p["w"]<b for p in parts):break
            if q.get("roof",{}).get("cover"):break
            before=q["projection"]
            q.update(projection=back,estimated=True,source="rear return joint")
            if q.get("roof"):
                q["roof"]["top"]=e.alt+(q["roof"]["top"]-e.alt)*(e.distance-back)/(e.distance-before)
            for piece in r["details"]:
                if piece.get("returnFacing") or piece["kind"]!="course":continue
                if a<=piece["x"]+.5*piece["w"]<b:piece["z"]=back
            edge=b if sign>0 else a
        for piece in r["details"]:
            if piece["kind"]=="return" and abs(piece["x"]+.5*piece["w"]-x)<.05:
                piece["h"]=min(piece["h"],top-piece["y"])
        if new!=g:
            new["localOnly"]=True
            yield "Joined rear plane and clipped return",new

METHODS.append(return_joints)


def transverse_slabs(e,g,parts):
    """Measure balcony depth from converging side edges"""
    from collections import defaultdict
    groups=defaultdict(list)
    for p in parts:
        if p.get("assembly") and p["rail"] and not p["angle"] and p["style"]!="bow":
            groups[p["bay"]].append(p)
    if not any(len(v)>=3 for v in groups.values()):return
    lines=cv2.createLineSegmentDetector(0).detect(e.gray)[0]
    if lines is None:return
    eye=e.eye*e.sx
    horizon=e.h-e.alt*e.sy
    tracks=[]
    for x,y,u,v in lines.reshape(-1,4).tolist():
        if abs(x-eye)>abs(u-eye):x,y,u,v=u,v,x,y
        if abs(x-u)<max(9,.42*e.sx) or abs(v-y)<5 or (x-eye)*(u-eye)<=0:continue
        slope=(v-horizon)/(u-eye)
        if abs((y-v)-slope*(x-u))>max(3,.13*abs(y-v)):continue
        xx=np.rint(np.linspace(x,u,15)).astype(int)
        yy=np.rint(np.linspace(y,v,15)).astype(int)
        if min(xx.min(),yy.min(),e.w-1-xx.max(),e.h-1-yy.max())<2:continue
        if not (e.valid[yy-2,xx]&e.valid[yy+2,xx]).all():continue
        tracks.append((u,v,abs((u-x)/(u-eye))))
    for bay,group in groups.items():
        if len(group)<3:continue
        p=group[0]
        plane=p["plane"]
        k=1-(plane+p["d"])/e.distance
        if k<.6:continue
        side=p["x"]+(p["w"] if p["x"]<e.eye else 0)
        edge=(e.eye+(side-e.eye)/k)*e.sx
        depth=[]
        for q in group:
            y=e.h-(e.alt+(q["y"]-e.alt)/k)*e.sy
            pitch=g["design"]["pitch"]*e.sy/k
            spans=[s*(e.distance-plane) for u,v,s in tracks if abs(u-edge)<.52*e.sx
                   and abs(v-y)<.24*pitch and .48<s*(e.distance-plane)<3.2]
            if spans:depth.append(max(spans))
        if len(depth)<3:continue
        z=float(np.median(depth))
        if sum(abs(u-z)<.25*z for u in depth)<max(3,.65*len(depth)) or z<=p["d"]+.18:continue
        # The observed front is unchanged. Back-project its corners onto
        # the measured plane, and let the camera judge the side faces.
        scale=(e.distance-plane-z)/(e.distance-plane-p["d"])
        if scale<.65:continue
        candidate=deepcopy(g)
        d=candidate["design"]
        s=d["stations"][int(bay)]
        s["x"]=e.eye+(s["x"]-e.eye)*scale
        aid,rid=rules.token(d["sequence"],int(bay)).split("/")
        key="side"+bay
        candidate["assemblies"][key]=dict(g["assemblies"][aid],width=p["w"]*scale,depth=z)
        d["sequence"]["exceptions"][bay]=key+"/"+rid
        for q in group:
            j=q["cell"].split("-")[-1]
            off=s.setdefault("offsets",{})
            off[j]=off.get(j,0)+(q["y"]+.5*q["h"]-e.alt)*(scale-1)
            s.setdefault("heights",{})[j]=q["h"]*scale
        candidate["localOnly"]=True
        yield "Slab depth from side vanishing lines",candidate


def side_witness(e,old,new):
    """Test extra slab silhouette against parallel controls, per floor."""
    prior={p["cell"]:p for p in old if p.get("assembly")}
    votes=[]
    for p in new:
        if p.get("assembly")!="side"+p.get("bay","") or p["cell"] not in prior:continue
        prev=prior[p["cell"]]
        if p["d"]<=prev["d"]:continue
        side=p["x"]+(p["w"] if p["x"]<e.eye else 0)
        factors=e.distance/(e.distance-p["plane"]-np.linspace(.025,p["d"]-prev["d"],17))
        x=np.rint((e.eye+(side-e.eye)*factors)*e.sx).astype(int)
        if x.min()<1 or x.max()>=e.w-1 or np.ptp(x)<6:continue
        signals=[]
        for world in (p["y"]-.2,p["y"]+.06,p["y"]+.06+p["railHeight"]):
            center=e.h-(e.alt+(world-e.alt)*factors)*e.sy
            # A continuous edge must be stronger than offsets on either side.
            delta=max(4,round(.31*e.sy))
            ys=np.rint(center+np.arange(-delta,delta+1)[:,None]).astype(int)
            if ys.min()<2 or ys.max()>=e.h-2 or not e.valid[ys,x].all():continue
            slope=e.gray[ys+2,x].astype(float)-e.gray[ys-2,x]
            support=abs(np.median(slope,axis=1))
            signal=support[delta-2:delta+3].max()-np.median(support)
            signals.append(float(signal))
        if signals:votes.append(max(signals))
    if len(votes)<3 or sum(v>12 for v in votes)<.5*len(votes):return 0.
    return float(np.clip(np.median(votes)/35,0,1))


def witnessed_slabs(e,g,parts):
    """Score projected side edges separately from frontal overlap"""
    yield from transverse_slabs(e,g,parts)

METHODS.append(witnessed_slabs)


def corner_evidence(e,p):
    """Check that the slab turns a corner on the same scanline."""
    front=p["plane"]+p["d"]
    if front>e.distance*.55:return 0.
    k=e.distance/(e.distance-front)
    side=p["x"]+(p["w"] if p["x"]<e.eye else 0)
    x=e.eye+(side-e.eye)*k
    outer=p["x"]+p["w"]+p["x"]-side
    back=e.eye+(side-e.eye)*e.distance/(e.distance-p["plane"])
    if abs(back-x)*e.sx<7:return 0.
    u=np.linspace(.09,.89,18)
    xx=np.stack((x+(e.eye+(outer-e.eye)*k-x)*u,x+(back-x)*u))
    xx=np.rint(xx*e.sx).astype(int)
    if xx.min()<1 or xx.max()>=e.w-1:return 0.
    factor=np.stack((np.full_like(u,k),k+(e.distance/(e.distance-p["plane"])-k)*u))
    def score(world):
        mid=e.h-(e.alt+(world-e.alt)*factor)*e.sy
        yy=np.rint(mid).astype(int)
        if yy.min()<2 or yy.max()>=e.h-2:return 0.
        if not (e.valid[yy-2,xx]&e.valid[yy+2,xx]).all():return 0.
        delta=e.gray[yy-2,xx].astype(float)-e.gray[yy+2,xx]
        return abs(np.median(delta,axis=1)).min()
    return float(max(score(p["y"]-.2),score(p["y"]+.06),score(p["y"]+.06+p["railHeight"])))


def folded_extensions(e,g,parts):
    """Continue missing slabs with two connected projected edges"""
    from .completion import overlaps
    from collections import defaultdict
    groups=defaultdict(dict)
    for p in parts:
        if p.get("assembly") and p["rail"] and p["style"]!="bow" and p["d"]>.65 and not p["angle"]:
            groups[p["bay"]][int(p["cell"].split("-")[-1])]=p
    for bay,known in groups.items():
        if len(known)<3:continue
        floors=sorted(known)
        first,last=floors[0],floors[-1]
        step=(known[last]["y"]-known[first]["y"])/(last-first)
        p=known[first]
        if not 2.2<step<4.8 or step<p["h"]:continue
        k=e.distance/max(.1,e.distance-p["plane"]-p["d"])
        l=round((e.eye+(p["x"]-e.eye)*k)*e.sx)
        r=round((e.eye+(p["x"]+p["w"]-e.eye)*k)*e.sx)
        if l<0 or r>e.w or r-l<14:continue
        occupied=[p for p in parts if p["role"]=="opening"]
        extra={}
        for j in range(max(0,first-5),last):
            if j in known:continue
            base=known[first]["y"]+(j-first)*step
            if j>first:
                a=max(t for t in floors if t<j)
                b=min(t for t in floors if t>j)
                base=known[a]["y"]+(j-a)*(known[b]["y"]-known[a]["y"])/(b-a)
            best=0
            for shift in range(-round(.2*step*e.sy),round(.2*step*e.sy)+1):
                y=base+shift/e.sy
                if y<step:continue
                q=dict(p,y=y)
                if any(overlaps(q,a) for a in occupied):continue
                value=corner_evidence(e,q)
                if value<18 or value<=best:continue
                t,u=[round(e.h-(e.alt+(v-e.alt)*k)*e.sy) for v in (y+p["h"],y)]
                if t<0 or u>e.h or e.valid[t:u,l:r].mean()<.95:continue
                best=value
                extra[j]=(q,tone(np.median(e.image[t:u,l:r],axis=(0,1))))
            if j in extra:occupied.append(extra[j][0])
        if not extra:continue
        new=deepcopy(g)
        d=new["design"]
        s=d["stations"][int(bay)]
        aid,rid=rules.token(d["sequence"],int(bay)).split("/")
        low=min(s["start"],min(extra))
        high=s["start"]+s["count"]
        colors=[None]*(s["start"]-low)+s["colors"]
        word=["?"]*(s["start"]-low)+[rules.token(g["rhythms"][rid],t) for t in range(s["count"])]
        for j,(q,color) in extra.items():
            colors[j-low]=color
            word[j-low]="0"
            s.setdefault("offsets",{})[str(j)]=q["y"]+.5*q["h"]-d["origin"]-j*d["pitch"]*s.get("pitchScale",1.)
            s.setdefault("heights",{})[str(j)]=q["h"]
        s.update(start=low,count=len(word),colors=colors,unknown=[j-low for j in range(low,high) if j not in known and j not in extra])
        key="fold"+bay
        new["rhythms"][key]=rules.rhythm(word)
        d["sequence"]["exceptions"][bay]=aid+"/"+key
        new["observed"]+=len(extra)
        new["localOnly"]=True
        yield "Two-edge terrace continuation",new

METHODS.append(folded_extensions)


def collision_areas(parts):
    """Treat stable bay and storey pairs as identities across insertions."""
    cells=[p for p in parts if p.get("assembly")]
    clashes={}
    for i,j in registration.collisions(parts):
        a,b=cells[i],cells[j]
        key=tuple(sorted((a["cell"],b["cell"])))
        def span(axis,size):
            return min(a[axis]+a[size],b[axis]+b[size])-max(a[axis],b[axis])
        clashes[key]=span("x","w")*span("y","h")
    return clashes


def stable_insertions(e,g,parts):
    """Retest extensions with persistent storey identities"""
    baseline=collision_areas(parts)
    if not baseline:return
    for generator in (folded_extensions,vertical_votes,slab_bridges):
        for name,candidate in generator(e,g,parts):
            try:mesh=rules.synthesize(candidate,e.geo)["parts"]
            except ValueError:continue
            if not registration.collisions(mesh)-registration.collisions(parts):continue
            yield name+" with persistent cells",candidate

METHODS.append(stable_insertions)


def storey_clearance(e,g,parts):
    """Separate intersecting storeys around a shared slab"""
    cells={q["cell"]:q for q in parts if q.get("assembly")}
    pairs=[]
    for a,b in sorted(collision_areas(parts)):
        lower,upper=sorted((cells[a],cells[b]),key=lambda p:p["y"])
        if lower["bay"]!=upper["bay"] or lower["angle"] or upper["angle"]:continue
        gap=.22 if upper["rail"] else .10
        cut=lower["y"]+lower["h"]+gap-upper["y"]
        if cut>.36*min(lower["h"],upper["h"]):continue
        pairs.append((lower,upper,cut))
    if not pairs:return
    for mode,fraction in (("Retain slab levels",1.),("Equal reveal",.5),("Retain heads",0.)):
        new=deepcopy(g)
        for lower,upper,cut in pairs:
            s=new["design"]["stations"][int(lower["bay"])]
            for p,trim,direction in ((lower,cut*fraction,-1),(upper,cut*(1-fraction),1)):
                j=p["cell"].split("-")[-1]
                heights=s.setdefault("heights",{})
                offsets=s.setdefault("offsets",{})
                heights[j]=heights.get(j,p["h"])-trim
                offsets[j]=offsets.get(j,0)+direction*trim*.5
        new["localOnly"]=True
        yield mode,new

METHODS.append(storey_clearance)


def coordinated_reveals(e,g,parts):
    """Solve shared jambs and offset storeys across competing bays"""
    from scipy.optimize import linprog
    from collections import Counter
    cells={q["cell"]:q for q in parts if q.get("assembly")}
    frequency=Counter(q["bay"] for q in cells.values())
    constraints=[]
    limits={}
    for pair in sorted(collision_areas(parts)):
        a,b=map(cells.get,pair)
        if a["bay"]==b["bay"] or a["angle"] or b["angle"]:continue
        if abs(a["plane"]-b["plane"])>.3:continue
        options=[]
        for axis,size in (("x","w"),("y","h")):
            l,r=sorted((a,b),key=lambda p:p[axis])
            cut=l[axis]+l[size]-r[axis]+(.20 if axis=="y" and r["rail"] else .08)
            if cut>.32*min(a[size],b[size]):continue
            options.append((cut/min(a[size],b[size]),axis,l,r,cut))
        if not options:continue
        _,axis,l,r,cut=min(options,key=lambda o:o[0])
        if axis=="x":
            keys=[(l["bay"],"right"),(r["bay"],"left")]
            size="w"
        else:
            keys=[(l["cell"],"top"),(r["cell"],"bottom")]
            size="h"
        for key,p in zip(keys,(l,r)):
            limits[key]=min(.26*p[size],max(0.,(p[size]-.23)/2))
        constraints.append((keys,cut))
    if not constraints:return
    # Minimise the total removed frontage. Costs on shared jambs include
    # every floor that would be narrowed by changing the assembly.
    keys=list(limits)
    matrix=np.zeros((len(constraints),len(keys)))
    for i,(pair,_) in enumerate(constraints):
        for key in pair:matrix[i,keys.index(key)]=-1.
    for balanced in (True,False):
        bounds=[(0,limits[key]) for key in keys]
        if balanced:
            for pair,cut in constraints:
                for key in pair:
                    j=keys.index(key)
                    bounds[j]=(max(bounds[j][0],min(cut/2,limits[key])),limits[key])
        cost=[frequency.get(name,1) for name,_ in keys]
        fit=linprog(cost,A_ub=matrix,b_ub=[-c for pair,c in constraints],bounds=bounds,method="highs")
        if not fit.success:continue
        trims=dict(zip(keys,map(float,fit.x)))
        new=deepcopy(g)
        d=new["design"]
        for bay in frequency:
            l,r=trims.get((bay,"left"),0),trims.get((bay,"right"),0)
            if not l+r:continue
            idx=int(bay)
            s=d["stations"][idx]
            s["x"]+=(l-r)*.5
            aid,rid=rules.token(d["sequence"],idx).split("/")
            key="reveal"+bay
            a=g["assemblies"][aid]
            new["assemblies"][key]=dict(a,width=a["width"]-l-r)
            d["sequence"]["exceptions"][bay]=key+"/"+rid
        for cell,p in cells.items():
            t,b=trims.get((cell,"top"),0),trims.get((cell,"bottom"),0)
            if not t+b:continue
            j=cell.split("-")[-1]
            s=d["stations"][int(p["bay"])]
            off=s.setdefault("offsets",{})
            off[j]=off.get(j,0)+(b-t)*.5
            s.setdefault("heights",{})[j]=p["h"]-t-b
        new["localOnly"]=True
        yield ("Balanced" if balanced else "Minimum loss")+" disjoint apertures",new

METHODS.append(coordinated_reveals)


def skipped_storeys(e,g,parts):
    """Split double-height gaps using neighbouring window rows"""
    from collections import defaultdict
    from .completion import overlaps
    groups=defaultdict(list)
    for p in parts:
        if p.get("assembly") and not p["angle"] and not p["rail"]:
            groups[p["bay"]].append(p)
    for bay,group in groups.items():
        if len(group)<4:continue
        station=g["design"]["stations"][int(bay)]
        if len(group)!=station["count"] or station["unknown"]:continue
        group.sort(key=lambda p:p["y"])
        def center(q):return q["y"]+.5*q["h"]
        diffs=np.diff([center(q) for q in group])
        step=float(np.median(diffs))
        if not 2.15<step<4.6 or sum(abs(diffs-step)<.16*step)<2:continue
        p=group[0]
        k=1-p["plane"]/e.distance
        if k<.6:continue
        x=round((e.eye+(station["x"]-e.eye)/k)*e.sx)
        hw=round(.5*p["w"]*e.sx/k)
        hh=round(.5*p["h"]*e.sy/k)
        l,r=x-hw,x+hw
        if min(hw,hh)<6 or l<4 or r+4>=e.w:continue
        extras=[]
        for i,gap in enumerate(diffs):
            if abs(gap-2*step)>.22*step:continue
            y0=center(group[i])+gap*.5
            friends=[q for key,other in groups.items() if key!=bay for q in other
                     if abs(center(q)-y0)<.14*step and abs(q["plane"]-p["plane"])<.28
                     and abs(q["x"]-p["x"])<3*step and .63<q["h"]/p["h"]<1.6]
            if not friends:continue
            y=float(np.median([center(q) for q in friends]+[y0]))
            v=round(e.h-(e.alt+(y-e.alt)/k)*e.sy)
            t,b=v-hh,v+hh
            if t<4 or b+4>=e.h or not e.valid[t-4:b+4,l-4:r+4].all():continue
            crop=e.gray[t-4:b+4,l-4:r+4].astype(float)
            def edges(c):
                grad=np.abs(c[6:-6,3:]-c[6:-6,:-3]).mean(0)
                return (grad[:6].max(),grad[-6:].max())
            strength=sorted(edges(crop)+edges(crop.T))
            if strength[1]<10 or (strength[2]<21 and e.target[t:b,l:r].mean()<.25):continue
            q=dict(p,y=y-.5*p["h"],color=tone(np.median(e.image[t:b,l:r],axis=(0,1))))
            if any(overlaps(q,a) for a in parts if a["role"]=="opening"):continue
            extras.append(q)
        if not extras:continue
        # The old integer cells can be consecutive despite a missing floor.
        # Reindex locally while keeping every original world-space position.
        cells=sorted(group+extras,key=center)
        new=deepcopy(g)
        d=new["design"]
        s=d["stations"][int(bay)]
        period=(center(cells[-1])-center(cells[0]))/(len(cells)-1)
        if not .5<=period/d["pitch"]<=1.5:continue
        start=max(0,round((center(cells[0])-d["origin"])/period))
        s.update(start=start,count=len(cells),colors=[q["color"] for q in cells],
                 pitchScale=period/d["pitch"],heights={},offsets={})
        for j,q in enumerate(cells,start):
            s["heights"][str(j)]=q["h"]
            s["offsets"][str(j)]=center(q)-d["origin"]-j*period
        aid=rules.token(d["sequence"],int(bay)).split("/")[0]
        key="split"+bay
        new["rhythms"][key]=rules.rhythm(["0"]*len(cells))
        d["sequence"]["exceptions"][bay]=aid+"/"+key
        d["rows"]=max(d["rows"],start+len(cells))
        new["observed"]+=len(extras)
        new["localOnly"]=True
        yield "Reindexed window row",new

METHODS.append(skipped_storeys)


def paired_windows(e,g,parts):
    """Align neighbouring twin windows across shutters and gaps"""
    from .completion import overlaps
    from collections import defaultdict
    groups=defaultdict(list)
    for p in parts:
        if p.get("assembly") and not p["angle"] and not p["rail"] and p["w"]<2.8:
            groups[p["bay"]].append(p)
    def center(p):return p["y"]+.5*p["h"]
    new=deepcopy(g)
    d=new["design"]
    occupied=[q for q in parts if q["role"]=="opening"]
    for bay,group in groups.items():
        if len(group)<3:continue
        p=group[0]
        if len(group)!=sum(q.get("bay")==bay for q in parts):continue
        s=d["stations"][int(bay)]
        if len(group)+len(s["unknown"])!=s["count"]:continue
        peers=[]
        for key,other in groups.items():
            if key==bay:continue
            q=other[0]
            if abs(q["plane"]-p["plane"])>.12 or not .72<p["w"]/q["w"]<1.38:continue
            gap=abs(s["x"]-d["stations"][int(key)]["x"])-.5*(p["w"]+q["w"])
            if not .02<gap<1.5:continue
            matches=sum(min(abs(center(a)-center(b)) for b in other)<.32 for a in group)
            if matches>=max(3,len(group)*.58):peers.append((matches,key))
        if not peers:continue
        other=groups[max(peers)[1]]
        added=[]
        k=1-p["plane"]/e.distance
        if k<.6:continue
        x=round((e.eye+(s["x"]-e.eye)/k)*e.sx)
        w=round(.5*p["w"]*e.sx/k)
        h=round(.5*p["h"]*e.sy/k)
        if min(w,h)<6 or x-w<4 or x+w>=e.w-4:continue
        for donor in other:
            y=center(donor)
            q=dict(p,y=y-.5*p["h"])
            if q["y"]<1.5 or any(overlaps(q,a) for a in occupied+added):continue
            v=round(e.h-(e.alt+(y-e.alt)/k)*e.sy)
            t,b,l,r=v-h,v+h,x-w,x+w
            if t<4 or b+4>=e.h or not e.valid[t-4:b+4,l-4:r+4].all():continue
            # The neighbouring opening may be shuttered. Verify its outline
            # on all sides independently of its interior colour.
            crop=e.gray[t-4:b+4,l-4:r+4].astype(float)
            def outline(c):
                grad=np.abs(np.median(c[6:-6,4:]-c[6:-6,:-4],axis=0))
                return grad[:6].max(),grad[-6:].max()
            scores=sorted(outline(crop)+outline(crop.T))
            if scores[1]<11 or (scores[0]<8 and e.target[t:b,l:r].mean()<.22):continue
            q["color"]=tone(np.median(e.image[t:b,l:r],axis=(0,1)))
            added.append(q)
        if not added:continue
        cells=sorted(group+added,key=center)
        period=(center(cells[-1])-center(cells[0]))/(len(cells)-1)
        if not .5<period/d["pitch"]<1.5:continue
        start=max(0,round((center(cells[0])-d["origin"])/period))
        offsets={str(j):center(q)-d["origin"]-j*period for j,q in enumerate(cells,start)}
        if max(map(abs,offsets.values()))>5.9:continue
        s.update(start=start,count=len(cells),colors=[q["color"] for q in cells],unknown=[],
                 pitchScale=period/d["pitch"],heights={str(j):q["h"] for j,q in enumerate(cells,start)},offsets=offsets)
        aid=rules.token(d["sequence"],int(bay)).split("/")[0]
        key="pair"+bay
        new["rhythms"][key]=rules.rhythm(["0"]*len(cells))
        d["sequence"]["exceptions"][bay]=aid+"/"+key
        d["rows"]=max(d["rows"],start+len(cells))
        new["observed"]+=len(added)
        occupied.extend(added)
    if new["observed"]>g["observed"]:
        new["localOnly"]=True
        yield "Paired stack with witnessed borders",new

METHODS.append(paired_windows)


def sign_faces(e):
    """Find compact lettering enclosed by a chromatic sign board."""
    hsv=cv2.cvtColor(e.image,cv2.COLOR_BGR2HSV)
    color=(hsv[:,:,1]>108)&(hsv[:,:,2]>83)&e.valid
    if color.sum()<.8*e.sx*e.sy:return
    binary=cv2.morphologyEx(color.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
    for contour in cv2.findContours(binary,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0]:
        x,y,w,h=cv2.boundingRect(contour)
        if w<1.6*e.sx or h<.42*e.sy or w<1.35*h:continue
        hull=cv2.convexHull(contour)
        area=cv2.contourArea(hull)
        if area<.49*w*h or cv2.contourArea(contour)<.55*area:continue
        local=np.zeros((h,w),np.uint8)
        cv2.fillConvexPoly(local,hull-(x,y),1)
        roi=np.s_[y:y+h,x:x+w]
        ink=color[roi]&(local>0)
        if ink.sum()<.45*area:continue
        white=(hsv[roi][:,:,1]<92)&(e.gray[roi]>np.median(e.gray[roi][ink])+49)&(local>0)&e.valid[roi]
        letters=[]
        for a,b,u,v,size in cv2.connectedComponentsWithStats(white.astype(np.uint8))[2][1:]:
            if min(a,b,w-a-u,h-b-v)<1 or not .1*h<v<.85*h or not .024*w<u<.46*w:continue
            if .11<size/(u*v)<.86 and .003*area<size<.15*area:letters.append((a,b,u,v))
        if len(letters)<3:continue
        if np.ptp([a for a,b,u,v in letters])<.31*w:continue
        face=np.zeros_like(e.gray)
        cv2.fillConvexPoly(face,hull,1)
        yield face.astype(bool)&e.valid


def sign_conflicts(e,g,parts,detector=sign_faces):
    """Compare sign lettering against spurious coloured apertures"""
    masks=list(detector(e))
    if not masks:return
    mask=np.logical_or.reduce(masks)
    cells=[]
    for p in parts:
        if not p.get("assembly"):continue
        rgb=bytes.fromhex(p["color"][1:])
        if max(rgb)-min(rgb)<36:continue
        patch=e.footprint([p])
        if (patch&mask).sum()>.35*max(1,patch.sum()):cells.append(p)
    if not cells or len(cells)>=g["observed"]:return
    new=deepcopy(g)
    d=new["design"]
    for p in cells:
        station=d["stations"][int(p["bay"])]
        j=int(p["cell"].split("-")[-1])-station["start"]
        station["unknown"].append(j)
        station["colors"][j]=None
        new["observed"]-=1
    new["localOnly"]=True
    yield "Unresolved aperture behind lettering",new


def lettered_obstructions(e):
    """Require a coherent line of glyphs transverse to the floor grid."""
    faces=list(sign_faces(e))
    for mask in faces:
        _,(w,h),angle=cv2.minAreaRect(cv2.findNonZero(mask.astype(np.uint8)))
        if w<h:angle+=90
        if not 8<abs(angle)<46 or max(w,h)<2*min(w,h):continue
        axis=np.radians(angle)
        normal=np.array([-np.sin(axis),np.cos(axis)])
        tangent=np.array([np.cos(axis),np.sin(axis)])
        hsv=cv2.cvtColor(e.image,cv2.COLOR_BGR2HSV)
        white=mask&(hsv[:,:,1]<92)&(e.gray>np.median(e.gray[mask])+42)
        chars=[]
        for a,b,u,v,size in cv2.connectedComponentsWithStats(white.astype(np.uint8))[2][1:]:
            if .19*min(w,h)<v<.87*min(w,h) and .12*min(w,h)<u<.32*max(w,h) and .13<size/(u*v)<.8:
                center=np.array([a+.5*u,b+.5*v])
                chars.append((center@tangent,center@normal))
        if len(chars)<3:continue
        for _,offset in chars:
            aligned=[s for s,t in chars if abs(t-offset)<.15*min(w,h)]
            if len(aligned)>=3 and np.ptp(aligned)>.32*max(w,h):
                yield mask
                break


def crossed_lettering(e,g,parts):
    """Test apertures outside diagonal sign boundaries"""
    yield from sign_conflicts(e,g,parts,lettered_obstructions)

METHODS.append(crossed_lettering)


def parapet_faces(e,period):
    """Trace solid balcony panels by opposing edges and surface continuity."""
    if period<22 or e.w<2*e.sx:return []
    gap=max(2,round(.09*period))
    lum=e.gray.astype(np.float32)
    width=max(3,round(.42*e.sx))
    smooth=cv2.blur(lum,(width,gap))
    step=np.roll(smooth,-gap,0)-np.roll(smooth,gap,0)
    valid=cv2.erode(e.valid.astype(np.uint8),np.ones((4*gap+1,width),np.uint8),borderType=cv2.BORDER_CONSTANT,borderValue=0)
    faces=[]
    # Distinct signed transitions on either side of one coherent material.
    for h in range(round(.26*period),round(.69*period),max(1,gap//2)):
        strength=np.minimum(step[:-h],-step[h:])*valid[:-h]*valid[h:]
        middle=smooth[h//2:e.h-h+h//2]
        support=(strength>15)&(middle>106)&(abs(middle-smooth[h//4:e.h-h+h//4])<26)
        support=cv2.morphologyEx(support.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((1,width+2),np.uint8))
        for y in np.flatnonzero(support.sum(1)>1.65*e.sx):
            spans=np.flatnonzero(np.diff(np.r_[0,support[y],0])).reshape(-1,2)
            for a,b in spans.tolist():
                if not 1.65*e.sx<b-a<9*e.sx or not e.valid[y:y+h,a:b].all():continue
                patch=lum[y+gap//2:y+h-gap//2,a:b]
                if patch.std()>29:continue
                value=float(np.median(strength[y,a:b]))*(b-a)**.5
                faces.append((value,int(y),a,b,h))
    selected=[]
    for _,y,a,b,h in sorted(faces,reverse=True):
        if any(abs(y-u)<.48*period and min(b,r)-max(a,l)>.5*min(b-a,r-l) for u,l,r,_ in selected):continue
        selected.append((y,a,b,h))
    return sorted(selected)


def alternating_runs(faces,pitch,sx):
    """Two parallel courses that trade position on successive floors."""
    for y,a,b,h in faces:
        width=b-a
        if width<2.1*sx:continue
        for t,l,r,n in faces:
            if not .79*pitch<t-y<1.22*pitch or not .78<(r-l)/width<1.25:continue
            if not .5*width<abs(l-a)<1.55*width:continue
            slots={}
            for u,x,z,height in faces:
                j=round((u-y)/pitch)
                if abs(u-y-j*pitch)>.18*pitch or abs(h-height)>.2*pitch:continue
                lo,hi=(l,r) if j%2 else (a,b)
                if min(z,hi)-max(x,lo)<.67*max(width,z-x):continue
                slots[j]=(u,x,z,height)
            if not all(j in slots for j in (0,1,2,3)):continue
            # Reject an ordinary grid containing both bays on each floor.
            same=0
            for j,(u,x,z,height) in slots.items():
                lo,hi=(a,b) if j%2 else (l,r)
                if any(abs(t2-u)<.2*pitch and min(r2,hi)-max(l2,lo)>.61*width for t2,l2,r2,_ in faces):
                    same+=1
            if same>=2:continue
            yield [slots[j] for j in sorted(slots)]


def staggered_fronts(e,g,parts):
    """Reconstruct interleaved runs of projecting balconies"""
    from .completion import overlaps
    pitch=g["design"]["pitch"]*e.sy
    if e.h<4*pitch or sum(1 for p in parts if p.get("rail"))<2:return
    faces=parapet_faces(e,pitch)
    tested=[]
    for run in alternating_runs(faces,pitch,e.sx):
        u=min(a for y,a,b,h in run)
        if any(abs(u-x)<.6*e.sx for x in tested):continue
        tested.append(u)
        if len(tested)>4:break
        for depth in (.65,1.65):
            k=1-depth/e.distance
            if k<.6:continue
            new=deepcopy(g)
            d=new["design"]
            count=0
            occupied=[]
            for side in (0,1):
                group=[q for q in run if round((q[0]-run[0][0])/pitch)%2==side]
                rows=[]
                tones=[]
                for y,a,b,h in group:
                    width=(b-a)*k/e.sx
                    x=e.eye+((a+b)*.5/e.sx-e.eye)*k
                    base=e.alt+((e.h-y-h)/e.sy-e.alt)*k+.15
                    height=.83*k*pitch/e.sy
                    if base<1 or base+height>e.wall["height"] or x<.5*width or x+.5*width>e.wall["width"]:continue
                    tones.append(np.median(e.image[y+2:y+h-2,a:b],axis=(0,1)))
                    rows.append((x,base+.5*height,width,height,"#50575b"))
                if len(rows)<2:continue
                idx=len(d["stations"])
                insert(new,rows,"offset",bars=[.33,.67],frame=tone(np.median(tones,axis=0)))
                if idx==len(d["stations"]):continue
                key="offset"+str(idx)
                guard="parapetOffset"+str(idx)
                new["elements"][guard]=dict(kind="guard",height=float(np.clip(np.median([q[3] for q in group])*k/e.sy-.22,.68,1.46)),
                          style="panel",thickness=.045,color=tone(np.median(tones,axis=0)))
                new["assemblies"][key].update(kind="balcony",depth=depth,recess=.25,guard=guard)
                d["topology"]["exceptions"][str(idx)]="B"
                count+=1
                width=new["assemblies"][key]["width"]
                occupied.extend(dict(x=d["stations"][idx]["x"]-.5*width,y=y-.5*h,w=width,h=h) for x,y,w,h,c in rows)
            if count!=2:continue
            for p in parts:
                if not p.get("assembly") or not any(overlaps(p,q) for q in occupied):continue
                s=d["stations"][int(p["bay"])]
                slot=int(p["cell"].split("-")[-1])-s["start"]
                if slot not in s["unknown"]:
                    s["unknown"].append(slot)
                    new["observed"]-=1
            yield "Alternating slab fronts",new

METHODS.append(staggered_fronts)


def split_fascia_support(e,x,top,width,height):
    """Measure separate visible strips on either side of an obstruction."""
    left,right=round(x-.45*width),round(x+.45*width)
    h=round(height)
    gap=max(2,round(.16*height))
    if left<0 or right>e.w or right-left<16 or h<8:return
    best=0
    for v in range(round(top)-gap,round(top)+gap+1):
        if v-gap<0 or v+h+gap>e.h:continue
        region=np.s_[v-gap:v+h+gap,left:right]
        lit=e.gray[region].astype(float)
        valid=e.valid[region].all(0)
        center=np.median(lit[2*gap:h],axis=0)
        head=center-lit[:gap].mean(0)
        base=center-lit[-gap:].mean(0)
        good=valid&(head>21)&(base>18)&(center>112)
        if good.mean()<.38 or valid.mean()<.62:continue
        bins=np.array([q.mean() for q in np.array_split(good,5)])
        if sum(bins>.42)<2:continue
        value=np.minimum(head,base).clip(0,70)[good].sum()/len(center)
        if value>best:
            best=value
            result=v
    return result if best>12 else None


def staggered_completion(e,g,parts):
    """Extend alternating fronts through partial panel observations"""
    from .completion import overlaps
    from collections import defaultdict
    runs=defaultdict(list)
    for p in parts:
        if p.get("assembly","").startswith("offset") and p["rail"]:runs[p["bay"]].append(p)
    if len(runs)<2:return
    for direction in ("upper","lower","both"):
        new=deepcopy(g)
        d=new["design"]
        updates=[]
        for bay,group in runs.items():
            if len(group)<2:continue
            p=group[0]
            s=d["stations"][int(bay)]
            k=1-(p["plane"]+p["d"])/e.distance
            x=(e.eye+(s["x"]-e.eye)/k)*e.sx
            width=p["w"]*e.sx/k
            height=(p["railHeight"]+.22)*e.sy/k
            known={int(q["cell"].split("-")[-1]):q for q in group}
            first,last=min(known),max(known)
            step=(known[last]["y"]-known[first]["y"])/(last-first)
            positions=[]
            if direction!="lower":positions.extend([last+2,last+4])
            if direction!="upper":positions.extend([first-2,first-4])
            for j in positions:
                if j<0 or j>=160:continue
                approx=known[first]["y"]+(j-first)*step
                y0=e.h-(e.alt+(approx-.15-e.alt)/k)*e.sy-height
                v=split_fascia_support(e,x,y0,width,height)
                if v is None:continue
                base=e.alt+((e.h-v-height)/e.sy-e.alt)*k+.15
                if base<2 or base+p["h"]>e.wall["height"]:continue
                q=dict(p,y=base)
                if any(overlaps(q,b) for b in updates):continue
                if any(overlaps(q,b) and (b.get("bay") in runs or not b.get("assembly")) for b in parts if b.get("role")=="opening"):continue
                updates.append(q)
                lo=s["start"]
                hi=lo+s["count"]
                aid,rid=rules.token(d["sequence"],int(bay)).split("/")
                start=min(j,lo)
                colors=[None]*(lo-start)+s["colors"]+[None]*max(0,j-hi+1)
                colors[j-start]=p["color"]
                s.update(start=start,count=len(colors),colors=colors,unknown=[i for i,c in enumerate(colors) if c is None])
                s["heights"][str(j)]=p["h"]
                s["offsets"][str(j)]=base+.5*p["h"]-d["origin"]-j*d["pitch"]
                new["rhythms"][rid]=rules.rhythm(["?" if c is None else "0" for c in colors])
                d["rows"]=max(d["rows"],j+1)
                new["observed"]+=1
        if not updates:continue
        for p in parts:
            if not p.get("assembly") or not any(overlaps(p,q) for q in updates):continue
            s=d["stations"][int(p["bay"])]
            j=int(p["cell"].split("-")[-1])-s["start"]
            if j not in s["unknown"]:
                s["unknown"].append(j)
                new["observed"]-=1
        yield "Measured extensions "+direction,new

METHODS.append(staggered_completion)


def exposed_glazing(e,parts):
    """Project rear openings, then remove solid foreground panel faces."""
    glass=np.zeros_like(e.gray)
    cover=np.zeros_like(e.gray)
    for p in parts:
        if p.get("role")!="opening":continue
        def draw(layer,z,base,height):
            if z>=e.distance-.2:return
            k=e.distance/(e.distance-z)
            x=e.eye+(p["x"]-e.eye)*k
            y=e.alt+(base-e.alt)*k
            cv2.rectangle(layer,(round(x*e.sx),round(e.h-y*e.sy)),
                          (round((x+k*p["w"])*e.sx),round(e.h-(y+k*height)*e.sy)),1,-1)
        plane=p.get("plane",0.)
        draw(glass,plane, p["y"],p["h"])
        if p.get("rail") and p.get("style")=="panel" and not p.get("angle"):
            draw(cover,plane+p["d"],p["y"]-.2,p["railHeight"]+.26)
    target=(e.semantic==3)&e.valid
    visible=(glass>0)&(cover==0)&e.valid
    return float((target&visible).sum()/max(1,(target|visible).sum()))


def visible_behind_parapets(e,g,parts):
    """Separate solid parapet coverage from visible glazing"""
    yield from staggered_completion(e,g,parts)

METHODS.append(visible_behind_parapets)


def anchored_panels(e,g,parts):
    """Grow terrace columns from measured floor fascia sequences"""
    from collections import defaultdict
    from .completion import overlaps
    groups=defaultdict(list)
    for p in parts:
        if p.get("assembly") and p["rail"] and p["style"]=="panel" and not p["angle"]:
            groups[p["bay"]].append(p)
    if not any(len(group)>=2 for group in groups.values()):return
    pitch=g["design"]["pitch"]*e.sy
    faces=parapet_faces(e,pitch)
    for bay,group in groups.items():
        if len(group)<2:continue
        p=group[0]
        if p["assembly"].startswith("offset") or p["w"]<1.6:continue
        k=1-(p["d"]+p["plane"])/e.distance
        if k<.6:continue
        l=(e.eye+(p["x"]-e.eye)/k)*e.sx
        width=p["w"]*e.sx/k
        observations=[]
        for y,a,b,h in faces:
            if min(b,l+width)-max(a,l)<.52*width or b-a>1.45*width:continue
            base=e.alt+((e.h-y-h)/e.sy-e.alt)*k+.19
            if base<1.6 or base+p["h"]>e.wall["height"]:continue
            observations.append((base,y,a,b,h))
        if len(observations)<4:continue
        observations.sort()
        levels=np.array([v[0] for v in observations])
        expected=g["design"]["pitch"]*g["design"]["stations"][int(bay)].get("pitchScale",1.)
        gaps=np.diff(levels)
        direct=gaps[(gaps>.75*expected)&(gaps<1.24*expected)]
        if len(direct)<3:continue
        step=float(np.median(direct))
        phases=(levels[:,None]-levels[None,:])/step
        support=np.abs(phases-np.rint(phases))<.16
        selected=support[support.sum(1).argmax()]
        track=[v for v,keep in zip(observations,selected) if keep]
        if len(track)<4:continue
        if sum(min(abs(q["y"]-v[0]) for q in group)<.38*step for v in track)<2:continue
        occupied=[q for q in parts if q["role"]=="opening" and q["bay"]!=bay]
        added=[]
        for base,y,a,b,h in track:
            if min(abs(q["y"]-base) for q in group)<.55*step:continue
            cell=dict(p,y=base)
            if any(overlaps(cell,q) for q in group+occupied+added):continue
            t=round(y+h-p["h"]*e.sy/k)
            if t<0 or e.valid[t:y+h,a:b].mean()<.8:continue
            cell["color"]=tone(np.median(e.image[t:y,a:b],axis=(0,1))) if y>t else p["color"]
            added.append(cell)
        if not added:continue
        new=deepcopy(g)
        d=new["design"]
        s=d["stations"][int(bay)]
        if s["count"]-len(s["unknown"])!=len(group) or not .5<=step/d["pitch"]<=1.5:continue
        cells=sorted(group+added,key=lambda q:q["y"])
        def center(q):return q["y"]+.5*q["h"]
        start=max(0,round((center(cells[0])-d["origin"])/step))
        indexed={start+round((center(q)-center(cells[0]))/step):q for q in cells}
        if len(indexed)!=len(cells) or max(indexed)>=160:continue
        word=["0" if j in indexed else "?" for j in range(start,max(indexed)+1)]
        s.update(start=start,count=len(word),pitchScale=step/d["pitch"],
                 colors=[indexed.get(j,{}).get("color") for j in range(start,max(indexed)+1)],
                 unknown=[j for j,t in enumerate(word) if t=="?"],
                 offsets={str(j):center(q)-d["origin"]-j*step for j,q in indexed.items()},
                 heights={str(j):q["h"] for j,q in indexed.items()})
        rid="stackPanel"+bay
        new["rhythms"][rid]=rules.rhythm(word)
        d["sequence"]["exceptions"][bay]=p["assembly"]+"/"+rid
        new["observed"]+=len(added)
        d["rows"]=max(d["rows"],max(indexed)+1)
        new["localOnly"]=True
        yield "Continue measured parapet run",new

METHODS.append(anchored_panels)


def shifted_parapets(e,g,parts):
    """Resolve conflicting slab phases with whole-stack replacement"""
    from collections import defaultdict
    groups=defaultdict(list)
    for p in parts:
        if p.get("assembly") and p["rail"] and p["style"]=="panel" and not p["angle"]:
            groups[p["bay"]].append(p)
    if not any(len(group)>=2 for group in groups.values()):return
    pitch=g["design"]["pitch"]*e.sy
    faces=parapet_faces(e,pitch)
    for bay,group in groups.items():
        if len(group)<2:continue
        p=group[0]
        if p["assembly"].startswith("offset") or p["w"]<1.6:continue
        k=1-(p["d"]+p["plane"])/e.distance
        if k<.6:continue
        l=(e.eye+(p["x"]-e.eye)/k)*e.sx
        width=p["w"]*e.sx/k
        observations=[]
        for y,a,b,h in faces:
            if min(b,l+width)-max(a,l)<.52*width or b-a>1.45*width:continue
            base=e.alt+((e.h-y-h)/e.sy-e.alt)*k+.19
            if base<1.6 or base+p["h"]>e.wall["height"]:continue
            observations.append((base,y,a,b,h))
        if len(observations)<4:continue
        observations.sort()
        levels=np.array([v[0] for v in observations])
        expected=g["design"]["pitch"]*g["design"]["stations"][int(bay)].get("pitchScale",1.)
        gaps=np.diff(levels)
        direct=gaps[(gaps>.75*expected)&(gaps<1.24*expected)]
        if len(direct)<3:continue
        step=float(np.median(direct))
        phases=(levels[:,None]-levels[None,:])/step
        support=np.abs(phases-np.rint(phases))<.16
        selected=support[support.sum(1).argmax()]
        track=[v for v,keep in zip(observations,selected) if keep]
        if len(track)<4:continue
        if len(track)<len(group)+2:continue
        # A conflicting header phase can be a whole row of windows
        # interpreted as the next terrace. Fit one lattice to the fasciae.
        anchors=np.array([v[0] for v in track])
        if sum(min(abs(y-q["y"]) for y in anchors)<step*.57 for q in group)<2:continue
        slots=np.rint((anchors-anchors[0])/step).astype(int)
        if len(set(slots))!=len(slots):continue
        period,origin=map(float,np.polyfit(slots,anchors,1))
        if not .5<period/g["design"]["pitch"]<1.5:continue
        left,right=np.median([v[2:4] for v in track],axis=0)
        # When cropped, preserve the unobserved far jamb.
        if right>=e.w-.45*e.sx:right=max(right,l+width)
        if left<=.45*e.sx:left=min(left,l)
        for depth in sorted(set([p["d"],1.45])):
            scale=1-(p["plane"]+depth)/e.distance
            if scale<.6:continue
            ratio=scale/k
            step2=period*ratio
            height=min(p["h"]*ratio,.87*step2)
            center=e.alt+(origin-e.alt)*ratio+.5*height
            x=e.eye+((left+right)*.5/e.sx-e.eye)*scale
            width2=float((right-left)*scale/e.sx)
            if x<width2*.5 or x+width2*.5>e.wall["width"]+.04:continue
            new=deepcopy(g)
            d=new["design"]
            if not .5<=step2/d["pitch"]<=1.5:continue
            start=max(0,round((center-d["origin"])/step2))
            s=d["stations"][int(bay)]
            count=int(slots[-1])+1
            if start+count>160:continue
            colors=[None]*count
            panels=[]
            for j,(_,y,a,b,h) in zip(slots,track):
                top=max(0,y-round(.38*pitch))
                colors[j]=tone(np.median(e.image[top:y,a:b],axis=(0,1)))
                panels.append(np.median(e.image[y+2:y+h-2,a:b],axis=(0,1)))
            s.update(start=start,count=count,x=float(x),pitchScale=step2/d["pitch"],colors=colors,
                     unknown=[j for j,c in enumerate(colors) if c is None],heights={},
                     offsets={str(start+j):center-d["origin"]-start*step2 for j in range(count)})
            key="phase"+bay
            guard="facing"+bay
            color=tone(np.median(panels,axis=0))
            new["elements"][guard]=dict(g["elements"][p["guard"]],color=color)
            new["assemblies"][key]=dict(g["assemblies"][p["assembly"]],guard=guard,
                                       depth=depth,width=width2,height=height)
            new["rhythms"][key]=rules.rhythm(["0" if c else "?" for c in colors])
            d["sequence"]["exceptions"][bay]=key+"/"+key
            new["observed"]+=len(track)-len(group)
            d["rows"]=max(d["rows"],start+count)
            new["localOnly"]=True
            yield "Reregister entire parapet stack",new


def panel_alignment(e,mesh,bay):
    """Count independently supported parapet faces at rendered heights."""
    votes=[]
    for p in mesh:
        if p.get("bay")!=bay or not p.get("rail"):continue
        k=1-(p["d"]+p["plane"])/e.distance
        if k<.6:continue
        x=(e.eye+(p["x"]+.5*p["w"]-e.eye)/k)*e.sx
        w=p["w"]*e.sx/k
        y=e.h-(e.alt+(p["y"]+.06+p["railHeight"]-e.alt)/k)*e.sy
        h=(p["railHeight"]+.26)*e.sy/k
        l,r=max(0,round(x-.37*w)),min(e.w,round(x+.37*w))
        if r-l<.44*w or h<7:continue
        t,b=round(y),round(y+h)
        margin=max(2,round(.26*h))
        if t<margin or b+margin>e.h:continue
        valid=e.valid[t-margin:b+margin,l:r].all(0)
        if valid.sum()<.42*w:continue
        mid=e.gray[t+margin:b-margin,l:r].mean(0)
        contrast=mid-np.maximum(e.gray[t-margin:t,l:r].mean(0),e.gray[b:b+margin,l:r].mean(0))
        votes.append(float((contrast[valid]>15).mean()))
    return sum(v>.55 for v in votes)

METHODS.append(shifted_parapets)


def common_slab_depth(e,g,parts):
    """Test shared cantilever depths bounded by neighbouring jambs"""
    from collections import defaultdict
    groups=defaultdict(list)
    for p in parts:
        if p.get("assembly") and p["rail"] and not p["angle"] and p["style"]=="panel":
            groups[p["bay"]].append(p)
    for bay,group in groups.items():
        p=group[0]
        if len(group)<4 or p["d"]>.95:continue
        donors=[other[0] for other in groups.values() if len(other)>=4 and
                other[0]["d"]>p["d"]+.45 and abs(other[0]["plane"]-p["plane"])<.2 and
                abs(other[0]["x"]-p["x"])<3*max(p["w"],other[0]["w"])]
        if not donors:continue
        depth=float(np.median([a["d"] for a in donors]))
        dist=e.distance-p["plane"]
        if depth>.3*dist:continue
        scale=(dist-depth)/(dist-p["d"])
        l,r=p["x"],p["x"]+p["w"]
        if l<e.eye<r:continue
        # Both endpoints move along fixed camera rays. Stop at the first
        # jamb that would be crossed anywhere in the reconstructed stack.
        for q in parts:
            if q.get("role")!="opening" or q.get("bay")==bay:continue
            if not any(z["y"]<q["y"]+q["h"] and q["y"]<z["y"]+z["h"] for z in group):continue
            if e.eye<l and q["x"]+q["w"]<=l:
                scale=max(scale,(q["x"]+q["w"]+.08-e.eye)/(l-e.eye))
            elif e.eye>r and q["x"]>=r:
                scale=max(scale,(q["x"]-.08-e.eye)/(r-e.eye))
        depth=dist-scale*(dist-p["d"])
        if depth<p["d"]+.22:continue
        new=deepcopy(g)
        d=new["design"]
        s=d["stations"][int(bay)]
        s["x"]=e.eye+(s["x"]-e.eye)*scale
        aid,rid=rules.token(d["sequence"],int(bay)).split("/")
        key="side"+bay
        new["assemblies"][key]=dict(g["assemblies"][aid],width=p["w"]*scale,depth=depth)
        d["sequence"]["exceptions"][bay]=key+"/"+rid
        for q in group:
            j=q["cell"].split("-")[-1]
            off=s.setdefault("offsets",{})
            off[j]=off.get(j,0)+(q["y"]+.5*q["h"]-e.alt)*(scale-1)
            s.setdefault("heights",{})[j]=q["h"]*scale
        new["localOnly"]=True
        yield "Shared projection with jamb clearance",new

METHODS.append(common_slab_depth)


def raised_boxes(e,pitch):
    img=e.image.astype(np.float32)
    b,g,r=cv2.split(img)
    light=e.gray.astype(np.float32)
    warm=np.minimum(r,g)-b
    score=light+.6*warm
    local=cv2.blur(score,(int(2.6*e.sx),int(2.5*e.sy)))
    valid=cv2.erode(e.valid.astype(np.uint8),np.ones((7,7),np.uint8))
    mask=((score-local>25)&(score>130)&(valid>0)).astype(np.uint8)
    mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((4,4),np.uint8))
    for a,t,w,h,area in cv2.connectedComponentsWithStats(mask)[2][1:].tolist():
        if not .82*e.sx<w<3.2*e.sx or not .55*pitch<h<2.1*pitch or not .18<area/(w*h)<.79:continue
        if min(a,t,e.w-a-w,e.h-t-h)<2 or min(w,h)<14:continue
        tile=mask[t:t+h,a:a+w]
        # Align the uprights before checking that all four sides persist.
        q=max(2,h//6)
        top,bottom=[np.where(m)[1] for m in (tile[:q],tile[-q:])]
        if not len(top) or not len(bottom):continue
        shift=float(np.median(bottom)-np.median(top))
        if abs(shift)>.25*h:continue
        yy,xx=np.nonzero(tile)
        aligned=xx-shift*(yy/h-.5)
        l,r=np.percentile(aligned,[3,97])
        span=r-l
        broad=max(.22*span,2)
        left=np.unique(yy[aligned<l+broad]).size/h
        right=np.unique(yy[aligned>r-broad]).size/h
        if min(left,right)<.69:continue
        if min(np.unique(arr).size for arr in (top,bottom))<.67*span:continue
        inside=(aligned>l+.27*span)&(aligned<r-.27*span)&(yy>.18*h)&(yy<.82*h)
        if inside.sum()>.06*span*h:continue
        if not e.valid[t:t+h,a:a+w].all():continue
        yield float(a+(l+r)/2),t,float(span),h,tone(np.median(e.image[t+yy,a+xx],axis=0))


def surround(e,box,depth,strips):
    u,t,w,h,color=box
    z=next((q["projection"] for q in strips if q["x"]<=u/e.sx<q["x"]+q["w"]),0)
    k=1-(z+depth)/e.distance
    if not .65<k<1.35:return
    x=e.eye+((u-w/2)/e.sx-e.eye)*k
    y=e.alt+((e.h-t-h)/e.sy-e.alt)*k
    width,height=w*k/e.sx,h*k/e.sy
    trim=min(.27,width*.18,height*.14)
    if x<0 or y<0 or x+width>e.wall["width"] or y+height>e.wall["height"]:return
    for a,b,c,d in [(x,y,trim,height),(x+width-trim,y,trim,height),
                    (x+trim,y,width-2*trim,trim),(x+trim,y+height-trim,width-2*trim,trim)]:
        yield dict(kind="surround",x=a,y=b,w=c,h=d,z=z-.02,d=depth+.02,color=color,estimated=True)


def box_frames(e,g,parts):
    """Compete single and double-storey projecting window surrounds"""
    relief=g["design"].get("relief")
    if not relief:return
    pitch=g["design"]["pitch"]*e.sy
    boxes=list(raised_boxes(e,pitch))
    if len(boxes)<3:return
    for depth in (.14,.43):
        candidate=deepcopy(g)
        details=candidate["design"]["relief"].setdefault("details",[])
        initial=len(details)
        for box in boxes:
            if len(details)>316:break
            if sum(.74<other[2]/box[2]<1.35 for other in boxes)<3:continue
            details.extend(surround(e,box,depth,relief["strips"]))
        if len(details)>=initial+12:
            candidate["localOnly"]=True
            yield "Raised surround family",candidate

METHODS.append(box_frames)


def framed_insets(e,g,parts):
    """Fit recessed apertures inside independent raised borders"""
    from .completion import overlaps
    pieces=[v for v in g["design"].get("relief",{}).get("details",[]) if v["kind"]=="surround"]
    if not pieces or len(pieces)%4:return
    for replace in (False,True):
        new=deepcopy(g)
        d=new["design"]
        occupied=[]
        removed=set()
        for i in range(0,len(pieces),4):
            left,right,bottom,top=pieces[i:i+4]
            width=bottom["w"]
            height=top["y"]-bottom["y"]-bottom["h"]
            x=bottom["x"]+.5*width
            z=left["z"]+.02
            k=1-(z+left["d"]-.02)/e.distance
            if k<.6 or min(width,height)<.45:continue
            u=round((e.eye+(x-e.eye)/k)*e.sx)
            hw=round(.4*width*e.sx/k)
            count=2 if height>1.3*d["pitch"] else 1
            h=min(.84*d["pitch"],height if count==1 else height-d["pitch"])
            if h<.65:continue
            rows=[]
            for j in range(count):
                y=left["y"]+.5*left["h"]+(j-.5*(count-1))*d["pitch"]
                v=round(e.h-(e.alt+(y-e.alt)/k)*e.sy)
                hh=round(.4*h*e.sy/k)
                if min(hw,hh)<3 or min(u-hw,v-hh,e.w-u-hw,e.h-v-hh)<1:continue
                region=np.s_[v-hh:v+hh,u-hw:u+hw]
                if not e.valid[region].all():continue
                if e.target[region].mean()<.22 and e.gray[region].std()<10:continue
                rows.append((x,y,width,h,tone(np.median(e.image[region],axis=(0,1)))))
            if not rows:continue
            boxes=[dict(x=x-width/2,y=y-h/2,w=width,h=h) for x,y,width,h,c in rows]
            if any(overlaps(b,q) for b in boxes for q in occupied):continue
            conflicts=[p for p in parts if p["role"]=="opening" and p["cell"] not in removed
                       and any(overlaps(p,b) for b in boxes)]
            if conflicts and (not replace or any(not p.get("assembly") or p["rail"] or p["w"]>1.7*width for p in conflicts)):continue
            index=len(d["stations"])
            insert(new,rows,"inset",frame="#55575b")
            if len(d["stations"])==index:continue
            d["stations"][index]["plane"]=z
            for p in conflicts:
                s=d["stations"][int(p["bay"])]
                s["unknown"].append(int(p["cell"].split("-")[-1])-s["start"])
                new["observed"]-=1
                removed.add(p["cell"])
            occupied.extend(boxes)
        if occupied:yield ("Refit" if replace else "Add")+" framed insets",new

METHODS.append(framed_insets)


def aperture_tracks(e,pitch):
    """Match separate visible apertures across floors without a fixed bay grid."""
    from scipy.optimize import linear_sum_assignment
    from collections import defaultdict
    boxes=[]
    binary=cv2.morphologyEx((e.target&e.valid).astype(np.uint8),cv2.MORPH_OPEN,
                             np.ones((max(2,round(.13*e.sy)),max(2,round(.13*e.sx))),np.uint8))
    for x,y,w,h,area in cv2.connectedComponentsWithStats(binary)[2][1:].tolist():
        if not .48*e.sx<w<3.6*e.sx or not .26*pitch<h<.89*pitch or area<.55*w*h:continue
        if min(x,y,e.w-x-w,e.h-y-h)<2 or e.valid[y:y+h,x:x+w].mean()<.96:continue
        if e.gray[y-2:y+h+2,x-2:x+w+2].std()<9:continue
        boxes.append((x+w/2,y+h/2,w,h,tone(np.median(e.image[y:y+h,x:x+w],axis=(0,1)))))
    if len(boxes)<8:return []
    # Each opening gets at most one continuation and one predecessor.
    # Solve small overlapping bands to keep dense towers bounded.
    groups=defaultdict(list)
    for i,b in enumerate(boxes):groups[int(b[1]/pitch)].append(i)
    following={}
    taken=set()
    for floor in sorted(groups):
        left=groups[floor]
        right=[j for k in range(floor,floor+3) for j in groups.get(k,[]) if j not in taken]
        if not right:continue
        matrix=np.full((len(left),len(right)+len(left)),1.)
        for i,k in enumerate(left):
            a,b,w,h,_=boxes[k]
            for j,l in enumerate(right):
                x,y,u,v,_=boxes[l]
                if not .7*pitch<y-b<1.32*pitch or abs(x-a)>.53*min(w,u):continue
                matrix[i,j]=abs(y-b-pitch)/pitch+abs(x-a)/min(w,u)+.42*abs(np.log(w/u))+.28*abs(np.log(h/v))
        for i,j in zip(*linear_sum_assignment(matrix)):
            if matrix[i,j]>=.93:continue
            following[left[i]]=right[j]
            taken.add(right[j])
    tracks=[]
    for j in range(len(boxes)):
        if j in taken:continue
        seq=[boxes[j]]
        while j in following:
            j=following[j]
            seq.append(boxes[j])
        if len(seq)>=3:tracks.append(seq)
    return tracks


def aperture_lattice(e,g,parts):
    """Recover independent jamb tracks across multiple storeys"""
    if any(p.get("rail") for p in parts) or g["design"].get("ground"):return
    tracks=aperture_tracks(e,g["design"]["pitch"]*e.sy)
    if len(tracks)<3 or sum(map(len,tracks))<max(12,.8*g["observed"]):return
    period=float(np.median([b[1]-a[1] for stack in tracks for a,b in zip(stack,stack[1:])]))/e.sy
    if not 2.15<period<4.4:return
    new=deepcopy(g)
    d=new["design"]
    d.update(stations=[],sequence=rules.rhythm([]),topology=rules.rhythm([]),
             origin=min((e.h-q[1])/e.sy for stack in tracks for q in stack),pitch=period,rows=1)
    new.update(assemblies={},elements={},rhythms={},observed=0)
    for stack in sorted(tracks,key=lambda v:v[0][0]):
        rows=[(x/e.sx,(e.h-y)/e.sy,w/e.sx,h/e.sy,c) for x,y,w,h,c in stack]
        insert(new,rows,"jamb",bars=[.5] if np.median([r[2] for r in rows])>1.3 else [])
    if new["observed"]>=.78*g["observed"]:
        yield "Independent opening tracks",new

METHODS.append(aperture_lattice)


def competing_tracks(e,g,parts):
    """Select competing window tracks by maximum weight independent set"""
    from .completion import overlaps
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import maximum_flow,breadth_first_order
    if e.target.sum()<.025*e.valid.sum():return
    tracks=aperture_tracks(e,g["design"]["pitch"]*e.sy)
    if not tracks:return
    integral=cv2.integral((e.semantic==3).astype(np.uint8))
    def weight(p):
        k=1-p.get("plane",0)/e.distance
        if k<.6:return 0
        l,r=[round((e.eye+(x-e.eye)/k)*e.sx) for x in (p["x"],p["x"]+p["w"])]
        t,b=[round(e.h-(e.alt+(y-e.alt)/k)*e.sy) for y in (p["y"]+p["h"],p["y"])]
        if min(l,t,e.w-r,e.h-b)<0 or min(r-l,b-t)<3:return 0
        area=(b-t)*(r-l)
        inside=integral[b,r]+integral[t,l]-integral[b,l]-integral[t,r]
        return int(max(0,inside-.53*area))
    old=[p for p in parts if p["role"]=="opening"]
    choices=[]
    occupied=[]
    for track in sorted(tracks,key=len,reverse=True):
        x,w=np.median([(q[0]/e.sx,q[2]/e.sx) for q in track],axis=0).tolist()
        proposal=[]
        for _,v,_,h,c in track:
            p=dict(x=x-w*.5,w=w,y=(e.h-v-.5*h)/e.sy,h=h/e.sy,color=c)
            if weight(p)<.12*w*h*e.sx:continue
            if any(overlaps(p,q) for q in occupied):continue
            conflicts=[i for i,q in enumerate(old) if overlaps(p,q)]
            if any(old[i].get("rail") or not old[i].get("assembly") or old[i]["angle"]
                   or abs(old[i]["plane"])>.3 for i in conflicts):continue
            proposal.append((p,conflicts))
        if len(proposal)<2:continue
        occupied.extend(p for p,_ in proposal)
        choices.append(proposal)
    if not choices:return
    # A cut sacrifices either a complete new run or the conflicting
    # existing cells. Protect prior observations with a small inertia cost.
    source=len(choices)+len(old)
    sink=source+1
    arcs=[]
    for i,proposal in enumerate(choices):
        arcs.append((source,i,sum(weight(p) for p,_ in proposal)))
        for j in {j for _,ids in proposal for j in ids}:arcs.append((i,len(choices)+j,100000000))
    for j,q in enumerate(old):arcs.append((len(choices)+j,sink,round(1.15*weight(q)+.09*e.sx*e.sy)))
    u,v,w=zip(*arcs)
    capacities=csr_matrix((w,(u,v)),shape=(sink+1,sink+1),dtype=np.int32)
    result=maximum_flow(capacities,source,sink)
    residual=capacities-result.flow
    residual.eliminate_zeros()
    kept=set(breadth_first_order(residual,source,directed=True,return_predecessors=False))
    new=deepcopy(g)
    d=new["design"]
    removed=set()
    for i,proposal in enumerate(choices):
        if i not in kept:continue
        rows=[(p["x"]+.5*p["w"],p["y"]+.5*p["h"],p["w"],p["h"],p["color"]) for p,_ in proposal]
        idx=len(d["stations"])
        insert(new,rows,"cut",bars=[.5] if rows[0][2]>1.35 else [])
        if idx==len(d["stations"]):continue
        for j in {j for _,ids in proposal for j in ids}-removed:
            p=old[j]
            s=d["stations"][int(p["bay"])]
            slot=int(p["cell"].split("-")[-1])-s["start"]
            s["unknown"].append(slot)
            removed.add(j)
            new["observed"]-=1
    if len(d["stations"])>len(g["design"]["stations"]):
        yield "Optimal non-conflicting runs",new

METHODS.append(competing_tracks)


def phase_aliases(e,g,parts):
    """Test half-storey phase aliases against repeated lintels and sills"""
    from collections import defaultdict
    groups=defaultdict(list)
    for p in parts:
        if p.get("assembly") and not p["angle"] and p["style"]!="bow":
            groups[p["bay"]].append(p)
    proposals=[]
    for bay,group in groups.items():
        if len(group)<4:continue
        p=group[0]
        k=1-(p["plane"]+(p["d"] if p["rail"] else 0))/e.distance
        if k<.6:continue
        pitch=g["design"]["pitch"]*g["design"]["stations"][int(bay)].get("pitchScale",1.)*e.sy/k
        x=round((e.eye+(p["x"]+.5*p["w"]-e.eye)/k)*e.sx)
        hw=round(.36*p["w"]*e.sx/k)
        l,r=x-hw,x+hw
        if hw<4 or l<0 or r>e.w or pitch<22:continue
        pixels=e.gray[:,l:r].astype(float)
        valid=e.valid[:,l:r].all(1)
        edge=np.zeros(e.h)
        edge[2:-2]=np.abs(np.median(pixels[4:]-pixels[:-4],axis=1)).clip(0,55)
        edge=cv2.GaussianBlur(edge[:,None],(1,5),1)[:,0]
        semantic=e.target[:,l:r].mean(1)
        radius=round(.65*pitch)
        offsets=np.arange(-radius,radius+1)
        scores=[]
        for q in group:
            y=e.h-(e.alt+(q["y"]-e.alt)/k)*e.sy
            b=round(y)+offsets
            t=round(y-q["h"]*e.sy/k)+offsets
            if t[0]<3 or b[-1]>=e.h-3 or not valid[t[0]-2:b[-1]+3].all():continue
            inside=semantic[(t+b)//2]
            outer=.5*(semantic[t-3]+semantic[b+3])
            # Both boundaries matter. A single high contrast shadow or
            # one noisy floor cannot pull the whole vertical run.
            scores.append(np.minimum(edge[t],edge[b])+.35*(edge[t]+edge[b])+24*(inside-outer))
        if len(scores)<3:continue
        values=np.stack(scores)
        score=.6*np.median(values,axis=0)+.4*values.mean(0)
        far=np.where(abs(offsets)>.27*pitch,score,-np.inf)
        best=int(far.argmax())
        gain=score[best]-max(score[abs(offsets)<.15*pitch])
        if gain<7 or (values[:,best]>values[:,radius]+4).mean()<.63:continue
        proposals.append((bay,float(offsets[best]),pitch,k,group))
    if not proposals:return
    for direction in (0,-1,1):
        new=deepcopy(g)
        d=new["design"]
        for bay,shift,pitch,k,group in proposals:
            if direction and direction*shift<0:shift+=direction*pitch
            s=d["stations"][int(bay)]
            off=s.setdefault("offsets",{})
            for q in group:
                j=q["cell"].split("-")[-1]
                off[j]=off.get(j,0)-shift*k/e.sy
        new["localOnly"]=True
        yield ("Independent" if not direction else "Common upward" if direction<0 else "Common downward")+" row phase",new

METHODS.append(phase_aliases)


def coupled_bays(e,g,parts):
    """Move split bay fragments together without crossing a storey"""
    from collections import defaultdict
    groups=defaultdict(list)
    for p in parts:
        if p.get("assembly"):groups[p["bay"]].append(p)
    # A change in the rail or glazing style can split one physical column
    # into several disjoint stations. They must move together at the seam.
    components=[]
    for bay,group in groups.items():
        p=group[0]
        hits=[]
        for component in components:
            for other in component:
                q=groups[other][0]
                shared=min(p["x"]+p["w"],q["x"]+q["w"])-max(p["x"],q["x"])
                if shared>.55*min(p["w"],q["w"]):
                    hits.append(component)
                    break
        for c in hits:components.remove(c)
        components.append([bay]+[j for c in hits for j in c])
    if not any(len(c)>1 for c in components):return
    for name,trial in phase_aliases(e,g,parts):
        new=deepcopy(g)
        d=new["design"]
        moved=False
        for component in components:
            offsets=[]
            group=[q for key in component for q in groups[key]]
            for p in group:
                j=p["cell"].split("-")[-1]
                idx=int(p["bay"])
                def off(data):return data["design"]["stations"][idx].get("offsets",{}).get(j,0)
                change=off(trial)-off(g)
                if abs(change)>.01:offsets.append(change)
            if not offsets:continue
            dy=float(np.median(offsets))
            if abs(dy)<.12*d["pitch"]:continue
            if any(p["y"]+dy<0 or p["y"]+dy+p["h"]>e.wall["height"] for p in group):continue
            if len(component)>1:moved=True
            for p in group:
                s=d["stations"][int(p["bay"])]
                j=p["cell"].split("-")[-1]
                current=s.setdefault("offsets",{})
                current[j]=current.get(j,0)+dy
        if moved:
            new["localOnly"]=True
            yield "Coupled "+name,new

METHODS.append(coupled_bays)


def sloping_rays(e):
    eye=e.eye*e.sx
    horizon=e.h-e.alt*e.sy
    lines=cv2.createLineSegmentDetector(0).detect(e.gray)[0]
    if lines is None:return
    for x,y,u,v in lines.reshape(-1,4).tolist():
        if abs(x-eye)>abs(u-eye):x,y,u,v=u,v,x,y
        if abs(x-u)<max(12,.65*e.sx) or abs(v-y)<5 or (x-eye)*(u-eye)<=0:continue
        slope=(v-horizon)/(u-eye)
        if abs((y-v)-slope*(x-u))>max(3,.13*abs(y-v)):continue
        xx=np.rint(np.linspace(x,u,15)).astype(int)
        yy=np.rint(np.linspace(y,v,15)).astype(int)
        if min(xx.min(),yy.min(),e.w-1-xx.max(),e.h-1-yy.max())<2:continue
        if not (e.valid[yy-2,xx]&e.valid[yy+2,xx]).all():continue
        z=e.distance*(u-x)/(u-eye)
        if not .65<z<3.6:continue
        yield x,y,u,v,z


def underside_tracks(e,pitch):
    lines=sorted(sloping_rays(e),key=lambda q:q[1])
    pairs=[]
    for i,(x,y,u,v,z) in enumerate(lines):
        for a,b,c,d,depth in lines[i+1:]:
            if b-y>.16*pitch:break
            if abs(v-d)>.18*pitch or not .72<depth/z<1.38:continue
            if not 1.6*e.sx<abs(x-a)<6.2*e.sx:continue
            if abs(z-depth)>.52:continue
            pairs.append((min(x,a),max(x,a),(y+b)*.5,(z+depth)*.5))
    used=[]
    for l,r,t,z in sorted(pairs,key=lambda q:-q[3]):
        if any(abs(l-a)+abs(r-b)<1.3*e.sx for a,b in used):continue
        support={}
        for a,b,y,d in pairs:
            if abs(a-l)+abs(b-r)>1.3*e.sx or abs(d-z)>.6:continue
            j=round((y-t)/pitch)
            if abs(y-t-pitch*j)>.2*pitch:continue
            if j not in support or d>support[j][-1]:support[j]=(a,b,y,d)
        if len(support)>=3:
            used.append((l,r))
            yield list(support.values())


def paired_soffits(e,g,parts):
    """Infer projecting terraces from paired converging soffit edges"""
    relief=g["design"].get("relief")
    if not relief or abs(e.eye-e.wall["width"]*.5)<.55*e.wall["width"]:return
    pitch=g["design"]["pitch"]*e.sy
    for track in underside_tracks(e,pitch):
        left,right,_,depth=np.median(track,axis=0).tolist()
        x,w=left/e.sx,(right-left)/e.sx
        if x<0 or x+w>e.wall["width"]:continue
        z=next((q["projection"] for q in relief["strips"] if q["x"]<=x+.5*w<q["x"]+q["w"]),0)
        if abs(z)>.4:continue
        levels=[]
        for a,b,y,_ in track:
            base=e.alt+((e.h-y)/e.sy-e.alt)*(1-z/e.distance)
            if base<1.6 or base+1.15>e.wall["height"]:continue
            if any(p.get("rail") and p["x"]<x+w and p["x"]+p["w"]>x
                   and abs(p["y"]-base)<1.25 for p in parts):continue
            strip=e.image[round(y)-3:round(y)+1,round(a):round(b)]
            if not strip.size:continue
            levels.append((base,tone(np.median(strip,axis=(0,1)))))
        if len(levels)<3:continue
        for solid in (True,False):
            new=deepcopy(g)
            details=new["design"]["relief"].setdefault("details",[])
            for base,color in levels:
                details.append(dict(kind="terrace",x=x,y=base,z=z,w=w,h=1.13,d=depth,
                                    color=color,estimated=True))
                if solid:
                    details.append(dict(kind="parapet",x=x,y=base+.12,z=z+depth-.06,w=w,h=.85,
                                        d=.09,color=color,estimated=True))
            new["localOnly"]=True
            yield ("Solid" if solid else "Open")+" projecting terrace",new

METHODS.append(paired_soffits)


def soffit_profile(e,slab,level):
    """Sample the projected underside and a ring beyond its outline."""
    x,y,z=slab["x"],level,slab["z"]
    w,d=slab["w"],slab["d"]
    if z+d*1.25>e.distance-.2:return
    def field(a,b):
        factor=e.distance/(e.distance-z-d*b)
        u=(e.eye+(x+w*a-e.eye)*factor)*e.sx
        v=e.h-(e.alt+(y-e.alt)*factor)*e.sy
        u,v=np.broadcast_arrays(np.rint(u).astype(int),np.rint(v).astype(int))
        if min(u.min(),v.min(),e.w-1-u.max(),e.h-1-v.max())<1:return
        if not e.valid[v,u].all():return
        return e.gray[v,u].astype(float)
    uv=np.linspace(.09,.91,12)
    inner=field(uv[:,None],uv)
    if inner is None:return
    limits=[]
    for a,b in ((-.08,uv),(1.08,uv),(uv,-.1),(uv,1.1)):
        patch=field(a,b)
        if patch is None:return
        limits.append(np.median(patch))
    return np.array([np.median(inner),*limits])


def repeated_soffits(e,g,parts):
    """Verify missing levels by projecting the entire slab underside"""
    from collections import defaultdict
    groups=defaultdict(list)
    for q in g["design"].get("relief",{}).get("details",[]):
        if q["kind"]=="terrace":groups[q["x"],q["w"],q["d"]].append(q)
    for group in groups.values():
        if len(group)<3:continue
        slab=group[0]
        pitch=g["design"]["pitch"]
        levels=sorted(q["y"] for q in group)
        steps=np.rint((np.array(levels)-levels[0])/pitch)
        if len(set(steps))<3:continue
        period,base=map(float,np.polyfit(steps,levels,1))
        if not .82*pitch<period<1.17*pitch:continue
        profiles=[soffit_profile(e,q,q["y"]) for q in group]
        profiles=[v for v in profiles if v is not None]
        if len(profiles)<2:continue
        ref=np.median(profiles,axis=0)
        contrast=ref[0]-ref[1:]
        if np.linalg.norm(contrast)<16:continue
        additions=[]
        for j in range(-5,int(max(steps))+6):
            if j in steps:continue
            y=base+j*period
            if y<pitch or y+slab["h"]>e.wall["height"]:continue
            if any(p.get("rail") and p["x"]<slab["x"]+slab["w"] and p["x"]+p["w"]>slab["x"]
                   and abs(p["y"]-y)<.65*pitch for p in parts):continue
            best=.5
            found=None
            for shift in range(-round(.15*period*e.sy),round(.15*period*e.sy)+1):
                level=y+shift/e.sy
                val=soffit_profile(e,slab,level)
                if val is None:continue
                delta=val[0]-val[1:]
                score=2*float(contrast@delta)/(contrast@contrast+delta@delta+1)-abs(val[0]-ref[0])/105
                if score>best:best,found=score,level
            if found is not None:additions.append(dict(slab,y=found))
        if not additions:continue
        new=deepcopy(g)
        details=new["design"]["relief"]["details"]
        solid=next((q for q in details if q["kind"]=="parapet" and q["x"]==slab["x"]),None)
        for q in additions:
            details.append(q)
            if solid:details.append(dict(solid,y=q["y"]+.12))
        new["localOnly"]=True
        yield "Continue projected underside signatures",new

METHODS.append(repeated_soffits)


def terrace_access(e,g,parts):
    """Fit recessed doors behind independently measured terraces"""
    from .completion import overlaps
    from collections import defaultdict
    groups=defaultdict(list)
    for q in g["design"].get("relief",{}).get("details",[]):
        if q["kind"]=="terrace":groups[q["x"],q["w"],q["d"]].append(q)
    for group in groups.values():
        if len(group)<4:continue
        slab=group[0]
        k=1-slab["z"]/e.distance
        if k<.6:continue
        w=slab["w"]
        x=slab["x"]
        for fraction in (.25,.5,.75):
            width=min(.46*w,1.35)
            if width<.72:continue
            u=x+w*fraction
            a,b=[round((e.eye+(v-e.eye)/k)*e.sx) for v in (u-.5*width,u+.5*width)]
            if a<0 or b>e.w:continue
            rows=[]
            for q in group:
                base=q["y"]+.16
                height=min(2.28,g["design"]["pitch"]*.79)
                rect=dict(x=u-.5*width,y=base,w=width,h=height)
                if any(overlaps(rect,p) for p in parts if p["role"]=="opening"):continue
                t,v=[round(e.h-(e.alt+(y-e.alt)/k)*e.sy) for y in (base+height,base)]
                if t<0 or v>e.h or not e.valid[t:v,a:b].all():continue
                if e.target[t:v,a:b].mean()<.26:continue
                rows.append((u,base+.5*height,width,height,tone(np.median(e.image[t:v,a:b],axis=(0,1)))))
            if len(rows)<2:continue
            new=deepcopy(g)
            d=new["design"]
            idx=len(d["stations"])
            insert(new,rows,"access",transoms=[.32])
            if len(d["stations"])==idx:continue
            d["stations"][idx]["plane"]=slab["z"]
            new["assemblies"]["access"+str(idx)]["recess"]=.35
            yield "Supported passage to terrace",new


def slab_visibility(e,details):
    """Project slab polygons into the observation plane before fitting access."""
    hidden=np.zeros_like(e.gray)
    for q in details:
        if q["kind"] not in ("terrace","parapet"):continue
        corners=[]
        for z in (q["z"],q["z"]+q["d"]):
            if z>=.85*e.distance:continue
            k=e.distance/(e.distance-z)
            for x in (q["x"],q["x"]+q["w"]):
                for y in (q["y"],q["y"]+(.16 if q["kind"]=="terrace" else q["h"])):
                    corners.append((round((e.eye+(x-e.eye)*k)*e.sx),round(e.h-(e.alt+(y-e.alt)*k)*e.sy)))
        if len(corners)==8:cv2.fillConvexPoly(hidden,cv2.convexHull(np.array(corners,np.int32)),1)
    return e.valid&(hidden==0)


def clear_access(e,g,parts):
    """Verify access apertures outside projected balcony undersides"""
    details=g["design"].get("relief",{}).get("details",[])
    if not any(q["kind"]=="terrace" for q in details):return
    clear=slab_visibility(e,details)
    for _,candidate in terrace_access(e,g,parts):
        d=candidate["design"]
        idx=len(d["stations"])-1
        s=d["stations"][idx]
        width=candidate["assemblies"]["access"+str(idx)]["width"]
        k=1-s["plane"]/e.distance
        a,b=[round((e.eye+(v-e.eye)/k)*e.sx) for v in (s["x"]-.5*width,s["x"]+.5*width)]
        for j,h in s["heights"].items():
            y=d["origin"]+int(j)*d["pitch"]+s["offsets"][j]
            t,v=[round(e.h-(e.alt+(u-e.alt)/k)*e.sy) for u in (y+.5*h,y-.5*h)]
            region=np.s_[t:v,a:b]
            valid=clear[region]
            slot=int(j)-s["start"]
            if valid.mean()<.4 or e.target[region][valid].mean()<.3:
                s["unknown"].append(slot)
                s["colors"][slot]=None
                candidate["observed"]-=1
            else:
                s["colors"][slot]=tone(np.median(e.image[region][valid],axis=0))
        if candidate["observed"]>=g["observed"]+2:
            yield "Exposed terrace access",candidate

METHODS.append(clear_access)


def casing_cells(g):
    details=g["design"].get("relief",{}).get("details",[])
    pieces=[v for v in details if v["kind"]=="surround"]
    if len(pieces)%4:return
    pitch=g["design"]["pitch"]
    for i in range(0,len(pieces),4):
        left,right,sill,head=pieces[i:i+4]
        height=head["y"]-sill["y"]-sill["h"]
        levels=2 if height>1.3*pitch else 1
        h=min(.84*pitch,height-(levels-1)*pitch)
        if h<.65:continue
        for j in range(levels):
            yield dict(x=sill["x"],w=sill["w"],y=sill["y"]+sill["h"]+j*pitch,h=h,
                       trim=left["w"],z=left["z"]+.02,front=left["z"]+left["d"])


def reveal_sample(e,b):
    k=1-b["front"]/e.distance
    if k<.6:return
    x=round((e.eye+((b["x"]+.5*b["w"])-e.eye)/k)*e.sx)
    y=round(e.h-(e.alt+((b["y"]+.5*b["h"])-e.alt)/k)*e.sy)
    w=round(.39*b["w"]*e.sx/k)
    h=round(.39*b["h"]*e.sy/k)
    if min(w,h)<3 or min(x-w,y-h,e.w-x-w,e.h-y-h)<1:return
    region=np.s_[y-h:y+h,x-w:x+w]
    if not e.valid[region].all():return
    if e.target[region].mean()<.35 and e.gray[region].std()<14:return
    return (b["x"]+.5*b["w"],b["y"]+.5*b["h"],b["w"],b["h"],tone(np.median(e.image[region],axis=(0,1))))


def jamb_area(g,parts):
    """Square metres where glazing intersects measured solid vertical trim."""
    total=0.
    for b in casing_cells(g):
        for x in (b["x"]-b["trim"],b["x"]+b["w"]):
            for p in parts:
                if not p.get("assembly") or p.get("rail"):continue
                dx=min(x+b["trim"],p["x"]+p["w"])-max(x,p["x"])
                dy=min(b["y"]+b["h"],p["y"]+p["h"])-max(b["y"],p["y"])
                total+=max(0,dx)*max(0,dy)
    return total


def divided_reveals(e,g,parts):
    """Split broad glazing where a raised jamb separates two lights"""
    from .completion import overlaps
    cells=list(casing_cells(g))
    if not cells:return
    for trim in (.08,.28):
        new=deepcopy(g)
        occupied=[p for p in parts if p.get("assembly")]
        count=0
        for b in cells:
            hits=[p for p in occupied if overlaps(p,b)]
            if len(hits)!=1:continue
            p=hits[0]
            if not p.get("assembly") or p.get("rail") or p["w"]<1.9*b["w"]:continue
            left=b["x"]-b["trim"]-trim
            right=b["x"]+b["w"]+b["trim"]+trim
            a,c=max([(p["x"],left),(right,p["x"]+p["w"])],key=lambda t:t[1]-t[0])
            if not .65<c-a<2.6:continue
            side=dict(b,x=a,w=c-a,front=b["z"])
            if any(overlaps(side,q) for q in occupied if q is not p):continue
            if any(overlaps(side,q) for q in cells):continue
            rows=[reveal_sample(e,q) for q in (b,side)]
            if not all(rows):continue
            trial=deepcopy(new)
            stations=trial["design"]["stations"]
            index=len(stations)
            for row in rows:
                insert(trial,[row],"divided",frame="#515457")
            if len(stations)!=index+2:continue
            for s in stations[index:]:s["plane"]=b["z"]
            s=stations[int(p["bay"])]
            s["unknown"].append(int(p["cell"].split("-")[-1])-s["start"])
            trial["observed"]-=1
            occupied.remove(p)
            occupied.extend((b,side))
            new=trial
            count+=1
        if count:yield "Separate framed and flush lights",new

METHODS.append(divided_reveals)


def sibling_light(e,b):
    # Compare four bands outside a candidate to its interior. A lone
    # vertical shadow or a floor seam cannot close a rectangle.
    if not hasattr(e,"light_integral"):
        e.light_integral=cv2.integral(e.gray)
    a=e.light_integral
    u=(e.eye+(b["x"]+.5*b["w"]-e.eye)/(1-b["front"]/e.distance))*e.sx
    v=e.h-(e.alt+(b["y"]+.5*b["h"]-e.alt)/(1-b["front"]/e.distance))*e.sy
    t=max(2,round(.16*e.sx))
    def mean(x,y,w,h):
        return (int(a[y+h,x+w])-int(a[y,x+w])-int(a[y+h,x])+int(a[y,x]))/(w*h)
    best=16.
    result=None
    for side in (-1,1):
        for gap in (.14,.48,.86,1.22):
            for ratio in (.87,1.25,1.65):
                w=round(b["w"]*ratio*e.sx)
                if w<7:continue
                x=round(u+side*((b["w"]*.5+b["trim"]+gap)*e.sx+w/2)-w/2)
                if x<t or x+w+t>=e.w:continue
                for frac in (.72,1.):
                    h=round(b["h"]*frac*e.sy)
                    if h<8:continue
                    for y in (round(v-h*.5),round(v-h*.5-h*.16),round(v-h*.5+h*.16)):
                        if y<t or y+h+t>=e.h:continue
                        c=mean(x,y,w,h)
                        delta=[mean(x-t,y,t,h)-c,mean(x+w,y,t,h)-c,
                               mean(x,y-t,w,t)-c,mean(x,y+h,w,t)-c]
                        score=.5*(min(delta)+sum(delta)*.25)
                        if score<=best or min(delta)<6 or not e.valid[y-t:y+h+t,x-t:x+w+t].all():continue
                        k=1-b["z"]/e.distance
                        q=dict(b,x=e.eye+(x/e.sx-e.eye)*k,y=e.alt+((e.h-y-h)/e.sy-e.alt)*k,
                               w=w*k/e.sx,h=h*k/e.sy,front=b["z"])
                        if q["x"]<0 or q["x"]+q["w"]>e.wall["width"]:continue
                        if side<0 and q["x"]+q["w"]>b["x"]-b["trim"]:continue
                        if side>0 and q["x"]<b["x"]+b["w"]+b["trim"]:continue
                        best=score
                        result=q
    return result


def alternating_lights(e,g,parts):
    """Search both sides of a surround for a separate shadowed window"""
    from .completion import overlaps
    cells=list(casing_cells(g))
    if not cells:return
    occupied=cells+[p for p in parts if p.get("assembly")]
    new=deepcopy(g)
    for b in cells:
        q=sibling_light(e,b)
        if not q or any(overlaps(q,p) for p in occupied):continue
        row=reveal_sample(e,q)
        if not row:continue
        stations=new["design"]["stations"]
        n=len(stations)
        insert(new,[row],"flush",frame="#535457")
        if len(stations)==n:continue
        stations[-1]["plane"]=q["z"]
        occupied.append(q)
        yield "Companion windows",deepcopy(new)

METHODS.append(alternating_lights)


def spandrel_lights(e,g,parts):
    """Measure the opaque bridge separating stacked windows in one casing"""
    from .completion import overlaps
    cells=list(casing_cells(g))
    if not cells:return
    new=deepcopy(g)
    occupied=[p for p in parts if p.get("assembly")]
    for b in cells:
        upper=next((q for q in cells if q["x"]==b["x"] and
                    abs(q["y"]-b["y"]-g["design"]["pitch"])<.01),None)
        if not upper:continue
        k=1-b["front"]/e.distance
        if k<.6:continue
        x=round((e.eye+(b["x"]+b["w"]/2-e.eye)/k)*e.sx)
        w=round(.32*e.sx*b["w"]/k)
        t=round(e.h-(e.alt+(upper["y"]+upper["h"]-e.alt)/k)*e.sy)
        end=round(e.h-(e.alt+(b["y"]-e.alt)/k)*e.sy)
        if min(x-w,e.w-x-w,t,e.h-end)<1 or w<3 or end-t<30:continue
        if not e.valid[t:end,x-w:x+w].all():continue
        trace=e.gray[t:end,x-w:x+w].mean(axis=1)
        n=len(trace)
        # Separate the middle panel from glass using a three-segment fit.
        sums=np.cumsum(np.r_[0.,trace])
        best=None
        for a in range(round(.21*n),round(.49*n)):
            for c in range(round(.51*n),round(.79*n)):
                if not .11*n<c-a<.48*n:continue
                means=(sums[a]/a,(sums[c]-sums[a])/(c-a),(sums[-1]-sums[c])/(n-c))
                if means[1]<max(means[0],means[2])+15:continue
                score=sum(length*val*val for length,val in zip((a,c-a,n-c),means))
                if best is None or score>best[0]:best=score,a,c
        if not best:continue
        _,a,c=best
        changes=[dict(b,h=(n-c)*k/e.sy),dict(upper,y=upper["y"]+upper["h"]-a*k/e.sy,h=a*k/e.sy)]
        rows=[reveal_sample(e,q) for q in changes]
        if not all(rows):continue
        hits=[p for p in occupied if any(overlaps(p,q) for q in changes)]
        if any(p.get("rail") or p["w"]>1.8*b["w"] or not p.get("assembly") for p in hits):continue
        trial=deepcopy(new)
        stations=trial["design"]["stations"]
        idx=len(stations)
        insert(trial,rows,"spandrel",frame="#515457")
        if len(stations)==idx:continue
        stations[-1]["plane"]=b["z"]
        for p in hits:
            s=stations[int(p["bay"])]
            s["unknown"].append(int(p["cell"].split("-")[-1])-s["start"])
            trial["observed"]-=1
            occupied.remove(p)
        occupied.extend(changes)
        new=trial
        yield "Opaque spandrel between lights",deepcopy(new)

METHODS.append(spandrel_lights)


def casing_register(e,g,parts):
    """Match individual dark panes to casing interiors with missing observations"""
    from .completion import overlaps
    cells=list(casing_cells(g))
    if not cells:return
    for _,candidate in spandrel_lights(e,g,parts):
        if jamb_area(g,rules.synthesize(candidate,e.geo)["parts"])<jamb_area(g,parts):
            yield "Jamb-constrained spandrel",candidate
    new=deepcopy(g)
    occupied=[p for p in parts if p.get("assembly")]
    for b in cells:
        hits=[p for p in occupied if overlaps(p,b)]
        if len(hits)>1 or any(not p.get("assembly") or p.get("rail") or
                p["w"]<1.17*b["w"] or p["w"]>1.8*b["w"] for p in hits):continue
        k=1-b["front"]/e.distance
        if k<.6:continue
        x=round((e.eye+(b["x"]+b["w"]/2-e.eye)/k)*e.sx)
        w=round(.3*e.sx*b["w"]/k)
        t=round(e.h-(e.alt+(b["y"]+b["h"]-e.alt)/k)*e.sy)
        end=round(e.h-(e.alt+(b["y"]-e.alt)/k)*e.sy)
        if min(x-w,e.w-x-w,t,e.h-end)<4 or w<3 or end-t<15:continue
        if not e.valid[t-3:end+3,x-w:x+w].all():continue
        line=e.gray[t-3:end+3,x-w:x+w].mean(axis=1)
        n=end-t
        choices=[]
        for a in range(3,4+n//4):
            for c in range(3+n-n//4,4+n):
                score=min(line[a-3:a].mean(),line[c:c+3].mean())-line[a:c].mean()
                choices.append((score*((c-a)/n)**.5,a,c))
        score,a,c=max(choices)
        if score<12:continue
        q=dict(b,y=b["y"]+(n+3-c)*k/e.sy,h=(c-a)*k/e.sy)
        row=reveal_sample(e,q)
        if not row:continue
        stations=new["design"]["stations"]
        idx=len(stations)
        insert(new,[row],"registered",frame="#515457")
        if len(stations)==idx:continue
        stations[-1]["plane"]=b["z"]
        for p in hits:
            s=stations[int(p["bay"])]
            s["unknown"].append(int(p["cell"].split("-")[-1])-s["start"])
            new["observed"]-=1
            occupied.remove(p)
        occupied.append(q)
        yield "Pane between measured rails",deepcopy(new)

METHODS.append(casing_register)


def perimeter_contrast(e,p):
    """Measure how much better all four sides explain edges than displaced controls."""
    k=1-p.get("plane",0)/e.distance
    if k<.6:return 0.
    x=round((e.eye+(p["x"]-e.eye)/k)*e.sx)
    y=round(e.h-(e.alt+(p["y"]+p["h"]-e.alt)/k)*e.sy)
    w=round(p["w"]*e.sx/k)
    h=round(p["h"]*e.sy/k)
    if min(w,h)<14:return 0.
    pad=max(7,round(.33*min(w,h)))
    if min(x,y,e.w-x-w,e.h-y-h)<pad:return 0.
    region=np.s_[y-pad:y+h+pad,x-pad:x+w+pad]
    if not e.valid[region].all():return 0.
    tile=e.gray[region].astype(float)
    def edges(a):
        profile=np.abs(np.median(a[pad+2:-pad-2,4:]-a[pad+2:-pad-2,:-4],axis=0))
        for line in (profile,profile[::-1]):
            center=pad-2
            peak=max(line[center-2:center+3])
            control=np.median(np.r_[line[:center-2],line[center+3:2*center+1]])
            yield peak-control
    values=sorted([*edges(tile),*edges(tile.T)])
    return float(np.clip(values[1],0,45))


def perimeter_pairs(e,g,parts):
    """Test registered twin outlines against displaced edge controls"""
    for _,cand in paired_windows(e,g,parts):
        try:mesh=rules.synthesize(cand,e.geo)["parts"]
        except ValueError:continue
        new=extra_panes(parts,mesh)
        if new and min(perimeter_contrast(e,p) for p in new)>=8:
            yield "Four-sided twin evidence",cand


def extra_panes(parts,mesh):
    return [p for p in mesh if p.get("assembly") and not any(
        q.get("bay")==p["bay"] and abs(q["y"]-p["y"])<.05 for q in parts)]

METHODS.append(perimeter_pairs)


def vacant_cells(e,g,parts,verify):
    """Test unoccupied lattice cells by fitting each aperture perimeter independently"""
    from .completion import overlaps
    from collections import defaultdict
    groups=defaultdict(list)
    for p in parts:
        if p.get("assembly") and not p["rail"] and not p["angle"] and .8<p["w"]<2.5:
            groups[p["bay"]].append(p)
    occupied=[p for p in parts if p["role"]=="opening"]
    options=[]
    for group in groups.values():
        if len(group)<3:continue
        p=group[0]
        k=1-p["plane"]/e.distance
        if k<.6:continue
        centers=sorted(q["y"]+.5*q["h"] for q in group)
        period=float(np.median(np.diff(centers)))
        if not 2.2<period<4.4:continue
        vacancies=[centers[0]-period,centers[0]-2*period,centers[-1]+period]
        vacancies.extend((a+b)/2 for a,b in zip(centers,centers[1:]) if 1.65*period<b-a<2.35*period)
        for y in vacancies:
            if y<max(2.5,g["design"]["origin"]-.48*g["design"]["pitch"]) or y+p["h"]/2>e.wall["height"]:continue
            base=dict(p,y=y-.5*p["h"])
            if any(overlaps(base,q) for q in occupied):continue
            best=13.
            found=None
            for dx in (0,-.17,.17):
                for dy in (0,-.19,.19):
                    for ratio in (1.,.79):
                        q=dict(base,x=p["x"]+dx+(1-ratio)*p["w"]*.5,
                               y=y+dy-.5*p["h"]*ratio,w=p["w"]*ratio,h=p["h"]*ratio)
                        if q["x"]<0 or q["x"]+q["w"]>e.wall["width"]:continue
                        score=perimeter_contrast(e,q)-6*(abs(dx)+abs(dy))
                        if score<=best:continue
                        if any(overlaps(q,a) for a in occupied):continue
                        row=reveal_sample(e,dict(q,front=p["plane"]))
                        if row and verify(e,q):
                            best=score
                            found=(q,row)
            if found:options.append((best,*found))
    if not options:return
    new=deepcopy(g)
    for _,q,row in sorted(options,key=lambda t:-t[0])[:6]:
        if any(overlaps(q,a) for a in occupied):continue
        stations=new["design"]["stations"]
        idx=len(stations)
        insert(new,[row],"vacancy",bars=q.get("bars",()))
        if len(stations)==idx:continue
        stations[-1]["plane"]=q["plane"]
        occupied.append(q)
        yield "Local outline on open floor",deepcopy(new)


def pane_descriptor(e,p):
    k=1-p["plane"]/e.distance
    if k<.6:return
    x=round((e.eye+(p["x"]+p["w"]/2-e.eye)/k)*e.sx)
    y=round(e.h-(e.alt+(p["y"]+p["h"]/2-e.alt)/k)*e.sy)
    w=round(.67*p["w"]*e.sx/k)
    h=round(.67*p["h"]*e.sy/k)
    if min(w,h)<6 or min(x-w,y-h,e.w-x-w,e.h-y-h)<0:return
    roi=np.s_[y-h:y+h,x-w:x+w]
    if not e.valid[roi].all():return
    patch=cv2.resize(e.gray[roi],(16,16),interpolation=cv2.INTER_AREA).astype(float)
    patch-=patch.mean()
    return patch/max(1,np.linalg.norm(patch)),float(e.target[y-h//2:y+h//2,x-w//2:x+w//2].mean())


def verified_vacancies(e,g,parts,bounded):
    """Distinguish facade openings from roof seams and commercial signs by stack consensus"""
    def verify(e,q):
        sample=pane_descriptor(e,q)
        if not sample or not bounded(e,q):return False
        tile,support=sample
        if support>=.32:return True
        similarity=[]
        for p in parts:
            if p.get("bay")!=q["bay"]:continue
            ref=pane_descriptor(e,p)
            if ref:similarity.append(float((tile*ref[0]).sum()))
        if len(similarity)<2:return False
        # A low-support opening may be shuttered. Require agreement with
        # two different levels, especially beyond the observed storeys.
        return sorted(similarity)[-2]>.37 and max(similarity)>.52
    yield from vacant_cells(e,g,parts,verify)


def bounded_light(e,p):
    """Distinguish closed windows from uninterrupted horizontal and vertical courses."""
    k=1-p["plane"]/e.distance
    if k<.6:return False
    x=round((e.eye+(p["x"]+.5*p["w"]-e.eye)/k)*e.sx)
    y=round(e.h-(e.alt+(p["y"]+.5*p["h"]-e.alt)/k)*e.sy)
    w=round(p["w"]*e.sx/k)
    h=round(p["h"]*e.sy/k)
    if min(w,h)<12 or min(x-w,y-h,e.w-x-w,e.h-y-h)<0:return False
    roi=np.s_[y-h:y+h,x-w:x+w]
    if not e.valid[roi].all():return False
    tile=cv2.resize(e.gray[roi],(48,48),interpolation=cv2.INTER_LINEAR).astype(float)
    def end_stops(a):
        grad=a[:,4:]-a[:,:-4]
        for col in (10,34):
            band=grad[:,col-4:col+5]
            inner=np.median(band[15:33],axis=0)
            i=int(np.argmax(np.abs(inner)))
            # The same boundary must not continue beyond both corners.
            outer=np.abs(np.median(np.vstack((band[1:9],band[39:47])),axis=0))
            yield abs(inner[i])-max(outer[max(0,i-1):i+2])
    sides=list(end_stops(tile))
    rails=list(end_stops(tile.T))
    if min(sides)<5 or max(rails)<8:return False
    # Demand an independently supported window interior or a shutter
    # whose lower and upper boundaries both end against the jambs.
    support=e.target[y-h//2:y+h//2,x-w//2:x+w//2].mean()
    return support>.25 or min(rails)>6


def closed_vacancies(e,g,parts):
    """Check that inferred window edges terminate at the corners"""
    yield from verified_vacancies(e,g,parts,bounded_light)


def centered_vacancies(e,g,parts):
    """Align the aperture with central glazing and reject spill across bay boundaries"""
    def isolated(e,p):
        if not bounded_light(e,p):return False
        k=1-p["plane"]/e.distance
        x=round((e.eye+(p["x"]+.5*p["w"]-e.eye)/k)*e.sx)
        y=round(e.h-(e.alt+(p["y"]+.5*p["h"]-e.alt)/k)*e.sy)
        w=round(p["w"]*e.sx/k)
        h=round(p["h"]*e.sy/k)
        tile=e.target[y-h:y+h,x-w:x+w].astype(np.uint8)
        # Match the connected component which best explains the rectangle.
        # A low shutter can expose only the bottom of a window, so enforce
        # horizontal centering independently of the visible glass height.
        _,label,stats,centers=cv2.connectedComponentsWithStats(tile)
        inside=label[h//2:h+h//2,w//2:w+w//2]
        hits=np.bincount(inside.ravel(),minlength=len(stats))
        if len(hits)<=1 or hits[1:].max()<.08*w*h:return False
        idx=int(np.argmax(hits[1:]))+1
        return (hits[idx]>.49*stats[idx,4] and abs(centers[idx,0]-w)<.19*w
                and abs(centers[idx,1]-h)<.38*h)
    yield from verified_vacancies(e,g,parts,isolated)


def recessed_vacancies(e,g,parts):
    """Compare opposed reveal shadows to continuous wall and corner hypotheses"""
    def shaded(e,p):
        if not bounded_light(e,p):return False
        k=1-p["plane"]/e.distance
        x=round((e.eye+(p["x"]+.5*p["w"]-e.eye)/k)*e.sx)
        y=round(e.h-(e.alt+(p["y"]+.5*p["h"]-e.alt)/k)*e.sy)
        w=round(p["w"]*e.sx/k)
        h=round(p["h"]*e.sy/k)
        tile=cv2.resize(e.gray[y-h:y+h,x-w:x+w],(48,48)).astype(float)
        # Compare left and right masonry on the same scanline. At a wall
        # corner only one side may appear brighter than the opening.
        interior=np.median(tile[15:33,16:32],axis=1)
        shoulders=np.minimum(np.median(tile[15:33,4:10],axis=1),np.median(tile[15:33,38:44],axis=1))
        if (shoulders>interior+9).sum()<8:return False
        # A long dark vertical joint has no sill or lintel.
        above=np.median(tile[4:10,16:32],axis=0)
        below=np.median(tile[38:44,16:32],axis=0)
        center=np.median(tile[15:33,16:32],axis=0)
        return bool((np.minimum(above,below)>center+6).sum()>=6)
    yield from verified_vacancies(e,g,parts,shaded)

METHODS.append(recessed_vacancies)


def return_rows(e,x,front,back,pitch):
    """Unwarp a candidate perpendicular wall. Its courses should become horizontal."""
    z=np.linspace(front,back,21,dtype=np.float32)
    k=1-z/e.distance
    if k.min()<.55:return []
    u=(e.eye+(x-e.eye)/k)*e.sx
    if abs(u[-1]-u[0])<14 or min(u)<1 or max(u)>e.w-2:return []
    y=np.arange(e.h,dtype=np.float32)
    v=e.h-(e.alt+((e.h-y[:,None])/e.sy-e.alt)/k)*e.sy
    xx=np.broadcast_to(u,v.shape).copy()
    mask=cv2.remap(e.valid.astype(np.uint8),xx,v,cv2.INTER_NEAREST)>0
    img=cv2.remap(e.gray,xx,v,cv2.INTER_LINEAR).astype(float)
    r=max(3,round(.09*pitch*e.sy))
    if 2*r>=e.h:return []
    # Reject horizontal paint crossing the candidate and partial stripes.
    delta=img[r:-r]-np.maximum(img[:-2*r],img[2*r:])
    score=np.percentile(delta,30,axis=1)
    score[~(mask[r:-r]&mask[:-2*r]&mask[2*r:]).all(axis=1)]=0
    rows=[]
    for j in np.argsort(-score):
        if score[j]<10:break
        h=(e.h-int(j)-r)/e.sy
        if h<2 or any(abs(h-t)<.53*pitch for t,_,_ in rows):continue
        color=tone(np.median(e.image[np.rint(v[j+r]).astype(int),np.rint(u).astype(int)],axis=0))
        rows.append((h,color,float(score[j])))
    return sorted(rows)


def swept_returns(e,g,parts):
    """Jointly recover corner, depth and storey phase from rectified side walls"""
    strips=g["design"].get("relief",{}).get("strips",[])
    pitch=g["design"]["pitch"]
    for i in range(1,len(strips)):
        x=strips[i]["x"]
        sign=1 if e.eye>x else -1
        a,b=(strips[i-1],strips[i]) if sign>0 else (strips[i],strips[i-1])
        front=a["projection"]
        depth=front-b["projection"]
        if not .45<depth<3 or b["w"]<.4:continue
        rear_cells=[p for p in parts if p.get("assembly") and p["x"]<b["x"]+b["w"] and p["x"]+p["w"]>b["x"]]
        if any(not p.get("rail") or p["d"]>.35 or p["w"]>b["w"]+.1 for p in rear_cells):continue
        if rear_cells:
            footprint=e.footprint(rear_cells)
            if footprint.any() and e.target[footprint].mean()>.15:continue
        if any(p.get("returnFacing") and abs(x-p["x"])<.65 for p in g["design"]["relief"].get("details",[])):continue
        best=None
        top=a.get("roof",{}).get("top",e.wall["height"])
        for shift in (0.,min(.6,a["w"]*.8)):
            edge=x-sign*shift
            if any(p.get("assembly") and p["x"]<max(x,edge) and p["x"]+p["w"]>min(x,edge) for p in parts):continue
            for scale in (1.,1.35,1.65):
                back=front-depth*scale
                if back<-5:continue
                rows=[r for r in return_rows(e,edge,front,back,pitch) if r[0]<top-.15]
                if len(rows)<5:continue
                period=float(np.median(np.diff([t[0] for t in rows])))
                if not 2.1<period<4.2:continue
                coherent=max(([r for r in rows if abs((r[0]-h)/period-round((r[0]-h)/period))<.13]
                              for h,_,_ in rows),key=len)
                if len(coherent)<5:continue
                score=sum(min(50,s) for _,_,s in coherent)*(front-back)
                if best is None or score>best[0]:best=score,edge,back,coherent
        if best is None:continue
        score,edge,back,rows=best
        new=deepcopy(g)
        r=new["design"]["relief"]
        left,right=r["strips"][i-1:i+1]
        left["w"]+=edge-x
        right["w"]-=edge-x
        right["x"]=edge
        rear=right if sign>0 else left
        for p in rear_cells:
            station=new["design"]["stations"][int(p["bay"])]
            station["unknown"].append(int(p["cell"].split("-")[-1])-station["start"])
            new["observed"]-=1
        rear.update(projection=back,estimated=True,source="measured transverse courses")
        details=r.setdefault("details",[])
        details[:]=[p for p in details if not (p["kind"]=="course" and
                     rear["x"]<=p["x"]+.5*p["w"]<=rear["x"]+rear["w"])]
        details.append(dict(kind="return",x=edge-.025,w=.05,y=0.,h=top,z=back,
                     d=front-back,color=b["color"],estimated=True,returnFacing=True))
        for h,color,_ in rows:
            details.append(dict(kind="course",x=edge-.065,w=.13,y=h-.09,h=.18,
                      z=back,d=front-back+.025,color=color,estimated=True,returnFacing=True))
        new["localOnly"]=True
        yield "Side wall and measured storey ends",new


def side_course_gain(e,g,candidate):
    """Reward only newly explained diagonal edges, compared with parallel controls."""
    old=g["design"]["relief"].get("details",[])
    pieces=candidate["design"]["relief"]["details"]
    wall=next((p for p in pieces if p["kind"]=="return" and p not in old),None)
    if not wall:return 0.
    x=wall["x"]+.5*wall["w"]
    k=1-np.linspace(wall["z"],wall["z"]+wall["d"],25)/e.distance
    if k.min()<.55:return 0.
    u=np.rint((e.eye+(x-e.eye)/k)*e.sx).astype(int)
    if u.min()<0 or u.max()>=e.w:return 0.
    rewards=[]
    for q in pieces:
        if q["kind"]!="course" or not q.get("returnFacing") or q in old:continue
        y=q["y"]+.5*q["h"]
        v=e.h-(e.alt+(y-e.alt)/k)*e.sy
        if np.ptp(v)<.25*g["design"]["pitch"]*e.sy:continue
        strip=np.rint(v[None,:]+np.array([-.29,-.17,0,.17,.29])[:,None]*g["design"]["pitch"]*e.sy/k).astype(int)
        if strip.min()<0 or strip.max()>=e.h or not e.valid[strip,u].all():continue
        a,b,c,d,f=e.gray[strip,u].astype(float)
        contrast=c-np.maximum(b,d)
        clutter=.5*(np.abs(a-b)+np.abs(d-f))
        rewards.append(float(np.clip(np.median(contrast-clutter)/26,0,1)))
    return min(.95,.12*sum(rewards)) if len(rewards)>=4 else 0.


def scored_returns(e,g,parts):
    """Compare projected diagonal courses against neighbouring control rays"""
    for name,c in swept_returns(e,g,parts):
        if side_course_gain(e,g,c)>.2:yield name,c

METHODS.append(scored_returns)


def corner_bands(e,g,parts):
    """Continue side courses onto supported front spans between windows"""
    r=g["design"].get("relief",{})
    details=r.get("details",[])
    for wall in details:
        if wall["kind"]!="return" or not wall.get("returnFacing"):continue
        x=wall["x"]+.5*wall["w"]
        sign=1 if e.eye>x else -1
        z=wall["z"]+wall["d"]
        k=1-z/e.distance
        if k<.6:continue
        edge=x
        for s in sorted(r["strips"],key=lambda q:-sign*q["x"]):
            if abs(s["x"]+(s["w"] if sign>0 else 0)-edge)>.06:continue
            if abs(s["projection"]-z)>.08:break
            edge-=sign*s["w"]
        if abs(edge-x)<.6:continue
        new=deepcopy(g)
        dst=new["design"]["relief"]["details"]
        for q in details:
            if q["kind"]!="course" or not q.get("returnFacing") or abs(q["x"]+.5*q["w"]-x)>.12:continue
            y=q["y"]+.5*q["h"]
            # Follow the same physical floor to its first interruption.
            length=abs(edge-x)
            for p in parts:
                if not p.get("assembly") or not p["y"]-.11<y<p["y"]+p["h"]+.11:continue
                l,r0=sorted((sign*(x-p["x"]),sign*(x-p["x"]-p["w"])))
                if r0>0:length=min(length,l-.05)
            if length<.45:continue
            v=round(e.h-(e.alt+(y-e.alt)/k)*e.sy)
            u=round((e.eye+(x-e.eye)/k)*e.sx)
            n=round(length*e.sx/k)
            pad=max(4,round(.19*e.sy/k))
            if v<pad or v+pad>=e.h or n<7:continue
            xx=u-sign*np.arange(1,n+1)
            xx=xx[(xx>=0)&(xx<e.w)]
            if len(xx)<7:continue
            band=e.gray[v-pad:v+pad+1,xx].astype(float)
            valid=e.valid[v-pad:v+pad+1,xx].all(axis=0)
            mid=band[pad-2:pad+3].mean(axis=0)
            contrast=mid-np.minimum(band[:2].mean(axis=0),band[-2:].mean(axis=0))
            votes=valid&(contrast>12)
            if votes.mean()<.55:continue
            width=min(length,(np.where(votes)[0][-1]+1)*k/e.sx)
            start=min(x,x-sign*width)
            if any(t["kind"]=="course" and not t.get("returnFacing") and
                   abs(t["y"]+.5*t["h"]-y)<.24 and min(t["x"]+t["w"],start+width)-max(start,t["x"])>.1 for t in dst):continue
            color=tone(np.median(e.image[v,xx[votes]],axis=0))
            dst.append(dict(kind="course",x=float(start),w=float(width),y=y-.08,h=.16,
                        z=z-.02,d=.11,color=color,estimated=True))
        if len(dst)>=len(details)+3:
            new["localOnly"]=True
            yield "Wrap a floor edge across the corner",new


def band_witness(e,g,c):
    existing=g["design"]["relief"]["details"]
    rows=[]
    for p in c["design"]["relief"]["details"]:
        if p in existing or p["kind"]!="course":continue
        k=1-(p["z"]+p["d"])/e.distance
        if k<.6:continue
        x=np.linspace(p["x"],p["x"]+p["w"],17)
        u=np.rint((e.eye+(x-e.eye)/k)*e.sx).astype(int)
        v=round(e.h-(e.alt+(p["y"]+.5*p["h"]-e.alt)/k)*e.sy)
        r=max(2,round(p["h"]*.5*e.sy/k))
        if v<4*r or v+4*r>=e.h or u.min()<0 or u.max()>=e.w:continue
        if not e.valid[v-4*r:v+4*r,u].all():continue
        img=e.gray[v-4*r:v+4*r,u].astype(float)
        # Looking up from below, the lit underside often lies immediately
        # below a dark joint. Allow either boundary to have the shadow.
        profile=np.median(img[:-2*r]-img[2*r:],axis=1)
        actual=max(profile[3*r:5*r].max(),-profile[r:3*r].min())
        controls=max(profile[:r].max(),-profile[5*r:].min())
        rows.append(float(np.clip((actual-max(0,controls))/35,-1,1)))
    return min(.6,.09*sum(rows)) if len(rows)>=3 else 0.


def scored_bands(e,g,parts):
    """Fit ledge projection by shadow alignment across corner floors"""
    for _,c in corner_bands(e,g,parts):
        for depth in (.05,.14,.24):
            new=deepcopy(c)
            for p in new["design"]["relief"]["details"][len(g["design"]["relief"]["details"]):]:
                p["d"]=depth+.02
            if band_witness(e,g,new)>.08:
                yield "Ledge with measured shadow",new

METHODS.append(scored_bands)


def hidden_returns(e,g,parts):
    """Continue a repeating slab through occlusion with a second wall as witness"""
    details=g["design"].get("relief",{}).get("details",[])
    tracks=[]
    for wall in details:
        if wall["kind"]!="return" or not wall.get("returnFacing"):continue
        x=wall["x"]+.5*wall["w"]
        rows=sorted((p for p in details if p["kind"]=="course" and p.get("returnFacing")
                     and abs(p["x"]+.5*p["w"]-x)<.13 and not p.get("inferred")),key=lambda p:p["y"])
        if len(rows)<6:continue
        centers=np.array([p["y"]+.5*p["h"] for p in rows])
        pitch=float(np.median(np.diff(centers)))
        if not 2.2<pitch<4.2 or max(abs(np.diff(centers)-pitch))>.14*pitch:continue
        front=wall["z"]+wall["d"]
        k=1-front/e.distance
        if k>.55:tracks.append((x,wall,rows,float(centers[0]),pitch,k))
    for x,wall,rows,first,pitch,k in tracks:
        witnesses=[(base,step,scale) for u,_,_,base,step,scale in tracks
                   if abs(u-x)>1 and abs(step/scale-pitch/k)<.1*pitch/k]
        if not witnesses:continue
        new=deepcopy(g)
        dst=new["design"]["relief"]["details"]
        z=np.linspace(wall["z"],wall["z"]+wall["d"],25)
        scale=1-z/e.distance
        u=np.rint((e.eye+(x-e.eye)/scale)*e.sx).astype(int)
        if u.min()<0 or u.max()>=e.w:continue
        for j in range(1,4):
            h=first-j*pitch
            if h<max(3.,g["design"]["relief"].get("base",0)+.3):break
            if not any(abs((h-e.alt)/k-(base-e.alt+step*max(0,round(((h-e.alt)*s/k+e.alt-base)/step)))/s)
                       <.18*pitch/k for base,step,s in witnesses):break
            v=np.rint(e.h-(e.alt+(h-e.alt)/scale)*e.sy).astype(int)
            if v.min()<3 or v.max()>=e.h-3 or e.valid[v[None,:]+np.arange(-3,4)[:,None],u].any():break
            dst.append(dict(rows[0],y=h-.5*rows[0]["h"],estimated=True,inferred=True,
                            confidence=.45,reason="Hidden continuation supported by a neighbouring return"))
        if len(dst)>len(details):
            new["localOnly"]=True
            yield "Inferred lower slab ends",new

METHODS.append(hidden_returns)


def inferred_skyline(e,g,parts):
    """Replace interpolated roof bridges with measured intermediate setbacks"""
    strips=g["design"].get("relief",{}).get("strips",[])
    if not any(s.get("roof",{}).get("inferred") for s in strips):return
    first=e.valid.argmax(axis=0)
    # Limit inference to short gaps between two independently fitted roofs.
    new=deepcopy(g)
    n=0
    i=0
    while i<len(strips):
        if not strips[i].get("roof",{}).get("inferred"):
            i+=1
            continue
        a=i
        while i<len(strips) and strips[i].get("roof",{}).get("inferred"):i+=1
        if not a or i==len(strips):continue
        if not strips[a-1].get("roof") or not strips[i].get("roof"):continue
        left,right=strips[a]["x"],strips[i]["x"]
        if not .65<right-left<6.:continue
        if any(s.get("roof",{}).get("cover") for s in strips[a:i]):continue
        z=float(np.median([s["projection"] for s in strips[a:i]]))
        k=1-z/e.distance
        if k<.6:continue
        u,v=[round((e.eye+(x-e.eye)/k)*e.sx) for x in (left,right)]
        if u<2 or v>e.w-2 or v-u<12:continue
        border=first[u:v]
        top=int(np.median(border))
        if top<.6*e.sy or top>.32*e.h:continue
        if np.mean(abs(border-top)<.43*e.sy)<.66:continue
        if e.valid[top:top+round(e.sy),u:v].mean()<.72:continue
        height=e.alt+((e.h-top)/e.sy-e.alt)*k
        old=strips[a]["roof"]["top"]
        if not .42<old-height<g["design"]["pitch"]:continue
        if any(p.get("assembly") and p["x"]<right and p["x"]+p["w"]>left and
               p["y"]+p["h"]+.15>height for p in parts):continue
        for s in new["design"]["relief"]["strips"][a:i]:
            s["roof"].update(top=height,source="measured intermediate skyline")
        n+=1
    if n:
        new["localOnly"]=True
        yield "Lower intermediate roof tier",new


def roof_steps(e,g,parts):
    """Split an interpolated roof at a supported skyline discontinuity"""
    strips=g["design"].get("relief",{}).get("strips",[])
    if not any(s.get("roof",{}).get("inferred") for s in strips):return
    first=e.valid.argmax(axis=0)
    for i,s in enumerate(strips):
        roof=s.get("roof",{})
        if not roof.get("inferred") or roof.get("cover") or not 1.4<s["w"]<7.:continue
        if not i or i+1==len(strips) or not strips[i-1].get("roof") or not strips[i+1].get("roof"):continue
        k=1-s["projection"]/e.distance
        if k<.6:continue
        u,v=[round((e.eye+(x-e.eye)/k)*e.sx) for x in (s["x"],s["x"]+s["w"])]
        if u<2 or v>e.w-2 or v-u<24:continue
        old=e.h-(e.alt+(roof["top"]-e.alt)/k)*e.sy
        b=first[u:v].astype(float)
        if np.median(b)<.6*e.sy or np.median(b)>.32*e.h:continue
        # Both plateaus need a contiguous run, allowing a few pixels of
        # slanted flashing or segmentation bleed at either end.
        choices=[]
        for j in range(10,len(b)-9):
            a,c=np.median(b[:j]),np.median(b[j:])
            if not .4*e.sy<abs(a-c)<2*e.sy:continue
            if min(a,c)<old-.35*e.sy or max(a,c)>old+g["design"]["pitch"]*e.sy:continue
            residual=abs(b-np.where(np.arange(len(b))<j,a,c))
            if np.mean(residual<.23*e.sy)<.78:continue
            choices.append((float(np.minimum(residual,e.sy).mean()),j,a,c))
        if not choices:continue
        loss,j,a,c=min(choices)
        if np.minimum(abs(b-old),e.sy).mean()-loss<.35*e.sy:continue
        heights=[float(e.alt+((e.h-y)/e.sy-e.alt)*k) for y in (a,c)]
        x=s["x"]+s["w"]*j/len(b)
        if any(p.get("assembly") and p["x"]<s["x"]+s["w"] and p["x"]+p["w"]>s["x"] and
               p["y"]+p["h"]+.15>min(heights) for p in parts):continue
        new=deepcopy(g)
        r=new["design"]["relief"]
        if any(t["x"]<s["x"]+s["w"] and t["x"]+t["w"]>s["x"] and
               t["y"]+t["h"]>min(heights) for t in r.get("details",[])):continue
        pieces=[deepcopy(s),deepcopy(s)]
        pieces[0]["w"]=x-s["x"]
        pieces[1].update(x=x,w=s["w"]-pieces[0]["w"])
        for piece,h in zip(pieces,heights):
            piece["roof"].update(top=h,source="two skyline plateaus")
        r["strips"][i:i+1]=pieces
        new["localOnly"]=True
        yield "Split roof bridge",new

METHODS.append(roof_steps)


def terminal_roofs(e,g,parts):
    """Continue a measured roof to a narrow unseen wall end without a spurious tower"""
    relief=g["design"].get("relief",{})
    strips=relief.get("strips",[])
    for sign in (-1,1):
        ordered=strips if sign<0 else strips[::-1]
        run=[]
        for q in ordered:
            if q.get("roof"):break
            run.append(q)
        if not run or len(run)==len(strips):continue
        width=sum(q["w"] for q in run)
        if width>min(2.4,.15*e.wall["width"]):continue
        anchor=ordered[len(run)]
        roof=anchor["roof"]
        if roof.get("inferred") or roof["top"]>e.wall["height"]-.8:continue
        if any(abs(q["projection"]-anchor["projection"])>.45 for q in run):continue
        left=min(q["x"] for q in run)
        right=left+width
        if any(p.get("assembly") and p["x"]<right and p["x"]+p["w"]>left and
               p["y"]+p["h"]>roof["top"]-.2 for p in parts):continue
        if any(p["x"]<right and p["x"]+p["w"]>left and
               p["y"]+p["h"]>roof["top"] for p in relief.get("details",[])):continue
        k=1-anchor["projection"]/e.distance
        if k<.6:continue
        x=right if sign<0 else left
        u=round((e.eye+(x-e.eye)/k)*e.sx)
        v=round(e.h-(e.alt+(roof["top"]-e.alt)/k)*e.sy)
        n=round(width*e.sx/k)
        if not 0<=u<e.w or v<6 or v>=e.h or n<3:continue
        xx=u+sign*np.arange(n)
        xx=xx[(xx>=0)&(xx<e.w)]
        if e.valid[:v-4,xx].any():continue
        near=u-sign*np.arange(max(6,round(.6*e.sx)))
        if min(near)<0 or max(near)>=e.w:continue
        if np.mean(abs(e.valid[:,near].argmax(axis=0)-v)<.5*e.sy)<.7:continue
        new=deepcopy(g)
        dst=new["design"]["relief"]["strips"]
        for q in (dst if sign<0 else dst[::-1])[:len(run)]:
            q["roof"]=dict(top=roof["top"],band=roof["band"],lip=roof["lip"],color=roof["color"],
                           inferred=True,source="terminal roof continuity")
        new["localOnly"]=True
        yield "Continue terminal parapet",new

METHODS.append(terminal_roofs)


def eave_alignment(e,g,parts):
    """Refit the terminal eave to a continuous observed roof edge"""
    r=g["design"].get("relief",{})
    strips=r.get("strips",[])
    for sign in (-1,1):
        ordered=strips if sign<0 else strips[::-1]
        run=[]
        for s in ordered:
            if s.get("roof"):break
            run.append(s)
        if not run or len(run)==len(strips):continue
        span=sum(s["w"] for s in run)
        anchor=ordered[len(run)]
        roof=anchor["roof"]
        if roof.get("cover") or roof.get("inferred") or not .4<span<2.8 or anchor["w"]<.8:continue
        if any(abs(q["projection"]-anchor["projection"])>.2 for q in run):continue
        k=1-anchor["projection"]/e.distance
        if k<.6:continue
        x=anchor["x"]+(anchor["w"] if sign>0 else 0)
        u=round((e.eye+(x-e.eye)/k)*e.sx)
        v=e.h-(e.alt+(roof["top"]-e.alt)/k)*e.sy
        xx=u+sign*np.arange(-round(anchor["w"]*e.sx/k)+2,round(span*e.sx/k))
        xx=xx[(xx>=0)&(xx<e.w)]
        if len(xx)<16:continue
        edge=e.valid[:,xx].argmax(axis=0)
        support=(edge>5)&(edge<.35*e.h)
        if sum(support&((xx-u)*sign>=0))<4 or sum(support&((xx-u)*sign<0))<10:continue
        line=edge[support]
        top=float(np.median(line))
        if np.percentile(abs(line-top),85)>.24*e.sy or abs(top-v)>.7*e.sy:continue
        if e.valid[:max(0,int(top-.3*e.sy)),xx].any():continue
        h=e.alt+((e.h-top)/e.sy-e.alt)*k
        if not .65<e.wall["height"]-h or h<2:continue
        l=min(s["x"] for s in run+[anchor])
        end=l+span+anchor["w"]
        if any(p["x"]<end and p["x"]+p["w"]>l and p["y"]+p["h"]>h-.05
               for p in [q for q in parts if q.get("assembly")]+r.get("details",[])):continue
        new=deepcopy(g)
        dst=new["design"]["relief"]["strips"]
        for j,q in enumerate((dst if sign<0 else dst[::-1])[:len(run)+1]):
            q["roof"]=dict(roof,top=h,inferred=j<len(run),source="shared measured eave")
        new["localOnly"]=True
        yield "Extend and register terminal eave",new

METHODS.append(eave_alignment)


def rear_eaves(e,g,parts):
    """Compare a nominal back roof with a continuous roof at measured end heights"""
    strips=g["design"].get("relief",{}).get("strips",[])
    if not strips or len(e.geo["footprint"])!=4 or e.wall.get("height_source")=="manual":return
    width=g["sourceWidth"]
    height=g["sourceHeight"]
    pitch=g["design"]["pitch"]
    caps=[]
    for end,ordered in ((0.,strips),(width,strips[::-1])):
        roof=ordered[0].get("roof")
        if not roof or not .55<height-roof["top"]<3*pitch:continue
        support=0.
        for s in ordered:
            r=s.get("roof")
            if not r or abs(r["top"]-roof["top"])>.5:break
            if not r.get("inferred"):support+=s["w"]
        if support<.75:continue
        caps.append((end,roof["top"]))
    if not caps:return
    for ramp in (1.,2.):
        # Extend the end plateau, then transition to the common rear
        # elevation. The measured street-side strips remain untouched.
        pts={0.:height,width:height}
        for end,h in caps:
            sign=1 if end==0 else -1
            span=min(width*.23,pitch*ramp)
            pts[end]=h
            pts[end+sign*span]=h
            pts[end+sign*span*2]=height
        new=deepcopy(g)
        new["design"]["relief"]["rearEaves"]=[dict(x=x,h=h,inferred=True) for x,h in sorted(pts.items())]
        new["localOnly"]=True
        yield "Return roof plateau",new


def continuous_ridge(e,g,parts):
    """Fit a continuous back roof constrained by measured front plateaus"""
    yield from rear_eaves(e,g,parts)
    if len(e.geo["footprint"])!=4 or e.wall.get("height_source")=="manual":return
    strips=g["design"].get("relief",{}).get("strips",[])
    width=g["sourceWidth"]
    if not strips or len(strips)>120:return
    pitch=g["design"]["pitch"]
    height=g["sourceHeight"]
    samples=[(q["x"]+.5*q["w"],q["roof"]["top"],q["w"]) for q in strips
             if q.get("roof") and not q["roof"].get("inferred")]
    if sum(w for _,_,w in samples)<width*.45:return
    if not any(.5<height-h<3*pitch for _,h,_ in samples):return
    # A robust local median suppresses isolated dormers. Keep the prior
    # outside the reach of measured anchors and limit slopes in both directions.
    xx=np.array(sorted({0.,width,*[x for x,_,_ in samples]}))
    hh=[]
    for x in xx:
        weights=sorted((h,w*max(0.,1-abs(x-u)/(2*pitch))) for u,h,w in samples)
        total=sum(w for _,w in weights)
        mid=.5*total
        value=height
        if total>.65:
            for h,w in weights:
                mid-=w
                if mid<=0:
                    value=h
                    break
        hh.append(float(np.clip(value,height-3*pitch,height+pitch)))
    for order in (range(1,len(xx)),range(len(xx)-2,-1,-1)):
        for i in order:
            j=i-order.step
            hh[i]=min(hh[i],hh[j]+.65*abs(xx[i]-xx[j]))
    c=deepcopy(g)
    c["localOnly"]=True
    c["design"]["relief"]["rearEaves"]=[dict(x=float(x),h=float(h),inferred=True) for x,h in zip(xx,hh)]
    yield "Continuous rear roof",c

METHODS.append(continuous_ridge)


def corner_rays(e,pitch):
    """Trace repeated transverse slab ends that terminate at a wall boundary."""
    sign=1 if e.eye*e.sx>e.w else -1 if e.eye<0 else 0
    if not sign:return
    edge=e.w if sign>0 else 0
    candidates=[]
    for x,y,u,v,z in sloping_rays(e):
        if abs(x-edge)>.85*e.sx or not 1.45<z<min(3.6,e.distance-.1):continue
        if not 1.2*e.sx<abs(u-edge)<5.5*e.sx:continue
        depth=z/(1-z/e.distance)
        if not 1.5<depth<4.8:continue
        # The transverse edge must meet a horizontal lip facing the viewer.
        a,b=sorted([round(u),round(u-sign*1.25*e.sx)])
        t=round(v)
        if min(a,t-5,e.w-b,e.h-t-6)<0:continue
        if not e.valid[t-5:t+6,a:b].all():continue
        band=e.gray[t-5:t+6,a:b].astype(float)
        score=float(np.abs(np.median(band[4:]-band[:-4],axis=1)).max())
        if score>12:candidates.append((u,v,depth,score))
    best=[]
    for u,v,depth,_ in candidates:
        levels={}
        for q in candidates:
            j=round((q[1]-v)/pitch)
            if abs(q[0]-u)>.65*e.sx or abs(q[2]-depth)>.75 or abs(q[1]-v-j*pitch)>.16*pitch:continue
            if j not in levels or levels[j][3]<q[3]:levels[j]=q
        if len(levels)>len(best):best=list(levels.values())
    if len(best)>=4:yield sign,best


def turned_terraces(e,g,parts):
    """Compete an inset corner with transverse balcony slabs against a blank wall"""
    r=g["design"].get("relief")
    if not r or r.get("overhang"):return
    for sign,rows in corner_rays(e,g["design"]["pitch"]*e.sy):
        side=float(np.median([q[0] for q in rows]))/e.sx
        depth=float(np.median([q[2] for q in rows]))
        for width in (1.2,1.65):
            x=min(side,side-sign*width)
            boundary=side-sign*width
            if x<0 or x+width>e.wall["width"]:continue
            def crosses(p):
                return (p["x"]+p["w"]>boundary if sign>0 else p["x"]<boundary)
            if any(crosses(p) for p in parts if p.get("assembly")):continue
            if any(crosses(p) for p in r.get("details",[])):continue
            if any(abs(s["projection"])>.25 or s.get("roof",{}).get("cover") for s in r["strips"] if crosses(s)):continue
            new=deepcopy(g)
            relief=new["design"]["relief"]
            strips=[]
            for s in relief["strips"]:
                if not crosses(s):
                    strips.append(s)
                    continue
                if s["x"]<boundary<s["x"]+s["w"]:
                    left=dict(s,w=boundary-s["x"])
                    right=dict(s,x=boundary,w=s["x"]+s["w"]-boundary)
                    strips.append(left if sign>0 else right)
                    s=right if sign>0 else left
                strips.append(dict(s,projection=-depth,estimated=True,source="turned terrace recess"))
            relief["strips"]=sorted(strips,key=lambda q:q["x"])
            dst=relief.setdefault("details",[])
            for u,v,_,score in rows:
                y=(e.h-v)/e.sy
                if y<.5 or y+1.15>e.wall["height"]:continue
                l,t=sorted((round(u),round(u-sign*.95*e.sx)))
                color=tone(np.median(e.image[round(v)-2:round(v)+2,l:t],axis=(0,1)))
                dst.append(dict(kind="terrace",x=x,y=y,z=-depth,w=width,h=1.1,d=depth,
                           color=color,estimated=True,turned=True))
            if len(dst)>=len(r.get("details",[]))+4:
                new["localOnly"]=True
                yield "Recess with turned balconies",new

METHODS.append(turned_terraces)


def corner_extensions(e,g,parts):
    """Recover missing corner levels using paired front and receding edges"""
    terraces=sorted((p for p in g["design"].get("relief",{}).get("details",[])
                     if p.get("turned") and p["kind"]=="terrace"),key=lambda p:p["y"])
    if len(terraces)<4:return
    q=terraces[0]
    sign=1 if e.eye>q["x"] else -1
    pitch=float(np.median(np.diff([p["y"] for p in terraces])))
    if not 2.2<pitch<4.2:return
    edge=q["x"]+(q["w"] if sign>0 else 0)
    x=np.linspace(q["x"]+.12,q["x"]+q["w"]-.12,19)
    z=np.linspace(q["z"]*.92,q["z"]*.08,23)
    k=1-z/e.distance
    xf=np.rint(x*e.sx).astype(int)
    xs=np.rint((e.eye+(edge-e.eye)/k)*e.sx).astype(int)
    if min(xf.min(),xs.min())<0 or max(xf.max(),xs.max())>=e.w:return
    new=deepcopy(g)
    dst=new["design"]["relief"]["details"]
    for j in range(1,6):
        base=q["y"]-pitch*j
        if base<1.6:break
        best=None
        for v in range(round(e.h-(base+.23*pitch)*e.sy),round(e.h-(base-.23*pitch)*e.sy)):
            vs=np.rint(e.h-(e.alt+((e.h-v)/e.sy-e.alt)/k)*e.sy).astype(int)
            if min(v,vs.min())<6 or max(v,vs.max())>=e.h-6:continue
            if not (e.valid[v-5:v+6,xf].all() and e.valid[vs,xs].all()):continue
            front=e.gray[v-3,xf].astype(float)-e.gray[v+3,xf]
            side=e.gray[vs-3,xs].astype(float)-e.gray[vs+3,xs]
            a,b=float(np.median(front)),float(np.median(side))
            if abs(a)<18 or abs(b)<9:continue
            score=min(abs(a),60)+min(abs(b),50)-abs(v-e.h+base*e.sy)
            if best is None or score>best[0]:best=score,v,a
        if best is None:continue
        _,v,a=best
        if a<0:v+=round(.16*e.sy)
        h=(e.h-v)/e.sy
        if any(abs(h-p["y"])<.6*pitch for p in dst if p.get("turned")):continue
        color=tone(np.median(e.image[v-2,xf],axis=0))
        dst.append(dict(q,y=h,color=color))
        yield "Continue a turned terrace",deepcopy(new)

METHODS.append(corner_extensions)


def corner_screens(e,g,parts):
    """Distinguish full-height end screens from open balcony rails"""
    terraces=sorted((p for p in g["design"].get("relief",{}).get("details",[])
                     if p.get("turned") and p["kind"]=="terrace"),key=lambda p:p["y"])
    if len(terraces)<3:return
    new=deepcopy(g)
    dst=new["design"]["relief"]["details"]
    for a,b in zip(terraces,terraces[1:]):
        if not 2.2<b["y"]-a["y"]<4.2:continue
        l,r=[round(x*e.sx) for x in (a["x"],a["x"]+a["w"])]
        t,y=[round(e.h-v*e.sy) for v in (b["y"],a["y"])]
        pad=max(2,(r-l)//6)
        if min(t,e.h-y,l-pad,e.w-r-pad)<2:continue
        if not e.valid[t:y,l+pad:r-pad].all():continue
        img=e.image[t+4:y-4,l+pad:r-pad]
        if img.size<90:continue
        color=np.median(img,axis=(0,1))
        err=np.abs(img.astype(float)-color).mean(axis=2)
        if np.percentile(err,75)>17:continue
        # The central colour must persist from the sill to the slab above,
        # and end against a different material on both lateral edges.
        if (np.median(err,axis=1)<18).mean()<.87:continue
        def boundary(x,sign):
            for shift in range(0,2*pad+1):
                u=x+sign*shift
                lo,hi=sorted((u,u+sign*pad))
                if lo<0 or hi>e.w or not e.valid[t+4:y-4,lo:hi].all():break
                if np.median(np.abs(e.image[t+4:y-4,lo:hi].astype(float)-color))>=19:return u
        left,right=boundary(l,-1),boundary(r,1)
        if left is None or right is None:continue
        dst.append(dict(kind="screen",x=left/e.sx,y=a["y"],z=-.09,w=(right-left)/e.sx,
                        h=b["y"]-a["y"]+.13,d=.18,color=tone(color),estimated=True))
        new["localOnly"]=True
        yield "Full-height terrace cheek",deepcopy(new)

METHODS.append(corner_screens)


def turned_guard(e,p):
    """Sample a balustrade on its actual side plane, including two control strips."""
    edge=p["x"]+(p["w"] if e.eye>p["x"] else 0)
    k=1-np.linspace(p["z"]*.86,p["z"]*.14,25)/e.distance
    u=np.rint((e.eye+(edge-e.eye)/k)*e.sx).astype(int)
    levels=p["y"]+np.array([-.35,.4,.6,.8,1.35])[:,None]
    v=np.rint(e.h-(e.alt+(levels-e.alt)/k)*e.sy).astype(int)
    if min(u.min(),v.min(),e.w-1-u.max(),e.h-1-v.max())<0 or not e.valid[v,u].all():return
    patch=e.image[v,u].astype(float)
    tint=np.median(patch[1:4],axis=(0,1))
    if np.median(np.abs(patch[1:4]-tint))>23:return
    control=np.median(patch[[0,4]],axis=1)
    if np.linalg.norm(control-tint,axis=1).max()<25:return
    if tint[0]-tint[2]<12 and tint[0]-control[:,0].mean()<24:return
    return tone(tint)


def glazed_returns(e,g,parts):
    """Choose open rails or tinted side infill from receding guard bands"""
    details=g["design"].get("relief",{}).get("details",[])
    guards=[]
    for p in details:
        if p["kind"]!="terrace" or not p.get("turned"):continue
        color=turned_guard(e,p)
        if not color:continue
        edge=p["x"]+(p["w"] if e.eye>p["x"] else 0)
        guards.append(dict(kind="glazing",x=edge-.018,w=.036,y=p["y"]+.16,h=.85,
                           z=p["z"]+.04,d=p["d"]-.08,color=color,estimated=True))
    if len(guards)<3:return
    new=deepcopy(g)
    new["design"]["relief"]["details"].extend(guards)
    new["localOnly"]=True
    yield "Tinted terrace infill",new


def linked_balconies(e,g,parts):
    """Test continuous U-shaped surrounds joining two projecting slabs"""
    details=g["design"].get("relief",{}).get("details",[])
    floors=sorted((q for q in details if q.get("turned") and q["kind"]=="terrace"),key=lambda q:q["y"])
    if len(floors)<2:return
    links=[]
    for a,b in zip(floors,floors[1:]):
        if not 2.2<b["y"]-a["y"]<4.2:continue
        color=np.array([list(bytes.fromhex(q["color"][1:]))[::-1] for q in (a,b)],float)
        if np.linalg.norm(color[0]-color[1])>32 or min(np.ptp(color,axis=1))<40:continue
        # A matching painted upright must be visible along the outer rear
        # edge before connecting the slabs. Test its full storey height.
        edge=a["x"]+(a["w"] if e.eye>a["x"] else 0)
        chroma=color.mean(axis=0)
        chroma-=chroma.mean()
        best=None
        for depth in np.linspace(a["d"]*.76,min(a["d"]*1.14,4.8),18):
            k=1+depth/e.distance
            u=round((e.eye+(edge-e.eye)/k)*e.sx)
            levels=np.linspace(a["y"]+.25,b["y"]-.15,27)
            v=np.rint(e.h-(e.alt+(levels-e.alt)/k)*e.sy).astype(int)
            if min(u,v.min(),e.h-v.max(),e.w-u)<3 or not e.valid[v,u].all():continue
            pixels=e.image[v,u].astype(float)
            pixels-=pixels.mean(axis=1,keepdims=True)
            support=float(np.mean(pixels@chroma>.33*(chroma@chroma)))
            if support>.58 and (best is None or support>best[0]):best=support,float(depth)
        if not best:continue
        links.append(dict(kind="screen",x=a["x"],w=a["w"],y=a["y"],h=b["y"]-a["y"]+.14,
                          z=-min(best[1],a["d"]),d=.18,color=a["color"],estimated=True))
    if not links:return
    for new in [deepcopy(g)]+[c for _,c in glazed_returns(e,g,parts)]:
        new["design"]["relief"]["details"].extend(links)
        new["localOnly"]=True
        yield "Painted terrace loop",new


def guard_support(e,g,c):
    """Check proposed side panels on their visible plane against flanking pixels."""
    old=g["design"]["relief"]["details"]
    score=0.
    for p in c["design"]["relief"]["details"]:
        if p in old or p["kind"] not in ("screen","glazing"):continue
        side=p["x"]+(p["w"] if e.eye>p["x"] else 0)
        rgb=np.array(list(bytes.fromhex(p["color"][1:]))[::-1],float)
        chroma=rgb-rgb.mean()
        norm=np.linalg.norm(chroma)
        if norm<8:continue
        if p["kind"]=="screen":
            v=p["y"]+p["h"]*np.linspace(.1,.9,28)
            k=1-(p["z"]+.5*p["d"])/e.distance
            y=np.rint(e.h-(e.alt+(v-e.alt)/k)*e.sy).astype(int)
            x=np.full_like(y,round((e.eye+(side-e.eye)/k)*e.sx))
            delta=(5 if e.eye>side else -5,0)
        else:
            k=1-(p["z"]+np.linspace(.1,.9,28)*p["d"])/e.distance
            x=np.rint((e.eye+(side-e.eye)/k)*e.sx).astype(int)
            y=np.rint(e.h-(e.alt+(p["y"]+.5*p["h"]-e.alt)/k)*e.sy).astype(int)
            delta=(0,round(.86*e.sy))
        u,v=x-delta[0],y-delta[1]
        if min(x.min(),u.min(),y.min(),v.min())<0 or max(x.max(),u.max())>=e.w or max(y.max(),v.max())>=e.h:continue
        mask=e.valid[y,x]&e.valid[v,u]
        if mask.sum()<18:continue
        contrast=(e.image[y,x].astype(float)-e.image[v,u])@chroma/norm
        score+=float(np.clip(np.median(contrast[mask])/55,0,1))*(.36 if p["kind"]=="screen" else .075)
    return min(.6,score)


def guard_planes(e,g,parts):
    """Compete open, glazed and linked guards with projected colour boundaries"""
    for detector in (glazed_returns,linked_balconies):
        for name,c in detector(e,g,parts):
            if guard_support(e,g,c)>.08:yield name,c

METHODS.append(guard_planes)


def side_access(e,g,parts):
    """Project access bays onto the perpendicular wall inside a turned balcony"""
    details=g["design"].get("relief",{}).get("details",[])
    floors=[p for p in details if p.get("turned") and p["kind"]=="terrace"]
    if len(floors)<3:return
    proposals=[]
    for p in floors:
        sign=1 if e.eye>p["x"] else -1
        x=p["x"]+(p["w"] if sign<0 else 0)
        z=np.linspace(.15,p["d"]-.15,40)
        k=1+z/e.distance
        u=np.rint((e.eye+(x-e.eye)/k)*e.sx).astype(int)
        yy=np.linspace(1.34,2.24,12)
        v=np.rint(e.h-(e.alt+(p["y"]+yy[:,None]-e.alt)/k)*e.sy).astype(int)
        if min(u.min(),v.min(),e.w-u.max(),e.h-v.max())<1:continue
        region=e.valid[v,u]&e.target[v,u]
        shade=e.gray[v,u].astype(float)
        # Discard rays intercepted by opaque end screens.
        for q in details:
            if q["kind"]!="screen" or abs(q["z"])>.25 or abs(q["y"]-p["y"])>.25:continue
            region[:,(u>=q["x"]*e.sx)&(u<=(q["x"]+q["w"])*e.sx)]=False
        dark=region&(shade<np.percentile(shade,75)-22)
        selected=(dark.mean(axis=0)>.55).astype(np.uint8)
        runs=np.flatnonzero(np.diff(np.r_[0,selected,0])).reshape(-1,2)
        if not len(runs):continue
        a,b=max(runs,key=lambda t:t[1]-t[0])
        if z[b-1]-z[a]<.46:continue
        pixels=e.image[v,u][:,a:b]
        color=tone(np.median(pixels[dark[:,a:b]],axis=0))
        proposals.append((p,x,sign,float(z[a]),float(z[b-1]),color))
    if len(proposals)<2:return
    for full in (False,True):
        new=deepcopy(g)
        dst=new["design"]["relief"]["details"]
        for p,x,sign,start,stop,color in proposals:
            span=max(.86,stop-start+.11)
            if full:span=max(span,.7*p["d"])
            lo=max(.08,min((start+stop-span)/2,p["d"]-span-.08))
            y=p["y"]+.17
            for z,d,t,h,w,c in [(-lo-span,span,y,2.14,.033,color),
                                 (-lo-span,.07,y,2.14,.08,"#45464a"),
                                 (-lo-.07,.07,y,2.14,.08,"#45464a"),
                                 (-lo-span,span,y+2.10,.07,.08,"#444749")]:
                dst.append(dict(kind="sideLight",x=x if sign>0 else x-w,w=w,z=z,d=d,y=t,h=h,
                                color=c,estimated=True))
        new["localOnly"]=True
        yield "Framed side access",new

METHODS.append(side_access)


def slab_tracks(e,g,parts):
    """Align the side edges of a shallow balcony run independently of storey phase"""
    from collections import defaultdict
    groups=defaultdict(list)
    for p in parts:
        if p.get("assembly") and p["rail"] and p["d"]<.45 and not p["angle"] and p["style"]!="bow":
            groups[p["bay"]].append(p)
    if not any(len(group)>=5 for group in groups.values()):return
    rays=list(sloping_rays(e))
    for bay,group in groups.items():
        if len(group)<5:continue
        p=group[0]
        plane=p["plane"]
        k=1-(plane+p["d"])/e.distance
        if k<.6:continue
        side=p["x"]+(p["w"] if p["x"]<e.eye else 0)
        edge=(e.eye+(side-e.eye)/k)*e.sx
        close=[r for r in rays if abs(r[2]-edge)<.55*e.sx]
        if len(close)<4:continue
        best=[]
        for a,b,u,v,z in close:
            matches=[r for r in close if abs(r[4]-z)<.18*z and abs(r[0]-a)<.45*e.sx]
            matched=[]
            for q in group:
                y=e.h-(e.alt+(q["y"]-.14-e.alt)/k)*e.sy
                eligible=[r for r in matches if abs(r[3]-y)<.42*g["design"]["pitch"]*e.sy]
                if eligible:
                    ray=min(eligible,key=lambda r:abs(r[3]-y))
                    if ray not in matched:matched.append(ray)
            if len(matched)>len(best):best=matched
        if len(best)<max(4,.48*len(group)):continue
        depth=float(np.median([r[4] for r in best]))*(1-plane/e.distance)
        if not .65<depth<2.8:continue
        scale=(e.distance-plane-depth)/(e.distance-plane-p["d"])
        if not .7<scale<1:continue
        new=deepcopy(g)
        d=new["design"]
        s=d["stations"][int(bay)]
        s["x"]=e.eye+(s["x"]-e.eye)*scale
        aid,rid=rules.token(d["sequence"],int(bay)).split("/")
        key="side"+bay
        new["assemblies"][key]=dict(g["assemblies"][aid],width=p["w"]*scale,depth=depth)
        d["sequence"]["exceptions"][bay]=key+"/"+rid
        for q in group:
            j=q["cell"].split("-")[-1]
            off=s.setdefault("offsets",{})
            off[j]=off.get(j,0)+(q["y"]+.5*q["h"]-e.alt)*(scale-1)
            s.setdefault("heights",{})[j]=q["h"]*scale
        new["localOnly"]=True
        yield "Depth from registered lateral track",new

METHODS.append(slab_tracks)


def slab_cheeks(e,g,parts):
    """Project full-storey balcony end walls from uniform transverse patches"""
    from collections import defaultdict
    if not g["design"].get("relief"):return
    groups=defaultdict(list)
    for p in parts:
        if p.get("assembly") and p["rail"] and p["d"]>.75 and not p["angle"] and p["style"]!="bow":
            groups[p["bay"]].append(p)
    new=deepcopy(g)
    dst=new["design"]["relief"].setdefault("details",[])
    for group in groups.values():
        if len(group)<3:continue
        floors=sorted(group,key=lambda q:q["y"])
        for p,q in zip(floors,floors[1:]):
            if not 2.1<q["y"]-p["y"]<4.2 or abs(q["d"]-p["d"])>.1:continue
            sign=1 if e.eye>p["x"] else -1
            x=p["x"]+(p["w"] if sign>0 else 0)
            k=1-(p["plane"]+np.linspace(.12,p["d"]-.12,19))/e.distance
            if min(k)<.6:continue
            u=np.rint((e.eye+(x-e.eye)/k)*e.sx).astype(int)
            if np.ptp(u)<11:continue
            y=np.linspace(p["y"]+.24,q["y"]-.44,23)
            v=np.rint(e.h-(e.alt+(y[:,None]-e.alt)/k)*e.sy).astype(int)
            delta=max(4,round(np.ptp(u)*.6))
            if min(u.min()-delta,e.w-u.max()-delta,v.min(),e.h-v.max())<1:continue
            if not e.valid[v,u].all():continue
            patch=e.image[v,u].astype(float)
            color=np.median(patch,axis=(0,1))
            if np.percentile(np.abs(patch-color),75)>12:continue
            # A homogeneous patch must end at a projected side boundary.
            controls=[e.image[v,u+j] for j in (-delta,delta) if e.valid[v,u+j].all()]
            if not controls or max(np.median(np.abs(a-color)) for a in controls)<18:continue
            if len(dst)>=320:break
            dst.append(dict(kind="screen",x=x-.05,w=.1,z=p["plane"],d=p["d"]+.025,
                            y=p["y"]-.13,h=q["y"]-p["y"],color=tone(color),estimated=True))
    if len(dst)>len(g["design"]["relief"].get("details",[])):
        new["localOnly"]=True
        yield "Slab to slab side panel",new

METHODS.append(slab_cheeks)


def missing_platforms(e,g,parts):
    """Test a skipped platform against the projected slab and guard silhouettes"""
    from collections import defaultdict
    groups=defaultdict(dict)
    for p in parts:
        if p.get("assembly") and p["rail"] and p["d"]>.75 and not p["angle"]:
            groups[p["bay"]][int(p["cell"].split("-")[-1])]=p
    for bay,group in groups.items():
        if len(group)<4:continue
        station=g["design"]["stations"][int(bay)]
        for local in station["unknown"]:
            j=station["start"]+local
            if j-1 not in group or j+1 not in group:continue
            p,b=group[j-1],group[j+1]
            y=.5*(p["y"]+b["y"])
            height=.5*(p["h"]+b["h"])
            k=1-(p["plane"]+p["d"])/e.distance
            if k<.6:continue
            u=np.rint((e.eye+(p["x"]+p["w"]*np.linspace(.1,.9,24)-e.eye)/k)*e.sx).astype(int)
            if u.min()<1 or u.max()>=e.w or np.ptp(u)<10:continue
            best=None
            for shift in np.linspace(-.32,.32,17):
                v=round(e.h-(e.alt+(y+shift-e.alt)/k)*e.sy)
                top=round(v-p["railHeight"]*e.sy/k)
                if top<5 or v>=e.h-5 or not e.valid[top-4:v+5,u].all():continue
                def strength(t):
                    a=e.gray[t-4:t+5,u].astype(float)
                    return float(np.abs(np.median(a[3:]-a[:-3],axis=1)).max())
                score=min(strength(v),strength(top))-10*abs(shift)
                if score>11 and (best is None or score>best[0]):best=score,float(shift),v,top
            if not best:continue
            _,shift,v,top=best
            new=deepcopy(g)
            d=new["design"]
            s=d["stations"][int(bay)]
            s["unknown"].remove(local)
            s["colors"][local]=tone(np.median(e.image[top:v,u],axis=(0,1)))
            s.setdefault("heights",{})[str(j)]=height
            s.setdefault("offsets",{})[str(j)]=y+shift+.5*height-d["origin"]-j*d["pitch"]*s.get("pitchScale",1)
            aid,rid=rules.token(d["sequence"],int(bay)).split("/")
            key="platform"+bay
            new["rhythms"][key]=rules.rhythm(["0" if i==local else rules.token(g["rhythms"][rid],i) for i in range(s["count"])])
            d["sequence"]["exceptions"][bay]=aid+"/"+key
            new["observed"]+=1
            new["localOnly"]=True
            yield "Platform and guard in a vacant tier",new

METHODS.append(missing_platforms)


def upper_context(db,key,e):
    from . import store
    row=db.execute("""select m.png,s.labels,s.depth,j.dataset,f.file from scenes s
        join frames f on f.result_key=s.key join masks m on m.key=f.mask_key
        join jobs j on j.id=f.job where s.key=? limit 1""",(key,)).fetchone()
    if not row:return
    def read(field):
        return cv2.imdecode(np.frombuffer(row[field],np.uint8),-1)
    seg=read("png")
    labels=read("labels")
    reject=db.execute("select * from foreground_masks where key=?",(key,)).fetchone()
    if reject and seg is not None:
        blocked=cv2.imdecode(np.frombuffer(reject[1],np.uint8),0)
        if blocked is None:return
        seg[cv2.resize(blocked,seg.shape[::-1],interpolation=cv2.INTER_NEAREST)>0]=0
    root=(store.ROOT/"captures").resolve()
    src=(root/row["dataset"]/row["file"]).resolve()
    if not src.is_relative_to(root) or src.suffix.lower()!=".jpg":return
    photo=cv2.imread(str(src))
    if photo is None or seg is None or labels is None:return
    size=seg.shape[::-1]
    labels=cv2.resize(labels,size,interpolation=cv2.INTER_NEAREST)
    extra=min(1200,round(46*e.sy))
    warp=np.array(e.wall["warp"])@np.array([[1.,0,0],[0,1.,-extra],[0,0,1.]])
    def rectify(a,mode=cv2.INTER_NEAREST):
        return cv2.warpPerspective(a,warp,(e.w,extra+e.h),flags=cv2.WARP_INVERSE_MAP|mode)
    owner=rectify(labels)
    support=rectify(seg)>0
    valid=rectify(np.ones_like(seg))>0
    valid&=warp[2,0]*np.arange(e.w)+warp[2,1]*np.arange(extra+e.h)[:,None]+warp[2,2]>.5
    sky=valid&(owner==0)&~support
    support&=valid&((owner==0)|(owner==e.wall["label"]))
    image=rectify(photo,cv2.INTER_LINEAR)
    sky&=(image[:,:,0]>135)&(image[:,:,0].astype(int)>image[:,:,2].astype(int)-15)
    image[~support]=0
    return image,support,sky,extra

def upper_edge(e):
    _,support,sky,n=e.upper
    # Trace upward from owned pixels. Never bridge another owner's silhouette.
    span=max(3,round(.7*e.sy))
    anchor=e.valid[:span].mean(axis=0)>.55
    absent=~support[:n][::-1]
    end=n-np.argmax(absent,axis=0)
    cols=np.flatnonzero(anchor&(end>span)&(end<n-2*e.sy))
    if not len(cols):return cols,cols
    visible=sky[end[cols][None,:]-np.arange(1,span+1)[:,None],cols].mean(axis=0)>.7
    cols=cols[visible]
    return cols,(n-end[cols])/e.sy


def raised_neighbour(e,g,parts):
    """Trace unowned building pixels above an assumed neighbour to a supported skyline"""
    strips=g["design"].get("relief",{}).get("strips",[])
    if not strips or any(s.get("roof",{}).get("cover") for s in strips):return
    cols,h=upper_edge(e)
    if len(cols)<max(3*e.sx,.09*e.w):return
    center=float(np.median(h))
    voters=cols[np.abs(h-center)<1.25]
    if len(voters)<max(.62*len(cols),2.6*e.sx):return
    if np.ptp(voters)>2*len(voters) or center<4:return
    top=e.wall["height"]+center
    if top>95:return
    new=deepcopy(g)
    r=new["design"]["relief"]
    for s in r["strips"]:
        s["roof"]=dict(top=top,band=.24,lip=.11,color="#72777b",inferred=True,source="extended skyline")
    r["upperSurvey"]=dict(top=top,columns=len(voters),source="unclaimed building against sky")
    new["localOnly"]=True
    yield "Neighbour skyline above default height",new

raised_neighbour.upper=True


def vertical_period(e,columns,extra):
    """Estimate storey pitch from repeated horizontal edges inside the supported region."""
    im,mask,_,n=e.upper
    t=max(0,n-round(extra*e.sy))
    u=columns[::max(1,len(columns)//120)]
    gray=cv2.cvtColor(im[t:n],cv2.COLOR_BGR2GRAY)[:,u].astype(np.float32)
    if len(gray)<5*e.sy:return
    valid=mask[t:n,u]
    diff=gray[2:]-gray[:-2]
    ok=valid[2:]&valid[:-2]
    scores=[]
    for j in range(round(2.35*e.sy),round(4.15*e.sy)):
        take=ok[j:]&ok[:-j]
        a,b=diff[:-j][take],diff[j:][take]
        if len(a)<600:continue
        score=float((a*b).sum()/max(1,np.linalg.norm(a)*np.linalg.norm(b)))
        scores.append((score,j/e.sy))
    if scores:return max(scores)


def tiered_neighbours(e,g,parts):
    """Separate competing skyline plateaus using repeated upper floor edges"""
    strips=g["design"].get("relief",{}).get("strips",[])
    if not strips or any(s.get("roof",{}).get("cover") for s in strips):return
    cols,h=upper_edge(e)
    if len(cols)<3*e.sx:return
    bins=np.bincount(np.rint(h*2).astype(int))
    mass=np.convolve(bins,np.ones(5),mode="same")
    tried=[]
    for j in np.argsort(-mass):
        if len(tried)>=3 or mass[j]<max(.11*e.w,3*e.sx):break
        if j<12 or any(abs(j-k)<6 for k in tried):continue
        tried.append(j)
        region=abs(h-j*.5)<1.25
        voters=cols[region]
        if len(voters)<max(.18*len(cols),3*e.sx) or np.ptp(voters)>2.5*len(voters):continue
        center=float(np.median(h[region]))
        fit=vertical_period(e,voters,center)
        if not fit or fit[0]<.16:continue
        strength,pitch=fit
        top=e.wall["height"]+center
        new=deepcopy(g)
        r=new["design"]["relief"]
        for s in r["strips"]:
            s["roof"]=dict(top=top,band=.24,lip=.11,color="#72777b",inferred=True,source="repeating upper storeys")
        r["upperSurvey"]=dict(top=top,columns=len(voters),source="upper floor consensus",
            pitch=pitch,correlation=strength)
        new["localOnly"]=True
        yield "Repeated storeys to skyline",new

tiered_neighbours.upper=True

METHODS.append(tiered_neighbours)


def upper_components(e,survey):
    im,mask,_,n=e.upper
    start=max(0,n-round((survey["top"]-e.wall["height"])*e.sy))
    gray=cv2.cvtColor(im[start:n],cv2.COLOR_BGR2GRAY)
    valid=mask[start:n].astype(np.uint8)
    local=cv2.blur(gray,(round(e.sx*2.7),round(e.sy*2.7)))
    dark=((gray.astype(float)<local-21)&(valid>0)).astype(np.uint8)
    dark=cv2.morphologyEx(dark,cv2.MORPH_CLOSE,np.ones((4,4),np.uint8))
    for x,y,w,h,area in cv2.connectedComponentsWithStats(dark)[2][1:].tolist():
        if not .55*e.sx<w<3.6*e.sx or not .72*e.sy<h<2.6*e.sy or area<.52*w*h:continue
        if min(x,y,e.w-x-w,len(gray)-y-h)<3:continue
        if not valid[y-3:y+h+3,x-3:x+w+3].all():continue
        color=tone(np.median(im[start+y:start+y+h,x:x+w],axis=(0,1)))
        yield ((x+.5*w)/e.sx,e.wall["height"]+(n-start-y-.5*h)/e.sy,w/e.sx,h/e.sy,color)


def install_upper(e,g,boxes,tag):
    survey=g["design"]["relief"]["upperSurvey"]
    period=survey["pitch"]
    new=deepcopy(g)
    d=new["design"]
    occupied=[]
    for seed in sorted(boxes,key=lambda q:q[0]):
        group={}
        for q in boxes:
            if abs(q[0]-seed[0])>.36 or not .6<q[2]/seed[2]<1.65:continue
            j=round((q[1]-seed[1])/period)
            if abs(q[1]-seed[1]-period*j)>.22*period:continue
            group[j]=q
        if len(group)<3:continue
        rows=list(group.values())
        x,w=map(float,np.median([(q[0],q[2]) for q in rows],axis=0))
        if any(abs(x-u)<.5*(w+v)+.05 for u,v in occupied):continue
        s=next((s for s in d["relief"]["strips"] if s["x"]<=x<s["x"]+s["w"]),None)
        if not s or abs(s["projection"])>.6:continue
        idx=len(d["stations"])
        insert(new,rows,tag,bars=(.5,) if w>1.5 else ())
        if len(d["stations"])==idx:continue
        d["stations"][-1].update(plane=s["projection"],upper=True)
        occupied.append((x,w))
    if occupied:return new


def upper_stacks(e,g,parts):
    """Fit repeated dark openings above the original height on recovered walls"""
    survey=g["design"].get("relief",{}).get("upperSurvey")
    if not survey:return
    new=install_upper(e,g,list(upper_components(e,survey)),"upper")
    if new:yield "Upper aperture runs",new

upper_stacks.upper=True

METHODS.append(upper_stacks)


def cool_apertures(e,survey):
    """Detect cool glazing in pale surrounds even when its luminance matches the wall."""
    im,mask,_,n=e.upper
    t=max(0,n-round((survey["top"]-e.wall["height"])*e.sy))
    img=im[t:n].astype(np.float32)
    blue,green,red=cv2.split(img)
    tint=blue-.5*(green+red)
    reference=cv2.blur(tint,(round(2.4*e.sx),round(2.6*e.sy)))
    valid=mask[t:n]
    selected=((tint>9)&(tint>reference+8)&valid).astype(np.uint8)
    selected=cv2.morphologyEx(selected,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
    for x,y,w,h,area in cv2.connectedComponentsWithStats(selected)[2][1:].tolist():
        if not .48*e.sx<w<2.8*e.sx or not .65*e.sy<h<2.1*e.sy or area<.47*w*h:continue
        if min(x,y,e.w-x-w,len(valid)-y-h)<4 or not valid[y-3:y+h+3,x-3:x+w+3].all():continue
        inner=green[y:y+h,x:x+w]
        rim=[green[y:y+h,x-3:x],green[y:y+h,x+w:x+w+3],green[y-3:y,x:x+w],green[y+h:y+h+3,x:x+w]]
        if sum(float(np.median(a))>np.median(inner)+8 for a in rim)<2:continue
        color=tone(np.median(img[y:y+h,x:x+w],axis=(0,1)))
        yield ((x+.5*w)/e.sx,e.wall["height"]+(n-t-y-.5*h)/e.sy,w/e.sx,h/e.sy,color)


def glass_runs(e,g,parts):
    """Recover upper glazing by chromatic separation from light window surrounds"""
    survey=g["design"].get("relief",{}).get("upperSurvey")
    if not survey:return
    occupied=[p for p in parts if p.get("assembly") and p["y"]>=e.wall["height"]]
    boxes=[q for q in cool_apertures(e,survey) if not any(
           abs(p["x"]+.5*p["w"]-q[0])<.5*(q[2]+p["w"])+.05 for p in occupied)]
    new=install_upper(e,g,boxes,"cool")
    if new:yield "Upper glazed apertures",new

glass_runs.upper=True

METHODS.append(glass_runs)


def matched_upper(e,g,parts):
    """Continue upper stations by matching their own aperture templates across floors"""
    survey=g["design"].get("relief",{}).get("upperSurvey")
    if not survey:return
    im,mask,_,n=e.upper
    gray=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
    new=deepcopy(g)
    d=new["design"]
    width=e.wall["width"]
    from collections import defaultdict
    groups=defaultdict(list)
    for p in parts:
        if p.get("assembly") and not p["rail"] and p["w"]<4 and abs(p["plane"])<.4:
            groups[p["bay"]].append(p)
    used=[p for p in parts if p["role"]=="opening"]
    from .completion import overlaps
    for bay,group in sorted(groups.items(),key=lambda t:-max(p["y"] for p in t[1])):
        p=max(group,key=lambda p:p["y"])
        if p["y"]<e.wall["height"]-7:continue
        w=round(p["w"]*e.sx)
        h=round(p["h"]*e.sy)
        u=round(p["x"]*e.sx)
        if min(w,h)<9 or min(u,e.w-u-w)<8:continue
        templates=[]
        for q in group:
            y=q["y"]+.5*q["h"]
            v=round(n+(e.wall["height"]-y)*e.sy-.5*h)
            if v<4 or v+h+4>=len(mask) or not mask[v-4:v+h+4,u-4:u+w+4].all():continue
            tile=gray[v-4:v+h+4,u-4:u+w+4]
            if tile.std()>12:templates.append((y,tile))
        if not templates:continue
        seed=templates[-1][0]
        rows=[]
        for j in range(-20,21):
            y=seed+j*survey["pitch"]
            if y-p["h"]/2<e.wall["height"] or y+p["h"]/2>survey["top"]-.18:continue
            v=round(n+(e.wall["height"]-y)*e.sy-.5*h)
            radius=round(.55*e.sy)
            if min(v-radius-4,n-v-h-radius-4)<0:continue
            roi=gray[v-radius-4:v+h+radius+4,u-8:u+w+8]
            corr=np.maximum.reduce([cv2.matchTemplate(roi,t,cv2.TM_CCOEFF_NORMED) for _,t in templates[-4:]])
            _,score,_,(x0,y0)=cv2.minMaxLoc(corr)
            if score<.53:continue
            t=v-radius+y0
            if not mask[t:t+h,u:u+w].all():continue
            y=e.wall["height"]+(n-t-.5*h)/e.sy
            cell=dict(p,y=y-.5*p["h"])
            if any(overlaps(cell,q) for q in used):continue
            rows.append((p["x"]+.5*p["w"],y,p["w"],p["h"],tone(np.median(im[t:t+h,u:u+w],axis=(0,1)))))
        if not rows:continue
        idx=len(d["stations"])
        insert(new,rows,"matched",bars=p.get("bars",()))
        if len(d["stations"])==idx:continue
        d["stations"][-1].update(plane=p["plane"],upper=True)
        used.extend(dict(p,y=y-.5*h0) for _,y,_,h0,_ in rows)
    if new["observed"]>g["observed"]:yield "Storey template matches",new

matched_upper.upper=True

METHODS.append(matched_upper)


def upper_terraces(e,g,parts):
    """Continue lower balconies where the projected rail and slab recur as a pair"""
    from .completion import overlaps
    from collections import defaultdict
    survey=g["design"].get("relief",{}).get("upperSurvey")
    if not survey:return
    im,mask,_,n=e.upper
    gray=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
    groups=defaultdict(list)
    used=[p for p in parts if p["role"]=="opening"]
    for p in used:
        if p.get("assembly") and p["rail"] and not p["angle"]:groups[p["bay"]].append(p)
    new=deepcopy(g)
    d=new["design"]
    for bay,group in groups.items():
        if len(group)<2:continue
        p=max(group,key=lambda p:p["y"])
        k=1-(p["plane"]+p["d"])/e.distance
        if k<.6:continue
        l,r=[round((e.eye+(x-e.eye)/k)*e.sx) for x in (p["x"],p["x"]+p["w"])]
        if l<0 or r>=e.w or r-l<14:continue
        level=p["y"]
        period=survey["pitch"]*k
        rows=[]
        for j in range(1,21):
            y=level+period*j
            if y<e.wall["height"]-.22:continue
            if y+p["h"]>survey["top"]:break
            v=round(n+e.h-(e.alt+(y-e.alt)/k)*e.sy)
            rh=round(e.sy*p["railHeight"]/k)
            radius=round(.25*survey["pitch"]*e.sy)
            if min(v-rh-radius-4,n-v-radius-4)<0:continue
            band=gray[v-rh-radius-4:v+radius+5,l:r].astype(float)
            strength=np.abs(np.median(band[4:]-band[:-4],axis=1))
            candidates=[]
            for a in range(2,2*radius+3):
                slab=max(strength[a+rh-2:a+rh+3])
                rail=max(strength[a-2:a+3])
                if min(slab,rail)<9:continue
                t=v+a-2-radius
                if not mask[t-rh-3:t+4,l:r].all():continue
                candidates.append((min(rail,slab)+.3*max(rail,slab)-.55*abs(t-v),t))
            if not candidates:continue
            score,t=max(candidates)
            if score<12:continue
            bottom=e.alt+((n+e.h-t)/e.sy-e.alt)*k
            cell=dict(p,y=bottom)
            if any(overlaps(cell,q) for q in used):continue
            rows.append((p["x"]+.5*p["w"],bottom+.5*p["h"],p["w"],p["h"],
                         tone(np.median(im[t-rh:t,l:r],axis=(0,1)))))
        if len(rows)<2:continue
        idx=len(d["stations"])
        insert(new,rows,"lift")
        if len(d["stations"])==idx:continue
        d["stations"][-1].update(upper=True,plane=p["plane"])
        key="lift"+str(idx)
        new["assemblies"][key]=deepcopy(g["assemblies"][p["assembly"]])
        d["topology"]["exceptions"][str(idx)]=rules.token(d["topology"],int(bay))
        used.extend(dict(p,y=y-.5*h) for _,y,_,h,_ in rows)
    if new["observed"]>g["observed"]:yield "Upper platform and guard pairs",new

upper_terraces.upper=True

METHODS.append(upper_terraces)


def recurring_ledges(e,g,parts):
    """Fit projecting slab runs across upper windows by repeating bright fascia edges"""
    from collections import defaultdict
    survey=g["design"].get("relief",{}).get("upperSurvey")
    if not survey:return
    im,mask,_,n=e.upper
    groups=defaultdict(list)
    for p in parts:
        if p.get("assembly") and p["rail"] and not p["angle"] and p["y"]<e.wall["height"]:
            groups[p["bay"]].append(p)
    gray=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
    new=deepcopy(g)
    dst=new["design"]["relief"].setdefault("details",[])
    count=0
    for group in groups.values():
        if len(group)<2:continue
        p=max(group,key=lambda q:q["y"])
        if p["d"]<.4:continue
        k=1-(p["plane"]+p["d"])/e.distance
        if k<.6:continue
        l,r=[round((e.eye+(x-e.eye)/k)*e.sx) for x in (p["x"],p["x"]+p["w"])]
        if l<0 or r>=e.w or r-l<20:continue
        t=max(0,n-round((survey["top"]-e.wall["height"])*e.sy))
        region=gray[t:n,l:r].astype(float)
        if len(region)<14:continue
        delta=max(3,round(.23*e.sy))
        mid=region[delta:-delta]
        diff=mid-.5*(region[2*delta:]+region[:-2*delta])
        signal=np.median(diff,axis=1)
        signal[~(mask[t+delta:n-delta,l:r].all(axis=1))]=0
        hypotheses=[]
        for peak in np.argsort(-signal)[:12]:
            if signal[peak]<17:break
            pitch=survey["pitch"]*e.sy
            row=[]
            for j in range(-18,19):
                v=round(peak+j*pitch)
                a,b=max(0,v-round(.14*pitch)),min(len(signal),v+round(.14*pitch)+1)
                if b<=a:continue
                idx=int(np.argmax(signal[a:b]))+a
                if signal[idx]<13:continue
                y=e.alt+((n+e.h-t-delta-idx)/e.sy-e.alt)*k
                if y<e.wall["height"] or y>survey["top"]-1.25:continue
                if any(q["kind"]=="terrace" and abs(q["y"]-y)<1.5 and abs(q["x"]-p["x"])<.5 for q in dst):continue
                color=tone(np.median(im[t+delta+idx,l:r],axis=0))
                row.append(dict(kind="terrace",x=p["x"],w=p["w"],d=p["d"],z=p["plane"],
                                y=float(y)-.08,h=1.08,color=color,estimated=True,upper=True))
            hypotheses.append(row)
        row=max(hypotheses,key=len,default=[])
        if len(row)>=3 and len(row)+len(dst)<=320:
            dst.extend(row)
            count+=len(row)
    if count:
        new["localOnly"]=True
        yield "Upper ledges and railings",new

recurring_ledges.upper=True

METHODS.append(recurring_ledges)


def upper_steps(e,g,parts):
    """Split an extended neighbour where separate roof plateaus have independent sky support"""
    r=g["design"].get("relief",{})
    survey=r.get("upperSurvey")
    if not survey:return
    cols,h=upper_edge(e)
    if len(cols)<8*e.sx:return
    height=h+e.wall["height"]
    pitch=survey["pitch"]
    top=survey["top"]
    before=float(np.mean(np.minimum(abs(height-top),3*pitch)))
    choices=[]
    for j in range(round(3*e.sx),len(cols)-round(3*e.sx),max(1,round(.3*e.sx))):
        if cols[j]-cols[j-1]>1.5*e.sx:continue
        a,b=float(np.median(height[:j])),float(np.median(height[j:]))
        if abs(a-b)<pitch or min(a,b)<e.wall["height"]+pitch:continue
        if min(np.mean(abs(height[:j]-a)<.55*pitch),np.mean(abs(height[j:]-b)<.55*pitch))<.55:continue
        after=float(np.mean(np.minimum(abs(height-np.where(cols<cols[j],a,b)),3*pitch)))
        if before-after<.55:continue
        choices.append((after,j,a,b))
    if not choices:return
    after,j,a,b=min(choices)
    edge=float(cols[j]/e.sx)
    new=deepcopy(g)
    dst=new["design"]["relief"]
    split=[]
    for s in dst["strips"]:
        x=s["x"]
        end=x+s["w"]
        if x+.15<edge<end-.15:
            split.extend([dict(s,w=edge-x),dict(s,x=edge,w=end-edge)])
        else:split.append(s)
    for s in split:
        x=s["x"]
        limit=a if x+.5*s["w"]<edge else b
        for p in [*parts,*dst.get("details",[])]:
            if not (p.get("assembly") or p.get("upper")):continue
            if p["x"]<x+s["w"] and p["x"]+p["w"]>x:
                limit=max(limit,p["y"]+p["h"]+.25)
        s["roof"]=dict(s["roof"],top=limit,source="paired skyline plateaus")
    predicted=np.full(len(cols),top)
    for s in split:
        k=1-s["projection"]/e.distance
        if k<.6:return
        x=e.eye+(cols/e.sx-e.eye)*k
        visible=(x>=s["x"])&(x<s["x"]+s["w"])
        predicted[visible]=e.alt+(s["roof"]["top"]-e.alt)/k
    gain=before-float(np.mean(np.minimum(abs(height-predicted),3*pitch)))
    if gain<.5:return
    dst["strips"]=split
    dst["upperSurvey"].update(top=max(q["roof"]["top"] for q in split),skylineGain=gain)
    new["localOnly"]=True
    yield "Independent roof plateaus",new

upper_steps.upper=True

METHODS.append(upper_steps)


def masonry_piers(e,g,parts):
    """Separate continuous masonry piers from pale recessed window strips"""
    r=g["design"].get("relief",{})
    survey=r.get("upperSurvey")
    if not survey:return
    im,mask,_,n=e.upper
    t=max(0,n-round((survey["top"]-e.wall["height"]-1)*e.sy))
    img=im[t:n].astype(np.float32)
    blue,green,red=cv2.split(img)
    # A pier needs repeated warm masonry over several floors and a
    # contrasting neutral flank. Reject isolated awnings and shop signs.
    brick=(red>green+15)&(red>blue+18)&(green>45)&mask[t:n]
    support=mask[t:n].sum(axis=0)
    fraction=brick.sum(axis=0)/np.maximum(1,support)
    flags=(fraction>.62)&(support>5.5*e.sy)
    zones=[]
    for a,b in np.flatnonzero(np.diff(np.r_[0,flags,0])).reshape(-1,2):
        if b-a<.55*e.sx:continue
        side=round(.55*e.sx)
        left,right=fraction[max(0,a-side):a],fraction[b:b+side]
        if all(len(q)<side or np.median(q)>.28 for q in (left,right)):continue
        pixels=img[:,a:b][brick[:,a:b]]
        if not len(pixels):continue
        zones.append((float(a/e.sx),float(b/e.sx),tone(np.median(pixels,axis=0))))
    if len(zones)<2:return
    new=deepcopy(g)
    dst=new["design"]["relief"]
    split=[]
    for s in dst["strips"]:
        cuts=[s["x"],s["x"]+s["w"]]
        for a,b,_ in zones:
            for x in (a,b):
                if cuts[0]+.06<x<cuts[1]-.06:cuts.append(x)
        cuts.sort()
        for a,b in zip(cuts,cuts[1:]):
            q=dict(s,x=a,w=b-a)
            color=next((color for l,h,color in zones if l<.5*(a+b)<h),None)
            if color and abs(s["projection"])<.2:
                q.update(color=color,source="continuous masonry pier",estimated=True)
                if not any(p.get("assembly") and p["x"]<b and p["x"]+p["w"]>a for p in parts):
                    q["projection"]=.15
            split.append(q)
    if sum(s.get("source")=="continuous masonry pier" and s["projection"]==.15 for s in split)<2:return
    dst["strips"]=split
    new["localOnly"]=True
    yield "Independent masonry piers",new

masonry_piers.upper=True

METHODS.append(masonry_piers)


def brick_courses(e,g,parts):
    """Infer continuous floor bands by aligning cross-pier masonry interruptions"""
    r=g["design"].get("relief",{})
    piers=[s for s in r.get("strips",[]) if s.get("source")=="continuous masonry pier"]
    if len(piers)<2:return
    im,mask,_,n=e.upper
    gray=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
    pitch=r["upperSurvey"]["pitch"]*e.sy
    t=max(0,n-round((r["upperSurvey"]["top"]-e.wall["height"])*e.sy))
    img=gray[t:n].astype(float)
    radius=max(3,round(.1*pitch))
    contrast=img[radius:-radius]-.5*(img[2*radius:]+img[:-2*radius])
    votes=[]
    for s in piers:
        l=round((s["x"]+.12)*e.sx)
        h=round((s["x"]+s["w"]-.12)*e.sx)
        if h-l<6:continue
        score=np.median(contrast[:,l:h],axis=1)
        score[~mask[t+radius:n-radius,l:h].all(axis=1)]=0
        for j in np.argsort(-score)[:40]:
            if score[j]<15:break
            if any(q is s and abs(j-i)<pitch*.6 for q,i in votes):continue
            votes.append((s,int(j)))
    if len(votes)<6:return
    new=deepcopy(g)
    dst=new["design"]["relief"].setdefault("details",[])
    count=0
    for s,j in votes:
        if len(dst)>=320:break
        if not any(other is not s and abs(i-j)<pitch*.15 for other,i in votes):continue
        if sum(other is s and abs((i-j)/pitch-round((i-j)/pitch))<.17 for other,i in votes)<3:continue
        k=1-s["projection"]/e.distance
        y=e.alt+((e.h+n-t-radius-j)/e.sy-e.alt)*k
        if y>s["roof"]["top"]-.4:continue
        l,h=[round(x*e.sx) for x in (s["x"],s["x"]+s["w"])]
        color=tone(np.median(im[t+radius+j,l:h],axis=0))
        dst.append(dict(kind="course",x=s["x"],w=s["w"],y=float(y)-.075,h=.15,
                     z=s["projection"]-.02,d=.105,color=color,upper=True,estimated=True))
        count+=1
    if count>=5:
        new["localOnly"]=True
        yield "Aligned floor interruptions",new

brick_courses.upper=True

METHODS.append(brick_courses)


def upper_reprojection(e,g,parts):
    """Prune upper openings contradicted by projected masonry or missing ownership"""
    if not g["design"].get("relief",{}).get("upperSurvey"):return
    im,mask,_,n=e.upper
    gray=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
    new=deepcopy(g)
    d=new["design"]
    removed=0
    for p in parts:
        if not p.get("assembly") or p["rail"]:continue
        station=d["stations"][int(p["bay"])]
        if not station.get("upper"):continue
        k=1-p["plane"]/e.distance
        if k<.6:continue
        l,r=[round((e.eye+(x-e.eye)/k)*e.sx) for x in (p["x"],p["x"]+p["w"])]
        t,b=[round(n+e.h-(e.alt+(y-e.alt)/k)*e.sy) for y in (p["y"]+p["h"],p["y"])]
        reject=min(l,t,e.w-r,len(gray)-b)<0
        if not reject and min(b-t,r-l)>=6:
            reject=mask[t:b,l:r].mean()<.78
            if not reject and min(l,t,e.w-r,len(gray)-b)>=4:
                patch=gray[t:b,l:r]
                rim=np.concatenate([gray[t-4:t,l:r].ravel(),gray[b:b+4,l:r].ravel(),
                                    gray[t:b,l-4:l].ravel(),gray[t:b,r:r+4].ravel()])
                # An opaque, textureless patch with no border is more
                # consistent with masonry than a displaced template.
                reject=patch.std()<12 and abs(float(np.median(patch))-float(np.median(rim)))<9
        if reject:
            station["unknown"].append(int(p["cell"].split("-")[-1])-station["start"])
            removed+=1
    if removed:
        new["observed"]-=removed
        new["localOnly"]=True
        yield "Remove unsupported upper apertures",new

upper_reprojection.upper=True

METHODS.append(upper_reprojection)


def jamb_consensus(profiles,radius):
    """Fit the shift on alternate storeys. Require an improvement on the rest."""
    if len(profiles)<4:return
    data=np.asarray(profiles,float)
    if data.shape[1]!=2*radius+1 or not np.isfinite(data).all():return
    train=np.median(data[::2],axis=0)
    test=data[1::2]
    shift=int(np.argmax(train-1.2*np.abs(np.arange(-radius,radius+1))))-radius
    if not shift:return
    gain=test[:,radius+shift]-test[:,radius]
    if np.median(gain)<5 or np.mean(gain>0)<.66:return
    return shift,float(np.median(gain))


def cross_floor_jambs(e,g,parts):
    """Register upper window jambs against displaced controls on alternate floors"""
    from collections import defaultdict
    if not g["design"].get("relief",{}).get("upperSurvey"):return
    im,mask,_,n=e.upper
    gray=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32)
    groups=defaultdict(list)
    for p in parts:
        if p.get("assembly") and not p["rail"] and g["design"]["stations"][int(p["bay"])].get("upper"):
            groups[p["bay"]].append(p)
    radius=max(3,round(.33*e.sx))
    offsets=np.arange(-radius,radius+1)
    for resize in (False,True):
        new=deepcopy(g)
        d=new["design"]
        gains=[]
        for bay,group in groups.items():
            if len(group)<4:continue
            profiles=[]
            for p in sorted(group,key=lambda q:q["y"]):
                k=1-p["plane"]/e.distance
                if k<.6:continue
                l,r=[round((e.eye+(x-e.eye)/k)*e.sx) for x in (p["x"],p["x"]+p["w"])]
                top,bottom=[round(n+e.h-(e.alt+(y-e.alt)/k)*e.sy)
                            for y in (p["y"]+.82*p["h"],p["y"]+.18*p["h"])]
                if min(l,e.w-1-r)<radius+2 or top<0 or bottom>n or bottom-top<5:continue
                if not mask[top:bottom,l-radius-2:r+radius+3].all():continue
                # A dark reveal should have opposed edge polarity. Suppress
                # internal muntins by using the weaker of the two boundaries.
                line=gray[top:bottom]
                a=l-offsets if resize else l+offsets
                b=r+offsets
                left=np.median(line[:,a-2]-line[:,a+2],axis=0)
                right=np.median(line[:,b+2]-line[:,b-2],axis=0)
                profiles.append(np.minimum(left,right))
            result=jamb_consensus(profiles,radius)
            if not result:continue
            shift,gain=result
            move=shift*(1-group[0]["plane"]/e.distance)/e.sx
            station=d["stations"][int(bay)]
            aid,rid=rules.token(d["sequence"],int(bay)).split("/")
            width=new["assemblies"][aid]["width"]+(2*move if resize else 0)
            center=station["x"]+(0 if resize else move)
            if width<.48 or center-width/2<0 or center+width/2>g["sourceWidth"]:continue
            if resize:
                key="jamb"+bay
                new["assemblies"][key]=dict(new["assemblies"][aid],width=width)
                d["sequence"]["exceptions"][bay]=key+"/"+rid
            else:
                station["x"]=center
            gains.append(gain)
        if gains:
            new["localOnly"]=True
            d["relief"]["upperSurvey"]["jambValidation"]=dict(stacks=len(gains),median=float(np.median(gains)))
            yield ("Resize" if resize else "Translate")+" repeated jambs",new

cross_floor_jambs.upper=True

METHODS.append(cross_floor_jambs)

def skyline_envelope(e,g,parts):
    """Recover an upper wall from contiguous skyline rays without assuming a floor rhythm."""
    r=g["design"].get("relief",{})
    strips=r.get("strips",[])
    if not strips or r.get("upperSurvey") or any(s.get("roof") for s in strips):return
    cols,h=upper_edge(e)
    if len(cols)<max(4*e.sx,.25*e.w):return
    # Hold out alternating metre blocks. Correct rays for the fitted relief
    # before comparing a level eave with a roof split at a structural joint.
    z=e.wall["height"]
    y=z+h
    x=cols/e.sx
    k=np.ones_like(y)
    for s in strips:
        scale=1-s["projection"]/e.distance
        if not .65<scale<1.35:return
        u=e.eye+(x-e.eye)*scale
        hit=(u>=s["x"])&(u<s["x"]+s["w"])
        k[hit]=np.minimum(k[hit],scale) if scale<1 else scale
    world=e.alt+(y-e.alt)*k
    u=e.eye+(x-e.eye)*k
    test=(np.floor(x).astype(int)%2)==1
    image,support,sky,n=e.upper
    # Sky behind other roofs can look like a continuous extension. Require
    # support across the wall, including columns outside the traced samples.
    proposals=[]
    for seam in [None]+[s["x"] for s in strips[1:]]:
        groups=[np.ones(len(x),bool)] if seam is None else [u<seam,u>=seam]
        levels=[]
        for group in groups:
            train=world[group&~test]
            check=world[group&test]
            if min(len(train),len(check))<e.sx:break
            top=float(np.median(train))
            if top<z+4 or top>95 or np.mean(abs(check-top)<1.25)<.78:break
            levels.append(top)
        if len(levels)!=len(groups):continue
        if seam is not None and abs(levels[0]-levels[1])<2:continue
        pred=np.select(groups,levels)
        residual=abs(y-e.alt-(pred-e.alt)/k)
        loss=float(np.mean(np.minimum(residual[test],5)))+.4*(len(levels)-1)
        if loss>1.3:continue
        allowed=True
        for j,top in enumerate(levels):
            a=0 if j==0 else round(seam*e.sx)
            b=e.w if j==len(levels)-1 else round(seam*e.sx)
            t=n-round((top-z)*e.sy)
            if t<0 or a>=b or support[t:n,a:b].mean()<.63 or sky[t:n,a:b].mean()>.04:
                allowed=False
        if allowed:proposals.append((loss,seam,levels))
    if not proposals:return
    loss,seam,levels=min(proposals,key=lambda item:item[0])
    new=deepcopy(g)
    dst=new["design"]["relief"]
    for s in dst["strips"]:
        top=levels[int(seam is not None and s["x"]>=seam)]
        s["roof"]=dict(top=top,band=.22,lip=.08,color="#777979",inferred=True,source="continuous skyline")
    dst["skylineEnvelope"]=dict(levels=levels,joint=seam,validationError=loss,columns=int(test.sum()))
    new["localOnly"]=True
    yield "Skyline envelope without floor extrapolation",new

skyline_envelope.upper=skyline_envelope.protected=True
METHODS.append(skyline_envelope)

def local_window_tracks(e):
    """Assemble local aperture tracks from independent jamb and sill evidence."""
    if e.distance<3 or min(e.sx,e.sy)<7 or e.wall['pixels']<15000:return
    binary=(e.semantic==3)&e.valid
    boxes=[]
    for x,y,w,h,area in cv2.connectedComponentsWithStats(binary.astype('uint8'))[2][1:].tolist():
        if not (.48<w/e.sx<3.6 and .7<h/e.sy<2.6 and area>.62*w*h):continue
        pad=max(2,round(min(e.sx,e.sy)*.16))
        if min(x,y,e.w-x-w,e.h-y-h)<pad or not e.valid[y-pad:y+h+pad,x-pad:x+w+pad].all():continue
        # The semantic mask nominates candidates. Require photographic contrast
        # independently at the opposed jambs and at least one lintel or sill.
        patch=e.gray[y-pad:y+h+pad,x-pad:x+w+pad].astype(float)
        def margins(a):
            p=a[pad:-pad]
            return [float(np.median(np.abs(q[:,:pad].mean(1)-q[:,pad:3*pad].mean(1)))) for q in (p,p[:,::-1])]
        left,right=margins(patch)
        top,bottom=margins(patch.T)
        if min(left,right,max(top,bottom))<12:continue
        boxes.append(((x+w/2)/e.sx,(e.h-y-h/2)/e.sy,w/e.sx,h/e.sy,tone(np.median(e.image[y:y+h,x:x+w],axis=(0,1)))))
    # A horizontal register can be supported even with only one visible floor.
    # Preserve the individual widths and centres. Never extrapolate this row.
    rows=[]
    for seed in boxes:
        row=sorted([p for p in boxes if abs(seed[1]-p[1])<.22 and .62<seed[3]/p[3]<1.6])
        if len(row)>=2 and all(a[0]+a[2]/2+.08<b[0]-b[2]/2 for a,b in zip(row,row[1:])):
            rows.append(row)
    if not rows:return
    chosen=max(rows,key=lambda a:sum(p[2]*p[3] for p in a))
    if sum(w*h for x,y,w,h,c in chosen)*e.sx*e.sy<.4*binary.sum():return
    parts=[]
    for i,(x,y,w,h,color) in enumerate(chosen):
        parts.append(dict(x=x-w/2,y=y-h/2,w=w,h=h,color=color,type='window',z=-.14,d=.08,
                          angle=0,rail=False,bay=str(i),role='opening',frame='#dad8d4',panes=max(1,round(w/.85))))
    return dict(parts=parts,pitch=3.2,localOnly=True,
                wallColor=tone(np.percentile(e.image[e.valid],75,axis=0)))


def framed_components(e):
    """Fit complete orthogonal frames to observed lines around semantic fragments."""
    if e.distance<3 or min(e.sx,e.sy)<7 or e.wall['pixels']<15000:return
    binary=(e.semantic==3)&e.valid
    if not binary.any():return
    gray=cv2.GaussianBlur(e.gray,(3,3),.65)
    gx=np.abs(cv2.Sobel(gray,cv2.CV_32F,1,0))/4
    gy=np.abs(cv2.Sobel(gray,cv2.CV_32F,0,1))/4
    def line(edge,start,end,expected,radius):
        a=max(2,expected-radius)
        b=min(edge.shape[1]-2,expected+radius+1)
        if b<=a or end-start<6:return None
        values=edge[start:end,a:b]
        # Fit on alternate scanlines. Demand a consistent response on the rest.
        strength=np.minimum(values[::2],60).mean(0)
        j=int(np.argmax(strength-1.6*abs(np.arange(a,b)-expected)))
        if strength[j]<15 or np.mean(values[1::2,j]>10)<.55:return None
        return j+a
    boxes=[]
    for x,y,w,h,area in cv2.connectedComponentsWithStats(binary.astype('uint8'))[2][1:].tolist():
        if area<.3*e.sx*e.sy or min(w,h)<7:continue
        l,r=[line(gx,y+h//6,y+h-h//6,k,round(.3*e.sx)) for k in (x,x+w)]
        if l is None or r is None or not .48<(r-l)/e.sx<3.8:continue
        u,v=[line(gy.T,l+1,r-1,k,round(.33*e.sy)) for k in (y,y+h)]
        if u is None or v is None or not .68<(v-u)/e.sy<2.8:continue
        if not e.valid[u-1:v+1,l-1:r+1].all() or binary[u:v,l:r].mean()<.56:continue
        boxes.append((l,u,r,v))
    if not boxes:return
    selected=[]
    for l,u,r,v in sorted(boxes,key=lambda q:(q[2]-q[0])*(q[3]-q[1]),reverse=True):
        if any(min(r,b)-max(l,a)>-2 and min(v,d)-max(u,c)>-2 for a,c,b,d in selected):continue
        selected.append((l,u,r,v))
    # Separate intersecting tracks and retain actual y offsets even for staggered openings.
    parts=[]
    for i,(l,u,r,v) in enumerate(sorted(selected)):
        # A flush sign or rail can imitate an aperture. Require vertical
        # recurrence and locate common jambs using the weaker of the two edges.
        pairs=[]
        for a,c,b,d in selected:
            if (a,c,b,d)==(l,u,r,v) or abs(a-l)+abs(b-r)>=.7*e.sx:continue
            if min(abs(c-v),abs(u-d))<.2*e.sy or min(v,d)>max(u,c):continue
            if abs(a-l)>abs(b-r) and abs(b-r)>.25*e.sx:continue
            q=np.minimum(np.minimum(gx[u:v],60).mean(0),np.minimum(gx[c:d],60).mean(0))
            def jamb(i,j):
                lo=max(2,min(i,j)-round(.25*e.sx))
                hi=min(e.w-1,max(i,j)+round(.25*e.sx)+1)
                return lo+int(np.argmax(q[lo:hi]))
            left,right=jamb(a,l),jamb(b,r)
            if min(q[left],q[right])<14 or right-left<.48*e.sx:continue
            if not e.valid[u:v,left:right].all() or binary[u:v,left:right].mean()<.5:continue
            pairs.append((float(q[left]+q[right]),left,right))
        if not pairs:continue
        _,l,r=max(pairs)
        color=tone(np.median(e.image[u:v,l:r],axis=(0,1)))
        parts.append(dict(x=l/e.sx,y=(e.h-v)/e.sy,w=(r-l)/e.sx,h=(v-u)/e.sy,color=color,type='window',
                          z=-.14,d=.08,angle=0,rail=False,bay=str(i),role='opening',frame='#dad8d4',
                          panes=max(1,round((r-l)/e.sx/.85))))
    if len(parts)<2:return
    return dict(parts=parts,pitch=3.2,localOnly=True,wallColor=tone(np.percentile(e.image[e.valid],75,axis=0)))

def recover_register(db,key,label,geometry,photo,mask,device,camera):
    """Compare independently observed windows to the same shell with no openings."""
    e=Evidence(geometry,photo,mask)
    for detector in (local_window_tracks,framed_components):
        proposal=detector(e)
        if proposal:
            result=validate_register(db,key,label,e,proposal,device,camera)
            if result:return result


def validate_register(db,key,label,e,proposal,device,camera):
    from . import grammar_worker, camera_check, completion
    from contextlib import closing, nullcontext
    geometry,photo,mask=e.geo,e.image,e.valid.astype("uint8")*255
    profiles=grammar_worker.profiles(photo,mask,proposal["parts"],e.wall,device)
    graph=rules.infer(proposal,geometry,profiles)
    graph["localOnly"]=True
    graph["design"]["pitchAssumed"]=True
    for station,p in zip(graph["design"]["stations"],proposal["parts"]):
        station["offsets"]={str(station["start"]):p["y"]+.5*p["h"]-graph["design"]["origin"]-station["start"]*graph["design"]["pitch"]}
    mesh=rules.synthesize(graph,geometry)["parts"]
    if len([p for p in mesh if p.get("role")=="opening"])!=len(profiles):return
    if e.overlap(mesh)<.18 or collision_areas(mesh):return
    shell=[p for p in mesh if p.get("role")!="opening"]
    completed=completion.complete(mesh,geometry,graph["design"]["pitch"],mask)
    src=db.execute("""select dataset,file,valid from frames f join jobs j on f.job=j.id
        join observations o on o.key=f.result_key where f.result_key=? and o.label=? limit 1""",(key,label)).fetchone()
    with (nullcontext(camera) if camera else closing(camera_check.Camera())) as renderer:
        before,raw,filled=renderer.compare(src,geometry,[shell,mesh,completed])
    if not max(raw,filled)<before:return
    return dict(graph=graph,geometry=geometry,scores=dict(register=dict(shell=before,raw=raw,completed=filled)))

def cross_axis_openings(e,g,parts):
    """Locate a missing cell from intersecting jamb and sill tracks across independent bays."""
    if g["design"].get("pitchAssumed"):return
    rects=[]
    for p in parts:
        if p.get("role")!="opening" or p.get("rail") or p.get("inferred") or abs(p.get("plane",0))>.12:continue
        if not .6<p["w"]<3.6 or not .72<p["h"]<2.6:continue
        rects.append((p["x"]+.5*p["w"],p["y"]+.5*p["h"],p))
    if len(rects)<3 or len(rects)>320:return
    occ=e.footprint(parts)
    free=((e.semantic==3)&~occ).astype("uint8")
    proposals=[]
    for x,y,w,h,area in cv2.connectedComponentsWithStats(free)[2][1:].tolist():
        if area<.24*e.sx*e.sy:continue
        u,v=(x+w*.5)/e.sx,(e.h-y-h*.5)/e.sy
        vertical=[(abs(b-v),a,p) for a,b,p in rects if abs(a-u)<.42 and 1.4<abs(b-v)<8]
        lateral=[(abs(a-u),b,p) for a,b,p in rects if abs(b-v)<.36 and 1.<abs(a-u)<9]
        if not vertical or not lateral:continue
        _,cx,donor=min(vertical,key=lambda z:z[0])
        _,cy,row=min(lateral,key=lambda z:z[0])
        width,height=donor["w"],row["h"]
        if abs(height-donor["h"])>.42:continue
        l,r=[round((cx+t*width)*e.sx) for t in (-.5,.5)]
        t,b=[round(e.h-(cy+s*height)*e.sy) for s in (.5,-.5)]
        if min(l,t,e.w-r,e.h-b)<3 or min(r-l,b-t)<7:continue
        if occ[t:b,l:r].any() or e.valid[t:b,l:r].mean()<.8 or free[t:b,l:r].mean()<.42:continue
        # Both sets of edges must be visible. Never complete using a grid alone.
        def witnessed(a,m):
            def response(q,valid):
                contrast=np.abs(q[:,4:8].astype(float)-q[:,:4])*(valid[:,4:8]&valid[:,:4])
                return np.mean(contrast.max(1)>16)
            return min(response(a,m),response(a[:,::-1],m[:,::-1]))
        patch=e.gray[t-3:b+3,l-3:r+3]
        mask=e.valid[t-3:b+3,l-3:r+3]
        if min(witnessed(patch,mask),witnessed(patch.T,mask.T))<.45:continue
        color=tone(np.median(e.image[t:b,l:r][free[t:b,l:r]>0],axis=0))
        candidate=deepcopy(g)
        insert(candidate,[(cx,cy,width,height,color)],"axis",bars=donor.get("bars",()),frame=donor["frame"])
        if candidate["observed"]>g["observed"]:
            proposals.append((area,candidate))
    for _,candidate in sorted(proposals,key=lambda x:-x[0])[:4]:
        yield "Aperture at independent jamb and sill intersection",candidate

cross_axis_openings.protected=True
METHODS.append(cross_axis_openings)

def slab_enclosures(e):
    """Match two bright slab fascias to their intervening full-height return."""
    lines=cv2.createLineSegmentDetector(0).detect(e.gray)[0]
    if lines is None:return
    horizontal=[]
    for a,b,c,d in lines.reshape(-1,4).tolist():
        l,r=sorted((round(a),round(c)))
        if not 1.65*e.sx<r-l<6.2*e.sx or abs(b-d)>.055*(r-l):continue
        y=round((b+d)*.5)
        if min(l,e.w-r,y,e.h-y)<5:continue
        if not e.valid[y-3:y+4,l:r].all():continue
        ys=e.gray[y-4:y+5,l:r].mean(1)
        if np.ptp(ys)<22:continue
        j=int(np.argmax(ys))
        if ys[j]<128:continue
        horizontal.append((l,r,y+j-4))
    horizontal.sort(key=lambda t:t[2])
    seen=[]
    for i,(l,r,t) in enumerate(horizontal):
        for a,b,u in horizontal[i+1:]:
            if u-t>4.1*e.sy:break
            if u-t<2.15*e.sy or abs(l-a)+abs(r-b)>1.25*e.sx:continue
            if min(abs(l-a),abs(r-b))>.28*e.sx:continue
            left,right=max(l,a),min(r,b)
            if right-left<1.6*e.sx:continue
            # Find a continuous vertical rim where the two slab edges terminate.
            patch=e.gray[t+3:u-3,left:right].astype(float)
            if not e.valid[t:u,left:right].all() or patch.mean()>min(e.gray[y,left:right].mean() for y in (t,u))-24:continue
            if (e.semantic[t:u,left:right]==2).mean()>.93:continue
            for sign,x in [(1,right),(-1,left)]:
                if sign*(x-e.eye*e.sx)<.4*e.sx:continue
                rad=max(3,round(.3*e.sx))
                if min(x,e.w-x)<rad+4:continue
                rows=e.gray[t+3:u-3,x-rad:x+rad].astype(float)
                strength=np.minimum(rows[:,2:-2]-rows[:,:-4],rows[:,2:-2]-rows[:,4:])
                support=(strength>10).mean(0)
                j=int(np.argmax(support))
                if support[j]<.33:continue
                end=x-rad+j+2
                if not e.valid[t:u,end-2:end+3].all():continue
                # A return visible in perspective has a broad inside face,
                # with a distinct change at the inner joint.
                width=round(.42*e.sx)
                face=e.image[t+4:u-4, min(end,end-sign*width):max(end,end-sign*width)].astype(float)
                color=np.median(face,axis=(0,1))
                if np.percentile(abs(face-color),70)>25:continue
                if any(abs(x-xx)+abs(t-yy)<.65*e.sx for xx,yy in seen):continue
                seen.append((x,t))
                yield (left if sign>0 else end,end if sign>0 else right,t,u,sign,tone(color))

def enclosed_platforms(e,g,parts):
    """Close the observed end of paired platforms where a slab, rim and guard agree."""
    relief=g["design"].get("relief")
    rails=[p for p in parts if p.get("assembly") and p["rail"] and not p["angle"] and p["d"]>.3]
    if not relief or len(rails)<2:return
    panels=[]
    for l,r,t,u,sign,color in slab_enclosures(e):
        patch=e.gray[t:u,l:r].astype(float)
        rise=len(patch)
        contrast=abs(patch[2:]-patch[:-2])
        guard=(contrast[round(.51*rise):round(.90*rise)]>13).mean(1)
        if (guard>.53).sum()<2:continue
        matches=[]
        for p in rails:
            k=1-(p["d"]+p["plane"])/e.distance
            if k<.6:continue
            end=p["x"]+(p["w"] if sign>0 else 0)
            x=e.eye+(end-e.eye)/k
            err=abs(x-(r if sign>0 else l)/e.sx)
            if err>.46*p["w"] or abs((r-l)/e.sx-p["w"]/k)>1.6:continue
            for q in rails:
                if q["bay"]!=p["bay"] or not 1.9<q["y"]-p["y"]<4.2:continue
                if abs(q["d"]-p["d"])>.1:continue
                dt=abs((e.h-t)/e.sy-e.alt-(q["y"]-.1-e.alt)/k)
                du=abs((e.h-u)/e.sy-e.alt-(p["y"]-.1-e.alt)/k)
                if dt+du>1.75:continue
                matches.append((err+dt+du,p,q,end))
        if not matches:continue
        _,p,q,end=min(matches,key=lambda a:a[0])
        # Back-project the bright nosing onto the plane of the guard.
        # The return may sit inside a slab, but cannot float beyond its edge.
        k=1-(p["d"]+p["plane"]+.025)/e.distance
        rim=r if sign>0 else l
        fit=e.eye+(rim/e.sx-e.eye)*k
        inset=sign*(end-fit)
        if not -.06<inset<.46:continue
        side=e.gray[t+3:u-3,rim-1:rim+2].mean(1)
        flank=e.gray[t+3:u-3,rim+sign*4]
        if np.mean(side-flank>18)<.56:continue
        # A bright rim can be the rear seam of a darker projecting cheek.
        # Compare that topology with a bright front edge inset on the slab.
        sideColor=color
        outer=end
        end=fit
        color=tone(np.median(e.image[t+3:u-3,rim-1:rim+2],axis=(0,1)))
        piece=dict(kind="screen",x=end-.065,w=.13,z=p["plane"],d=p["d"]+.025,
                   y=p["y"]-.13,h=q["y"]-p["y"],color=color,estimated=True)
        if any(s["kind"]=="screen" and abs(s["x"]-piece["x"])<.2 and
               min(s["y"]+s["h"],piece["y"]+piece["h"])-max(s["y"],piece["y"])>.1
               for s in relief.get("details",[])+panels):continue
        if inset>0:
            rear=e.eye+(outer-e.eye)/(1-p["plane"]/e.distance)
            if abs(rear-rim/e.sx)<.25:
                edge=deepcopy(g)
                side=dict(piece,x=outer-.065,color=sideColor)
                edge["design"]["relief"].setdefault("details",[]).append(side)
                edge["localOnly"]=True
                yield "Shaded return with measured inner seam",edge
        panels.append(piece)
    if not panels:return
    for additions in ([[p] for p in panels[:6]]+([panels] if len(panels)>1 else [])):
        new=deepcopy(g)
        new["design"]["relief"].setdefault("details",[]).extend(additions)
        new["localOnly"]=True
        yield "Slab and guard bounded return",new

enclosed_platforms.protected=True
METHODS.append(enclosed_platforms)





