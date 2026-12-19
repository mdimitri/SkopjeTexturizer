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

rows=[]
for k,m in models.items():
 if (dest/("top-"+k+".jpg")).exists():
  image=cv2.imread(str(dest/("top-"+k+".jpg")))
  rows.append((len(m.get("roofBreaks",[])),k,cv2.resize(image,(1440,386))))
rows.sort(reverse=True)
for j in range(0,len(rows),10):
 cv2.imwrite(str(dest/("tops"+str(j)+".jpg")),np.vstack([r[2] for r in rows[j:j+10]]))
cv2.imwrite(str(dest/"overhead.jpg"),np.vstack([r[2] for r in rows[:4]]))
def mosaic(name,fmt,keys):
 imgs=[cv2.imread(str(dest/(fmt+k+".jpg"))) for k in keys]
 cv2.imwrite(str(dest/name),np.vstack(imgs),[cv2.IMWRITE_JPEG_QUALITY,96])
mosaic("changes.jpg","zoom-osm_",["127317975","38004446","127325221","76449627"])
mosaic("selected.jpg","osm_",["38004443","127317975","38004423","38004419","38004446"])
mosaic("roof-detail.jpg","top-osm_",["38004423","38004424","38004443"])
with open(dest/"pitch.csv","w",newline="") as stream:
 w=csv.writer(stream)
 w.writerow(["building","ridge_x_east_m","ridge_y_north_m","pitch_estimate_deg","sensitivity_min_deg","sensitivity_max_deg","joined","street_cameras"])
 for k,m in models.items():
  for r in m.get("roofBreaks",[]):
   w.writerow([k,*r["mid"],r["pitch"],*r["bounds"],r.get("joined",False),m["roofFit"]["cameras"]])
print('pitch',[ (k,[r['pitch'] for r in m["roofBreaks"]]) for k,m in models.items() if m.get("roofBreaks")])
res=json.load(open(dest/"results.json"))
prev=json.load(open(out/"detail/results.json"))
print("old losses",[(k,i,round(s["direct"]-prev[k]["scores"][i]["direct"],2)) for k,v in res.items() for i,s in v["scores"].items() if s["direct"]>prev[k]["scores"][i]["direct"]])
print("repartitioned",sum(bool(f.get("originalProgram")) for m in models.values() for f in m["faces"]))
print("sat bounds",max(np.linalg.norm(np.array(m['overhead']['shift'])-np.array(m["overhead"]["lean"])*m["grid"]["pitch"]*m["grid"]["levels"]) for m in models.values() if m.get('overhead')))
