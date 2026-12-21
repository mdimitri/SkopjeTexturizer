"""Render assembled Star Aerodrom complexes through the production survey viewer."""
import base64
import json
from pathlib import Path

from playwright.sync_api import sync_playwright
from tools.complex_review import IDS, ROOT

DATA = Path("overfittedExports/3D_data/Star_Aerodrom")
GROUPS = [
    ("tri_biseri", IDS[:7], -36, -23),
    ("skopjanka", IDS[7:10], -32, -52),
    ("biser", IDS[10:], 30, 39),
    ("district", IDS, None, -28),
]
HTML = """
<header></header><aside></aside><div class="city-solve"></div><div class="city-key"></div>
<span data-k="count"></span><span data-k="status"></span>
<script type="importmap">{"imports":{"three":"/frontend/vendor/three.module.js"}}</script>
<script type="module">
import * as T from "three";
import {district} from "/frontend/grammar/novo_lisice.js";
const renderer=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true,powerPreference:"high-performance"});
window.show=async ({street,above,count})=>{
 const scene=new T.Scene(),camera=new T.PerspectiveCamera(42,2,.2,8000);
 const sun=new T.DirectionalLight(0xfff6ea);
 scene.add(sun,new T.HemisphereLight(0xffffff,0xc0c4ca));
 const ctrl=new AbortController();
 await district({city:"jane-sandanski",dialog:document,scene,renderer,camera,
   orbit:{target:new T.Vector3(),update(){}},sun,box:new T.Box3Helper(new T.Box3()),
   draw(){},resize(){},signal:ctrl.signal});
 const models=scene.children.find(m=>m.isGroup&&m.visible);
 if(models.children.length!==count)throw Error(document.querySelector('[data-k=status]').textContent);
 const floor=scene.children.find(m=>m.isMesh);
 floor.scale.set(12000,12000,1);
 const bounds=new T.Box3().setFromObject(models),center=bounds.getCenter(new T.Vector3());
 const span=bounds.getSize(new T.Vector3()).length();
 const radius=.56*span;
 Object.assign(sun.shadow.camera,{left:-radius,right:radius,top:radius,bottom:-radius,near:1,far:3000});
 sun.shadow.camera.updateProjectionMatrix();
 sun.shadow.normalBias=.055;
 sun.position.copy(center).add(new T.Vector3(-530,820,420));
 sun.target.position.copy(center);
 sun.shadow.needsUpdate=true;
 function capture(deg,high){
   const angle=deg*Math.PI/180;
   const dir=new T.Vector3(Math.sin(angle),high?1.24:0,Math.cos(angle)).normalize();
   camera.position.copy(center).addScaledVector(dir,span*(high?1.13:.64));
   if(!high)camera.position.y=1.7;
   camera.lookAt(center);
   camera.updateMatrixWorld();
   camera.clearViewOffset();
   camera.aspect=1;
   camera.updateProjectionMatrix();
   const screen=new T.Box3(),v=new T.Vector3();
   for(const mesh of models.children){
     const positions=mesh.geometry.attributes.position;
     const clip=new T.Matrix4().multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse).multiply(mesh.matrixWorld);
     for(let i=0;i<positions.count;i++)screen.expandByPoint(v.fromBufferAttribute(positions,i).applyMatrix4(clip));
   }
   const size=screen.getSize(v),width=2880,height=Math.round(width*Math.max(.22,size.y/size.x));
   const mid=screen.getCenter(new T.Vector3());
   const full=2*width/(1.105*size.x);
   camera.setViewOffset(full,full,(full*(1+mid.x)-width)/2,(full*(1-mid.y)-height)/2,width,height);
   renderer.setSize(width,height);
   renderer.render(scene,camera);
   return renderer.domElement.toDataURL("image/jpeg",.96).split(",")[1];
 }
 const output={above:capture(above,true)};
 if(street!==null){
   output.street=capture(street,false);
   output.reverse=capture(street+165,false);
 }
 ctrl.abort();
 scene.traverse(m=>{m.geometry?.dispose();if(m.material)[].concat(m.material).forEach(x=>x.dispose())});
 return output;
}
</script>
"""


def run(groups=GROUPS, data=DATA, root=ROOT):
    """Render each group of exported packages; groups are (label, OSM numbers, street deg or None, aerial deg)."""
    root.mkdir(exist_ok=True, parents=True)
    files, sites = {}, {}
    for n in {n for _, ids, _, _ in groups for n in ids}:
        folder, = data.glob(f"osm_{n}_*")
        sites[n] = json.loads((folder/"manifest.json").read_bytes())[0]["site"]
        files[str(n)] = folder/(folder.name+".glb")

    def serve(route):
        path = route.request.url.split("review.local/")[-1]
        if not path:
            return route.fulfill(body=HTML, content_type="text/html")
        if path.startswith("frontend/") and path.endswith(".js") and ".." not in path:
            return route.fulfill(path=path, content_type="text/javascript")
        name = path.split("/")[-1]
        if name == "sites":
            return route.fulfill(json=payload)
        if name in files:
            return route.fulfill(path=files[name])
        route.abort()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", args=["--force_high_performance_gpu"])
        page = browser.new_page()
        page.route("**/*", serve)
        page.on("pageerror", lambda e: print(e))
        page.on("console", lambda m: print(m.text) if m.type == "error" else None)
        page.goto("http://review.local/")
        page.wait_for_function("window.show!==undefined")
        for label, ids, street, above in groups:
            group = [sites[n] for n in ids]
            x, y = zip(*(pt for s in group for pt in s["ring"]))
            payload = dict(sites=group, bounds=[min(x), min(y), max(x), max(y)])
            shots = page.evaluate("opts=>window.show(opts)", dict(count=len(group), street=street, above=above))
            for view, data in shots.items():
                target = root/f"{label}_{view}.jpg"
                target.write_bytes(base64.b64decode(data))
                print(target, flush=True)
        browser.close()


if __name__ == "__main__":
    run()
