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

ms=read(root/"models.json")
vs=[v for j in (1,2) for v in read(root/("views%d.json"%j)) if v["osm"] in ms]
vol=Path("work/volumes")

import sqlite3,random,numpy as np,cv2,hashlib
folder=vol/"bench"
folder.mkdir(exist_ok=True,parents=True)
db=sqlite3.connect("file:work/connected/isolated/atlas.sqlite?mode=ro",uri=True)
seed=20261218
rng=random.Random(seed)
eligible=collections.defaultdict(list)
for v in vs:
 if v["pixels"]>=50000 and v["coverage"]>=.25 and v["incidence"]>=.5 and v["width"]>=4 and v["height"]>=5:
  eligible[v["osm"]].append(v)
sample=[]
used=set()
print("eligible",len(eligible),sum(map(len,eligible.values())))
for k in rng.sample(sorted(eligible),len(eligible)):
 candidates=[v for v in sorted(eligible[k],key=lambda q:(q["idx"],q["label"])) if v["idx"] not in used]
 if not candidates:continue
 v=rng.choice(candidates)
 used.add(v["idx"])
 f=folder/("%02d"%(len(sample)+1))
 f.mkdir(exist_ok=True)
 crop,valid=db.execute("select crop,valid from observations where key=? and label=?",(v["scene"],v["label"])).fetchone()
 (f/"crop.jpg").write_bytes(crop)
 (f/"valid.png").write_bytes(valid)
 img=cv2.imdecode(np.frombuffer(crop,np.uint8),1)
 mask=cv2.imdecode(np.frombuffer(valid,np.uint8),0)
 img[mask==0]=(107,112,115)
 x,y,w,h=cv2.boundingRect(mask)
 cv2.imwrite(str(f/"input.png"),img[y:y+h,x:x+w])
 cv2.imwrite(str(f/"use.png"),mask[y:y+h,x:x+w])
 d=cv2.imread(str(vol/"parts"/(v["scene"]+"-"+str(v["label"])+".png")))
 if d is None:raise ValueError("Incomplete parts")
 cv2.imwrite(str(f/"cmp.png"),d[y:y+h,x:x+w,0])
 rec=dict(name="AB"[v["survey"]-1]+" #"+str(v["idx"]%100000),osm=k,face=v["face"],pixels=v["pixels"],incidence=v["incidence"],coverage=v["coverage"],hash=hashlib.sha256(crop).hexdigest(),rect=[x,y,w,h],label=v["label"],scene=v["scene"])
 print(rec["name"],k,rec["face"],w,h)
 sample.append(rec)
 if len(sample)==10:break
(folder/"sample.json").write_text(json.dumps(dict(seed=seed,eligibleBuildings=len(eligible),images=sample),indent=2),encoding="utf-8")
