from third import *
order=mv.read(out.parent/"final/order.json")
second_root=out.parent/"round2/trial"
files=[prior,second_root,root]
collections3=[mv.read(f/"models.json") for f in files]
def affected(s):
 return set([p['face'] for p in s.get("decks",[])+s.get("panels",[])]+[p["row"][8] for p in s.get("inserts",[])])
def evaluate(n):
 k=order[n-1]
 models=[group[k] for group in collections3]
 faces=set.union(*[affected(m.get("surfaceRefit",{})) for m in models])
 if not faces:return []
 geometry=[mv.geometry(m) for m in models]
 results=[]
 for face in faces:
  records=[v for v in vs if v["osm"]==k and v["face"]==face and vp.usable(v) and v["pixels"]>=7200 and v["incidence"]>=.37 and v["coverage"]>=.12]
  rows=[volumes.useful([b for b in boxes if b[8]==face]) for boxes in geometry]
  if not all(rows):continue
  by_station={}
  for v in sorted(records,key=lambda q:-q["pixels"]*q["incidence"]):
   by_station.setdefault(tuple(round(v["camera"][a],1) for a in ("x","z")),v)
  loss=[]
  for v in by_station.values():
   t=np.load(out.parent/"reading"/(vp.address(v)+".npy"))/255.
   loss.append(np.array([volumes.loss(m,r,v,t) for m,r in zip(models,rows)]))
  if loss:results.append(dict(n=n,k=k,face=face,views=len(loss),loss=np.mean(loss,0).tolist()))
 return results
with ThreadPoolExecutor(5) as pool:
 data=sum(list(pool.map(evaluate,range(1,195))),[])
print("buildings",len(set(e["n"] for e in data)),"faces",len(data),"observations",sum(e["views"] for e in data))
loss=np.array([e["loss"] for e in data])
print("mean errors",loss.mean(0))
for i in (0,1):
 d=loss[:,i]-loss[:,2]
 print("better",(d>.0001).sum(0),"worse",(d<-.0001).sum(0))
 for j in np.flatnonzero((d<-.02).any(1)):print(data[j]["n"],data[j]["face"],np.round(d[j],3))
mv.write(out/"comparison.json",data)
