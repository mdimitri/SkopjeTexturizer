"""Choose and extrude independent wall volumes in one building frame.

Coordinates are local metres along the plan edge, above grade and outwards.
Keep each camera's measurements separate throughout proposal and comparison.
"""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import math
import cv2
import numpy as np
from . import volume_parts as vp, volume_grammar as grammar


def frame(ring,i):
    a=np.asarray(ring[i],float)
    b=np.asarray(ring[(i+1)%len(ring)],float)
    width=float(np.linalg.norm(b-a))
    u=(b-a)/max(width,.001)
    return a,np.array([u,[u[1],-u[0]]]),width


def transform(m,i):
    a,b,w=frame(m["ring"],i)
    c,s=math.cos(m["angle"]),math.sin(m["angle"])
    rot=np.array([[c,s],[s,-c]])
    return (a-m["center"])@rot,b@rot,w


def height(m):
    return float(m["grid"]["pitch"]*(m["grid"]["levels"]+m["grid"].get("base",0)))


def parts(m,p,lod):
    origin,axes,w=transform(m,p["face"])
    yaw=math.atan2(-axes[0,1],axes[0,0])
    rows=[]
    def add(x,y,z,a,h,d,color,tag):
        if min(a,h,d)<.006:return
        pos=origin+x*axes[0]+z*axes[1]
        rows.append([float(pos[0]),y,float(pos[1]),a,h,d,color,tag,p["face"],0,yaw])
    for seg in p["segments"]:
        l,r,z=seg["l"],seg["r"],seg["depth"]
        x=(l+r)/2
        top=seg["top"]
        # Each volume is closed at the back, sides, coping and foundation.
        add(x,top/2,z/2-.055,r-l,top,z+.11,seg["color"],"structure")
        add(x,top-.045,z/2,r-l+.016,.09,z+.12,"#837e74","soffit")
        for a,b,color in seg["finish"]:
            add((a+b)/2,top/2,z+.012,b-a,top-.03,.025,color,"wall")
        for y,b,color in p["bands"]:
            if y>=0 and y+b<top:
                add(x,y+b/2,z+.039,r-l,b,.029,color,"band")
    for item in p["cells"]:
        x,y,a,h,z=[item[t] for t in ("x","y","w","h","z")]
        k=item["kind"]
        if k=="deck":
            d=item.get("depth",1.14)
            end=z+d
            add(x,y+.08,z+d/2,a,.16,d,"#b7b0a5","slab")
            guard=item.get("guard")
            add(x,y+1.12,end-.02,a,.068,.07,"#4c4a46","rail")
            if not guard:
                add(x,y+.61,end-.06,a,.87,.12,item.get("apron") or p["base"],"parapet")
            for sign in (-1,1):
                u=x+sign*(a/2-.045)
                add(u,y+1.12,z+d/2,.063,.071,d,"#56504b","rail")
                add(u,y+.61,end-.04,.067,.99,.065,"#55534f","rail")
                if not guard:add(u,y+.61,z+d/2,.092,.89,d,p["base"],"return")
            if guard and not lod:
                n=max(3,round(a/.19))
                for j in range(1,n):add(x-a/2+a*j/n,y+.62,end-.03,.028,.96,.029,"#605d57","rail")
            continue
        entry=k in ("door","shop")
        tag="entry" if entry else "window"
        add(x,y+h/2,z+.065,a,h,.022,item.get("tone") or "#54606a",tag)
        trim="#a8a398" if not entry else "#46494a"
        for sign in (-1,1):
            add(x+sign*(a/2-.034),y+h/2,z+.106,.068,h,.118,trim,"frame")
        add(x,y+h-.035,z+.106,a,.07,.117,trim,"frame")
        add(x,y+.033,z+.113,a+.04,.066,.155,"#bdb8ae","sill")
        bars=item.get("bars") or ([.5] if a>1.3 else [])
        bands=item.get("bands") or []
        if not lod or k=="shaft":
            for t in bars:add(x+(t-.5)*a,y+h/2,z+.093,.045,h,.051,trim,"frame")
            for t in bands:add(x,y+t*h,z+.092,a,.049,.048,trim,"frame")
        if entry and y<.75:
            add(x,y+h+.09,z+.45,a+.22,.094,.92,"#686764","canopy")
    return rows


def assemble(m,boxes,lod):
    groups={p["face"]:p for p in m["volumes"]}
    keep=[]
    for b in boxes:
        p=groups.get(b[8])
        if not p or b[7] in ("roof","roofMesh","dormer") or b[1]-b[4]/2>=p["height"]-.15:
            keep.append(b)
    for p in groups.values():keep.extend(parts(m,p,lod))
    return keep


def intersections(m,v,depth):
    """Inverse perspective map from the measured wall onto an offset plane."""
    i=v["face"]
    a,axes,w=frame(m["ring"],i)
    origin,dirs,_=frame(v["ring"],i)
    if dirs[0]@axes[0]<.95:return
    eye=np.array([v["camera"]["x"],v["camera"]["z"]])
    along,normal=(eye-a)@axes.T
    if normal<=depth+2:return
    def point(x,y):
        u,d=(origin+dirs[0]*x-a)@axes.T
        scale=(normal-depth)/max(1.,normal-d)
        return float(along+(u-along)*scale),float(v["camera"]["y"]+(y-v["camera"]["y"])*scale)
    return point


def partition(q,profile,width,mode):
    """Place structural joints between stacks. Avoid cutting through an opening."""
    cores=[c for c in q["cells"] if c.get("count",1)>=2 or c["kind"] in ("shaft","deck")]
    strips=profile.get("relief",{}).get("strips",[])
    spans=[]
    for s in strips:
        level=min(2.35,max(0.,float(s["projection"])))
        if spans and abs(spans[-1][2]-level)<.32:
            spans[-1][1]=s["x"]+s["w"]
        else:spans.append([s["x"],s["x"]+s["w"],level])
    cuts={0.,width}
    if mode!="flat":
        for l,r,z in spans:
            if r-l>=.95:cuts.update([l,r])
        for c in cores:
            if c["kind"] in ("deck","shaft"):
                cuts.update([c["x"]-.12,c["x"]+c["w"]+.12])
    joints=[0.]
    for x in sorted(cuts):
        if x-joints[-1]<1.05 or x>width-1.05:continue
        if any(c["x"]+.12<x<c["x"]+c["w"]-.12 for c in cores):continue
        joints.append(x)
    joints.append(width)
    for a,b in zip(joints,joints[1:]):
        levels=[(min(r,b)-max(l,a),z) for l,r,z in spans if l<b and r>a]
        z=max(levels,default=(0.,0.))[1]
        key=any(c["kind"] in ("deck","shaft") and a<c["x"]+c["w"]/2<b for c in cores)
        d=.19 if mode=="flat" else .19+z
        if mode=="recess":
            d=.18 if key else min(2.25,max(d,1.14))
        yield a,b,d

def propose(m,v,q,profile,mode):
    i=v["face"]
    if i>=len(m["ring"]) or not q["support"]:return
    width=v["width"]
    _,_,w=frame(m["ring"],i)
    if w<3 or abs(w-width)>.3*w:return
    top=height(m)
    if top<3 or not .72<top/v["height"]<1.38:return
    # A full replacement needs observations reaching both ends. Do not
    # extrapolate a narrow sliver across a much longer unseen facade.
    if sum(r-l for l,r in q["support"])<.64*width:return
    if not q["cells"] or len(q["cells"])<max(3,w*top/90):return
    # Guard against foreground rooflines and implausible multi-level doors.
    if any(c["kind"] in ("door","shop") and c["h"]>2*q["pitch"] for c in q["cells"]):return
    segments=[]
    cells=[]
    level=intersections(m,v,.19)
    if level is None:return
    for l,r,z in partition(q,profile,width,mode):
        point=intersections(m,v,z)
        if point is None:return
        a=segments[-1]["r"] if segments else 0.
        b=w if r==width else min(w,level(r,0)[0])
        if b-a<.25:return
        finish=[]
        for t in q["materials"]:
            if t["axis"]!="x":continue
            u=max(a,point(t["at"],0)[0])
            end=min(b,point(t["at"]+t["width"],0)[0])
            if end-u>.09:finish.append([u,end,t["color"]])
        segments.append(dict(l=a,r=b,depth=z,color=q["base"],top=top,finish=finish))
        for c in q["cells"]:
            if not l<=c["x"]+c["w"]/2<r:continue
            k=c["kind"]
            x,y=point(c["x"],c["y"])
            right,head=point(c["x"]+c["w"],c["y"]+c["h"])
            x=max(a+.035,x)
            right=min(b-.035,right)
            head=min(top-.13,head)
            y=max(.015,y)
            if right-x<.35 or head-y<.43:continue
            if k in ("shop","door") and y>max(q["pitch"]*.48,1.3):k="glass"
            if k=="deck" and (head-y<1.35 or right-x<1.2 or y<.7):continue
            cells.append(dict(c,x=(x+right)/2,w=right-x,y=y,h=head-y,z=z,kind=k))
    if len(cells)<3 or len(cells)<len(q["cells"])*.65:return
    bands=[[level(0,u["at"])[1],u["width"],u["color"]] for u in q["materials"] if u["axis"]=="y"]
    return dict(face=i,origin=vp.address(v),idx=v["idx"],base=q["base"],height=top,width=w,
                segments=segments,bands=bands,cells=cells,mode=mode)


def project(m,boxes,v):
    """Vectorized camera-local projections of the actual generated parts."""
    a,axes,_=frame(v["ring"],v["face"])
    c,s=math.cos(m["angle"]),math.sin(m["angle"])
    rot=np.array([[c,s],[s,-c]])@axes.T
    x,y,z,w,h,d,yaw=np.asarray([b[:6]+[b[10] if len(b)>10 else 0] for b in boxes],float).T
    across,front=(np.stack([x,z],1)@rot+(np.asarray(m["center"])-a)@axes.T).T
    u=np.stack([np.cos(yaw),-np.sin(yaw)],1)@rot
    width=w*abs(u[:,0])+d*abs(u[:,1])
    depth=w*abs(u[:,1])+d*abs(u[:,0])
    scale=v["distance"]/np.maximum(1,v["distance"]-front-depth*.5)
    cx=v["eye"]+(across-v["eye"])*scale
    cy=v["camera"]["y"]+(y-v["camera"]["y"])*scale
    dx=width*scale*.5
    dy=h*scale*.5
    rect=np.stack([(cx-dx)*112/v["width"],(1-(cy+dy)/v["height"])*80,
                   (cx+dx)*112/v["width"],(1-(cy-dy)/v["height"])*80],1)
    return np.rint(rect).astype(int).tolist()


def loss(m,boxes,v,target):
    # Score the foreground of each class separately, so a wall-colored blank
    # cannot win simply because openings cover relatively little area.
    valid,glass,deck,entry,wall=target[:5]
    plane=np.zeros((80,112,3),np.float32)
    plane[:]=.6
    fields=np.zeros((3,80,112),np.float32)
    for b,(l,t,r,u) in zip(boxes,project(m,boxes,v)):
        if r<=0 or u<=0 or l>=112 or t>=80:continue
        region=np.s_[max(0,t):max(t+1,u),max(0,l):max(l+1,r)]
        tag=b[7]
        if tag in ("window","glazing"):fields[0][region]=1.
        elif tag in ("rail","slab","parapet","balcony"):fields[1][region]=1.
        elif tag in ("entry","shop"):fields[2][region]=1.
        elif tag in ("wall","structure","band","panel","pier","return"):
            plane[region]=grammar.rgb(b[6])/255
    use=valid*wall
    color=np.abs(plane-target[5:].transpose(1,2,0)).mean(2)
    losses=[float((use*color).sum()/max(1,use.sum()))]
    for pred,gt in zip(fields,[glass,deck,entry]):
        gl=cv2.GaussianBlur(pred,(3,3),.65)
        overlap=(np.minimum(gl,gt)*valid).sum()
        cost=1-(2*overlap+12)/(((gl+gt)*valid).sum()+12)
        losses.append(float(cost))
    return np.array(losses)


def useful(boxes):
    return [b for b in boxes if b[7] in ("window","glazing","rail","slab","parapet","balcony",
            "entry","shop","wall","structure","band","panel","pier","return")]


def complete(trial,before):
    """Protect whole occupied storeys and prior balcony/entry evidence."""
    def count(k):return sum(b[7] in k for b in before)
    cells=trial["cells"]
    entries=sum(t["kind"] in ("door","shop") for t in cells)
    decks=sum(t["kind"]=="deck" for t in cells)
    windows=sum(max(1,round(c["h"]/3.1)) for c in cells if c["kind"] in ("glass","shaft"))
    if windows<.81*count({"window","glazing"}):return False
    if decks<.68*max(count({"slab"}),count({"balcony"})/4):return False
    if entries<.51*count({"entry","shop"}):return False
    for i in range(math.ceil(trial["height"]/3.1)):
        lo=i*3.1
        openings=sum(b[7] in ("window","glazing","entry","shop") and lo<=b[1]<lo+3.1 for b in before)
        new=sum(c["kind"]!="deck" and c["y"]+.24<lo+3.1 and c["y"]+c["h"]-.24>lo for c in cells)
        if openings>=2 and new<openings*.52:return False
    return True


def solve(m,group,local,path):
    from . import multiview as mv
    if m.get("use") in ("roof","church","construction") or m.get("canopy"):return m
    if m.get("manual") or m.get("alternative") or not group:return m
    if not m.get("ring"):
        m=dict(m,ring=max(group,key=lambda v:v["pixels"])["ring"])
    faces=defaultdict(list)
    for v in group:
        if vp.usable(v) and v["pixels"]>=6000 and v["incidence"]>=.3 and v["coverage"]>=.06:
            faces[v["face"]].append(v)
    if not faces:return m
    original=mv.geometry(m)
    specs=[]
    report=[]
    for i,records in faces.items():
        cams=[]
        seeds=[]
        stations=set()
        for v in sorted(records,key=lambda q:q["pixels"]*q["incidence"],reverse=True):
            key=vp.address(v)
            q=mv.read(path/(key+".json"))
            station=tuple(round(v["camera"][a],1) for a in ("x","z"))
            if station not in stations:
                cams.append((v,np.load(path/(key+".npy")).astype(np.float32)/255))
                stations.add(station)
            if q["independent"] and v["coverage"]>=.3:
                seeds.append((v,q,mv.read(local/(key+".json"))))
        before=useful([b for b in original if b[8]==i])
        if not seeds or not before:continue
        weights=np.asarray([1.55,.47,.23,.09])
        def measure(boxes):
            return np.stack([loss(m,boxes,v,field) for v,field in cams])
        baseline=measure(before)
        best=None
        gain=.024
        tried=0
        for v,q,profile in seeds:
            modes=["flat","planes"]
            if any(c["kind"] in ("shaft","deck") for c in q["cells"]):modes.append("recess")
            for mode in modes:
                trial=propose(m,v,q,profile,mode)
                if not trial or not complete(trial,before):continue
                tried+=1
                current=measure(useful(parts(m,trial,0)))
                delta=baseline-current
                per_camera=delta@weights
                # One conflicting camera may disprove an apparently attractive
                # front view. No pixel masks are shared between viewpoints.
                if per_camera.min()<-.095 or np.mean(delta,axis=0)[0]<-.012:continue
                score=float(.7*per_camera.mean()+.3*np.median(per_camera))
                if score>gain:
                    best=dict(trial,improvement=score,lossBefore=baseline.mean(0).tolist(),
                              lossAfter=current.mean(0).tolist(),checks=[dict(idx=u["idx"],gain=float(x)) for (u,_),x in zip(cams,per_camera)])
                    gain=score
        if best:specs.append(best)
        report.append(dict(face=i,cameras=len(cams),tried=tried,winner=best["mode"] if best else "incumbent"))
    result=dict(m,volumeTrial=dict(faces=report,accepted=len(specs)))
    if specs:result["volumes"]=specs
    return result


def choose(models,views,local,path,cache,workers,report):
    from . import multiview as mv
    cache.mkdir(parents=True,exist_ok=True)
    by_building=defaultdict(list)
    for v in views:by_building[v["osm"]].append(v)
    def visit(k):
        file=cache/(k+".json")
        if not file.exists():
            mv.write(file,solve(models[k],by_building[k],local,path))
        return k,mv.read(file)
    with ThreadPoolExecutor(max(1,min(6,workers))) as pool:
        for i,(k,m) in enumerate(pool.map(visit,list(models)),1):
            models[k]=m
            report("Testing projected volumes "+k,i,len(models))


def run(models,views,job,output,workers,report):
    from . import volume_scan,volume_read,vertical_assembly,roof_review,multiview as mv,store
    root=output/"volumes"
    files={p.name:p for p in (store.home()/"multi"/str(job)/"profiles").glob("*/*.json")}
    views=[v for v in views if v["osm"] in models and vp.usable(v)]
    if not views or not vp.run(views,root/"parts",workers,report):return
    volume_scan.scan(views,root/"parts",files,root/"scan",workers,report)
    volume_read.run(views,root/"parts",root/"scan",root/"reading",workers,report)
    originals=dict(models)
    choose(models,views,root/"scan",root/"reading",root/"tested",workers,report)
    with closing(vertical_assembly.Silhouettes()) as renderer:
        for i,(k,m) in enumerate(models.items()):
            if not m.get("volumes"):continue
            report("Checking rendered structure "+k,i,len(models))
            saved=root/"checked"/(k+".json")
            if not saved.exists():
                result,metrics=roof_review.validate(originals[k],m,[v for v in views if v["osm"]==k],files,renderer)
                trial=dict(m["volumeTrial"],rendered=metrics,accepted=len(result.get("volumes",[])))
                mv.write(saved,dict(result,volumeTrial=trial))
            models[k]=mv.read(saved)
    report("Structural volume checks complete",len(models),len(models))
    refit(models,views,root/"reading",root/"finishes",workers,report)
    from . import surface_refit
    surface_refit.run(models,views,root/"reading",root/"surface",workers,report,files)


def tint(m,boxes):
    """Apply supported color changes to stable box identities at either LOD."""
    from .element_check import key
    finishes=m.get("volumeFinish",{})
    rows=[]
    for b in boxes:
        item=finishes.get(key(b)) if b[8]>=0 else None
        if item:
            b=list(b)
            b[6]=item["color"]
        rows.append(b)
    return rows


def finish(m,group,path):
    """Refit the existing shell using supported per-element material observations.

    Each vote is an independent categorical observation or swatch. Never blend
    camera images or assign a color to a surface behind a different class.
    """
    from . import multiview as mv
    from .element_check import key
    if m.get("manual") or m.get("alternative") or not group:return m
    by_face=defaultdict(list)
    for v in group:
        if v["pixels"]>=12000 and v["incidence"]>=.4 and v["coverage"]>=.12:
            by_face[v["face"]].append(v)
    pending=defaultdict(list)
    original={}
    boxes=mv.geometry(m)
    for face,observations in by_face.items():
        candidates=[b for b in boxes if b[8]==face and b[7] in ("wall","panel","pier","parapet","window","glazing","band") and
                    max(b[3],b[5])>.46 and b[4]>.23]
        if not candidates:continue
        stations=set()
        for v in sorted(observations,key=lambda t:t["pixels"]*t["incidence"],reverse=True):
            station=tuple(round(v["camera"][a],1) for a in ("x","z"))
            if station in stations:continue
            stations.add(station)
            fields=np.load(path/(vp.address(v)+".npy"))
            for b,(l,t,r,d) in zip(candidates,project(m,candidates,v)):
                if d-t<2 or r-l<2 or l<0 or t<0 or r>112 or d>80:continue
                glass=b[7] in ("window","glazing")
                cls=1 if glass else 2 if b[7]=="parapet" else 4
                area=fields[:,t:d,l:r]
                valid=(area[0]>219)&(area[cls]>148)
                if valid.mean()<.63 or valid.sum()<5:continue
                pixels=area[5:,valid].T
                color=np.median(pixels,axis=0)
                if np.median(np.linalg.norm(pixels-color,axis=1))>41:continue
                if glass and color.mean()>158:continue
                if not glass and color.mean()<54:continue
                k=key(b)
                pending[k].append((color,float(valid.mean()*v["incidence"]),v["idx"]))
                original[k]=b
    result={}
    for k,votes in pending.items():
        b=original[k]
        source=grammar.rgb(b[6])
        colors=np.stack([r[0] for r in votes])
        distances=np.linalg.norm(colors[:,None]-colors[None],axis=-1)
        support=distances<39
        j=np.argmax(support@np.array([r[1] for r in votes]))
        count=int(support[j].sum())
        if count*2<=len(votes) or (count==1 and votes[j][1]<.82):continue
        gain=float(np.linalg.norm(colors[j]-source))
        if gain<18:continue
        scale=min(.64 if count>=2 else .33,68/gain)
        target=grammar.hexcolor(source*(1-scale)+colors[j]*scale)
        result[k]=dict(color=target,views=[r[2] for r,ok in zip(votes,support[j]) if ok])
    return dict(m,volumeFinish=result) if result else m


def refit(models,views,path,cache,workers,report):
    from . import multiview as mv
    groups=defaultdict(list)
    for v in views:
        if vp.usable(v):groups[v["osm"]].append(v)
    def visit(k):
        file=cache/(k+".json")
        if not file.exists():
            mv.write(file,finish(models[k],groups[k],path))
        return k,mv.read(file)
    with ThreadPoolExecutor(max(1,min(6,workers))) as pool:
        for i,(k,m) in enumerate(pool.map(visit,list(models)),1):
            models[k]=m
            report("Refitting materials "+k,i,len(models))
