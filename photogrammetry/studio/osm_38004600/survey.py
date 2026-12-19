from pathlib import Path
import csv,collections,json,zipfile,hashlib,shutil,cv2,numpy as np
from concurrent.futures import ThreadPoolExecutor
out=Path(__file__).resolve().parent
root=out.parents[2]
read=lambda p:json.loads((root/p).read_bytes())
keys=['osm_'+str(i) for i in [38004599,38004600,38004601,38004420,38004421,38004422,38003230,38003235,38003238]]
vs=sum([read(f"work/connected/trial/views{i}.json") for i in (1,2)],[])
ds=sorted((root/'captures').glob('skopje_region_20261218_*'))
rs=[list(csv.DictReader(open(d/'manifest.csv',encoding='utf-8-sig'))) for d in ds]

k=keys[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
summary={}
for d,g in zip(ds,rs):
 summary[d.name]=dict(count=len(g),targets=len(set(x["osm_building_id"] for x in g)),hash=sha(d/'manifest.csv'),towers={key:sum(x["osm_building_id"]==key for x in g) for key in keys[:3]})
(out/'surveys.json').write_text(json.dumps(summary,indent=2))
v=[x for x in vs if x["osm"]==k]
frames={int(r['idx']):r for r in rs[0]}
ids=sorted(set(x['idx'] for x in v)|{i for i,r in frames.items() if r['osm_building_id']==k})
def tile(i):
 p=ds[0]/frames[i]['file']
 im=cv2.imread(str(p))
 im=cv2.resize(im,(360,203),interpolation=cv2.INTER_AREA)
 cv2.putText(im,str(i),(5,24),0,.75,(0,255,255),2)
 return im
with ThreadPoolExecutor(5) as pool:tiles=list(pool.map(tile,ids))
while len(tiles)%4:tiles.append(tiles[-1]*0)
cv2.imwrite(str(out/'angles.jpg'),np.vstack([np.hstack(tiles[i:i+4]) for i in range(0,len(tiles),4)]))
print(ids)
index={i:dict(row=frames[i],sha256=sha(ds[0]/frames[i]['file']),walls=[x for x in v if x["idx"]==i]) for i in ids}
(out/'views.json').write_text(json.dumps(index))
file=out/'baseline.json'
if not file.exists():shutil.copyfile(root/f'work/volumes/round3/trial/new/{k}.json',file)
m=read(file)
print(m['angle'],m['widths'],m['grid'],m['ring'],m['center'])
print(collections.Counter((b[7],b[8]) for b in m['boxes']).most_common(18))
print([(i,[(t['face'],t['pixels']) for t in index[i]["walls"]]) for i in ids])
baseline=out.parent/'baseline.zip'
if not baseline.exists():
 with zipfile.ZipFile(baseline,'x',zipfile.ZIP_DEFLATED) as z:
  for folder in ['backend/facade_atlas','frontend/grammar','frontend/vendor']:
   for p in (root/folder).rglob('*'):
    if p.suffix in ('.py','.js','.css','.html','.mjs'):z.write(p,p.relative_to(root))
  for p in ['work/diverse_8/review.py','requirements.txt','start_library_rtx.bat']:z.write(root/p,p)
