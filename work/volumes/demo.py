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

import numpy as np, cv2,sqlite3
db=sqlite3.connect("file:work/connected/isolated/atlas.sqlite?mode=ro",uri=True)
rows=[]
for i in [101236,101047,100723,259,593,100183,101504,100451,100876,100551,1027,786,100585,100980]:
 v=max([v for v in vs if v["idx"]==i],key=lambda q:q['pixels'],default=None)
 if not v:continue
 p=vol/"parts"/(v["scene"]+"-"+str(v["label"])+".png")
 if not p.exists():continue
 img,mask=[cv2.imdecode(np.frombuffer(x,np.uint8),-1) for x in db.execute("select crop,valid from observations where key=? and label=?",(v["scene"],v["label"])).fetchone()]
 x,y,w,h=cv2.boundingRect(mask)
 t=cv2.imread(str(p))
 colors=np.uint8([[24,18,16],[50,44,40],[160,160,160],[255,145,28],[30,190,205],[80,80,150],[80,100,120],[0,70,230],[20,140,126],[112,99,44],[44,155,60],[170,75,161],[10,238,160]])
 a=np.hstack([img,colors[t[:,:,0]]])
 a=np.hstack([img[y:y+h,x:x+w],colors[t[y:y+h,x:x+w,0]]])
 a=cv2.resize(a,(620,250),interpolation=cv2.INTER_AREA)
 cv2.putText(a,str(i),(5,20),0,.64,(0,255,255),2)
 rows.append(a)
print(len(rows))
if len(rows)%2:rows.append(np.zeros_like(rows[0]))
cv2.imwrite('work/volumes/examples.jpg',np.vstack([np.hstack(rows[j:j+2]) for j in range(0,len(rows),2)]))