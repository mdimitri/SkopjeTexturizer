"""Extend observed building patterns into unobserved bays."""

import numpy as np

from .facade_appearance import _closest_model
from .facade_metrics import masked_ssim
from .models import FacadeCompletion, FacadeElementPlacement


_REPEATABLE = {"apartments", "residential", "hotel", "dormitory"}


def _column_grid(length, examples):
    nominal = max(1, round(length / 3.25))
    if len(examples) < 3:
        return (np.arange(nominal) + 0.5) / nominal, length / nominal
    centers = np.asarray([element.u * length for element in examples])
    winner = None
    for count in range(max(1, nominal - 2), nominal + 3):
        pitch = length / count
        if pitch < 2:
            continue
        for offset in (-0.18, 0.0, 0.18):
            grid = (np.arange(count) + 0.5 + offset) * pitch
            distance = np.abs(centers[:, None] - grid[None, :]).min(axis=1)
            loss = np.minimum(distance / pitch, 0.4).mean() + 0.045 * abs(count - nominal)
            if winner is None or loss < winner[0]:
                winner = (loss, grid / length, pitch)
    return winner[1:] if winner else ((np.arange(nominal) + 0.5) / nominal, length / nominal)


def _occupied(element, u, v0, v1, length, pitch):
    return (v0 <= element.v < v1
            and abs(element.u - u) * length <= 0.40 * pitch + element.width * 0.18)


def _bay_samples(coverage, u, v0, v1, pitch_u):
    rows, cols = coverage.shape
    left = max(0, int((u - pitch_u * 0.3) * cols))
    right = min(cols, max(left + 1, round((u + pitch_u * 0.3) * cols)))
    top, bottom = round((1 - v1) * rows), round((1 - v0) * rows)
    return np.s_[top:bottom, left:right]


def _extra_donors(building, face, u, pitch, floor, floors, local, examples):
    """Look along the row, then use an equivalent wall on the same building."""
    v0, v1 = floors[floor]
    same_row = []
    for element in local:
        if v0 <= element.v < v1 and abs(element.u - u) * face.length <= 3.1 * pitch:
            same_row.append(element)

    def repeated(pool, family, coordinate):
        matching = [e for e in pool if e.family == family]
        if len({coordinate(e) for e in matching}) < 2:
            return []
        width = np.median([e.width for e in matching])
        return [e for e in matching if 0.62 * width <= e.width <= 1.55 * width]

    for family in ("window", "projection") if floor == 0 else ("projection", "window"):
        donors = repeated(same_row, family, lambda e: round(e.u * face.length / pitch))
        if len(donors) >= 2:
            return donors

    faces = {f.index: f for f in building.facades}
    for other in faces.values():
        if other.index == face.index or abs(other.length - face.length) > 0.25 * face.length:
            continue
        alignment = sum(a * b for a, b in zip(face.normal, other.normal))
        if abs(alignment) < 0.92:
            continue
        center = u if alignment > 0 else 1 - u
        pool = [e for e in examples if e.facade_index == other.index
                and abs(e.u - center) * face.length < 0.48 * pitch
                and abs(e.v - (v0 + v1) / 2) <= 2.5 * (v1 - v0)]
        for family in ("window", "projection") if floor == 0 else ("projection", "window"):
            donors = repeated(pool, family, lambda e: int(e.v * len(floors)))
            if len(donors) >= 2:
                return donors

    nearby = [e for e in local if abs(e.u - u) * face.length <= 2.1 * pitch and e.family == "window"]
    if len(nearby) >= 3 and len({int(e.v * len(floors)) for e in nearby}) >= 2:
        donors = repeated(nearby, "window", lambda e: round(e.u * face.length / pitch))
        if len(donors) >= 3:
            return donors
    return []


def _locate_visible_opening(coverage, image, appearance, u, pitch_u, v0, v1, width_u, height_v, min_gain):
    """Try small offsets of a repeated aperture and keep a local SSIM gain."""
    area = _bay_samples(coverage, u, v0, v1, pitch_u * 1.45)
    target, known = image[area], coverage[area]
    if min(target.shape[:2]) < 7 or known.sum() < 30:
        return None
    points = target[known]
    backdrop = np.median(points, axis=0).astype(np.float32)
    base = appearance[area] if appearance is not None else np.broadcast_to(backdrop, target.shape)
    reference_score, count = masked_ssim(target, [base], known)
    if count < 16:
        return None
    rows, cols = coverage.shape
    wx = max(3, round(width_u * cols))
    hy = max(3, round(height_v * rows))
    best = None
    best_gain = min_gain
    for offset_x in (0, -0.13, 0.13, -0.23, 0.23):
        for offset_y in (0, -0.12, 0.12):
            cx = u + offset_x * pitch_u
            cy = v0 + (0.53 + offset_y) * (v1 - v0)
            x = round(cx * cols - wx / 2) - area[1].start
            y = round((1 - cy) * rows - hy / 2) - area[0].start
            if x < 0 or y < 0 or x + wx > target.shape[1] or y + hy > target.shape[0]:
                continue
            mask = known[y:y + hy, x:x + wx]
            if mask.sum() < 0.66 * hy * wx:
                continue
            rgb = np.median(target[y:y + hy, x:x + wx][mask], axis=0)
            if float(np.mean(backdrop - rgb)) < 12:
                continue
            candidate = base.copy()
            candidate[y:y + hy, x:x + wx] = rgb
            score, _ = masked_ssim(target, [candidate], known)
            gain = float((score[0] - reference_score[0]) / count)
            if gain > best_gain:
                best_gain = gain
                best = ((x + area[1].start + wx / 2) / cols, 1 - (y + area[0].start + hy / 2) / rows,
                        rgb.round().astype(int).tolist())
    return best


def eligible_for_completion(building, examples):
    kind = str(building.tags.get("building", ""))
    return kind in _REPEATABLE or (kind == "yes" and len(examples) >= 5)


def complete_wall(building, face, coverage, image, existing, examples, *, expanded=True, appearance=None,
                  retry_appearance=None):
    added = []
    considered = occupied = visible_blank = unresolved = 0
    if face.length >= 2.7 and face.pieces:
        local = [e for e in examples if e.facade_index == face.index]
        columns, pitch = _column_grid(face.length, local)
        floors = sorted({(p.v0, p.v1) for p in face.pieces})
        for floor, (v0, v1) in enumerate(floors):
            floor_height = (v1 - v0) * building.height
            if floor_height < 1.8:
                continue
            for column, u in enumerate(columns):
                considered += 1
                if any(_occupied(e, u, v0, v1, face.length, pitch) for e in existing):
                    occupied += 1
                    continue
                same_column = [e for e in local if abs(e.u - u) * face.length <= 0.42 * pitch]
                repeated = len({int(e.v * len(floors)) for e in same_column}) >= 2
                area = _bay_samples(coverage, u, v0, v1, pitch / face.length)
                seen = coverage[area]
                supplemental = []
                retry_only = False
                min_gain = 0.018
                if image is not None and seen.size and seen.mean() >= 0.68:
                    rgb = image[area][seen]
                    span = np.percentile(rgb, 90, axis=0) - np.percentile(rgb, 10, axis=0)
                    if span.mean() < 24:
                        visible_blank += 1
                        continue
                    if not repeated:
                        supplemental = _extra_donors(building, face, u, pitch, floor, floors, local, examples) if expanded else []
                        if expanded and not supplemental:
                            windows = [e for e in local if e.family == "window" and abs(e.u - u) * face.length <= 2.2 * pitch]
                            if not windows:
                                windows = [e for e in examples if e.family == "window" and abs(e.v - (v0 + v1) / 2) < 0.25]
                            if len(windows) >= 2:
                                typical = np.median([e.width for e in windows])
                                supplemental = [e for e in windows if 0.70 * typical <= e.width <= 1.4 * typical]
                                if len(supplemental) < 2:
                                    supplemental = []
                                min_gain = 0.038
                        if not supplemental and retry_appearance is not None:
                            peer_windows = [e for e in examples if e.family == "window" and e.width < 0.88 * pitch
                                            and e.height < 0.88 * floor_height]
                            if len(peer_windows) >= 3 and len({e.facade_index for e in peer_windows}) >= 2:
                                typical = np.median([e.width for e in peer_windows])
                                supplemental = [e for e in peer_windows if 0.72 * typical <= e.width <= 1.38 * typical]
                                if len(supplemental) < 3:
                                    supplemental = []
                                min_gain = 0.045
                                retry_only = True
                        if not supplemental:
                            unresolved += 1
                            continue
                balconies = [e for e in same_column if e.family == "projection"]
                distinct_balconies = len({int(e.v * len(floors)) for e in balconies})
                family = "projection" if floor >= 1 and distinct_balconies >= 2 else "window"
                donors = balconies if family == "projection" else []
                if family == "window":
                    for pool in (same_column, local, examples):
                        donors = [e for e in pool if e.family == "window"]
                        if donors:
                            break
                if supplemental:
                    donors = supplemental
                    family = donors[0].family
                if not donors:
                    unresolved += 1
                    continue
                donor = min(donors, key=lambda e: abs(e.v - (v0 + v1) / 2))
                width = float(np.clip(donor.width, 0.72, 0.84 * pitch))
                height = float(np.clip(donor.height, 0.65, 0.66 * floor_height))
                asset = _closest_model(family, width, height)
                rgb = np.clip(donor.color_rgb, [24, 34, 43], [125, 139, 151]).tolist()
                center_u, center_v = u, v0 + 0.53 * (v1 - v0)
                if supplemental:
                    located = None if retry_only else _locate_visible_opening(
                        coverage, image, appearance, u, pitch / face.length, v0, v1,
                        width / face.length, height / building.height, min_gain,
                    )
                    if located is None and retry_appearance is not None:
                        trials = (0.82, 1.0, 1.15)
                        for scale in trials:
                            candidate_width = min(width * scale, 0.84 * pitch)
                            candidate_height = min(height * scale, 0.70 * floor_height)
                            located = _locate_visible_opening(
                                coverage, image, retry_appearance, u, pitch / face.length, v0, v1,
                                candidate_width / face.length, candidate_height / building.height,
                                max(0.026, min_gain),
                            )
                            if located is not None:
                                width, height = candidate_width, candidate_height
                                break
                    if located is None:
                        unresolved += 1
                        continue
                    center_u, center_v, rgb = located
                patch = FacadeElementPlacement(
                    id=f"{building.id}-fac{face.index}-inferred-{floor}-{column}",
                    model_id=asset["id"], category=asset["category"], family=family,
                    variant=asset["variant"], shape_code=asset["shape_code"], facade_index=face.index,
                    u=round(float(center_u), 5), v=round(center_v, 5), width=width, height=height,
                    depth=min(asset["depth"], 0.5 if family == "projection" else 0.18),
                    color_rgb=rgb, source="inferred", fit_confidence=0.25,
                    source_camera_ids=donor.source_camera_ids,
                )
                added.append(patch)

    return added, FacadeCompletion(
        bays=considered, observed_elements=occupied, observed_blank=visible_blank, inferred_elements=len(added),
        unresolved=unresolved,
    )


def complete_facades(building, visibility, colors, appearance=None, retry_appearance=None):
    """Keep observed blanks and fill bays from independently observed patterns."""
    examples = [item for item in building.facade_elements if item.source != "inferred"
                and item.mount == "facade" and item.family in ("window", "projection")]
    if not eligible_for_completion(building, examples):
        return
    totals = dict.fromkeys(FacadeCompletion.model_fields, 0)
    for face in building.facades:
        existing = [e for e in building.facade_elements if e.facade_index == face.index and e.mount == "facade"]
        added, counts = complete_wall(building, face, visibility[face.index], colors.get(face.index), existing, examples,
                                     appearance=appearance.get(face.index) if appearance is not None else None,
                                     retry_appearance=retry_appearance.get(face.index) if retry_appearance else None)
        building.facade_elements.extend(added)
        for key, count in counts.model_dump().items():
            totals[key] += count
    if totals["bays"]:
        building.facade_completion = FacadeCompletion(**totals)
