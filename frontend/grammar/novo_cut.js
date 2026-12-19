// Triangle subtraction in the mesh worker. Preserve every untouched vertex,
// its original hard normal, colour and night occupancy. Coordinates are ENU.
function mask(tri,ceiling){
  const xs=tri.map(p=>p[0]),ys=tri.map(p=>p[1]);
  const planes=tri.map(([x,y],i)=>{
    const [u,v]=tri[(i+1)%3];
    return p=>(u-x)*(-p[2]-y)-(v-y)*(p[0]-x);
  });
  if(Number.isFinite(ceiling))planes.push(p=>ceiling-p[1]);
  return {x0:Math.min(...xs),x1:Math.max(...xs),y0:Math.min(...ys),y1:Math.max(...ys),planes};
}
function subtract(poly,planes,out){
  for(const distance of planes){
    const outside=[],inside=[];
    let a=poly.at(-1),d=distance(a);
    for(const b of poly){
      const e=distance(b);
      if((d>=0)!==(e>=0)){
        const t=d/(d-e),point=a.map((v,k)=>v+t*(b[k]-v));
        outside.push(point);
        inside.push(point);
      }
      (e>=0?inside:outside).push(b);
      a=b; d=e;
    }
    if(outside.length>=3)out.push(outside);
    if(inside.length<3)return;
    poly=inside;
  }
}
export function cutMesh(packet,plan,height){
  const masks=plan.cut.map(t=>mask(t,Infinity)).concat(plan.masks.map(t=>mask(t,height-.12)));
  for(const {footprint,height} of plan.contacts||[])
    for(const t of footprint)masks.push(mask(t,height));
  if(!masks.length)return packet;
  const {indices,positions:p}=packet;
  const kept=[],extra=[];
  const point=i=>[p[i*3],p[i*3+1],p[i*3+2]];
  for(let k=0;k<indices.length;k+=3){
    const i=indices[k],j=indices[k+1],l=indices[k+2];
    const x0=Math.min(p[i*3],p[j*3],p[l*3]),x1=Math.max(p[i*3],p[j*3],p[l*3]);
    const y0=-Math.max(p[i*3+2],p[j*3+2],p[l*3+2]),y1=-Math.min(p[i*3+2],p[j*3+2],p[l*3+2]);
    let pieces;
    for(const m of masks){
      if(x0>m.x1||x1<m.x0||y0>m.y1||y1<m.y0)continue;
      const next=[];
      for(const poly of pieces||[[point(i),point(j),point(l)]])subtract(poly,m.planes,next);
      pieces=next;
      if(!pieces.length)break;
    }
    if(!pieces){kept.push(i,j,l);continue;}
    for(const poly of pieces)for(let t=2;t<poly.length;t++){
      for(const pt of [poly[0],poly[t-1],poly[t]]){
        kept.push(p.length/3+extra.length);
        extra.push([pt,i]);
      }
    }
  }
  packet.indices=new Uint32Array(kept);
  for(const key of ["positions","normals","colors","rooms"]){
    const old=packet[key],stride=key==="rooms"?1:3;
    const out=new old.constructor(old.length+extra.length*stride);
    out.set(old);
    let at=old.length;
    for(const [pt,i] of extra){
      for(let j=0;j<stride;j++)out[at++]=key==="positions"?pt[j]:old[i*stride+j];
    }
    packet[key]=out;
  }
  return packet;
}
