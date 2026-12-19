"""Local-only review of editable models. Run with python -m tools.review_survey_recipes <revision>."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import threading
import time

from fastapi.responses import HTMLResponse
from playwright.sync_api import sync_playwright
import uvicorn

from backend.grammar.novo import MEMBERS, limits, recipe
from tools.library_rtx import create_app


def cases(spec):
    w, d = spec["size"]
    n = spec["levels"]
    yield "podium", dict(width=118,depth=65,levels=21,changes=3 if spec["residential"] else 0)
    yield "attachments", dict(width=min(140,round(w*1.35)),depth=round(d),levels=n,
                              revision=1,mode="wing,annex_bow",changes=4)
    yield "occupied", dict(width=140,depth=80,levels=min(50,limits(spec)[1]),changes=4)
    yield "residents", dict(width=140,depth=80,levels=limits(spec)[0],changes=4)
    yield "deep", dict(width=140,depth=80,levels=limits(spec)[0])
    yield "tall", dict(width=140,depth=80,levels=min(50,limits(spec)[1]))
    yield "pinched", dict(width=9,depth=10,levels=min(50,limits(spec)[1]))
    yield "reference", {}
    yield "narrow", dict(width=max(7, round(w*.34)))
    yield "reduced", dict(width=max(7, round(w*.66)))
    yield "long", dict(width=min(140, round(w*1.86)), depth=max(7, round(d*.57)), levels=min(50, max(n*2, 8)))
    yield "atrium", dict(width=min(140,round(max(48,w))),depth=min(80,round(max(60,d*2.15))))
    yield "court", dict(depth=min(80, round(d*2.15)), levels=limits(spec)[0], revision=1, mode="recess")
    yield "extension", dict(width=min(140, round(w*1.37)), revision=1, mode="wing,annex_bow")
    yield "compound", dict(width=min(140, round(w*1.42)), depth=min(80, round(d*1.2)),
                           levels=min(50,n+2), revision=2, mode="wing,recess", register="folded_loggias",
                           detail=2, joinery="bronze", changes=2, around=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("revision", help="Unique label per code revision. Reusing the label resumes it.")
    parser.add_argument("--view",choices=["front","rear","roof","inside","garden"],default="front")
    parser.add_argument("--port", type=int, default=8192)
    parser.add_argument("--only", nargs="+", choices=list(MEMBERS))
    parser.add_argument("--case", choices=[k for k,_ in cases(next(iter(MEMBERS.values())))])
    args = parser.parse_args()
    if not args.revision.replace("-", "").replace("_", "").isalnum():
        parser.error("Use a revision label made of letters, digits, hyphens or underscores.")
    target = Path("overfittedExports/renders/adjustments") / args.revision
    target.mkdir(exist_ok=True, parents=True)
    app = create_app()
    @app.get("/audit")
    def audit():
        return HTMLResponse("<html></html>")
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=args.port, log_level="error"))
    worker = threading.Thread(target=server.run, daemon=True)
    worker.start()
    while not server.started:
        if not worker.is_alive():
            raise RuntimeError("Review server exited. Check port availability.")
        time.sleep(.1)
    keys = args.only or list(MEMBERS)
    failures = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", args=["--force_high_performance_gpu"])
        page = browser.new_page()
        page.goto(f"http://127.0.0.1:{args.port}/audit")
        page.evaluate(RENDER, args.view)
        for i, key in enumerate(keys, 1):
            spec = MEMBERS[key]
            for label, opts in cases(spec):
                if args.case and args.case != label:
                    continue
                params = dict(type=key, seed=1, **opts)
                digest = hashlib.sha256(json.dumps([recipe(key), params],sort_keys=True).encode()).hexdigest()[:12]
                suffix = "" if args.view=="front" else "-"+args.view
                path = target / f'{key}-{label}{suffix}-{digest}.jpg'
                if path.is_file() and path.stat().st_size:
                    continue
                print(f'{i}/{len(keys)} {spec["address"]} {label}', flush=True)
                try:
                    data,stats = page.evaluate("query=>render(query)", params)
                    path.with_suffix(".json").write_text(json.dumps(dict(key=key,params=params,stats=stats)))
                    temp = path.with_suffix(".partial")
                    temp.write_bytes(base64.b64decode(data, validate=True))
                    temp.replace(path)
                except Exception as exc:
                    failures.append((key,label,str(exc)[:300]))
                    print(failures[-1], flush=True)
        browser.close()
    server.should_exit = True
    worker.join(timeout=10)
    if failures:
        raise RuntimeError(f"{len(failures)} previews failed. Rerun to retry.")


RENDER = """async view=>{
 const T=await import('/static/vendor/three.module.js'),{bake,unpack}=await import('/static/grammar/mesh_batches.js');
 const r=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true,powerPreference:'high-performance'});
 r.setSize(840,600);r.setClearColor(0xe7ebee);
 window.render=async query=>{
 const resp=await fetch('/api/grammar/preview?'+new URLSearchParams(query));if(!resp.ok)throw Error(resp.status+' '+(await resp.text()).slice(0,200));
 const {buildings}=await resp.json(), scene=new T.Scene(),group=new T.Group();
 for(const building of buildings){ const packets=bake({building,shell:true}); building.mounts=packets[0]?.mounts;group.add(unpack(packets,building.id)); }
 if(!group.children.length)throw Error('Missing model'); const box=new T.Box3().setFromObject(group,true),centre=box.getCenter(new T.Vector3());
 if(box.isEmpty()||!centre.toArray().every(Number.isFinite))throw Error('Invalid model'); group.position.sub(centre);scene.add(group);
 const camera=new T.OrthographicCamera(-1,1,1,-1,.1,1200);camera.position.set(...(view==="roof"?[.12,1,.28]:view==="rear"?[.57,.82,-1]:[-.56,query.revision?1.12:.59,1])).setLength(400);camera.lookAt(0,0,0);camera.updateMatrixWorld();
 const v=box.translate(group.position).applyMatrix4(camera.matrixWorldInverse).getSize(new T.Vector3()),h=Math.max(v.y,v.x/1.4)*.515;
 Object.assign(camera,{top:h,bottom:-h,left:-1.4*h,right:1.4*h});camera.updateProjectionMatrix();
 scene.add(new T.HemisphereLight(0xfffaff,0xaaa79f,1.66));
 const light=new T.DirectionalLight(0xfff6e8,2.1);light.position.set(4,7,3);scene.add(light);
 let eye=camera;
 if(view==="garden" || (view==="inside" && !buildings[0].novo.court?.links?.length)){
   const court=buildings[0].novo.court;
   if(!court)throw Error("No inner court");
   const [a,b,,d]=court.frame;
   const at=(u,v,h)=>new T.Vector3(a[0]+u*(b[0]-a[0])+v*(d[0]-a[0]),h,-a[1]-u*(b[1]-a[1])-v*(d[1]-a[1])).sub(centre);
   eye=new T.PerspectiveCamera(73,1.4,.05,1000);
   eye.position.copy(at(.18,.22,4.7));
   eye.lookAt(at(.86,.61,2.7));
 }else if(view==="inside"){
   const passage=buildings[0].novo.court.links[0], [a,b,,d]=passage.frame;
   const start=new T.Vector3((a[0]+d[0])/2,1.65,-(a[1]+d[1])/2).sub(centre);
   const dir=new T.Vector3(b[0]-a[0],0,a[1]-b[1]).normalize();
   eye=new T.PerspectiveCamera(67,1.4,.05,1000);
   eye.position.copy(start).addScaledVector(dir,-7);
   eye.lookAt(start.addScaledVector(dir,6).add(new T.Vector3(0,1.6,0)));
 }
 r.render(scene,eye);const img=r.domElement.toDataURL('image/jpeg',.95);
 group.traverse(o=>{if(o.geometry){o.geometry.dispose();o.material.dispose()}});
 return [img.split(',')[1],buildings.map(b=>({levels:b.levels??b.novo?.key.split("/")[1],height:b.height,mounts:b.mounts,links:b.novo?.court?.links.length,form:b.novo?.mass?.kind,arms:b.novo?.mass?.upper.length,courts:b.novo?.court?1+b.novo.court.others.length:0,stepped:!!b.novo?.court?.step,court:b.novo?.court?.size||null,clear:b.novo?.court?.clear,wings:b.surveyWings?.items?.length||0}))]};
 return true;
}"""

if __name__ == "__main__":
    main()
