"""An enclosed daylight court is an adaptation, never a survey observation."""
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from shapely.affinity import rotate, scale
from . import MEMBERS, recipe, build
from .segments import MASS, bounds
from .interventions import triangles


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
    eave=m["eave"]+(levels-spec["levels"])*layout["storeys"]["pitch"]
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
    _,x,y,r,s=max(options)
    frame=[world(i,j) for i,j in [(x-r,y-s),(x+r,y-s),(x+r,y+s),(x-r,y+s)]]
    return dict(frame=frame,cut=triangles(Polygon(frame)),size=[2*r,2*s],
                levels=levels,eave=eave,bay=bay,clear=max(clear,m["terraceClearance"]),
                colors=dict(design["colors"],frame=splice.get("trim") or design["colors"]["frame"]))
