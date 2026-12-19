import assert from "node:assert/strict";
import {lining} from "../../frontend/grammar/novo_court.js";
import {bakeWing} from "../../frontend/grammar/novo_wing.js";

const colors=Object.fromEntries(["wall","accent","frame","rail","glass","parapet","metal"].map(k=>[k,[180,141,120]]));
const spec={levels:6,eave:18,bay:3.2,clear:12,colors};
for(const gap of [12,20]){
  const rows=lining({...spec,size:[gap,gap]});
  assert.equal(new Set(rows.filter(r=>r[7]==="pane").map(r=>r[8])).size,4);
  assert.equal(rows.some(r=>r[6]===undefined),false);
  assert.equal(rows.some(r=>r[4]===1.04),gap===20);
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
