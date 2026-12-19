from pathlib import Path
import hashlib,shutil,json,zipfile,sys,os
base=Path(__file__).resolve().parent
root=Path('overfittedExports')
backup=base/'previous'
def load(p):return json.loads(p.read_bytes())
def same(a,b):return hashlib.sha256(a.read_bytes()).digest()==hashlib.sha256(b.read_bytes()).digest()
def publish(path,label,replace=False):
 stage=path/'candidates'
 report=load(stage/'validation.json')
 assert {a[0] for a in report}=={p.name for p in stage.glob('osm_*') if p.is_dir()}
 assert len(report)==(14 if label=='Bato_11-37' else 16)
 packed=[]
 def install(p,q):
    tmp=q.with_name(q.name+'.pending')
    assert not tmp.exists()
    shutil.copy2(p,tmp)
    assert same(p,tmp)
    os.replace(tmp,q)
 for name,e,w in report:
    assert not e and not w
    old=root/name
    new=stage/name
    assert hashlib.sha256((new/(name+'.glb')).read_bytes()).hexdigest()==load(new/'manifest.json')[0]['sha256']
    if replace:
        a,b=[load(folder/(name+'.json'))['boxes'] for folder in (old,new)]
        assert a==b or [r for r in a if r[7] not in ('post','loggia cheek')]==b
        if not (backup/name).exists():shutil.copytree(old,backup/name)
    else:assert not old.exists() or same(new/(name+'.glb'),old/(name+'.glb'))
    packed.append((new,old))
 archive=('Vidoe_Smilevski_' if replace else '')+label+'.zip'
 if replace and not (backup/archive).exists():shutil.copy2(root/archive,backup/archive)
 index=(root if replace else path)/(label+'.md')
 with zipfile.ZipFile(path/archive,'w',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
    for new,old in packed:
        for p in new.rglob('*'):
            if p.is_file():z.write(p,p.relative_to(stage))
    z.write(index,index.name)
    z.write(stage/'validation.json','validation.json')
 with zipfile.ZipFile(path/archive) as z:assert z.testzip() is None
 for new,old in packed:
    for p in new.rglob('*'):
        if p.is_file():
            q=old/p.relative_to(new)
            q.parent.mkdir(exist_ok=True,parents=True)
            install(p,q)
 if not replace:install(index,root/index.name)
 install(path/archive,root/archive)
 print(archive,len(report))
if __name__=='__main__':
 if 'bato' in sys.argv:
    publish(base.parent/'bato_open','Bato_61-91',True)
    publish(base.parent/'bato_west_open','Bato_11-37',True)
 else:publish(base,'ASNOM_44-74')
