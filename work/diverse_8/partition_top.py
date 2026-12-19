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
dest=out/"partition"
meta=json.load(open(out/"vertical/results.json"))
prior=root/json.load(open(dest/"before.json"))["version"]

from backend.facade_atlas import multiview as mv,roof_tiles as rt,survey
from backend.facade_atlas.camera_check import Camera
import base64
from contextlib import closing
ways=survey.scene(lambda p:(store.ROOT/p).read_bytes(),lambda x:None)
def label(img,text):
 t=cv2.copyMakeBorder(img,34,2,1,1,cv2.BORDER_CONSTANT,value=(49,35,23))
 cv2.putText(t,text,(9,23),0,.53,(245,235,215),1,cv2.LINE_AA)
 return t
def render(cam,m,extent):
 return cv2.imdecode(np.frombuffer(base64.b64decode(cam.page.evaluate("args=>window.topView(args)",[dict(center=m["center"],angle=m["angle"],boxes=m["boxes"]),extent])),np.uint8),1)

with closing(Camera()) as cam:
 cam.start()
 cam.page.evaluate("""async()=>{
  const T=await import("three"),{buildingMesh}=await import("/grammar/multiview.js");
  const renderer=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true,powerPreference:"high-performance"});
  renderer.setSize(480,480);
  const scene=new T.Scene();
  scene.background=new T.Color(0xdce6ed);
  scene.add(new T.AmbientLight(0xffffff,1.04));
  const sun=new T.DirectionalLight(0xfffaf0,2.1);
  sun.position.set(.45,1,1.12);scene.add(sun);
  window.topView=([m,e])=>{
    const mesh=buildingMesh(m);scene.add(mesh);
    const camera=new T.OrthographicCamera(-e,e,e,-e,.01,1000);
    camera.position.copy(mesh.position);camera.position.y=300;
    camera.up.set(0,0,-1);camera.lookAt(mesh.position);
    renderer.render(scene,camera);
    const url=renderer.domElement.toDataURL('image/jpeg',.98).split(',')[1];
    mesh.dispose();mesh.geometry.dispose();mesh.material.dispose();scene.remove(mesh);
    return url;
  }
 }""")
 rows=[]
 for k,m in models.items():
  data=m.get("overhead")
  if not data:continue
  ring=m.get("ring",ways[k][0])
  win,shape=rt.crop(dict(ring=ring))
  extent=float(np.max(abs(np.array(ring)-m["center"]))+4)
  offset=np.array(m["center"])-np.mean(ring,axis=0)
  at=np.linspace(-extent,extent,480)
  grid=win.px(np.stack(np.meshgrid(at,-at),-1)+offset+np.array(data["shift"]))
  image=cv2.cvtColor(cv2.remap(win.image,grid.astype(np.float32),None,cv2.INTER_LINEAR),cv2.COLOR_RGB2BGR)
  source=image.copy()
  def px(points):return np.int32((np.array(points)*[1,-1]/extent+1)*239.5)
  cv2.polylines(image,[px(np.array(ring)-m["center"])],True,(0,196,255),1,cv2.LINE_AA)
  for line in m.get("roofBreaks",[]):
   p=np.array(line["mid"])
   delta=np.array(line["axis"])*line["length"]*.5
   cv2.line(image,px(p-delta),px(p+delta),(255,255,42),2,cv2.LINE_AA)
  angles=", ".join("%.1f"%r["pitch"] for r in m.get("roofBreaks",[]))
  txt="Fitted / "+(angles+" deg inferred" if angles else "no new slope accepted")
  views=[label(source,k+" / Satellite"),label(image,"Gold outline / cyan ridge" if data["registered"] else "Uncertain offset / reference only"),label(render(cam,mv.read(prior/(k+".json")),extent),"Previous"),label(render(cam,mv.read(path/(k+".json")),extent),txt)]
  strip=np.hstack(views)
  cv2.imwrite(str(dest/("top-"+k+".jpg")),strip,[cv2.IMWRITE_JPEG_QUALITY,96])
  rows.append((len(m.get("roofBreaks",[])),k,cv2.resize(strip,(1440,386))))
  print(k,angles,flush=True)
 rows.sort(reverse=True)
 for j in range(0,len(rows),10):
  cv2.imwrite(str(dest/("tops"+str(j)+".jpg")),np.vstack([r[2] for r in rows[j:j+10]]))
 cv2.imwrite(str(dest/"overhead.jpg"),np.vstack([r[2] for r in rows[:4]]))
