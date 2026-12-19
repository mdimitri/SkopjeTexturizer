import {solids,slabMesh,volumeGeometry} from "./architecture.js";
import * as T from "three";
import {OrbitControls} from "../vendor/OrbitControls.js";

import {geometryScore} from "./geometry_score.js";
const reliefPass=new WeakMap();
const rad=Math.PI/180;
export function fitScene(canvas,{camera:c,footprint,wall},onPick, sharedRenderer){
  const renderer=sharedRenderer ?? new T.WebGLRenderer({canvas,antialias:true,alpha:true,powerPreference:"high-performance"});
  const scene=new T.Scene(), camera=new T.PerspectiveCamera(45,c.width/c.height,.1,3000);
  const orbit=new OrbitControls(camera,canvas);
  const a=footprint[wall.face], b=footprint[(wall.face+1)%footprint.length];
  const dx=(b[0]-a[0])/wall.width,dz=(b[1]-a[1])/wall.width;
  const local=(x,y,z)=>new T.Vector3(x*dx+z*dz,y,x*dz-z*dx);
  const ring=footprint.map(([x,z])=>{
    const v=local(x-a[0],0,z-a[1]);
    return new T.Vector2(v.x,-v.z);
  });
  const shell=new T.Mesh(new T.ExtrudeGeometry(new T.Shape(ring),{depth:wall.height,bevelEnabled:false}).rotateX(-Math.PI/2),
    new T.MeshLambertMaterial({color:0x708899}));
  // Leave the fitted edge open. A solid prism here hides every recessed bay.
  const positions=shell.geometry.getAttribute("position"),indices=[];
  for(let i=0;i<positions.count;i+=3){
    const front=[i,i+1,i+2].every(j=>Math.abs(positions.getZ(j))<.001&&
      positions.getX(j)>=-.001&&positions.getX(j)<=wall.width+.001);
    if(!front)indices.push(i,i+1,i+2);
  }
  shell.geometry.setIndex(indices);
  const originalShell=shell.geometry,originalMaterial=shell.material;
  const volumeMaterial=new T.MeshLambertMaterial({vertexColors:true,side:T.DoubleSide});
  let lastVolume="";
  function envelope(parts){
    const profile=parts.find(p=>p.role==="masonry"&&p.relief)?.relief;
    const key=profile?JSON.stringify(profile):"";
    if(key===lastVolume)return;
    if(shell.geometry!==originalShell)shell.geometry.dispose();
    shell.geometry=profile?volumeGeometry(T,ring,wall,profile):originalShell;
    shell.material=profile?volumeMaterial:originalMaterial;
    lastVolume=key;
  }
  scene.add(shell,new T.HemisphereLight(0xffffff,0xdfebff,2.1));
  const sun=new T.DirectionalLight(0xfff7ee,1.8);
  sun.position.set(-5,9,10);scene.add(sun);
  const material=new T.MeshLambertMaterial(),box=new T.BoxGeometry(),dummy=new T.Object3D();
  const outline=new T.Box3Helper(new T.Box3(),0xff9d00);
  outline.visible=false;scene.add(outline);
  const slabMaterial=new T.MeshLambertMaterial({vertexColors:true});
  let mesh,deck,ids=[],start;
  function draw(){renderer.render(scene,camera);}
  // Encode distance from the local facade plane, independent of paint or lighting.
  const relief=new T.ShaderMaterial({
    side:T.DoubleSide,
    vertexShader:`varying float offset;
      attribute float kind;
      varying float partClass;
      void main(){
        vec4 v=vec4(position,1.);
        #ifdef USE_INSTANCING
          v=instanceMatrix*v;
        #endif
        offset=(modelMatrix*v).z;
        partClass=kind;
        gl_Position=projectionMatrix*modelViewMatrix*v;
      }`,
    fragmentShader:`varying float offset; varying float partClass;
      void main(){gl_FragColor=vec4(clamp(.5+.45*offset/(1.+abs(offset)),0.,1.),clamp(.5+offset/24.,0.,1.),partClass,1.);}`
  });
  relief.defaultAttributeValues.kind=[0];
  reliefPass.set(canvas,readPixels=>{
    scene.overrideMaterial=relief;
    try{draw();return readPixels();}
    finally{scene.overrideMaterial=null;draw();}
  });
  orbit.addEventListener("change",draw);
  function size(w=c.width){renderer.setSize(w,Math.round(w/camera.aspect),false);draw();}
  function pose(name){
    const fixed=name==="Photo";
    orbit.enabled=!fixed;
    camera.fov=fixed?2*Math.atan(Math.tan(c.fov*rad/2)/camera.aspect)/rad:43;
    camera.updateProjectionMatrix();
    if(fixed){
      camera.position.copy(local(c.x-a[0],c.y,c.z-a[1]));
      const f=local(Math.sin(c.yaw*rad)*Math.cos(c.pitch*rad),Math.sin(c.pitch*rad),Math.cos(c.yaw*rad)*Math.cos(c.pitch*rad));
      orbit.target.copy(camera.position).addScaledVector(f,camera.position.distanceTo(new T.Vector3(wall.width/2,wall.height/2,0)));
    }else{
      const center=new T.Box3().setFromObject(shell).getCenter(new T.Vector3());
      const radius=shell.geometry.boundingBox.getSize(new T.Vector3()).length()*.5;
      orbit.target.copy(center);
      const dir={Front:[0,0,1],Left:[-1,0,0],Right:[1,0,0],Top:[0,1,.0001],Orbit:[1,.62,1]}[name];
      camera.position.set(...dir).normalize().multiplyScalar(radius*2.7).add(center);
    }
    orbit.update();if(fixed&&c.roll)camera.rotateZ(-c.roll*rad);draw();
  }
  function build(parts,selected=[],wire=false){
    if(mesh){scene.remove(mesh);mesh.dispose();}
    if(deck){scene.remove(deck);deck.geometry.dispose();deck=null;}
    envelope(parts);
    const {boxes,slabs}=solids(parts);
    if(slabs.length){
      slabMaterial.wireframe=wire;
      deck=slabMesh(T,slabs,slabMaterial);
      deck.geometry.setAttribute("kind",new T.BufferAttribute(new Float32Array(deck.geometry.attributes.position.count).fill(1),1));
      scene.add(deck);
    }
    const count=boxes.length+parts.reduce((n,p)=>n+(p.rail?5:1),0);
    mesh=new T.InstancedMesh(box,material,Math.max(1,count));mesh.count=0;ids=[];
    material.wireframe=shell.material.wireframe=wire;
    outline.box.makeEmpty();
    const marked=new Set(selected);
    // Classify the visible surfaces in the depth pass, after occlusion.
    // Reuse a growing buffer. Instanced geometry belongs to this viewer.
    if(!box.attributes.kind||box.attributes.kind.count<count){
      if(box.attributes.kind)box.dispose();
      box.setAttribute("kind",new T.InstancedBufferAttribute(new Float32Array(Math.max(256,count*2)),1));
    }
    const kind=box.attributes.kind;
    kind.needsUpdate=true;
    function put(i,x,y,z,w,h,d,angle,color,guard=false){
      const p=parts[i],type=p.type||"";
      const rail=guard||type.includes("balcony_parts.");
      const glass=p.role==="opening"||p.role==="window"||p.role==="door"||
        /window_parts\.(glass|frame|mullion)|door_parts\.leaf/.test(type);
      kind.setX(mesh.count,rail?1:glass ? .4 : 0);
      dummy.position.set(x,y,z);dummy.scale.set(w,h,d);dummy.rotation.y=angle*rad;dummy.updateMatrix();
      mesh.setMatrixAt(mesh.count,dummy.matrix);
      mesh.setColorAt(mesh.count++,new T.Color(color));ids.push(i);
      if(marked.has(i))outline.box.expandByPoint(new T.Vector3(x-w/2,y-h/2,z-d/2)).expandByPoint(new T.Vector3(x+w/2,y+h/2,z+d/2));
    }
    for(const args of boxes)put(...args);
    const backing=Math.min(-.05,...parts.filter(p=>p.role==="cell").map(p=>p.z))-.05;
    parts.forEach((p,i)=>{
      if(p.role==="opening"||p.role==="masonry")return;
      const x=p.x+p.w/2,z=p.z+.01+(p.role==="cell"?0:.03);
      const depth=p.role==="cell"?z+p.d-backing:p.d;
      put(i,x,p.y+p.h/2,z+p.d-depth/2,p.w,p.h,depth,p.angle||0,p.color);
      if(p.rail){
        const y=p.y+p.h,theta=(p.angle||0)*rad;
        put(i,x,y+1,z+p.d,p.w,.065,.07,p.angle||0,"#364450",true);
        for(const t of [-.48,0,.48])put(i,x+t*p.w*Math.cos(theta),y+.5,z+p.d-t*p.w*Math.sin(theta),.05,1,.05,0,"#364450",true);
      }
    });
    outline.visible=!outline.box.isEmpty();
    scene.add(mesh);draw();
  }
  canvas.onpointerdown=e=>{start=[e.clientX,e.clientY];};
  canvas.onpointerup=e=>{
    if(!mesh||!start||Math.hypot(start[0]-e.clientX,start[1]-e.clientY)>4)return;
    const r=canvas.getBoundingClientRect(),ray=new T.Raycaster();
    ray.setFromCamera({x:2*(e.clientX-r.left)/r.width-1,y:1-2*(e.clientY-r.top)/r.height},camera);
    const hit=ray.intersectObjects(deck?[mesh,shell,deck]:[mesh,shell])[0];
    if(hit?.object===mesh)onPick(ids[hit.instanceId]);
    if(deck&&hit?.object===deck)onPick(deck.userData.owners[hit.faceIndex]);
  };
  if (!sharedRenderer) { pose("Photo");size(); }
  function focus(){
    if(!mesh?.count)return;
    mesh.computeBoundingBox();
    orbit.enabled=true;
    camera.fov=43;camera.updateProjectionMatrix();
    mesh.boundingBox.getCenter(orbit.target);
    const dist=Math.max(.5,mesh.boundingBox.getSize(new T.Vector3()).length()*1.35);
    camera.position.copy(orbit.target).add(new T.Vector3(.2,.15,1).multiplyScalar(dist));
    orbit.update();draw();
  }
  function inspectDepth(p){
    orbit.enabled=true;
    camera.fov=43;camera.updateProjectionMatrix();
    orbit.target.set(p.x+p.w/2,p.y+p.h/2,0);
    const dist=Math.max(p.h*2.7,p.w*1.6,4.5);
    camera.position.copy(orbit.target).add(new T.Vector3(.55,.28,.8).multiplyScalar(dist));
    orbit.update();draw();
  }
  // Project the exact front faces of the generated slabs and guards. Keep
  // this on a separate canvas so annotations can never enter the score.
  function balconyOverlay(parts,layer){
    layer.width=c.width;layer.height=c.height;
    const ctx=layer.getContext("2d");
    camera.updateMatrixWorld();
    function point(x,y,z){
      const p=new T.Vector3(x,y,z).project(camera);
      return [(p.x+1)*c.width/2,(1-p.y)*c.height/2,p.z];
    }
    const {slabs}=solids(parts);
    let count=0;
    for(const {i,x,y,w,h,l,r} of slabs){
      const p=parts[i],top=y+h+(p.rail?Math.min(1.8,Math.max(.3,p.railHeight||1)):0);
      const points=[point(x,y,l),point(x+w,y,r),point(x+w,top,r),point(x,top,l)];
      if(points.some(v=>Math.abs(v[2])>1))continue;
      count++;
      ctx.beginPath();points.forEach(([u,v])=>ctx.lineTo(u,v));ctx.closePath();
      ctx.fillStyle="rgba(0,255,194,.24)";ctx.fill();
      ctx.lineWidth=4;ctx.strokeStyle="rgba(0,37,44,.85)";ctx.stroke();
      ctx.lineWidth=2;ctx.strokeStyle="#42ffda";ctx.stroke();
    }
    if(!count){
      ctx.fillStyle="#132935";ctx.fillRect(10,10,360,40);
      ctx.fillStyle="white";ctx.font="20px sans-serif";ctx.fillText("No architectural slabs in this view",20,37);
    }
    return count;
  }
  return {build,pose,size,draw,focus,inspectDepth,balconyOverlay,dispose(){
    reliefPass.delete(canvas);relief.dispose();orbit.dispose();deck?.geometry.dispose();slabMaterial.dispose();mesh?.dispose();box.dispose();material.dispose();outline.dispose();
    if(shell.geometry!==originalShell)shell.geometry.dispose();
    originalShell.dispose();originalMaterial.dispose();volumeMaterial.dispose();
    if (!sharedRenderer) { renderer.dispose();renderer.forceContextLoss(); }
  }};
}

// Inverse-map camera samples into the owned, rectified wall. Never score gaps.
export async function metric(source,valid,wall,canvas,heat){
  await Promise.all([source.decode(),valid.decode()]);
  function read(image,w,h){
    const c=document.createElement("canvas");c.width=w;c.height=h;
    const ctx=c.getContext("2d",{willReadFrequently:true});ctx.drawImage(image,0,0,w,h);
    return ctx.getImageData(0,0,w,h).data;
  }
  const w=400,h=Math.round(w*source.naturalHeight/source.naturalWidth);
  heat.width=w;heat.height=h;
  const ctx=heat.getContext("2d"),map=ctx.createImageData(w,h);
  const photo=read(source,w,h),mask=read(valid,valid.width,valid.height);
  const coords=[];
  const inv=new T.Matrix3().set(...wall.warp.flat()).invert(),vec=new T.Vector3(),samples=[];
  for(let y=1;y<h;y++)for(let x=1;x<w;x++){
    vec.set((x+.5)*source.naturalWidth/w,(y+.5)*source.naturalHeight/h,1).applyMatrix3(inv);
    const u=Math.round(vec.x/vec.z),v=Math.round(vec.y/vec.z);
    if(vec.z>0&&u>=0&&v>=0&&u<valid.width&&v<valid.height&&mask[4*(v*valid.width+u)]>127){
      samples.push(4*(y*w+x));
      coords.push([u*wall.width/(valid.width-1),wall.height*(1-v/(valid.height-1))]);
    }
  }
  if(samples.length<50)throw Error("Insufficient projected support for refinement");
  const inside=new Uint8Array(w*h),eligible=[];
  for(const i of samples)inside[i>>2]=1;
  const compareGeometry=await geometryScore({wall,w,h,source,inside,photo,read,samples,coords});
  let owner,local;
  function assign(parts){
    // Bin samples once. Trials use the same neighbourhood for both renders.
    const bins=new Map();
    for(let i=0;i<parts.length;i++){
      const p=parts[i];
      if(p.role!=="opening")continue;
      for(let x=Math.floor(p.x-.14);x<=p.x+p.w+.14;x++)for(let y=Math.floor(p.y-.14);y<=p.y+p.h+.14;y++){
        const key=x*1024+y;
        if(!bins.has(key))bins.set(key,[]);
        bins.get(key).push(i);
      }
    }
    owner=Int32Array.from(coords,([x,y])=>{
      for(const i of bins.get(Math.floor(x)*1024+Math.floor(y))||[]){
        const p=parts[i];
        if(x>=p.x-.14&&x<=p.x+p.w+.14&&y>=p.y-.14&&y<=p.y+p.h+.14)return i;
      }
      return -1;
    });
    local=new Float32Array(parts.length);
  }
  // A masked, orientation-sensitive edge match. Compare contrast at two
  // scales with one-pixel tolerance and cap the credit for excess detail.
  for(const i of samples){
    const j=i>>2;
    if(j%w<3||j%w>=w-3||!inside[j-3]||!inside[j+3]||!inside[j-3*w]||!inside[j+3*w])continue;
    if(inside[j-1]&&inside[j+1]&&inside[j-w]&&inside[j+w])eligible.push(j);
  }
  const pixels=w*h;
  const lum=new Float32Array(pixels),rendered=new Float32Array(pixels),depth=new Float32Array(pixels);
  const channel=(p,j)=>(p[4*j]*.25+p[4*j+1]*.6+p[4*j+2]*.15);
  for(const i of samples)lum[i>>2]=channel(photo,i>>2);
  const physical=new Float32Array(pixels),visual=new Float32Array(pixels),expected=new Float32Array(pixels);
  const penalty=new Float32Array(pixels);
  function structure(model,geometry){
    penalty.fill(0);
    for(const i of samples){
      const j=i>>2;
      rendered[j]=channel(model,j);
      depth[j]=geometry&&geometry[i+3]>127?geometry[i]:128;
    }
    let mass=0,matched=0,predicted=0,explained=0,physicalMass=0,physicalMatch=0,aligned=0;
    for(const stride of [1,w]){
      for(const j of eligible){
        const edge=a=>Math.max(Math.abs(a[j+stride]-a[j-stride]),.62*Math.abs(a[j+3*stride]-a[j-3*stride]));
        const response=(v,k)=>Math.min(1,Math.max(0,(v-k)/32));
        expected[j]=response(edge(lum),8);
        physical[j]=Math.min(1,Math.max(0,(edge(depth)-2)/13));
        visual[j]=Math.max(response(edge(rendered),7),physical[j]*.65);
      }
      for(const j of eligible){
        const near=a=>Math.max(a[j],.82*a[j-1],.82*a[j+1],.82*a[j-w],.82*a[j+w]);
        const target=expected[j],signal=visual[j],relief=physical[j];
        const support=near(expected);
        const hit=Math.min(target,near(visual)),correct=Math.min(signal,support);
        mass+=target;matched+=hit;predicted+=signal;explained+=correct;
        aligned+=Math.min(relief,support);
        physicalMass+=relief;physicalMatch+=Math.min(target,near(physical));
        penalty[j]+=target-hit+.55*(signal-correct);
      }
    }
    const f=(a,b)=>a+b?2*a*b/(a+b):0;
    const recall=matched/Math.max(.0001,mass),precision=explained/Math.max(.0001,predicted);
    const detail=f(precision,recall);
    const shape=f(aligned/Math.max(.0001,physicalMass),physicalMatch/Math.max(.0001,mass));
    // Local zero-mean correlation preserves edge polarity and distinguishes a
    // real stack from unrelated dense grids with the same edge count.
    let correlation=0,total=0;
    for(const scale of [8,16]){
      for(let y=0;y<h;y+=scale)for(let x=0;x<w;x+=scale){
        let n=0,a=0,b=0,aa=0,bb=0,ab=0;
        for(let v=y;v<Math.min(y+scale,h);v++)for(let u=x;u<Math.min(x+scale,w);u++){
          const j=v*w+u;
          if(!inside[j])continue;
          const p=lum[j],q=rendered[j];
          n++;a+=p;b+=q;aa+=p*p;bb+=q*q;ab+=p*q;
        }
        if(n<scale*scale*.4)continue;
        const va=Math.max(0,aa-a*a/n),vb=Math.max(0,bb-b*b/n);
        const importance=n*Math.min(1,(va+vb)/(400*n));
        total+=importance;
        correlation+=importance*(2*(ab-a*b/n)+16*n)/(va+vb+16*n);
      }
    }
    const layout=correlation/Math.max(1,total);
    return {detail,shape,recall,precision,layout,
      weight:Math.min(1,mass/Math.max(40,eligible.length*.16))};
  }
  function evaluate(){
    const model=read(canvas,w,h);
    const geometry=reliefPass.get(canvas)?.(()=>read(canvas,w,h));
    const s=structure(model,geometry);
    const volume=compareGeometry(model,geometry,penalty);
    let rgb=0,rows=0,cols=0,missing=0;
    local?.fill(0);
    let sample=0;
    for(const i of samples){
      const p=i>>2;
      let err=0;
      for(let j=i;j<i+3;j++){
        const d=photo[j]-model[j];
        err+=Math.abs(d)/3;
        if(inside[p-w])rows+=Math.abs(d-photo[j-4*w]+model[j-4*w])/3;
        if(p%w&&inside[p-1])cols+=Math.abs(d-photo[j-4]+model[j-4])/3;
      }
      missing+=model[i+3]<128?1:0;rgb+=Math.min(err,100);
      const residual=.22*Math.min(err,100)+40*penalty[p]+(model[i+3]<128?60:0);
      if(owner){
        const id=owner[sample++];
        if(id>=0)local[id]+=residual;
      }
      map.data.set([255,Math.max(0,210-residual*2),28,Math.min(245,residual*4)],i);
    }
    ctx.putImageData(map,0,0);
    const n=samples.length;
    const appearance=(1-.84*s.weight)*rgb/n+.84*s.weight*(100-34*s.detail-42*s.shape-24*s.layout);
    const {depthError,depthWeight,skylineError,skyColumns,roofError,openingError,balconyError,balconyWeight}=volume;
    // Weights depend on the reference alone. Unknown cues abstain and cannot
    // be switched off by deleting a part from the proposed reconstruction.
    const cues=[[appearance,.36],[depthError,depthWeight],[openingError,.15],
                [balconyError,balconyWeight],[skylineError,.18*Math.min(1,skyColumns/16)],[roofError,.075]];
    let cost=0,mass=0;
    for(const [error,weight] of cues)if(error!=null){cost+=error*weight;mass+=weight;}
    const loss=cost/mass+60*missing/n;
    if(!Number.isFinite(loss))throw Error("Nonfinite 3D score");
    return {loss,appearance,...volume,rgb:rgb/n,rows:rows/n,cols:cols/n,missing:100*missing/n,n,...s};
  }
  evaluate.assign=assign;
  evaluate.local=()=>local.slice();
  evaluate.release=()=>{local=owner=null;};
  return evaluate;
}
