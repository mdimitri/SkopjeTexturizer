import unittest
from types import SimpleNamespace

import numpy as np

from backend.facade_estate import SCALE, SEARCH_HEIGHT, neighborhood, survey


class EstateTest(unittest.TestCase):
    def test_recover_above_default_height_and_reject_low_objects(self):
        rgb = np.full((SCALE * SEARCH_HEIGHT, 300, 3), 235, np.uint8)
        mask = np.zeros(rgb.shape[:2], bool)
        mask[104:] = True
        rgb[104:] = [183, 106, 82]
        for i in range(5):
            y = 104 + 50 * i
            rgb[y : y + 6] = [199, 199, 190]
            rgb[y + 13 : y + 35, 20:60] = [50, 60, 70]
        sample = (1, SimpleNamespace(id="view"), rgb, mask)
        result = survey([sample])
        self.assertEqual(result.rows, 5)
        self.assertEqual(result.height, 17.5)
        mask[:240] = False
        self.assertIsNone(survey([sample]))

    def test_never_infer_without_local_evidence(self):
        b = SimpleNamespace(
            id="a",
            tags={"building": "apartments"},
            levels=None,
            height=12,
            facades=[SimpleNamespace(length=27)] * 4,
        )
        self.assertIsNone(neighborhood(b, [b], lambda _: None))
