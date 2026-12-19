import {atlasPath} from "./atlas_path.js";
import {WebGLRenderer} from "three";
import {fitScene} from "./fit_scene.js";
import {grammarStudio} from "./grammar_studio.js";

const levels=["Element","Assembly","Rhythm","Design","Family"];
const phases={discover:"Discover",freeze:"Group",refit:"Refit",merge:"Merge",verify:"Recheck",finished:"Complete"};
const running=t=>["running","pausing"].includes(t.state);
const byId=id=>document.getElementById(id);
const fmt=n=>n==null?"—":n.toFixed(2);
const place=o=>!o?"":[o.neighbourhood?(o.areaSource==="nearby label"?"≈ ":"")+o.neighbourhood:"",
  o.street||"",o.number||""].filter(Boolean).join(" ");
function ruleName(level,key){
  if(key.includes(" / "))return key.split(" / ").map(k=>ruleName(level,k)).join(" or ");
  const [kind,w,h,a]=key.split("-");
  if(level===0&&kind==="frame")return (w==="?"?"Unmeasured bars":w+" mullion"+(w==="1"?"":"s"))+
    " · "+h+" transom"+(h==="1"?"":"s")+" · position band "+a;
  if(level===0)return w+" guard";
  if(level===1)return kind+" · ≈ "+(+w/2)+" × "+(+h/2)+" m"+(a==="True"?" · angled":"");
  if(level===2&&kind==="pitch")return "Storey spacing ≈ "+(+w/2)+" m";
  if(level===2&&kind==="vertical")return "Slab angles "+key.slice(9).replace("True"," mirrored").replace("False","");
  if(level===2)return "Bay sequence "+key.replace("-mirror"," mirrored")+" · B balcony, W window";
  if(level===3)return "Storeys ≈ "+kind+" m · bay density band "+w+(h==="True"?" · glazed base":"");
  return key.replaceAll("-"," ");
}
const option=(select,text,id)=>select.add(new Option(text,id));
function node(parent,tag,text,onclick){
  const n=document.createElement(tag);n.textContent=text;parent.append(n);
  if(onclick)n.onclick=onclick;
  return n;
}
export function learningPanel(request,survey){
  const launch=byId("ax-learn"),badge=byId("ax-learning");
  let job,task={},dialog,timer,seq=0;
  async function poll(){
    clearTimeout(timer);
    const token=++seq;
    if(!job)return;
    try{
      const data=await request("learning/"+job);
      if(token!==seq)return;
      task=data;
      const total=data.phase==="merge"?data.stats.pairs:data.total;
      badge.textContent=!data.id?"":running(data)?phases[data.phase]+" "+data.done+"/"+(total||"…"):
        data.state==="complete"?data.stats.improved+" gains vs discovery · "+(data.stats.review||0)+" to review":"Learning "+data.state;
      badge.title=data.message||"";dialog?.update(data);
    }catch(e){if(token===seq){badge.textContent="Learning status offline · retrying";dialog?.error(e);}}
    finally{if(token===seq&&(dialog||running(task)||badge.textContent.includes("offline")))
      timer=setTimeout(poll,running(task)?950:4800);}
  }
  launch.onclick=()=>{
    if(!job||dialog)return;
    dialog=openPanel(request,survey(),()=>{dialog=null;poll();},poll);
    dialog.update(task);poll();
  };
  badge.onclick=()=>launch.click();
  return {sync(visible){
    const s=survey();
    launch.disabled=!s.id;
    if(!visible)return;
    if(s.id!==job){
      job=s.id;task={};badge.textContent="";poll();
    }else if(job&&!running(task)&&!dialog)poll();
  }};
}

function openPanel(request,survey,closed,refresh){
  const job=survey.id,frames=survey.info?.selected||survey.scope;
  const dialog=document.createElement("dialog");dialog.id="atlas-learning";
  dialog.innerHTML=`
    <header><strong>Learn &amp; refit</strong><span>Survey ${job} · ${frames} images</span>
      <span class="lr-spacer"></span><button id="lr-start" class="lr-primary">Start learning</button>
      <button id="lr-resume">Resume</button><button id="lr-pause">Pause after wall</button><button id="lr-close">Close</button></header>
    <div class="lr-flow"></div>
    <progress id="lr-bar" max="1" value="0"></progress>
    <div id="lr-status" role="status"></div><div id="lr-error" role="alert"></div>
    <main>
      <aside>
        <h3>Coverage</h3><div id="lr-coverage"></div>
        <h3>Five levels <small>select to browse</small></h3>
        <div id="lr-levels"></div>
        <div id="lr-holdout"></div>
        <div id="lr-compression"></div>
        <details><summary>How learning works</summary>
          <p>Discover the visible structure of each eligible wall. Group rules by level. Retrieve from at least two other buildings, excluding the same camera. Refit against the photo and reject steps that increase error on reserved pixels.</p>
          <p>Test similar rules together on a source from each variant. Keep the originals and recheck affected walls. Rare rules remain available to inspect. Only original observations teach the next pass.</p>
          <p>Closing the viewer leaves the worker running. Resume reuses saved walls. Start a new pass after changing pins or exclusions.</p>
        </details>
      </aside>
      <article>
        <nav><button data-tab="review">Wall review</button><button data-tab="rules">Learned library</button><button data-tab="audit">Merge checks</button><button data-tab="scope">Detector coverage</button></nav>
        <div id="lr-empty"></div>
        <section id="lr-scope" hidden>
          <p>Five levels organise a limited set of observations. Catalogue entries are modelling options. No individual catalogue style is identified automatically.</p>
          <div class="lr-tools"><input id="lr-category" type="search" placeholder="Find roof, loggia, panel…"><span id="lr-match"></span></div>
          <div id="lr-catalogue"></div>
        </section>
        <section id="lr-review">
          <div class="lr-tools">
            <select id="lr-filter" aria-label="Outcome"><option value="improved">Gain vs discovery</option><option value="review">Needs review</option><option value="provisional">Provisional</option><option value="retained">Original kept</option><option value="unsupported">Unsupported</option><option value="skipped">Skipped</option><option value="">All walls</option></select>
            <label><input id="lr-held" type="checkbox"> Held out</label>
            <button id="lr-prev" title="Previous wall">‹</button><select id="lr-wall" aria-label="Wall"></select><button id="lr-next" title="Next wall">›</button>
            <button id="lr-jump">Inspect in Atlas</button>
          </div>
          <div id="lr-content" hidden>
            <div class="lr-tools"><b id="lr-name"></b><span id="lr-place"></span><button id="lr-address">Edit origin</button></div>
            <form id="lr-form" hidden><label>Neighbourhood<input name="neighbourhood"></label><label>Street<input name="street"></label><label>No.<input name="number"></label><button>Save</button><button id="lr-restore" type="button">Restore OSM</button></form>
            <div class="lr-images">
              <figure><img id="lr-photo" alt="Original observation"><figcaption>Observed</figcaption></figure>
              <figure><canvas id="lr-model"></canvas><img id="lr-overlay" alt=""><figcaption id="lr-state"></figcaption></figure>
            </div>
            <div class="lr-tools">
              <button id="lr-before">Original</button><button id="lr-after">Refit</button>
              <select id="lr-pose" aria-label="3D camera"><option>Photo</option><option>Orbit</option><option>Front</option><option>Left</option><option>Right</option></select>
              <label>Overlay <input id="lr-blend" type="range" min="0" max="100" value="0"></label>
              <button id="lr-edit" class="lr-primary">Edit 3D rules</button>
            </div>
            <div id="lr-score"></div>
            <div id="lr-benchmark"></div>
            <div id="lr-steps"></div>
            <p id="lr-note"></p>
            <form id="lr-feedback">
              <select name="verdict" aria-label="Visual review"><option value="unreviewed">Unreviewed</option><option value="useful">Useful</option><option value="uncertain">Uncertain</option><option value="reject">Reject refit</option></select>
              <input name="note" maxlength="800" placeholder="What is wrong or missing?" aria-label="Review note">
              <label title="Prevents the raw observations from this wall from teaching other walls in a new pass"><input type="checkbox" name="blocked"> Exclude as source</label>
              <button>Save feedback</button>
            </form>
            <small id="lr-saved" role="status"></small>
          </div>
        </section>
        <section id="lr-rules" hidden>
          <div class="lr-tools"><select id="lr-tier" aria-label="Rule level"></select>
            <select id="lr-group"><option value="">All sources</option><option>Shared</option><option>Rare</option><option>Merged</option></select>
            <input id="lr-find" type="search" placeholder="Rule, area, street, OSM or frame"></div>
          <div id="lr-library"></div>
        </section>
        <section id="lr-audit" hidden>
          <p>Similarity ↑ higher is closer. Each proposed merge needs two successful image checks. Positive error change means worse. Δ shown for full / reserved pixels.</p>
          <div id="lr-audits"></div>
        </section>
      </article>
    </main>
    <footer><span id="lr-device"></span><span>≈ nearby place label · <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">© OpenStreetMap contributors</a></span></footer>`;
  document.body.append(dialog);dialog.showModal();
  const el=id=>dialog.querySelector("#lr-"+id);
  const error=e=>el("error").textContent=e.message||String(e);
  let rows=[],groups=[],audit=[],current,view,scene,renderer,tab="review",loaded="",serial=0,busy=false,dead=false;
  const go=(idx,label)=>{
    dialog.close();
    const input=byId("ax-number");input.value=idx;input.dataset.wall=label||"";input.setCustomValidity("");input.form.requestSubmit();
  };
  const button=(id,fn)=>el(id).onclick=fn;
  button("close",()=>dialog.close());
  dialog.onclose=()=>{dead=true;scene?.dispose();renderer?.dispose();renderer?.forceContextLoss();dialog.remove();closed();};
  for(const mode of ["start","resume","pause"])button(mode,async()=>{
    if(busy)return;
    busy=true;el(mode).disabled=true;el("error").textContent="";
    try{
      await request("learning/"+job+"?mode="+mode,{method:"POST",headers:{"X-Atlas":"local"},signal:AbortSignal.timeout(60000)});
      loaded="";
    }catch(e){error(e);}
    finally{busy=false;refresh();}
  });
  const tabs=[...dialog.querySelectorAll("nav button")];
  function selectTab(name){
    tab=name;
    if(name==="scope"&&!catalogue.length)request("learning-coverage").then(data=>{catalogue=data;scope();}).catch(error);
    el("empty").hidden=name==="scope"||!!loaded;
    for(const b of tabs){
      b.setAttribute("aria-pressed",b.dataset.tab===tab);
      el(b.dataset.tab).hidden=b.dataset.tab!==tab||(!loaded&&tab!=="scope");
    }
  }
  let catalogue=[];
  function scope(){
    const root=el("catalogue"),q=el("category").value.toLowerCase();
    root.replaceChildren();
    let count=0;
    for(const g of catalogue){
      const matches=g.categories.filter(name=>(g.name+" "+name).toLowerCase().includes(q));
      if(!matches.length)continue;
      count+=matches.length;
      const d=node(root,"details","");
      node(d,"summary",g.name+" · "+matches.length);
      node(d,"small",matches.join(" · "));
      const p=node(root,"p",g.scope||"No automatic detector");
      if(g.scope)p.style.color="var(--mark)";
    }
    el("match").textContent=count+" catalogue categories";
  }
  el("category").oninput=scope;
  tabs.forEach(b=>b.onclick=()=>selectTab(b.dataset.tab));
  levels.forEach((v,i)=>option(el("tier"),v,i));
  function library(){
    const root=el("library"),q=el("find").value.toLowerCase(),type=el("group").value;
    root.replaceChildren();
    const matches=groups.filter(g=>g.level===+el("tier").value&&
      (!type||(type==="Rare"?g.support===1:type==="Merged"?g.variants:g.support>1))&&
      (!q||(g.key+" "+ruleName(g.level,g.key)).toLowerCase().includes(q)||g.examples.some(r=>(r.idx+" "+r.osm+" "+place(r.origin)).toLowerCase().includes(q))));
    node(root,"p",matches.length+" patterns · expand to see independent source buildings. Rare examples are kept for review.");
    for(const g of matches){
      const d=node(root,"details","");
      node(d,"summary",ruleName(g.level,g.key)+"  ·  "+g.support+" building"+(g.support===1?" · rare":"s")+(g.variants?" · merged":"")+" · "+(g.transfers||0)+" improved training buildings");
      d.ontoggle=()=>{
        if(!d.open||d.children.length>1)return;
        for(const r of g.examples){
          const line=node(d,"div","");line.className="lr-source";
          node(line,"button","#"+r.idx,()=>go(r.idx,r.label));
          node(line,"span",r.osm+" · "+r.part+" · "+(place(r.origin)||"Address unavailable"));
          node(line,"button","Source in 3D",()=>grammarStudio(request,job,r.idx,r.label??rows.find(w=>w.idx===r.idx&&w.osm===r.osm)?.label));
        }
      };
    }
  }
  for(const id of ["tier","group","find"])el(id).oninput=library;
  function showAudit(){
    const root=el("audits");root.replaceChildren();
    if(!audit.length)node(root,"p","No comparable pairs in this pass.");
    for(const a of [...audit].sort((a,b)=>b.accepted-a.accepted)){
      const line=node(root,"div","");line.className="lr-audit";
      node(line,"b",a.accepted?"Merged":"Separate").dataset.pass=a.accepted;
      node(line,"span",levels[a.level]+" · "+a.keys.map(k=>ruleName(a.level,k)).join(" + ")+" · "+(a.similarity*100).toFixed(1)+"% similarity");
      node(line,"small",a.reason+" · "+a.support+" independent buildings");
      for(const p of a.probes||[])node(line,"button","#"+p.idx+" Δ "+fmt(p.delta)+" / "+fmt(p.validationDelta),()=>go(p.idx));
    }
  }
  function walls(id){
    const select=el("wall");select.replaceChildren();
    for(const w of rows){
      if(el("filter").value&&w.outcome!==el("filter").value||el("held").checked&&!w.holdout)continue;
      option(select,"#"+w.idx+" · Wall "+w.label+" · "+w.osm+(w.holdout?" · held out":""),w.refit);
    }
    if(id)select.value=String(id);
    if(select.selectedIndex<0&&select.options.length)select.selectedIndex=0;
    review().catch(error);
  }
  el("filter").onchange=el("held").onchange=()=>walls();
  el("wall").onchange=()=>review().catch(error);
  for(const [name,step] of [["prev",-1],["next",1]])button(name,()=>{
    el("wall").selectedIndex+=step;el("wall").onchange();
  });
  const pose=()=>{
    if(!scene)return;
    const value=el("pose").value;
    scene.pose(value);el("blend").disabled=value!=="Photo";
    el("overlay").style.opacity=value==="Photo"?el("blend").value/100:0;
  };
  el("pose").onchange=pose;el("blend").oninput=()=>el("overlay").style.opacity=el("blend").value/100;
  const draw=after=>{
    el("before").setAttribute("aria-pressed",!after);el("after").setAttribute("aria-pressed",after);
    el("state").textContent=after?"3D · "+current.outcome:current.baseline==="plain wall"?"Plain wall":view.before.length?"Original discovery":"No detailed model";
    scene.build(after?view.after:view.before);
  };
  button("before",()=>draw(false));button("after",()=>draw(true));
  button("jump",()=>go(current.idx,current.label));
  button("edit",()=>grammarStudio(request,job,current.idx,current.label,current.path.length?{...current,id:current.refit}:null));
  button("address",()=>{
    const f=el("form");f.hidden=!f.hidden;
    for(const k of ["street","number","neighbourhood"])f.elements[k].value=current.origin[k]||"";
  });
  async function saveOrigin(data){
    const wall=current;
    const origin=await request("origin/"+wall.osm,{method:"POST",headers:{"X-Atlas":"local","Content-Type":"application/json"},body:JSON.stringify(data)});
    for(const w of [...rows,...groups.flatMap(g=>g.examples)])if(w.osm===wall.osm)w.origin=origin;
    if(current===wall)walls(wall.refit);
    library();
  }
  el("form").onsubmit=e=>{e.preventDefault();saveOrigin(Object.fromEntries(new FormData(e.target))).catch(error);};
  button("restore",()=>saveOrigin({reset:true}).catch(error));
  el("feedback").onsubmit=async e=>{
    e.preventDefault();
    const wall=current,f=el("feedback");
    const body={verdict:f.elements.verdict.value,note:f.elements.note.value,blocked:f.elements.blocked.checked};
    try{
      f.inert=true;
      const saved=await request("learning-feedback/"+wall.refit,{method:"POST",headers:{"X-Atlas":"local","Content-Type":"application/json"},body:JSON.stringify(body)});
      Object.assign(wall,saved);
      if(current===wall)el("saved").textContent="Saved · rejected refits are hidden from new searches. Source exclusions apply on New pass.";
    }catch(e){error(e);}finally{f.inert=false;}
  };
  async function review(){
    const select=el("wall"),token=++serial;
    current=rows.find(w=>w.refit===+select.value);
    el("prev").disabled=select.selectedIndex<1;el("next").disabled=select.selectedIndex>=select.length-1;
    el("jump").disabled=!current;
    el("content").hidden=el("form").hidden=true;
    if(!current)return;
    const w=current;
    const data=await request("learning-result/"+w.refit);
    if(dead||token!==serial)return;
    view=data;
    el("content").hidden=false;
    const form=el("feedback").elements;
    form.verdict.value=w.verdict||"unreviewed";
    form.note.value=w.note||"";
    form.blocked.checked=!!w.blocked;
    el("saved").textContent=w.blocked?"Excluded as a source on the next new pass.":"Review this fit or block its original wall from teaching other buildings.";
    const o=w.origin;
    el("name").textContent=(w.outcome==="improved"?"Gain vs discovery":w.outcome)+" · #"+w.idx+" · Wall "+w.label;
    el("place").textContent=[place(o)||"Address unavailable",o.areaSource,o.areaSource==="nearby label"?o.distanceM+" m":"",o.addressSource].filter(Boolean).join(" · ");
    el("photo").src=el("overlay").src=atlasPath+"image/"+job+"/"+w.idx+"/source";
    scene?.dispose();
    renderer??=new WebGLRenderer({canvas:el("model"),antialias:true,alpha:true,powerPreference:"high-performance"});
    scene=fitScene(el("model"),view.geometry,()=>{},renderer);
    scene.size(Math.min(1280,view.geometry.camera.width));
    pose();draw(!!data.after.length);
    el("before").disabled=!data.before.length;
    el("after").disabled=!data.after.length;
    el("edit").disabled=!data.after.length&&!data.before.length;
    el("score").textContent=w.before==null?w.reason:"Image error ↓ lower is better · "+w.baseline+" "+fmt(w.before)+" → "+fmt(w.after)+
      "   /   reserved pixels "+fmt(w.validation[0])+" → "+fmt(w.validation[1])+"   /   "+w.checks+" trials";
    if(w.camera){
      const prefix=w.cameraVeto?"Rejected 3D trial":"3D camera";
      el("score").textContent=prefix+" error ↓ lower is better · "+fmt(w.camera[0])+" → "+fmt(w.camera[1])+
        "   /   "+el("score").textContent;
    }
    const benchmark=el("benchmark");benchmark.replaceChildren();
    if(data.comparison){
      const c=data.comparison;
      const scores=[["Library",c.library],["Free reading",c.photo],["Hybrid",c.hybrid],["Architecture",c.architectural],["Refit",c.refit]];
      const best=Math.min(...scores.map(([k,v])=>v));
      node(benchmark,"small","Unedited 3D camera error ↓ lower is better");
      for(const [name,value] of scores)node(benchmark,value===best?"b":"span",name+" "+fmt(value));
    }else if(w.path.length){
      node(benchmark,"small","Compared to "+w.baseline+" only. Inspect in Atlas → Fit & propose → Compare all for other options.");
    }
    el("steps").replaceChildren();
    for(const [i,r] of w.path.entries()){
      const line=node(el("steps"),"div","");line.className="lr-source";
      node(line,"b",levels[r.level]);node(line,"span",ruleName(r.level,r.key)+" · "+r.support+" buildings");
      node(line,"button","Source #"+r.idx,()=>go(r.idx,r.label));
      node(line,"small",place(data.sources[i].origin)||r.osm);
    }
    el("note").textContent=(w.outcome==="provisional"?"Only beats a plain wall. Check the openings before reuse. ":w.reason?w.reason+". ":"")+
      "Check the opening positions and balconies before publishing. Image scores use a rectified approximation.";
  }
  async function load(id){
    loaded="loading";
    try{
      const [list,lib]=await Promise.all([request("learning-run/"+id+"/walls",{signal:AbortSignal.timeout(60000)}),
        request("learning-run/"+id+"/library",{signal:AbortSignal.timeout(60000)})]);
      if(dead||loaded!=="loading")return;
      rows=list;groups=lib.groups;audit=lib.audit;
      loaded=id;el("empty").hidden=true;
      if(!rows.some(w=>w.outcome==="improved"))el("filter").value="";
      library();showAudit();selectTab(tab);walls();
    }catch(e){loaded="";error(e);}
  }
  function update(t){
    const s=t.stats||{},active=running(t),ready=["complete","partial"].includes(survey.state);
    const total=t.phase==="merge"?s.pairs:t.total;
    el("start").disabled=!ready||busy||active;
    el("start").textContent=t.id?"New pass":"Start learning";
    el("pause").hidden=!active;el("pause").disabled=t.state!=="running"||busy;
    el("resume").hidden=t.stale||!["paused","failed","partial","interrupted"].includes(t.state);
    el("bar").max=total||1;el("bar").value=t.done||0;
    if(active&&(!total||t.phase==="freeze"))el("bar").removeAttribute("value");
    const flow=dialog.querySelector(".lr-flow");flow.replaceChildren();
    const phase=Object.keys(phases).indexOf(t.phase);
    Object.values(phases).slice(0,5).forEach((name,i)=>{
      const n=node(flow,"span",(i+1)+"  "+name);n.dataset.active=i===phase?"now":i<phase?"done":"";
    });
    const age=Math.max(0,Math.floor(Date.now()/1000-t.updated));
    const elapsed=Math.max(0,Math.round((active?Date.now()/1000:t.updated)-t.started));
    const clock=Math.floor(elapsed/60)+"m "+elapsed%60+"s";
    el("status").textContent=!t.id?(ready?"Fit all usable walls in each photo, pinned walls first. Exclusions are respected.":"Finish the survey before starting."):
      "Pass "+t.id+" · "+t.state+" · "+t.done+" / "+(total||"…")+" · "+t.message+" · "+clock+
      (active?" · "+age+"s since update":"")+" · "+t.failed+" errors"+(t.stale?" · older version":"");
    if(t.errors?.length||s.originWarning)el("error").textContent=[s.originWarning,...t.errors.map(e=>"#"+e.idx+" "+e.message)].filter(Boolean).join(" · ");
    el("device").title=s.renderer||"";
    el("device").textContent=[t.device,(t.workers||survey.workers)+" CPU workers",t.id?"Reused "+s.reusedDiscovery+" discoveries · "+t.reused+" refits":"",t.snapshot?.slice(0,10)].filter(Boolean).join("  ·  ");
    const counts=el("coverage");counts.replaceChildren();
    for(const [name,value] of [["Eligible walls",t.total],["Outside selection",t.id?frames-t.total:null],["Detailed baselines",s.discovered],
       ["Gain vs discovery / kept",t.id?s.improved+" / "+s.retained:null],["Review only",(s.review??0)],["Provisional vs plain",s.provisional],["Unsupported / skipped",t.id?s.unsupported+" / "+s.skipped:null]]){
      const line=node(counts,"div","");node(line,"span",name);node(line,"b",value??"—");
    }
    const table=el("levels");table.replaceChildren();
    for(const name of ["Level","Shared","Rare","Trials","Steps"])node(table,"small",name);
    levels.forEach((v,i)=>{
      const b=node(table,"button",v,()=>{el("tier").value=i;selectTab("rules");library();});
      b.disabled=!s.levels;
      const stats=s.levels?.[i];
      for(const value of [stats?.shared,stats?.rare,s.attempted?.[i],s.wins?.[i]])node(table,"span",value??"—");
    });
    table.title="Before merging · trials count comparisons, steps include review-only and provisional candidates.";
    const legend=node(table,"small","Steps include review candidates. Shared and rare counts precede merging.");
    legend.style="grid-column:1/-1;text-align:left";
    const h=s.held;
    el("holdout").textContent=h?"Held out · "+h.total+" walls excluded from learning. "+s.sources+" training buildings. "+h.improved+" of "+(h.improved+h.retained+(h.review||0))+" detailed fits improved. "+h.provisional+" provisional.":"Whole buildings are reserved for evaluation.";
    el("compression").textContent=s.merged==null?"Every completed wall is saved.":s.merged+" merges · "+s.retested+" walls retested · "+s.postMergeWins+" better scores · "+(s.cameraVeto||0)+" camera vetoes";
    if(t.id&&["complete","partial"].includes(t.state)&&t.snapshot){
      if(loaded!==t.id&&loaded!=="loading")load(t.id);
    }else{
      loaded="";el("empty").hidden=tab==="scope";
      el("empty").textContent=active?"You can close this window. Progress stays visible in the Atlas toolbar.":"Saved results will appear here after the pass finishes.";
      selectTab(tab);
    }
  }
  selectTab(tab);
  return {update,error};
}
