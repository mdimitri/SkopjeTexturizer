import tempfile
import math
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import HTTPException

from backend import region_boxes as areas
from backend.models import RegionBoundsRequest


class RegionShapeTest(unittest.IsolatedAsyncioTestCase):
    box = dict(south=42, west=21, north=42.01, east=21.01)
    triangle = [[42,21],[42.01,21],[42,21.01]]

    async def test_saved_rotation_and_legacy_rectangle(self):
        points = [[42,21.005],[42.005,21.01],[42.01,21.005],[42.005,21]]
        bounds = dict(self.box, polygon=points, shape="rectangle")
        with tempfile.TemporaryDirectory() as tmp, patch.object(areas, "REGION_WORK_DIR", Path(tmp)):
            await areas.save_region_box(areas.SaveRegionBoxRequest(name="angled", bounds=bounds))
            saved = (await areas.list_saved_region_boxes())["regions"][0]["bounds"]
            self.assertEqual(saved, bounds)
            self.assertFalse(areas.same_region(saved, self.box))
            self.assertTrue(areas.same_region(saved, dict(bounds, polygon=points[::-1])))
        self.assertEqual(areas._validate_bounds(RegionBoundsRequest(**self.box)), self.box)

    def test_selection_retains_intersecting_buildings_only(self):
        def square(d):
            a, b = 42+d, 21+d
            return SimpleNamespace(footprint_latlon=[[a,b],[a+.001,b],[a+.001,b+.001],[a,b+.001]])
        blocks = [square(.002), square(.0048), square(.007)]
        selected = dict(self.box, polygon=self.triangle)
        self.assertEqual(areas.select_buildings(blocks,selected),blocks[:2])
        self.assertFalse(areas.same_region(selected,dict(self.box,polygon=[[42,21],[42.01,21.01],[42,21.01]])))

    def test_invalid_edges_and_mismatched_bounds(self):
        for points in ([[42,21],[42.01,21.01],[42,21.01],[42.01,21]],
                       [[42,21],[42.01,21],[42,21.02]]):
            with self.assertRaises(HTTPException):
                areas._validate_bounds(RegionBoundsRequest(**self.box, polygon=points))

    def test_large_region_limit_and_override(self):
        latitude, longitude = 42.0, 21.43

        def square(size_m, allow_large_area=False):
            half_lat = size_m / 111320 / 2
            half_lon = size_m / (111320 * math.cos(math.radians(latitude))) / 2
            return RegionBoundsRequest(
                south=latitude-half_lat, north=latitude+half_lat,
                west=longitude-half_lon, east=longitude+half_lon,
                allow_large_area=allow_large_area,
            )

        # A 1.9 km square exceeds the old 2 km² cap, but neither side exceeds 2 km.
        self.assertNotIn("allow_large_area", areas._validate_bounds(square(1900)))
        with self.assertRaises(HTTPException):
            areas._validate_bounds(square(2100))
        self.assertTrue(areas._validate_bounds(square(2100, True))["allow_large_area"])
        refresh_request = RegionBoundsRequest(**self.box, refresh_osm=True)
        self.assertNotIn("refresh_osm", areas._validate_bounds(refresh_request))

    def test_large_region_keeps_every_downloaded_building(self):
        buildings = [
            SimpleNamespace(
                id=f"b{i}", centroid_local=[float(i % 100), float(i // 100)],
                footprint_local=[[i % 100, i // 100], [i % 100 + 1, i // 100],
                                 [i % 100 + 1, i // 100 + 1], [i % 100, i // 100 + 1]],
            )
            for i in range(6000)
        ]
        bounds = {"south": 41.95, "north": 42.05, "west": 21.35, "east": 21.51}
        self.assertEqual(areas.select_buildings(buildings, bounds), buildings)
