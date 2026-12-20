"""Audit local family review meshes, lighting and variants. Assemble comparison boards."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from itertools import product
from hashlib import sha256
import json
import sys
from PIL import Image, ImageDraw, ImageFont
from tools.family_cycle import review_base, base, data, location, family, paste
from tools.verify_paired_towers import test_model

LIMITS = {
    29: ((18,125),(18,110),(1,5)),
    30: ((7.5,96),(7,42),(1,12)),
    31: ((22,68),(20,65),(3,15)),
    26: ((14,144),(14,36),(4,20)),
    27: ((32,132),(14,44),(4,24)),
    28: ((32,118),(14,42),(3,15)),
    11: ((48,140),(16,36),(5,25)),
    12: ((14,48),(14,40),(3,18)),
    13: ((16,70),(14,45),(4,30)),
    14: ((14,54),(10,38),(3,20)),
    15: ((19,130),(13,36),(3,20)),
    16: ((14,48),(14,40),(4,25)),
    17: ((20,130),(14,36),(3,20)),
    18: ((14,48),(14,40),(4,25)),
    19: ((16,52),(16,42),(4,24)),
    20: ((19,155),(11,36),(3,20)),
    21: ((32,132),(15,44),(4,24)),
    23: ((20,130),(14,36),(3,20)),
    24: ((32,132),(15,44),(4,24)),
    25: ((25,120),(14,42),(3,15)),
    22: ((60,180),(20,48),(4,18)),
}


def check_survey_frames(fid,model,results,final):
    """Verify final survey rows against the actual camera, renderer and mesh."""
    from tools.family_cycle import camera, configure_renderer, rc, site_record
    configure_renderer()
    total=0
    for row in results:
        if row["stage"]!=final or row["settings"]:continue
        num=row["number"]
        record=site_record(model,num)
        deg=model.PLANS[num][-1]
        folder=location(fid,num)
        path=folder/f"pass{final}.glb"
        digest=sha256(path.read_bytes()).hexdigest()
        meta=dict(name=path.name,triangles=row["triangles"],bytes=path.stat().st_size)
        for i,v in enumerate(record["views"]):
            c=model.camera(num,v) if hasattr(model,"camera") else camera(record,deg,v)
            expected=sha256((str(c)+str(meta)+rc.html+digest).encode()).hexdigest()
            image=folder/f"{final}_{i}.jpg"
            if image.with_suffix(".sha").read_text()!=expected:
                raise ValueError(f"Stale camera preview at {image}")
            with Image.open(image) as preview:preview.verify()
            total+=1
    print(fid,total,"survey camera rows checked",flush=True)


def limits(fid,num):
    if fid>=101:return family(fid).LIMITS[num]
    if fid==22 and num in (108,114):
        return ((14,48),(12,40),(4,18))
    if fid==27 and num in (26,28):return ((14,54),(14,44),(4,24))
    if fid==28 and num in (38,52,56):return ((14,48),(12,36),(3,15))
    if fid==31 and num==488874782:return ((7,17),(10,26),(3,7))
    return LIMITS[fid]


def variants(fid,num):
    widths,depths,levels=limits(fid,num)
    if levels[0]==levels[1]:
        # A one-storey garage cannot exercise two different height extremes.
        # Cover two additional widths to probe changes in bay count instead.
        lo,hi=widths
        widths=(lo,(2*lo+hi)/3,(lo+2*hi)/3,hi)
        levels=(levels[0],)
    return product(widths,depths,levels,(0,4))


def audit(fid,final=None):
    if final is None:final=6 if fid in (20,21,22) else 5 if fid>=23 else 4
    model = family(fid)
    jobs = [(num,stage,{}) for num in model.PLANS for stage in range(1,final+1)]
    jobs.extend((num,final,dict(width=w,depth=d,levels=n,changes=c))
                for num in model.PLANS for w,d,n,c in variants(fid,num))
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
    if fid in (17,18,19) or final>=5:check_survey_frames(fid,model,results,final)
    (review_base(fid)/(f'family{fid}_checks.json' if final==4 else f'family{fid}_stage{final}_checks.json')).write_text(json.dumps(results,indent=2))


def audit_extra(fid):
    from tools.family_cycle import EXTRA_PASS
    model=family(fid)
    selected=EXTRA_PASS.get(fid,())
    if not selected:return
    results=[]
    for num in sorted(selected):
        def check(stage, opts):
            return test_model((num,stage,opts),model.build,location(fid,num))
        native=[check(stage,{}) for stage in range(1,7)]
        if len({r["sha256"] for r in native})!=6:
            raise ValueError(f"Unchanged revision for {num}")
        results.extend(native)
        results.extend(check(6,dict(width=w,depth=d,levels=n,changes=c))
                       for w,d,n,c in variants(fid,num))
    check_survey_frames(fid,model,results,6)
    (review_base(fid)/f'family{fid}_stage6_checks.json').write_text(json.dumps(results,indent=2))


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
        audit_extra(fid)
    if all(fid in (11,12,13) for fid in ids):boards(ids)
