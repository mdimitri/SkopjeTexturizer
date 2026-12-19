"""Render local pilot contact sheets using the same camera and viewer geometry as Atlas."""
import os
import threading
import time
import uvicorn
from playwright.sync_api import sync_playwright


SHEET="""async ({ids,run,job})=>{
  const {fitScene}=await import("/static/grammar/fit_scene.js");
  const {WebGLRenderer}=await import("three");
  const canvas=document.createElement("canvas");
  const renderer=new WebGLRenderer({canvas,alpha:true,antialias:true,powerPreference:"high-performance"});
  const div=document.createElement("div");
  div.style="position:fixed;inset:0;z-index:10000;background:#f6fafc;overflow:hidden;font:16px Segoe UI;color:#143348;padding:14px;box-sizing:border-box";
  document.body.append(div);
  const api=async path=>(await fetch("/atlas/"+path)).json();
  const rows=await api("learning-run/"+run+"/walls");
  const jobs=[];
  function add(parent,tag,style,label){
    const el=document.createElement(tag);el.style=style;el.textContent=label;parent.append(el);return el;
  }
  const flex="display:flex;align-items:center;gap:8px;";
  const top=add(div,"div",flex+"height:34px;justify-content:space-between");
  add(top,"b","font-size:21px","Skopje    /    Façade Atlas     ·     500-image pilot");
  add(top,"span","color:#426074","3D camera error ↓ lower is better    ·    Visible wall only");
  const header=add(div,"div",flex+"height:36px");
  for(const name of ["Street photo","Original discovery","Cross-building refit"])add(header,"b","width:480px",name);
  for(const idx of ids){
    const row=rows.find(w=>w.idx===idx),data=await api("learning-result/"+row.refit);
    const line=add(div,"div",flex+"height:270px;");
    const scene=fitScene(canvas,data.geometry,()=>{},renderer);
    scene.pose("Photo");scene.size(1280);
    const images=["/atlas/image/"+job+"/"+idx+"/source"];
    for(const parts of [data.before,data.after]){scene.build(parts);images.push(canvas.toDataURL());}
    for(const src of images){
      const img=new Image();img.style="display:block;width:480px;height:270px;background:#dce7ec;border-radius:4px";img.src=src;line.append(img);jobs.push(img.decode());
    }
    const bar=add(div,"div",flex+"height:42px;justify-content:space-between;margin-bottom:8px");
    const addr=row.origin;
    const label=[addr.neighbourhood?(addr.areaSource==="nearby label"?"≈ ":"")+addr.neighbourhood:"",addr.street,addr.number].filter(Boolean).join(" ");
    add(bar,"b","width:480px;overflow:hidden;white-space:nowrap;","#"+idx+"   ·   "+(label||row.osm));
    const steps=[...new Set(row.path.map(r=>["Element","Assembly","Rhythm","Design","Family"][r.level]))];
    add(bar,"span","width:480px",steps.join("  +  ")+(row.holdout?"     ·     held out":""));
    add(bar,"b","width:480px;color:"+(row.outcome==="review"?"#a25a1c":"#0c6a69"),row.camera.map(v=>v.toFixed(2)).join("   →   ")+(row.outcome==="review"?"     ·     Review only":"     ·     Lower error"));
    scene.dispose();
  }
  add(div,"small","color:#567183","≈ indicates a nearby place label. Address data © OpenStreetMap contributors. These are unapproved hypotheses.");
  await Promise.all(jobs);renderer.dispose();
}"""


def render():
    os.environ["SKOPJE_ATLAS_PILOT"]="500"
    from tools.library_rtx import create_app
    from backend.facade_atlas import store
    server=uvicorn.Server(uvicorn.Config(create_app(),host="127.0.0.1",port=18279,log_level="error"))
    thread=threading.Thread(target=server.run,daemon=True)
    thread.start()
    for _ in range(120):
        if server.started:
            break
        time.sleep(.1)
    if not server.started:
        raise RuntimeError("Could not start the local Atlas preview")
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(channel="chrome",headless=True,args=["--force_high_performance_gpu"])
            page=browser.new_page(viewport={"width":1484,"height":1080})
            page.goto("http://127.0.0.1:18279/static/grammar/explorer.html?atlas")
            api=page.request
            url="http://127.0.0.1:18279/atlas/"
            rid=api.get(url+"learning/1").json()["id"]
            rows=api.get(url+f"learning-run/{rid}/walls").json()
            improved=[r["idx"] for r in rows if r["outcome"]=="improved"]
            review=[r["idx"] for r in rows if r["outcome"]=="review"]
            sheets=[improved[i:i+3] for i in range(0,len(improved),3)]
            sheets.append(review[:3])
            for i,ids in enumerate(sheets):
                if not ids:
                    continue
                page.set_viewport_size(dict(width=1484,height=120+320*len(ids)))
                page.evaluate(SHEET,dict(job=1,run=rid,ids=ids))
                page.screenshot(path=store.HOME/f"comparison-{i+1}.png")
                print(i+1,ids)
            browser.close()
    finally:
        server.should_exit=True
        thread.join(timeout=3)


if __name__=="__main__":
    render()
