"""North-up satellite overview with every inventory footprint and camera. Local renders only."""
import json, math, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

TILES = Path('satellite/tiles')

def mosaic_px():
    meta = json.loads(next(TILES.glob('mosaic*.json')).read_bytes())
    gx, gy = meta['origin_global_px']
    scale = 2**meta['zoom']*meta['tile_size']
    def px(lat, lon):
        x = (180+lon)/360*scale-gx
        y = (1-math.asinh(math.tan(math.radians(lat)))/math.pi)*scale/2-gy
        return x, y
    return px

def crop(lat, lon, half):
    """North-up crop (2*half px square) centred on lat/lon from L0 tiles."""
    px = mosaic_px()
    x, y = map(int, px(lat, lon))
    im = Image.new("RGB", (2*half, 2*half))
    for i in range((x-half)//512, (x+half)//512+1):
        for j in range((y-half)//512, (y+half)//512+1):
            p = TILES/f'L0/{j}_{i}.jpg'
            if p.exists():
                im.paste(Image.open(p), (i*512-x+half, j*512-y+half))
    return im, (x-half, y-half)

def sitemap(survey, out, cams=True):
    d = json.loads(Path(f'photogrammetry/surveys/{survey}/inventory.json').read_bytes())
    b = d['buildings']
    lats = [p[0] for r in b.values() for p in r['polygon']]
    lons = [p[1] for r in b.values() for p in r['polygon']]
    px = mosaic_px()
    x0, y1 = px(min(lats), min(lons)); x1, y0 = px(max(lats), max(lons))
    cx, cy = (x0+x1)/2, (y0+y1)/2
    half = int(max(x1-x0, y1-y0)/2+80)
    im, (ox, oy) = crop(*(lambda: (sum(lats)/len(lats), sum(lons)/len(lons)))(), half)
    # recompute with exact centre used by crop
    lat_c, lon_c = sum(lats)/len(lats), sum(lons)/len(lons)
    dr = ImageDraw.Draw(im)
    font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 15)
    def P(lat, lon):
        x, y = px(lat, lon); return x-ox, y-oy
    dr.line([P(*p) for p in d['boundary']]+[P(*d['boundary'][0])], fill='#ffcc00', width=2)
    for k, r in b.items():
        dr.line([P(*p) for p in r['polygon']], fill='#ff3355', width=3)
        if cams:
            for v in r['views']:
                x, y = P(v[1], v[2]); dr.ellipse((x-2, y-2, x+2, y+2), fill='#33ddff')
    for k, r in b.items():
        x, y = P(*r['center'])
        t = r['tags'].get('addr:housenumber', k[4:])
        dr.text((x-12, y-8), t, fill='white', font=font, stroke_width=2, stroke_fill='black')
    im.save(out, quality=92)
    print(out, im.size)

if __name__ == '__main__':
    sitemap(sys.argv[1], sys.argv[2])
