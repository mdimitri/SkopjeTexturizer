import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from backend import extra_views, region_captures
from backend.capture_planner import build_capture_plan
from backend.geometry import build_facades
from backend.models import BuildingPrism, CameraCapture, PipelineRunRequest
from backend.state_store import WorkspaceState


class ExtraViewsTest(unittest.TestCase):
    def setUp(self):
        self.state = WorkspaceState()
        footprint = [[-10, 0], [10, 0], [10, 10], [-10, 10]]
        b = BuildingPrism(
            id="block",
            footprint_latlon=[],
            footprint_local=footprint,
            centroid_local=[0, 5],
            facades=build_facades(footprint),
        )
        self.cam = CameraCapture(
            id="0000_block",
            lat=42,
            lon=21,
            x=0,
            z=-20,
            pitch=10,
            image_path="test.jpg",
            filename="test.jpg",
            width=480,
            height=270,
            capture_status="loaded",
            segmented=True,
        )
        self.state.cameras[self.cam.id] = self.cam
        self.state.set_buildings([b])
        self.blank = np.zeros((270, 480), np.uint8)
        self.req = PipelineRunRequest(extra_views_per_facade=2)
        self.state.meta["region_bounds"] = {"south": 41, "north": 42, "west": 21, "east": 22}

    def test_requires_verified_segmentation(self):
        with self.assertRaisesRegex(ValueError, "YOLO26"):
            extra_views.weak_facades(self.state, None, 100)

    def test_visible_in_second_photo_rescues_obscured_first(self):
        second = self.cam.model_copy(update={"id": "other"})
        self.state.cameras[second.id] = second
        self.state.buildings["block"].observing_camera_ids.append(second.id)
        with patch.object(extra_views, "load_verified_mask", side_effect=[self.blank, self.blank + 255]):
            self.assertFalse(extra_views.weak_facades(self.state, None, 100))

    def test_range_backfaces_and_scope(self):
        with patch.object(extra_views, "load_verified_mask", return_value=self.blank):
            self.assertFalse(extra_views.weak_facades(self.state, None, 10))
            self.assertFalse(extra_views.weak_facades(self.state, ["other"], 100))
            self.assertEqual(list(extra_views.weak_facades(self.state, None, 100)), [("block", 0)])

    def test_preview_append_resume_and_resize(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(extra_views, "load_verified_mask", return_value=self.blank),
            patch.object(extra_views, "PLAN_ROOT", Path(tmp)),
            patch.object(region_captures, "PLAN_ROOT", Path(tmp)),
        ):
            plan = build_capture_plan(list(self.state.buildings.values()), self.state.projection, 1, cover_all_sides=True)
            path = Path(tmp) / "test.json"
            path.write_text(json.dumps(plan))
            self.state.meta["capture_plan_path"] = str(path)
            _, _, ids, _ = extra_views.extra_plan(self.state, self.req)
            self.assertEqual(ids, [4, 5])
            self.assertEqual(json.loads(path.read_text()), plan)
            _, saved, ids, _ = extra_views.extra_plan(self.state, self.req, True)
            self.assertEqual(saved["points"][0], plan["points"][0])
            self.assertEqual(len({(p["lat"], p["lon"]) for p in saved["points"]}), 6)
            _, _, again, _ = extra_views.extra_plan(self.state, self.req, True)
            self.assertEqual(again, ids)
            _, resized = region_captures.configure_capture_plan(self.state, 3)
            self.assertEqual(resized["points"][4:6], saved["points"][4:6])
