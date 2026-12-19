from common import *
frames=cameras()
folder=out/"images"
folder.mkdir(exist_ok=True)
def ident(v):
 return "AB"[v["survey"]-1]+str(v["idx"]%100000)+"."+str(v["face"])
def qualify(v):
 return v["pixels"]>=28000 and v["incidence"]>=.4 and v["coverage"]>=.09
def order(v):
 return v["osm"],v["face"],v["idx"]
group=sorted([v for v in vs if qualify(v)],key=order)
print("clear",len(group),len({v["idx"] for v in group}),flush=True)
def tile(v):
 f=frames[v["idx"]]
 photo=cv2.imread(str(store.ROOT/"captures"/f["dataset"]/f["file"]),cv2.IMREAD_REDUCED_COLOR_4)
 image=np.full((110,185,3),[43,33,23],np.uint8)
 image[15:]=cv2.resize(photo,(185,95),interpolation=cv2.INTER_AREA)
 cv2.putText(image,ident(v)+" "+v["osm"][4:],(3,12),0,.365,(223,235,255),1,cv2.LINE_AA)
 return image
def stack(l,n):
 while len(l)%n:l.append(np.zeros_like(l[0]))
 return np.vstack([np.hstack(l[j:j+n]) for j in range(0,len(l),n)])
with ThreadPoolExecutor(6) as pool:
 for i in range(0,len(group),100):
  path=folder/("photos"+str(i//100)+".jpg")
  if not path.exists():cv2.imwrite(str(path),stack(list(pool.map(tile,group[i:i+100])),10),[1,91])
  print(i,flush=True)
mv.write(folder/"observations.json",[[ident(v),v["osm"],v["label"],v["pixels"],v["coverage"]] for v in group])
