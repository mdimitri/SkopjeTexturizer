"""FastAPI application for SkopjeTexturizer."""
from __future__ import annotations

import asyncio
import json
import math
import secrets
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from .config import BASE_DIR, DEFAULT_YOLO_MODEL, FRONTEND_DIR, MASKS_DIR, TEXTURES_DIR, default_data_dir
from .geometry import LocalProjection, TaskCancelled, find_visibility_links, project_building_to_camera, project_facade_elements
from .capture_metadata import MAX_CAPTURE_HFOV, MIN_CAPTURE_HFOV
from .capture_planner import camera_too_close, write_capture_plan
from .extra_views import extra_plan
from .element_catalog import ELEMENT_BY_ID, ELEMENT_CATALOG, ELEMENT_CATEGORIES, get_element_variants
from .grammar.api import router as grammar_router
from .facade_atlas.fit_review import catalog_router
from .job_manager import PipelineJobManager
from .manifest_loader import generate_skopje_demo_dataset, load_manifest
from .models import (
    BuildingUpdateRequest,
    AddFacadeElementRequest,
    CapturePlanRequest,
    ClearWorkspaceRequest,
    BuildingPrism,
    CameraCapture,
    CameraUpdateRequest,
    DatasetConfigRequest,
    PipelineRunRequest,
    RegionBoundsRequest,
    FacadeInfo,
    SaveSessionRequest,
    FacadeElementPlacement,
)
from .osm_roads import router as osm_roads_router
from .region_boxes import LARGE_REGION_AREA_M2, _validate_bounds, router as region_boxes_router
from .region_captures import (
    clear_plan_cameras, has_pending_capture, load_capture_dataset, plan_camera_id,
)
from .satellite_ground import router as satellite_ground_router
from .segmentation import CITYSCAPES_CLASSES, segmenter
from .state_store import workspace

app = FastAPI(title="SkopjeTexturizer", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

job_manager = PipelineJobManager(workspace)
plan_edit_lock = asyncio.Lock()
app.include_router(region_boxes_router)
app.include_router(satellite_ground_router)
app.include_router(osm_roads_router)
app.include_router(grammar_router)
app.include_router(catalog_router, prefix="/atlas")


def _optional_defaults(model) -> Dict[str, Any]:
    return {name: field.get_default(call_default_factory=True)
            for name, field in model.model_fields.items() if not field.is_required()}


CAMERA_DEFAULTS = _optional_defaults(CameraCapture)
BUILDING_DEFAULTS = _optional_defaults(BuildingPrism)
FACADE_DEFAULTS = _optional_defaults(FacadeInfo)
CAMERA_DEFAULTS["adjustments"] = CAMERA_DEFAULTS["adjustments"].model_dump()


def _compact(record: Dict[str, Any], defaults: Dict[str, Any]) -> Dict[str, Any]:
    missing = object()
    return {key: value for key, value in record.items() if value != defaults.get(key, missing)}


def _compact_building(building: BuildingPrism) -> Dict[str, Any]:
    record = _compact(building.model_dump(), BUILDING_DEFAULTS)
    record["facades"] = [_compact(facade, FACADE_DEFAULTS) for facade in record.get("facades", [])]
    return record


async def get_state(**extra: Any) -> Response:
    """Send the workspace. Fields equal to their default are left out and refilled by the browser."""
    cameras, buildings = list(workspace.cameras.values()), list(workspace.buildings.values())
    head = {
        "data_dir": workspace.data_dir,
        "manifest_path": workspace.manifest_path,
        "origin_lat": workspace.origin_lat,
        "origin_lon": workspace.origin_lon,
        "is_demo": workspace.is_demo,
        "revision": workspace.revision,
        "meta": workspace.meta,
        "default_yolo_model": DEFAULT_YOLO_MODEL,
        "segmentation_backend": segmenter.backend_label,
        "cityscapes_classes": {
            str(k): {"name": v[0], "rgb": list(v[1])}
            for k, v in CITYSCAPES_CLASSES.items()
        },
        "defaults": {"camera": CAMERA_DEFAULTS, "building": BUILDING_DEFAULTS, "facade": FACADE_DEFAULTS},
        "job": job_manager.status.model_dump(),
        "sessions": workspace.list_sessions(),
        **extra,
    }
    head["meta"] = dict(head["meta"])

    def encode() -> str:
        return json.dumps({
            **head,
            "cameras": [_compact(c.model_dump(), CAMERA_DEFAULTS) for c in cameras],
            "buildings": [_compact_building(b) for b in buildings],
        }, separators=(",", ":"), ensure_ascii=False)

    return Response(await asyncio.to_thread(encode), media_type="application/json")


@app.get("/api/state")
async def api_state() -> Response:
    return await get_state()


@app.get("/api/elements/catalog")
async def api_element_catalog() -> Dict[str, Any]:
    return {
        "category_count": len(ELEMENT_CATEGORIES),
        "model_count": len(ELEMENT_CATALOG),
        "variants_per_category": 10,
        "categories": ELEMENT_CATEGORIES,
    }


@app.get("/api/elements/catalog/{category_id}")
async def api_element_variants(category_id: str) -> Dict[str, Any]:
    variants = get_element_variants(category_id)
    if not variants:
        raise HTTPException(status_code=404, detail="Element category not found")
    return {"category_id": category_id, "variants": variants}


@app.post("/api/dataset/load")
async def api_load_dataset(req: DatasetConfigRequest) -> Response:
    await job_manager.stop_and_wait()
    loop = asyncio.get_running_loop()
    try:
        cameras, proj, meta = await loop.run_in_executor(
            job_manager.executor,
            load_capture_dataset,
            req.data_dir,
            req.manifest_path,
            req.max_images,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    region_bounds = workspace.meta.get("region_bounds") if workspace.meta else None
    if region_bounds and workspace.buildings:
        for cam in cameras:
            cam.x, cam.z = workspace.projection.to_local(cam.lat, cam.lon)
        meta["region_bounds"] = region_bounds
        links = await loop.run_in_executor(
            job_manager.executor, find_visibility_links, list(workspace.buildings.values()), cameras,
        )
        workspace.set_cameras(cameras, workspace.projection, meta, is_demo=False, links=links)
    else:
        workspace.buildings = {}
        workspace.set_cameras(cameras, proj, meta, is_demo=False)
    await job_manager.emit_log(
        "success",
        f"Loaded {len(cameras)} street-view captures from {meta['manifest_path']}",
    )
    await job_manager.broadcast("workspace_updated", {"reason": "dataset_loaded"})
    return await get_state()


@app.post("/api/region/osm")
async def api_select_region(req: RegionBoundsRequest) -> Response:
    bounds = _validate_bounds(req)
    center_lat = (req.south + req.north) * 0.5
    width_m = (req.east - req.west) * 111320.0 * max(0.1, abs(math.cos(math.radians(center_lat))))
    height_m = (req.north - req.south) * 111320.0
    proj = LocalProjection(center_lat, (req.west + req.east) * 0.5)
    await job_manager.stop_and_wait()
    workspace.cameras = {}
    workspace.buildings = {}
    workspace.projection = proj
    workspace.origin_lat = proj.origin_lat
    workspace.origin_lon = proj.origin_lon
    workspace.is_demo = False
    workspace.meta = {
        "region_bounds": bounds,
        "region_width_m": round(width_m),
        "region_height_m": round(height_m),
        "large_region_lod": width_m * height_m > LARGE_REGION_AREA_M2 or width_m > 2000 or height_m > 2000,
        "force_osm_refresh": req.refresh_osm,
    }
    workspace.manifest_path = None
    workspace.data_dir = default_data_dir()
    workspace.bump()
    await job_manager.broadcast("workspace_updated", {"reason": "region_selected"})
    await job_manager.start_or_resume(PipelineRunRequest(stages=["osm"]))
    return await get_state()


@app.post("/api/region/extra-views")
async def preview_extra_views(req: PipelineRunRequest) -> Dict[str, Any]:
    if job_manager.status.state in ("running", "paused", "stopping"):
        raise HTTPException(status_code=409, detail="Finish or stop the running job first.")
    if not req.extra_views_per_facade:
        raise HTTPException(status_code=400, detail="Enter the number of views per facade.")
    try:
        _, _, selected, details = await asyncio.get_running_loop().run_in_executor(
            job_manager.executor, extra_plan, workspace, req,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"count": len(selected), "facades": details}


@app.post("/api/region/capture-plan")
async def api_region_capture_plan(req: CapturePlanRequest) -> Dict[str, Any]:
    if not workspace.buildings or not workspace.meta.get("region_bounds"):
        raise HTTPException(status_code=400, detail="Select a map region and load its OSM buildings first.")
    if job_manager.status.state in ("running", "paused", "stopping"):
        raise HTTPException(status_code=409, detail="Finish or stop the running job before changing the capture plan.")
    try:
        plan_path, plan, cameras = await job_manager.plan_cameras(req)
    except TaskCancelled as exc:
        raise HTTPException(status_code=409, detail="Camera planning stopped. The previous cameras are unchanged.") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    active = [p for p in plan["points"] if p.get("in_capture_limit", True) and p.get("enabled", True)]
    active_ids = {plan_camera_id(point) for point in active}
    await job_manager.emit_log(
        "info",
        f"Prepared {len(active)} Street View requests for {plan.get('buildings_sampled', len(workspace.buildings))} of {len(workspace.buildings)} buildings.",
    )

    return {
        "point_count": len(active),
        "recapture_count": sum(c.capture_status == "loaded" and c.id in active_ids for c in cameras),
        "completed_count": sum(cam.capture_status == "loaded" for cam in cameras),
        "remaining_count": sum(bool(has_pending_capture(cam)) for cam in cameras),
        "building_count": len(workspace.buildings),
        "buildings_sampled": plan.get("buildings_sampled", len(workspace.buildings)),
        "building_sample_probability": plan.get("building_sample_probability", 1.0),
        "density_by_footprint_area": plan.get("density_by_footprint_area", False),
        "cover_all_sides": plan.get("cover_all_sides", False),
        "capture_resolution": plan.get("capture_resolution", "720x1280"),
        "views_per_building": plan["views_per_building"],
        "plan_path": str(plan_path),
        "capture_dir": workspace.meta["capture_dir"],
    }


@app.post("/api/dataset/demo")
async def api_load_demo() -> Response:
    await job_manager.stop_and_wait()
    loop = asyncio.get_running_loop()
    demo_dir, demo_buildings, proj = await loop.run_in_executor(
        job_manager.executor,
        generate_skopje_demo_dataset,
    )
    cameras, proj2, meta = await loop.run_in_executor(
        job_manager.executor,
        load_manifest,
        str(demo_dir),
        None,
        None,
    )
    workspace.set_cameras(cameras, proj2, meta, is_demo=True)
    workspace.set_buildings(demo_buildings)
    await job_manager.emit_log(
        "success",
        f"Loaded Skopje Demo Dataset ({len(cameras)} street-view cameras, {len(demo_buildings)} buildings).",
    )
    await job_manager.broadcast("workspace_updated", {"reason": "demo_loaded"})
    return await get_state()


@app.post("/api/pipeline/proceed")
async def api_pipeline_proceed(req: Optional[PipelineRunRequest] = None) -> Dict[str, Any]:
    status = await job_manager.start_or_resume(req)
    return status.model_dump()


@app.post("/api/pipeline/pause")
async def api_pipeline_pause() -> Dict[str, Any]:
    status = await job_manager.pause()
    return status.model_dump()


@app.post("/api/pipeline/stop")
async def api_pipeline_stop() -> Dict[str, Any]:
    status = await job_manager.stop()
    return status.model_dump()


@app.get("/api/cameras/{cam_id}/image")
async def api_camera_image(cam_id: str) -> FileResponse:
    cam = workspace.cameras.get(cam_id)
    if not cam:
        raise HTTPException(status_code=404, detail="Camera not found")
    p = Path(cam.image_path)
    if not p.is_file():
        raise HTTPException(status_code=404, detail=f"Image file missing: {p}")
    return FileResponse(str(p), headers={"Cache-Control": "no-cache"})


@app.get("/api/cameras/{cam_id}/mask")
async def api_camera_mask(cam_id: str) -> FileResponse:
    p = MASKS_DIR / f"{cam_id}_mask.png"
    if not p.exists():
        raise HTTPException(status_code=404, detail="Mask not yet computed")
    return FileResponse(str(p), media_type="image/png", headers={"Cache-Control": "no-cache"})


@app.get("/api/cameras/{cam_id}/overlay")
async def api_camera_overlay(cam_id: str) -> FileResponse:
    p = MASKS_DIR / f"{cam_id}_overlay.png"
    if not p.exists():
        raise HTTPException(status_code=404, detail="Segmentation overlay not yet computed")
    return FileResponse(str(p), media_type="image/png", headers={"Cache-Control": "no-cache"})


@app.get("/api/cameras/{cam_id}/projection")
async def api_camera_projection(
    cam_id: str,
    building_ids: Optional[str] = Query(default=None),
) -> Dict[str, Any]:
    """Return 2D projected polygons of visible OSM 3D building prisms for this camera."""
    cam = workspace.cameras.get(cam_id)
    if not cam:
        raise HTTPException(status_code=404, detail="Camera not found")

    if building_ids:
        target_ids = [b for b in building_ids.split(",") if b in workspace.buildings]
    else:
        target_ids = cam.visible_building_ids or [
            b.id for b in workspace.buildings.values()
            if math.hypot(b.centroid_local[0] - cam.x, b.centroid_local[1] - cam.z) <= 300
        ]

    projections = []
    for bid in target_ids:
        b = workspace.buildings[bid]
        proj = project_building_to_camera(b, cam)
        if proj["visible"]:
            proj["name"] = b.name or b.id
            proj["status"] = b.status
            proj["elements"] = project_facade_elements(b, cam)
            projections.append(proj)

    return {
        "camera_id": cam.id,
        "width": cam.width,
        "height": cam.height,
        "projections": projections,
    }


@app.patch("/api/cameras/{cam_id}")
async def api_update_camera(cam_id: str, req: CameraUpdateRequest) -> Dict[str, Any]:
    cam = workspace.cameras.get(cam_id)
    if not cam:
        raise HTTPException(status_code=404, detail="Camera not found")
    if job_manager.status.active_stage == "plan" and job_manager.status.state in ("running", "paused", "stopping"):
        raise HTTPException(status_code=409, detail="Wait for camera planning to finish before editing a camera.")
    if req.enabled and cam.capture_status in ("black", "pending_pose"):
        raise HTTPException(status_code=400, detail="Retry this capture with a confirmed panorama pose before including it.")
    if req.adjustments is not None:
        if cam.extra.get("planned") and camera_too_close(list(workspace.buildings.values()), cam.x + req.adjustments.dx, cam.z + req.adjustments.dz):
            raise HTTPException(status_code=400, detail="Camera must be outside buildings and more than 1 metre from every building edge.")
        cam.adjustments = req.adjustments
    if req.enabled is not None:
        cam.enabled = req.enabled
    if workspace.meta.get("capture_plan_path") and (cam.extra.get("planned") or req.enabled is not None):
        plan_path = Path(workspace.meta["capture_plan_path"]).resolve()
        root = (BASE_DIR / "cache" / "capture_plans").resolve()
        a, enabled = cam.adjustments.model_copy(), cam.enabled

        def save_edit() -> None:
            plan = json.loads(plan_path.read_text(encoding="utf-8"))
            for point in plan["points"]:
                expected_id = plan_camera_id(point)
                if expected_id == cam.id:
                    if cam.extra.get("planned") and req.adjustments is not None:
                        point["lat"], point["lon"] = workspace.projection.to_latlon(cam.x + a.dx, cam.z + a.dz)
                        point["heading"] = (cam.yaw + a.d_yaw) % 360
                        point["pitch"] = max(-90, min(90, cam.pitch + a.d_pitch))
                        point["fov"] = max(MIN_CAPTURE_HFOV, min(MAX_CAPTURE_HFOV, cam.fov + a.d_fov))
                        point["manual_orientation"] = True
                    point["enabled"] = enabled
                    break
            write_capture_plan(plan_path, plan)

        if root in plan_path.parents and plan_path.is_file():
            async with plan_edit_lock:
                await asyncio.get_running_loop().run_in_executor(job_manager.executor, save_edit)
    await job_manager.relink(cam)
    workspace.bump()
    await job_manager.broadcast("camera_updated", cam.model_dump())
    return cam.model_dump()


@app.patch("/api/buildings/{building_id}")
async def api_update_building(building_id: str, req: BuildingUpdateRequest) -> Dict[str, Any]:
    b = workspace.buildings.get(building_id)
    if not b:
        raise HTTPException(status_code=404, detail="Building not found")
    if req.height is not None:
        b.height = max(2.0, min(250.0, float(req.height)))
    if req.roof_shape is not None:
        b.roof_shape = req.roof_shape
    workspace.bump()
    await job_manager.broadcast("building_updated", b.model_dump())
    return b.model_dump()


@app.post("/api/buildings/{building_id}/elements")
async def api_add_building_element(building_id: str, req: AddFacadeElementRequest) -> Dict[str, Any]:
    b = workspace.buildings.get(building_id)
    if not b:
        raise HTTPException(status_code=404, detail="Building not found")
    asset = ELEMENT_BY_ID.get(req.model_id)
    if asset is None:
        raise HTTPException(status_code=404, detail="Element model not found in the low-poly inventory")
    if asset["mount"] == "facade" and not (0 <= req.facade_index < len(b.facades)):
        raise HTTPException(status_code=400, detail="Facade index is outside this building")
    default_color = (
        b.facades[req.facade_index].main_color_rgb
        if asset["mount"] == "facade" and 0 <= req.facade_index < len(b.facades)
        else None
    )
    color = req.color_rgb or default_color or [190, 185, 176]
    color = [max(0, min(255, int(v))) for v in color[:3]]
    if len(color) != 3:
        raise HTTPException(status_code=400, detail="Element color must be an RGB triplet")
    placement = FacadeElementPlacement(
        id=f"{building_id}-manual-{secrets.token_hex(4)}",
        model_id=asset["id"],
        category=asset["category"],
        family=asset["family"],
        variant=asset["variant"],
        shape_code=asset["shape_code"],
        facade_index=req.facade_index,
        mount=asset["mount"],
        u=float(req.u),
        v=float(req.v),
        width=float(asset["width"]),
        height=float(asset["height"]),
        depth=float(asset["depth"]),
        color_rgb=color,
        source="manual",
    )
    b.facade_elements.append(placement)
    workspace.bump()
    await job_manager.broadcast("building_updated", b.model_dump())
    return b.model_dump()


@app.delete("/api/buildings/{building_id}/elements/{element_id}")
async def api_delete_building_element(building_id: str, element_id: str) -> Dict[str, Any]:
    b = workspace.buildings.get(building_id)
    if not b:
        raise HTTPException(status_code=404, detail="Building not found")
    before = len(b.facade_elements)
    b.facade_elements = [e for e in b.facade_elements if e.id != element_id]
    if len(b.facade_elements) == before:
        raise HTTPException(status_code=404, detail="Facade element placement not found")
    workspace.bump()
    await job_manager.broadcast("building_updated", b.model_dump())
    return b.model_dump()


@app.get("/api/buildings/{building_id}/facade/{facade_idx}.jpg")
async def api_building_facade(
    building_id: str, facade_idx: int, fit: Optional[str] = Query(default=None, pattern=r"^[a-zA-Z0-9_-]{1,60}$"),
    completed: bool = False, evidence: bool = False, returns: bool = False,
) -> FileResponse:
    directory = TEXTURES_DIR / building_id / fit if fit else TEXTURES_DIR / building_id
    suffix = "_returns" if returns else "_evidence" if evidence else "_completed" if completed else ""
    p = directory / f"facade_{facade_idx}{suffix}.jpg"
    if not p.exists():
        raise HTTPException(status_code=404, detail="Facade texture not reconstructed yet")
    return FileResponse(str(p), media_type="image/jpeg", headers={"Cache-Control": "no-cache"})


@app.get("/api/buildings/{building_id}/atlas.jpg")
async def api_building_atlas(
    building_id: str, fit: Optional[str] = Query(default=None, pattern=r"^[a-zA-Z0-9_-]{1,60}$"),
) -> FileResponse:
    directory = TEXTURES_DIR / building_id / fit if fit else TEXTURES_DIR / building_id
    p = directory / "atlas.jpg"
    if not p.exists():
        raise HTTPException(status_code=404, detail="Facade atlas not reconstructed yet")
    return FileResponse(str(p), media_type="image/jpeg", headers={"Cache-Control": "no-cache"})


@app.post("/api/session/save")
async def api_save_session(req: SaveSessionRequest) -> Dict[str, Any]:
    path = workspace.save_session(
        name=req.name,
        selected_building_ids=req.selected_building_ids,
        active_camera_id=req.active_camera_id,
        ui_state=req.ui_state,
    )
    await job_manager.emit_log("success", f"Saved session '{path.stem}' to {path.name}")
    return {"saved": True, "name": path.stem, "sessions": workspace.list_sessions()}


@app.post("/api/session/restore")
async def api_restore_session(name: str = Query(default="default")) -> Response:
    await job_manager.stop_and_wait()
    try:
        restored_ui = workspace.restore_session(name)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    await job_manager.emit_log("success", f"Restored saved session '{name}'.")
    await job_manager.broadcast("workspace_updated", {"reason": "restored"})
    return await get_state(restored_ui=restored_ui)


@app.get("/api/session/list")
async def api_list_sessions() -> Dict[str, Any]:
    return {"sessions": workspace.list_sessions()}


@app.post("/api/cameras/clear")
async def api_clear_cameras(req: ClearWorkspaceRequest) -> Response:
    if job_manager.status.state in ("running", "paused", "stopping"):
        raise HTTPException(status_code=409, detail="Finish or stop the running job before clearing cameras.")
    clear_plan_cameras(workspace, delete_captures=req.delete_captures)
    await job_manager.emit_log("warn", "Cameras cleared. Ready to replan.")
    await job_manager.broadcast("workspace_updated", {"reason": "cameras_cleared"})
    return await get_state()


@app.post("/api/workspace/clear")
async def api_clear_workspace(req: ClearWorkspaceRequest) -> Response:
    await job_manager.stop_and_wait()
    if req.delete_captures:
        captures_root = (BASE_DIR / "captures").resolve()
        plan_root = (BASE_DIR / "cache" / "capture_plans").resolve()
        for target in captures_root.glob("skopje_region_*"):
            resolved = target.resolve()
            if resolved.parent == captures_root and resolved.is_dir():
                shutil.rmtree(resolved)
        for target in plan_root.glob("skopje_region_*.json"):
            resolved = target.resolve()
            if resolved.parent == plan_root and resolved.is_file():
                resolved.unlink()
    workspace.clear()
    await job_manager.emit_log("warn", "Workspace cleared.")
    await job_manager.broadcast("workspace_updated", {"reason": "cleared"})
    return await get_state()


@app.post("/api/workspace/snapshot")
async def api_apply_snapshot(snap: Dict[str, Any]) -> Response:
    """Restore an in-memory snapshot (used by Undo/Redo across workspace-level changes)."""
    await job_manager.stop_and_wait()
    restored_ui = workspace.load_snapshot(snap)
    await job_manager.broadcast("workspace_updated", {"reason": "undo_redo"})
    return await get_state(restored_ui=restored_ui)


@app.websocket("/ws/events")
async def ws_events(websocket: WebSocket) -> None:
    await job_manager.register_ws(websocket)
    try:
        while True:
            # Keepalive / ignore client pings
            await websocket.receive_text()
    except WebSocketDisconnect:
        job_manager.unregister_ws(websocket)
    except Exception:
        job_manager.unregister_ws(websocket)


# Serve static frontend assets
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/")
async def index_page() -> FileResponse:
    return FileResponse(str(FRONTEND_DIR / "index.html"))
