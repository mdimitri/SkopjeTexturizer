from combined import *
import base64
from contextlib import closing
from backend.facade_atlas.camera_check import Camera
ways=survey.scene(lambda p:(store.ROOT/p).read_bytes(),lambda x:None)
models=mv.read(root/"models.json")
meta=mv.read(dest/"meta.json")
baseline=mv.read(old/"results.json")
vs=mv.read(root/"views1.json")+mv.read(root/"views2.json")
frames=cameras()
locations=files(first)|files(second)
from furnish import update
changed=update(models,vs,locations)
shapes={k:wr.shape(ways[k]) for k in models}
def quality(v):return v["pixels"]*v["incidence"]*(1 if v.get("pitch") else .33)
(dest/"scores").mkdir(exist_ok=True)
script=(src/"review.py").read_text(encoding="utf-8").split('cam.page.evaluate("""')[1].split('"""')[0]
script=script.replace("const meshes=models.map","if(window.destroy)window.destroy();window.destroy=()=>renderer.dispose();const meshes=models.map")
def columns(v):
 f=locations.get(v["scene"]+"-"+str(v["label"])+".json")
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
keys=[]
for k in meta:
 f=dest/"scores"/(k+".json")
 if f.exists() and mv.read(f).get("rooms",0)==len(models[k].get("connected",{}).get("equipment",[])):meta[k]=mv.read(f)
 else:keys.append(k)
with closing(Camera()) as cam:
 cam.start()
 for start in range(0,len(keys),7):
  group=keys[start:start+7]
  print("render",start,flush=True)
  full=[mv.read(folder/(k+".json")) for k in group for folder in (root/"hidden",root/"previous",root/"new")]
  cam.page.evaluate(script,[{x:a[x] for x in ("boxes","angle","center")} for a in full])
  for j,k in enumerate(group):
   entry=meta[k]
   entry["rooms"]=len(models[k].get("connected",{}).get("equipment",[]))
   idx=entry["camera"]
   observed=[v for v in vs if v["osm"]==k and v.get("pitch") and v["pixels"]>=12000 and v["incidence"]>=.4]
   chosen=max([v for v in vs if v["idx"]==idx and v["osm"]==k],key=quality,default=None)
   checks=[(v,columns(v)) for v in sorted(observed,key=quality,reverse=True)]
   checks=[(v,xy) for v,xy in checks if xy is not None and (k not in baseline or str(v["idx"]) in baseline[k]["scores"])]
   if k not in baseline:checks=list({v["idx"]:(v,xy) for v,xy in checks}.values())[:3]
   if chosen:
    photo=cv2.imread(str(store.ROOT/"captures"/frames[idx]["dataset"]/frames[idx]["file"]))
    tiles=[tile(photo,k+" / "+"AB"[idx//100000]+" #"+str(idx%100000))]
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
    if compare and (k not in baseline or str(v["idx"]) in baseline[k]["scores"]):entry["scores"][str(v["idx"])]=compare
   if k in baseline:assert entry["scores"].keys()==baseline[k]["scores"].keys(),k
   cv2.imwrite(str(dest/(k+".jpg")),np.hstack(tiles))
   mv.write(dest/"scores"/(k+".json"),entry)
def guard(meta,models):
 """Keep full candidates and scores. Promote only non-regressing complete meshes."""
 for k,e in meta.items():
  if not any(s["direct"]>s["previous"] for s in e["scores"].values()):continue
  case=dest/"rejected"
  case.mkdir(exist_ok=True)
  mv.write(case/(k+".json"),dict(proposal=models[k],evidence=e))
  shutil.copyfile(dest/(k+".jpg"),case/(k+".jpg"))
  m=mv.read(root/"previous"/(k+".json"))
  boxes=m.pop("boxes")
  tested=models[k]["roofTrial"]
  m["roofTrial"]=dict(tested,accepted=False,guard="rendered review",proposal=e["scores"])
  models[k]=m
  blocks=[("LOD0",boxes),("LOD1",mv.geometry(m,1)),("collision",[b for b in boxes if b[7] in ("structure","roofMesh")])]
  assets=[tower_asset.export(root/"new"/(k+"-"+name+".glb"),rows) for name,rows in blocks]
  mv.write(root/"new"/(k+".json"),dict(m,boxes=boxes,assets=assets))
  print("RGB guard",k,e["scores"])
  # The accepted candidate is now exactly the previous mesh. Re-render it
  # independently to obtain the final score and descriptive labels.
  e["scores"]={}
  e["guard"]=True
  e["rooms"]=0
 mv.write(root/"models.json",models)
 mv.write(dest/"guardmeta.json",meta)

guard(meta,models)
keys=[k for k in meta if meta[k].get("guard")]
if keys:
 with closing(Camera()) as cam:
  cam.start()
  for start in range(0,len(keys),7):
   group=keys[start:start+7]
   print("render",start,flush=True)
   full=[mv.read(folder/(k+".json")) for k in group for folder in (root/"hidden",root/"previous",root/"new")]
   cam.page.evaluate(script,[{x:a[x] for x in ("boxes","angle","center")} for a in full])
   for j,k in enumerate(group):
    entry=meta[k]
    idx=entry["camera"]
    observed=[v for v in vs if v["osm"]==k and v.get("pitch") and v["pixels"]>=12000 and v["incidence"]>=.4]
    chosen=max([v for v in vs if v["idx"]==idx and v["osm"]==k],key=quality,default=None)
    checks=[(v,columns(v)) for v in sorted(observed,key=quality,reverse=True)]
    checks=[(v,xy) for v,xy in checks if xy is not None and (k not in baseline or str(v["idx"]) in baseline[k]["scores"])]
    if k not in baseline:checks=list({v["idx"]:(v,xy) for v,xy in checks}.values())[:3]
    if chosen:
     photo=cv2.imread(str(store.ROOT/"captures"/frames[idx]["dataset"]/frames[idx]["file"]))
     tiles=[tile(photo,k+" / "+"AB"[idx//100000]+" #"+str(idx%100000))]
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
     if compare and (k not in baseline or str(v["idx"]) in baseline[k]["scores"]):entry["scores"][str(v["idx"])]=compare
    if k in baseline:assert entry["scores"].keys()==baseline[k]["scores"].keys(),k
    cv2.imwrite(str(dest/(k+".jpg")),np.hstack(tiles))
    mv.write(dest/"scores"/(k+".json"),entry)
mv.write(dest/"results.json",meta)

