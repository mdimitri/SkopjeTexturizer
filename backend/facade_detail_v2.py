"""Photographic refinement on the original camera grids, before decoration."""
from dataclasses import dataclass, field
import cv2
import numpy as np
from scipy.signal import find_peaks
from .geometry import project_points
from .facade_semantics import foliage_mask


@dataclass
class WindowStructure:
    """Evidence-backed internal opening subdivisions measured from original camera patches."""
    vertical_divisions: list[float] = field(default_factory=list)
    horizontal_divisions: list[float] = field(default_factory=list)
    frame_width_m: float = 0.08
    frame_rgb: list[int] = field(default_factory=lambda: [215, 212, 206])
    glazing_rgb: list[int] = field(default_factory=lambda: [52, 62, 74])
    confidence: float = 0.75


def divisions(gray):
    """Detect internal mullions/transoms via narrow ridge continuity + LSD line support."""
    h, w = gray.shape
    if w < 14 or h < 10:
        return ()
    radius = max(2, round(0.055 * w))
    mid = gray[h // 6 : -h // 6].astype(float)
    a = mid[:, radius:-radius]
    l, r = a - mid[:, : -2 * radius], a - mid[:, 2 * radius :]
    score = np.maximum(((l > 20) & (r > 20)).mean(0), ((l < -20) & (r < -20)).mean(0))

    # Reinforce with OpenCV LSD straight vertical segments spanning >= 52% of opening height.
    lsd_boost = np.zeros_like(score)
    try:
        lsd = cv2.createLineSegmentDetector(0)
        segs = lsd.detect(np.clip(gray, 0, 255).astype(np.uint8))[0]
        if segs is not None:
            for x0, y0, x1, y1 in np.asarray(segs, dtype=np.float32).reshape(-1, 4):
                dx, dy = abs(x1 - x0), abs(y1 - y0)
                if dx <= max(1.5, 0.08 * dy) and dy >= 0.52 * h:
                    cx = int(round(0.5 * (x0 + x1))) - radius
                    if 0 <= cx < len(lsd_boost):
                        lsd_boost[max(0, cx - 1) : min(len(lsd_boost), cx + 2)] = np.maximum(
                            lsd_boost[max(0, cx - 1) : min(len(lsd_boost), cx + 2)],
                            min(0.28, 0.28 * (dy / max(h, 1.0))),
                        )
    except Exception:
        pass

    combined = score + lsd_boost
    peaks, _ = find_peaks(combined, height=0.60, distance=max(4, w * 0.20))
    return tuple((x + radius + 0.5) / w for x in peaks if 0.17 * w < x + radius < 0.83 * w)


def solve_vertical_styles_dp(openings, face, shape, sem, max_floor_idx=None):
    """Dynamic Programming (Viterbi) per-floor style solver along each vertical structural stack.

    Allows genuine floor-by-floor style transitions (e.g. Storefront -> Balcony -> EnclosedBalcony -> Window)
    whenever photographic evidence outweighs the modest architectural transition penalty.
    """
    if not openings or sem is None:
        return
    h, w = shape
    px_x = w / max(face.length, 0.5)
    states = ("Window", "Balcony", "EnclosedBalcony", "Storefront", "Door")
    n_st = len(states)
    if max_floor_idx is None:
        max_floor_idx = max((op.floor_idx for op in openings), default=0)

    # Group openings into vertical structural columns.
    cols: list[list] = []
    for op in sorted(openings, key=lambda o: o.cx):
        if cols and abs(op.cx - np.mean([x.cx for x in cols[-1]])) <= max(4.0, 0.40 * px_x):
            cols[-1].append(op)
        else:
            cols.append([op])

    # Transition penalty matrix: modest cost for style changes so clear photo evidence wins.
    trans = np.full((n_st, n_st), 0.36, dtype=np.float64)
    np.fill_diagonal(trans, 0.0)
    trans[1, 2] = trans[2, 1] = 0.20  # Balcony <-> EnclosedBalcony
    trans[0, 2] = trans[2, 0] = 0.28  # Window <-> EnclosedBalcony

    for col in cols:
        col.sort(key=lambda o: o.floor_idx)
        m = len(col)
        if m == 0:
            continue
        dp = np.full((m, n_st), 1e9, dtype=np.float64)
        back = np.zeros((m, n_st), dtype=int)

        for t, op in enumerate(col):
            y0, y1 = max(0, int(op.y0)), min(h, int(op.y1))
            x0, x1 = max(0, int(op.x0)), min(w, int(op.x1))
            w_m = op.w / px_x
            is_ground = (op.floor_idx == max_floor_idx and max_floor_idx >= 1)
            if y1 > y0 and x1 > x0 and op.observed:
                roi = np.s_[y0:y1, x0:x1]
                p_win = float(sem.window_prob[roi].mean())
                p_bal = float(sem.balcony_prob[roi].mean())
                p_shop = float(sem.shop_prob[roi].mean())
                p_door = float(sem.door_prob[roi].mean())
            else:
                p_win = 0.55 if op.kind == "Window" else 0.20
                p_bal = 0.55 if op.kind == "Balcony" else 0.15
                p_shop = 0.60 if op.kind == "Storefront" else 0.05
                p_door = 0.60 if op.kind == "Door" else 0.05

            has_parapet = op.parapet_rgb is not None and float(np.ptp(op.parapet_rgb)) >= 14.0
            # Observation + geometry + complexity cost for each architectural state:
            obs_cost = np.array([
                # Window
                (1.0 - p_win) + (0.25 if p_bal > 0.30 else 0.0) + (0.15 if is_ground and p_shop > 0.30 else 0.0),
                # Balcony (open)
                (1.0 - p_bal) + (0.60 if w_m < 1.15 else 0.0) + (0.90 if is_ground else 0.0) - (0.18 if has_parapet else 0.0),
                # EnclosedBalcony
                (1.0 - 0.55 * p_bal - 0.45 * p_win) + (0.55 if w_m < 1.25 else 0.0) + (0.90 if is_ground else 0.0) + 0.10,
                # Storefront
                (1.0 - p_shop) + (0.95 if not is_ground else 0.0) + (0.40 if w_m < 1.5 else 0.0),
                # Door
                (1.0 - p_door) + (0.95 if not is_ground else 0.0) + (0.35 if w_m > 2.2 else 0.0),
            ], dtype=np.float64)

            if t == 0:
                dp[0] = obs_cost
            else:
                for s in range(n_st):
                    # Lower transition penalty when entering the ground floor.
                    t_pen = trans[:, s] * (0.35 if is_ground else 1.0)
                    cand = dp[t - 1] + t_pen + obs_cost[s]
                    best_prev = int(np.argmin(cand))
                    dp[t, s] = cand[best_prev]
                    back[t, s] = best_prev

        path = [int(np.argmin(dp[-1]))]
        for t in range(m - 1, 0, -1):
            path.append(int(back[t, path[-1]]))
        path.reverse()

        for op, st_idx in zip(col, path):
            st = states[st_idx]
            if st == "EnclosedBalcony":
                op.kind = "Balcony"
                op.is_enclosed_loggia = True
            else:
                op.kind = st
                op.is_enclosed_loggia = False


def patch(face,cam,op,shape,height,offset):
    h,w = shape
    u = np.array([op.x0,op.x1,op.x1,op.x0])/w
    y = (1-np.array([op.y0,op.y0,op.y1,op.y1])/h)*height
    x,z = (np.array(face.p0)+u[:,None]*np.subtract(face.p1,face.p0)
           +offset*np.array(face.normal)).T
    uv,d = project_points(np.column_stack([x,y,z]),cam.params)
    if min(d)<1 or not np.isfinite(uv).all():
        return
    a,b = np.clip(np.linalg.norm(np.diff(uv,axis=0),axis=1)[:2],1,144).astype(int)
    if min(a,b)<8:
        return
    M = cv2.getPerspectiveTransform(uv.astype("float32"),np.float32([[0,0],[a,0],[a,b],[0,b]]))
    return cv2.warpPerspective(cam.rgb,M,(int(a),int(b)))


TIGHTEN_MIN_FILL = 0.18      # glazing evidence must fill at least this share of the box to be trusted
TIGHTEN_LINE_SHARE = 0.30    # a row/column counts as glazing if it holds this share of the peak evidence
TIGHTEN_MIN_KEEP = 0.45      # never shrink a side of the box below this share of the original


def _glazing_keep(op, sem, shape):
    """Share of a Window box (width, height) that the glazing evidence occupies, or None if untrusted."""
    if sem is None or op.kind != "Window" or not op.observed:
        return None
    h, w = shape
    x0, x1 = max(0, int(op.x0)), min(w, int(np.ceil(op.x1)))
    y0, y1 = max(0, int(op.y0)), min(h, int(np.ceil(op.y1)))
    if x1 - x0 < 6 or y1 - y0 < 6:
        return None
    glass = (sem.window_prob[y0:y1, x0:x1] + sem.door_prob[y0:y1, x0:x1]) >= 0.5
    if glass.mean() < TIGHTEN_MIN_FILL:
        return None
    cols, rows = glass.mean(axis=0), glass.mean(axis=1)
    cx = np.flatnonzero(cols >= TIGHTEN_LINE_SHARE * cols.max())
    cy = np.flatnonzero(rows >= TIGHTEN_LINE_SHARE * rows.max())
    keep_w, keep_h = (cx[-1] - cx[0] + 1) / (x1 - x0), (cy[-1] - cy[0] + 1) / (y1 - y0)
    return float(np.clip(keep_w, TIGHTEN_MIN_KEEP, 1.0)), float(np.clip(keep_h, TIGHTEN_MIN_KEEP, 1.0))


def tighten_openings(openings, sem, shape):
    """Shrink Window boxes to the glazing the photo shows, leaving exposed wall around them.

    Bays are discovered from column statistics, so boxes tend to span the whole bay. The ratio is the
    median over a structural column (same centre) for width and over a floor row for height, applied
    about each box centre, so aligned columns, lintels and sills stay aligned.
    """
    keeps = [(op, _glazing_keep(op, sem, shape)) for op in openings]
    keeps = [(op, k) for op, k in keeps if k is not None]
    if not keeps:
        return 0
    cols = []
    for op, (kw, kh) in sorted(keeps, key=lambda t: t[0].cx):
        if cols and abs(op.cx - cols[-1][-1][0].cx) <= max(2.0, 0.35 * op.w):
            cols[-1].append((op, kw, kh))
        else:
            cols.append([(op, kw, kh)])
    ratio_w = {}
    for col in cols:
        m = float(np.median([kw for _, kw, _ in col]))
        for op, _, _ in col:
            ratio_w[id(op)] = m
    rows = {}
    for op, (kw, kh) in keeps:
        rows.setdefault(op.floor_idx, []).append(kh)
    changed = 0
    for op, _ in keeps:
        rw = ratio_w[id(op)]
        rh = float(np.median(rows[op.floor_idx]))
        if rw > 0.97 and rh > 0.97:
            continue
        cx, cy = 0.5 * (op.x0 + op.x1), 0.5 * (op.y0 + op.y1)
        hw, hh = 0.5 * (op.x1 - op.x0) * rw, 0.5 * (op.y1 - op.y0) * rh
        op.x0, op.x1, op.y0, op.y1 = cx - hw, cx + hw, cy - hh, cy + hh
        changed += 1
    return changed


PRUNE_EVIDENCE = 0.05   # mean window/door/balcony probability under which a box has no glazing evidence
PRUNE_WALL = 0.75       # mean wall probability above which the box area is plain wall
PRUNE_VISIBLE = 0.60    # share of the box that must be seen by at least one camera
PRUNE_COLOR = 24.0      # max RGB distance between the box mean and the plain wall colour
PRUNE_TEXTURE = 16.0    # max grey-level spread inside the box (a window has frame/glass contrast)


def prune_unsupported(openings, weights, shape, sem, rgb=None):
    """Drop Window boxes that sit on visible, plain wall: negative evidence beats lattice completion.

    A box is removed only when it is well observed, the segmentation finds no glazing in it and finds
    wall instead. Hidden or occluded boxes are never touched here, so context fill still works.
    """
    if sem is None or weights is None or len(openings) == 0:
        return 0
    h, w = shape
    seen = weights.sum(axis=0) > 0
    glaze = sem.window_prob + sem.door_prob + sem.balcony_prob
    wall_rgb = gray = None
    if rgb is not None:
        sure = (sem.wall_prob > 0.85) & seen
        if int(sure.sum()) > 200:
            wall_rgb = np.median(rgb[sure].astype(np.float32), axis=0)
            gray = cv2.cvtColor(np.clip(rgb, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
    keep = []
    for op in openings:
        if op.kind == "Window":
            x0, x1 = max(0, int(op.x0)), min(w, int(np.ceil(op.x1)))
            y0, y1 = max(0, int(op.y0)), min(h, int(np.ceil(op.y1)))
            if x1 - x0 >= 4 and y1 - y0 >= 4:
                if (seen[y0:y1, x0:x1].mean() >= PRUNE_VISIBLE and glaze[y0:y1, x0:x1].mean() < PRUNE_EVIDENCE
                        and sem.wall_prob[y0:y1, x0:x1].mean() > PRUNE_WALL):
                    if wall_rgb is None:
                        continue
                    box = rgb[y0:y1, x0:x1].astype(np.float32)
                    vis = seen[y0:y1, x0:x1]
                    if (np.linalg.norm(box[vis].mean(axis=0) - wall_rgb) < PRUNE_COLOR
                            and float(gray[y0:y1, x0:x1][vis].std()) < PRUNE_TEXTURE):
                        continue
        keep.append(op)
    removed = len(openings) - len(keep)
    openings[:] = keep
    return removed


DEDUP_OVERLAP = 0.45   # share of the smaller opening covered by another one before one is dropped


def dedupe_openings(openings):
    """Drop an opening that mostly lies on top of a better-supported one (observed, then confident, then larger)."""
    order = sorted(range(len(openings)), key=lambda i: (
        not openings[i].observed, -float(getattr(openings[i], "confidence", 0.0) or 0.0),
        -(openings[i].x1 - openings[i].x0) * (openings[i].y1 - openings[i].y0)))
    kept = []
    drop = set()
    for i in order:
        a = openings[i]
        dup = False
        for j in kept:
            b = openings[j]
            ix = min(a.x1, b.x1) - max(a.x0, b.x0)
            iy = min(a.y1, b.y1) - max(a.y0, b.y0)
            if ix <= 0 or iy <= 0:
                continue
            small = min((a.x1 - a.x0) * (a.y1 - a.y0), (b.x1 - b.x0) * (b.y1 - b.y0))
            if small > 0 and ix * iy / small > DEDUP_OVERLAP:
                dup = True
                break
        if dup:
            drop.add(i)
        else:
            kept.append(i)
    if drop:
        openings[:] = [o for k, o in enumerate(openings) if k not in drop]
    return len(drop)


COLUMN_TOL_M = 0.35   # openings whose centres lie within this distance share one vertical axis


def align_columns(openings, shape, length):
    """Give stacked openings of one column a common centre line (storeys stack on one axis).

    Per-box edge snapping on a sharper canvas lets stacked windows drift sideways by a few
    centimetres; the median centre of the column is the structural truth, widths stay untouched.
    """
    h, w = shape
    px_m = w / max(length, 1.0)
    tol = COLUMN_TOL_M * px_m
    ops = sorted((o for o in openings if o.kind in ("Window", "Balcony")), key=lambda o: (o.x0 + o.x1) / 2)
    cols = []
    for o in ops:
        c = (o.x0 + o.x1) / 2
        if cols and abs(c - float(np.mean([(q.x0 + q.x1) / 2 for q in cols[-1]]))) < tol:
            cols[-1].append(o)
        else:
            cols.append([o])
    moved = 0
    for col in cols:
        if len(col) < 2:
            continue
        med = float(np.median([(q.x0 + q.x1) / 2 for q in col]))
        for q in col:
            shift = med - (q.x0 + q.x1) / 2
            if abs(shift) > 1e-6:
                q.x0 += shift
                q.x1 += shift
                moved += 1
    return moved


def refine(openings,face,cams,weights,shape,height,sem,offset_at):
    h,w = shape
    import os
    if os.environ.get("V2_PRUNE","1") == "1":
        prune_unsupported(openings, weights, shape, sem, rgb=getattr(sem, "fused_rgb", None))
    if os.environ.get("V2_TIGHTEN","1") == "1":
        tighten_openings(openings, sem, shape)
    # First run DP (Viterbi) per-floor style solver along every vertical structural stack!
    solve_vertical_styles_dp(openings, face, shape, sem)
    for op in openings:
        op.panes,op.has_transom = 1,False
        if not op.observed:
            continue
        roi = np.s_[max(0,int(op.y0)):int(op.y1),max(0,int(op.x0)):int(op.x1)]
        if weights[:,roi[0],roi[1]].size == 0:
            continue
        scores = weights[:,roi[0],roi[1]].mean((1,2))
        off = offset_at(face,op.cx/w,1-op.cy/h)
        samples = []
        for i in np.argsort(-scores)[:3]:
            if scores[i]<=0 or (weights[i][roi]>0).mean()<.62:
                continue
            rgb = patch(face,cams[i],op,shape,height,off)
            if rgb is not None:
                samples.append(rgb)
        if not samples:
            continue
        samples.sort(key=lambda im:-im.size)
        rgb = samples[0].astype(np.float32)
        gray = cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
        lines = [divisions(cv2.cvtColor(x,cv2.COLOR_RGB2GRAY)) for x in samples]
        op.dividers = tuple(x for x in lines[0] if len(lines)==1 or
                            any(abs(x-y)<.065 for row in lines[1:] for y in row))
        op.transom = next((x for x in divisions(gray.T) if x<.48),None)
        edge = np.concatenate([rgb[0],rgb[-1],rgb[:,0],rgb[:,-1]])
        neutral = edge[(np.ptp(edge,axis=1)<32)&(edge.mean(1)>75)]
        if len(neutral)>len(edge)*.35:
            op.frame_rgb = np.median(neutral,axis=0)
        if op.kind == "Balcony":
            near = [r.offset_m for r in face.relief_sections if r.u0<=op.cx/w<=r.u1
                    and min(abs(r.v0-(1-op.cy/h)),abs(r.v1-(1-op.cy/h)))<op.h/h]
            if near:
                op.projection = float(np.clip(max(near)-off+.45,.45,1.8))
            profile = np.median(gray,axis=1)
            lo,hi = int(.53*len(profile)),int(.83*len(profile))
            edge = lo+int(np.argmax(np.abs(np.gradient(profile))[lo:hi]))
            if abs(np.gradient(profile)[edge])>12:
                op.panel_fraction = 1-edge/len(profile)
            strip = rgb[edge+1:]
            pixels = strip[~foliage_mask(strip)]
            if len(pixels)>8:
                op.parapet_rgb = np.median(pixels,axis=0)
        # Compare simple rendered glazing hypotheses against the actual crop.
        inner = rgb[2:max(3,int(len(rgb)*.62)),2:-2]
        if inner.size:
            colors = np.percentile(inner,[20,35,50],axis=(0,1))
            candidates = [c for c in colors if 25<c.mean()<155 and np.ptp(c)<65]
            if candidates:
                op.glass_rgb = min(candidates,key=lambda c:np.minimum(abs(inner-c),45).mean())
        if op.kind == "Window":
            optimize_glazing(rgb,op)


def material(rgb,mask,original,weights):
    """Estimate exposure per camera with a scalar, retaining material hue."""
    colors = []
    for im,wt in zip(original,weights):
        valid = mask & (wt>0)
        if valid.sum()<80:
            continue
        px = im[valid].astype(float)
        good = (px.min(1)>40)&(px.max(1)<248)
        if good.sum()<48:
            continue
        px = px[good]
        gain = np.clip(np.median(rgb[valid][good].mean(1)/px.mean(1)),.86,1.14)
        colors.append(np.percentile(px,60,axis=0)*gain)
    if not colors:
        return None
    return np.median(colors,axis=0)


def extract_material_palette(building):
    """Build distinct per-building architectural material identities (never mixed into one average)."""
    palette: dict[str, list[int]] = {}
    faces = building.facades or []
    elems = building.facade_elements or []

    w_cols = [np.asarray(f.main_color_rgb, dtype=np.float32) for f in faces if f.main_color_rgb and (f.coverage or 0.0) >= 0.20]
    if not w_cols:
        w_cols = [np.asarray(f.main_color_rgb, dtype=np.float32) for f in faces if f.main_color_rgb]
    if w_cols:
        body = np.median(w_cols, axis=0)
        palette["wall_body"] = np.clip(np.rint(body), 0, 255).astype(int).tolist()
        palette["recessed_wall"] = np.clip(np.rint(body * 0.76), 0, 255).astype(int).tolist()

    crown_cols = []
    for f in faces:
        for p in (f.pieces or []):
            if p.v1 >= 0.99 and 0.58 <= p.v0 <= 0.94 and f.main_color_rgb:
                c = np.asarray(p.color_rgb, dtype=np.float32)
                if float(np.linalg.norm(c - np.asarray(f.main_color_rgb, dtype=np.float32))) >= 20.0:
                    crown_cols.append(c)
    if crown_cols:
        palette["crown"] = np.clip(np.rint(np.median(crown_cols, axis=0)), 0, 255).astype(int).tolist()

    cp_cols = [np.asarray(e.color_rgb, dtype=np.float32) for e in elems if "-cornerpil-" in e.id]
    if cp_cols:
        palette["corner_cladding"] = np.clip(np.rint(np.median(cp_cols, axis=0)), 0, 255).astype(int).tolist()

    par_cols = [np.asarray(t.parapet_rgb, dtype=np.float32) for t in (getattr(building, "v2_terraces", None) or [])]
    if not par_cols:
        par_cols = [np.asarray(e.color_rgb, dtype=np.float32) for e in elems if "-balparapet" in e.id]
    if par_cols:
        palette["parapet"] = np.clip(np.rint(np.median(par_cols, axis=0)), 0, 255).astype(int).tolist()

    win_cols = [np.asarray(e.color_rgb, dtype=np.float32) for e in elems if e.family == "window" and e.source == "fitted"]
    if win_cols:
        palette["frame"] = np.clip(np.rint(np.median(win_cols, axis=0)), 0, 255).astype(int).tolist()

    gf_cols = [np.asarray(e.color_rgb, dtype=np.float32) for e in elems if "-plinth-" in e.id]
    if gf_cols:
        palette["ground_cladding"] = np.clip(np.rint(np.median(gf_cols, axis=0)), 0, 255).astype(int).tolist()

    return palette


def optimize_glazing(rgb, op):
    """Coordinate descent on an inset pane rendering with robust color loss."""
    h,w = rgb.shape[:2]
    frame = op.frame_rgb
    best = float("inf")
    inset = .06
    glass = op.glass_rgb
    for step in (.035,.015):
        for fraction in (inset, max(.02,inset-step),min(.14,inset+step)):
            x,y = max(1,round(w*fraction)),max(1,round(h*fraction))
            inner = rgb[y:h-y,x:w-x]
            estimate = np.median(inner.reshape(-1,3),axis=0)
            for candidate in (glass,.5*(estimate+glass)):
                if candidate.mean()>170 or np.ptp(candidate)>70:
                    continue
                model = np.full_like(rgb,frame)
                model[y:h-y,x:w-x] = candidate
                for u in op.dividers:
                    k = int(u*w)
                    model[:,k:k+max(1,w//30)] = frame
                loss = np.minimum(abs(rgb-model),48).mean()+40*abs(fraction-.055)
                if loss<best:
                    best,glass,inset = loss,candidate,fraction
    op.glass_rgb = glass
    op.inset = inset


def extract_terraces_and_voids(openings, face, shape, wall_height_m, offset_at):
    """Build explicit Terrace and ArchitecturalVoid records from refined openings."""
    from .models import ArchitecturalVoid, Terrace

    h, w = shape
    terraces = []
    voids = []
    for op in openings:
        u0 = float(np.clip(op.x0 / max(w, 1), 0.0, 1.0))
        u1 = float(np.clip(op.x1 / max(w, 1), 0.0, 1.0))
        v0 = float(np.clip(1.0 - op.y1 / max(h, 1), 0.0, 1.0))
        v1 = float(np.clip(1.0 - op.y0 / max(h, 1), 0.0, 1.0))
        if u1 <= u0 + 1e-4 or v1 <= v0 + 1e-4:
            continue
        floor_m = v0 * wall_height_m
        ceil_m = v1 * wall_height_m
        h_m = max(0.3, ceil_m - floor_m)
        w_m = (u1 - u0) * face.length
        off = float(offset_at(face, 0.5 * (u0 + u1), 0.5 * (v0 + v1)))

        if op.kind == "Balcony":
            proj = float(np.clip(getattr(op, "projection", 0.90), 0.55, 1.85))
            recess = float(np.clip(min(0.85, 0.25 * w_m), 0.35, 0.85))
            p_frac = float(np.clip(getattr(op, "panel_fraction", 0.34), 0.22, 0.52))
            p_rgb = op.parapet_rgb if op.parapet_rgb is not None else np.array([186, 182, 174], dtype=np.float32)
            terraces.append(Terrace(
                facade_index=face.index,
                u0=round(u0, 4), u1=round(u1, 4),
                floor_m=round(floor_m, 3), ceiling_m=round(ceil_m, 3),
                front_depth_m=round(off + proj, 3),
                back_depth_m=round(off - recess, 3),
                slab_thickness_m=0.18,
                soffit_m=round(max(0.0, floor_m - 0.18), 3),
                parapet_height_m=round(p_frac * h_m, 3),
                parapet_thickness_m=0.14,
                parapet_rgb=np.clip(np.rint(p_rgb), 0, 255).astype(int).tolist(),
                enclosed=bool(getattr(op, "is_enclosed_loggia", False)),
                confidence=round(float(op.confidence), 3),
            ))
            voids.append(ArchitecturalVoid(
                facade_index=face.index,
                boundary_uv=[[round(u0, 4), round(v0, 4)], [round(u1, 4), round(v0, 4)],
                             [round(u1, 4), round(v1, 4)], [round(u0, 4), round(v1, 4)]],
                recess_m=round(recess, 3),
                through=False,
                confidence=round(float(op.confidence), 3),
            ))
        elif getattr(op, "arch_rise", 0.0) > 0.0:
            # Arched ground-floor portal / arcade void (arched ground-floor arcade openings).
            rise_v = min(0.45 * (v1 - v0), float(op.arch_rise) * (v1 - v0))
            spring_v = v1 - rise_v
            pts = [[round(u0, 4), round(v0, 4)], [round(u1, 4), round(v0, 4)], [round(u1, 4), round(spring_v, 4)]]
            um, rx = 0.5 * (u0 + u1), 0.5 * (u1 - u0)
            for k in range(1, 8):
                ang = np.pi * k / 8.0
                pts.append([round(um + rx * float(np.cos(ang)), 4), round(spring_v + rise_v * float(np.sin(ang)), 4)])
            pts.append([round(u0, 4), round(spring_v, 4)])
            is_ground = v0 < 0.08
            voids.append(ArchitecturalVoid(
                facade_index=face.index,
                boundary_uv=pts,
                recess_m=round(min(2.2, max(0.85, 0.42 * w_m)), 3),
                through=bool(is_ground and w_m >= 2.2),
                confidence=round(float(op.confidence), 3),
            ))
    return terraces, voids
