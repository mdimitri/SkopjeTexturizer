"""Select survey modules before shell, openings, fixtures and roof generation."""
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from shapely.affinity import rotate
import math

MASS = {"wall", "structure", "wing", "court corner", "corner mass", "stair bridge", "landing", "low hall"}
def plan(rows,s):
    solids=[]
    for r in rows:
        x,y,z,w,h,d,_,tag=r[:8]
        if tag in MASS and min(w,d)>1 and h>s["height"]*.3:
            solids.append(rotate(box(x-w/2,-z-d/2,x+w/2,-z+d/2),r[10] if len(r)>10 else 0,use_radians=True))
    if not solids:
        for r in rows:
            if r[7]=="roofMesh":
                xyz=r[11]["xyz"]
                for i in range(0,len(xyz),9):
                    tri=Polygon([(xyz[j],-xyz[j+2]) for j in range(i,i+9,3)])
                    if tri.area>.001: solids.append(tri)
    body=unary_union(solids) if solids else box(-1,-1,1,1)
    for gap in (.15,.9,2,4,8):
        closed=body.buffer(gap,join_style=2).buffer(-gap,join_style=2)
        if closed.geom_type=="Polygon" and not closed.is_empty:
            body=closed
            break
    body=body.simplify(.65)
    if body.geom_type!="Polygon":body=body.convex_hull
    a,b,c,d=body.bounds
    return [[round((x-a)/(c-a)-.5,6),round((z-b)/(d-b)-.5,6)] for x,z in list(body.exterior.coords)[:-1]]


def describe(s,fit,rows):
    runs=fit.get("runs",[])
    family=fit.get("family")
    paired=family in ("gate","split") or (s["kind"]=="screen" and len(runs)==3)
    policy="core" if not runs or family=="tower" else "portal" if paired else "linear"
    widths=[round(r[1]-r[0],4) for r in runs]
    if policy=="core":widths=[s["size"][0]]
    decks=[r for r in rows if r[7] in ("deck","balcony","slab") and r[4]<.5 and 1<min(r[3],r[5])<4]
    depths=sorted(min(r[3],r[5]) for r in decks)
    # Linked parallel blocks have rear windows either side of the light court.
    # Preserve the void when reducing depth.
    depth_min=max(6,s["size"][1]*(.58 if s["residential"] else .42))
    if family in ("twin","bridge"):
        gap=min((r[2]-r[3])*(1-2*.389) for r in runs)
        depth_min=min(s["size"][1],max(depth_min,4.5*s["size"][1]/gap))
    tags={r[7] for r in rows}
    special="canopy" if {"column","pump"}<=tags else "dome" if "drum" in tags else "building"
    storeys=s["levels"]
    eaves=sorted((r[1]+r[4]/2,r[3]*r[5]) for r in rows if r[7] in MASS and
                 min(r[3],r[5])>=1 and r[4]>s["height"]*.3)
    area=sum(a for _,a in eaves)
    eave=s["height"]
    for y,a in eaves:
        area-=2*a
        if area<=0:
            eave=y
            break
    crown=next((r for r in rows if r[7]=="setback" and r[4]>1.8),None)
    roof=dict(type="flat",pitch=0)
    if special=="canopy":
        roof=dict(type="canopy",pitch=0,finish=next(r[6] for r in rows if r[7]=="column"),
                  edge=next(r[6] for r in rows if r[7]=="fascia"))
    if crown:
        roof=dict(type="setback",pitch=.05,finish=crown[6],height=crown[4],
                  span=round(crown[3]/.55,3))
    elif s["residential"] and tags.intersection({"ridge","sheet","roof seam","eaves","tile seam"}):
        roof=dict(type="hip",pitch=.15 if "tile seam" in tags else .095)
    return dict(special=special,extensionRoof=roof,eave=round(eave,4),maxCut=round(min(6,s["size"][1]*.24),3),
                maxLevels=storeys if special!="building" or s["family"] in ("nl_market","nl_wash","nl_restaurant") else 50,
                policy=policy,widths=widths,nominalSpan=s["size"][0],
                repeat=[i for i,w in enumerate(widths) if w>=max(widths)*.46],
                maxProjection=round(max(2.1,depths[int(.95*len(depths))]*1.12),3) if depths else 2.45,
                minimumPlan=[round(max(5,min(widths)*(.7 if policy=="core" else .62)),2),
                             round(depth_min,2)],
                windowClearance=4.5,terraceClearance=8.0)

def order(rule,width):
    widths=rule["widths"]
    n=len(widths)
    if rule["policy"]=="core":return ()
    ratio=width/rule["nominalSpan"]
    count=max(1,math.floor(n*ratio+.5))
    if count==n:return ()
    repeat=rule["repeat"]
    if rule["policy"]=="portal":
        if count==1:return (max(range(n),key=widths.__getitem__),)
        if count==2:return (0,n-1)
        return (0,)*((count-1)//2)+(1,)+(n-1,)*(count//2)
    if count<n:
        if count==1:return (min(repeat,key=lambda i:abs(i-(n-1)/2)),)
        choices=repeat if count<=len(repeat) else range(n)
        return tuple(choices[round(j*(len(choices)-1)/(count-1))] for j in range(count))
    # Preserve the two original ends and repeat interior motifs, including
    # their staggered floor counts and roof equipment, as complete units.
    cycle=[i for i in repeat if 0<i<n-1] or repeat
    return (*range(n-1),*(cycle[j%len(cycle)] for j in range(count-n)),n-1)

def assemble(settings,fit,indices):
    old=fit["runs"]
    cursor=0
    runs=[]
    for j,i in enumerate(indices):
        r=old[i].copy()
        if j and i:
            cursor+=max(0,r[0]-old[i-1][1])
        r[0],r[1]=cursor,cursor+r[1]-r[0]
        runs.append(r)
        cursor=r[1]
    settings["segment_sources"]=indices
    settings["segment_shift"]={j:runs[j][0]-old[i][0] for j,i in enumerate(indices)}
    fit["runs"]=runs

def bounds(rows):
    boxes=[r for r in rows if r[7]!="roofMesh"]
    ends=[]
    for a in (0,2):
        ends.append((min(r[a]-r[a+3]/2 for r in boxes),max(r[a]+r[a+3]/2 for r in boxes)))
    return dict(size=[b-a for a,b in ends],centre=[(a+b)/2 for a,b in ends])

def dimensions(rule,w,d):
    # Core, circulation and service shafts have irreducible dimensions.
    minimum=rule["minimumPlan"]
    return max(w,minimum[0]),max(d,minimum[1])

def conflicts(block,others,limit):
    """Facing edges with a line of sight across open air, including annexes."""
    from shapely.geometry import LineString
    from shapely.ops import unary_union
    bodies=[block,*others]
    shape=unary_union([Polygon(b.footprint_local) for b in bodies]).buffer(-.015)
    distances={}
    for f in block.facades:
        origin=complex(*f.p0)
        along=(complex(*f.p1)-origin)/f.length
        normal=complex(*f.normal)
        for b in bodies:
            for g in b.facades:
                if g is f or (complex(*g.normal)/normal).real>-.6:continue
                a,c=[(complex(*p)-origin)/along for p in (g.p0,g.p1)]
                if a.real>c.real:a,c=c,a
                lo=max(0,a.real)
                hi=min(f.length,c.real)
                if hi-lo<.25:continue
                for u in (lo+.1,(lo+hi)/2,hi-.1):
                    p=origin+along*u
                    q=origin+along*(a+(c-a)*(u-a.real)/(c.real-a.real))
                    gap=((q-p)/normal).real
                    if gap<.001 or gap>=limit:continue
                    if not shape.intersects(LineString([(p.real,p.imag),(q.real,q.imag)])):
                        distances[f.index]=min(gap,distances.get(f.index,limit))
    return distances

def validate(model):
    """Reject incomplete survey recipes before exposing them to the editor."""
    layout=model["layout"]
    m=layout["segments"]
    def positive(values):
        return all(math.isfinite(x) and x>0 for x in values)
    widths=m["widths"]
    if not (m["special"] in {"building","canopy","dome"} and
            m["extensionRoof"]["type"] in {"flat","hip","setback","canopy"} and
            m["policy"] in {"linear","core","portal"} and widths and
            (m["policy"]!="portal" or len(widths)==3) and
            len(m["minimumPlan"])==2 and m["repeat"] and
            all(isinstance(i,int) and 0<=i<len(widths) for i in m["repeat"]) and
            m["maxLevels"]>=layout["storeys"]["original"] and
            0<m["windowClearance"]<m["terraceClearance"] and
            layout["interventions"]["retainParent"] and layout["interventions"]["inheritAnnex"] and
            0<layout["interventions"].get("minimumBayScale",0)<=1 and
            positive([layout["interventions"].get(k,0) for k in ("partyLap","outerBand","returnDepth")]) and
            positive([*widths,*m["minimumPlan"],m["maxProjection"],m["maxCut"],m["nominalSpan"],
                      m["eave"],layout["storeys"]["pitch"],layout["balcony"]["barPitch"],
                      layout["width"]["pitch"],layout["depth"]["pitch"]])):
        raise ValueError(f'Invalid survey adjustment rules for {model["id"]}')
