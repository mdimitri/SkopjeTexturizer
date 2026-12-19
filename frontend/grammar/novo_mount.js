// Validate resident hardware after shape cuts, reflow and wing placement.
// The index exists only during a shell job containing generated alterations.
import * as T from "../vendor/three.module.js";

export const needsMount=e=>e.model_id?.startsWith("alteration.") || e.model_id?.startsWith("study.");

export function attach(root,building,packets){
  const faces=new Map(building.facades.map(f=>[f.index,f]));
  const placements=new Map(building.facade_elements.filter(needsMount).map(e=>[e.id,e]));
  if(!placements.size)return;
  const grid=new Map(),cell=x=>Math.floor(x/4),key=(x,y,z)=>x+4096*y+16777216*z;
  const a=new T.Vector3(),b=new T.Vector3(),c=new T.Vector3(),n=new T.Vector3();
  function load({positions:p,indices:i},k){
    a.fromArray(p,3*i[k]);b.fromArray(p,3*i[k+1]);c.fromArray(p,3*i[k+2]);
  }
  const triangle=new T.Triangle(a,b,c);
  for(const packet of packets){
    if(packet.kind==="line")continue;
    for(let i=0;i<packet.indices.length;i+=3){
      load(packet,i);
      if(triangle.getArea()<.035)continue;
      T.Triangle.getNormal(a,b,c,n);
      if(Math.abs(n.y)>.25 && n.y<.76)continue;
      const tri={packet,i,n:n.clone()};
      for(let x=cell(Math.min(a.x,b.x,c.x));x<=cell(Math.max(a.x,b.x,c.x));x++)
        for(let y=cell(Math.min(a.y,b.y,c.y));y<=cell(Math.max(a.y,b.y,c.y));y++)
          for(let z=cell(Math.min(a.z,b.z,c.z));z<=cell(Math.max(a.z,b.z,c.z));z++){
            const id=key(x,y,z);
            if(!grid.has(id))grid.set(id,[]);
            grid.get(id).push(tri);
          }
    }
  }
  const ray=new T.Ray(),hit=new T.Vector3();
  function support(at,out,reach,roof){
    ray.origin.copy(at).addScaledVector(out,reach);
    ray.direction.copy(out).negate();
    const end=at.clone().addScaledVector(out,-reach);
    const start=ray.origin;
    let best=-Infinity;
    for(let x=cell(Math.min(start.x,end.x));x<=cell(Math.max(start.x,end.x));x++)
      for(let y=cell(Math.min(start.y,end.y));y<=cell(Math.max(start.y,end.y));y++)
        for(let z=cell(Math.min(start.z,end.z));z<=cell(Math.max(start.z,end.z));z++){
          for(const tri of grid.get(key(x,y,z))||[]){
            if(tri.n.dot(out)<(roof?.8:.91))continue;
            load(tri.packet,tri.i);
            if(ray.intersectTriangle(a,b,c,false,hit)){
              const t=hit.sub(at).dot(out);
              if(t>=-reach)best=Math.max(best,t);
            }
          }
        }
    return best;
  }
  const stats={mounted:0,unsupported:0};
  for(const node of [...root.children]){
    const e=placements.get(node.userData.elementId);
    if(!e)continue;
    const roof=e.mount==="roof",f=faces.get(e.facade_index);
    const axis=new T.Vector3(1,0,0).applyQuaternion(node.quaternion);
    const up=new T.Vector3(0,1,0),out=roof?up:new T.Vector3(f.normal[0],0,-f.normal[1]).normalize();
    const cross=roof?new T.Vector3().crossVectors(axis,up):up;
    const base=node.position.clone().addScaledVector(out,roof?-e.height*.5:0);
    const reach=roof?5:Math.min(3.2,1.9+Math.abs(e.surface_offset_m||0));
    const w=e.width*.37,h=(roof?e.depth:e.height)*.37;
    const probes=[[0,0],[-w,0],[w,0],[0,h],[0,-h]];
    const seats=probes.map(([x,y])=>support(base.clone().addScaledVector(axis,x).addScaledVector(cross,y),out,reach,roof));
    const spread=Math.max(...seats)-Math.min(...seats);
    if(!Number.isFinite(spread)||spread>(roof?.12:.22)){
      root.remove(node);stats.unsupported++;continue;
    }
    // Embed the back by a few millimetres. Reject fixtures that would
    // bridge empty space at corners, roof steps or removed balconies.
    const inset=Math.min(.012,(roof?e.height:e.depth)*.25);
    node.position.addScaledVector(out,Math.min(...seats)-inset);
    stats.mounted++;
  }
  return stats;
}
