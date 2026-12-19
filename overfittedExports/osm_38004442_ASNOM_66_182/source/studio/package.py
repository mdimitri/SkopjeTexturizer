from east import *
import shutil,hashlib,subprocess,tempfile
from backend.facade_atlas.tower_asset import export
root=d/'candidates'
root.mkdir(exist_ok=True)
descriptions={
46:'Four floors inferred from OSM. Offset end, pale and grey pitched caps and green facade based on 44.',
50:'Four floors. Dark staggered roofs with vent rows, pale infill and green courtyard fronts based on 48.',
52:'Three floors. Stepped pale west end, long dark metal roof, restrained slate and cream palette based on 54.',
62:'Four floors. Segmented red and grey roofs. Blue window panels and ochre terrace edges based on 56 and 58.',
66:'Three floors. No assigned view. Light metal roof with grey centre and ochre facade based on 64.',
70:'Three floors. Partial end visible in 274. Cream walls and mixed roof panels. Balcony rhythm inferred from 68.',
44:'Two stepped pairs of parallel wings, pale green infill, screened balconies and a ground extension. Best reference. Height prior hit the lower bound.',
48:'Two connected wings. Green treatment based on 44. Heavy tree cover, low confidence.',
54:'Blue upper cladding and asymmetric roof sections. Incomplete view of lower storeys.',
56:'Recessed central stair, blue cladding, projecting wings and angled end caps.',
58:'Paired projecting wings with red rear roof sheets. Trees obscure podium.',
60:'Brick and blue end block. Lower storeys and terrace positions inferred.',
64:'Ochre three-section block, recessed landing links and projecting balconies. Rear treatment inferred.',
68:'Stepped brick ends with opposing inclined roof slabs and glazed staircase. Cornice separation inferred.',
72:'Ochre tower. Projecting window bays flanking a recessed entrance and corner loggias.',
74:'Eight levels including ground inferred from the street elevation in frame 290. OSM lists seven. Height needs confirmation.'}
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def pack(n):
 model=build(n)
 number=tags[ids[n][4:]]['tags']['addr:housenumber']
 stem=f'{ids[n]}_ASNOM_{number.replace(chr(47),chr(95))}'
 dest=root/stem
 assert not dest.exists(),dest
 with tempfile.TemporaryDirectory(dir=root.resolve()) as tmp:
    folder=Path(tmp)/stem;src=folder/'source';src.mkdir(parents=True)
    file=folder/(stem+'.glb')
    info=export(file,model['boxes'])
    info.update(survey=ds[0].name,frames=list(model['studio']['fit']['views']),method='Satellite trace and inferred elevations' if n in inner else 'Manually registered street views and satellite trace',revision='ASNOM 02')
    info.update(sha256=digest(file),osm=ids[n],address=f'Bul. ASNOM {number}, Skopje',description=descriptions[n],units='metres, Y up, local coordinates at grade',material='Linear vertex colours, opaque nonmetallic PBR, roughness 0.85',source='Contextual reconstruction from outer ASNOM blocks, OSM and local satellite tiles' if n in inner else 'Street view fits and local overhead traces',uncertainty='Facade layout inferred. No complete facade observation.' if n in inner else 'Rear, obscured areas, roof slopes, service details and some apartment alterations are inferred.',attribution='© OpenStreetMap contributors, https://www.openstreetmap.org/copyright')
    (folder/'manifest.json').write_text(json.dumps([info],indent=2))
    (folder/(stem+'.json')).write_text(json.dumps(dict(asset=info,**model),allow_nan=False))
    for pre,suffix in [('', '-street'),('top','-roof'),('orbit','-both-sides')]:
        pic=d/f'{pre}{n}.jpg'
        if pic.exists():shutil.copy(pic,folder/(stem+suffix+'.jpg'))
    for f in [d/'east.py',d/f'fit{n}.json',d/f'sat{n}.jpg',Path('backend/facade_atlas/tower_asset.py')]:shutil.copy(f,src)
    ref=src/'studio';ref.mkdir()
    for name in ['register','lowrise','group','tops','review','package']:
        f=d/f'{name}.py'
        if f.exists():shutil.copy(f,ref)
    shutil.copy(d/'tags.json',ref)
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
    (folder/'README.md').write_text(f"""# ASNOM {number} · {ids[n]}
{descriptions[n]}

{info['source']}. {info['uncertainty']}

The GLB uses vertex colours. Placement, geometry and settings are in the adjacent JSON. Run python source/rebuild.py to regenerate the GLB with Python {sys.version.split()[0]}, NumPy {np.__version__} and opencv-python {cv2.__version__}. The studio reference scripts require the original workspace for a fresh calibration. Original survey files are external.
""",encoding='utf8')
    subprocess.run([sys.executable,'-B','source/rebuild.py',tmp],cwd=folder,check=True)
    assert digest(Path(tmp)/file.name)==info['sha256']
    folder.rename(dest)
    print(n,info['triangles'],flush=True)
if __name__=='__main__':
 with ThreadPoolExecutor(3) as pool:list(pool.map(pack,inner if 'inner' in sys.argv else [n for n in descriptions if n not in inner]))
