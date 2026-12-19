"""Audit per-stage reproducibility and extreme edits. No production writes."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from hashlib import sha256
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from tools.review_paired_towers import PLANS, build, base
from tools.novo_lighting import verify, unpack
from backend.facade_atlas import tower_asset


def test_model(job, generator=build, directory=None):
    num,stage,settings=job
    rows=generator(num,stage=stage,**settings)
    with TemporaryDirectory() as td:
        path=Path(td)/f'pass{stage}.glb'
        meta=tower_asset.export(path,rows)
        raw=path.read_bytes()
    info=verify(raw,dict(boxes=rows,asset=meta))
    if not settings:
        reviewed=(directory or base/f'pair{num}')/path.name
        if raw!=reviewed.read_bytes():
            raise ValueError(f"{num} stage {stage} differs from reviewed GLB")
    return dict(number=num,stage=stage,settings=settings,sha256=sha256(unpack(raw)[1]).hexdigest(),
                triangles=meta["triangles"],channels=info["count"])


def main():
    variants=[dict(width=w,depth=d,levels=n,changes=c)
              for w,d,n,c in product([16,48],[18,40],[5,25],[0,4])]
    jobs=[(num,s,{}) for num in PLANS for s in range(5)]
    jobs.extend((num,4,v) for num in PLANS for v in variants)
    results=[None]*len(jobs)
    with ThreadPoolExecutor(4) as pool:
        pending={pool.submit(test_model,job):i for i,job in enumerate(jobs)}
        for completed,future in enumerate(as_completed(pending),1):
            i=pending[future]
            result=results[i]=future.result()
            if completed%6==0 or not result["settings"] or completed==len(jobs):
                print(completed,'/',len(jobs),jobs[i][:2],result['triangles'],result['channels'],flush=True)
    for num in PLANS:
        models=[row for row in results if row['number']==num and not row['settings']]
        if len(set(m['sha256'] for m in models))!=5:
            raise ValueError(f"Unchanged stage for {num}")
    (base/'paired_towers_checks.json').write_text(json.dumps(results,indent=2))


if __name__=="__main__":
    main()
