"""Non-blocking asynchronous pipeline manager with Proceed, Pause, Resume, Stop & live WebSocket progress."""
from __future__ import annotations

import asyncio
import logging
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from fastapi import WebSocket

from .calibration import (
    calibrate_building_footprint,
    calibrate_camera_pose,
    couple_panorama_poses,
    estimate_building_height_multiview,
    valid_storey_height,
)
from .capture_planner import camera_clearance_area, write_capture_plan
from .extra_views import extra_plan
from .facade_reconstructor import reconstruct_building_facades
from .facade_pose import refine_facade_poses
from .geometry import TaskCancelled, VisibilityIndex, compute_visibility_links, find_visibility_links, relink_camera
from .models import CapturePlanRequest, JobStatus, PipelineRunRequest, PipelineStageProgress
from .osm_client import fetch_osm_buildings, fetch_osm_buildings_in_bounds
from .manifest_loader import load_manifest
from .region_boxes import select_buildings
from .region_captures import (
    bind_capture_plan, configure_capture_plan, find_region_captures, has_pending_capture,
    load_plan_cameras, plan_camera_id, position_plan_camera, record_capture,
)
from .segmentation import has_yolo_building_mask, segmenter
from .state_store import WorkspaceState

logger = logging.getLogger(__name__)

STAGE_LABELS = {
    "plan": "Plan Cameras",
    "capture": "Capture & Load Street View",
    "osm": "Download OSM Buildings",
    "segment": "YOLO26 Building Segmentation",
    "calibrate": "Height Match & Camera Calibration",
    "reconstruct": "Facade Color & Element Fitting",
}


class PipelineJobManager:
    """Runs heavy CV/geometry stages off the event loop with cooperative pause/stop and live progress."""

    def __init__(self, state: WorkspaceState) -> None:
        self.state = state
        self._max_workers = min(8, max(4, os.cpu_count() or 4))
        self.executor = ThreadPoolExecutor(max_workers=self._max_workers, thread_name_prefix="skopje-worker")
        self.status = JobStatus()
        self._task: Optional[asyncio.Task] = None
        self._pause_event = asyncio.Event()
        self._pause_event.set()  # set = not paused
        self._pause_gate = threading.Event()
        self._pause_gate.set()
        self._stop_requested = False
        self._clients: Set[WebSocket] = set()
        self._ever_connected = False
        self._last_client_disconnect: Optional[float] = None
        self._logs: List[Dict[str, Any]] = []

    async def register_ws(self, ws: WebSocket) -> None:
        await ws.accept()
        self._clients.add(ws)
        self._ever_connected = True
        await ws.send_json({"type": "job_status", "data": self.status.model_dump()})
        await ws.send_json({"type": "logs_init", "data": self._logs[-60:]})

    def unregister_ws(self, ws: WebSocket) -> None:
        self._clients.discard(ws)
        if not self._clients:
            self._last_client_disconnect = time.monotonic()

    async def broadcast(self, event_type: str, data: Any) -> None:
        dead: List[WebSocket] = []
        payload = {"type": event_type, "data": data}
        for ws in list(self._clients):
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self._clients.discard(ws)

    async def emit_log(self, level: str, message: str) -> None:
        entry = {"ts": time.time(), "level": level, "message": message}
        self._logs.append(entry)
        if len(self._logs) > 250:
            self._logs = self._logs[-200:]
        await self.broadcast("log", entry)

    async def _broadcast_status(self) -> None:
        if self.status.started_at is not None and self.status.state in ("running", "paused"):
            self.status.elapsed_sec = round(time.time() - self.status.started_at, 1)
            if self.status.overall_percent > 2.0:
                total_est = self.status.elapsed_sec / (self.status.overall_percent / 100.0)
                self.status.eta_sec = round(max(0.0, total_est - self.status.elapsed_sec), 1)
        await self.broadcast("job_status", self.status.model_dump())

    def _recalc_overall(self) -> None:
        if not self.status.stages:
            self.status.overall_percent = 0.0
            return
        self.status.overall_percent = round(
            sum(s.percent for s in self.status.stages) / len(self.status.stages), 1
        )

    async def _check_pause_or_stop(self) -> bool:
        """Yields cooperatively; blocks while paused; returns True if stop was requested."""
        if self._stop_requested:
            return True
        if not self._pause_event.is_set():
            self.status.state = "paused"
            self.status.message = "Paused by user"
            await self._broadcast_status()
            await self._pause_event.wait()
            if self._stop_requested:
                return True
            self.status.state = "running"
            self.status.message = "Resumed"
            await self._broadcast_status()
        await asyncio.sleep(0)
        return self._stop_requested

    async def start_or_resume(self, req: Optional[PipelineRunRequest] = None) -> JobStatus:
        # If currently paused, Proceed resumes cleanly!
        if self._task is not None and not self._task.done():
            if not self._pause_event.is_set():
                self._pause_event.set()
                self._pause_gate.set()
                self.status.state = "running"
                self.status.message = "Resuming pipeline..."
                await self.emit_log("info", "Resumed pipeline execution.")
                await self._broadcast_status()
                return self.status
            return self.status

        run_req = req or PipelineRunRequest()
        self._stop_requested = False
        self._pause_event.set()
        self._pause_gate.set()

        stages = [
            PipelineStageProgress(name=s, label=STAGE_LABELS.get(s, s))
            for s in run_req.stages
        ]
        self.status = JobStatus(
            state="running",
            active_stage=stages[0].name if stages else None,
            overall_percent=0.0,
            message="Starting pipeline...",
            started_at=time.time(),
            elapsed_sec=0.0,
            eta_sec=None,
            stages=stages,
        )
        await self._broadcast_status()
        self._task = asyncio.create_task(self._run_pipeline(run_req))
        return self.status

    def _cancelled(self) -> bool:
        """For worker threads: wait while paused, then report whether to stop."""
        while not self._pause_gate.wait(timeout=0.2):
            if self._stop_requested:
                return True
        return self._stop_requested

    def _thread_progress(self, stage: PipelineStageProgress, label: str, start: float, end: float):
        """Return a progress callback for a worker thread covering start..end percent of the stage."""
        loop = asyncio.get_running_loop()
        last = [0.0]

        def show(done: int, total: int) -> None:
            if self.status.state != "running" or stage.status != "running":
                return
            stage.current, stage.total = done, total
            stage.percent = round(start + (end - start) * done / max(1, total), 1)
            stage.message = self.status.message = f"{label} {done:,} / {total:,}"
            self._recalc_overall()
            asyncio.ensure_future(self._broadcast_status())

        def report(done: int, total: int) -> None:
            now = time.monotonic()
            if now - last[0] >= 0.25:
                last[0] = now
                loop.call_soon_threadsafe(show, done, total)

        return report

    async def _prepare_plan(self, stage: PipelineStageProgress, end: float, **options: Any):
        """Calculate a plan, its cameras and links in worker threads, then save and show all of it at once."""
        loop = asyncio.get_running_loop()

        def step(fraction: float, until: float, label: str) -> Dict[str, Any]:
            return {"progress": self._thread_progress(stage, label, end * fraction, end * until),
                    "cancelled": self._cancelled}

        buildings = list(self.state.buildings.values())
        path, plan = await loop.run_in_executor(self.executor, partial(
            configure_capture_plan, self.state, save=False, **options,
            **step(0, 0.55, "Planning cameras: building"),
        ))
        cameras = await loop.run_in_executor(self.executor, partial(
            load_plan_cameras, path, plan, self.state.projection, buildings, dict(self.state.cameras),
            **step(0.55, 0.8, "Loading planned cameras:"),
        ))
        links = await loop.run_in_executor(self.executor, partial(
            find_visibility_links, buildings, cameras, **step(0.8, 1, "Linking cameras to buildings:"),
        ))
        if self._stop_requested:
            raise TaskCancelled()
        await loop.run_in_executor(self.executor, write_capture_plan, path, plan)
        bind_capture_plan(self.state, path, cameras, plan, links)
        return path, plan, cameras

    async def plan_cameras(self, req: CapturePlanRequest):
        """Run planning as a job, so it reports progress, can be stopped, and blocks a second run."""
        if self._task is not None and not self._task.done():
            raise RuntimeError("Finish or stop the running job before changing the capture plan.")
        self._stop_requested = False
        self._pause_event.set()
        self._pause_gate.set()
        stage = PipelineStageProgress(name="plan", label=STAGE_LABELS["plan"], status="running")
        self.status = JobStatus(
            state="running", active_stage="plan", message="Planning cameras...",
            started_at=time.time(), stages=[stage],
        )

        async def run():
            # Errors are returned, not raised, because stop_and_wait also awaits this task.
            try:
                await self._broadcast_status()
                result = await self._prepare_plan(
                    stage, 100.0, count=req.views_per_building,
                    building_sample_probability=req.building_sample_probability,
                    density_by_footprint_area=req.density_by_footprint_area,
                    cover_all_sides=req.cover_all_sides,
                    capture_resolution=req.capture_resolution,
                )
                stage.status = self.status.state = "completed"
                stage.percent = self.status.overall_percent = 100.0
                self.status.message = f"Planned {len(result[2]):,} cameras"
            except TaskCancelled as exc:
                result = exc
                stage.status = self.status.state = "stopped"
                self.status.message = "Camera planning stopped"
            except Exception as exc:
                if not isinstance(exc, ValueError):
                    logger.exception("Camera planning error")
                result = exc
                stage.status = self.status.state = "error"
                stage.message = str(exc)
                self.status.message = f"Error: {exc}"
            self.status.eta_sec = None
            await self._broadcast_status()
            if not isinstance(result, Exception):
                await self.broadcast("workspace_updated", {"reason": "capture_planned"})
            return result

        self._task = asyncio.create_task(run())
        result = await asyncio.shield(self._task)
        if isinstance(result, Exception):
            raise result
        return result

    async def relink(self, cam: Any) -> None:
        """Recalculate the links of one changed camera and tell open studio tabs."""
        visible = await asyncio.get_running_loop().run_in_executor(
            self.executor, lambda: VisibilityIndex(list(self.state.buildings.values())).visible(cam),
        )
        relink_camera(self.state.buildings, cam, visible)
        await self.broadcast("camera_links", {"camera_id": cam.id, "building_ids": cam.visible_building_ids})

    async def pause(self) -> JobStatus:
        if self._task is not None and not self._task.done() and self._pause_event.is_set():
            self._pause_event.clear()
            self._pause_gate.clear()
            self.status.state = "paused"
            self.status.message = "Pausing after current item..."
            await self.emit_log("warn", "Pipeline paused.")
            await self._broadcast_status()
        return self.status

    async def stop(self) -> JobStatus:
        if self._task is not None and not self._task.done():
            self._stop_requested = True
            self._pause_event.set()  # unblock if paused
            self._pause_gate.set()
            self.status.state = "stopping"
            self.status.message = "Stopping pipeline..."
            await self.emit_log("warn", "Stop requested.")
            await self._broadcast_status()
        else:
            self.status.state = "stopped"
            self.status.message = "Stopped"
            await self._broadcast_status()
        return self.status

    async def stop_and_wait(self) -> JobStatus:
        await self.stop()
        task = self._task
        if task is not None and not task.done():
            await task
        return self.status

    async def _run_pipeline(self, req: PipelineRunRequest) -> None:
        loop = asyncio.get_running_loop()
        try:
            has_capture = "capture" in req.stages and bool(self.state.meta.get("region_bounds"))
            region_osm_only = bool(self.state.meta.get("region_bounds")) and set(req.stages) <= {"osm"}
            if not self.state.cameras and not has_capture and not region_osm_only:
                raise RuntimeError("No street-view cameras loaded. Capture views from a selected region or load a manifest first.")

            for stage in self.status.stages:
                if await self._check_pause_or_stop():
                    stage.status = "stopped"
                    break

                self.status.active_stage = stage.name
                stage.status = "running"
                stage.percent = 0.0
                self.status.message = f"Running {stage.label}..."
                await self._broadcast_status()

                if stage.name == "capture":
                    await self._stage_capture(stage, loop, req)
                elif stage.name == "osm":
                    await self._stage_osm(stage, req)
                elif stage.name == "segment":
                    await self._stage_segment(stage, req, loop)
                elif stage.name == "calibrate":
                    await self._stage_calibrate(stage, req, loop)
                elif stage.name == "reconstruct":
                    await self._stage_reconstruct(stage, req, loop)

                if self._stop_requested:
                    stage.status = "stopped"
                    break

                stage.status = "completed"
                stage.percent = 100.0
                self._recalc_overall()
                await self._broadcast_status()

            if self._stop_requested:
                self.status.state = "stopped"
                self.status.message = "Pipeline stopped by user"
                await self.emit_log("warn", "Pipeline stopped.")
            else:
                self.status.state = "completed"
                self.status.overall_percent = 100.0
                self.status.eta_sec = 0.0
                self.status.message = "Pipeline completed"
                await self.emit_log("success", "All pipeline stages completed.")
            await self._broadcast_status()

        except Exception as exc:
            logger.exception("Pipeline error")
            self.status.state = "error"
            self.status.message = f"Error: {exc}"
            for s in self.status.stages:
                if s.status == "running":
                    s.status = "error"
                    s.message = str(exc)
            await self.emit_log("error", f"Pipeline error: {exc}")
            await self._broadcast_status()

    def _target_buildings(self, req: PipelineRunRequest) -> List[str]:
        if req.building_ids:
            return [bid for bid in req.building_ids if bid in self.state.buildings]
        return list(self.state.buildings.keys())

    async def _stage_capture(
        self, stage: PipelineStageProgress, loop: asyncio.AbstractEventLoop, req: PipelineRunRequest
    ) -> None:
        try:
            from .streetview_capture import batch as capture_batch
        except ImportError as exc:
            raise RuntimeError("Install the updated requirements.txt to enable Street View capture (Playwright is required).") from exc
        if not self.state.meta.get("region_bounds") or not self.state.buildings:
            raise RuntimeError("Load an OSM region before capturing Street View views.")
        buildings = list(self.state.buildings.values())
        extra_indices = None
        if req.extra_views_per_facade:
            plan_path, plan, extra_indices, _ = await loop.run_in_executor(
                self.executor, extra_plan, self.state, req, True,
            )
            if not extra_indices:
                await self.emit_log("info", "No extra viewpoints needed or available.")
                return
            cameras = await loop.run_in_executor(
                self.executor, load_plan_cameras, plan_path, plan, self.state.projection,
                buildings, dict(self.state.cameras),
            )
            links = await loop.run_in_executor(self.executor, find_visibility_links, buildings, cameras)
            bind_capture_plan(self.state, plan_path, cameras, plan, links)
        else:
            try:
                plan_path, plan, cameras = await self._prepare_plan(
                    stage, 0.0, count=req.views_per_building, plan_ref=req.capture_plan_path,
                    building_sample_probability=req.building_sample_probability,
                    density_by_footprint_area=req.density_by_footprint_area,
                    cover_all_sides=req.cover_all_sides,
                    capture_resolution=req.capture_resolution,
                )
            except TaskCancelled:
                return
        await self.broadcast("workspace_updated", {"reason": "capture_imported"})
        planned = {plan_camera_id(point): point for point in plan["points"]}
        pending_ids = {cam.id for cam in cameras if has_pending_capture(cam)}
        recapture_ids = {
            cam.id for cam in cameras
            if req.recapture_saved and cam.capture_status == "loaded"
            and planned[cam.id].get("in_capture_limit", True) and planned[cam.id].get("enabled", True)
        }
        if extra_indices is not None:
            allowed = set(extra_indices)
            pending_ids = {cid for cid in pending_ids if planned[cid]["idx"] in allowed}
            recapture_ids.clear()
        pending = {planned[cid]["idx"]: planned[cid] for cid in pending_ids | recapture_ids}
        completed = sum(cam.capture_status == "loaded" for cam in cameras)
        stage.total = len(pending)
        if not pending:
            await self.emit_log("info", f"All included views are already captured ({completed} images loaded).")
            return

        capture_dir = Path(self.state.meta["capture_dir"])
        manifest_path = capture_dir / "manifest.csv"
        restricted_area = await loop.run_in_executor(self.executor, camera_clearance_area, buildings)
        visibility = await loop.run_in_executor(self.executor, VisibilityIndex, buildings)
        await self.emit_log(
            "info", f"Requesting {len(pending)} views across up to {min(req.capture_workers, len(pending))} Chrome processes, including {len(recapture_ids)} recaptures.",
        )

        async def _record_progress(current: int, total: int, message: str, record: Optional[Dict[str, Any]]) -> None:
            stage.current = current
            stage.total = total
            stage.percent = round(100.0 * current / max(1, total), 1)
            stage.message = message
            if record and record.get("replacement_failed"):
                await self.emit_log("warn", message)
            elif record:
                captures, _, _ = await loop.run_in_executor(
                    self.executor,
                    partial(load_manifest, str(capture_dir), str(manifest_path),
                            only_filename=record["file"], allow_empty=True),
                )
                for cam in captures:
                    position_plan_camera(cam, pending[record["idx"]], self.state.projection, restricted_area)
                    visible = await loop.run_in_executor(self.executor, visibility.visible, cam)
                    record_capture(self.state, plan_path, cam)
                    relink_camera(self.state.buildings, cam, visible)
                    await self.broadcast("camera_updated", cam.model_dump())
                    await self.broadcast("camera_links", {"camera_id": cam.id, "building_ids": visible})
            self._recalc_overall()
            await self._broadcast_status()

        def _progress(current: int, total: int, message: str, record: Optional[Dict[str, Any]]) -> None:
            future = asyncio.run_coroutine_threadsafe(_record_progress(current, total, message, record), loop)
            future.result()

        await loop.run_in_executor(
            self.executor,
            partial(
                capture_batch,
                str(plan_path), True, req.capture_resolution, req.capture_wait_seconds,
                (req.capture_pause_min_seconds, req.capture_pause_max_seconds), 0, 0, str(capture_dir),
                progress_cb=_progress,
                control_cb=self._cancelled,
                workers=req.capture_workers,
                shuffle=req.capture_random_order,
                include_indices=pending.keys(),
                recapture_indices={planned[cid]["idx"] for cid in recapture_ids},
            ),
        )
        if await self._check_pause_or_stop():
            return
        completed = sum(cam.capture_status == "loaded" for cam in self.state.cameras.values())
        await self._report_requested_poses()
        if not completed:
            black = sum(cam.capture_status == "black" for cam in self.state.cameras.values())
            raise RuntimeError(
                f"No usable Street View images loaded. {black} black views, "
                f"{len(self.state.cameras)-black} missing or awaiting panorama metadata. "
                f"Check Chrome and {manifest_path}. Resume to retry."
            )
        remaining = sum(bool(has_pending_capture(cam)) for cam in self.state.cameras.values())
        await self.emit_log("success", f"Loaded {completed} Street View images. {remaining} views can still be captured.")
        await self.broadcast("workspace_updated", {"reason": "capture_imported"})

    async def _report_requested_poses(self):
        approximate = sum(c.extra.get("pose_source") == "requested" for c in self.state.cameras.values())
        if approximate:
            await self.emit_log("warn", f"{approximate} images are preview only and excluded from fitting. "
                                        "Maps did not report the snapped positions. Resume capture to retry.")

    def _target_cameras(self, req: PipelineRunRequest) -> List[str]:
        if req.building_ids:
            cam_ids: List[str] = []
            seen: Set[str] = set()
            for bid in req.building_ids:
                b = self.state.buildings.get(bid)
                if not b:
                    continue
                for cid in b.observing_camera_ids:
                    if cid not in seen and cid in self.state.cameras and self.state.cameras[cid].enabled and not self.state.cameras[cid].extra.get("planned"):
                        seen.add(cid)
                        cam_ids.append(cid)
            if cam_ids:
                return cam_ids
        return [c.id for c in self.state.cameras.values() if c.enabled and not c.extra.get("planned")]

    async def _stage_osm(self, stage: PipelineStageProgress, req: PipelineRunRequest) -> None:
        if self.state.is_demo and self.state.buildings:
            stage.current = len(self.state.buildings)
            stage.total = len(self.state.buildings)
            stage.percent = 100.0
            stage.message = f"Using {len(self.state.buildings)} Skopje demo buildings"
            await self.emit_log("info", stage.message)
            compute_visibility_links(
                list(self.state.buildings.values()),
                list(self.state.cameras.values()),
            )
            await self.broadcast("workspace_updated", {"reason": "osm"})
            return

        await self.emit_log("info", f"Downloading OSM buildings (padding={req.osm_padding_m}m)...")

        tile_warnings: List[str] = []

        def _prog(cur: int, tot: int, msg: str) -> None:
            if "unavailable" in msg or "failed after retries" in msg:
                tile_warnings.append(msg)
            stage.current = cur
            stage.total = tot
            stage.percent = round(100.0 * cur / max(1, tot), 1)
            stage.message = msg
            self._recalc_overall()
            asyncio.create_task(self._broadcast_status())

        region_bounds = self.state.meta.get("region_bounds") if self.state.meta else None
        if region_bounds:
            force_osm_refresh = bool(self.state.meta.pop("force_osm_refresh", False))
            bounds = (
                region_bounds["south"], region_bounds["west"],
                region_bounds["north"], region_bounds["east"],
            )
            pending_buildings: Dict[str, Any] = {}

            async def flush_building_batch() -> None:
                if not pending_buildings:
                    return
                batch = list(pending_buildings.values())
                pending_buildings.clear()
                self.state.buildings.update({b.id: b for b in batch})
                self.state.bump()
                await self.broadcast("buildings_updated", [b.model_dump() for b in batch])

            async def stream_buildings(batch: List[Any]) -> None:
                for building in batch:
                    if building.id not in self.state.buildings:
                        pending_buildings.setdefault(building.id, building)
                    if len(pending_buildings) >= 96:
                        await flush_building_batch()

            buildings = await fetch_osm_buildings_in_bounds(
                bounds,
                self.state.projection,
                progress_cb=_prog,
                incremental_cb=stream_buildings,
                region_selection_bounds=region_bounds,
                force_refresh=force_osm_refresh,
            )
            await flush_building_batch()
            self.state.meta["osm_tiles_completed"] = getattr(buildings, "completed_tiles", 1)
            self.state.meta["osm_tiles_total"] = getattr(buildings, "tile_count", 1)
            self.state.meta["osm_tiles_failed"] = getattr(buildings, "failed_tiles", 0)
            buildings = select_buildings(buildings, region_bounds)
            self.state.meta["osm_building_count"] = len(buildings)
        else:
            buildings = await fetch_osm_buildings(
                list(self.state.cameras.values()),
                self.state.projection,
                padding_m=req.osm_padding_m,
                progress_cb=_prog,
            )
        if await self._check_pause_or_stop():
            return
        cameras = list(self.state.cameras.values())
        links = await asyncio.get_running_loop().run_in_executor(
            self.executor, find_visibility_links, buildings, cameras,
        ) if cameras else None
        self.state.set_buildings(buildings, links)
        if region_bounds and buildings and not self.state.cameras:
            restored = await asyncio.get_running_loop().run_in_executor(
                self.executor, find_region_captures, region_bounds, self.state.projection, buildings,
            )
            if restored and not await self._check_pause_or_stop():
                plan_path, cameras, plan = restored
                try:
                    links = await asyncio.get_running_loop().run_in_executor(self.executor, partial(
                        find_visibility_links, buildings, cameras, cancelled=self._cancelled,
                    ))
                except TaskCancelled:
                    return
                bind_capture_plan(self.state, plan_path, cameras, plan, links)
                await self._report_requested_poses()
                await self.broadcast("workspace_updated", {"reason": "cameras_restored"})
                completed = sum(cam.capture_status == "loaded" for cam in cameras)
                await self.emit_log("info", f"Reopened capture plan with {completed} saved Street View images.")
        stage.message = f"Loaded {len(buildings)} OSM buildings"
        if tile_warnings:
            await self.emit_log("warning", f"Loaded available OSM data with {len(tile_warnings)} tile warning(s); failed tiles were skipped and the workspace remains usable.")
        await self.emit_log("success", f"Loaded {len(buildings)} OSM building footprints and computed camera sightlines.")
        if region_bounds:
            await self.broadcast("workspace_updated", {"reason": "osm_tiles_complete", "meta": self.state.meta})
        else:
            await self.broadcast("workspace_updated", {"reason": "osm"})

    async def _stage_segment(
        self,
        stage: PipelineStageProgress,
        req: PipelineRunRequest,
        loop: asyncio.AbstractEventLoop,
    ) -> None:
        cam_ids = self._target_cameras(req)
        stage.total = len(cam_ids)
        stage.current = 0
        await self.emit_log("info", f"Running {req.yolo_model} segmentation on {len(cam_ids)} street-view images...")

        for idx, cid in enumerate(cam_ids):
            if await self._check_pause_or_stop():
                return
            cam = self.state.cameras[cid]
            stage.message = f"Segmenting {cam.filename} ({idx + 1}/{len(cam_ids)})"
            await self._broadcast_status()

            _, ratio, backend_used = await loop.run_in_executor(
                self.executor,
                segmenter.segment_camera,
                cam,
                req.yolo_model,
                False,
            )
            stage.current = idx + 1
            stage.percent = round(100.0 * stage.current / max(1, stage.total), 1)
            self._recalc_overall()
            self.state.bump()

            # Mark observing buildings as at least segmented
            for bid in cam.visible_building_ids:
                b = self.state.buildings.get(bid)
                if b and b.status == "pending":
                    b.status = "segmented"

            await self.broadcast("camera_updated", cam.model_dump())
            await self._broadcast_status()

        await self.emit_log(
            "success",
            f"Segmented {stage.current} images. "
            f"{sum(has_yolo_building_mask(self.state.cameras[cid]) for cid in cam_ids)} have YOLO building masks.",
        )
        await self.broadcast("workspace_updated", {"reason": "segment"})

    async def _stage_calibrate(
        self,
        stage: PipelineStageProgress,
        req: PipelineRunRequest,
        loop: asyncio.AbstractEventLoop,
    ) -> None:
        b_ids = self._target_buildings(req)
        c_ids = self._target_cameras(req)
        total_steps = (len(b_ids) if req.match_height else 0) + (len(c_ids) + 1 if req.optimize_camera else 0)
        if req.optimize_camera:
            # Multi-view OSM base footprint refinement pass
            total_steps += len(b_ids)
        if req.match_height and req.optimize_camera:
            # Final height refinement pass after joint camera & footprint calibration
            total_steps += len(b_ids)

        stage.total = max(1, total_steps)
        stage.current = 0
        await self.emit_log(
            "info",
            f"Calibrating {len(c_ids)} cameras & matching heights for {len(b_ids)} buildings...",
        )

        # Pass 1: Initial multi-view height matching (parallelized across worker threads)
        if req.match_height:
            for start in range(0, len(b_ids), self._max_workers):
                if await self._check_pause_or_stop():
                    return
                batch = b_ids[start : start + self._max_workers]
                stage.message = f"Height matching (pass 1): {start + 1}-{start + len(batch)}/{len(b_ids)}"
                await self._broadcast_status()
                results = await asyncio.gather(*(
                    loop.run_in_executor(
                        self.executor,
                        partial(
                            estimate_building_height_multiview,
                            max_distance=req.facade_max_distance_m,
                            buildings_by_id=self.state.buildings,
                        ),
                        self.state.buildings[bid],
                        self.state.cameras,
                    )
                    for bid in batch
                ))
                for bid, (est_h, conf) in zip(batch, results):
                    b = self.state.buildings[bid]
                    if conf > 0.1 and valid_storey_height(b, est_h):
                        b.estimated_height = est_h
                        b.height = est_h
                        b.height_confidence = conf
                    stage.current += 1
                    stage.percent = round(100.0 * stage.current / stage.total, 1)
                    self._recalc_overall()
                    await self.broadcast("building_updated", b.model_dump())
                await self._broadcast_status()

        # Pass 2: Camera pose & FOV optimization against OSM prisms (parallelized)
        if req.optimize_camera:
            for start in range(0, len(c_ids), self._max_workers):
                if await self._check_pause_or_stop():
                    return
                batch = c_ids[start : start + self._max_workers]
                stage.message = f"Optimizing camera pose/FOV: {start + 1}-{start + len(batch)}/{len(c_ids)}"
                await self._broadcast_status()
                results = await asyncio.gather(*(
                    loop.run_in_executor(
                        self.executor,
                        calibrate_camera_pose,
                        self.state.cameras[cid],
                        self.state.buildings,
                        req.facade_max_distance_m,
                    )
                    for cid in batch
                ))
                for cid, (adj, score) in zip(batch, results):
                    cam = self.state.cameras[cid]
                    cam.adjustments = adj
                    cam.calibrated = True
                    cam.alignment_score = score
                    stage.current += 1
                    stage.percent = round(100.0 * stage.current / stage.total, 1)
                    self._recalc_overall()
                    await self.broadcast("camera_updated", cam.model_dump())
                await self._broadcast_status()

            if await self._check_pause_or_stop():
                return
            coupled = await loop.run_in_executor(
                self.executor,
                couple_panorama_poses,
                self.state.cameras,
                self.state.buildings,
                c_ids,
                req.facade_max_distance_m,
            )
            for cid in coupled:
                await self.broadcast("camera_updated", self.state.cameras[cid].model_dump())
            if await self._check_pause_or_stop():
                return
            await self._refine_facade_poses(stage, req, loop)
            stage.current += 1
            stage.percent = round(100.0 * stage.current / stage.total, 1)
            self._recalc_overall()
            await self._broadcast_status()

            # Pass 3: Multi-view OSM base footprint alignment against all observing segmented views
            adjusted_buildings = []
            for bid in b_ids:
                if await self._check_pause_or_stop():
                    return
                b = self.state.buildings[bid]
                stage.message = f"Aligning OSM footprint: {b.name or b.id}"
                changed, before_iou, after_iou = await loop.run_in_executor(
                    self.executor,
                    calibrate_building_footprint,
                    b,
                    self.state.cameras,
                    self.state.buildings,
                    self.state.projection,
                    req.facade_max_distance_m,
                )
                if changed:
                    adjusted_buildings.append((b, before_iou, after_iou))
                    await self.broadcast("building_updated", b.model_dump())
                stage.current += 1
                stage.percent = round(100.0 * stage.current / stage.total, 1)
                self._recalc_overall()
                await self._broadcast_status()

            if adjusted_buildings:
                if await self._check_pause_or_stop():
                    return
                await loop.run_in_executor(
                    self.executor,
                    compute_visibility_links,
                    list(self.state.buildings.values()),
                    list(self.state.cameras.values()),
                )
                # Jointly re-polish observing cameras against the refined building bases.
                affected_cids = sorted({
                    cid
                    for b, _, _ in adjusted_buildings
                    for cid in b.observing_camera_ids
                    if cid in c_ids
                })
                # Account for joint polish + scoped feature refinement in progress total so UI never stalls at ~90%.
                stage.total += len(affected_cids) + 1
                for start in range(0, len(affected_cids), self._max_workers):
                    if await self._check_pause_or_stop():
                        return
                    batch = affected_cids[start : start + self._max_workers]
                    stage.message = f"Joint camera polish: {start + 1}-{start + len(batch)}/{len(affected_cids)}"
                    await self._broadcast_status()
                    results = await asyncio.gather(*(
                        loop.run_in_executor(
                            self.executor,
                            calibrate_camera_pose,
                            self.state.cameras[cid],
                            self.state.buildings,
                            req.facade_max_distance_m,
                        )
                        for cid in batch
                    ))
                    for cid, (adj, score) in zip(batch, results):
                        cam = self.state.cameras[cid]
                        cam.adjustments = adj
                        cam.calibrated = True
                        cam.alignment_score = score
                        stage.current += 1
                        stage.percent = round(100.0 * stage.current / stage.total, 1)
                        self._recalc_overall()
                        await self.broadcast("camera_updated", cam.model_dump())
                    await self._broadcast_status()
                if await self._check_pause_or_stop():
                    return
                coupled_after = await loop.run_in_executor(
                    self.executor,
                    couple_panorama_poses,
                    self.state.cameras,
                    self.state.buildings,
                    affected_cids,
                    req.facade_max_distance_m,
                )
                for cid in coupled_after:
                    await self.broadcast("camera_updated", self.state.cameras[cid].model_dump())
                if await self._check_pause_or_stop():
                    return
                # Only refine features on the buildings whose footprints actually moved and their observing cameras.
                await self._refine_facade_poses(
                    stage, req, loop,
                    camera_ids=affected_cids,
                    building_ids=[b.id for b, _, _ in adjusted_buildings],
                )
                stage.current += 1
                stage.percent = round(100.0 * stage.current / stage.total, 1)
                self._recalc_overall()
                await self._broadcast_status()
                await self.emit_log(
                    "success",
                    f"Aligned {len(adjusted_buildings)} OSM building footprints across multi-view masks and re-polished {len(affected_cids)} cameras.",
                )

        # Refine height after the silhouette and feature passes (parallelized).
        if req.match_height and req.optimize_camera:
            for start in range(0, len(b_ids), self._max_workers):
                if await self._check_pause_or_stop():
                    return
                batch = b_ids[start : start + self._max_workers]
                stage.message = f"Refining height: {start + 1}-{start + len(batch)}/{len(b_ids)}"
                await self._broadcast_status()
                results = await asyncio.gather(*(
                    loop.run_in_executor(
                        self.executor,
                        partial(
                            estimate_building_height_multiview,
                            max_distance=req.facade_max_distance_m,
                            buildings_by_id=self.state.buildings,
                        ),
                        self.state.buildings[bid],
                        self.state.cameras,
                    )
                    for bid in batch
                ))
                for bid, (est_h, conf) in zip(batch, results):
                    b = self.state.buildings[bid]
                    if conf > 0.1 and valid_storey_height(b, est_h):
                        b.estimated_height = est_h
                        b.height = est_h
                        b.height_confidence = conf
                    scores = [
                        self.state.cameras[cid].alignment_score
                        for cid in b.observing_camera_ids
                        if cid in self.state.cameras and self.state.cameras[cid].calibrated
                    ]
                    b.alignment_score = round(sum(scores) / len(scores), 3) if scores else 0.0
                    if b.status in ("pending", "segmented"):
                        b.status = "calibrated"
                    stage.current += 1
                    stage.percent = round(100.0 * stage.current / stage.total, 1)
                    self._recalc_overall()
                    await self.broadcast("building_updated", b.model_dump())
                await self._broadcast_status()

        self.state.bump()
        await self.emit_log("success", "Completed multi-view height matching and camera calibration.")
        await self.broadcast("workspace_updated", {"reason": "calibrate"})

    async def _refine_facade_poses(self, stage, req, loop, camera_ids=None, building_ids=None):
        stage.message = "Matching shared features on segmented facade surfaces"
        await self._broadcast_status()
        target_cids = camera_ids if camera_ids is not None else self._target_cameras(req)
        target_bids = building_ids if building_ids is not None else self._target_buildings(req)
        cameras = [self.state.cameras[cid] for cid in target_cids if cid in self.state.cameras]
        buildings = [self.state.buildings[bid] for bid in target_bids if bid in self.state.buildings]
        if len(cameras) < 2 or not buildings:
            return
        scene = list(self.state.buildings.values())
        updates, stats = await loop.run_in_executor(
            self.executor, refine_facade_poses, cameras, buildings, scene, req.facade_max_distance_m,
        )
        if await self._check_pause_or_stop():
            return
        self.state.meta["facade_feature_alignment"] = stats
        if updates:
            for cid, adjustments in updates.items():
                cam = self.state.cameras[cid]
                cam.adjustments = adjustments
                cam.calibrated = True
                await self.broadcast("camera_updated", cam.model_dump())
            await loop.run_in_executor(
                self.executor, compute_visibility_links, scene, list(self.state.cameras.values()),
            )
            await self.emit_log(
                "success",
                f"Refined {len(updates)} camera poses. Held-out feature error "
                f"{stats['before_px']:.1f} to {stats['after_px']:.1f} px "
                f"across {stats['held_pairs']} feature pairs.",
            )
        else:
            await self.emit_log("info", f"Kept existing poses after checking {stats['pairs']} shared feature pairs.")
        self.state.meta["facade_max_distance_m"] = req.facade_max_distance_m

    async def _stage_reconstruct(
        self,
        stage: PipelineStageProgress,
        req: PipelineRunRequest,
        loop: asyncio.AbstractEventLoop,
    ) -> None:
        b_ids = self._target_buildings(req)
        corrected = 0
        for bid in b_ids:
            building = self.state.buildings[bid]
            if not valid_storey_height(building, building.height):
                building.height = (building.osm_height if valid_storey_height(building, building.osm_height)
                                   else 3.2 * building.levels)
                building.estimated_height = None
                building.height_confidence = 0.0
                corrected += 1
        if corrected:
            await loop.run_in_executor(
                self.executor, compute_visibility_links, list(self.state.buildings.values()), list(self.state.cameras.values()),
            )
            await self.emit_log("info", f"Restored plausible storey heights for {corrected} buildings from OSM.")
        observing_ids = {
            cid for bid in b_ids for cid in self.state.buildings[bid].observing_camera_ids
        }
        if not any(
            has_yolo_building_mask(self.state.cameras[cid])
            for cid in observing_ids if cid in self.state.cameras
        ):
            raise RuntimeError(
                "Facade fitting needs an enabled observing camera with a semantic building mask. "
                "Run YOLO26 Building Segmentation with a semantic model first."
            )
        stage.total = max(1, len(b_ids))
        stage.current = 0
        await self.emit_log(
            "info",
            f"Fitting floor colors and rectangular facade details for {len(b_ids)} buildings...",
        )
        if req.optimize_camera and "calibrate" not in req.stages:
            await self._refine_facade_poses(stage, req, loop)
        self.state.meta["facade_max_distance_m"] = req.facade_max_distance_m

        colored_walls = 0
        fitted_elements = 0
        fitted_buildings = 0
        scene = list(self.state.buildings.values())
        depth_cache = {}
        for idx, bid in enumerate(b_ids):
            if await self._check_pause_or_stop():
                return
            b = self.state.buildings[bid]
            stage.message = f"Fitting facade colors & elements: {b.name or b.id} ({idx + 1}/{len(b_ids)})"
            await self._broadcast_status()
            b = await loop.run_in_executor(
                self.executor,
                reconstruct_building_facades,
                b,
                self.state.cameras,
                scene,
                depth_cache,
                req.facade_max_distance_m,
            )
            self.state.buildings[bid] = b
            building_colors = sum(f.main_color_rgb is not None for f in b.facades)
            colored_walls += building_colors
            fitted_elements += sum(e.source == "fitted" for e in b.facade_elements)
            if building_colors:
                fitted_buildings += 1
                b.status = "reconstructed"
            stage.current = idx + 1
            stage.percent = round(100.0 * stage.current / stage.total, 1)
            self._recalc_overall()
            self.state.bump()
            await self.broadcast("building_updated", b.model_dump())
            await self._broadcast_status()

        from .facade_neighbors import complete_neighbors
        from .facade_roof import reconstruct_roof_details
        completed = await loop.run_in_executor(
            self.executor, complete_neighbors, list(self.state.buildings.values()), set(b_ids),
        )
        for building in completed:
            reconstruct_roof_details(building, self.state.cameras)
            self.state.bump()
            await self.broadcast("building_updated", building.model_dump())
        if completed:
            await self.emit_log("info", f"Borrowed neighboring facade patterns for {len(completed)} buildings.")

        if colored_walls:
            await self.emit_log(
                "success",
                f"Fitted {colored_walls} wall colors and {fitted_elements} facade elements on "
                f"{fitted_buildings} of {len(b_ids)} buildings.",
            )
        elif not completed:
            await self.emit_log("warn", "No facade fits. The building masks did not overlap the projected walls enough.")
        await self.broadcast("workspace_updated", {"reason": "reconstruct"})
