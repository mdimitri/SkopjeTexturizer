"""Photographic refinement on the original camera grids, before decoration."""
import cv2
import numpy as np
from scipy.signal import find_peaks
from .geometry import project_points
from .facade_semantics import foliage_mask


def divisions(gray):
    """Require a narrow, continuous ridge with matching edges on both sides."""
    h,w = gray.shape
    if w < 14 or h < 10:
        return ()
    radius = max(2,round(.055*w))
    mid = gray[h//6:-h//6].astype(float)
    a = mid[:,radius:-radius]
    l,r = a-mid[:,:-2*radius],a-mid[:,2*radius:]
    score = np.maximum(((l>22)&(r>22)).mean(0),((l<-22)&(r<-22)).mean(0))
    peaks,_ = find_peaks(score,height=.63,distance=max(4,w*.21))
    return tuple((x+radius+.5)/w for x in peaks if .18*w<x+radius<.82*w)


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


def refine(openings,face,cams,weights,shape,height,sem,offset_at):
    h,w = shape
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
        if op.kind not in ("Window","Balcony") or sem is None:
            continue
        bal = sem.balcony_prob[roi].mean()
        win = sem.window_prob[roi].mean()
        if win>.4 and bal<.12:
            op.kind = "Window"
        elif bal>.32 and bal>win and op.w*face.length/w>1.25:
            op.kind = "Balcony"
        if op.kind == "Balcony":
            near = [r.offset_m for r in face.relief_sections if r.u0<=op.cx/w<=r.u1
                    and min(abs(r.v0-(1-op.cy/h)),abs(r.v1-(1-op.cy/h)))<op.h/h]
            if near:
                op.projection = float(np.clip(max(near)-off+.45,.45,1.8))
        if op.kind == "Balcony":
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
            # Arched ground-floor portal / arcade void (e.g. Vlae Piramidi ground arches).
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
