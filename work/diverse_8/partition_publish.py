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
meta=json.load(open(dest/"results.json"))
prior=root/json.load(open(dest/"before.json"))["version"]

from backend.facade_atlas import multiview as mv,survey
import shutil
target=store.ROOT/"work"/"atlas-reviews"/"Skopje-91-Partition"
target.mkdir(parents=True,exist_ok=True)
ways=survey.scene(lambda p:(store.ROOT/p).read_bytes(),lambda x:None)
vs=mv.evidence(1,root,6,lambda *a:None)
fits=[]
for v in vs:
 if v["osm"] not in models:continue
 c=v["camera"]
 fits.append(dict(camera=[c["x"],c["z"],c["y"]],idx=v["idx"],label=v["label"],osm=v["osm"],face=v["face"],
                  source="Observation",priority=0,quality=v["incidence"],pixels=v["pixels"]))
fits.sort(key=lambda v:-v["pixels"]*v["quality"])
for i in set(f["idx"] for f in fits):
 image=store.ROOT/"captures"/ds/frames[i]["file"]
 if not (target/(str(i)+".jpg")).exists():
  import os
  original=target.parent/"Skopje-91"/(str(i)+".jpg")
  if original.exists():os.link(original,target/original.name)
  else:shutil.copyfile(image,target/(str(i)+".jpg"))
info=mv.read(root/"current.json")
for k,m in info["models"].items():
 m["blindDonor"]=True
 shutil.copyfile(dest/(k+".jpg"),target/(k+".jpg"))
 hidden=mv.read(dest/"hidden"/(k+".json"))
 hidden["sources"]=[n["osm"] for n in hidden["neighbors"]]
 mv.write(target/("hidden-"+k+".json"),hidden)
 for prefix,folder in [("",path),("previous-",prior)]:
  if not prefix and (dest/("top-"+k+".jpg")).exists():
   shutil.copyfile(dest/("top-"+k+".jpg"),target/("top-"+k+".jpg"))
   mv.write(target/(k+".json"),dict(mv.read(folder/(k+".json")),hasTopReview=True))
  else:shutil.copyfile(folder/(k+".json"),target/(prefix+k+".json"))
mv.write(target/"models.json",dict(info,status={"state":"complete"}))
mv.write(target/"overview.json",dict(buildings=[[k,ways[k][2],ways[k][0]] for k in models],fits=fits))
print(target,len(fits))