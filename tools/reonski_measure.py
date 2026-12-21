"""Back-project pixels from a registered camera onto a building face.

Returns (u, y): u is metres along the face, left to right seen from outside, measured from
the face centre; y is height above ground. Uses the calibrated camera and plan offset.
python -m tools.reonski_measure <fid> <num> <cam> <face j> "x,y;x,y;..."
"""
import math, sys
import numpy as np
from tools.family_cycle import family, site_record

def ray(cam, px, py, W=1280, H=720):
    x, y, z, heading, pitch, fov = cam
    hy, pt = math.radians(-heading), math.radians(pitch)
    Ry = np.array([[math.cos(hy), 0, math.sin(hy)], [0, 1, 0], [-math.sin(hy), 0, math.cos(hy)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(pt), -math.sin(pt)], [0, math.sin(pt), math.cos(pt)]])
    t = math.tan(math.radians(fov)/2)
    d = np.array([(2*px/W-1)*t*W/H, (1-2*py/H)*t, -1.0])
    return np.array([x, y, z]), (Ry @ Rx) @ d

def measure(fid, num, cam_i, j, pts):
    m = family(fid)
    rec = site_record(m, num)
    cam = m.camera(num, rec['views'][cam_i])
    _, w, d, n, _ = m.PLANS[num]
    sx, sz = m.solved(num).get("offset", [0, 0])
    # face plane: centre and outward normal, u axis to the right seen from outside
    centre = {0: (0, d/2), 1: (w/2, 0), 2: (0, -d/2), 3: (-w/2, 0)}[j]
    normal = {0: (0, 1), 1: (1, 0), 2: (0, -1), 3: (-1, 0)}[j]
    uax = {0: (1, 0), 1: (0, -1), 2: (-1, 0), 3: (0, 1)}[j]
    c = np.array([sx+centre[0], 0, sz+centre[1]]); nrm = np.array([normal[0], 0, normal[1]]); ua = np.array([uax[0], 0, uax[1]])
    out = []
    for px, py in pts:
        o, r = ray(cam, px, py)
        t = (c-o) @ nrm / (r @ nrm)
        p = o+t*r
        out.append((round(float((p-c) @ ua), 2), round(float(p[1]), 2)))
    return out

if __name__ == "__main__":
    fid, num, cam_i, j = map(int, sys.argv[1:5])
    pts = [tuple(map(float, s.split(","))) for s in sys.argv[5].split(";")]
    for p, r in zip(pts, measure(fid, num, cam_i, j, pts)):
        print(p, "->", r)
