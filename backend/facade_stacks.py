"""Find stacks from coherent edges in a single rectified, visibility-tested view."""

from dataclasses import dataclass

import cv2
import numpy as np

from .models import FacadeElementPlacement
from .facade_registration import harmonize_samples


@dataclass
class Stack:
    left: int
    right: int
    gradient: np.ndarray
    support: np.ndarray


def _columns(gray, valid, width):
    # A persistent upright edge has to survive at least part of several rows.
    dx = np.abs(gray[:, 2:] - gray[:, :-2]).clip(0, 55)
    seen = valid[:, 2:] & valid[:, :-2]
    strength = (dx * seen).sum(0) / np.maximum(len(gray)*.30, seen.sum(0))
    scale = gray.shape[1] / width
    peaks = []
    for k in np.argsort(-strength):
        if strength[k] < max(21, .53*strength.max()):
            break
        if all(abs(k+1-x) > .72*scale for x in peaks):
            peaks.append(int(k+1))
    peaks.sort()
    candidates = []
    for left, right in zip(peaks, peaks[1:]):
        if not 1.05*scale <= right-left <= 8.5*scale:
            continue
        strip = np.s_[:, left+2:right-2]
        g, mask = gray[strip], valid[strip]
        if g.shape[1] < 5:
            continue
        active = mask[2:] & mask[:-2]
        dy = (g[2:]-g[:-2]).clip(-65, 65) * active
        gradient = np.pad(dy.mean(1), 1)
        support = mask.mean(1) > .55
        if support.mean() >= .24 and (abs(gradient) > 20).sum() >= 5:
            candidates.append(Stack(left, right, gradient, support))
    return candidates


def _rhythm(stacks, rows, levels):
    """Fit one pitch and phase jointly. A dark reveal follows a light slab."""
    nominal = rows/levels
    # Search fractional pitches to avoid accumulating pixel drift on tall walls.
    pitch = np.arange(.78*nominal, 1.36*nominal, .10)
    p, phase = np.meshgrid(pitch, np.arange(np.ceil(pitch.max())))
    p, phase = p[phase < p], phase[phase < p]
    grid = phase[:, None] + p[:, None]*np.arange(int(1.35*levels)+1)
    y = grid.round().astype(int)
    valid = y < rows-1
    y = y.clip(0, rows-1)
    scores, counts = [], []
    for stack in stacks:
        # Allow a one-sample discrepancy for antialiasing and edge thickness.
        gradient = stack.gradient
        dark = cv2.dilate(-gradient.astype(np.float32), np.ones((3, 1), np.uint8)).ravel()
        available = valid & stack.support[y]
        evidence = dark[y].clip(0, 48) * available
        hits = (evidence >= 19).sum(1)
        score = evidence.sum(1) / np.sqrt(np.maximum(available.sum(1), 1))
        scores.append(score)
        counts.append(hits)
    total = np.sum(scores, axis=0)
    winner = total.argmax()
    accepted = [s for s, score, hits in zip(stacks, scores, counts)
                if hits[winner] >= 3 and score[winner] >= 36]
    if len(accepted) < 2:
        return None
    # A recessed matching bay can have a shifted edge phase in the photo.
    # Require its own periodic evidence before sharing the floor grid.
    for candidate in stacks:
        span = candidate.right-candidate.left
        if candidate in accepted or span < 1.45*p[winner]:
            continue
        if not any(.87 < span/(c.right-c.left) < 1.15 for c in accepted):
            continue
        yy = np.arange(0, rows-1, p[winner])
        for shift in range(round(p[winner])):
            pos = np.rint(yy+shift).astype(int)
            response = candidate.gradient[pos[pos < rows]]
            if max((response < -22).sum(), (response > 22).sum()) >= 3:
                accepted.append(candidate)
                break
        else:
            # Closed balconies often have weaker horizontal edges than open
            # ones. Require a matching pair around a measured central core.
            for other in accepted:
                mid = (other.left+other.right+candidate.left+candidate.right)/4
                if not .87 < span/(other.right-other.left) < 1.15:
                    continue
                if any(abs((s.left+s.right)/2-mid) < .20*p[winner]
                       and .7*p[winner] <= s.right-s.left < 1.4*p[winner] for s in accepted):
                    accepted.append(candidate)
                    break
    return accepted, float(p[winner]), float(phase[winner])


def detect_stacks(rgb, weight, width, levels):
    if levels < 4 or levels > 32 or len(rgb)/levels < 8 or (weight > 0).mean() < .18:
        return None
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)
    columns = _columns(gray, weight > 0, width)
    if not columns:
        return None
    result = _rhythm(columns, len(gray), levels)
    if result is None:
        return None
    columns, pitch, phase = result
    columns.sort(key=lambda c: c.left)
    # Search narrow intervening strips for openings whose lintels follow
    # the main bays, even when their edges are too short to span the facade.
    infill = []
    for first, second in zip(columns, columns[1:]):
        a, b = first.right, second.left
        if b-a < .36*pitch:
            continue
        contrasts = []
        for top in np.arange(phase, len(gray)-pitch, pitch):
            region = np.s_[round(top):round(top+pitch), a:b]
            colors = rgb[region].astype(np.float32)
            high = np.median(colors[:round(.45*pitch)], axis=0)
            low = np.median(colors[round(.67*pitch):], axis=0)
            contrasts.append(np.where((weight[region] > 0).mean(0) > .85,
                                      np.linalg.norm(high-low, axis=1), -1))
        if len(contrasts) < 3:
            continue
        activity = np.asarray(contrasts)
        # Demand three independent floors and agreement on at least half the visible floors.
        n = (activity >= 0).sum(0)
        strong = (activity >= 25).sum(0) >= np.maximum(3, .5*n)
        strong = cv2.morphologyEx(strong.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 1), np.uint8))
        runs = np.flatnonzero(np.diff(np.r_[0, strong.ravel(), 0])).reshape(-1, 2)
        for x, y in runs:
            if max(5, .19*pitch) <= y-x <= .85*pitch:
                mask = weight[:, a+x:a+y] > 0
                infill.append(Stack(int(a+x), int(a+y), np.zeros(len(gray)), mask.mean(1) > .55))
    return columns+infill, pitch, phase


def _panes(rgb, mask):
    """Split an opening on strong vertical transitions supported over its height."""
    gray = cv2.cvtColor(rgb.astype(np.float32), cv2.COLOR_RGB2GRAY)
    grad = abs(gray[:, 2:]-gray[:, :-2]) * (mask[:, 2:] & mask[:, :-2])
    strength = np.minimum(grad, 72).mean(0)
    cuts = [0, gray.shape[1]]
    for k in np.argsort(-strength):
        if strength[k] < 21 or len(cuts) >= 7:
            break
        if min(abs(k+1-c) for c in cuts) >= max(4, .11*gray.shape[1]):
            cuts.append(int(k+1))
    cuts.sort()
    panels = []
    for left, right in zip(cuts, cuts[1:]):
        pixels = rgb[:, left:right][mask[:, left:right]]
        if len(pixels) >= .4*len(gray)*(right-left):
            panels.append((left, right, np.median(pixels, axis=0)))
    return panels if len(panels) > 1 else []


def _wall_materials(face, columns, image, valid):
    """Keep tall solid wall strips distinct from their neighboring balconies."""
    rows, cols = valid.shape
    wide = sorted((c for c in columns if c.right-c.left >= .15*cols), key=lambda c: c.left)
    if len(wide) < 2:
        return
    boundaries = [0, *[x for c in wide for x in (c.left, c.right)], cols]
    regions = []
    for left, right in zip(boundaries[::2], boundaries[1::2]):
        if right-left < 6:
            continue
        mask = valid[:, left:right].copy()
        for c in columns:
            if left <= c.left and c.right <= right:
                mask[:, c.left-left:c.right-left] = False
        if mask.sum() < rows*2:
            continue
        color = np.median(image[:, left:right][mask], axis=0)
        regions.append((left/cols, right/cols, color))
    pieces = []
    for part in face.pieces:
        cuts = sorted({part.u0, part.u1, *(x for a, b, _ in regions for x in (a, b)
                                           if part.u0 < x < part.u1)})
        for a, b in zip(cuts, cuts[1:]):
            color = part.color_rgb
            for start, stop, tone in regions:
                if start <= a and b <= stop:
                    color = np.rint(.86*tone + .14*np.array(color)).astype(int).tolist()
            pieces.append(part.model_copy(update={"u0": a, "u1": b, "color_rgb": color}))
    face.pieces = pieces


def compatible_grid(reference, other, width):
    """Reject parallax or ownership errors before borrowing a different view."""
    columns, pitch, phase = reference
    candidates, other_pitch, other_phase = other
    if abs(other_pitch/pitch-1) > .09 or abs((phase-other_phase+pitch/2) % pitch-pitch/2) > .24*pitch:
        return False
    matches = 0
    for c in columns:
        # A stair core can resolve as one window or several smaller panes.
        # Use the same broad balcony boundaries as the geometry generator.
        if c.right-c.left < 1.45*pitch:
            continue
        if not any(abs((c.left+c.right)-(d.left+d.right)) <= .10*width
                   and .68 < (d.right-d.left)/(c.right-c.left) < 1.45 for d in candidates):
            return False
        matches += 1
    return matches >= 2


def _mullions(image, valid, starts, pitch, left, right):
    """Pool thin light frame ridges across storeys before averaging pane color."""
    profiles = []
    for y in starts:
        region = np.s_[max(0, round(y+1)):round(y+.45*pitch), left:right]
        if valid[region].mean() > .9:
            profiles.append(image[region].mean(axis=(0, 2)))
    if len(profiles) < 3 or right-left < 10:
        return []
    profile = np.median(profiles, axis=0)
    peaks = []
    for k in range(3, len(profile)-3):
        baseline = max(profile[k-3:k-1].mean(), profile[k+2:k+4].mean())
        if profile[k] > baseline+15 and profile[k] == max(profile[k-2:k+3]):
            peaks.append((k+left+.5, profile[k]))
    return peaks


def fit_stacks(building, face, samples, visibility):
    """Use the best coherent grid. Blending unregistered views erases thin rails."""
    levels = int(round(building.levels or building.height/3.2))
    winner = None
    grids = {}
    for confidence, view, rgb, weight in samples[:3]:
        result = detect_stacks(rgb, weight, face.length, levels)
        if result is None:
            continue
        grids[view.id] = result
        columns, pitch, phase = result
        score = confidence * sum((s.right-s.left)*s.support.mean() for s in columns)
        if winner is None or score > winner[0]:
            winner = score, view, weight, columns, pitch, phase
    if winner is None:
        return None
    _, view, weight, columns, pitch, phase = winner
    rows, cols = weight.shape
    samples = [s for s in samples[:3] if s[1] is view or s[1].id not in grids
               or compatible_grid(grids[view.id], grids[s[1].id], cols)]
    anchor = next(i for i, sample in enumerate(samples) if sample[1] is view)
    images = np.stack([s[2] for s in samples])
    weights = np.stack([s[3] for s in samples])
    if anchor == weights.sum(axis=(1, 2)).argmax():
        images, weights = harmonize_samples(images, weights)
    valid = weights[anchor] > 0
    known = cv2.resize(visibility.astype(np.uint8), (cols, rows), interpolation=cv2.INTER_NEAREST)
    # Estimate the rail top from the opposite polarity transition in each storey.
    starts = np.arange(phase-pitch, rows, pitch)
    starts = starts[(starts >= -.20*pitch) & (starts + .88*pitch <= rows)]
    if not len(starts):
        return None
    fractions = np.arange(.44, .74, .015)
    indices = np.rint(starts[:, None] + fractions*pitch).astype(int).clip(0, rows-1)
    response = sum(np.maximum(0, c.gradient[indices]).sum(0) for c in columns)
    split = float(fractions[response.argmax()])
    details = []
    confirmed = []
    observed = inferred = 0
    for k, column in enumerate(columns):
        left, right = column.left, column.right
        span = right-left
        balcony = span >= 1.45*pitch
        bars = [] if balcony else _mullions(images[anchor], valid, starts, pitch, left, right)
        # A continuous rectangle must clear all of the existing relief panels.
        offset = max((part.offset_m for part in face.pieces
                      if part.u1 > left/cols and part.u0 < right/cols), default=0.)
        cells = []
        for j, y in enumerate(starts):
            bounds = [max(0, round(y)), round(y+split*pitch), min(rows, round(y+pitch))]
            area = np.s_[bounds[0]:bounds[2], left:right]
            source = anchor
            if valid[area].mean() < .55:
                source = int(np.argmax(weights[:, area[0], area[1]].sum(axis=(1, 2))))
            mask = weights[source] > 0
            image = images[source]
            seen = mask[area]
            if seen.mean() < .35:
                if known[area].mean() < .25 and y+pitch < rows-.4*pitch:
                    cells.append((j, y, None, [], view.id))
                continue
            pixels = image[area][seen]
            if np.mean(np.ptp(np.percentile(pixels, [10, 90], axis=0), axis=0)) < 22:
                continue
            colors = []
            for a, b in zip(bounds, bounds[1:]):
                patch = np.s_[a:b, left+1:right-1]
                part = image[patch][mask[patch]]
                colors.append(np.median(part if len(part) else pixels, axis=0))
            opening = np.s_[bounds[0]:bounds[1], left+1:right-1]
            panels = _panes(image[opening], mask[opening])
            cells.append((j, y, np.array(colors), panels, samples[source][1].id))
        donors = [colors for _, _, colors, _, _ in cells if colors is not None]
        if len(donors) < 3:
            continue
        confirmed.append(column)
        patterns = [cell[3] for cell in cells if cell[3]]
        for j, y, colors, panels, camera_id in cells:
            hidden = colors is None
            if hidden:
                colors = .65*np.median(donors, axis=0) + .35*donors[j % len(donors)]
                if patterns:
                    panels = patterns[j % len(patterns)]
                inferred += 1
            else:
                observed += 1

            def place(tag, family, a, b, top, bottom, depth, color):
                top, bottom = max(0, top), min(rows, bottom)
                if bottom <= top:
                    return
                details.append(FacadeElementPlacement(
                    id=f"{building.id}-fac{face.index}-stack{k}-{j}-{tag}",
                    model_id=f"stack-{tag}", category=tag, family=family,
                    facade_index=face.index, u=(a+b)/(2*cols), v=1-(top+bottom)/(2*rows),
                    width=(b-a)*face.length/cols, height=(bottom-top)*building.height/rows,
                    depth=depth, surface_offset_m=offset, rectangular=True,
                    color_rgb=np.rint(color).clip(0, 255).astype(int).tolist(),
                    source_camera_ids=[camera_id], source="inferred" if hidden else "fitted",
                    fit_confidence=.3 if hidden else .74))

            # Front parapet, inset opening, and the exposed edge of the floor slab.
            end = y+split*pitch
            place("Window", "window", left+1, right-1, y, end, .055, colors[0])
            for index, (a, b, color) in enumerate(panels):
                place(f"Pane{index}", "trim", left+1.25+a, left+.75+b, y+.55, end-.55, .08, color)
            if balcony:
                for side, x in enumerate([left, right-1.1]):
                    place(f"Pier{side}", "trim", x, x+1.1, y, y+pitch, .46, colors[1]*.92)
                place("Balcony", "projection", left, right, end, y+.93*pitch, .42, colors[1])
                place("Rail", "trim", left, right, end, end+.05*pitch, .455, colors[1]*.65)
                place("Slab", "trim", left, right, y+.93*pitch, y+pitch, .45, colors[1]*.77)
            else:
                place("Sill", "trim", left, right, end, end+.05*pitch, .12, colors[1])
                for index, (x, lightness) in enumerate(bars):
                    place(f"Mullion{index}", "trim", x-.38, x+.38, y, end, .105,
                          np.full(3, lightness))
                if bars:
                    for side, x in enumerate([left, right-1]):
                        place(f"Jamb{side}", "trim", x, x+1, y, y+pitch, .16, colors[1]*1.18)
    if len(confirmed) < 2:
        return None
    _wall_materials(face, confirmed, images[anchor], valid)
    return details, observed, inferred
