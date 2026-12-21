"""Full-size photo/render pairs for close inspection, optionally cropped to a region of the photo.
python -m tools.reonski_pair <fid> <num> <stage> <cam> [x0,y0,x1,y1 in 1280x720 photo px] [prev]"""
import sys
from pathlib import Path
from PIL import Image
from tools.family_cycle import family, site_record, location, review_base

def pair(fid, num, stage, cam, box=None, prev=None):
    m = family(fid)
    v = site_record(m, num)['views'][cam]
    ph = Image.open(v[0]).convert("RGB").resize((1280, 720))
    ims = [ph]+[Image.open(location(fid, num)/f"{s}_{cam}.jpg").convert("RGB").resize((1280, 720)) for s in ([prev] if prev else [])+[stage]]
    if box:
        ims = [i.crop(box) for i in ims]
    W, H = ims[0].size
    sc = min(1.0, 1900/(W*len(ims)))
    ims = [i.resize((int(W*sc), int(H*sc))) for i in ims]
    out = Image.new("RGB", (sum(i.width for i in ims), ims[0].height))
    x = 0
    for i in ims:
        out.paste(i, (x, 0)); x += i.width
    dst = review_base(fid)/f"pair{fid}_{num}_{stage}_{cam}.jpg"
    out.save(dst, quality=92); print(dst)

if __name__ == "__main__":
    a = sys.argv[1:]
    box = tuple(map(int, a[4].split(","))) if len(a) > 4 and a[4] != "-" else None
    pair(*map(int, a[:4]), box, int(a[5]) if len(a) > 5 else None)
