"""Triangulate wall features in an OSM facade's metric coordinate system."""

import cv2
import numpy as np


def _features(image, weight):
    mask = cv2.erode((weight > 0).astype(np.uint8), np.ones((7, 7), np.uint8))
    return cv2.SIFT_create(contrastThreshold=.015).detectAndCompute(
        cv2.cvtColor(image, cv2.COLOR_RGB2GRAY), mask)


def _matches(first, second):
    ka, da = first
    kb, db = second
    if min(len(ka), len(kb)) < 2:
        return np.empty((0, 4))
    matcher = cv2.BFMatcher()
    def pairs(a, b):
        return {m.queryIdx: m.trainIdx for m, n in matcher.knnMatch(a, b, k=2)
                if m.distance < .8*n.distance}

    reverse = pairs(db, da)
    points = [(*ka[i].pt, *kb[j].pt) for i, j in pairs(da, db).items() if reverse.get(j) == i]
    return np.unique(np.round(points, 1).reshape(-1, 4), axis=0)


def triangulate(points, a, b, shape, length):
    """Intersect paired rays. Images have already been rectified onto the zero plane."""
    rows, cols = shape
    first, second = points[:, :2], points[:, 2:]
    def slopes(camera, xy):
        u, v, distance = camera
        return (np.array([cols*u, rows*(1-v)]) - xy)/distance

    rate = slopes(a, first) - slopes(b, second)
    separation = second-first
    denom = np.sum(rate**2, axis=1)
    depth = np.sum(rate*separation, axis=1)/np.maximum(denom, 1e-8)
    miss = np.linalg.norm(rate*depth[:, None]-separation, axis=1)
    good = (np.sqrt(denom) >= .16*cols/length) & (miss <= .013*cols)
    good &= (depth > -6) & (depth < min(6, .35*min(a[2], b[2])))
    return np.column_stack((first[:, 0]/cols, first[:, 1]/rows, depth, miss))[good]


def plane_depth(points, minimum=6):
    """Estimate a dominant signed offset, rejecting isolated or single-storey matches."""
    if len(points) < minimum:
        return None
    depth = points[:, 2]
    # Consensus to initialize, then continuous robust location in metres.
    candidates = np.arange(-6, 6.01, .1)
    votes = np.maximum(0, 1-((depth[:, None]-candidates)/.55)**2).sum(0)
    z = candidates[votes.argmax()]
    for _ in range(5):
        weights = np.maximum(0, 1-((depth-z)/.6)**2)**2
        if weights.sum() < 1:
            return None
        z = np.average(depth, weights=weights)
    inliers = points[np.abs(depth-z) < .48]
    if (len(inliers) < max(minimum, .45*len(points)) or np.ptp(inliers[:, 1]) < .14
            or len(np.unique((inliers[:, :2]*32).astype(int), axis=0)) < minimum):
        return None
    return float(z), len(inliers)


def _camera(view, face, height):
    p = view.params
    d = np.array([p["x"], p["z"]])-face.p0
    return (d @ (np.array(face.p1)-face.p0)/face.length**2, p["y"]/height, d @ face.normal)


def measure_profile(face, sections, samples, anchor, height):
    """Find a well-supported camera pair, keeping all offsets in one reference frame."""
    ref = next((s for s in samples if s[1].id == anchor.id), None)
    if ref is None or len(samples) < 2:
        return None
    first = _features(*ref[2:])
    a = _camera(anchor, face, height)
    left, right, center = sections
    best = None
    for _, view, image, weight in samples:
        if view.id == anchor.id:
            continue
        b = _camera(view, face, height)
        if min(a[2], b[2]) < 5:
            continue
        matches = _matches(first, _features(image, weight))
        points = triangulate(matches, a, b, weight.shape, face.length)
        x = points[:, 0]
        front = plane_depth(points[((left.u0 < x) & (x < left.u1))
                                   | ((right.u0 < x) & (x < right.u1))], 10)
        if front is None:
            continue
        wing = plane_depth(points[(x < left.u0-.018) | (x > right.u1+.018)])
        core = plane_depth(points[(center.u0+.01 < x) & (x < center.u1-.01)], 5)
        if wing and not .3 < front[0]-wing[0] < 6:
            wing = None
        if not wing and not core:
            continue
        count = front[1] + sum(p[1] for p in (wing, core) if p)
        if best is None or count > best["inliers"]:
            best = dict(front=front[0], wing=wing[0] if wing else None,
                        center=core[0] if core else None, inliers=count, cameras=[anchor.id, view.id])
    return best
