"""Regression checks for live construction and street lighting."""
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from backend.grammar.cancellation import latest_progress, monitor_preview, publish_blocks, report
from backend.grammar.studio import generate


class ConstructionTest(unittest.IsolatedAsyncioTestCase):
    async def test_updates_are_incremental_and_expire_with_preview(self):
        token = "1" * 32
        request = SimpleNamespace(headers={"x-preview-id": token}, is_disconnected=AsyncMock(return_value=False))
        block = SimpleNamespace(id="tower", height=12, footprint_local=[[0, 0], [1, 0], [1, 1]])
        stream = monitor_preview(request)
        await anext(stream)
        try:
            publish_blocks(1, [block], offset=(10, 4), prefix="a-")
            report("Fitting")
            first = latest_progress(token)
            self.assertEqual(first["groups"][0]["shapes"][0], ["a-tower", 12, [[10, 4], [11, 4], [11, 5]]])
            publish_blocks(1, [block], prefix="a-")
            second = latest_progress(token, first["revision"])
            self.assertEqual(len(second["groups"]), 1)
            self.assertEqual(second["groups"][0]["shapes"][0][2], block.footprint_local)
            self.assertFalse(latest_progress(token, second["revision"])["groups"])
            publish_blocks(2,[block],offset=(4,6),rotation=90)
            rotated=latest_progress(token,second["revision"])["groups"][0]["shapes"][0]
            self.assertEqual(rotated[2],[[4,6],[4,7],[3,7]])
            self.assertFalse(latest_progress("2" * 32))
        finally:
            await stream.aclose()
        self.assertFalse(latest_progress(token))


class LampTest(unittest.TestCase):
    def test_heads_align_with_poles_outside_roads_and_parking(self):
        tree, buildings, _ = generate("blue_metal_crown_tower", 9, 23, 15, 0, False, 4,
                                      single_access=True, parking_ratio=.25, street_detail=3, simplified=True)
        site = tree.params["site"]
        parts = list(zip(site["furniture"], site["parts"]))
        poles = {(x, y) for (x, y, *_), (tag, _) in parts if tag == "lamp"}
        heads = {(x, y) for (x, y, *_), (tag, _) in parts if tag == "lamp head"}
        self.assertTrue(heads)
        self.assertEqual(poles, heads)
        blocked = unary_union([Polygon(r[0], r[1:]) for key in ("road", "parking") for r in site[key]]
                              + [Polygon(b.footprint_local) for b in buildings])
        for point in heads:
            self.assertGreater(blocked.distance(Point(point)), .1)
