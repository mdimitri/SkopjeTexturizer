import {atlasPath} from "./atlas_path.js";
import {WebGLRenderer} from "three";
import {fitScene,metric} from "./fit_scene.js";

export function grammarStudio(request,job,idx,label,learned=null){
  const dialog=document.createElement("dialog");
  dialog.id="grammar-studio";
  dialog.innerHTML=`
    <header><strong>Grammar studio</strong><span id="gr-location">Run ${job} · Frame ${idx} · Wall ${label}</span>
      <button id="gr-one">Discover wall</button><button id="gr-frame">All walls in photo</button><button id="gr-batch">All survey walls</button>
      <button id="gr-pause" disabled>Pause after wall</button><button id="gr-close">Close</button></header>
    <progress id="gr-progress" max="1"></progress><p id="gr-task" role="status"></p>
    <details id="gr-report"><summary id="gr-totals">Run breakdown</summary>
      <div id="gr-reasons"></div>
      <div class="gr-tools"><label>Skipped walls <select id="gr-missed"></select></label>
        <button id="gr-jump">Inspect in Atlas</button></div>
    </details>
    <div class="gr-tools"><label>Discoveries <select id="gr-list"></select></label>
      <button id="gr-reuse">Try another design here</button><select id="gr-donor"></select>
      <span id="gr-evidence"></span></div>
    <div class="gr-main">
      <section>
        <div class="gr-tools"><strong>Photo and synthesis</strong>
          <select id="gr-view">${["Photo","Orbit","Front","Left","Right","Top"].map(v=>"<option>"+v+"</option>").join("")}</select>
          <button id="gr-focus">Inspect selection</button>
          <label><input id="gr-wire" type="checkbox"> Wire</label>
          <label>Photo overlay <input id="gr-blend" type="range" min="0" max="100" value="0"></label>
        </div>
        <div class="gr-pics"><img id="gr-photo" alt="Source"><div id="gr-stage"><canvas id="gr-model"></canvas><img id="gr-overlay" alt=""></div></div>
        <div class="gr-tools"><span id="gr-error"></span><span id="gr-counts"></span></div>
        <div id="gr-strip"></div>
        <p id="gr-caption">Select a wall to discover shared rules. Batch checks every usable wall, including neighbors. Pinned walls go first. Exclusions are respected.</p>
      </section>
      <aside><div id="gr-levels"></div>
        <div id="gr-origin" role="status"></div>
        <details id="gr-key"><summary>How to read the evidence</summary>
          <p>Learned means fitted to image features or repetition. A single view cannot verify the result.</p>
          <p>Estimate uses image cues and geometric assumptions. Mixed means the saved fit can also use a spacing fallback. Default is a preset. Survey comes from the projected building or its correction.</p>
          <p>Copied values come from another discovery. Edited values differ from the original or the copied design. Inferred openings fill gaps without image support.</p>
        </details><div id="gr-panel"></div></aside>
    </div>
    <footer><span id="gr-status" role="status"></span><button id="gr-undo">Undo</button><button id="gr-reset">Restore discovery</button>
      <button id="gr-save">Save rules</button><button id="gr-publish">Publish reviewed family</button></footer>`;
  document.body.append(dialog);dialog.showModal();
  const el=k=>dialog.querySelector("#gr-"+k);
  const post=body=>({method:"POST",headers:{"X-Atlas":"local","Content-Type":"application/json"},body:JSON.stringify(body)});
  const status=s=>el("status").textContent=s;
  const path="grammar/"+job+"/"+idx+"/"+label;
  const levels=["Element","Assembly","Rhythm","Design","Family"];
  const view=el("view"),canvas=el("model");
  const renderer=new WebGLRenderer({canvas,alpha:true,antialias:true,powerPreference:"high-performance"});
  let entries=[],current,data,graph,scene,measure,output,active=0,serial=0,preview=0,pollTimer,editTimer,dirty=false,dead=false,saving=false;
  let element,assembly,rhythm,station=0,picked=0,history=[],shape,revision;
  const clone=structuredClone;
  const options=(select,values,selected)=>{select.replaceChildren(...values.map(([id,text])=>new Option(text,id)));if(selected!=null)select.value=String(selected);};
  const warn=e=>status(e.message);
  const setSource=(frame)=>{
    const source=atlasPath+"image/"+job+"/"+frame+"/source";
    el("photo").src=el("overlay").src=source;
  };
  setSource(idx);
  async function poll(mode){
    clearTimeout(pollTimer);
    try{
      if(mode){
        el("task").textContent="Checking checkpoints…";
        const r=await request(path+"?mode="+mode,post({}));
        if(r.queued===0)status("No remaining eligible walls. Completed checkpoints retained.");
      }
      const result=await request(path);
      if(dead)return;
      const t=result.task,busy=["running","pausing"].includes(t.state);
      el("progress").max=t.total||1;el("progress").value=t.done||0;
      el("task").textContent=t.id?"Run "+t.job+" · "+t.state+" · "+t.done+" / "+t.total+" walls · "+t.skipped+" insufficient · "+t.failed+" errors · "+(t.device||"Starting GPU")+" · "+t.message:"Ready to discover rules";
      el("one").disabled=busy||!!result.wall;
      el("frame").disabled=el("batch").disabled=busy;el("pause").disabled=t.state!=="running";
      if(result.wall?.note&&!current)status(result.wall.note);
      const [list,report]=await Promise.all([request("discoveries/"+job),request("discovery-report/"+job)]);
      entries=list;
      const missed=report.filter(r=>!r.family);
      el("totals").textContent="Run "+job+" · "+report.length+" checked · "+list.length+" discoveries · "+
        new Set(list.map(r=>r.family)).size+" proposed families · "+missed.length+" skipped · View breakdown";
      el("reasons").replaceChildren();
      for(const [reason,items] of Object.entries(Object.groupBy(missed,r=>r.note))){
        const line=document.createElement("p");line.textContent=items.length+" · "+reason;el("reasons").append(line);
      }
      const line=document.createElement("p");
      line.textContent=["Below 12 m","12 to under 21 m","21 m and above"].map((name,k)=>{
        const walls=report.filter(r=>(r.height<12?0:r.height<21?1:2)===k);
        return name+" · "+walls.filter(r=>r.family).length+" / "+walls.length+" supported";
      }).join("     |     ");
      el("reasons").append(line);
      options(el("missed"),missed.map(r=>[r.idx+"/"+r.label,"#"+r.idx+" · Wall "+r.label+" · "+r.osm+" · "+r.note]),el("missed").value||null);
      el("jump").disabled=!missed.length||!!document.querySelector("#ax-discovery[open]");
      if(dead)return;
      const values=entries.map(r=>[r.id,"#"+r.idx+" · Wall "+r.label+" · "+r.osm+" · "+r.family.slice(0,6)+" ("+r.support+" buildings)"]);
      options(el("list"),[["","Select discovered wall"],...values],current?.id||"");
      const other=values.filter(([id])=>id!==current?.id);
      options(el("donor"),other,el("donor").value||null);
      el("donor").hidden=el("reuse").hidden=!other.length;
      if(!current&&result.wall?.family)await open(result.wall.id);
      if(busy)pollTimer=setTimeout(()=>poll(),1100);
    }catch(e){warn(e);if(!dead)pollTimer=setTimeout(()=>poll(),3000);}
  }
  for(const key of ["one","frame","batch","pause"])el(key).onclick=()=>poll(key==="one"?"wall":key);
  function ids(table){return Object.keys(table);}
  function choose(p){
    if(!p?.assembly||!Number.isInteger(+p.bay))return;
    assembly=p.assembly;rhythm=p.rhythm;station=+p.bay;
    element=p.element;
  }
  function selectDefaults(){
    element=ids(graph.elements)[0];assembly=ids(graph.assemblies)[0];rhythm=ids(graph.rhythms)[0];station=picked=0;
  }
  async function open(id){
    if(saving||!id)return;
    if(dirty&&!await save("save"))return;
    current=entries.find(r=>r.id===+id);
    const token=++serial;
    ++preview;clearTimeout(editTimer);
    graph=null;history=[];output=measure=null;
    status("Loading saved rules…");setSource(current.idx);
    el("location").textContent="Run "+job+" · Frame "+current.idx+" · Wall "+current.label;
    panel();
    const loaded=await request("discovery/"+id);
    if(dead||token!==serial)return;
    data=loaded;graph=clone(data.edit||data.graph);revision=data.revision;
    el("list").value=String(id);
    const donors=entries.filter(r=>r.id!==+id).sort((a,b)=>Number(b.family===data.family)-Number(a.family===data.family));
    el("donor").hidden=el("reuse").hidden=!donors.length;
    options(el("donor"),donors.map(r=>[r.id,"#"+r.idx+" · Wall "+r.label+" · "+r.osm+" · "+r.family.slice(0,6)]));
    el("evidence").textContent="Family "+data.family+" · "+current.support+" independent building(s)"+
      (data.similarity==null?" · prototype":" · Similarity ↑ higher is better · "+(data.similarity*100).toFixed(1)+"%");
    if(learned)el("evidence").textContent="Learned from "+learned.path.map(r=>"#"+r.idx+" ("+r.support+" buildings)").join(" · ");
    el("photo").style.aspectRatio=data.geometry.camera.width+"/"+data.geometry.camera.height;
    const mask=new Image();mask.src=atlasPath+"surface/"+job+"/"+current.idx+"/valid?label="+current.label;
    metric(el("photo"),mask,data.geometry.wall,canvas,document.createElement("canvas")).then(fn=>{
      if(!dead&&token===serial){measure=fn;draw();}
    }).catch(e=>{if(token===serial)el("error").textContent=e.message;});
    selectDefaults();shape=null;panel();await render();
    if(token===serial&&!dead&&output){
      const windows=data.scores?.windowEdges;
      const framing=data.scores?.framing;
      const checks=[];
      const describe=(n,name,suffix="")=>{
        if(n)checks.push(n+" "+name+(n===1?"":"s")+suffix);
      };
      describe(framing?.returns,"side return");
      describe(framing?.fins,"fin");
      describe(framing?.courses,"band");
      describe(framing?.wings,"projecting wing");
      describe(data.scores?.registration?.stacks,"camera-aligned stack");
      describe(data.scores?.glazing,"glazed window"," in place of balcony slabs");
      describe(data.scores?.restoredRows,"opening"," recovered between floors");
      if(windows?.accepted)describe(windows.count,"adjusted window opening");
      status(revision?"Restored rule revision "+revision:
        ["Original discovery",...checks,"Click geometry to inspect its rule"].join(" · "));
    }
  }
  el("list").onchange=()=>open(el("list").value).catch(warn);
  function select(i){
    const p=output?.parts[i];
    if(!p)return;
    picked=i;choose(p);
    if(!p.assembly||!Number.isInteger(+p.bay))active=3;
    panel();draw();
  }
  function draw(){
    if(!scene||!output)return;
    const ids=[];
    output.parts.forEach((p,i)=>{
      if([p.element===element||p.guard===element,p.assembly===assembly,p.rhythm===rhythm,p.bay===String(station),false][active])ids.push(i);
    });
    if(!ids.includes(picked)&&ids.length&&!output.parts[picked]?.completion)picked=ids[0];
    const aligned=view.value==="Photo";
    el("blend").disabled=!aligned;
    el("overlay").style.opacity=aligned?el("blend").value/100:0;
    el("error").textContent="Photo view measures camera error";
    if(aligned&&measure){
      scene.size(400);scene.build(output.parts.filter(p=>!p.completion));
      const s=measure();
      scene.size(Math.min(1280,output.geometry.camera.width));
      el("error").textContent="Camera error ↓ lower is better · "+s.loss.toFixed(2)+
        (s.depthError!=null?" · Depth error "+s.depthError.toFixed(1):"")+
        (s.skylineError!=null?" · Skyline error "+s.skylineError.toFixed(1):"");
    }
    scene.build(output.parts,ids,el("wire").checked);
    const inferred=output.parts.filter(p=>p.inferred).length;
    el("counts").textContent=ids.length+" linked · "+inferred+" inferred · "+output.skipped+" outside envelope";
    const source=graph.derivedFrom?"Copied design · "+(graph.donorFrame?"frame #"+graph.donorFrame:"another wall"):
      learned?"Cross-building · "+learned.outcome:"Learned from frame #"+current.idx;
    el("origin").textContent=source+" · "+graph.observed+" source openings"+
      (graph.localOnly?" · Local evidence only · excluded from automatic teaching":"");
    el("origin").dataset.copied=!!graph.derivedFrom;
    if(output.parts[picked]?.inferred)el("origin").textContent+=" · Inferred · "+(output.parts[picked].reason||"Rule completion");
  }
  async function render(){
    if(!graph||dead)return;
    const token=++preview;
    try{
      const value=await request("discovery/"+current.id,post({graph}));
      if(token!==preview||dead)return;
      output=value;
      const key=JSON.stringify([current.id,value.geometry.footprint,value.geometry.wall.face,value.geometry.wall.height]);
      if(shape!==key){
        shape=key;scene?.dispose();scene=fitScene(canvas,value.geometry,select,renderer);
        scene.pose(view.value);scene.size(Math.min(1280,value.geometry.camera.width));
        el("stage").style.aspectRatio=value.geometry.camera.width+"/"+value.geometry.camera.height;
      }
      draw();
      el("strip").replaceChildren();
      const seq=graph.design.sequence;
      graph.design.stations.forEach((s,j)=>{
        const word=seq.word,n=word.length;
        const k=seq.mirror&&Math.floor(j/n)%2?n-1-j%n:j%n;
        const code=seq.exceptions[j]||word[k];
        const btn=document.createElement("button");btn.textContent=code;
        btn.title="Bay "+(j+1)+" · "+s.count+" storeys";
        btn.onclick=()=>{active=3;station=j;const i=output.parts.findIndex(p=>p.bay===String(j));if(i>=0)select(i);else panel();};
        el("strip").append(btn);
      });
      el("caption").textContent=ids(graph.elements).length+" element profiles · "+
        ids(graph.assemblies).length+" assemblies · "+ids(graph.rhythms).length+" vertical rules · "+
        (learned?"Refit error ↓ lower is better · "+learned.before+" → "+learned.after:
          "Original raster error ↓ lower is better · "+data.scores.before+" → "+data.scores.error);
      if(dirty)status("Preview · unsaved rule changes");
    }catch(e){if(token===preview)warn(e);}
  }
  function change(fn,rebuild=false){
    if(!graph||saving)return;
    history.push(clone(graph));if(history.length>30)history.shift();
    fn();dirty=true;++preview;clearTimeout(editTimer);
    if(rebuild)panel();else updateEvidence();
    status("Updating linked geometry…");
    editTimer=setTimeout(render,100);
  }
  view.onchange=()=>{scene?.pose(view.value);draw();};
  el("blend").oninput=el("wire").onchange=draw;
  el("focus").onclick=()=>{if(output){view.value="Orbit";scene.inspectDepth(output.parts[picked]||output.parts[0]);draw();}};
  let evidence=[];
  function updateEvidence(){
    for(const {badge,path,source} of evidence){
      const copied=graph.derivedFrom&&path[0]!=="family";
      const read=g=>path.reduce((obj,k)=>obj?.[k],g);
      const base=copied?graph.donorRules:data.graph;
      const edited=base && JSON.stringify(read(graph))!==JSON.stringify(read(base));
      const kind=edited?"Edited":copied?"Copied":learned&&source==="Learned"?"Refit":source;
      badge.textContent=kind;badge.dataset.source=kind;
      badge.title=(copied?"Donor design · ":"")+"Original basis · "+source;
    }
  }
  function panel(){
    evidence=[];
    const target=el("panel");target.replaceChildren();
    const add=(name,node,path,source)=>{
      const label=document.createElement("label");label.append(name);
      if(path){
        const badge=document.createElement("small");
        label.append(badge);evidence.push({badge,path,source});
      }else label.className="gr-selector";
      label.append(node);target.append(label);return node;
    };
    const note=text=>{const p=document.createElement("p");p.textContent=text;target.append(p);};
    const field=(obj,key,title,type="number",step=.05)=>{
      const path=obj===graph.family?["family"]:obj===graph.design?["design"]:
        obj===graph.design.sequence?["design","sequence"]:obj===graph.design.stations[station]?["design","stations",station]:
        obj===graph.elements[element]?["elements",element]:obj===graph.assemblies[assembly]?["assemblies",assembly]:["rhythms",rhythm];
      const defaults=["thickness","recess","depthScale","stagger","complete"].includes(key) ||
        (key==="mirror"&&obj===graph.design);
      const estimate=["height","depth","angle","name"].includes(key)||obj.kind==="guard";
      const source=defaults?"Default":obj===graph.family&&key!=="name"?"Survey":
        key==="bars"?"Mixed":estimate?"Estimate":"Learned";
      const input=add(title,document.createElement("input"),[...path,key],source);
      input.type=type==="array"?"text":type;input.step=step;input.dataset.rule=key;
      if(type==="checkbox")input.checked=obj[key];else input.value=type==="array"?obj[key].join(" "):obj[key];
      input.onchange=()=>{
        let v=type==="checkbox"?input.checked:type==="number"?input.valueAsNumber:input.value;
        if(type==="number"&&!Number.isFinite(v))return;
        if(type==="array"){
          v=v.trim().split(/[ ,]+/).filter(Boolean);
          if(["bars","transoms"].includes(key))v=v.map(Number);
          else if(!v.length)return status("A rule needs at least one token");
        }
        change(()=>obj[key]=v);
      };
    };
    const selectRule=(title,keys,id,fn,path,source="Learned")=>{
      const node=add(title,document.createElement("select"),path,source);options(node,keys.map(k=>[k,k]),id);
      node.onchange=()=>{fn(node.value);panel();draw();};
    };
    const action=(title,fn)=>{const b=document.createElement("button");b.textContent=title;b.onclick=fn;target.append(b);};
    [...el("levels").children].forEach((b,i)=>b.setAttribute("aria-pressed",i===active));
    if(!graph)return;
    if(active===0){
      selectRule("Element",ids(graph.elements),element,k=>element=k);
      const e=graph.elements[element];
      note(e.kind==="frame"?"Frame divisions are fractions from the left or bottom. Add or remove values to invent a new profile.":"Guard profile · linked balconies update together.");
      if(e.kind==="frame"){
        field(e,"bars","Mullions","array");field(e,"transoms","Transoms","array");
      }else{
        selectRule("Guard",["panel","pickets","horizontal","bow"],e.style,k=>change(()=>e.style=k),["elements",element,"style"],"Estimate");
        field(e,"height","Height (m)");
      }
      field(e,"thickness","Thickness (m)","number",.005);field(e,"color","Finish","color");
      action("Duplicate profile",()=>change(()=>{const id="E"+(ids(graph.elements).length+1);graph.elements[id]=clone(e);element=id;},true));
    }else if(active===1){
      selectRule("Assembly",ids(graph.assemblies),assembly,k=>assembly=k);
      const a=graph.assemblies[assembly],kind=t=>ids(graph.elements).filter(k=>graph.elements[k].kind===t);
      note(a.kind+" · dimensions apply to every occurrence");
      selectRule("Frame",kind("frame"),a.frame,k=>change(()=>a.frame=k),["assemblies",assembly,"frame"]);
      if(a.guard)selectRule("Guard",kind("guard"),a.guard,k=>change(()=>a.guard=k),["assemblies",assembly,"guard"],"Estimate");
      for(const key of ["width","height","recess",...(a.guard?["depth","angle"]:[])])field(a,key,key+" "+(key==="angle"?"°":"(m)"));
      action("Duplicate assembly",()=>change(()=>{const id="A"+(ids(graph.assemblies).length+1);graph.assemblies[id]=clone(a);assembly=id;},true));
    }else if(active===2){
      selectRule("Vertical rule",ids(graph.rhythms),rhythm,k=>rhythm=k);
      const r=graph.rhythms[rhythm];
      note("Bottom to top. + and - tilt opposite ways, 0 is straight, ? is unknown. Try + + - - on a balcony.");
      field(r,"word","Cycle","array");field(r,"mirror","Reflect repeats","checkbox");
      note("Exceptions · "+JSON.stringify(r.exceptions));action("Clear exceptions",()=>change(()=>r.exceptions={},true));
      const topology=graph.design.topology;
      if(topology)note((graph.derivedFrom?"Donor":"Original")+" pattern · "+topology.word.join(" ")+(topology.mirror?" · reflected":"")+" (W window, B balcony)");
      note("Across the facade, each token pairs an assembly and vertical rule. Shorten the word to repeat it.");
      const seq=graph.design.sequence;
      field(seq,"word","Across","array");field(seq,"mirror","Mirror cycles","checkbox");
      action("Clear bay exceptions",()=>change(()=>seq.exceptions={},true));
    }else if(active===3){
      const d=graph.design;
      selectRule("Bay",d.stations.map((_,j)=>String(j+1)),station+1,k=>station=+k-1);
      const s=d.sequence,k=s.word.length;
      const slot=s.mirror&&Math.floor(station/k)%2?k-1-station%k:station%k;
      const pair=(s.exceptions[station]||s.word[slot]).split("/");
      function setBay(a,r){change(()=>s.exceptions[station]=a+"/"+r);}
      selectRule("Assembly",ids(graph.assemblies),pair[0],id=>setBay(id,pair[1]));
      selectRule("Rhythm",ids(graph.rhythms),pair[1],id=>setBay(pair[0],id));
      action("Use repeating rule",()=>change(()=>delete s.exceptions[station],true));
      field(d.stations[station],"x","Bay centre (m)");
      field(d,"origin","First centre (m)");field(d,"pitch","Storey pitch (m)");
      field(d,"rows","Rows","number",1);field(d,"stagger","Alternate offset (m)");
      field(d,"mirror","Mirror facade","checkbox");field(d,"complete","Infer missing floors","checkbox");
      field(d,"wallColor","Wall","color");
      const zones=d.relief?.strips||[];
      const section=zones.find(z=>d.stations[station].x>=z.x&&d.stations[station].x<z.x+z.w);
      if(section?.roof){
        const roof=add("Roof top (m)",document.createElement("input"),["design","relief","strips",zones.indexOf(section),"roof","top"],"Estimate");
        roof.type="number";roof.min=.1;roof.max=410;roof.step=.01;roof.value=section.roof.top.toFixed(2);
        roof.onchange=()=>{
          if(!roof.value||!roof.checkValidity())return;
          const i=zones.indexOf(section),top=section.roof.top;
          let l=i,r=i;
          while(l&&zones[l-1].roof?.top===top)l--;
          while(r+1<zones.length&&zones[r+1].roof?.top===top)r++;
          change(()=>{for(let k=l;k<=r;k++)zones[k].roof.top=roof.valueAsNumber;});
        };
      }
      note("Unknown positions stay empty unless inference is enabled. Roof caps and setbacks are estimated from this view.");
    }else{
      const f=graph.family;
      field(f,"name","Family name","text");field(f,"width","Front (m)");field(f,"height","Height (m)");field(f,"depthScale","Plan depth ×");
      const floors=add("Storeys",document.createElement("input"),["family","storeys"],"Estimate");
      floors.type="number";floors.min=1;floors.max=100;floors.value=f.storeys;
      floors.onchange=()=>{
        if(!floors.checkValidity()||!floors.value)return;
        change(()=>{
          const n=floors.valueAsNumber,ratio=n/f.storeys;
          f.height=Math.round(f.height*ratio*100)/100;
          graph.sourceHeight*=ratio;f.storeys=n;
          graph.design.rows=Math.max(1,Math.floor((graph.sourceHeight-graph.design.origin)/graph.design.pitch)+1);
          graph.design.complete=true;
        },true);
      };
      note(f.corners+" corners · Side and rear walls remain unknown. Scaling changes this prototype only. Edit the surveyed polygon in Atlas.");
    }
    updateEvidence();
  }

  levels.forEach((name,i)=>{
    const b=document.createElement("button");b.textContent=(i+1)+" "+name;
    b.onclick=()=>{active=i;panel();draw();};el("levels").append(b);
  });
  async function save(mode){
    if(!graph||saving)return false;
    saving=true;el("panel").inert=true;
    try{
      const answer=await request("discovery/"+current.id+"?mode="+mode,post({graph,revision}));
      revision=answer.revision;dirty=false;
      status((mode==="publish"?"Published to Atlas reviews":"Saved rules")+" · revision "+revision);
      return true;
    }catch(e){warn(e);return false;}
    finally{saving=false;el("panel").inert=false;}
  }
  el("save").onclick=()=>save("save");
  el("publish").onclick=()=>save("publish");
  el("undo").onclick=()=>{if(!saving&&history.length){graph=history.pop();dirty=true;selectDefaults();panel();render();}};
  el("reset").onclick=()=>change(()=>{graph=clone(data.graph);selectDefaults();},true);
  el("reuse").onclick=async()=>{
    if(!graph||!el("donor").value)return;
    const token=serial;
    try{
      const other=await request("discovery/"+el("donor").value);
      if(dead||token!==serial)return;
      change(()=>{
        const family=graph.family;graph=clone(other.edit||other.graph);graph.family=family;
        graph.donorFrame=entries.find(r=>r.id===Number(el("donor").value))?.idx;
        graph.donorRules=clone({elements:graph.elements,assemblies:graph.assemblies,rhythms:graph.rhythms,design:graph.design});
        graph.derivedFrom=other.scene;selectDefaults();
      },true);
    }catch(e){warn(e);}
  };
  el("jump").onclick=async()=>{
    const n=el("missed").value;
    if(!n)return;
    await el("close").onclick();
    if(!dead)return;
    const input=document.getElementById("ax-number");
    [input.value,input.dataset.wall]=n.split('/');input.setCustomValidity("");input.form.requestSubmit();
  };
  dialog.oncancel=e=>{e.preventDefault();el("close").click();};
  el("close").onclick=async()=>{
    if(saving)return;
    if(dirty&&!await save("save")&&!confirm("Save failed. Discard these changes?"))return;
    dead=true;clearTimeout(pollTimer);clearTimeout(editTimer);
    scene?.dispose();renderer.dispose();renderer.forceContextLoss();dialog.close();dialog.remove();
  };
  if(learned){
    for(const key of ["one","frame","batch","pause","progress","report"])el(key).hidden=true;
    el("task").textContent="Editing a separate "+learned.outcome+" copy · original measurements and automatic results stay unchanged.";
    entries=[{id:-learned.id,idx,label}];
    options(el("list"),[[-learned.id,"#"+idx+" · "+learned.osm+" · "+learned.outcome]]);
    open(-learned.id).catch(warn);
  }else poll();
}
