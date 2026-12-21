"""Per-camera comparison boards for one building: photo | render edges over photo | render.
Views stay separate. The overlay draws render edges only; no pixels are averaged.

python -m tools.reonski_compare <fid> <osm_int> <stage> [prev_stage] [cams=all|i,j,k]
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops
from tools.family_cycle import family, site_record, location, review_base, address

def edges(render, size):
    g = render.convert("L").resize(size).filter(ImageFilter.FIND_EDGES)
    return g.point(lambda v: 255 if v > 38 else 0)

def board(fid, num, stage, prev=None, cams=None):
    model = family(fid)
    views = site_record(model, num)['views']
    root = location(fid, num)
    idx = cams if cams is not None else range(len(views))
    font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 16)
    cols = 4 if prev is not None else 3
    W, H = 480, 270
    out = Image.new("RGB", (cols*W, len(idx)*(H+22)), "#152337")
    for r, i in enumerate(idx):
        photo = Image.open(views[i][0]).convert("RGB").resize((W, H))
        ren = Image.open(root/f"{stage}_{i}.jpg").convert("RGB").resize((W, H))
        over = photo.copy()
        red = Image.new("RGB", (W, H), "#ff2040")
        over.paste(red, mask=edges(ren, (W, H)))
        y = r*(H+22)
        ImageDraw.Draw(out).text((6, y+2), f"{address(fid,num)}  cam {i:02}  frame {Path(views[i][0]).name[:4]}  brg {views[i][3]}  pass {stage}", fill="white", font=font)
        tiles = [photo, over, ren] + ([Image.open(root/f"{prev}_{i}.jpg").convert("RGB").resize((W, H))] if prev is not None else [])
        for k, t in enumerate(tiles):
            out.paste(t, (k*W, y+22))
    dst = review_base(fid)/f"compare{fid}_{num}_{stage}.jpg"
    out.save(dst, quality=90)
    print(dst)

if __name__ == "__main__":
    a = sys.argv[1:]
    fid, num, stage = map(int, a[:3])
    prev = int(a[3]) if len(a) > 3 and a[3] != "-" else None
    cams = [int(x) for x in a[4].split(",")] if len(a) > 4 else None
    board(fid, num, stage, prev, cams)
