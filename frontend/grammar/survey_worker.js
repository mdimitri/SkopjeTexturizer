import {ShapeUtils,Vector2} from "../vendor/three.module.js";

// Batch nearby shells together. Return face ranges for picking and LOD replacement.
self.onmessage=({data:rows})=>{
  const positions=[],indices=[],ranges=[];
  for(const [id,height,points] of rows){
    const ring=points.map(([x,z])=>new Vector2(x,z));
    const triangles=ShapeUtils.triangulateShape(ring,[]);
    const n=ring.length,start=indices.length,base=positions.length/3;
    if(n<3||!triangles.length)continue;
    for(const y of [0,height])for(const p of ring)positions.push(p.x,y,-p.y);
    for(const [a,b,c] of triangles)indices.push(base+n+a,base+n+b,base+n+c);
    for(let i=0;i<n;i++){
      const a=base+i,b=base+(i+1)%n;
      indices.push(a,b,b+n,a,b+n,a+n);
    }
    ranges.push([id,start,indices.length]);
  }
  const pos=new Float32Array(positions),idx=new Uint32Array(indices);
  self.postMessage({pos,idx,ranges},[pos.buffer,idx.buffer]);
};