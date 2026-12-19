import {atlasPath} from "./atlas_path.js";
// A view-local correction. All projection math uses the same ENU and horizontal FOV as geometry.py.
export function heightEditor(commit) {
  const panel=document.createElement("dialog");
  panel.id="height-editor";
  panel.innerHTML=`
    <header><strong>Adjust building geometry</strong><span id="he-frame"></span>
      <button id="he-close" aria-label="Close editor">Close</button></header>
    <div class="he-body">
      <section>
        <div class="he-stage"><svg id="he-photo" aria-label="Street view with editable wall edges"></svg></div>
        <p>Drag the <b class="he-gold">gold height guide</b> or a <b class="he-cyan">blue base corner</b>. Drag a vertical edge to align yaw. White dashes show the original height. Dotted gold marks a minimum.</p>
      </section>
      <aside>
        <label>Building<select id="he-building"></select></label>
        <p id="he-auto"></p>
        <div id="he-fit" hidden>
          <strong id="he-confidence"></strong>
          <p id="he-measures"></p>
          <label>Geometry preview<select id="he-choice"></select></label>
          <small id="he-proof"></small>
        </div>
        <label>Height in metres<input type="number" step="0.01" min="2" max="300" id="he-height"></label>
        <input aria-label="Height slider" id="he-slider" type="range" min="2" max="100" step="0.05">
        <div class="he-buttons"><button id="he-minus">− 3 m</button><button id="he-plus">+ 3 m</button>
          <button id="he-original">Original geometry</button></div>
        <label>Known storeys · blank for automatic<input id="he-floors" type="number" min="1" max="100" id="he-floors"></label>
        <label>Apply to<select id="he-scope"><option value="view">Geometry · this photo</option>
          <option value="building">Geometry · all matching photos</option><option value="camera">Camera only · this photo</option></select></label>
        <label>Check geometry in<select id="he-compare"></select></label>
        <small id="he-impact"></small>
        <label id="he-lock-label"><input id="he-lock" type="checkbox"> Lock the previewed camera on apply</label>
        <details><summary>Camera offsets · this photo</summary>
          <p id="he-align"></p>
          <div class="he-offsets">${[["yaw","Yaw °",15],["pitch","Pitch °",15],["x","East m",10],["z","North m",10],["fov","Horizontal FOV °",10]].map(([key,title,max])=>
            `<label>${title}<input type="number" step=".001" min="-${max}" max="${max}" id="he-${key}"></label>`).join("")}</div>
          <button id="he-pose">Use capture pose</button>
        </details>
        <strong>Footprint · north up</strong>
        <svg id="he-plan" viewBox="0 0 300 180" aria-label="Editable footprint polygon"></svg>
        <small>Drag corners, or drag inside to move the building.</small>
        <div class="he-buttons" id="he-scale">
          <button data-axis="width" data-dir="-1">Width −</button><button data-axis="width" data-dir="1">Width +</button>
          <button data-axis="depth" data-dir="-1">Depth −</button><button data-axis="depth" data-dir="1">Depth +</button>
          <button data-axis="angle" data-dir="1">↶ 1°</button><button data-axis="angle" data-dir="-1">↷ 1°</button>
        </div>
        <div class="he-buttons"><button id="he-smaller">− 5% size</button><button id="he-larger">+ 5% size</button>
          <button id="he-undo">Undo</button></div>
        <p>Camera locks always apply to the current photo only. Recalculates nearby occlusion. Original OSM data stays intact.</p>
        <div id="he-warning" role="status"></div>
        <button id="he-save">Apply &amp; recompute</button>
        <button id="he-reset">Remove override &amp; use automatic</button>
      </aside>
    </div>`;
  document.body.append(panel);
  const el=id=>panel.querySelector("#he-"+id);
  const photo=el("photo"),plan=el("plan"),ns="http://www.w3.org/2000/svg";
  let scene,frame,job,building,osm,height,points,origin,scale,cam,project,ground,heightAt;
  let undo=[],drag=null,working=false;
  const mean=pts=>[0,1].map(k=>pts.reduce((sum,p)=>sum+p[k],0)/pts.length);
  const clamp=h=>Math.max(2,Math.min(300,Math.round(h*10)/10));
  const coords=(svg,e)=>{
    const p=new DOMPoint(e.clientX,e.clientY).matrixTransform(svg.getScreenCTM().inverse());
    return [p.x,p.y];
  };
  function camera(c) {
    const yaw=c.yaw*Math.PI/180,pitch=c.pitch*Math.PI/180;
    const sy=Math.sin(yaw),cy=Math.cos(yaw),sp=Math.sin(pitch),cp=Math.cos(pitch);
    const f=c.width/2/Math.tan(c.fov*Math.PI/360);
    const local=([x,z])=>[(x-c.x)*cy-(z-c.z)*sy,(x-c.x)*sy+(z-c.z)*cy];
    project=(p,h)=>{
      const [x,z]=local(p),y=h-c.y,d=z*cp+y*sp;
      return d>.3 ? [c.width/2+f*x/d,c.height/2-f*(y*cp-z*sp)/d] : null;
    };
    heightAt=(p,v)=>{
      const t=(c.height/2-v)/f;
      return c.y+local(p)[1]*(sp+t*cp)/(cp-t*sp);
    };
    ground=([u,v])=>{
      const t=(c.height/2-v)/f;
      if(sp+t*cp>=-.01)return null;
      const d=-c.y/(sp+t*cp),x=(u-c.width/2)/f*d,z=(cp-t*sp)*d;
      return [c.x+x*cy+z*sy,c.z-x*sy+z*cy];
    };
  }
  function svgItem(parent,name,attrs,interaction) {
    const item=document.createElementNS(ns,name);
    for(const [k,v] of Object.entries(attrs))item.setAttribute(k,v);
    if(interaction) {
      item.style.cursor=interaction.type==="roof"?"ns-resize":interaction.type==="turn"?"ew-resize":"grab";
      item.onpointerdown=e=>{
        if(working || drag)return;
        e.preventDefault();
        const svg=item.ownerSVGElement;
        svg.setPointerCapture(e.pointerId);
        drag={...interaction,svg,start:coords(svg,e),height,points,yaw:+el("yaw").value};
        remember();
      };
    }
    parent.append(item);
    return item;
  }
  function line(a,b,color,interaction,dashed=false) {
    if(!a || !b)return;
    const coords={x1:a[0],y1:a[1],x2:b[0],y2:b[1]};
    svgItem(photo,"line",{...coords,stroke:color,"stroke-width":dashed?2:3,
      "stroke-dasharray":dashed==="minimum"?"3 4":dashed?"8 6":"none","pointer-events":"none"});
    if(interaction)svgItem(photo,"line",{...coords,stroke:"transparent","stroke-width":24},interaction);
  }
  const inPlan=([x,z])=>[150+(x-origin[0])*scale,90-(z-origin[1])*scale];
  function render(editing=false) {
    const minimum=osm===scene.target?scene.estimate.minimum:null;
    const sky=points.map(p=>project(p,height)), base=points.map(p=>project(p,0));
    photo.querySelectorAll("line,circle").forEach(n=>n.remove());
    plan.replaceChildren();
    const active=[];
    for(let i=0;i<points.length;i++){
      const j=(i+1)%points.length,a=points[i],b=points[j];
      if((b[1]-a[1])*(cam.x-a[0])-(b[0]-a[0])*(cam.z-a[1])<=0)continue;
      active.push(i);
      line(project(building.base[i],building.original),project(building.base[j],building.original),"#fff",null,true);
      line(base[i],base[j],"#57ddff");
      const turn=Number(el("compare").value)===frame?{type:"turn"}:null;
      line(base[i],sky[i],"#57ddff",turn);line(base[j],sky[j],"#57ddff",turn);
      line(sky[i],sky[j],"#ffc946",{type:"roof",at:mean([a,b])},minimum===height?"minimum":false);
    }
    for(const i of new Set(active.flatMap(i=>[i,(i+1)%points.length]))) {
      for(const [coords,type,color] of [[base[i],"base","#43cef9"],[sky[i],"roof","#ffbf30"]]){
        if(coords)svgItem(photo,"circle",{cx:coords[0],cy:coords[1],r:9,fill:color,stroke:"#122b36","stroke-width":2},
          {type,index:i,at:points[i]});
      }
    }
    svgItem(plan,"polygon",{points:building.base.map(inPlan).join(" "),fill:"none",stroke:"#92a5ac","stroke-dasharray":"5 4"});
    svgItem(plan,"polygon",{points:points.map(inPlan).join(" "),fill:"#b7e7ec88",stroke:"#16788c","stroke-width":2},{type:"move"});
    points.forEach((p,index)=>{
      const [cx,cy]=inPlan(p);
      svgItem(plan,"circle",{cx,cy,r:5,fill:"#1988a5",stroke:"#fff"},{type:"corner",index});
    });
    if(!editing)el("height").value=Number(height.toFixed(2));
    el("slider").max=Math.max(100,Math.ceil(height/10)*10);
    el("slider").value=height;
    el("undo").disabled=!undo.length;
    const cropped=!sky.some(p=>p && p[1]>=0 && p[1]<=cam.height && p[0]>=0 && p[0]<=cam.width);
    el("warning").textContent=minimum&&height<minimum?"Below the visible minimum for the fitted camera. Check the overlay before applying.":
      cropped?"Roof corners outside view. Use the slider or another camera.":"";
  }
  function remember(){
    undo.push({points,height,pose:offsets(),lock:el("lock").checked,choice:el("choice").value});
    if(undo.length>60)undo.shift();
  }
  let comparison=0;
  const keys=["yaw","pitch","x","z","fov"];
  const offsets=()=>Object.fromEntries(keys.map(k=>[k,Number(el(k).value)]));
  function setCamera(c,idx){
    cam=c;camera(cam);
    photo.setAttribute("viewBox","0 0 "+cam.width+" "+cam.height);
    photo.querySelector("image").setAttribute("href",atlasPath+"image/"+job+"/"+idx+"/source");
    photo.querySelector("image").setAttribute("width",cam.width);
    photo.querySelector("image").setAttribute("height",cam.height);
    render();
  }
  function preview(){
    comparison++;
    el("compare").value=frame;
    const c={...(scene.original_camera||scene.camera)};
    for(const k of keys)c[k]+=offsets()[k];
    setCamera(c,frame);
  }
  for(const k of keys)el(k).oninput=()=>{
    if(!el(k).checkValidity())return;
    el("lock").checked=true;preview();
  };
  el("pose").onclick=()=>{for(const k of keys)el(k).value=0;el("lock").checked=true;preview();};
  el("lock").onchange=()=>{
    if(!el("lock").checked){
      for(const k of keys)el(k).value=scene.camera_locked?0:scene.camera[k]-(scene.original_camera||scene.camera)[k];
      preview();
    }
  };
  el("compare").onchange=async()=>{
    const serial=++comparison,idx=Number(el("compare").value);
    if(idx===frame)return preview();
    el("warning").textContent="Loading comparison…";
    try{
      const response=await fetch(atlasPath+"scene/"+job+"/"+idx);
      if(!response.ok)throw Error("Comparison unavailable");
      const data=await response.json();
      if(serial===comparison)setCamera(data.camera,idx);
    }catch(e){if(serial===comparison)el("warning").textContent=e.message;}
  };
  el("scope").onchange=()=>{
    const all=el("scope").value==="building";
    el("impact").textContent=all?"Replaces geometry overrides in "+(1+building.views.length)+" matching photos in this run. Other camera locks stay intact.":
      el("scope").value==="camera"?"Keeps geometry overrides. Unlock to run automatic calibration.":"Only frame #"+frame+" changes.";
  };
  const offsetsFor=c=>{
    for(const k of keys)el(k).value=+(c[k]-(scene.original_camera||scene.camera)[k]).toFixed(3);
  };
  function describeFit(candidate){
    const s=scene.solution;
    if(!s||osm!==scene.target)return;
    const ev=candidate?.evidence||s.evidence;
    const level=candidate===s.seed?"Before joint fit":candidate&&candidate!==s.alternatives[0]?"Unverified alternative":s.confidence+" evidence";
    el("confidence").textContent=s.trials?s.trials+" trials · "+level:"Manual review";
    el("measures").textContent=s.reason+(s.depth_visible===false?" · Rear depth unverified":"");
    const lines=[];
    if(ev) {
      if(ev.pitch)lines.push("Storey spacing ~"+ev.pitch+" m");
      if(ev.spacing)lines.push("Bay spacing ~"+ev.spacing+" m");
      if(ev.ground)lines.push("Ground break ~"+ev.ground+" m");
      lines.push("Vertical alignment "+ev.vertical+" ↑");
    }
    if(candidate?.changes)lines.push(candidate.edges+" supported edges",candidate.changes.join(", "));
    if(s.before!=null)lines.push("Saved score "+(candidate?.score??s.before)+" ↑ higher is better");
    el("proof").textContent=lines.join(" · ");
  }
  el("choice").onchange=()=>{
    const s=scene.solution,choice=el("choice").value;
    const option=choice==="active"?null:choice==="seed"?s.seed:s.alternatives[Number(choice)];
    remember();
    points=option?.footprint||building.footprint;
    height=option?.height??building.height;
    offsetsFor(option?.camera||scene.camera);
    el("lock").checked=!!option||!!scene.camera_locked||scene.alignment?.reason==="Joint geometry alignment";
    describeFit(option||(s.accepted?s.alternatives[0]:null));
    preview();
  };
  function choose() {
    osm=el("building").value;
    building=scene.buildings[osm];
    height=building.height;
    points=building.footprint;
    origin=mean(building.base);
    scale=Math.min(...building.base.flatMap(([x,z])=>[118/Math.max(1,Math.abs(x-origin[0])),66/Math.max(1,Math.abs(z-origin[1]))]));
    undo=[];
    el("floors").value=building.storeys||"";
    el("compare").replaceChildren(new Option("Current #"+frame,frame),...(building.views||[]).map(i=>new Option("Preview #"+i+" · "+building.heights[i].toFixed(1)+" m",i)));
    el("scope").options[1].disabled=!building.views?.length;
    el("scope").value="view";el("scope").onchange();
    offsetsFor(scene.camera);
    el("lock").checked=!!scene.camera_locked||scene.alignment?.reason==="Joint geometry alignment";
    const s=scene.solution;
    el("fit").hidden=!s||osm!==scene.target;
    if(!el("fit").hidden){
      el("choice").replaceChildren(new Option("Current geometry","active"),
        ...(s.seed?[new Option("Before joint fit · "+s.before+" ↑","seed")]:[]),
        ...s.alternatives.map((a,i)=>new Option((i===0&&s.accepted?"Applied":"Trial "+(i+1))+" · "+a.score+" ↑ · "+a.changes.join(", "),i)));
      el("choice").parentNode.hidden=!s.alternatives.length;
      describeFit(s.accepted?s.alternatives[0]:null);
    }
    preview();
    el("reset").hidden=!building.manual&&!scene.camera_locked;
    const est=scene.estimate;
    el("auto").textContent="Original "+building.original.toFixed(1)+" m ("+building.source+"). "+
      (building.manual?"Manual override. ":osm===scene.target?
      (est.kind==="minimum"?"Visible minimum "+est.minimum+" m. Full height unknown.":est.reason+(est.metres?" · "+est.metres+" m":""))+
      (est.votes?" "+est.votes+"/"+est.sampled+" traces.":"")+
      (est.conflict?" "+est.conflict+".":""):"Neighbouring building.");
    render();
  }
  for(const svg of [photo,plan]){
    svg.onpointermove=e=>{
      if(!drag || drag.svg!==svg)return;
      const pos=coords(svg,e),dx=(pos[0]-drag.start[0])/scale,dz=(drag.start[1]-pos[1])/scale;
      const i=drag.index;
      if(drag.type==="turn"){
        const f=cam.width/2/Math.tan(cam.fov*Math.PI/360);
        const angle=x=>Math.atan((x-cam.width/2)/f)*180/Math.PI;
        el("yaw").value=Math.max(-15,Math.min(15,drag.yaw+angle(drag.start[0])-angle(pos[0]))).toFixed(1);
        el("lock").checked=true;
        preview();return;
      } else if(drag.type==="roof"){
        const start=project(drag.at,drag.height);
        if(start)height=clamp(heightAt(drag.at,start[1]+pos[1]-drag.start[1]));
      } else if(drag.type==="base"){
        const pt=ground(pos);
        if(pt && Math.hypot(pt[0]-building.base[i][0],pt[1]-building.base[i][1])<=30)
          points=drag.points.map((p,j)=>j===i?pt:p);
      } else {
        points=drag.points.map(([x,z],j)=>drag.type==="move"||j===i?[x+dx,z+dz]:[x,z]);
      }
      render();
    };
    svg.onlostpointercapture=()=>{drag=null;};
    svg.onpointerup=svg.onpointercancel=()=>{drag=null;};
  }
  el("building").onchange=choose;
  for(const button of el("scale").querySelectorAll("button"))button.onclick=()=>{
    remember();
    const axis=button.dataset.axis,dir=+button.dataset.dir;
    const k=scene.target===osm?(scene.solution?.face??0):0;
    const a=points[k],b=points[(k+1)%points.length],center=mean(points);
    const theta=Math.atan2(b[1]-a[1],b[0]-a[0])+(axis==="depth"?Math.PI/2:0);
    const co=Math.cos(theta),si=Math.sin(theta),rot=dir*Math.PI/180;
    points=points.map(([x,z])=>{
      const u=x-center[0],v=z-center[1];
      if(axis==="angle")return [center[0]+u*Math.cos(rot)-v*Math.sin(rot),center[1]+u*Math.sin(rot)+v*Math.cos(rot)];
      const delta=.02*dir*(u*co+v*si);
      return [x+delta*co,z+delta*si];
    });
    render();
  };
  el("slider").onpointerdown=remember;
  el("slider").oninput=()=>{height=clamp(+el("slider").value);render();};
  el("height").onfocus=remember;
  el("height").oninput=()=>{if(+el("height").value>=2){height=clamp(+el("height").value);render(true);}};
  el("height").onchange=()=>{height=clamp(+el("height").value);render();};
  for(const [id,n] of [["minus",-3],["plus",3]])el(id).onclick=()=>{remember();height=clamp(height+n);render();};
  for(const [id,factor] of [["smaller",.95],["larger",1.05]])el(id).onclick=()=>{
    remember();const [a,b]=mean(points);
    points=points.map(([x,z])=>[a+(x-a)*factor,b+(z-b)*factor]);render();
  };
  el("original").onclick=()=>{remember();points=building.base;height=building.original;render();};
  el("undo").onclick=()=>{
    if(!undo.length)return;
    const prev=undo.pop();
    ({points,height}=prev);
    el("choice").value=prev.choice;
    if(!el("fit").hidden){
      const s=scene.solution;
      describeFit(prev.choice==="seed"?s.seed:prev.choice==="active"?(s.accepted?s.alternatives[0]:null):s.alternatives[+prev.choice]);
    }
    if(keys.some(k=>+el(k).value!==prev.pose[k])||prev.lock!==el("lock").checked){
      for(const k of keys)el(k).value=prev.pose[k];
      el("lock").checked=prev.lock;preview();
    }else render();
  };
  el("close").onclick=()=>panel.close();
  async function save(reset) {
    if(working)return;
    working=true;
    el("warning").textContent="Submitting correction…";
    try {
      if(!reset && [...keys,"floors"].some(k=>!el(k).reportValidity()))return;
      await commit(job,{idx:frame,osm,reset,height,footprint:points,scope:el("scope").value,
        storeys:Number(el("floors").value)||null,pose:el("lock").checked?offsets():null,unlock:!el("lock").checked});
      panel.close();
    } catch(e) {el("warning").textContent=e.message;}
    finally {working=false;}
  }
  el("save").onclick=()=>save(false);
  el("reset").onclick=()=>save(true);
  return (run,idx,metadata,selected)=>{
    scene=metadata;frame=idx;job=run.id;cam=scene.camera;
    camera(cam);
    el("frame").textContent="Frame #"+frame;
    photo.replaceChildren();
    photo.setAttribute("viewBox","0 0 "+cam.width+" "+cam.height);
    svgItem(photo,"image",{width:cam.width,height:cam.height,href:atlasPath+"image/"+job+"/"+idx+"/source"});
    const available=Object.keys(scene.buildings).sort((a,b)=>Number(b===scene.target)-Number(a===scene.target)||a.localeCompare(b));
    el("building").replaceChildren(...available.map(id=>new Option(id+(id===scene.target?" · target":" · neighbour"),id)));
    el("building").value=available.includes(selected)?selected:available[0];
    el("lock").checked=!!scene.camera_locked;
    const a=scene.alignment;
    el("align").textContent=(a?.reason||"Legacy pose")+(a?.trial!=null&&a.reason!=="Joint geometry alignment"?" · Edge similarity ↑ higher is better · "+a.before.toFixed(2)+" → trial "+a.trial.toFixed(2):"");
    choose();
    panel.showModal();
  };
}
