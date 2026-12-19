"""Recompose deep residential envelopes in local plot metres."""
from shapely.geometry import box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from . import build, recipe, MEMBERS, limits
from .segments import bounds, order
from .interventions import triangles
from .landscape import language, landscape


def eligible(key,levels,w,d):
    spec=MEMBERS[key]
    return (spec["residential"] and w>=70 and d>=max(43,spec["size"][1]*1.55)
            and levels>=max(limits(spec)[0]+5,10)
            and levels*recipe(key)["layout"]["storeys"]["pitch"]>=.68*d)


def compose(key,levels,w,d,world):
    spec=MEMBERS[key]
    design=recipe(key)
    layout=design["layout"]
    m=layout["segments"]
    pitch=layout["storeys"]["pitch"]
    low=limits(spec)[0]
    # Only enlarged lots can replace a measured envelope. Open courts are
    # needed when a fully enclosed one would be too deep for its width.
    if not eligible(key,levels,w,d):
        return
    tower=m["policy"]=="core" or spec["size"][0]<34
    twin=m["policy"]=="portal" or m["extensionRoof"]["type"]=="setback"
    kind="towers" if tower else "H" if twin or spec["size"][0]>=60 else "U"
    count=3 if tower and w>=124 else 2
    gap=max(16,min(w*.27,levels*pitch*.18))
    minimum=max(22,m["minimumPlan"][0]+8)
    if count==3 and w<3*minimum+32:count=2
    gap=min(gap,(w-count*minimum)/(count-1))
    if gap<16:return
    breadth=(w-(count-1)*gap)/count
    if tower:
        breadth=min(breadth,39)
    elif kind=="U":
        breadth=min(breadth,42)
    else:
        breadth=min(breadth,47)
    depth=min(d-8,max(23,m["minimumPlan"][1],min(38,spec["size"][1]*1.38)))
    if depth<m["minimumPlan"][1]:return
    # Wide open ends admit light to the H and U court. A pair of
    # terraced arms supports each native upper block on all four sides.
    arms=[]
    placements=[]
    for i in range(count):
        x=i*(w-breadth)/(count-1)
        if tower:
            y=0 if i%2==0 else d-depth-8
            arms.append(box(x,y,breadth+x,y+depth+8))
            y+=4
        else:
            arms.append(box(x,0,x+breadth,d))
            y=4 if kind=="U" else max(4,(d-depth)*.3) if not i else min(d-depth-4,(d-depth)*.7)
        placements.append((x+4,y,breadth-8,depth))
    spine=min(d*.39,max(13,min(21,3*layout["balcony"]["nominalWidth"]+6)))
    mid=d-spine/2 if kind=="U" else d/2
    # Carry a spine into every arm even on long plots with staggered towers.
    if tower:
        arms=[a.union(box(a.bounds[0],min(mid,a.bounds[1]),a.bounds[2],max(mid,a.bounds[3]))) for a in arms]
    base=unary_union([*arms,box(0,mid-spine/2,w,mid+spine/2)])
    # Recessed terraces and deep projecting bays create broader corner
    # shoulders than planar brick strips. Keep all bearing areas intact.
    style=language(design)
    module=style["assembly"]["bay"]
    shoulder=min(4.5,max(1.4,module*(.55+style["faces"]["front"]["share"])))
    base=base.buffer(shoulder,join_style=2).buffer(-shoulder,join_style=3).simplify(.01)
    # Closing with bevels can trim the convex corners. Retain the original
    # load-bearing rectangles and keep the result within the lot.
    base=unary_union([base,*arms,box(0,mid-spine/2,w,mid+spine/2)]).intersection(box(0,0,w,d)).simplify(.01)
    base_levels=min(levels-low,max(4,min(9,round(levels*.2))))
    setback=min(2.6,max(1.8,m["maxProjection"]))
    steps=[(0,2,0),(2,base_levels,setback*.65)]
    if base_levels>=7:
        steps=[(0,3,0),(3,base_levels-2,setback*.5),(base_levels-2,base_levels,setback)]
    bands=[]
    for start,stop,inset in steps:
        poly=base.buffer(-inset,join_style=2) if inset else base
        if poly.geom_type!="Polygon" or poly.interiors:return
        bands.append(dict(outline=list(orient(poly.simplify(.01)).exterior.coords),
                          top=triangles(poly),start=start,stop=stop))
    models={}
    upper=[]
    for i,(x,y,a,b) in enumerate(placements):
        if not poly.buffer(.01).covers(box(x,y,x+a,y+b)):return
        n=max(low,levels-base_levels-(0 if i==0 else round(levels*(.12 if i==1 else .21))))
        seq=order(m,a)
        # Reverse complete end sections together, including their roofs.
        if i%2 and seq and m["policy"]=="linear":seq=tuple(reversed(seq))
        source=str((n,seq))
        if source not in models:
            rows=build(key,n,seq)
            dims=bounds(rows) if seq else dict(size=spec["size"],centre=spec["centre"])
            models[source]=dict(**dims,boxes=rows)
        loop=[world(x,y),world(x+a,y),world(x+a,y+b),world(x,y+b)]
        if i%2:loop=loop[2:]+loop[:2]
        upper.append(dict(frame=loop,source=source,levels=n))
    # Allocate access cores and planters on exposed terraces. Check the
    # entire bounding box against the final tier and the native footprints.
    deck=poly.buffer(-1.6,join_style=2).difference(unary_union(
        [box(x-2,y-2,x+a+2,y+b+2) for x,y,a,b in placements]))
    fixtures=[]
    for arm in arms:
        free=deck.intersection(arm)
        if free.is_empty:continue
        from shapely.ops import polylabel
        part=max(getattr(free,"geoms",[free]),key=lambda p:p.area)
        if part.area<50:continue
        p=polylabel(part,tolerance=.5)
        zone=box(p.x-3,p.y-2.5,p.x+3,p.y+2.5)
        if free.covers(zone):
            fixtures.append([p.x,p.y,"stair"])
            deck=deck.difference(zone.buffer(2))
    # Leave an access path around the tower and connect the roof stairs.
    # Limit planting depth so no planting forms an impassable belt.
    strips=deck.difference(deck.buffer(-min(3.2,module),join_style=2))
    strips=strips.difference(box(0,mid-1.6,w,mid+1.6))
    for x,y,a,b in placements:
        strips=strips.difference(box(x+a/2-1.6,0,x+a/2+1.6,d))
    terraces=landscape(strips,design,deck=True)
    gardens=[]
    # Restrict landscape to the open pockets between the arms. Preserve
    # a continuous perimeter path and space outside the ground entrances.
    for left,right in zip(arms,arms[1:]):
        x0=left.bounds[2]+2.5
        x1=right.bounds[0]-2.5
        for y0,y1 in [(0,mid-spine/2-2.5),(mid+spine/2+2.5,d)]:
            if min(x1-x0,y1-y0)<6:continue
            gardens.append(dict(size=[x1-x0,y1-y0],frame=[world(x0,y0),world(x1,y0),
                                                          world(x1,y1),world(x0,y1)]))
    public=landscape(box(0,0,w,d).difference(base),design)
    return dict(kind=kind,gardens=gardens,landscape=public,terraces=terraces,style=style,
                fixtures=fixtures,upper=upper,models=models,bands=bands,base=base_levels,
                pitch=pitch,colors=design["colors"],size=[w,d],
                frame=[world(0,0),world(w,0),world(w,d),world(0,d)])
