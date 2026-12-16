"""Evidence-gated residential layouts in rectified wall coordinates."""

import cv2
import numpy as np

from .facade_towers import _mirror, _register_profile, _supported_fraction
from .models import FacadeElementPlacement, FacadePiece, FacadeReliefSection

FRAME = (205, 200, 187)
GLASS = (73, 83, 87)


def color(value):
    return np.clip(np.round(value), 0, 255).astype(int).tolist()


def enhance_detection_gray(gray: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """Normalize luminance for edge/rhythm detection on hazy or distant low-pixel facades.

    - Crisp close-up views (p92 - p8 >= 90) and genuinely blank flat walls (span <= 24)
      are returned unchanged so close-up behavior and flat-wall false-positive rejection stay intact.
    - Distant/hazy views (24 < span < 90) receive gentle blur-aware unsharp masking and
      bounded robust contrast restoration without altering RGB wall/opening colors.
    """
    g = np.asarray(gray, dtype=np.float32)
    valid = np.asarray(mask, dtype=bool)
    if int(valid.sum()) < 24:
        return g
    vals = g[valid]
    lo, med, hi = np.percentile(vals, [8, 50, 92])
    span = float(hi - lo)
    if span >= 90.0 or span <= 24.0:
        return g

    ramp = float(np.clip((span - 24.0) / 10.0, 0.0, 1.0))
    out = g.copy()

    # Detect upsampling/distance softness: low fine-vs-coarse gradient ratio triggers gentle unsharp.
    if g.shape[0] >= 7 and g.shape[1] >= 7:
        v_fine = valid[:, 2:] & valid[:, :-2]
        v_coarse = valid[:, 6:] & valid[:, :-6]
        if int(v_fine.sum()) >= 16 and int(v_coarse.sum()) >= 16:
            fine_e = float(np.mean(np.abs(g[:, 2:] - g[:, :-2])[v_fine]))
            coarse_e = float(np.mean(np.abs(g[:, 6:] - g[:, :-6])[v_coarse]))
            sharp_ratio = fine_e / max(coarse_e, 1e-4)
            if sharp_ratio < 0.72:
                amount = float(np.clip(0.60 * (0.72 - sharp_ratio) / 0.72, 0.0, 0.45)) * ramp
                blurred = cv2.GaussianBlur(out, (0, 0), 1.4)
                out = out + amount * (out - blurred)

    gain = 1.0 + ramp * (min(1.85, 90.0 / max(span, 1.0)) - 1.0)
    out = np.clip(med + (out - med) * gain, 0.0, 255.0)
    return out.astype(np.float32)


class Wall:
    def __init__(self, building, face, levels, sample):
        _, self.view, rgb, weights = sample
        self.face, self.height, self.levels = face, building.height, levels
        self.building_id = building.id
        self.rgb = rgb.astype(np.float32)
        self.mask = weights > 0
        raw_gray = cv2.cvtColor(self.rgb, cv2.COLOR_RGB2GRAY)
        self.gray = enhance_detection_gray(raw_gray, self.mask)
        self.h, self.w = self.mask.shape
        self.pitch = self.h / levels
        self.details = []
        self.four_way_symmetry = False
        self.counts = [0, 0]

    def surface(self, base, edges, strips, cap=None):
        f = self.face
        f.main_color_rgb = color(base)
        f.floor_edges_v = sorted({0.0, 1.0, *(1 - y / self.h for y in edges if 0 < y < self.h)})
        f.pieces, f.relief_sections = [], []
        for left, right, shade, depth in strips:
            bounds = {"u0": left / self.w, "u1": right / self.w, "offset_m": depth}
            if depth:
                f.relief_sections.append(
                    FacadeReliefSection(**bounds, v0=0, v1=1, source_camera_ids=[self.view.id])
                )
            for top, bottom, paint in (
                [(0, cap[0], cap[1]), (cap[0], self.h, shade)] if cap else [(0, self.h, shade)]
            ):
                region = self.mask[round(top) : round(bottom), round(left) : round(right)]
                f.pieces.append(
                    FacadePiece(
                        **bounds,
                        v0=1 - bottom / self.h,
                        v1=1 - top / self.h,
                        color_rgb=color(paint),
                        coverage=region.mean() if region.size else 0,
                    )
                )

    def box(self, x, y, width, height, shade, depth, kind="Trim", observed=False):
        a, b = max(0, x - width / 2), min(self.w, x + width / 2)
        c, d = max(0, y - height / 2), min(self.h, y + height / 2)
        if b - a < 0.5 or d - c < 0.5:
            return
        f = self.face
        u = (a + b) / (2 * self.w)
        offset = next((s.offset_m for s in f.relief_sections if s.u0 <= u < s.u1), 0.0)
        family = {"Window": "window", "Door": "door", "Balcony": "projection"}.get(kind, "trim")
        self.details.append(
            FacadeElementPlacement(
                id=f"{self.building_id}-grid-{f.index}-{len(self.details)}",
                facade_index=f.index,
                u=u,
                v=1 - (c + d) / (2 * self.h),
                width=(b - a) * f.length / self.w,
                height=(d - c) * self.height / self.h,
                surface_offset_m=offset,
                depth=depth,
                category=kind,
                family=family,
                model_id="grid-" + kind,
                rectangular=True,
                color_rgb=color(shade),
                source_camera_ids=[self.view.id],
                source="fitted" if observed else "inferred",
                fit_confidence=0.75 if observed else 0.25,
            )
        )

    def opening(self, x, y, width, height, kind="Window", *, inferred=False, panes=None):
        roi = np.s_[
            max(0, round(y - height * 0.45)) : round(y + height * 0.45),
            max(0, round(x - width * 0.45)) : round(x + width * 0.45),
        ]
        mask = self.mask[roi]
        observed = (
            not inferred and mask.size > 0 and mask.mean() > 0.38 and np.std(self.gray[roi][mask]) >= 12
        )
        self.counts[int(not observed)] += 1
        # Keep a reflection or a shutter local to its own opening.
        shade = np.array(GLASS) + (round(x * 7 + y * 13) % 35 - 17)
        if observed:
            shade = np.percentile(self.rgb[roi][mask], 32, axis=0)
        balcony = kind == "Balcony"
        self.box(x, y, width, height, FRAME, 0.05, kind, observed)
        self.box(x, y, width * 0.91, height * 0.9, shade, 0.075)
        count = panes or (2 if width > 0.37 * self.pitch else 1)
        for i in range(1, count):
            self.box(x + width * (i / count - 0.5), y, width * 0.036, height * 0.92, FRAME, 0.095)
        if balcony:
            for side in (-1, 1):
                self.box(x + side * width * 0.48, y, width * 0.055, height, FRAME, 0.33)
            self.box(x, y + height * 0.31, width, height * 0.28, 0.55 * np.array(FRAME) + 0.45 * shade, 0.39)
            self.box(x, y + 0.1 * height, width, height * 0.025, shade * 0.65, 0.43)
            for dy in (0.17, 0.48):
                self.box(x, y + dy * height, width * 1.04, height * 0.055, FRAME, 0.44)
        elif kind == "Window":
            self.box(x, y - height * 0.48, width * 1.08, height * 0.09, FRAME, 0.14)
            if observed:
                # Snap a partially lowered shutter to the window frame.
                patch = self.gray[roi]
                split = patch.shape[0] // 2
                top, bottom = patch[:split][mask[:split]], patch[split:][mask[split:]]
                if top.size and bottom.size and np.median(top) > max(130, np.median(bottom) + 32):
                    self.box(
                        x,
                        y - height * 0.24,
                        width * 0.92,
                        height * 0.42,
                        np.median(self.rgb[roi][:split][mask[:split]], axis=0),
                        0.11,
                    )

    def result(self):
        return self.details, *self.counts


def brick_front(w):
    red = (w.rgb[:, :, 0] - w.rgb[:, :, 1] > 27) & w.mask
    if red.sum() < 0.24 * w.mask.sum():
        return False
    # Look for a continuous neutral pier bounded by brick on both sides.
    neutral = w.mask & ~red & (w.gray > 150)
    runs = np.flatnonzero(np.diff(np.r_[False, red.mean(0) < 0.06, False])).reshape(-1, 2)
    bands = [
        (a, b)
        for a, b in runs
        if 0.17 * w.w < a < w.w / 2 < b < 0.83 * w.w and b - a > w.w * 0.15 and neutral[:, a:b].mean() > 0.14
    ]
    if not bands:
        return False
    a, b = bands[0]
    p = w.pitch
    k = max(2, round(0.07 * p))
    clear = cv2.morphologyEx((~red & w.mask).astype("uint8"), cv2.MORPH_OPEN, np.ones((k, k), np.uint8))
    boxes = [
        (x + dx / 2, y + dy / 2, dx, dy)
        for x, y, dx, dy, _ in cv2.connectedComponentsWithStats(clear)[2][1:]
        if 0.26 * p < dx < 0.68 * p and 0.36 * p < dy < 0.74 * p and (x + dx < a or x > b)
    ]
    if not boxes:
        return False
    stack = max(([r for r in boxes if abs(r[0] - x) < 0.14 * p] for x, *_ in boxes), key=len)
    if len(stack) < 3:
        return False
    x, _, width, height = np.median(stack, axis=0)
    centers = sorted(r[1] for r in stack)
    gaps = [v for v in np.diff(centers) if 0.83 * p < v < 1.15 * p]
    if len(gaps) < 2:
        return False
    pitch = np.median(gaps)
    start = np.median([y - round((y - 0.4 * pitch) / pitch) * pitch for y in centers])
    base = start + (w.levels - 1.28) * pitch
    if not w.h - 1.4 * p < base < w.h - 0.65 * p:
        return False
    paint = np.median(w.rgb[neutral & (np.arange(w.w) >= a) & (np.arange(w.w) < b)], axis=0)
    brick = np.median(w.rgb[red], axis=0)
    w.surface(
        brick,
        [base - i * pitch for i in range(w.levels - 1)],
        [(0, a, brick, 0), (a, b, paint, 0), (b, w.w, brick, 0)],
    )
    other = [r[0] for r in boxes if (r[0] - a) * (x - a) < 0]
    outer = sorted([x, np.median(other) if other else a + b - x])
    for i in range(w.levels - 1):
        y = start + i * pitch
        for cx in outer:
            w.opening(cx, y, width, height)
        for cx in (a - 0.33 * width, b + 0.33 * width):
            if min(abs(cx - t) for t in outer) > 0.82 * width:
                w.opening(cx, y, width * 0.66, height)
    w.box((a + b) / 2, pitch * 0.35, b - a, pitch * 0.7, brick, 0.03)
    w.box((a + b) / 2, pitch * 0.78, b - a + width * 0.5, pitch * 0.15, paint, 0.58)
    left, right = outer[0] - width * 0.5, outer[1] + width * 0.5
    n = max(4, round((right - left) / width))
    span = (right - left) / n
    for i in range(n):
        door = i in (n // 2, n - 1)
        bottom = w.h if door else w.h - 0.17 * p
        w.opening(
            left + span * (i + 0.5), (base + bottom) / 2, span, bottom - base, "Door" if door else "Window"
        )
    w.box((left + right) / 2, base + 0.34 * p, right - left, 0.034 * p, FRAME, 0.105)
    w.box((left + right) / 2, base + 0.07 * p, right - left, 0.14 * p, paint * 0.85, 0.67)
    return True


def stepped_front(w, pattern):
    if not pattern:
        return False
    cols = sorted(
        {
            (e.u * w.w, e.width * w.w / w.face.length)
            for e in pattern[0]
            if e.model_id == "stack-Window" and e.source == "fitted"
        }
    )
    if len(cols) != 4:
        return False
    (x, dx), (i, di), (j, dj), (y, dy) = cols
    if not (
        1.45 < min(dx, dy) / max(di, dj) < 3
        and 0.7 < dx / dy < 1.45
        and 0.32 * w.w < y - x < 0.62 * w.w
        and abs(i + j - x - y) < 0.08 * w.w
    ):
        return False
    p = w.pitch
    a, b, c, d = x - dx / 2, x + dx / 2, y - dy / 2, y + dy / 2
    if not 0 < a < b < i < j < c < d < w.w:
        return False
    upper = np.indices(w.mask.shape)[0] < 2.3 * p
    cool = w.mask & upper & (w.rgb[:, :, 2] - w.rgb[:, :, 0] > 8)
    # A blue sky or a reflected window can pass the hue check. Corrugated
    # panels should also have dense vertical edges on the outer wings.
    wings = (np.arange(w.w) < a) | (np.arange(w.w) > d)
    valid = upper & wings & w.mask
    edges = np.abs(np.diff(w.gray, axis=1)) > 12
    ribs = edges & valid[:, 1:] & valid[:, :-1]
    if cool.sum() < 0.04 * upper.sum() or ribs.sum() < 0.18 * valid.sum():
        return False
    wall = np.percentile(w.rgb[w.mask], 81, axis=0)
    metal = np.median(w.rgb[cool], axis=0)
    # On a ribbed, stepped tower each setback is roughly half a balcony
    # bay. Bound the estimate when the outer stacks include adjacent trim.
    bay_width_m = min(dx, dy) * w.face.length / w.w
    step = float(np.clip(0.5 * bay_width_m, 0.65, 1.55))
    w.surface(
        wall,
        np.arange(1, w.levels) * p,
        [
            (0, a, wall, 0),
            (a, b, wall * 0.86, step),
            (b, c, wall, 2 * step),
            (c, d, wall * 0.86, step),
            (d, w.w, wall, 0),
        ],
        (2 * p, metal),
    )
    # Only the projecting crown and the outer shoulders carry metal.
    for piece in w.face.pieces:
        if piece.offset_m and piece.v1 == 1:
            piece.color_rgb = color(wall if piece.offset_m > step else wall * 0.86)
    w.box((b + c) / 2, 0.28 * p, c - b, 0.56 * p, metal, 0.03)
    for cx in (0.035 * w.w, 0.965 * w.w):
        w.box(cx, w.h / 2 + p, 0.067 * w.w, w.h - 2 * p, metal * 0.84, 0.04)
    for k in range(w.levels - 1):
        for cx, width in cols:
            balcony = cx in (x, y)
            w.opening(
                cx,
                (k + 0.48) * p,
                width * 0.94,
                (0.96 if balcony else 0.6) * p,
                "Balcony" if balcony else "Window",
            )
        if k >= 2:
            for cx in (a * 0.36, d + (w.w - d) * 0.56):
                w.opening(cx, (k + 0.48) * p, min(di, dj) * 0.8, p * 0.61)
    for cx in np.arange(0.05 * p, w.w, 0.11 * p):
        if cx < a or cx > d:
            w.box(cx, p, 0.018 * p, 2 * p, metal * 0.76, 0.025)
        elif b < cx < c:
            w.box(cx, 0.28 * p, 0.018 * p, 0.56 * p, metal * 0.76, 0.04)
    w.box((i + j) / 2, w.h / 2, 0.11 * p, w.h, wall * 1.06, 0.16)
    w.opening(j, w.h - 0.38 * p, dj * 1.6, 0.76 * p, "Door")
    w.opening(i, w.h - 0.38 * p, di * 0.8, 0.54 * p)
    w.box(j, w.h - 0.78 * p, dj * 2.15, 0.06 * p, FRAME, 0.67)
    w.face.relief_sections, w.details = _register_profile(
        w.face, w.face.relief_sections, w.details, w.view, w.height
    )
    w.four_way_symmetry = True
    return True


def slabs(g, mask, pitch):
    h, w = g.shape
    valid = mask[2:] & mask[:-2]
    # Dark underside of the slab
    diff = np.clip(g[:-2] - g[2:], 0, 90) * valid
    width = round(1.13 * pitch)
    response = cv2.blur(diff, (width, 2), borderType=cv2.BORDER_CONSTANT)
    scores = np.zeros(w)
    best = None
    for step in np.arange(0.89 * pitch, 1.08 * pitch, 0.5):
        rows = np.rint(
            np.arange(int(pitch * 1.1))[:, None] + step * np.arange(round(h / pitch))[None, :]
        ).astype(int)
        evidence = np.pad(cv2.dilate(response, np.ones((5, 1), np.uint8)), ((0, h), (0, 0)))[rows]
        strength = np.minimum(evidence, 44).sum(axis=1) - evidence.max(axis=1).clip(0, 44)
        scores = np.maximum(scores, strength.max(axis=0))
        y, x = np.unravel_index(strength.argmax(), strength.shape)
        if best is None or strength[y, x] > best[0]:
            best = strength[y, x], int(x), step, y + 1
    # A partially hidden companion may expose only one clear slab.
    bright = cv2.blur(diff * (g[:-2] > 155), (width, 2))
    return best, scores + 0.65 * bright.max(axis=0)


def slab_front(w, donor=None):
    if donor is None:
        if np.percentile(w.gray[w.mask], 75) < 185:
            return False
        (strength, x, pitch, phase), scores = slabs(w.gray, w.mask, w.pitch)
        if strength < 110:
            return False
        # Find a companion slab, allowing a wider central span behind trees.
        direction = 1 if x < w.w / 2 else -1
        dist = direction * (np.arange(w.w) - x) / pitch
        candidates = np.where((dist > 1.95) & (dist < 2.85), scores, 0)
        if candidates.max() < strength * 0.46:
            candidates = np.where((dist > 3.8) & (dist < 5.6), scores, 0)
        if candidates.max() < 15:
            return False
        peak = int(candidates.argmax())
        near = (np.abs(np.arange(w.w) - peak) < 0.56 * pitch) & (candidates > 0.75 * candidates.max())
        mate = np.average(np.where(near)[0], weights=candidates[near])
        spacing = abs(mate - x) / pitch
        base = phase + round((w.h - w.pitch - phase) / pitch) * pitch
        paint = np.percentile(w.rgb[w.mask], 82, axis=0)
        anchor = min(mate, x)
    else:
        spacing, paint = donor
        pitch = w.pitch
        anchor = pitch
        base = w.h - pitch
    w.surface(paint, [base - k * pitch for k in range(w.levels - 1)], [(0, w.w, paint, 0)])
    # Repeat a pair with a narrow stair window between adjacent pairs.
    period = (spacing + 2.35) * pitch
    for start in np.arange(anchor - period * np.ceil(anchor / period), w.w + pitch, period):
        # Carry the balcony axes to the sheltered openings below the first slab.
        # The exact entrance position is inferred when vegetation hides the base.
        ground = w.h - base
        for cx in (start, start + spacing * pitch):
            if 0.49 * pitch < cx < w.w - 0.49 * pitch:
                w.opening(cx, base + ground * 0.48, 0.88 * pitch, 0.72 * ground)
        entry = start + spacing * pitch / 2
        if 0.36 * pitch < entry < w.w - 0.36 * pitch:
            w.opening(entry, base + 0.55 * ground, 0.66 * pitch, 0.90 * ground, "Door", inferred=True)
            w.box(entry, base + 0.08 * ground, 0.94 * pitch, 0.06 * pitch, paint * 0.78, 0.68)
        for k in range(w.levels - 1):
            y = base - k * pitch
            for cx in (start, start + spacing * pitch):
                if 0.49 * pitch < cx < w.w - 0.49 * pitch:
                    w.opening(cx, y - 0.52 * pitch, 1.14 * pitch, 0.88 * pitch, "Balcony")
                    w.box(cx, y, 1.32 * pitch, 0.09 * pitch, paint, 0.59)
            n = max(1, round(spacing - 1.25))
            for idx in range(n):
                cx = start + (0.64 + (spacing - 1.28) * (idx + 0.5) / n) * pitch
                if 0.28 * pitch < cx < w.w - 0.28 * pitch:
                    w.opening(cx, y - 0.46 * pitch, 0.62 * pitch, 0.54 * pitch)
            cx = start - 1.16 * pitch
            if 0.15 * pitch < cx < w.w - 0.15 * pitch:
                w.opening(cx, y - 0.49 * pitch, 0.26 * pitch, 0.5 * pitch)
    return spacing, paint


def fit_layout(building, face, levels, samples, stacks):
    if not samples or face.relief_sections:
        return None
    wall = Wall(building, face, levels, samples[0])
    if wall.mask.mean() < 0.15:
        return None
    module = None
    if levels >= 8:
        if not stepped_front(wall, stacks.get(face.index)):
            return None
    elif not brick_front(wall):
        if face.length < 1.3 * building.height:
            return None
        module = slab_front(wall)
        if not module:
            return None
    stacks[face.index] = wall.result()
    return wall, module


def extend_layouts(building, layouts, stacks):
    for source, module in layouts:
        if source.face.roof_spans:
            front = source.face
            for rear in building.facades:
                if (
                    rear.roof_spans
                    or rear.coverage >= 0.30
                    or np.dot(front.normal, rear.normal) > -0.99
                    or not 0.88 < rear.length / front.length < 1.14
                ):
                    continue
                support = stacks[rear.index][0] if rear.index in stacks else building.facade_elements
                if _supported_fraction(rear, support, building.height) >= 0.10:
                    continue
                stacks[rear.index] = _mirror(front, rear, stacks[front.index])
                rear.roof_spans = [
                    s.model_copy(
                        update={
                            "u0": 1 - s.u1,
                            "u1": 1 - s.u0,
                            "left_m": s.right_m,
                            "right_m": s.left_m,
                        }
                    )
                    for s in reversed(front.roof_spans)
                ]
                break
            continue
        for target in building.facades:
            if target.index in stacks or target.relief_sections:
                continue
            alignment = np.dot(source.face.normal, target.normal)
            ratio = target.length / source.face.length
            # Only the ribbed, two-step tower has a four-way symmetry prior.
            # Below the stack fitting threshold, rotate onto one adjacent face
            # and reflect onto the other so asymmetric bay widths correspond.
            if (
                source.four_way_symmetry
                and len(building.facades) == 4
                and abs(alignment) < 0.1
                and 0.85 < ratio < 1.18
                and target.coverage < 0.18
            ):
                stacks[target.index] = _mirror(
                    source.face, target, stacks[source.face.index], reverse=target.p1 == source.face.p0
                )
            elif target.coverage >= 0.10 and (
                target.coverage >= 0.18
                or not source.face.relief_sections
                or _supported_fraction(target, building.facade_elements, building.height) >= 0.10
            ):
                continue
            elif alignment < -0.96 and 0.9 < ratio < 1.1:
                stacks[target.index] = _mirror(source.face, target, stacks[source.face.index])
            elif module and abs(alignment) > 0.98 and ratio >= 1.1:
                height = max(64, round(source.w * building.height / target.length))
                sample = (
                    0,
                    source.view,
                    np.zeros((height, source.w, 3), np.uint8),
                    np.zeros((height, source.w)),
                )
                wall = Wall(building, target, source.levels, sample)
                slab_front(wall, module)
                stacks[target.index] = wall.result()
