import { portraits } from "./portraits.js?v=25";
import { bakedOptions, optionCamera, optionLabels, optionQuery } from "./option_views.js";
import { linkPlans } from "./plan_groups.js?v=24";
import { menuIcon } from "./menu_icons.js";
import { Stage } from "./stage.js?v=library-ui-30";

// A separate, on-demand renderer keeps reference images out of the editor scene.
export function references(lib, form, assign, inSite, currentDesign) {

  const field = name=>form.elements.namedItem(name);
  const baked=bakedOptions(lib);
  const isOption=kind=>Object.hasOwn(optionLabels,kind);
  const tip=document.createElement("aside");
  tip.id="reference-tip";
  tip.hidden=true;
  tip.innerHTML='<strong></strong><div class="reference-image"><img alt=""><span>Rendering…</span></div><small></small><div class="assign-actions" hidden><button type="button">Use as primary</button><button type="button">Use as secondary</button></div>';
  const sketch=document.createElement("div");
  sketch.className="plan-sketch";
  tip.querySelector("small").after(sketch);
  const pic=tip.querySelector("img"), state=tip.querySelector("span");
  const actions=tip.querySelector(".assign-actions");
  const popup=document.createElement("div");
  popup.id="reference-picker";
  popup.hidden=true;
  popup.innerHTML='<input type="search" placeholder="Filter options…" aria-label="Filter options"><div></div>';
  const search=popup.firstChild, list=popup.lastChild;
  document.body.append(tip,popup);
  const cache=new Map(), buttons=new Map();
  let renderer, anchor, pinned=false, pending, timer, serial=0, owner;
  function position(node,rect) {
    const w=node.offsetWidth,h=node.offsetHeight;
    const left=rect.right+12+w<innerWidth ? rect.right+12 : rect.left-12-w;
    node.style.left=Math.max(6,Math.min(innerWidth-w-6,left))+"px";
    node.style.top=Math.max(6,Math.min(innerHeight-h-6,rect.top-20))+"px";
  }
  function hide() {
    ++serial;
    clearTimeout(timer);
    pending?.abort();
    renderer?.stop();
    anchor=null;
    pinned=false;
    tip.hidden=true;
  }
  function close() {
    hide();
    owner?.setAttribute("aria-expanded","false");
    popup.hidden=true;
    owner=null;
  }
  function show(target,kind,id,pin=false) {
    const option=isOption(kind);
    if((!id && !option) || (pinned&&!pin)) return;
    if(target===anchor&&!pin) return;
    hide();
    const token=serial;
    anchor=target;
    pinned=pin;
    const building=kind==="types";
    const district=kind==="plans";
    const neighbourhood = kind === "districts";
    const query=option ? optionQuery(kind,id,currentDesign()) : neighbourhood || district ? currentDesign() :
      new URLSearchParams({type:building?id:"plaza_attic_tower_axial",seed:1,amenity:"off"});
    if(neighbourhood){
      // Isolate the neighbourhood from any district programme and only reuse
      // manual assignments when the plot layout stays compatible.
      query.delete("district");
      query.delete("zones");
      if(lib.patterns[query.get("pattern")]?.layout!==lib.patterns[id].layout)
        query.delete("plot_types");
      query.set("pattern",id);
    }
    if(district){
      if(query.get("district")!==id)query.delete("zones");
      query.set("district",id);
    }
    if(!building && !option){
      query.set("simplified","true");
      query.set("street_detail","0");
    }
    const key=kind+"/"+query.toString();
    const name=option ? target.textContent.trim() : (building && lib.types.find(t=>t.id===id)?.title) || id.replaceAll("_"," ");
    const grid=target.closest(".portrait-grid");
    const rect=(grid ? target.closest("#library-content") : target).getBoundingClientRect();
    if(grid)rect.y=target.getBoundingClientRect().top;
    const place=()=>position(tip,popup.contains(target)?{...popup.getBoundingClientRect().toJSON(),top:rect.top}:rect);
    const display=url=>{
      pic.src=url;
      pic.hidden=false;
      state.hidden=true;
    };
    const start=async()=>{
      if(token!==serial)return;
      tip.querySelector("strong").textContent=name;
      tip.querySelector("small").textContent=pin?"Apply without resetting this layout":building?"Base building":district?"District · "+field("skyline").selectedOptions[0].textContent:
        "Neighbourhood · "+(lib.types.find(t=>t.id===field("primary").value)?.title || query.get("type").replaceAll("_"," "));
      if(option){
        const note=kind==="access" ? "North at top" :
          kind==="profile" && !field("kit").value ? "Shown on shade fins" :
          kind==="finish" && !field("roof").value ? "Sample metal crown" :
          kind==="joinery" && !+field("detail").value ? "Hardware detail 2" :
          kind==="treatment" && !+field("changes").value ? "Sample alterations" : "Full detail";
        tip.querySelector("small").textContent=optionLabels[kind]+" · "+note;
      }
      sketch.hidden=kind!=="districts";
      if(!sketch.hidden) sketch.innerHTML=menuIcon(lib,kind,id)+
        '<div>Suggested mix<br><span>Type 1</span> · <span>Type 2</span></div>';
      actions.hidden=!pin;
      tip.classList.toggle("pinned",pin);
      actions.children[0].onclick=()=>{close();assign("primary",id);};
      actions.children[1].onclick=()=>{close();assign("secondary",id);};
      tip.hidden=false;
      state.textContent="Rendering…";
      state.hidden=false;
      pic.hidden=true;
      pic.alt=name;
      place();
      if(cache.has(key)){
        const {url,incompatible}=cache.get(key);
        if(incompatible)tip.querySelector("small").textContent="No compatible bays on this building";
        return display(url);
      }
      pending=new AbortController();
      try {
        const response=await fetch("/api/grammar/preview?"+query,{signal:pending.signal});
        if(!response.ok) throw new Error(response.statusText);
        const data=await response.json();
        if(token!==serial)return;
        if(!renderer){
          const host=document.createElement("div");
          host.className="reference-studio";
          const canvas=document.createElement("canvas");
          host.append(canvas);
          document.body.append(host);
          renderer=new Stage(canvas,null);
          renderer.queue.limit=2;
          cancelAnimationFrame(renderer.viewer.animationFrame);
        }
        renderer.show(data.buildings,data.summary.site,{on:false},{
          onComplete:()=>{
            if(token!==serial)return;
            const {renderer:gl,scene,camera}=renderer.viewer;
            const incompatible=option && data.summary.adjustments?.some(a=>a.id.startsWith("fit.no_compatible_bays_for_"));
            renderer.environment.visible=!option;
            if(option){
              scene.background.set(0xf0f4f5);
              gl.render(scene,optionCamera(renderer,data.buildings,kind,query,1.5));
              if(incompatible)
                tip.querySelector("small").textContent="No compatible bays on this building";
            }else{
              renderer.look(212,building?25:54,1.14);
              gl.render(scene,camera);
            }
            const url=renderer.canvas.toDataURL("image/webp",.9);
            if(cache.size>=100) cache.delete(cache.keys().next().value);
            cache.set(key,{url,incompatible});
            display(url);
          },
          onError:()=>{ if(token===serial)state.textContent="Preview unavailable"; },
        });
      } catch(error) {
        if(token===serial) state.textContent="Preview unavailable";
      }
    };
    if(pin) start();
    else timer=setTimeout(start,building && target.querySelector(".portrait") ? 550 : cache.has(key)?45:230);
  }

  function browse(e) {
    const button=e.target.closest("[data-go],[data-reference]");
    if(!button || button===anchor || button.id==="current-portrait") return;
    if(button.closest(".portrait-grid") && innerWidth<1100)return;
    const [kind,id]=(button.dataset.reference||button.dataset.go).split("/");
    if(!isOption(kind) && (!["types","districts","plans"].includes(kind)||!id)) return;
    button.removeAttribute("title");
    show(button,kind,id);
  }
  document.addEventListener("pointerover",browse);
  document.addEventListener("focusin",browse);
  for(const event of ["pointerout","focusout"]) document.addEventListener(event,e=>{
    if(!pinned && anchor?.contains(e.target) && !anchor.contains(e.relatedTarget)) hide();
  });
  document.addEventListener("pointerdown",e=>{
    if(!tip.contains(e.target)&&!popup.contains(e.target)&&!owner?.contains(e.target))close();
  });
  document.addEventListener("keydown",e=>{
    if(e.key==="Escape" && (!tip.hidden||!popup.hidden)) {
      e.preventDefault();
      const previous=owner;
      close();
      previous?.focus();
      hide();
    }
  });
  window.addEventListener("resize",close);
  document.addEventListener("scroll",e=>{
    if(e.target===list || e.target===tip)return;
    if(owner) {
      if(!owner.getBoundingClientRect().height)close();
      return;
    }
    if(anchor&&!anchor.matches(":hover,:focus"))close();
  },true);

  const watchChoices=portraits(list);
  const watchFields=portraits(form.closest("#layout") || form,".reference-select[data-portrait]");
  function illustrate(row,kind,id,label,key) {
    const ref=kind+"/"+id;
    if(row.dataset.reference===ref && row.textContent===label)return;
    row.textContent=label;
    row.dataset.reference=ref;
    row.insertAdjacentHTML("afterbegin",menuIcon(lib,kind,id));
    delete row.dataset.portrait;
    const option=isOption(kind);
    if(!option && (!id || (!key && kind!=="types")))return;
    row.dataset.portrait=ref;
    if(option && !baked[kind].includes(id))return;
    const image=new Image();
    image.alt="";
    image.className="portrait";
    image.loading="lazy";
    image.dataset.static="";
    const file=option ? "option-"+kind+"-"+(id||"default") : key ? kind+"-"+key : id;
    image.src="portraits/"+encodeURIComponent(file)+".webp"+(key?"?v=26":"");
    row.prepend(image);
  }
  function openPicker(button,select,kind,resolve) {
    const toggle=button===owner;
    close();
    if(toggle)return;
    owner=button;
    button.setAttribute("aria-expanded","true");
    const rect=button.getBoundingClientRect();
    popup.hidden=false;
    popup.style.width=Math.min(innerWidth-16,Math.max(300,rect.width))+"px";
    popup.style.left=Math.max(8,Math.min(innerWidth-popup.offsetWidth-8,rect.right-popup.offsetWidth))+"px";
    search.value="";
    list.replaceChildren();
    for(const option of select.options) {
      if(option.dataset.configured)continue;
      const row=document.createElement("button");
      row.type="button";
      const id=resolve ? resolve(option.value) : option.value;
      illustrate(row,kind,id,option.textContent,resolve && option.value);
      if(!id && !isOption(kind))row.title=option.textContent;
      row.setAttribute("aria-current",String(option.selected));
      row.onclick=()=>{
        close();
        if(select.value===option.value && (resolve || kind!=="districts"))return;
        select.value=option.value;
        select.dispatchEvent(new Event("input",{bubbles:true}));
      };
      list.append(row);
    }
    watchChoices();
    popup.style.top=(rect.bottom+popup.offsetHeight+6<innerHeight?rect.bottom+4:Math.max(6,rect.top-popup.offsetHeight-4))+"px";
    search.focus({preventScroll:true});
    const current=list.querySelector('[aria-current=true]');
    list.scrollTop=current?current.offsetTop-list.offsetTop-70:0;
  }
  search.oninput=()=>{
    hide();
    for(const row of list.children)row.hidden=!row.textContent.toLowerCase().includes(search.value.toLowerCase());
  };
  popup.onkeydown=e=>{
    const rows=[...list.querySelectorAll("button:not([hidden])")];
    const i=rows.indexOf(document.activeElement);
    if(e.key==="Enter"&&i===-1)rows[0]?.click();
    if(e.key==="ArrowDown"||e.key==="ArrowUp") {
      e.preventDefault();
      rows[Math.max(0,Math.min(rows.length-1,i+(e.key==="ArrowDown"?1:-1)))]?.focus();
    }
  };
  const pickers={primary:"types",secondary:"types",pattern:"districts",district:"plans"};
  for(const name of Object.keys(optionLabels))pickers[name]=name;
  for (const [name,kind] of Object.entries(pickers)) {
    const select=field(name);
    const button=document.createElement("button");
    button.type="button";
    button.className="reference-select";
    button.setAttribute("aria-expanded","false");
    button.setAttribute("aria-controls",popup.id);
    select.hidden=true;
    select.after(button);
    const linked = ["districts","plans"].includes(kind) ? linkPlans(lib,kind,select) : null;
    const choices = linked?.layouts || select;
    const first = linked && button.cloneNode(false);
    if(first){
      first.classList.add("plan-group");
      first.dataset.label=linked.group.getAttribute("aria-label");
      button.before(first);
      first.onclick=()=>openPicker(first,linked.group,kind,linked.resolve);
    }
    button.onclick=()=>openPicker(button,choices,kind);
    const sync=()=>{
      const previous=button.dataset.reference;
      linked?.sync();
      button.disabled = !choices.options.length;
      if(first){
        const {group}=linked;
        illustrate(first,kind,select.value,group.selectedOptions[0].textContent,group.value);
        first.setAttribute("aria-label",first.dataset.label+" · "+first.textContent);
        if(!select.value)first.title="Choose "+first.dataset.label.toLowerCase();
      }
      illustrate(button,kind,select.value,choices.selectedOptions[0]?.textContent||"Choose first",null);
      if(previous!==button.dataset.reference && isOption(kind) && !button.querySelector("img"))watchFields();
      button.setAttribute("aria-label",(linked ? "Layout" : select.parentElement.firstChild.textContent)+" · "+button.textContent);
    };
    buttons.set(name,sync);
    select.addEventListener("input",sync);
  }
  return {
    sync:()=>buttons.forEach(fn=>fn()),
    close,
    inspect(button,id){
      if(!inSite())return false;
      show(button,"types",id,true);
      return true;
    }
  };
}
