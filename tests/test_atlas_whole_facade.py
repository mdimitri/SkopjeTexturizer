import unittest

from backend.facade_atlas.rebuild import decide


class GeometryContest(unittest.TestCase):
    def setUp(self):
        self.ref = dict(loss=30., iou=.49, missing=.2, shape=.60, depthError=26.,
                        openingError=29., balconyError=40., roofError=18., skylineError=12.)

    def test_allowed_trade_has_independent_support(self):
        b = dict(self.ref, loss=30.6, iou=.48, depthError=20., balconyError=35.)
        self.assertEqual(decide(self.ref,b)[2], "trade")

    def test_no_reward_for_colour_alone(self):
        self.assertFalse(decide(self.ref, dict(self.ref, loss=15.))[0])

    def test_reject_weak_trade(self):
        self.assertFalse(decide(self.ref, dict(self.ref, openingError=23., loss=30.1))[0])

    def test_reject_disappearing_evidence_and_skyline_damage(self):
        for change in (dict(depthError=None), dict(missing=5.), dict(skylineError=16.),
                       dict(iou=.39), dict(shape=.42), dict(loss=float("nan"))):
            with self.subTest(change=change):
                b=dict(self.ref, balconyError=12., openingError=10.)
                b.update(change)
                self.assertFalse(decide(self.ref,b)[0])
