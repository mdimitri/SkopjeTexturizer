// The same parameter names travel through preview, saved recipes and JSON downloads.
export function designer(form, lib, redraw) {
  function field(key, label, values, first) {
    const select = document.createElement("select");
    select.name = key;
    select.setAttribute("aria-label", label);
    if (first) select.add(new Option(first, ""));
    for (const [value, text] of values) select.add(new Option(text, value));
    return select.outerHTML;
  }
  const options = obj => Object.keys(obj).map(n => [n, n.replaceAll("_"," ")]);
  const slider = (key,label,min,max,value,step=1) =>
    `<label>${label}<input type="range" name="${key}" min="${min}" max="${max}" step="${step}" value="${value}"><output>${value}</output></label>`;
  const select = (name,title,entries,first) => `<label>${title}${field(name,title,entries,first)}</label>`;
  const profiles = options(lib.shapes.roofs).map(([v,n])=>[v.slice(5),n.slice(5)]);
  const strips = options(lib.shapes.strips).map(([v,n])=>[v,n.slice(6)]);
  const types = lib.types.map(t=>[t.id,t.title]);
  form.insertAdjacentHTML("beforeend", `
    <div class="designline">
      ${select("mode","Structural edit",[["mixed","Mixed"],["wing","Wings"],["block","Sub-blocks"],["recess","Recesses"],["chamfer","Splayed bays"]])}
      ${slider("intensity","Interventions",1,5,2)}
      <button type="button" class="primary" id="revise">Apply structural variation</button>
      <button type="button" id="undoPlan">Original plan</button>
      <input type="hidden" name="revision" value="0">
      <span class="soft" id="planState"></span>
    </div>
    <details class="designfold"><summary>Structural dimensions</summary>
      <div class="designline">
        ${slider("breadth","Bay width ×",.35,1.6,1,.05)}
        ${slider("projection","Reach ×",.2,2,1,.05)}
        ${slider("annex_height","Annex height × · 0 auto",0,1.5,0,.05)}
        ${slider("face_start","First edge · 0 auto",0,20,0)}
      </div>
    </details>
    <div class="designline">
      ${select("roof","Roof or crown",[...options(lib.crowns),...profiles],"As designed")}
      ${slider("rise","Roof height ×",.5,2,1,.05)}
      ${select("finish","Crown metal",options(lib.metals))}
      <button id="aerial" type="button">Roof view</button>
      <button id="street" type="button">Street view</button><a id="reference" target="_blank" rel="noopener" hidden>MARH reference ↗</a>
    </div>
    <details class="designfold"><summary>Sun and shadows</summary>
      <div class="designline">
        <label class="check"><input type="checkbox" name="sunlight" checked> Cast shadows</label>
        ${slider("sunDirection","Sun direction °",0,360,195)}
        ${slider("sunHeight","Solar elevation °",10,85,42)}
      </div>
    </details>
    <details class="designfold" id="district">
      <summary>Neighbourhood generator · ${Object.keys(lib.patterns).length} patterns</summary>
      <div class="designline">
        ${select("pattern","Plan",options(lib.patterns),"One building")}
        ${select("simplified","Geometry",[["true","Simplified · volumes and roofs"],["false","Full · façades and details"]])}
        <button type="button" class="primary" id="neighbourhood">Generate neighbourhood</button>
        <button type="button" id="solo">Single building</button>
        ${select("secondary","Secondary type",types,"Related family")}
        ${slider("mix","Secondary share",0,1,0,.05)}
        ${slider("repeat","Groups",1,4,1)}
        ${slider("street_detail","Street furniture",0,3,1)}
        ${slider("road","Access road m",2,20,6,.5)}
        ${slider("walk","Pavement m",.6,5,1.8,.1)}
        ${slider("green","Planting density",0,1,.4,.05)}
        ${slider("tree_spacing","Tree spacing m",4,16,8,.5)}
        ${slider("spacing","Plot gap ×",.1,3,1,.1)}
        ${slider("streets","Street gap ×",.1,3,1,.1)}
        ${slider("rotation","Rotation °",0,360,0)}
        ${slider("stagger","Setback m",-20,20,0,.5)}
        ${slider("height_mix","Storey variation",0,1.5,1,.05)}
        ${slider("scatter","Plot jitter m",0,10,0,.25)}
        ${slider("angle_mix","Angle jitter °",0,45,0)}
        ${slider("scale_mix","Size variation",0,.4,0,.02)}
      </div>
    </details>
    <details class="designfold"><summary>Photo studies · ${Object.keys(lib.motifs).length} architectural details</summary>
      <div class="designline">
        ${select("motif","Façade assembly",options(lib.motifs),"As designed")}
        ${slider("study_face","Wall · −1 longest",-1,48,-1)}
        ${slider("bays","Bay frequency ×",.5,2,1,.05)}
        ${slider("relief","Depth ×",.3,2,1,.05)}
        <a id="sourceStudy" target="_blank" rel="noopener" hidden>Open source ↗</a>
      </div>
      <p class="soft" id="studyDescription"></p>
    </details>
    <details class="designfold"><summary>Wall roles, joinery and surroundings</summary>
      <div class="designline">
        ${select("construction","Construction section",options(lib.sectionsOfWork),"As designed")}
        ${select("rear","Rear elevation",strips,"Family default")}
        ${select("side","Side elevation",strips,"Family default")}
        <label class="check"><input type="checkbox" id="orient"> Set front</label>
        ${slider("front_angle","Street direction °",0,360,0)}
        ${slider("detail","Hardware detail",0,4,0)}
        ${select("joinery","Joinery",options(lib.finishes))}
        ${select("treatment","Alterations",options(lib.treatments))}
        ${select("site","Site finish",options(lib.treatments))}
        ${slider("density","Site density",0,2,1,.1)}
        ${slider("coherence","Resident similarity",0,1,.2,.05)}
      </div>
    </details>
    <div class="designline">
      <span id="stats" role="status"></span>
      <button type="button" id="saveDesign">Save design</button>
      <button type="button" id="restoreDesign">Restore</button>
      <a id="download" download="skopje-prisms.json">Download prisms</a>
    </div>`);
  const el = key => form.elements.namedItem(key);
  form.querySelector("#revise").onclick = () => { el("revision").value = 1 + Number(el("revision").value)%9999; redraw(); };
  form.querySelector("#undoPlan").onclick = () => { el("revision").value=0; redraw(); };
  form.querySelector("#neighbourhood").onclick = () => {
    if (!el("pattern").value) el("pattern").value = "shared_green_plaza";
    redraw(true);
  };
  form.querySelector("#solo").onclick = () => { el("pattern").value=""; redraw(); };
  return () => {
    const query = new URLSearchParams(new FormData(form));
    const motif=el("motif").value;
    const link=form.querySelector("#sourceStudy");
    link.hidden=!motif;
    if(motif) link.href=lib.studies[motif];
    form.querySelector("#studyDescription").textContent=motif
      ? "MARH image "+lib.motifs[motif][0]+" · "+lib.motifs[motif][1]+". Applied over full geometry. Check alignment against the base openings."
      : "Choose a study to try it on each volume. An unavailable wall number falls back to the longest wall.";
    const ref=form.querySelector("#reference");
    ref.hidden=!lib.references[el("roof").value];
    if(!ref.hidden) ref.href=lib.references[el("roof").value];
    query.set("around", el("around").checked);
    if (!el("pattern").value) query.set("simplified","false");
    if (!form.querySelector("#orient").checked) query.delete("front_angle");
    form.querySelector("#planState").textContent=Number(el("revision").value) ? "Revision "+el("revision").value : "Original plan";
    return query;
  };
}
