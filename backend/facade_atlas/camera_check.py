"""Recheck finalists with the actual viewer renderer and camera error, offline."""
import base64
from pathlib import Path
from . import rules,store

MODULES=("grammar/fit_scene.js","grammar/geometry_score.js","grammar/architecture.js","vendor/three.module.js","vendor/OrbitControls.js")
FRONT=store.ROOT/"frontend"


def sources():
    return b"".join((FRONT/f).read_bytes() for f in MODULES)


class Camera:
    def __init__(self):
        self.page=None
        self.driver=None

    def close(self):
        if self.driver:
            self.driver.stop()
            self.driver=self.page=None

    def start(self):
        from playwright.sync_api import sync_playwright
        self.driver=sync_playwright().start()
        browser=self.driver.chromium.launch(channel="chrome",headless=True,
                 args=["--force_high_performance_gpu","--disable-background-networking"])
        page=browser.new_page()
        # A virtual origin serves only the renderer modules. No Atlas server or
        # external HTTP connection is necessary to resume a detached worker.
        base="http://atlas.localhost/"
        def serve(route):
            url=route.request.url
            if url==base:
                route.fulfill(content_type="text/html",body="""<script type="importmap">{"imports":{
                    "three":"/vendor/three.module.js","three/addons/":"/vendor/"}}</script>""")
            elif url.startswith(base+"vendor/") or url.startswith(base+"grammar/"):
                path=(FRONT/url[len(base):]).resolve()
                if path.is_relative_to(FRONT) and path.suffix==".js" and path.is_file():
                    route.fulfill(path=path,content_type="text/javascript")
                else:
                    route.abort()
            else:
                route.abort()
        page.route("**/*",serve)
        # A cold browser can start slowly while other workers export meshes.
        page.goto(base,wait_until="domcontentloaded",timeout=120000)
        self.device=page.evaluate("""async()=>{
          const {WebGLRenderer}=await import("three");
          const {fitScene,metric}=await import("/grammar/fit_scene.js");
          const canvas=document.createElement("canvas");
          const renderer=new WebGLRenderer({canvas,alpha:true,antialias:true,powerPreference:"high-performance"});
          const gl=renderer.getContext(),info=gl.getExtension("WEBGL_debug_renderer_info");
          window.check=async({geometry,source,mask,models,detailed})=>{
            if(gl.isContextLost())throw Error("Lost GPU renderer. Resume this pass.");
            const photo=new Image(),valid=new Image();
            photo.src=source;valid.src=mask;
            const score=await metric(photo,valid,geometry.wall,canvas,document.createElement("canvas"));
            const viewer=fitScene(canvas,geometry,()=>{},renderer);
            try{
              viewer.pose("Photo");viewer.size(400);
              return models.map(parts=>{viewer.build(parts);const v=score();return detailed?v:v.loss});
            }finally{viewer.dispose();score.release();}
          };
          return info?gl.getParameter(info.UNMASKED_RENDERER_WEBGL):"WebGL";
        }""")
        self.page=page

    def check(self,db,job,target,proposal):
        if not self.page:
            self.start()
        geometry=target["geometry"]
        models=[]
        for g in (target["graph"],proposal["graph"]):
            if g:
                parts=rules.synthesize(g,geometry)["parts"]
            else:
                wall=geometry["wall"]
                parts=[dict(x=0,y=0,z=0,w=wall["width"],h=wall["height"],d=.35,role="masonry",
                            type="wall.cutout",color=proposal["plainColor"],bay="wall",cell="wall")]
            models.append(parts)
        row=db.execute("""select dataset,file,valid from frames f join jobs j on f.job=j.id
            join observations o on o.key=f.result_key where f.job=? and f.idx=? and o.label=? and o.key=?""",
            (job,target["idx"],target["label"],target["scene"])).fetchone()
        return self.compare(row,geometry,models)

    def compare(self,row,geometry,models,*,detailed=False):
        if not self.page:
            self.start()
        root=(store.ROOT/"captures").resolve()
        src=(root/row["dataset"]/row["file"]).resolve()
        if not src.is_relative_to(root) or src.suffix.lower()!=".jpg":
            raise ValueError("Invalid source image")
        def encode(data,mime):
            return f"data:image/{mime};base64,"+base64.b64encode(data).decode()
        values=self.page.evaluate("v=>window.check(v)",dict(geometry=geometry,models=models,detailed=detailed,
             source=encode(src.read_bytes(),"jpeg"),mask=encode(row["valid"],"png")))
        if detailed:return values
        return [round(v,4) for v in values]


def prefer(db,key,label,geometry,models,camera=None):
    """Compare competing reconstructions through the same masked camera."""
    from contextlib import closing, nullcontext
    row=db.execute("""select dataset,file,valid from frames f join jobs j on f.job=j.id
        join observations o on o.key=f.result_key where f.result_key=? and o.label=? limit 1""",
        (key,label)).fetchone()
    if not row:
        raise ValueError("Missing source frame for architectural comparison")
    with (nullcontext(camera) if camera else closing(Camera())) as renderer:
        old,new=renderer.compare(row,geometry,models)
    # Require a margin to avoid promoting tiny differences from antialiasing.
    return dict(previous=old,stacked=new,useStacked=new+.25<old)


def balcony_trials(item,model,geometry):
    """Shift a whole stack together without changing pitch or losing openings."""
    from copy import deepcopy
    from collections import defaultdict
    design=item.get("design",item)
    groups=defaultdict(list)
    fixed=[]
    for p in model:
        if p.get("role")!="opening":
            continue
        if p.get("rail") and not p.get("locked"):
            groups[p["bay"]].append(p)
        else:
            fixed.append(p)
    if not groups:
        return
    strips=design.get("relief",{}).get("strips",[])
    height=geometry["wall"]["height"]
    pitch=design.get("pitch") or 3.
    for fraction in (-.08,.08,-.16,.16):
        shift=round(min(pitch,4.)*fraction,4)
        accepted=set()
        for bay,stack in groups.items():
            if len(stack)<2:
                continue
            def safe(p):
                top=p["y"]+shift+p["h"]
                bottom=p["y"]+shift
                if bottom<0 or top>height:
                    return False
                for s in strips:
                    if s["x"]<p["x"]+.5*p["w"]<s["x"]+s["w"] and top>s.get("roof",{}).get("top",height):
                        return False
                for other in fixed:
                    if (p["x"]<other["x"]+other["w"]-.02 and p["x"]+p["w"]>other["x"]+.02
                        and top>other["y"]+.02 and bottom<other["y"]+other["h"]-.02):
                        return False
                return True
            if all(safe(p) for p in stack):
                accepted.add(bay)
        if not accepted:
            continue
        trial=deepcopy(item)
        if "design" in trial:
            for bay in accepted:
                station=trial["design"]["stations"][int(bay)]
                offsets=station.setdefault("offsets",{})
                for k in range(station["start"],station["start"]+station["count"]):
                    key=str(k)
                    offsets[key]=round(offsets.get(key,0.)+shift,4)
        else:
            for p in trial["parts"]:
                if p.get("rail") and p["bay"] in accepted:
                    p["y"]+=shift
        yield shift,trial


def refine(db,key,label,geometry,item,camera=None,build=None):
    """Do not assume more relief is better. Render simpler hypotheses too.

    A discovery carries its massing in design stations. A direct preview uses
    the same variants with resolved openings instead.
    """
    from copy import deepcopy
    from contextlib import closing, nullcontext
    design=item.get("design",item)
    strips=design.get("relief",{}).get("strips",[])
    roofs=any(s.get("roof") for s in strips)
    steps=any(s.get("estimated") for s in strips)
    rails=any(a.get("guard") for a in item.get("assemblies",{}).values()) or any(
        p.get("rail") for p in design.get("parts",[]))
    if not (roofs or steps or rails):
        return item,None
    def trial(scale,cap):
        g=deepcopy(item)
        base=g.get("design",g)
        zones=base["relief"]["strips"]
        if not cap:
            base["relief"].pop("skins",None)
        for s in zones:
            if not cap:
                s.pop("roof",None)
            if s.get("estimated"):
                previous=s["projection"]
                s["projection"]*=scale
                if cap and scale and s.get("roof"):
                    # Recompute the world height along the measured skyline ray.
                    d=geometry["wall"]["evidence"]["distance"]
                    eye=geometry["camera"]["y"]
                    factor=(d-s["projection"])/(d-previous)
                    s["roof"]["top"]=max(eye+(s["roof"]["top"]-eye)*factor,
                            max((p["y"]+p["h"]+.05 for p in base.get("parts",[])
                                 if p["x"]<s["x"]+s["w"] and p["x"]+p["w"]>s["x"]),default=0))
                if not scale:
                    s.pop("estimated")
        # A return facing is attached to the setback, including in ablations.
        if scale!=1 and "details" in base["relief"]:
            pieces=base["relief"]["details"]
            for piece in pieces:
                if piece.get("returnFacing") and scale:
                    piece["z"]*=scale
                    piece["d"]*=scale
            if not scale:
                pieces[:]=[p for p in pieces if not p.get("returnFacing")]
        for p in base.get("stations",base.get("parts",[])):
            if not p.get("plane") or p.get("type","").startswith("ground"):
                continue
            mid=p["x"]+p.get("w",0)*.5
            z=next((s for s in zones if s["x"]<=mid<s["x"]+s["w"]),None)
            if z and "source" in z:
                p["plane"]=z["projection"]
        return g
    variants={"proposed":item}
    if any(s.get("shadedColor") for s in strips):
        # Radiance changes are ambiguous between depth and illumination.
        # Test exposure separately from projection in the original camera.
        for scale in (.5,1.):
            for lift in (0.,.35,.7):
                candidate=deepcopy(item)
                for q in candidate.get("design",candidate)["relief"]["strips"]:
                    if not q.get("shadedColor"):
                        continue
                    a,b=(bytes.fromhex(q[k][1:]) for k in ("shadedColor","color"))
                    q["color"]="#"+bytes(round(x+(y-x)*lift) for x,y in zip(a,b)).hex()
                    q["projection"]*=scale
                variants[f"fin depth {scale:g}, light {lift:g}"]=candidate
    if design.get("relief",{}).get("skins"):
        bare=deepcopy(item)
        bare.get("design",bare)["relief"].pop("skins")
        variants["noWindowPanels"]=bare
    if any(s.get("roof",{}).get("cover") for s in strips):
        bare=deepcopy(item)
        for s in bare.get("design",bare)["relief"]["strips"]:
            s.get("roof",{}).pop("cover",None)
        variants["noUpperCover"]=bare
    if roofs:
        variants["levelRoof"]=trial(1,False)
    if steps:
        variants["flush"]=trial(0,True)
        variants["shallow"]=trial(.72,True)
        if roofs:
            variants["plain"]=trial(0,False)
    row=db.execute("""select dataset,file,valid from frames f join jobs j on f.job=j.id
        join observations o on o.key=f.result_key where f.result_key=? and o.label=? limit 1""",
        (key,label)).fetchone()
    if not row:
        raise ValueError("Missing massing reference image")
    models=[build(v) if build else rules.synthesize(v,geometry)["parts"] for v in variants.values()]
    from .structure import read
    field=read(db,key,label,geometry)
    report={}
    with (nullcontext(camera) if camera else closing(Camera())) as renderer:
        scores=dict(zip(variants,renderer.compare(row,geometry,models),strict=True))
        # Signed local steps can resolve close massing alternatives. Their
        # vote is bounded and cannot override a substantially worse render.
        adjusted=dict(scores)
        if field and field.profiles:
            weight=min(.85,len(field.profiles)*.21)
            for name,model in zip(variants,models):
                errors=field.plane_checks(model)
                adjusted[name]+=weight*sum(p["error"] for p in errors)/len(errors)
            report["withPlaneChecks"]=adjusted
        choice=min(adjusted,key=adjusted.get)
        if adjusted[choice]+.2>=adjusted["proposed"] or scores[choice]>scores["proposed"]+.2:
            choice="proposed"
        if rails:
            base=models[list(variants).index(choice)]
            shifts={}
            for delta,g in balcony_trials(variants[choice],base,geometry):
                moved=build(g) if build else rules.synthesize(g,geometry)["parts"]
                # A better score obtained by losing a floor is inadmissible.
                if len(moved)!=len(base):
                    continue
                tag=f"{choice} · balconies {delta:+.2f} m"
                variants[tag]=g
                shifts[tag]=moved
            if shifts:
                scores.update(zip(shifts,renderer.compare(row,geometry,list(shifts.values())),strict=True))
                best=min(shifts,key=scores.get)
                if scores[best]+.35<scores[choice]:
                    choice=best
        if field:
            def render(g):
                return build(g) if build else rules.synthesize(g,geometry)["parts"]
            selected=render(variants[choice])
            align=field.align(variants[choice],selected) if rails else None
            if align:
                trial,moves=align
                moved=render(trial)
                if len(moved)==len(selected):
                    cost=renderer.compare(row,geometry,[moved])[0]
                    tag=choice+" · individual stacks"
                    scores[tag]=cost
                    report["testedMoves"]=moves
                    if cost+.08<scores[choice]:
                        choice=tag
                        variants[tag]=trial
                        selected=moved
                        report["acceptedMoves"]=moves
            report.update(field.describe(selected))
    values=sorted(scores.values())
    return variants[choice],dict(choice=choice,errors=scores,structure=report,
        ambiguous=len(values)>1 and values[1]-values[0]<.4)
