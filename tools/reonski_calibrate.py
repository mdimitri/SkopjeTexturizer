"""Joint camera and envelope registration from hand-measured corner observations.

Observations (photogrammetry/surveys/reonski_centar/calib<fid>.json):
  {"<num>": {"plan": [w, d] (optional), "obs": {"<cam>": [[corner, kind, a, b], ...]}}}
corner in A(-x,-z) B(+x,-z) C(+x,+z) D(-x,+z); kind "v" = vertical edge crosses row a at column b,
"t" = roof corner at pixel (a, b), "b" = ground corner at pixel (a, b), "y" = a storey line at
height a metres on corner crossing column... (reserved).
Unknowns: building offset sx, sz and parapet height h; per pano position dx, dz, dheading, dpitch.
Priors keep camera shifts near the metadata (3 m, 3 deg, 2 deg) and the plan near OSM (2 m).
Writes the solution beside the observations and prints per-observation residuals in pixels.
python -m tools.reonski_calibrate <fid> [num]
"""
import json, math, sys
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
from tools.family_cycle import family, site_record, camera
from tools.reonski_pose import project

CORNER = {"A": (-1, -1), "B": (1, -1), "C": (1, 1), "D": (-1, 1)}

def pano_key(v):
    return f"{v[1]:.6f},{v[2]:.6f}"

def corrected(cam, c, g=(0, 1)):
    """Per-pano shift c and survey-wide pitch bias / vertical fov scale g."""
    x, y, z, hd, pt, fov = cam
    return [x+c[0], y, z+c[1], hd+c[2], pt+c[3]+g[0], fov*g[1]]

def solve(fid, num, spec, h0):
    model = family(fid)
    key, w, d, n, deg = getattr(model, "OSM", model.PLANS)[num]
    rec = site_record(model, num)
    views = rec["views"]
    obs = {int(k): v for k, v in spec["obs"].items()}
    keys = sorted({pano_key(views[i]) for i in obs})
    def unpack(p):
        return p[:3], p[3:5], {k: p[7+4*j:11+4*j] for j, k in enumerate(keys)}, p[5:7]
    def residuals(p, report=False):
        (sx, sz, h), g, cams, (W, D) = unpack(p)
        res, rows = [], []
        for i, items in obs.items():
            cam = corrected(camera(rec, deg, views[i]), cams[pano_key(views[i])], g)
            for corner, kind, a, b in items:
                cx, cz = CORNER[corner]
                X, Z = sx+cx*W/2, sz+cz*D/2
                uv, dep = project(cam, [(X, 0, Z), (X, h, Z)])
                if kind == "v":
                    (u0, v0), (u1, v1) = uv
                    t = (a-v0)/(v1-v0)
                    r = [u0+t*(u1-u0)-b]
                elif kind == "t":
                    r = list(uv[1]-[a, b])
                else:
                    r = list(uv[0]-[a, b])
                res += r
                rows.append((i, corner, kind, [round(float(x), 1) for x in r]))
        os_ = spec.get("offset_sigma", 2)   # loosen where the mapped outline is known to be misplaced
        prior = [sx/os_, sz/os_]
        ps_m, ps_d = spec.get("pano_sigma", [3, 3])   # tighten where a far-off outline lets panos absorb the offset
        for c in cams.values():
            prior += [c[0]/ps_m, c[1]/ps_m, c[2]/ps_d, c[3]/1]
        pw, pd, ps = spec.get("plan_prior", [w, d, 1.5])
        gb, gs = spec.get("pitch_prior", [0, 6])
        prior += [(g[0]-gb)/gs, (g[1]-1)/.05, (W-pw)/ps, (D-pd)/ps]
        if "height_prior" in spec:   # a sibling's registered cornice height, for blocks seen only from afar
            hp, hs = spec["height_prior"]
            prior.append((h-hp)/hs)
        res = np.array(res)/4.0  # 4 px measurement sigma
        out = np.concatenate([res, prior])
        return (out, rows) if report else out
    p0 = np.zeros(7+4*len(keys)); p0[2] = h0; p0[4] = 1; p0[5:7] = w, d
    sol = least_squares(residuals, p0, loss="soft_l1")
    _, rows = residuals(sol.x, True)
    (sx, sz, h), g, cams, (W, D) = unpack(sol.x)
    rms = math.sqrt(np.mean([x*x for r in rows for x in r[3]]))
    print(f"{num}: offset {sx:+.2f},{sz:+.2f} m  height {h:.2f} m  plan {W:.2f} x {D:.2f} (OSM {w:.2f} x {d:.2f})  pitch bias {g[0]:+.2f}  fov x{g[1]:.3f}  rms {rms:.1f} px")
    for k, c in cams.items():
        print("  pano", k, "shift", [round(float(x), 2) for x in c])
    for r in rows:
        print("   ", r)
    return dict(offset=[round(float(sx), 3), round(float(sz), 3)], height=round(float(h), 3), rms=round(rms, 2),
                plan=[round(float(W), 3), round(float(D), 3)], pitch_bias=round(float(g[0]), 3), fov_scale=round(float(g[1]), 4),
                cams={k: [round(float(x), 3) for x in c] for k, c in cams.items()})

if __name__ == "__main__":
    fid = int(sys.argv[1])
    path = Path(f"photogrammetry/surveys/reonski_centar/calib{fid}.json")
    spec = json.loads(path.read_bytes())
    only = sys.argv[2] if len(sys.argv) > 2 else None
    for num, s in spec.items():
        if num.startswith("_") or only and num != only:continue
        s["solution"] = solve(fid, int(num), s, s.get("h0", 30))
    path.write_text(json.dumps(spec, indent=1)+"\n", encoding="utf8")
