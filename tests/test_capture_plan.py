import csv
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from PIL import Image

from backend import region_captures, streetview_capture
from backend.capture_planner import build_capture_plan
from backend.geometry import LocalProjection, build_facades
from backend.models import BuildingPrism
from backend.state_store import WorkspaceState


class CapturePlanTest(unittest.TestCase):
    def test_multi_faceted_building_covers_every_face_over_15_metres(self):
        footprint = [[0, 0], [26, 0], [26, 15], [18, 15], [18, 32], [0, 32]]
        building = BuildingPrism(id="osm_notched", footprint_latlon=[], footprint_local=footprint,
                                 centroid_local=[13, 16], facades=build_facades(footprint))
        plan = build_capture_plan([building], LocalProjection(41.98, 21.48), 1)
        planned = [(p["facade_index"], p["facade_span_index"]) for p in plan["points"]]
        self.assertCountEqual(planned, [(0, 0), (3, 0), (4, 0), (5, 0), (5, 1)])

    def test_straight_wall_vertices_do_not_trigger_multi_faceted_rule(self):
        footprint = [[0, 0], [10, 0], [26, 0], [26, 20], [0, 20], [0, 10]]
        building = BuildingPrism(id="osm_straight", footprint_latlon=[], footprint_local=footprint,
                                 centroid_local=[13, 10], facades=build_facades(footprint))
        plan = build_capture_plan([building], LocalProjection(41.98, 21.48), 1)
        self.assertEqual(len(plan["points"]), 1)

    def test_long_edges_receive_one_target_per_30_metre_span(self):
        projection = LocalProjection(41.98, 21.48)
        for length, expected in ((30.0, 1), (31.0, 2), (60.0, 2), (61.0, 3)):
            footprint = [[0, 0], [length, 0], [length, 8], [0, 8]]
            building = BuildingPrism(id="osm_wide", footprint_latlon=[], footprint_local=footprint,
                                     centroid_local=[length / 2, 4], facades=build_facades(footprint))
            plan = build_capture_plan([building], projection, 1)
            front = [p for p in plan["points"] if p["facade_index"] == 0]
            self.assertEqual(len(front), expected)
            self.assertTrue(all(p["facade_width_m"] <= 30 for p in front))
            self.assertEqual([p["facade_span_index"] for p in front], list(range(expected)))
            self.assertEqual(len({(p["lat"], p["lon"]) for p in front}), expected)
            if expected > 1:
                self.assertEqual(len(plan["points"]), 2 * expected)

    def test_migration_keeps_legacy_full_wall_shot_but_targets_spans(self):
        state = WorkspaceState()
        state.projection = LocalProjection(41.98, 21.48)
        state.meta["region_bounds"] = {"south": 41.97, "west": 21.47, "north": 41.99, "east": 21.49}
        footprint = [[0, 0], [61, 0], [61, 8], [0, 8]]
        building = BuildingPrism(id="osm_wide", footprint_latlon=[], footprint_local=footprint,
                                 centroid_local=[30.5, 4], facades=build_facades(footprint))
        state.buildings[building.id] = building
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "skopje_region_legacy.json"
            legacy = {"idx": 3, "osm_building_id": building.id, "facade_index": 0, "heading": 0}
            path.write_text(json.dumps({"views_per_building": 1, "points": [legacy]}), encoding="utf-8")
            state.meta["capture_plan_path"] = str(path)
            with patch.object(region_captures, "PLAN_ROOT", path.parent):
                _, plan = region_captures.configure_capture_plan(state, 1)
                self.assertEqual(plan["points"][0], dict(legacy, in_capture_limit=False))
                self.assertEqual(sum(p["in_capture_limit"] for p in plan["points"]), 6)
                self.assertEqual(len({p["idx"] for p in plan["points"]}), 7)
                _, reopened = region_captures.configure_capture_plan(state, 1)
                self.assertEqual(plan, reopened)

    def test_resize_keeps_point_ids_and_fills_additional_views_of_a_small_building(self):
        state = WorkspaceState()
        state.projection = LocalProjection(41.98, 21.48)
        state.meta["region_bounds"] = {"south": 41.97, "west": 21.47, "north": 41.99, "east": 21.49}
        footprint = [[-6, -6], [6, -6], [6, 6], [-6, 6]]
        building = BuildingPrism(
            id="osm_fixed", footprint_latlon=[], footprint_local=footprint,
            centroid_local=[0, 0], facades=build_facades(footprint),
        )
        state.buildings[building.id] = building
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "skopje_region_existing.json"
            original = build_capture_plan([building], state.projection, 3)
            path.write_text(json.dumps(original), encoding="utf-8")
            state.meta["capture_plan_path"] = str(path)
            with patch.object(region_captures, "PLAN_ROOT", path.parent):
                _, expanded = region_captures.configure_capture_plan(state, 9)
                self.assertEqual(len(expanded["points"]), 9)
                self.assertEqual(len({(p["lat"], p["lon"]) for p in expanded["points"]}), 9)
                _, reduced = region_captures.configure_capture_plan(state, 2)
                self.assertEqual(sum(p["in_capture_limit"] for p in reduced["points"]), 2)
                _, restored = region_captures.configure_capture_plan(state, 9)
                self.assertEqual([p["idx"] for p in restored["points"]], list(range(9)))
                self.assertEqual(sum(p["in_capture_limit"] for p in restored["points"]), 9)
                self.assertEqual(restored["points"][0]["lat"], original["points"][0]["lat"])

    def test_unresolved_pano_link_import_and_resume(self):
        from backend.manifest_loader import load_manifest
        from backend.capture_metadata import requested_view

        link = streetview_capture.street_view_url(41.988, 21.475, 212, 22, 100)
        self.assertIsNone(requested_view(link.replace("pano", "map")))
        self.assertIsNone(requested_view(link.replace("41.988", "nan")))
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            plan = folder / "plan.json"
            plan.write_text(json.dumps({"points": [{"idx": 0, "lat": 41.988, "lon": 21.475}]}))
            manifest = folder / "manifest.csv"
            with manifest.open("w", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(["idx", "file", "lat", "lon", "is_street_view", "final_url"])
                for i in range(3):
                    name = f"{i:04d}.jpg"
                    Image.new("RGB", (40, 24), "black" if i == 1 else "green").save(folder / name)
                    writer.writerow([i, name, 41.988, 21.475, False, link if i < 2 else "https://www.google.com/maps/"])
            cams, _, _ = load_manifest(tmp, str(manifest))
            self.assertEqual([c.capture_status for c in cams], ["pending_pose", "black"])
            self.assertEqual(cams[0].extra["pose_source"], "requested")
            self.assertEqual((cams[0].yaw, cams[0].pitch, cams[0].fov), (212, 22, 100))
            self.assertFalse(cams[0].enabled)
            self.assertTrue(region_captures.has_pending_capture(cams[0]))
            before = manifest.read_bytes(), (folder / "0000.jpg").read_bytes()
            with (
                patch.object(streetview_capture, "sync_playwright", MagicMock()),
                patch.object(streetview_capture, "open_browser", return_value=(MagicMock(), MagicMock())),
                patch.object(streetview_capture, "shoot", return_value=("", link)) as shoot,
            ):
                streetview_capture.batch(str(plan), True, "40x24", 0, 0, 0, 0, tmp)
                shoot.assert_called_once()
            self.assertEqual(before, (manifest.read_bytes(), (folder / "0000.jpg").read_bytes()))

    def test_wait_for_resolved_metadata_and_embed(self):
        import io
        from backend.capture_metadata import resolved_capture_pose, matches_image_pose
        final = "https://www.google.com/maps/@41.98,21.48,244a,60y,294h,97t/data=!3m7!1e1!3m5!1sactual!2e0!"
        page = MagicMock()
        page.viewport_size = {"width": 160, "height": 90}
        page.url = streetview_capture.street_view_url(41, 22, 10, 4, 90)
        urls = iter([final.replace("244a", "0a"), final.replace("60y,", ""), final, final, final])
        page.wait_for_timeout.side_effect = lambda _: setattr(page, "url", next(urls))
        buf = io.BytesIO()
        Image.new("RGB", (160, 90), "green").save(buf, "JPEG")
        page.screenshot.return_value = buf.getvalue()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "photo.jpg"
            _, url = streetview_capture.shoot(page, 41, 22, 10, 4, 90, out, False, 0)
            self.assertEqual(url, final)
            self.assertEqual(page.wait_for_timeout.call_count, 5)
            pose = resolved_capture_pose(final)
            self.assertEqual((pose["pano_pitch"], pose["pano_heading"]), (7, 294))
            self.assertTrue(matches_image_pose(out, pose))
            self.assertFalse(matches_image_pose(out, dict(pose, pano_heading=295)))
            with Image.open(out) as image:
                meta = json.loads(image.getexif()[270].split(" ", 1)[1])
                self.assertAlmostEqual(meta["horizontal_fov"], 91.4928, places=3)

    def test_pose_timeout_stop_and_distance(self):
        from backend.capture_planner import frame_facade
        page = MagicMock()
        page.viewport_size = {"width": 160, "height": 90}
        page.url = "https://www.google.com/maps/@41.98,21.48,0a,60y,294h,97t/data=!1e1!"
        with self.assertRaises(TimeoutError):
            streetview_capture.wait_for_pose(page, polls=4)
        with self.assertRaisesRegex(RuntimeError, "stopped"):
            streetview_capture.wait_for_pose(page, lambda: True)
        near, far = [frame_facade(d, 25, 20)["fov"] for d in (5, 50)]
        self.assertGreater(near, far)
        self.assertEqual(near, 120)
        self.assertEqual(frame_facade(94, 25, 14.2)["fov"], 90)
        self.assertGreater(frame_facade(12, 25, 14.2)["fov"], 90)

    def test_narrow_pose_retries_and_never_overwrites(self):
        import io
        page = MagicMock()
        page.viewport_size = {"width": 160, "height": 90}
        page.url = "https://www.google.com/maps/@41.98,21.48,3a,58.7y,10h,90t/data=!1e1!3m5!1sactual!2e0!"
        buf = io.BytesIO()
        Image.new("RGB", (160, 90), "green").save(buf, "JPEG")
        page.screenshot.return_value = buf.getvalue()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "photo.jpg"
            out.write_bytes(b"original")
            with self.assertRaises(streetview_capture.NarrowViewError):
                streetview_capture.shoot(page, 41, 22, 10, 4, 25, out, False, 0)
            self.assertEqual(out.read_bytes(), b"original")
            self.assertEqual(page.goto.call_count, 2)
            self.assertIn("fov=100", page.goto.call_args.args[0])
            page.url = page.url.replace("58.7y", "58.8y")
            streetview_capture.shoot(page, 41, 22, 10, 4, 25, out, False, 0)
            self.assertNotEqual(out.read_bytes(), b"original")

    def test_pose_changes_during_screenshot(self):
        import io
        page = MagicMock()
        page.viewport_size = {"width": 160, "height": 90}
        final = "https://www.google.com/maps/@41.98,21.48,3a,65y,10h,90t/data=!1e1!3m5!1sactual!2e0!"
        page.url = final.replace("actual", "stale")
        buf = io.BytesIO()
        Image.new("RGB", (40, 24), "green").save(buf, "PNG")

        def screenshot(**kwargs):
            page.url = final
            return buf.getvalue()

        page.screenshot.side_effect = screenshot
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "photo.png"
            _, url = streetview_capture.shoot(page, 41, 22, 10, 4, 90, out, False, 0)
            self.assertEqual(page.screenshot.call_count, 2)
            self.assertEqual(url, final)
            with Image.open(out) as image:
                self.assertIn("actual", image.getexif()[270])

    def test_parallel_capture_splits_work_and_resumes(self):
        barrier = threading.Barrier(2, timeout=5)
        progress = []

        def shoot(page, lat, lng, heading, pitch, fov, image, *args):
            barrier.wait()  # Both independent workers must be active.
            Image.new("RGB", (24, 24), (160, 170, 190)).save(image)
            return "", "https://www.google.com/maps/@41.98,21.48,3a,90y,294h,97t/data=!3m7!1e1!3m5!1sactual!2e0!"

        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(streetview_capture, "sync_playwright", MagicMock()),
            patch.object(streetview_capture, "open_browser", side_effect=lambda *a: (MagicMock(), MagicMock())) as launch,
            patch.object(streetview_capture, "shoot", side_effect=shoot),
        ):
            plan = Path(tmp) / "plan.json"
            plan.write_text(json.dumps({"points": [{"idx": i, "lat": 42, "lon": 21} for i in range(6)]}))
            args = (str(plan), True, "24x24", 0, 0, 0, 0, tmp)
            indices = {0, 2, 4, 5}

            def check_progress(current, total, message, record):
                with (Path(tmp) / "manifest.csv").open(newline="") as stream:
                    rows = list(csv.DictReader(stream))
                self.assertEqual(len(rows), current)
                self.assertEqual(rows[-1]["file"], record["file"])
                progress.append((current, total))

            streetview_capture.batch(*args, workers=2, include_indices=indices, progress_cb=check_progress)
            self.assertEqual(progress, [(1,4), (2,4), (3,4), (4,4)])
            streetview_capture.batch(*args, workers=2, include_indices=indices)
            self.assertEqual(sorted(call.args[2] for call in launch.call_args_list), [0, 1])
            with (Path(tmp) / "manifest.csv").open(newline="") as stream:
                self.assertEqual(sorted(int(row["idx"]) for row in csv.DictReader(stream)), sorted(indices))

    def test_failed_recapture_preserves_image_and_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            out = folder / "0000.jpg"
            plan = folder / "plan.json"
            plan.write_text(json.dumps({"points": [{"idx": 0, "lat": 41.98, "lon": 21.48}]}))
            final_url = "https://www.google.com/maps/@41.98,21.48,3a,90y,294h,97t/data=!3m7!1e1!3m5!1sactual!2e0!"

            def shoot_good(page, lat, lng, heading, pitch, fov, image, *args):
                Image.new("RGB", (24, 24), (160, 170, 190)).save(image)
                return "", final_url

            def shoot_black(page, lat, lng, heading, pitch, fov, image, *args):
                Image.new("RGB", (24, 24)).save(image)
                raise streetview_capture.BlackCaptureError(final_url)

            def shoot_replacement(page, lat, lng, heading, pitch, fov, image, *args):
                Image.new("RGB", (24, 24), (120, 110, 125)).save(image)
                return "", final_url

            args = (str(plan), True, "24x24", 0, 0, 0, 0, tmp)
            with (
                patch.object(streetview_capture, "sync_playwright", MagicMock()),
                patch.object(streetview_capture, "open_browser", return_value=(MagicMock(), MagicMock())),
            ):
                with patch.object(streetview_capture, "shoot", side_effect=shoot_good):
                    streetview_capture.batch(*args)
                good = out.read_bytes()
                manifest = folder / "manifest.csv"
                saved_rows = manifest.read_bytes()
                with patch.object(streetview_capture, "shoot", side_effect=shoot_black):
                    streetview_capture.batch(*args, recapture_indices={0})
                self.assertEqual(out.read_bytes(), good)
                self.assertEqual(manifest.read_bytes(), saved_rows)
                with patch.object(streetview_capture, "shoot", side_effect=shoot_replacement):
                    streetview_capture.batch(*args, recapture_indices={0})
                self.assertNotEqual(out.read_bytes(), good)
                with manifest.open(newline="") as stream:
                    self.assertEqual(len(list(csv.DictReader(stream))), 2)
