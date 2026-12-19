import assert from "node:assert/strict";
import { readFileSync,readdirSync } from "node:fs";
import { reflow } from "../../frontend/grammar/novo_layout.js";

const read=path=>JSON.parse(readFileSync(path,"utf8"));
const sites=readdirSync("overfittedExports/3D_data").filter(d=>d.startsWith("osm_")).map(stem=>({stem}));
let expanded=0;
for(const {stem} of sites){
  const {boxes}=read("overfittedExports/3D_data/"+stem+"/"+stem+".json");
  assert.equal(reflow(boxes,1,1),boxes);
  const larger=reflow(boxes,1.8,1.7);
  const smaller=reflow(boxes,.68,.59);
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
for(const axis of [0,2]){
  const pane=[0,1.5,0,1.6,1.4,.08,"#493c32","pane",0,0,axis?Math.PI/2:0];
  const result=reflow([pane],axis?1:2,axis?2:1);
  assert.equal(result.length,2);
  assert.equal(result[0][3]*2,pane[3]);
  assert(result[1][axis]-result[0][axis]>=result[0][3]);
}
