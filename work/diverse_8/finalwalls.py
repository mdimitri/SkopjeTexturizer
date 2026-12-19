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

from backend.facade_atlas import wall_runs as wr,multiview as mv
from backend.facade_atlas.camera_check import Camera
import base64,math
from contextlib import closing
dest=out/"expanded"/"walls"
dest.mkdir(exist_ok=True)
shapes={k:wr.shape(w) for k,w in wr.survey.scene(lambda p:(store.ROOT/p).read_bytes(),lambda x:None).items() if k in models}
hashes=json.load(open(out/"hashes.json"))
def station(i):
 return tuple(frames[i][k] for k in ("pano_lat","pano_lng"))
allviews=mv.evidence(1,root,6,lambda *a:None)
blind={}
meta=[]
for k,m in models.items():
 if m.get("support")!="partial":continue
 ban={v["idx"] for v in allviews if v["osm"]==k}|{i for i,f in frames.items() if f["osm_building_id"]==k}
 stations={station(i) for i in ban}
 blocked={hashes[str(i)] for i in ban}
 peers=[r for r in records if r["osm"]!=k and len(r["views"])>=2 and r["strength"]>=.25 and r["count"]>=2 and
        all(station(i) not in stations and hashes[str(i)] not in blocked for i in r["views"])]
 p=wr.draft(k,shapes,{},peers)
 blind[k]=dict(p,boxes=wr.geometry(p))
 hits=[(i,f) for i,f in m["train"]]
 v=max((v for v in allviews if v["osm"]==k and (v["idx"],v["face"]) in hits),key=lambda v:v["pixels"]*v["incidence"])
 meta.append((k,v))
print(collections.Counter(p["support"] for p in blind.values()))
src=(out/"review.py").read_text(encoding="utf-8")
script=src.split('cam.page.evaluate("""')[1].split('"""')[0]
panels=[]
with closing(Camera()) as cam:
 cam.start()
 cam.page.evaluate(script,[model for k,v in meta for model in (blind[k],mv.read(path/(k+".json")))])
 for j,(k,v) in enumerate(meta):
  idx=v["idx"]
  file=dest/(k+"-walls.jpg")
  if file.exists():panels.append(cv2.imread(str(file)));continue
  imgs=[cv2.imread(str(store.ROOT/"captures"/ds/frames[idx]["file"]))]
  for t in range(2):
   c=dict(v["camera"],id=2*j+t)
   imgs.append(cv2.imdecode(np.frombuffer(base64.b64decode(cam.page.evaluate("c=>window.render(c)",c)),np.uint8),1))
  panel=np.hstack([cv2.resize(t,(480,270),interpolation=cv2.INTER_AREA) for t in imgs])
  panel=cv2.copyMakeBorder(panel,31,2,0,0,cv2.BORDER_CONSTANT,value=(46,34,25))
  for i,s in enumerate([k+"   /   #"+str(idx),"Hidden   /   "+blind[k]["support"],"Partial   /   own views + completion"]):
   cv2.putText(panel,s,(i*480+10,21),0,.54,(255,250,240),1,cv2.LINE_AA)
  panels.append(panel)
  cv2.imwrite(str(file),panel)
  print(k,idx,flush=True)
for j in range(0,len(panels),6):
 cv2.imwrite(str(dest/("panel"+str(j)+".jpg")),np.vstack(panels[j:j+6]))
mv.write(dest/"hidden.json",{k:dict(support=p["support"],neighbors=p["neighbors"]) for k,p in blind.items()})
