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
dest=out/"verified"
meta=json.load(open(out/"detail/results.json"))
prior=root/json.load(open(dest/"before.json"))["version"]

from backend.facade_atlas import multiview as mv,roof_projection as rp
import torch,math
vs=mv.evidence(1,root,6,lambda *a:None)
prior_models=mv.read(prior/"solution.json")
files={p.name:p for p in (root/"profiles").glob("*/*.json")}
for k,m in models.items():
 if not m.get("skyline") or m.get("splitRoof"):continue
 p=prior_models[k]
 candidates=[]
 for v in vs:
  f=files.get(v["scene"]+"-"+str(v["label"])+".json")
  if v["osm"]==k and v.get("pitch") and v["pixels"]>12000 and v["incidence"]>=.4 and f:
   xy=rp.landmarks(v,mv.read(f))
   if xy is not None:candidates.append((v,xy))
 def weight(item):
  v,xy=item
  return math.sqrt(v["pixels"]*v["incidence"])*min(1,xy.shape[1]/36)*min(1,np.ptp(xy[0])/250)
 obs=[]
 for v,xy in sorted(candidates,key=weight,reverse=True):
  if all(math.dist([q["camera"][a] for a in ("x","z")],[v["camera"][a] for a in ("x","z")])>=2 for q,_ in obs):obs.append((v,xy))
 if not obs:continue
 n=p["grid"]["levels"]
 h=n*p["grid"]["pitch"]
 revert=-p["skyline"]["shift"]
 shift=np.unique(np.r_[0.,revert,np.arange(-3,3.01,.12)])
 err=rp.errors(rp.roof_edges(mv.geometry(p,1),h),p["center"],obs,torch.tensor(shift,device="cuda",dtype=torch.float32),"cuda").cpu().numpy()
 w=np.array(list(map(weight,obs)))
 cost=np.average(err,axis=0,weights=w)+abs(shift)*.65
 best=shift[cost.argmin()]
 if abs(best)>.01 or m['roofReview']['shift']:
  print(k,round(m["roofReview"]["shift"],2),round(best,2),round(float(cost[np.argmin(abs(shift))]-min(cost)),2),flush=True)