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

dest=out/"expanded"
errors=json.load(open(dest/"comparisons/errors.json"))
hidden=json.load(open(dest/"walls/hidden.json"))
prior=json.load(open(out/"first_wall_run.json"))
original=json.load(open(root/prior["version"]/"solution.json"))
print("Stable specialists",sum(p==original[k] for k,p in models.items() if not p.get("support")))
assert set(models)==planned
assert all(p==original[k] for k,p in models.items() if not p.get("support"))
print("stacks",sum(len(r["stacks"]) for r in records))
print("records",len(records),"confirmed candidates",sum(len(r["views"])>=2 and r["strength"]>=.25 and r["count"]>=2 for r in records))
print("sources",collections.Counter(f["source"] for p in models.values() if p.get("support") for f in p["faces"]))
html="""<!doctype html><meta charset=utf-8><title>Survey reconstruction review</title>
<style>body{background:#15242f;color:#e5efee;font:16px system-ui;max-width:1380px;margin:2em auto;padding:0 16px}a{color:#7de0ce}details{padding:10px;border-bottom:1px solid #425769}summary{cursor:pointer}img{width:100%}input,select{padding:8px}header{position:sticky;top:0;background:#15242f;padding:10px}</style>
<h1>Skopje / 91 building drafts</h1>
<a href="neighborhood.html">Explore together in 3D</a> &nbsp; <a href="coverage.csv">Download coverage</a>
<p>16 specialist fits, 46 partial wall fits, 24 borrowed layouts, 5 assumptions. Holdouts exclude the target, shared panoramas and duplicate images. A prior uses no donor. Wall fits estimate rhythm. Depth, openings, roof and hidden detail remain hypotheses.</p>
<p>11 apartment buildings with 70 views. Mean roofline error in pixels, lower is better. Hidden 31.04 / direct 8.99 / regular 31.99. Direct views were used for fitting.</p>
<header><input placeholder="Find OSM ID or source" oninput="for(let e of document.querySelectorAll('details'))e.hidden=!e.querySelector('summary').innerText.toLowerCase().includes(this.value.toLowerCase())"></header>"""
rows=[]
for k,m in sorted(models.items()):
 label=m.get("support") or ("borrowed" if m.get("inferred") else "specialist")
 donors=sorted({n["osm"] for n in m.get("neighbors",[])})
 test="specialist" if k in errors else hidden.get(k,{}).get("support","none")
 rows.append([k,label,len(m["train"]),test,k not in old," ".join(donors)])
 html+=f'<details><summary>{k} &nbsp; / &nbsp; {label} &nbsp; / &nbsp; {len(m["train"])} observations &nbsp; / &nbsp; hidden test {test}</summary>'
 html+="<p>Nearby matches &nbsp; "+(", ".join(donors) or "none")+"</p>"
 for level in ("LOD0","LOD1","collision"):
  file=path/(k+"-"+level+".glb")
  assert file.exists()
  html+=f'<a href="../isolated/multi/1/{path.name}/{file.name}">{level}</a> &nbsp; '
 images=[dest/"comparisons"/(k+"-"+idx+".jpg") for idx in errors.get(k,{})]
 if k in hidden:images=[dest/"walls"/(k+"-walls.jpg")]
 if not images and (out/(k+"-direct0.jpg")).exists():images=[out/(k+"-direct0.jpg")]
 for file in images:
  assert file.exists()
  html+=f'<img loading="lazy" src="../{file.relative_to(out).as_posix()}">'
 html+="</details>"
(dest/"index.html").write_text(html,encoding="utf-8")
with open(dest/"coverage.csv","w",newline="") as f:
 w=csv.writer(f);w.writerow(["osm","support","observations","blind","new_id","matches"]);w.writerows(rows)
plates=[]
for n in [0,2,7,8]:
 img=cv2.imread(str(dest/"comparisons"/f"sheet{n}.jpg"))
 plates.append(img[:len(img)//2])
cv2.imwrite(str(dest/"specialists.jpg"),np.vstack(plates))
print(len(rows),path)
