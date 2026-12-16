"""Plan additional Street View requests from actual segmented wall coverage."""

import json
import math
from pathlib import Path

import cv2
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from .capture_metadata import MAX_CAPTURE_HFOV
from .capture_planner import (
    MAX_CAPTURE_POINTS,
    MAX_FACADE_SPAN_M,
    camera_clearance_area,
    frame_facade,
)
from .facade_reconstructor import _wall_points
from .facade_visibility import scene_depth, surface_at_pixels, wall_distance
from .geometry import effective_camera_params, project_points
from .region_captures import PLAN_ROOT, has_pending_capture, plan_camera_id
from .segmentation import load_verified_mask

MIN_COVERAGE = 0.10


def weak_facades(state, ids, distance):
    scene = list(state.buildings.values())
    targets = [b for b in scene if not ids or b.id in ids]
    cameras = [c for c in state.cameras.values() if c.enabled and c.capture_status == "loaded"]
    if not cameras:
        raise ValueError("Load Street View images and run YOLO26 segmentation first.")
    walls = {}
    for cam in cameras:
        relevant = [b for b in targets if cam.id in b.observing_camera_ids]
        if ids and not relevant:
            continue
        mask = load_verified_mask(cam)
        if not cam.segmented or mask is None or mask.shape != (cam.height, cam.width):
            raise ValueError("Run YOLO26 semantic segmentation on all enabled photos in this scope first.")
        if not relevant:
            continue
        params = effective_camera_params(cam)
        depth = scene_depth(cam, params, scene, ownership=True)
        for building in relevant:
            for f in building.facades:
                dx, dz = params["x"] - f.p0[0], params["z"] - f.p0[1]
                if (
                    f.length < 2.5
                    or dx * f.normal[0] + dz * f.normal[1] < 1
                    or wall_distance(f, params["x"], params["z"]) > distance
                ):
                    continue
                points = _wall_points(f, building.height, (36, max(12, min(180, round(f.length * 2)))))
                uv, z = project_points(points.reshape(-1, 3), params)
                x, y = uv.T.astype(np.float32).reshape(2, *points.shape[:2])
                inside = (
                    (z.reshape(x.shape) > 0.5)
                    & (x >= 1)
                    & (y >= 1)
                    & (x < cam.width - 1)
                    & (y < cam.height - 1)
                )
                inside &= np.hypot(points[:, :, 0] - params["x"], points[:, :, 2] - params["z"]) <= distance
                key = (building.id, f.index)
                inside &= surface_at_pixels(depth, key, x, y, cam.width, cam.height)
                # Ignore accidental slivers at frame edges and walls behind other buildings.
                if inside.mean() < 0.05 or np.ptp(x[inside]) < 0.025 * cam.width:
                    continue
                seen, usable = walls.setdefault(key, (np.zeros_like(inside), np.zeros_like(inside)))
                seen |= inside
                usable |= inside & (cv2.remap(mask, x, y, cv2.INTER_NEAREST) > 127)
    return {
        key: (seen, usable)
        for key, (seen, usable) in walls.items()
        if seen.mean() >= MIN_COVERAGE and usable.mean() < MIN_COVERAGE
    }


def alternatives(b, f, coverage, count, projection, prior, excluded, solid, distance):
    seen, usable = coverage
    spans = math.ceil(f.length / MAX_FACADE_SPAN_M)
    # Aim first at the span with the most missing visible surface.
    missing = np.array_split(seen & ~usable, spans, axis=1)
    order = sorted(range(spans), key=lambda j: -missing[j].mean())
    width = f.length / spans
    preferred = min(distance, max(10, b.height * 0.95, width * 0.75))
    nx, nz = f.normal
    for i in range(count):
        segment = order[i % spans]
        u = (segment + 0.5) / spans
        mx, mz = [a + u * (c - a) for a, c in zip(f.p0, f.p1)]
        choices = []
        for scale in (1, 0.75, 1.35, 1.8):
            for fraction in (-0.55, 0.55, -0.9, 0.9, -0.28, 0.28, -1.2, 1.2, 0):
                d = preferred * scale
                x, z = mx + d * (nx - nz * fraction), mz + d * (nz + nx * fraction)
                radius = math.hypot(x - mx, z - mz)
                if radius > distance or excluded.covers(Point(x, z)):
                    continue
                if solid.intersects(LineString([(x, z), (mx + 0.2 * nx, mz + 0.2 * nz)])):
                    continue
                separation = min((math.hypot(x - px, z - pz) for px, pz in prior), default=preferred)
                if separation < 3:
                    continue
                framing = frame_facade(radius, width, b.height)
                quality = (
                    min(separation, preferred) / preferred - abs(scale - 1) * 0.48 - abs(fraction) * 0.22
                )
                choices.append((quality, x, z, radius, framing))
        if not choices:
            continue
        _, x, z, radius, framing = max(choices, key=lambda p: p[0])
        prior.append((x, z))
        lat, lon = projection.to_latlon(x, z)
        tlat, tlon = projection.to_latlon(mx, mz)
        yield {
            "lat": round(lat, 7),
            "lon": round(lon, 7),
            "heading": round(math.degrees(math.atan2(mx - x, mz - z)) % 360, 1),
            "pitch": framing["pitch"],
            "fov": framing["fov"],
            "osm_building_id": b.id,
            "facade_mid": {"lat": tlat, "lon": tlon},
            "facade_index": f.index,
            "facade_span_index": segment,
            "facade_span_count": spans,
            "facade_width_m": width,
            "building_height_m": b.height,
            "requested_distance_m": round(radius, 1),
            "framing_may_crop": framing["required_fov"] > MAX_CAPTURE_HFOV,
            "extra_view": True,
            "in_capture_limit": True,
        }


def extra_plan(state, req, save=False):
    ref = state.meta.get("capture_plan_path") or PLAN_ROOT / (Path(state.data_dir).name + ".json")
    path = Path(ref).resolve()
    if not state.meta.get("region_bounds") or path.parent != PLAN_ROOT.resolve() or not path.is_file():
        raise ValueError("Open the saved work area with its original capture plan first.")
    plan = json.loads(path.read_text(encoding="utf-8"))
    points = plan["points"]
    saved = plan.get("region_bounds")
    from .region_boxes import same_region
    if saved and not same_region(saved, state.meta["region_bounds"]):
        raise ValueError("The saved plan belongs to a different work area.")
    weak = weak_facades(state, req.building_ids, req.facade_max_distance_m)
    buildings = list(state.buildings.values())
    excluded = camera_clearance_area(buildings)
    solid = unary_union([Polygon(b.footprint_local).buffer(0) for b in buildings])
    selected = []
    details = []
    next_id = max((p["idx"] for p in points), default=-1) + 1
    for (bid, index), coverage in sorted(weak.items()):
        b = state.buildings[bid]
        f = next(f for f in b.facades if f.index == index)
        existing = [p for p in points if p.get("osm_building_id") == bid and p.get("facade_index") == index]
        pending = [
            p
            for p in existing
            if p.get("extra_view")
            and p.get("enabled", True)
            and p.get("in_capture_limit", True)
            and p.get("requested_distance_m", 0) <= req.facade_max_distance_m
            and ((cam := state.cameras.get(plan_camera_id(p))) is None or has_pending_capture(cam))
        ]
        count = req.extra_views_per_facade
        batch = pending[:count]
        prior = [state.projection.to_local(p["lat"], p["lon"]) for p in existing]
        prior.extend((c.x, c.z) for c in state.cameras.values() if c.id in b.observing_camera_ids)
        for p in alternatives(
            b,
            f,
            coverage,
            count - len(batch),
            state.projection,
            prior,
            excluded,
            solid,
            req.facade_max_distance_m,
        ):
            if len(points) >= MAX_CAPTURE_POINTS:
                raise ValueError(
                    f"Plan would exceed {MAX_CAPTURE_POINTS} cameras. Reduce extra views or select fewer buildings."
                )
            p.update(idx=next_id, viewpoint=next_id + 100)
            next_id += 1
            points.append(p)
            batch.append(p)
        selected.extend(p["idx"] for p in batch)
        details.append(
            {
                "building": bid,
                "face": index,
                "coverage": round(float(coverage[1].mean()) * 100, 1),
                "count": len(batch),
            }
        )
    if save and selected:
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(plan, indent=2), encoding="utf-8")
        temp.replace(path)
    return path, plan, selected, details
