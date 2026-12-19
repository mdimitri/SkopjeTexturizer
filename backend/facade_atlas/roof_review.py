"""Final material and antialiasing check on the primary and strongest skyline views."""
import base64

import cv2
import numpy as np


_SETUP="""async models=>{
 const T=await import("three"),{buildingMesh}=await import("/grammar/multiview.js");
 const renderer=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true,powerPreference:"high-performance"});
 const scene=new T.Scene(),camera=new T.PerspectiveCamera(43,16/9,.1,10000);
 scene.background=new T.Color(0xdce6ed);
 scene.add(new T.HemisphereLight(0xffffff,0xdfebff,1.55));
 const sun=new T.DirectionalLight(0xfff7ee,2.3);sun.position.set(-5,9,10);scene.add(sun);
 if(window.destroyRoof)window.destroyRoof();window.destroyRoof=()=>{renderer.dispose();renderer.forceContextLoss()};const meshes=models.map(m=>buildingMesh(m));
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
  {
   camera.position.set(c.x,c.y,-c.z);
   camera.rotation.set(c.pitch*deg,-c.yaw*deg,c.roll*deg,"YXZ");
   camera.fov=2*Math.atan(Math.tan(c.fov*deg/2)/camera.aspect)/deg;
  }
  camera.updateProjectionMatrix();renderer.render(scene,camera);
  return renderer.domElement.toDataURL("image/jpeg",.96).split(",")[1];
 };
}"""


def review_views(group,files):
    from . import multiview as mv
    from .roof_projection import landmarks
    candidates=[v for v in group if v["pixels"]>=6000 and v["incidence"]>=.26]
    def quality(v):
        return v["pixels"]*v["incidence"]*(1 if v.get("pitch") else .33)
    candidates.sort(key=quality,reverse=True)
    views=[]
    seen=set()
    for i,v in enumerate(candidates):
        if i and (not v.get("pitch") or v["pixels"]<12000 or v["incidence"]<.4):
            continue
        if v["idx"] in seen:
            continue
        path=files.get(v["scene"]+"-"+str(v["label"])+".json")
        if not path:
            continue
        xy=landmarks(v,mv.read(path))
        if xy is not None:
            views.append((v,xy))
            seen.add(v["idx"])
            if len(views)>=4:
                break
    return views


def measure(image,xy):
    u,y=xy
    mask=np.max(abs(image[:,u.astype(int)].astype(float)-[237,230,220]),axis=2)>12
    return round(float(np.median(abs(y-np.where(mask.any(0),mask.argmax(0),720)))),2)


def validate(original,proposal,group,files,renderer):
    from .multiview import geometry
    if original is proposal:
        return original,[]
    views=review_views(group,files)
    if not views:
        return proposal,[]
    if renderer.camera is None:
        renderer.compare([original],views[:1])
    camera=renderer.camera
    camera.page.evaluate(_SETUP,[dict(center=m["center"],angle=m["angle"],boxes=geometry(m))
                                 for m in (original,proposal)])
    metrics=[]
    for v,xy in views:
        errors=[]
        for i in range(2):
            encoded=camera.page.evaluate("c=>window.render(c)",dict(v["camera"],id=i))
            image=cv2.imdecode(np.frombuffer(base64.b64decode(encoded),np.uint8),1)
            errors.append(measure(image,xy))
        metrics.append(dict(view=v["idx"],previous=errors[0],proposed=errors[1]))
    failed=any(r["proposed"]>r["previous"] for r in metrics)
    return (original if failed else proposal),metrics
