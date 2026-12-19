// Pack static surfaces with the same shader into indexed, vertex-coloured buffers.
// Keep a building boundary for picking and a chunk boundary for progressive uploads.
import * as THREE from "../vendor/three.module.js";
import { BuildingMeshBuilder } from "../js/building_mesh.js";

import { attach,needsMount } from "./novo_mount.js";
import { bakeNovo } from "./novo_mesh.js?v=27";
import { bakeWing } from "./novo_wing.js?v=27";
const builder = new BuildingMeshBuilder();
Object.assign(builder, {
  state: { selectedBuildingIds: new Set() }, buildingView: "fitted", showInferred: true, showWireframe: false,
});

function Tessellate(ring){
  return THREE.ShapeUtils.triangulateShape(ring.map(([x,y])=>new THREE.Vector2(x,y)),[])
    .map(face=>face.map(i=>ring[i]));
}
function roofExtension(root,part,height){
  const paint=new THREE.Color().setRGB(...part.color.map(v=>v/255),THREE.SRGBColorSpace);
  if(part.posts){
    for(const [x,y] of part.posts){
      const post=new THREE.Mesh(new THREE.BoxGeometry(.62,height,.62),new THREE.MeshStandardMaterial({color:part.finish}));
      post.position.set(x,height/2,-y);
      root.add(post);
    }
    for(let i=1;i<part.outline.length;i++){
      const [x,y]=part.outline[i-1],[u,v]=part.outline[i];
      const edge=new THREE.Mesh(new THREE.BoxGeometry(Math.hypot(u-x,v-y),.55,.18),new THREE.MeshStandardMaterial({color:part.edge}));
      edge.rotation.y=Math.atan2(v-y,u-x);
      edge.position.set((x+u)/2,height-.26,-(y+v)/2);
      root.add(edge);
    }
    return;
  }
  if(part.xyz){
    const g=new THREE.BufferGeometry();
    g.setAttribute("position",new THREE.Float32BufferAttribute(part.xyz,3));
    g.computeVertexNormals();
    root.add(new THREE.Mesh(g,new THREE.MeshStandardMaterial({color:paint,side:THREE.DoubleSide})));
    return;
  }
  const [w,h,d]=part.size,group=new THREE.Group();
  group.position.set(part.center[0],height,-part.center[1]);
  group.rotation.y=Math.atan2(part.axis[1],part.axis[0]);
  function box(x,y,z,a,b,c,color){
    const item=new THREE.Mesh(new THREE.BoxGeometry(a,b,c),new THREE.MeshStandardMaterial({color}));
    item.position.set(x,y,z);
    group.add(item);
  }
  box(0,h/2,0,w,h,d,part.finish);
  box(0,h+.075,0,w+.3,.15,d+.3,0x423e38);
  box(0,h+.18,0,w+.14,.105,d+.14,0xcac0b1);
  const n=Math.max(1,Math.round(w/3.3));
  for(let i=0;i<n;i++){
    const x=w*((i+.5)/n-.5);
    for(const s of [-1,1]){
      box(x,h*.55,s*d/2,1.58,1.28,.13,0xcfc8bd);
      box(x,h*.55,s*(d/2+.065),1.43,1.13,.05,0x54606a);
      box(x,h*.55,s*(d/2+.1),.065,1.15,.04,0xcfc8bd);
    }
  }
  root.add(group);
}
export function bake({building, shell}) {
  if(shell && (building.novo || building.surveyWings) && building.facade_elements.some(needsMount)){
    const surfaces=bake({building:{...building,facade_elements:[]},shell:true});
    const details=builder._createBuildingMesh(building,false);
    const stats=attach(details,building,surfaces);
    if(surfaces.length)surfaces[0].mounts=stats;
    return surfaces.concat(pack(details,building));
  }
  const survey=building.novo && shell ? bakeNovo(building) : [];
  if(shell && building.surveyWings){
    const {items,models}=building.surveyWings;
    for(const wing of items)survey.push(bakeWing(models[wing.source],wing));
  }
  const splice=building.novo?.splice;
  if(survey.length && !splice)return survey;
  const root = builder._createBuildingMesh(building, shell && !splice);
  if(shell && splice){
    for(const part of building.novo.extensions||[])roofExtension(root,part,building.height);
    for(const f of building.facades)if(splice.faces.includes(f.index))
      root.add(builder._createFacadeWall(building.id,f,building.height,true));
    const tris=splice.replaceRoof?Tessellate(building.footprint_local):splice.add;
    if(tris.length){
      const g=new THREE.BufferGeometry();
      g.setAttribute("position",new THREE.Float32BufferAttribute(tris.flat().flatMap(([x,y])=>[x,building.height+.015,-y]),3));
      g.computeVertexNormals();
      const color=new THREE.Color().setRGB(...splice.cap.map(v=>v/255),THREE.SRGBColorSpace);
      root.add(new THREE.Mesh(g,new THREE.MeshStandardMaterial({color,side:THREE.DoubleSide})));
    }
  }
  if(shell && building.novoRoof){
    const {xyz,color}=building.novoRoof;
    const geometry=new THREE.BufferGeometry();
    geometry.setAttribute("position",new THREE.Float32BufferAttribute(xyz,3));
    geometry.computeVertexNormals();
    const rgb=new THREE.Color().setRGB(...color.map(v=>v/255),THREE.SRGBColorSpace);
    root.add(new THREE.Mesh(geometry,new THREE.MeshStandardMaterial({color:rgb,side:THREE.DoubleSide})));
  }
  return survey.concat(pack(root,building));
}
function pack(root,building){
  root.updateMatrixWorld(true);
  const buckets = new Map();
  const windows = new Map(building.facade_elements.filter(e=>e.room).map(e=>[e.id,e]));
  root.traverse(node => {
    if (!node.isMesh && !node.isLineSegments) return;
    const g = node.geometry;
    // The builder owns fresh geometries. Bake object and parent transforms exactly once.
    g.applyMatrix4(node.matrixWorld);
    const {position, normal, color} = g.attributes;
    const groups = Array.isArray(node.material) ? g.groups :
      [{start: 0, count: g.index?.count ?? position.count}];
    for (const group of groups) {
      const m = Array.isArray(node.material) ? node.material[group.materialIndex] : node.material;
      const kind = node.isLineSegments ? "line" : m.isMeshBasicMaterial ? "basic" : "standard";
      const key = [kind,m.side,m.roughness,m.metalness,m.toneMapped].join("/");
      if (!buckets.has(key)) buckets.set(key, {
        kind, side:m.side, roughness:m.roughness, metalness:m.metalness, toneMapped:m.toneMapped,
        positions:[], normals:[], colors:[], indices:[],
      });
      const dst = buckets.get(key);
      const base = dst.positions.length/3;
      const window=windows.get(node.userData.elementId);
      if(window && (window.rectangular || window.outline_uv?.length || m.roughness===.34)){
        dst.rooms ??= [];
        dst.rooms.length=base+position.count;
        dst.rooms.fill(window.room,base);
      }
      const indexed = !!g.index;
      const first = indexed ? 0 : group.start;
      const end = indexed ? position.count : group.start+group.count;
      for (let i=first; i<end; ++i) {
        dst.positions.push(position.getX(i),position.getY(i),position.getZ(i));
        if (normal) dst.normals.push(normal.getX(i),normal.getY(i),normal.getZ(i));
        if (color && m.vertexColors) dst.colors.push(color.getX(i)*m.color.r,color.getY(i)*m.color.g,color.getZ(i)*m.color.b);
        else dst.colors.push(m.color.r,m.color.g,m.color.b);
      }
      for (let i=group.start; i<group.start+group.count; ++i)
        dst.indices.push(base + (indexed ? g.index.getX(i) : i-first));
    }
  });
  return [...buckets.values()].map(b=>{
    if(b.rooms)b.rooms.length=b.positions.length/3;
    return {
      ...b, rooms:b.rooms ? new Uint8Array(b.rooms) : null,
      positions:new Float32Array(b.positions), normals:new Float32Array(b.normals),
      colors:new Float32Array(b.colors), indices:b.positions.length/3>65535 ? new Uint32Array(b.indices) : new Uint16Array(b.indices),
    };
  });
}

export function unpack(packets,id) {
  const group = new THREE.Group();
  for (const b of packets) {
    const g = new THREE.BufferGeometry();
    g.setAttribute("position",new THREE.BufferAttribute(b.positions,3));
    if (b.normals.length) g.setAttribute("normal",new THREE.BufferAttribute(b.normals,3));
    g.setAttribute("color",new THREE.BufferAttribute(b.colors,3));
    if(b.rooms)g.setAttribute("room",new THREE.BufferAttribute(b.rooms,1,true));
    g.setIndex(new THREE.BufferAttribute(b.indices,1));
    const opts={side:b.side,vertexColors:true,toneMapped:b.toneMapped};
    const obj = b.kind==="line" ? new THREE.LineSegments(g,new THREE.LineBasicMaterial(opts)) :
      new THREE.Mesh(g,b.kind==="basic" ? new THREE.MeshBasicMaterial(opts) :
        new THREE.MeshStandardMaterial({...opts,roughness:b.roughness,metalness:b.metalness}));
    obj.userData.buildingId=id;
    group.add(obj);
  }
  return group;
}
