// Building-library controls. Preview parameters keep the same names used by recipes and downloads.
export function designer(form, lib, redraw) {
  const options = obj => Object.keys(obj).map(n => [n, n.replaceAll("_", " ")]);
  const slider = (key, label, min, max, value, step = 1, unit = "") =>
    `<label class="control-row"><span>${label}</span><input type="range" name="${key}" min="${min}" max="${max}" step="${step}" value="${value}"><output>${value}${unit}</output></label>`;
  const select = (name, title, entries, first) => `<label class="control-row"><span>${title}</span><select name="${name}">${first ? `<option value="">${first}</option>` : ""}${entries.map(([value, text]) => `<option value="${value}">${text}</option>`).join("")}</select></label>`;
  const check = (name, label, checked = false) => `<label class="control-check"><input type="checkbox" name="${name}" ${checked ? "checked" : ""}>${label}</label>`;
  const group = (title, body, open = false, id = "") => `<details class="designfold" ${id ? `id="${id}"` : ""} ${open ? "open" : ""}><summary>${title}</summary><div class="group-fields">${body}</div></details>`;
  const profiles = options(lib.shapes.roofs).map(([v, n]) => [v.slice(5), n.slice(5)]);
  const strips = options(lib.shapes.strips).map(([v, n]) => [v, n.slice(6)]);
  const types = lib.types.map(t => [t.id, t.title]);
  const nested = (title, fields) => `<details><summary>${title}</summary><div class="group-fields">${fields}</div></details>`;

  form.innerHTML = [
    '<div id="fitNotice" class="soft" role="status" hidden></div>',
    group("Building shape", `
      ${slider("levels", "Storeys", 1, 50, 8)}
      ${slider("width", "Width", 4, 140, 18, 1, " m")}
      ${slider("depth", "Depth", 4, 80, 14, 1, " m")}
      ${slider("changes", "Resident alterations", 0, 4, 0, .5)}
      ${check("around", "Add nearby street and landscape details")}
      <div class="design-actions"><button type="button" id="again">Another variation</button><button type="button" id="usual">Usual size</button></div>
    `, true, "shape-group"),

    group("Structure", `
      ${select("mode", "Edit style", lib.modes.map(k=>[k,k.replaceAll("_"," ")]))}
      ${select("stepping","Sub-block heights",[["natural","Varied"],["ascending","Rising"],["descending","Falling"],["alternating","High and low"],["podium","Shared podium"],["equal","Match parent"]])}
      ${slider("intensity", "Intervention strength", 1, 10, 2)}
      <div class="design-actions"><button type="button" class="primary" id="revise">Apply structural variation</button><button type="button" id="undoPlan">Restore original structure</button></div>
      <input type="hidden" name="revision" value="0"><span class="soft" id="planState"></span>
      ${nested("Structural dimensions", `
        ${slider("breadth", "Bay width", .35, 1.6, 1, .05, "×")}
        ${slider("projection", "Projection depth", .2, 2, 1, .05, "×")}
        ${slider("annex_height", "Annex height · 0 = automatic", 0, 1.5, 0, .05, "×")}
        ${slider("face_start", "Start from wall corner · 0 = automatic", 0, 20, 0, 1, " m")}
      `)}
    `),

    group("Roof and facade", `
      ${select("register", "Front rhythm", options(lib.registers), "As designed")}
      ${select("roof", "Roof or crown", [...options(lib.crowns), ...profiles], "As designed")}
      ${nested("Section roofs · folds and vaults", `
        ${slider("modules", "Roof spans", 1, 8, 2)}
        ${slider("tiers", "Detail layers", 1, 5, 5)}
        ${slider("setback", "Edge setback", .05, .36, .12, .01)}
        <p class="soft">Applies to the 12 sections from Lisice folded hood through suspended canopy.</p>
      `)}
      ${slider("rise", "Roof height", .5, 2, 1, .05, "×")}
      ${select("finish", "Roof metal", options(lib.metals))}
      ${select("construction", "Facade construction", options(lib.sectionsOfWork), "As designed")}
      ${select("rear", "Rear wall treatment", strips, "Family default")}
      ${select("side", "Side wall treatment", strips, "Family default")}
      <label class="control-check"><input type="checkbox" id="orient">Set the front toward the chosen street direction</label>
      ${slider("front_angle", "Street direction", 0, 360, 0, 1, "°")}
      ${slider("detail", "Hardware detail", 0, 4, 0)}
      ${select("kit","Façade assembly",lib.kits.map(k=>[k,k.replaceAll("_"," ")]),"None")}
      ${select("profile","Assembly section",lib.profiles.map(k=>[k,k]))}
      ${slider("interval","Every nth compatible bay",1,20,1)}
      ${select("joinery", "Window and door frames", options(lib.finishes))}
      ${select("treatment", "Building alterations", options(lib.treatments))}
      ${nested("Photo study references", `
        ${select("motif", "Facade assembly", options(lib.motifs), "As designed")}
        ${slider("study_face", "Facade to study · −1 = longest", -1, 48, -1)}
        ${slider("bays", "Bay frequency", .5, 2, 1, .05, "×")}
        ${slider("relief", "Facade depth", .3, 2, 1, .05, "×")}
        <p class="soft" id="studyDescription"></p><a id="sourceStudy" target="_blank" rel="noopener" hidden>Open photo source ↗</a>
      `)}
      <div><a id="reference" target="_blank" rel="noopener" hidden>Open roof reference ↗</a></div>
      <div class="design-actions"><button type="button" id="aerial">Top-down view</button><button type="button" id="street">Street-level view</button></div>
    `),

    group("Ground and public space", `
      ${select("amenity","Outdoor use",[["off","None"],...lib.yards.map(k=>[k,k.replaceAll("_"," ")])],"Programme default")}
      ${slider("yard_detail","Detail layers",1,5,5)}
      ${slider("yard_scale","Court scale",.8,1.5,1,.05,"×")}
      ${select("lift","Open undercroft",[[0,"At grade"],[3,"3 m"],[3.6,"3.6 m"],[4.2,"4.2 m"],[5,"5 m"],[6,"6 m"]])}
    `),
    group("Streets and shared space", `
      ${select("access","Access network",lib.routes.map(x=>[x,x.replaceAll("_"," ")]),"Plan default")}
      ${select("edge","Outer boundary",["contour","forest","river","rectangle","ridge"].map(x=>[x,x]))}
      ${slider("bend","District curvature",-1,1,0,.05)}
      ${slider("grade","District height gradient",-1,1,0,.05)}
      ${slider("plaza","Shared court radius",0,50,0,1," m")}
      ${slider("links","Footpath neighbours",0,6,2)}
      ${slider("parking","Parking spaces",0,120,0)}
      ${slider("garage","Garage decks",0,6,0)}
      ${slider("outbuildings","Cycle, waste and utility buildings",0,24,0)}
      <p class="soft">Changing access or shared space replaces the default street grid with a perimeter and service lanes. Bays fit where clear space permits.</p>
    `),
    group("Large district", `
      ${select("district","District plan",options(lib.districts),"No district")}
      <p class="soft">Street plan overrides residential groups. Outdoor use replaces garden plots.</p>
      <input type="hidden" name="zones" value="">
      <div id="landUse"></div>
      ${select("spine","Boulevard route",[[0,"Plan default"],[1,"South edge"],[2,"After first row"],[3,"After second row"],[4,"North edge"]])}
      ${slider("cross_axis","Cross axis",1,3,1,.1,"×")}
      ${slider("boulevard","Carriageways",10,36,18,1," m")}
      ${slider("median","Median",0,10,3,.5," m")}
      ${slider("service","Service lane",3,9,5,.5," m")}
      ${slider("margin","Plot margin",4,25,7,1," m")}
      ${slider("stretch","Block width",1,2,1,.05,"×")}
      <div class="design-actions"><button type="button" id="districtQuick">Simple district</button><button type="button" id="districtFull">Full district</button></div>
    `,false,"large-plan"),
    group("Neighbourhood", `
      ${select("pattern", "Street plan", options(lib.patterns), "One building")}
      ${select("simplified", "Neighbourhood detail", [["false", "Full facades and details"], ["true", "Simple masses and roofs"]])}
      ${select("primary", "Primary building", types)}
      ${select("secondary", "Secondary building", types, "Related type")}
      ${slider("mix", "Share of second type", 0, 1, 0, .05)}
      ${slider("repeat", "Repeated blocks", 1, 4, 1)}
      ${slider("street_detail", "Street furniture", 0, 3, 1)}
      ${slider("road", "Road width", 2, 20, 6, .5, " m")}
      ${slider("walk", "Pavement width", .6, 5, 1.8, .1, " m")}
      ${slider("green", "Planting amount", 0, 1, .4, .05)}
      ${slider("tree_spacing", "Tree spacing", 4, 16, 8, .5, " m")}
      ${slider("spacing", "Plot spacing", .1, 3, 1, .1, "×")}
      ${slider("streets", "Street spacing", .1, 3, 1, .1, "×")}
      ${slider("rotation", "Plan rotation", 0, 360, 0, 1, "°")}
      ${slider("stagger", "Building setback", -20, 20, 0, .5, " m")}
      ${slider("height_mix", "Storey variation", 0, 1.5, 1, .05, "×")}
      ${slider("scatter", "Plot offset", 0, 10, 0, .25, " m")}
      ${slider("angle_mix", "Building angle variation", 0, 45, 0, 1, "°")}
      ${slider("scale_mix", "Building size variation", 0, .4, 0, .02, "×")}
      ${select("site", "Ground and planting style", options(lib.treatments))}
      ${slider("density", "Surrounding detail density", 0, 2, 1, .1, "×")}
      ${slider("coherence", "Neighbour similarity", 0, 1, .2, .05)}
      <div class="design-actions"><button type="button" class="primary" id="neighbourhood">Generate neighbourhood</button><button type="button" id="solo">Return to one building</button></div>
    `, false, "district"),

    group("Sunlight and fog", `
      ${check("sunlight", "Cast building shadows", true)}
      <label class="control-row"><span>Time of day</span><input type="range" name="timeOfDay" min="5" max="21" step="0.25" value="12"><output id="timeLabel">12:00</output></label>
      ${slider("sunDirection", "Sun compass direction", 0, 360, 180, 1, "°")}
      ${slider("sunHeight", "Sun elevation", 0, 85, 65, 1, "°")}
      ${check("fogEnabled", "Show atmospheric fog")}
      ${slider("fogDensity", "Fog density", 0, .02, .003, .001)}
      <p class="soft" id="lightDescription">Sunlight warms near sunrise and sunset, and becomes cooler around midday.</p>
    `),

    group("Save and export", `
      <label class="control-row">PNG long edge<select id="resolution">${[1920,2560,3840,4096,6144,8192].map(n=>`<option>${n}</option>`).join("")}</select></label>
      <p class="soft">Click buildings to toggle selection. Click empty ground to clear. Mesh exports use the visible detail level.</p>
      <div class="design-actions">
        <button type="button" id="snapshot">Save PNG</button><button type="button" id="sceneMesh">Whole scene PLY</button>
        <button type="button" id="selectedMesh" disabled>Selected PLY (0)</button>
        <button type="button" id="saveFile">Save workspace</button><button type="button" id="openFile">Load workspace</button>
      </div>
      <p id="stats" role="status" class="soft"></p>
      <div class="design-actions"><button type="button" id="saveDesign">Save design in this browser</button><button type="button" id="restoreDesign">Restore saved design</button><a id="download" download="skopje-prisms.json">Download geometry JSON</a></div>
    `),
  ].join("");

  const help = {
    levels: "Choose how many storeys the building has. This changes its overall height and the vertical repetition of facade details.",
    width: "Set the building width in metres. Wider buildings provide more frontage for bays, balconies, and openings.",
    depth: "Set the building depth in metres, measured from the front wall toward the rear.",
    changes: "Add resident-made alterations such as enclosed balconies, extensions, and changed openings. Higher values allow more changes.",
    around: "Add nearby ground, streets, trees, and street furniture to the preview.",
    mode: "Choose the kind of structural change used when you apply a variation.",
    intensity: "Set how strong the next structural variation should be. Higher values allow larger changes to the building mass.",
    breadth: "Scale the width of structural bays relative to the original design.",
    projection: "Scale how far structural wings or projections extend from the facade.",
    annex_height: "Set the height of added annexes as a multiplier. Zero lets the generator choose a height.",
    face_start: "Choose where a facade edit begins along a wall. Zero lets the generator choose a suitable position.",
    roof: "Select a roof shape or crown detail for this building type.",
    rise: "Scale the height of the roof above the main building volume.",
    finish: "Choose the metal or finish color used on the roof detail.",
    construction: "Choose the facade construction profile used for wall sections and material transitions.",
    rear: "Choose a wall pattern for the rear elevation. The family default follows the building type.",
    side: "Choose a wall pattern for the side elevations. The family default follows the building type.",
    front_angle: "Rotate the building frontage toward a compass direction in degrees.",
    orient: "Enable the frontage direction setting so the building faces the chosen street direction.",
    detail: "Add small facade hardware details. Higher values add more modeled trim and fittings.",
    joinery: "Choose the finish used for window and door frames.",
    treatment: "Apply an alteration pattern to the main building facade.",
    motif: "Overlay a facade assembly based on a documented Skopje photo study.",
    study_face: "Choose which facade receives the photo study. Minus one selects the longest available wall.",
    bays: "Change the horizontal repeat spacing of the selected facade assembly.",
    relief: "Scale the visible depth of the facade assembly, including recesses and projections.",
    pattern: "Choose a neighbourhood street and plot arrangement. Leave empty to preview one building.",
    simplified: "Choose between quick building masses or fully modeled facades and details.",
    secondary: "Choose a second building type to mix into the generated neighbourhood.",
    mix: "Set the share of plots that use the second building type.",
    repeat: "Choose how many blocks of the selected street pattern to generate.",
    street_detail: "Set how much street furniture appears in the neighbourhood preview.",
    road: "Set the access-road width in metres.",
    walk: "Set the pavement width in metres.",
    green: "Set how much planting is added to the surrounding streets and plots.",
    tree_spacing: "Set the typical distance between trees along planted streets.",
    spacing: "Scale the gap between plots in the generated street plan.",
    streets: "Scale the distance between streets in the generated plan.",
    rotation: "Rotate the entire neighbourhood plan in degrees.",
    stagger: "Move building plots toward or away from the street edge in metres.",
    height_mix: "Vary storey counts between buildings in the generated neighbourhood.",
    scatter: "Add random horizontal offsets to plot positions in metres.",
    angle_mix: "Allow individual buildings to turn away from the street direction by up to this angle.",
    scale_mix: "Vary the width and depth of buildings around their usual size.",
    site: "Choose the ground and planting treatment used around generated buildings.",
    density: "Scale how many surrounding details are placed around neighbourhood buildings.",
    coherence: "Set how closely neighbouring building styles resemble one another.",
    sunlight: "Turn cast shadows on or off. The time and sun-position controls still set the preview lighting.",
    timeOfDay: "Move through the day. This updates sun direction, elevation, and the light color from warm dawn and dusk to cooler midday light.",
    sunDirection: "Rotate the sun around the building in compass degrees. Time of day sets a starting direction that you can fine-tune.",
    sunHeight: "Raise or lower the sun above the horizon. Lower sun angles create longer shadows.",
    fogEnabled: "Show distance fog in the 3D view to soften objects farther from the camera.",
    fogDensity: "Set how quickly distance fog obscures the scene. This only has an effect while fog is enabled.",
    again: "Keep the current settings and generate another random variation.",
    usual: "Reset storeys, width, and depth to the typical values for the selected building type.",
    revise: "Apply one structural variation using the selected edit style and strength.",
    undoPlan: "Clear structural edits and return to the original massing plan.",
    aerial: "Move the camera to a high angle so you can inspect the roof and plan.",
    street: "Move the camera down to a street-level angle.",
    neighbourhood: "Generate the selected street pattern using the current neighbourhood settings.",
    solo: "Clear the street pattern and return to a single-building preview.",
    sourceStudy: "Open the source photograph for the selected facade study in a new tab.",
    reference: "Open the architectural source used for the selected roof reference in a new tab.",
    saveDesign: "Store this building type, random seed, and all current settings in this browser.",
    restoreDesign: "Load the saved building type and settings from this browser.",
    download: "Download the current generated geometry and its settings as a JSON file.",
  };
  for (const control of form.querySelectorAll("input,select,button,a")) {
    const key = control.name || control.id;
    if (help[key]) control.title = help[key];
  }
  for (const summary of form.querySelectorAll("summary")) summary.title = "Expand or collapse this adjustment group.";

  const el = key => form.elements.namedItem(key);
  const grid = form.querySelector("#landUse");
  const zones = el("zones");
  el("district").addEventListener("input",()=>{ zones.value=""; });
  function displayPlan() {
    const plan = el("district").value;
    if (!plan) { grid.replaceChildren(); zones.value=""; grid.dataset.key=""; return; }
    const rows=(zones.value||lib.districts[plan]).split("/");
    const key=plan+rows.join("/")+el("bend").value;
    if (grid.dataset.key===key) return;
    grid.dataset.key=key;
    const outline=lib.outlines[plan];
    grid.innerHTML='<p class="soft">Plot uses · north at top</p>';
    if(outline){
      const xy=outline.map(([x,y])=>[x+Number(el("bend").value)*.24*y*y,y]);
      const bounds=xy.reduce(([a,b,c,d],[x,y])=>[Math.min(a,x),Math.min(b,y),Math.max(c,x),Math.max(d,y)],[Infinity,Infinity,-Infinity,-Infinity]);
      const [a,b,c,d]=bounds;
      grid.insertAdjacentHTML("beforeend",`<svg role="img" aria-label="District plot numbers" width="100%" height="175" viewBox="${a-.55} ${-d-.55} ${c-a+1.1} ${d-b+1.1}">${xy.map(([x,y],i)=>`<g transform="translate(${x} ${-y})"><circle r=".37" fill="${/[A-Z]/.test(rows[0][i])?"#35637a":"#457557"}"/><text fill="white" text-anchor="middle" y=".13" font-size=".39">${i+1}</text></g>`).join("")}</svg>`);
    }
    for(let j=rows.length-1;j>=0;j--) {
      const row=document.createElement("div");
      [...rows[j]].forEach((value,i)=>{
        const field=document.createElement("select");
        field.setAttribute("aria-label",`Plot ${i+1}, row ${j+1} from south`);
        for(const [code,label] of Object.entries(lib.zones)) field.add(new Option(label.replaceAll("_"," "),code));
        field.value=value;
        field.title=field.selectedOptions[0].text;
        field.oninput=()=>{
          rows[j]=rows[j].slice(0,i)+field.value+rows[j].slice(i+1);
          zones.value=rows.join("/");
        };
        if(outline){
          row.style.display="grid";row.style.gridTemplateColumns="1fr 1fr";
          const label=document.createElement("label");
          label.textContent=(i+1)+" ";
          field.style.width="78%";label.append(field);row.append(label);
        }else row.append(field);
      });
      grid.append(row);
    }
    const reset=document.createElement("button");
    reset.type="button"; reset.textContent="Restore plot uses";
    reset.onclick=()=>{ zones.value=""; redraw(); };
    grid.append(reset);
  }
  form.querySelector("#revise").onclick = () => { el("revision").value = 1 + Number(el("revision").value) % 9999; redraw(); };
  form.querySelector("#undoPlan").onclick = () => { el("revision").value = 0; redraw(); };
  for (const [id, simple] of [["districtQuick",true],["districtFull",false]]) {
    form.querySelector("#"+id).onclick=()=>{
      if (!el("district").value) el("district").value="lisice_green_axis";
      el("simplified").value=String(simple);
      redraw();
    };
  }
  form.querySelector("#neighbourhood").onclick = () => {
    el("district").value="";
    if (!el("pattern").value) el("pattern").value = "shared_green_plaza";
    redraw(true);
  };
  form.querySelector("#solo").onclick = () => { el("pattern").value = ""; el("district").value=""; el("simplified").value="false"; redraw(); };
  return () => {
    displayPlan();
    const query = new URLSearchParams(new FormData(form));
    query.delete("primary");
    for (const name of ["sunlight", "timeOfDay", "sunDirection", "sunHeight", "fogEnabled", "fogDensity"]) query.delete(name);
    const motif = el("motif").value;
    const link = form.querySelector("#sourceStudy");
    link.hidden = !motif;
    if (motif) link.href = lib.studies[motif];
    form.querySelector("#studyDescription").textContent = motif
      ? `MARH image ${lib.motifs[motif][0]} · ${lib.motifs[motif][1]}. Applied over full geometry; check its alignment against the base openings.`
      : "Choose a study to try it on each volume. An unavailable wall number falls back to the longest wall.";
    const ref = form.querySelector("#reference");
    ref.hidden = !lib.references[el("roof").value];
    if (!ref.hidden) ref.href = lib.references[el("roof").value];
    if (!form.querySelector("#orient").checked) query.delete("front_angle");
    form.querySelector("#planState").textContent = Number(el("revision").value) ? `Revision ${el("revision").value}` : "Original plan";
    return query;
  };
}
