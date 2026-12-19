from east import *
import shutil,hashlib,subprocess,tempfile
from backend.facade_atlas.tower_asset import export
root=d/'candidates'
root.mkdir(exist_ok=True)
root.mkdir(exist_ok=True)
descriptions={
63:'Four levels with red pitched roofs, paired rear returns and a shallow court. Obscured by trees.',
67:'Eight OSM levels. Height unconfirmed. Twin courtyard wings with mixed roof finishes.',
73:'Four levels in two staggered groups with rear projections. Rhythm inferred from 75 and 77.',
79:'Four levels with reversed stepped plan and varied roof finishes. Rear projections inferred.',
81:'Four levels with long courtyard recess between projecting wings. Red and grey roof finishes.',
85:'Four levels with staggered courtyard wings, pale hipped roofs and open loggias.',
71:'Four levels with separate roof planes and a low glazed extension. Extension height and use are uncertain.',
75:'Four stepped sections. Reference for storey spacing and balcony proportions. Enclosure changes by floor are approximate.',
77:'Four offset sections with high second stair and lower eastern end. Open terraces and enclosed balconies are mixed.',
87:'Parallel wings, connected landings and three staggered sections. Narrow balcony banks and raised roof caps.',
83:'Opposite progression of section widths to 87, metal shaft and red canopy. Close views constrain the first wing better than the far end.',
65:'Three linked sections with wine red setback top floors. Upper storeys at the end are best supported.',
91:'Offset tower wings around a central core. Partial view behind trees. Balcony positions and roof heights are uncertain.',
61:'Three linked sections. Trees hide most windows, so the balcony rhythm and red setback are informed by 65.',
69:'Shorter block with graphite roof. Tree cover limits the central bay interpretation.',
89:'Lowest coverage. Offset wings with end slit and balcony return. Nine levels inferred from 91. Registration uncertain.'}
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
    info.update(survey=ds[0].name,frames=list(model['studio']['fit']['views']),method='Satellite trace and inferred elevations' if n in inner else 'Manually registered street views and satellite trace',revision='Bato east refinement 02')
    info.update(sha256=digest(file),osm=ids[n],address=f'Bul. Vidoe Smilevski Bato {n}, Skopje',description=descriptions[n],units='metres, Y up, local coordinates at grade',material='Linear vertex colours, opaque nonmetallic PBR, roughness 0.85',source='Contextual reconstruction from outer Bato blocks, OSM and local satellite tiles' if n in inner else 'Street view fits and local overhead traces',uncertainty='Facade layout inferred. No complete facade observation.' if n in inner else 'Rear, obscured areas, roof slopes, service details and some apartment alterations are inferred.',attribution='© OpenStreetMap contributors, https://www.openstreetmap.org/copyright')
    (folder/'manifest.json').write_text(json.dumps([info],indent=2))
    (folder/(stem+'.json')).write_text(json.dumps(dict(asset=info,**model),allow_nan=False))
    for pre,suffix in [('', '-street'),('top','-roof'),('orbit','-both-sides')]:
        pic=d/f'{pre}{n}.jpg'
        if pic.exists():shutil.copy(pic,folder/(stem+suffix+'.jpg'))
    for f in [d/'east.py',d/f'fit{n}.json',d/f'sat{n}.jpg',Path('backend/facade_atlas/tower_asset.py')]:shutil.copy(f,src)
    ref=src/'studio';ref.mkdir()
    for name in ['eastfit','group','tops','review','transfer','courts','package']:
        f=d/f'{name}.py'
        if f.exists():shutil.copy(f,ref)
    shutil.copy(d.parent/'osm_38004600/viewer.js',ref)
    c,a,r=layout(n)
    settings=dict(address=n,id=ids[n],angle=a,center=c.tolist(),ring=r.tolist(),face=faces[n],trace=model['studio']['fit']['tiles'],name=file.name)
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
 with ThreadPoolExecutor(3) as pool:list(pool.map(pack,[75,77,87,83,65,91,61,69,89]+inner))
