import * as T from "three";

export function save(blob,name){
  if(!blob) throw Error("Image is too large for this graphics adapter");
  const a=document.createElement("a");
  a.href=URL.createObjectURL(blob);
  a.download=name; a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),60000);
}

// Bake transforms and instance colours. PLY coordinates are metres, Y up.
export function ply(roots){
  const vertices=[],faces=[],point=new T.Vector3(),rgb=new T.Color(),tint=new T.Color(),world=new T.Matrix4();
  let nv=0,nf=0;
  for(const root of roots.filter(Boolean)){
    root.updateWorldMatrix(true,true);
    root.traverseVisible(mesh=>{
      if(!mesh.isMesh)return;
      const {attributes:{position,color},index}=mesh.geometry;
      const tris=Math.floor((index?.count??position.count)/3);
      const copies=mesh.isInstancedMesh?mesh.count:1;
      const v=new DataView(new ArrayBuffer(position.count*copies*15));
      const f=new DataView(new ArrayBuffer(tris*copies*13));
      let a=0,b=0;
      for(let j=0;j<copies;j++){
        world.copy(mesh.matrixWorld);
        tint.copy(mesh.material.color??new T.Color());
        if(mesh.isInstancedMesh){
          mesh.getMatrixAt(j,world); world.premultiply(mesh.matrixWorld);
          if(mesh.instanceColor){mesh.getColorAt(j,rgb);tint.multiply(rgb);}
        }
        for(let i=0;i<position.count;i++){
          point.fromBufferAttribute(position,i).applyMatrix4(world);
          v.setFloat32(a,point.x,true);v.setFloat32(a+4,point.y,true);v.setFloat32(a+8,point.z,true);
          if(color)rgb.fromBufferAttribute(color,i).multiply(tint);else rgb.copy(tint);
          const hex=rgb.getHex();
          v.setUint8(a+12,hex>>16);v.setUint8(a+13,hex>>8);v.setUint8(a+14,hex);a+=15;
        }
        for(let t=0;t<tris;t++){
          f.setUint8(b++,3);
          for(let k=3*t;k<3*t+3;k++){f.setUint32(b,nv+(index?index.getX(k):k),true);b+=4;}
        }
        nv+=position.count;nf+=tris;
      }
      vertices.push(v.buffer);faces.push(f.buffer);
    });
  }
  if(!nf)throw Error("No mesh selected");
  return new Blob([`ply
format binary_little_endian 1.0
element vertex ${nv}
property float x
property float y
property float z
property uchar red
property uchar green
property uchar blue
element face ${nf}
property list uchar int vertex_indices
end_header
`,...vertices,...faces],{type:"application/octet-stream"});
}

export function outputs(getStage){
  const $=s=>document.querySelector(s), boxes=new Map();
  let down, focusedId=null;
  const byId=new Map();
  const panel=document.createElement("details");
  panel.id="selection-metrics";
  panel.hidden=true;
  panel.setAttribute("aria-live","polite");
  panel.innerHTML=`<summary><span></span><button type="button" aria-label="Clear building selection">×</button></summary>
    <div class="selection-grid">
      <div>Gross floor area<strong></strong></div><div>Est. residents<strong></strong></div>
      <div>Parking provided<strong></strong></div><div>Parking unmet<strong></strong></div>
    </div><div class="selection-bar"><i></i></div><footer></footer>`;
  $("#host").append(panel);
  panel.querySelector("button").onclick=event=>{event.preventDefault();refresh([],null);};
  const format=new Intl.NumberFormat(undefined,{maximumFractionDigits:0});
  function setStats(stats){
    byId.clear();
    for(const entry of stats)for(const id of entry.ids)byId.set(id,entry);
    metrics();
  }
  function metrics(){
    const all=new Set(byId.values());
    const selected=new Set([...boxes.keys()].map(id=>byId.get(id)).filter(Boolean));
    const hasSelection=selected.size>0;
    const items=hasSelection?selected:all;
    const pointed=byId.get(focusedId);
    const focus=hasSelection?(selected.has(pointed)?pointed:[...selected].at(-1)):null;
    panel.hidden=!items.size;
    if(!items.size)return;
    const sum=(records,key)=>[...records].reduce((n,s)=>n+(s[key]||0),0);
    const requested=hasSelection?focus.requested:sum(items,"requested");
    const fit=hasSelection?focus.provided:sum(items,"provided");
    const area=hasSelection?focus.gross_m2:sum(items,"gross_m2");
    const residents=hasSelection?focus.residents:sum(items,"residents");
    const unmet=Math.max(0,requested-fit);
    if (hasSelection && panel.dataset.mode !== "selection") panel.open = true;
    panel.dataset.mode=hasSelection?"selection":"all";
    panel.querySelector("button").hidden=!hasSelection;
    panel.querySelector("summary span").textContent=hasSelection
      ?(selected.size>1?`Last clicked building · ${selected.size} selected`:"Selected building")
      :`Building stats · ${all.size}`;
    const values=[format.format(area)+" m²",format.format(residents),format.format(fit),requested?Math.round(100*unmet/requested)+"%":"—"];
    panel.querySelectorAll("strong").forEach((el,i)=>el.textContent=values[i]);
    panel.querySelector(".selection-bar").hidden=!requested;
    panel.querySelector("i").style.width=(requested?100*fit/requested:0)+"%";
    panel.querySelector("footer").textContent=!requested?"No residential parking demand":
      `${format.format(fit)} of ${format.format(requested)} spaces fitted · ${format.format(unmet)} unmet`;
    panel.title="Estimated gross area across storeys. Parking spaces are assigned once to nearby buildings with unmet demand. When multiple buildings are selected, the latest click determines the displayed building.";
  }
  const ready=()=>getStage()&&!getStage().pending&&$("#stop-preview").disabled;
  function refresh(ids=[],focusId){
    getStage()?.invalidate();
    for(const box of boxes.values()){box.removeFromParent();box.geometry.dispose();box.material.dispose();}
    boxes.clear();
    const viewer=getStage()?.viewer;
    const expanded=new Set();
    for(const id of ids)for(const part of byId.get(id)?.ids||[id])expanded.add(part);
    focusedId=focusId===undefined?[...expanded].reverse().find(id=>byId.has(id))??null:focusId;
    for(const id of expanded){
      const group=viewer?.buildingGroups.get(id);
      if(!group)continue;
      const box=new T.BoxHelper(group,0xff9836);
      boxes.set(id,box);viewer.scene.add(box);
    }
    metrics();
    $("#selectedMesh").disabled=!boxes.size;
    $("#selectedMesh").textContent="Selected PLY ("+boxes.size+")";
  }
  $("#host").addEventListener("pointerdown",e=>{down=e.button===0&&e.target.tagName==="CANVAS"?[e.clientX,e.clientY,e.shiftKey]:null;},true);
  $("#host").addEventListener("pointerup",e=>{
    const start=down;
    down=null;
    if(!ready()||!start||Math.hypot(e.clientX-start[0],e.clientY-start[1])>4)return;
    const viewer=getStage().viewer, r=viewer.renderer.domElement.getBoundingClientRect();
    const ray=new T.Raycaster();
    ray.setFromCamera({x:2*(e.clientX-r.left)/r.width-1,y:1-2*(e.clientY-r.top)/r.height},viewer.camera);
    let obj=ray.intersectObject(viewer.buildingsRoot,true).find(h=>h.object.isMesh)?.object;
    while(obj&&obj.parent!==viewer.buildingsRoot)obj=obj.parent;
    if(!obj)return refresh([],null);
    const ids=new Set(start[2]||e.shiftKey?boxes.keys():[]),id=obj.userData.buildingId,entry=byId.get(id);
    const remove=entry?.ids.some(part=>ids.has(part))??ids.has(id);
    for(const part of entry?.ids||[id])remove?ids.delete(part):ids.add(part);
    const nextFocus=remove?[...ids].reverse().find(part=>byId.get(part)!==entry)??null:id;
    refresh(ids,nextFocus);
  },true);
  for(const key of ["selectedMesh","sceneMesh","snapshot"]){
    $("#"+key).onclick=()=>{
      if(!ready())return $("#stats").textContent="Wait for drawing to finish or stop it first.";
      const stage=getStage(),{viewer:v}=stage,{renderer:r,camera,scene}=v;
      try{
        if(key!=="snapshot"){
          const roots=key==="sceneMesh"?[v.buildingsRoot,stage.site]:Array.from(boxes.keys(),id=>v.buildingGroups.get(id));
          save(ply(roots),key+".ply");return;
        }
        const size=r.getSize(new T.Vector2()),ratio=r.getPixelRatio(),scale=Number($("#resolution").value)/Math.max(size.x,size.y);
        const w=Math.round(size.x*scale),h=Math.round(size.y*scale);
        const gl=r.getContext();
        if(Math.max(w,h)>gl.getParameter(gl.MAX_RENDERBUFFER_SIZE))throw Error("Choose a smaller resolution");
        for(const box of boxes.values())box.visible=false;
        try{
          r.setPixelRatio(1);r.setSize(w,h,false);
          if(gl.drawingBufferWidth!==w||gl.drawingBufferHeight!==h)throw Error("Choose a smaller resolution");
          r.render(scene,camera);
          r.domElement.toBlob(blob=>{if(blob)save(blob,`skopje-${w}x${h}.png`);else $("#stats").textContent="Try a smaller image";});
        }finally{
          for(const box of boxes.values())box.visible=true;
          r.setPixelRatio(ratio);r.setSize(size.x,size.y,false);r.render(scene,camera);
        }
      }catch(e){$("#stats").textContent=e.message;}
    };
  }
  return {refresh,setStats,ids:()=>Array.from(boxes.keys())};
}
