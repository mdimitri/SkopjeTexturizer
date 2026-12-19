"""Compare complete vertical assemblies in each camera, retaining the incumbent on weak evidence."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np
from . import element_check as ec, wall_runs, wing_geometry


def alternatives(cell,width,face):
    yield "current",cell
    if width<1.6:
        return
    if cell.get("solid"):
        if width>2.45 and "plane" in cell:
            for relief in (.64,1.32):
                yield "projecting pier",dict(cell,plane=cell["plane"]+relief,portal=relief)
        return
    span=min(.78,max(.4,face["span"]))
    d=cell["plane"]
    # Each option describes a whole stack, including its ground level and upper termination.
    count=max(1,min(3,round(width/2.5)))
    if cell["kind"] not in ("balcony","loggia"):
        for n in sorted({count,1,2,3}):
            if width/n>=1.36 and width/n<=5.4:
                yield f"{n} openings",dict(cell,kind="glazing",openings=n,span=span)
                yield f"{n} tall lights",dict(cell,kind="glazing",openings=n,span=.7,glassHeight=.64,glassCenter=.49)
        yield "projecting bay",dict(cell,kind="glazing",plane=d+.69,openings=count,span=.72,
            portal=.62,roof=-1.,glassHeight=.6,glassCenter=.51)
        if d>.45:
            yield "set back",dict(cell,plane=max(0,d-.86),openings=count)
    if cell["kind"] in ("balcony","loggia") and width>=1.8:
        # A continuous fascia may conceal a different slab datum or glazing setback.
        # Move the floor, rail and cheek returns together while keeping the roof seat.
        for phase in (-.105,.105):
            yield "offset balcony floors",dict(cell,slabOffset=phase)
        for depth in (.66,1.58):
            yield "balcony depth",dict(cell,deckDepth=depth)
        if cell.get("slabViews",0)>=2:
            yield "enclosed balcony",dict(cell,hood=True,screen=True)
    if 1.8<=width<=6.8:
        for name,role,plane,depth in (("open balcony","balcony",d,.96),
                ("deep loggia","loggia",d,1.42),("projecting terrace","balcony",d+.46,1.32)):
            yield name,dict(cell,kind=role,plane=plane,deckDepth=depth,hood=True,
                            portal=min(.46,plane),roof=min(0.,cell["roof"]))
    if cell.get("entry"):
        return
    if width>=2.15 and cell["kind"]!="pier":
        yield "recessed entrance",dict(cell,entry=dict(width=min(2.35,width*.68),center=.5),
                plane=max(d,.43),portal=.43)


def parts(m,i,cell,left):
    """Use the export generator in wall coordinates. The split roof rescales end-wall storeys."""
    f=m["faces"][i]
    g=m["grid"]
    roof=m.get("splitRoof",{})
    scale=1-roof.get("drop",0)/(g["levels"]*g["pitch"]) if roof.get("face")==i else 1.
    result=[]
    def block(x,y,z,w,h,d,color,tag,tilt=0):
        b=[x,y*scale,z,w,h*scale,d,color,tag,i,tilt,0]
        if ec.kind(b) or (tag=="roof" and tilt and roof.get("face")!=i):
            result.append(b)
    wing_geometry.facade(block,dict(f,program=[cell]),m["widths"][i],g["pitch"],g["levels"],1,left)
    return result


def project(boxes,v,m):
    """Transform from fitted wall coordinates to the individual camera's original wall."""
    i=v["face"]
    ring=np.asarray(m["ring"])
    origin=ring[i]
    unit=(ring[(i+1)%len(ring)]-origin)/m["widths"][i]
    normal=np.array([unit[1],-unit[0]])
    source=np.asarray(v["ring"])
    axis=source[(i+1)%len(source)]-source[i]
    axis=axis/np.linalg.norm(axis)
    out=np.array([axis[1],-axis[0]])
    x,y,z,w,h,d=np.array([b[:6] for b in boxes]).T
    pos=origin-source[i]+x[:,None]*unit+z[:,None]*normal
    along=pos@axis
    front=pos@out
    width=w*abs(unit@axis)+d*abs(normal@axis)
    depth=w*abs(unit@out)+d*abs(normal@out)
    s=v["distance"]/np.maximum(1,v["distance"]-front-depth*.5)
    eye=v["eye"]
    cy=v["camera"]["y"]
    return np.stack([eye+(along-eye)*s,cy+(y-cy)*s,width*s,h*s,s],axis=1)


def sample_finish(rects,boxes,ch,v):
    """Sample smooth, illuminated portions of wall faces. Return a descriptor per camera."""
    mask,gx,gy,lum,a,b=ch
    height,width=mask.shape
    samples=[]
    for (x,y,w,h,_),box in zip(rects,boxes):
        if box[7]!="wall":
            continue
        x1,x2=np.clip(np.array([x-.45*w,x+.45*w])*width/v["width"],0,width).astype(int)
        y1,y2=np.clip((1-np.array([y+.44*h,y-.44*h])/v["height"])*height,0,height).astype(int)
        crop=ch[:,y1:y2:2,x1:x2:2]
        ok=(crop[0]>0)&(crop[1]<.27)&(crop[2]<.27)&(crop[3]>.18)&(crop[3]<.95)
        if ok.sum()>=15:
            flat=crop[3:,ok].T
            samples.append(np.median(flat[flat[:,0]>=np.median(flat[:,0])],axis=0))
    if len(samples)>=2:
        return np.median(samples,axis=0)


def finish(cell,tones):
    if len(tones)<2:
        return
    rgb=np.array(list(bytes.fromhex(cell.get("paint",cell["color"])[1:])),np.uint8)
    lab=cv2.cvtColor(rgb[None,None],cv2.COLOR_RGB2LAB)[0,0].astype(float)
    obs=np.array(tones)*[255,128,128]
    median=np.median(obs,0)
    dist=np.linalg.norm(obs[:,1:]-median[1:],axis=1)
    if (dist<5).sum()<2 or np.median(dist)>5:
        return
    before=np.linalg.norm(obs[:,1:]-lab[1:],axis=1)
    if (before-dist>3).sum()<2 or np.median(before-dist)<4:
        return
    lab[1:]=.25*lab[1:]+.75*median[1:]
    new=cv2.cvtColor(np.rint(lab).astype(np.uint8)[None,None],cv2.COLOR_LAB2RGB)[0,0]
    cell["paint"]="#%02x%02x%02x"%tuple(new)
    cell["assemblyPaintViews"]=len(tones)


def metrics(boxes,values):
    """All components must remain visible for a like-for-like comparison."""
    good=(values[:,0]>.64)&(values[:,8]>.68)
    out={}
    for tag in ("window","balcony","material","entry","roof"):
        use=good & np.array([(ec.kind(b) or "roof")==tag for b in boxes],bool)
        if not use.any():
            continue
        a=values[use]
        if tag in ("window","entry"):
            quality=a[:,1]+.09*np.minimum(1.,a[:,3]*2)
        elif tag=="material":
            quality=np.minimum(1,a[:,4]*7)
        else:
            quality=a[:,2]
        out[tag]=(int(use.sum()),float(quality.mean()))
    return out


def vote(name,base,test,existing):
    """Compare within a camera. Missing projections cannot earn a win."""
    if name=="projecting pier" and "material" in base and "material" in test:
        n,s=base["material"]
        count,t=test["material"]
        if min(n,count)>=3:
            return t-s-.045
    if "window" not in base or "window" not in test:
        return
    if test["window"][1]<.31 or test["window"][0]<base["window"][0]*.45:
        return -.2
    gain=test["window"][1]-base["window"][1]
    if "material" in base:
        if "material" not in test:
            return
        gain+=.34*(test["material"][1]-base["material"][1])
    if "roof" in base and "roof" in test:
        gain+=.15*(test["roof"][1]-base["roof"][1])
    if "balcony" in test:
        n,s=test["balcony"]
        if not existing and (n<2 or s<.43):
            return -.2
        gain+=.68*(s-base.get("balcony",(0,.48))[1])
    elif existing and "balcony" in base:
        return
    if name=="recessed entrance":
        if "entry" not in test:
            return
        if test["entry"][1]<.5:
            return -.2
        gain+=.7*(test["entry"][1]-.46)
    return gain


def select(base,options):
    ranked=[]
    for name,cell,by_view in options[1:]:
        delta=[]
        for idx,b in base.items():
            value=vote(name,b,by_view.get(idx,{}),options[0][1]["kind"] in ("balcony","loggia"))
            if value is not None:
                delta.append((idx,value))
        if len(delta)<2 or len(delta)<.6*sum("window" in b for b in base.values()):
            continue
        gains=np.array([g for _,g in delta])
        score=float(.6*np.median(gains)+.4*gains.mean())
        if (gains>.028).sum()<2 or gains.min()<-.10 or score<.045:
            continue
        ranked.append((score,name,cell,[idx for idx,g in delta if g>0]))
    return sorted(ranked,key=lambda t:-t[0])


def fit_face(m,i,views,pool,device):
    f=m["faces"][i]
    cells=f["program"]
    boxes=[]
    ranges=[]
    groups=[]
    left=0.
    for cell in cells:
        width=m["widths"][i]*cell["fraction"]
        group=[]
        for name,option in alternatives(cell,width,f):
            elements=parts(m,i,option,left)
            if not elements:
                continue
            group.append((name,option,{}))
            ranges.append((len(boxes),len(boxes)+len(elements),group[-1][2]))
            boxes.extend(elements)
        groups.append(group)
        left+=width
    if not boxes:
        return
    tones=defaultdict(list)
    for v,ch in pool.map(ec.evidence,views):
        r=project(boxes,v,m)
        if not f["brick"]:
            offset=0
            for j,group in enumerate(groups):
                if not group:
                    continue
                a,b,_=ranges[offset]
                offset+=len(group)
                tone=sample_finish(r[a:b],boxes[a:b],ch,v)
                if tone is not None:
                    tones[j].append(tone)
        scores=np.vstack([ec.score(r[j:j+2048],ch,v,device,central=True) for j in range(0,len(r),2048)])
        for a,b,target in ranges:
            target[v["idx"]]=metrics(boxes[a:b],scores[a:b])
    for j,group in enumerate(groups):
        if len(group)<2:
            continue
        ranked=select(group[0][2],group)
        decision=dict(tested=len(group),choice="current",gain=0.,photos=[])
        if ranked:
            gain,name,cell,photos=ranked[0]
            cells[j]=cell
            decision.update(choice=name,gain=round(gain,4),photos=photos)
        cells[j]["assembly"]=decision
        finish(cells[j],tones[j])


def envelope(m,observations,device):
    import torch
    from .roof_projection import roof_edges,errors
    height=m["grid"]["pitch"]*m["grid"]["levels"]-m.get("splitRoof",{}).get("drop",0.)
    edges=roof_edges(wall_runs.geometry(m,1),height)
    return errors(edges,m["center"],observations,torch.zeros(1,device=device),device)[:,0].cpu().numpy()


def protect_sky(m,original,group,profiles,device):
    from .roof_projection import landmarks
    observations=[]
    for v in sorted(group,key=lambda v:-v["pixels"]*v["incidence"]):
        p=profiles.get((v["idx"],v["osm"],v["face"]))
        if not p or v["incidence"]<.4 or v["pixels"]<12000:
            continue
        xy=landmarks(v,p)
        if xy is not None and not any(q["idx"]==v["idx"] for q,_ in observations):
            observations.append((v,xy))
        if len(observations)>=16:
            break
    if not observations:
        return
    base=envelope(original,observations,device)
    if "splitRoof" in m:
        # The end-wall profile does not determine how far the paired slabs run.
        cap=m["splitRoof"]
        i=cap["face"]
        extent=min(12.,m["widths"][i]*.68,m["widths"][i-1]*.82,m["widths"][(i+1)%len(m["widths"])]*.82)
        best=None
        for reach in (extent,min(extent*1.12,m["widths"][i-1]*.94,m["widths"][(i+1)%len(m["widths"])]*.94)):
            option=dict(cap,reach=reach)
            trial=envelope(dict(m,splitRoof=option),observations,device)
            cost=trial.mean()+.35*trial.max()+.5*(reach!=extent)
            if best is None or cost<best[0]:
                best=cost,option
        m["splitRoof"]=best[1]
    proposal=envelope(m,observations,device)
    delta=proposal-base
    # Prefer the existing cap where the relief creates new silhouette errors.
    if delta.max()>1. or delta.mean()>.15:
        for i,(before,after) in enumerate(zip(original["faces"],m["faces"])):
            cells=after.get("program",[])
            for j,c in enumerate(cells):
                decision=c.get("assembly",{})
                if decision.get("choice","current")=="current":
                    continue
                prev=before["program"][j]
                for field in ("roof","plane","slope"):
                    c[field]=prev[field]
                if c["kind"]!=prev["kind"] and "loggia" in (c["kind"],prev["kind"]):
                    cells[j]=dict(prev,assembly=dict(decision,choice="current",gain=0.,photos=[]))
                elif decision["choice"] in ("projecting bay","set back","projecting terrace","recessed entrance"):
                    cells[j]=dict(prev,assembly=dict(decision,choice="current",gain=0.,photos=[]))
        if "splitRoof" in m:
            m["splitRoof"]=original["splitRoof"]


class Silhouettes:
    """Final visibility veto using the same instanced geometry and camera as the viewer."""
    def __init__(self):
        self.camera=None

    def close(self):
        if self.camera:
            self.camera.close()

    def compare(self,models,observations):
        from .camera_check import Camera
        from .multiview import geometry
        if not self.camera:
            self.camera=Camera()
            self.camera.start()
            self.camera.page.evaluate("""async()=>{
              const T=await import("three"),{buildingMesh}=await import("/grammar/multiview.js");
              const renderer=new T.WebGLRenderer({antialias:true,powerPreference:"high-performance"});
              renderer.setSize(1280,720);
              const gl=renderer.getContext(),buffer=new Uint8Array(1280*720*4);
              const scene=new T.Scene(),camera=new T.PerspectiveCamera(43,16/9,.1,10000);
              scene.background=new T.Color(0xffffff);
              scene.overrideMaterial=new T.MeshBasicMaterial({color:0});
              window.skyTest=({models,views})=>models.map(model=>{
                const obj=buildingMesh(model);
                scene.add(obj);
                try{return views.map(({c,u})=>{
                  if(gl.isContextLost())throw Error("Lost WebGL context");
                  const rad=Math.PI/180;
                  camera.position.set(c.x,c.y,-c.z);
                  camera.rotation.set(c.pitch*rad,-c.yaw*rad,c.roll*rad,"YXZ");
                  camera.fov=2*Math.atan(Math.tan(c.fov*rad/2)/camera.aspect)/rad;
                  camera.updateProjectionMatrix();
                  renderer.render(scene,camera);
                  gl.readPixels(0,0,1280,720,gl.RGBA,gl.UNSIGNED_BYTE,buffer);
                  return u.map(x=>{
                    for(let y=0;y<720;y++)if(buffer[((719-y)*1280+x)*4]<247)return y;
                    return 720;
                  });
                });}finally{scene.remove(obj);obj.dispose();obj.geometry.dispose();obj.material.dispose();}
              });
            }""")
        data=[dict(center=m["center"],angle=m["angle"],boxes=geometry(m)) for m in models]
        cols=[dict(c=v["camera"],u=xy[0].astype(int).tolist()) for v,xy in observations]
        rows=self.camera.page.evaluate("a=>window.skyTest(a)",dict(models=data,views=cols))
        self.last_lines=rows
        return np.array([[np.median(abs(xy[1]-line)) for (_,xy),line in zip(observations,row)] for row in rows])


def validate_mesh(m,original,group,profiles,renderer):
    from .roof_projection import landmarks
    observations=[]
    for v in sorted(group,key=lambda v:-v["pixels"]*v["incidence"]):
        p=profiles.get((v["idx"],v["osm"],v["face"]))
        if not p or v["pixels"]<12000 or v["incidence"]<.4:
            continue
        xy=landmarks(v,p)
        if xy is not None:
            observations.append((v,xy))
    if not observations:
        return
    observations=observations[:24]
    base,trial=renderer.compare([original,m],observations)
    if np.max(trial-base)>.05 or trial.mean()>base.mean()+.01:
        # Keep the existing envelope and still allow interior opening refinements.
        from copy import deepcopy
        interior=deepcopy(m)
        if "splitRoof" in original:
            interior["splitRoof"]=original["splitRoof"]
        for i,f in enumerate(interior["faces"]):
            for j,c in enumerate(f.get("program",[])):
                a=c.get("assembly")
                if a and a["gain"] and a["choice"] not in ("offset balcony floors","enclosed balcony") and not ("openings" in c and c["kind"]=="glazing" and original["faces"][i]["program"][j]["kind"]=="glazing"):
                    f["program"][j]=dict(original["faces"][i]["program"][j],assembly=dict(a,choice="current",gain=0.,photos=[]))
        # Restore the incumbent photo corrections for all unchanged parts.
        previous=original.get("elementReview",{}).get("items",{})
        interior["elementReview"]["items"].update(previous)
        score=renderer.compare([interior],observations)[0]
        if np.max(score-base)>.05 or score.mean()>base.mean()+.01:
            interior=deepcopy(original)
        return interior


def compare_caps(m,group,profiles,renderer):
    """Change only roof skins and upper retreats. Require a Pareto gain across cameras."""
    from .roof_projection import landmarks
    if m.get("splitRoof") or not any(abs(c.get("roof",0))>.12 for f in m["faces"] for c in f.get("program",[])):
        return
    obs=[]
    for v in sorted(group,key=lambda v:-v["pixels"]*v["incidence"]):
        p=profiles.get((v["idx"],v["osm"],v["face"]))
        if not p or v["pixels"]<12000 or v["incidence"]<.4:
            continue
        xy=landmarks(v,p)
        if xy is not None:
            obs.append((v,xy))
    if len(obs)<2:
        return
    obs=obs[:16]
    options=[m]
    for scale in (.35,.72,1.18):
        options.append(dict(m,faces=[dict(f,roofScale=min(1.25,f.get("roofScale",1.)*scale)) for f in m["faces"]]))
    residual=renderer.compare(options,obs)
    gains=residual[0]-residual
    candidates=[j for j,g in enumerate(gains) if g.min()>=-.01 and g.max()>.9 and g.mean()>.25]
    if candidates:
        winner=max(candidates,key=lambda j:gains[j].mean())
        m["faces"]=options[winner]["faces"]
        m["capReview"]=dict(views=[v["idx"] for v,_ in obs],before=float(residual[0].mean()),
            after=float(residual[winner].mean()))


def run(models,views,job,output,workers,report,device="cuda"):
    from copy import deepcopy
    from . import multiview as mv,store
    root=store.home()/"multi"/str(job)
    files={p.name:p for p in (root/"profiles").glob("*/*.json")}
    groups=defaultdict(list)
    for v in views:
        if v["pixels"]>=6000:
            groups[v["osm"]].append(v)
    from contextlib import closing
    with ThreadPoolExecutor(workers) as pool, closing(Silhouettes()) as renderer:
        for index,(k,m) in enumerate(models.items()):
            report("Comparing 3D vertical assemblies "+k,index,len(models))
            if m.get("inferred") or not m.get("train") or m.get("manual") or m.get("family")!="wall-runs":
                continue
            cache=output/"assemblies"/(k+".json")
            if cache.exists():
                models[k]=mv.read(cache)
                continue
            if m.get("use")=="roof":
                m["canopy"]=dict(source="OSM",supports="inferred")
                m["elementReview"]=dict(items={},counts={})
                mv.write(cache,m)
                continue
            original=deepcopy(m)
            group=groups[k]
            for i,f in enumerate(m["faces"]):
                if not f.get("views") or not f.get("program"):
                    continue
                chosen=wall_runs.independent([v for v in group if v["face"]==i and v["incidence"]>=.4 and v["pixels"]>=12000])[:6]
                if len(chosen)>=2:
                    report(f"Comparing {len(f['program'])} verticals on {k} wall {i}",index,len(models))
                    fit_face(m,i,chosen,pool,device)
            if any(c.get("assembly") for f in m["faces"] for c in f.get("program",[])) or "splitRoof" in m:
                profiles={}
                for v in group:
                    path=files.get(v["scene"]+"-"+str(v["label"])+".json")
                    if path and v.get("pitch"):
                        profiles[v["idx"],k,v["face"]]=mv.read(path)
                if any(c.get("assembly",{}).get("gain") for f in m["faces"] for c in f.get("program",[])) or "splitRoof" in m:
                    protect_sky(m,original,group,profiles,device)
                m["elementReview"]=ec.verify(m,group,mv.raw_geometry(m),pool,device)
                # Re-evaluate the combined mesh. Independent votes may conflict at shared edges.
                def support(model,i):
                    rows=[r for key,r in model.get("elementReview",{}).get("items",{}).items() if key.startswith(str(i)+"/")]
                    return {k:[r["after"] for r in rows if r["kind"]==k and r["action"]!="blank"]
                            for k in ("window","balcony","entry","material")}
                restored=False
                for i,f in enumerate(m["faces"]):
                    if not any(c.get("assembly",{}).get("gain") for c in f.get("program",[])):
                        continue
                    a,b=support(original,i),support(m,i)
                    if any(x and (len(b[tag])<len(x)*.78 or np.mean(b[tag])+.008<np.mean(x)) for tag,x in a.items()):
                        for j,c in enumerate(f["program"]):
                            if c.get("assembly",{}).get("gain"):
                                old=original["faces"][i]["program"][j]
                                f["program"][j]=dict(old,assembly=dict(c["assembly"],choice="current",gain=0.,photos=[]))
                        restored=True
                if restored:
                    m["elementReview"]=ec.verify(m,group,mv.raw_geometry(m),pool,device)
                saved=validate_mesh(m,original,group,profiles,renderer)
                if saved is not None:
                    models[k]=m=saved
                    m["elementReview"]=ec.verify(m,group,mv.raw_geometry(m),pool,device)
                compare_caps(m,group,profiles,renderer)
                if "capReview" in m:
                    m["elementReview"]=ec.verify(m,group,mv.raw_geometry(m),pool,device)
            mv.write(cache,m)
