"""Audit local family review meshes, lighting and variants. Assemble comparison boards."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from itertools import product
import json
import sys
from PIL import Image, ImageDraw, ImageFont
from tools.family_cycle import base, data, location, family, paste
from tools.verify_paired_towers import test_model

LIMITS = {
    11: ((48,140),(16,36),(5,25)),
    12: ((14,48),(14,40),(3,18)),
    13: ((16,70),(14,45),(4,30)),
    14: ((14,54),(10,38),(3,20)),
    15: ((19,130),(13,36),(3,20)),
    16: ((14,48),(14,40),(4,25)),
    17: ((20,130),(14,36),(3,20)),
    18: ((14,48),(14,40),(4,25)),
    19: ((16,52),(16,42),(4,24)),
}


def audit(fid):
    model = family(fid)
    final = 3 if fid in (17,18,19) else 4
    variants = [dict(width=w, depth=d, levels=n, changes=c)
                for w,d,n,c in product(*LIMITS[fid], (0,4))]
    jobs = [(num,stage,{}) for num in model.PLANS for stage in range(1,final+1)]
    jobs.extend((num,final,v) for num in model.PLANS for v in variants)
    results = [None]*len(jobs)
    with ThreadPoolExecutor(4) as pool:
        pending = {pool.submit(test_model,job,model.build,location(fid,job[0])):i
                   for i,job in enumerate(jobs)}
        for completed,future in enumerate(as_completed(pending),1):
            i = pending[future]
            try:
                result = results[i] = future.result()
            except Exception as exc:
                raise RuntimeError(f"Family {fid}, {jobs[i]}") from exc
            if completed%5==0 or not result["settings"] or completed==len(jobs):
                print(fid,completed,len(jobs),jobs[i][:2],result['triangles'],result['channels'],flush=True)
    for num in model.PLANS:
        hashes = [r['sha256'] for r in results if r['number']==num and not r['settings']]
        if len(set(hashes)) != final:
            raise ValueError(f"Unchanged stage for {num}")
    (base/f'family{fid}_checks.json').write_text(json.dumps(results,indent=2))


def boards(ids):
    entries = [(fid,num) for fid in ids for num in family(fid).PLANS]
    font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf",21)
    for mode in ('street','above','rounds'):
        full = Image.new("RGB",(1536,354*len(entries)),"#122137")
        draw = ImageDraw.Draw(full)
        for j,(fid,num) in enumerate(entries):
            model = family(fid)
            key,w,d,n,deg = model.PLANS[num]
            views = data[key]['views']
            count = len(views)
            root = location(fid,num)
            idx = model.VIEWS[num][0]
            y = j*354
            if mode=='street':
                items = [views[idx][0],root/f'4_{idx}.jpg']
                label = f'Camera {idx:02}    /    Photograph and isolated model'
            elif mode=='above':
                tile = Image.open(root/'satellite.jpg').rotate(deg,resample=Image.Resampling.BICUBIC)
                x,z = min(253,int(w*2.7+16)), min(253,int(d*2.7+16))
                items = [tile.crop((255-x,255-z,255+x,255+z)),root/f'4_{count+3}.jpg',root/f'4_{count+4}.jpg']
                if w>2*d:
                    for col,scale in [(1,.56),(2,.75)]:
                        im = Image.open(items[col])
                        dx,dy = (int(s*(1-scale)/2) for s in im.size)
                        items[col] = im.crop((dx,dy,im.width-dx,im.height-dy))
                label = 'Satellite in local axes    /    Plan    /    Aerial'
            else:
                items = [root/f'{stage}_{count}.jpg' for stage in (2,3,4)]
                label = 'From left to right    /    Pass 02    /    Pass 03    /    Pass 04'
            note = '     |     Tree cover, inferred elevations' if num==103 else ''
            draw.text((15,y+5),f'Jane Sandanski {num}    |    Family {fid}    |    {label}{note}',font=font,fill="white")
            span = full.width//len(items)
            for i,image in enumerate(items):
                paste(full,image,span*i,y+34,span,318)
        full.save(base/('refined_'+'_'.join(map(str,ids))+'_'+mode+'.jpg'),quality=95)


if __name__=="__main__":
    ids = list(map(int,sys.argv[1:])) or [11,12,13]
    for fid in ids:
        audit(fid)
    if all(fid in (11,12,13) for fid in ids):boards(ids)
