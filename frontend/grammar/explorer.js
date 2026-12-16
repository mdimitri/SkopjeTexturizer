import { designer } from "./designer.js";
import { Stage } from "./stage.js";

const $ = (s) => document.querySelector(s);
const esc = (v) => String(v ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const plain = (v) => String(v).replace(/_/g, " ");
const short = (v) => (v.length > 30 ? `${v.slice(0, 29).trimEnd()}…` : v);
const capital = (v) => plain(v).replace(/^./, (c) => c.toUpperCase());

$("#busy").textContent = "Loading the library…";
const answer = await fetch("/api/grammar/library").catch(() => null);
if (!answer?.ok) {
  $("#detail").innerHTML = "<h2>The library did not load</h2><p>Restart the app with <code>run.py</code> and open the library again.</p>";
  throw new Error("library not available");
}
const lib = await answer.json();
$("#busy").textContent = "";
const types = new Map(lib.types.map((t) => [t.id, t]));
const changes = new Map(lib.changes.map((c) => [c.id, c]));
const eras = new Map(lib.eras.map((e) => [e.id, e.title]));
const partName = (id) => lib.parts[id]?.title || plain(id.split(".").at(-1));
const go = (tab, id) => `data-go="${tab}/${esc(id)}"`;
const chips = (tab, ids, name) => `<div class="chips">${ids.map((i) => `<button ${go(tab, i)}>${esc(name(i))}</button>`).join("")}</div>`;
const colour = (c) => (Array.isArray(c) ? `rgb(${c.join()})` : null);

// Each tab: groups of [id, name] for the list, and what to show for one of them.
const by = (items, key) => Object.entries(Object.groupBy(items, key));
const TABS = {
  types: {
    title: "Building types",
    groups: () => by(lib.types, (t) => t.group).map(([g, ts]) => [g === "from_v1" ? "Learned from photographed buildings" : capital(g), ts.map((t) => [t.id, `${t.number}. ${t.title}`])]),
    show: showType,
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
        controls.elements.namedItem("pattern").value=id;
        controls.elements.namedItem("simplified").value=String(simple);
        $("#district").open=true;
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
  return `<details ${depth ? "" : "open"}><summary>${esc(name)} <small>${count}</small></summary>${inner}</details>`;
}
const itemHtml = ([id, name], tab) => `<button ${go(tab, id)}>${esc(name)}</button>`;

let stage, current = {}, seed = 1, request = 0, timer;
const controls = $("#controls");
const parameters = designer(controls,lib,(reroll=false)=>{ if(reroll) seed=(seed+1)%10000; draw(); });
let active, download, restore, lastType=lib.types[0].id, keepSize=false;
function returnToModel(){
  keepSize=true;
  location.hash="types/"+lastType;
}
$("#aerial").onclick=()=>stage?.look(218,66,1);
$("#street").onclick=()=>stage?.look(215,12,1.1);
$("#saveDesign").onclick=()=>{
  localStorage.setItem("grammar.design",JSON.stringify({id:current.id,seed,orient:$("#orient").checked,
    values:Object.fromEntries([...controls.elements].filter(e=>e.name).map(e=>[e.name,e.type==="checkbox"?e.checked:e.value]))}));
  $("#stats").textContent="Saved in this browser";
};
$("#restoreDesign").onclick=()=>{
  restore=JSON.parse(localStorage.getItem("grammar.design")||"null");
  if(!restore){ $("#stats").textContent="No saved design yet"; return; }
  if(restore.id===current.id) showType(current.id);
  else location.hash="types/"+restore.id;
};

function showType(id) {
  const t = types.get(id);
  const rows = [["Period", eras.get(t.era)], ["Use", t.class && plain(t.class)], ["Storeys", t.levels.join(" to ")], ["Based on", t.like && `<button ${go("types", t.like)}>${esc(types.get(t.like)?.title)}</button>`],
    ["Front wall", wall(t.front)], ["Side walls", wall(t.side)], ["Back wall", wall(t.back)], ["Roof", t.roof && esc([t.roof].flat().map(plain).join(", "))],
    ["Colours", t.colors && Object.entries(t.colors).map(([k, c]) => `<span class="swatch" style="background:${colour(c)}"></span>${esc(plain(k))}`).join(" &nbsp; ")]];
  const parts = Object.keys(lib.parts).filter((p) => lib.parts[p].used?.includes(id) && !p.startsWith("generic"));
  $("#detail").innerHTML = `<h2>${esc(t.title)}</h2><p class="soft">${t.source === "v1" ? `Learned from ${t.learned_from || "no"} photographed building${t.learned_from === 1 ? "" : "s"}.` : "Written from general knowledge of the type, not measured from photos."}</p>
    <table>${rows.filter((r) => r[1]).map(([k, v]) => `<tr><th>${k}</th><td>${v}</td></tr>`).join("")}</table>
    <h3>Parts it uses</h3>${parts.length ? chips("parts", parts, partName) : "<p class='soft'>Only generic parts.</p>"}<h3>Placed in this view</h3><div id="placed" class="soft">Nothing yet. Raise “Changes by residents” or turn on surroundings.</div>`;
  if(!keepSize || !controls.dataset.ready) usual(t);
  lastType=id;
  controls.dataset.ready="true";
  keepSize=false;
  if(restore){
    seed=restore.seed;
    for(const [name,value] of Object.entries(restore.values)){
      const e=controls.elements.namedItem(name);
      if(e) e[e.type==="checkbox"?"checked":"value"]=value;
    }
    $("#orient").checked=restore.orient;
    restore=null;
  }
  draw();
}
const wall = (w) => w && `<code>${esc(w.pattern)}</code>${w.ground ? `<br><small>Ground floor: ${esc(plain(w.ground))}</small>` : ""}${w.crown ? `<br><small>Top: ${esc(plain(w.crown))}</small>` : ""}`;

function usual(t) {
  controls.levels.value = Math.round((t.levels[0] + t.levels.at(-1)) / 2);
  controls.width.value = Math.round(t.size[0]);
  controls.depth.value = Math.round(t.size[1]);
}
function labels() {
  const c = controls;
  for(const field of controls.querySelectorAll("input[type=range]")) field.nextElementSibling.value=field.value;
  c.levels.nextElementSibling.value = c.levels.value;
  for (const k of ["width", "depth"]) c[k].nextElementSibling.value = `${c[k].value} m`;
  c.changes.nextElementSibling.value = ["none", "few", "typical", "many", "very many"][Math.round(c.changes.value)];
}
async function draw() {
  clearTimeout(timer);
  if(current.tab!=="types") return;
  labels();
  const mine = ++request, id = current.id, c = controls;
  $("#busy").textContent = "Building…";
  const query=parameters();
  query.set("type",id);
  query.set("seed",seed);
  active?.abort();
  active=new AbortController();
  $("#download").removeAttribute("href");
  try {
    const reply = await fetch(`/api/grammar/preview?${query}`, {signal:active.signal});
    if (!reply.ok) throw new Error((await reply.json().catch(()=>({}))).detail || reply.status);
    const data = await reply.json();
    if (mine !== request || current.tab!=="types") return;
    if(download) URL.revokeObjectURL(download);
    download=URL.createObjectURL(new Blob([JSON.stringify({parameters:Object.fromEntries(query),...data})],{type:"application/json"}));
    $("#download").href=download;
    controls.elements.namedItem("study_face").max=Math.max(...data.buildings.map(b=>b.facades.length-1));
    $("#stats").textContent=[data.summary.lots+(data.summary.lots===1?" plot":" plots"), data.buildings.length+(data.buildings.length===1?" volume":" volumes"),
      data.buildings.reduce((n,b)=>n+b.facades.length,0)+" faces", data.summary.exposed_m2+" m² exposed", "Seed "+seed].join(" · ");
    stage ??= new Stage($("#host canvas"));
    stage.show(data.buildings,data.summary.site,{on:c.sunlight.checked,az:c.sunDirection.value,alt:c.sunHeight.value});
    stage.look(stageAngle(data.buildings), c.pattern.value ? 43 : 24, c.pattern.value ? .98 : 1.01);
    $("#busy").textContent = "";
    $("#placed").innerHTML = data.changes.length ? data.changes.map(([n, k]) => `${k} × ${esc(changes.get(n)?.title || plain(n.split(".").at(-1)))}`).join(", ") : "Nothing yet. Raise “Changes by residents” or turn on surroundings.";
  } catch (error) {
    if(error.name==="AbortError") return;
    if (mine === request) $("#busy").textContent = "Could not build this design. "+error.message;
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
    <h3>How it combines</h3>${graph(id)}<h3>Building types that use it</h3>${used.length ? chips("types", used, (t) => types.get(t)?.title || t) : "<p class='soft'>None directly. It may still appear inside a larger part.</p>"}`;
}
let era = "";
function showChoice(id) {
  const open = lib.choices[id].filter((o) => !era || !o.gate?.era || o.gate.era.includes(era)), sum = open.reduce((n, o) => n + o.weight, 0);
  $("#detail").innerHTML = `<h2>${capital(id)}</h2><p class="soft">What may fill this place, and how likely each is. The weights are first estimates, not counts from Skopje.</p>
    <p><label>Period <select id="era"><option value="">Any</option>${lib.eras.map((e) => `<option value="${e.id}" ${e.id === era ? "selected" : ""}>${esc(e.title)}</option>`).join("")}</select></label></p>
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

function open() {
  let [tab, id] = decodeURIComponent(location.hash.slice(1)).split("/");
  if (!(tab in TABS)) tab = "types";
  const flat = TABS[tab].groups().flatMap(([, items]) => items.flatMap((i) => (Array.isArray(i[1]) ? i[1] : [i])));
  if (!flat.some((i) => i[0] === id)) id = flat[0][0];
  if (tab !== current.tab) {
    $("#search").value = "";
    $("#list").innerHTML = TABS[tab].groups().map((g) => groupHtml(g, tab)).join("");
    $("#tabs").innerHTML = Object.entries(TABS).map(([k, t]) => `<button data-go="${k}/" aria-current="${k === tab}">${t.title}</button>`).join("");
  }
  if(tab!=="types"){
    active?.abort();
    clearTimeout(timer);
  }
  current = { tab, id };
  $("#stage").hidden = tab !== "types";
  $("#list").querySelectorAll("button").forEach((b) => {
    const on = b.dataset.go === `${tab}/${id}`;
    b.setAttribute("aria-current", on);
    if (on) { for (let d = b.closest("details"); d; d = d.parentElement.closest("details")) d.open = true; b.scrollIntoView({ block: "nearest" }); }
  });
  $("main").scrollTop = 0;
  TABS[tab].show(id);
}
document.addEventListener("click", (e) => { const t = e.target.closest("[data-go]"); if (t) location.hash = t.dataset.go; });
$("#search").oninput = (e) => {
  const q = e.target.value.trim().toLowerCase();
  $("#list").querySelectorAll("button").forEach((b) => { b.hidden = !b.textContent.toLowerCase().includes(q); });
  [...$("#list").querySelectorAll("details")].reverse().forEach((d) => { d.hidden = !d.querySelector("button:not([hidden])"); if (q) d.open = true; });
};
controls.oninput = () => { labels(); clearTimeout(timer); timer = setTimeout(draw, controls.pattern.value ? 550 : 280); };
controls.onsubmit = (e) => e.preventDefault();
$("#again").onclick = () => { seed = (seed+1)%10000; if (controls.changes.value === "0") controls.changes.value = 2; draw(); };
$("#usual").onclick = () => { usual(types.get(current.id)); draw(); };
window.onhashchange = open;
open();
