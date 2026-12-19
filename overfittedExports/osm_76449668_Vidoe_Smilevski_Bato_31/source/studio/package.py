from design import *
from fit import traces
import shutil,hashlib,subprocess,tempfile
from backend.facade_atlas.tower_asset import export
root=d/'candidates'
root.mkdir(exist_ok=True)
descriptions={11:'Stepped wings with short attic and screened balconies. The central wing has limited landmark coverage and fit bounds were reached.',13:'Recessed commercial stair with red display bays, canopy and stepped landing.',15:'Twin sections with a recessed stair, pink window infill, variable balcony enclosures and sun screens.',17:'Two offset wings refitted against two corner views. Relative depth remains uncertain.',19:'Four sections with mixed depth balcony banks, enclosures and screens.',21:'Ochre balconies and projecting corner strips with side returns.',35:'Offset lower wings with punched attic apertures and staggered cladding.',37:'Stepped roofline, varied opening sizes, planters and weathered tile courses.',23:'Tall ochre sibling of 21. Nine levels from OSM and partial visual support at the edge of frame 437.',25:'Long stepped plan with a narrower return.',27:'Long low block with three linked sections.',29:'Two staggered low wings.',31:'Low two-part offset building with unequal bays.',33:'Three short staggered sections along the courtyard.'}
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def pack(n):
 model=build(n)
 stem=f'{ids[n]}_Vidoe_Smilevski_Bato_{n}'
 dest=root/stem
 assert not dest.exists(),dest
 with tempfile.TemporaryDirectory(dir=root.resolve()) as tmp:
    folder=Path(tmp)/stem;src=folder/'source';src.mkdir(parents=True)
    file=folder/(stem+'.glb')
    info=export(file,model['boxes'])
    info.update(sha256=digest(file),osm=ids[n],address=f'Bul. Vidoe Smilevski Bato {n}, Skopje',description=descriptions[n],units='metres, Y up, local coordinates at grade',material='Linear vertex colours, opaque nonmetallic PBR, roughness 0.85',source='Contextual reconstruction from outer Bato blocks, OSM and local satellite tiles' if n in inner else 'Street view fits and local overhead traces',uncertainty='Facade layout inferred. No complete facade observation.' if n in inner else 'Rear, obscured areas, roof slopes, service details and some apartment alterations are inferred.',attribution='© OpenStreetMap contributors, https://www.openstreetmap.org/copyright')
    (folder/'manifest.json').write_text(json.dumps([info],indent=2))
    (folder/(stem+'.json')).write_text(json.dumps(dict(asset=info,**model),allow_nan=False))
    for pre,suffix in [('', '-street'),('top','-roof'),('orbit','-both-sides')]:
        pic=d/f'{pre}{n}.jpg'
        if pic.exists():shutil.copy(pic,folder/(stem+suffix+'.jpg'))
    for f in [d/'design.py',d/f'fit{n}.json',d/f'sat{n}.jpg',Path('backend/facade_atlas/tower_asset.py')]:shutil.copy(f,src)
    ref=src/'studio';ref.mkdir()
    for name in ['fit','group','tops','review','refine','context','package']:
        f=d/f'{name}.py'
        if f.exists():shutil.copy(f,ref)
    shutil.copy(d.parent/'osm_38004600/viewer.js',ref)
    c,a,r=layout(n)
    settings=dict(address=n,id=ids[n],angle=a,center=c.tolist(),ring=r.tolist(),face=faces[n],trace=model['studio']['fit'].get('trace',traces.get(n)),name=file.name)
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
    (src/'rebuild.py').write_text("""from design import build
from group import config,n,d
from tower_asset import export
from pathlib import Path
import sys
out=Path(sys.argv[1]) if len(sys.argv)>1 else d.parent/'rebuilt'
out.mkdir(parents=True,exist_ok=True)
export(out/config['name'],build(n)['boxes'])
""")
    (folder/'README.md').write_text(f"""# Bato {n} · {ids[n]}
{descriptions[n]}

{info['source']}. {info['uncertainty']}

The GLB uses vertex colours. Placement, geometry and settings are in the adjacent JSON. Run python source/rebuild.py to regenerate the GLB with Python {sys.version.split()[0]}, NumPy {np.__version__} and opencv-python {cv2.__version__}. The studio reference scripts require the original workspace for a fresh calibration. Original survey files are external.
""",encoding='utf8')
    subprocess.run([sys.executable,'-B','source/rebuild.py',tmp],cwd=folder,check=True)
    assert digest(Path(tmp)/file.name)==info['sha256']
    folder.rename(dest)
    print(n,info['triangles'],flush=True)
if __name__=='__main__':
 with ThreadPoolExecutor(3) as pool:list(pool.map(pack,inner if 'inner' in sys.argv else picks))
