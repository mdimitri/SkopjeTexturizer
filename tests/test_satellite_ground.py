import unittest
from types import SimpleNamespace

from backend import satellite_ground as ground
from backend import satellite_tiles as tiles
from backend.geometry import LocalProjection


def building(*points):
    return SimpleNamespace(footprint_local=list(points), osm_footprint_local=[], fitted_footprint_local=[])


@unittest.skipUnless((tiles.TILES_DIR / "index.json").exists(), "satellite tiles are not installed")
class SatelliteGroundTest(unittest.TestCase):
    proj = LocalProjection(41.9856, 21.4787)

    def test_covers_500_m_past_every_building_at_full_detail(self):
        extent = ground.ground_extent([building([-50, -60], [10, 5]), building([40, 70])], None, self.proj)
        self.assertEqual(extent, (-550, -560, 540, 570))
        plan = ground.plan_ground(extent, self.proj)
        self.assertEqual((plan["level"], plan["clipped"]), (0, False))
        for got, want in ((plan["min_x"], -550), (plan["max_x"], 540), (plan["row_z"][-1], -560), (plan["row_z"][0], 570)):
            self.assertAlmostEqual(got, want, delta=0.3)
        self.assertLessEqual(plan["min_x"], -550)
        self.assertGreaterEqual(plan["row_z"][0], 570)

    def test_pixels_land_on_their_local_position(self):
        plan = ground.plan_ground((-900, -900, 900, 900), self.proj)
        x0, y0 = map(int, plan["url"].split("/")[-1].split("_")[:2])
        lat, lon = self.proj.to_latlon(321.0, -654.0)
        px, py = tiles.latlon_to_px(lat, lon, plan["level"])
        x = plan["min_x"] + (px - x0) / plan["size_px"][0] * (plan["max_x"] - plan["min_x"])
        row = (py - y0) / plan["size_px"][1] * ground.MESH_ROWS
        i = int(row)
        z = plan["row_z"][i] + (row - i) * (plan["row_z"][i + 1] - plan["row_z"][i])
        self.assertAlmostEqual(x, 321.0, delta=0.01)
        self.assertAlmostEqual(z, -654.0, delta=0.01)

    def test_large_area_uses_a_coarser_level_and_the_gpu_limit(self):
        self.assertEqual(ground.plan_ground((-1500, -1500, 1500, 1500), self.proj)["level"], 1)
        self.assertLessEqual(max(ground.plan_ground((-600, -600, 600, 600), self.proj, 4096)["size_px"]), 4096)

    def test_mosaic_edge_is_clipped_and_outside_is_empty(self):
        edge = LocalProjection(42.033, 21.3565)
        plan = ground.plan_ground((-600, -600, 600, 600), edge)
        self.assertTrue(plan["clipped"])
        self.assertGreater(plan["min_x"], -100)
        self.assertIsNone(ground.plan_ground((-600, -600, 600, 600), LocalProjection(43.0, 22.0)))

    def test_no_buildings_and_no_area_gives_no_ground(self):
        self.assertIsNone(ground.ground_extent([], None, self.proj))


if __name__ == "__main__":
    unittest.main()
