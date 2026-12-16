import test from "node:test";
import assert from "node:assert/strict";
import { BuildingMeshBuilder } from "../frontend/js/building_mesh.js";
import { bake, unpack } from "../frontend/grammar/mesh_batches.js";
import { PreviewQueue } from "../frontend/grammar/preview_queue.js";
import { Box3 } from "../frontend/vendor/three.module.js";

const face={index:0,p0:[0,0],p1:[8,0],normal:[0,-1],length:8,
  pieces:[{u0:0,u1:1,v0:0,v1:1,offset_m:0,color_rgb:[122,76,15]}]};
const panel={facade_index:0,rectangular:true,color_rgb:[80,100,150],depth:.3,
  width:1,height:1,u:.5,v:.5};
const building={id:"tower",height:16,footprint_local:[[0,0],[8,0],[8,9],[0,9]],
  facades:[face],status:"reconstructed",facade_elements:[
    ...Array.from({length:400},(_,i)=>({...panel,u:(i%10+.5)/10,v:(Math.floor(i/10)+.5)/40})),
    {...panel,outline_uv:[[.1,.2],[.4,.2],[.4,.5],[.1,.5]],trim_color_rgb:[12,21,30]},
  ]};

function summarize(group) {
  const box=new Box3().setFromObject(group);
  let triangles=0, meshes=0;
  group.traverse(o=>{
    if(!o.isMesh) return;
    meshes++;
    triangles+=(o.geometry.index?.count ?? o.geometry.attributes.position.count)/3;
  });
  return {bounds:[...box.min.toArray(),...box.max.toArray()],triangles,meshes};
}

test("packing preserves geometry, including multi-material extrusion and trim",()=>{
  const builder=Object.assign(new BuildingMeshBuilder(),{state:{selectedBuildingIds:new Set()},buildingView:"fitted",showInferred:true,showWireframe:false});
  const old=summarize(builder._createBuildingMesh(building));
  const packets=bake({building,shell:true});
  const result=summarize(unpack(packets,building.id));
  assert.equal(result.triangles,old.triangles);
  assert.ok(result.meshes<old.meshes/20);
  result.bounds.forEach((v,i)=>assert.ok(Math.abs(v-old.bounds[i])<.00001));
  assert.ok(packets.every(b=>b.colors.length===b.positions.length && b.positions.every(Number.isFinite)));
});

test("fallback cancels old work, shows shell first and completes ten steps",async t=>{
  globalThis.requestAnimationFrame=setImmediate;
  globalThis.cancelAnimationFrame=clearImmediate;
  t.after(()=>{delete globalThis.requestAnimationFrame; delete globalThis.cancelAnimationFrame;});
  const queue=new PreviewQueue();
  queue.parallel=false;
  const steps=[], shells=[];
  await new Promise((resolve,reject)=>{
    queue.run([building],{add:()=>reject(new Error("stale preview")),error:reject});
    queue.run([building],{add:(_,job)=>shells.push(job.shell),progress:p=>steps.push(p.step),done:resolve,error:reject});
  });
  assert.equal(shells[0],true);
  assert.equal(shells.filter(Boolean).length,1);
  assert.deepEqual(steps,[1,2,3,4,5,6,7,8,9,10]);
});
