"""Keep a fitted parent and attach only the changed plan surfaces in plot coordinates."""
import math
from shapely import constrained_delaunay_triangles
from shapely.geometry import Polygon, LineString
from shapely.geometry.polygon import orient

def triangles(poly):
    return [list(orient(p).exterior.coords)[:3] for p in constrained_delaunay_triangles(poly).geoms if p.area>.00001]

def frame(template, lot):
    # Plots translate, uniformly scale and rotate each template. Recover that
    # similarity from its longest edge, without inferring an axis from bounds.
    src=[complex(*p) for p in template.footprint_local]
    dst=[complex(*p) for p in lot.footprint_local]
    j=max(range(len(src)),key=lambda i:abs(src[i]-src[i-1]))
    a=(dst[j]-dst[j-1])/(src[j]-src[j-1])
    offset=dst[j]-a*src[j]
    x,y,u,v=Polygon(template.footprint_local).bounds
    corners=[offset+a*complex(i,k) for i,k in ((x,y),(u,y),(u,v),(x,v))]
    return [[c.real,c.imag] for c in corners]

def splice(block,template,lot,design,key,levels,roles,angle,change_roof,annexes):
    rules=design["layout"]["interventions"]
    before=Polygon(lot.footprint_local)
    after=Polygon(block.footprint_local)
    frame_points=frame(template,lot)
    dx,dy=(frame_points[1][k]-frame_points[0][k] for k in (0,1))
    heading=math.atan2(dy,dx) if angle is None else math.radians(angle)
    normal=(math.sin(heading),-math.cos(heading))
    changed=[]
    masks=[]
    for f in block.facades:
        line=LineString([f.p0,f.p1])
        new=line.difference(before.boundary.buffer(rules["hostOverlap"])).length>.02
        dot=sum(a*b for a,b in zip(f.normal,normal))
        role="front" if dot>.6 else "back" if dot<-.6 else "side"
        replace=role in roles or f.index in getattr(block,"_tight_faces",{})
        if new or replace:
            changed.append(f.index)
        if not new and replace:
            # Remove old glazing and trim only along the edited elevation.
            nx,ny=f.normal
            def at(pt,d):return (pt[0]+nx*d,pt[1]+ny*d)
            reach=min(4,getattr(block,"_tight_faces",{}).get(f.index,9)*.49)
            masks.extend(triangles(Polygon([at(f.p0,-.08),at(f.p1,-.08),at(f.p1,reach),at(f.p0,reach)])))
    add=after.difference(before)
    cut=before.difference(after)
    # Carry cuts through overhanging trim past the old wall line.
    if cut.area>1e-4:
        outward=cut.intersection(before.boundary)
        from shapely import get_parts
        extensions=[]
        for line in get_parts(outward):
            if line.geom_type!="LineString":continue
            extensions.append(line.buffer(rules["returnDepth"],cap_style=2,join_style=2))
        from shapely.ops import unary_union
        cut=unary_union([cut,*extensions]).difference(after.buffer(.001,join_style=2))
    # A short annex must only hide the host balconies below its own roof.
    contacts=[dict(footprint=triangles(Polygon(a.footprint_local)),height=a.height)
              for a in annexes]
    if add.area>.001:contacts.append(dict(footprint=triangles(add),height=block.height))
    edges=[]
    for part in getattr(cut,"geoms",[cut]):
        if part.geom_type=="Polygon" and not part.is_empty:
            coords=list(orient(part).exterior.coords)
            edges.extend(zip(coords,coords[1:]))
    removed=triangles(cut) if cut.area>1e-4 else []
    # Keep programmatic fixtures and surroundings. Never render a second
    # facade or a second roof over the unchanged survey mesh.
    block.facade_elements=[e for e in block.facade_elements if
        (e.category=="Roof" and change_roof) or e.category=="Surroundings" or
        (e.category!="Roof" and (e.facade_index in changed or not e.model_id.startswith(("grid-","novo.","return.","detail."))))]
    if design["layout"]["segments"]["special"]=="canopy":
        changed=[]
        masks=[]
        change_roof=False
        block.facade_elements=[e for e in block.facade_elements if e.category=="Surroundings"]
    object.__setattr__(block,"_novo",(key,levels))
    object.__setattr__(block,"_splice",dict(frame=frame_points,faces=changed,
        add=[] if change_roof else triangles(add),cut=removed,edges=edges,masks=masks,contacts=contacts,
        replaceRoof=change_roof,cap=design["colors"]["roof"]))
