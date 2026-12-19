from combined import *
import base64
from contextlib import closing
from backend.facade_atlas.camera_check import Camera
ways=survey.scene(lambda p:(store.ROOT/p).read_bytes(),lambda x:None)
models={p.stem:mv.read(p) for p in (root/"initial").glob("*.json") if mv.read(p).get("connected")}
dest=out/"preview"
dest.mkdir(exist_ok=True)
from backend.facade_atlas import roof_tiles as rt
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
  data=m.get("overhead") or dict(registered=False,shift=[0,0])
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
  conn=m.get("connected")
  angles=conn and conn["pitch"]
  txt="Connected / %.1f deg / %d blocks"%(angles,len(conn["equipment"])) if conn else "Direct / retained"
  views=[label(source,k+" / Satellite"),label(image,"OSM"),label(render(cam,mv.read(a/(k+".json")),extent),"Previous"),label(render(cam,dict(m,boxes=mv.geometry(m)),extent),txt)]
  strip=np.hstack(views)
  cv2.imwrite(str(dest/("top-"+k+".jpg")),strip,[cv2.IMWRITE_JPEG_QUALITY,96])
  rows.append((angles or 0,k,cv2.resize(strip,(1440,386))))
  print(k,angles,flush=True)
 rows.sort(reverse=True)
 for j in range(0,len(rows),10):
  cv2.imwrite(str(dest/("tops"+str(j)+".jpg")),np.vstack([r[2] for r in rows[j:j+10]]))
 cv2.imwrite(str(dest/"overhead.jpg"),np.vstack([r[2] for r in rows[:4]]))

