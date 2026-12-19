import assert from "node:assert/strict";
import {lining} from "../../frontend/grammar/novo_court.js";
import {bakeWing} from "../../frontend/grammar/novo_wing.js";

import {roofSection} from "../../frontend/grammar/novo_roof_section.js";
const roof=roofSection([
  {lo:0,hi:8,y:x=>10+x},{lo:0,hi:8,y:x=>16-x},
  {lo:1,hi:7,y:()=>8},{lo:6,hi:7,y:()=>21}
],8);
assert.deepEqual(roof.map(s=>[s.l,s.r]),[[0,3],[3,6],[6,7],[7,8]]);
assert.equal(roof[0].top.y(3),roof[1].top.y(3));

const colors=Object.fromEntries(["wall","accent","frame","rail","glass","parapet","metal","roof"].map(k=>[k,[180,141,120]]));
const spec={levels:6,eave:18,bay:3.2,clear:12,colors};
for(const gap of [12,20]){
  const rows=lining({...spec,size:[gap,gap]});
  assert.equal(new Set(rows.filter(r=>r[7]==="pane").map(r=>r[8])).size,4);
  assert.equal(rows.some(r=>r[6]===undefined),false);
  assert.equal(rows.some(r=>r[4]===1.04),gap===20);
}

import {yard,passage} from "../../frontend/grammar/novo_ground.js";
const plan={paving:[],paths:[],colors,bay:3.2,phase:0,deck:false,spacing:9,
  beds:[{top:[],ring:[[3,3],[9,3],[9,9],[3,9]],centre:[6,6],radius:3,
    trees:[[6,6,1.3]],seat:[6,2.7,1,0]}]};
const plain=yard(plan),occupied=yard(plan,{level:4,seed:1});
assert(plain.some(r=>r[7]==="bench"));
assert(!plain.some(r=>r[7]==="trellis"));
assert(occupied.some(r=>r[7]==="trellis"));
assert.deepEqual(occupied,yard(plan,{level:4,seed:1}));
for(const r of occupied.filter(row=>row[7]!=="paving"&&row[7]!=="roofMesh")){
  assert(Math.abs(r[2])-r[5]/2>1.8);
}
for(const r of passage([13,4],2.65)){
  assert(r[1]-r[4]/2>=2.4 || r[1]+r[4]/2<.05 || Math.abs(r[2])-r[5]/2>1.6);
}

const small={palette:colors,rules:{balcony:{nominalWidth:3},segments:{
  special:"building",extensionRoof:{pitch:.14}},interventions:{partyLap:2}}};
const facet={faceted:true,width:4,frame:[[0,0],[4,0],[0,-1]],
  profile:[[0,2],[2,4],[4,2]],blank:["left","right"],levels:3,height:9,edit:{}};
for(const closed of [[],[[0,4]]]){
  const mesh=bakeWing(small,{...facet,closed});
  assert.equal(mesh.rooms.some(Boolean),!closed.length);
  assert(mesh.positions.every(Number.isFinite));
  assert(mesh.colors.every(Number.isFinite));
}

const model={size:[10,12],centre:[0,0],boxes:[
  [0,4,0,10,8,12,"#cc8844","wall",0],
  [0,4,6,2,2,.1,"#335577","pane",0]
],rules:{wall:colors.wall,storeys:{pitch:3},interventions:{
  minimumBayScale:.8,returnDepth:1.6,outerBand:2,partyLap:2}}};
for(const sign of [-1,1]){
  const mesh=bakeWing(model,{width:10,frame:[[0,0],[10,0],[0,sign]],
    profile:[[0,4],[5,7],[10,4]],blank:[],remove:0,edit:{}});
  assert(mesh.rooms.some(Boolean));
  assert(mesh.positions.every(Number.isFinite));
  assert(mesh.normals.every(Number.isFinite));
  const depth=mesh.positions.filter((_,i)=>i%3===2).map(z=>-sign*z);
  assert.equal(Math.min(...depth),-2);
  assert(Math.max(...depth)>=7);
}
import {attach} from "../../frontend/grammar/novo_mount.js";
import * as T from "../../frontend/vendor/three.module.js";
const root=new T.Group();
const elements=[1,6].map((x,id)=>{
  const child=new T.Group();
  child.position.set(x,2,1);
  child.userData.elementId=id;
  root.add(child);
  return {id,model_id:"alteration.unit",width:1,height:1,depth:.12,facade_index:0};
});
assert.deepEqual(attach(root,{facades:[{index:0,normal:[0,-1]}],facade_elements:elements},
  [{positions:[0,0,0,4,0,0,4,4,0,0,4,0],indices:[0,1,2,0,2,3]}]),{mounted:1,unsupported:1});
assert(Math.abs(root.children[0].position.z+.012)<1e-6);
