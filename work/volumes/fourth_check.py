from third import *
import base64
from contextlib import closing
from backend.facade_atlas.camera_check import Camera
ways=survey.scene(lambda p:(store.ROOT/p).read_bytes(),lambda x:None)
models=mv.read(root/"models.json")
meta=mv.read(dest/"meta.json")
baseline=mv.read(archive/"results.json")

frames=cameras()
locations=files(first)|files(second)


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

test=out.parent/"round4/trial/new"
result={}
with closing(Camera()) as cam:
 cam.start()
 for path in test.glob("*.json"):
  k=path.stem
  candidate=mv.read(path)
  original=mv.read(root/"new"/path.name)
  cam.page.evaluate(script,[{x:a[x] for x in ("boxes","angle","center")} for a in [original,candidate]])
  checks={}
  for v in sorted([v for v in vs if v["osm"]==k and v.get("pitch") and v["pixels"]>=12000 and v["incidence"]>=.4],key=quality,reverse=True):
   idx=str(v["idx"])
   if idx not in baseline[k]["scores"] or idx in checks:continue
   xy=columns(v)
   if xy is None:continue
   values=[]
   for n in range(2):
    image=cv2.imdecode(np.frombuffer(base64.b64decode(cam.page.evaluate("c=>window.render(c)",dict(v["camera"],id=n))),np.uint8),1)
    values.append(score(image,xy))
   checks[idx]=values
  assert checks.keys()==baseline[k]["scores"].keys()
  result[k]=checks
  print(k,checks,flush=True)
  boxes=candidate["boxes"]
  for name,rows in [("LOD0",boxes),("LOD1",mv.geometry(candidate,1)),("collision",[b for b in boxes if b[7] in ("structure","roofMesh")])]:
   tower_asset.export(test/(k+"-"+name+".glb"),rows)
mv.write(test.parent/"checks.json",result)
