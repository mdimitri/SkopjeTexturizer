"""3D projective geometry, coordinate transforms, and visibility utilities."""
from __future__ import annotations

import math
from typing import Callable, Dict, List, Optional, Tuple
import numpy as np

from .models import BuildingPrism, CameraCapture, FacadeInfo

EARTH_RADIUS_M = 6378137.0


class LocalProjection:
    """Equirectangular tangent-plane projection WGS84 <-> Local ENU meters (X=East, Z=North)."""

    def __init__(self, origin_lat: float, origin_lon: float):
        self.origin_lat = origin_lat
        self.origin_lon = origin_lon
        self.cos_lat = math.cos(math.radians(origin_lat))

    def to_local(self, lat: float, lon: float) -> Tuple[float, float]:
        dlat = math.radians(lat - self.origin_lat)
        dlon = math.radians(lon - self.origin_lon)
        x = dlon * self.cos_lat * EARTH_RADIUS_M
        z = dlat * EARTH_RADIUS_M
        return (float(x), float(z))

    def to_latlon(self, x: float, z: float) -> Tuple[float, float]:
        lat = self.origin_lat + math.degrees(z / EARTH_RADIUS_M)
        lon = self.origin_lon + math.degrees(x / (EARTH_RADIUS_M * self.cos_lat))
        return (float(lat), float(lon))


def signed_area_2d(pts: List[List[float]]) -> float:
    """Signed area of polygon in (x, z) plane. Positive = CCW."""
    n = len(pts)
    if n < 3:
        return 0.0
    area = 0.0
    for i in range(n):
        x0, z0 = pts[i]
        x1, z1 = pts[(i + 1) % n]
        area += x0 * z1 - x1 * z0
    return 0.5 * area


def ensure_ccw(pts: List[List[float]]) -> List[List[float]]:
    """Remove closing duplicate vertex if present and ensure CCW winding."""
    clean = [list(p) for p in pts]
    if len(clean) >= 2 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) < 1e-6:
        clean.pop()
    if len(clean) < 3:
        return clean
    if signed_area_2d(clean) < 0:
        clean.reverse()
    return clean


def build_facades(footprint_ccw: List[List[float]], *, minimum_length: float = 0.25) -> List[FacadeInfo]:
    """Construct FacadeInfo list with outward unit normals from a CCW footprint."""
    facades: List[FacadeInfo] = []
    n = len(footprint_ccw)
    for i in range(n):
        p0 = footprint_ccw[i]
        p1 = footprint_ccw[(i + 1) % n]
        dx = p1[0] - p0[0]
        dz = p1[1] - p0[1]
        length = math.hypot(dx, dz)
        if length < minimum_length:
            continue
        # For CCW polygon in (x, z), outward normal is (dz, -dx) / length
        nx = dz / length
        nz = -dx / length
        facades.append(
            FacadeInfo(
                index=len(facades),
                p0=[round(p0[0], 4), round(p0[1], 4)],
                p1=[round(p1[0], 4), round(p1[1], 4)],
                length=round(length, 4),
                normal=[round(nx, 5), round(nz, 5)],
            )
        )
    return facades


def effective_camera_params(cam: CameraCapture) -> Dict[str, float]:
    """Return effective camera pose & intrinsics including adjustments."""
    adj = cam.adjustments
    return {
        "x": cam.x + adj.dx,
        "y": cam.y + adj.dy,
        "z": cam.z + adj.dz,
        "yaw": cam.yaw + adj.d_yaw,
        "pitch": cam.pitch + adj.d_pitch,
        "roll": cam.roll + adj.d_roll,
        "fov": max(20.0, min(150.0, cam.fov + adj.d_fov)),
        "width": float(cam.width),
        "height": float(cam.height),
    }


def camera_basis(yaw_deg: float, pitch_deg: float, roll_deg: float) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Compute (forward, right, up) unit vectors in local ENU (X=East, Y=Up, Z=North)."""
    yaw = math.radians(yaw_deg)
    pitch = math.radians(pitch_deg)
    roll = math.radians(roll_deg)

    sy, cy = math.sin(yaw), math.cos(yaw)
    sp, cp = math.sin(pitch), math.cos(pitch)

    forward = np.array([sy * cp, sp, cy * cp], dtype=np.float64)
    right0 = np.array([cy, 0.0, -sy], dtype=np.float64)
    up0 = np.cross(forward, right0)
    up0 /= (np.linalg.norm(up0) + 1e-12)

    sr, cr = math.sin(roll), math.cos(roll)
    right = right0 * cr - up0 * sr
    up = right0 * sr + up0 * cr
    return forward, right, up


def vfov_to_hfov(vfov_deg: float, width: float = 1600.0, height: float = 900.0) -> float:
    """Google Maps Street View URLs express fov (the `y` value) as the VERTICAL field of view."""
    return math.degrees(2.0 * math.atan(math.tan(math.radians(vfov_deg) * 0.5) * width / height))


def focal_length_px(width: float, fov_deg: float) -> float:
    return (width * 0.5) / math.tan(math.radians(fov_deg) * 0.5)


def project_points(
    points_3d: np.ndarray,
    cam_params: Dict[str, float],
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Project Nx3 points in local (X, Y, Z) to Nx2 image pixels (u, v) and depth array.
    """
    pos = np.array([cam_params["x"], cam_params["y"], cam_params["z"]], dtype=np.float64)
    forward, right, up = camera_basis(cam_params["yaw"], cam_params["pitch"], cam_params["roll"])
    f = focal_length_px(cam_params["width"], cam_params["fov"])
    cx = cam_params["width"] * 0.5
    cy = cam_params["height"] * 0.5

    d = points_3d - pos[None, :]
    depth = d @ forward
    x_cam = d @ right
    y_cam = d @ up

    safe_depth = np.where(np.abs(depth) < 1e-4, 1e-4, depth)
    u = cx + f * (x_cam / safe_depth)
    v = cy - f * (y_cam / safe_depth)
    return np.stack([u, v], axis=-1), depth


def clip_polygon_near_plane(
    pts_3d: List[np.ndarray],
    pos: np.ndarray,
    forward: np.ndarray,
    near: float = 0.25,
) -> List[np.ndarray]:
    """Sutherland-Hodgman clip of a 3D polygon against depth >= near."""
    if not pts_3d:
        return []
    out: List[np.ndarray] = []
    n = len(pts_3d)
    depths = [float(np.dot(p - pos, forward)) for p in pts_3d]
    for i in range(n):
        p0, d0 = pts_3d[i], depths[i]
        p1, d1 = pts_3d[(i + 1) % n], depths[(i + 1) % n]
        in0 = d0 >= near
        in1 = d1 >= near
        if in0 and in1:
            out.append(p1)
        elif in0 and not in1:
            t = (near - d0) / (d1 - d0 + 1e-12)
            out.append(p0 + t * (p1 - p0))
        elif not in0 and in1:
            t = (near - d0) / (d1 - d0 + 1e-12)
            out.append(p0 + t * (p1 - p0))
            out.append(p1)
    return out


def fitted_faces(building):
    if not building.fitted_axes:
        return building.facades
    return [f.model_copy(update=building.fitted_axes[f.index].model_dump())
            for f in building.facades if f.index in building.fitted_axes]


def project_building_to_camera(
    building: BuildingPrism,
    cam: CameraCapture,
    override_params: Optional[Dict[str, float]] = None,
    override_height: Optional[float] = None,
) -> Dict:
    """Project all front-facing facades and roofline of a building prism into camera pixels."""
    params = override_params if override_params is not None else effective_camera_params(cam)
    h = override_height if override_height is not None else building.height
    pos = np.array([params["x"], params["y"], params["z"]], dtype=np.float64)
    forward, right, up = camera_basis(params["yaw"], params["pitch"], params["roll"])
    f = focal_length_px(params["width"], params["fov"])
    cx = params["width"] * 0.5
    cy = params["height"] * 0.5
    w_img, h_img = params["width"], params["height"]

    projected_facades = []
    any_visible = False

    review_fit = override_params is None and bool(building.fitted_axes)
    for fac in (fitted_faces(building) if review_fit else building.facades):
        # Check if camera is on the outward side of the facade
        mid_x = 0.5 * (fac.p0[0] + fac.p1[0])
        mid_z = 0.5 * (fac.p0[1] + fac.p1[1])
        to_cam_x = params["x"] - mid_x
        to_cam_z = params["z"] - mid_z
        dot_n = to_cam_x * fac.normal[0] + to_cam_z * fac.normal[1]
        if dot_n <= 0.0:
            continue

        quad_3d = [
            np.array([fac.p0[0], 0.0, fac.p0[1]], dtype=np.float64),
            np.array([fac.p1[0], 0.0, fac.p1[1]], dtype=np.float64),
            np.array([fac.p1[0], h, fac.p1[1]], dtype=np.float64),
            np.array([fac.p0[0], h, fac.p0[1]], dtype=np.float64),
        ]
        clipped = clip_polygon_near_plane(quad_3d, pos, forward, near=0.3)
        if len(clipped) < 3:
            continue

        arr = np.stack(clipped, axis=0)
        uv, depth = project_points(arr, params)

        # Check if bounding box overlaps image frame
        u_min, u_max = float(uv[:, 0].min()), float(uv[:, 0].max())
        v_min, v_max = float(uv[:, 1].min()), float(uv[:, 1].max())
        if u_max < 0 or u_min > w_img or v_max < 0 or v_min > h_img:
            continue

        any_visible = True
        dist = float(np.mean(depth))
        cos_angle = dot_n / (math.hypot(to_cam_x, to_cam_z) + 1e-9)
        projected_facades.append(
            {
                "facade_index": fac.index,
                "polygon": [[round(float(p[0]), 2), round(float(p[1]), 2)] for p in uv],
                "mean_depth": round(dist, 2),
                "cos_incidence": round(float(cos_angle), 4),
            }
        )

    # Also project roof outline for 2D overlay clarity
    roof_pts = [np.array([p[0], h, p[1]], dtype=np.float64) for p in (building.fitted_footprint_local if review_fit else building.footprint_local)]
    clipped_roof = clip_polygon_near_plane(roof_pts, pos, forward, near=0.3)
    roof_poly = []
    if len(clipped_roof) >= 3:
        uv_r, _ = project_points(np.stack(clipped_roof, axis=0), params)
        roof_poly = [[round(float(p[0]), 2), round(float(p[1]), 2)] for p in uv_r]

    return {
        "building_id": building.id,
        "visible": any_visible,
        "height": h,
        "facades": projected_facades,
        "roof_polygon": roof_poly,
    }


def project_facade_elements(building: BuildingPrism, cam: CameraCapture) -> List[Dict]:
    """Project placed facade element bounds into a camera for visual match review."""
    if not building.facade_elements:
        return []
    params = effective_camera_params(cam)
    out: List[Dict] = []
    faces = {f.index: f for f in fitted_faces(building)}
    for element in building.facade_elements:
        half_w = max(0.03, float(element.width) * 0.5)
        half_h = max(0.03, float(element.height) * 0.5)
        has_outline = element.mount == "facade" and bool(element.outline_uv)
        if has_outline:
            facade = faces.get(element.facade_index)
            if facade is None:
                continue
            uv_local = np.asarray(element.outline_uv, dtype=np.float64)
            start = np.asarray(facade.p0)
            step = np.asarray(facade.p1) - start
            offset = (element.surface_offset_m or 0) + element.depth + .008
            world = start + uv_local[:, 0, None] * step + offset * np.asarray(facade.normal)
            points = np.column_stack((world[:, 0], uv_local[:, 1] * building.height, world[:, 1]))
        elif element.mount == "roof":
            fp = building.footprint_local or building.fitted_footprint_local
            if len(fp) < 3 or not building.facades:
                continue
            primary = max(building.facades, key=lambda f: f.length)
            dx = primary.p1[0] - primary.p0[0]
            dz = primary.p1[1] - primary.p0[1]
            flen = max(0.01, math.hypot(dx, dz))
            ax_u = np.array([dx / flen, dz / flen], dtype=np.float64)
            ax_v = np.array([-ax_u[1], ax_u[0]], dtype=np.float64)
            pts_fp = np.asarray(fp, dtype=np.float64)
            pu_vals = pts_fp @ ax_u
            pv_vals = pts_fp @ ax_v
            pu = float(pu_vals.min() + element.u * (pu_vals.max() - pu_vals.min()))
            pv = float(pv_vals.min() + element.v * (pv_vals.max() - pv_vals.min()))
            cx, cz = float(pu * ax_u[0] + pv * ax_v[0]), float(pu * ax_u[1] + pv * ax_v[1])
            spans = [s for f in building.facades for s in f.roof_spans]
            deck = min(building.height, *(min(s.left_m, s.right_m) - 0.4 for s in spans)) if spans else building.height
            lift = float(element.surface_offset_m or 0.0)
            center = np.array([cx, deck + lift + half_h, cz], dtype=np.float64)
            axes = (np.array([ax_u[0], 0.0, ax_u[1]]), np.array([ax_v[0], 0.0, ax_v[1]]))
        else:
            if element.facade_index not in faces:
                continue
            facade = faces[element.facade_index]
            dx = facade.p1[0] - facade.p0[0]
            dz = facade.p1[1] - facade.p0[1]
            length = max(0.01, math.hypot(dx, dz))
            tangent = np.array([dx / length, 0.0, dz / length], dtype=np.float64)
            normal = np.array([facade.normal[0], 0.0, facade.normal[1]], dtype=np.float64)
            surface = next((
                piece.offset_m for piece in facade.pieces
                if piece.u0 <= element.u <= piece.u1 and piece.v0 <= element.v <= piece.v1
            ), 0.0)
            offset = surface + (element.depth if element.rectangular else element.depth * 0.5) + 0.035
            if element.surface_offset_m is not None:
                offset = element.surface_offset_m + element.depth + .008
            cx = facade.p0[0] + dx * element.u + facade.normal[0] * offset
            cz = facade.p0[1] + dz * element.u + facade.normal[1] * offset
            center = np.array([cx, building.height * element.v, cz], dtype=np.float64)
            axes = (tangent, normal)

        if not has_outline:
            a, b = axes
            up = np.array([0.0, half_h, 0.0])
            points = np.stack([
                center - a * half_w - up,
                center + a * half_w - up,
                center + a * half_w + up,
                center - a * half_w + up,
            ])
        uv, depth = project_points(points, params)
        if np.any(depth <= 0.3):
            continue
        if (uv[:, 0].max() < 0 or uv[:, 0].min() > params["width"]
                or uv[:, 1].max() < 0 or uv[:, 1].min() > params["height"]):
            continue
        out.append({
            "id": element.id,
            "category": element.category,
            "variant": element.variant,
            "polygon": [[round(float(p[0]), 2), round(float(p[1]), 2)] for p in uv],
            "color_rgb": element.color_rgb,
            "fit_confidence": element.fit_confidence,
        })
    return out


def _ray_segment_intersect_2d(
    ox: float, oz: float, dx: float, dz: float,
    ax: float, az: float, bx: float, bz: float,
) -> Optional[float]:
    """Return ray parameter t > 0 where ray O + t*D intersects segment AB, else None."""
    sx = bx - ax
    sz = bz - az
    denom = dx * sz - dz * sx
    if abs(denom) < 1e-9:
        return None
    qpx = ax - ox
    qpz = az - oz
    t = (qpx * sz - qpz * sx) / denom
    u = (qpx * dz - qpz * dx) / denom
    if t > 0.05 and 0.0 <= u <= 1.0:
        return t
    return None


# Fitting uses walls up to 100 m away, so buildings beyond this cannot contribute or hide one.
VISIBILITY_RANGE_M = 150.0


class TaskCancelled(Exception):
    """A long calculation was stopped by the user."""


class VisibilityIndex:
    """Find the buildings a camera sees without testing the whole city."""

    def __init__(self, buildings: List[BuildingPrism], max_distance_m: float = VISIBILITY_RANGE_M) -> None:
        from shapely import STRtree, box

        self.buildings = buildings
        self.ids = {b.id for b in buildings}
        self.range = max_distance_m
        self.footprints = [np.array(b.footprint_local or [b.centroid_local], dtype=np.float64) for b in buildings]
        self.tree = STRtree([box(*f.min(axis=0), *f.max(axis=0)) for f in self.footprints])

    def visible(self, cam: CameraCapture) -> List[str]:
        """Buildings spanning at least 10% of image width inside the view.

        This is a geometric projection, not an occlusion or image recognition test.
        A planned view has no image yet, so it is linked only to the building it was planned for.
        """
        from shapely.geometry import Point, Polygon, box
        from shapely.ops import unary_union

        if not cam.enabled:
            return []
        if cam.extra.get("planned"):
            target = cam.extra.get("target_building_id")
            return [target] if target in self.ids else []
        params = effective_camera_params(cam)
        position = Point(params["x"], params["z"])
        if math.isinf(self.range):
            nearby = range(len(self.buildings))
        else:
            nearby = sorted(self.tree.query(position, predicate="dwithin", distance=self.range))
        forward = camera_basis(params["yaw"], params["pitch"], params["roll"])[0]
        frame = box(0, 0, params["width"], params["height"])
        result = []
        for index in nearby:
            building = self.buildings[index]
            rise = max(-params["y"] * forward[1], (building.height - params["y"]) * forward[1])
            ahead = (self.footprints[index] - (params["x"], params["z"])) @ (forward[0], forward[2])
            if ahead.max() + rise < 0.3:  # Entirely behind the camera.
                continue
            visible = []
            for facade in project_building_to_camera(building, cam, override_params=params)["facades"]:
                polygon = Polygon(facade["polygon"])
                if not polygon.is_valid:
                    polygon = polygon.buffer(0)
                if not polygon.is_empty:
                    part = polygon.intersection(frame)
                    if not part.is_empty and part.area > 0:
                        visible.append(part)
            if visible:
                xmin, _, xmax, _ = unary_union(visible).bounds
                if xmax - xmin >= params["width"] * 0.1:
                    result.append(building.id)
        return result


def find_visibility_links(
    buildings: List[BuildingPrism],
    cameras: List[CameraCapture],
    max_distance_m: float = VISIBILITY_RANGE_M,
    progress: Optional[Callable[[int, int], None]] = None,
    cancelled: Optional[Callable[[], bool]] = None,
) -> Dict[str, List[str]]:
    """Return {camera id: visible building ids} without changing any object, so it can run in a worker thread."""
    index = VisibilityIndex(buildings, max_distance_m)
    links = {}
    for done, cam in enumerate(cameras):
        if cancelled and done % 20 == 0 and cancelled():
            raise TaskCancelled()
        links[cam.id] = index.visible(cam)
        if progress:
            progress(done + 1, len(cameras))
    return links


def apply_visibility_links(
    buildings: List[BuildingPrism], cameras: List[CameraCapture], links: Dict[str, List[str]],
) -> None:
    observers: Dict[str, List[str]] = {b.id: [] for b in buildings}
    for cam in cameras:
        cam.visible_building_ids = [bid for bid in links.get(cam.id, []) if bid in observers]
        for bid in cam.visible_building_ids:
            observers[bid].append(cam.id)
    for building in buildings:
        building.observing_camera_ids = observers[building.id]


def compute_visibility_links(
    buildings: List[BuildingPrism],
    cameras: List[CameraCapture],
    max_distance_m: float = VISIBILITY_RANGE_M,
) -> None:
    """Recalculate every camera-building link."""
    apply_visibility_links(buildings, cameras, find_visibility_links(buildings, cameras, max_distance_m))


def relink_camera(buildings: Dict[str, BuildingPrism], cam: CameraCapture, visible: List[str]) -> None:
    """Replace one camera's links and leave all others alone."""
    visible = [bid for bid in visible if bid in buildings]
    keep = set(visible)
    for building in buildings.values():
        if cam.id in building.observing_camera_ids and building.id not in keep:
            building.observing_camera_ids = [cid for cid in building.observing_camera_ids if cid != cam.id]
    for bid in visible:
        if cam.id not in buildings[bid].observing_camera_ids:
            buildings[bid].observing_camera_ids.append(cam.id)
    cam.visible_building_ids = visible
