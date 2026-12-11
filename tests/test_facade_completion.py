import unittest

import numpy as np

from backend.calibration import valid_storey_height
from backend.facade_completion import complete_facades
from backend.facade_registration import photo_assist, tune_camera_weights
from backend.models import BuildingPrism, FacadeElementPlacement, FacadeInfo, FacadePiece


class FacadeCompletionTest(unittest.TestCase):
    def test_repeats_an_observed_window_in_hidden_bays_and_preserves_visible_blanks(self):
        bands = [
            FacadePiece(u0=0, u1=1, v0=i / 3, v1=(i + 1) / 3, color_rgb=[170, 170, 168])
            for i in range(3)
        ]
        wall = FacadeInfo(index=0, p0=[0, 0], p1=[9, 0], length=9, normal=[0, 1], pieces=bands)
        observed = FacadeElementPlacement(
            id="known", model_id="window", category="Window", family="window", facade_index=0,
            u=0.16, v=0.16, width=1.6, height=1.35, source="fitted", color_rgb=[54, 74, 91],
            source_camera_ids=["capture-1"],
        )
        building = BuildingPrism(id="block", footprint_latlon=[], footprint_local=[], centroid_local=[0, 0],
                                 height=9, tags={"building": "apartments"}, facades=[wall],
                                 facade_elements=[observed])
        known = np.zeros((90, 90), dtype=bool)
        known[60:90] = True
        complete_facades(building, {0: known}, {0: np.full((90, 90, 3), 170, dtype=np.uint8)})
        inferred = [item for item in building.facade_elements if item.source == "inferred"]
        self.assertEqual(len(inferred), 6)
        self.assertTrue(all(item.v > 1 / 3 for item in inferred))
        self.assertEqual(inferred[0].source_camera_ids, ["capture-1"])
        self.assertEqual(inferred[0].width, observed.width)
        self.assertEqual(building.facade_completion.observed_blank, 2)

    def test_storey_height_rejects_a_low_false_roofline(self):
        building = BuildingPrism(id="tower", footprint_latlon=[], footprint_local=[], centroid_local=[0, 0],
                                 levels=10, osm_height=34)
        self.assertFalse(valid_storey_height(building, 8.95))
        self.assertTrue(valid_storey_height(building, 34))

    def test_weight_tuning_retains_the_order_of_camera_reliability(self):
        colors = np.array([np.full((20, 20, 3), c, dtype=np.float32) for c in (240, 110, 110)])
        weights = np.array([np.full((20, 20), mass, dtype=np.float32) for mass in (8, 2, 1)])
        tuned = tune_camera_weights(colors, weights)
        self.assertGreater(tuned[0, 0, 0], tuned[1, 0, 0])
        self.assertGreater(tuned[1, 0, 0], tuned[2, 0, 0])
        self.assertLess(tuned[0, 0, 0] / tuned[2, 0, 0], 8)

    def test_atlas_uses_single_view_to_restore_color_only_inside_its_support(self):
        base = np.full((48, 48, 3), 140, dtype=np.uint8)
        colors = np.full((1, 48, 48, 3), 180, dtype=np.float32)
        weights = np.zeros((1, 48, 48), dtype=np.float32)
        weights[:, :, :24] = 1
        atlas = photo_assist(base, colors, weights, colors[0])
        self.assertGreater(float(atlas[24, 12, 0]), 140)
        self.assertTrue(np.all(atlas[:, 24:] == base[:, 24:]))
