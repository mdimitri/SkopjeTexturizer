from all_sites import *
import hashlib,shutil
from concurrent.futures import ThreadPoolExecutor
stage=Path('work/novo93_refine');backup=Path('work/novo93_before03')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
valid=read(stage/'validation.json')
assert sorted(v[0]for v in valid)==sorted(s['stem']for s in sites) and not any(e or w for _,e,w in valid)
def check(s):
 f=source(s);sf=stage/f.name;p=f.name+'.glb';a=read(sf/'manifest.json')[0]
 assert sha(sf/p)==sha(Path('tmp/pdfs/rebuild93')/p)==a['sha256']
 if sha(f/p)!=a['sha256']:assert sha(f/p)==read(f/'manifest.json')[0]['sha256']
 if not (backup/f.name).exists():shutil.copytree(f,backup/f.name)
def update(s):
 f=source(s);sf=stage/f.name
 for p in sf.rglob('*'):
    if not p.is_file() or p.suffix=='.dxf':continue
    dest=f/p.relative_to(sf)
    if dest.exists() and sha(dest)==sha(p):continue
    dest.parent.mkdir(parents=True,exist_ok=True)
    t=dest.with_suffix(dest.suffix+'.tmp03');shutil.copy(p,t);t.replace(dest)
with ThreadPoolExecutor(5)as pool:
 list(pool.map(check,sites))
 if not (backup/viewer.name).exists():shutil.copytree(viewer,backup/viewer.name)
 for p in [Path('output/pdf/Novo_Lisice_93.pdf'),dest.with_suffix('.zip'),*home.glob('*.md'),*home.glob('*.zip')]:
    if not (backup/p.name).exists():shutil.copy(p,backup)
 list(pool.map(update,sites))
a=read(viewer/'index.json')
for s in a['sites']:
 m=read(source(s)/'manifest.json')[0]
 for key in ['description','uncertainty','triangles']:s[key]=m[key]
 s['revision']='03'
q=viewer/'index.tmp03';q.write_text(json.dumps(a),encoding='utf8');q.replace(viewer/'index.json')
print('Published',len(sites),sum(s['triangles']for s in a['sites']))
