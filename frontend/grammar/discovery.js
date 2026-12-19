import {atlasPath} from "./atlas_path.js";
import {workbench} from "./fit3d.js";
export function discoveryDialog(request){
  const dialog=document.createElement("dialog");
  dialog.id="ax-discovery";
  dialog.innerHTML=`
    <header><strong>Facade studio</strong><span id="fd-title"></span><button id="fd-close">Close</button></header>

    <div id="fd-start" class="fw-hero"><div><strong>Find a facade for this wall</strong>
    <div>Start with a library search and two layouts from the photo. Then choose Create new model to optimize your own copy.</div></div>
    <button id="fd-one" disabled>Fit this wall</button></div>
    <div id="fd-work"></div>
    <progress id="fd-bar" max="1" value="0"></progress><p id="fd-progress" role="status"></p>
    <details id="fd-search"><summary>Wall search, batch &amp; export</summary><div id="fd-options">${["element","pattern","design","type"].map((k,i)=>`<label><input type="checkbox" checked value="${k}"> ${["Element","Bay pattern","Facade design","Building type"][i]}</label>`).join("")}</div>
    <button id="fd-export">Export selected drafts</button><div id="fd-list"></div><div class="fd-actions"><button id="fd-frame">Fit all walls in photo</button><button id="fd-all">Fit all survey walls</button>
    <button id="fd-pause">Pause after wall</button></div>

    <p id="fd-score"></p></details><details open id="fd-flat"><summary>Rectified comparisons</summary><div id="fd-images"></div></details>`;
  document.body.append(dialog);
  const el=k=>dialog.querySelector("#fd-"+k);
  let geometryEditor,studio,path,serial=0,timer,result,source;
  const selected=()=>Object.fromEntries(Object.entries(result?.drafts||{}).filter(([k])=>el("options").querySelector('[value="'+k+'"]').checked));
  function list(){
    el("list").replaceChildren();
    for(const [kind,d] of Object.entries(selected())){
      const p=document.createElement("p");
      p.textContent=kind.toUpperCase()+" · "+d.summary;
      el("list").append(p);
    }
    el("export").disabled=!Object.keys(selected()).length;
    if(result&&el("export").disabled)el("list").textContent="No supported drafts at these levels.";
  }
  function picture(title,url){
    const figure=document.createElement("figure"),caption=document.createElement("figcaption"),image=new Image();
    caption.textContent=title;image.src=url;image.alt=title;figure.append(image,caption);el("images").append(figure);
  }
  async function poll(mode){
    const token=++serial;
    clearTimeout(timer);
    try{
      if(mode){
        el("one").disabled=el("frame").disabled=el("all").disabled=true;
        el("progress").hidden=false;
        el("progress").textContent="Submitting…";
        const a=await request(path+"?mode="+mode,{method:"POST",headers:{"X-Atlas":"local"}});
        if(token!==serial)return;
        if(a.queued===0)el("progress").textContent="No pending eligible walls. Cached results retained.";
      }
      const data=await request(path);
      if(token!==serial)return;
      const t=data.task,r=data.result;
      const active=["running","pausing"].includes(t.state);
      el("start").hidden=!!r;
      el("bar").hidden=!active;
      el("progress").hidden=!!r&&!active&&!t.failed;
      if(r&&!r.candidates)el("search").open=true;
      el("search").querySelector("summary").textContent=active?"Batch · "+t.done+" / "+t.total+" · "+t.message:"Wall search, batch & export";
      el("bar").max=t.total||1;el("bar").value=t.done||0;
      if(!t.id&&!mode)el("progress").textContent=r?"Saved wall fit":"Ready to fit.";
      if(t.id&&(!mode||active||mode==="pause"))el("progress").textContent="Search "+t.id+" · run "+t.job+" · "+t.state+" · "+t.done+"/"+t.total+" · "+t.failed+" errors · "+t.message;
      el("pause").disabled=t.state!=="running";
      el("frame").disabled=el("all").disabled=active;el("one").disabled=active||!!r;
      if(r&&!result){
        result=r;
        source={...source,scene:data.scene,version:data.version};
        el("score").textContent=r.status+(r.closest?" · "+r.closest+" · "+r.families+" layouts · Rectified error ↓ lower is better · library "+r.error+" / free "+r.free_error+" · "+Math.round(r.unexplained*100)+"% unexplained ↓ lower is better":"");
        for(const [name,jpeg] of Object.entries(r.previews||{}))picture(name,"data:image/jpeg;base64,"+jpeg);
        list();
        if(r.candidates){
          el("search").open=active;
          el("flat").open=false;
          studio=workbench(el("work"),request,source,r,geometryEditor);
        }
      }
      if(active)timer=setTimeout(()=>poll(),1100);
    }catch(e){if(token===serial){
      el("progress").hidden=false;el("progress").textContent=e.message;
      el("one").disabled=!!result;el("frame").disabled=el("all").disabled=false;
    }}
  }
  el("options").onchange=list;
  el("close").onclick=async()=>{
    if(!studio||await studio.flush())dialog.close();
    else if(confirm("Save failed. Close and discard unsaved changes?"))dialog.close();
  };
  dialog.oncancel=e=>{e.preventDefault();el("close").click();};
  dialog.onclose=()=>{studio?.dispose();studio=null;el('work').replaceChildren();el('flat').open=true;serial++;clearTimeout(timer);};
  el("one").onclick=()=>poll("wall");
  el("frame").onclick=()=>poll("frame");
  el("all").onclick=()=>poll("batch");
  el("pause").onclick=()=>poll("pause");
  el("export").onclick=()=>{
    const a=document.createElement("a");
    const {previews,...scores}=result;
    a.href=URL.createObjectURL(new Blob([JSON.stringify({source,...scores,drafts:selected()},null,2)],{type:"application/json"}));
    a.download="draft-"+source.job+"-"+source.idx+"-"+source.wall.label+".json";
    a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000);
  };
  return (job,idx,wall,edit)=>{
    el("start").hidden=false;el("one").disabled=true;
    el("progress").hidden=false;el("bar").hidden=true;
    el("search").open=false;
    geometryEditor=edit;
    source={job,idx,wall};path="search/"+job+"/"+idx+"/"+wall.label;
    result=null;list();
    el("title").textContent="#"+idx+" · "+wall.osm+" / "+wall.face;
    el("score").textContent="";el("progress").textContent="Checking saved fits…";
    el("images").replaceChildren();
    picture("Observed",atlasPath+"surface/"+job+"/"+idx+"/crop?label="+wall.label);
    dialog.showModal();poll();
  };
}
