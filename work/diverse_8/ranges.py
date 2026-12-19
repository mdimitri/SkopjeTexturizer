from evaluate import out,store
import numpy as np
from backend.facade_atlas.multiview import read,write,evidence
from tools.atlas_relief_review import deviation
plate=out/"comparisons"
job=store.latest(store.connect())["id"]
root=store.home()/"multi"/str(job)
path=root/read(root/"current.json")["version"]
vs=evidence(job,root,6,lambda *a:None)
direct=read(path/"solution.json")
ids=read(plate/"audit.json")
rows={}
for key,entry in ids.items():
 if entry.get("noDonors"):continue
 f=plate/("strict-"+key+".json")
 blind=read(f if f.exists() else path/("blind-"+key+".json"))
 g={}
 for idx,face in direct[key]["train"]:
  v=next(v for v in vs if v["idx"]==idx and v["face"]==face and v["osm"]==key)
  p=read(next((root/"structural").glob("*/"+v["scene"]+"-"+str(v["label"])+".json")))
  s=[deviation(m,v,p.get("ranges",[])) for m in (blind,direct[key])]
  if None not in s:g[idx]=s
 if g:rows[key]=g
write(plate/"relief.json",rows)
print("Depth",len(rows),sum(len(g) for g in rows.values()),np.mean([np.mean(list(g.values()),axis=0) for g in rows.values()],axis=0))
