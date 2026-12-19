import { verticalControl } from "./vertical_control.js?v=2";
// Keep the inspector form as the source of truth for saved designs and redraws.
export function buildingTools(form, showInspector) {
  const field = name => form.elements.namedItem(name);
  const copies = [];
  const ribbon = document.querySelector(".mode-ribbon");
  const groups = document.querySelector("#tool-groups");
  const reset = document.querySelector("#reset-structure");
  ribbon.append(reset);

  // Fit whole icons even when the inspector or reset button changes width.
  const track = ribbon.querySelector(".mode-track");
  new ResizeObserver(([entry]) => {
    const width = entry.contentRect.width;
    if (!width) return;
    const gap = parseFloat(getComputedStyle(track).columnGap);
    const count = Math.max(1, Math.round((width + gap) / 54));
    track.style.setProperty("--tile-width", ((width + gap) / count - gap) + "px");
  }).observe(track);

  function quickBar(fields) {
    const bar = document.createElement("div");
    bar.className = "quick-bar";
    bar.hidden = true;
    ribbon.before(bar);
    const strip = document.createElement("div");
    strip.className = "quick-fields";
    bar.append(strip);
    for (const [name, title, unit = ""] of fields) {
      const source = field(name);
      if (source.type === "range") {
        strip.append(verticalControl(source,title,unit,copies));
        continue;
      }
      source.closest(".control-row").hidden = true;
      const label = document.createElement("label");
      const picker = source.parentElement.querySelector(".reference-select:not(.plan-group)");
      if (picker) {
        const first = source.parentElement.querySelector(".plan-group");
        if(first){
          const groupLabel = document.createElement("label");
          groupLabel.textContent = first.dataset.label;
          groupLabel.append(first);
          strip.append(groupLabel);
        }
        label.textContent = title;
        label.append(picker);
        strip.append(label);
        continue;
      }
      const input = source.cloneNode(true);
      input.removeAttribute("name");
      input.removeAttribute("id");
      input.setAttribute("aria-label", title);
      label.textContent = title;
      label.append(input);
      strip.append(label);
      input.oninput = () => {
        source.value = input.value;
        source.dispatchEvent(new Event("input", { bubbles: true }));
      };
      copies.push(() => {
        input.value = source.value;
        input.disabled = source.disabled;
      });
    }
    return bar;
  }

  function moveSettings(target, names) {
    const group = field(target).closest(".group-fields");
    for (const name of names) group.append(field(name).closest(".control-row"));
  }
  moveSettings("amenity", ["site","density","green","tree_spacing"]);
  moveSettings("access", ["street_detail","road","walk","streets"]);
  ribbon.querySelector(".mode-apply").before(verticalControl(field("intensity"),"Strength","",copies));
  const tools = {
    shape: [quickBar([["levels","Storeys"],["width","Width"," m"],["depth","Depth"," m"],["changes","Alterations"]]), "levels"],
    structure: [ribbon, "intensity"],
    site: [quickBar([["amenity","Outdoor use"],["site","Ground"],["green","Planting"],["tree_spacing","Tree gap"," m"],["yard_scale","Scale","×"],["yard_detail","Detail"],["density","Density"]]), "amenity"],
    streets: [quickBar([["access","Access"],["road","Road"," m"],["walk","Pavement"," m"],["street_detail","Furniture"],["parking_ratio","Parking"],["links","Paths"],["bend","Curve"]]), "access"],
    neighbourhood: [quickBar([["pattern","Layout"],["repeat","Blocks"],["spacing","Plot gap","×"],["rotation","Rotation","°"],["stagger","Setback"," m"],["height_mix","Heights","×"]]), "pattern"],
    district: [quickBar([["district","Layout"],["skyline","Skyline"],["district_rows","Rows"],["boulevard","Road"," m"],["median","Median"," m"],["margin","Margin"," m"]]), "district"],
    facade: [quickBar([["register","Rhythm"],["roof","Roof"],["finish","Metal"],["rise","Roof height","×"],["detail","Hardware"],["interval","Bay interval"]]), "roof"],
  };
  const menu = document.querySelector("#inspector");
  const content = document.querySelector("#adjustments-content");
  const foldFor = name => field(name).closest(".designfold");
  const panels = {
    shape: [foldFor("levels")],
    structure: [foldFor("intensity")],
    facade: [foldFor("roof")],
    site: [foldFor("amenity")],
    streets: [foldFor("access")],
    neighbourhood: [foldFor("pattern")],
    district: [foldFor("district")],
    light: [foldFor("sunlight")],
    export: [form.querySelector("#snapshot").closest(".designfold")],
    graphics: [content.querySelector(".gpu-picker").closest(".designfold")],
  };
  field("simplified").closest(".control-row").hidden = true;
  function select(section) {
    if (!Object.hasOwn(panels,section)) return;
    menu.value = section;
    content.dataset.section = section;
    for (const [key, folds] of Object.entries(panels)) {
      for (const fold of folds) {
        fold.hidden = key !== section;
        fold.classList.toggle("single-panel", folds.length === 1);
        if (!fold.hidden) fold.open = true;
      }
    }
    if (Object.hasOwn(tools,section)) {
      for (const button of groups.children) {
        const active = button.dataset.tool === section;
        button.setAttribute("aria-pressed", String(active));
        tools[button.dataset.tool][0].hidden = !active;
      }
    }
    content.scrollTop = 0;
  }
  menu.onchange = () => select(menu.value);
  select("structure");
  for (const button of groups.children) {
    const [bar, name] = tools[button.dataset.tool];
    const fold = field(name).closest(".designfold");
    button.prepend(fold.querySelector(".menu-icon").cloneNode(true));
    button.onclick = () => select(button.dataset.tool);
    const more = document.createElement("button");
    more.type = "button";
    more.className = "tool-options";
    more.title = "Show all " + fold.querySelector("summary").textContent.toLowerCase() + " settings";
    more.setAttribute("aria-label", more.title);
    more.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7h5m4 0h9M3 17h10m4 0h4"/><circle cx="10" cy="7" r="2"/><circle cx="15" cy="17" r="2"/></svg>';
    more.onclick = () => showInspector(more,button.dataset.tool);
    bar.append(more);
  }
  return {select, sync: () => copies.forEach(sync => sync())};
}
