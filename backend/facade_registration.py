"""Conservative registration of projected facade photos."""

import cv2
import numpy as np


def _texture(rgb):
    gray = cv2.cvtColor(rgb.astype(np.float32), cv2.COLOR_RGB2GRAY)
    return gray - cv2.GaussianBlur(gray, (0, 0), 2)


def _correlation(first, second, valid):
    a, b = first[valid], second[valid]
    a, b = a - a.mean(), b - b.mean()
    return float((a @ b) / max(float(np.linalg.norm(a) * np.linalg.norm(b)), 1.0))


def _feature_warp(anchor, image, anchor_mask, mask, features):
    """Estimate a small similarity correction from reciprocally matched features."""
    def keypoints(rgb, valid):
        gray = cv2.cvtColor(rgb.round().astype(np.uint8), cv2.COLOR_RGB2GRAY)
        interior = cv2.erode(valid.astype(np.uint8), np.ones((5, 5), dtype=np.uint8))
        return features.detectAndCompute(gray, interior)

    ref_points, ref = keypoints(anchor, anchor_mask)
    points, query = keypoints(image, mask)
    if ref is None or query is None or min(len(ref), len(query)) < 8:
        return None
    matcher = cv2.BFMatcher()

    def ratio_matches(first, second):
        return {near.queryIdx: near.trainIdx for near, other in matcher.knnMatch(first, second, k=2)
                if near.distance < 0.75 * other.distance}

    forward, reverse = ratio_matches(query, ref), ratio_matches(ref, query)
    good = [(i, j) for i, j in forward.items() if reverse.get(j) == i]
    if len(good) < 7:
        return None
    src, dst = (np.array([point[index].pt for index in indices], dtype=np.float32)
                for point, indices in ((points, [i for i, _ in good]), (ref_points, [j for _, j in good])))
    matrix, accepted = cv2.estimateAffinePartial2D(src, dst, ransacReprojThreshold=2.0, maxIters=300)
    if matrix is None or accepted is None or not np.isfinite(matrix).all():
        return None
    inliers = accepted.ravel() > 0
    minimum_extent = np.array([anchor.shape[1], anchor.shape[0]]) * 0.18
    if inliers.sum() < max(6, len(good) * 0.65) or np.any(np.ptp(src[inliers], axis=0) < minimum_extent):
        return None
    scale = np.linalg.norm(matrix[:, 0])
    angle = abs(np.degrees(np.arctan2(matrix[1, 0], matrix[0, 0])))
    midpoint = np.array([anchor.shape[1] / 2, anchor.shape[0] / 2])
    drift = np.abs(matrix[:, :2] @ midpoint + matrix[:, 2] - midpoint)
    return matrix if 0.88 <= scale <= 1.12 and angle <= 8 and np.all(drift <= midpoint * 0.25) else None


def harmonize_samples(colors, weights):
    """Align the training views to their most reliable view using overlap only."""
    colors = colors.astype(np.float32)
    weights = weights.copy()
    lead = int(weights.sum(axis=(1, 2)).argmax())
    anchor = colors[lead].copy()
    anchor_tex = _texture(anchor)
    anchor_valid = weights[lead] > 0
    height, width = anchor_valid.shape
    window = cv2.createHanningWindow((width, height), cv2.CV_32F)
    features = None
    for index in range(len(colors)):
        if index == lead:
            continue
        image, weight = colors[index], weights[index]
        shared = anchor_valid & (weight > 0)
        if shared.sum() < max(100, 0.06 * shared.size):
            continue
        texture = _texture(image)
        interior = cv2.erode(shared.astype(np.uint8), np.ones((5, 5), dtype=np.uint8)).astype(bool)
        if interior.sum() < 80:
            continue
        (dx, dy), response = cv2.phaseCorrelate(anchor_tex * interior, texture * interior, window)
        accepted = False
        if response > 0.14 and abs(dx) <= width * 0.07 and abs(dy) <= height * 0.07:
            matrix = np.array([[1, 0, -dx], [0, 1, -dy]], dtype=np.float32)
            moved_texture = cv2.warpAffine(texture, matrix, (width, height))
            moved_weight = cv2.warpAffine(weight, matrix, (width, height), flags=cv2.INTER_NEAREST)
            common = interior & (moved_weight > 0)
            if common.sum() >= 0.85 * interior.sum():
                score = _correlation(anchor_tex, moved_texture, common)
                previous = _correlation(anchor_tex, texture, common)
                if score > max(0.38, previous + 0.08):
                    image = cv2.warpAffine(image, matrix, (width, height))
                    weight = moved_weight
                    accepted = True
        if not accepted and interior.sum() >= 210 and min(height, width) >= 60:
            if features is None:
                features = cv2.SIFT_create(nfeatures=160, contrastThreshold=0.018)
            matrix = _feature_warp(anchor, image, anchor_valid, weight > 0, features)
            if matrix is not None:
                moved_texture = cv2.warpAffine(texture, matrix, (width, height))
                moved_weight = cv2.warpAffine(weight, matrix, (width, height), flags=cv2.INTER_NEAREST)
                common = interior & (moved_weight > 0)
                if common.sum() >= 0.85 * interior.sum() and (
                    _correlation(anchor_tex, moved_texture, common)
                    > max(0.48, _correlation(anchor_tex, texture, common) + 0.12)
                ):
                    image = cv2.warpAffine(image, matrix, (width, height))
                    weight = moved_weight
        overlap = anchor_valid & (weight > 0)
        # Coarse exposure correction only when most overlapping pixels support it.
        residual = anchor[overlap] - image[overlap]
        bias = np.median(residual, axis=0)
        spread = np.median(np.abs(residual - bias), axis=0)
        if overlap.sum() >= 100 and float(spread.mean()) < 23:
            image = np.clip(image + np.clip(bias, -18, 18) * 0.6, 0, 255)
        colors[index], weights[index] = image, weight
    return colors, weights


def _smooth_residual(residual, support, sigma):
    smoothed = cv2.GaussianBlur(residual * support[..., None], (0, 0), sigma)
    mass = cv2.GaussianBlur(support.astype(np.float32), (0, 0), sigma)
    return smoothed / np.maximum(mass[..., None], 1e-8)


def tune_camera_weights(colors, weights):
    """Temper camera weights only when it predicts unused training views better."""
    if len(colors) < 3:
        return weights
    valid = weights > 0
    scale = max(float(weights.max()), 1e-8)
    alternatives = (1.0, 0.65, 0.35)
    errors = np.zeros(len(alternatives))
    samples = 0
    for held in range(len(colors)):
        train = np.arange(len(colors)) != held
        covered = valid[held] & np.any(valid[train], axis=0)
        if covered.sum() < 60:
            continue
        pixels = colors[train][:, covered]
        weight = weights[train][:, covered] / scale
        target = colors[held][covered]
        # A weak prior keeps the distance weighting when the scores are close.
        for i, exponent in enumerate(alternatives):
            trust = weight**exponent
            consensus = (pixels * trust[..., None]).sum(axis=0) / np.maximum(trust.sum(axis=0)[:, None], 1e-8)
            errors[i] += np.sum((consensus - target)**2) + (1 - exponent) * covered.sum() * 18
        samples += covered.sum()
    if samples >= 300:
        return (weights / scale)**alternatives[int(np.argmin(errors))]
    return weights


def _fit_residual_strength(colors, weights, sigma):
    """Choose photo blend strength by predicting each training view from its peers."""
    weight_sum = weights.sum(axis=0)
    weighted_rgb = colors * weights[..., None]
    rgb_sum = weighted_rgb.sum(axis=0)
    numerator = denominator = 0.0
    for image, weight, weighted in zip(colors, weights, weighted_rgb):
        support = weight_sum - weight
        valid = support > 1e-6
        overlap = valid & (weight > 0)
        if overlap.sum() < 60:
            continue
        pixels = rgb_sum - weighted
        average = pixels.sum(axis=(0, 1)) / max(float(support.sum()), 1e-8)
        projection = pixels / np.maximum(support[..., None], 1e-8)
        residual = _smooth_residual(projection - average, valid, sigma)[overlap]
        reliability = np.minimum(support[overlap], weight[overlap])
        numerator += float(((residual * (image[overlap] - average)).sum(axis=-1) * reliability).sum())
        denominator += float(((residual**2).sum(axis=-1) * reliability).sum() + 180 * reliability.sum())
    strength = float(np.clip(numerator / max(denominator, 1e-8), 0, 0.8))
    return 2 * strength * numerator - strength**2 * denominator, strength


def photo_assist(base, colors, weights, consensus):
    """Add low-frequency photo detail where independent views corroborate it."""
    valid = weights > 0
    scale = np.maximum(weights.max(axis=0), 1e-8)
    comparable = valid & (weights >= 0.18 * scale[None])
    total = weights.sum(axis=0)
    disagreement = np.einsum("vhwi,vhw->hwi", (colors - consensus)**2, weights)
    disagreement = disagreement.mean(axis=-1) / np.maximum(total, 1e-8)
    evidence = (comparable.sum(axis=0) >= 2).astype(np.float32)
    evidence *= 1 / (1 + disagreement / 420)
    # A single clear view can still supply broad color changes. Blur before
    # borrowing them so a slightly shifted window does not leave a second edge.
    seen = valid.any(axis=0)
    sigma = float(np.clip(min(base.shape[:2]) * 0.10, 4, 14))
    nearby = cv2.GaussianBlur(seen.astype(np.float32), (0, 0), sigma)
    field = _smooth_residual(consensus, seen, sigma)
    soft_blend = 0.22 * np.minimum(1, nearby * 1.65) * seen
    base = base.astype(np.float32) + soft_blend[..., None] * (field - base)
    if not evidence.any():
        return base
    trial_scales = [max(1.2, min(base.shape[:2]) * fraction) for fraction in (0.025, 0.055, 0.11)]
    _, strength, sigma = max((*_fit_residual_strength(colors, weights, sigma), sigma) for sigma in trial_scales)
    residual = _smooth_residual(consensus - base, evidence, sigma) if strength else 0
    return np.clip(base.astype(np.float32) + strength * evidence[..., None] * residual, 0, 255)
