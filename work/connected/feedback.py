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

import numpy as np,cv2
def sheet(name,ids,prefix="",width=1500):
 images=[]
 for k in ids:
  img=cv2.imread(str(dest/(prefix+"osm_"+str(k)+".jpg")))
  images.append(cv2.resize(img,(width,int(img.shape[0]*width/img.shape[1])),interpolation=cv2.INTER_AREA))
 cv2.imwrite(str(dest/(name+".jpg")),np.vstack(images),[cv2.IMWRITE_JPEG_QUALITY,96])
sheet("street",[38004443,1174836237,763789584,38004667,136167846])
sheet("angles",[127325225,38004443,136167846,38003256],"orbit-")
sheet("roof-review",[127325225,38004443,136167846,38003256],"top-")
