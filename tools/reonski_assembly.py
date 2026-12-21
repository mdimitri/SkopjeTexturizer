"""Mapped review assembly of Reonski Centar family 201 at each tower's best inspected pass.

Every tower is built from the family recipe in its own registered local frame, then moved into one
shared frame (tower 18's bearing) by its OSM centre; tower 20 also turns by the 2.1 degree difference
of its own OSM bearing. Survey cameras keep their per-pano registration and move with their tower,
so each street frame can be compared with the whole group around it. Review renders only: nothing is
exported to production. python -m tools.reonski_assembly
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from tools.family_cycle import family, rc, review_base, configure_renderer, render_slot, paste, survey_data

FID = 201
BEST = {1563928778: 6, 1563928777: 6, 1563928774: 5, 284497964: 5, 1563928775: 5}
# one or two representative registered frames per tower: (tower, camera index)
FRAMES = [(1563928778, 1), (1563928778, 2), (1563928777, 10), (1563928777, 2), (1563928774, 2),
          (284497964, 8), (1563928775, 1), (1563928775, 0)]


def frame_map(deg_from, deg_to):
    """Linear map of local (x, z) from one tower frame to another (via east/north)."""
    a, b = math.radians(deg_from), math.radians(deg_to)

    def to_world(x, z):
        return math.cos(a)*x-math.sin(a)*z, -math.sin(a)*x-math.cos(a)*z

    def go(x, z):
        e, n = to_world(x, z)
        return math.cos(b)*e-math.sin(b)*n, -math.sin(b)*e-math.cos(b)*n
    return go


def run():
    model = family(FID)
    data = survey_data("reonski_centar")
    ref = model.PLANS[1563928778][4]
    t = math.radians(ref)
    lats = [data[model.PLANS[n][0]]["center"] for n in BEST]
    origin = [sum(p[0] for p in lats)/len(lats), sum(p[1] for p in lats)/len(lats)]
    rows, records, poses, labels = [], [], {}, []
    for num, stage in BEST.items():
        key, w, d, n, deg = model.PLANS[num]
        rec = data[key]
        a, b = rec["center"]
        e, north = (b-origin[1])*82727, (a-origin[0])*111319
        dx, dz = math.cos(t)*e-math.sin(t)*north, -math.sin(t)*e-math.cos(t)*north
        turn = frame_map(deg, ref)

        def place(x, z):
            x, z = turn(x, z)
            return x+dx, z+dz
        for row in model.build(num, stage=stage):
            row = list(row)
            if row[7] == "roofMesh":
                surf = dict(row[11])
                xyz = list(surf["xyz"])
                for i in range(0, len(xyz), 3):
                    xyz[i], xyz[i+2] = place(xyz[i], xyz[i+2])
                surf["xyz"] = xyz
                row[11] = surf
            else:
                row[0], row[2] = place(row[0], row[2])
                ux, uz = turn(math.cos(row[10]), -math.sin(row[10]))
                row[10] = math.atan2(-uz, ux)
            rows.append(row)
        for tower, i in FRAMES:
            if tower != num:
                continue
            view = list(rec["views"][i])
            pose = list(model.camera(num, view))
            pose[0], pose[2] = place(pose[0], pose[2])
            hy = math.radians(-pose[3])
            fx, fz = turn(-math.sin(hy), -math.cos(hy))
            pose[3] = -math.degrees(math.atan2(-fx, -fz))
            poses[id(view)] = pose
            records.append(view)
            labels.append(f"{model.LABELS[num]}   /   camera {i:02}   /   pass {stage}")
    rows.sort(key=lambda r: r[7] == "roofMesh")
    base = review_base(FID)
    root = base/"family201"/"assembly"
    root.mkdir(exist_ok=True, parents=True)
    rc.root = root
    rc.r = dict(center=origin, views=records)
    configure_renderer()
    rc.html = (rc.html.replace("left:-58,right:58,top:58,bottom:-58", "left:-130,right:130,top:130,bottom:-130")
               .replace("far:180", "far:700").replace("34,57,-56", "136,228,-224")
               .replace("PlaneGeometry(370,370)", "PlaneGeometry(1200,1200)").replace(".2,600)", ".2,1500)")
               .replace("mapSize.set(2048,2048)", "mapSize.set(4096,4096)"))
    extra = [[0, 330, .01, None, 0, 44],            # straight down, the whole row
             [95, 120, 150, None, 8, 42],           # high oblique from the south-east
             [-130, 95, -95, None, 8, 44],          # high oblique from the north-west (rear of the row)
             [70, 1.7, 75, None, 14, 62],           # street level from the south-east corner
             [-60, 1.7, -70, None, 14, 62]]         # street level from the north-west
    with render_slot():
        rc.review([9], generator=lambda stage: rows, project=lambda v: poses[id(v)], extra=extra,
                  finish=lambda _: None, capture_canvas=True)
    font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 18)
    count = len(records)
    canvas = Image.new("RGB", (1408, (count+3)*380), "#152337")

    def panel(j, label, items):
        ImageDraw.Draw(canvas).text((12, j*380+4), "Reonski Centar 201   /   " + label, font=font, fill="white")
        for k, it in enumerate(items):
            paste(canvas, it, 704*k, 380*j+27, 704, 352)
    for j in range(count):
        panel(j, labels[j], [records[j][0], root/f"9_{j}.jpg"])
    # satellite at the straight-down render's footprint (vertical fov 44 degrees from 330 m, 16:9, 0.222 m/px)
    from tools.survey_sitemap import crop
    big, _ = crop(origin[0], origin[1], 1100)
    cx, cy, hh = big.width//2, big.height//2, round(330*math.tan(math.radians(22))/.2219)
    tile = big.crop((cx-hh*16//9, cy-hh, cx+hh*16//9, cy+hh))
    panel(count, "Satellite, north up (left); straight-down render in the row frame (right)", [tile, root/f"9_{count}.jpg"])
    panel(count+1, "High obliques: south-east and north-west (rear)", [root/f"9_{count+1}.jpg", root/f"9_{count+2}.jpg"])
    panel(count+2, "Street level between the towers", [root/f"9_{count+3}.jpg", root/f"9_{count+4}.jpg"])
    out = base/"family201_assembly.jpg"
    canvas.save(out, quality=93)
    print(out, flush=True)


if __name__ == "__main__":
    run()
