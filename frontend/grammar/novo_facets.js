// Small and protected additions need edge-level assemblies, since cropping
// a full-width bay here could expose half a window across a party wall.
import * as T from "../vendor/three.module.js";
import {bakeNovo} from "./novo_mesh.js?v=25";

export function facetedWing(model,wing){
  const {width:w,frame:[origin,end,normal],profile,closed,blank,levels,edit}=wing;
  const {special,extensionRoof:roof}=model.rules.segments;
  const canopy=special==="canopy",chapel=special==="dome";
  const height=chapel?Math.min(5.3,wing.height*.75):wing.height;
  const pitch=height/levels;
  const colors={...model.palette};
  if(edit.trim)colors.frame=edit.trim;
  if(edit.metal)colors.roof=edit.metal;
  const color=k=>colors[k]?"#"+colors[k].map(x=>Math.round(x).toString(16).padStart(2,"0")).join(""):k;
  const rows=[];
  const solid=(x,y,z,a,b,c,k,tag,angle=0)=>rows.push([x,y,z,a,b,c,color(k),tag,0,0,angle]);
  const points=[[0,0],...profile,[w,0]];
  const depth=Math.max(...profile.map(p=>p[1]));
  const top=height-(canopy?.08:.04);
  const rise=chapel?Math.min(1.7,w*.24):Math.min(1.2,Math.min(w,depth)*(.5*(roof.pitch||0)));
  const mesh={xyz:[],colors:[]};
  // Every roof plane terminates on the same perimeter as the fascia.
  // Stop the pitch at the host, with a short flashing below the ridge.
  for(let i=0;i<points.length;i++){
    const [x,z]=points[i],[X,Z]=points[(i+1)%points.length];
    const party=i===points.length-1,dx=X-x,dz=Z-z,len=Math.hypot(dx,dz);
    const angle=-Math.atan2(dz,dx);
    const edge=(u,y,v,a,b,c,k,tag="wall")=>solid(x+(dx*u-dz*v)/len,y,z+(dz*u+dx*v)/len,a,b,c,k,tag,angle);
    const cover=chapel?"#995d42":canopy?"roof":roof.finish||"roof";
    mesh.xyz.push(x,top,z,X,top,Z,w/2,top+rise,depth*.42);
    mesh.colors.push(color(cover));
    if(canopy){
      mesh.xyz.push(X,top-.52,Z,x,top-.52,z,w/2,top-.52,depth*.42);
      mesh.colors.push(color("wall"));
      if(!party){
        edge(len/2,top-.29,0,len+.07,.58,.25,roof.edge,"fascia");
        edge(len/2,top,0,len+.1,.065,.28,"metal","coping");
      }
      continue;
    }
    edge(len/2,top/2,-.085,len+.05,top,.18,"wall");
    if(party)continue;
    edge(len/2,top-.08,0,len+.08,.19,.25,cover,"coping");
    const blocked=i===0?blank.includes("left"):i===points.length-2?blank.includes("right"):
      closed.some(([a,b])=>(x+X)/2>=a-.001&&(x+X)/2<=b+.001);
    const bays=Math.max(1,Math.round(len/model.rules.balcony.nominalWidth));
    const step=len/bays;
    for(let f=0;f<levels;f++){
      edge(len/2,pitch*f+.09,.02,len+.025,.16,.12,"parapet","band");
      if(blocked || step<.54)continue;
      for(let j=0;j<bays;j++){
        const u=(j+.5)*step,a=Math.min(step-.22,chapel?.64:1.75);
        const b=Math.min(pitch*.56,chapel?2.45:1.68),y=(f+.53)*pitch;
        edge(u,y,.033,a+.12,b+.14,.105,"frame","frame");
        edge(u,y,.098,a,b,.035,"glass","pane");
        edge(u,y-b/2-.06,.08,a+.17,.105,.2,"parapet","sill");
        if(a>.95)edge(u,y,.13,.06,b,.04,"frame","mullion");
        if(chapel)edge(u,y+b/2+.11,.045,a+.22,.15,.15,"frame","lintel");
      }
    }
  }
  // Carry the eave through the simplified footprint to the original
  // wall. The return sits below the outer finish to avoid coplanar caps.
  const lap=model.rules.interventions.partyLap;
  solid(w/2,top-(canopy?.21:.10),-lap/2,w,.15,lap+.03,chapel?"#995d42":"roof","flashing");
  if(!canopy){
    for(const x of [.09,w-.09])solid(x,(top-.14)/2,-lap/2,.18,top-.14,lap,"wall","return");
  }
  if(canopy){
    for(const t of [.29,.71]){
      solid(w*t,(top-.5)/2,depth*.41,.36,top-.5,.36,"frame","column");
      solid(w*t,.16,depth*.41,.67,.32,.67,"wall","foot");
      solid(w*t,top-.56,depth*.68,.7,.1,.35,"#fff4cf","light");
    }
  }
  rows.push([0,0,0,0,0,0,"#ffffff","roofMesh",0,0,0,mesh]);
  const back=origin.map((v,i)=>2*v-normal[i]);
  const packet=bakeNovo({novo:{size:[w,1],centre:[w/2,-.5],boxes:rows},
    footprint_local:[origin,end,end,back],height})[0];
  packet.side=T.DoubleSide;
  return packet;
}
