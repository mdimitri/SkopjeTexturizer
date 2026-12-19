import sys
sys.path.insert(0,"work/diverse_8")
from evaluate import store,ds,out
from pathlib import Path
import numpy as np,cv2,json,csv,collections
db=store.connect()
co=json.load(open(out/"cohorts.json"))
old=set(co["old"])|set(co["pilot"])
planned=set(co["planned"])
frames={int(r["idx"]):r for r in csv.DictReader(open("captures/"+ds+"/manifest.csv",encoding='utf-8-sig'))}

root=store.home()/"multi"/"1"
path=root/json.load(open(root/"current.json"))["version"]
models=json.load(open(path/"solution.json"))
records=json.load(open(path/"wall-bank.json"))
dest=out/"partition"
meta=json.load(open(out/"vertical/results.json"))
prior=root/json.load(open(dest/"before.json"))["version"]

from backend.facade_atlas import multiview as mv
from backend.facade_atlas.camera_check import Camera
import base64
from contextlib import closing
vs=mv.evidence(1,root,6,lambda *a:None)
k=frames[259]["osm_building_id"]
k=max((v for v in vs if v["idx"]==259),key=lambda v:v["pixels"])["osm"]
script=(out/"review.py").read_text(encoding="utf-8").split('cam.page.evaluate("""')[1].split('"""')[0]
panels=[]
with closing(Camera()) as cam:
 cam.start()
 cam.page.evaluate(script,[{x:a[x] for x in ("boxes","angle","center")} for a in
    [mv.read(folder/(k+".json")) for folder in (prior,path)]])
 for idx in [259,255,1174,257,275]:
  v=max((v for v in vs if v["idx"]==idx and v["osm"]==k and (idx==275 or v["face"]==3)),key=lambda v:v["pixels"])
  source=cv2.imread(str(store.ROOT/"captures"/ds/frames[idx]["file"]))
  images=[cv2.resize(source,(1280,720))]
  for j in range(2):
   c=dict(v["camera"],id=j)
   images.append(cv2.imdecode(np.frombuffer(base64.b64decode(cam.page.evaluate("c=>window.render(c)",c)),np.uint8),1))
  plate=[]
  profile=mv.read(next((root/"profiles").glob("*/"+v["scene"]+"-"+str(v["label"])+".json")))
  from backend.facade_atlas.roof_projection import landmarks
  uv=landmarks(v,profile)
  center=int(np.median(uv[0])) if uv is not None else 640
  left=max(0,min(center-247,1280-494))
  for img,label in zip(images,[f"Photo #{idx}","Previous","New"]):
   tile=img[:478,left:left+494]
   tile=cv2.copyMakeBorder(tile,34,2,1,1,cv2.BORDER_CONSTANT,value=(47,34,26))
   cv2.putText(tile,label,(10,24),0,.62,(246,246,242),1,cv2.LINE_AA)
   plate.append(tile)
  panels.append(np.hstack(plate))
cv2.imwrite(str(dest/"roof259.jpg"),np.vstack(panels[:2]),[cv2.IMWRITE_JPEG_QUALITY,96])
cv2.imwrite(str(dest/"roof259-views.jpg"),np.vstack(panels),[cv2.IMWRITE_JPEG_QUALITY,96])
