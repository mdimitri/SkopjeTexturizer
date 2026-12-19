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
dest=out/"vertical"
meta=json.load(open(out/"verified/results.json"))
prior=root/json.load(open(dest/"before.json"))["version"]

changes=[]
rows=[]
for k,m in models.items():
 for i,f in enumerate(m["faces"]):
  for j,c in enumerate(f.get("program",[])):
   if "assembly" not in c:continue
   a=c["assembly"]
   r=[k,i,j+1,a["tested"],a["choice"],a["gain"]," ".join(map(str,a["photos"])),c.get("assemblyPaintViews",0)]
   rows.append(r)
   if a["gain"]:changes.append(r)
with open(dest/"assemblies.csv","w",newline="") as stream:
 writer=csv.writer(stream)
 writer.writerow(["building","wall","bay","compared","selected","gain_higher_better","supporting_frames","finish_views"])
 writer.writerows(rows)
print(len(rows),len(set(r[0] for r in rows)),sum(r[3] for r in rows),len(changes),len(set(r[0] for r in changes)),collections.Counter(r[4] for r in changes),sum(bool(r[7]) for r in rows))
print(collections.Counter(r[0] for r in changes))
if (dest/"results.json").exists():
 data=json.loads((dest/"results.json").read_bytes())
 print([(k,i,round(r["direct"]-r["previous"],2)) for k,v in data.items() for i,r in v["scores"].items() if r["direct"]!=r["previous"]])
