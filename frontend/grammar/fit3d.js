import {atlasPath} from "./atlas_path.js";
import {grammarStudio} from "./grammar_studio.js";
import {fitScene,metric} from "./fit_scene.js";

const clone=structuredClone;
const options=names=>names.map(name=>"<option>"+name+"</option>").join("");
const fields={x:"Left",y:"Base",w:"Width",h:"Height",z:"Offset",d:"Depth",angle:"Angle °"};
const round=x=>Math.round(x*1000)/1000;
const frame=()=>new Promise(resolve=>requestAnimationFrame(resolve));

export function workbench(root,request,src,result,geometryEditor){
  const {job,idx,scene,version}=src,{wall,footprint}=result.geometry;
  const path=job+"/"+idx+"/",surface=atlasPath+"surface/"+path,photo=atlasPath+"image/"+path;
  const suffix="?label="+wall.label;
  root.innerHTML=`
    <div class="fw-hero">
      <div><strong id="fw-title">Create a new facade from this photo</strong>
      <div id="fw-guide">Compare the library with two photo layouts, then optimize a separate model. Your existing fits stay intact.</div></div>
      <button id="fw-arch" hidden>Build architectural model</button>
      <button id="fw-create">Create new model</button>
      <button id="fw-stop" hidden>Pause</button>
    </div>
    <div class="fw-tools fw-choice">
      <select id="fw-rank" aria-label="Fit candidate"></select>
      <button id="fw-compare">Compare all</button>
      <button id="fw-best" hidden>Best library</button>
      <button id="fw-custom" hidden>My model</button>
      <strong id="fw-loss"></strong>
      <button id="fw-grammar">Grammar studio</button>
      <button id="fw-edit" aria-pressed="false">Edit parts</button>
      <button id="fw-keep">Save to library</button>
    </div>
    <progress id="fw-bar" max="1" value="0"></progress>
    <div class="fw-tools fw-progress" role="status"><span id="fw-status"></span><span id="fw-saved"></span></div>
    <div class="fw-grid">
      <section>
        <div class="fw-tools"><strong>Capture</strong><select id="fw-layer">${options(["Source","Projection","Ownership","Depth","Isolate","Mask","Rectified","Wall mask"])}</select>
        <span id="fw-support"></span></div>
        <img id="fw-evidence" alt="Capture evidence">
      </section>
      <section>
        <div class="fw-tools"><strong>3D model</strong><select id="fw-view">${options(["Photo","Orbit","Front","Left","Right","Top"])}</select><select id="fw-mode">${options(["Model","Blend","Wipe","Residual","Balconies"])}</select>
        <input aria-label="Model opacity or wipe" type="range" min="0" max="100" value="50" id="fw-mix"><label><input id="fw-wire" type="checkbox"> Wire</label>
        <select id="fw-fill" aria-label="Occlusion completion" title="Hidden parts follow nearby patterns. They are excluded from the camera score.">
          <option value="all">Completed</option><option value="mark">Inferred in amber</option><option value="hide">Without fill</option>
        </select><button id="fw-inferred" type="button" hidden></button><span id="fw-alignment"></span></div>
        <div id="fw-stage"><img id="fw-photo" alt=""><canvas id="fw-model"></canvas><canvas id="fw-heat"></canvas><canvas id="fw-decks" style="pointer-events:none" hidden></canvas></div>
      </section>
      <aside id="fw-inspector" hidden>
        <strong>Inspect · metres</strong>
        <div id="fw-pick">Click a part in the model</div>
        <select id="fw-scope">${options(["Element","Assembly","Bay","Floor","Same type","Facade"])}</select>
        <div id="fw-envelope" hidden>
          <label>Roof section <select id="fw-section"></select></label>
          <label>Top (m) <input id="fw-roof" type="number" step=".01" min=".25" max="405"></label>
          <label id="fw-fascia-label">Fascia (m) <input id="fw-fascia" type="number" step=".01" min=".05" max="4"></label>
          <label>Eave (m) <input id="fw-eave" type="number" step=".01" min="0" max="2"></label>
        </div>
        <div id="fw-cover" hidden>
          <strong id="fw-origin"></strong>
          <label>Edge drop (m) <input id="fw-short" type="number" min=".1" max="6" step=".01"></label>
          <label title="Outward run per metre of drop across this roof">Run / drop <input id="fw-pitch" type="number" min="0" max=".65" step=".01"></label>
          <label>Seam gap (m) <input id="fw-spacing" type="number" min=".08" max=".8" step=".005"></label>
          <label>Shared finish <input id="fw-finish" type="color"></label>
        </div>
        <div id="fw-sheathing" hidden>
          <label>Window panel <select id="fw-skin"></select></label>
          <label>Drop (m) <input id="fw-drop" type="number" min=".5" max="6" step=".01"></label>
          <label>Outset (m) <input id="fw-slope" type="number" min="0" max="2" step=".01"></label>
          <label>Openings <input id="fw-lights" type="number" min="1" max="20" step="1"></label>
          <label>Finish <input id="fw-metal" type="color"></label>
        </div>
        <div id="fw-return-box" hidden>
          <label>Side return <select id="fw-return"></select></label>
          <label>Drop <input id="fw-return-drop" type="number" step=".001" min=".05" max="8"></label>
          <label>Flare <input id="fw-return-flare" type="number" step=".001" min=".01" max="3"></label>
          <label>Length <input id="fw-return-length" type="number" step=".001" min=".1" max="12"></label>
        </div>
        <div id="fw-extra-box" hidden>
          <label>Estimated detail <select id="fw-extra"></select></label>
          ${[["x","Left"],["y","Base"],["w","Width"],["h","Height"],["d","Depth"]].map(([key,title])=>`<label>${title} <input id="fw-extra-${key}" type="number" step=".0001" min="${key==="x"||key==="y"?-10:.01}" max="${key==="d"?5:410}"></label>`).join("")}
          <label>Finish <input id="fw-extra-color" type="color"></label>
          <button id="fw-extra-remove">Remove detail</button>
        </div>
        <details id="fw-material-box" hidden>
          <summary>Wall materials</summary>
          <label>Strip <select id="fw-material"></select></label>
          <label>Finish <input id="fw-material-color" type="color"></label>
          <label>Projection (m) <input id="fw-material-z" type="number" step=".001" min="-10" max="3"></label>
        </details>
        <div id="fw-fields"></div>
        <div id="fw-parameters" hidden>
          <label id="fw-bay-depth" hidden title="Moves this recessed wall and its openings together. The initial value assumes equal floor heights.">Bay setback (m) <input id="fw-setback" type="number" step=".01" min="-3" max="10"></label>
          <label>Panes <input id="fw-panes" type="number" min="1" max="10"></label>
          <label>Rail height <input id="fw-railHeight" type="number" step=".05" min=".3" max="1.8"></label>
          <label>Guard <select id="fw-style"><option value="panel">Panel</option><option value="pickets">Pickets</option><option value="horizontal">Horizontal bars</option></select></label>
          <div>Offset sets the recessed back. Depth sets the balcony projection. Angle rotates the front edge.</div>
        </div>
        <div class="fw-tools"><select id="fw-shape">${options(["Balcony","Angled balcony","Window","Door","Panel"])}</select>
        <button id="fw-add">Add</button><button id="fw-replace">Replace</button></div>
        <label>Paint <input type="color" id="fw-color"></label>
        <label><input type="checkbox" id="fw-rail"> Rail</label>
        <div class="fw-tools"><button id="fw-lock">Lock</button><button id="fw-unlock">Auto</button>
        <button id="fw-copy">Duplicate</button><button id="fw-delete">Delete</button></div>
        <div class="fw-tools">Repeat <input type="number" id="fw-count" value="2" min="1" max="20">
        <select id="fw-axis"><option>X</option><option>Y</option></select>
        <input type="number" title="Pitch in metres" id="fw-step" value="3" step=".1"><button id="fw-repeat">Apply</button></div>
        <div class="fw-tools"><button id="fw-panel">Try draft panel</button><button id="fw-pattern">Try draft bay</button></div>
        <div class="fw-tools"><button id="fw-undo">Undo</button><button id="fw-reset">Reset fit</button><button id="fw-save">Save</button></div>
      </aside>
    </div>
    <div class="fw-tools"><button id="fw-depth" hidden>Inspect depth ↗</button><span id="fw-details" hidden></span></div>
    <div class="fw-tools fw-under">
      <button id="fw-geo">Height & footprint ↗</button>
      <span>Only the visible facade is fitted. Other sides are shown in grey.</span>
      <button id="fw-original">Hold for original</button>
      <button id="fw-run">Refine current fit</button>
    </div>
    <details id="fw-library"><summary>Save or reuse a reviewed model</summary>
      <div class="fw-tools"><select id="fw-kind">${options(["Element","Assembly","Bay","Design","Family","Extension"])}</select>
      <input id="fw-name" placeholder="Reviewed name"><button id="fw-publish">Save reviewed copy</button>
      <select id="fw-catalog"></select><button id="fw-apply">Replace & fit</button></div>
      Elements, assemblies and bays replace the corresponding selection. Whole designs adapt to the target wall. Similar sizes appear first.
    </details>
    <details><summary>Camera error &amp; GPU</summary>
      <div class="fw-tools"><strong id="fw-score"></strong><span>Lower error and uncovered area are better. Higher edge and relief matches are better.</span></div>
    </details>`;
  const el=k=>root.querySelector("#fw-"+k);
  const status=msg=>{if(!dead)el("status").textContent=msg;};
  let dead=false,loading=false,running=false,stop=false,state,base,pick=0,revision,url,measure,history=[],dirty=false,saves=Promise.resolve(),timer;
  const source=el("photo"),valid=new Image();
  source.src=photo+"source";valid.src=surface+"valid"+suffix;
  el("stage").style.aspectRatio=result.geometry.camera.width+"/"+result.geometry.camera.height;
  el("evidence").style.aspectRatio=el("stage").style.aspectRatio;
  el("support").textContent=result.storeys+" floors · "+Math.round(wall.coverage*100)+"% wall coverage ↑";
  const layer=el("layer");
  layer.onchange=()=>{
    const k=["source","overlay","ownership","depth","picked","mask","crop","valid"][layer.selectedIndex];
    el("evidence").src=["crop","valid","ownership","depth","picked"].includes(k)?surface+k+suffix:photo+k;
  };layer.onchange();
  const rank=el("rank");
  const legacy=result.candidates.length,detail=legacy+1,free=legacy-2;
  let custom=result.has_architecture?detail:legacy,created=!!result.has_custom||!!result.has_architecture,baseline=null,reason="";
  const fetchFit=path=>request(path,{signal:AbortSignal.timeout(90000)});
  result.candidates.forEach((v,i)=>rank.add(new Option(i===free?"From photo · detected layout":i===free+1?"From photo · library details":"Library · "+v.name.replaceAll("_"," "),i)));
  const flat=new Option("My model · photo layout",legacy);
  const detailed=new Option("My model · architectural details",detail);
  rank.add(flat);flat.hidden=!result.has_custom;
  rank.add(detailed);detailed.hidden=!result.has_architecture;
  if(result.learned)rank.add(new Option("Learned · "+(result.learned.outcome==="retained"?"single-view discovery":result.learned.outcome==="provisional"?"provisional":"cross-building refit"),-result.learned.id));
  // Try the cutout reconstruction first, without writing a review until requested.
  rank.value=String(detail);
  const tiers=new Map();
  function geometryTier(parts){
    if(parts.some(p=>p.role==="opening"&&p.z<-.04))return 2;
    return parts.some(p=>p.rail||Math.abs(p.angle||0)>1||Math.abs(p.z)>.22||p.d>.25&&p.role!=="masonry")?1:0;
  }
  const preference=(a,b)=>a.loss-b.loss||b.tier-a.tier;
  const tierNames=["Flat layout","3D relief","3D openings"];
  const errorLabel=loss=>"error "+loss.toFixed(2)+" ↓ lower is better";
  function editMode(open){
    el("inspector").hidden=!open;
    el("edit").setAttribute("aria-pressed",open);
    el("edit").textContent=open?"Done editing":"Edit parts";
  }
  el("grammar").onclick=()=>grammarStudio(request,job,idx,wall.label,+rank.value<0&&result.learned.outcome!=="retained"?result.learned:null);
  el("edit").onclick=()=>{editMode(el("inspector").hidden);inspect();};
  el("keep").onclick=()=>{
    el("library").open=true;el("kind").value="Design";
    if(!el("name").value)el("name").value="Facade "+wall.osm+" / "+wall.face;
    el("name").focus();el("name").select();
  };
  const labels=Object.fromEntries([...rank.options].map(opt=>[opt.value,opt])), rankings=new Map();
  let partMap=null,structure=null;
  el("inferred").onclick=()=>{
    if(!state||running||loading)return;
    const ids=state.parts.flatMap((p,i)=>p.completion?[i]:[]);
    if(!ids.length)return;
    pick=ids[(ids.indexOf(pick)+1)%ids.length];
    el("fill").value="mark";
    scope.value="Element";
    editMode(true);inspect();
  };
  const viewer=fitScene(el("model"),result.geometry,i=>{if(!running&&!loading){pick=partMap?.[i]??i;editMode(true);inspect();}});
  const gl=el("model").getContext("webgl2"),debug=gl?.getExtension("WEBGL_debug_renderer_info");
  const gpu=debug?gl.getParameter(debug.UNMASKED_RENDERER_WEBGL):"WebGL";
  const gpuLine=document.createElement("small");
  gpuLine.textContent=gpu.match(/(?:NVIDIA |AMD |Intel ).*?(?= Direct3D| \(0x|,|\)|$)/)?.[0]||gpu;
  gpuLine.title=gpu;
  el("score").parentNode.append(gpuLine);
  const scope=el("scope"),view=el("view"),mode=el("mode");
  function selection(kind=scope.value){
    const p=state.parts[pick];
    if(!p)return [];
    const floor=q=>Math.floor((q.y+q.h/2)*result.storeys/wall.height);
    return state.parts.flatMap((q,i)=>({
      Element:i===pick,Assembly:q.cell===p.cell,Bay:q.bay===p.bay,Floor:floor(p)===floor(q),
      "Same type":q.type===p.type,Facade:true
    }[kind]?[i]:[]));
  }
  function presented(parts){
    const fill=el("fill").value;
    if(fill==="hide")return parts.filter(p=>!p.completion);
    if(fill==="mark")return parts.map(p=>p.completion?{...p,color:"#f99b21",frame:"#ffca56",infill:"#ff9a19"}:p);
    return parts;
  }
  el("fill").onchange=()=>{
    if(el("fill").value==="hide"&&state?.parts[pick]?.completion)pick=0;
    inspect();
  };
  function display(){
    const fixed=view.value==="Photo",m=fixed?mode.value:"Model",v=el("mix").value;
    source.hidden=m==="Model";el("heat").hidden=m!=="Residual";
    const style=el("model").style;
    el("decks").hidden=m!=="Balconies";
    if(m==="Balconies"&&state)viewer.balconyOverlay(presented(state.parts),el("decks"));
    style.opacity=m==="Blend"?v/100:m==="Residual"||m==="Balconies"?0:1;
    style.clipPath=m==="Wipe"?"inset(0 "+(100-v)+"% 0 0)":"";
    mode.disabled=!fixed||running;el("mix").disabled=!["Wipe","Blend"].includes(m);
  }
  function score(parts){
    const restore=el("model").width!==400;
    if(restore)viewer.size(400);
    viewer.build(parts.filter(p=>!p.completion));
    const s=measure();
    if(restore)viewer.size();
    const measureLabel=v=>v==null?"unknown":v.toFixed(1);
    const metrics=[["Openings",s.openingError],["Balconies",s.railEdges||s.railConfidence?s.balconyError:null],
      ["Setbacks",s.depthError],["Skyline",s.skylineError],["Cover",s.roofError]];
    const components=metrics.map(([k,v])=>k+" "+measureLabel(v)).join(" · ");
    el("score").textContent="Camera "+errorLabel(s.loss)+" · Component errors ↓ "+components;
    el("score").title=[
      "All errors ↓ lower is better. Unknown terms do not vote.",
      "Openings use visible glass. Balconies use slab and guard edges"+
        (s.railConfidence>0?" with image labels.":" without reliable labels."),
      "Setbacks use estimated relative depth order. "+(s.depthPairs||0)+" pairs.",
      s.skyColumns+" visible roof columns · "+s.n+" owned pixels · "+s.missing.toFixed(1)+"% uncovered",
      "RGB error "+s.rgb.toFixed(1)+" ↓ lower is better",
      "Edge match "+(100*s.detail).toFixed(0)+"% · Relief match "+(100*s.shape).toFixed(0)+"% ↑ higher is better"
    ].join("\n");
    return s.loss;
  }
  const additions=()=>state.parts.find(p=>p.relief)?.relief.details||[];
  const returns=()=>state.parts.find(p=>p.relief)?.relief.strips.flatMap(s=>s.roof?.cover?.wrap?[s.roof.cover.wrap]:[])||[];
  const adjustFeature=(id,records,name,fields)=>{
    const select=el(id),panel=el(id+"-box");
    function refresh(){
      const items=records(),index=select.selectedIndex;
      panel.hidden=!items.length;
      select.replaceChildren(...items.map((item,k)=>new Option(name(item,k),k)));
      if(items.length){
        select.selectedIndex=Math.min(items.length-1,Math.max(0,index));
        for(const field of fields)el(id+"-"+field).value=items[select.selectedIndex][field];
      }
    }
    select.onchange=refresh;
    for(const key of fields){
      const input=el(id+"-"+key);
      input.onchange=()=>{
        const item=records()[select.selectedIndex];
        if(!item||!input.value||!input.checkValidity()){refresh();return;}
        modify(()=>{item[key]=key==="color"?input.value:input.valueAsNumber;item.edited=true;});
      };
    }
    return refresh;
  };
  const wallStrips=()=>state.parts.find(p=>p.relief)?.relief.strips||[];
  const showMaterials=adjustFeature("material",wallStrips,p=>p.x.toFixed(1)+"–"+(p.x+p.w).toFixed(1)+" m"+(p.inferred?" · inferred":""),["color"]);
  function showProjection(){
    const s=wallStrips()[el("material").selectedIndex];
    if(!s)return;
    el("material-z").value=s.projection.toFixed(3);
  }
  el("material").addEventListener("change",showProjection);
  el("material-z").onchange=()=>{
    const s=wallStrips()[el("material").selectedIndex],field=el("material-z");
    if(!s||!field.value||!field.checkValidity()){showProjection();return;}
    modify(()=>{
      s.projection=field.valueAsNumber;s.edited=true;
      for(const q of state.parts){
        const mid=q.x+.5*q.w;
        if(q.role==="opening"&&mid>=s.x&&mid<s.x+s.w&&q.y>=state.parts.find(p=>p.relief).relief.base){
          q.plane=s.projection;q.locked=true;
        }
      }
    });
  };
  const showWraps=adjustFeature("return",returns,p=>p.side<0?"Left · estimated":"Right · estimated",["drop","flare","length"]);
  const showAdditions=adjustFeature("extra",additions,(p,i)=>(i+1)+" · "+p.kind+" · "+p.x.toFixed(1)+" m",["x","y","w","h","d","color"]);
  el("extra-remove").onclick=()=>modify(()=>additions().splice(el("extra").selectedIndex,1));
  function roofGroups(){
    const groups=[];
    const strips=[...(state.parts.find(p=>p.relief)?.relief.strips||[])].sort((a,b)=>a.x-b.x);
    for(const s of strips){
      if(!s.roof)continue;
      const previous=groups.at(-1),last=previous?.at(-1);
      if(last&&Math.abs(last.x+last.w-s.x)<.001&&last.roof.top===s.roof.top&&last.roof.cover?.finish===s.roof.cover?.finish)previous.push(s);
      else groups.push([s]);
    }
    return groups;
  }
  const finishFor=cover=>state.parts.find(p=>p.relief)?.relief.finishes?.[cover?.finish];
  const finishFields={pitch:"runPerDrop",spacing:"spacing",finish:"color"};
  function showRoof(){
    el("cover").hidden=true;
    const selected=roofGroups()[el("section").selectedIndex];
    if(!selected)return;
    const {top,band,lip}=selected[0].roof;
    el("roof").value=top.toFixed(2);
    el("fascia").value=band.toFixed(2);
    el("eave").value=lip.toFixed(2);
    const cover=selected[0].roof.cover,finish=finishFor(cover);
    el("fascia-label").hidden=!!cover;
    if(!finish)return;
    el("cover").hidden=false;
    const inferred=selected.some(s=>s.roof.cover.inferred);
    el("origin").textContent="Roof finish "+(cover.finish+1)+" · "+(finish.edited?"edited":inferred?"partly inferred":"from photo");
    el("short").value=cover.drop.toFixed(2);
    for(const [id,key] of Object.entries(finishFields))el(id).value=finish[key];
  }
  el("section").onchange=showRoof;
  for(const id of ["short",...Object.keys(finishFields)]){
    el(id).onchange=()=>{
      const group=roofGroups()[el("section").selectedIndex],field=el(id);
      const finish=finishFor(group?.[0].roof.cover);
      if(!finish||!field.value||!field.checkValidity()){showRoof();return;}
      if(id==="short"&&field.valueAsNumber>=group[0].roof.top){showRoof();return;}
      modify(()=>{
        if(id==="short"){
          for(const s of group){s.roof.cover.drop=field.valueAsNumber;s.roof.cover.edited=true;}
        }else{
          finish[finishFields[id]]=id==="finish"?field.value:field.valueAsNumber;
          finish.edited=true;
        }
      });
    };
  }
  for(const [id,key] of [["roof","top"],["fascia","band"],["eave","lip"]]){
    el(id).onchange=()=>{
      const v=el(id).valueAsNumber,group=roofGroups()[el("section").selectedIndex];
      if(!group||!Number.isFinite(v)||!el(id).checkValidity())return;
      const maxOpening=Math.max(0,...state.parts.filter(p=>p.role==="opening"&&
        p.x<group.at(-1).x+group.at(-1).w&&p.x+p.w>group[0].x).map(p=>p.y+p.h));
      if(key==="top"&&v<maxOpening+.02||key==="band"&&v>=group[0].roof.top){
        status("Keep the top above the openings and the fascia below the roof height");showRoof();return;
      }
      modify(()=>{for(const s of group){s.roof[key]=v;s.roof.edited=true;}});
    };
  }
  const skins=()=>state.parts.find(p=>p.relief)?.relief.skins||[];
  const skinInputs={drop:"drop",slope:"slope",lights:"count",metal:"color"};
  function showSkin(){
    const skin=skins()[el("skin").selectedIndex];
    if(!skin)return;
    for(const id of ["slope","metal"])el(id).parentElement.hidden=!!finishFor(skin);
    for(const [id,k] of Object.entries(skinInputs))el(id).value=skin[k];
  }
  el("skin").onchange=showSkin;
  for(const [id,k] of Object.entries(skinInputs)){
    el(id).onchange=()=>{
      const skin=skins()[el("skin").selectedIndex],field=el(id);
      if(!skin||!field.value||!field.checkValidity())return;
      const val=id==="metal"?field.value:field.valueAsNumber;
      if(id==="drop"&&val<skin.end+.12||id==="lights"&&val>skin.w/.48){
        status("Keep the openings inside the panel and at least 48 cm wide");showSkin();return;
      }
      modify(()=>{skin[k]=val;skin.edited=true;});
    };
  }
  function inset(p){
    if(p?.role!=="opening"||p.type.startsWith("ground"))return;
    const center=p.x+p.w/2;
    return state.parts.find(q=>q.relief)?.relief.strips.find(s=>s.estimated&&center>=s.x&&center<=s.x+s.w);
  }
  el("setback").onchange=()=>{
    const field=el("setback"),strip=inset(state.parts[pick]);
    if(!strip||!field.checkValidity()||field.value===""||Math.abs(strip.projection+field.valueAsNumber)<.00001)return;
    modify(()=>{
      const plane=-field.valueAsNumber;
      const group=state.parts.find(p=>p.relief).relief.strips.filter(s=>
        s===strip||(s.estimated&&strip.group!=null&&s.group===strip.group));
      for(const s of group)Object.assign(s,{projection:plane,edited:true});
      for(const q of state.parts)if(group.includes(inset(q)))Object.assign(q,{plane,locked:true});
    });
  };
  function inspect(){
    if(!state||dead)return;
    if(!state.parts[pick])pick=0;
    const ids=selection(),p=state.parts[pick];
    el("run").textContent=state.resume?"Resume refinement":"Refine current fit";
    const inferred=state.parts.filter(q=>q.completion);
    el("fill").hidden=!inferred.length;
    el("inferred").hidden=!inferred.length;
    el("inferred").textContent=inferred.length+" inferred · inspect ›";
    const checks=structure?.slabs||[],planes=structure?.planes||[];
    el("alignment").textContent=structure?
      checks.filter(t=>t.fit[0]!=null).length+"/"+checks.length+" slab checks · "+
      planes.filter(t=>t.matched).length+"/"+planes.length+" depth steps matched":"";
    el("alignment").title="Original fit · visible slab checks and nearby depth changes with matching direction. Hidden parts are excluded from scoring.";
    el("inferred").title="Inspect next inferred part. Amber parts are excluded from scoring and learning. Entrance locations are assumptions.";
    el("pick").textContent=p?p.type+(p.completion?" · Inferred · "+p.confidence+" confidence · "+p.reason+" · "+Math.round(100*p.coverage)+"% visible":p.inferred?" · extrapolated":"")+" · "+ids.length+" selected · "+ids.filter(i=>state.parts[i].locked).length+" locked"+(p.railEvidence?" · Guard "+p.railEvidence:""):"Empty facade";
    const check=p?.cell!=null&&checks.find(q=>q.cell===p.cell);
    if(check&&!p.completion&&!p.locked)el("pick").textContent+=" · Initial slab edge match "+
      (check.fit[0]==null?"unknown":Math.round(check.fit[0]*100)+"% ↑ higher is better")+
      " · "+Math.round(check.support*100)+"% visible";
    for(const k in fields)el(k).value=round(p?.[k]||0);
    el("parameters").hidden=p?.role!=="opening";
    const strip=inset(p);
    el("bay-depth").hidden=!strip;
    if(strip)el("setback").value=(-strip.projection).toFixed(2);
    for(const k of ["panes","style","railHeight"]){
      el(k).value=p?.[k]??"";
      el(k).parentElement.hidden=k!=="panes"&&!p?.type.startsWith("balcony.");
    }
    const features=state.parts.filter(q=>q.role==="opening");
    const count=term=>features.filter(q=>q.type.includes(term)).length;
    const strips=state.parts.find(q=>q.relief)?.relief.strips||[];
    const recesses=new Set(strips.filter(s=>s.projection<0).map(s=>s.group??s.x));
    showWraps();showAdditions();showMaterials();showProjection();
    const groups=roofGroups(),section=el("section"),last=section.selectedIndex;
    el("envelope").hidden=!groups.length;el("cover").hidden=true;
    section.replaceChildren(...groups.map((g,i)=>new Option((i+1)+" · "+g[0].x.toFixed(1)+"–"+(g.at(-1).x+g.at(-1).w).toFixed(1)+" m",i)));
    if(groups.length){
      section.selectedIndex=Math.min(groups.length-1,Math.max(0,last));
      showRoof();
    }
    const skinList=el("skin"),lastSkin=skinList.selectedIndex;
    el("sheathing").hidden=!skins().length;
    skinList.replaceChildren(...skins().map((s,i)=>new Option((i+1)+" · "+s.x.toFixed(1)+"–"+(s.x+s.w).toFixed(1)+" m",i)));
    if(skins().length){
      skinList.selectedIndex=Math.min(skins().length-1,Math.max(0,lastSkin));showSkin();
    }
    el("depth").hidden=!features.length;
    el("details").hidden=!features.length&&!reason&&!state.architecture?.envelopeOnly;
    el("details").textContent=features.length?
      count("window")+" windows · "+count("ground")+" ground openings · "+count("balcony")+" balconies ("+features.filter(q=>Math.abs(q.angle)>.1).length+" angled) · "+
      (state.parts.some(q=>q.relief?.uncertainFrom!=null)?"Possible neighboring wing · ":"")+
      (additions().length?additions().length+" estimated details · ":"")+
      (recesses.size?recesses.size+" setbacks · ":"")+
      (groups.length?groups.length+" roof sections · ":"Skyline uncertain · ")+
      (strips.some(s=>s.roof?.cover)?"Linked ribbed roof · ":"")+
      (skins().length?skins().length+" window panels · ":"")+
      (features.some(q=>q.inferred)?features.filter(q=>q.inferred).length+" extrapolated · ":"")+
      features.filter(q=>q.rail).length+" guards · "+(state.architecture?.device?.toUpperCase()||"3D")+
      " · Depth and roof shape estimated. Click to edit.":state.architecture?.reason||reason;
    el("color").value=p?.color||"#aaaaaa";el("rail").checked=!!p?.rail;
    tiers.set(rank.value,geometryTier(state.parts.filter(q=>!q.completion)));
    if(measure&&view.value==="Photo")record(rank.value,score(state.parts));
    updateSummary();
    const showing=presented(state.parts);
    partMap=showing.length===state.parts.length?null:state.parts.flatMap((p,j)=>p.completion?[]:[j]);
    const marked=partMap?ids.map(i=>partMap.indexOf(i)).filter(i=>i>=0):ids;
    viewer.build(showing,el("inspector").hidden?[]:marked,el("wire").checked);
    if(view.value!=="Photo")el("score").textContent="Return to Photo to measure the fit";
    el("undo").disabled=!history.length;
    display();
  }
  el("depth").onclick=()=>{
    if(state.parts[pick]?.role!=="opening"){
      const features=state.parts.filter(q=>q.role==="opening");
      const best=features.filter(q=>q.angle).sort((a,b)=>Math.abs(b.angle)-Math.abs(a.angle))[0]||features[0];
      if(!best)return;
      pick=state.parts.indexOf(best);
    }
    view.value="Orbit";viewer.inspectDepth(state.parts[pick]);inspect();
  };
  view.onchange=()=>{viewer.pose(view.value);inspect();};
  scope.onchange=el("wire").onchange=inspect;mode.onchange=()=>{display();updateSummary();};el("mix").oninput=display;
  el("original").onpointerdown=e=>{
    if(!state||running)return;
    e.target.setPointerCapture(e.pointerId);viewer.build(base);if(measure&&view.value==="Photo"){score(base);viewer.build(presented(base));}
  };
  el("original").onlostpointercapture=inspect;
  const geo=document.getElementById("ax-edit");
  el("geo").disabled=!geo||geo.hidden||geo.disabled;
  el("geo").onclick=async()=>{if(await save()===false||dead)return;root.closest("dialog").close();if(geometryEditor)geometryEditor();else geo.click();};
  function save(publish){
    clearTimeout(timer);
    if(!state||(!dirty&&!publish))return saves;
    const body={edit:clone(state),publish},target=url;
    dirty=false;
    saves=saves.then(async()=>{
      if(!dead)el("saved").textContent="Saving…";
      const r=await request(target,{method:"POST",headers:{"X-Atlas":"local","Content-Type":"application/json"},body:JSON.stringify({...body,revision})});
      revision=r.revision;
      if(+target.split("/").pop()===detail){
        created=true;custom=detail;detailed.textContent=detailed.textContent.replace("Preview","My model");
        if(!dead&&!running&&!loading)updateSummary();
      }
      if(!dead)el("saved").textContent="Saved · revision "+revision;
      return true;
    }).catch(e=>{dirty=true;status("Unsaved · "+e.message);if(!dead)el("saved").textContent="";return false;});
    return saves;
  }
  function checkpoint(){
    history.push({state:clone(state),pick});if(history.length>12)history.shift();
  }
  function changed(){
    rankings.delete(rank.value);
    labels[+rank.value].textContent=labels[+rank.value].dataset.name||labels[+rank.value].textContent;
    delete state.resume;dirty=true;clearTimeout(timer);timer=setTimeout(()=>save(),600);
    el("saved").textContent="Edited";inspect();
  }
  function modify(fn){
    if(!state||running||loading)return;
    checkpoint();fn(selection());changed();
  }
  for(const [k,label] of Object.entries(fields)){
    el("fields").insertAdjacentHTML("beforeend",'<label>'+label+'<input id="fw-'+k+'" type="number" step=".05"></label>');
    el(k).onchange=()=>modify(ids=>{
      const delta=el(k).valueAsNumber-(state.parts[pick]?.[k]||0);
      if(Number.isFinite(delta))for(const i of ids){
        const p=state.parts[i];p[k]=Math.max(["w","h","d"].includes(k)?.01:-200,Math.min(200,(p[k]||0)+delta));p.locked=true;
      }
    });
  }
  for(const k of ["panes","style","railHeight"])el(k).onchange=()=>modify(ids=>{
    const v=k==="style"?el(k).value:el(k).valueAsNumber;
    if(k!=="style"&&!el(k).checkValidity()||!el(k).value)return;
    for(const i of ids)if(state.parts[i].role==="opening")Object.assign(state.parts[i],{[k]:v,locked:true});
  });
  for(const k of ["color","rail"])el(k).onchange=()=>modify(ids=>ids.forEach(i=>Object.assign(state.parts[i],{[k]:k==="rail"?el(k).checked:el(k).value,locked:true})));
  for(const k of ["lock","unlock"])el(k).onclick=()=>modify(ids=>ids.forEach(i=>state.parts[i].locked=k==="lock"));
  el("panel").hidden=!result.drafts.element;
  el("pattern").hidden=!result.drafts.pattern;
  el("panel").onclick=()=>modify(()=>{
    const {node,box_px:[x,y,w,h],raster_px:[W,H]}=result.drafts.element;
    const color="#"+node.palette.surface.map(v=>v.toString(16).padStart(2,"0")).join("");
    const id="draft-"+state.parts.length;
    pick=state.parts.length;
    state.parts.push({type:"draft.panel",cell:id,bay:id,role:"custom",x:x/W*wall.width,
      y:(1-(y+h)/H)*wall.height,w:w/W*wall.width,h:h/H*wall.height,z:.05,d:.12,color,locked:true});
    status("Draft panel · offset and depth are provisional");
  });
  el("pattern").onclick=async()=>{
    const target=url;
    try{
      const data=await request(target.slice(0,target.lastIndexOf("/")+1)+free);
      if(dead||target!==url||running||loading)return;
      const pattern=result.drafts.pattern.node;
      const cells=data.parts.filter(p=>p.role==="cell");
      const match=cells.find(c=>Math.abs(c.w-pattern.size[0])<.06&&
        cells.filter(p=>p.bay===c.bay).every((p,i)=>p.type===pattern.children[i]?.type));
      if(!match)return status("No resolved match for the draft bay");
      modify(()=>{
        const ids=new Set(selection("Bay")),incoming=data.parts.filter(p=>p.bay===match.bay);
        if(!ids.size)return;
        const a=bounds(incoming),b=bounds([...ids].map(i=>state.parts[i])),prefix=Date.now()+"-";
        state.parts=state.parts.filter((_,i)=>!ids.has(i));pick=state.parts.length;
        for(const p of incoming)state.parts.push({...p,bay:prefix+p.bay,cell:prefix+p.cell,
           x:b.x+(p.x-a.x)*b.w/a.w,w:p.w*b.w/a.w});
        scope.value="Bay";
        status("Draft bay applied to selection");
      });
    }catch(e){status(e.message);}
  };
  function design(replace){
    modify(ids=>{
      const kind=el("shape").value;
      const selected=new Set(ids);
      const templates=replace?ids.map(i=>state.parts[i]):[state.parts[pick]||{x:0,y:0,w:3,h:3,z:0}];
      if(!templates.length||state.parts.length+templates.length*5>25000)return status("Choose a smaller selection");
      if(replace)state.parts=state.parts.filter((_,i)=>!selected.has(i));
      pick=state.parts.length;
      for(const q of templates){
        const id="new-"+Date.now()+"-"+state.parts.length;
        const w=replace?q.w:Math.min(3,Math.max(1.2,q.w)),h=replace?q.h:2.2;
        const part=(type,x,y,width,height,z,d,color,angle=0,rail=false)=>{
          state.parts.push({bay:q.bay||id,cell:replace?q.cell:id,type,role:"custom",locked:true,
            x:q.x+x,y:q.y+y,w:width,h:height,z:q.z+z,d,color,angle,rail});
        };
        if(+rank.value===detail&&kind!=="Panel"){
          const terrace=kind.toLowerCase().includes("balcony");
          state.parts.push({type:terrace?"balcony.custom":kind==="Door"?"ground.door":"window.recessed",
            role:"opening",cell:id,bay:q.role==="opening"?q.bay:id,x:q.x,y:q.y,w,h,
            z:terrace?-.75:-.17,d:terrace?.8:.08,angle:kind==="Angled balcony"?12:0,
            panes:2,rail:terrace,style:"panel",railHeight:1,color:"#52657a",locked:true});
        }else if(kind.includes("balcony")||kind==="Balcony"){
          const angle=kind==="Balcony"?0:12;
          part("balcony.slab",0,0,w,.17,.05,1.15,"#c6c1b6",angle,true);
          part("balcony.parapet",0,.17,w,.68,1.12,.09,"#eee9df",angle);
        }else if(kind==="Panel"){
          part("wall.panel",0,0,w,h,.03,.12,"#e8e2d5");
        }else{
          const door=kind==="Door";
          part(kind+".frame",0,0,w,h,.05,.08,"#e7e4dc");
          part(kind+".glass",w*.06,h*.06,w*.88,h*.88,.13,.02,"#425868");
          if(!door)part("window.mullion",w*.49,h*.06,w*.02,h*.88,.15,.04,"#e7e4dc");
        }
      }
    });
  }
  el("add").onclick=()=>design(false);
  el("replace").onclick=()=>design(true);
  el("delete").onclick=()=>modify(ids=>{const set=new Set(ids);state.parts=state.parts.filter((_,i)=>!set.has(i));pick=0;});
  function repeat(n,axis,step){
    modify(ids=>{
      if(state.parts.length+n*ids.length>25000||!Number.isFinite(step))return status("Check repeat pitch and part count");
      for(let j=1;j<=n;j++){
        const prefix=state.parts.length+"-";
        for(const i of ids){
          const p=state.parts[i];state.parts.push({...p,[axis]:p[axis]+j*step,bay:prefix+p.bay,cell:prefix+p.cell,locked:true});
        }
      }
      pick=Math.max(0,state.parts.length-1);
    });
  }
  el("copy").onclick=()=>repeat(1,"x",.5);
  el("repeat").onclick=()=>repeat(Math.min(20,Math.floor(+el("count").value)),el("axis").value.toLowerCase(),el("step").valueAsNumber);
  el("undo").onclick=()=>{if(history.length){({state,pick}=history.pop());changed();}};
  el("reset").onclick=()=>modify(()=>{state={parts:clone(base),baseline:+rank.value===custom?baseline:undefined};pick=0;});
  el("save").onclick=()=>{dirty=true;save();};

  function busy(value){
    for(const node of root.querySelectorAll("button,input,select"))node.disabled=value;
    el("stop").hidden=!running;el("stop").disabled=!running;
    el("create").hidden=running;
    el("create").disabled=value||!measure;el("geo").disabled=value||!geo||geo.hidden||geo.disabled;
    el("compare").disabled=el("run").disabled=value||!measure;
  }
  async function load(){
    loading=true;busy(true);
    try{
      if(await save()===false)return;
      if(dead)return;
      const prefix="fit/"+version+"/"+scene+"/"+wall.label+"/";
      let next=prefix+rank.value,data;
      const preview=+rank.value===detail&&!url;
      let clock;
      if(preview){
        const start=performance.now();
        const tick=()=>status("Reading openings, recesses and balcony edges · "+Math.floor((performance.now()-start)/1000)+" s");
        tick();clock=setInterval(tick,1000);el("bar").removeAttribute("value");
      }else status("Resolving geometry…");
      try{
        data=await fetchFit(next);
        if(preview&&!dead){
          detailed.hidden=false;
          if(!data.edit)detailed.textContent="Preview · architectural details";
        }
      }catch(e){
        if(!preview||dead)throw e;
        reason=e.message+". Showing the available fit.";
        rank.value=String(result.has_custom?legacy:result.learned?-result.learned.id:0);
        next=prefix+rank.value;
        data=await fetchFit(next);
      }finally{clearInterval(clock);}
      if(dead)return;
      el("saved").textContent="";
      structure=data.structure||null;
      url=next;revision=data.revision;base=data.parts;state=data.edit||{parts:clone(base)};
      if(+rank.value===detail)state.architecture??=data.architecture;
      if(+rank.value===custom&&state.baseline&&!baseline)baseline=state.baseline;
      pick=0;history=[];
      status((revision?"Restored revision "+revision:"Original fit")+" · "+base.length+" parts"+(state.resume?" · Refine to resume":""));
      el("bar").value=0;
    }catch(e){status(e.message);}
    finally{
      if(!dead){
        if(url)rank.value=url.split("/").pop();
        loading=false;busy(!state);rank.disabled=false;inspect();
      }
    }
  }
  rank.onchange=load;
  el("stop").onclick=()=>{stop=true;status("Pausing at checkpoint…");};
  function record(id,loss){
    rankings.set(id,loss);
    if(baseline&&+id>=0&&+id<free){
      const winner=[...rankings].filter(([i])=>+i>=0&&+i<free).map(([id,loss])=>({id,loss,tier:tiers.get(id)||0})).sort(preference)[0];
      if(preference(winner,{tier:0,...baseline})<0||baseline.id===id)baseline=winner;
    }
    const opt=labels[+id];
    opt.dataset.name??=opt.textContent;
    if(created&&+id===detail)opt.dataset.name="My model · architectural details";
    opt.textContent=errorLabel(loss)+" · "+opt.dataset.name;
    opt.title=opt.textContent;
  }
  function updateSummary(){
    const mine=+rank.value===custom,loss=rankings.get(rank.value);
    el("run").hidden=mine;
    el("arch").hidden=!created||custom===detail||running;
    el("loss").textContent=tierNames[tiers.get(rank.value)||0]+" · 3D camera check";
    if(mode.value==="Balconies"&&view.value==="Photo")el("loss").textContent+=" · Green outlines show projected balcony fronts";
    if(mode.value==="Residual"&&view.value==="Photo")el("loss").textContent+=" · Redder = higher error";
    el("loss").title="Compare visible depth order, openings, balcony edges, roof contours and appearance. Lower error is better.";
    el("best").hidden=!baseline;el("custom").hidden=!created;
    el("custom").setAttribute("aria-pressed",mine);
    el("best").setAttribute("aria-pressed",baseline?.id===rank.value);
    el("create").textContent=!created?"Create new model":!mine?"Open my model":state.resume?"Resume new model":"Improve my model";
    el("title").textContent=created?"Your custom facade":+rank.value===detail?"Architectural preview":"Create a new facade from this photo";
    el("guide").textContent=created?"Compare your saved model with the library or keep refining it.":"Detect repeated windows, recesses, balcony angles and guards. Keep existing fits as separate comparisons.";
    if(!created&&+rank.value===detail)el("guide").textContent="Create a model to refine these openings, compare with the library and save your work.";
    if(+rank.value<0){
      if(result.learned.outcome==="retained"){
        el("title").textContent="Learned from this image";
        el("guide").textContent="Single-view discovery retained after cross-building tests. Roof and depth estimates are editable.";
        return;
      }
      el("title").textContent=result.learned.outcome==="provisional"?"Provisional · compared to a plain wall":"Cross-building refit";
      el("guide").textContent="Learned from "+result.learned.path.map(r=>"#"+r.idx+" · "+r.support+" buildings").join("  /  ")+". Edit parts here or open Grammar studio for a separate rule copy.";
      return;
    }
    const ownLoss=rankings.get(String(custom));
    if(created&&baseline&&ownLoss!=null){
      const diff=baseline.loss-ownLoss;
      el("title").textContent=custom===detail?"Architectural model · geometry preferred":"Custom model comparison";
      el("guide").textContent="Camera error ↓ lower is better   ·   My model "+ownLoss.toFixed(2)+"   ·   Best library "+baseline.loss.toFixed(2)+
        "   ·   "+(100*Math.abs(diff)/Math.max(.001,baseline.loss)).toFixed(1)+"% "+(diff>=0?"lower":"higher")+" error on visible pixels";
    }
  }
  async function selectModel(id){
    if(dead||running||loading)return;
    rank.value=String(id);view.value="Photo";viewer.pose("Photo");await load();
  }
  el("best").onclick=()=>selectModel(baseline.id);
  el("custom").onclick=()=>selectModel(custom);
  el("create").onclick=()=>{
    if(!created)return compare(true);
    if(+rank.value!==custom)return selectModel(custom);
    return el("run").onclick();
  };
  el("arch").onclick=()=>compare(true);
  el("compare").onclick=()=>compare(false);
  async function compare(create){
    if(!measure||running||loading)return;
    running=true;stop=false;busy(true);
    view.value="Photo";viewer.pose("Photo");viewer.size(400);display();
    const choices=[...rank.options].filter(opt=>!opt.hidden);
    const bar=el("bar");bar.max=choices.length;bar.value=0;
    let seed=null,refine=false;
    try{
      if(await save()===false)return;
      for(const opt of choices){
        if(dead||stop)break;
        const id=opt.value;
        status("Comparing "+(bar.value+1)+" of "+choices.length+" · "+(opt.dataset.name||opt.textContent));
        const data=id===rank.value?{edit:state}:await fetchFit(url.slice(0,url.lastIndexOf("/")+1)+id);
        if(dead)return;
        const parts=data.edit?.parts||data.parts,loss=score(parts);
        const tier=geometryTier(parts);
        tiers.set(id,tier);
        record(id,loss);
        if(create&&+id<legacy&&(!seed||preference({tier,loss},seed)<0))seed={parts:clone(parts),id,loss,tier};
        bar.value++;await frame();
      }
      if(!stop&&!dead){
        const sorted=choices.map(o=>({id:o.value,loss:rankings.get(o.value),tier:tiers.get(o.value)})).sort(preference);
        baseline=sorted.find(v=>+v.id>=0&&+v.id<free);
        if(create){
          const prefix=url.slice(0,url.lastIndexOf("/")+1);
          let next=prefix+detail,previous;
          const started=performance.now();
          const progress=()=>status("Detecting floor repeats, window reveals and sloping rail edges · "+Math.floor((performance.now()-started)/1000)+" s");
          progress();bar.removeAttribute("value");
          const clock=setInterval(progress,1000);
          try{
            previous=await fetchFit(next);
            reason="";
          }catch(e){
            if(dead||stop)return;
            if(!/No reliable repeated|No supported repeated/.test(e.message))throw e;
            reason=e.message+". Using the strongest available geometry.";
            if(created){status(reason);return;}
            next=prefix+legacy;previous=await fetchFit(next);
          }finally{clearInterval(clock);bar.value=0;}
          if(dead||stop)return;
          custom=previous.architecture?detail:legacy;
          if(dead||stop)return;
          structure=previous.structure||null;
          url=next;revision=previous.revision;base=previous.parts;
          state=previous.edit||{parts:previous.architecture?clone(base):seed.parts,seed:previous.architecture?"architecture":seed.id,baseline,architecture:previous.architecture};
          created=true;labels[custom].hidden=false;rank.value=String(custom);
          pick=0;history=[];dirty=!previous.edit;
          if(await save()===false)return;
          refine=!previous.edit&&!stop;
          status(refine?"Optimizing photo layout…":"Opened saved model");
        }else{
          rank.value=sorted[0].id;
          await load();
          status(tierNames[sorted[0].tier]+" selected · structure-weighted camera error ↓ lower is better");
          bar.value=choices.length;
        }
      }else status("Comparison stopped · existing fits preserved");
    }catch(e){status(e.message);}
    finally{running=false;if(!dead){busy(false);viewer.size();inspect();}}
    if(refine&&!dead)await el("run").onclick();
  }
  el("run").onclick=async()=>{
    if(!measure||running)return;
    running=true;stop=false;busy(true);checkpoint();
    view.value="Photo";viewer.pose("Photo");viewer.size(400);display();
    const trials=[];
    for(const scale of [1,.4,.15])for(const [field,step] of Object.entries({x:.3,y:.25,z:.25,d:.12,w:.12,h:.12}))
      for(const sign of [-1,1])trials.push([field,step*scale*sign]);
    // Keep an entire bay together while testing local offsets and relief.
    const groups=new Map();
    if(+rank.value===detail){
      for(const p of state.parts)if(p.role==="opening"&&!groups.has(p.bay))groups.set(p.bay,Math.min(7,Math.max(0,Math.floor(8*(p.x+p.w/2)/wall.width))));
      for(const band of new Set(groups.values()))for(const [field,step] of [["y",.14],["z",.18]])
        for(const sign of [-1,1])trials.push([field,step*sign,band]);
    }
    if(+rank.value===detail){
      for(const [key,step] of Object.entries({frame:35,panes:1,railHeight:.12,angle:3,z:.08,d:.12,x:.09,y:.08,color:20}))
        for(const sign of [-1,1])trials.push([key,sign*step,"local"]);
    }
    clearTimeout(timer);
    const bar=el("bar");bar.max=trials.length;
    try{
      let best=score(state.parts),neighborhoods=false;
      for(let j=state.resume||0;j<trials.length;j++){
        if(dead||stop)break;
        const [k,delta,band]=trials[j];
        const local=band==="local";
        if(local&&!neighborhoods){measure.assign(state.parts);neighborhoods=true;}
        let before;
        if(local){score(state.parts);before=measure.local();}
        let test=state.parts.map(p=>{
          if(p.completion)return p;
          if(local){
            if(p.locked||p.role!=="opening")return p;
            const terrace=p.type.startsWith("balcony.");
            if(k==="frame"||k==="color"){
              if(!p[k])return p;
              const tint=p[k].slice(1).match(/../g).map(s=>Math.min(255,Math.max(0,parseInt(s,16)+delta)).toString(16).padStart(2,"0")).join("");
              return {...p,[k]:"#"+tint};
            }
            if(["d","railHeight","angle"].includes(k)&&!terrace||k==="angle"&&!p.angle)return p;
            const q={...p,[k]:p[k]+delta};
            if(!Number.isFinite(q[k])||q.x<0||q.y<0||q.x+q.w>wall.width||q.y+q.h>wall.height||
              q.panes<1||q.panes>6||q.railHeight<.75||q.railHeight>1.3||q.z>-.07||q.z< -1.6||q.d<.08||
              Math.abs(q.angle)>32||Math.abs(q.x-p.x)>.16)return p;
            if(k==="x"||k==="y"){
              const overlaps=state.parts.some(o=>o!==p&&o.role==="opening"&&
                q.x<o.x+o.w-.005&&q.x+q.w>o.x+.005&&q.y<o.y+o.h-.005&&q.y+q.h>o.y+.005);
              if(overlaps)return p;
            }
            return q;
          }
          if((band!==undefined&&groups.get(p.bay)!==band)||p.locked||(["d","h","w"].includes(k)&&p.role==="cell"))return p;
          if(+rank.value===detail){
            if(p.role!=="opening")return p;
            if(p.type.startsWith("ground."))return p;
            const balcony=p.type.startsWith("balcony.");
            if(k==="d"&&!balcony)return p;
            const shift=delta*.3;
            const q={...p,[k]:p[k]+shift};
            if(k==="w")q.x-=shift/2;
            if(k==="h")q.y-=shift/2;
            if(q.z>-.07||q.z< -1.6||q.d<.08||q.w<.35||q.h<.45||q.x<0||q.y<0||q.x+q.w>wall.width||q.y+q.h>wall.height)return p;
            return q;
          }
          const q={...p,[k]:p[k]+delta};
          if(q.d<.01||q.w<.04||q.h<.04||q.d>4||q.x<-.5||q.y<-.5||q.x+q.w>wall.width+.5||q.y+q.h>wall.height+.5)return p;
          if(k==="w")q.x-=delta/2;
          if(k==="h")q.y-=delta/2;
          return q;
        });
        if(local){
          score(test);
          const after=measure.local();
          test=test.map((p,i)=>after[i]+2<before[i]?p:state.parts[i]);
        }
        const loss=score(test);
        if(loss<best){best=loss;state.parts=test;}
        state.resume=j+1;dirty=true;bar.value=j+1;
        status("Trial "+(j+1)+"/"+trials.length+" · "+(local?"Individual openings":band===undefined?"Whole wall":"Bay group "+(band+1))+" · "+(fields[k]||k)+" · best "+errorLabel(best));
        if((j+1)%6===0&&await save()===false)return;
        await frame();
      }
      record(rank.value,best);
      if(state.resume===trials.length)delete state.resume;
      dirty=true;
      if(await save()&&!dead)status((stop?"Paused":"Finished")+" · best "+errorLabel(best));
    }catch(e){status(e.message);}
    finally{measure.release();running=false;if(!dead){busy(false);viewer.size();inspect();}}
  };
  const catalog=el("catalog");
  async function library(){
    const items=await request("fit-library");
    if(dead)return;
    catalog.replaceChildren();
    const diff=i=>Math.abs(Math.log(i.width/wall.width))+Math.abs(Math.log(i.height/wall.height));
    for(const item of items.sort((a,b)=>diff(a)-diff(b))){
      const opt=new Option(item.kind+" · "+item.name,item.id);
      opt.title="From "+item.parent+" · revision "+item.revision;catalog.add(opt);
    }
    if(!items.length)catalog.add(new Option("No reviewed items",""));
  }
  const group=k=>["Element","Assembly","Bay"].includes(k)?k:"Facade";
  el("publish").onclick=async()=>{
    const kind=el("kind").value,name=el("name").value.trim();
    const parts=selection(group(kind)).map(i=>state.parts[i]).filter(p=>!p.completion);
    if(!parts.length)return status("Inferred parts stay with the wall. Choose a measured part to publish.");
    if(!name||!parts.length)return status("Select geometry and enter a name.");
    if(kind==="Extension"&&(+rank.value<0||+rank.value>=free))return status("Select a library parent for an extension.");
    if(await save({name,kind,parts,footprint,width:wall.width,height:wall.height,job,idx,storeys:result.storeys})){
      status("Added "+name+" to reviewed Atlas library");await library().catch(e=>status(e.message));
    }
  };
  function bounds(parts){
    const x=Math.min(...parts.map(p=>p.x)),y=Math.min(...parts.map(p=>p.y));
    return {x,y,w:Math.max(...parts.map(p=>p.x+p.w))-x,h:Math.max(...parts.map(p=>p.y+p.h))-y};
  }
  el("apply").onclick=async()=>{
    if(!catalog.value)return;
    const target=url,id=catalog.value;
    try{
      const item=await request("fit-library/"+id);
      if(dead||target!==url||running||loading)return;
      modify(()=>{
        const kind=group(item.kind),ids=new Set(selection(kind));
        if(!ids.size)return;
        const whole=kind==="Facade";
        const a=whole?{x:0,y:0,w:item.width,h:item.height}:bounds(item.parts);
        const b=whole?{x:0,y:0,w:wall.width,h:wall.height}:bounds([...ids].map(i=>state.parts[i]));
        const old=state.parts[pick],prefix=Date.now()+"-";
        state.parts=state.parts.filter((_,i)=>!ids.has(i));pick=state.parts.length;
        for(const p of item.parts)state.parts.push({...p,from:+id,locked:false,
          bay:whole?prefix+p.bay:old.bay,cell:whole||kind==="Bay"?prefix+p.cell:old.cell,
          x:b.x+(p.x-a.x)*b.w/a.w,y:b.y+(p.y-a.y)*b.h/a.h,w:p.w*b.w/a.w,h:p.h*b.h/a.h});
      });
      el("run").click();
    }catch(e){status(e.message);}
  };
  library().catch(e=>status(e.message));
  metric(source,valid,wall,el("model"),el("heat")).then(fn=>{
    if(dead)return;measure=fn;if(!loading&&state){el("create").disabled=el("compare").disabled=el("run").disabled=false;inspect();}
  }).catch(e=>status("Refinement unavailable · "+e.message));
  load();
  return {
    async flush(){
      stop=true;
      if(dirty||running)status("Saving changes before closing…");
      return (await save())!==false;
    },
    dispose(){dead=true;stop=true;save();viewer.dispose();}
  };
}
