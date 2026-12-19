import * as T from "three";
import {atlasPath} from "./atlas_path.js";

// Read the indexed, vertex-coloured primitives emitted by tower_asset.export.
// Use typed views of the original buffer instead of expanding millions of vertices.
function geometry(buffer){
  const view=new DataView(buffer);
  const length=view.getUint32(12,true);
  const doc=JSON.parse(new TextDecoder().decode(new Uint8Array(buffer,20,length)));
  const primitive=doc.meshes[0].primitives[0],geo=new T.BufferGeometry();
  function attribute(index,size,Type){
    const a=doc.accessors[index],v=doc.bufferViews[a.bufferView];
    if(v.byteStride||a.componentType!==(Type===Float32Array?5126:5125))throw Error("Unsupported export layout");
    return new T.BufferAttribute(new Type(buffer,28+length+(v.byteOffset||0)+(a.byteOffset||0),size*a.count),size);
  }
  for(const [key,name] of [["POSITION","position"],["NORMAL","normal"],["COLOR_0","color"]])
    geo.setAttribute(name,attribute(primitive.attributes[key],3,Float32Array));
  const parts=doc.meshes[0].primitives;
  const sets=parts.map(part=>attribute(part.indices,1,Uint32Array));
  if(parts.length===1)geo.setIndex(sets[0]);
  else{
    const indices=new Uint32Array(sets.reduce((sum,set)=>sum+set.count,0));
    let offset=0;
    geo.userData.finishes=parts.map((part,i)=>{
      if(part.attributes.POSITION!==primitive.attributes.POSITION)throw Error("Expected shared vertex data");
      indices.set(sets[i].array,offset);
      geo.addGroup(offset,sets[i].count,i);
      offset+=sets[i].count;
      return doc.materials[part.material].pbrMetallicRoughness;
    });
    geo.setIndex(new T.BufferAttribute(indices,1));
  }
  const lighting=doc.meshes[0].extras?.nightLighting;
  if(lighting){
    geo.setAttribute("lightChannel",attribute(primitive.attributes[lighting.attribute],1,Float32Array));
    geo.userData.lighting=lighting;
  }
  return geo;
}

// A per-instance lookup keeps every opening switchable in one indexed draw.
export function lightMaterial(geo,seed,night){
  const material=new T.MeshStandardMaterial({vertexColors:true,roughness:.85});
  const data=geo.userData.lighting;
  if(!data)return material;
  const states=new Uint8Array(data.count+1);
  for(let id=1;id<=data.count;id++){
    states[id]=data.targets[id-1][1]==="light" || ((Math.imul(id+seed,2654435761)>>>0)%100)<38 ? 255:0;
  }
  const texture=new T.DataTexture(states,states.length,1,T.RedFormat);
  texture.needsUpdate=true;
  const level={value:night?1:0};
  material.userData.switches={states,texture,level};
  material.addEventListener("dispose",()=>texture.dispose());
  material.onBeforeCompile=shader=>{
    shader.uniforms.lightLevel=level;
    shader.uniforms.lightStates={value:texture};
    shader.uniforms.lightTint={value:new T.Vector3(...data.emissionLinear)};
    shader.vertexShader="attribute float lightChannel; varying float channel;\n"+shader.vertexShader.replace(
      "#include <begin_vertex>","#include <begin_vertex>\nchannel=lightChannel;");
    shader.fragmentShader="uniform sampler2D lightStates; uniform vec3 lightTint; uniform float lightLevel; varying float channel;\n"+shader.fragmentShader.replace(
      "#include <emissivemap_fragment>",`#include <emissivemap_fragment>
       if (channel>0.5) totalEmissiveRadiance+=lightTint * lightLevel * texelFetch(lightStates,ivec2(int(channel+.5),0),0).r;`);
  };
  return material;
}

export async function district({city="novo-lisice",dialog,scene,renderer,camera,orbit,sun,box,draw,resize,signal}){
  const el=k=>dialog.querySelector('[data-k="'+k+'"]');
  const canvas=renderer.domElement,side=dialog.querySelector("aside");
  dialog.querySelector("header").innerHTML=`
    <strong>${city==="jane-sandanski"?"Jane Sandanski":"Novo Lisice"} · Survey 3D</strong>
    <button data-k="all">Whole district</button><button data-k="top">North up</button>
    <select data-k="jump" aria-label="Go to building"><option value="">Go to building…</option></select>
    <button data-k="exit" style="margin-left:auto">Close ×</button>`;
  dialog.querySelector(".city-solve").innerHTML=`
    <select data-k="ground" aria-label="Ground"><option value="map">Street map</option><option value="satellite">Satellite</option><option value="none">Plain</option></select>
    <select data-k="placement" aria-label="Placement"><option value="mapped">Mapped positions</option><option value="saved">Saved fit positions</option></select>
    <label><input type="checkbox" checked data-k="models">Buildings</label>
    <label><input type="checkbox" data-k="outline">OSM footprints</label>
    <label><input type="checkbox" checked data-k="shadow">Shadows</label>
    <label><input type="checkbox" data-k="night">Night</label>
    <small>© OpenStreetMap contributors</small>`;
  dialog.querySelector(".city-key").textContent="Drag to orbit · Right drag or WASD to move · Wheel to zoom · Click to inspect";
  side.innerHTML=`<button style="float:right" data-k="clear">×</button><b data-k="name"></b>
    <p data-k="id"></p><p data-k="summary"></p><p data-k="note"></p>
    <button data-k="near">Focus</button> <button data-k="street">Street level</button>
    <label><input type="checkbox" data-k="solo">Isolate building</label>
    <p data-k="switch">Night mode · click glazing to switch individual lights</p>`;
  el("exit").onclick=()=>dialog.close();
  resize();
  const base=atlasPath+city+"/";
  if(city==="jane-sandanski"){
    el("ground").value="none";
    el("ground").hidden=el("placement").hidden=true;
  }
  async function get(file){
    const response=await fetch(base+file,{signal});
    if(!response.ok)throw Error(file+" · HTTP "+response.status);
    return response;
  }
  const {sites,bounds,satellite}=await (await get("sites")).json();
  if(signal.aborted)return;
  const [x0,y0,x1,y1]=bounds,center=new T.Vector3((x0+x1)/2,4,-(y0+y1)/2);
  const models=new T.Group(),lines=new T.Group();
  scene.add(models,lines,sun.target);
  lines.visible=false;
  scene.background=new T.Color(0xdce6e8);
  sun.position.copy(center).add(new T.Vector3(-530,820,420));
  sun.target.position.copy(center);
  sun.intensity=2.3;
  scene.children.find(o=>o.isHemisphereLight).intensity=1.65;
  sun.castShadow=true;
  sun.shadow.mapSize.set(4096,4096);
  Object.assign(sun.shadow.camera,{left:-670,right:670,top:670,bottom:-670,near:50,far:2200});
  sun.shadow.camera.updateProjectionMatrix();
  sun.shadow.normalBias=.19;sun.shadow.bias=-.00009;
  renderer.shadowMap.enabled=true;
  renderer.shadowMap.type=T.PCFSoftShadowMap;
  sun.shadow.autoUpdate=false;
  const refresh=()=>{sun.shadow.needsUpdate=true;draw();};
  const hemisphere=scene.children.find(o=>o.isHemisphereLight);
  el("night").onchange=()=>{
    const night=el("night").checked;
    hemisphere.intensity=night ? 0.22:1.65;
    sun.intensity=night ? 0.16:2.3;
    scene.background.set(night?0x0b1626:0xdce6e8);
    for(const m of models.children){
      const lights=m.geometry.userData.switches;
      if(lights)lights.level.value=night?1:0;
    }
    refresh();
  };
  const floor=new T.Mesh(new T.PlaneGeometry(1,1),new T.MeshLambertMaterial());
  floor.rotation.x=-Math.PI/2;floor.receiveShadow=true;scene.add(floor);
  const textures=new Map();
  async function ground(){
    const mode=el("ground").value;
    if(mode!=="none"&&!textures.has(mode)){
      const tex=await new T.TextureLoader().loadAsync(base+(mode==="map"?"map.png":"satellite.jpg"));
      if(signal.aborted||el("ground").value!==mode){tex.dispose();return;}
      tex.colorSpace=T.SRGBColorSpace;tex.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy());
      textures.set(mode,tex);
    }
    const [a,b,c,d]=mode==="satellite"?satellite:bounds;
    floor.position.set((a+c)/2,-.08,-(b+d)/2);floor.scale.set(c-a,d-b,1);
    floor.material.map=textures.get(mode)||null;
    floor.material.color.set(mode==="none"?0xdde1dc:0xffffff);
    floor.material.needsUpdate=true;draw();
  }
  function changeGround(){
    const requested=el("ground").value;
    ground().catch(()=>{
      if(signal.aborted || el("ground").value!==requested)return;
      el("ground").value="none";
      ground();
      el("status").textContent="Local map unavailable · using plain ground";
    });
  }
  el("ground").onchange=changeGround;changeGround();
  signal.addEventListener("abort",()=>{textures.forEach(t=>t.dispose());sun.shadow.dispose();},{once:true});
  const extent=new T.Box3();
  for(const s of sites){
    const pts=s.ring.map(([x,y])=>new T.Vector3(x,.12,-y));
    pts.forEach(p=>extent.expandByPoint(p));
    lines.add(new T.Line(new T.BufferGeometry().setFromPoints(pts),new T.LineBasicMaterial({color:0xe2430c,depthTest:false,transparent:true})));
  }
  function look(target,delta){
    orbit.target.copy(target);camera.position.copy(target).add(delta);
    orbit.update();draw();
  }
  function home(top){
    const size=extent.getSize(new T.Vector3()),target=extent.getCenter(new T.Vector3());
    const reach=Math.max(size.z,size.x/camera.aspect)*.56/Math.tan(camera.fov*Math.PI/360);
    if(top)return look(target,new T.Vector3(0,reach,.01));
    const dir=new T.Vector3(-.52,1.06,.86).normalize();
    const right=new T.Vector3().crossVectors(camera.up,dir).normalize();
    const up=new T.Vector3().crossVectors(dir,right);
    const slope=Math.tan(camera.fov*Math.PI/360);
    // Fit the near corners as well as the distant skyline in a perspective view.
    target.addScaledVector(new T.Vector3(dir.x,0,dir.z),106);
    let distance=0;
    for(const s of sites)for(const [x,y] of s.ring)for(const h of [0,53]){
      const p=new T.Vector3(x,h,-y).sub(target);
      distance=Math.max(distance,p.dot(dir)+1.11*Math.max(Math.abs(p.dot(right))/camera.aspect,Math.abs(p.dot(up)))/slope);
    }
    look(target,dir.multiplyScalar(distance));
  }
  let selected=null;
  function visible(){
    models.visible=el("models").checked;
    for(const m of models.children)m.visible=!selected||!el("solo").checked||m===selected;
    box.visible=!!selected&&models.visible;
    if(selected)box.box.setFromObject(selected);
    refresh();
  }
  function select(m,focus=false){
    selected=m;side.hidden=!m;el("jump").value=m?.userData.id||"";
    if(m){
      const s=m.userData;
      el("name").textContent=s.name;el("id").textContent="osm_"+s.id+" · "+s.triangles.toLocaleString()+" triangles";
      const lights=m.geometry.userData.lighting;
      el("switch").textContent=lights ? lights.count+" "+(lights.fixtures?"switchable lights":"glazing elements")+" · In Night mode click glass or a lamp to switch it" : "No switchable lights";
      el("summary").textContent=s.description;el("note").textContent=s.uncertainty;
      el("models").checked=true;
    }else el("solo").checked=false;
    visible();if(focus)el("near").click();
  }
  el("near").onclick=()=>{
    const size=box.box.getSize(new T.Vector3());
    look(box.box.getCenter(new T.Vector3()),new T.Vector3(.32,.54,1.3).multiplyScalar(Math.max(24,size.x,size.y,size.z)));
  };
  el("street").onclick=()=>{
    const m=selected,b=m.geometry.boundingBox;
    const pos=new T.Vector3(0,1.7,b.max.z+Math.max(14,b.max.y*1.42,(b.max.x-b.min.x)*.91/camera.aspect)).applyMatrix4(m.matrixWorld);
    const target=m.position.clone();target.y=b.max.y*.48;
    target.add(new T.Vector3(0,0,b.max.z).applyQuaternion(m.quaternion));
    orbit.maxPolarAngle=Math.PI*.81;
    look(target,pos.sub(target));
  };
  el("clear").onclick=()=>select(null);
  el("solo").onchange=el("models").onchange=visible;
  el("outline").onchange=()=>{lines.visible=el("outline").checked;draw();};
  el("shadow").onchange=()=>{sun.castShadow=el("shadow").checked;refresh();};
  for(const k of ["all","top"])el(k).onclick=()=>{select(null);orbit.maxPolarAngle=Math.PI*.493;home(k==="top");};
  el("jump").onchange=()=>select(models.children.find(m=>m.userData.id===el("jump").value),true);
  function place(m){
    const s=m.userData;
    const [x,y,a]=el("placement").value==="mapped"?s.mapped:[s.x,s.north,s.angle];
    m.position.set(x,0,-y);m.rotation.y=a;m.updateMatrixWorld();
  }
  el("placement").onchange=()=>{models.children.forEach(place);visible();};
  const ray=new T.Raycaster();
  const keys=new Set();
  let last=0;
  function move(now){
    if(signal.aborted||!keys.size)return;
    const f=camera.getWorldDirection(new T.Vector3());
    f.y=0;f.normalize();
    const dx=Number(keys.has("d"))-Number(keys.has("a"));
    const dz=Number(keys.has("w"))-Number(keys.has("s"));
    const v=new T.Vector3(-f.z,0,f.x).multiplyScalar(dx).addScaledVector(f,dz).normalize();
    v.multiplyScalar(Math.min(.06,(now-last)/1000)*Math.max(6,camera.position.y*.42));
    camera.position.add(v);orbit.target.add(v);orbit.update();draw();
    last=now;requestAnimationFrame(move);
  }
  dialog.addEventListener("keydown",e=>{
    const k=e.key.toLowerCase();
    if(e.ctrlKey||e.altKey||e.metaKey||!["w","a","s","d"].includes(k)||e.target.matches("input,select"))return;
    if(!keys.size){last=performance.now();requestAnimationFrame(move);}
    keys.add(k);
  });
  window.addEventListener("keyup",e=>keys.delete(e.key.toLowerCase()),{signal});
  window.addEventListener("blur",()=>keys.clear(),{signal});
  let start;
  canvas.addEventListener("pointerdown",e=>{start=[e.clientX,e.clientY];});
  canvas.addEventListener("click",e=>{
    if(!models.visible||!start||Math.hypot(e.clientX-start[0],e.clientY-start[1])>4)return;
    const r=canvas.getBoundingClientRect();
    ray.setFromCamera(new T.Vector2((e.clientX-r.left)*2/r.width-1,1-(e.clientY-r.top)*2/r.height),camera);
    const hit=ray.intersectObjects(models.children.filter(m=>m.visible),false)[0];
    select(hit?.object);
    if(!hit || !el("night").checked)return;
    const channel=hit.object.geometry.attributes.lightChannel?.getX(hit.face.a);
    if(!channel)return;
    const {states,texture}=hit.object.geometry.userData.switches;
    states[channel]=states[channel]?0:255;
    texture.needsUpdate=true;
    el("switch").textContent="Light "+channel+" · "+(states[channel]?"On":"Off");
    draw();
  });
  home(false);
  sites.sort((a,b)=>a.name.localeCompare(b.name,"en",{numeric:true}));
  const queue=sites.slice(),failed=[];
  let triangles=0;
  el("count").textContent="Loading "+sites.length+" exports…";
  async function worker(){
    while(queue.length&&!signal.aborted){
      const s=queue.shift();
      try{
        const data=await (await get(s.id)).arrayBuffer();
        if(signal.aborted)return;
        const geo=geometry(data);
        if(geo.index.count!==3*s.triangles)throw Error("Triangle count mismatch");
        const mat=lightMaterial(geo,Number(s.id),el("night").checked);
        const materials=geo.userData.finishes?.map((finish,i)=>{
          const part=i?new T.MeshStandardMaterial({vertexColors:true}):mat;
          part.onBeforeCompile=mat.onBeforeCompile;
          part.roughness=finish.roughnessFactor;
          part.metalness=finish.metallicFactor;
          return part;
        });
        const m=new T.Mesh(geo,materials||mat);
        m.geometry.userData.switches=mat.userData.switches;
        m.userData=s;m.castShadow=m.receiveShadow=true;place(m);models.add(m);
        m.visible=!selected||!el("solo").checked;
        triangles+=s.triangles;
      }catch(err){
        if(signal.aborted)return;
        failed.push(s.name);console.error(s.name,err);
      }
      el("count").textContent=models.children.length+" / "+sites.length+" buildings · "+triangles.toLocaleString()+" triangles";
      if(models.children.length%8===0)refresh();
    }
  }
  await Promise.all(Array.from({length:5},worker));
  if(signal.aborted)return;
  for(const s of sites)if(!failed.includes(s.name))el("jump").add(new Option(s.name+" · "+s.id,s.id));
  el("status").textContent=failed.length?"Missing · "+failed.join(", "):"Ready · local metres";
  refresh();
}
