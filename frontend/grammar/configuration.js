// The list contains one item per family. Keep the resolved recipe ID for URLs and saves.
export function configurations(lib, types, form) {

  for(const family of lib.types) for(const m of family.members || []) {
    if(m.id!==family.id) types.set(m.id,{...family,...m,family:family.id,title:family.title+" · "+m.label});
  }
  const axes = lib.configurationAxes;
  const labels = {reading:"Plan treatment",bay:"Bay rhythm",section:"Building section"};
  const pretty = value=>value.replaceAll("_"," ").replace(/^./, c=>c.toUpperCase());
  const primary=document.createElement("section");
  const secondary=document.createElement("section");
  secondary.hidden=true;
  primary.id="family-settings";
  secondary.id="secondary-settings";
  form.prepend(primary);
  const second=form.elements.namedItem("secondary");
  second.closest("label").after(secondary);

  function identify(id) {
    if(types.has(id)) return types.get(id).family || id;
    if(!id) return null;
    for(const family of lib.types) {
      if (!family.axes) continue;
      if(!id.startsWith(family.id+"_")) continue;
      let rest=id.slice(family.id.length);
      for(const axis of family.axes) {
        const name=axes[axis].find(v=>rest==="_"+v || rest.startsWith("_"+v+"_"));
        if(!name) {rest=null;break;}
        rest=rest.slice(name.length+1);
      }
      if(rest==="") return family.id;
    }
    return null;
  }

  async function resolve(id,signal) {
    if(types.has(id)) return;
    const base=types.get(identify(id));
    if(!base) throw Error("Unknown configuration");
    const response=await fetch("/api/grammar/configuration?id="+encodeURIComponent(id),{signal});
    if(!response.ok) throw Error("Could not load configuration");
    const item=await response.json();
    types.set(id,{...base,...item,title:[base.title,...item.selection.map(pretty)].join(" · ")});
  }

  function panel(box,id,onSelect) {
    box.replaceChildren();
    const family=types.get(identify(id));
    if(family?.members) {
      box.hidden=false;
      const label=document.createElement("label"), menu=document.createElement("select");
      label.textContent=family.neighbourhood || "Survey";
      menu.dataset.axis="address";
      for(const m of family.members) menu.add(new Option(m.label+(m.inferred?" · inferred":""),m.id));
      menu.value=id;
      menu.oninput=e=>e.stopPropagation();
      menu.onchange=e=>{e.stopPropagation();onSelect(menu.value);};
      label.append(menu);
      const note=document.createElement("small");
      note.textContent="Resize to add or remove bays, balconies and storeys. Structural edits keep the fitted parent and use this address’s recipe for new walls.";
      box.append(label,note);
      return;
    }
    box.hidden=!family?.axes;
    if(box.hidden) return;
    const selected=types.get(id).selection;
    const heading=document.createElement("strong");
    heading.textContent=family.title+" · "+family.axes.reduce((n,k)=>n*axes[k].length,1)+" configurations";
    box.append(heading);
    const menus=family.axes.map((axis,i)=>{
      const label=document.createElement("label");
      label.textContent=labels[axis];
      const select=document.createElement("select");
      select.dataset.axis=axis;
      for(const value of axes[axis]) select.add(new Option(pretty(value),value));
      select.value=selected?.[i] ?? axes[axis][0];
      select.oninput=e=>e.stopPropagation();
      select.onchange=e=>{
        e.stopPropagation();
        const key=[family.id,...menus.map(m=>m.value)].join("_");
        onSelect(key===family.default ? family.id : key);
      };
      label.append(select);
      box.append(label);
      return select;
    });
    const text=document.createElement("small");
    text.textContent=family.axes.includes("section")
      ? "Section sets the core, entrance and roof preset. Bay rhythm also affects the return walls."
      : "Treatment changes the footprint, core and facade layout.";
    box.append(text);
  }

  function setSecondary(id, redraw) {
    // A configured secondary stays a single option, so FormData and older workspaces round-trip.
    second.querySelector("[data-configured]")?.remove();
    if(id && types.get(id)?.family) {
      const option=new Option(types.get(id).title,id);
      option.dataset.configured="true";
      second.add(option);
    }
    second.value=id || "";
    panel(secondary,second.value,redraw);
  }
  return {identify,resolve,setSecondary,show:(id,select)=>panel(primary,id,select)};
}
