"""Borrow measured facade patterns from compatible nearby buildings after fitting."""
import math
from collections import defaultdict

PREFIX = "neighbor:"


def floors(b):
    return max(1, round(b.levels or b.height / 3.2))


def use(b):
    kind = b.tags.get("building")
    if kind in ("apartments", "residential"):
        return "residential"
    return kind if kind not in ("yes", "no", "construction", "ruins") else None


def similarity(b, donor):
    distance = math.dist(b.centroid_local, donor.centroid_local)
    if distance > 150 or not use(b) or use(b) != use(donor):
        return
    if floors(b) > floors(donor) or floors(b) < 2:
        return
    def shape(block):
        length = max(f.length for f in block.facades)
        area = abs(sum(f.p0[0]*f.p1[1] - f.p1[0]*f.p0[1] for f in block.facades)) / 2
        perimeter = sum(f.length for f in block.facades)
        return length, area / length, area / perimeter**2
    ratios = [a / max(.01, d) for a, d in zip(shape(b), shape(donor))]
    if not (.48 <= ratios[0] <= 1.4 and .6 <= ratios[1] <= 1.5 and .60 <= ratios[2] <= 1.55):
        return
    return distance / 150 + sum(abs(math.log(r)) for r in ratios)


def transfer(b, face, donor, source, elements, existing, reverse):
    # Keep the ground and crown, collapsing surplus intermediate stories.
    n, m = floors(b), floors(donor)
    cut = (n + 1) // 2
    def vertical(v):
        row = v*m
        return (min(row, cut) + max(0, row-cut-(m-n))) / n

    def horizontal(u):
        return 1-u if reverse else u

    sx = face.length / source.length
    sy = b.height*m / (donor.height*n)
    scale = min(1., sx, b.height/donor.height)
    origin = f"{PREFIX}{donor.id}:{source.index}"
    empty = not face.coverage and not existing and not face.relief_sections and not face.roof_spans
    def patches(items, relief=False):
        result = []
        for p in items:
            lo, hi = vertical(p.v0), vertical(p.v1)
            if hi-lo < 1e-6:
                continue
            u0, u1 = sorted((horizontal(p.u0), horizontal(p.u1)))
            fields = dict(u0=u0, u1=u1, v0=lo, v1=hi, offset_m=p.offset_m*scale)
            fields.update({"source_camera_ids": []} if relief else {"coverage": 0.})
            result.append(p.model_copy(update=fields))
        return result

    additions = []
    for e in elements:
        if e.mount != "facade" or e.source == "manual" or e.family == "fixture":
            continue
        if cut <= e.v*m < cut+m-n:
            continue
        u, v = horizontal(e.u), vertical(e.v)
        width, height = e.width*sx, e.height*sy
        if not empty and any(p.coverage > .15 and p.u0 <= u <= p.u1 and
                             p.v0 <= v <= p.v1 for p in face.pieces):
            continue
        if not (0 <= u <= 1 and 0 <= v <= 1):
            continue
        if any(abs(u-x.u)*face.length < (width+x.width)/2 and
               abs(v-x.v)*b.height < (height+x.height)/2 for x in existing):
            continue
        fields = dict(id=f"{b.id}-neighbor-{face.index}-{len(additions)}", source="inferred",
                      source_observation_id=origin, source_camera_ids=[], vote_count=0,
                      fit_confidence=min(.35, e.fit_confidence), facade_index=face.index,
                      width=width, height=height, depth=e.depth*scale, u=u, v=v,
                      outline_uv=[[horizontal(x), vertical(y)] for x,y in e.outline_uv],
                      surface_offset_m=(e.surface_offset_m or 0)*scale if empty else None)
        additions.append(e.model_copy(update=fields))
    if not any(e.family == "window" for e in additions):
        return False
    if empty:
        face.main_color_rgb = source.main_color_rgb
        face.pieces = patches(source.pieces)
        face.relief_sections = patches(source.relief_sections, True)
        face.floor_edges_v = [i/n for i in range(n+1)]
    b.facade_elements.extend(additions)
    if b.facade_completion:
        b.facade_completion.inferred_elements += len(additions)
    return True


def roof_pair(b, front, rear, donor, source):
    """Adapt both eaves from one source, keeping a continuous roof deck."""
    if not source.roof_spans or b.tags.get("roof:shape") or any(
        f.roof_spans or f.cross_roof for f in b.facades
    ):
        return
    scale = min(1., front.length/source.length, b.height/donor.height)
    def elevation(y):
        return b.height + (y-donor.height)*scale
    front.roof_spans = [s.model_copy(update=dict(
        left_m=elevation(s.left_m), right_m=elevation(s.right_m),
        offset_m=s.offset_m*scale, canopy_m=s.canopy_m*scale,
        overhang_m=s.overhang_m*scale, soffit_m=max(0., elevation(s.soffit_m)) if s.soffit_m else 0.,
        source_camera_id="")) for s in source.roof_spans]
    rear.roof_spans = [s.model_copy(update=dict(u0=1-s.u1, u1=1-s.u0,
                        left_m=s.right_m, right_m=s.left_m)) for s in reversed(front.roof_spans)]
    rear.depth_donor_face = front.index
    front.cross_roof = [[x,y*scale] for x,y in source.cross_roof]


def complete_neighbors(buildings, targets):
    """Freeze donors first so borrowed details never propagate down a street."""
    def cell(b):
        return tuple(math.floor(x / 150) for x in b.centroid_local)

    donors = defaultdict(list)
    local = defaultdict(list)
    for b in buildings:
        for e in b.facade_elements:
            if e.mount == "facade":
                local[b.id, e.facade_index].append(e)
        for f in b.facades:
            items = local[b.id, f.index]
            if (f.coverage >= .18 and f.length >= 5 and
                sum(e.family == "window" and e.source == "fitted" for e in items) >= 3
                and not any((e.source_observation_id or "").startswith(PREFIX) for e in items)):
                donors[cell(b)].append((b, f, items))

    changed = []
    for b in buildings:
        if b.id not in targets or not b.facades:
            continue
        x, y = cell(b)
        nearby = [item for i in range(x-1, x+2) for j in range(y-1, y+2)
                  for item in donors.get((i, j), ())]
        choices = {}
        longest = max(f.length for f in b.facades)
        for face in b.facades:
            existing = local[b.id, face.index]
            fitted_openings = sum(e.family in ("window", "projection") and e.source == "fitted" for e in existing)
            if (face.length < 5 or face.coverage >= .30 or (face.coverage >= .15 and fitted_openings >= 2)
                or face.reference_fill or any(e.source == "inferred" for e in existing)):
                continue
            best = math.inf
            for donor, f, items in nearby:
                if donor.id == b.id or not .66 <= face.length/f.length <= 1.35:
                    continue
                if (face.length >= .72*longest) != (f.length >= .72*max(x.length for x in donor.facades)):
                    continue
                cost = similarity(b, donor)
                if cost is None:
                    continue
                dot = sum(x*y for x,y in zip(face.normal, f.normal))
                cost += 2*abs(math.log(face.length/f.length)) + .3*(1-abs(dot)) - .4*f.coverage
                if cost < best:
                    best = cost
                    # Choose opposite winding even for a block rotated 90 degrees.
                    cross = face.normal[0]*f.normal[1] - face.normal[1]*f.normal[0]
                    choices[face.index] = (donor, f, items, (dot if abs(dot) > .1 else cross) < 0)
        filled = []
        for face in b.facades:
            if face.index not in choices:
                continue
            donor, f, items, reverse = choices[face.index]
            if transfer(b, face, donor, f, items, local[b.id, face.index], reverse):
                filled.append(face)
        if filled:
            changed.append(b)
            b.status = "reconstructed"
            for front in filled:
                donor, source, _, reverse = choices[front.index]
                if reverse or front.coverage or local[b.id, front.index]:
                    continue
                for rear in filled:
                    if (not rear.coverage and not local[b.id, rear.index] and choices[rear.index][1] is source and
                        sum(x*y for x,y in zip(front.normal, rear.normal)) < -.98 and
                        .9 < front.length/rear.length < 1.1):
                        roof_pair(b, front, rear, donor, source)
    return changed
