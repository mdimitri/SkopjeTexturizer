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

from backend.facade_atlas import multiview as mv,wall_runs as wr,discovery as d
from backend.facade_atlas.camera_check import Camera
import base64,sqlite3,hashlib
from contextlib import closing
dest=out/"partition"
assert path.name==mv.read(dest/"current.json")["version"]
prior=root/mv.read(dest/"before.json")["version"]
old_models=mv.read(prior/"solution.json")
history=mv.read(dest/"history.json")
shapes={k:wr.shape(w) for k,w in wr.survey.scene(lambda p:(store.ROOT/p).read_bytes(),lambda x:None).items() if k in models}
vs=mv.evidence(1,root,6,lambda *a:None)
stations=collections.defaultdict(set)
excluded=collections.defaultdict(set)
links=collections.defaultdict(set)
def remember(k,src,i,c):
 stations[k].add(tuple(round(c[x],1) for x in ("x","z")))
 links[k].add((src,i))
for v in vs:remember(v["osm"],ds,v["idx"],v["camera"])
with closing(sqlite3.connect("file:work/facade_atlas/atlas.sqlite?mode=ro",uri=True)) as main:
 main.row_factory=sqlite3.Row
 for j in sorted(set(r["job"] for r in history)):
  for r in mv.rows(main,j):
   remember(r["osm"],r["dataset"],r["idx"],json.loads(r["metadata"])["camera"])
lookup={}
for src in {ds}|{r["dataset"] for r in history}:
 for f in csv.DictReader(open(store.ROOT/"captures"/src/"manifest.csv",encoding="utf-8-sig")):
  t=(src,int(f["idx"]))
  links[f["osm_building_id"]].add(t)
  lookup[t]=f
def pano(t):
 f=lookup[t]
 return tuple(f[x] for x in ("pano_lat","pano_lng"))
digest=collections.defaultdict(str)
def sha(t):
 if t not in digest:
  digest[t]=hashlib.sha256((store.ROOT/"captures"/t[0]/lookup[t]["file"]).read_bytes()).hexdigest()
 return digest[t]
baseline=mv.read(out/"vertical/results.json")
meta={}
for k,m in models.items():
 photos={sha(t) for t in links[k]}
 panos={pano(t) for t in links[k]}
 good=[r for r in records+history if d.eligible(r) and r["osm"]!=k and
       not photos.intersection(r["hashes"]) and not stations[k].intersection(map(tuple,r["stations"])) and
       not panos.intersection(pano((r["dataset"],i)) for i in r["views"])]
 blind=wr.draft(k,shapes,{},good)
 assert not blind["train"] and all(f.get("donor")!=k for f in blind["faces"])
 mv.write(dest/"hidden"/(k+".json"),dict(blind,boxes=wr.geometry(blind)))
 options=[v for v in vs if v["osm"]==k and v["pixels"]>=6000 and v["incidence"]>=.26]
 def quality(v):
  return v["pixels"]*v["incidence"]*(1 if v.get("pitch") else .33)
 options.sort(key=quality,reverse=True)
 def cross(p):return sorted({(f["survey"],f["prototype"][0]) for f in p["faces"] if f.get("survey") and f["survey"]!=ds})
 meta[k]=dict(direct=m.get("support") or ("context" if m.get("inferred") else "specialist"),
    blind=blind["support"],directTransfer=cross(m),hiddenTransfer=cross(blind),excluded=len(photos),
    camera=options[0]["idx"] if options else None,views=len(m["train"]),scores={})
mv.write(dest/"meta.json",meta)
print("hidden",collections.Counter(v["blind"] for v in meta.values()),flush=True)
script=(out/"review.py").read_text(encoding="utf-8").split('cam.page.evaluate("""')[1].split('"""')[0]
script=script.replace("const meshes=models.map","if(window.destroy)window.destroy();window.destroy=()=>renderer.dispose();const meshes=models.map")
def columns(v):
 f=next((root/"profiles").glob("*/"+v["scene"]+"-"+str(v["label"])+".json"),None)
 if not f:return
 p=mv.read(f)
 sky=np.asarray(p["sky"],float)
 w,h=p["shape"]
 x=(np.arange(len(sky))+.5)*w/len(sky)
 q=np.asarray(p["warp"])@np.stack([x,sky*h/v["height"],np.ones_like(x)])
 u,t=q[:2]/q[2]*np.array([[1280/v["camera"]["width"]],[720/v["camera"]["height"]]])
 valid=(u>=0)&(u<1280)&(t>5)&(t<680)
 if valid.sum()>=5:return u[valid].astype(int),t[valid]
def tile(image,label):
 t=cv2.resize(image,(480,270),interpolation=cv2.INTER_AREA)
 t=cv2.copyMakeBorder(t,32,1,1,1,cv2.BORDER_CONSTANT,value=(47,34,26))
 cv2.putText(t,label,(10,22),0,.55,(251,245,225),1,cv2.LINE_AA)
 return t
def score(img,xy):
 u,y=xy
 mask=np.max(abs(img[:,u].astype(float)-[237,230,220]),axis=2)>12
 return round(float(np.median(abs(y-np.where(mask.any(0),mask.argmax(0),720)))),2)
before=root/mv.read(dest/"first-current.json")["version"]
first=mv.read(dest/"first-results.json")
keys=[]
for k in meta:
 if mv.read(before/(k+".json"))["boxes"]!=mv.read(path/(k+".json"))["boxes"]:
  keys.append(k)
 else:
  meta[k]["scores"]=first[k]["scores"]
mv.write(dest/"changed.json",keys)
print("Re-render",keys)
with closing(Camera()) as cam:
 cam.start()
 for start in range(0,len(keys),7):
  group=keys[start:start+7]
  print("render",start,flush=True)
  full=[mv.read(folder/(k+".json")) for k in group for folder in (dest/"hidden",prior,path)]
  cam.page.evaluate(script,[{x:a[x] for x in ("boxes","angle","center")} for a in full])
  for j,k in enumerate(group):
   entry=meta[k]
   idx=entry["camera"]
   observed=[v for v in vs if v["osm"]==k and v.get("pitch") and v["pixels"]>=12000 and v["incidence"]>=.4]
   chosen=max([v for v in vs if v["idx"]==idx and v["osm"]==k],key=quality,default=None)
   checks=[(v,columns(v)) for v in sorted(observed,key=quality,reverse=True)]
   checks=[(v,xy) for v,xy in checks if xy is not None and str(v["idx"]) in baseline[k]["scores"]]
   if chosen:
    photo=cv2.imread(str(store.ROOT/"captures"/ds/frames[idx]["file"]))
    tiles=[tile(photo,k+"   /   #"+str(idx))]
   else:
    tiles=[tile(np.full((270,480,3),74,np.uint8),k+"   /   no usable photo")]
   done=set()
   for v,xy in [(chosen,columns(chosen) if chosen else None)]+checks:
    if v and v["idx"] in done:continue
    if v:done.add(v["idx"])
    compare={}
    for n,name in enumerate(["blind","previous","direct"]):
     c=dict(v["camera"]) if v else dict(orbit=[1,.72,1.3],b=j*3+2,y=shapes[k]["height"]/2)
     if not v:c["orbit"]=(np.array(c["orbit"])*max(shapes[k]["extent"]+[shapes[k]["height"]])*1.25).tolist()
     c["id"]=j*3+n
     image=cv2.imdecode(np.frombuffer(base64.b64decode(cam.page.evaluate("c=>window.render(c)",c)),np.uint8),1)
     if xy is not None:compare[name]=score(image,xy)
     if v is chosen:tiles.append(tile(image,["Hidden / "+entry["blind"],"Previous draft","New / "+entry["direct"]][n]))
    if compare and str(v["idx"]) in baseline[k]["scores"]:entry["scores"][str(v["idx"])]=compare
   cv2.imwrite(str(dest/(k+".jpg")),np.hstack(tiles))
   mv.write(dest/"scores"/(k+".json"),entry)
mv.write(dest/"results.json",meta)
