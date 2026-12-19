"""Height-aware roof registration against the local RGB tile pyramid."""
import math
import hashlib
import cv2
import numpy as np
from ..grammar import satellite as sat
from .survey import PROJ


def available():
    return sat.tiles is not None and (sat.tiles.TILES_DIR/"index.json").exists()


def crop(m):
    origin,shape=sat.outline([PROJ.to_latlon(*p) for p in m["ring"]])
    radius=float(np.max(abs(shape))+19)
    if radius>400:
        return None
    win=sat.window(origin,radius)
    if win is None or not win.image.any():
        return None
    return win,shape


def response(m):
    pair=crop(m)
    if not pair:
        return
    win,shape=pair
    return sat.outline_response(shape,win).tolist()


def prepare(models,cache,pool,report):
    from . import multiview as mv
    if not available():
        return {}
    def get(item):
        k,m=item
        if not m.get("ring"):
            return k,None
        digest=hashlib.sha256(str(m["ring"]).encode()).hexdigest()[:16]
        path=cache/(k+"-"+digest+".json")
        if not path.exists():
            mv.write(path,response(m))
        return k,mv.read(path)
    fields={}
    for i,(k,data) in enumerate(pool.map(get,models.items())):
        report("Registering satellite outlines "+k,i,len(models))
        if data is not None:
            fields[k]=np.asarray(data)
    return fields

def altitude(m):
    return float(m["grid"]["pitch"]*m["grid"]["levels"])


def local_lean(models,fields):
    """Robust consensus in a spatial grid. Clip individual maxima from adjoining roofs."""
    grid=np.mgrid[-.48:.481:.015,-.48:.481:.015].astype(np.float32)
    votes={}
    for k,response in fields.items():
        h=altitude(models[k])
        if h<9:
            continue
        at=grid*h/sat.STEP+len(sat.offsets())//2
        scores=cv2.remap(cv2.GaussianBlur(response,(0,0),2.6),at[0],at[1],cv2.INTER_LINEAR)
        votes[k]=np.clip(scores,-1.,1.5)
    result={}
    if not votes:
        return {k:(sat.lean_at(PROJ.to_latlon(*models[k]["center"])[1]),0.) for k in fields}
    from scipy.spatial import cKDTree
    names=list(votes)
    tree=cKDTree([models[k]["center"] for k in names])
    for k in fields:
        center=models[k]["center"]
        distance,ids=tree.query(center,k=min(72,len(names)))
        neighbors=[(d,names[j]) for d,j in zip(np.atleast_1d(distance),np.atleast_1d(ids)) if d<1250 and names[j]!=k]
        fallback=sat.lean_at(PROJ.to_latlon(*center)[1])
        if len(neighbors)<7:
            result[k]=(fallback,0.)
            continue
        def estimate(rows):
            consensus=np.average([votes[q] for _,q in rows],axis=0,
                                 weights=[1/(1+(d/600)**2) for d,_ in rows])
            y,x=np.unravel_index(consensus.argmax(),consensus.shape)
            return grid[:,y,x].astype(float),float(consensus[y,x])
        broad,strength=estimate(neighbors)
        local,local_score=estimate(neighbors[:22])
        spread=np.linalg.norm(broad-local)*altitude(models[k])
        # Do not average across a possible seam. Prefer the nearer cluster only
        # if its two interleaved halves agree on the shift direction.
        if spread>1.5:
            one,_=estimate(neighbors[:22:2])
            two,_=estimate(neighbors[1:22:2])
            confidence=.45 if np.linalg.norm(one-two)*altitude(models[k])<1.6 else 0.
            result[k]=(local if confidence else broad,confidence if local_score>.26 else 0.)
        else:
            result[k]=(.65*local+.35*broad,1. if strength>.17 else 0.)
    return result


def registration(response,expected):
    x,y=np.meshgrid(sat.offsets(),sat.offsets())
    dist=np.hypot(x-expected[0],y-expected[1])
    # No per-corner warping or independent piece motion.
    if dist.min()>1.35:
        return expected,-1.
    score=np.where(dist<=1.35,cv2.GaussianBlur(response,(0,0),.8)-.32*dist**2,-np.inf)
    j,i=np.unravel_index(score.argmax(),score.shape)
    return np.array([x[j,i],y[j,i]]),float(response[j,i])


def profile(win,gx,gy,a,b):
    # Fit a run of eave positions to gradient peaks normal to the current wall.
    length=np.linalg.norm(b-a)
    if length<2.8:
        return []
    u=(b-a)/length
    normal=np.array([u[1],-u[0]])
    z=np.arange(-2.4,3.8,.24)
    x=np.arange(.12,length,.24)
    at=win.px(a+x[:,None,None]*u+z[None,:,None]*normal).astype(np.float32)
    dx,dy=[cv2.remap(c,at,None,cv2.INTER_LINEAR) for c in (gx,gy)]
    field=np.linalg.norm(dx*normal[0]-dy*normal[1],axis=2)
    smooth=cv2.GaussianBlur(np.minimum(field,3.0),(3,11),.65,sigmaY=2.2)
    strength=smooth-.078*abs(z[None,:]-.22)
    result=[]
    for i,dist in enumerate(x):
        j=int(np.argmax(strength[i]))
        result.append([round(float(dist),2),round(float(z[j]),2),round(float(smooth[i,j]),2)])
    return result


def ridges(win,poly):
    # Infer a roof break only along a long straight interior contrast line.
    mask=cv2.erode(sat.fill(win,poly).astype(np.uint8),np.ones((13,13),np.uint8))
    gray=cv2.cvtColor(win.image,cv2.COLOR_RGB2GRAY)
    lines=cv2.createLineSegmentDetector().detect(gray)[0]
    found=[]
    if lines is None:
        return found
    for x,y,u,v in lines.reshape(-1,4):
        p,q=np.array([x,y]),np.array([u,v])
        length=np.linalg.norm(q-p)
        if length*win.metres<4.2:
            continue
        axis=(q-p)/length
        normal=np.array([-axis[1],axis[0]])
        points=np.linspace(p,q,20)
        sides=points[:,None,:]+normal*np.array([-1.2,-.55,.55,1.2])[None,:,None]/win.metres
        if cv2.remap(mask,sides.astype(np.float32),None,cv2.INTER_NEAREST).mean()<.98:
            continue
        light=cv2.remap(gray,sides.astype(np.float32),None,cv2.INTER_LINEAR).astype(float)
        difference=light[:,:2]-light[:,2:][:,::-1]
        contrast=float(abs(np.median(difference)))
        if contrast<20 or abs(np.sign(difference).mean())<.78:
            continue
        found.append(dict(mid=((p+q)/2).tolist(),axis=axis.tolist(),length=float(length*win.metres),contrast=contrast))
    return sorted(found,key=lambda r:-r["length"]*min(r["contrast"],70))[:6]


def measure(m,response,lean):
    pair=crop(m)
    if not pair:
        return
    win,shape=pair
    lean,weight=lean
    expected=lean*altitude(m)
    shift,score=registration(response,expected)
    good=weight>0 and score>1.15
    if not good:
        shift=expected
    moved=shape+shift
    gx,gy=sat.edge_field(win.image)
    profiles=[profile(win,gx,gy,a,b) for a,b in zip(moved,np.roll(moved,-1,0))]
    creases=ridges(win,moved) if good and weight>.5 else []
    for c in creases:
        c["mid"]=((np.array(c["mid"])-win.px(shift))*[win.metres,-win.metres]).tolist()
    return dict(shift=shift.tolist(),lean=lean.tolist(),weight=weight,confidence=score,registered=bool(good),
                edges=profiles,creases=creases)


def depth_votes(profile,arcs):
    """Treat an eave as a noisy upper bound on the front plane, not a foundation."""
    if len(profile)<5:
        return np.zeros(len(arcs))
    pos,depth,support=np.array(profile).T
    pred=np.array([c["plane"]+.28 for _,_,a,b,c,_ in arcs])
    vals=[]
    for (_,_,a,b,c,_),p in zip(arcs,pred):
        ok=(pos>a+.18)&(pos<b-.18)&(support>1.05)
        if ok.sum()<max(4,(b-a)*1.6):
            vals.append(0.)
            continue
        z=np.median(depth[ok])
        if np.median(abs(depth[ok]-z))>.52:
            vals.append(0.)
            continue
        vals.append(.098*(1-min(1.,abs(z-p)/1.8))-.049)
    return np.array(vals)

def ridge_options(m):
    """Two inclined skins per interior break. Width stops short of an eave or courtyard."""
    from shapely.geometry import Polygon
    if not m.get("overhead",{}).get("registered") or m.get("splitRoof"):
        return []
    poly=Polygon(np.array(m["ring"])-m["center"]).buffer(-.42)
    filled=[]
    out=[]
    for r in m["overhead"]["creases"]:
        p=np.array(r["mid"])
        u=np.array(r["axis"])*[1,-1]
        normal=np.array([-u[1],u[0]])
        length=r["length"]
        if length<4.2 or not r.get("light"):
            continue
        for radius in (6.,5.,4.,3.,2.,1.35):
            q=Polygon([p+u*a*length+normal*b*radius for a,b in [(-.5,-1),(.5,-1),(.5,1),(-.5,1)]])
            if not poly.contains(q) or any(t.intersection(q).area>.02 for t in filled):
                continue
            filled.append(q)
            out.append(dict(mid=p.tolist(),axis=u.tolist(),radius=radius,length=length,pitch=r["light"]["pitch"],bounds=r["light"]["range"]))
            break
    return out


def skins(m,boxes,lod):
    height=altitude(m)
    offset=m.get("capLift",0.)
    color=m.get("overhead",{}).get("roofColor")
    for box in boxes:
        if color and box[8]==-1 and box[7]=="structure" and box[1]+box[4]*.5>=height-.05:
            box[6]=color
        if offset:
            bottom,top=box[1]-box[4]*.5,box[1]+box[4]*.5
            anchor=height-m["grid"]["pitch"]
            bottom+=offset*min(1.,max(0.,(bottom-anchor)/m["grid"]["pitch"]))
            top+=offset*min(1.,max(0.,(top-anchor)/m["grid"]["pitch"]))
            box[1],box[4]=(top+bottom)/2,top-bottom
    if not m.get("roofBreaks"):
        return boxes
    height+=offset
    for r in m["roofBreaks"]:
        axis=np.array(r["axis"])
        normal=np.array([-axis[1],axis[0]])
        angle=math.atan2(normal[1],normal[0])
        radius=r["radius"]
        rise=radius*math.tan(math.radians(r["pitch"]))
        def add(p,y,w,h,d,color,tilt):
            boxes.append([float(p[0]),y,float(-p[1]),w,h,d,color,"roof",-1,tilt,angle])
        for side in (-1,1):
            p=np.array(r["mid"])+side*normal*radius*.5
            add(p,height+rise*.5+.09,math.hypot(radius,rise)+.04,.18,r["length"],color or "#787777",-side*math.radians(r["pitch"]))
            steps=6 if lod else 16
            for j in range(steps):
                f=(j+.5)/steps
                lift=max(.035,rise*(1-f))
                add(np.array(r["mid"])+side*normal*radius*f,height+lift*.5,radius/steps+.001,lift,
                    r["length"]-.08,"#898583",0.)
    return boxes


def photometric_slope(rgb,normal,shadow):
    """Symmetric connected planes, common albedo, direct sunlight plus diffuse skylight.
    normal points to side 1 in east/north metres. Shadow length is per metre of height.
    """
    illumination=-float(np.dot(normal,shadow))
    if abs(illumination)<.35:
        return
    ok=(rgb.min((1,2))>36)&(rgb.max((1,2))<248)
    if ok.mean()<.68:
        return
    s=rgb[ok].astype(float)/255.
    linear=np.where(s<=.04045,s/12.92,((s+.055)/1.055)**2.4)
    chroma=linear/linear.sum(2,keepdims=True)
    if np.median(np.linalg.norm(chroma[:,1]-chroma[:,0],axis=1))>.092:
        return
    y=linear@np.array([.2126,.7152,.0722])
    ratio=(y[:,1]-y[:,0])/(y[:,1]+y[:,0])
    if (ratio*illumination>0).mean()<.8:
        return
    c=float(np.median(ratio))
    scatter=float(np.median(abs(ratio-c)))
    if scatter>.10 or abs(c)>.53:
        return
    # Uniform skylight contribution is unknown. Use a sensitivity range, not a measured angle.
    slopes=[]
    for ambient in (.1,.38):
        for contrast in (abs(c)-scatter,abs(c)+scatter):
            slopes.append(max(0.,contrast)*(1+ambient)/abs(illumination))
    pitch=math.degrees(math.atan(c*1.22/illumination))
    if not 5<=pitch<=39:
        return
    return dict(pitch=round(pitch,2),range=[round(math.degrees(math.atan(z)),2) for z in (min(slopes),max(slopes))],
                contrast=round(c,3),samples=len(y))


def roof_light(m):
    """Resolve the lighting on opposite sides in a single source, no street pixel fusion."""
    data=m.get("overhead")
    if not data or not data.get("registered") or not m.get("ring"):
        return
    win,shape=crop(m)
    move=np.array(data["shift"])
    footprint=sat.fill(win,shape+move).astype(np.uint8)
    # A robust mid-lightness sample supplies roof material without baking shadows.
    inside=cv2.erode(footprint,np.ones((11,11),np.uint8))>0
    colors=win.image[inside]
    if len(colors)>80:
        light=colors.mean(1)
        good=colors[(light>np.percentile(light,40))&(light<np.percentile(light,82))]
        if len(good)>30:
            color=np.median(good,0).astype(np.uint8)
            data["roofColor"]="#%02x%02x%02x"%tuple(color)
    for r in data["creases"]:
        p=win.px(np.array(r["mid"])+move)
        u=np.array(r["axis"])
        n=np.array([-u[1],u[0]])
        samples=p+np.linspace(-.41,.41,18)[:,None]*r["length"]/win.metres*u
        strips=samples[:,None,:]+np.array([-1.35,-1.,-.7,.7,1.,1.35])[None,:,None]*n/win.metres
        pixels=cv2.remap(win.image,strips.astype(np.float32),None,cv2.INTER_LINEAR)
        rgb=np.median(pixels.reshape(18,2,3,3),2)
        r["light"]=photometric_slope(rgb,n*[1,-1],sat.sun_vector())



def join_ridges(model):
    """Continue collinear crease segments across a short gap inside the footprint."""
    from shapely.geometry import Polygon
    sections=list(model.get("roofBreaks",[]))
    if len(sections)<2:
        return sections
    poly=Polygon(np.array(model["ring"])-model["center"]).buffer(-.35)
    result=[]
    while sections:
        a=sections.pop(0)
        origin=np.asarray(a["mid"])
        u=np.asarray(a["axis"])
        normal=np.array([-u[1],u[0]])
        for b in list(sections):
            offset=np.array(b["mid"])-origin
            gap=abs(offset@u)-(a["length"]+b["length"])*.5
            if (abs(np.dot(b["axis"],u))<.998 or abs(offset@normal)>.45 or
                gap>min(5.,min(a["length"],b["length"])*.45) or gap<-.3 or
                abs(a["pitch"]-b["pitch"])>4 or a["radius"]!=b["radius"]):
                continue
            start=min(-a["length"]/2,offset@u-b["length"]/2)
            stop=max(a["length"]/2,offset@u+b["length"]/2)
            ring=[origin+u*x+normal*a["radius"]*side for x,side in ((start,1),(start,-1),(stop,-1),(stop,1))]
            if not poly.contains(Polygon(ring)):
                continue
            pitch=np.average([a["pitch"],b["pitch"]],weights=[a["length"],b["length"]])
            a=dict(a,length=float(stop-start),pitch=round(float(pitch),2),joined=True,
                   mid=(origin+(start+stop)*.5*u).tolist(),
                   bounds=[min(a["bounds"][0],b["bounds"][0]),max(a["bounds"][1],b["bounds"][1])])
            sections.remove(b)
            break
        result.append(a)
    return result
