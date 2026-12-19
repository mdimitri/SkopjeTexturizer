import sys
sys.path.insert(0,"work/diverse_8")
from evaluate import store,ds,out
from pathlib import Path
import numpy as np,cv2,json,csv,collections
db=store.connect()
co=json.load(open(out/"cohorts.json"))
old=set(co["old"])|set(co["pilot"])
planned=set(co["planned"])
frames={int(r["idx"]):r for r in csv.DictReader(open("captures/"+ds+"/manifest.csv",encoding='utf-8-sig'))}

root=store.home()/"multi"/"1"
path=root/json.load(open(root/"current.json"))["version"]
models=json.load(open(path/"solution.json"))
records=json.load(open(path/"wall-bank.json"))
dest=out/"partition"
meta=json.load(open(out/"vertical/results.json"))
prior=root/json.load(open(dest/"before.json"))["version"]

# 4 x 23 comparison plates with generous enough gutters for a 16:10 sheet
grid=np.full((5750,9200,3),(44,33,23),np.uint8)
for i,k in enumerate(meta):
 tile=cv2.imread(str(dest/(k+".jpg")))
 x=10+i%4*2300
 y=5+i//4*250
 crop=cv2.resize(tile,(1528,240),interpolation=cv2.INTER_AREA)
 grid[y:y+240,x:x+1528]=crop
 info=json.load(open(dest/"results.json"))[k]
 def line(txt,yy):
  cv2.putText(grid,txt,(x+1550,y+yy),0,.88,(245,235,215),1,cv2.LINE_AA)
 line(k+" / "+info['direct'],50)
 if info["scores"]:
  line("Roofline error in px / lower is better",105)
  line("Hidden / previous / combined",150)
  line(" / ".join("%.1f"%np.mean([s[n] for s in info["scores"].values()]) for n in ("blind","previous","direct")),199)
 else:line("Insufficient skyline landmarks",105)
cv2.imwrite(str(dest/"all91.jpg"),grid,[cv2.IMWRITE_JPEG_QUALITY,91])
for name,keys in [('feedback',["127317976","38004446","76449221","1174836237","37997017"]),("relief",["38004423","38004425","76449671","38004443"])]:
 imgs=[cv2.imread(str(dest/("osm_"+k+".jpg"))) for k in keys]
 cv2.imwrite(str(dest/(name+".jpg")),np.vstack(imgs),[cv2.IMWRITE_JPEG_QUALITY,95])
