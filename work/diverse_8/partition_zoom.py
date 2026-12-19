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
script=(out/"review.py").read_text(encoding="utf-8").split('cam.page.evaluate("""')[1].split('"""')[0]
script=script.replace("const meshes=models.map","if(window.destroy)window.destroy();window.destroy=()=>renderer.dispose();const meshes=models.map")
panels=[]
with closing(Camera()) as cam:
 cam.start()
 for k,m in models.items():
  choices=[(i,dict(f["partitionReview"],choice="Repartitioned wall "+str(i))) for i,f in enumerate(m["faces"]) if f.get("originalProgram")]
  if not choices:continue
  options=[(v["pixels"]*v["incidence"],v,a) for i,a in choices for v in vs if v["osm"]==k and v["idx"] in a["photos"] and v["face"]==i]
  if not options:continue
  _,v,a=max(options,key=lambda o:o[0])
  idx=v["idx"]
  cam.page.evaluate(script,[{x:a[x] for x in ("boxes","angle","center")} for a in
    [mv.read(folder/(k+".json")) for folder in (prior,path)]])
  source=cv2.imread(str(store.ROOT/"captures"/ds/frames[idx]["file"]))
  images=[cv2.resize(source,(1280,720))]
  for j in range(2):
   c=dict(v["camera"],id=j)
   images.append(cv2.imdecode(np.frombuffer(base64.b64decode(cam.page.evaluate("c=>window.render(c)",c)),np.uint8),1))
  diff=np.max(cv2.absdiff(*images[1:]),2).astype(np.float32)
  score=cv2.boxFilter(diff,-1,(410,500),borderType=cv2.BORDER_CONSTANT)
  y,x=np.unravel_index(score.argmax(),score.shape)
  l=max(0,min(x-232,1280-464))
  t=max(0,min(y-267,720-534))
  row=[]
  for img,label in zip(images,[f"{k}  /  Photo #{idx}","Previous","New  /  "+a["choice"]]):
   tile=cv2.copyMakeBorder(img[t:t+534,l:l+464],36,2,1,1,cv2.BORDER_CONSTANT,value=(47,34,26))
   cv2.putText(tile,label,(10,25),0,.64,(246,246,242),1,cv2.LINE_AA)
   row.append(tile)
  panels.append((float(score.max()),k,np.hstack(row)))
  cv2.imwrite(str(dest/("zoom-"+k+".jpg")),panels[-1][2])
  print(k,a["choice"],round(float(score.max()),2),flush=True)
panels.sort(reverse=True)
if panels:cv2.imwrite(str(dest/"changes.jpg"),np.vstack([p[2] for p in panels[:4]]),[cv2.IMWRITE_JPEG_QUALITY,96])
