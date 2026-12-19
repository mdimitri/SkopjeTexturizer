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
now=mv.read(dest/"results.json")
vs=mv.evidence(1,root,6,lambda *a:None)
assert set(meta)==set(now)==planned
def avg(v,label):return np.mean([s[label] for s in v['scores'].values()])
stats=[]
for k,v in now.items():
 assert set(v["scores"])==set(meta[k]["scores"])
 if not v["scores"]:continue
 stats.append([k,avg(v,'blind'),avg(v,'previous'),avg(v,'direct'),avg(meta[k],"previous")])
a=np.array([row[1:] for row in stats])
print("scores",len(stats),sum(len(v["scores"]) for v in now.values()),a.mean(0))
for i in [1,3]:
 print("vs",i,"improved",sum(a[:,2]<a[:,i]),"regressed",sum(a[:,2]>a[:,i]),"unchanged",sum(a[:,2]==a[:,i]))
print("old regressions",[(k,round(o,1),round(n,1),round(b,1)) for k,_,o,n,b in stats if o>b])
print("new regressions",[(k,round(o,1),round(n,1)) for k,_,o,n,b in stats if n>o])
colors=[]
for k,m in now.items():
 idx=m["camera"]
 if not idx:continue
 v=max((v for v in vs if v["idx"]==idx and v["osm"]==k),key=lambda v:v["pixels"]*v["incidence"])
 row=db.execute("select valid,description from observations where key=? and label=?",(v["scene"],v["label"])).fetchone()
 wall=json.loads(row[1])
 mask=cv2.imdecode(np.frombuffer(row[0],np.uint8),0)
 warp=np.diag([480/v["camera"]["width"],270/v["camera"]["height"],1])@np.array(wall["warp"])
 valid=cv2.warpPerspective(mask,warp,(480,270))>0
 tiles=[t[32:-1,1:-1] for t in np.hsplit(cv2.imread(str(dest/(k+".jpg"))),4)]
 for t in tiles[2:]:valid&=np.max(abs(t.astype(float)-[237,230,220]),axis=2)>15
 valid=cv2.erode(valid.astype(np.uint8),np.ones((3,3),np.uint8))>0
 if valid.sum()<1000:continue
 lab=[cv2.cvtColor(t.astype(np.float32)/255,cv2.COLOR_BGR2LAB)[valid,1:] for t in tiles]
 colors.append([k,*[round(float(np.linalg.norm(t-lab[0],axis=1).mean()),3) for t in lab[2:]]])
print("chroma",len(colors),np.mean([c[1:] for c in colors],0),sum(c[2]<c[1] for c in colors),sum(c[2]>c[1] for c in colors))
mv.write(dest/"chroma.json",colors)
for i in range(0,91,10):
 tiles=[cv2.resize(cv2.imread(str(dest/(k+".jpg"))),(680,107),interpolation=cv2.INTER_AREA) for k in list(now)[i:i+10]]
 cv2.imwrite(str(dest/("sheet"+str(i)+".jpg")),np.vstack(tiles))
