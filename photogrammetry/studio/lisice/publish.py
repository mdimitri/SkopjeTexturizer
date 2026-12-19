from drawing import *
import zipfile,shutil,hashlib
home=Path('overfittedExports')
index=['# Novo Lisice | 44 reconstruction studies','','The PDF register links each pair of pages. Dimensions are derived from the models. Each DXF contains simplified projected edges including hidden lines, with an OSM reference outline in the plan. Local units are metres.','','Source rebuilds require Python, NumPy, OpenCV and Shapely. The imagery comes from project captures and cached satellite tiles. Check image rights before redistribution. Footprints © OpenStreetMap contributors, https://www.openstreetmap.org/copyright.','','| Pages | Site | Model | Drawing | Evidence |','|---|---|---|---|---|']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for j,n in enumerate(order):
 f=folder(n);name=f.name
 assert len(list(f.glob('*.dxf')))==1 and sha(f/(name+'.glb'))==model(n)['asset']['sha256']
 target=home/name
 if not target.exists():shutil.copytree(f,target)
 for p in f.rglob('*'):
    if p.is_file():assert sha(p)==sha(target/p.relative_to(f))
 index.append(f"| {7+2*j}–{8+2*j} | [{obj[n]['title']}]({name}/README.md) | [{obj[n]['id']}]({name}/{name}.glb) | [DXF]({name}/{name}.dxf) | {model(n)['asset']['method']} |")
for j in range(6):shutil.copyfile(d/f'board{j}.jpg',root/f'comparison-{j+1}.jpg')
(root/'Novo_Lisice.md').write_text('\n'.join(index),encoding='utf8')
shutil.copy(root/'Novo_Lisice.md',home)
archive=home/'Novo_Lisice_44.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
 for p in root.rglob('*'):
    if p.is_file():z.write(p,p.relative_to(root))
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 for ext in ['.dxf','.glb']:assert sum(p.endswith(ext) for p in z.namelist())==44
 print(archive.stat().st_size,len(z.namelist()),len(list(home.glob('osm_*'))))
