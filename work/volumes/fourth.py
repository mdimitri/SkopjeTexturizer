from third import *
from contextlib import closing
from backend.facade_atlas.camera_check import Camera
import base64,math
folder=store.ROOT/"photogrammetry"/"facade_review_194_round_04"
folder.mkdir(exist_ok=True)
frames=cameras()
meta=mv.read(archive/"results.json")
models=mv.read(root/"models.json")
cams={v['idx']:v['camera'] for v in vs}
script=(src/"review.py").read_text(encoding="utf-8").split('cam.page.evaluate("""')[1].split('"""')[0]
script=script.replace("const meshes=models.map","if(window.destroy)window.destroy();window.destroy=()=>renderer.dispose();const meshes=models.map")
def pick(k):
 m=models[k]
 opts=[v for v in vs if v["osm"]==k and v["idx"] in frames]
 def quality(v):return v['pixels']*v['incidence']**.7*min(1,v['coverage']*3)
 opts.sort(key=quality,reverse=True)
 chosen=[]
 if opts:chosen=[opts[0]["idx"]]
 elif not opts:
  # Score the angular proximity of the target center to the optical axis.
  scored=[]
  for i,c in cams.items():
   if i not in frames:continue
   x,z=np.subtract(m["center"],[c["x"],c["z"]])
   d=math.hypot(x,z)
   diff=abs((math.degrees(math.atan2(x,z))-c["yaw"]+180)%360-180)
   if diff>.38*c["fov"] or d<7:continue
   scored.append((diff+abs(d-36)*.38-(40 if frames[i]["osm_building_id"]==k else 0),i))
  chosen=[min(scored)[1]]
 for v in opts:
  if len(chosen)>=2:break
  i=v["idx"]
  if i==chosen[0] or v['pixels']<16000:continue
  if v["face"]!=opts[0]["face"] or abs(v['eye']-opts[0]['eye'])>12:chosen.append(i)
 return chosen,opts
def title(pic,txt):
 pic=cv2.copyMakeBorder(pic,35,0,1,1,cv2.BORDER_CONSTANT,value=(47,33,23))
 cv2.putText(pic,txt,(12,25),0,.64,(250,246,230),1,cv2.LINE_AA)
 return pic
def side(a,b,w):
 return np.hstack([cv2.resize(t,(w,round(w*t.shape[0]/t.shape[1])),interpolation=cv2.INTER_AREA) for t in (a,b)])
def photo(i):
 f=frames[i]
 return cv2.imread(str(store.ROOT/"captures"/f["dataset"]/f["file"]))
def name(i):return "AB"[i//100000]+" #"+str(i%100000)

folder.mkdir(exist_ok=True)
from backend.facade_atlas import surface_refit as sr
root3=root
out=out.parent/"round4"
root=out/"trial"
(root/"new").mkdir(exist_ok=True,parents=True)
for k,m in models.items():
 specs=m.get("surfaceRefit",{}).get("panels",[])
 if not any(t["mode"]=="mullioned" for t in specs):continue
 panels=[]
 for t in specs:
  stations={}
  for v in sorted([v for v in vs if v["osm"]==k and v["face"]==t["face"] and vp.usable(v) and v["pixels"]>=7200 and v["coverage"]>=.12 and v["incidence"]>=.37],key=lambda v:-v["pixels"]*v["incidence"]):
   stations.setdefault(tuple(round(v["camera"][a],1) for a in ("x","z")),v)
  data=[q for v in stations.values() if (q:=sr.inspect(v,out.parent/"reading"))]
  panel=sr.complete_fields(m,t,data)
  print(k,t["face"],[(kind,len(items)) for kind,items in sr.continuations(t)],panel.get("completion"),flush=True)
  panels.append(panel)
 if not any(t.get("completion") for t in panels):continue
 new=dict(m,surfaceRefit=dict(m["surfaceRefit"],panels=panels))
 mv.write(root/"new"/(k+".json"),dict(new,boxes=mv.geometry(new)))
original=out.parent/"final"
order=mv.read(original/"order.json")
(out/"inspect").mkdir(exist_ok=True)
with closing(Camera()) as cam:
 cam.start()
 print(cam.device)
 for n in list(dict.fromkeys([165,57,23,121,146,150,151,152,161,162]+list(range(1,195)))):
  k=order[n-1]
  path=out/"inspect"/("%03d.jpg"%n)
  if path.exists():continue
  record=mv.read(original/"inspect"/("%03d.json"%n))
  target=root/"new"/(k+".json")
  if not target.exists():continue
  m=mv.read(target)
  old=mv.read(out.parent/"round3/trial/new"/(k+".json"))
  s=m.get("surfaceRefit",{})
  info=[p["mode"] for p in s.get("panels",[])]
  if s.get("chapel"):info.append("inferred chapel")
  if s.get("inserts"):info.append(str(len(s["inserts"]))+" frame bars")
  if s.get("decks"):info.append(str(sum(len(t["cells"]) for t in s["decks"]))+" decks")
  if old.get("volumes") and not m.get("volumes"):info.append("open canopy")
  change=m["boxes"]!=old["boxes"]
  if not change:continue
  if not info:info=["reverted"]
  if change:cam.page.evaluate(script,[{x:a[x] for x in ("boxes","angle","center")} for a in [old,m]])
  for j,view in enumerate(record["views"]):
   i=view["idx"]
   prev=cv2.imread(str(folder.parent/"facade_review_194"/view["file"]))
   half=prev.shape[1]//2
   if change:
    meshes=[cv2.imdecode(np.frombuffer(base64.b64decode(cam.page.evaluate("c=>window.render(c)",dict(cams[i],id=index))),np.uint8),1) for index in range(2)]
    mask=(np.max(abs(meshes[0].astype(float)-[237,230,220]),axis=2)>14).astype(np.uint8)
    x,y,w,h=cv2.boundingRect(mask)
    r=max(155,w*.56,h*.66)
    a=max(0,min(1280-round(2*r),round(x+w/2-r)))
    b=max(0,min(720-round(r*1.52),round(y+h/2-r*.76)))
    area=np.s_[b:b+round(r*1.52),a:a+round(2*r)]
    source=cv2.resize(photo(i),(1280,720),interpolation=cv2.INTER_AREA)[area]
    panels=[source,meshes[0][area],meshes[1][area]]
   else:
    panels=[prev[35:,1:half-1],prev[35:,half+1:-1],prev[35:,half+1:-1]]
   labels=["%03d  "%n+k+"  /  "+name(i),"Pass 3","Completion trial"+("   /   unchanged" if not change else "")]
   pic=np.hstack([title(p,t) for p,t in zip(panels,labels)])
   cv2.imwrite(str(folder/view["file"]),pic,[1,95])
   if not j:
    size=284 if change else 213
    h=round(panels[0].shape[0]*size/panels[0].shape[1])
    small=np.hstack([cv2.resize(t,(size,h),interpolation=cv2.INTER_AREA) for t in (panels if change else panels[:2])])
    line=("%03d "%n)+("WEAK " if record["weak"] else "")+(", ".join(info) if change else "retained")
    thumb=title(small,line)
  mv.write(out/"inspect"/("%03d.json"%n),dict(record,changes=info,changedMesh=change))
  cv2.imwrite(str(path),thumb,[1,95])
  print(n,k,change,info,flush=True)
