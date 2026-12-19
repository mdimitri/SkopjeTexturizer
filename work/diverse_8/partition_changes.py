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
 data=m.get("overhead",{})
 for i,f in enumerate(m["faces"]):
  review=f.get("partitionReview",{})
  def planes(cells):return " ".join("%.2f"%c["plane"] for c in cells)
  cells=f.get("program",[])
  before=f.get("originalProgram",cells)
  rows.append([k,i,review.get("compared"),review.get("layouts"),review.get("gain"),len(before),len(cells),planes(before),planes(cells),data.get("registered"),data.get("shift"),[b["pitch"] for b in m.get("roofBreaks",[])],m.get("capLift")])
with open(dest/"layouts.csv","w",newline="") as stream:
 w=csv.writer(stream)
 w.writerow(["building","wall","candidate_spans","finalists","support_gain_higher_better","old_bays","new_bays","old_depth_m","new_depth_m","satellite_usable","shift_east_north_m","inferred_pitch_deg","cap_lift_m"])
 w.writerows(rows)
print("growth",collections.Counter(np.sign(r[6]-r[5]) for r in rows if r[4]))
print("angles",sum(len(m.get("roofBreaks",[])) for m in models.values()))
results=json.load(open(dest/"results.json"))
print([(k,i,round(r["direct"]-r["previous"],2)) for k,v in results.items() for i,r in v["scores"].items() if r["direct"]!=r["previous"]])
