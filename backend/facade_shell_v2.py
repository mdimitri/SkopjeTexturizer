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


def _merge_bands(raw, tol, min_width):
    """Robust 1D skyline: absorb narrow bands and bands within `tol` m of a neighbour.

    Heights are width-weighted means (never snapped to storey multiples, which created
    spurious alternating tops). Repeats until every band is wide and distinct.
    """
    bands = [list(r) for r in sorted(raw, key=lambda x: x[0])]
    while len(bands) > 1:
        widths = [max(b[1] - b[0], 1e-6) for b in bands]
        gaps = [abs(a[2] - c[2]) for a, c in zip(bands, bands[1:])]
        i = int(np.argmin(gaps))
        narrow = int(np.argmin(widths))
        if gaps[i] <= tol:
            j = i
        elif widths[narrow] < min_width:
            j = narrow if narrow == 0 else (narrow - 1 if narrow == len(bands) - 1 or
                                            gaps[narrow - 1] <= gaps[narrow] else narrow)
        else:
            break
        a, c = bands[j], bands[j + 1]
        wa, wc = max(a[1] - a[0], 1e-6), max(c[1] - c[0], 1e-6)
        bands[j:j + 2] = [[min(a[0], c[0]), max(a[1], c[1]), (a[2] * wa + c[2] * wc) / (wa + wc)]]
    return [[lo, hi, round(h, 1)] for lo, hi, h in bands]


def _axis_bands_for_face(f, b, axis):
    """Extract robust skyline height bands along `axis` from facade `f`."""
    origin = float(np.dot(f.p0, axis))
    direction = float(np.dot(np.subtract(f.p1, f.p0), axis))
    step = b.height / max(1, b.levels or round(b.height / 3.1))
    raw = []
    for span in f.roof_spans:
        avg_h = 0.5 * (span.left_m + span.right_m)
        top = float(np.clip(avg_h, step, b.height + 2.5 * step))
        a = origin + span.u0 * direction
        c = origin + span.u1 * direction
        lo, hi = (a, c) if a <= c else (c, a)
        raw.append([lo, hi, top])
    return _merge_bands(raw, tol=max(1.2, 0.5 * step), min_width=max(4.0, 0.06 * abs(direction)))


def roof_bands(b):
    """Choose primary (and optional orthogonal) supported skyline axes for 2D stepped massing."""
    candidates = [f for f in b.facades if f.roof_spans and f.coverage > 0.35]
    if not candidates:
        return None
    f = max(candidates, key=lambda x: x.length * x.coverage)
    axis = np.subtract(f.p1, f.p0) / max(f.length, 1e-4)
    bands = _axis_bands_for_face(f, b, axis)
    if len(bands) < 2:
        return None
    return axis, bands


def reconstruct_building_volumes(b, ortho=True):
    """Decompose a single OSM footprint into multi-height 2D BuildingVolume sub-prisms.

    Combines orthogonal skyline bands (primary + perpendicular facades) with PolyFit-style
    storey-plane snapping so stepped pyramids, twin-wing towers, and L-blocks
    produce distinct intersecting 3D volumes with exposed horizontal terrace decks.
    """
    from .models import BuildingVolume

    if not b.facades or len(b.footprint_local) < 3:
        return []
    candidates = [f for f in b.facades if f.roof_spans and f.coverage > 0.35]
    fp_raw = np.array(b.fitted_footprint_local or b.footprint_local, dtype=np.float64)
    if not candidates:
        return [BuildingVolume(
            footprint_local=[[round(float(x), 4), round(float(z), 4)] for x, z in fp_raw],
            bottom_m=0.0, top_m=round(float(b.height), 3),
            confidence=0.65, source_camera_ids=[],
        )]

    f_u = max(candidates, key=lambda x: x.length * x.coverage)
    axis_u = np.subtract(f_u.p1, f_u.p0) / max(f_u.length, 1e-4)
    axis_v = np.array([-axis_u[1], axis_u[0]], dtype=np.float64)

    footprint = Polygon(np.column_stack([fp_raw @ axis_u, fp_raw @ axis_v])).buffer(0)
    if footprint.is_empty:
        return []
    left, low, right, high = footprint.bounds

    u_bands = _axis_bands_for_face(f_u, b, axis_u)
    if not u_bands:
        u_bands = [[left - 1.0, right + 1.0, float(b.height)]]
    else:
        u_bands[0][0], u_bands[-1][1] = left - 1.0, right + 1.0

    # Look for an orthogonal facade with independent skyline steps (2D pyramid / L-step!).
    orth_cands = [
        f for f in candidates
        if f.index != f_u.index
        and abs(float(np.dot(np.subtract(f.p1, f.p0) / max(f.length, 1e-4), axis_u))) < 0.28
    ]
    if orth_cands and ortho:
        f_v = max(orth_cands, key=lambda x: x.length * x.coverage)
        v_bands = _axis_bands_for_face(f_v, b, axis_v)
        if len(v_bands) >= 2:
            v_bands[0][0], v_bands[-1][1] = low - 1.0, high + 1.0
        else:
            v_bands = [[low - 1.0, high + 1.0, float(b.height) + 100.0]]
    else:
        v_bands = [[low - 1.0, high + 1.0, float(b.height) + 100.0]]

    # Build 2D grid of volume cells; each cell takes min(h_u, h_v) where both axes observe a step.
    volumes = []
    cam_ids = sorted({cid for f in candidates for cid in (f.source_camera_ids or [])})[:6]
    for ul, ur, hu in u_bands:
        for vl, vr, hv in v_bands:
            top_h = min(hu, hv)
            cell = footprint.intersection(box(ul, vl, ur, vr))
            if cell.is_empty or cell.area < 1.5:
                continue
            polys = [cell] if cell.geom_type == "Polygon" else [g for g in getattr(cell, "geoms", ()) if g.geom_type == "Polygon"]
            for poly in polys:
                if poly.area < 1.5:
                    continue
                coords_world = [
                    [round(float(axis_u[0] * pu + axis_v[0] * pv), 4),
                     round(float(axis_u[1] * pu + axis_v[1] * pv), 4)]
                    for pu, pv in list(poly.exterior.coords)[:-1]
                ]
                if len(coords_world) >= 3:
                    volumes.append(BuildingVolume(
                        footprint_local=coords_world,
                        bottom_m=0.0,
                        top_m=round(float(top_h), 3),
                        confidence=round(float(min(0.95, 0.55 + 0.40 * f_u.coverage)), 3),
                        source_camera_ids=cam_ids,
                    ))
    return volumes


def massing_candidates(b):
    """Alternative volume decompositions to be ranked against photo silhouettes."""
    out = [("u", reconstruct_building_volumes(b, ortho=False)),
           ("uv", reconstruct_building_volumes(b, ortho=True))]
    flat = reconstruct_building_volumes(b, ortho=False)
    if flat:
        from .models import BuildingVolume
        out.append(("flat", [BuildingVolume(footprint_local=[list(p) for p in
                   (b.fitted_footprint_local or b.footprint_local)], bottom_m=0.0,
                   top_m=round(float(b.height), 3), confidence=0.5, source_camera_ids=[])]))
    return out


def build_shell(b, volumes=None):
    from .facade_roof import _footprint_axes
    b.v2_shell = []
    b.v2_volumes = volumes if volumes is not None else reconstruct_building_volumes(b)
    from .facade_detail_v2 import extract_material_palette
    b.v2_materials = extract_material_palette(b)
    if not b.facades or len(b.footprint_local) < 3:
        return
    roof = roof_bands(b)
    axis, bands = roof or (np.array([1.0, 0.0]), [[-1e6, 1e6, b.height]])
    normal = np.array([-axis[1], axis[0]])
    fp = np.array(b.fitted_footprint_local or b.footprint_local)
    footprint = Polygon(np.column_stack([fp @ axis, fp @ normal])).buffer(0)
    if footprint.is_empty:
        return
    left, low, right, high = footprint.bounds
    bands[0][0], bands[-1][1] = left - 1, right + 1

    def add(points, color, face=-1):
        b.v2_shell.append(dict(points=np.round(points, 5).tolist(), rgb=np.clip(color, 0, 255).astype(int).tolist(), face=face))

    def xyz(u, v, h):
        x, z = axis * u + normal * v
        return [x, h, z]

    # Emit 2D multi-volume roof decks directly from b.v2_volumes (handles both 1D bands & 2D pyramid steps!).
    vol_polys = []
    for vol in b.v2_volumes:
        vp = Polygon(vol.footprint_local).buffer(0)
        if not vp.is_empty:
            vol_polys.append((vp, vol.top_m))
            for tri in triangles(vp):
                add([[x, vol.top_m, z] for x, z in tri], [140, 145, 148])

    # Emit vertical step-wall bulkheads along shared boundaries between volumes of different heights.
    for i, (pa, ha) in enumerate(vol_polys):
        for pb, hb in vol_polys[i + 1 :]:
            if abs(ha - hb) < 0.25:
                continue
            seam = pa.boundary.intersection(pb.boundary)
            for line in getattr(seam, "geoms", [seam]):
                if line.is_empty or line.geom_type != "LineString":
                    continue
                coords = list(line.coords)
                for (x0, z0), (x1, z1) in zip(coords, coords[1:]):
                    if np.hypot(x1 - x0, z1 - z0) < 0.15:
                        continue
                    lo_h, hi_h = min(ha, hb), max(ha, hb)
                    add([[x0, lo_h, z0], [x1, lo_h, z1], [x1, hi_h, z1], [x0, hi_h, z0]], [155, 153, 148])

    vol_buffered = [(vp.buffer(0.15), hv) for vp, hv in vol_polys]

    def top_at(point):
        from shapely.geometry import Point as _Pt
        pt = _Pt(float(point[0]), float(point[1]))
        hits = [hv for vp, hv in vol_buffered if vp.contains(pt)]
        if hits:
            return max(hits)
        x = np.dot(point, axis)
        return next((h for l, r, h in bands if l <= x <= r), b.height)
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
        elements = [e for e in b.facade_elements if e.mount == "facade" and e.facade_index == f.index]
        # 1. Cut explicit ArchitecturalVoid polygons (arched portals, recessed loggias, through-openings).
        face_voids = [v for v in (getattr(b, "v2_voids", None) or []) if v.facade_index == f.index and len(v.boundary_uv) >= 3]
        for v_obj in face_voids:
            shape = Polygon(v_obj.boundary_uv).buffer(0)
            if not shape.is_valid or shape.is_empty or shape.area < 1e-6 or not outline.covers(shape):
                continue
            cu, cv = shape.representative_point().x, shape.representative_point().y
            off = next((p.offset_m for p in f.pieces if p.u0 <= cu <= p.u1 and p.v0 <= cv <= p.v1), 0.0)
            recess = float(np.clip(v_obj.recess_m, 0.25, 2.5))
            holes.append(shape)
            coords = list(shape.exterior.coords)
            for a, d in zip(coords, coords[1:]):
                add([point(*a, off), point(*d, off), point(*d, off - recess), point(*a, off - recess)],
                    np.array(f.main_color_rgb or [180] * 3) * 0.72, f.index)
            if not v_obj.through:
                # Close back wall of non-through recess so no sky leaks behind the opening.
                for tri in triangles(shape):
                    add([point(u, v, off - recess) for u, v in tri],
                        np.array(f.main_color_rgb or [180] * 3) * 0.58, f.index)

        for e in elements:
            if e.source != "manual" and e.v * b.height > top_at(start + along * e.u):
                continue
            keep.append(e)
            if e.source != "fitted" or not (e.outline_uv or e.family == "projection"):
                continue
            du, dv = e.width / (2 * f.length), e.height / (2 * b.height)
            shape = Polygon(e.outline_uv) if e.outline_uv else box(e.u - du, e.v - dv, e.u + du, e.v + dv)
            if not shape.is_valid or not outline.covers(shape):
                continue
            off = next((p.offset_m for p in f.pieces if p.u0 <= e.u <= p.u1 and p.v0 <= e.v <= p.v1), 0.0)
            depth = min(1.6, e.width * 0.38) if e.outline_uv else min(0.75, e.width * 0.22)
            if not face_voids:
                holes.append(shape)
                coords = list(shape.exterior.coords)
                for a, d in zip(coords, coords[1:]):
                    add([point(*a, off), point(*d, off), point(*d, off - depth), point(*a, off - depth)],
                        np.array(f.main_color_rgb or [180] * 3) * 0.74, f.index)
            # Recess ONLY the inner glazing/door/mullion parts (depth < 0.20) while keeping projecting
            # balcony slabs, parapets, side walls, and handrails (depth >= 0.35) protruding FORWARD!
            for part in elements:
                if part.source == "manual" or abs(part.u - e.u) > du or abs(part.v - e.v) > dv:
                    continue
                if part.depth >= 0.35:
                    part.surface_offset_m = off
                elif part is e or (part.family == "trim" and part.width <= e.width * 1.1 and part.depth < 0.16):
                    part.surface_offset_m = off - depth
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
    from .facade_validity_v2 import resolve_overlaps
    resolve_overlaps(b)
