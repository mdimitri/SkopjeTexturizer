"""Resolve attachment edges in plan space and reuse the parent generator."""
from shapely.geometry import LineString, Polygon
from shapely.geometry.polygon import orient

from . import MEMBERS, build, recipe, storeys
from .segments import order
from .interventions import triangles


def profile(poly, host):
    """Describe a wing by distances from its party wall. Reject folded outlines."""
    pts = list(orient(poly).exterior.coords)[:-1]
    border = host.boundary.buffer(.025)
    sides = [LineString([p, pts[(i+1) % len(pts)]]) for i,p in enumerate(pts)]
    i = max(range(len(sides)), key=lambda j:sides[j].intersection(border).length)
    base = sides[i]
    if base.length < 3 or base.difference(border).length > .08:
        return
    # The shared edge runs backwards relative to the outward elevation.
    start,end = list(base.coords)[::-1]
    a = complex(*start)
    axis = (complex(*end)-a)/base.length
    knots = []
    for p in (pts[(i+j)%len(pts)] for j in range(2,len(pts))):
        q = (complex(*p)-a)/axis
        if q.real < -.02 or q.real > base.length+.02 or -q.imag < .05:
            return
        if knots and q.real-knots[-1][0]<.02:
            return
        knots.append([q.real,-q.imag])
    if len(knots)<2 or knots[0][0]>.05 or knots[-1][0]<base.length-.05:
        return
    return dict(frame=[start,end,((a-1j*axis).real,(a-1j*axis).imag)], profile=knots, width=base.length)


def prepare(block, lot, key, separate, edit):
    design = recipe(key)
    layout = design["layout"]
    rule = layout["segments"]
    if not layout["interventions"]["inheritAnnex"]:
        return
    host = Polygon(lot.footprint_local)
    current = Polygon(block.footprint_local)
    addition = current if separate else current.difference(host).buffer(-.0001,join_style=2).buffer(.0001,join_style=2)
    protected = set(getattr(block,"_tight_faces",{}))
    wings, inherited, leftover = [],set(),[]
    for poly in getattr(addition,"geoms",[addition]):
        if poly.geom_type!="Polygon" or poly.area<.001:
            continue
        spec = profile(poly.simplify(.005),host)
        faces = {f.index for f in block.facades if
                 LineString([f.p0,f.p1]).difference(poly.boundary.buffer(.03)).length<.05}
        if not spec or not faces:
            leftover.extend(triangles(poly))
            continue
        # A party wall or a tight end return gets a solid section cap.
        # A clipped end bay cannot protect angled front facets. Partition
        # those along the actual edges and only glaze clear spans.
        a,b,_=spec["frame"]
        axis=(complex(*b)-complex(*a))/spec["width"]
        blank=[]
        closed=[]
        for f in block.facades:
            if f.index not in faces & protected:continue
            u,v=[((complex(*p)-complex(*a))/axis).real for p in (f.p0,f.p1)]
            if abs(u-v)>.05:
                closed.append(sorted((u,v)))
            else:
                blank.append("left" if u<spec["width"]/2 else "right")
        spec["blank"]=blank
        special=rule["special"]
        if special!="building" or closed or spec["width"]<4.2 or max(z for _,z in spec["profile"])<3:
            spec.update(faceted=True,closed=closed,levels=max(1,round(block.levels)),
                        height=block.height)
        count = storeys(MEMBERS[key],block.levels)
        seq = order(rule,spec["width"])
        spec.update(key=key,count=count,seq=seq,remove=max(0,count-round(block.levels)),
                    edit={k:edit.get(k) for k in ("trim","hardware","metal")})
        wings.append(spec)
        inherited.update(faces)
    if not wings:
        return
    if not separate:
        block._splice["add"]=leftover
        block._splice["faces"]=[f for f in block._splice["faces"] if f not in inherited]
    object.__setattr__(block,"_wings",dict(separate=separate,items=wings,faces=sorted(inherited)))


def payload(plan):
    """Keep source geometry shared between repeated sections in a packet."""
    models={}
    items=[]
    for spec in plan["items"]:
        key,levels,seq=spec["key"],spec["count"],spec["seq"]
        if spec.get("faceted"):
            design=recipe(key)
            source=f"{key}/faceted"
            models[source]=dict(rules=design["layout"],palette=design["colors"])
            items.append(dict(spec,source=source))
            continue
        source=f"{key}/{levels}/"+",".join(map(str,seq))
        if source not in models:
            from .segments import bounds
            rows=build(key,levels,seq)
            design=recipe(key)
            dims=bounds(rows) if seq else dict(size=MEMBERS[key]["size"],centre=MEMBERS[key]["centre"])
            models[source]=dict(**dims,boxes=rows,rules=dict(design["layout"],wall=design["colors"]["wall"],frame=design["colors"]["frame"]))
        items.append(dict(spec,source=source))
    return dict(separate=plan["separate"],items=items,models=models)
