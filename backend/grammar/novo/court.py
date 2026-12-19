"""An enclosed daylight court is an adaptation, never a survey observation."""
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from shapely.affinity import rotate, scale
from . import MEMBERS, recipe, build
from .segments import MASS, bounds
from .interventions import triangles
from .landscape import landscape


def plan(block,key,levels):
    spec=MEMBERS[key]
    splice=getattr(block,"_splice",{})
    if not spec["residential"] or splice.get("replaceRoof"):
        return
    design=recipe(key)
    layout=design["layout"]
    m=layout["segments"]
    a,b,_,d=map(lambda p: complex(*p),splice.get("frame") or block.footprint_local)
    w,h=abs(b-a),abs(d-a)
    if h<=spec["size"][1]*1.3 or min(w,h)<24:
        return
    u,v=(b-a)/w,(d-a)/h
    def world(x,y):
        p=a+x*u+y*v
        return [p.real,p.imag]
    if not splice or splice.get("automaticPlan"):
        from .massing import compose
        mass=compose(key,levels,w,h,world)
        if mass:return dict(mass=mass)
    def local(p):
        z=complex(*p)-a
        return ((z/u).real,(z/v).real)
    # Reserve inhabited perimeter bands including returns and existing notches.
    shell=Polygon([local(p) for p in block.footprint_local])
    # The simplified lot can span open slots between parallel wings.
    seq=getattr(block,"_sequence",())
    rows=build(key,levels,seq)
    dims=bounds(rows) if seq else spec
    X,Z=dims["centre"]
    volumes=[]
    for row in rows:
        x,y,z,a1,b1,c1,_,tag=row[:8]
        if tag not in MASS or min(a1,c1)<1 or b1<block.height*.32:continue
        origin=(x-X,Z-z)
        rect=box(x-X-a1/2,Z-z-c1/2,x-X+a1/2,Z-z+c1/2)
        volumes.append(rotate(rect,row[10] if len(row)>10 else 0,origin=origin,use_radians=True))
    if not volumes:return
    body=unary_union(volumes).buffer(.52,join_style=2).buffer(-.52,join_style=2)
    from shapely.affinity import translate
    body=translate(scale(body,w/dims["size"][0],h/dims["size"][1],origin=(0,0)),w/2,h/2)
    shell=shell.intersection(body)
    # Some survey wings bottom out at three occupied floors even if the
    # parent's linear eave estimate would compress those floors further.
    pitch=layout["storeys"]["pitch"]
    eave=max(min(2.85,pitch)*levels,m["eave"]+(levels-spec["levels"])*pitch)
    bay=max(2.6,min(4.4,layout["balcony"]["nominalWidth"]))
    band=max(6.5,min(9,bay*2.15))
    clear=max(10,m["windowClearance"],.58*eave)
    if min(w,h)<2*band+clear:return
    inner=shell.buffer(-band,join_style=2).simplify(.015)
    if inner.is_empty:return
    # Search centred rectangles, then permit a small offset for recesses.
    options=[]
    for part in getattr(inner,"geoms",[inner]):
        x,y,X,Y=part.bounds
        for dx,dy in [(0,0),(.09,0),(-.09,0),(0,.09),(0,-.09)]:
            cx,cy=(x+X)/2+dx*(X-x),(y+Y)/2+dy*(Y-y)
            for i in range(6):
                for j in range(6):
                    r,s=(X-x)*(.5-i*.055),(Y-y)*(.5-j*.055)
                    if 2*min(r,s)<clear:continue
                    if part.covers(box(cx-r,cy-s,cx+r,cy+s)):
                        options.append((r*s,cx,cy,r,s))
                        break
    if not options:return
    # Divide a very long court with occupied cross-wings, leaving a clear
    # daylight rectangle inside each lower terrace. Keep other independent
    # cores when they are physically separated by the occupied bands.
    courts=[]
    for _,x,y,r,s in sorted(options,reverse=True):
        if any(abs(cx-x)<cr+r+band and abs(cy-y)<cs+s+band
               for cx,cy,cr,cs in courts):
            continue
        length=2*r
        n=1
        bridge=max(9,band*1.5)
        while n<3 and length/n>max(48,s*2.35) and (length-n*bridge)/(n+1)>=clear+5:
            n+=1
        span=(length-(n-1)*bridge)/n
        for j in range(n):
            courts.append((x-r+j*(span+bridge)+span/2,y,span/2,s))
    def opening(i,x,y,r,s):
        frame=[world(u,v) for u,v in [(x-r,y-s),(x+r,y-s),(x+r,y+s),(x-r,y+s)]]
        setback=min(2.4,(2*min(r,s)-clear)/2)
        setback=setback if levels>=3 and setback>=1.65 else 0
        yard=landscape(box(-r+setback,-s+setback,r-setback,s-setback),design,i,enclosed=True)
        return dict(landscape=yard,frame=frame,cut=triangles(Polygon(frame)),size=[2*r,2*s],
                    step=setback,
                    phase=i,levels=levels,eave=eave,bay=bay,clear=max(clear,m["terraceClearance"]),
                    colors=dict(design["colors"],frame=splice.get("trim") or design["colors"]["frame"]))
    openings=[opening(i,*c) for i,c in enumerate(courts)]
    links=[]
    # Only pierce the shared wing between aligned courts in continuous
    # supported mass. Never tunnel across a gap in the original building.
    for i,(x,y,r,s) in enumerate(courts):
        for j,(cx,cy,rx,ry) in enumerate(courts):
            if abs(cy-y)>.01 or not 0<cx-rx-x-r<=max(10,band*1.5)+.01:continue
            if not shell.covers(box(x+r,y-3,cx-rx,y+3)):continue
            left=x+r-openings[i]["step"]
            right=cx-rx+openings[j]["step"]
            def rect(lo,hi,half):
                return [world(t,z) for t,z in [(lo,y-half),(hi,y-half),(hi,y+half),(lo,y+half)]]
            width=min(4.2,2*min(s,ry)*.32)
            head=min(3.2,max(2.35,eave/levels-.25))
            links.append(dict(frame=rect(left,right,width/2),size=[right-left,width],height=head,
                              footprint=triangles(Polygon(rect(left-.5,right+.5,width/2)))))
            openings[i].setdefault("doors",{})[3]=width
            openings[j].setdefault("doors",{})[1]=width
    return dict(openings[0],others=openings[1:],links=links)
