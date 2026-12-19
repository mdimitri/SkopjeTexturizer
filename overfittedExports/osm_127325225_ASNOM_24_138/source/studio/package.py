from east import *
import shutil,hashlib,subprocess,tempfile
from backend.facade_atlas.tower_asset import export
root=d/'release'
root.mkdir(exist_ok=True)
from notes import notes
descriptions={n:' '.join(v) for n,v in notes.items()}
inner=[n for n in ids if not rank[n] or rank[n][0]['pixels']<=6500 or n in (6,7,30,105,106,111)]
def stemof(n):
    return ids[n]+'_'+(obj[n]['title'].replace('Bato ','Vidoe_Smilevski_Bato_').replace(' ','_').replace('/','_'))
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def pack(n):
 model=build(n)
 number=obj[n]['title']
 stem=stemof(n)
 dest=root/stem
 assert not dest.exists(),dest
 with tempfile.TemporaryDirectory(dir=root.resolve()) as tmp:
    folder=Path(tmp)/stem;src=folder/'source';src.mkdir(parents=True)
    file=folder/(stem+'.glb')
    info=export(file,model['boxes'])
    info.update(survey=ds[1 if n in [108,109] else 0].name,frames=list(model['studio']['fit']['views']),method='Satellite trace and inferred elevations' if n in inner else 'Street view review and overhead interpretation',revision='Novo Lisice 02')
    info.update(sha256=digest(file),osm=ids[n],address=f'{number}, Skopje',description=descriptions[n],units='metres, Y up, local coordinates at grade',material='Linear vertex colours, opaque nonmetallic PBR, roughness 0.85',source='Contextual reconstruction from adjacent buildings, OSM and local satellite tiles' if n in inner else 'Street view fits and local overhead traces',uncertainty='Facade layout inferred. No complete facade observation.' if n in inner else 'Rear, obscured areas, roof slopes, service details and some apartment alterations are inferred.',attribution='© OpenStreetMap contributors, https://www.openstreetmap.org/copyright')
    (folder/'manifest.json').write_text(json.dumps([info],indent=2))
    (folder/(stem+'.json')).write_text(json.dumps(dict(asset=info,**model),allow_nan=False))
    for pre,suffix in [('', '-street'),('top','-roof'),('orbit','-both-sides')]:
        pic=d/f'{pre}{n}.jpg'
        if pic.exists():shutil.copy(pic,folder/(stem+suffix+'.jpg'))
    for f in [d/'east.py',d/f'fit{n}.json',d/f'sat{n}.jpg',Path('backend/facade_atlas/tower_asset.py')]:shutil.copy(f,src)
    for j in range(3):shutil.copy(d/f'step{j}_{n}.jpg',folder/f'cycle{j}.jpg')
    ref=src/'studio';ref.mkdir()
    for name in ['profiles','notes','group','survey','review','align','package']:
        f=d/f'{name}.py'
        if f.exists():shutil.copy(f,ref)
    shutil.copy(d/'objects.json',ref)
    shutil.copy(d.parent/'osm_38004600/viewer.js',ref)
    c,a,r=layout(n)
    settings=dict(address=n,id=ids[n],angle=a,center=c.tolist(),ring=r.tolist(),face=faces[n],trace=model['studio']['fit']['runs'],paired_number=number,name=file.name)
    (src/'settings.json').write_text(json.dumps(settings,indent=2))
    (src/'group.py').write_text("""from pathlib import Path
import cv2,numpy as np,json
d=Path(__file__).parent
read=lambda p:json.loads(p.read_bytes())
config=read(d/'settings.json')
n=config['address']
ids={n:config['id']}
faces={n:config['face']}
def layout(number):
 assert number==n
 return np.array(config['center']),config['angle'],np.array(config['ring'])
""")
    (src/'fit.py').write_text("from group import config,n\ntraces={n:config['trace']}\n")
    (src/'rebuild.py').write_text("""from east import build
from group import config,n,d
from tower_asset import export
from pathlib import Path
import sys
out=Path(sys.argv[1]) if len(sys.argv)>1 else d.parent/'rebuilt'
out.mkdir(parents=True,exist_ok=True)
export(out/config['name'],build(n)['boxes'])
""")
    (folder/'README.md').write_text(f"""# {number} · {ids[n]}
{descriptions[n]}

{info['source']}. {info['uncertainty']}

The GLB uses vertex colours. Placement, geometry and settings are in the adjacent JSON. Run python source/rebuild.py to regenerate the GLB with Python {sys.version.split()[0]}, NumPy {np.__version__} Shapely 2.2.0 and opencv-python {cv2.__version__}. The studio reference scripts require the original workspace for a fresh calibration. Original survey files are external.
""",encoding='utf8')
    subprocess.run([sys.executable,'-B','source/rebuild.py',tmp],cwd=folder,check=True)
    assert digest(Path(tmp)/file.name)==info['sha256']
    folder.rename(dest)
    print(n,info['triangles'],flush=True)
if __name__=='__main__':
 with ThreadPoolExecutor(4) as pool:list(pool.map(pack,[n for n in order if not (root/stemof(n)).exists()]))
