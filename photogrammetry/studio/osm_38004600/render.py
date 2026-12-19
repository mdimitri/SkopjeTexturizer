from pathlib import Path
import sys,json,base64,cv2,numpy as np
from contextlib import closing
here=Path(__file__).resolve().parent
repo=here.parents[2]
sys.path.insert(0,str(repo))
from backend.facade_atlas.camera_check import Camera
from backend.facade_atlas.tower_asset import export
read=lambda name: json.loads((here/name).read_bytes())
meta=read("views.json")
m=read("baseline.json")
ds=repo/"captures"/next(iter(read("surveys.json")))
version=sys.argv[1] if len(sys.argv)>1 else '00'
dest=here/version
dest.mkdir(exist_ok=True)
if version!='00':
 import importlib
 m=importlib.import_module("design"+version).build(m)
 (dest/"model.json").write_text(json.dumps(m))
 export(dest/"tower.glb",m['boxes'])
js=here/"viewer.js"
if not js.exists():js.write_text((repo/"work/diverse_8/review.py").read_text(encoding="utf-8").split('cam.page.evaluate("""')[1].split('"""')[0],encoding="utf-8")
with closing(Camera()) as cam:
 cam.start()
 print(cam.device,flush=True)
 cam.page.evaluate(js.read_text(encoding="utf-8"),[{k:m[k] for k in ('boxes','center','angle')}])
 for i,r in meta.items():
  if not r['walls']:continue
  image=cv2.imread(str(ds/r['row']['file']))
  c=r['walls'][0]['camera']
  pixels=cam.page.evaluate("c=>window.render(c)",dict(c,id=0))
  mesh=cv2.imdecode(np.frombuffer(base64.b64decode(pixels),np.uint8),1)
  cv2.imwrite(str(dest/(i+'.jpg')),mesh,[1,97])
  images=[image]+[cv2.imread(str(here/ver/(i+'.jpg'))) for ver in ['00']+([version] if version!='00' else [])]
  tiles=np.hstack(images)
  cv2.imwrite(str(dest/(i+'-full.jpg')),tiles,[1,95])
  if i in ['382','386','390','1213','1216','398','385','392','371']:
   mid={'1216':990,'398':600,'371':280}.get(i,640)
   clip=np.hstack([t[30:635,mid-243:mid+243] for t in images])
   cv2.imwrite(str(dest/(i+'-crop.jpg')),clip,[1,97])
  print(i,flush=True)
