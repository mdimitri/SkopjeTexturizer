"""Fit varying wall tones using only the training cameras."""

import cv2
import numpy as np

from .facade_metrics import masked_ssim
from .facade_registration import _smooth_residual


_CANDIDATES = ((2.0, 0.48), (4.0, 0.55), (7.0, 0.55), (10.0, 0.65), (15.0, 0.70))


def _blend_tone(base, color, support, sigma, strength):
    smoothed = _smooth_residual(color, support, sigma)
    nearby = cv2.GaussianBlur(support.astype(np.float32), (0, 0), sigma)
    trust = np.minimum(1, nearby * 1.8) * support
    return np.clip(base + (strength * trust)[..., None] * (smoothed - base), 0, 255)


def extend_wall_tones(base, support):
    """Borrow nearby wall tones across gaps, favoring samples on the same floor."""
    if not support.any() or support.all():
        return base
    mass = cv2.GaussianBlur(support.astype(np.float32), (0, 0), sigmaX=10, sigmaY=3)
    colors = cv2.GaussianBlur(base * support[..., None], (0, 0), sigmaX=10, sigmaY=3)
    nearby = colors / np.maximum(mass[..., None], 1e-6)
    strength = (~support) * np.minimum(1, mass * 3.0) * 0.6
    return base + strength[..., None] * np.clip(nearby - base, -42, 42)


def fit_wall_tones(base, colors, weights, consensus):
    """Choose tone scale and strength on training-camera splits before baking."""
    support = np.any(weights > 0, axis=0)
    if not support.any():
        return base
    # A conservative medium scale adds broad color variation for a single source.
    # Narrow variations need another camera to verify their structure.
    if len(colors) == 1:
        return _blend_tone(base, consensus, support, 7.0, 0.42)

    scores = np.zeros(len(_CANDIDATES) + 1)
    windows = 0
    for held in range(min(3, len(colors))):
        train = np.arange(len(colors)) != held
        reliability = np.sqrt(weights[train])
        total = reliability.sum(axis=0)
        mask = total > 1e-8
        overlap = mask & (weights[held] > 0)
        if overlap.sum() < 80:
            continue
        color = np.einsum("vhwi,vhw->hwi", colors[train], reliability)
        color /= np.maximum(total[..., None], 1e-8)
        # Build every candidate from the inner training views, including the reference tone.
        neutral = _smooth_residual(color, mask, 18)
        prior = _blend_tone(neutral, color, mask, 8, 0.22)
        proposed = [_blend_tone(prior, color, mask, sigma, amount) for sigma, amount in _CANDIDATES]
        quality, count = masked_ssim(colors[held], [prior, *proposed], overlap)
        scores += quality
        windows += count
    if windows < 160:
        return _blend_tone(base, consensus, support, 9.0, 0.30)
    best = int(scores[1:].argmax())
    if (scores[best + 1] - scores[0]) / windows < 0.0015:
        return base
    sigma, strength = _CANDIDATES[best]
    return _blend_tone(base, consensus, support, sigma, strength)
