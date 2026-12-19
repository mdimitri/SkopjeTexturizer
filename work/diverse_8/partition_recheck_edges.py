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

from backend.facade_atlas import multiview as mv,element_check as ec
assert path.name==mv.read(dest/"current.json")["version"]
vs=mv.evidence(1,root,6,lambda *a:None)
detail=dest/("elements-"+path.name)
detail.mkdir(exist_ok=True)
result={}
with ec.ThreadPoolExecutor(5) as pool:
 for k,m in models.items():
  f=detail/(k+".json")
  if not f.exists():
   checks={}
   group=[v for v in vs if v["osm"]==k]
   for label,folder in [("blind",dest/"hidden"),("previous",prior),("direct",path)]:
    old=mv.read(dest/"first-current.json")["version"]
    if label!="direct" or k not in mv.read(dest/"changed.json"):
     checks[label]=mv.read(dest/("elements-"+old)/(k+".json"))[label]
     continue
    p=mv.read(folder/(k+".json"))
    checks[label]=ec.verify(p,group,p["boxes"],pool)
   mv.write(f,checks)
  result[k]=mv.read(f)
  print(k,flush=True)
rows=[]
for k,checks in result.items():
 for label,review in checks.items():
  for ident,r in review["items"].items():
   rows.append([k,label,r["kind"],ident,r["support"]," ".join(map(str,r["views"]))])
with open(dest/"elements.csv","w",newline="") as stream:
 w=csv.writer(stream);w.writerow(["building","pass","element","face_tag_xyz_whd","alignment_higher_better","photos"]);w.writerows(rows)
for tag in ("window","balcony","entry","material"):
 for label in ("blind","previous","direct"):
  vals=[r[4] for r in rows if r[1]==label and r[2]==tag]
  print(tag,label,len(vals),round(float(np.mean(vals)),4) if vals else None)
counts=collections.Counter()
for m in models.values():counts.update(m.get("elementReview",{}).get("counts",{}))
print(counts)