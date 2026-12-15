"""Clip a stepped roof to the footprint and cut local wall recesses."""
import numpy as np
from shapely import affinity
from shapely.geometry import Polygon, box
from shapely.ops import triangulate, unary_union


def triangles(poly):
    if poly.is_empty:
        return
    if poly.geom_type != "Polygon":
        for part in getattr(poly, "geoms", ()):
            yield from triangles(part)
        return
    try:
        from shapely import constrained_delaunay_triangles
        faces = constrained_delaunay_triangles(poly).geoms
    except ImportError:
        faces = triangulate(poly)
    for t in faces:
        if t.area <= 1e-10:
            continue
        pt = t.representative_point()
        if not poly.contains(pt):
            continue
        # Reject degenerate sliver/bridging triangles that leak outside concave/holed polygons.
        shrunk = t.buffer(-1e-5)
        if not shrunk.is_empty and not poly.covers(shrunk):
            continue
        yield list(t.exterior.coords)[:3]


def roof_bands(b):
    """Choose one supported skyline axis so opposite walls share one roof."""
    candidates = [f for f in b.facades if f.roof_spans and f.coverage>.4]
    if not candidates:
        return None
    f = max(candidates,key=lambda x:x.length*x.coverage)
    axis = np.subtract(f.p1,f.p0)/f.length
    origin = np.dot(f.p0,axis)
    bands = []
    step = b.height/max(1,b.levels or round(b.height/3.1))
    for span in f.roof_spans:
        top = b.height+round(((span.left_m+span.right_m)/2-b.height)/step)*step
        if bands and bands[-1][2]==top:
            bands[-1][1] = origin+span.u1*f.length
        else:
            bands.append([origin+span.u0*f.length,origin+span.u1*f.length,top])
    if len(bands)<2:
        return None
    return axis,bands


def build_shell(b):
    from .facade_roof import _footprint_axes
    b.v2_shell = []
    if not b.facades or len(b.footprint_local)<3:
        return
    roof = roof_bands(b)
    axis,bands = roof or (np.array([1.,0.]),[[-1e6,1e6,b.height]])
    normal = np.array([-axis[1],axis[0]])
    fp = np.array(b.fitted_footprint_local or b.footprint_local)
    footprint = Polygon(np.column_stack([fp@axis,fp@normal])).buffer(0)
    if footprint.is_empty:
        return
    left,low,right,high = footprint.bounds
    bands[0][0],bands[-1][1] = left-1, right+1
    def add(points,color,face=-1):
        b.v2_shell.append(dict(points=np.round(points,5).tolist(),rgb=np.clip(color,0,255).astype(int).tolist(),face=face))
    def xyz(u,v,h):
        x,z = axis*u+normal*v
        return [x,h,z]
    for i,(l,r,h) in enumerate(bands):
        region = footprint.intersection(box(l,low-1,r,high+1))
        for tri in triangles(region):
            add([xyz(u,v,h) for u,v in tri],[140,145,148])
        if i:
            from shapely.geometry import LineString
            seam = footprint.intersection(LineString([(l,low-1),(l,high+1)]))
            for line in getattr(seam,"geoms",[seam]):
                if line.is_empty or line.geom_type!="LineString":
                    continue
                a,d = line.bounds[1::2]
                last = bands[i-1][2]
                add([xyz(l,a,last),xyz(l,d,last),xyz(l,d,h),xyz(l,a,h)],[155,153,148])
    def top_at(point):
        x = np.dot(point,axis)
        return next((h for l,r,h in bands if l<=x<=r),b.height)
    axes = _footprint_axes(b)
    if axes:
        u0,_,v0,_,du,dv,u,v = axes
        spans = [s for f in b.facades for s in f.roof_spans]
        deck = min([b.height]+[min(s.left_m,s.right_m)-.4 for s in spans])
        for e in b.facade_elements:
            if e.mount=="roof" and e.source!="manual":
                pos = (u0+du*e.u)*u+(v0+dv*e.v)*v
                old = (e.surface_offset_m or 0)+deck
                e.surface_offset_m = top_at(pos)-b.height+max(0,old-top_at(pos))
    keep = []
    for f in b.facades:
        start = np.array(f.p0)
        along = np.subtract(f.p1,f.p0)
        def point(u,v,d):
            x,z = start+along*u+np.array(f.normal)*d
            return [x,v*b.height,z]
        cuts = [0.,1.]
        if abs(along@axis)>.01:
            cuts += [(r-start@axis)/(along@axis) for _,r,_ in bands[:-1]]
        cuts = sorted(set(x for x in cuts if 0<=x<=1))
        outline = unary_union([box(l,0,r,top_at(start+along*((l+r)/2))/b.height)
                               for l,r in zip(cuts,cuts[1:])])
        holes = []
        elements = [e for e in b.facade_elements if e.mount=="facade" and e.facade_index==f.index]
        for e in elements:
            if e.source!="manual" and e.v*b.height>top_at(start+along*e.u):
                continue
            keep.append(e)
            if e.source!="fitted" or not (e.outline_uv or e.family=="projection"):
                continue
            du,dv = e.width/(2*f.length),e.height/(2*b.height)
            shape = Polygon(e.outline_uv) if e.outline_uv else box(e.u-du,e.v-dv,e.u+du,e.v+dv)
            if not shape.is_valid or not outline.covers(shape):
                continue
            off = next((p.offset_m for p in f.pieces if p.u0<=e.u<=p.u1 and p.v0<=e.v<=p.v1),0)
            depth = min(1.6,e.width*.38) if e.outline_uv else min(.85,e.width*.23)
            holes.append(shape)
            coords = list(shape.exterior.coords)
            for a,d in zip(coords,coords[1:]):
                add([point(*a,off),point(*d,off),point(*d,off-depth),point(*a,off-depth)],
                    np.array(f.main_color_rgb or [180]*3)*.74,f.index)
            for part in elements:
                if part.source=="manual" or abs(part.u-e.u)>du or abs(part.v-e.v)>dv:
                    continue
                if part is e or (part.family=="trim" and part.width<=e.width*1.1 and part.depth<.16):
                    part.surface_offset_m = off-depth
        wall = outline.difference(unary_union(holes)) if holes else outline
        grid = {(p.u0, p.v0): p for p in f.pieces}
        for p in f.pieces:
            v_hi = p.v1 if p.v1 < 1 else 2.0
            # Subdivide large wall pieces into bounded (~6m x 4m) cells before triangulation so
            # no giant diagonal triangle ever bridges across openings or causes painter's-sort artifacts.
            nu = max(1, int(np.ceil((p.u1 - p.u0) * f.length / 6.0)))
            nv = max(1, int(np.ceil((min(1.0, p.v1) - p.v0) * b.height / 4.0)))
            u_steps = np.linspace(p.u0, p.u1, nu + 1)
            v_steps = np.linspace(p.v0, p.v1, nv + 1)
            for ua, ub in zip(u_steps, u_steps[1:]):
                for va, vb in zip(v_steps, v_steps[1:]):
                    vb_clip = v_hi if vb >= 0.999 else float(vb)
                    region = wall.intersection(box(float(ua), float(va), float(ub), vb_clip))
                    for tri in triangles(region):
                        add([point(u, v, p.offset_m) for u, v in tri], p.color_rgb, f.index)
            for a,d,key in [((p.u1,p.v0),(p.u1,p.v1),(p.u1,p.v0)),
                            ((p.u0,p.v1),(p.u1,p.v1),(p.u0,p.v1))]:
                other = grid.get(key)
                z = other.offset_m if other else 0
                if abs(z-p.offset_m)<.02:
                    continue
                add([point(*a,p.offset_m),point(*d,p.offset_m),point(*d,z),point(*a,z)],
                    np.array(p.color_rgb)*.82,f.index)
    b.facade_elements = [e for e in b.facade_elements if e.mount!="facade"]+keep
