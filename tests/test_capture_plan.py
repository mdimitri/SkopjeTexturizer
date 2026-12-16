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
from backend.models import BuildingPrism, CapturePlanRequest, PipelineRunRequest
from backend.state_store import WorkspaceState


class CapturePlanTest(unittest.TestCase):
    def test_capture_resolution_defaults_to_portrait_720p_and_sets_planned_viewport(self):
        self.assertEqual(CapturePlanRequest().capture_resolution, "720x1280")
        self.assertEqual(PipelineRunRequest().capture_resolution, "720x1280")
        point = {"idx": 0, "osm_building_id": "osm_test", "lat": 41.98, "lon": 21.48,
                 "heading": 0, "pitch": 10, "fov": 90}
        cameras = region_captures.load_plan_cameras(
            Path("C:/capture-plan.json"),
            {"points": [point], "capture_resolution": "1080x1920"},
            LocalProjection(41.98, 21.48), [],
        )
        self.assertEqual((cameras[0].width, cameras[0].height), (1080, 1920))

    def test_building_sampling_probability_is_deterministic_per_plan_seed(self):
        buildings = []
        for index in range(100):
            x = index * 100.0
            footprint = [[x, 0], [x + 10, 0], [x + 10, 10], [x, 10]]
            buildings.append(BuildingPrism(
                id=f"osm_{index}", footprint_latlon=[], footprint_local=footprint,
                centroid_local=[x + 5, 5], facades=build_facades(footprint),
            ))
        projection = LocalProjection(41.98, 21.48)
        first = build_capture_plan(buildings, projection, 1, 0.35, False, 123456)
        second = build_capture_plan(buildings, projection, 1, 0.35, False, 123456)
        first_ids = {point["osm_building_id"] for point in first["points"]}
        second_ids = {point["osm_building_id"] for point in second["points"]}
        self.assertEqual(first_ids, second_ids)
        self.assertEqual(first["buildings_considered"], 100)
        self.assertEqual(first["buildings_sampled"], len(first_ids))
        self.assertGreater(len(first_ids), 20)
        self.assertLess(len(first_ids), 50)

    def test_footprint_area_density_adds_views_for_large_building(self):
        projection = LocalProjection(41.98, 21.48)
        footprint = [[0, 0], [25, 0], [25, 25], [0, 25]]
        building = BuildingPrism(
            id="osm_large", footprint_latlon=[], footprint_local=footprint,
            centroid_local=[12.5, 12.5], facades=build_facades(footprint),
        )
        standard = build_capture_plan([building], projection, 4, sampling_seed=10)
        denser = build_capture_plan(
            [building], projection, 4, density_by_footprint_area=True, sampling_seed=10,
        )
        self.assertGreater(len(denser["points"]), len(standard["points"]))

    @staticmethod
    def _block(bid, x0, z0, x1, z1, *extra):
        footprint = [[x0, z0], *extra, [x1, z0], [x1, z1], [x0, z1]]
        return BuildingPrism(id=bid, footprint_latlon=[], footprint_local=footprint,
                             centroid_local=[(x0 + x1) / 2, (z0 + z1) / 2], facades=build_facades(footprint))

    def test_captures_per_building_is_exact_and_fills_longest_sections_first(self):
        projection = LocalProjection(41.98, 21.48)
        # The 24 m wall is drawn as two 12 m edges, shorter than the 14 m side walls when counted alone.
        building = self._block("b", 0, 0, 24, 14, [12, 0])
        for count in (1, 2, 3, 4, 9):
            points = build_capture_plan([building], projection, count)["points"]
            self.assertEqual(len(points), count)
        self.assertEqual([round(p["facade_width_m"]) for p in points[:4]], [24, 24, 14, 14])
        self.assertTrue(all(p["viewpoint"] == 0 for p in points[:4]))
        self.assertTrue(all(p["viewpoint"] > 0 for p in points[4:]))

    def test_camera_avoids_walls_covered_by_a_neighbour(self):
        projection = LocalProjection(41.98, 21.48)
        building = self._block("b", 0, 0, 24, 10)
        # Neighbours cover one long wall completely and 14 m of the other, leaving 10 m at its end.
        scene = [building, self._block("n1", 0, -10, 24, 0), self._block("n2", 0, 10, 14, 20)]
        point = next(p for p in build_capture_plan(scene, projection, 1)["points"] if p["osm_building_id"] == "b")
        x, z = projection.to_local(point["facade_mid"]["lat"], point["facade_mid"]["lon"])
        self.assertTrue(x < 0.1 or x > 14, (x, z))
        self.assertGreater(z, 0.1)
        self.assertLess(point["facade_width_m"], 10.1)

    def test_sampled_buildings_each_get_exactly_one_camera(self):
        scene = [self._block(f"b{i}", i * 60, 0, i * 60 + 20, 12) for i in range(80)]
        plan = build_capture_plan(scene, LocalProjection(41.98, 21.48), 1, 0.5, False, 7)
        ids = [p["osm_building_id"] for p in plan["points"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(ids), plan["buildings_sampled"])
        self.assertTrue(20 < len(ids) < 60)

    def test_multi_faceted_building_covers_every_face_over_15_metres(self):
        footprint = [[0, 0], [26, 0], [26, 15], [18, 15], [18, 32], [0, 32]]
        building = BuildingPrism(id="osm_notched", footprint_latlon=[], footprint_local=footprint,
                                 centroid_local=[13, 16], facades=build_facades(footprint))
        plan = build_capture_plan([building], LocalProjection(41.98, 21.48), 1, cover_all_sides=True)
        planned = [(p["facade_index"], p["facade_span_index"]) for p in plan["points"]]
        self.assertCountEqual(planned, [(0, 0), (3, 0), (4, 0), (5, 0), (5, 1)])

    def test_straight_wall_vertices_do_not_trigger_multi_faceted_rule(self):
        footprint = [[0, 0], [10, 0], [26, 0], [26, 20], [0, 20], [0, 10]]
        building = BuildingPrism(id="osm_straight", footprint_latlon=[], footprint_local=footprint,
                                 centroid_local=[13, 10], facades=build_facades(footprint))
        plan = build_capture_plan([building], LocalProjection(41.98, 21.48), 1, cover_all_sides=True)
        # 4 distinct straight sides must each receive 1 camera (not 6 from collinear split vertices).
        self.assertEqual(len(plan["points"]), 4)
        self.assertEqual(len({p["facade_index"] for p in plan["points"]}), 4)

    def test_long_edges_receive_one_target_per_30_metre_span(self):
        projection = LocalProjection(41.98, 21.48)
        for length, expected in ((30.0, 1), (31.0, 2), (60.0, 2), (61.0, 3)):
            footprint = [[0, 0], [length, 0], [length, 8], [0, 8]]
            building = BuildingPrism(id="osm_wide", footprint_latlon=[], footprint_local=footprint,
                                     centroid_local=[length / 2, 4], facades=build_facades(footprint))
            plan = build_capture_plan([building], projection, 1, cover_all_sides=True)
            # First 4 cameras must cover all 4 distinct sides BEFORE extra spans on longer walls.
            first_four_sides = [p["facade_index"] for p in plan["points"][:4]]
            self.assertEqual(len(set(first_four_sides)), 4)
            front = [p for p in plan["points"] if p["facade_index"] == 0]
            self.assertEqual(len(front), expected)
            self.assertTrue(all(p["facade_width_m"] <= 30 for p in front))
            self.assertEqual([p["facade_span_index"] for p in front], list(range(expected)))
            self.assertEqual(len({(p["lat"], p["lon"]) for p in front}), expected)
            # Total: 1 per side (4) + (expected - 1) extra spans on each of the 2 long faces.
            self.assertEqual(len(plan["points"]), 4 + 2 * (expected - 1))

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
                _, plan = region_captures.configure_capture_plan(state, 1, cover_all_sides=True)
                self.assertEqual(plan["points"][0], dict(legacy, in_capture_limit=False))
                self.assertEqual(sum(p["in_capture_limit"] for p in plan["points"]), 8)
                self.assertEqual(len({p["idx"] for p in plan["points"]}), 9)
                _, reopened = region_captures.configure_capture_plan(state, 1, cover_all_sides=True)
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
            original = build_capture_plan([building], state.projection, 4)
            path.write_text(json.dumps(original), encoding="utf-8")
            state.meta["capture_plan_path"] = str(path)
            with patch.object(region_captures, "PLAN_ROOT", path.parent):
                _, expanded = region_captures.configure_capture_plan(state, 9)
                self.assertEqual(len(expanded["points"]), 9)
                self.assertEqual(len({(p["lat"], p["lon"]) for p in expanded["points"]}), 9)
                _, reduced = region_captures.configure_capture_plan(state, 2)
                self.assertEqual(sum(p["in_capture_limit"] for p in reduced["points"]), 2)
                # Uncaptured leftovers stay in the file but are not shown as cameras.
                shown = region_captures.load_plan_cameras(path, reduced, state.projection, [building])
                self.assertEqual(len(shown), 2)
                _, all_sides = region_captures.configure_capture_plan(state, 2, cover_all_sides=True)
                self.assertEqual(sum(p["in_capture_limit"] for p in all_sides["points"]), 4)
                region_captures.configure_capture_plan(state, 2, cover_all_sides=False)
                _, restored = region_captures.configure_capture_plan(state, 9)
                self.assertEqual([p["idx"] for p in restored["points"]], list(range(9)))
                self.assertEqual(sum(p["in_capture_limit"] for p in restored["points"]), 9)
                self.assertEqual(restored["points"][0]["lat"], original["points"][0]["lat"])
                _, dense = region_captures.configure_capture_plan(state, 20)
                self.assertEqual(sum(p["in_capture_limit"] for p in dense["points"]), 20)
                self.assertEqual(len({(p["lat"], p["lon"]) for p in dense["points"]}), 20)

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
        near, mid, far, distant = [frame_facade(d, 25, 20)["fov"] for d in (5, 12, 50, 200)]
        self.assertEqual(near, 129)
        self.assertGreater(near, mid)
        self.assertGreater(mid, far)
        self.assertGreater(far, distant)
        self.assertEqual(distant, 105)
        self.assertGreaterEqual(frame_facade(12, 25, 14.2)["fov"], 120)
        self.assertGreater(frame_facade(94, 25, 14.2)["fov"], 105)
        self.assertEqual(frame_facade(200, 25, 14.2)["fov"], 105)
        self.assertEqual(frame_facade(94, 25, 14.2)["pitch"], 10.0)
        self.assertGreater(frame_facade(12, 25, 14.2)["pitch"], 10.0)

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

    def test_capture_order_follows_the_random_order_option(self):
        def shoot(page, lat, lng, heading, pitch, fov, image, *args):
            Image.new("RGB", (24, 24), (160, 170, 190)).save(image)
            return "", "https://www.google.com/maps/@41.98,21.48,3a,90y,294h,97t/data=!3m7!1e1!3m5!1sactual!2e0!"

        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(streetview_capture, "sync_playwright", MagicMock()),
            patch.object(streetview_capture, "open_browser", return_value=(MagicMock(), MagicMock())),
            patch.object(streetview_capture, "shoot", side_effect=shoot),
        ):
            plan = Path(tmp) / "plan.json"
            plan.write_text(json.dumps({"points": [{"idx": i, "lat": 42, "lon": 21} for i in range(40)]}))
            orders = {}
            for shuffle in (True, False):
                folder = Path(tmp) / str(shuffle)
                streetview_capture.batch(str(plan), True, "24x24", 0, 0, 0, 0, str(folder), shuffle=shuffle)
                with (folder / "manifest.csv").open(newline="") as stream:
                    orders[shuffle] = [int(row["idx"]) for row in csv.DictReader(stream)]
        self.assertEqual(orders[False], list(range(40)))
        self.assertEqual(sorted(orders[True]), list(range(40)))
        self.assertNotEqual(orders[True], orders[False])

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

    def test_clear_plan_cameras_detaches_plan_and_allows_replan(self):
        state = WorkspaceState()
        state.projection = LocalProjection(41.98, 21.48)
        state.meta["region_bounds"] = {"south": 41.97, "west": 21.47, "north": 41.99, "east": 21.49}
        footprint = [[-6, -6], [6, -6], [6, 6], [-6, 6]]
        building = BuildingPrism(
            id="osm_replan", footprint_latlon=[], footprint_local=footprint,
            centroid_local=[0, 0], facades=build_facades(footprint),
        )
        state.buildings[building.id] = building
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan_root = root / "plans"
            captures_root = root / "captures"
            plan_root.mkdir()
            plan = build_capture_plan([building], state.projection, 2)
            plan["region_bounds"] = state.meta["region_bounds"]
            plan_path = plan_root / "skopje_region_old.json"
            plan_path.write_text(json.dumps(plan), encoding="utf-8")
            capture_dir = captures_root / plan_path.stem
            capture_dir.mkdir(parents=True)
            (capture_dir / "manifest.csv").write_text("idx,file,lat,lon\n", encoding="utf-8")
            with (
                patch.object(region_captures, "PLAN_ROOT", plan_root),
                patch.object(region_captures, "BASE_DIR", root),
            ):
                cams = region_captures.load_plan_cameras(plan_path, plan, state.projection, [building])
                region_captures.bind_capture_plan(state, plan_path, cams)
                self.assertGreater(len(state.cameras), 0)
                region_captures.clear_plan_cameras(state, delete_captures=False)
                self.assertEqual(state.cameras, {})
                self.assertNotIn("capture_plan_path", state.meta)
                self.assertIn("region_bounds", state.meta)
                self.assertTrue(plan_path.is_file())
                self.assertTrue(capture_dir.is_dir())
                self.assertEqual(state.buildings[building.id].observing_camera_ids, [])

                region_captures.bind_capture_plan(state, plan_path, cams)
                region_captures.clear_plan_cameras(state, delete_captures=True)
                self.assertEqual(state.cameras, {})
                self.assertFalse(plan_path.exists())
                self.assertFalse(capture_dir.exists())

    def test_google_street_view_only_rejects_user_submitted_panoramas(self):
        import io
        from backend.capture_metadata import is_google_street_view_url, non_google_street_view_reason
        from backend.manifest_loader import load_manifest

        official_urls = [
            "https://www.google.com/maps/@41.9831651,21.4774259,240a,78.8y,307.81h,102.9t/data=!3m7!1e1!3m5!1sHEdR6wPASVq_RGpZOsWC1A!2e0!6shttps:%2F%2Fstreetviewpixels-pa.googleapis.com%2Fv1%2Fthumbnail",
            "https://www.google.com/maps/@41.9830000,21.4770000,3a,75y,120h,95t/data=!3m6!1e1!3m4!1sabcDEF1234567890_-XYZ1!2e0!",
        ]
        for url in official_urls:
            self.assertTrue(is_google_street_view_url(url), url)
            self.assertIsNone(non_google_street_view_reason(url))

        ugc_urls = [
            # Real user-submitted Photo Sphere captured in Skopje (!2e10! + CIAB + lh3.googleusercontent.com)
            "https://www.google.com/maps/@41.9837494,21.4766674,3a,90y,134.81h,110.8t/data=!3m7!1e1!3m5!1sCIABIhCdzbW8_h7wz-ageS3wg9_M!2e10!6shttps:%2F%2Flh3.googleusercontent.com%2Fp%2Ffoo",
            # CAoS contributor ID even if !2e0! were spoofed
            "https://www.google.com/maps/@41.9837494,21.4766674,3a,90y,134.81h,110.8t/data=!3m7!1e1!3m5!1sCAoSLEFGMVFpcE5xWWh6!2e0!",
            # CIHM contributor ID
            "https://www.google.com/maps/@41.9837494,21.4766674,3a,90y,134.81h,110.8t/data=!3m7!1e1!3m5!1sCIHM0ogKEICAgIDq77mA!2e0!",
            # Missing !2e0! flag
            "https://www.google.com/maps/@41.9837494,21.4766674,3a,90y,134.81h,110.8t/data=!3m6!1e1!3m4!1sHEdR6wPASVq_RGpZOsWC1A!",
            # User content thumbnail host
            "https://www.google.com/maps/@41.9837494,21.4766674,3a,90y,134.81h,110.8t/data=!3m7!1e1!3m5!1sHEdR6wPASVq_RGpZOsWC1A!2e0!6shttps:%2F%2Flh5.googleusercontent.com%2Fp%2Fbar",
        ]
        for url in ugc_urls:
            self.assertFalse(is_google_street_view_url(url), url)
            self.assertIsNotNone(non_google_street_view_reason(url))

        # 1. shoot() rejects user-submitted URL immediately without writing an image.
        page = MagicMock()
        page.viewport_size = {"width": 160, "height": 90}
        page.url = ugc_urls[0]
        page.evaluate.return_value = False
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "ugc.jpg"
            with self.assertRaises(streetview_capture.NonGoogleStreetViewError):
                streetview_capture.shoot(page, 41.98, 21.47, 134, 10, 100, out, False, 0)
            self.assertFalse(out.exists())
            page.screenshot.assert_not_called()

            # 2. shoot() also rejects when live DOM shows /maps/contrib/ attribution even on a !2e0! URL.
            page.url = official_urls[0]
            page.evaluate.return_value = True
            with self.assertRaises(streetview_capture.NonGoogleStreetViewError):
                streetview_capture.shoot(page, 41.98, 21.47, 134, 10, 100, out, False, 0)
            self.assertFalse(out.exists())

            # 3. batch() auto-nudges off a user Photo Sphere onto a nearby official Google Street View pano.
            plan = Path(tmp) / "plan.json"
            plan.write_text(json.dumps({"points": [{"idx": 0, "lat": 41.9837, "lon": 21.4766, "heading": 120, "pitch": 12, "fov": 100}]}))
            calls = []

            def fake_shoot(pg, lat, lng, heading, pitch, fov, image, *args):
                calls.append((round(lat, 5), round(lng, 5)))
                if len(calls) == 1:
                    raise streetview_capture.NonGoogleStreetViewError(ugc_urls[0], "user-submitted")
                buf = io.BytesIO()
                Image.new("RGB", (40, 24), (120, 140, 160)).save(buf, "JPEG")
                image.write_bytes(buf.getvalue())
                return "", official_urls[0]

            with (
                patch.object(streetview_capture, "sync_playwright", MagicMock()),
                patch.object(streetview_capture, "open_browser", return_value=(MagicMock(), MagicMock())),
                patch.object(streetview_capture, "shoot", side_effect=fake_shoot),
            ):
                streetview_capture.batch(str(plan), True, "40x24", 0, 0, 0, 0, tmp, aim=False)
            self.assertEqual(len(calls), 2)
            self.assertNotEqual(calls[0], calls[1])
            self.assertTrue((Path(tmp) / "0000.jpg").is_file())

            # 4. manifest_loader skips any !2e10! user-submitted row from a saved manifest.
            manifest = Path(tmp) / "manifest.csv"
            Image.new("RGB", (40, 24), (120, 140, 160)).save(Path(tmp) / "good.jpg")
            Image.new("RGB", (40, 24), (120, 140, 160)).save(Path(tmp) / "ugc.jpg")
            with manifest.open("w", newline="", encoding="utf-8") as stream:
                w = csv.writer(stream)
                w.writerow(["idx", "file", "lat", "lon", "is_street_view", "final_url"])
                w.writerow([0, "good.jpg", 41.9831, 21.4774, True, official_urls[0]])
                w.writerow([1, "ugc.jpg", 41.9837, 21.4766, True, ugc_urls[0]])
            cams, _, _ = load_manifest(tmp, str(manifest))
            self.assertEqual([c.filename for c in cams], ["good.jpg"])
