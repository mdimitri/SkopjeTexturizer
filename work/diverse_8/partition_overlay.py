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
vs=mv.evidence(1,root,6,lambda *a:None)
detail=dest/("elements-"+path.name)
palette={"window":(225,235,62),"balcony":(58,175,255),"entry":(128,255,86),"material":(236,122,249)}
count=0
for k in models:
 checks=mv.read(detail/(k+".json"))["direct"]["items"]
 ids=collections.Counter(i for r in checks.values() for i in r["views"])
 if not ids:continue
 idx=meta[k]["camera"] if ids[meta[k]["camera"]]>=4 else ids.most_common(1)[0][0]
 m=mv.read(path/(k+".json"))
 im=cv2.imread(str(store.ROOT/"captures"/ds/frames[idx]["file"]))
 layer=im.copy()
 for v in vs:
  if v["osm"]!=k or v["idx"]!=idx:continue
  group=[b for b in m["boxes"] if b[8]==v["face"] and ec.kind(b) and idx in checks.get(ec.key(b),{}).get("views",[])]
  row=db.execute("select valid,description from observations where key=? and label=?",(v["scene"],v["label"])).fetchone()
  h,w=cv2.imdecode(np.frombuffer(row[0],np.uint8),0).shape
  warp=np.array(json.loads(row[1])["warp"])
  for b,(x,y,width,height,scale) in zip(group,ec.rectangles(m,group,v)):
   pts=np.array([[x+dx*width,y+dy*height] for dx,dy in ((-.5,-.5),(-.5,.5),(.5,.5),(.5,-.5))])
   pts[:,0]*=w/v["width"]
   pts[:,1]=h-pts[:,1]*h/v["height"]
   pix=cv2.perspectiveTransform(pts[None],warp)[0].round().astype(np.int32)
   kind=ec.kind(b)
   if kind=="material":
    for a,z in ((0,1),(2,3)):cv2.line(layer,pix[a],pix[z],palette[kind],1,cv2.LINE_AA)
   else:cv2.polylines(layer,[pix],True,palette[kind],2,cv2.LINE_AA)
 view=cv2.addWeighted(layer,.78,im,.22,0)
 view=cv2.copyMakeBorder(view,42,0,0,0,cv2.BORDER_CONSTANT,value=(47,34,26))
 cv2.putText(view,f"{k}    #{idx}   /   projected checks",(12,27),0,.62,(235,235,235),1,cv2.LINE_AA)
 for j,(label,tone) in enumerate(palette.items()):
  cv2.putText(view,label,(510+165*j,27),0,.62,tone,2,cv2.LINE_AA)
 cv2.imwrite(str(dest/("overlay-"+k+".jpg")),view,[cv2.IMWRITE_JPEG_QUALITY,94])
 count+=1
print(count,"overlays")