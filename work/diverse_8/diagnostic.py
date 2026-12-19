"""Render isolated blind predictions and evaluate projected skylines in a completed survey.

Run python -m tools.atlas_apartment_review JOB OUTPUT_DIRECTORY.
"""
from evaluate import store,ds,out as base
import csv,json
from pathlib import Path
from contextlib import closing
import cv2
import numpy as np
from backend.facade_atlas.multiview import store, read, write, rows, evidence, geometry
import sys
import math
job=store.latest(store.connect())["id"]
frames={int(r["idx"]):r for r in csv.DictReader(open(store.ROOT/"captures"/ds/"manifest.csv",encoding="utf-8-sig"))}
station={i:(r["pano_lat"],r["pano_lng"]) for i,r in frames.items()}
digests={int(i):h for i,h in read(base/"hashes.json").items()}
audit={}
out=base/"palette_test"
out.mkdir(exist_ok=True)
root=store.home()/"multi"/str(job)
views=evidence(job,root,6,lambda *a:None)
from backend.facade_atlas.multi_api import current
info=current(job)
if not info.get("version"):
 raise SystemExit("Survey reconstruction is stale. Resume the solver before rendering.")
path=root/info["version"]
if not (path/"solution.json").is_file():
 raise SystemExit("Build combined models before reviewing this survey.")
models={}
from color_diagnostic import solve
standard=read(path/"solution.json")
path=out/"models"
path.mkdir(exist_ok=True)
towers={k:v for k,v in standard.items() if not v.get("family")}
direct=solve(job,views,towers,lambda *a:print(*a,flush=True),path)
write(path/"solution.json",direct)
print("Added",sorted(set(direct)-set(standard)),flush=True)
keys=[k for k,p in direct.items() if k not in standard and p["train"] and p.get("blindDonor")]
if not keys:
 raise SystemExit("No held-out predictions are available for this survey.")
def stricter(k,ban):
 from backend.facade_atlas import apartment_family as af, block_context as bc,survey
 ways=survey.scene(lambda p:(store.ROOT/p).read_bytes(),lambda x:None)
 blocks={key:b for key in read(base/"cohorts.json")["planned"] if key not in [id for id,m in direct.items() if not m.get("family")] and (b:=bc.outline(ways[key]))}
 groups={key:[] for key in blocks}
 profiles={}
 for v in views:
  if v["idx"] in ban or v["osm"] not in blocks or not bc.independent(blocks[v["osm"]],[v]):continue
  name=v["scene"]+"-"+str(v["label"])+".json"
  entry=next((root/"profiles").glob("*/"+name),None)
  if entry is None:continue
  p=read(entry)
  p.update(read(next((root/"structural").glob("*/"+name))))
  groups[v["osm"]].append(v)
  profiles[v["idx"],v["osm"],v["face"]]=p
 return af.blind(k,blocks,groups,views,profiles)
for k in list(keys):
 f=read(path/("blind-"+k+".json"))
 target={v["idx"] for v in views if v["osm"]==k}|{i for i,r in frames.items() if r["osm_building_id"]==k}
 stations={station[i] for i in target}
 images={digests[i] for i in target}
 ban={i for i in frames if station[i] in stations or digests[i] in images}
 overlap=sorted(ban.intersection(i for group in f["training"].values() for i in group))
 audit[k]=dict(excluded=len(ban),recomputed=overlap)
 if overlap:
  f=stricter(k,ban)
  if not f:
   audit[k]["noDonors"]=True
   keys.remove(k)
   continue
  write(out/("strict-"+k+".json"),f)
 forbidden={tuple(round(v["camera"][a],1) for a in ("x","z")) for v in views if v["osm"]==k}
 assert k not in f["training"]
 ids={idx for values in f["training"].values() for idx in values}
 assert not ban.intersection(ids)
 assert not any(v["idx"] in ids and tuple(round(v["camera"][a],1) for a in ("x","z")) in forbidden for v in views)
 g=dict(f["grid"],pitch=f.get("baselinePitch",f["grid"]["pitch"]),count=max(2,round(f["widths"][0]/15.5)))
 baseline=dict(f,sections=[],grid=g,descriptor=dict(cool=.3))
 for name,m in [("blind",f),("direct",direct[k]),("fixed",baseline)]:
  models[k,name]=dict(m,boxes=geometry(m))

from backend.facade_atlas.camera_check import Camera
import base64
write(out/"audit.json",audit)
print("Scoring",len(keys),"paired buildings",flush=True)
out.mkdir(parents=True,exist_ok=True)
with closing(Camera()) as cam:
 cam.start();print(cam.device)
 cam.page.evaluate("""async models=>{
 const T=await import("three"),{buildingMesh}=await import("/grammar/multiview.js");
 const renderer=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true,powerPreference:"high-performance"});
 const scene=new T.Scene(),camera=new T.PerspectiveCamera(43,16/9,.1,10000);
 scene.background=new T.Color(0xdce6ed);
 scene.add(new T.HemisphereLight(0xffffff,0xdfebff,1.55));
 const sun=new T.DirectionalLight(0xfff7ee,2.3);sun.position.set(-5,9,10);scene.add(sun);
 const meshes=models.map(m=>buildingMesh(m));
 scene.add(...meshes);
 renderer.shadowMap.enabled=true;
 renderer.shadowMap.type=T.PCFSoftShadowMap;
 sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);
 Object.assign(sun.shadow.camera,{left:-65,right:65,top:65,bottom:-65,near:.1,far:300});
 sun.shadow.camera.updateProjectionMatrix();sun.shadow.normalBias=.035;
 scene.add(sun.target);
 meshes.forEach(m=>{m.castShadow=true;m.receiveShadow=true});
 window.render=(c)=>{
  renderer.setSize(1280,720); meshes.forEach((m,i)=>m.visible=i===c.id);
  const obj=meshes[c.id];
  sun.target.position.copy(obj.position);sun.target.position.y=13;
  sun.position.copy(sun.target.position).add(new T.Vector3(-65,76,-93));
  const deg=Math.PI/180;
  if(c.orbit){
   const b=meshes[c.b??1];
   const center=c.b===undefined?new T.Vector3(3810,10,1388):b.position.clone();
   if(c.b!==undefined)center.y=c.y;
   camera.position.copy(center).add(new T.Vector3(...c.orbit));
   camera.lookAt(center);camera.fov=39;
  }else{
   camera.position.set(c.x,c.y,-c.z);
   camera.rotation.set(c.pitch*deg,-c.yaw*deg,c.roll*deg,"YXZ");
   camera.fov=2*Math.atan(Math.tan(c.fov*deg/2)/camera.aspect)/deg;
  }
  camera.updateProjectionMatrix();renderer.render(scene,camera);
  return renderer.domElement.toDataURL("image/jpeg",.96).split(",")[1];
 };
}""", [p for p in models.values()])

 rows_orbit=[]
 for k in keys:
  row=[]
  for name in ['blind','direct']:
   m=models[k,name]
   sign=1 if m["sides"][0]==direct[k]["front"] else -1
   theta=m["angle"]+.38
   distance=max(66,m['widths'][0]*1.05)
   c=dict(id=list(models).index((k,name)),orbit=[distance*math.sin(theta)*sign,distance*.53,distance*math.cos(theta)*sign],y=16)
   c['b']=c['id']
   img=cv2.imdecode(np.frombuffer(base64.b64decode(cam.page.evaluate("c=>window.render(c)",c)),np.uint8),1)
   cv2.imwrite(str(out/(k+"-"+name+"-orbit.jpg")),img)
   tile=cv2.resize(img,(550,309),interpolation=cv2.INTER_AREA)
   cv2.putText(tile,k+" / "+name,(10,22),0,.53,(40,32,28),1,cv2.LINE_AA)
   row.append(tile)
  rows_orbit.append(np.hstack(row))
 cv2.imwrite(str(out/"roofs.jpg"),np.vstack(rows_orbit))
 comparisons=[]
 scores={}
 write(out/"survey.json",dict(version=info["version"],job=job,device=cam.device))
 with closing(store.connect()) as db:
  rr=rows(db,job)
 for k in keys:
  print(k,flush=True)
  shots=[]
  for idx,face in direct[k]["train"]:
   v=next(v for v in views if v["idx"]==idx and v["face"]==face and v["osm"]==k)
   plate=out/(k+"-"+str(idx)+".jpg")
   check=plate.with_suffix(".json")
   if check.exists() and plate.exists() and read(check)["revision"]==info["version"]:
    cached=read(check)["scores"]
    if cached:scores.setdefault(k,{})[idx]=cached
    shots.append((idx,cv2.resize(cv2.imread(str(plate))[:,:1932],(1347,283))))
    continue
   profile=read(next((root/"profiles").glob("*/"+v["scene"]+"-"+str(v["label"])+".json")))
   ww,hh=profile["shape"]
   sky=np.array(profile["sky"],float)
   x=(np.arange(len(sky))+.5)*ww/len(sky)
   y=sky*hh/v["height"]
   q=np.array(profile["warp"])@np.stack([x,y,np.ones_like(x)])
   u,t=q[:2]/q[2]*np.array([[1280/v["camera"]["width"]],[720/v["camera"]["height"]]])
   ok=(u>=0)&(u<1280)&(t>5)&(t<680)
   tiles=[]
   errors={}
   r=next(r for r in rr if r["idx"]==idx)
   photo=cv2.imread(str(store.ROOT/'captures'/r['dataset']/r['file']))
   tiles.append(photo)
   for name in ("blind","direct","fixed"):
    c=dict(v["camera"],id=list(models).index((k,name)))
    data=base64.b64decode(cam.page.evaluate("c=>window.render(c)",c))
    render=cv2.imdecode(np.frombuffer(data,np.uint8),1)
    tiles.append(render)
    mask=np.max(abs(render.astype(float)-np.array([237,230,220])),axis=2)>12
    if ok.sum()>=5:
     columns=mask[:,u[ok].astype(int)]
     top=np.where(columns.any(0),columns.argmax(0),720)
     errors[name]=round(float(np.median(abs(t[ok]-top))),2)
   if errors:scores.setdefault(k,{})[idx]=errors
   def panel(w,labels):
    parts=[]
    for a,label in zip(tiles,labels):
     tile=cv2.resize(a,(w,round(w*9/16)),interpolation=cv2.INTER_AREA)
     tile=cv2.copyMakeBorder(tile,30,3,2,2,cv2.BORDER_CONSTANT,value=(46,34,25))
     cv2.putText(tile,label,(10,21),0,.51,(251,245,225),1,cv2.LINE_AA)
     parts.append(tile)
    return np.hstack(parts)
   labels=[k+"   /   #"+str(idx),"Blind   /   palette check off","Direct   /   palette check off","Regular baseline"]
   cv2.imwrite(str(out/(k+"-"+str(idx)+".jpg")),panel(640,labels))
   write(check,dict(revision=info["version"],scores=errors,valid=int(ok.sum()),face=face,pixels=v["pixels"],incidence=v["incidence"],coverage=v["coverage"],target=frames[idx]["osm_building_id"]))
   shots.append((idx,panel(445,labels[:3])))
  comparisons.append(shots)
  write(out/"errors.json",scores)
 write(out/"errors.json",scores)
 write(out/"survey.json",dict(version=info["version"],job=job,device=cam.device))
 for k,frames in scores.items():
  print(k,len(frames),{n:round(float(np.mean([v[n] for v in frames.values()])),1) for n in ("blind","direct","fixed")})
 for i,ls in enumerate(comparisons):
  cv2.imwrite(str(out/("sheet"+str(i)+".jpg")),np.vstack([img for _,img in ls[:2]]))
