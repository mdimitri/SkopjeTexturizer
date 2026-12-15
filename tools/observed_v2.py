"""Compare the clearest individual camera view to both fitted elevations."""
from audit_v2 import (cases, Path, json, cv2, np, CameraCapture, BuildingPrism,
                      _load_views, _wall_samples, render_facade, reconstruct_building_facades,
                      render_building_3d, sys)
from unittest.mock import patch


import math
import time

ROOT = Path("exports/observed-upgrade")
ROOT.mkdir(parents=True,exist_ok=True)


def prepare(file):
    data = json.loads(file.read_text(encoding="utf8"))
    cams = {c["id"]: CameraCapture(**c) for c in data["cameras"]}
    bs = [BuildingPrism(**b) for b in data["buildings"]]
    def rank(b):
        return max((f.coverage*min(1,f.length/15) for f in b.facades),default=0)
    selected = sorted(bs,key=rank,reverse=True)[:2]
    if file.stem == "Ivana_staro_maalo":
        cache = {}
        def single_view(b):
            views = _load_views(b,cams,bs,cache,100.)
            return max(((w>0).mean() for f in b.facades if f.length >= 5
                        for _,_,_,w in _wall_samples(f,views,b.height,(96,112),independent=False)),default=0)
        selected = sorted(bs,key=single_view,reverse=True)[:2]
    if file.stem == "vlae_piramidi":
        selected = [bs[0],bs[3]]
    (ROOT/(file.stem+".txt")).write_text("\n".join(b.id for b in selected))
    for b in selected:
        path = ROOT/f"{file.stem}-{b.id}.json"
        if path.exists() and "--refresh" not in sys.argv:
            continue
        start = time.monotonic()
        # Reserve a complete panorama location, including alternate crops.
        views = _load_views(b,cams,bs,{},100.)
        candidates = [(score,cam) for f in b.facades for score,cam,_,_ in
                      _wall_samples(f,views,b.height,(96,112)) if f.length>5]
        held = max(candidates,key=lambda x:x[0])[1] if candidates else None
        train = cams
        if held:
            train = {k:c for k,c in cams.items() if math.dist((c.x,c.z),held.location)>=1.0}
            if len(set(train).intersection(b.observing_camera_ids))<2:
                held,train = None,cams
        if "--direct" in sys.argv:  # score direct fits only, without context transfer
            with patch("backend.facade_fitter_v2._transfer_unobserved_facades", return_value=0):
                out = reconstruct_building_facades(b,train,bs,{},fitter_version="v2")
        else:
            out = reconstruct_building_facades(b,train,bs,{},fitter_version="v2")
        if held:
            render = render_building_3d(out,camera=held.params)
            mask = (held.support>1.5)&(render.max(2)>0)
            if mask.any():
                err = np.abs(render.astype(float)-held.rgb)
                diff = np.where(mask[:,:,None],err,0).astype(np.uint8)
                panel = np.hstack([held.rgb,render,diff])
                cv2.imwrite(str(path.with_suffix(".holdout.jpg")),panel[:,:,::-1])
                from backend.facade_metrics_v2 import (delta_e2000, edge_agreement, unsupported_geometry_ratio,
                                                       balcony_classification_stats)
                de = delta_e2000(np.median(held.rgb[mask],axis=0),np.median(render[mask],axis=0))
                print("Metrics",b.id,"median-colour dE2000",round(de,2),"edge F",
                      round(edge_agreement(render,held.rgb,mask),3),"unsupported",
                      round(unsupported_geometry_ratio(out),3),balcony_classification_stats(out),flush=True)
                print("Independent location",b.id,held.id,"overlap RGB MAE",round(err[mask].mean(),2),
                      "pixels",int(mask.sum()),flush=True)
        print(file.stem,b.id,round(time.monotonic()-start,1),[(g.index,round(g.coverage,2),sum(e.facade_index==g.index and e.family in ("window","door","projection") and e.source=="fitted" for e in out.facade_elements)) for g in out.facades],flush=True)
        path.write_text(out.model_dump_json(), encoding="utf8")


def tile(im, width=680, height=540):
    h,w = im.shape[:2]
    scale = min(height/h,width/w)
    h,w = round(h*scale),round(w*scale)
    result = np.full((height,width,3),235,np.uint8)
    x,y = (width-w)//2,(height-h)//2
    result[y:y+h,x:x+w] = cv2.resize(im,(w,h),interpolation=cv2.INTER_AREA if scale<1 else cv2.INTER_CUBIC)
    return result


def sheet(file):
    paths = sorted(ROOT.glob(file.stem+"-*.json"))
    manifest = ROOT/(file.stem+".txt")
    if manifest.exists():
        paths = [ROOT/f"{file.stem}-{bid}.json" for bid in manifest.read_text().splitlines()]
    if len(paths)!=2:
        return
    data = json.loads(file.read_text(encoding="utf8"))
    cams = {c["id"]: CameraCapture(**c) for c in data["cameras"]}
    bs = [BuildingPrism(**b) for b in data["buildings"]]
    image = np.full((2440,2096,3),[20,30,44],np.uint8)
    def label(text,x,y,size=.85,color=(245,247,250)):
        cv2.putText(image,text,(x,y),0,size,color,2,cv2.LINE_AA)
    label(file.stem.replace("_"," ").title(),18,46,1.15)
    label("DIRECT FIT    /    NO V2 NEIGHBOR OR OPPOSITE-WALL TRANSFER",925,44,.82,(113,221,202))
    for i,path in enumerate(paths):
        out = BuildingPrism.model_validate_json(path.read_text(encoding="utf8"))
        b = next(b for b in bs if b.id==out.id)
        views = _load_views(b,cams,bs,{},100.)
        options = []
        for f,g in zip(b.facades,out.facades):
            if f.length < 4:
                continue
            for score,cam,photo,w in _wall_samples(f,views,b.height,(96,112),independent=False):
                cov = (w>0).mean()
                merit = cov * min(1.,f.length/12) * (1+.08*math.log1p(score))
                options.append((merit,f,g,cam,cov))
        _,f,g,cam,cov = max(options,key=lambda o:o[0])
        k = min(1050/b.height,1350/f.length)
        _,_,rect,_ = _wall_samples(f,[cam],b.height,(round(k*b.height),round(k*f.length)))[0]
        angle = math.degrees(math.atan2(*f.normal))+25
        ops = [e for e in out.facade_elements if e.facade_index==g.index and e.family in ("window","door","projection")]
        line = f"{b.id}    /    face {g.index}    /    {cam.id}    /    camera coverage {cov:.0%}    /    V2 openings: {sum(e.source=='fitted' for e in ops)} fitted, {sum(e.source=='inferred' for e in ops)} inferred"
        print(file.stem,line,flush=True)
        y = 75+i*1180
        label(line,18,y+28,.78,(150,216,240))
        for j,(title,model,face) in enumerate([("Capture",None,None),("Saved V1",b,f),("V2",out,g)]):
            x = 16+j*688
            label(title+"   /   "+("original" if not j else "3D"),x,y+68)
            top = cam.rgb if not j else render_building_3d(model,angle,16,(760,670))
            image[y+83:y+623,x:x+680] = tile(top)
            label(title+"   /   "+("rectified" if not j else "2D elevation"),x,y+660)
            bottom = rect if not j else render_facade(model,face,rect.shape[:2])
            image[y+675:y+1175,x:x+680] = tile(bottom,680,500)
    cv2.imwrite(str(ROOT/(file.stem+".png")),image[:,:,::-1])
    cv2.imwrite(str(ROOT/(file.stem+".jpg")),cv2.resize(image,(524,610),interpolation=cv2.INTER_AREA)[:,:,::-1])


if __name__ == "__main__":
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    for file in sorted(Path("saved_sessions").glob("*.json")):
        if args and file.stem not in args:
            continue
        if "--cached" not in sys.argv:
            prepare(file)
        sheet(file)
