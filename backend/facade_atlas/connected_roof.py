"""Connected eaves, hip and valley faces in the same local metres as the viewer."""
from collections import defaultdict, Counter
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
import math
import logging
import numpy as np
import cv2
import shapely as sh
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

from . import store, roof_tiles as rt, vertical_assembly as va, wall_partition as wp

log=logging.getLogger(__name__)


def rectangle(b):
    x,y,z,w,h,d=b[:6]
    angle=b[10] if len(b)>10 else 0
    u=np.array([math.cos(angle),-math.sin(angle)])
    v=np.array([-u[1],u[0]])
    return Polygon([np.array([x,z])+a*w*u+c*d*v for a,c in
                    [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]])


def ring_polygon(m):
    if not m.get("ring"):
        return
    a=m["angle"]
    return Polygon((np.asarray(m["ring"])-m["center"])@
                    np.array([[math.cos(a),math.sin(a)],[math.sin(a),-math.cos(a)]]))


def tiers(boxes):
    """Trace each roof-bearing wing at its actual elevation, highest first."""
    levels=[]
    for b in sorted(boxes,key=lambda r:r[1]+r[4]*.5,reverse=True):
        if b[7]!="structure" or b[3]*b[5]<1. or b[4]<.5:
            continue
        top=b[1]+b[4]*.5
        if not levels or levels[-1][0]-top>.42:
            levels.append((top,[]))
        levels[-1][1].append(rectangle(b))
    result=[]
    occupied=sh.Polygon()
    for height,shapes in levels:
        union=sh.union_all(shapes,grid_size=.003)
        union=union.buffer(.23,join_style=2).buffer(-.11,join_style=2).simplify(.12)
        exposed=union.difference(occupied)
        for part in sh.get_parts(exposed):
            if part.area>2 and part.is_valid:
                result.append((height,orient(part,1.)))
        occupied=occupied.union(union)
    return result


def support(m,boxes):
    """Trace the load-bearing top storey, including projecting wings and stepped returns."""
    h=rt.altitude(m)+m.get("capLift",0.)
    system=m.get("family")
    if system!="wall-runs":
        cores=[b for b in boxes if b[7]=="structure" and b[3]*b[5]>1]
        if not cores:
            return
        h=max(b[1]+b[4]*.5 for b in cores)
    shapes=[]
    if system=="wall-runs" and not m.get("splitRoof"):
        shapes=[ring_polygon(m)]
    for b in boxes:
        if b[7] not in ("structure","wall","pier","return") or b[4]<.5:
            continue
        if not b[1]-.5*b[4]<h-.24<=b[1]+.5*b[4]+.01:
            continue
        if system=="wall-runs" and b[8]==-1 and not m.get("splitRoof"):
            continue
        if m.get("splitRoof") and b[8]==m["splitRoof"]["face"]:
            continue
        shapes.append(rectangle(b))
    if not shapes:
        return
    union=sh.union_all([p.buffer(0) for p in shapes],grid_size=.003)
    union=union.buffer(.23,join_style=2).buffer(-.11,join_style=2).simplify(.12)
    parts=[orient(p,1.) for p in sh.get_parts(union) if p.area>5 and p.is_valid]
    if not parts:
        return
    return h,parts


def triangulate(poly):
    for tri in sh.get_parts(sh.constrained_delaunay_triangles(poly)):
        if tri.area>1e-8:
            yield np.array(orient(tri,sign=-1.).exterior.coords[:3])


def topology(poly):
    """Straight skeleton nodes share the same horizontal position and eave distance."""
    from py_straight_skeleton import compute_skeleton
    shell=list(poly.exterior.coords)[:-1]
    holes=[list(r.coords)[:-1] for r in poly.interiors]
    if len(shell)>86:
        raise ValueError("Too many contour vertices")
    sk=compute_skeleton(shell,holes)
    points=np.array([[n.position.x,n.position.y,n.time] for n in sk.nodes])
    tris=[]
    area=0.
    for face in sk.get_faces():
        nodes=points[face]
        p=Polygon(nodes[:,:2])
        if not p.is_valid or p.area<1e-6:
            raise ValueError("Collapsed facet")
        times={tuple(row[:2]):row[2] for row in nodes}
        area+=p.area
        for tri in triangulate(p):
            tris.append(np.column_stack((tri,[times[tuple(x)] for x in tri])))
    if abs(area-poly.area)>max(.001,poly.area*1e-5):
        raise ValueError("Invalid roof footprint")
    return tris


def flat(poly):
    return [np.column_stack((t,np.zeros(3))) for t in triangulate(poly)]


def watertight(faces):
    counts=Counter()
    for tri in faces:
        a,b,c=tri
        if np.linalg.norm(np.cross(b-a,c-a))<1e-8:
            return False
        for u,v in ((a,b),(b,c),(c,a)):
            counts[tuple(sorted((tuple(u),tuple(v))))]+=1
    return bool(counts) and all(count==2 for count in counts.values())


def skin(poly,triangles,base,slope,seat,material,trim):
    """Closed surface with a shared ridge, eave, fascia and triangulated underside."""
    faces=[]
    colors=[]
    def emit(tri,c):
        faces.append(np.array(tri,np.float32))
        colors.append(c)
    for tri in triangles:
        emit([(x,base+seat+t*slope,z) for x,z,t in tri],material)
    for tri in triangulate(poly):
        emit([(x,base-.04,z) for x,z in tri[::-1]],trim)
    for contour in (poly.exterior,*poly.interiors):
        for (x,z),(q,r) in zip(contour.coords,contour.coords[1:]):
            a,b=(x,base-.04,z),(q,base-.04,r)
            c,d=(q,base+seat,r),(x,base+seat,z)
            emit([a,c,b],trim)
            emit([a,d,c],trim)
    if not watertight(faces):
        raise ValueError("Unpaired surface edges")
    return np.array(faces).ravel().tolist(),colors


def local_point(m,point):
    a=m["angle"]
    return np.asarray(point)@np.array([[math.cos(a),math.sin(a)],[math.sin(a),-math.cos(a)]])


def measure(m,footprint):
    """Aerial projections for rooftop enclosures. Require a bright roof and a shadow edge."""
    data=m.get("overhead") or {}
    if not data.get("registered") or not m.get("ring") or data["weight"]<.5:
        return []
    win,shape=rt.crop(m)
    move=np.array(data["shift"])
    image=win.image
    lum=cv2.cvtColor(image,cv2.COLOR_RGB2GRAY)
    inside=rt.sat.fill(win,shape+move)
    edges=cv2.Canny(cv2.GaussianBlur(lum,(3,3),0),32,74)
    edges[~inside]=0
    contours=cv2.findContours(cv2.morphologyEx(edges,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8)),
                              cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)[0]
    sun=rt.sat.sun_vector()*[1,-1]
    found=[]
    for contour in contours:
        (x,y),(w,d),degrees=cv2.minAreaRect(contour)
        if min(w,d)*win.metres<1.15 or max(w,d)*win.metres>10 or cv2.contourArea(contour)<.69*w*d:
            continue
        center=local_point(m,([x,y]-win.px(move))*np.array([win.metres,-win.metres]))
        yaw=m["angle"]-math.radians(degrees)
        box=[*map(float,[center[0],0,center[1],w*win.metres,1,d*win.metres]),"#b7b1a7","roof",-1,0.,yaw]
        rect=rectangle(box)
        if not footprint.contains(rect.buffer(.52)) or any(q.intersects(rect) for q,r in found):
            continue
        mask=np.zeros(lum.shape,np.uint8)
        cv2.fillConvexPoly(mask,np.int32(cv2.boxPoints(((x,y),(w,d),degrees))),1)
        inner=cv2.erode(mask,np.ones((3,3),np.uint8))>0
        if inner.sum()<12:
            continue
        def margin(f):
            shift=sun*f/win.metres
            mat=np.float32([[1,0,shift[0]],[0,1,shift[1]]])
            return (cv2.warpAffine(mask,mat,mask.shape[::-1])>0)&(mask==0)&inside
        shade,lit=margin(.8),margin(-.8)
        if min(shade.sum(),lit.sum())<8:
            continue
        dark=float(np.median(lum[shade]))
        if dark+24>np.median(lum[lit]) or dark+32>np.median(lum[inner]):
            continue
        # The shadow edge supports presence, not a precise height.
        box[6]="#%02x%02x%02x"%tuple(np.uint8(np.median(image[inner],0)))
        found.append((rect,box))
    return [r for q,r in found[:10]]


def surface_row(xyz,colors):
    return [0.,0.,0.,.01,.01,.01,"#808080","roofMesh",-1,0.,0.,dict(xyz=xyz,colors=colors)]


def assemble(m,boxes,lod):
    spec=m["connected"]
    if spec["source"]=="deck":
        return boxes+roof_rooms(spec,lod)+[surface_row(spec["xyz"],spec["colors"])]
    start=spec["height"]
    # Preserve the measured twin end slabs, railings and dormers at roof level.
    keep=[b for b in boxes if b[7]!="roof" or b[1]+b[4]*.5<start-.35 or
          (m.get("splitRoof") and m["splitRoof"]["face"]==b[8]) or
          (b[1]>start+.52 and b[4]>.52 and b[8]!=-1)]
    if spec.get("tiers"):
        # The stepped roof supersedes all procedural slats, even on lower wings.
        keep=[list(b) for b in boxes if b[7]!="roof"]
        for b in keep:
            if b[7]!="structure" or b[4]<.5:
                continue
            top=b[1]+.5*b[4]
            target=next((v for v in spec["tiers"] if -.002<=v-top<=.42),None)
            if target is not None:
                b[1]+=(target-top)/2
                b[4]+=target-top
    # A change in the eave seat must also extend or trim the supporting
    # upper wall. Keep the floor grid and lower openings fixed.
    offset=spec.get("seatOffset",0.)
    if offset:
        for b in keep:
            if b[7] not in ("structure","wall","pier","return","band"):
                continue
            if abs(b[1]+b[4]*.5-start)<.065 and b[4]+offset>.06:
                b[1]+=offset*.5
                b[4]+=offset
    keep.extend(roof_rooms(spec,lod))
    keep.append(surface_row(spec["xyz"],spec["colors"]))
    return keep


def roof_rooms(spec,lod):
    keep=[]
    for row in spec.get("equipment",[]):
        keep.append(row)
        if not lod:
            x,y,z,w,h,d,c,tag,face,tilt,yaw=row
            keep.append([x,y+h/2,z,w+.14,.12,d+.14,c,"roof",-1,0.,yaw])
    return keep

def ridge_field(poly,lines):
    """Cut observed interior ridges into the same eave deck, with hips at each end.

    The deck and the six triangles around each ridge reuse the same four
    perimeter vertices. Radii can vary between wings and each has its own pitch.
    """
    deck=poly
    pieces=[]
    used=[]
    for r in lines:
        if not r.get("axis") or not r.get("length"):
            continue
        mid=np.array(r["mid"])*[1,-1]
        axis=np.array(r["axis"])*[1,-1]
        axis/=np.linalg.norm(axis)
        n=np.array([-axis[1],axis[0]])
        span=r["length"]*.5
        a,b=mid-axis*span,mid+axis*span
        for radius in (r["radius"],r["radius"]*.75,r["radius"]*.5):
            if radius<.85:
                continue
            tip=min(radius,span*.48)
            bounds=[a-tip*axis-radius*n,b+tip*axis-radius*n,b+tip*axis+radius*n,a-tip*axis+radius*n]
            panel=Polygon(bounds)
            if not deck.contains(panel.buffer(.14)) or not r["pitch"]:
                continue
            deck=deck.difference(panel)
            rise=math.tan(math.radians(r["pitch"]))*radius
            nodes=np.array([[*v,0.] for v in bounds]+[[*a,rise],[*b,rise]])
            for face in [[0,4,1],[1,4,5],[1,5,2],[2,5,3],[3,5,4],[3,4,0]]:
                pieces.append(nodes[face])
            used.append(dict(r,radius=radius))
            break
    return flat(deck)+pieces,used


def anchored(m,options):
    """Add local roof alternatives while keeping the building's floor datums."""
    if not options or m.get("family")!="wall-runs" or m.get("splitRoof"):
        return []
    from . import multiview as mv
    extra=[]
    base=options[0]
    traced=m.get("roofBreaks") or rt.ridge_options(m)
    if traced:
        height,parts=support(m,mv.raw_geometry(dict(m,roofBreaks=[]),1))
        xyz,colors,details=[],[],[]
        for poly in parts:
            triangles,lines=ridge_field(poly,traced)
            x,c=skin(poly,triangles,height,1.,.14,base["colors"][0],"#928d84")
            xyz.extend(x)
            colors.extend(c)
            details.extend(lines)
        if details:
            p=float(np.median([r["pitch"] for r in details]))
            extra.append(dict(base,xyz=xyz,colors=colors,pitch=p,measured=p,
                              equipment=[],source="ridge",ridges=details))
    # A previous global floor adjustment can also be explained by changes in
    # the top storey alone. Guard against cutting into windows or floating trim.
    shift=(m.get("roofReview") or {}).get("shift",0.)
    if abs(shift)>.06 and m.get("train"):
        offset=float(np.clip(-shift,-.42,.84))
        flat_option=next((o for o in options if not o["pitch"] and not o["seatOffset"]),None)
        if flat_option:
            points=np.asarray(flat_option["xyz"]).reshape(-1,3)
            points[:,1]+=offset
            rooms=[list(row) for row in flat_option["equipment"]]
            for row in rooms:
                row[1]+=offset
            extra.append(dict(flat_option,xyz=points.ravel().tolist(),equipment=rooms,seatOffset=offset,source="eave"))
    return extra


def candidates(m):
    from . import multiview as mv
    if m.get("manual") or m.get("use") in ("roof","construction") or m.get("alternative"):
        return []
    boxes=mv.raw_geometry({**m,"roofBreaks":[]},1)
    result=support(m,boxes)
    if not result:
        return []
    height,parts=result
    tiered=m.get("family")=="apartment-slab"
    surfaces=tiers(boxes) if tiered else [(height,p) for p in parts]
    if not surfaces:
        return []
    parts=[part for level,part in surfaces]
    data=m.get("overhead") or {}
    color=data.get("roofColor")
    if not color:
        roofs=[b[6] for b in boxes if b[7]=="roof"]
        color=Counter(roofs).most_common(1)[0][0] if roofs else "#837e76"
    if color=="#64696a":
        color="#85817b"
    equipment=measure(m,sh.union_all(parts))
    measured=[r["light"]["pitch"] for r in data.get("creases",[]) if r.get("light")]
    if m.get("roofBreaks"):
        measured=[r["pitch"] for r in m["roofBreaks"]]
    pitch=float(np.median(measured)) if measured else 0.
    options=[]
    faces=[]
    for level,poly in surfaces:
        try:
            # Simplification removes subpixel notches without moving the base footprint.
            roof=orient(poly.simplify(.24,preserve_topology=True),1.)
            pieces=topology(roof)
            skin(roof,pieces,height,.18,.16,color,"#888279")
            faces.append((level,roof,pieces))
        except (ValueError,RuntimeError,IndexError,KeyError,ZeroDivisionError,AssertionError,ArithmeticError,sh.errors.GEOSException) as exc:
            log.debug("Skeleton unavailable for %s: %s",m.get("osm"),exc)
            faces.append((level,poly,flat(poly)))
    if not any(t[:,2].max()>.01 for level,poly,tris in faces for t in tris):
        pitch=0.
    # Aerial pitch estimate competes with the lower edge of its uncertainty
    # and a shallow or level cap. Street-only forms remain inferred.
    slopes=[pitch,max(5.,pitch*.66),6.,0.] if pitch else [0.,6.,14.]
    if m.get("splitRoof"):
        slopes=[0.,6.]
    # Test the roof-to-wall joint independently of the light-based slope.
    trials=[(a,0.) for a in dict.fromkeys(slopes)]
    if not m.get("splitRoof") and m.get("family")=="wall-runs" and m.get("train"):
        trials.extend([(pitch,-.31),(pitch,.46)])
    for angle,offset in trials:
        xyz=[]
        colors=[]
        tangent=math.tan(math.radians(angle))
        seat=.14
        for level,poly,tris in faces:
            tri=tris if angle else flat(poly)
            x,c=skin(poly,tri,level+offset,tangent,seat,color,"#928d84")
            xyz.extend(x)
            colors.extend(c)
        equipment3d=[]
        for row in equipment:
            room=list(row)
            center=sh.Point(room[0],room[2])
            region=next(((level,p) for level,p,_ in faces if p.contains(rectangle(room))),None)
            if not region:
                continue
            level,p=region
            dist=p.boundary.distance(center)
            room[4]=min(2.9,max(.86,dist*tangent+1.05))
            room[1]=level+offset+room[4]/2
            equipment3d.append(room)
        options.append(dict(xyz=xyz,colors=colors,equipment=equipment3d,height=height,
                            tiers=sorted({level for level,p in surfaces},reverse=True) if tiered else [],
                            seatOffset=offset,pitch=angle,measured=pitch,parts=len(faces),source="light" if pitch and angle==pitch else "hypothesis"))
    try:
        extra=anchored(m,options)
    except (ValueError,ArithmeticError,sh.errors.GEOSException) as exc:
        log.debug("Local roof unavailable: %s",exc)
        extra=[]
    return extra+options if extra and extra[0].get("ridges") else options+extra


def pick(m,options,obs,renderer):
    if not options:
        return m
    variants=[dict(m,connected=o) for o in options]
    if not obs:
        # Without a skyline, do not erase an existing complex specialist roof.
        if not options[0]["measured"] and (m.get("family")!="wall-runs" or not options[0]["equipment"]):
            return m
        return variants[0]
    scores=renderer.compare([m]+variants,obs)
    baseline=scores[0]
    best=None
    for j,candidate in enumerate(variants,1):
        diff=scores[j]-baseline
        if diff.max()>.01:
            continue
        spec=candidate["connected"]
        penalty=.018*abs(spec["pitch"]-spec["measured"])+.22*abs(spec["seatOffset"])
        loss=float(diff.mean())+penalty-.16*bool(spec.get("ridges"))
        if not spec["measured"] and not spec["equipment"] and diff.mean()>-.12 and m.get("family")!="wall-runs":
            continue
        if loss>.001 and not spec["measured"] and not spec["equipment"]:
            continue
        if best is None or loss<best[0]:
            best=loss,candidate
    return best[1] if best else m


def deck(m):
    """Continue the roof slab under existing parapets, gables and split end caps."""
    if m.get("manual") or m.get("alternative") or m.get("family")!="wall-runs" or m.get("use") in ("roof","construction"):
        return
    from . import multiview as mv
    boxes=mv.raw_geometry(dict(m,roofBreaks=[]),1)
    result=support(m,boxes)
    if not result:
        return
    height,parts=result
    color=(m.get("overhead") or {}).get("roofColor") or "#85817b"
    xyz,colors=[],[]
    for poly in parts:
        # Keep the drip edge behind the existing perimeter trim.
        for patch in sh.get_parts(poly.buffer(-.13,join_style=2)):
            if patch.area<.5:
                continue
            patch=orient(patch,1.)
            points,paint=skin(patch,flat(patch),height,0.,.042,color,"#928d84")
            xyz.extend(points)
            colors.extend(paint)
    if xyz:
        return dict(xyz=xyz,colors=colors,height=height,pitch=0.,measured=0.,
                    equipment=[],parts=len(parts),seatOffset=0.,source="deck")


def complete(m,obs,renderer):
    if m.get("connected"):
        return m
    try:
        cap=deck(m)
    except (ValueError,ArithmeticError,sh.errors.GEOSException) as exc:
        log.warning("Deck skipped on %s: %s",m.get("osm"),exc)
        return m
    if not cap:
        return m
    proposal=dict(m,connected=cap)
    if obs:
        original,trial=renderer.compare([m,proposal],obs)
        if (trial>original+.001).any():
            return m
    return proposal


def parapets(m,obs,renderer):
    """Estimate a separate parapet height per observed facade from signed image residuals."""
    spec=m.get("connected") or {}
    if (m.get("family")!="wall-runs" or not m.get("train") or m.get("manual") or m.get("alternative")
            or m.get("use") in ("roof","construction") or spec.get("source") not in (None,"deck")
            or not m.get("roofReview") or len(obs)<2):
        return m
    # Positive residual means the modeled skyline is too low. Do not shift
    # an entire wing to explain a narrow strip at the very top of the facade.
    baseline=renderer.compare([m],obs)[0]
    groups=defaultdict(list)
    for (v,xy),line in zip(obs,renderer.last_lines[0]):
        face=v["face"]
        if face==(m.get("splitRoof") or {}).get("face") or len(xy[0])<8:
            continue
        c=v["camera"]
        d=np.asarray(line)-xy[1]
        valid=(np.asarray(line)>4)&(np.asarray(line)<682)
        if valid.mean()<.7 or np.ptp(xy[0][valid])<65:
            continue
        focal=640/math.tan(math.radians(c["fov"])/2)
        shift=float(np.median(d[valid]))*v["distance"]/focal
        groups[face].append((shift,v["idx"]))
    variants=[]
    for face,observed in groups.items():
        delta=float(np.median([s for s,i in observed]))
        if not .075<abs(delta)<1.9 or len(observed)<2 and abs(delta)>.75:
            continue
        datum=float(np.clip(delta,-.16,.94))
        variants.append(dict(m,edgeCorrection=dict(face=face,delta=datum,views=[i for s,i in observed])))
    if not variants:
        return m
    scores=renderer.compare(variants,obs)
    gain=baseline-scores
    valid=[j for j,row in enumerate(gain) if row.min()>=-.001 and row.sum()>.75]
    if not valid:
        return m
    return variants[max(valid,key=lambda j:float(gain[j].sum()))]


def adjust_edge(model,boxes):
    edge=model["edgeCorrection"]
    height=rt.altitude(model)+model.get("capLift",0.)
    for b in boxes:
        if b[8]!=edge["face"] or b[7]!="roof" or abs(b[9])>.01:
            continue
        top=b[1]+b[4]*.5
        if not height+.06<top<height+.55:
            continue
        change=max(.04-b[4],height+.055-top,edge["delta"])
        b[4]+=change
        b[1]+=change*.5
    return boxes


def furnish(m,obs,renderer):
    """Test shadow-backed enclosures independently of replacing the main roof."""
    from . import multiview as mv
    spec=m.get("connected") or {}
    if spec.get("source")!="deck" or spec.get("equipment") or m.get("manual") or m.get("alternative"):
        return m
    try:
        boxes=mv.raw_geometry(m,1)
        result=support(m,boxes)
        if not result:
            return m
        height,parts=result
        # The split low end and any existing ridges are already modelled.
        plan=sh.union_all(parts)
        exclusion=[rectangle(b) for b in boxes if b[7]=="roof" and b[1]+b[4]*.5>height+.48]
        if exclusion:
            plan=plan.difference(sh.union_all(exclusion))
        rooms=measure(m,plan)
    except (ValueError,ArithmeticError,sh.errors.GEOSException) as exc:
        log.warning("Room evidence unavailable: %s",exc)
        return m
    if not rooms:
        return m
    variants=[]
    for h in (1.35,.72):
        components=[]
        for r in rooms:
            row=list(r)
            row[4]=min(h,.7*min(row[3],row[5]))
            row[1]=height+row[4]/2
            components.append(row)
        variants.append(dict(m,connected=dict(spec,equipment=components)))
    if not obs:
        return variants[-1]
    scores=renderer.compare([m]+variants,obs)
    gains=scores[0]-scores[1:]
    valid=[j for j,row in enumerate(gains) if row.min()>=-.001]
    if not valid:
        return m
    return variants[max(valid,key=lambda j:float(gains[j].sum()))]


def run(models,views,job,output,workers,report):
    from . import multiview as mv
    root=store.home()/"multi"/str(job)
    files={p.name:p for p in (root/"profiles").glob("*/*.json")}
    groups=defaultdict(list)
    for v in views:
        if v["pixels"]>=6000:
            groups[v["osm"]].append(v)
    # The skeleton package owns process-global vertex IDs. Keep this stage serial.
    with closing(va.Silhouettes()) as renderer:
        for i,(k,m) in enumerate(models.items()):
            report("Checking connected roofs "+k,i,len(models))
            cache=output/"connected"/(k+".json")
            if cache.exists():
                models[k]=mv.read(cache)
                continue
            try:
                options=candidates(m)
            except (ValueError,ArithmeticError,RuntimeError,sh.errors.GEOSException) as exc:
                log.warning("Retaining incumbent roof on %s: %s",k,exc)
                options=[]
            obs=wp.observations(groups[k],files)
            chosen=complete(pick(m,options,obs,renderer),obs,renderer)
            chosen=parapets(chosen,obs,renderer)
            chosen=furnish(chosen,obs,renderer)
            from . import roof_review
            chosen,metrics=roof_review.validate(m,chosen,groups[k],files,renderer)
            chosen["roofTrial"]=dict(tried=len(options),views=len(obs),accepted=bool(chosen.get("connected")),
                                     rendered=metrics)
            models[k]=chosen
            mv.write(cache,chosen)
