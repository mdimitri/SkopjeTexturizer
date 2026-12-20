"""Local-only review. Compare each camera independently, never blend source views."""
from pathlib import Path
import math, json, sys, hashlib, base64
from PIL import Image,ImageDraw
from playwright.sync_api import sync_playwright
from backend.facade_atlas.tower_asset import export
from photogrammetry.surveys.jane_sandanski.capitol import build
from tools.novo_lighting import verify

base=Path("photogrammetry/surveys/jane_sandanski")
r=json.loads((base/"inventory.json").read_bytes())['buildings']['osm_279717410']
root=Path("overfittedExports/renders/jane_sandanski/capitol")
root.mkdir(parents=True,exist_ok=True)

def overhead():
    a,b=r['center']
    tile=Path('satellite/tiles')
    meta=json.loads(next(tile.glob('mosaic*.json')).read_bytes())
    gx,gy=meta['origin_global_px']
    scale=2**meta['zoom']*meta['tile_size']
    x=int((180+b)/360*scale-gx)
    y=int((1-math.asinh(math.tan(math.radians(a)))/math.pi)*scale/2-gy)
    im=Image.new("RGB",(510,510))
    for i in range(x//512-1,x//512+2):
        for j in range(y//512-1,y//512+2):
            im.paste(Image.open(tile/f'L0/{j}_{i}.jpg'),(i*512-x+255,j*512-y+255))
    im.save(root/'satellite.jpg',quality=96)
html="""<body style="margin:0"><script type=module>
import * as T from '/frontend/vendor/three.module.js';
const renderer=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
renderer.setSize(960,540);
document.body.appendChild(renderer.domElement);
const gl=renderer.getContext();
window.gpu=gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL);
const scene=new T.Scene(),camera=new T.PerspectiveCamera(54,16/9,.2,600);
scene.background=new T.Color(0xdce9f3);
const sun=new T.DirectionalLight(0xfff6e8,2.12);
sun.position.set(45,76,53);
scene.add(new T.HemisphereLight(0xffffff,0xc0c9d1,1.98),sun);
const floor=new T.Mesh(new T.PlaneGeometry(370,370),new T.MeshStandardMaterial({color:0xbdb9b2}));
floor.rotation.x=-Math.PI/2;floor.position.y=-.02;scene.add(floor);
let mesh,sky;
function reflectionSky(){
 if(sky)return sky;
 const data=new Uint8Array(512*256*4);
 for(let y=0;y<256;y++)for(let x=0;x<512;x++){
   const h=(y-128)/128;
   const roof=.04+.067*(1+Math.cos(Math.floor(x/11)*7.2));
   const b=h<0?.29:h<roof?.35+.08*Math.sin(x*3):.98-.48*h;
   data.set([b*219,b*237,b*255,255],4*(y*512+x));
 }
 sky=new T.DataTexture(data,512,256);
 sky.mapping=T.EquirectangularReflectionMapping;
 sky.needsUpdate=true;
 return sky;
}
window.setup=async(file)=>{
 const buf=await (await fetch('/'+file)).arrayBuffer(),n=new DataView(buf).getUint32(12,true);
 const doc=JSON.parse(new TextDecoder().decode(new Uint8Array(buf,20,n)));
 const geo=new T.BufferGeometry();
 function attr(i,w,C=Float32Array){const v=doc.bufferViews[i];return new T.BufferAttribute(new C(buf,28+n+v.byteOffset,v.byteLength/4),w)}
 geo.setAttribute("position",attr(0,3));geo.setAttribute("normal",attr(1,3));geo.setAttribute("color",attr(2,3));geo.setIndex(attr(4,1,Uint32Array));
 if(mesh){scene.remove(mesh);mesh.geometry.dispose();[].concat(mesh.material).forEach(m=>m.dispose())}
 const parts=doc.meshes[0].primitives;
 let mat;
 if(parts.length===1)mat=new T.MeshStandardMaterial({vertexColors:true});
 else {
   for(const p of parts){
     const idx=doc.accessors[p.indices];
     geo.addGroup((idx.byteOffset||0)/4,idx.count,p.material);
   }
   mat=doc.materials.map(m=>{
     const p=m.pbrMetallicRoughness;
     return new T.MeshStandardMaterial({vertexColors:true,metalness:p.metallicFactor,
       roughness:p.roughnessFactor,envMap:p.metallicFactor?reflectionSky():null,envMapIntensity:.82});
   });
 }
 mesh=new T.Mesh(geo,mat);scene.add(mesh);
};
window.show=([x,y,z,heading,pitch,lens])=>{
 camera.position.set(x,y,z);
 if(heading===null)camera.lookAt(0,pitch??10,0);
 else camera.rotation.set(pitch*Math.PI/180,-heading*Math.PI/180,0,'YXZ');
 camera.fov=lens;camera.updateProjectionMatrix();renderer.render(scene,camera);
};
</script>"""
def pose(v):
    _,a,b,_,h,p,f=v
    e=(b-r['center'][1])*82727
    n=(a-r['center'][0])*111319
    x,z=.81*e-.586*n,-.586*e-.81*n
    # Separate local position hypotheses for the narrow west lane.
    if x < -46 and abs(z)<35:
        x-=6
        z+=4
    return [x,2.45,z,float(h)-35.87,float(p),float(f)]
from contextlib import contextmanager, nullcontext

@contextmanager
def renderer():
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",args=["--force_high_performance_gpu"])
        page=browser.new_page(viewport=dict(width=960,height=540))
        page.set_default_timeout(120000)
        def route(req):
            name=req.request.url.split('review.local/')[-1]
            if not name:return req.fulfill(body=html,content_type='text/html')
            if name in ('frontend/vendor/three.module.js','frontend/vendor/three.core.js') or name.startswith(root.as_posix()+'/') and '..' not in name:
                return req.fulfill(path=name)
            req.abort()
        page.route('**/*',route)
        page.on('pageerror',lambda e: print(e))
        page.goto('http://review.local/')
        page.wait_for_function("window.show!==undefined")
        print(page.evaluate("window.gpu"),flush=True)
        try:
            yield page
        finally:
            browser.close()


def review(stages, *, generator=build, project=pose, extra=None, finish=None, baseline=None, capture_canvas=False, selected=None, session=None):
    overhead()
    with (renderer() if session is None else nullcontext(session)) as page:
        for stage in stages:
            boxes=generator(stage=stage)
            f=root/f'pass{stage}.glb'
            meta=export(f,boxes)
            print(meta,verify(f.read_bytes(),dict(asset=meta,boxes=boxes))['count'],flush=True)
            page.evaluate("name=>setup(name)",f.as_posix())
            cams=[project(v) for v in r['views']]+(extra or [[58,145,80,None,0,34],[-49,49,-85,None,0,40],[0,155,.01,None,0,27]])
            for i,c in enumerate(cams):
                if selected is not None and i not in selected:continue
                if stage==0 and i not in (baseline or (0,3,8,11,36,37,38)):continue
                dst=root/f'{stage}_{i}.jpg'
                sig=hashlib.sha256((str(c)+str(meta)+html+hashlib.sha256(f.read_bytes()).hexdigest()).encode()).hexdigest()
                stamp=dst.with_suffix('.sha')
                if dst.exists() and stamp.exists() and stamp.read_text()==sig:continue
                if capture_canvas:
                    # Capture synchronously before WebGL discards the drawing buffer.
                    encoded=page.evaluate('''camera=>{
                        window.show(camera);
                        return document.querySelector("canvas").toDataURL("image/jpeg",.94).split(",")[1];
                    }''',c)
                    tmp=dst.with_suffix('.jpg.tmp')
                    tmp.write_bytes(base64.b64decode(encoded,validate=True))
                    with Image.open(tmp) as frame:
                        if frame.width<480 or frame.height<270:raise ValueError("Invalid render size")
                        frame.verify()
                    tmp.replace(dst)
                else:
                    page.evaluate('c=>show(c)',c)
                    page.screenshot(path=str(dst),quality=94)
                stamp.write_text(sig)
                if capture_canvas and (i%5==0 or i+1==len(cams)):
                    print(root.name,stage,i+1,'/',len(cams),flush=True)
            (finish or sheets)(stage)
def sheets(stage):
    def make(name,indices,w,cols):
        h=round(w*9/16)
        out=Image.new("RGB",(w*2*cols,(h+20)*math.ceil(len(indices)/cols)),"#172337")
        for j,i in enumerate(indices):
            x=j%cols*w*2;y=j//cols*(h+20)
            a=r['views'][i][0] if i<36 else root/'satellite.jpg'
            for k,src in enumerate([a,root/f'{stage}_{i}.jpg']):
                im=Image.open(src).convert('RGB');im.thumbnail((w,h))
                out.paste(im,(x+k*w+(w-im.width)//2,y+20))
            ImageDraw.Draw(out).text((x+5,y+2),f'71A   /   {i:02}     |    '+('Capture' if i<36 else 'Overhead')+f'    +    pass {stage:02}','white')
        out.save(root/(name+str(stage)+'.jpg'),quality=94)
    make('review',[11,3,0,8,36],512,1)
    if stage:make('all',range(36),195,3)
if __name__=='__main__':review([int(s) for s in sys.argv[1:]])
