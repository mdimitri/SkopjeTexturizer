"""Pose hypotheses: draw projected envelope outlines for several plan offsets on one photo.

Reproduces the review renderer camera (three.js YXZ Euler, vertical fov) in Python so that
competing translations, heights and camera corrections can be compared on the source frame
without rerendering. Outlines only; the photo is never blended.
python -m tools.reonski_pose <fid> <num> <cam> [h] [dx,dz;dx,dz;...]
"""
import math, sys
import numpy as np
from PIL import Image, ImageDraw
from tools.family_cycle import family, site_record, camera, review_base

COLORS = ["#ff2040", "#20ff60", "#2080ff", "#ffd020", "#ff40ff", "#40ffff"]

def project(cam, pts, W=1280, H=720):
    x, y, z, heading, pitch, fov = cam
    hy, px = math.radians(-heading), math.radians(pitch)
    Ry = np.array([[math.cos(hy), 0, math.sin(hy)], [0, 1, 0], [-math.sin(hy), 0, math.cos(hy)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(px), -math.sin(px)], [0, math.sin(px), math.cos(px)]])
    R = Ry @ Rx
    c = (np.asarray(pts, float) - [x, y, z]) @ R
    t = math.tan(math.radians(fov)/2)
    d = -c[:, 2]
    u = (c[:, 0]/d/(t*W/H)+1)/2*W
    v = (1-c[:, 1]/d/t)/2*H
    return np.stack([u, v], 1), d

def outline(dr, cam, w, d, h, dx, dz, color, rot=0.0):
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    corners = [(sx*w/2, sz*d/2) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    corners = [(dx+c*a+s*b, dz-s*a+c*b) for a, b in corners]
    pts = [(a, y, b) for a, b in corners for y in (0, h)]
    uv, depth = project(cam, pts)
    if (depth <= .5).any():
        return
    P = [tuple(p) for p in uv]
    for k in range(4):
        dr.line([P[2*k], P[2*k+1]], fill=color, width=2)
        dr.line([P[2*k+1], P[2*((k+1) % 4)+1]], fill=color, width=2)
        dr.line([P[2*k], P[2*((k+1) % 4)]], fill=color, width=1)

def hypotheses(fid, num, cam_i, h, offsets, out=None, plan=None):
    model = family(fid)
    key, w, d, n, deg = model.PLANS[num]
    if plan: w, d = plan
    rec = site_record(model, num)
    v = rec['views'][cam_i]
    cam = camera(rec, deg, v)
    im = Image.open(v[0]).convert("RGB")
    dr = ImageDraw.Draw(im)
    for k, o in enumerate(offsets):
        outline(dr, cam, w, d, h, o[0], o[1], COLORS[k % len(COLORS)], o[2] if len(o) > 2 else 0)
        dr.text((8, 8+16*k), f"{o}", fill=COLORS[k % len(COLORS)])
    dst = out or review_base(fid)/f"pose{fid}_{num}_{cam_i}.jpg"
    im.save(dst, quality=92)
    return dst

if __name__ == "__main__":
    fid, num, cam_i = map(int, sys.argv[1:4])
    h = float(sys.argv[4]) if len(sys.argv) > 4 else 30
    offs = [tuple(map(float, s.split(","))) for s in sys.argv[5].split(";")] if len(sys.argv) > 5 else [(0, 0)]
    print(hypotheses(fid, num, cam_i, h, offs))
