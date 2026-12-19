// The hidden mode field is the single serialized value for previews and workspaces.
function operation(mode, profiles) {
  const name = mode.replace(/^(cut|annex)_/, "");
  const cut = mode.startsWith("cut_") || mode === "recess";
  const annex = mode.startsWith("annex_") || mode === "block";
  const group = cut ? "Cut" : annex ? "Annex" : "Extend";
  const label = name[0].toUpperCase()+name.slice(1);
  const title = mode==="mixed" ? "Mixed · random operations" : group+" · "+label;
  const shape = profiles[name] || (name==="chamfer" ? [[.22,1],[.78,1]] : [[0,1],[1,1]]);
  const edge = cut ? 4 : 16;
  const points = shape.map(([u,v])=>[6+20*u,edge+(cut?12:-12)*v].join(",")).join(" ");
  const drawing = mode==="mixed"
    ? '<path d="M3 6h5c7 0 8 13 15 13h5m-4-4 4 4-4 4M3 19h5c2 0 3-1 5-3m6-8 4-2h5m-4-4 4 4-4 4" fill="none"/>'
    : `<path d="M1 ${edge}H6L${points}L26 ${edge}H31V22H1Z" fill="${cut?"#ffe3d7":"#c7e1ef"}"/>
       <path d="M6 ${edge}H26" stroke-dasharray="2 2" fill="none"/>
       ${annex?`<polygon points="6,16 ${points} 26,16" fill="#a0e3ce"/><path d="M13 11h6m-3-3v6"/>`:""}`;
  return {mode,label,title,group:mode==="mixed"?"Automatic":group,
    icon:`<svg viewBox="0 0 32 25" aria-hidden="true" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round">${drawing}</svg>`};
}

export function variationControls(form, lib, redraw) {
  const field = form.elements.namedItem("mode");
  const picker = form.querySelector(".mode-picker");
  const groups=["Automatic","Extend","Cut","Annex"];
  const ops = lib.modes.map(m=>operation(m,lib.massingProfiles||{}))
    .sort((a,b)=>groups.indexOf(a.group)-groups.indexOf(b.group));
  const ribbon = document.createElement("div");
  ribbon.className="mode-ribbon";
  ribbon.innerHTML=`<button type="button" aria-label="Previous effects">‹</button>
    <div class="mode-track" role="group" aria-label="Structural variations"></div>
    <button type="button" aria-label="More effects">›</button>`;
  document.querySelector("#host").before(ribbon);
  const track=ribbon.querySelector(".mode-track");
  picker.innerHTML=`<button type="button" aria-expanded="false" aria-controls="mode-list">Effects <strong></strong></button>
    <div id="mode-list" hidden></div><small class="soft"></small>`;
  const trigger=picker.querySelector("button"), list=picker.querySelector("#mode-list");
  for (const group of groups) {
    const items=ops.filter(op=>op.group===group);
    if(!items.length)continue;
    list.insertAdjacentHTML("beforeend",`<b>${group}</b>`);
    for(const {mode,icon,title,label} of items){
      list.insertAdjacentHTML("beforeend",`<label><input type="checkbox" value="${mode}" aria-label="${title}">${icon}${title}</label>`);
    }
  }
  track.innerHTML=ops.map(({mode,icon,title,label,group})=>
    `<button type="button" class="mode-tile" data-group="${group}" value="${mode}" title="${title}" aria-label="${title}" aria-pressed="false">${icon}<span>${label}</span></button>`).join("");
  const tiles=[...track.children], checks=[...list.querySelectorAll("input")];
  const intensity=form.elements.namedItem("intensity");
  const hint = picker.querySelector("small");
  picker.before(hint);
  trigger.setAttribute("aria-label","Browse all structural effects");
  trigger.firstChild.textContent = "All";
  trigger.querySelector("strong").hidden = true;
  const revision = form.elements.namedItem("revision");
  const reset = document.querySelector("#reset-structure");
  const apply = document.createElement("button");
  apply.type = "button";
  apply.className = "mode-apply";
  hint.setAttribute("role","status");

  function sync(){
    const active = new Set(field.value.split(",").filter(m => lib.modes.includes(m)));
    if (active.size > 1) active.delete("mixed");
    field.value = [...active].join(",");
    if (!active.size) revision.value = "0";
    const applied = Number(revision.value) > 0;
    const titles = [...active].map(m => ops.find(op => op.mode === m).title);
    const limited = active.size > Number(intensity.value);
    for (const tile of tiles) tile.setAttribute("aria-pressed",active.has(tile.value));
    for (const check of checks) check.checked = active.has(check.value);
    trigger.title = titles.join(", ") || "Browse all structural effects";
    hint.textContent = limited
      ? `Strength ${intensity.value} uses only the first ${intensity.value} selected. Increase strength or deselect effects.`
      : active.has("mixed") ? "Mixed picks random effects."
      : titles.join(" · ") || "Choose a style and click Apply. Choose Mixed for random effects.";
    apply.disabled = !active.size;
    apply.textContent = applied ? "Reroll" : "Apply";
    apply.title = !active.size ? "Choose a style first" : limited ? hint.textContent
      : applied ? "Generate another variation with these styles" : "Apply the selected styles";
    reset.hidden = !active.size;
    reset.textContent = applied ? "↶ Reset" : "Clear";
    reset.title = applied ? "Restore the original structure and clear styles" : "Clear selected styles";
    form.querySelector("#planState").textContent = applied
      ? `Revision ${revision.value} · Style changes update the preview automatically.`
      : active.size ? "Styles selected · Click Apply to change the shape." : "Original plan";
  }
  function clearStyles(){
    const applied = Number(revision.value) > 0;
    field.value = "";
    sync();
    if (applied) redraw();
  }
  reset.onclick = clearStyles;
  apply.onclick = () => {
    if (!field.value) return;
    revision.value = 1 + Number(revision.value) % 9999;
    redraw();
  };
  function toggle(mode){
    const chosen = new Set(field.value.split(",").filter(Boolean));
    if (mode === "mixed") {
      if (chosen.has(mode)) return clearStyles();
      chosen.clear();
    } else {
      chosen.delete("mixed");
    }
    if (!chosen.delete(mode)) chosen.add(mode);
    if (!chosen.size) return clearStyles();
    field.value = [...chosen].join(",");
    sync();
    if(!list.hidden){
      const row=checks.find(c=>c.value===mode).parentElement;
      if(row.offsetTop<list.scrollTop+25 || row.offsetTop+row.offsetHeight>list.scrollTop+list.clientHeight)
        list.scrollTop=row.offsetTop-list.clientHeight/2;
    }
    if (Number(revision.value) > 0)
      field.dispatchEvent(new Event("input",{bubbles:true}));
  }
  for(const tile of tiles)tile.onclick=()=>toggle(tile.value);
  list.oninput=e=>e.stopPropagation();
  list.onchange=e=>{
    e.stopPropagation();
    toggle(e.target.value);
    tiles.find(t=>t.value===e.target.value)?.scrollIntoView({block:"nearest",inline:"nearest"});
  };
  intensity.addEventListener("input",sync);
  function expand(open){
    trigger.setAttribute("aria-expanded",open);
    list.hidden=!open;
    if(open){
      const first=checks.find(c=>c.checked);
      list.scrollTop=first ? first.offsetTop-list.clientHeight/3 : 0;
      list.style.left = Math.max(0, Math.min(picker.offsetLeft, ribbon.clientWidth - list.offsetWidth)) + "px";
    }
  }
  trigger.onclick=()=>expand(list.hidden);
  picker.onfocusout=e=>{ if (!picker.contains(e.relatedTarget)) expand(false); };
  picker.onkeydown=e=>{
    if(e.key==="Escape"&&!list.hidden){e.stopPropagation();expand(false);trigger.focus();}
  };
  document.addEventListener("pointerdown",e=>{
    if(!picker.contains(e.target)&&!ribbon.contains(e.target))expand(false);
  });
  const prev=ribbon.firstElementChild,next=ribbon.lastElementChild;
  ribbon.prepend(picker);
  ribbon.append(apply);
  prev.onclick=()=>track.scrollBy({left:-track.clientWidth*.85,behavior:"smooth"});
  next.onclick=()=>track.scrollBy({left:track.clientWidth*.85,behavior:"smooth"});
  function arrows(){
    prev.disabled=track.scrollLeft<1;
    next.disabled=track.scrollLeft+track.clientWidth>=track.scrollWidth-1;
  }
  track.onscroll=arrows;
  new ResizeObserver(arrows).observe(track);
  sync();
  return sync;
}
