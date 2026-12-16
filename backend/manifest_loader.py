"""Flexible manifest.csv loader and Skopje synthetic street-view demo generator."""
from __future__ import annotations

import csv
import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
from .capture_metadata import (inspect_capture_image, is_google_street_view_url, matches_image_pose,
                               resolved_capture_pose, requested_view, screenshot_horizontal_fov)
from .config import DEMO_DATA_DIR
from .geometry import LocalProjection, build_facades, ensure_ccw, project_points
from .models import BuildingPrism, CameraCapture

# Flexible column aliases for manifest.csv
_COL_ALIASES = {
    "id": ["id", "image_id", "capture_id", "pano_id", "point_id", "uid"],
    "filename": ["filename", "file", "image", "image_name", "image_path", "path", "file_path", "img"],
    "lat": ["lat", "latitude", "y_lat", "cam_lat", "gps_lat"],
    "lon": ["lon", "lng", "longitude", "x_lon", "cam_lon", "gps_lon"],
    "yaw": ["yaw", "heading", "bearing", "azimuth", "heading_deg", "yaw_deg", "angle"],
    "pitch": ["pitch", "tilt", "pitch_deg", "elevation_angle"],
    "roll": ["roll", "roll_deg"],
    "fov": ["fov", "hfov", "fov_deg", "h_fov", "field_of_view"],
    "cam_height": ["camera_height", "cam_height", "height_m", "altitude_agl", "z", "cam_z"],
    "width": ["width", "img_width", "w"],
    "height": ["height", "img_height", "h"],
    "pano_id": ["pano_id", "panoid", "panorama_id"],
    "pano_lat": ["pano_lat", "panorama_lat"],
    "pano_lon": ["pano_lng", "pano_lon", "panorama_lng", "panorama_lon"],
    "pano_yaw": ["pano_heading", "panorama_heading"],
    "pano_pitch": ["pano_pitch", "panorama_pitch"],
    "pano_fov": ["pano_fov", "panorama_fov"],
    "is_street_view": ["is_street_view"],
}


def _find_col(headers: List[str], key: str) -> Optional[str]:
    lower_map = {h.strip().lower(): h for h in headers}
    for alias in _COL_ALIASES[key]:
        if alias in lower_map:
            return lower_map[alias]
    return None


def _parse_float(row: Dict[str, str], col: Optional[str], default: float) -> float:
    if not col:
        return default
    val = (row.get(col) or "").strip()
    if not val:
        return default
    try:
        return float(val)
    except ValueError:
        return default


def resolve_manifest_path(data_dir: Path, explicit_manifest: Optional[str] = None) -> Optional[Path]:
    if explicit_manifest:
        p = Path(explicit_manifest)
        if p.exists():
            return p
    for candidate in (
        data_dir / "manifest.csv",
        data_dir.parent / "manifest.csv",
        data_dir / "metadata.csv",
    ):
        if candidate.exists():
            return candidate
    return None


def load_manifest(
    data_dir_str: str,
    manifest_path_str: Optional[str] = None,
    max_images: Optional[int] = None,
    *,
    only_filename: Optional[str] = None,
    allow_empty: bool = False,
) -> Tuple[List[CameraCapture], LocalProjection, Dict]:
    """Load camera captures from manifest.csv and project to local ENU coordinates."""
    data_dir = Path(data_dir_str)
    manifest_path = resolve_manifest_path(data_dir, manifest_path_str)
    if manifest_path is None or not manifest_path.exists():
        raise FileNotFoundError(
            f"manifest.csv not found in {data_dir} or its parent directory."
        )

    captures: List[CameraCapture] = []
    with manifest_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames or []
        c_id = _find_col(headers, "id")
        c_file = _find_col(headers, "filename")
        c_lat = _find_col(headers, "lat")
        c_lon = _find_col(headers, "lon")
        c_yaw = _find_col(headers, "yaw")
        c_pitch = _find_col(headers, "pitch")
        c_roll = _find_col(headers, "roll")
        c_fov = _find_col(headers, "fov")
        c_cam_h = _find_col(headers, "cam_height")
        c_w = _find_col(headers, "width")
        c_h = _find_col(headers, "height")
        c_pano = _find_col(headers, "pano_id")
        c_pano_lat = _find_col(headers, "pano_lat")
        c_pano_lon = _find_col(headers, "pano_lon")
        c_pano_yaw = _find_col(headers, "pano_yaw")
        c_pano_pitch = _find_col(headers, "pano_pitch")
        c_pano_fov = _find_col(headers, "pano_fov")
        c_is_street_view = _find_col(headers, "is_street_view")

        if not c_lat or not c_lon:
            raise ValueError(
                f"manifest.csv must contain latitude/longitude columns. Found: {headers}"
            )

        rows = list(reader)
        if "idx" in headers and "final_url" in headers:
            # A retried batch view replaces its image and appends the latest pose.
            rows = list({row.get(c_file): row for row in rows}.values())
        for idx, row in enumerate(rows):
            if max_images and len(captures) >= max_images:
                break
            is_street_view = (row.get(c_is_street_view) or "").strip().lower()
            lat = _parse_float(row, c_lat, float("nan"))
            lon = _parse_float(row, c_lon, float("nan"))
            if math.isnan(lat) or math.isnan(lon):
                continue

            raw_file = (row.get(c_file) or "").strip() if c_file else ""
            if only_filename is not None and raw_file != only_filename:
                continue
            if raw_file:
                img_p = Path(raw_file)
                if not img_p.is_absolute():
                    cand1 = data_dir / raw_file
                    cand2 = manifest_path.parent / raw_file
                    img_p = cand1 if cand1.exists() else cand2
            else:
                img_p = data_dir / f"{idx:05d}.jpg"

            cap_id = (row.get(c_id) or "").strip() if c_id else ""
            if not cap_id:
                cap_id = img_p.stem or f"cam_{idx:05d}"
            # Ensure unique IDs
            if any(c.id == cap_id for c in captures):
                cap_id = f"{cap_id}_{idx}"

            image = inspect_capture_image(img_p)
            w, h, black = image or (
                int(_parse_float(row, c_w, 1024)) or 1024,
                int(_parse_float(row, c_h, 768)) or 768,
                False,
            )
            request_pose = requested_view(row.get("final_url")) if image and not black else None
            if not black and not request_pose and is_street_view in ("0", "false", "no"):
                continue

            # SkopjeImagery records both the requested point and Google's snapped panorama.
            # Use the actual panorama pose when it is available for accurate projection.
            final_url = row.get("final_url") if c_is_street_view else None
            if final_url and resolved_capture_pose(final_url) and not is_google_street_view_url(final_url):
                continue
            pano = resolved_capture_pose(final_url or "") or {}
            if image and pano and not matches_image_pose(img_p, pano):
                pano = {}
            lat = pano.get("pano_lat", _parse_float(row, c_pano_lat, lat))
            lon = pano.get("pano_lng", _parse_float(row, c_pano_lon, lon))
            yaw = _parse_float(row, c_pano_yaw, _parse_float(row, c_yaw, 0.0))
            pitch = _parse_float(row, c_pano_pitch, _parse_float(row, c_pitch, 5.0))
            fov = _parse_float(row, c_pano_fov, _parse_float(row, c_fov, 85.0))
            if pano.get("pano_heading") is not None:
                yaw = pano["pano_heading"]
            if pano.get("pano_pitch") is not None:
                pitch = pano["pano_pitch"]
            if pano.get("pano_fov") is not None:
                fov = screenshot_horizontal_fov(pano["pano_fov"], w, h)

            extra = {"osm_building_id": row["osm_building_id"]} if row.get("osm_building_id") else {}
            pending_pose = bool(image and not black and not pano and
                                (request_pose or (c_is_street_view and "idx" in row and "final_url" in row)))
            if pending_pose and request_pose:
                lat, lon, yaw, pitch, fov = request_pose
            if pending_pose:
                extra.update(pose_source="requested", retry_capture=True)
            captures.append(
                CameraCapture(
                    id=cap_id,
                    filename=img_p.name,
                    image_path=str(img_p),
                    lat=lat,
                    lon=lon,
                    y=_parse_float(row, c_cam_h, 2.5),
                    yaw=yaw % 360.0,
                    pitch=pitch,
                    roll=_parse_float(row, c_roll, 0.0),
                    fov=fov,
                    width=w,
                    height=h,
                    pano_id=pano.get("pano_id") or (row.get(c_pano) if c_pano else None),
                    enabled=image is not None and not black and not pending_pose,
                    image_url=f"/api/cameras/{cap_id}/image" if image else None,
                    capture_status=("black" if black else "pending_pose" if pending_pose else "loaded") if image else None,
                    extra=extra,
                )
            )

    if not captures and not allow_empty:
        raise ValueError("No valid camera rows found in manifest.csv.")

    origin_lat = float(np.mean([c.lat for c in captures])) if captures else 41.9959
    origin_lon = float(np.mean([c.lon for c in captures])) if captures else 21.4314
    proj = LocalProjection(origin_lat, origin_lon)

    for c in captures:
        x, z = proj.to_local(c.lat, c.lon)
        c.x = round(x, 3)
        c.z = round(z, 3)

    meta = {
        "data_dir": str(data_dir),
        "manifest_path": str(manifest_path),
        "origin_lat": origin_lat,
        "origin_lon": origin_lon,
        "camera_count": len(captures),
        "columns": headers,
    }
    return captures, proj, meta


# ---------------------------------------------------------------------------
# Built-in Skopje Demo Dataset Generator (Central Skopje / Macedonia Square)
# ---------------------------------------------------------------------------

def generate_skopje_demo_dataset(
    target_dir: Optional[Path] = None,
) -> Tuple[Path, List[BuildingPrism], LocalProjection]:
    """
    Generate a realistic Skopje street-view dataset with rendered architectural facades,
    foreground vegetation, sky, and deliberate slight GPS/yaw/FOV perturbations so
    height matching, camera calibration, YOLO26/masking, and 3D texturing can be tested
    immediately out-of-the-box.
    """
    out_dir = target_dir or DEMO_DATA_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    # Central Skopje origin (near Ploshtad Makedonija / Ul. Makedonija)
    origin_lat, origin_lon = 41.9959, 21.4314
    proj = LocalProjection(origin_lat, origin_lon)

    # Define 6 realistic Skopje city-block buildings with ground-truth heights & palettes
    specs = [
        {
            "id": "osm_skopje_101",
            "name": "Palata Makedonija",
            "address": "Ul. Makedonija 12",
            "rect": (-32.0, 12.0, -10.0, 28.0),
            "true_height": 18.5,
            "osm_height": 12.0,  # deliberately off so height matching shows improvement
            "color_bgr": (178, 198, 222),  # warm sandstone/ochre
            "trim_bgr": (215, 225, 236),
            "floors": 5,
        },
        {
            "id": "osm_skopje_102",
            "name": "Ristic Residence",
            "address": "Ul. Makedonija 18",
            "rect": (-4.0, 14.0, 18.0, 30.0),
            "true_height": 22.0,
            "osm_height": 15.0,
            "color_bgr": (185, 195, 205),  # neoclassical limestone
            "trim_bgr": (228, 232, 238),
            "floors": 6,
        },
        {
            "id": "osm_skopje_103",
            "name": "Vardar Corner House",
            "address": "Kej 13 Noemvri 4",
            "rect": (24.0, 10.0, 44.0, 26.0),
            "true_height": 14.5,
            "osm_height": 10.0,
            "color_bgr": (148, 168, 208),  # terracotta plaster
            "trim_bgr": (205, 218, 232),
            "floors": 4,
        },
        {
            "id": "osm_skopje_104",
            "name": "Centar Modernist Block",
            "address": "Ul. Makedonija 15",
            "rect": (-28.0, -28.0, -4.0, -12.0),
            "true_height": 24.0,
            "osm_height": 16.0,
            "color_bgr": (196, 202, 206),  # brutalist / modernist concrete
            "trim_bgr": (142, 150, 158),
            "floors": 7,
        },
        {
            "id": "osm_skopje_105",
            "name": "Bulevar Arcade",
            "address": "Ul. Makedonija 21",
            "rect": (4.0, -26.0, 28.0, -11.0),
            "true_height": 16.0,
            "osm_height": 11.0,
            "color_bgr": (166, 204, 214),  # pale ochre
            "trim_bgr": (222, 232, 236),
            "floors": 4,
        },
        {
            "id": "osm_skopje_106",
            "name": "Skopje Gallery Annex",
            "address": "Ul. Dimitrie Chupovski 8",
            "rect": (-48.0, -10.0, -34.0, 8.0),
            "true_height": 13.0,
            "osm_height": 9.0,
            "color_bgr": (172, 184, 202),
            "trim_bgr": (212, 218, 224),
            "floors": 3,
        },
    ]

    buildings: List[BuildingPrism] = []
    for sp in specs:
        x0, z0, x1, z1 = sp["rect"]
        fp_local = ensure_ccw([[x0, z0], [x1, z0], [x1, z1], [x0, z1]])
        fp_latlon = [list(proj.to_latlon(p[0], p[1])) for p in fp_local]
        cx = 0.5 * (x0 + x1)
        cz = 0.5 * (z0 + z1)
        buildings.append(
            BuildingPrism(
                id=sp["id"],
                osm_id=sp["id"],
                name=sp["name"],
                address=sp["address"],
                footprint_latlon=fp_latlon,
                footprint_local=fp_local,
                centroid_local=[cx, cz],
                osm_height=sp["osm_height"],
                height=sp["osm_height"],
                levels=sp["floors"],
                facades=build_facades(fp_local),
                tags={"building": "yes", "name": sp["name"], "source": "skopje_demo"},
            )
        )

    # Street-view camera poses along the central boulevard (z ~ 0)
    # Each has true pose + small noisy metadata offset to exercise calibration!
    cam_specs = [
        ("sv_001", -24.0, 2.5, -1.0, 10.0, 14.0, 0.0, 82.0, (0.9, -0.4, 2.2, -1.2, 2.0)),
        ("sv_002", -8.0,  2.5, -2.0, 342.0, 15.0, 0.0, 82.0, (-0.7, 0.6, -1.8, 0.9, -1.5)),
        ("sv_003", 6.0,   2.5, -1.5, 5.0,   16.0, 0.0, 84.0, (0.6, 0.5, 2.5, -1.0, 1.5)),
        ("sv_004", 20.0,  2.5, -2.5, 340.0, 15.0, 0.0, 84.0, (-0.8, -0.5, -2.0, 1.1, -2.0)),
        ("sv_005", 34.0,  2.5, -1.0, 355.0, 13.0, 0.0, 80.0, (0.5, -0.6, 1.6, -0.8, 1.0)),
        ("sv_006", -18.0, 2.5, 1.5,  172.0, 16.0, 0.0, 84.0, (-0.6, 0.7, 2.1, -1.0, 2.0)),
        ("sv_007", 2.0,   2.5, 1.0,  195.0, 15.0, 0.0, 84.0, (0.8, -0.5, -2.3, 0.8, -1.5)),
        ("sv_008", 18.0,  2.5, 1.5,  175.0, 14.0, 0.0, 82.0, (-0.5, 0.6, 1.9, -0.9, 1.5)),
        ("sv_009", -32.0, 2.5, 0.0,  265.0, 12.0, 0.0, 82.0, (0.4, 0.4, -1.5, 0.7, -1.0)),
        ("sv_010", -14.0, 2.5, -3.0, 32.0,  16.0, 0.0, 85.0, (-0.7, -0.4, 1.8, -0.8, 1.5)),
    ]

    w, h = 960, 640
    manifest_rows = []

    for idx, (cid, tx, ty, tz, tyaw, tpitch, troll, tfov, noise) in enumerate(cam_specs):
        img_name = f"{cid}.jpg"
        img_path = out_dir / img_name

        # Render synthetic street-view image from TRUE camera pose & TRUE building heights
        if not img_path.exists():
            img = _render_synthetic_streetview(
                w, h,
                {"x": tx, "y": ty, "z": tz, "yaw": tyaw, "pitch": tpitch, "roll": troll, "fov": tfov, "width": w, "height": h},
                specs,
                seed=100 + idx,
            )
            cv2.imwrite(str(img_path), img, [int(cv2.IMWRITE_JPEG_QUALITY), 92])

        # Record slightly perturbed metadata in manifest.csv (simulating GPS/compass/FOV error)
        nx, nz, nyaw, npitch, nfov = noise
        mlat, mlon = proj.to_latlon(tx + nx, tz + nz)
        manifest_rows.append(
            {
                "id": cid,
                "filename": img_name,
                "lat": f"{mlat:.7f}",
                "lon": f"{mlon:.7f}",
                "yaw": f"{(tyaw + nyaw) % 360.0:.2f}",
                "pitch": f"{tpitch + npitch:.2f}",
                "roll": f"{troll:.2f}",
                "fov": f"{tfov + nfov:.2f}",
                "camera_height": f"{ty:.2f}",
                "width": str(w),
                "height": str(h),
            }
        )

    manifest_file = out_dir / "manifest.csv"
    with manifest_file.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(manifest_rows[0].keys()))
        writer.writeheader()
        writer.writerows(manifest_rows)

    return out_dir, buildings, proj


def _render_synthetic_streetview(
    w: int,
    h: int,
    cam_params: Dict[str, float],
    specs: List[Dict],
    seed: int = 42,
) -> np.ndarray:
    """Render a realistic perspective street-view image of the demo Skopje buildings + trees + sky."""
    rng = np.random.default_rng(seed)
    img = np.zeros((h, w, 3), dtype=np.uint8)

    # Sky gradient (BGR)
    horizon_v = int(h * 0.5 + (h * 0.5) * math.tan(math.radians(cam_params["pitch"])))
    horizon_v = max(0, min(h - 1, horizon_v))
    for v in range(h):
        if v <= horizon_v:
            t = v / max(horizon_v, 1)
            b = int(235 - 25 * t)
            g = int(190 + 35 * t)
            r = int(135 + 75 * t)
            img[v, :] = (b, g, r)
        else:
            # Asphalt road & sidewalk
            t = (v - horizon_v) / max(h - horizon_v, 1)
            val = int(105 - 30 * t)
            img[v, :] = (val + 5, val, val - 2)

    # Sort buildings back-to-front by distance from camera
    cx, cz = cam_params["x"], cam_params["z"]
    ordered = sorted(
        specs,
        key=lambda sp: math.hypot(0.5 * (sp["rect"][0] + sp["rect"][2]) - cx, 0.5 * (sp["rect"][1] + sp["rect"][3]) - cz),
        reverse=True,
    )

    for sp in ordered:
        x0, z0, x1, z1 = sp["rect"]
        bh = sp["true_height"]
        floors = sp["floors"]
        fp = ensure_ccw([[x0, z0], [x1, z0], [x1, z1], [x0, z1]])
        facs = build_facades(fp)

        for fac in facs:
            mx = 0.5 * (fac.p0[0] + fac.p1[0])
            mz = 0.5 * (fac.p0[1] + fac.p1[1])
            dot_n = (cx - mx) * fac.normal[0] + (cz - mz) * fac.normal[1]
            if dot_n <= 0.0:
                continue

            # Compute shading based on sun direction
            sun = np.array([0.55, 0.83])
            shade = 0.82 + 0.22 * max(0.0, fac.normal[0] * sun[0] + fac.normal[1] * sun[1])
            base_col = tuple(int(min(255, c * shade)) for c in sp["color_bgr"])
            trim_col = tuple(int(min(255, c * shade)) for c in sp["trim_bgr"])

            quad = np.array([
                [fac.p0[0], 0.0, fac.p0[1]],
                [fac.p1[0], 0.0, fac.p1[1]],
                [fac.p1[0], bh, fac.p1[1]],
                [fac.p0[0], bh, fac.p0[1]],
            ], dtype=np.float64)
            uv, depth = project_points(quad, cam_params)
            if np.any(depth < 0.6):
                continue

            poly = np.round(uv).astype(np.int32)
            cv2.fillConvexPoly(img, poly, base_col, lineType=cv2.LINE_AA)
            cv2.polylines(img, [poly], True, (80, 82, 88), 1, lineType=cv2.LINE_AA)

            # Draw cornice & floor ledges
            for fl in range(1, floors + 1):
                y_fl = (bh * fl) / floors
                ledge = np.array([
                    [fac.p0[0], y_fl, fac.p0[1]],
                    [fac.p1[0], y_fl, fac.p1[1]],
                ], dtype=np.float64)
                luv, ld = project_points(ledge, cam_params)
                if np.all(ld > 0.6):
                    p_a = tuple(np.round(luv[0]).astype(int))
                    p_b = tuple(np.round(luv[1]).astype(int))
                    thick = 3 if fl == floors else 1
                    cv2.line(img, p_a, p_b, trim_col, thick, lineType=cv2.LINE_AA)

            # Draw windows grid on facade
            cols = max(3, int(fac.length / 3.4))
            for fl in range(floors):
                y_bot = (bh * (fl + 0.22)) / floors
                y_top = (bh * (fl + 0.78)) / floors
                if fl == 0:
                    y_bot = 0.2
                    y_top = min(3.2, bh / floors * 0.85)
                for col_i in range(cols):
                    t0 = (col_i + 0.22) / cols
                    t1 = (col_i + 0.78) / cols
                    wx0 = fac.p0[0] + t0 * (fac.p1[0] - fac.p0[0])
                    wz0 = fac.p0[1] + t0 * (fac.p1[1] - fac.p0[1])
                    wx1 = fac.p0[0] + t1 * (fac.p1[0] - fac.p0[0])
                    wz1 = fac.p0[1] + t1 * (fac.p1[1] - fac.p0[1])
                    wquad = np.array([
                        [wx0, y_bot, wz0],
                        [wx1, y_bot, wz1],
                        [wx1, y_top, wz1],
                        [wx0, y_top, wz0],
                    ], dtype=np.float64)
                    wuv, wd = project_points(wquad, cam_params)
                    if np.all(wd > 0.6):
                        wpoly = np.round(wuv).astype(np.int32)
                        win_col = (72, 60, 52) if fl > 0 else (58, 52, 48)
                        cv2.fillConvexPoly(img, wpoly, win_col, lineType=cv2.LINE_AA)
                        cv2.polylines(img, [wpoly], True, trim_col, 1, lineType=cv2.LINE_AA)

    # Add foreground street trees (vegetation!) so segmentation visibly masks them out
    for _ in range(2):
        tree_u = int(rng.integers(int(w * 0.08), int(w * 0.92)))
        tree_v = int(rng.integers(int(h * 0.50), int(h * 0.72)))
        rad = int(rng.integers(32, 58))
        # Trunk
        cv2.rectangle(img, (tree_u - 5, tree_v), (tree_u + 5, min(h - 1, tree_v + 95)), (45, 58, 72), -1)
        # Leafy foliage clusters (vibrant green BGR)
        for _leaf in range(14):
            lu = tree_u + int(rng.integers(-rad, rad))
            lv = tree_v + int(rng.integers(-rad, int(rad * 0.55)))
            lr = int(rng.integers(14, 28))
            g_col = (int(rng.integers(32, 62)), int(rng.integers(108, 158)), int(rng.integers(38, 72)))
            cv2.circle(img, (lu, lv), lr, g_col, -1, lineType=cv2.LINE_AA)

    # Subtle photographic grain
    noise = rng.normal(0, 2.5, img.shape)
    img = np.clip(img.astype(np.float32) + noise, 0, 255).astype(np.uint8)
    return img
