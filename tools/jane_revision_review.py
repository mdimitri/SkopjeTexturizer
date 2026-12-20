"""Audit opt-in revisions without writing into approved GLB packages."""
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from tempfile import TemporaryDirectory
from pathlib import Path
import json
from tools.jane_fourth import sites
from tools.family_cycle import base,rc
from tools.review_legacy_f import brick,core,frame,gallery
from tools.check_jane_attachments import isolated

def models():
    for num,key,w,d,n,deg,build,*_ in sites():
        limits=((54,128),(44,88),(6,15)) if num=='71A' else (
            ((32,95),(16,36),(3,12)) if num in ('111','109A','113') else
            ((20,48),(19,40),(7,27)) if num in ('65','63','61') else
            ((15,48),(15,40),(5,24)) if num in ('27','29') else
            ((34,80),(19,34),(5,18)))
        yield num,base/'fourth'/num,build,4,limits
    from functools import partial
    for module,plans,limits in [(brick,brick.plans,((16,52),(17,44),(6,30))),
            (core,core.PLANS,((42,124),(18,30),(4,14))),
            (frame,frame.PLANS,((45,135),(19,42),(5,19))),
            (gallery,gallery.PLANS,((32,110),(16,36),(5,18)))]:
        for num in plans:
            yield str(num),base/'legacyf'/str(num),partial(module.build,num),5 if module is brick else 4,limits

def audit(job):
    num,folder,build,stage,opts=job
    rows=build(stage=stage,**opts)
    with TemporaryDirectory() as temp:
        path=Path(temp)/f'pass{stage}.glb'
        meta=rc.export(path,rows)
        raw=path.read_bytes()
    info=rc.verify(raw,dict(boxes=rows,asset=meta))
    if not opts:
        if raw!=(folder/path.name).read_bytes():raise ValueError((num,stage,'stale review GLB'))
        if rows==build(stage=stage-1):raise ValueError((num,stage,'unchanged'))
        warnings=isolated(rows,details=True)
        if warnings:raise ValueError((num,'inspect fixtures',len(warnings),warnings[0][:8]))
    return dict(number=num,stage=stage,settings=opts,triangles=meta['triangles'],channels=info['count'])

if __name__=='__main__':
    jobs=[]
    for num,folder,build,stage,limits in models():
        jobs.append((num,folder,build,stage,{}))
        for w,d,n,c in product(*limits,(0,4)):
            jobs.append((num,folder,build,stage,dict(width=w,depth=d,levels=n,changes=c)))
    with ThreadPoolExecutor(4) as pool:
        results=[]
        for i,row in enumerate(pool.map(audit,jobs)):
            results.append(row)
            if i%17==0:print(i,row['number'],row['channels'],flush=True)
    (base/'older_revision_checks.json').write_text(json.dumps(results,indent=2))
    print(len(results),'checks')
