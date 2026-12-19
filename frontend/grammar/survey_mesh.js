import * as T from "three";
import {solids,slabMesh,volumeGeometry} from "./architecture.js";

// Use the same wall-local metre axes, opening cutouts, slabs and returns as fitScene.
export function surveyMesh({geometry:{wall,footprint},parts}){
  const origin=footprint[wall.face],b=footprint[(wall.face+1)%footprint.length];
  const angle=Math.atan2(b[1]-origin[1],b[0]-origin[0]),dx=Math.cos(angle),dz=Math.sin(angle);
  const ring=footprint.map(([x,z])=>new T.Vector2(
    (x-origin[0])*dx+(z-origin[1])*dz,(z-origin[1])*dx-(x-origin[0])*dz));
  const group=new T.Group();
  group.position.set(origin[0],0,-origin[1]);
  group.rotation.y=angle;
  const relief=parts.find(p=>p.role==="masonry"&&p.relief)?.relief;
  const shell=volumeGeometry(T,ring,wall,relief||{strips:[{x:0,w:wall.width,projection:0}],details:[]});
  group.add(new T.Mesh(shell,new T.MeshLambertMaterial({vertexColors:true,side:T.DoubleSide})));
  const {boxes,slabs}=solids(parts);
  if(slabs.length)group.add(slabMesh(T,slabs,new T.MeshLambertMaterial({vertexColors:true})));
  const backing=Math.min(-.05,...parts.filter(p=>p.role==="cell").map(p=>p.z))-.05;
  parts.forEach((p,i)=>{
    if(p.role==="opening"||p.role==="masonry")return;
    const x=p.x+p.w/2,z=p.z+.01+(p.role==="cell"?0:.03);
    const depth=p.role==="cell"?z+p.d-backing:p.d;
    boxes.push([i,x,p.y+p.h/2,z+p.d-depth/2,p.w,p.h,depth,p.angle||0,p.color]);
    if(p.rail){
      const theta=(p.angle||0)*Math.PI/180;
      boxes.push([i,x,p.y+p.h+1,z+p.d,p.w,.065,.07,p.angle||0,"#364450"]);
      for(const t of [-.48,0,.48])boxes.push([i,x+t*p.w*Math.cos(theta),p.y+p.h+.5,
        z+p.d-t*p.w*Math.sin(theta),.05,1,.05,0,"#364450"]);
    }
  });
  const mesh=new T.InstancedMesh(new T.BoxGeometry(),new T.MeshLambertMaterial(),boxes.length);
  const tmp=new T.Object3D();
  boxes.forEach(([,x,y,z,w,h,d,degrees,color],i)=>{
    tmp.position.set(x,y,z);tmp.scale.set(w,h,d);tmp.rotation.y=(degrees||0)*Math.PI/180;
    tmp.updateMatrix();mesh.setMatrixAt(i,tmp.matrix);mesh.setColorAt(i,new T.Color(color));
  });
  group.add(mesh);
  return group;
}