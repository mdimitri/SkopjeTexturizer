import { planGroups } from "./plan_groups.js?v=24";
import { bakedOptions } from "./option_views.js";
import { portraits } from "./portraits.js?v=25";
import { buildingTools } from "./building_tools.js?v=26";
import { sitePlan } from "./site_plan.js?v=parking-2";
import { menuIcon, decorate } from "./menu_icons.js";
import { references } from "./previews.js?v=library-ui-32";
import { designer } from "./designer.js?v=library-ui-32";
import { Stage } from "./stage.js?v=library-ui-32";
import { configurations } from "./configuration.js?v=19";

const $ = (s) => document.querySelector(s);
const esc = (v) => String(v ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const plain = (v) => String(v).replace(/_/g, " ");
const short = (v) => (v.length > 30 ? `${v.slice(0, 29).trimEnd()}…` : v);
const capital = (v) => plain(v).replace(/^./, (c) => c.toUpperCase());

let hideProgress;
function progress(label="",step=null,failed=false) {
  clearTimeout(hideProgress);
  const panel=$("#preview-progress"), bar=$("#preview-bar");
  panel.hidden=!label;
  panel.classList.toggle("failed",failed);
  $("#busy").textContent=label;
  if(step===null) bar.removeAttribute("value");
  else bar.value=step;
}
progress("Loading the library…");
const answer = await fetch("/api/grammar/library").catch(() => null);
if (!answer?.ok) {
  $("#detail").innerHTML = "<h2>The library did not load</h2><p>Restart the app with <code>run.py</code> and open the library again.</p>";
  progress("Could not load the library",null,true);
  throw new Error("library not available");
}
const lib = await answer.json();
progress();
const types = new Map(lib.types.map((t) => [t.id, t]));
const changes = new Map(lib.changes.map((c) => [c.id, c]));
const eras = new Map(lib.eras.map((e) => [e.id, e.title]));
const partName = (id) => lib.parts[id]?.title || plain(id.split(".").at(-1));
const go = (tab, id) => `data-go="${tab}/${esc(id)}"`;
const chips = (tab, ids, name) => `<div class="chips">${ids.map((i) => `<button ${go(tab, i)} title="Open ${esc(name(i))} in the library">${esc(name(i))}</button>`).join("")}</div>`;
const colour = (c) => (Array.isArray(c) ? `rgb(${c.join()})` : null);

// Each tab: groups of [id, name] for the list, and what to show for one of them.
const by = (items, key) => Object.entries(Object.groupBy(items, key));
let reviewed=[],reviewViewer;
async function showReviewed(id){
  const detail=$("#detail"),entry=reviewed.find(r=>String(r.id)===id);
  if(!entry){
    detail.textContent="Open Facade Atlas, fit a wall and promote a selection to review it here.";
    return;
  }
  detail.textContent="Loading reviewed model…";
  const signal=routeRequest.signal;
  try{
    const response=await fetch("/atlas/fit-library/"+id,{signal});
    const item=await response.json();
    const {fitScene}=await import("./fit_scene.js");
    if(signal.aborted)return;
    const g=item.geometry;
    detail.innerHTML=`<h2>${esc(entry.name)}</h2>
      <p>${esc(entry.kind)} · ${esc(entry.parent)} · revision ${entry.revision} · ${item.parts.length} parts</p>
      <p>Run ${esc(item.job)} · frame ${esc(item.idx)} · ${esc(g.wall.osm)} · wall ${esc(g.wall.face)}</p>
      <canvas style="background:#172c39;width:100%;aspect-ratio:${g.camera.width}/${g.camera.height}"></canvas>
      <button id="review-photo">Camera</button> <button id="review-orbit">Orbit</button> <button id="review-focus">Frame selection</button>
      <p>Choose this item under Reviewed Atlas library in the fitter to adapt it to another wall.</p>`;
    reviewViewer=fitScene(detail.querySelector("canvas"),g,()=>{});
    reviewViewer.build(item.parts);
    reviewViewer.focus();
    $("#review-photo").onclick=()=>reviewViewer.pose("Photo");
    $("#review-orbit").onclick=()=>reviewViewer.pose("Orbit");
    $("#review-focus").onclick=()=>reviewViewer.focus();
  }catch(e){if(!signal.aborted)detail.textContent=e.message;}
}
const TABS = {
  types: {
    title: "Building families",
    groups: () => {
      const cards=items=>items.map(t=>[t.id,t.axes?t.title:`${t.number}. ${t.title}`]);
      return by(lib.types,t=>t.group).map(([g,ts])=>g==="from_v1"
        ? ["Learned from photographed buildings",by(ts,t=>t.neighbourhood || "Other surveys")
            .map(([area,items])=>[area,cards(items)])]
        : [capital(g),cards(ts)]);
    },
    show: showType,
  },
  reviewed:{
    title:"Atlas reviews",
    groups:()=>reviewed.length?by(reviewed,r=>r.kind).map(([k,rs])=>[k,rs.map(r=>[String(r.id),r.name])]):[["Atlas",[["empty","Reviewed library"]]]],
    show:showReviewed,
  },
  districts: {
    title: "Neighbourhoods",
    groups: () => by(Object.keys(lib.patterns), k=>lib.patterns[k].fabric)
      .map(([group,ids])=>[capital(group),ids.map(id=>[id,capital(lib.patterns[id].layout)])]),
    show: id=>{
      const item=lib.patterns[id];
      $("#detail").innerHTML=`<h2>${esc(capital(item.layout))} · ${esc(plain(item.fabric))}</h2>
        <p>${item.plots} plots per group. Start with the simplified model or build every façade and detail.</p>
        <button id="quickSite" class="primary">Generate simplified</button> <button id="fullSite">Generate full</button>`;
      const apply=simple=>{
        controls.elements.namedItem("district").value="";
        if (field("pattern").value !== id) field("plot_types").value="";
        controls.elements.namedItem("pattern").value=id;
        controls.elements.namedItem("simplified").value=String(simple);
        inspector.select("neighbourhood");
        returnToModel();
      };
      $("#quickSite").onclick=()=>apply(true);
      $("#fullSite").onclick=()=>apply(false);
    },
  },
  plans: {
    title: "Districts",
    groups: ()=>[...planGroups(lib,"plans")].map(([key,items])=>[capital(key),items]),
    show:id=>{
      $("#detail").innerHTML=`<h2>${esc(capital(id))}</h2><p>Use this district with the current building and neighbourhood settings.</p>
        <button id="quickSite" class="primary">Generate simplified</button> <button id="fullSite">Generate full</button>`;
      const apply=simple=>{
        if(field("district").value!==id)field("zones").value="";
        field("district").value=id;
        field("simplified").value=String(simple);
        inspector.select("district");
        returnToModel();
      };
      $("#quickSite").onclick=()=>apply(true);
      $("#fullSite").onclick=()=>apply(false);
    },
  },
  studies: {
    title: "Photo studies",
    groups: ()=>[["Façade assemblies",Object.keys(lib.motifs).map(id=>[id,capital(id)])],
      ["Roof references",Object.keys(lib.references).map(id=>[id,capital(id)])]],
    show:id=>{
      const study=lib.motifs[id], link=lib.studies[id]||lib.references[id];
      $("#detail").innerHTML=`<h2>${esc(capital(id))}</h2>
        <p>${study ? "M"+study[0]+" · "+esc(study[1]) : "Rooftop assembly inspired by local architectural documentation."}</p>
        <p><a href="${esc(link)}" target="_blank" rel="noopener">View MARH source ↗</a></p>
        <p class="soft">This is an adjustable interpretation. Check scale and alignment on your chosen model.</p>
        <button id="applyStudy" class="primary">Apply to ${esc(types.get(lastType).title)}</button>`;
      $("#applyStudy").onclick=()=>{
        controls.elements.namedItem(study?"motif":"roof").value=id;
        controls.elements.namedItem("simplified").value="false";
        inspector.select("facade");
        if(study) controls.elements.namedItem("motif").closest("details").open=true;
        returnToModel();
      };
    },
  },
  parts: {
    title: "Parts",
    groups: () => by(Object.keys(lib.parts), (p) => p.split(".")[0]).map(([g, ps]) => [capital(g), by(ps, (p) => (p.split(".").length > 2 ? p.split(".")[1] : "")).map(([s, qs]) => [capital(s), qs.map((q) => [q, partName(q)])])]),
    show: showPart,
  },
  choices: { title: "Choices", groups: () => [["What can fill a place", Object.keys(lib.choices).map((c) => [c, capital(c)])]], show: showChoice },
  changes: {
    title: "Changes by residents",
    groups: () => by(lib.changes, (c) => c.section).map(([s, cs]) => [lib.sections[s] || s, cs.map((c) => [c.id, c.title])]),
    show: showChange,
  },
  around: { title: "Surroundings", groups: () => by(Object.keys(lib.surroundings), (a) => a.split(".")[0]).map(([g, as]) => [capital(g), as.map((a) => [a, capital(a.split(".")[1])])]), show: showAround },
  tools: { title: "Operations", groups: () => [["Operations", lib.operations.map((o) => [o.name, capital(o.name)])]], show: showOperation },
};

function groupHtml([name, items], tab, depth = 0) {
  const inner = items.map((i) => (Array.isArray(i[1]) ? (i[0] ? groupHtml(i, tab, depth + 1) : i[1].map((q) => itemHtml(q, tab)).join("")) : itemHtml(i, tab))).join("");
  const count = items.reduce((n, i) => n + (Array.isArray(i[1]) ? i[1].length : 1), 0);
  const grid=(tab==="types" || tab==="reviewed") && !items.some(i=>Array.isArray(i[1]));
  return `<details ${grid?"open":""}><summary title="Expand or collapse this group of library items.">${esc(name)} <small>${count}</small></summary>${grid?'<div class="portrait-grid">'+inner+'</div>':inner}</details>`;
}
const optionImages = bakedOptions(lib);
const watchPortraits = portraits($("#list"));
function itemHtml([id,name], tab) {
  const family = tab === "types";
  const kind = tab==="studies" ? (lib.motifs[id] ? "motif" : "roof") :
    tab==="parts" && lib.shapes.roofs[id] ? "roof" :
    tab==="parts" && lib.shapes.strips[id] ? "side" : null;
  const value = kind==="roof" && tab==="parts" ? id.slice(5) : id;
  const ref = kind ? kind+"/"+value : tab+"/"+id;
  const portrait = kind || family || (tab === "reviewed" && id !== "empty");
  const file = family ? id : kind && optionImages[kind].includes(value) ? "option-"+kind+"-"+value : null;
  const image = file ? `<img class="portrait" data-static loading="lazy" decoding="async" width="56" height="56" alt="" src="portraits/${encodeURIComponent(file)}.webp">` : "";
  return `<button ${go(tab,id)} ${portrait ? 'data-portrait="' + esc(ref) + '"' : ""} ${kind ? 'data-reference="'+esc(ref)+'"' : ""} title="Open ${esc(name)} in the library preview">${image}${menuIcon(lib,tab,id)}${esc(name)}</button>`;
}

let stage, current = {}, seed = 1, request = 0, timer;
let lastSample=performance.now(), frameNumber=0;
setInterval(()=>{
  if(!stage || document.hidden || current.tab!=="types") return;
  const now=performance.now(), info=stage.viewer.renderer.info;
  const count=info.render.frame;
  const fps=Math.round(1000*(count-frameNumber)/(now-lastSample));
  if(fps>=0 && frameNumber && now-lastSample<2000)
    $("#render-stats").textContent=`${fps ? fps+" FPS" : "Idle"} · ${info.render.calls.toLocaleString()} draws · ${info.render.triangles.toLocaleString()} triangles`;
  lastSample=now;
  frameNumber=count;
},800);
const controls = $("#controls");
const {parameters, geometryParameters, plots} = designer(controls,lib,(reroll=false)=>{ if(reroll) seed=(seed+1)%10000; draw(); });
const configs = configurations(lib,types,controls);
const setSitePlan=sitePlan();
decorate(lib,$("#adjustments-content"));
let routeRequest, secondaryRequest;
let active, download, restore, lastType=lib.types[0].id, keepSize=false;
const field=name=>controls.elements.namedItem(name);
const inSite=()=>Boolean(field("district").value || field("pattern").value);
const stopButton=$("#stop-preview");
import {outputs,save} from "./output.js?v=selection-4";
const output=outputs(()=>stage);
let pendingView;
function applyView(){
  output.refresh(pendingView?.selected??output.ids());
  if(!pendingView)return;
  const {camera,controls:orbit}=stage.viewer;
  camera.position.fromArray(pendingView.position);
  orbit.target.fromArray(pendingView.target);
  orbit.update();
  stage.daylight(lightingOptions());
  pendingView=null;
}
let resume=false, completed;
function displayMix(summary) {
  const box = $("#mix-plan");
  const {plot_rings:rings,secondary_plots:indices} = summary;
  if (!rings?.length) {
    box.textContent = field("district").value ? "The mix applies within each housing plot."
      : "Choose a neighbourhood type to preview a mix.";
    return;
  }
  const pts = rings.flat(), xs=pts.map(p=>p[0]), ys=pts.map(p=>p[1]);
  const x = Math.min(...xs), y = Math.max(...ys);
  const width=Math.max(...xs)-x, height=y-Math.min(...ys);
  const assigned=new Set(indices);
  const mask=field("plot_types");
  const editable=Boolean(field("secondary").value);
  const focused=box.contains(document.activeElement) ? document.activeElement.dataset.plot : null;
  box.innerHTML = `<p>${editable ? "Click a plot to switch its building type." : "Choose a secondary building to assign individual plots."}</p>
    <svg role="group" aria-label="Building types by plot, north up" viewBox="${x-2} ${-y-2} ${width+4} ${height+4}">
    ${rings.map((ring,i)=>`<polygon points="${ring.map(([a,b])=>a+","+-b).join(" ")}" data-plot="${i}" ${editable?'role="button" tabindex="0"':''}><title></title></polygon>`).join("")}</svg>
    <span></span><span></span>`;
  const plots=[...box.querySelectorAll("polygon")];
  const legend=box.querySelectorAll("span");
  function paint() {
    plots.forEach((plot,i)=>{
      const second=assigned.has(i);
      plot.setAttribute("fill",second?"#aa562d":"#176762");
      plot.setAttribute("aria-label","Plot "+(i+1)+" · Type "+(second?2:1));
      plot.querySelector("title").textContent=plot.getAttribute("aria-label");
    });
    legend[0].textContent="Type 1 · "+(rings.length-assigned.size);
    legend[1].textContent="Type 2 · "+assigned.size;
  }
  function toggle(i) {
    if (summary.pattern!==field("pattern").value || field("district").value ||
        lib.patterns[summary.pattern].plots*Number(field("repeat").value)!==rings.length) return;
    if (!assigned.delete(i)) assigned.add(i);
    mask.value=plots.map((_,k)=>assigned.has(k)?"2":"1").join("");
    paint();
    mask.dispatchEvent(new Event("input",{bubbles:true}));
  }
  if (editable) plots.forEach((plot,i)=>{
    plot.onclick=()=>toggle(i);
    plot.onkeydown=event=>{
      if(event.key==="Enter" || event.key===" ") {event.preventDefault();toggle(i);}
    };
  });
  paint();
  if (focused!=null) plots[focused]?.focus({preventScroll:true});
}
$("#automatic-mix").onclick=()=>{
  field("plot_types").value="";
  draw();
};
function displaySummary(summary) {
  $("#fitNotice").hidden=!summary.notes;
  $("#fitNotice").textContent=summary.notes;
  $("#stats").textContent=summary.stats;
  $("#placed").innerHTML=summary.parts;
}
function syncDetail() {
  const simple=field("simplified").value==="true";
  const toggle=$("#detail-toggle");
  toggle.setAttribute("aria-pressed",String(simple));
  toggle.title=simple?"Show full façades and window lights":"Switch to simplified view";
  toggle.querySelector("span").textContent=simple?"Simple":"Full";
}
function assign(role,id) {
  if(role==="primary") {
    field(role).value=configs.identify(id);
    keepSize=inSite();
    if(current.id===id) {keepSize=false;return;}
    location.hash="types/"+id;
  } else {
    configs.setSecondary(id, changeSecondary);
    if(id && Number(field("mix").value)===0)field("mix").value=".5";
    if(!id) {field("mix").value="0"; field("plot_types").value="";}
    draw();
  }
}
async function changeSecondary(id) {
  secondaryRequest?.abort();
  const task=secondaryRequest=new AbortController();
  try {
    await configs.resolve(id,task.signal);
    if(!task.signal.aborted) assign("secondary",id);
  } catch(error) {
    if(!task.signal.aborted) progress(error.message,null,true);
  }
}
const previews=references(lib,controls,assign,inSite,()=>{
  const query=geometryParameters();
  query.set("type",current.tab==="types"?current.id:lastType);
  query.set("seed",seed);
  return query;
});
function stopDrawing(notify=true) {
  ++request;
  clearTimeout(timer);
  active?.abort();
  active=null;
  stage?.stop();
  if (notify) previews.close();
  stopButton.disabled=true;
  if(download)$("#download").href=download;
  progress();
  if(notify){
    resume=true;
    $("#retry-preview").hidden=false;
    $("#fitNotice").hidden=false;
    $("#fitNotice").textContent=download?"Stopped. Showing the last completed preview.":"Stopped before the first preview finished.";
  }
}
stopButton.onclick=()=>stopDrawing();
$("#retry-preview").onclick=()=>draw();
document.addEventListener("keydown",event=>{
  if(event.key==="Escape"&&!event.defaultPrevented&&!stopButton.disabled)stopDrawing();
});
$("#detail-toggle").onclick=()=>{
  field("simplified").value=String(field("simplified").value!=="true");
  draw();
};
const gpuPreference = $("#gpu-preference");
function reportAdapter(name) {
  const hint = gpuPreference.value==="high-performance" && /Intel|SwiftShader|software/i.test(name)
    ? " On Windows, try start_library_rtx.bat for the dedicated GPU." : "";
  $("#gpu-status").textContent = name ? `Browser selected: ${name}.${hint}` : "The browser did not report the graphics adapter.";
}
const savedGpuPreference = localStorage.getItem("grammar.gpuPreference");
if (["high-performance", "default", "low-power"].includes(savedGpuPreference)) gpuPreference.value = savedGpuPreference;

function lightingOptions() {
  return {
    on: controls.elements.namedItem("sunlight").checked,
    az: Number(controls.elements.namedItem("sunDirection").value),
    alt: Number(controls.elements.namedItem("sunHeight").value),
    time: Number(controls.elements.namedItem("timeOfDay").value),
  };
}
function timeSunPosition(hours) {
  const night = hours < 6 || hours >= 18;
  const phase = ((hours+18)%12)/12;
  return {az:90+180*phase,alt:(night?44:72)*Math.sin(Math.PI*phase)};
}
function setTimeOfDay() {
  const position=timeSunPosition(+field("timeOfDay").value);
  field("sunDirection").value=Math.round(position.az);
  field("sunHeight").value=Math.round(position.alt);
}
const library=$("#library-content"), picker=$("#library-picker"), search=$("#search");
const portrait=$("#current-portrait"), watchCurrent=portraits(picker);
function updatePortrait(id){
  const family=configs.identify(id);
  const title=types.get(id).title;
  picker.title="Choose building · "+title;
  picker.setAttribute("aria-label",picker.title);
  if(portrait.dataset.portrait==="types/"+family)return;
  portrait.dataset.portrait=portrait.dataset.reference="types/"+family;
  portrait.innerHTML='<img class="portrait" data-static alt="" src="portraits/'+encodeURIComponent(family)+'.webp">'+menuIcon(lib,"types",family);
  watchCurrent();
}
function selectRole(role){
  const id=role==="secondary"?field("secondary").value:current.id;
  for(const button of $("#library-role").children)
    button.setAttribute("aria-pressed",String(button.dataset.role===role));
  for(const row of $("#list").querySelectorAll("button"))
    row.setAttribute("aria-current",String(row.dataset.go==="types/"+configs.identify(id)));
  const selected=$("#list [aria-current=true]");
  for(let d=selected?.closest("details");d;d=d.parentElement.closest("details"))d.open=true;
  selected?.scrollIntoView({block:"nearest"});
}
for(const button of $("#library-role").children)button.onclick=()=>selectRole(button.dataset.role);
function closeLibrary(focus=false){
  if(library.hidden)return;
  library.hidden=true;
  picker.setAttribute("aria-expanded","false");
  sections.open=false;
  previews.close();
  if(focus)picker.focus({preventScroll:true});
}
picker.onclick=()=>{
  if(!library.hidden)return closeLibrary(true);
  closeSettings();
  previews.close();
  library.hidden=false;
  picker.setAttribute("aria-expanded","true");
  search.value="";
  search.dispatchEvent(new Event("input"));
  $("#library-role").hidden=current.tab!=="types" || !inSite();
  if(current.tab==="types")selectRole("primary");
  else $("#list [aria-current=true]")?.scrollIntoView({block:"nearest"});
  search.focus({preventScroll:true});
};
$("#close-library").onclick=()=>closeLibrary(true);
$("#open-atlas").addEventListener("click",()=>closeLibrary());
$("#back-model").onclick=returnToModel;
document.addEventListener("pointerdown",e=>{
  if(!library.contains(e.target) && !picker.contains(e.target))closeLibrary();
});
document.addEventListener("keydown",e=>{
  if(library.hidden || e.key!=="Escape")return;
  e.preventDefault();
  if(sections.open)sections.open=false;
  else closeLibrary(true);
},true);
search.onkeydown=e=>{
  if(!["Enter","ArrowDown"].includes(e.key))return;
  const first=$("#list details[open] button:not([hidden])");
  if(!first)return;
  e.preventDefault();
  if(e.key==="Enter")first.click();
  else first.focus();
};
const settings=$("#tool-settings");
let settingsOwner;
function closeSettings(focus=false){
  settings.hidden=true;
  settingsOwner?.setAttribute("aria-expanded","false");
  if(focus)settingsOwner?.focus();
  settingsOwner=null;
}
function toggleSettings(button,section){
  const wasOpen=settingsOwner===button;
  closeSettings();
  if(wasOpen)return;
  inspector.select(section);
  settingsOwner=button;
  button.setAttribute("aria-expanded","true");
  settings.hidden=false;
  const rect=button.getBoundingClientRect();
  const top=Math.max(8,Math.min(rect.bottom+6,innerHeight-245));
  settings.style.top=top+"px";
  settings.style.maxHeight=(innerHeight-top-10)+"px";
  settings.style.left=Math.max(8,Math.min(rect.right-settings.offsetWidth,innerWidth-settings.offsetWidth-8))+"px";
  $("#inspector").focus({preventScroll:true});
}
const inspector=buildingTools(controls,toggleSettings);
$("#save-render").onclick=e=>toggleSettings(e.currentTarget,"export");
for(const button of document.querySelectorAll(".tool-options,#save-render")){
  button.setAttribute("aria-haspopup","dialog");
  button.setAttribute("aria-controls",settings.id);
  button.setAttribute("aria-expanded","false");
}
$("#close-settings").onclick=()=>closeSettings(true);
document.addEventListener("pointerdown",e=>{
  if(!settings.hidden && !settingsOwner.contains(e.target) && !e.target.closest("#tool-settings,#reference-picker,#reference-tip"))closeSettings();
});
document.addEventListener("keydown",e=>{
  if(e.key==="Escape" && !e.defaultPrevented && !settings.hidden && $("#reference-picker").hidden){
    e.preventDefault();
    closeSettings(true);
  }
},true);
window.addEventListener("resize",()=>closeSettings());
const clock=$("#time-control");
const hours=field("timeOfDay");
function changeTime(value){
  hours.value=((value%24)+24)%24;
  hours.dispatchEvent(new Event("input",{bubbles:true}));
}
let drag, moved=false;
clock.onpointerdown=e=>{
  if(e.button!==0)return;
  clock.setPointerCapture(e.pointerId);
  moved=false;
  drag={y:e.clientY,start:+hours.value};
};
clock.onpointermove=e=>{
  if(!drag)return;
  const steps=Math.round((drag.y-e.clientY)/7);
  if(steps)moved=true;
  if(steps!==drag.steps && moved)changeTime(drag.start+steps*.25);
  drag.steps=steps;
};
clock.onlostpointercapture=()=>{drag=null;};
clock.onclick=e=>{if(!moved || !e.detail)changeTime(+hours.value>=6 && +hours.value<18 ? 21 : 12);};
clock.addEventListener("wheel",e=>{
  if(e.ctrlKey || !e.deltaY)return;
  e.preventDefault();
  changeTime(+hours.value-Math.sign(e.deltaY)*.25);
},{passive:false});
clock.onkeydown=e=>{
  if(!["ArrowUp","ArrowDown"].includes(e.key))return;
  e.preventDefault();
  changeTime(+hours.value+(e.key==="ArrowUp" ? .25 : -.25));
};
const sections = $("#sections");
document.addEventListener("click", event => {
  if (!sections.contains(event.target) || event.target.closest("#tabs button")) sections.open = false;
});
sections.addEventListener("keydown", event => {
  if (event.key === "Escape") {
    sections.open = false;
    sections.querySelector("summary").focus();
  }
});
function returnToModel(){
  keepSize=true;
  location.hash="types/"+lastType;
}
$("#aerial").onclick=()=>stage?.look(218,66,1);
$("#street").onclick=()=>stage?.look(215,6,1.16);
const views = $("#street").parentElement;
const sunset=document.createElement("button");
sunset.type="button";
sunset.textContent="Sunset";
sunset.title="Face the evening sun at 17:30 to see the lens flare";
sunset.onclick=()=>{
  if(!stage)return;
  changeTime(17.5);
  stage.interactions++;
  const offset=Math.min(16,stage.viewer.camera.aspect*10);
  stage.look(83+offset,2,1.58);
};
views.append(sunset);
views.classList.add("camera-views");
$(".scene-status .preview-tools").prepend(views);
for (const id of ["aerial","street"]) {
  const button = $("#"+id);
  button.title = button.textContent;
  button.setAttribute("aria-label",button.title);
  button.textContent = id === "street" ? "Street" : "Top";
}
function workspace(){
  const v=stage?.viewer;
  return {version:1,id:current.id,seed,section:$("#inspector").value,tool:$("#tool-groups [aria-pressed=true]").dataset.tool,orient:$("#orient").checked,
    groups:[...controls.querySelectorAll("details")].map(d=>d.open),
    resolution:$("#resolution").value,
    view:v?{position:v.camera.position.toArray(),target:v.controls.target.toArray(),selected:output.ids()}:null,
    values:Object.fromEntries([...controls.elements].filter(e=>e.name).map(e=>[e.name,e.type==="checkbox"?e.checked:e.value]))};
}
$("#saveFile").onclick=()=>save(new Blob([JSON.stringify(workspace())],{type:"application/json"}),"skopje.workspace.json");
$("#openFile").onclick=()=>{
  const input=document.createElement("input");input.type="file";input.accept=".json";
  input.onchange=async()=>{
    try{loadState(JSON.parse(await input.files[0].text()));}
    catch(e){$("#stats").textContent="Cannot load workspace. "+e.message;}
  };input.click();
};
$("#saveDesign").onclick=()=>{
  localStorage.setItem("grammar.design",JSON.stringify(workspace()));
  $("#stats").textContent="Saved in this browser";
};
$("#restoreDesign").onclick=()=>loadState(JSON.parse(localStorage.getItem("grammar.design")||"null"));
function loadState(state){
  if(state&&(!configs.identify(state.id)||!state.values||!Number.isInteger(state.seed)||state.version>1||
    (state.view&&(!Array.isArray(state.view.selected)||![state.view.position,state.view.target].every(p=>Array.isArray(p)&&p.length===3&&p.every(Number.isFinite))))))throw Error("Invalid design file");
  restore=state;
  if(!restore){ $("#stats").textContent="No saved design yet"; return; }
  if(restore.id===current.id) open();
  else location.hash="types/"+restore.id;
};

function showType(id) {
  const t = types.get(id);
  const member=t.members?.find(m=>m.id===id);
  controls.levels.min=member ? t.limit[0] : 1;
  controls.levels.max=member ? t.limit[1] : 50;
  const storeys=$('.vertical-control[data-field="levels"]');
  $("#novo-address")?.remove();
  if(member){
    // A previous site sketch should not hide a newly opened survey model.
    if(!restore && !inSite() && id!==lastType) field("simplified").value="false";
    const label=document.createElement("label"), menu=document.createElement("select");
    label.id="novo-address";
    label.textContent=(t.neighbourhood || "Survey")+(member.inferred?" · inferred":" · survey");
    for(const m of t.members) menu.add(new Option(m.label,m.id));
    menu.value=id;
    menu.title=member.note+" · OSM "+member.osm;
    menu.onchange=()=>{keepSize=false;location.hash="types/"+menu.value;};
    label.append(menu);
    storeys.before(label);
    if(!inSite() && !types.get(lastType)?.members) inspector.select("shape");
    if(!controls.dataset.ready) inspector.select("shape");
  }
  configs.show(id,next=>{
    keepSize=!member;
    location.hash="types/"+next;
  });
  $("#scene-title").textContent = $("#scene-title").title = member ? types.get(configs.identify(id)).title+" · "+member.label : t.title;
  $("#type-info").open = false;
  const rows = [["Period", eras.get(t.era)], ["Use", t.class && plain(t.class)], ["Storeys", t.levels.join(" to ")], ["Based on", t.like && `<button ${go("types", t.like)}>${esc(types.get(t.like)?.title)}</button>`],
    ["Front wall", wall(t.front)], ["Side walls", wall(t.side)], ["Back wall", wall(t.back)], ["Roof", t.roof && esc([t.roof].flat().map(plain).join(", "))],
    ["Colours", t.colors && Object.entries(t.colors).map(([k, c]) => `<span class="swatch" style="background:${colour(c)}"></span>${esc(plain(k))}`).join(" &nbsp; ")]];
  const parts = Object.keys(lib.parts).filter((p) => (t.components ? t.components.includes(p) : lib.parts[p].used?.includes(id)) && !p.startsWith("generic"));
  $("#detail").innerHTML = `<h2>${esc(t.title)}</h2><p class="soft">${t.source === "v1" ? `Learned from ${t.learned_from || "no"} photographed building${t.learned_from === 1 ? "" : "s"}.` : "Written from general knowledge of the type, not measured from photos."}</p>
    <table>${rows.filter((r) => r[1]).map(([k, v]) => `<tr><th>${k}</th><td>${v}</td></tr>`).join("")}</table>
    <h3>Parts it uses</h3>${parts.length ? chips("parts", parts, partName) : "<p class='soft'>Only generic parts.</p>"}<h3>Placed in this view</h3><div id="placed" class="soft">Nothing yet. Raise “Changes by residents” or turn on surroundings.</div>`;
  if(member) $("#detail").innerHTML=`<h2>${esc(member.label)}</h2>
    <p>${esc(t.neighbourhood || "Survey")} · OSM ${esc(member.osm)} · ${member.inferred?"Context reconstruction":"Survey reconstruction"}</p>
    <p>${esc(member.note)}</p><p class="soft">Original · ${t.levels[0]} storeys · ${t.size.join(" × ")} m</p><div id="placed" hidden></div>`;
  if((!keepSize && (member || !inSite())) || !controls.dataset.ready) usual(t);
  lastType=id;
  updatePortrait(id);
  controls.dataset.ready="true";
  keepSize=false;
  if(restore){
    configs.setSecondary(restore.values.secondary,changeSecondary);
    seed=restore.seed;
    pendingView=restore.view;
    if(restore.groups)controls.querySelectorAll("details").forEach((d,i)=>d.open=!!restore.groups[i]);
    if(restore.resolution)$("#resolution").value=restore.resolution;
    field("single_access").checked=field("single_access").defaultChecked;
    field("parking_ratio").value=restore.values.parking_ratio??field("parking_ratio").defaultValue;
    field("plot_types").value=restore.values.plot_types||"";
    field("placement").value=restore.values.placement||"random";
    field("skyline").value=restore.values.skyline||"avenue";
    field("district_rows").value=restore.values.district_rows||1;
    field("district_fit").value=restore.values.district_fit||"adaptive";
    for(const [name,value] of Object.entries(restore.values)){
      const e=controls.elements.namedItem(name);
      if(e) e[e.type==="checkbox"?"checked":"value"]=value;
    }
    $("#orient").checked=restore.orient;
    inspector.select(restore.tool || "structure");
    inspector.select(restore.section);
    restore=null;
  }
  field("primary").value=configs.identify(id);
  decorate(lib,controls);
  draw();
}
const wall = (w) => w && `<code>${esc(w.pattern)}</code>${w.ground ? `<br><small>Ground floor: ${esc(plain(w.ground))}</small>` : ""}${w.crown ? `<br><small>Top: ${esc(plain(w.crown))}</small>` : ""}`;

function usual(t) {
  controls.levels.value = Math.round((t.levels[0] + t.levels.at(-1)) / 2);
  controls.width.value = Math.round(t.size[0]);
  controls.depth.value = Math.round(t.size[1]);
}
function labels() {
  inspector.sync();
  const manual = Boolean(field("plot_types").value && field("pattern").value && field("secondary").value);
  $("#automatic-mix").hidden = !manual;
  for (const key of ["placement","mix"]) field(key).closest("label").hidden=manual;
  const c = controls;
  for(const field of controls.querySelectorAll("input[type=range]")) {
    if (field.name !== "timeOfDay") field.nextElementSibling.value = field.value;
  }
  c.levels.nextElementSibling.value = c.levels.value;
  for (const k of ["width", "depth"]) c[k].nextElementSibling.value = `${c[k].value} m`;
  c.changes.nextElementSibling.value = ["none", "few", "typical", "many", "very many"][Math.round(c.changes.value)];
  field("mix").nextElementSibling.value=Math.round(+field("mix").value*100)+"%";
  field("parking_ratio").nextElementSibling.value=(+field("parking_ratio").value).toFixed(2);
  lightingLabels();
}
function lightingLabels(){
  for(const name of ["sunDirection","sunHeight"]){
    const input=field(name);
    input.nextElementSibling.value=input.value;
  }
  const time = Number(hours.value), hour = Math.floor(time), minute = Math.round((time - hour) * 60);
  const night=time<6 || time>=18;
  $("#lightDescription").textContent=(night?"Moon":"Sun")+" at "+field("sunHeight").value+"° · "+(night?"Window lights appear in Full view":"Scroll the clock to change the time");
  clock.querySelector("span").textContent=$("#timeLabel").value = `${String(hour).padStart(2, "0")}:${String(minute).padStart(2, "0")}`;
  clock.setAttribute("aria-label","Time of day "+$("#timeLabel").value+". Click for day or night. Use up and down arrows to adjust.");
}
async function draw() {
  clearTimeout(timer);
  if(current.tab!=="types") return;
  labels();
  stopDrawing(false);
  resume=false;
  $("#retry-preview").hidden=true;
  previews.sync();
  syncDetail();
  stopButton.disabled=false;
  const mine = ++request, id = current.id;
  progress("Generating geometry…");
  const query=parameters();
  query.set("type",id);
  query.set("seed",seed);
  if(completed?.key===query.toString() && download && stage?.lastShow) {
    displaySummary(completed);displayMix(completed.mix);plots.fitted(completed.layout);applyView();
    stopButton.disabled=true;
    $("#download").href=download;
    progress();
    return;
  }
  active=new AbortController();
  $("#download").removeAttribute("href");
  try {
    if (!stage) {
      stage = new Stage($("#host canvas"), null, gpuPreference.value, true);
      stage.queue.warm();
      const rendererName = stage.getGpuName();
      reportAdapter(rendererName);
    }
    const token=Array.from(crypto.getRandomValues(new Uint8Array(16)),b=>b.toString(16).padStart(2,"0")).join("");
    const signal=active.signal, started=performance.now();
    const area = query.get("district") || query.get("pattern") || (query.has("single_access")?"single-access":"");
    const district=query.get("district");
    const shouldFitCamera = !pendingView && (stage.currentPattern !== area ||
      (!inSite() && configs.identify(stage.currentType)!==configs.identify(id)));
    const controlsVersion=stage.interactions;
    let framed=false;
    const reuseDistrict=district && stage.currentPattern===district && stage.lastShow;
    if(district && !reuseDistrict){
      stage.construction.district(lib,query,shouldFitCamera);
      framed=true;
      progress("District sketch · fitting buildings…");
    }
    let pending=true, revision=0;
    async function watch(){
      if(!pending||mine!==request||signal.aborted)return;
      try{
        const r=await fetch("/api/grammar/preview-progress/"+token+"?since="+revision,{signal,cache:"no-store"});
        const s=await r.json();
        if(!pending || mine!==request || signal.aborted)return;
        if(s.groups?.length){
          if(!reuseDistrict)stage.construction.update(s.groups);
          if(!framed && shouldFitCamera && controlsVersion===stage.interactions && s.extent){
            stage.frameLots(s.extent);
            framed=true;
          }
          revision=s.revision;
        }
        if(s.stage)progress(s.stage+(s.total?" · "+s.done+"/"+s.total:"")+" · "+Math.floor((performance.now()-started)/1000)+" s");
      }catch(error){
        if(!signal.aborted)console.warn("Could not update construction preview",error);
      }
      if(pending)setTimeout(watch,200);
    }
    if(query.get("district")||query.get("pattern"))setTimeout(watch,80);
    const reply = await fetch(`/api/grammar/preview?${query}`, {signal,headers:{"X-Preview-Id":token}}).finally(()=>pending=false);
    if (!reply.ok) throw new Error((await reply.json().catch(()=>({}))).detail || reply.status);
    if (mine !== request) return;
    progress("Receiving geometry…");
    const payload = await reply.blob();
    const data = JSON.parse(await payload.text());
    if (mine !== request || current.tab!=="types") return;
    const source=data.summary.survey_models?.[id];
    if(types.get(id)?.members){
      const simple=query.get("simplified")==="true";
      if(!simple && !inSite() && !data.buildings.some(b=>b.novo?.boxes?.length || b.facades.some(f=>f.pieces?.length)))
        throw Error("Full façade data missing. Restart the RTX launcher to reload the library.");
      const title=$("#scene-title");
      if(!source && !inSite()){
        title.textContent=title.title+" · Old server. Close and reopen start_library_rtx.bat";
      }else title.textContent=title.title+" · "+(simple?"Simple envelope":source==="edited"?"Fitted model + local edits":source==="recipe"?"Regenerated recipe":source==="survey"?"Survey geometry":"Mixed site");
    }
    const parking=data.summary.site?.parking_summary, info=$("#parking-report");
    info.dataset.residents=parking?String(parking.residents):"";
    info.textContent=parking?`≈ ${parking.residents.toLocaleString()} residents · ${parking.households} households · ${parking.provided} / ${parking.requested} spaces · ${parking.lots} lots · ${parking.diagonal} angled rows · ${parking.central} median rows · ${parking.lanes-parking.central-parking.diagonal} parallel rows · ${parking.requested-parking.provided} short`:
      query.get("pattern")?"Parking off":"Enable single-building access to fit parking. Select the building to see estimated demand.";
    info.classList.toggle("shortfall",!!parking&&parking.provided<parking.requested);
    $("#urban-report").textContent=data.summary.layout?`${data.summary.layout.length} plots · ${Math.round(100*data.summary.coverage)}% site coverage · ${data.summary.site.plazas.length} plazas · ${data.summary.site.pedestrian_links.length} paths · ${data.summary.site.crossings.length} crossings`:"";
    progress("Preparing preview…",0);
    const angle=stageAngle(data.buildings);
    const elevation=area?43:24;
    const zoom=area ? .98 : 1.01;
    stage.show(data.buildings, data.summary.site, lightingOptions(), {
      animate:!reuseDistrict && (shouldFitCamera || Boolean(query.get("pattern"))),
      onProgress: ({step})=>{
        if(step>0 && mine===request && current.tab==="types") progress(`Building preview · ${step} of 10`,step);
      },
      onError: error=>{
        if(mine===request) {stopDrawing();progress("Preview failed. "+error.message,null,true);}
      },
      onComplete: () => {
        if (mine !== request || current.tab !== "types") return;
        plots.fitted(data.summary);
        displayMix(data.summary);
        setSitePlan(data.summary.site,data.buildings);
        output.setStats(data.summary.site?.building_stats||data.summary.building_stats||[]);
        stopButton.disabled=true;
        active=null;
        if(download) URL.revokeObjectURL(download);
        // Reuse the JSON object bytes instead of serializing the entire scene twice.
        const header = '{"parameters":'+JSON.stringify(Object.fromEntries(query))+',';
        download=URL.createObjectURL(new Blob([header,payload.slice(1)],{type:"application/json"}));
        $("#download").href=download;
        controls.elements.namedItem("study_face").max=Math.max(...data.buildings.map(b=>b.facades.length-1));
        const adjustments = Object.groupBy(data.summary.adjustments || [], item=>item.id);
        const fixes = Object.entries(adjustments).map(([name,items])=>plain(name.slice(4))+" ×"+items.reduce((n,a)=>n+(a.parts||1),0));
        const notes=[...fixes];
        const primary=data.buildings[0]?.novo;
        if(primary?.rules?.segments && !inSite()){
          const limits=primary.rules.segments;
          const min=limits.minimumPlan;
          const w=Math.max(Number(query.get("width"))||primary.size[0],min[0]);
          const d=Math.max(Number(query.get("depth"))||primary.size[1],min[1]);
          const summary=primary.sections+" section"+(primary.sections===1?"":"s")+" · "+w+" × "+d+" m";
          notes.unshift(summary);
          const title=$("#scene-title");
          title.textContent+=" · "+summary;
          if(adjustments["fit.facing_wall_clearance"])title.textContent+=" · Facing openings restricted";
          if(adjustments["fit.minimum_core_dimensions"] || adjustments["fit.storeys_for_survey_style"])
            title.textContent+=" · Core limit applied";
        }
        if(query.get("simplified")==="true") notes.unshift("Simple preview hides facade edits. Choose full detail to see them.");
        $("#fitNotice").hidden=!notes.length;
        $("#fitNotice").textContent=notes.join(" · ");
        $("#stats").textContent=[query.get("simplified")==="true"?"Simple":"Full",...fixes,data.summary.lots+(data.summary.lots===1?" plot":" plots"), data.buildings.length+(data.buildings.length===1?" volume":" volumes"),
          data.buildings.reduce((n,b)=>n+b.facades.length,0)+" faces", data.summary.exposed_m2+" m² exposed", "Seed "+seed].join(" · ");
        $("#placed").innerHTML = data.changes.length ? data.changes.map(([n, k]) => `${k} × ${esc(changes.get(n)?.title || plain(n.split(".").at(-1)))}`).join(", ") : "Nothing yet. Raise “Changes by residents” or turn on surroundings.";
        applyView();
        stage.currentType = id;
        stage.currentPattern = area;
        const {plot_rings, secondary_plots, pattern, district, layout} = data.summary;
        completed={key:query.toString(),mix:{plot_rings,secondary_plots,pattern},layout:{district,layout},notes:$("#fitNotice").textContent,stats:$("#stats").textContent,parts:$("#placed").innerHTML};
        progress("Preview ready · 10 of 10",10);
        hideProgress=setTimeout(()=>progress(),220);
      },
    });
    if(!framed && shouldFitCamera && controlsVersion===stage.interactions) stage.look(angle,elevation,zoom,stage.previewBounds);

  } catch (error) {
    if(error.name==="AbortError") return;
    if (mine === request) {stopDrawing();progress("Could not build this design. "+error.message,null,true);}
    console.error(error);
  }
}
function stageAngle(buildings) {
  const front = buildings.flatMap((b) => b.facades).reduce((a, f) => (f.length > a.length ? f : a));
  return (Math.atan2(front.normal[0], front.normal[1]) * 180) / Math.PI + 30;
}

function picture(id) {
  const cell = lib.shapes.cells[id];
  const boxes = (cell?.parts || []).filter((p) => p.slice(1, 5).every(Number.isFinite));
  if (!boxes.length) return "";
  const w = Number(cell.width) || Math.max(...boxes.map((b) => b[1] + b[3])), h = Math.max(3, ...boxes.map((b) => b[2] + b[4])), s = 70;
  const fill = (c) => colour(c) || colour(lib.shapes.palette[c]) || "#b9bdb9";
  return `<svg width="${w * s}" height="${h * s}" viewBox="0 0 ${w} ${h}" role="img" aria-label="Front view"><rect width="${w}" height="${h}" fill="${fill("wall")}"/>${
    boxes.map((b) => `<rect x="${b[1]}" y="${h - b[2] - b[4]}" width="${b[3]}" height="${b[4]}" fill="${fill(b[7])}" stroke="#0003" stroke-width=".012"/>`).join("")}</svg><p class="soft">Front view, ${w.toFixed(1)} m wide. Recesses and balconies look flat here.</p>`;
}
const WORDS = { "next-to": "stands next to", replaces: "replaces", "merges-with": "merges with", "splices-into": "can be spliced into", implies: "usually brings", excludes: "never together with", requires: "needs", "inherits-from": "based on" };
const TINT = { "next-to": "#5d7f93", replaces: "#b0722f", "merges-with": "#5f8a5a", "splices-into": "#5f8a5a", implies: "#7b6796", excludes: "#b23a2f", requires: "#7b6796" };

function graph(id) {
  const links = lib.edges.filter((e) => e.a === id || e.b === id).sort((a, b) => (b.weight ?? b.used / 20) - (a.weight ?? a.used / 20));
  if (!links.length) return "<p class='soft'>No links recorded for this part.</p>";
  const shown = links.slice(0, 14), R = 170, W = 860, H = 470;
  const nodes = shown.map((e, k) => {
    const a = (2 * Math.PI * (k + 0.5)) / shown.length - Math.PI / 2, x = W / 2 + R * 1.25 * Math.cos(a), y = H / 2 + R * Math.sin(a), other = e.a === id ? e.b : e.a;
    const right = x >= W / 2;
    return `<g ${other in lib.parts ? go("parts", other) : ""}><line x1="${W / 2}" y1="${H / 2}" x2="${x}" y2="${y}" stroke="${TINT[e.kind] || "#888"}" stroke-width="${1 + 4 * (e.weight ?? Math.min(1, (e.used || 4) / 12))}" ${e.kind === "excludes" ? 'stroke-dasharray="6 5"' : ""}/>
      <circle cx="${x}" cy="${y}" r="7" fill="${TINT[e.kind] || "#888"}"/><text x="${x + (right ? 12 : -12)}" y="${y + 4}" text-anchor="${right ? "start" : "end"}">${esc(short(partName(other)))}<title>${esc(partName(other))}</title></text></g>`;
  });
  const kinds = [...new Set(shown.map((e) => e.kind))];
  return `<svg viewBox="0 0 ${W} ${H}" width="${W}">${nodes.join("")}<circle cx="${W / 2}" cy="${H / 2}" r="11" fill="var(--ink)"/></svg>
    <p class="soft">${kinds.map((k) => `<span class="swatch" style="background:${TINT[k]}"></span>${WORDS[k]}`).join(" &nbsp; ")}${links.length > 14 ? ` &nbsp; Strongest 14 of ${links.length} links.` : ""}</p>`;
}
function showPart(id) {
  const p = lib.parts[id], used = p.used || [];
  const strip = lib.shapes.strips[id], under = Object.entries(lib.levels).filter(([, v]) => v.includes(p.level)).map(([k]) => k);
  const facts = [["Level", plain(p.level)], ["Can sit in", lib.levels[p.level]?.join(", ") || "nothing, it is the top"], ["Can hold", under.join(", ") || "nothing, it is the smallest"],
    ["Only in", p.gate?.era?.map((e) => eras.get(e)).join(", ")], ["Made of", strip && (strip.cell || strip.cells || strip.pattern || "").toString().replace(/,/g, ", ")], ...Object.entries(p.constraints || {}).map(([k, v]) => [`Limit: ${plain(k)}`, Array.isArray(v) && v.length === 2 ? `${v[0]} to ${v[1]} m` : typeof v === "object" ? JSON.stringify(v) : v])];
  $("#detail").innerHTML = `<h2>${esc(capital(partName(id)))}</h2><p><code>${esc(id)}</code></p>${picture(id)}<table>${facts.filter((f) => f[1]).map(([k, v]) => `<tr><th>${k}</th><td>${esc(v)}</td></tr>`).join("")}</table>
    <h3>How it combines</h3>${graph(id)}<h3>Families using this part by default</h3>${used.length ? chips("types", used, (t) => types.get(t)?.title || t) : "<p class='soft'>None directly. It may still appear in another configuration.</p>"}`;
}
let era = "";
function showChoice(id) {
  const open = lib.choices[id].filter((o) => !era || !o.gate?.era || o.gate.era.includes(era)), sum = open.reduce((n, o) => n + o.weight, 0);
  $("#detail").innerHTML = `<h2>${capital(id)}</h2><p class="soft">What may fill this place, and how likely each is. The weights are first estimates, not counts from Skopje.</p>
    <p><label>Period <select id="era" title="Limit the listed choices to ones allowed in a selected architectural period."><option value="">Any</option>${lib.eras.map((e) => `<option value="${e.id}" ${e.id === era ? "selected" : ""}>${esc(e.title)}</option>`).join("")}</select></label></p>
    <table>${open.sort((a, b) => b.weight - a.weight).map((o) => `<tr><td><button ${go("parts", o.type)}>${esc(partName(o.type))}</button></td><td>${Math.round((100 * o.weight) / sum)}%</td><td style="width:45%"><div class="bar" style="width:${(100 * o.weight) / sum}%"></div></td></tr>`).join("") || "<tr><td>Nothing fits this period.</td></tr>"}</table>`;
  $("#era").onchange = (e) => { era = e.target.value; showChoice(id); };
}
function showChange(id) {
  const c = changes.get(id), list = (v) => v && [v].flat().map((x) => changes.get(x)?.title || plain(x)).join(", ");
  const facts = [["Goes on", list(c.on)], ["Decided per", c.scope && plain(c.scope)], ["How often", c.rate != null && `${Math.round(c.rate * 100)}% before period and intensity (estimate)`], ["Periods", c.era && [c.era].flat().map((e) => eras.get(e) || e).join(", ")], ["Not with", list(c.excludes)], ["Needs", list(c.requires || c.needs)]];
  $("#detail").innerHTML = `<h2>${esc(capital(c.title))}</h2><table>${facts.filter((f) => f[1]).map(([k, v]) => `<tr><th>${k}</th><td>${esc(typeof v === "object" ? JSON.stringify(v) : v)}</td></tr>`).join("")}
    ${c.colours.length ? `<tr><th>Colours</th><td>${c.colours.filter(Array.isArray).map((x) => `<span class="swatch" style="background:${colour(x)}"></span>`).join("")}</td></tr>` : ""}</table>`;
}
function showAround(id) {
  const a = lib.surroundings[id], boxes = (a.boxes || []).filter((b) => ["y", "h", "a"].every((k) => Number.isFinite(b[k])));
  $("#detail").innerHTML = `<h2>${esc(capital(id.split(".")[1]))}</h2><table><tr><th>Placed</th><td>${esc(plain(a.at || "around the building"))}</td></tr>${a.rate != null ? `<tr><th>How often</th><td>${Math.round(a.rate * 100)}% (estimate)</td></tr>` : ""}${a.length ? `<tr><th>Length</th><td>${a.length} m</td></tr>` : ""}<tr><th>Boxes</th><td>${boxes.length || "repeated along its length"}</td></tr></table><p class="soft">Turn on “Surroundings” under a building type to see these in 3D.</p>`;
}
function showOperation(id) {
  const o = lib.operations.find((x) => x.name === id);
  $("#detail").innerHTML = `<h2>${esc(capital(id))}</h2><p>${esc(o.does)}</p>${o.arguments.length ? `<h3>Settings</h3><p>${o.arguments.map((a) => `<code>${esc(a)}</code>`).join(", ")}</p>` : ""}`;
}

function renderList(tab, preserve=false) {
  const list = $("#list");
  const position = list.scrollTop;
  const expandedGroups = new Set([...list.querySelectorAll("details[open]")].map(d=>d.firstChild.firstChild.textContent));
  list.innerHTML = TABS[tab].groups().map(g => groupHtml(g,tab)).join("");
  if (preserve) {
    for (const fold of list.querySelectorAll("details")) {
      fold.open = expandedGroups.has(fold.firstChild.firstChild.textContent);
    }
    const selected = tab === "types" ? configs.identify(current.id) : current.id;
    for (const row of list.querySelectorAll("button")) {
      row.setAttribute("aria-current", row.dataset.go === tab + "/" + selected);
    }
    if ($("#search").value) $("#search").dispatchEvent(new Event("input"));
    list.scrollTop = position;
  }
  watchPortraits();
}

// Families come from the compiled catalog. Fitted selections are published separately.
let checking = false, catalogTag = answer.headers.get("etag");
async function refreshCatalog() {
  if (checking || document.hidden || !current.tab) return;
  checking = true;
  const route = routeRequest;
  try {
    if (current.tab === "reviewed") {
      const response = await fetch("/atlas/fit-library",{cache:"no-store"});
      if (!response.ok) return;
      const rows = await response.json();
      if (route !== routeRequest || JSON.stringify(rows) === JSON.stringify(reviewed)) return;
      reviewed = rows;
      if (!rows.some(row => String(row.id) === current.id)) return open();
      renderList("reviewed", true);
    } else {
      const headers = catalogTag ? {"If-None-Match":catalogTag} : {};
      const response = await fetch("/api/grammar/library",{headers,cache:"no-store"});
      if (!response.ok) return;
      const catalog = await response.json();
      const additions = catalog.types.filter(t=>!types.has(t.id));
      for (const t of additions) {
        lib.types.push(t);
        types.set(t.id,t);
        for (const role of ["primary","secondary"]) field(role).add(new Option(t.title,t.id));
      }
      catalogTag = response.headers.get("etag");
      if (additions.length && current.tab === "types") renderList("types",true);
    }
  } catch (error) {
    console.warn("Library refresh will retry",error);
  } finally {
    checking = false;
  }
}
setInterval(refreshCatalog,30000);
window.addEventListener("focus",refreshCatalog);
document.addEventListener("visibilitychange",refreshCatalog);

async function open() {
  routeRequest?.abort();
  secondaryRequest?.abort();
  const task=routeRequest=new AbortController();
  let [tab, id] = decodeURIComponent(location.hash.slice(1)).split("/");
  reviewViewer?.dispose();reviewViewer=null;
  if(tab==="reviewed"){
    try{
      const answer=await fetch("/atlas/fit-library",{signal:task.signal,cache:"no-store"});
      reviewed=answer.ok?await answer.json():[];
    }catch{reviewed=[];}
    if(task.signal.aborted)return;
  }
  if (!(tab in TABS)) tab = "types";
  const flat = TABS[tab].groups().flatMap(([, items]) => items.flatMap((i) => (Array.isArray(i[1]) ? i[1] : [i])));
  if (!flat.some((i) => i[0] === id) && !(tab==="types" && configs.identify(id))) id = flat[0][0];
  if(tab==="types" && (!types.has(id) || restore?.values.secondary)) {
    stopDrawing(false);
    progress("Loading configuration…");
    try {
      await configs.resolve(id,task.signal);
      if(restore?.values.secondary) await configs.resolve(restore.values.secondary,task.signal);
    } catch(error) {
      if(!task.signal.aborted) {restore=null;progress(error.message,null,true);}
      return;
    }
    if(task.signal.aborted)return;
  }
  if (tab !== current.tab || tab==="reviewed") {
    $("#search").value = "";
    $("#search").placeholder = "Search " + TABS[tab].title.toLowerCase();
    $("#no-results").hidden = true;
    sections.querySelector("summary").innerHTML = menuIcon(lib,tab) + esc(TABS[tab].title);
    renderList(tab);
    $("#tabs").innerHTML = Object.entries(TABS).map(([k, t]) => `<button data-go="${k}/" aria-current="${k === tab}" title="Browse ${esc(t.title.toLowerCase())}">${menuIcon(lib,k)}${t.title}</button>`).join("");
  }
  previews.close();
  if(tab!=="types") stopDrawing(false);
  current = { tab, id };
  $("#stage").hidden = tab !== "types";
  $("#detail-navigation").hidden=tab==="types";
  (tab==="types"?$(".scene-heading"):$("#detail-navigation")).prepend(picker);
  $("#library-role").hidden=tab!=="types" || !inSite();
  $("#main").classList.toggle("library-detail-mode", tab !== "types");
  $("#layout").classList.toggle("detail-mode", tab !== "types");
  closeSettings();
  $("#type-info").open = tab !== "types";
  $("#list").querySelectorAll("button").forEach((b) => {
    const on = b.dataset.go === `${tab}/${tab==="types" ? configs.identify(id) : id}`;
    b.setAttribute("aria-current", on);
    if (on) {
      for (let d = b.closest("details"); d; d = d.parentElement.closest("details")) d.open = true;
      b.scrollIntoView({ block: "nearest" });
    }
  });
  $("main").scrollTop = 0;
  TABS[tab].show(id);
  for (const link of $("#detail").querySelectorAll("[data-go]")) {
    if (!link.title) link.title = `Open ${link.textContent.trim()} in the library`;
  }

}
document.addEventListener("click",e=>{
  const button=e.target.closest("[data-go]");
  if(!button)return;
  const [tab,id]=button.dataset.go.split("/");
  if(button.closest("#list")){
    const secondary=!$("#library-role").hidden && $("#library-role [data-role=secondary]").getAttribute("aria-pressed")==="true";
    closeLibrary(true);
    if(tab==="types" && current.tab==="types"){
      const target=button.dataset.address || id;
      if(secondary)changeSecondary(target);
      else if(button.dataset.address || configs.identify(current.id)!==id)assign("primary",target);
      return;
    }
  }
  if(tab==="types" && !id) {
    if(current.tab!=="types")returnToModel();
    return;
  }
  if(tab==="types" && id && current.tab==="types" && previews.inspect(button,id))return;
  location.hash=button.dataset.go;
});
$("#search").oninput = (e) => {
  const q = e.target.value.trim().toLowerCase();
  const terms=q.split(/\s+/);
  $("#list").scrollTop=0;
  $("#list").querySelectorAll("button").forEach(b=>{
    const id=b.dataset.go.split("/")[1];
    const type=types.get(id);
    delete b.dataset.address;
    if(type?.members){
      const base=(type.neighbourhood+" "+type.title).toLowerCase();
      const matches=type.members.filter(m=>{
        const text=base+" "+m.label.toLowerCase();
        return terms.every(term=>/^\d+$/.test(term)
          ? text.split(/\D+/).includes(term) || m.osm===term : text.includes(term));
      });
      b.hidden=!matches.length;
      if(q && matches.length===1)b.dataset.address=matches[0].id;
    }else{
      const text=(b.textContent+" "+plain(id)).toLowerCase();
      b.hidden=!terms.every(term=>text.includes(term));
    }
  });
  [...$("#list").querySelectorAll("details")].reverse().forEach((d) => {
    d.hidden = !d.querySelector("button:not([hidden])");
    if (q) {
      if (!d.hasAttribute("data-expanded")) d.dataset.expanded = String(d.open);
      d.open = true;
    } else if (d.hasAttribute("data-expanded")) {
      d.open = d.dataset.expanded === "true" || !!d.querySelector('[aria-current=true]');
      delete d.dataset.expanded;
    }
  });
  $("#no-results").hidden = !!$("#list button:not([hidden])");
};
controls.oninput = (event) => {
  if(event.target.id==="resolution")return;
  const key=event.target.name;
  if (["repeat","placement","mix"].includes(key)) field("plot_types").value="";
  if (["pattern","district","repeat","secondary"].includes(key)) {
    $("#mix-plan").textContent="Updating plot layout…";
  }
  if(key==="primary" || key==="secondary") {
    if(event.type==="input")assign(key,event.target.value);
    return;
  }
  if (["timeOfDay", "sunDirection", "sunHeight", "sunlight"].includes(key)) {
    if(key==="timeOfDay")setTimeOfDay();
    lightingLabels();
    stage?.daylight(lightingOptions());
    return;
  }
  previews.sync();
  syncDetail();
  labels();
  clearTimeout(timer);
  stopButton.disabled=false;
  const pickingPlan=key==="district" || key==="pattern";
  timer=setTimeout(draw,pickingPlan ? 0 : field("district").value ? 350 : 220);
};
controls.onchange = controls.oninput;
controls.onsubmit = (e) => e.preventDefault();
gpuPreference.onchange = () => {
  localStorage.setItem("grammar.gpuPreference", gpuPreference.value);
  $("#gpu-status").textContent = "Recreating the viewer with the browser's new GPU preference…";
  if (!stage) {
    $("#gpu-status").textContent = "Preference saved. The viewer will request this graphics mode when it opens.";
    return;
  }
  stopDrawing(false);
  stopButton.disabled=false;
  progress("Reopening preview…");
  stage.setGpuPreference(gpuPreference.value, {
    onReady: (rendererName) => {
      stopButton.disabled=true;
      progress();
      reportAdapter(rendererName);
    },
  });
};
$("#gpu-preference").title = "Request high-performance, browser-default, or power-saving graphics. Browsers do not let pages enumerate or force a named physical GPU; Windows graphics settings may still choose the adapter.";
$("#again").onclick = () => { seed = (seed+1)%10000; if (controls.changes.value === "0") controls.changes.value = 2; draw(); };
$("#usual").onclick = () => { usual(types.get(current.id)); draw(); };
window.onhashchange = open;
labels();
open();
