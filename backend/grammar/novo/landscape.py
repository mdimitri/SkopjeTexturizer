"""Fit shared gardens to usable polygons in local east/north metres."""
from shapely.geometry import LineString, Point, box
from shapely.ops import polylabel, unary_union
from shapely.geometry.polygon import orient

from .interventions import triangles


def parts(shape):
    return [p for p in getattr(shape, "geoms", [shape])
            if p.geom_type == "Polygon" and p.area > .01]


def language(design):
    faces = {}
    for name in ("front", "back", "side", "left"):
        face = design[name]
        windows, terraces = face["observed"]
        faces[name] = dict(pattern=face["pattern"], ground=face.get("ground",""),
                           share=terraces / max(1, windows + terraces))
    return dict(faces=faces, assembly=design["assembly"])


def landscape(shape, design, phase=0, enclosed=False, deck=False):
    """Retain a perimeter walk. Cross paths meet the centre of each passage."""
    signature = design["assembly"]
    bay = max(2.6, min(4.5, signature["bay"]))
    pattern = design["front"]["pattern"]
    radius = .32 if "brick" in pattern else 1.65 if "cantilever" in pattern else .84
    sections = design["layout"]["segments"]["widths"]
    paving, beds, paths = [], [], []
    for plot in parts(shape):
        if not deck:
            paving.extend(triangles(plot))
        x,y,X,Y = plot.bounds
        w,d = X-x,Y-y
        cx,cy = (x+X)/2,(y+Y)/2
        if min(w,d)<6:
            continue
        park = plot.buffer(-(.65 if deck else 2.45), join_style=2)
        if park.is_empty:
            continue
        # The spine stays clear across the whole court. Long plots get
        # additional cross paths at the parent's structural section pitch.
        lanes = []
        if not deck:
            if enclosed or w>13:
                lanes.append(LineString([(cx,y),(cx,Y)]))
            if enclosed or d>15:
                lanes.append(LineString([(x,cy),(X,cy)]))
            along = w>=d
            period = max(12,min(23,sections[phase%len(sections)]))
            for sign in (-1,1):
                t = period
                while t<max(w,d)/2-5:
                    lanes.append(LineString([(cx+sign*t,y),(cx+sign*t,Y)]) if along else
                                 LineString([(x,cy+sign*t),(X,cy+sign*t)]))
                    t += period
            for lane in lanes:
                route = lane.buffer(1.05,cap_style=2).intersection(plot)
                paths.extend(triangles(route))
            park = park.difference(unary_union([l.buffer(2.55,cap_style=2) for l in lanes]))
            # A gathering area at the crossing opens into the garden. Give
            # loggia courts a sheltered side and towers a wider central oval.
            plaza=min(min(w,d)*.33,2*bay+radius)
            park=park.difference(Point(cx,cy).buffer(plaza,quad_segs=2 if "brick" in pattern else 6))
            if "loggia" in pattern or phase%2:
                side=cx+(-1 if phase%2 else 1)*w*.26
                park=park.difference(Point(side,cy+d*.23).buffer(plaza*.66,quad_segs=4))
        else:
            park=plot.buffer(-.32,join_style=2)
        for field in parts(park):
            if field.area<3:
                continue
            # Open a small forecourt on alternate corners. The chamfer follows
            # bay size and orientation, with concave corners rounded below.
            a,b,A,B = field.bounds
            if not deck and min(A-a,B-b)>4:
                corner = (A if (a<cx) != bool(phase%2) else a,
                          B if (b<cy) != bool(phase%3) else b)
                field = field.difference(Point(corner).buffer(min(bay,.42*min(A-a,B-b)),quad_segs=2))
            r = min(.32 if deck else radius,(A-a)*.22,(B-b)*.22)
            smooth = field.buffer(-r).buffer(r,quad_segs=3).intersection(field)
            for p in parts(smooth.simplify(.04,preserve_topology=True)):
                if p.area<2.8 or p.interiors:
                    continue
                p = orient(p)
                ring = list(p.exterior.coords)
                spot = polylabel(p,tolerance=.18)
                clearance = spot.distance(p.boundary)
                # The longest straight side with safe space behind it gets
                # a seat facing the path. Never put one across a shortcut.
                seats = []
                for u,v in zip(ring,ring[1:]):
                    edge = LineString([u,v])
                    if edge.length<2.5:
                        continue
                    q = edge.interpolate(.5, normalized=True)
                    dx,dy = (v[0]-u[0])/edge.length,(v[1]-u[1])/edge.length
                    px,py = q.x+dy*.39,q.y-dx*.39
                    pad = box(px-1.1,py-.38,px+1.1,py+.38) if abs(dx)>.99 else box(px-.38,py-1.1,px+.38,py+1.1)
                    if max(abs(dx),abs(dy))<.999 or not plot.covers(pad) or pad.intersects(p):
                        continue
                    if any(pad.distance(l)<1.85 for l in lanes):
                        continue
                    seats.append((edge.length,px,py,dx,dy))
                seat = max(seats)[1:] if seats else None
                trees = []
                if not deck and clearance>1.18:
                    trees.append([spot.x,spot.y,min(clearance-.1,bay*.54)])
                    for sign in (-1,1):
                        q = Point(spot.x+sign*bay*1.6,spot.y) if A-a>B-b else Point(spot.x,spot.y+sign*bay*1.6)
                        if p.contains(q) and q.distance(p.boundary)>1.35:
                            trees.append([q.x,q.y,min(q.distance(p.boundary)-.1,1.58)])
                beds.append(dict(ring=ring,top=triangles(p),seat=seat,trees=trees,
                                 centre=[spot.x,spot.y],radius=clearance))
    return dict(paving=paving,beds=beds,paths=paths,colors=design["colors"],
                bay=bay,phase=phase,deck=deck,spacing=signature["bars_per_bay"])
