from second import *
from backend.facade_atlas import surface_refit as sr
order=mv.read(out.parent/"final/order.json")
old=mv.read(prior/"models.json")
new=mv.read(root/"models.json")
def stats(n):
 k=order[n-1]
 m=new[k]
 prev=old[k]
 spec=m.get("surfaceRefit",{})
 sites=[v for v in vs if v["osm"]==k and vp.usable(v) and v["pixels"]>7000 and v["incidence"]>=.37]
 faces=set([a["face"] for a in spec.get("panels",[])+spec.get("decks",[])])
 if not faces:return []
 current=mv.geometry(m)
 before=mv.geometry(prev)
 results=[]
 for face in faces:
  a=volumes.useful([b for b in before if b[8]==face])
  b=volumes.useful([b for b in current if b[8]==face])
  if not a or not b:continue
  rows=[]
  for v in sites:
   if v["face"]!=face:continue
   field=np.load(out.parent/"reading"/(vp.address(v)+".npy"))/255.
   rows.append([volumes.loss(m,r,v,field) for r in (a,b)])
  if rows:
   loss=np.mean(rows,0)
   results.append(dict(id=n,osm=k,face=face,views=len(rows),before=loss[0].tolist(),after=loss[1].tolist()))
 return results
with ThreadPoolExecutor(5) as pool:
 cases=[e for group in pool.map(stats,range(1,195)) for e in group]
for row in cases:print(row["id"],row["face"],row["views"],np.round(np.subtract(row["before"],row["after"]),3))
if cases:print("means",np.mean([r["before"] for r in cases],0),np.mean([r["after"] for r in cases],0))
mv.write(out/"component-errors.json",cases)
