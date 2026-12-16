"""Reopen the capture plan and saved Street View images for an OSM region."""

import json
import shutil
from pathlib import Path

from shapely.geometry import Point

from .capture_metadata import MIN_CAPTURE_HFOV, inspect_capture_image
from .capture_planner import CAPTURE_LAYOUT_VERSION, build_capture_plan, camera_clearance_area, save_capture_plan
from .config import BASE_DIR
from .region_boxes import same_region
from .manifest_loader import load_manifest
from .models import CameraCapture


PLAN_ROOT = BASE_DIR / "cache" / "capture_plans"


def plan_camera_id(point):
    return f"{int(point['idx']):04d}_{point.get('osm_building_id', '')}".rstrip("_")


def configure_capture_plan(state, count=None, plan_ref=None):
    """Resize the current plan in place so filenames and capture history remain stable."""
    plan_ref = plan_ref or state.meta.get("capture_plan_path")
    bounds = state.meta["region_bounds"]
    buildings = list(state.buildings.values())
    if not plan_ref:
        plan = build_capture_plan(buildings, state.projection, count or 4)
        plan["region_bounds"] = bounds
        return save_capture_plan(plan), plan
    path = Path(plan_ref).resolve()
    if path.parent != PLAN_ROOT.resolve() or not path.is_file():
        raise ValueError("Capture plan path is outside the app's capture-plan folder.")
    plan = json.loads(path.read_text(encoding="utf-8"))
    count = count or plan.get("views_per_building", 4)
    if count == plan.get("views_per_building") and plan.get("layout_version") == CAPTURE_LAYOUT_VERSION:
        return path, plan

    def request_key(point):
        return (point.get("osm_building_id"), point.get("facade_index"), point.get("viewpoint", 0),
                point.get("facade_span_count", 1), point.get("facade_span_index", 0))

    desired = build_capture_plan(buildings, state.projection, count)
    by_key = {request_key(point): point for point in desired["points"]}
    existing = set()
    for point in plan["points"]:
        if point.get("extra_view"):
            continue
        key = request_key(point)
        selected = key in by_key and key not in existing
        point["in_capture_limit"] = selected
        if selected:
            existing.add(key)
    next_id = max((point["idx"] for point in plan["points"]), default=-1) + 1
    for key, point in by_key.items():
        if key not in existing:
            plan["points"].append(dict(point, idx=next_id, in_capture_limit=True))
            next_id += 1
    plan.update(views_per_building=count, region_bounds=bounds, layout_version=CAPTURE_LAYOUT_VERSION,
                skipped_facades=desired["skipped_facades"])
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(plan, indent=2), encoding="utf-8")
    temporary.replace(path)
    return path, plan


def load_capture_dataset(data_dir, manifest_path, max_images):
    cameras, projection, meta = load_manifest(data_dir, manifest_path, max_images)
    folder = Path(data_dir).resolve()
    plan_path = PLAN_ROOT / f"{folder.name}.json"
    if (
        folder.parent == (BASE_DIR / "captures").resolve()
        and Path(meta["manifest_path"]).resolve() == folder / "manifest.csv"
        and plan_path.is_file()
    ):
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        cameras = [
            cam for cam in load_plan_cameras(plan_path, plan, projection, [])
            if cam.capture_status
        ][:max_images or None]
        meta["camera_count"] = len(cameras)
    return cameras, projection, meta


def load_plan_cameras(path, plan, projection, buildings, previous=None):
    capture_dir = BASE_DIR / "captures" / path.stem
    manifest_path = capture_dir / "manifest.csv"
    captured = {}
    if manifest_path.is_file():
        cameras, _, _ = load_manifest(str(capture_dir), str(manifest_path), allow_empty=True)
        captured = {cam.id: cam for cam in cameras if cam.capture_status}

    restricted_area = camera_clearance_area(list(buildings))
    result = []
    for point in plan["points"]:
        cam_id = plan_camera_id(point)
        cam = captured.get(cam_id)
        if cam is None:
            cam = CameraCapture(
                id=cam_id, filename="Planned view", image_path="",
                lat=point["lat"], lon=point["lon"], y=2.5,
                yaw=point["heading"], pitch=point["pitch"], fov=max(MIN_CAPTURE_HFOV, point["fov"]),
                width=1600, height=900,
                extra={"planned": True, "plan_idx": point["idx"]},
            )
            # Older capture runs left exhausted black screenshots without a CSV row.
            for suffix in (".jpg", ".png"):
                image_path = capture_dir / f"{cam_id}{suffix}"
                image = inspect_capture_image(image_path)
                if image and image[2]:
                    cam.filename = image_path.name
                    cam.image_path = str(image_path)
                    cam.width, cam.height = image[:2]
                    cam.image_url = f"/api/cameras/{cam_id}/image"
                    cam.capture_status = "black"
                    cam.extra.pop("planned")
                    break

        position_plan_camera(cam, point, projection, restricted_area)
        old = (previous or {}).get(cam_id)
        # A recapture reuses the filename, but its snapped camera can change.
        pose_fields = ("image_path", "pano_id", "lat", "lon", "yaw", "pitch", "fov", "width", "height")
        if (old and cam.capture_status == old.capture_status == "loaded"
                and all(getattr(cam, k) == getattr(old, k) for k in pose_fields)):
            cam = old.model_copy(update={"extra": {**old.extra, **cam.extra}})
        result.append(cam)
    return result


def position_plan_camera(cam, point, projection, restricted_area):
    cam.x, cam.z = projection.to_local(cam.lat, cam.lon)
    enabled = point.get("enabled", True)
    active = point.get("in_capture_limit", True)
    retry = cam.capture_status in ("black", "pending_pose")
    cam.enabled = enabled and not retry
    cam.extra["in_capture_limit"] = active
    if retry or (cam.capture_status == "loaded" and cam.fov < MIN_CAPTURE_HFOV):
        cam.extra["retry_capture"] = enabled and active
    if cam.capture_status:
        cam.extra.update(source="google_street_view", osm_building_id=point.get("osm_building_id"))
    if restricted_area.covers(Point(cam.x, cam.z)):
        cam.enabled = False
        cam.extra["clearance_warning"] = "Camera is inside or within 1 metre of a building."


def find_region_captures(bounds, projection, buildings):
    """Match new plans on OSM cache bounds and legacy plans on their building set."""
    building_ids = {b.id for b in buildings}
    best = None
    for path in sorted(PLAN_ROOT.glob("skopje_region_*.json"), reverse=True):
        try:
            plan = json.loads(path.read_text(encoding="utf-8"))
            saved_bounds = plan.get("region_bounds")
            if saved_bounds:
                if not same_region(saved_bounds, bounds):
                    continue
            elif bounds.get("polygon"):
                continue
            elif (
                {point.get("osm_building_id") for point in plan["points"]} != building_ids
                or not (BASE_DIR / "captures" / path.stem).is_dir()
            ):
                continue
            cameras = load_plan_cameras(path, plan, projection, buildings)
            score = (sum(cam.capture_status == "loaded" for cam in cameras), bool(saved_bounds))
            if best is None or score > best[0]:
                best = (score, path, cameras)
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return (best[1], best[2]) if best else None


def has_pending_capture(cam):
    return cam.extra.get("in_capture_limit", True) and (
        (cam.extra.get("planned", False) and cam.enabled) or cam.extra.get("retry_capture", False)
    )


def bind_capture_plan(state, path, cameras):
    capture_dir = BASE_DIR / "captures" / path.stem
    manifest_path = capture_dir / "manifest.csv"
    state.meta.update(
        capture_plan_path=str(path), capture_dir=str(capture_dir),
        capture_complete=not any(has_pending_capture(cam) for cam in cameras),
    )
    state.meta["views_per_building"] = json.loads(path.read_text(encoding="utf-8")).get("views_per_building", 3)
    if capture_dir.is_dir():
        state.meta["data_dir"] = str(capture_dir)
    state.meta["manifest_path"] = str(manifest_path) if manifest_path.is_file() else None
    state.set_cameras(cameras, state.projection, state.meta, is_demo=False)


def clear_plan_cameras(state, delete_captures=False):
    """Remove all cameras and detach the active capture plan so the region can be replanned."""
    plan_ref = state.meta.get("capture_plan_path")
    if delete_captures and plan_ref:
        plan_path = Path(plan_ref).resolve()
        if plan_path.parent == PLAN_ROOT.resolve():
            if plan_path.is_file():
                plan_path.unlink()
            captures_root = (BASE_DIR / "captures").resolve()
            capture_dir = (captures_root / plan_path.stem).resolve()
            if capture_dir.parent == captures_root and capture_dir.is_dir():
                shutil.rmtree(capture_dir)
    meta = {
        key: value for key, value in state.meta.items()
        if key not in (
            "capture_plan_path", "capture_dir", "capture_complete",
            "manifest_path", "data_dir", "camera_count", "views_per_building",
        )
    }
    state.set_cameras([], state.projection, meta, is_demo=False)
