// Cut a generated section at its party wall. A piecewise map follows the
// actual plan of the attached wing, including faceted bows. Adjacent roof
// and wall triangles are split at the same planes to keep their edges shared.
import * as T from "../vendor/three.module.js";
import {roofSection} from "./novo_roof_section.js";
import {facetedWing} from "./novo_facets.js?v=27";
import {bakeNovo} from "./novo_mesh.js?v=27";

function clip(poly,axis,value,sign){
  const out=[];
  let a=poly.at(-1),d=(a[axis]-value)*sign;
  for(const b of poly){
    const e=(b[axis]-value)*sign;
    if((d>=0)!==(e>=0)){
      const t=d/(d-e);
      out.push(a.map((x,j)=>x+(b[j]-x)*t));
    }
    if(e>=0)out.push(b);
    a=b; d=e;
  }
  return out;
}

export function bakeWing(model,wing){
  if(wing.faceted)return facetedWing(model,wing);
  const {width:w,frame,profile,edit}=wing;
  const [o,end,normal]=frame;
  const ux=(end[0]-o[0])/w,uy=(end[1]-o[1])/w;
  const nx=normal[0]-o[0],ny=normal[1]-o[1];
  const half=model.size[1]/2;
  const rules=model.rules.interventions;
  const inset=Math.max(0,(model.size[0]*rules.minimumBayScale-w)/2);
  const left=wing.blank.includes("left"),right=wing.blank.includes("right");
  const x0=-Math.max(inset,left?rules.returnDepth:0),x1=w+Math.max(inset,right?rules.returnDepth:0);
  const ring=[[x0,-half],[x1,-half],[x1,half],[x0,half]];
  const cuts=[{axis:2,at:0,span:w,lines:[]}];
  if(x0<0)cuts.push({axis:0,at:0,span:half,lines:[]});
  if(x1>w)cuts.push({axis:0,at:w,span:half,lines:[]});
  const wall=new T.Color().setRGB(...model.rules.wall.map(v=>v/255),T.SRGBColorSpace).toArray();
  const native={...model,splice:{...edit,frame:ring,cut:[],masks:[]}};
  const [source]=bakeNovo({novo:native,height:Infinity});
  const {positions:p,indices,colors,rooms}=source;
  const drop=wing.remove*model.rules.storeys.pitch;
  const positions=[],rgb=[],lights=[],normals=[];
  const point=i=>[p[i*3],p[i*3+1],p[i*3+2]];
  const mirror=ux*ny-uy*nx>0;
  function project([x,y,z],i){
    const [a,d0]=profile[i],[b,d1]=profile[i+1];
    const depth=d0+(d1-d0)*Math.min(1,Math.max(0,(x-a)/(b-a)));
    // Changes to deep rooms are absorbed at the back. Preserve the outer
    // terrace, rail and window depths as a single assembly.
    const band=Math.min(rules.outerBand,half*.48,depth*.7);
    const v=z>half-band?depth+(z-half):z*(depth-band)/(half-band);
    return [o[0]+x*ux+v*nx,y-drop,-(o[1]+x*uy+v*ny)];
  }
  function triangle(a,b,c,id,paint=null){
    const u=b[0]-a[0],v=b[1]-a[1],s=b[2]-a[2];
    const x=c[0]-a[0],y=c[1]-a[1],z=c[2]-a[2];
    const i=v*z-s*y,j=s*x-u*z,k=u*y-v*x,n=Math.hypot(i,j,k);
    if(n<1e-8)return;
    for(const pt of [a,b,c]){
      positions.push(...pt);normals.push(i/n,j/n,k/n);
      if(paint){rgb.push(...paint);lights.push(0);continue;}
      rgb.push(colors[3*id],colors[3*id+1],colors[3*id+2]);lights.push(rooms[id]);
    }
  }
  for(let i=0;i<indices.length;i+=3){
    const id=indices[i],j=indices[i+1],k=indices[i+2];
    if(Math.max(p[id*3+2],p[j*3+2],p[k*3+2])<=0)continue;
    let poly=[point(id),point(j),point(k)];
    if(mirror)poly.reverse();
    poly=clip(poly,2,0,1);
    if(x0<0 && poly.length)poly=clip(poly,0,0,1);
    if(x1>w && poly.length)poly=clip(poly,0,w,-1);
    if(drop && poly.length)poly=clip(poly,1,drop,1);
    if(poly.length<3)continue;
    if(Math.abs(source.normals[id*3+1])>.2){
      for(const {axis,at,lines} of cuts){
        const edge=poly.filter(q=>Math.abs(q[axis]-at)<1e-5).sort((a,b)=>a[2-axis]-b[2-axis]);
        if(edge.length<2)continue;
        const a=edge[0],b=edge.at(-1),lo=a[2-axis],hi=b[2-axis];
        if(hi-lo>.001)lines.push({lo,hi,id,y:t=>a[1]+(b[1]-a[1])*(t-lo)/(hi-lo)});
      }
    }
    const min=Math.min(...poly.map(q=>q[0])),max=Math.max(...poly.map(q=>q[0]));
    for(let t=0;t<profile.length-1;t++){
      if(min>=profile[t+1][0] && t<profile.length-2 || max<profile[t][0] && t>0)continue;
      let slice=t?clip(poly,0,profile[t][0],1):poly;
      if(slice.length && t<profile.length-2)slice=clip(slice,0,profile[t+1][0],-1);
      const pts=slice.map(q=>project(q,t));
      for(let m=2;m<pts.length;m++)triangle(pts[0],pts[m-1],pts[m],id);
    }
  }
  // Sweep the exposed roof section once, ignoring all the interior slabs.
  for(const {axis,at,span,lines} of cuts){
    const runs=roofSection(lines,span);
    const pt=(t,y)=>axis===2?project([t,y,0],0):project([at,y,t],at?profile.length-2:0);
    const lap=axis===2?rules.partyLap:0;
    const back=([x,y,z])=>[x-lap*nx,y,z+lap*ny];
    for(const [i,{l,r,top}] of runs.entries()){
      const a=pt(l,top.y(l)),b=pt(r,top.y(r)),c=back(a),d=back(b);
      const e=back(pt(l,drop)),f=back(pt(r,drop));
      triangle(c,d,e,0,wall);triangle(d,f,e,0,wall);
      if(lap){
        triangle(a,b,c,top.id);triangle(b,d,c,top.id);
        // A stepped ridge also needs a vertical return across its lap.
        for(const [t,adjacent] of [[l,runs[i-1]],[r,runs[i+1]]]){
          const low=adjacent && adjacent.l<=t && adjacent.r>=t?adjacent.top.y(t):drop;
          if(top.y(t)<=low+.0001)continue;
          const p=pt(t,top.y(t)),q=pt(t,low);
          triangle(p,q,back(p),0,wall);triangle(q,back(q),back(p),0,wall);
        }
      }
    }
  }
  return {...source,positions:new Float32Array(positions),colors:new Float32Array(rgb),
    normals:new Float32Array(normals),rooms:new Uint8Array(lights),side:T.DoubleSide,
    indices:Uint32Array.from(lights,(_,i)=>i)};
}
