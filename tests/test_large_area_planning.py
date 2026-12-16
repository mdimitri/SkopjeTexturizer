"""Camera planning must stay responsive and stoppable on areas of many square kilometres."""
import asyncio
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from backend import capture_planner, job_manager as jobs, region_captures
from backend.capture_planner import camera_clearance_area, camera_too_close
from backend.geometry import (
    LocalProjection, TaskCancelled, build_facades, compute_visibility_links, find_visibility_links, relink_camera,
)
from backend.models import BuildingPrism, CameraCapture, CapturePlanRequest
from backend.state_store import WorkspaceState
from shapely.geometry import Point


def city(columns, rows, gap=60):
    result = []
    for i in range(columns):
        for j in range(rows):
            x, z = i * gap, j * gap
            footprint = [[x - 6, z - 6], [x + 6, z - 6], [x + 6, z + 6], [x - 6, z + 6]]
            result.append(BuildingPrism(
                id=f"b{i}_{j}", footprint_latlon=[], footprint_local=footprint,
                centroid_local=[x, z], facades=build_facades(footprint), height=12,
            ))
    return result


def photo(cid, x, z, yaw, **extra):
    return CameraCapture(id=cid, filename=cid, image_path="", lat=0, lon=0, x=x, y=2.5, z=z, yaw=yaw, fov=90,
                         capture_status="loaded", **extra)


class VisibilityTests(unittest.TestCase):
    def test_nearby_search_matches_checking_every_building(self):
        buildings = city(5, 5)
        cameras = [photo(f"c{i}", 30 + 60 * (i % 4), 30 + 60 * (i % 3), i * 25, pitch=i * 4) for i in range(14)]
        near = find_visibility_links(buildings, cameras, 10_000)
        everything = find_visibility_links(buildings, cameras, float("inf"))
        self.assertEqual(near, everything)
        self.assertTrue(any(near.values()))

    def test_planned_view_links_only_to_its_target(self):
        buildings = city(3, 3)
        planned = photo("p", 30, 30, 45, extra={"planned": True, "target_building_id": "b0_0"})
        compute_visibility_links(buildings, [planned])
        self.assertEqual(planned.visible_building_ids, ["b0_0"])
        self.assertEqual([b.id for b in buildings if b.observing_camera_ids], ["b0_0"])

    def test_relinking_one_camera_keeps_the_others(self):
        buildings = city(2, 1)
        a, b = photo("a", 0, -30, 0), photo("b", 0, -30, 0)
        compute_visibility_links(buildings, [a, b])
        self.assertEqual(buildings[0].observing_camera_ids, ["a", "b"])
        relink_camera({x.id: x for x in buildings}, a, [])
        self.assertEqual(buildings[0].observing_camera_ids, ["b"])
        self.assertEqual(a.visible_building_ids, [])

    def test_single_point_clearance_matches_merged_area(self):
        buildings = city(2, 2)
        area = camera_clearance_area(buildings)
        for x in (0, 6.5, 7.0, 7.1, 30, 53, 60):
            self.assertEqual(camera_too_close(buildings, x, 0), area.covers(Point(x, 0)), x)


class PlanningJobTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.plans = root / "cache" / "capture_plans"
        for module, name, value in (
            (capture_planner, "BASE_DIR", root), (region_captures, "BASE_DIR", root),
            (region_captures, "PLAN_ROOT", self.plans),
        ):
            p = patch.object(module, name, value)
            p.start()
            self.addCleanup(p.stop)
        self.state = WorkspaceState()
        self.state.projection = LocalProjection(41.98, 21.48)
        self.state.meta["region_bounds"] = {"south": 41.97, "west": 21.47, "north": 41.99, "east": 21.49}
        self.state.buildings = {b.id: b for b in city(6, 6)}
        self.manager = jobs.PipelineJobManager(self.state)
        self.addCleanup(self.manager.executor.shutdown)

    async def test_plan_is_saved_and_linked(self):
        path, plan, cameras = await self.manager.plan_cameras(CapturePlanRequest(views_per_building=4))
        self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["points"], plan["points"])
        self.assertEqual(self.manager.status.state, "completed")
        self.assertEqual(set(self.state.cameras), {c.id for c in cameras})
        for cam in cameras:
            if cam.enabled:
                self.assertEqual(cam.visible_building_ids, [cam.extra["target_building_id"]])

    async def test_stop_keeps_workspace_and_rejects_second_run(self):
        started, release = threading.Event(), threading.Event()
        real = region_captures.build_capture_plan

        def slow(*args, **kwargs):
            started.set()
            release.wait(5)
            return real(*args, **kwargs)

        with patch.object(region_captures, "build_capture_plan", side_effect=slow):
            first = asyncio.create_task(self.manager.plan_cameras(CapturePlanRequest()))
            await asyncio.to_thread(started.wait, 5)
            self.assertEqual(self.manager.status.state, "running")
            with self.assertRaises(RuntimeError):
                await self.manager.plan_cameras(CapturePlanRequest())
            await self.manager.stop()
            release.set()
            with self.assertRaises(TaskCancelled):
                await first
        self.assertEqual(self.manager.status.state, "stopped")
        self.assertEqual(self.state.cameras, {})
        self.assertNotIn("capture_plan_path", self.state.meta)
        self.assertFalse(self.plans.exists() and any(self.plans.iterdir()))

    async def test_capture_updates_only_the_new_photo(self):
        events = []

        async def record(kind, data):
            events.append((kind, data))

        def batch(*args, progress_cb, include_indices, **kwargs):
            self.shuffle = kwargs["shuffle"]
            index = min(include_indices)
            progress_cb(1, 1, "saved", {"idx": index, "file": "x.jpg"})

        def manifest(*args, **kwargs):
            target = next(c for c in self.state.cameras.values() if c.extra.get("planned") and c.enabled)
            self.photo_id = target.id
            # The image was really taken at the planned position, so it keeps the planned pose.
            cam = target.model_copy(update={"capture_status": "loaded", "extra": {}, "visible_building_ids": []})
            return [cam], None, None

        stage = jobs.PipelineStageProgress(name="capture", label="Capture", status="running")
        with (
            patch("backend.streetview_capture.batch", side_effect=batch),
            patch.object(jobs, "load_manifest", side_effect=manifest),
            patch.object(self.manager, "broadcast", side_effect=record),
        ):
            await self.manager._stage_capture(stage, asyncio.get_running_loop(), jobs.PipelineRunRequest(
                stages=["capture"], views_per_building=4, capture_random_order=False,
            ))
        self.assertFalse(self.shuffle)
        links = [data for kind, data in events if kind == "camera_links"]
        self.assertEqual([x["camera_id"] for x in links], [self.photo_id])
        self.assertEqual(self.state.cameras[self.photo_id].capture_status, "loaded")
        for bid in links[0]["building_ids"]:
            self.assertIn(self.photo_id, self.state.buildings[bid].observing_camera_ids)
        self.assertFalse(self.state.meta["capture_complete"])
        self.assertNotIn({"reason": "camera_visibility"}, [data for _, data in events])


class CompactStateTests(unittest.TestCase):
    def test_left_out_fields_are_restored_by_the_defaults(self):
        from backend import main
        building = city(1, 1)[0]
        record = main._compact_building(building)
        full = {**main.BUILDING_DEFAULTS, **record}
        full["facades"] = [{**main.FACADE_DEFAULTS, **f} for f in full["facades"]]
        self.assertEqual(full, building.model_dump())
        camera = photo("c", 1, 2, 3)
        self.assertEqual({**main.CAMERA_DEFAULTS, **main._compact(camera.model_dump(), main.CAMERA_DEFAULTS)},
                         camera.model_dump())


if __name__ == "__main__":
    unittest.main()
