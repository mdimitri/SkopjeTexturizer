"""Refit local assemblies and strongly supported wall types after volume search."""
import math
from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import cv2
from . import volume_parts as vp, volume_grammar as gg, volumes as vol, element_check


def inspect(v,folder):
    from .multiview import read
    k=vp.address(v)
    q=read(folder/(k+".json"))
    fields=np.load(folder/(k+".npy"))
    support=fields[0]>210
    if support.sum()<170:return
    img=fields[5:].transpose(1,2,0)
    gray=cv2.cvtColor(np.ascontiguousarray(img),cv2.COLOR_RGB2GRAY)
    gx=cv2.Sobel(gray,cv2.CV_32F,1,0)/8
    gy=cv2.Sobel(gray,cv2.CV_32F,0,1)/8
    clean=cv2.erode(support.astype(np.uint8),np.ones((3,3),np.uint8))>0
    if clean.sum()<100:return
    pixels=img[clean].astype(float)
    r,g,b=pixels.T
    brick=float(((r>g*1.26)&(r>b*1.25)&(r-g>27)).mean())
    blue=float(((b>r*1.21)&(b-r>22)&(g>r*1.07)).mean())
    openings=float((fields[1][clean]>125).mean())
    edge=float(((abs(gx[clean])+abs(gy[clean]))>21).mean())
    # Long cross-frame steps in lightness and ownership are suspect when
    # the patterns above and below have different scales.
    bright=np.sum((abs(gy)>26)&clean,1)
    cuts=[i for i in np.flatnonzero(bright>np.maximum(clean.sum(1)*.52,32)) if 20<i<60]
    split=False
    for i in cuts:
        if clean[:i].sum()<250 or clean[i:].sum()<250:continue
        color1=np.median(img[:i][clean[:i]],0)
        color2=np.median(img[i:][clean[i:]],0)
        if np.linalg.norm(color1-color2)>46 and abs(fields[1,:i][clean[:i]].mean()-fields[1,i:][clean[i:]].mean())>21:
            split=True
    return dict(v=v,q=q,fields=fields,brick=brick,blue=blue,openings=openings,edge=edge,
                split=split,gy=gy,gx=gx,clean=clean,color=gg.hexcolor(np.median(pixels,0)))


def wall_program(m,i,data,first):
    """Distinguish blank returns, masonry frames and commercial curtain walls."""
    usable=[t for t in data if not t["split"] and t["v"]["coverage"]>=.28 and t["v"]["incidence"]>=.48]
    if not usable or not m.get("ring") or i>=len(m["ring"]):return
    a,axes,w=vol.frame(m["ring"],i)
    if w<3:return
    h=vol.height(m)
    fixed=m.get("use") in ("commercial","retail","office","school","kindergarten")
    votes=defaultdict(list)
    for t in usable:
        q=t["q"]
        v=t["v"]
        if not q.get("support") or abs(v["width"]-w)>.26*w:continue
        covered=sum(b-a for a,b in q["support"])/v["width"]
        if covered<.64:continue
        if t["openings"]<.033 and t["edge"]<.21 and q["openRatio"]<.055:
            votes["blank"].append(t)
        elif t["brick"]>.24 and q["openRatio"]<.24 and w<1.38*h:
            votes["brick"].append(t)
        elif (fixed and q["openRatio"]>.17 and w>h*1.25) or (t["blue"]>.21 and t["openings"]>.12 and w>h*1.65):
            votes["glass"].append(t)
    if not votes:return
    role,group=max(votes.items(),key=lambda z:len(z[1]))
    t=group[0];v=t["v"];q=t["q"]
    if len(group)<2 and (v["coverage"]<.53 or v["pixels"]<45000):return
    if len(group)*2<len(usable) and role!="glass":return
    if role=="blank" and any(u["openings"]>.12 for u in usable):return
    if role=="blank" and not fixed and w>h*1.45 and t["edge"]>.11:return
    pitch=m["grid"]["pitch"]
    depth=.21
    tone=t["color"]
    if role=="brick":
        colors=t["fields"][5:].transpose(1,2,0)[t["clean"]].astype(float)
        red=colors[colors[:,0]-colors[:,1]>26]
        if len(red)>30:tone=gg.hexcolor(np.percentile(red,58,axis=0))
    def panel(a,b,z,color):
        return dict(l=a,r=b,depth=z,color=color,top=h,finish=[])
    seg=panel(0.,w,depth,tone)
    cells=[]
    bands=[]
    if role=="glass":
        if t["blue"]>.21:tone=gg.hexcolor(np.array([.78,.97,1.15])*gg.rgb(tone))
        tint=gg.hexcolor(np.clip(gg.rgb(tone)*.81,30,155))
        seg["color"]="#b4b1a9"
        # Estimate bay axes from persistent vertical edges rather than apartment pitch.
        from scipy.signal import find_peaks
        gx=(abs(t["gx"])*t["clean"]).sum(0)/np.maximum(1,t["clean"].sum(0))
        peaks=find_peaks(gx,distance=max(2,round(2.6*112/w)),prominence=5)[0]
        joints=[0.]
        for x in peaks:
            pos=float(x*w/112)
            if pos-joints[-1]>2.25 and pos<w-2.25:joints.append(pos)
        joints.append(w)
        if len(joints)<4:joints=np.linspace(0,w,max(4,round(w/5)+1)).tolist()
        tall=sum(c["kind"]=="shaft" or c["h"]>1.7*pitch for c in q["cells"])>=2
        for a,b in zip(joints,joints[1:]):
            middle=abs((a+b)/2-w/2)<min(4,w*.13)
            z=.65 if middle else .21
            step=h if tall or middle else pitch
            for y in np.arange(0,h-.3,step).tolist():
                win_h=min(step,h-y)-(.26 if middle or tall else .65)
                if win_h<.3:continue
                n=max(2,round((b-a)/1.2))
                cells.append(dict(x=(a+b)/2,y=y+.11,w=b-a-.24,h=win_h,z=z,kind="shaft",tone=tint,
                        bars=[j/n for j in range(1,n)],bands=[j/round(win_h/1.5) for j in range(1,round(win_h/1.5))]))
        levels=m["grid"]["levels"]
        for j in range(levels):bands.append([j*pitch,.12,"#c0c0bb"])
        segments=[panel(a,b,.65 if abs((a+b)/2-w/2)<min(4,w*.13) else .21,seg["color"]) for a,b in zip(joints,joints[1:])]
    else:
        segments=[seg]
        if role=="brick":
            bands=[[j*pitch,.16,"#cfc7b8"] for j in range(1,m["grid"]["levels"])]
            for u in q["materials"]:
                if u["axis"]=="x" and .13<u["width"]<.58 and gg.rgb(u["color"]).mean()>gg.rgb(tone).mean()+17:
                    start=u["at"]*w/v["width"]
                    seg["finish"].append([start,min(w,start+u["width"]),u["color"]])
        for c in q["cells"]:
            if c["kind"]=="deck" or c["w"]>w*.34:continue
            if c["kind"] in ("door","shop") and c["y"]>1.:continue
            if c["kind"]=="glass" and c["w"]<.46:continue
            r=w/v["width"];sy=h/v["height"]
            if c["y"]*sy+c["h"]*sy>h-.015:continue
            cells.append(dict(c,x=(c["x"]+c["w"]/2)*r,w=c["w"]*r,y=c["y"]*sy,h=c["h"]*sy,z=depth))
        if role=="brick" and t["openings"]>.065 and len(cells)<3:return
    p=dict(face=i,origin=vp.address(v),idx=v["idx"],base=tone,height=h,width=w,segments=segments,
           bands=bands,cells=cells,mode=role,evidence=[u["v"]["idx"] for u in group])
    before=vol.useful(first)
    if not before:return
    after=vol.useful(vol.parts(m,p,0))
    delta=np.stack([vol.loss(m,before,u["v"],u["fields"]/255.)-
                    vol.loss(m,after,u["v"],u["fields"]/255.) for u in usable])
    cost=delta@np.array([1.45,.42,.18,.06])
    if role=="glass":
        # Reflective glass can be classed as opaque infill. Require independent
        # material support and avoid erasing residential bays on a weak vote.
        if len(group)<2 or cost.mean()<-.13 or t["blue"]<.34 or np.mean(delta[:,1])<-.015:return
    elif cost.mean()<.025 or np.min(cost)<-.12:return
    p["gain"]=float(cost.mean())
    return p


def details(m,i,data,rows,folder):
    """Vote on individual openings and horizontal supports in camera space."""
    origin,axes,w=vol.transform(m,i)
    pitch=m["grid"]["pitch"]
    panes=[b for b in rows if b[7] in ("window","glazing","shop") and .86<b[3]<7 and b[4]>.81 and b[5]<.28]
    if not panes:return [],[]
    slab=[b for b in rows if b[7] in ("slab","parapet","balcony","rail")]
    def local(b):return (np.array([b[0],b[2]])-origin)@axes.T
    blockers=[(*local(b),b[1],b[3]) for b in slab]
    votes=defaultdict(list)
    for t in data:
        if t["split"]:continue
        v=t["v"]
        if abs(w-v["width"])>.2*w:continue
        f=t["fields"]
        path=folder.parent/"parts"/(vp.address(v)+".png")
        seg=cv2.imread(str(path)) if path.exists() else None
        deck=f[2] if seg is None else np.maximum(f[2],cv2.resize(seg[:,:,2],(112,80),interpolation=cv2.INTER_AREA))
        for j,(b,(l,a,r,d)) in enumerate(zip(panes,vol.project(m,panes,v))):
            if l<0 or a<0 or r>112 or d>80 or r-l<3 or d-a<3:continue
            zone=np.s_[a:d,l:r]
            valid=t["clean"][zone]
            if valid.mean()<.74:continue
            glass=(f[1][zone][valid]>95).mean()
            wall=(f[4][zone][valid]>150).mean()
            gy=abs(t["gy"][zone])
            gx=abs(t["gx"][zone])
            def bar(signal):
                n=len(signal)
                if n<6:return
                mid=np.arange(n)[(np.arange(n)+.5>.23*n)&(np.arange(n)+.5<.77*n)]
                index=mid[np.argmax(signal[mid])]
                if signal[index]>max(13,np.median(signal)*1.6):
                    return float((index+.5)/n)
            cross=bar(gy.mean(1))
            upright=bar(gx.mean(0))
            foot=np.s_[max(0,d-round((d-a)*.32)):min(80,d+max(2,round(67/v["height"]))),l:r]
            active=(deck[foot]>=39)&t["clean"][foot]
            span=active.mean(1).max()
            line=(abs(t["gy"][foot])>13).mean(1).max()
            balcony=bool(span>.59 and line>.42 and active.mean()>.26 and t["brick"]<.28)
            tone=gg.hexcolor(np.median(f[5:,a:d,l:r][:,valid],axis=1))
            votes[j].append((v["idx"],glass,wall,cross,upright,balcony,tone))
    inserts=[]
    candidates=[]
    for j,group in votes.items():
        b=panes[j]
        x,z=local(b)
        if x<.3 or x>w-.3 or abs(z)>5:continue
        if sum(v[5] for v in group)>len(group)*.5 and b[1]>pitch and b[3]>=1.1:
            y=max(.05,b[1]-pitch*.53)
            if not any(abs(bx-x)<(bw+b[3])/2+.3 and abs(by-y)<1.9 for bx,_,by,bw in blockers):
                candidates.append((x,y,z,b,group))
        yes=[u for u in group if u[1]>.51]
        if len(yes)*2<=len(group):continue
        def agreed(col):
            hits=[t[col] for t in yes if t[col] is not None]
            if len(hits)*2<=len(yes) or np.ptp(hits)>.16:return
            return float(np.median(hits))
        for axis,fraction in (("x",agreed(4)),("y",agreed(3))):
            if not fraction:continue
            u=x+(fraction-.5)*b[3] if axis=="x" else x
            y=b[1]+(.5-fraction)*b[4] if axis=="y" else b[1]
            def duplicate(a):
                if a[7]!="frame":return False
                cx,cz=local(a)
                return abs(cx-u)<.14 and abs(a[1]-y)<.15 and abs(cz-z)<.31
            if any(duplicate(a) for a in rows):continue
            pos=origin+axes[0]*u+axes[1]*(z+b[5]/2+.024)
            inserts.append(dict(views=[s[0] for s in yes],row=[float(pos[0]),y,float(pos[1]),
                .056 if axis=="x" else b[3],b[4] if axis=="x" else .053,.064,"#bdb8ae","frame",i,0,math.atan2(-axes[0,1],axes[0,0])]))
    decks=[]
    for x,y,z,b,votes in candidates:
        if len(votes)<2 and not any(abs(a-x)<.4 and .65*pitch<abs(h-y)<2.35*pitch for a,h,*_ in candidates):continue
        a=min(b[3]+.67,2*x,2*(w-x))
        if a<1.46 or any(abs(c["x"]-x)<(a+c["w"])/2 and abs(c["y"]-y)<1.6 for c in decks):continue
        decks.append(dict(x=float(x),y=y,z=float(z)-.17,w=float(a),h=1.13,kind="deck",guard=True,
                          depth=1.09,views=[v[0] for v in votes if v[5]]))
    return inserts,decks


def solve(m,group,folder):
    from . import multiview as mv
    if m.get("manual") or m.get("alternative") or m.get("surfaceRefit"):return m
    if m.get("use") in ("roof","construction") or m.get("canopy"):
        return {k:v for k,v in m.items() if k not in ("volumes","volumeFinish")}
    if not group or not m.get("ring") or m.get("family")!="wall-runs":return m
    if m.get("use")=="church":
        return chapel(m,group)
    by_face=defaultdict(dict)
    for v in sorted(group,key=lambda v:v["pixels"]*v["incidence"],reverse=True):
        if v["pixels"]<7200 or v["coverage"]<.12 or v["incidence"]<.37 or v["face"]>=len(m["ring"]):continue
        station=tuple(round(v["camera"][a],1) for a in ("x","z"))
        by_face[v["face"]].setdefault(station,v)
    boxes=mv.geometry(m)
    changes=dict(panels=[],inserts=[],decks=[],suspect=[])
    for i,stations in by_face.items():
        rows=[b for b in boxes if b[8]==i]
        if not rows:continue
        data=[q for v in stations.values() if (q:=inspect(v,folder))]
        if not data:continue
        changes["suspect"].extend(t["v"]["idx"] for t in data if t["split"])
        proposal=complete_fields(m,field_program(m,i,data,rows),data) or wall_program(m,i,data,rows)
        if proposal:
            changes["panels"].append(proposal)
            continue
        inserts,decks=details(m,i,data,rows,folder)
        decks=confirm_decks(m,i,data,rows,decks)
        changes["inserts"].extend(inserts)
        if decks:changes["decks"].append(dict(face=i,cells=decks,segments=[],base="#bcb8b2"))
    if any(changes.values()):return dict(m,surfaceRefit=changes)
    return m


def assemble(m,boxes,lod):
    spec=m["surfaceRefit"]
    if spec.get("chapel"):return chapel_rows(m,spec["chapel"],lod)
    if spec["panels"]:boxes=vol.assemble(dict(m,volumes=spec["panels"]),boxes,lod)
    for p in spec["decks"]:boxes.extend(vol.parts(m,p,lod))
    if not lod:boxes.extend(s["row"] for s in spec["inserts"])
    return boxes



def chapel(m,group):
    # A typological prior for a small rectangular chapel. Do not assign it
    # to large churches, irregular plans or an unsupported street orientation.
    if len(m["ring"])!=4 or not 6<vol.height(m)<15:return m
    w=[vol.frame(m["ring"],i)[2] for i in range(4)]
    if not (5<min(w)<12 and min(w)*1.12<max(w)<min(w)*2.1):return m
    if max(abs(w[i]-w[i+2]) for i in (0,1))>.15:return m
    evidence=[v for v in group if v["face"]<4 and w[v["face"]]<min(w)*1.05 and v["incidence"]>.67 and v["pixels"]>6000]
    if not evidence:return m
    view=max(evidence,key=lambda v:v["pixels"]*v["incidence"])
    return dict(m,surfaceRefit=dict(chapel=dict(face=view["face"],reference=view["idx"],
                inferred=["orientation","arcade","bell chamber","gable","cross"])))

def chapel_rows(m,spec,lod):
    from .connected_roof import surface_row
    face=spec["face"]
    a,axes,w=vol.transform(m,face)
    yaw=math.atan2(-axes[0,1],axes[0,0])
    h=vol.height(m)
    d=vol.frame(m["ring"],(face+1)%4)[2]
    rows=[]
    pale="#e1d9ca";stone="#b49379";tile="#884934"
    def point(x,y,z):
        p=a+axes[0]*x+axes[1]*z
        return float(p[0]),y,float(p[1])
    def box(x,y,z,width,height,depth,color,tag="structure"):
        rows.append([*point(x,y,z),width,height,depth,color,tag,face,0,yaw])
    def prism(poly,front,back,color):
        # Convex cross-section extruded along the nave.
        v=[point(x,y,z) for z in (front,back) for x,y in poly]
        n=len(poly);tri=[]
        for i in range(1,n-1):tri.extend([(0,i,i+1),(n,n+i+1,n+i)])
        for i in range(n):
            j=(i+1)%n
            tri.extend([(i,i+n,j+n),(i,j+n,j)])
        rows.append(surface_row([u for face in tri for j in face for u in v[j]],[color]*len(tri)))
    def arch(x,y,z,r,depth,color):
        for j in range(12):
            def arc(t,s):return (x+s*math.cos(t*math.pi/12),y+s*math.sin(t*math.pi/12))
            prism([arc(j,r),arc(j,r+.17),arc(j+1,r+.17),arc(j+1,r)],z,z-depth,color)
    def gable(width,base,rise,front,back):
        mid=w/2
        prism([(mid-width/2,base),(mid+width/2,base),(mid,base+rise)],front,back,pale)
        for side in (-1,1):
            x=mid+side*(width/2+.18)
            prism([(x,base-.06),(mid,base+rise),(mid,base+rise+.12),(x,base+.06)],front+.12,back-.12,tile)
    # Portico and recessed nave.
    porch=d*.21
    box(w/2,h*.234,-(d+porch)/2,w,h*.468,d-porch,stone)
    box(w/2,h*.518,-d*.62,w*.54,h*.23,d*.76,pale)
    gable(w,h*.47,h*.13,.09,-d)
    gable(w*.56,h*.625,.105*h,-porch,-d)
    box(w/2,h*.155,-porch+.07,w*.23,h*.31,.18,"#543d34","entry")
    for x in [w*.22,w*.78]:
        box(x,h*.29,-porch+.04,w*.09,h*.22,.12,"#504d48","window")
    for j in range(4):
        x=.26+j*(w-.52)/3
        box(x,h*.23,-.22,.52,.46*h,.56,stone)
        box(x,h*.31,-.22,.65,.16,.68,pale)
    for j in range(3):arch(.26+(j+.5)*(w-.52)/3,h*.307,.09,(w-.52)/6-.21,.48,pale)
    # Open bell chamber, lower plinth and projecting cornices.
    width=w*.34
    box(w/2,h*.59,-porch*.67,width,h*.23,width,stone)
    for x in (w/2-width*.42,w/2+width*.42):
        for z in (-porch*.67-width*.42,-porch*.67+width*.42):
            box(x,h*.79,z,width*.16,h*.19,width*.16,stone)
    for y in (.70,.88):
        box(w/2,h*y,-porch*.67,width+.3,.17,width+.3,tile)
    box(w/2,h*.943,-porch*.67,.11,h*.116,.11,"#63534a")
    box(w/2,h*.963,-porch*.67,.62,.105,.11,"#63534a")
    return rows

def run(models,views,folder,cache,workers,report,files=None):
    from . import multiview as mv,roof_review,vertical_assembly
    from contextlib import closing
    groups=defaultdict(list)
    for v in views:
        if vp.usable(v):groups[v["osm"]].append(v)
    cache.mkdir(exist_ok=True,parents=True)
    def proposal(k):
        file=cache/(k+".json")
        if not file.exists():mv.write(file,solve(models[k],groups[k],folder))
        return k,mv.read(file)
    with ThreadPoolExecutor(max(1,min(6,workers))) as pool, closing(vertical_assembly.Silhouettes()) as renderer:
        for i,(k,m) in enumerate(pool.map(proposal,list(models)),1):
            spec=m.get("surfaceRefit",{})
            if files and any(spec.get(x) for x in ("panels","decks","chapel")):
                checked=cache/"checked"/(k+".json")
                if not checked.exists():
                    chosen,metrics=roof_review.validate(models[k],m,groups[k],files,renderer)
                    mv.write(checked,dict(chosen,surfaceReview=dict(accepted=chosen is m,checks=metrics)))
                m=mv.read(checked)
            models[k]=m
            report("Checking wall systems and openings "+k,i,len(models))


def confirm_decks(m,i,data,rows,decks):
    """Check individual slab positions against all usable views of this face.

    A row of windows misread as rails is common on concrete-framed brickwork.
    Require evidence of vertical repetition and a gain after projecting the
    actual slab and rails, including views which didn't nominate them.
    """
    if not decks:return []
    baseline=vol.useful(rows)
    if not baseline:return []
    pitch=m["grid"]["pitch"]
    fields=[(t["v"],t["fields"].astype(np.float32)/255) for t in data if not t["split"]]
    if not fields:return []
    before=np.array([vol.loss(m,baseline,v,f)[2] for v,f in fields])
    def repeated(c,d):
        dist=abs(c["y"]-d["y"])/pitch
        return abs(c["x"]-d["x"])<.26*min(c["w"],d["w"]) and .7<dist<3.3 and abs(dist-round(dist))<.22
    accepted=[]
    for c in decks:
        if not any(repeated(c,d) for d in decks):continue
        role=dict(face=i,segments=[],cells=[c],base="#bcb8b2")
        candidate=baseline+vol.useful(vol.parts(m,role,0))
        gain=before-np.array([vol.loss(m,candidate,v,f)[2] for v,f in fields])
        active=gain[abs(gain)>.0005]
        if len(active) and active.mean()>.01 and active.min()>-.12 and (active>0).mean()>=.6:
            accepted.append(dict(c,meanGain=float(active.mean()),checked=len(fields)))
    return [c for c in accepted if any(repeated(c,d) for d in accepted)]


def field_program(m,i,data,rows):
    """Structured infill alternatives for masonry frames and commercial panels.

    The largest observation supplies coordinates. Other cameras only vote
    on the resulting 3D assembly in their own image spaces.
    """
    w=vol.transform(m,i)[2]
    h=vol.height(m)
    if w<4 or h<3:return
    views=[t for t in data if t["q"].get("support") and abs(t["v"]["width"]-w)<.19*w]
    old=vol.useful(rows)
    if not views or not old:return
    fixed=m.get("use") in ("commercial","retail","office")
    candidates=[]
    for t in views:
        q=t["q"];v=t["v"]
        if v["pixels"]<39000 or v["coverage"]<.31:continue
        support=sum(b-a for a,b in q["support"])/v["width"]
        if support<.48:continue
        field=t["fields"]
        role=None
        if t["brick"]>.13 and t["openings"]<.20 and w<h*1.35 and m.get("use")=="apartments" and support>.59:
            role="masonry"
        elif fixed and w>h*1.18 and t["openings"]>.16 and (support>.63 or v["pixels"]>155000):
            role="mullioned"
        elif fixed and h<8 and t["openings"]<.1 and support>.48:
            role="service"
        elif m.get("use")=="yes" and t["brick"]>.15 and sum(c["kind"]=="shop" for c in q["cells"])>=2:
            role="shopfront"
        if not role:continue
        if t["split"] and role not in ("masonry","service"):continue
        image=field[5:].transpose(1,2,0)
        clean=t["clean"]
        glaze=field[1]>97
        wall=(field[4]>127)&clean
        if wall.sum()<225:continue
        pixels=image[wall].astype(float)
        base=gg.hexcolor(np.percentile(pixels,62,axis=0))
        red=(image[:,:,0].astype(float)-image[:,:,1]>24)&wall
        if role=="masonry":
            if red.sum()<128:continue
            base=gg.hexcolor(np.percentile(image[red],60,axis=0))
        z=.23
        seg=dict(l=0.,r=w,top=h,depth=z,color=base,finish=[])
        bands=[]
        pitch=m["grid"]["pitch"]
        if role=="masonry":
            bands=[[j*pitch,.18,"#ddd5c5"] for j in range(1,m["grid"]["levels"])]
        # Keep a finish only where an appreciable length of the wall has
        # that material. The colour of a small sign must not fill a whole bay.
        for u in q["materials"]:
            if u["axis"]!="x":continue
            a=u["at"]*w/v["width"]
            b=min(w,a+u["width"]*w/v["width"])
            if b-a<.125 or b-a>w*.43:continue
            if role=="masonry" and (b-a>.56 or gg.rgb(u["color"]).mean()<gg.rgb(base).mean()+23):continue
            seg["finish"].append([a,b,u["color"]])
        cells=[]
        for c in q["cells"]:
            if c["kind"]=="deck":continue
            x=(c["x"]+c["w"]/2)/v["width"]
            y=c["y"]/v["height"]
            cw=c["w"]/v["width"];ch=c["h"]/v["height"]
            if x-cw/2<0 or x+cw/2>1 or y<0 or y+ch>1.01:continue
            if role=="masonry" and cw>.29:continue
            entry=c["kind"] in ("door","shop") and y*h<1.1
            r=np.s_[max(0,int((1-y-ch)*80)):min(80,math.ceil((1-y)*80)),
                    max(0,int((x-cw/2)*112)):min(112,math.ceil((x+cw/2)*112))]
            visible=clean[r]
            if not visible.any() or visible.mean()<.34:continue
            observed=glaze[r]&visible
            if not entry and observed.sum()<.25*visible.sum():continue
            tone=gg.hexcolor(np.median(image[r][observed],axis=0)) if observed.any() else "#585858"
            if role=="service" and not entry and cw>.18:continue
            bars=max(1,round(cw*w/1.35))
            n=max(1,round(ch*h/1.54))
            cells.append(dict(kind=c["kind"] if entry else "shaft" if n>1 else "glass",
                              w=cw*w,x=x*w,y=y*h,h=min(ch*h,h*(1-y)-.02),z=z,tone=tone,
                              bars=[j/bars for j in range(1,bars)],bands=[j/n for j in range(1,n)]))
        if role in ("mullioned","shopfront") and len(cells)<5:continue
        if role=="masonry" and t["openings"]>.08 and len(cells)<3:continue
        p=dict(face=i,origin=vp.address(v),idx=v["idx"],base=base,height=h,width=w,segments=[seg],
               bands=bands,cells=cells,mode=role,evidence=[u["v"]["idx"] for u in views])
        candidates.append(p)
        if len(candidates)>=3:break
    if not candidates:return
    checked=[(t["v"],t["fields"].astype(np.float32)/255) for t in views]
    def losses(boxes):
        return np.stack([vol.loss(m,boxes,v,f) for v,f in checked])
    baseline=losses(old)
    best=None
    gain=.05
    for p in candidates:
        delta=baseline-losses(vol.useful(vol.parts(m,p,0)))
        mean=delta.mean(0)
        score=delta@np.array([1.7,.58,.21,.13])
        if mean[0]<-.025 or mean[1]<-.015 or score.min()<-.16:continue
        if score.mean()>gain and np.median(score)>.012:
            gain=float(score.mean())
            best=dict(p,gain=gain,channelGains=mean.tolist())
    return best



def continuations(p):
    """Continue repeated bays beyond occlusion as separate, reversible hypotheses."""
    if p["mode"]!="mullioned":return []
    w,h=p["width"],p["height"]
    cells=p["cells"]
    templates=[c for c in cells if c["w"]>1.15 and c["h"]>.94 and c["kind"] not in ("shop","door")]
    if len(templates)<3:return []
    def collision(a,b):
        return (abs(a["x"]-b["x"])<(a["w"]+b["w"])*.5+.08 and
                a["y"]<b["y"]+b["h"]+.075 and b["y"]<a["y"]+a["h"]+.075)
    def place(a,x,y):
        trial=dict(a,x=float(x),y=float(y),inferred=True)
        if x-a["w"]*.5<.09 or x+a["w"]*.5>w-.09 or y<.22 or y+a["h"]>h-.13:return
        if any(collision(trial,b) for b in cells+extra):return
        extra.append(trial)
    options=[]
    extra=[]
    # Continue only well-supported rows with a stable spacing and pane size.
    for a in templates:
        row=sorted([c for c in templates if abs(c["y"]-a["y"])<.41 and abs(c["h"]-a["h"])<.49],key=lambda t:t["x"])
        if len(row)<4 or row[0] is not a:continue
        steps=np.diff([c["x"] for c in row])
        dx=float(np.median(steps))
        if dx<1.38 or np.median(abs(steps-dx))>dx*.23:continue
        for c,sign in [(row[0],-1),(row[-1],1)]:
            for j in range(1,6):place(c,c["x"]+j*dx*sign,c["y"])
        for c,d in zip(row,row[1:]):
            n=round((d["x"]-c["x"])/dx)
            if 1<n<=4:
                for j in range(1,n):place(c,c["x"]+j*(d["x"]-c["x"])/n,c["y"])
    if extra:options.append(("row",extra))
    extra=[]
    for a in templates:
        stack=sorted([c for c in templates if abs(c["x"]-a["x"])<.51 and abs(c["w"]-a["w"])<a["w"]*.38],key=lambda t:t["y"])
        if len(stack)<2 or stack[0] is not a:continue
        pitch=float(np.median(np.diff([c["y"]+c["h"]*.5 for c in stack])))
        if not 2.15<pitch<4.2 or a["h"]>pitch*1.05:continue
        for j in range(1,6):
            y=a["y"]-j*pitch
            if y>1.75:place(a,a["x"],y)
    if extra:options.append(("stack",extra))
    return options


def complete_fields(m,p,data):
    if not p:return p
    proposals=continuations(p)
    if not proposals:return p
    fields=[(t["v"],t["fields"].astype(np.float32)/255) for t in data if not t["split"]]
    if not fields:return p
    def loss(program):
        rows=vol.useful(vol.parts(m,program,0))
        return np.stack([vol.loss(m,rows,v,f) for v,f in fields])
    for kind,extra in proposals:
        trial=dict(p,cells=p["cells"]+extra)
        delta=loss(p)-loss(trial)
        # Compare observed openings only. Censored pixels cannot improve the score.
        if delta[:,1].min()<-.022 or delta[:,1].mean()<=0:continue
        if any(abs(a["x"]-b["x"])<(a["w"]+b["w"])/2 and
               a["y"]<b["y"]+b["h"] and b["y"]<a["y"]+a["h"]
               for a in extra for b in p["cells"] if b.get("inferred")):continue
        p=dict(trial,completion=p.get("completion",[])+[dict(kind=kind,added=len(extra),
               gain=float(delta[:,1].mean()),cameras=len(fields))])
    return p

