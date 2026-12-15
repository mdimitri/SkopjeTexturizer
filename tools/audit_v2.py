"""Render shaded 3D isometric/perspective views of V1 vs V2 BuildingPrism models."""

from __future__ import annotations

import json
import math
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.getcwd())

from backend.facade_reconstructor import reconstruct_building_facades
from backend.models import BuildingPrism, CameraCapture

from pathlib import Path
from backend.facade_reconstructor import _wall_samples, _load_views
import time
ART_DIR = 'exports/v2-audit'
Path(ART_DIR).mkdir(parents=True, exist_ok=True)
def _box_quads(center, tangent, up, normal, w, h, d, rgb):
    """Build the 6 3D quads of an oriented architectural box (extruded from 0..d along normal)."""
    hw, hh = 0.5 * w, 0.5 * h
    t = tangent * hw
    u = up * hh
    n0 = np.zeros(3, dtype=np.float64)
    n1 = normal * d

    # 8 corners: back (0..3) and front (4..7)
    b0 = center - t - u + n0
    b1 = center + t - u + n0
    b2 = center + t + u + n0
    b3 = center - t + u + n0
    f0 = b0 + n1
    f1 = b1 + n1
    f2 = b2 + n1
    f3 = b3 + n1

    return [
        (np.array([f0, f1, f2, f3]), normal, rgb),    # front
        (np.array([b3, b2, f2, f3]), up, rgb),        # top
        (np.array([b0, f0, f1, b1]), -up, rgb),       # bottom
        (np.array([b1, f1, f2, b2]), tangent, rgb),   # right
        (np.array([b0, b3, f3, f0]), -tangent, rgb),  # left
    ]


def render_building_3d(building: BuildingPrism, azim_deg: float = 38.0, elev_deg: float = 24.0, img_size=(520, 440), camera=None):
    """Render a BuildingPrism in shaded 3D perspective with walls, roof, and 3D facade elements."""
    W, H = img_size
    height = max(2.0, float(building.height))
    fp = np.asarray(building.footprint_local, dtype=np.float64)
    cx, cz = float(fp[:, 0].mean()), float(fp[:, 1].mean())
    cy = 0.48 * height
    radius = max(float(np.hypot(fp[:, 0] - cx, fp[:, 1] - cz).max()), 0.55 * height, 4.0)

    az = math.radians(azim_deg)
    el = math.radians(elev_deg)
    dist = radius * 4.4
    cam_pos = np.array([
        cx + dist * math.cos(el) * math.sin(az),
        cy + dist * math.sin(el),
        cz + dist * math.cos(el) * math.cos(az),
    ])
    target = np.array([cx, cy, cz])
    fwd = target - cam_pos
    fwd /= np.linalg.norm(fwd)
    world_up = np.array([0.0, 1.0, 0.0])
    right = np.cross(fwd, world_up)
    right /= max(np.linalg.norm(right), 1e-6)
    cam_up = np.cross(right, fwd)

    fov_rad = math.radians(42.0)
    focal = 0.5 * W / math.tan(0.5 * fov_rad)

    if camera is not None:
        from backend.geometry import camera_basis, focal_length_px
        W,H = camera["width"],camera["height"]
        cam_pos = np.array([camera[k] for k in ("x","y","z")])
        fwd,right,cam_up = camera_basis(camera["yaw"],camera["pitch"],camera["roll"])
        focal = focal_length_px(W,camera["fov"])
    sun_dir = np.array([0.55, 0.72, 0.42])
    sun_dir /= np.linalg.norm(sun_dir)

    quads = []

    # 1. Ground shadow pad
    pad = radius * 1.45
    g_pts = np.array([
        [cx - pad, 0.0, cz - pad],
        [cx + pad, 0.0, cz - pad],
        [cx + pad, 0.0, cz + pad],
        [cx - pad, 0.0, cz + pad],
    ])
    quads.append((g_pts, np.array([0.0, 1.0, 0.0]), np.array([172.0, 176.0, 170.0]), -1e6))

    spans = [s for face in building.facades for s in face.roof_spans]
    deck = min([height]+[min(s.left_m,s.right_m)-.4 for s in spans])
    for surface in building.v2_shell:
        pts = np.asarray(surface["points"])
        nrm = np.cross(pts[1]-pts[0],pts[2]-pts[0])
        nrm /= max(1e-8,np.linalg.norm(nrm))
        if nrm @ (cam_pos-pts[0])<0:
            nrm *= -1
        quads.append((pts,nrm,np.array(surface["rgb"]),-.15))
    # 2. Facade wall pieces (with relief offsets!)
    for f in building.facades:
        p0 = np.array([f.p0[0], 0.0, f.p0[1]], dtype=np.float64)
        p1 = np.array([f.p1[0], 0.0, f.p1[1]], dtype=np.float64)
        n = np.array([f.normal[0], 0.0, f.normal[1]], dtype=np.float64)
        n_len = np.linalg.norm(n)
        if n_len < 1e-6:
            continue
        n /= n_len
        t = (p1 - p0) / max(f.length, 1e-4)
        u_vec = np.array([0.0, 1.0, 0.0])

        pieces = f.pieces or []
        if building.v2_shell:
            pass
        elif not pieces:
            col = np.array(f.main_color_rgb or [200, 196, 188], dtype=np.float64)
            pts = np.array([p0, p1, p1 + [0, height, 0], p0 + [0, height, 0]])
            quads.append((pts, n, col, 0.0))
        else:
            # Build neighbor lookup so we emit shaded side & horizontal terrace return walls
            # wherever adjacent pieces step in/out (matching viewer3d.js 1:1!).
            grid_map = {(round(pp.u0, 4), round(pp.v0, 4)): pp for pp in pieces}
            for p in pieces:
                # Subdivide wall pieces into ~5m x 3m grid cells so painter's sort is Z-accurate
                # across 109m-wide slabs and tall towers (zero wall-over-balcony occlusion!).
                nu_sub = max(1, int(math.ceil((p.u1 - p.u0) * f.length / 5.0)))
                nv_sub = max(1, int(math.ceil((p.v1 - p.v0) * height / 3.0)))
                us = np.linspace(p.u0, p.u1, nu_sub + 1)
                vs = np.linspace(p.v0, p.v1, nv_sub + 1)
                pcol = np.asarray(p.color_rgb, dtype=np.float64)
                for ua, ub in zip(us, us[1:]):
                    a = p0 + (p1 - p0) * ua + n * p.offset_m
                    b = p0 + (p1 - p0) * ub + n * p.offset_m
                    for va, vb in zip(vs, vs[1:]):
                        y0, y1 = va * height, vb * height
                        pts = np.array([
                            [a[0], y0, a[2]],
                            [b[0], y0, b[2]],
                            [b[0], y1, b[2]],
                            [a[0], y1, a[2]],
                        ])
                        quads.append((pts, n, pcol, -0.35))

                # Side & horizontal return walls where offset_m changes
                def _add_ret(u_a, v_a, u_b, v_b, d0, d1, rn):
                    if abs(d0 - d1) < 0.02:
                        return
                    pa = p0 + (p1 - p0) * u_a + np.array([0.0, v_a * height, 0.0])
                    pb = p0 + (p1 - p0) * u_b + np.array([0.0, v_b * height, 0.0])
                    rpts = np.array([pa + n * d0, pb + n * d0, pb + n * d1, pa + n * d1])
                    quads.append((rpts, rn, pcol * 0.86, -0.20))

                nxt_u = grid_map.get((round(p.u1, 4), round(p.v0, 4)))
                _add_ret(p.u1, p.v0, p.u1, p.v1, p.offset_m, nxt_u.offset_m if nxt_u else 0.0, t)
                if p.u0 <= 1e-4 and abs(p.offset_m) >= 0.02:
                    _add_ret(p.u0, p.v0, p.u0, p.v1, p.offset_m, 0.0, -t)
                nxt_v = grid_map.get((round(p.u0, 4), round(p.v1, 4)))
                if p.v1 < 0.999:
                    _add_ret(p.u0, p.v1, p.u1, p.v1, p.offset_m, nxt_v.offset_m if nxt_v else 0.0, u_vec)
                if p.v0 <= 1e-4 and abs(p.offset_m) >= 0.02:
                    _add_ret(p.u0, p.v0, p.u1, p.v0, p.offset_m, 0.0, -u_vec)

        for span in ([] if building.v2_shell else f.roof_spans):
            a = p0+(p1-p0)*span.u0+n*span.offset_m
            b = p0+(p1-p0)*span.u1+n*span.offset_m
            l,r = a+u_vec*span.left_m,b+u_vec*span.right_m
            color = np.asarray(span.color_rgb,float)
            quads.append((np.array([a+u_vec*deck,b+u_vec*deck,r,l]),n,color,.01))
            quads.append((np.array([l,r,r-n*1.5,l-n*1.5]),u_vec,color,.03))
        # 3. 3D Facade Elements on this face
        for e in building.facade_elements:
            if e.mount != "facade" or e.facade_index != f.index:
                continue
            off = e.surface_offset_m
            if off is None:
                piece = next((pp for pp in pieces if pp.u0 <= e.u <= pp.u1 and pp.v0 <= e.v <= pp.v1), None)
                off = piece.offset_m if piece else 0.0
            center = p0 + (p1 - p0) * e.u + np.array([0.0, e.v * height, 0.0]) + n * (off + 0.01)
            col = np.asarray(e.color_rgb, dtype=np.float64)
            # Small priority bias so foreground elements sort cleanly in front of walls
            bias = 0.08 + float(e.depth) * 0.25
            if e.outline_uv:
                points = [p0+(p1-p0)*u+u_vec*v*height+n*(off+e.depth) for u,v in e.outline_uv]
                quads.append((np.asarray(points),n,col,bias))
                continue
            for qpts, qn, qcol in _box_quads(center, t, u_vec, n, e.width, e.height, max(0.04, e.depth), col):
                quads.append((qpts, qn, qcol, bias))

    # 4. Roof cap polygon
    roof_fp = np.asarray(building.fitted_footprint_local or building.footprint_local, dtype=np.float64)
    if not building.v2_shell and len(roof_fp) >= 3:
        r_pts = np.column_stack([roof_fp[:, 0], np.full(len(roof_fp), height + 0.02), roof_fp[:, 1]])
        quads.append((r_pts, np.array([0.0, 1.0, 0.0]), np.array([152.0, 150.0, 146.0]), 0.02))

    # 5. Roof penthouses / equipment (`mount="roof"`)
    from backend.facade_roof import _footprint_axes
    axes = _footprint_axes(building)
    if axes:
        u0,_,v0,_,du,dv,axis,other = axes
        ax_u = np.array([axis[0],0.,axis[1]])
        ax_v = np.array([other[0],0.,other[1]])
        for e in building.facade_elements:
            if e.mount != "roof":
                continue
            rx,rz = axis*(u0+du*e.u)+other*(v0+dv*e.v)
            lift = float(e.surface_offset_m or 0.0)
            rh = max(0.2, float(e.height))
            rcenter = np.array([rx, (height if building.v2_shell else deck) + lift + 0.5 * rh, rz])
            for qpts, qn, qcol in _box_quads(
                rcenter, ax_u, np.array([0.0, 1.0, 0.0]), ax_v,
                e.width, rh, max(0.3, e.depth), np.asarray(e.color_rgb, dtype=np.float64),
            ):
                quads.append((qpts, qn, qcol, 0.15))

    # Project & painter's-sort all 3D polygons
    canvas = np.zeros((H, W, 3), dtype=np.uint8)
    # Subtle sky gradient background
    sky_top = np.array([150, 185, 222], dtype=np.float32)
    sky_bot = np.array([224, 232, 240], dtype=np.float32)
    t_bg = np.linspace(0.0, 1.0, H)[:, None, None]
    canvas[:] = np.clip((1.0 - t_bg) * sky_top + t_bg * sky_bot, 0, 255).astype(np.uint8)

    if camera is not None:
        canvas[:] = 0
    draw_list = []
    for pts, normal, col, bias in quads:
        if camera is not None and bias < -100:
            continue
        rel = pts - cam_pos[None, :]
        z = rel @ fwd
        if np.any(z <= 0.3):
            continue
        # Backface cull (skip faces pointing away from camera except ground/roof)
        center = pts.mean(axis=0)
        view_vec = cam_pos - center
        if bias >= 0.0 and float(np.dot(normal, view_vec)) < -0.02:
            continue
        x = (rel @ right) * (focal / z) + 0.5 * W
        y = 0.5 * H - (rel @ cam_up) * (focal / z)
        poly2d = np.rint(np.column_stack([x, y])).astype(np.int32)
        depth_key = float(z.mean()) - bias
        # Directional sunlight + hemisphere ambient shading
        ndotl = max(0.0, float(np.dot(normal, sun_dir)))
        hemi = 0.5 + 0.5 * float(normal[1])
        shade = 0.48 + 0.42 * ndotl + 0.14 * hemi
        shaded_col = np.clip(col * (1 if camera is not None else shade), 0, 255).astype(int).tolist()
        draw_list.append((depth_key, poly2d, shaded_col, bias))

    draw_list.sort(key=lambda item: -item[0])
    for _, poly2d, shaded_col, bias in draw_list:
        cv2.fillPoly(canvas, [poly2d], shaded_col)
        if camera is None and bias > 0.12:
            edge_col = [max(0, int(c * 0.72)) for c in shaded_col]
            cv2.polylines(canvas, [poly2d], True, edge_col, 1, cv2.LINE_AA)

    return canvas


def render_facade(building, face, shape):
    h, w = shape
    img = np.full((h, w, 3), face.main_color_rgb or [205, 200, 192], dtype=np.uint8)
    for p in face.pieces:
        x0, x1 = int(round(p.u0 * w)), int(round(p.u1 * w))
        y0, y1 = int(round((1.0 - p.v1) * h)), int(round((1.0 - p.v0) * h))
        img[max(0, y0):min(h, y1), max(0, x0):min(w, x1)] = p.color_rgb
    elems = [e for e in building.facade_elements if e.facade_index == face.index and e.mount == "facade"]
    elems.sort(key=lambda e: (e.depth, e.family == "trim"))
    for e in elems:
        if e.outline_uv:
            cv2.fillPoly(img,[np.int32([[u*w,(1-v)*h] for u,v in e.outline_uv])],e.color_rgb)
            continue
        u0 = e.u - 0.5 * (e.width / max(face.length, 0.5))
        u1 = e.u + 0.5 * (e.width / max(face.length, 0.5))
        v0 = e.v - 0.5 * (e.height / max(building.height, 1.0))
        v1 = e.v + 0.5 * (e.height / max(building.height, 1.0))
        x0, x1 = int(round(u0 * w)), int(round(u1 * w))
        y0, y1 = int(round((1.0 - v1) * h)), int(round((1.0 - v0) * h))
        if x1 > x0 and y1 > y0:
            img[max(0, y0):min(h, y1), max(0, x0):min(w, x1)] = e.color_rgb
    return img


def render_pair_3d(session_path: str, bldg_idx: int, out_name: str, title: str, azim: float = 38.0):
    from backend.facade_fitter_v2 import complete_neighbors_v2

    with open(session_path, encoding="utf-8") as fh:
        d = json.load(fh)
    cams = {c["id"]: CameraCapture(**c) for c in d["cameras"]}
    bs = [BuildingPrism(**b) for b in d["buildings"]]
    start = time.monotonic()
    if isinstance(bldg_idx, str):
        bldg_idx = next(i for i, b in enumerate(bs) if b.id == bldg_idx)
    b1 = bs[bldg_idx]
    # Reconstruct target building + up to 3 closest observed siblings so cross-building context runs live!
    depth_cache = {}
    v2_bs = []
    target_id = b1.id
    sib_order = sorted(
        range(len(bs)),
        key=lambda i: (0 if i == bldg_idx else 1, -len(bs[i].observing_camera_ids)),
    )[: min(int(os.getenv("AUDIT_COUNT", "4")), len(bs))]
    for idx in sib_order:
        v2_bs.append(reconstruct_building_facades(bs[idx], cams, scene=bs, depth_cache=depth_cache, fitter_version="v2"))
    ctx_updated = complete_neighbors_v2(v2_bs, {b.id for b in v2_bs})
    b2 = next(b for b in v2_bs if b.id == target_id)
    print(title, round(time.monotonic()-start,1), [(b.id,len(b.facade_elements)) for b in v2_bs], flush=True)
    views = _load_views(b1, cams, bs, depth_cache, 100.)
    strips = []
    for f1, f2 in zip(b1.facades,b2.facades):
        shape = (180, min(600,max(160,round(180*f1.length/b1.height))))
        samples = _wall_samples(f1,views,b1.height,shape)
        if not samples:
            continue
        row = np.hstack([samples[0][2],render_facade(b1,f1,shape),render_facade(b2,f2,shape)])
        strips.append(cv2.copyMakeBorder(row,3,3,0,1800-row.shape[1],0))
    if strips:
        cv2.imwrite(os.path.join(ART_DIR,'photo_v1_v2_'+out_name),np.vstack(strips)[:,:,::-1])
    offs = [rs.offset_m for f in b2.facades for rs in (f.relief_sections or [])]
    ctx_flag = any(b.id == target_id for b in ctx_updated)

    v1_a = render_building_3d(b1, azim_deg=azim, elev_deg=22.0)
    v2_a = render_building_3d(b2, azim_deg=azim, elev_deg=22.0)
    v1_b = render_building_3d(b1, azim_deg=(azim + 180.0) % 360.0, elev_deg=22.0)
    v2_b = render_building_3d(b2, azim_deg=(azim + 180.0) % 360.0, elev_deg=22.0)

    def header(im, txt):
        bar = np.full((28, im.shape[1], 3), 26, dtype=np.uint8)
        cv2.putText(bar, txt, (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.56, (242, 242, 242), 1, cv2.LINE_AA)
        return np.vstack([bar, im])

    sep_v = np.full((v1_a.shape[0] + 28, 6, 3), 45, dtype=np.uint8)
    row1 = np.hstack([header(v1_a, f"V1 3D (Front-3/4): {title}"), sep_v, header(v2_a, f"V2 3D (Front-3/4): {title}")])
    row2 = np.hstack([header(v1_b, "V1 3D (Rear-3/4)"), sep_v, header(v2_b, "V2 3D (Rear-3/4)")])
    sep_h = np.full((6, row1.shape[1], 3), 45, dtype=np.uint8)
    grid = np.vstack([row1, sep_h, row2])
    out_path = os.path.join(ART_DIR, out_name)
    cv2.imwrite(out_path, cv2.cvtColor(grid, cv2.COLOR_RGB2BGR))
    print(
        f"Saved 3D render: {out_name} ({b1.id}) relief_secs={len(offs)} "
        f"off_range=({min(offs, default=0):.2f}..{max(offs, default=0):.2f}m) ctx={ctx_flag}",
        flush=True,
    )


cases = [
    ("saved_sessions/Asnom_kuli.json", 0, "3d_asnom.png", "Asnom Kuli (seen tower)", 35.0),
    ("saved_sessions/Biser_kuli.json", 0, "3d_biser.png", "Biser Kuli (seen tower)", 42.0),
    ("saved_sessions/Jane_kafeni.json", 0, "3d_jane.png", "Jane Kafeni (seen brick tower)", 38.0),
    ("saved_sessions/tri_biseri.json", 0, "3d_tribiseri.png", "Tri Biseri (seen block)", 40.0),
    ("saved_sessions/vlae_piramidi.json", 0, "3d_vlae.png", "Vlae Piramidi (unseen pyramid)", 45.0),
    ("saved_sessions/novo_lisice_blokovi.json", 1, "3d_novo.png", "Novo Lisice (unseen 109m slab)", 30.0),
    ("saved_sessions/Kenef.json", 0, "3d_kenef.png", "Kenef (unseen block)", 40.0),
    ("saved_sessions/aeroderom_zeleni.json", 0, "3d_zeleni.png", "Aerodrom Zeleni (unseen estate)", 38.0),
]

cases += [
    ("saved_sessions/vlae_piramidi.json","osm_134206392","3d_pyramid.png","Vlae main",45),
    ("saved_sessions/karposh_kibriti.json",0,"3d_karposh.png","Karposh",38),
]
if __name__ == "__main__":
    for case in cases:
        if len(sys.argv)==1 or Path(case[2]).stem[3:] in sys.argv[1:]:
            render_pair_3d(*case)
