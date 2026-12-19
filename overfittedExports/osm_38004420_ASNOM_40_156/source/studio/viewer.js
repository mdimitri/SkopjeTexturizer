async models=>{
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
}