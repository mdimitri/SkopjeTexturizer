import assert from "node:assert/strict";
import { readFileSync,readdirSync } from "node:fs";
import { cutMesh } from "../../frontend/grammar/novo_cut.js";
import { reflow, dress } from "../../frontend/grammar/novo_layout.js";

const read=path=>JSON.parse(readFileSync(path,"utf8"));
const sites=readdirSync("overfittedExports/3D_data").filter(d=>d.startsWith("osm_")).map(stem=>({stem}));
let expanded=0;
for(const {stem} of sites){
  const {boxes}=read("overfittedExports/3D_data/"+stem+"/"+stem+".json");
  assert.equal(reflow(boxes,1,1),boxes);
  const rules=read("overfittedExports/3D_data/"+stem+"/recipe.json").layout;
  const larger=reflow(boxes,1.8,1.7,rules);
  const smaller=reflow(boxes,.68,.59,rules);
  const windows=rows=>rows.filter(r=>["window","pane"].includes(r[7])).length;
  if(windows(larger)>windows(boxes))expanded++;
  assert(windows(smaller)<=windows(boxes),stem);
  for(const rows of [smaller,larger])for(const r of rows){
    if(r[7]==="roofMesh")continue;
    assert(r.slice(0,6).every(Number.isFinite) && Math.min(...r.slice(3,6))>0,stem);
  }
}
assert.equal(sites.length,93);
assert(expanded>=77);
console.log(expanded,"models gained openings on expansion");
// Same plan triangle, below and above the roof of a one-storey annex.
const packet={positions:Float32Array.from([0,1,0,1,1,0,0,1,-1,0,6,0,1,6,0,0,6,-1]),
  rooms:new Uint8Array(6).fill(22),colors:new Float32Array(18),normals:new Float32Array(18),
  indices:Uint32Array.from([0,1,2,3,4,5])};
cutMesh(packet,{cut:[],masks:[],contacts:[{footprint:[[[-1,-1],[4,-1],[-1,4]]],height:3}]},9);
assert.equal(packet.indices.length,3);
for(const i of packet.indices){
  assert.equal(packet.positions[3*i+1],6);
  assert.equal(packet.rooms[i],22);
}
for(const axis of [0,2]){
  const pane=[0,1.5,0,1.6,1.4,.08,"#493c32","pane",0,0,axis?Math.PI/2:0];
  const result=reflow([pane],axis?1:2,axis?2:1);
  const units=[-1.6,1.6].flatMap(x=>["deck","rail","pane","return"].map((tag,i)=>{
    const row=pane.slice();
    row[7]=tag;row[axis]=x+(i===3?1.5:0);row[1]=[0,1,1.5,.6][i];
    row[3]=[3.2,3.2,1.6,.1][i];row[4]=[.2,.06,1.4,.8][i];
    return row;
  }));
  for(const s of [.5,2]){
    const rows=reflow(units,axis?1:s,axis?s:1);
    for(const tag of ["deck","rail","pane","return"])
      assert.equal(rows.filter(r=>r[7]===tag).length,2*s);
    for(const deck of rows.filter(r=>r[7]==="deck")){
      assert.equal(deck[3]*s,3.2);
      assert(rows.some(r=>r[7]==="pane" && r[axis]===deck[axis]));
    }
  }
  const dressed=dress(result,{hardware:2,trim:[100,100,100]}, {roofParts:[]});
  assert.equal(dressed.filter(r=>r[7]==="hardware").length,8);
  assert.equal(result.length,2);
  assert.equal(result[0][3]*2,pane[3]);
  assert(result[1][axis]-result[0][axis]>=result[0][3]);
}
