const human = key => key.replaceAll("_"," ").replace(/^./, c=>c.toUpperCase());

// The thumbnail baker and the picker share one starting layout per fabric.
const examples = {
  narrow_lane:"parallel", garden_plots:"enclave", market_walk:"ribbon",
  tower_park:"cluster", industrial_yards:"comb", slope:"terraced",
  civic_axis:"spine", infill:"corner", shared_green:"plaza", boulevard:"gateway",
};

export function neighbourhoodExample(lib, key, choices) {
  return (choices.find(([id])=>lib.patterns[id].layout===examples[key]) || choices[0])[0];
}

// Preserve the full recipe ID in the form. Named districts have no programme axis.
export function planGroups(lib, kind) {
  const groups = new Map();
  const catalog = kind === "districts" ? lib.patterns : lib.districts;
  for (const [id, info] of Object.entries(catalog)) {
    const [group, layout] = kind === "districts" ? [info.fabric, info.layout]
      : lib.outlines[id] ? [id.split("_")[0], id.slice(id.indexOf("_")+1)]
      : ["named_plans", id];
    if (!groups.has(group)) groups.set(group, []);
    groups.get(group).push([id, human(layout)]);
  }
  return groups;
}

export function linkPlans(lib, kind, source) {
  const groups = planGroups(lib,kind);
  const groupOf = new Map();
  const group = document.createElement("select");
  group.hidden = true;
  group.setAttribute("aria-label",kind === "districts" ? "Neighbourhood type" : "District programme");
  group.add(new Option(source.options[0].textContent,""));
  for (const [key, layouts] of groups) {
    group.add(new Option(human(key),key));
    for (const [id] of layouts) groupOf.set(id,key);
  }
  source.after(group);
  const layouts = document.createElement("select");
  // Only an automatic example can change with the fabric. A loaded design or
  // a deliberate layout choice keeps its layout across fabric changes.
  let automatic="";
  function sync() {
    if(source.value!==automatic)automatic="";
    const key = groupOf.get(source.value) || "";
    if (group.value !== key || layouts.dataset.group !== key) {
      group.value = key;
      layouts.dataset.group = key;
      layouts.replaceChildren();
      for (const [id,label] of groups.get(key) || []) layouts.add(new Option(label,id));
    }
    layouts.value = source.value;
  }
  function choose(id) {
    if(kind === "districts" && lib.patterns[source.value]?.layout !== lib.patterns[id]?.layout)
      source.form.elements.namedItem("plot_types").value="";
    source.value = id;
    source.dispatchEvent(new Event("input",{bubbles:true}));
  }
  function resolve(key) {
    const previous = layouts.selectedOptions[0]?.textContent;
    const choices = groups.get(key);
    if(!choices)return "";
    if(kind==="districts" && (!source.value || automatic))
      return neighbourhoodExample(lib,key,choices);
    return (choices.find(([,label]) => label === previous) || choices[0])[0];
  }
  group.oninput = () => {
    const id=resolve(group.value);
    if(!source.value || automatic)automatic=id;
    choose(id);
  };
  layouts.oninput = () => {
    automatic="";
    choose(layouts.value);
  };
  return {layouts,sync,group,resolve};
}
