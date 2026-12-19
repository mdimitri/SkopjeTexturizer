from pathlib import Path
import collections,json
read=lambda p: json.loads(p.read_bytes())
src=Path("work/diverse_8")
old=src/"partition"
out=Path("work/connected")
root=out/"trial"
dest=out/"review"
a=src/"isolated/multi/1"/read(old/"current.json")["version"]
ms=read(a/"solution.json")

import hashlib,numpy as np,csv,math
models=read(root/"models.json")
rows=read(dest/"results.json")
allv=read(root/"views1.json")+read(root/"views2.json")
print("counts",len(rows),len(models))
print("district overlap",[(d,len(set(v["osm"] for v in allv if v["survey"]==j)&{k for k,e in rows.items() if e["district"]==d})) for d,j in [("A",2),("B",1)]])
print("Usable",collections.Counter((e["district"],e["camera"] is not None,bool(e["scores"])) for e in rows.values()))
print("guard",[(k,v.get("roofTrial",{}).get("proposal")) for k,v in models.items() if v.get("roofTrial",{}).get("guard")])
for district in ['A','B','AB']:
 keys=[k for k in models if rows[k]["district"] in district]
 def sumk(fun):return sum(fun(models[k]) for k in keys)
 print(district,len(keys),"accepted",sumk(lambda m:bool(m.get('connected'))),"enclosures",sumk(lambda m:len(m.get('connected',{}).get('equipment',[]))),"on",sumk(lambda m:bool(m.get('connected',{}).get('equipment'))),"pitched",sumk(lambda m:m.get('connected',{}).get("pitch",0)>0),"ridges",sumk(lambda m:len(m.get('connected',{}).get("ridges",[]))),"tiers",sumk(lambda m:bool(m.get('connected',{}).get('tiers'))),"parapets",sumk(lambda m:bool(m.get("edgeCorrection"))))
 print(district,"source",collections.Counter(m.get("connected",{}).get("source","retained") for k,m in models.items() if k in keys))
 print(district,"other active survey",collections.Counter((mode,sum(any(dset.endswith(("324959" if rows[k]["district"]=="A" else "345353")) for dset,_ in rows[k][mode]) for k in keys)) for mode in ("directTransfer","hiddenTransfer")))
print("camera #259",rows["osm_38004443"],len(models["osm_38004443"].get("connected",{}).get("equipment",[])))
for k,m in models.items():
 b=read(root/"hidden"/(k+".json"))
 assert not b["train"] and k not in b.get("sources",[]) and not b.get("overhead")
 assert not any(key==k for key,pitch in b.get("connected",{}).get("donors",[]))
 for model in [m,b]:
  if not model.get('connected'):continue
  spec=model["connected"]
  T=np.asarray(spec["xyz"]).reshape(-1,3,3)
  assert len(spec["colors"])==len(T) and np.isfinite(T).all(),k
  assert (np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)>0).all(),k
  counts=collections.Counter(tuple(sorted((tuple(x),tuple(y)))) for a,b0,c in T for x,y in [(a,b0),(b0,c),(c,a)])
  assert all(n==2 for n in counts.values()),(k,collections.Counter(counts.values()))
print('held-out donor exclusions, roof edge pairing and nondegenerate triangles checked')
