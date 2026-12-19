from evaluate import store,ds,out
from backend.facade_atlas.multiview import read
from backend.facade_atlas.camera_check import Camera
import json,base64,csv,cv2,numpy as np
from contextlib import closing
db=store.connect()
root=store.home()/"multi"/str(store.latest(db)["id"])
path=root/read(root/"current.json")["version"]
models=read(path/"solution.json")
frames={int(r["idx"]):r for r in csv.DictReader(open(store.ROOT/"captures"/ds/"manifest.csv",encoding="utf-8-sig"))}
audit=read(out/"comparisons"/"audit.json") if (out/"comparisons"/"audit.json").exists() else {}
keys=[k for k,m in models.items() if m.get("train") and (not m.get("blindDonor") or audit.get(k,{}).get("noDonors"))]
if not keys:quit()
src=(out/"review.py").read_text(encoding="utf-8")
script=src.split('cam.page.evaluate("""')[1].split('"""')[0]
panels=[]
with closing(Camera()) as cam:
 cam.start()
 cam.page.evaluate(script,[read(path/(k+".json")) for k in keys])
 for j,k in enumerate(keys):
  shots=[]
  for idx,face in models[k]["train"]:
   row=db.execute("""select s.metadata,o.description from scenes s join frames f on f.result_key=s.key join observations o on o.key=s.key
    where f.job=1 and f.idx=? and o.osm=? order by json_extract(o.description,'$.pixels') desc limit 1""",(idx,k)).fetchone()
   camera=json.loads(row[0])["camera"]
   wall=json.loads(row[1])
   quality=wall["pixels"]*wall["incidence"]
   shots.append((quality,idx,camera))
  if not shots:continue
  for i,(_,idx,c) in enumerate(sorted(shots,key=lambda x:-x[0])[:3]):
   c["id"]=j
   render=cv2.imdecode(np.frombuffer(base64.b64decode(cam.page.evaluate("c=>window.render(c)",c)),np.uint8),1)
   photo=cv2.imread(str(store.ROOT/"captures"/ds/frames[idx]["file"]))
   img=np.hstack([cv2.resize(t,(640,360),interpolation=cv2.INTER_AREA) for t in (photo,render)])
   img=cv2.copyMakeBorder(img,32,1,1,1,cv2.BORDER_CONSTANT,value=(46,34,25))
   cv2.putText(img,k+"   /   #"+str(idx),(12,22),0,.54,(255,250,240),1,cv2.LINE_AA)
   cv2.putText(img,"Direct fit   /   no full-building blind model",(652,22),0,.54,(255,250,240),1,cv2.LINE_AA)
   cv2.imwrite(str(out/(k+"-direct"+str(i)+".jpg")),img)
   if not i:panels.append(img)
print("Direct only",keys)
if panels:cv2.imwrite(str(out/"direct-only.jpg"),np.vstack(panels))
