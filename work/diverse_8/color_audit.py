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
dest=out/"detail"
meta=json.load(open(out/"reuse/results.json"))
prior=root/json.load(open(dest/"before.json"))["version"]

from backend.facade_atlas import multiview as mv
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
vs=mv.evidence(1,root,6,lambda *a:None)
groups=collections.defaultdict(list)
for v in vs:
 if v['osm'] in models:groups[v["idx"]].append(v)
def collect(i):
 img=cv2.imread(str(store.ROOT/"captures"/ds/frames[i]["file"]))
 tile=cv2.resize(img,(176,99),interpolation=cv2.INTER_AREA)
 tile=cv2.copyMakeBorder(tile,17,13,0,0,cv2.BORDER_CONSTANT,value=(47,34,26))
 cv2.putText(tile,"#"+str(i)+"  "+frames[i]["osm_building_id"],(3,12),0,.35,(255,255,255),1,cv2.LINE_AA)
 v=max(groups[i],key=lambda v:v["pixels"],default=None)
 swatches=[]
 if v and v["pixels"]>6000:
  with closing(store.connect()) as conn:
   pair=conn.execute("select crop,valid from observations where key=? and label=?",(v["scene"],v["label"])).fetchone()
  crop,mask=[cv2.imdecode(np.frombuffer(x,np.uint8),-1) for x in pair]
  grey=cv2.cvtColor(crop,cv2.COLOR_BGR2GRAY)
  use=(mask>0)&(abs(cv2.Laplacian(grey,cv2.CV_32F))<12)
  for j,cols in enumerate(np.array_split(np.arange(crop.shape[1]),8)):
   pixels=crop[:,cols][use[:,cols]]
   if len(pixels)>100:
    light=pixels.mean(1)
    color=np.median(pixels[light>=np.percentile(light,56)],axis=0).astype(int)
    tile[-12:,j*22:(j+1)*22]=color
    swatches.append(color[::-1].tolist())
 return tile,dict(idx=i,wall=v["osm"] if v else None,observed=swatches)
cv2.setNumThreads(1)
order=sorted(frames,key=lambda i:(frames[i]["osm_building_id"],i))
with ThreadPoolExecutor(6) as pool:
 items=list(pool.map(collect,order))
mv.write(dest/"camera-colors.json",[r for _,r in items])
for start in range(0,len(order),100):
 tiles=[t for t,_ in items[start:start+100]]
 tiles.extend(np.zeros_like(tiles[0]) for _ in range(-len(tiles)%10))
 cv2.imwrite(str(dest/("cameras"+str(start)+".jpg")),np.vstack([np.hstack(tiles[i:i+10]) for i in range(0,len(tiles),10)]))
print(len(items),sum(bool(r["observed"]) for t,r in items))