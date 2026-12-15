"""Synthetic recovery tests for the v2 multiscale view registration."""
from __future__ import annotations

import os
import unittest
from unittest import mock

import cv2
import numpy as np

from backend.facade_registration_v2 import register_views, warp_with_transform

H, W, PPM = 240, 400, 20.0


def _wall(seed=3):
    rng = np.random.default_rng(seed)
    img = cv2.GaussianBlur(rng.random((H, W, 3)).astype(np.float32), (0, 0), 3.0)
    img = (img - img.min()) / (img.max() - img.min()) * 140 + 60
    for _ in range(26):  # window-like rectangles with crisp edges
        x, y = int(rng.integers(10, W - 50)), int(rng.integers(10, H - 50))
        w, h = int(rng.integers(12, 40)), int(rng.integers(14, 50))
        img[y:y + h, x:x + w] = rng.integers(20, 235, 3)
    return np.clip(img, 0, 255).astype(np.uint8)


def _affine(dx=0.0, dy=0.0, scale=1.0, rot_deg=0.0):
    c, s = np.cos(np.radians(rot_deg)) * scale, np.sin(np.radians(rot_deg)) * scale
    cx, cy = W / 2.0, H / 2.0
    A = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
    C = np.array([[1, 0, cx], [0, 1, cy], [0, 0, 1.0]])
    return np.array([[1, 0, dx], [0, 1, dy], [0, 0, 1.0]]) @ C @ A @ np.linalg.inv(C)


def _view(base, G, gain=1.0):
    rgb = warp_with_transform(base, G, (H, W))
    w = warp_with_transform(np.ones((H, W), np.float32), G, (H, W))
    w = (w > 0.99).astype(np.float32)
    return np.clip(rgb.astype(np.float32) * gain, 0, 255).astype(np.uint8), w


def _residual(T, G):
    """Mean displacement (px) of interior points after view->aligned (T) of a view generated with G."""
    pts = np.array([[x, y, 1.0] for x in (80, 200, 320) for y in (60, 120, 180)]).T
    M = T @ G
    out = M @ pts
    out = out[:2] / out[2]
    return float(np.mean(np.linalg.norm(out - pts[:2], axis=0)))


class RegistrationTests(unittest.TestCase):
    @mock.patch.dict(os.environ, {"V2_REG_MODELS": "full"})
    def test_recovers_shift_scale_rotation(self):
        base = _wall()
        Gs = [np.eye(3), _affine(dx=37, dy=-12), _affine(dx=-6, dy=5, scale=1.015, rot_deg=0.8),
              _affine(dx=14, dy=9, scale=0.985, rot_deg=-0.6)]
        views = [_view(base, G, gain=g) for G, g in zip(Gs, (1.0, 0.8, 1.15, 0.9))]
        rgb = np.stack([v[0] for v in views])
        w = np.stack([v[1] for v in views])
        w[0] *= 1.5  # make view 0 the anchor
        out_rgb, out_w, Ts, info = register_views(rgb, w, W / PPM, H / PPM)
        self.assertEqual(info["anchor"], 0)
        self.assertTrue(np.allclose(Ts[0], np.eye(3)))
        for i in (1, 2, 3):
            before = _residual(np.eye(3), Gs[i])
            after = _residual(Ts[i], Gs[i])
            self.assertLess(after, 1.5, f"view {i}: {before:.1f} px -> {after:.2f} px")
            self.assertLess(after, 0.35 * before)
            self.assertFalse(info["views"][i]["rejected"])
            self.assertGreater(info["views"][i]["quality"], 0.3)
        # the transform applies to other maps identically
        again = warp_with_transform(rgb[1], Ts[1], (H, W), cv2.INTER_CUBIC)
        self.assertTrue(np.array_equal(again, out_rgb[1]))

    def test_scale_mode_recovers_shift_and_scale(self):
        base = _wall()
        Gs = [np.eye(3), _affine(dx=30, dy=-9), _affine(dx=-8, dy=5, scale=1.015)]
        views = [_view(base, G) for G in Gs]
        rgb = np.stack([v[0] for v in views])
        w = np.stack([v[1] for v in views])
        w[0] *= 1.5
        _, _, Ts, _ = register_views(rgb, w, W / PPM, H / PPM)
        for i in (1, 2):
            self.assertLess(_residual(Ts[i], Gs[i]), 1.5)

    @mock.patch.dict(os.environ, {"V2_REG_REJECT": "hard"})
    def test_unrelated_view_hard_reject_needs_four_views(self):
        base = _wall()
        rng = np.random.default_rng(5)
        junk = cv2.GaussianBlur(rng.random((H, W)).astype(np.float32), (0, 0), 2.0)
        junk = np.repeat((junk * 255 / junk.max()).astype(np.uint8)[..., None], 3, axis=2)
        vs = [_view(base, G) for G in (np.eye(3), _affine(dx=12, dy=3), _affine(dx=-9, dy=6))]
        rgb = np.stack([v[0] for v in vs] + [junk])
        w = np.stack([vs[0][1] * 1.5, vs[1][1], vs[2][1], np.ones((H, W), np.float32)])
        _, out_w, _, info = register_views(rgb, w, W / PPM, H / PPM)
        self.assertTrue(info["views"][3]["rejected"])
        self.assertEqual(float(out_w[3].max()), 0.0)

    def test_unrelated_view_is_rejected_and_anchor_untouched(self):
        base = _wall()
        rng = np.random.default_rng(11)
        junk = cv2.GaussianBlur(rng.random((H, W, 3)).astype(np.float32), (0, 0), 2.0)
        junk = (junk * 255 / junk.max()).astype(np.uint8)
        a = _view(base, np.eye(3))
        b = _view(base, _affine(dx=20, dy=4))
        rgb = np.stack([a[0], b[0], junk])
        w = np.stack([a[1] * 1.5, b[1], np.ones((H, W), np.float32)])
        out_rgb, out_w, Ts, info = register_views(rgb, w, W / PPM, H / PPM)
        self.assertFalse(info["views"][2]["rejected"])  # conservative: only 3 views, never deleted
        self.assertLess(info["views"][2]["downweight"], 1.0)
        self.assertLess(float(out_w[2].max()), 1.0)
        self.assertFalse(info["views"][1]["rejected"])
        self.assertTrue(np.array_equal(out_rgb[info["anchor"]], rgb[info["anchor"]]))

    def test_already_aligned_views_stay_put_and_transforms_are_sane(self):
        base = _wall()
        v = _view(base, np.eye(3))
        rgb = np.stack([v[0], v[0], v[0]])
        w = np.stack([v[1] * 2, v[1], v[1] * 0.5])
        _, _, Ts, info = register_views(rgb, w, W / PPM, H / PPM)
        for T in Ts:
            self.assertLess(_residual(T, np.eye(3)), 0.3)
            self.assertGreater(np.linalg.det(T[:2, :2]), 0.85)

    def test_deterministic(self):
        base = _wall()
        views = [_view(base, G) for G in (np.eye(3), _affine(dx=25, dy=3), _affine(dx=-18, dy=8))]
        rgb = np.stack([v[0] for v in views])
        w = np.stack([v[1] for v in views])
        a = register_views(rgb, w, W / PPM, H / PPM)[2]
        b = register_views(rgb, w, W / PPM, H / PPM)[2]
        for x, y in zip(a, b):
            self.assertTrue(np.array_equal(x, y))

    def test_degenerate_inputs(self):
        rgb = np.zeros((1, 64, 64, 3), np.uint8)
        w = np.ones((1, 64, 64), np.float32)
        out = register_views(rgb, w, 3.0, 3.0)
        self.assertEqual(len(out[2]), 1)
        rgb2 = np.zeros((2, 64, 64, 3), np.uint8)
        w2 = np.stack([np.ones((64, 64), np.float32), np.zeros((64, 64), np.float32)])
        out = register_views(rgb2, w2, 3.0, 3.0)
        self.assertTrue(np.allclose(out[2][1], np.eye(3)))


if __name__ == "__main__":
    unittest.main()
