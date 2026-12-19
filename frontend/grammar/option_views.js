import * as THREE from "three";

export const optionLabels={
  access:"Road access", register:"Front rhythm", roof:"Roof", finish:"Roof metal",
  construction:"Façade construction", rear:"Rear wall", side:"Side wall",
  kit:"Façade assembly", profile:"Assembly section", joinery:"Window frames",
  treatment:"Building alterations", motif:"Photo study",
};

export function bakedOptions(lib){
  return {
    access:["",...lib.routes],register:["",...Object.keys(lib.registers)],
    roof:["",...Object.keys(lib.crowns),...Object.keys(lib.shapes.roofs).slice(0,8).map(id=>id.slice(5))],finish:Object.keys(lib.metals),
    construction:["",...Object.keys(lib.sectionsOfWork)],
    rear:["",...Object.keys(lib.shapes.strips).slice(0,8)],side:["",...Object.keys(lib.shapes.strips).slice(0,8)],
    kit:["",...lib.kits.slice(0,8)],motif:["",...Object.keys(lib.motifs)],profile:lib.profiles,
    joinery:Object.keys(lib.finishes),treatment:Object.keys(lib.treatments),
  };
}

export function optionQuery(kind,id,design){
  const q=design || new URLSearchParams({type:"blue_metal_crown_tower",seed:1,levels:5});
  if(!design && kind==="motif")q.set("type","detached_family_house");
  q.set(kind,id);
  q.set("amenity","off");
  q.set("street_detail","0");
  if(kind==="access"){
    if(!design)q.set("pattern","garden_plots_enclave");
    q.set("single_access","true");
    q.set("simplified","true");
    q.set("green","0");
    return q;
  }
  // Inspect a single building even when the editor contains an entire district.
  for(const name of ["district","pattern","zones","plot_types","single_access","around","secondary","parking_ratio"])
    q.delete(name);
  q.set("simplified","false");
  if(kind==="profile" && !q.get("kit"))q.set("kit","fins_shade");
  if(kind==="finish" && !q.get("roof"))q.set("roof","novo_lisice_wrap");
  if(kind==="joinery" && !+q.get("detail"))q.set("detail","2");
  if(kind==="treatment" && !+q.get("changes"))q.set("changes","2");
  return q;
}

// Orthographic views keep comparable scale and frame the surface being changed.
export function optionCamera(stage,buildings,kind,query,aspect=1){
  const road=kind==="access", roof=kind==="roof" || kind==="finish";
  const bounds=new THREE.Box3().setFromObject(stage.viewer.buildingsRoot,true);
  if(road && stage.site)bounds.expandByObject(stage.site,true);
  const target=bounds.getCenter(new THREE.Vector3());
  const size=bounds.getSize(new THREE.Vector3());
  const face=buildings.flatMap(b=>b.facades).reduce((a,b)=>a.length>=b.length?a:b);
  const study=kind==="motif" && query.get("motif") && query.has("study_face") ? buildings[0].facades.find(f=>f.index===+query.get("study_face")) || face : face;
  const front=kind==="motif" ? Math.atan2(study.normal[0],study.normal[1]) : query.has("front_angle")?Math.PI-THREE.MathUtils.degToRad(+query.get("front_angle")):
    Math.atan2(face.normal[0],face.normal[1]);
  const yaw=road?Math.PI:front+(kind==="rear"?Math.PI:kind==="side"?Math.PI/2:0)+(roof ? .53 : .19);
  const pitch=road?1.49:roof ? .82 : .13;
  const dir=new THREE.Vector3(Math.sin(yaw)*Math.cos(pitch),Math.sin(pitch),-Math.cos(yaw)*Math.cos(pitch));
  const camera=new THREE.OrthographicCamera(-1,1,1,-1,.1,10000);
  if(roof){
    const visible=Math.min(size.y,Math.max(size.x,size.z)*.46);
    target.y=bounds.max.y-visible/2;
    bounds.min.y=bounds.max.y-visible;
  }
  camera.position.copy(target).addScaledVector(dir,4000);
  camera.lookAt(target);
  camera.updateMatrixWorld();
  const box=bounds.applyMatrix4(camera.matrixWorldInverse);
  const span=Math.max((box.max.x-box.min.x)/aspect,box.max.y-box.min.y)*.53;
  camera.left=-span*aspect;
  camera.right=span*aspect;
  camera.bottom=-span;
  camera.top=span;
  camera.updateProjectionMatrix();
  return camera;
}
