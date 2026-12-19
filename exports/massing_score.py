import json,sys,glob,numpy as np
sys.path.insert(0,'.')
from backend.models import BuildingPrism,CameraCapture
from backend import facade_shell_v2 as sh
from backend.facade_metrics_v2 import volume_silhouette_score
rows=[]
for f in sorted(glob.glob("exports/observed-upgrade/*-osm_*.json")):
    name=f.split("\\")[-1].split("/")[-1][:-5]
    sess=json.load(open("saved_sessions/"+name.rsplit("-osm_",1)[0]+".json",encoding="utf8"))
    cams={c["id"]:CameraCapture(**c) for c in sess["cameras"]}
    out=[]
    for mw,mf in ((0.0,0.0),(4.0,0.06)):
        sh.MIN_BAND_M,sh.MIN_BAND_FRACTION=mw,mf
        b=BuildingPrism(**json.load(open(f,encoding="utf8")))
        sh.build_shell(b)
        out.append((volume_silhouette_score(b,cams),len(b.v2_volumes)))
    rows.append((name,out)); print(name[:40],[ (round(a,3),n) for a,n in out],flush=True)
old=np.nanmean([r[1][0][0] for r in rows]);new=np.nanmean([r[1][1][0] for r in rows])
print("MEAN IoU old",round(old,4),"new",round(new,4))
