import { Stage } from "./stage.js?v=library-ui-5";

// A separate, on-demand renderer keeps reference images out of the editor scene.
export function references(lib, form, assign, inSite) {
  const title = new Map(lib.types.map(t=>[t.id,t.title]));
  const field = name=>form.elements.namedItem(name);
  const tip=document.createElement("aside");
  tip.id="reference-tip";
  tip.hidden=true;
  tip.innerHTML='<strong></strong><div class="reference-image"><img alt=""><span>Rendering…</span></div><small></small><div class="assign-actions" hidden><button type="button">Use as primary</button><button type="button">Use as secondary</button></div>';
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
    if(!id || (pinned&&!pin)) return;
    if(target===anchor&&!pin) return;
    hide();
    const token=serial;
    anchor=target;
    pinned=pin;
    const building=kind==="types";
    const district=kind==="plans";
    const key=kind+"/"+id;
    const name=building?title.get(id):id.replaceAll("_"," ");
    const rect=target.getBoundingClientRect();
    const place=()=>position(tip,popup.contains(target)?{...popup.getBoundingClientRect().toJSON(),top:rect.top}:rect);
    const display=url=>{
      pic.src=url;
      pic.hidden=false;
      state.hidden=true;
    };
    const start=async()=>{
      if(token!==serial)return;
      tip.querySelector("strong").textContent=name;
      tip.querySelector("small").textContent=pin?"Apply without resetting this layout":building?"Base building":"Base layout · "+(district?"district":"neighbourhood");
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
      if(cache.has(key)) return display(cache.get(key));
      pending=new AbortController();
      const query=new URLSearchParams({type:building?id:"plaza_attic_tower_axial",seed:1,amenity:"off"});
      if(!building) {
        query.set(district?"district":"pattern",id);
        query.set("simplified","true");
        query.set("street_detail","0");
        query.set("levels","6");
      }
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
            renderer.look(212,building?25:54,1.14);
            const {renderer:gl,scene,camera}=renderer.viewer;
            gl.render(scene,camera);
            const url=renderer.canvas.toDataURL("image/webp",.9);
            if(cache.size>=100) cache.delete(cache.keys().next().value);
            cache.set(key,url);
            display(url);
          },
          onError:()=>{ if(token===serial)state.textContent="Preview unavailable"; },
        });
      } catch(error) {
        if(token===serial) state.textContent="Preview unavailable";
      }
    };
    if(pin) start();
    else timer=setTimeout(start,cache.has(key)?45:230);
  }

  function browse(e) {
    const button=e.target.closest("[data-go],[data-reference]");
    if(!button || button===anchor) return;
    const [kind,id]=(button.dataset.go||button.dataset.reference).split("/");
    if(!["types","districts","plans"].includes(kind)||!id) return;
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

  function openPicker(button,select,kind) {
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
      const row=document.createElement("button");
      row.type="button";
      row.textContent=option.textContent;
      row.dataset.reference=kind+"/"+option.value;
      row.setAttribute("aria-current",String(option.selected));
      row.onclick=()=>{
        close();
        if(select.value===option.value)return;
        select.value=option.value;
        select.dispatchEvent(new Event("input",{bubbles:true}));
      };
      list.append(row);
    }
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
  for (const [name,kind] of Object.entries({primary:"types",secondary:"types",pattern:"districts",district:"plans"})) {
    const select=field(name);
    const button=document.createElement("button");
    button.type="button";
    button.className="reference-select";
    button.setAttribute("aria-expanded","false");
    button.setAttribute("aria-controls",popup.id);
    select.hidden=true;
    select.after(button);
    button.onclick=()=>openPicker(button,select,kind);
    const sync=()=>{
      button.textContent=select.selectedOptions[0]?.textContent||"Choose…";
      button.dataset.reference=kind+"/"+select.value;
      button.setAttribute("aria-label",select.parentElement.firstChild.textContent+" · "+button.textContent);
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
