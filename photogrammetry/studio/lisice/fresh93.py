from all_sites import *
import shutil,hashlib,subprocess,gzip
from concurrent.futures import ProcessPoolExecutor
from refine93 import generate
from backend.facade_atlas.tower_asset import export
stage=Path('work/novo93_refine')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def process(s):
 n=s['page'];f=stage/s['stem'];src=f/'source'
 m=read(source(s)/(f.name+'.json'));a=m['asset']
 if n==72:
    fresh=json.loads(subprocess.check_output([sys.executable,'-B','-c',"from east import build;import json;print(json.dumps(build(67)))"],cwd=src))
    m.update(fresh)
    a['description']='Four inferred levels replace the eight on the map. The five staggered runs, roof finishes and paired corner returns follow the court plan. The height is inferred from 63, 71, 73, 79, 81 and 85.'
 if n in [26,27,28]:
    a['description']={26:'A projecting twin-window core separates recessed terraces. The side loggias sit between two narrow blades. A metal-clad brow shelters the top rooms below a stepped roof.',27:'The tall stair slit is flanked by ribbed blue-grey projections. Paired loggias cut into the side elevations below deep upper rooms. The rear and exact roof pitches remain inferred.',28:'Paired terrace stacks sit behind flanking window bays. A tall glazed stair slot turns onto the side. Unequal silver crowns project over the top balconies. Rear glazing is inferred.'}[n]
    from pose93 import adjust
    adjust(m)
    (src/f"fit{m['studio']['address']}.json").write_text(json.dumps(m['studio']['fit'],indent=2))
    shutil.copy(d/'pose93.py',src)
    shutil.copy(d/'tower93.py',src)
 a['revision']='Novo Lisice 03'
 if not (src/'pre_detail.py').exists():shutil.copy(src/'rebuild.py',src/'pre_detail.py')
 shutil.copy(d/'refine93.py',src/'rebuild.py')
 shutil.copy('backend/facade_atlas/tower_asset.py',src)
 (src/'input.json.gz').write_bytes(gzip.compress(json.dumps(m).encode(),2,mtime=0))
 m=generate(src);a=m['asset']
 glb=f/(f.name+'.glb')
 old=a['triangles']
 a.update(export(glb,m['boxes']));a['sha256']=digest(glb)
 assert a['sha256']!=digest(source(s)/glb.name),s['name']
 (f/(f.name+'.json')).write_text(json.dumps(m,allow_nan=False))
 (f/'manifest.json').write_text(json.dumps([a],indent=2))
 (f/'README.md').write_text(f"""# {s['name']} · osm_{s['id']}

{a['description']}

{a['uncertainty']}

Revision 03. Run `python source/rebuild.py` with NumPy to regenerate the GLB. The input snapshot in source/input.json.gz preserves the pre-detail model and fitting parameters. The mesh exporter and refinement code are included. Earlier study scripts are retained for reference. Review images of prior cycles are historical.

Map data © OpenStreetMap contributors. https://www.openstreetmap.org/copyright
""",encoding='utf8')
 check=Path('tmp/pdfs/rebuild93').resolve()
 subprocess.run([sys.executable,'-B','source/rebuild.py',str(check)],cwd=f,check=True)
 assert digest(check/glb.name)==a['sha256']
 return (n,old,a['triangles'])
if __name__=='__main__':
 args=sys.argv[1:]
 pick=[s for s in sites if (s['page'] in [26,27,28])==('tower' in args)]
 with ProcessPoolExecutor(5)as pool:
    rows=list(pool.map(process,pick))
 print(len(rows),sum(r[1] for r in rows),sum(r[2] for r in rows))
