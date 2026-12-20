"""Publish the 49 approved fourth revisions from their reviewed local GLBs."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,as_completed
from tempfile import TemporaryDirectory
import hashlib,json,sys
from tools import package_capitol as package
from tools.novo_lighting import unpack
from tools.family_cycle import base,location,family
from tools.jane_revision_review import models

district=Path("overfittedExports/3D_data/Jane_Sandanski")
def jobs():
    for fid in range(11,20):
        for number in family(fid).PLANS:
            yield number,True,location(fid,number)/"pass5.glb"
    for label,folder,_,stage,_ in models():
        num=None if label=="71A" else int(label) if label.isdigit() else label
        yield num,False,folder/f"pass{stage}.glb"

def check(folder,review):
    stem=folder.name
    raw=(folder/(stem+'.glb')).read_bytes()
    doc,buf=unpack(raw)
    ref,expected=unpack(review.read_bytes())
    if buf!=expected or any(doc.get(k)!=ref.get(k) for k in ('materials','accessors','bufferViews','meshes')):
        raise ValueError(f"{stem} differs from {review}")
    meta=json.loads((folder/'manifest.json').read_bytes())[0]
    if hashlib.sha256(raw).hexdigest()!=meta['sha256']:raise ValueError(stem)
    if len(json.loads((folder/'checks.json').read_bytes()))!=16:raise ValueError(stem)
    if any(p.suffix not in ('.glb','.json','.md','.py','.dxf') for p in folder.rglob('*') if p.is_file()
           and not (p.parent.name=='__pycache__' and p.suffix=='.pyc' and folder.parent==district)):
        raise ValueError("Unexpected package content")
    return meta['osm'],json.loads((folder/'recipe.json').read_bytes())['stage']

def publish(job):
    num,jane,review=job
    if "--verify" in sys.argv:
        if jane:
            key=family(int(review.parent.parent.name[6:])).PLANS[num][0]
        else:
            from tools.jane_fourth import sites
            if review.parent.parent.name=="fourth":
                key=next(row[1] for row in sites() if row[0]==review.parent.name)
            else:
                from tools.review_legacy_f import brick,core,frame,gallery
                key=brick.ids[num] if num in brick.ids else next(m.PLANS[num][0] for m in (core,frame,gallery) if num in m.PLANS)
        path,=district.glob(key+'_*/')
        if not (path/'source'/'revision.md').is_file():raise ValueError('missing revision record')
        return check(path,review)
    with TemporaryDirectory(dir=base) as temp:
        path=package.main(num,jane=jane,revision=True,destination=temp)
        check(path,review)
        target=district/path.name
        target.mkdir(exist_ok=True)
        for src in path.rglob('*'):
            if not src.is_file():continue
            dst=target/src.relative_to(path)
            dst.parent.mkdir(exist_ok=True)
            src.replace(dst)
        return check(target,review)

if __name__=='__main__':
    items=list(jobs())
    assert len(items)==49
    done={}
    with ProcessPoolExecutor(3) as pool:
        futures={pool.submit(publish,j):j for j in items}
        for f in as_completed(futures):
            try:
                key,stage=f.result()
                done[key]=stage
                print('Verified',len(done),'/49',key,stage,flush=True)
            except Exception as e:
                print('ERROR',futures[f],e,flush=True)
    if len(done)!=49:raise RuntimeError('Incomplete publication')
    p=package.folder/'register.md'
    lines=p.read_bytes().splitlines(keepends=True)
    for i,line in enumerate(lines):
        if b'|osm_' not in line:continue
        fields=line.split(b'|')
        key=fields[2].decode()
        if key in done:
            fields[-2]=f'Exported {done.pop(key):02}'.encode()
            lines[i]=b'|'.join(fields)
    if done:raise ValueError(done)
    p.write_bytes(b''.join(lines))
