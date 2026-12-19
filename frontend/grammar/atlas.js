import {atlasPath,pilotAtlas} from "./atlas_path.js";
import {grammarStudio} from "./grammar_studio.js";
import {learningPanel} from "./learning.js";
import {discoveryDialog} from "./discovery.js";
import {heightEditor} from "./height_editor.js";
import {menuIcon} from "./menu_icons.js";
// The studio also serves explorer.html. Only the RTX host mounts the Atlas router.
const $ = id => document.getElementById(id);
const show = (id, value) => { if ($(id).textContent !== value) $(id).textContent = value; };
const active = s => ["starting", "running"].includes(s);
const time = seconds => new Date(seconds * 1000).toLocaleTimeString();
const duration = s => s < 60 ? Math.round(s)+"s" : Math.floor(s/60)+"m "+Math.round(s%60)+"s";
let run = {}, selected, kind = "overlay", page = 0, signature, timer, busy = false, open = false;
let generation = 0, historyId = 0, lastUpdate = 0;
let scene, sceneKey="", wall, saving=false, hitSerial=0, followWall;
const drafts=new Map();
let correction;

// Keep the library's line weight and sizing for the Atlas-specific tools.
const paths={
  overlay:"M3 5L18 2V18L3 21ZM8 4V20M13 3V19M3 10L18 7M3 15L18 12M21 5V21",
  ownership:"M2 20V8L9 4L13 7V20ZM13 10L18 7L22 9V20H13M9 4V20",
  depth:"M2 7L12 2L22 7L12 12ZM2 12L12 17L22 12M2 17L12 22L22 17",
  picked:"M3 9V3H9M15 3H21V9M21 15V21H15M9 21H3V15M8 8H16V16H8Z",
  mask:"M12 2A10 10 0 1 0 12 22A10 10 0 1 0 12 2M12 2V22M12 7H20M12 12H22M12 17H20",
  foreground:"M3 19V5H21V19ZM5 16L10 10L14 14L18 9L21 12M4 3L20 21",
  wall:"M2 4H22V20H2ZM8 4V20M16 4V20M2 12H22",
  valid:"M2 4H22V20H2ZM6 12L10 16L18 8",
  fit:"M3 3H15V15H3ZM9 9H21V21H9ZM3 21L7 17M21 3L17 7",
  pin:"M10 3H20V6L18 7V12L21 15H9L12 12V7L10 6ZM15 15V22",
  exclude:"M12 2A10 10 0 1 0 12 22A10 10 0 1 0 12 2M5 5L19 19",
  frames:"M2 3H10V10H2ZM14 3H22V10H14ZM2 14H10V21H2ZM14 14H22V21H14Z"
};
const icon=name=>paths[name]?
  `<svg class="menu-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="${paths[name]}"/></svg>`:
  menuIcon({},name);

async function request(path, options = {}) {
  const response = await fetch(atlasPath+path, {cache:"no-store", signal:AbortSignal.timeout(8000), ...options});
  if (!response.ok) throw new Error((await response.json()).detail || response.statusText);
  return response.json();
}

let learning;
function mount(datasets) {
  $("layout").insertAdjacentHTML("beforeend", `
    <header class="ax ax-top" hidden>
      <button id="ax-back">‹ Library</button><strong>Facade Atlas</strong>
      <button id="ax-learn" class="ax-primary" disabled>${icon("frames")}Learn &amp; refit</button>
      <button id="ax-city" disabled title="Inspect all OSM buildings, saved fits and camera coverage">${icon("ownership")}Survey 3D</button>
      <button id="ax-lisice" title="Explore the assembled exported neighbourhood in Survey 3D">Novo Lisice 3D</button>
      <button id="ax-jane" title="Explore approved Jane Sandanski exports">Jane Sandanski 3D</button>
      <select id="ax-reviews" aria-label="Saved 3D reviews" hidden><option value="">3D reviews…</option></select>
      <div id="ax-learning"></div>
      <div id="ax-live"></div>
      <span id="ax-performance"></span>
    </header>
    <aside class="ax ax-side" hidden>
      <section>
        <h2>${icon("tools")}Survey settings</h2>
        <label id="ax-workspace-label" hidden>Saved surveys<select id="ax-workspace">
          <option value="main">Main surveys</option><option value="500">500-image pilot</option></select></label>
        <label>Capture folder<select id="ax-folder"></select></label>
        <div class="ax-line">
          <label>Frames<select id="ax-scope"><option>64</option><option>500</option><option value="10000">Up to 10k</option><option value="full">All · no holdout</option></select></label>
          <label>CPU workers<select id="ax-workers"><option>2</option><option selected>4</option><option>6</option></select></label>
          <label>CUDA batch<select id="ax-batch"><option>1</option><option selected>2</option><option>4</option></select></label>
        </div>
        <label class="ax-switch"><input id="ax-foreground" type="checkbox" role="switch" autocomplete="off">
          Foreground filter <strong id="ax-filter-state">Off</strong></label>
        <p id="ax-filter-hint">Optional RTX depth check for objects in front of walls.</p>
        <div class="ax-line ax-commands">
          <button data-command="start" class="ax-primary">Start</button>
          <button data-command="resume">Resume / retry</button>
          <button data-command="pause">Pause</button>
          <button data-command="cancel">Cancel</button>
        </div>
        <details><summary>Checkpoints &amp; sampling</summary>
          <p>Skopje global tiles · deterministic sample. Valid checkpoints are reused. Pause and cancel finish the current step. Saved work stays available if you close the viewer.</p>
        </details>
        <div id="ax-error" role="alert"></div>
      </section>
      <section>
        <label>Run history<select id="ax-history"><option value="0">Latest</option></select></label>
        <button id="ax-recompute" hidden>${icon("fit")}Recompute geometry</button>
        <div class="ax-line"><span id="ax-state">Ready</span><strong id="ax-count"></strong></div>
        <progress id="ax-progress" value="0" max="1"></progress>
        <div id="ax-message" role="status">Choose a capture folder to begin.</div>
        <p id="ax-age"></p><p id="ax-rate"></p>
        <div class="ax-counts" hidden>
          <div><b id="ax-candidates"></b>Candidates</div>
          <div><b id="ax-pending"></b>Review</div>
          <div><b id="ax-failed"></b>Errors</div>
        </div>
        <p id="ax-totals"></p>
        <details><summary>Timing &amp; dataset</summary><p id="ax-timing"></p><p id="ax-inventory"></p></details>
      </section>
      <section>
        <h2>${icon("gpu")}Compute</h2><p id="ax-cuda"></p>
        <details><summary>Hardware &amp; renderer</summary><p id="ax-gpu"></p><p id="ax-browser"></p></details>
      </section>
      <section id="ax-audit" hidden>
        <h2>Wall decision history</h2>
        <p id="ax-changes"></p>
      </section>
      <section>
        <h2>Recent activity</h2><p id="ax-trace"></p><div id="ax-log"></div>
      </section>
    </aside>
    <section class="ax ax-view" hidden>
      <header><strong id="ax-title">Frame inspector</strong>
        <div class="ax-tools">
          <button id="ax-edit" hidden>${icon("height")}Edit height &amp; footprint</button>
          <button id="ax-discover" class="ax-primary" hidden>${icon("fit")}Fit &amp; propose</button>
          <button id="ax-grammar" hidden>${icon("parts")}Grammar studio</button>
        </div>
      </header>
      <div class="ax-modes" role="group" aria-label="Image view">
        <button data-kind="source">Source</button><button data-kind="overlay">Projection</button>
        <button data-kind="ownership" hidden>Ownership</button><button data-kind="depth" hidden>Depth</button>
        <button data-kind="foreground" hidden>Foreground</button>
        <button data-kind="picked" hidden>Isolate</button>
        <button data-kind="mask">Mask</button><button data-kind="wall">Rectified</button>
        <button data-kind="valid" hidden>Wall mask</button>
      </div>
      <figure><div id="ax-welcome" hidden>
        <h2>Start your first survey</h2>
        <p>Choose the capture folder and start with 64 frames. Leave the foreground filter off for a baseline.</p>
        <p>Click <b>Start</b> under Survey settings. As frames arrive, choose a thumbnail and check the projected wall against the photo.</p>
      </div><span id="ax-empty" hidden>Previews will appear as results are committed.</span>
        <img id="ax-photo" alt="Selected survey frame" hidden></figure>
    </section>
    <section class="ax ax-inspector" aria-label="Wall inspection" hidden>
        <div id="ax-review" hidden>
          <div class="ax-line ax-wall-title">
            <label for="ax-walls">Inspect wall</label>
            <strong id="ax-effective"></strong>
          </div>
          <div class="ax-line">
            <select id="ax-walls"></select>
            <select id="ax-views" aria-label="Other views of this wall"></select>
          </div>
          <div id="ax-measures" hidden>
            <div><b id="ax-size"></b><span id="ax-scale"></span></div>
            <div><b id="ax-coverage"></b>Coverage ↑<meter min="0" max="1" aria-label="Wall coverage"></meter></div>
            <div><b id="ax-support"></b>Support ↑<meter min="0" max="1" aria-label="Semantic support"></meter></div>
            <div><b id="ax-pixels"></b><span id="ax-wall-count"></span></div>
          </div>
          <p id="ax-no-wall" hidden>No wall with sufficient visible pixels.</p>
          <p id="ax-height-info"></p>
          <div class="ax-line" id="ax-actions">
            <button data-decision="pin" class="ax-primary">${icon("pin")}Pin this wall</button>
            <button data-decision="exclude">${icon("exclude")}Exclude frame</button>
            <button data-decision="auto">${icon("restore")}Restore auto</button>
            <input id="ax-reason" maxlength="300" aria-label="Optional review note" placeholder="Add note">
          </div>
          <p id="ax-feedback" role="status"></p>
        </div>
        <strong id="ax-note"></strong><p id="ax-guide">Wall measurements and review controls appear after projection.</p>
    </section>
    <section class="ax ax-film" hidden>
      <header><h2>${icon("frames")}Frames</h2>
        <select id="ax-filter" aria-label="Frame status"><option value="">All</option><option value="audit">Audit sample</option><option value="auditPending">Audit pending</option><option>candidate</option><option>review</option><option value="unresolved">Review pending</option><option value="other target wall">Other target wall</option><option value="alternatives">Alternatives</option><option value="no walls">No walls</option><option value="pin">Pinned</option><option value="exclude">Excluded</option><option value="stale">Recheck edits</option><option>failed</option><option>queued</option><option>masked</option></select>
        <form id="ax-find"><input id="ax-number" disabled type="number" min="0" placeholder="Frame #" aria-label="Frame number" required><button>Go</button></form>
        <div class="ax-pages"><button id="ax-prev" aria-label="Previous page">‹</button><span id="ax-page"></span><button id="ax-next" aria-label="Next page">›</button></div>
      </header>
      <div id="ax-grid"></div>
    </section>`);
  for (const dataset of datasets) $("ax-folder").add(new Option(dataset,dataset));
  $("ax-foreground").onchange=filterHint;
  learning=learningPanel(request,()=>run);
  const entry = $("open-atlas");
  entry.hidden = false;
  entry.onclick = () => toggle(true);
  $("ax-back").onclick = () => toggle(false);
  for(const [id,city] of [["ax-lisice","novo-lisice"],["ax-jane","jane-sandanski"]]){
    $(id).onclick=async()=>{
      const {surveyView}=await import("./survey_view.js");
      surveyView(city);
    };
    if(new URLSearchParams(location.search).get("city")===city){
      toggle(true);
      $(id).click();
    }
  }
  const reviews=$("ax-reviews");
  request("reviews").then(names=>{
    for(const name of names)reviews.add(new Option(name,name));
    reviews.hidden=!names.length;
  }).catch(()=>{});
  reviews.onchange=async()=>{
    const name=reviews.value;
    reviews.value="";
    if(name)(await import("./survey_view.js")).surveyView(name,null,null,true);
  };
  $("ax-city").onclick=async()=>{
    const job=run.id;
    try{
      const {surveyView}=await import("./survey_view.js");
      surveyView(job,selected,view=>{
        if(job!==run.id)return;
        $("ax-number").value=view.idx;
        $("ax-number").dataset.wall=view.label;
        $("ax-find").requestSubmit();
      });
    }catch(error){show("ax-error",error.message);}
  };
  $("ax-filter").onchange = () => { page=0; renderFrames(); };
  $("ax-history").onchange = () => {
    $("ax-number").setCustomValidity("");
    $("ax-number").disabled=true;
    historyId = Number($("ax-history").value);
    generation++;
    refresh();
  };
  $("ax-find").onsubmit=e=>{
    e.preventDefault();
    const number=$("ax-number"),at=(run.frames||[]).findIndex(f=>f.idx===number.valueAsNumber);
    if(at<0){number.setCustomValidity("Frame not in this run");number.reportValidity();return;}
    $("ax-filter").value="";selected=number.valueAsNumber;page=Math.floor(at/24);
    const requested=Number(number.dataset.wall);
    delete number.dataset.wall;
    if(requested){
      followWall={idx:selected,label:requested};
      sceneKey="";
    }
    kind=requested?"picked":"overlay";signature=null;renderFrames();
  };
  $("ax-number").oninput=()=>$("ax-number").setCustomValidity("");
  $("ax-prev").onclick = () => { page--; renderFrames(); };
  $("ax-next").onclick = () => { page++; renderFrames(); };
  $("ax-photo").onload = () => { $("ax-empty").hidden=true; };
  $("ax-photo").onclick=pickPoint;
  $("ax-grammar").onclick=()=>grammarStudio(request,run.id,selected,wall.label);
  const discover=discoveryDialog(request);
  $("ax-discover").onclick=()=>{
    const source=wall,job=run.id,idx=selected;
    discover(job,idx,source,()=>{
      if(run.id===job&&selected===idx)editGeometry(run,idx,scene,source.osm);
    });
  };
  const editGeometry=heightEditor(async (job,adjustment)=>{
    if(run.id!==job || historyId || active(run.state))throw Error("Select the latest finished run to edit.");
    const response=await request("adjust?job_id="+job,{method:"POST",
      headers:{"Content-Type":"application/json","X-Atlas":"local"},
      body:JSON.stringify({dataset:run.dataset,scope:run.scope,workers:run.workers,batch:run.batch,adjustment})});
    correction={job:response.job,idx:adjustment.idx,osm:adjustment.osm};
    refresh();
  });
  for(const [key,text] of [["cropped","Cropped roof"],["joint","Joint fit applied"],["proposals","Geometry alternatives"],["gaps","Fit residuals"],["pose_auto","Auto pose changed"],["pose_manual","Locked camera"],["height_auto","Auto height changed"],["height_manual","Manual geometry"],["height_uncertain","Uncertain roofline"]])
    $("ax-filter").add(new Option(text,key));
  $("ax-edit").onclick=()=>editGeometry(run,selected,scene,
    kind==="picked" || wall?.label===scene.effective ? wall?.osm : scene.target);
  $("ax-recompute").onclick=()=>command("resume");
  $("ax-recompute").title="Start a new run with this survey's frozen inputs, masks, overrides and foreground setting. Reuse matching geometry.";
  $("ax-walls").onchange=()=>selectWall(Number($("ax-walls").value));
  $("ax-reason").oninput=()=>drafts.set(sceneKey,$("ax-reason").value);
  $("ax-views").onchange=()=>{
    const idx=Number($("ax-views").value);
    if(!$("ax-views").value)return;
    followWall={idx,osm:wall.osm,face:wall.face};
    $("ax-filter").value="";
    page=Math.floor(run.frames.findIndex(f=>f.idx===idx)/24);
    selected=idx;
    kind="picked";
    renderFrames();
    $("ax-grid").querySelector('[aria-current=true]')?.scrollIntoView({block:"nearest"});
  };
  document.querySelectorAll("[data-decision]").forEach(b=>b.onclick=()=>saveDecision(b.dataset.decision));
  $("ax-photo").onerror = () => {
    $("ax-photo").hidden=true;
    $("ax-empty").hidden=false;
    show("ax-empty","Image unavailable. Check the source file or connection.");
  };
  document.querySelectorAll(".ax-modes [data-kind]").forEach(b=>{
    b.insertAdjacentHTML("afterbegin",icon(b.dataset.kind==="source"?"photo":b.dataset.kind));
    b.onclick=()=>{kind=b.dataset.kind; inspect();};
  });
  document.querySelectorAll("[data-command]").forEach(b=>b.onclick=()=>command(b.dataset.command));
  setInterval(() => {
    if (!open) return;
    show("ax-browser",$("gpu-status").textContent+" "+$("render-stats").textContent);
    if (!run.id) return;
    const age = Math.round(run.age+(Date.now()-lastUpdate)/1000);
    show("ax-age",active(run.state) ? "Elapsed "+duration(Date.now()/1000-run.started)+" · "+age+"s since progress"+
      (age>45 ? " · Check activity for a possible stall" : "") : "Last update "+time(run.updated));
  },1000);
  const workspace=$("ax-workspace");
  workspace.value=pilotAtlas?"500":"main";
  fetch("/atlas-workspaces",{cache:"no-store"}).then(r=>r.ok?r.json():{}).then(info=>{
    $("ax-workspace-label").hidden=!info.pilot;
  }).catch(()=>{});
  workspace.onchange=()=>{
    if(saving||busy){workspace.value=pilotAtlas?"500":"main";return;}
    const url=new URL(location.href);
    url.searchParams.set("atlas","");
    if(workspace.value==="500")url.searchParams.set("pilot","500");
    else url.searchParams.delete("pilot");
    location.assign(url.href);
  };
  if(pilotAtlas)document.querySelector(".ax-top strong").textContent="Atlas · 500 pilot";
  if(new URLSearchParams(location.search).has("atlas"))toggle(true);
  else refresh();
}

function toggle(value) {
  open=value;
  document.body.classList.toggle("atlas-active",open);
  document.querySelectorAll(".ax").forEach(el=>el.hidden=!open);
  window.dispatchEvent(new Event("resize"));
  historyId=0;
  generation++;
  refresh();
}

function filterHint(){
  const enabled=$("ax-foreground").checked;
  show("ax-filter-state",enabled?"On":"Off");
  const current=!!run.info?.foreground;
  show("ax-filter-hint",!run.id?(enabled?"RTX depth will exclude likely foreground objects.":"Optional RTX depth check for objects in front of walls."):
    "Run #"+run.id+" · "+(current?"On":"Off")+(current!==enabled?" · Start a new run to apply. Resume keeps the original setting.":
    current?" · Inspect exclusions in Foreground.":" · Original masks"));
}

function controls() {
  const current = !historyId, working = active(run.state);
  $("ax-recompute").hidden=!current||run.state!=="complete";
  $("ax-recompute").disabled=busy;
  for (const b of document.querySelectorAll("[data-command]")) {
    const cmd=b.dataset.command;
    b.disabled = busy || !current || !$("ax-folder").value ||
      (cmd==="start" ? working : cmd==="resume" ? !run.id || working || run.state==="complete" : !working || !!run.command);
  }
  for(const name of ["folder","scope","workers","batch","foreground"]) $("ax-"+name).disabled=working || busy || !current;
  filterHint();
  $("ax-history").disabled=busy;
}

async function command(action) {
  busy=true;
  controls();
  generation++;
  show("ax-error","");
  show("ax-message","Sending "+action+" request…");
  try {
    const result=await request(action+"?job_id="+(run.id||0), {method:"POST",
      headers:{"Content-Type":"application/json","X-Atlas":"local"},
      body:JSON.stringify({dataset:$("ax-folder").value,scope:$("ax-scope").value==="full"?10000:+$("ax-scope").value,fullSurvey:$("ax-scope").value==="full",
        workers:+$("ax-workers").value,batch:+$("ax-batch").value,foreground:$("ax-foreground").checked})});
    if(action==="resume")correction={job:result.job,idx:selected};
  } catch(e) { show("ax-error",String(e)); }
  finally { busy=false; refresh(); }
}

function selectWall(label) {
  ++hitSerial;
  wall=scene?.walls.find(w=>w.label===label);
  if(!wall)return;
  kind="picked";
  show("ax-feedback","Preview only. Pin to save this association.");
  inspect();
}

async function pickPoint(event) {
  const image=$("ax-photo");
  if(saving || !scene || ["valid","wall"].includes(kind) || !image.naturalWidth || !image.complete)return;
  const rect=image.getBoundingClientRect();
  const scale=Math.min(rect.width/image.naturalWidth,rect.height/image.naturalHeight);
  const u=.5+(event.clientX-rect.left-rect.width/2)/(image.naturalWidth*scale);
  const v=.5+(event.clientY-rect.top-rect.height/2)/(image.naturalHeight*scale);
  if(u<0 || v<0 || u>=1 || v>=1)return;
  const serial=++hitSerial,key=sceneKey;
  try {
    const result=await request("surface/"+key+"/hit?u="+u+"&v="+v);
    if(key!==sceneKey || serial!==hitSerial)return;
    if(scene.walls.some(w=>w.label===result.label))selectWall(result.label);
    else show("ax-feedback","No eligible wall here. Try a coloured region in Ownership.");
  } catch(e) {if(key===sceneKey)show("ax-feedback",String(e));}
}

async function loadScene(key) {
  try {
    const data=await request("scene/"+key);
    if(key!==sceneKey)return;
    scene=data;
    wall=(correction?.job===run.id && correction.idx===selected && data.walls.find(w=>w.osm===correction.osm)) ||
         (followWall?.idx===selected && data.walls.find(w=>followWall.label ? w.label===followWall.label : w.osm===followWall.osm && w.face===followWall.face)) ||
         ($("ax-filter").value==="gaps" && data.walls.find(w=>run.frames.find(f=>f.idx===selected)?.gaps?.includes(w.label))) ||
         data.walls.find(w=>w.label===data.effective) || data.walls[0];
    if(correction?.job===run.id && correction.idx===selected)correction=null;
    followWall=null;
    $("ax-reason").value=drafts.get(key)||"";
    show("ax-feedback","");
    inspect();
  }catch(e){
    if(key===sceneKey) {
      show("ax-guide","Could not load walls. Select the frame again to retry. "+e);
      sceneKey="";
    }
  }
}

async function saveDecision(action) {
  if(saving || !scene)return;
  ++hitSerial;
  const key=sceneKey;
  const body={action,label:wall?.label,reason:$("ax-reason").value,revision:scene.history[0]?.revision||0};
  saving=true;
  inspect();
  try {
    const data=await request("scene/"+key,{method:"POST",headers:{"Content-Type":"application/json","X-Atlas":"local"},body:JSON.stringify(body)});
    drafts.delete(key);
    if(key===sceneKey) {
      scene=data;
      $("ax-reason").value="";
      wall=data.walls.find(w=>w.label===data.effective)||data.walls[0];
      show("ax-feedback","Saved · original automatic result retained.");
    }
  }catch(e){if(key===sceneKey)show("ax-feedback",String(e));}
  finally {saving=false;inspect();refresh();}
}

function reviewTools() {
  const geometry=scene.buildings?.[scene.target];
  const e=scene.estimate, fit=scene.solution;
  const roof=e.kind==="minimum"?(e.boundary==="partial"?"Obscured":"Cropped")+" · visible minimum "+e.minimum+" m · roof unknown":e.reason;
  show("ax-height-info",geometry ? "Target · "+geometry.original+" → "+geometry.height+" m · "+roof+
    (fit?.accepted?" · Joint fit":fit?.alternatives?.length?" · Review alternatives":"") : "");
  $("ax-height-info").title=(fit?.reason||"")+(e.votes?" · "+e.votes+"/"+e.sampled+" traces":"");
  const latest=scene.history[0];
  const pinned=latest?.compatible && latest.action==="pin";
  const excluded=latest?.compatible && latest.action==="exclude";
  const activeWall=scene.walls.find(w=>w.label===scene.effective);
  show("ax-effective",excluded?"Excluded":(pinned?"Pinned":"Automatic")+" · "+
    (activeWall?activeWall.osm+" / "+activeWall.face:"unassigned"));
  const list=$("ax-walls");
  list.replaceChildren(...scene.walls.map(w=>new Option(w.osm+" / "+w.face+" · "+w.role+
    (w.usable?"":" · weak"),w.label)));
  if(!wall)list.add(new Option("No visible wall",""));
  list.disabled=saving || !wall;
  list.value=wall?.label||"";
  $("ax-views").hidden=!wall?.views.length;
  $("ax-views").replaceChildren(new Option("Other views…",""),...(wall?.views||[]).map(i=>new Option("#"+i,i)));
  $("ax-measures").hidden=!wall;
  $("ax-no-wall").hidden=!!wall;
  if(wall){
    show("ax-size",wall.width.toFixed(1)+" × "+wall.height.toFixed(1)+" m");
    show("ax-scale","Height · "+wall.height_source);
    for(const key of ["coverage","support"]){
      const value=wall[key], field=$("ax-"+key);
      show("ax-"+key,Math.round(100*value)+"%");
      field.parentElement.querySelector("meter").value=value;
      field.parentElement.title=(key==="coverage"?"Wall coverage":"Semantic support")+" · higher is better";
    }
    show("ax-pixels",wall.pixels.toLocaleString()+" px");
    show("ax-wall-count",scene.walls.length+(scene.walls.length===1?" wall":" walls"));
  }
  $("ax-actions").hidden=!!historyId;
  for(const b of document.querySelectorAll("[data-decision]")) {
    b.disabled=saving || (b.dataset.decision==="pin" && !wall) ||
      (b.dataset.decision==="auto" && (!latest || latest.action==="auto"));
  }
  $("ax-audit").hidden=!latest;
  show("ax-changes",scene.history.map(e=>new Date(e.stamp*1000).toLocaleString()+" · "+e.action+
    (e.label?" #"+e.label:"")+(e.compatible?"":" · older geometry")+(e.reason?" · "+e.reason:"")).join("\n"));
}

function inspect() {
  const f=run.frames?.find(x=>x.idx===selected);
  const key=f?.scene?run.id+"/"+f.idx:"";
  if(key!==sceneKey || (scene && f?.revision>(scene.history[0]?.revision||0))) {
    ++hitSerial;
    sceneKey=key;
    scene=wall=null;
    if(key)loadScene(key);
  }
  $("ax-review").hidden=!scene;
  $("ax-grammar").hidden=$("ax-discover").hidden=!scene || !wall;
  $("ax-edit").hidden=!scene?.buildings || !Object.keys(scene.buildings).length || !!historyId;
  $("ax-edit").disabled=busy || active(run.state);
  $("ax-edit").title=active(run.state)?"Available when processing finishes":"Edit geometry in this photograph";
  $("ax-audit").hidden=true;
  if(scene)reviewTools();
  const extra=["depth","ownership","picked","valid"];
  const canInspect=!!key && !!run.info.foreground;
  if((!key && extra.includes(kind))||(kind==="foreground"&&!canInspect))kind="overlay";
  const guide=kind==="foreground"?"Red marks "+(scene?.foreground_pixels||0).toLocaleString()+" excluded building pixels. The source photo is unchanged.":
    kind==="depth"?"Near surfaces are warm. Distant surfaces are cool. Black means no projected depth.":
    kind==="valid"?"White pixels have both semantic and geometric support.":
    kind==="wall"?"Dark areas are excluded. Check the estimated height before fitting.":
    "Click a wall to isolate it. Gold marks the automatic target. White outlines the inspected wall.";
  show("ax-guide",key?(scene?guide:"Loading scene…"):"Legacy projection · green denotes semantic support.");
  const photo=$("ax-photo");
  photo.classList.toggle("selectable",!!scene && !["wall","valid"].includes(kind));
  for (const b of document.querySelectorAll(".ax-modes [data-kind]")) {
    const k=b.dataset.kind;
    b.hidden=k==="foreground"?!canInspect:extra.includes(k) && !key;
    b.disabled=!f || (k==="mask" && !f.masked) || (k==="wall" && (key?!wall:f.status!=="candidate")) ||
      (["picked","valid"].includes(k) && !wall) || (k==="overlay" && !f.note);
    b.setAttribute("aria-pressed",k===kind);
  }
  const enabled=f && !document.querySelector('.ax-modes [data-kind="'+kind+'"]').disabled;
  show("ax-title", f ? "#"+f.idx+" · "+f.osm+" · "+f.stratum : "Frame inspector");
  show("ax-note",f?.decision==="stale"?"Previous correction needs review after geometry changed.":f?.error || (key?"":f?.note || f?.status || ""));
  if (!enabled) {
    photo.hidden=true;
    $("ax-empty").hidden=false;
    show("ax-empty", f ? "Preview unavailable for this stage. Select Source to inspect." : "No frames in this view.");
    return;
  }
  const url=key && (extra.includes(kind)||kind==="wall") ?
    atlasPath+"surface/"+key+"/"+(kind==="wall"?"crop":kind)+"?label="+(wall?.label||0):
    atlasPath+"image/"+run.id+"/"+f.idx+"/"+kind+"?run="+run.started;
  if (photo.getAttribute("src")!==url) {
    $("ax-empty").hidden=false;
    show("ax-empty","Loading frame…");
    photo.src=url;
  }
  photo.hidden=false;
}

function renderFrames() {
  if(correction?.job===run.id && run.frames?.length && selected===undefined){
    const at=run.frames.findIndex(f=>f.idx===correction.idx);
    if(at>=0){page=Math.floor(at/24);selected=correction.idx;}
  }
  $("ax-number").disabled=$("ax-find").querySelector("button").disabled=!run.frames?.length;
  const filter=$("ax-filter").value;
  const rows=(run.frames||[]).filter(f=>!filter || f.status===filter || f.decision===filter || f.association===filter ||
      (filter==="gaps" && f.gaps?.length) || (filter==="pose_auto" && f.pose_auto) ||
      (filter==="pose_manual" && f.pose_manual) ||
      (filter==="height_auto" && f.height_auto) || (filter==="height_manual" && f.height_manual) ||
      (["cropped","joint","proposals"].includes(filter)&&f[filter]) ||
      (filter==="height_uncertain" && f.height_reason && (f.cropped||!f.height_auto) &&
       !["Manual override active","Within 0.6 m of original height"].includes(f.height_reason)) ||
      (filter==="audit" && f.audit) || (filter==="auditPending" && f.audit && !["pin","exclude"].includes(f.decision)) ||
      (filter==="unresolved" && f.status==="review" && !["pin","exclude"].includes(f.decision)));
  const pages=Math.max(1,Math.ceil(rows.length/24));
  page=Math.min(page,pages-1);
  const visible=rows.slice(page*24,page*24+24);
  if (!visible.some(f=>f.idx===selected)) selected=visible[0]?.idx;
  const key=JSON.stringify([run.id,run.state,page,filter,selected,visible]);
  if(key!==signature) {
    signature=key;
    $("ax-grid").replaceChildren(...visible.map(f=>{
      const b=document.createElement("button"), label=document.createElement("span");
      b.setAttribute("aria-current",f.idx===selected);
      b.title=f.file+" · "+(f.note||f.error||f.status);
      b.onclick=()=>{selected=f.idx; if (kind==="wall" && f.status!=="candidate") kind="overlay"; signature=null; renderFrames();};
      if (f.masked) {
        const img=new Image();
        img.loading="lazy";
        img.alt="";
        img.src=atlasPath+"image/"+run.id+"/"+f.idx+"/thumb?run="+run.started;
        b.append(img);
      }
      const badge=document.createElement("small");
      badge.textContent=f.decision && f.decision!=="auto"?f.decision:f.status;
      badge.dataset.status=badge.textContent;
      label.append("#"+f.idx+" ",badge);
      b.append(label);
      return b;
    }));
    inspect();
  }
  show("ax-page",(page+1)+" / "+pages+" · "+rows.length);
  $("ax-prev").disabled=page===0;
  $("ax-next").disabled=page+1===pages;
}

function render() {
  const {id,info:i,counts:c,metrics:m,state}=run;
  controls();
  learning.sync(open);
  document.querySelector(".ax-counts").hidden=!id;
  $("ax-welcome").hidden=!!id;
  if (!id) {
    $("ax-prev").disabled=$("ax-next").disabled=$("ax-filter").disabled=true;
    $("ax-find").querySelector("button").disabled=true;
    $("ax-history").disabled=true;
    $("ax-city").disabled=true;
    show("ax-page","0 frames");
    show("ax-guide","Wall measurements and review controls appear after projection.");
    document.querySelectorAll(".ax-modes button").forEach(b=>b.disabled=true);
    return;
  }
  $("ax-filter").disabled=false;
  const done=(c.candidate||0)+(c.review||0)+(c.failed||0), total=i.selected||run.scope;
  const working=active(state);
  const task=run.search;
  const fitting=["running","pausing"].includes(task?.state);
  const live=working ? done+"/"+total+" · "+run.message : fitting?"Fit "+task.done+"/"+task.total+" · "+task.message:"";
  show("open-atlas",fitting?"Facade Atlas · fit "+task.done+"/"+task.total:working ? "Facade Atlas · "+done+"/"+total : "Facade Atlas");
  $("open-atlas").title=live;
  show("ax-live",live);
  $("ax-live").title=live;
  if (!open) return;
  if ($("ax-history").dataset.last!==String(run.current)) {
    $("ax-history").dataset.last=run.current;
    $("ax-history").replaceChildren(new Option("Latest run · #"+run.current,"0"),...run.history.slice(1).map(h=>
      new Option("#"+h.id+" · "+h.scope+" frames · "+new Date(h.started*1000).toLocaleString(),h.id)));
  }
  $("ax-history").value=historyId;
  $("ax-city").disabled=!run.id;
  show("ax-state",working && run.command ? run.command+" requested" : state);
  show("ax-count",done+" / "+total+" processed");
  $("ax-progress").max=total;
  if (!i.selected && working) $("ax-progress").removeAttribute("value");
  else $("ax-progress").value=done;
  show("ax-message",run.message);
  show("ax-rate",i.rate ? i.rate+" frames/s including reuse"+(working && i.eta!=null ? " · ETA ~"+duration(i.eta) : "") : "No timing samples yet");
  show("ax-candidates",(c.candidate||0).toLocaleString());
  show("ax-pending",(c.review||0).toLocaleString());
  show("ax-failed",(c.failed||0).toLocaleString());
  $("ax-failed").classList.toggle("has-errors",!!c.failed);
  show("ax-totals",(i.reused||0)+" reused · "+(c.masked||0)+" awaiting projection"+
    (i.geometry?" · "+(run.frames||[]).filter(f=>f.height_auto).length+" automatic height changes":""));
  show("ax-timing",i.seconds ? "Read "+i.seconds.read.toFixed(1)+"s · CUDA incl. startup "+i.seconds.inference.toFixed(1)+"s · Project "+i.seconds.projection.toFixed(1)+"s" : "");
  show("ax-inventory",run.dataset+(i.frames ? " · "+i.frames+" frames · "+i.buildings+" targets · "+i.reserved+" reserved · "+i.missing+" missing" : "")+
    (i.manual_edits?" · "+i.manual_edits+" manual adjustments":"")+(i.stale_edits?" · "+i.stale_edits+" stale edits skipped":""));
  show("ax-performance",(working?"Live":"Last sample")+" · CPU "+(m.cpu??"—")+"% · RAM "+(m.ram??"—")+"% · GPU "+(m.gpu??"—")+"% · VRAM "+(m.used??"—")+" / "+(m.total??"—")+" MiB");
  show("ax-cuda","CUDA · "+(i.cuda||"Awaiting model")+" · "+run.workers+" workers · batch "+(i.batch||run.batch)+
    (i.geometry_device?" · Depth on "+i.geometry_device:""));
  show("ax-gpu","System GPU 0 · "+(m.adapter||"Telemetry unavailable"));
  show("ax-trace","Run #"+id+" · work/"+(pilotAtlas?"learning-500":"facade_atlas")+"/"+id+".log");
  show("ax-log",run.events.map(e=>time(e.stamp)+"  "+e.message).join("\n"));
  renderFrames();
}

async function refresh() {
  clearTimeout(timer);
  const token=++generation;
  try {
    const cursor=open&&run.frames?run.cursor:"";
    const data=await request("status?job_id="+historyId+"&summary="+(!open)+"&cursor="+encodeURIComponent(cursor||""));
    if(token!==generation)return;
    if(data.patch){
      const updates=new Map(data.frames.map(f=>[f.idx,f]));
      data.frames=updates.size?run.frames.map(f=>updates.get(f.idx)||f):run.frames;
    }
    if(run.id!==data.id) {
      selected=undefined; page=0; kind="overlay";
      $("ax-foreground").checked=!!data.info?.foreground;
      $("ax-filter").value="";
      if(data.id) for(const [name,value] of Object.entries({folder:data.dataset,scope:data.info?.fullSurvey?"full":data.scope,workers:data.workers,batch:data.batch}))
        $("ax-"+name).value=value;
    }
    run=data;
    lastUpdate=Date.now();
    if($("ax-error").textContent.startsWith("Connection"))show("ax-error","");
    render();
  } catch(e) {
    if(token===generation) {
      show("ax-error","Connection interrupted. Retrying… "+e);
      show("ax-live","Connection lost · retrying");
      document.querySelectorAll("[data-command]").forEach(b=>b.disabled=true);
    }
  } finally {
    if(token===generation)timer=setTimeout(refresh,open && (active(run.state)||["running","pausing"].includes(run.search?.state))?900:4000);
  }
}

if(location.port==="8175" || new URLSearchParams(location.search).has("atlas")) request("datasets").then(mount).catch(e=>{
  $("open-atlas").hidden=false;
  show("open-atlas","Atlas offline · retry");
  $("open-atlas").onclick=()=>location.reload();
  console.error(e);
});
