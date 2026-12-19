from combined import *
import base64
from contextlib import closing
from backend.facade_atlas.camera_check import Camera
ways=survey.scene(lambda p:(store.ROOT/p).read_bytes(),lambda x:None)
models=mv.read(root/"models.json")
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
  renderer.setSize(720,520);renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;
  const scene=new T.Scene();
  scene.background=new T.Color(0xdce6ed);
  scene.add(new T.AmbientLight(0xffffff,1.04));
  const sun=new T.DirectionalLight(0xfffaf0,2.1);
  scene.add(sun);scene.add(sun.target);
  sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);
  sun.shadow.normalBias=.04;Object.assign(sun.shadow.camera,{left:-70,right:70,top:70,bottom:-70,near:.1,far:300});
  sun.shadow.camera.updateProjectionMatrix();
  window.topView=([m,e])=>{
    const mesh=buildingMesh(m);scene.add(mesh);
    mesh.castShadow=mesh.receiveShadow=true;
    const center=mesh.position.clone();center.y=e.height*.55;
    const [x,z]=e.side;
    const camera=new T.OrthographicCamera(-1,1,1,-1,.01,1000);
    camera.position.copy(center).add(new T.Vector3(x,1.35,z).multiplyScalar(180));
    camera.lookAt(center);camera.updateMatrixWorld();
    const p=new T.Vector3();
    let w=0;
    for(const [a,b] of e.ring)for(const h of [0,e.height+2]){
       p.set(a,h,-b).applyMatrix4(camera.matrixWorldInverse);
       w=Math.max(w,Math.abs(p.x),Math.abs(p.y)*720/520);
    }
    w=(w+1.9)*1.12;
    Object.assign(camera,{left:-w,right:w,top:w*520/720,bottom:-w*520/720});
    camera.updateProjectionMatrix();
    sun.target.position.copy(center);sun.position.copy(center).add(new T.Vector3(x*60-z*80,110,z*60+x*80));
    renderer.render(scene,camera);
    const url=renderer.domElement.toDataURL('image/jpeg',.98).split(',')[1];
    mesh.dispose();mesh.geometry.dispose();mesh.material.dispose();scene.remove(mesh);
    return url;
  }
 }""")

 meta=mv.read(dest/"results.json")
 picks=["38004443","38004424","38004441","127325225","38004440","127328365","38003256","79989359","127328377","45421432","136167846","1545139494","127328381","79989357","38004668","1167130531","127325217"]
 for n in picks:
  k="osm_"+n
  m=models[k]
  ring=ways[k][0]
  q=meta[k]
  camidx=q["camera"]
  pts=np.array(ring)
  d=np.roll(pts,-1,axis=0)-pts
  x,y=d[np.linalg.norm(d,axis=1).argmax()]
  theta=np.arctan2(-y,x)+1.03
  extent=dict(ring=ring,height=m["grid"]["pitch"]*m["grid"]["levels"],side=[float(np.cos(theta)),float(np.sin(theta))])
  views=[label(render(cam,mv.read(root/folder/(k+".json")),extent),text) for folder,text in [("hidden","Blind"),("previous","Previous"),("new",k+" / Direct")]]
  cv2.imwrite(str(dest/("orbit-"+k+".jpg")),np.hstack(views),[cv2.IMWRITE_JPEG_QUALITY,96])
  print(k,flush=True)
