import * as T from "three";
import {OrbitControls} from "../vendor/OrbitControls.js";
import {atlasPath} from "./atlas_path.js";
import {buildingMesh} from "./multiview.js";
import {surveyMesh} from "./survey_mesh.js";

export function surveyView(job,frame,openWall,archive=false){
  if(document.querySelector("#survey-city"))return;
  const dialog=document.createElement("dialog");
  dialog.id="survey-city";dialog.className="ax";
  dialog.innerHTML=`
    <header><strong>Survey 3D · #${job}</strong>
      <button data-k="all">Whole survey</button><button data-k="fits">Fitted area</button>
      <button data-k="prev" title="Previous fitted building">‹</button><button data-k="next">Next fit ›</button>
      <form><input placeholder="OSM ID or #photo" aria-label="OSM ID or photo"><button>Go</button></form>
      <label><input type="checkbox" checked data-k="context">OSM context</label>
      <label><input type="checkbox" checked data-k="details">3D fits</label>
      <button data-k="exit">Close ×</button>
    </header>
    <div class="city-solve"><strong>Multi-view</strong>
      <button data-k="solve">Build / resume</button>
      <select aria-label="Reconstruction layer" data-k="mode" disabled>
        <option value="saved">Saved single views</option><option value="multi">Combined buildings</option>
        <option value="evidence">Wall evidence</option>
        <option value="blind" disabled>Hide selected building’s photos</option>
      </select>
      <span data-k="progress">Checking checkpoints…</span>
      <small>Drafts only · learned wall patterns and building families · no edits overwritten</small>
    </div>
    <main><canvas></canvas><div class="city-key">Grey · OSM　Blue · observed　Teal · saved fit　Gold · selected<br>
      Drag to orbit · Right drag to pan · Wheel to zoom · Click a building to inspect</div>
      <aside hidden>
        <b data-k="id"></b><p data-k="summary"></p>
        <div data-k="walls"></div>
        <select data-k="views" aria-label="Wall and photograph"></select>
        <img alt="Source photograph"><p data-k="meta"></p>
        <div><button data-k="focus">Face wall</button> <button data-k="near">Nearby</button> <button data-k="open" class="ax-primary">Inspect in Atlas</button></div>
        <label><input type="checkbox" data-k="isolate">Isolate building</label>
        <label><input data-k="rays" type="checkbox" checked>Camera sight lines</label>
        <select data-k="hypothesis" hidden aria-label="Architectural hypothesis"></select>
        <button data-k="edit" hidden>Edit building draft</button>
        <details data-k="structure" hidden><summary>Structural evidence</summary><p data-k="audit"></p></details>
        <div data-k="palette" hidden><span></span><div style="display:flex;height:16px;gap:1px"></div></div>
        <details data-k="elements" hidden><summary>Photo checks</summary><div data-k="checks"></div></details>
        <p data-k="note"></p>
      </aside>
    </main>
    <footer><span data-k="count">Reading frozen survey and fit revisions…</span><span data-k="status"></span></footer>`;
  document.body.append(dialog);dialog.showModal();
  const el=k=>dialog.querySelector('[data-k="'+k+'"]'),canvas=dialog.querySelector("canvas");
  const side=dialog.querySelector("aside"),photo=dialog.querySelector("img");
  const base=atlasPath+"reviews/"+encodeURIComponent(job)+"/";
  if(archive){
    el("solve").hidden=true;
    el("open").textContent="Compare renders";
    el("mode").querySelector('[value="saved"]').textContent="Previous drafts";
    dialog.querySelector(".city-solve small").textContent="Read-only review · pick a building to compare";
  }
  const url=archive?base+"overview.json":atlasPath+"survey-3d/"+job,abort=new AbortController(),workers=[];
  const buildings=new Map(),fitted=[],layers=[],loaded=new Map(),pending=new Map(),failed=new Map();
  let selected,choice,closed=false,ready=false,desired=[],timer,raf,renderer;
  el("exit").onclick=()=>dialog.close();
  dialog.addEventListener("close",()=>{closed=true;abort.abort();workers.forEach(w=>w.terminate());dialog.remove();},{once:true});
  try{renderer=new T.WebGLRenderer({canvas,antialias:true,powerPreference:"high-performance"});}
  catch(err){el("status").textContent="WebGL unavailable · "+err.message;return;}
  renderer.setPixelRatio(Math.min(1.6,devicePixelRatio));
  const scene=new T.Scene(),camera=new T.PerspectiveCamera(43,1,.25,80000);
  const orbit=new OrbitControls(camera,canvas);
  orbit.maxPolarAngle=Math.PI*.493;orbit.minDistance=3;orbit.maxDistance=42000;
  orbit.screenSpacePanning=false;orbit.zoomToCursor=true;
  scene.background=new T.Color(0xe6edf1);
  scene.add(new T.HemisphereLight(0xffffff,0xdfebff,2.1));
  const sun=new T.DirectionalLight(0xfff7ee,1.8);sun.position.set(-5,9,10);scene.add(sun);
  const box=new T.Box3Helper(new T.Box3(),0xe88908),rays=new T.Group();
  scene.add(box,rays);box.visible=false;
  const materials=[0xabb9c2,0x6799ba,0x129783].map(color=>new T.MeshLambertMaterial({color,side:T.DoubleSide,flatShading:true}));
  function dispose(obj){
    obj.traverse(m=>{m.geometry?.dispose();if(Array.isArray(m.material))m.material.forEach(mat=>mat.dispose());else m.material?.dispose();if(m.isInstancedMesh)m.dispose();});
    obj.removeFromParent();
  }
  function draw(){
    if(!closed&&!raf)raf=requestAnimationFrame(()=>{raf=0;renderer.render(scene,camera);});
  }
  const frameLabels=new Map();
  const frameText=id=>frameLabels.get(id)||String(id);
  function refresh(){
    draw();clearTimeout(timer);timer=setTimeout(update,130);
  }
  function resize(){
    const w=canvas.clientWidth,h=canvas.clientHeight;
    if(!h||!w)return;
    renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();refresh();
  }
  const observer=new ResizeObserver(resize);observer.observe(canvas);
  dialog.addEventListener("close",()=>{
    observer.disconnect();clearTimeout(timer);cancelAnimationFrame(raf);orbit.dispose();dispose(scene);
    materials.forEach(m=>m.dispose());renderer.dispose();renderer.forceContextLoss();
  },{once:true});
  orbit.addEventListener("change",refresh);
  if(job==="novo-lisice"||job==="jane-sandanski"){
    import("./novo_lisice.js?v=district2").then(({district})=>{
      if(!closed)return district({city:job,dialog,scene,renderer,camera,orbit,sun,box,draw,resize,signal:abort.signal});
    }).catch(err=>{if(!closed)el("status").textContent="Load failed · "+err.message;});
    return;
  }
  function frameGroup(items){
    const bounds=new T.Box3();
    for(const b of items)bounds.union(b.bounds);
    if(bounds.isEmpty())return;
    bounds.getCenter(orbit.target);
    const size=bounds.getSize(new T.Vector3());
    const distance=Math.max(32,size.z*1.6,size.x*1.6/camera.aspect,size.y*2);
    camera.position.copy(orbit.target).addScaledVector(new T.Vector3(.08,.89,.45),distance);
    orbit.update();refresh();
  }
  function current(b){
    const mode=el("mode").value;
    if(mode==="blind"&&b.multi)return b===selected&&b.blind?b.blind:b.multi;
    if(b.multi&&mode!=="saved")return b[mode];
    if(archive)return b.previous;
    return b===selected&&choice?.priority?choice:b.views.find(v=>v.priority);
  }
  function edge(b,v){
    const ring=b.points;
    const i=v?.face>=0&&v.face<ring.length?v.face:0;
    const [x,z]=ring[i],[u,w]=ring[(i+1)%ring.length];
    return {mid:new T.Vector3((x+u)/2,b.height*.45,-(z+w)/2),dir:new T.Vector3(w-z,0,u-x).normalize()};
  }
  function focus(){
    if(!selected)return;
    const {mid,dir}=edge(selected,choice);
    const size=selected.bounds.getSize(new T.Vector3()).length();
    orbit.target.copy(mid);
    camera.position.copy(mid).addScaledVector(dir,Math.max(14,size*1.35)).add(new T.Vector3(0,size*.38,0));
    orbit.update();refresh();
  }
  function sight(){
    for(const child of [...rays.children])dispose(child);
    if(!selected||!el("rays").checked)return draw();
    for(const v of selected.views){
      const a=new T.Vector3(v.camera[0],v.camera[2],-v.camera[1]),end=edge(selected,v).mid;
      const color=v===choice?0xf08b09:0x2285ce;
      rays.add(new T.Line(new T.BufferGeometry().setFromPoints([a,end]),new T.LineBasicMaterial({color})));
      const marker=new T.Mesh(new T.SphereGeometry(v===choice ? .55 : .32,10,8),new T.MeshBasicMaterial({color}));
      marker.position.copy(a);marker.userData.view=v;rays.add(marker);
    }
    draw();
  }
  function bounds(){
    if(!selected)return;
    const mesh=loaded.get(selected);
    if(mesh)box.box.setFromObject(mesh);else box.box.copy(selected.bounds);
    box.visible=true;
    const height=box.box.max.y-box.box.min.y;
    el("id").textContent=selected.id+" · "+selected.height.toFixed(1)+" m OSM"+(mesh?" · "+height.toFixed(1)+" m model":"");
  }
  function inspect(b,v,move=true){
    if(!b)return;
    selected=b;choice=v||b.views[0];side.hidden=false;
    bounds();
    el("summary").textContent=new Set(b.views.map(v=>v.idx)).size+" photos · "+
      new Set(b.views.map(v=>v.face)).size+" walls · "+b.views.filter(v=>v.priority).length+(b.views.filter(v=>v.priority).length===1?" fit":" fits");
    const walls=new Map();
    for(const obs of b.views){
      if(!walls.has(obs.face))walls.set(obs.face,[]);
      walls.get(obs.face).push(obs);
    }
    el("walls").replaceChildren(...[...walls].sort(([a],[b])=>a-b).map(([face,group])=>{
      const button=document.createElement("button"),count=new Set(group.map(v=>v.idx)).size;
      button.textContent="Wall "+face+" · "+count+(count===1?" photo":" photos");
      button.title="Click again to cycle views of this wall";
      button.classList.toggle("ax-primary",face===choice?.face);
      button.onclick=()=>inspect(b,group[(group.indexOf(choice)+1)%group.length]);
      return button;
    }));
    el("views").replaceChildren(...b.views.map((v,i)=>new Option("Wall "+v.face+" · #"+(v.frameNumber??v.idx)+" · "+v.source,i)));
    if(choice)el("views").value=b.views.indexOf(choice);
    photo.hidden=el("views").hidden=el("open").disabled=el("rays").parentElement.hidden=!choice;
    if(archive){
      el("open").disabled=false;
      el("summary").textContent=new Set(b.views.map(v=>v.idx)).size+" photographs · "+walls.size+" observed walls";
    }
    if(choice)photo.src=archive?base+choice.idx+".jpg":atlasPath+"image/"+job+"/"+choice.idx+"/source";
    else photo.removeAttribute("src");
    el("meta").textContent=choice?choice.pixels.toLocaleString()+" wall pixels · gold ray marks this photo":"No wall observations in this run.";
    el("note").textContent="";
    if(move)focus();
    sight();update();
  }
  el("views").onchange=()=>inspect(selected,selected.views[+el("views").value]);
  el("rays").onchange=sight;el("focus").onclick=focus;
  el("near").onclick=()=>{
    if(!selected)return;
    el("isolate").checked=false;
    update();
    const neighbors=[...buildings.values()].filter(b=>b.center.distanceTo(selected.center)<105);
    frameGroup(neighbors);
  };
  el("open").onclick=()=>{
    if(archive&&selected){
      const panel=document.createElement("dialog");
      panel.style.cssText="background:#17262e;color:white;border:0;padding:12px;width:95vw";
      panel.innerHTML='<button autofocus style="color:#142b36;background:#e4edf0;padding:6px 12px">Close comparison ×</button><img style="display:block;width:100%;margin-top:8px" alt="Photo, hidden prediction, previous draft and combined model">';
      panel.querySelector("img").src=base+selected.id+".jpg";
      panel.querySelector("button").onclick=()=>panel.close();
      panel.onclose=()=>panel.remove();
      document.body.append(panel);panel.showModal();
    }else if(choice){dialog.close();openWall(choice);}
  };
  for(const k of ["fits","prev","next"])el(k).disabled=true;
  function overview(group){
    el("isolate").checked=false;
    frameGroup(group);update();
  }
  el("all").onclick=()=>overview(buildings.values());el("fits").onclick=()=>overview(fitted);
  function step(n){
    if(!fitted.length)return;
    const i=fitted.indexOf(selected);
    inspect(fitted[i<0?(n>0?0:fitted.length-1):(i+n+fitted.length)%fitted.length]);
  }
  el("prev").onclick=()=>step(-1);el("next").onclick=()=>step(1);
  dialog.querySelector("form").onsubmit=e=>{
    e.preventDefault();
    const id=e.target.querySelector("input").value.trim().replace(/^osm_/i,"");
    const b=buildings.get("osm_"+id);
    if(b)return inspect(b);
    const idx=Number(id.replace(/^#/,""));
    const qualified=id.match(/^([a-z])\s*#?\s*(\d+)$/i);
    let best;
    for(const item of buildings.values())for(const v of item.views)
      if((qualified?v.survey===qualified[1].toUpperCase()&&v.frameNumber===Number(qualified[2]):v.idx===idx)&&(!best||v.pixels>best.v.pixels))best={item,v};
    if(best)inspect(best.item,best.v);else el("status").textContent="No matching building or photograph in this run";
  };
  let press;
  canvas.addEventListener("pointerdown",e=>{press=[e.clientX,e.clientY];});
  canvas.addEventListener("pointerup",e=>{
    if(!press||e.button!==0||Math.hypot(e.clientX-press[0],e.clientY-press[1])>5)return;
    const ray=new T.Raycaster(),rect=canvas.getBoundingClientRect();
    ray.setFromCamera({x:2*(e.clientX-rect.left)/rect.width-1,y:1-2*(e.clientY-rect.top)/rect.height},camera);
    const marker=ray.intersectObjects(rays.children.filter(c=>c.isMesh))[0];
    if(marker&&selected)return inspect(selected,marker.object.userData.view,false);
    const hit=ray.intersectObjects([...layers,...loaded.values()].filter(m=>m.visible),true)[0];
    if(!hit)return;
    let m=hit.object;
    while(m.parent&&m.parent!==scene)m=m.parent;
    const id=m.userData.id||m.userData.ranges?.find(([,a,b])=>hit.faceIndex*3>=a&&hit.faceIndex*3<b)?.[0];
    inspect(buildings.get(id),null,false);
  });
  function proxy(b,visible){
    const attr=b.mesh.geometry.index;
    if(visible)attr.array.set(b.original,b.start);
    else attr.array.fill(0,b.start,b.start+b.original.length);
    attr.needsUpdate=true;
  }
  function update(){
    if(!ready||closed)return;
    for(const m of layers)m.visible=m.material===materials[2]||el("context").checked;
    desired=el("details").checked?fitted.filter(b=>archive||b===selected||
      (camera.position.distanceTo(orbit.target)<850&&b.center.distanceTo(orbit.target)<390))
      .sort((a,b)=>a===selected?-1:b===selected?1:a.center.distanceToSquared(orbit.target)-b.center.distanceToSquared(orbit.target))
      .slice(0,archive?fitted.length:32):[];
    for(const [b,m] of loaded)if(!desired.includes(b)||m.userData.view!==current(b)){
      dispose(m);loaded.delete(b);proxy(b,true);
    }
    visibility();bounds();pump();draw();
  }
  function visibility(){
    const isolate=el("isolate").checked&&loaded.has(selected);
    for(const mesh of layers)mesh.visible=!isolate&&(mesh.material===materials[2]||el("context").checked);
    for(const [b,mesh] of loaded)mesh.visible=!isolate||b===selected;
  }
  el("isolate").onchange=update;
  async function get(path){
    const res=await fetch(path,{signal:abort.signal,cache:"no-store"});
    if(!res.ok)throw Error((await res.json().catch(()=>({}))).detail||res.statusText);
    return res.json();
  }
  el("hypothesis").onchange=()=>{
    if(!selected)return;
    const v=current(selected);
    if(!v?.levels)return;
    const mode=v.blind?"blind":v.source==="Evidence"?"evidence":"multi";
    selected[mode]={...v,alternative:+el("hypothesis").value};
    update();
  };
  function pump(){
    if(closed)return;
    const v=selected&&current(selected);
    el("edit").hidden=archive||!loaded.get(selected)?.userData.model||live||!!v?.blind||!!v?.alternative;
    el("hypothesis").hidden=true;
    el("structure").hidden=true;
    el("palette").hidden=true;
    el("elements").hidden=true;
    if(v?.osm&&v?.levels&&el("details").checked){
      const model=loaded.get(selected)?.userData.model;
      const wall=model?.faces[choice?.face];
      if((model?.elementReview||model?.overhead)&&!v.alternative&&!model.manual){
        const items=Object.entries(model.elementReview?.items||{});
        const checks=items.filter(([id,r])=>id.startsWith(choice?.face+"/")&&r.views.includes(choice?.idx)).map(([,r])=>r);
        el("elements").hidden=false;
        const rows=["window","balcony","entry","material"].map(kind=>{
          const group=checks.filter(r=>r.kind===kind);
          return group.length?kind+" · "+group.length+" checked · "+(group.reduce((sum,r)=>sum+r.support,0)/group.length).toFixed(2):"";
        }).filter(Boolean);
        const split=wall?.partitionReview;
        if(split)rows.push(split.compared+" spans · "+split.previous+" → "+wall.program.length+" bays · "+(split.gain?"repartitioned":"existing layout"));
        const stacks=(wall?.program||[]).map((cell,i)=>({i, ...cell.assembly})).filter(c=>c.tested);
        if(stacks.length){
          rows.push(stacks.length+" verticals · "+stacks.reduce((n,c)=>n+c.tested,0)+" assemblies compared");
          for(const s of stacks.filter(c=>c.choice!=="current")){
            rows.push("Bay "+(s.i+1)+" · "+s.choice+" · alignment gain ↑ higher is better +"+s.gain.toFixed(3)+" · photos "+s.photos.map(frameText).join(", "));
          }
        }
        const roof=model.splitRoof;
        if(roof)rows.push("Wall "+roof.face+" · two roof slopes · photos "+roof.views.map(frameText).join(", "));
        if(checks.length)rows.push("Alignment ↑ higher is better. Scores use all supporting cameras before correction.");
        else rows.push("No usable element checks for this view.");
        if(model.edgeCorrection)rows.push("Wall "+model.edgeCorrection.face+" · parapet adjustment "+model.edgeCorrection.delta.toFixed(2)+" m");
        if(model.connected){
          const c=model.connected;
          const description={light:"lighting estimate",ridge:"observed ridges, estimated pitch",neighbor:"neighbor estimate",prior:"prior",eave:"eave adjustment"};
          rows.push(c.source==="deck"?"Connected deck · existing roof features retained":
            "Connected roof · "+c.parts+" footprint section(s) · "+c.pitch.toFixed(1)+"° · "+(description[c.source]||"inferred"));
          if(c.tiers?.length>1)rows.push(c.tiers.length+" supporting elevations · metres "+c.tiers.map(y=>y.toFixed(1)).join(", "));
          if(c.equipment.length)rows.push(c.equipment.length+" inferred rooftop enclosures");
        }
        if(model.overhead){
          rows.push(model.overhead.registered?"Satellite roof aligned · offset "+model.overhead.shift.map(x=>x.toFixed(1)).join(", ")+" m E/N":"Satellite alignment uncertain · reference only");
          if(!model.connected&&model.roofBreaks?.length)rows.push("Pitch estimated from lighting · "+model.roofBreaks.map(r=>r.pitch.toFixed(1)+"°").join(", "));
        }
        el("checks").replaceChildren(...rows.map(text=>{const p=document.createElement("p");p.textContent=text;return p;}));
        if(archive&&model.hasTopReview){
          const link=document.createElement("a");
          link.href=base+"top-"+selected.id+".jpg";
          link.target="_blank";link.rel="noopener";link.textContent="Compare satellite and roof from above";
          el("checks").append(link);
        }
      }
      const cells=wall?.program||(model?.front===choice?.face?model?.sections:null);
      if(cells?.some(c=>c.paint)){
        const palette=el("palette");
        palette.hidden=false;
        const measured=!v.blind&&!model.inferred&&wall?.views?.length;
        palette.firstChild.textContent=measured?"Measured paint by section":"Borrowed paint by section";
        palette.lastChild.replaceChildren(...cells.map((c,i)=>{
          const swatch=document.createElement("span");
          swatch.style.flex=String(c.width||c.fraction||1);
          swatch.style.background=c.paint||"repeating-linear-gradient(45deg,#ccd2d5 0 2px,white 2px 4px)";
          swatch.title="Section "+(i+1)+" · "+(c.paint||"No paint evidence")+
            (c.apron?" · parapet "+c.apron:"")+(c.upper?" · upper "+c.upper:"");
          return swatch;
        }));
      }
      const options=model?.hierarchy?.hypotheses;
      const active=options?.[v.alternative||0];
      if(active&&!archive){
        const selector=el("hypothesis");
        el("structure").hidden=false;
        const stacks=active.wings.flatMap(w=>w.stacks);
        const slabs=stacks.filter(s=>s.role==="balcony").flatMap(s=>Object.values(model.sections[s.section].slabs||{}));
        const countKind=kind=>(active.joints||[]).filter(j=>j.kind===kind).length;
        const measured=model.sections[0];
        const planes=stacks.map(s=>s.offset);
        el("audit").textContent=(model.inferred?"Inferred from neighboring buildings. No direct measurements. ":
          "Wall "+model.front+" · "+(measured.tracks?.length||0)+" candidate uprights · "+
          "repeating groups "+(measured.repeats?.length||0)+". Balcony estimates · "+
          ["open","enclosed","unknown"].map(k=>slabs.filter(s=>s.state===k).length+" "+k).join(", ")+". ")+
          "Modeled depth range "+(Math.max(...planes)-Math.min(...planes)).toFixed(1)+" m. "+
          countKind("step")+" steps · "+countKind("ridge")+" ridges · "+countKind("valley")+" valleys. "+
          "Roof junctions and rear geometry are hypotheses.";
        selector.hidden=false;
        if(selector.view!==v){
          selector.view=v;
          selector.replaceChildren(...options.map((p,i)=>new Option(
            "#"+(i+1)+" · "+p.wings.length+" wings · error "+p.error.toFixed(3)+" ↓",i)));
          selector.value=v.alternative||0;
        }
      }
      el("note").textContent=failed.get(v)||(!model?"Loading shared building…":
        (v.blind?"HIDDEN TEST · "+(model.sources?.length?"Predicted from "+model.sources.join(", "):"Assumed layout")+". Selected photos used only for review. ":
        el("mode").value==="blind"?"No holdout for this building. Showing combined draft. ":
        model.support==="prior"?"Assumed layout only. No usable rhythm or matching donor. ":
        model.support==="borrowed"?"Borrowed wall patterns. No direct rhythm. ":
        model.support==="partial"?"Partial fit. Measured rhythms with estimated relief and roof. ":
        model.inferred?"INFERRED · No reliable long-wall view. Nearby apartment pattern only. ":
        model.family==="apartment-slab"?"Apartment draft · measured rhythm, assumed details. ":"")+
        (active?model.hierarchy.tested+" wing options · lower error is better. "+
          active.wings.map(w=>w.mass+" / "+w.roof).join(", ")+". ":"")+
        (model.buildingType?"Learned group "+model.buildingType+(model.inferred?" (local)":"")+" · "+model.sections.length+" sections · ":"")+
        model.grid.levels+" levels · "+model.grid.pitch.toFixed(2)+" m pitch · "+model.train.length+" wall observations. "+
        (archive&&model.faces.some(f=>f.survey&&f.donor)?"Borrowed walls · "+model.faces.flatMap((f,i)=>f.survey&&f.donor?[i+" from "+f.donor+" / "+f.survey]:[]).join(", ")+". ":"")+
        (wall?.survey?"Pattern from "+wall.survey+" / "+wall.prototype[0]+" · "+wall.program.length+" sections · "+wall.winner+" · error "+wall.errors[wall.winner].toFixed(2)+" ↓ lower is better. ":"")+
        (wall?"Wall "+choice.face+" · "+(wall.manual?"manually edited":wall.source)+(!v.blind&&wall.donor?" from "+wall.donor:"")+
          (wall.views.length?" · photos "+wall.views.map(frameText).join(", "):"")+". ":"")+
        (v.source==="Evidence"?"Wall source · green corroborated, blue single, orange neighbor, purple opposite, grey assumed. ":"")+
        (model.neighbors.length?"Similar nearby · "+model.neighbors.map(n=>n.osm+" ("+n.metres+" m)").join(", "):""));
    }else if(selected)el("note").textContent=failed.get(v)||(!v?"OSM shell only":!el("details").checked?"Showing OSM shell":
      (loaded.has(selected)?"Showing ":"Loading ")+v.source+" · wall "+v.face+" · #"+v.idx+" · one fit per building, no fusion");
    el("status").textContent=loaded.size+"/"+desired.length+" nearby fits loaded"+(failed.size?" · "+failed.size+" failed":"");
    for(const b of desired){
      if(pending.size>=3)break;
      const v=current(b);
      if(!v||loaded.has(b)||pending.has(b)||failed.has(v))continue;
      pending.set(b,v);
      get(archive?base+(v.blind?"hidden-":v.previous?"previous-":"")+b.id+".json":v.levels?multiURL+"/"+b.id+"?blind="+!!v.blind+"&alternative="+(v.alternative||0):url+"/"+v.idx+"/"+v.label).then(data=>{
        if(closed||!desired.includes(b)||current(b)!==v)return;
        if((v.levels?data.osm:data.geometry.wall.osm)!==b.id)throw Error("Survey changed. Reopen the viewer.");
        const m=v.levels?buildingMesh(data,el("mode").value):surveyMesh(data);
        m.userData={id:b.id,view:v,model:v.levels?data:null};scene.add(m);loaded.set(b,m);proxy(b,false);visibility();if(selected===b)bounds();draw();
      }).catch(e=>{if(!closed)failed.set(v,"OSM fallback · "+e.message);})
        .finally(()=>{pending.delete(b);pump();});
    }
  }
  el("context").onchange=el("details").onchange=update;
  const multiURL=archive?base+"models.json":atlasPath+"multi/"+job;
  let polling,live=false;
  async function multiStatus(action=false){
    clearTimeout(polling);
    try{
      if(action){
        el("solve").disabled=true;
        const response=await fetch(multiURL+(live?"?pause=true":""),{method:"POST",
          headers:{"x-atlas":"local"},signal:abort.signal});
        if(!response.ok)throw Error("Could not start building reconstruction");
      }
      const {models,status,version}=await get(multiURL);
      live=status.state==="running";
      const count=Object.keys(models).length;
      el("solve").textContent=live?"Pause after step":"Build / resume";
      el("progress").textContent=live?status.stage+" · "+status.done+"/"+status.total+" · "+(status.device||""):
        status.state==="failed"?status.stage:status.state==="complete"?count+" building drafts":
        status.state==="idle"?"No multi-view pass":status.state;
      el("mode").disabled=!count;
      el("mode").querySelector('[value="blind"]').disabled=!Object.values(models).some(m=>m.blindDonor);
      if(ready){
        for(const b of buildings.values()){
          if(!models[b.id]||b.multi?.version===version||!b.mesh)continue;
          b.multi={osm:b.id,version,source:"Multi-view",...models[b.id]};
          if(archive)b.previous={...b.multi,previous:true,source:"Previous draft"};
          b.evidence={...b.multi,source:"Evidence"};
          b.blind=b.multi.blindDonor?{...b.multi,blind:true,source:"Hidden test"}:null;
          if(!fitted.includes(b)){
            const [,a,end]=b.mesh.userData.ranges.find(r=>r[0]===b.id);
            b.start=a;b.original=b.mesh.geometry.index.array.slice(a,end);
            fitted.push(b);
          }
        }
        for(const k of ["fits","prev","next"])el(k).disabled=!fitted.length;
        el("count").textContent=archive?count+" building drafts · read-only snapshot":el("count").dataset.saved+" · "+count+" building drafts";
        if(!el("mode").dataset.initial&&count){
          el("mode").value="multi";el("mode").dataset.initial="1";
        }
        update();
      }
      if(live||!ready)polling=setTimeout(()=>multiStatus(),1000);
    }catch(error){if(!closed)el("progress").textContent=error.message;}
    finally{el("solve").disabled=false;}
  }
  function editDraft(){
    const model=loaded.get(selected)?.userData.model;
    if(!model)return;
    const modal=document.createElement("dialog");
    modal.className="ax city-edit";
    const runs=model.family==="wall-runs";
    const slab=model.family==="apartment-slab";
    const choices=slab?model.sides.filter((_,i)=>i%2===0):model.faces.map((_,i)=>i);
    const face=choices.includes(choice?.face)?choice.face:choices[0];
    modal.innerHTML=`<form><strong>Edit ${selected.id}</strong>
      <p>Changes apply to this draft only. A new revision will be built.</p>
      <label>Levels<input name="levels" required type="number" min="${runs?1:4}" max="100"></label>
      <label>Floor pitch (m)<input name="pitch" required type="number" min="2" max="4.5" step=".001"></label>
      <label>Wall<select name="face">${choices.map(i=>'<option value="'+i+'">'+i+' · '+model.faces[i].source+'</option>').join("")}</select></label>
      <label>${runs?"Window width":"Wing span"} (% of ${runs?"bay":slab?"module":"wall"})<input name="span" required type="number" min="42" max="84" step=".1"></label>
      <label>${runs?"Balcony side thickness factor (%)":"Central strip (% of span)"}<input name="core" required type="number" min="9" max="40" step=".1"></label>
      <label>${runs?"Balcony projection":"Loggia depth"} (m)<input name="recess" required type="number" min=".6" max="2.4" step=".01"></label>
      <label>${runs?"Brick wall":"Brick core"}<input name="brick" type="checkbox"></label>
      <p class="result"></p>
      <button class="ax-primary">Apply &amp; rebuild</button>
      <button type="button" class="reset">Reset building</button>
      <button type="button" class="cancel">Cancel</button></form>`;
    dialog.append(modal);
    modal.onclose=()=>modal.remove();
    const form=modal.querySelector("form"),f=form.elements;
    f.levels.value=model.grid.levels;f.pitch.value=model.grid.pitch;
    f.face.value=face;
    f.face.onchange=()=>{
      const v=model.faces[+f.face.value];
      f.span.value=Math.max(42,Math.min(84,v.span*100)).toFixed(1);
      f.core.value=(100*v.core).toFixed(1);
      f.recess.value=v.recess??1.7;f.brick.checked=v.brick;
    };
    f.face.onchange();modal.showModal();
    modal.querySelector(".cancel").onclick=()=>modal.close();
    async function save(reset){
      const body={version:selected.multi.version,reset,face:+f.face.value,levels:+f.levels.value,
        pitch:+f.pitch.value,span:f.span.value/100,core:f.core.value/100,recess:+f.recess.value,brick:f.brick.checked};
      try{
        const res=await fetch(multiURL+"/"+selected.id,{method:"POST",
          headers:{"x-atlas":"local","Content-Type":"application/json"},body:JSON.stringify(body)});
        if(!res.ok)throw Error(JSON.stringify((await res.json()).detail));
        modal.close();multiStatus();
      }catch(err){modal.querySelector(".result").textContent=err.message;}
    }
    form.onsubmit=e=>{e.preventDefault();save(false);};
    modal.querySelector(".reset").onclick=()=>save(true);
  }
  el("edit").onclick=editDraft;
  el("mode").onchange=update;
  el("solve").onclick=()=>multiStatus(true);
  dialog.addEventListener("close",()=>clearTimeout(polling),{once:true});
  multiStatus();
  get(url).then(({buildings:rows,fits})=>{
    if(closed)return;
    const batches=new Map();
    for(const [id,height,points] of rows){
      const bounds=new T.Box3();
      for(const [x,z] of points)bounds.expandByPoint(new T.Vector3(x,0,-z));
      bounds.max.y=height;
      buildings.set(id,{id,height,points,bounds,center:bounds.getCenter(new T.Vector3()),views:[]});
    }
    for(const v of fits){
      buildings.get(v.osm)?.views.push(v);
      if(v.survey&&v.frameNumber!=null)frameLabels.set(v.idx,v.survey+" #"+v.frameNumber);
    }
    if(frameLabels.size)dialog.querySelector("form input").placeholder="OSM ID, A #259 or B #17";
    for(const b of buildings.values()){
      b.kind=b.views[0]?.priority?2:b.views.length?1:0;
      const key=[Math.floor(b.center.x/720),Math.floor(b.center.z/720),b.kind].join(",");
      if(!batches.has(key))batches.set(key,[]);
      batches.get(key).push([b.id,b.height,b.points]);
    }
    resize();frameGroup(buildings.values());
    const queue=[...batches.values()];let done=0;
    for(let i=0;i<Math.min(4,navigator.hardwareConcurrency||2,queue.length);i++){
      const worker=new Worker(new URL("./survey_worker.js",import.meta.url),{type:"module"});
      workers.push(worker);
      worker.onerror=e=>{el("status").textContent="Geometry worker failed · "+e.message;};
      worker.onmessage=({data:{idx,pos,ranges}})=>{
        if(closed)return;
        if(ranges.length){
          const geo=new T.BufferGeometry();
          geo.setAttribute("position",new T.BufferAttribute(pos,3));geo.setIndex(new T.BufferAttribute(idx,1));
          const mesh=new T.Mesh(geo,materials[buildings.get(ranges[0][0]).kind]);
          mesh.userData.ranges=ranges;scene.add(mesh);layers.push(mesh);
          for(const [id,start,end] of ranges){
            const b=buildings.get(id);b.mesh=mesh;
            if(b.kind===2){b.start=start;b.original=idx.slice(start,end);fitted.push(b);}
          }
        }
        draw();done++;el("count").textContent="Building survey tiles · "+done+"/"+batches.size;
        if(queue.length)worker.postMessage(queue.pop());else worker.terminate();
        if(done===batches.size){
          ready=true;fitted.sort((a,b)=>a.id.localeCompare(b.id));
          const count=layers.reduce((n,m)=>n+m.userData.ranges.length,0);
          el("count").textContent=el("count").dataset.saved=count.toLocaleString()+" OSM buildings · "+fitted.length+" with saved fits · "+fits.filter(v=>v.priority).length+" saved fits"+(rows.length-count?" · "+(rows.length-count)+" invalid outlines":"");
          for(const k of ["fits","prev","next"])el(k).disabled=!fitted.length;
          const near=fits.find(v=>v.idx===frame&&buildings.has(v.osm));
          if(near&&!selected)inspect(buildings.get(near.osm),near,false);
          multiStatus();
          update();
        }
      };
      worker.postMessage(queue.pop());
    }
  }).catch(err=>{if(!closed)el("count").textContent="Survey unavailable · "+err.message;});
}
