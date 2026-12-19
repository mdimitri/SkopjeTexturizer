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
meta=json.load(open(dest/"results.json"))
prior=root/json.load(open(dest/"before.json"))["version"]

from backend.facade_atlas import wall_runs as wr
bank={(r["osm"],r["face"]):r for r in records}
def means(v):
 return [round(float(np.mean([s[n] for s in v['scores'].values()])),2) for n in ('blind','previous','direct')] if v['scores'] else [""]*3
scored=[means(v) for v in meta.values() if v["scores"]]
summary=" / ".join("%.2f"%x for x in np.mean(scored,axis=0))
earlier=json.load(open(out/"vertical/results.json"))
colors={k:(prev,new) for k,prev,new in json.load(open(dest/"chroma.json"))}
html="""<!doctype html><meta charset=utf-8><title>Skopje / 91 building comparisons</title><style>
body{background:#15242f;color:#e5efee;font:16px system-ui;max-width:1780px;margin:2em auto;padding:0 16px}
a{color:#7de0ce}article{padding:10px;border-bottom:1px solid #425769}img{width:100%;margin-top:8px}input,select{padding:8px}header{position:sticky;top:0;background:#15242f;padding:10px}</style>
<h1>Skopje / 91 building comparisons</h1>
<a href="neighborhood.html">Explore in 3D</a> &nbsp; <a href="pitch.csv">Pitch estimates</a> &nbsp; <a href="layouts.csv">Partition and roof decisions</a> &nbsp; <a href="coverage.csv">Download diagnostics</a> &nbsp; <a href="elements.csv">Individual photo checks</a> &nbsp; <a href="parts.csv">Support by building</a> &nbsp; <a href="camera-errors.csv">Every skyline comparison</a>
<p>The hidden model uses the footprint with eligible patterns from other buildings. All known target photos, their duplicate images and shared cameras are excluded. Prior means no compatible donor. Buildings without a usable photograph are shown from above.</p>
<p>Mean projected skyline error, lower is better. Across 60 buildings and 163 camera comparisons, hidden / previous / combined """+summary+""" px.  Fits use the test imagery. This measures agreement with estimated skyline landmarks and cannot establish true 3D accuracy.</p>
<p>Color error uses mean distance in CIELAB a* and b* on overlapping visible wall pixels. Lower is better. Camera sheets show the brightest half of smooth surfaces in each strip of the largest assigned wall. Dark gaps mean insufficient support.</p>
<p>All 1,066 photographs &nbsp; """+" · ".join(f'<a href="../detail/cameras{i}.jpg">{i+1}–{min(1066,i+100)}</a>' for i in range(0,1066,100))+"""</p>
<header><input placeholder="OSM ID or frame" oninput="filter()">
<select onchange="filter()"><option value="">All 91</option><option>Cross-survey</option><option>Regression</option><option>Improved</option><option>Unscored</option></select>
<script>function filter(){for(let a of document.querySelectorAll('article'))a.hidden=!(a.innerText.includes(document.querySelector('input').value)&&a.innerText.includes(document.querySelector('select').value))}</script></header>"""
rows=[]
for k,v in meta.items():
 b,o,n=means(v)
 state="Unscored" if b=="" else ("Improved" if o>n else "Regression" if o<n else "Unchanged")
 m=models[k]
 missing=0
 if m.get("support"):
  solo=wr.draft(k,{k:wr.shape((m["ring"],m["use"],m["height"],m["heightSource"]))},bank,[])
  missing=sum(f["prototype"]!=s["prototype"] for f,s in zip(m["faces"],solo["faces"]))
 sources=" ".join(" / ".join(r) for r in v["directTransfer"])
 h=" ".join(" / ".join(r) for r in v["hiddenTransfer"])
 text="Cross-survey "+("combined "+sources if sources else "")+(" hidden "+h if h else "") if sources or h else ""
 cells=[f["partitionReview"] for f in m["faces"] if "partitionReview" in f]
 if cells:
  text+=f' · {len(cells)} walls · {sum(c["compared"] for c in cells)} spans · {sum(c["gain"]>0 for c in cells)} changed'
 if (dest/("top-"+k+".jpg")).exists():text+=f' <a href="top-{k}.jpg">Satellite / roof</a>'
 rows.append([k,v["camera"],v["direct"],v["blind"],b,o,n,len(v["scores"]),state,missing,sources,h])
 score=f" · {b} / {o} / {n} px" if b!="" else ""
 if o!="" and o>means(earlier[k])[1]:score+=" · Earlier regression "+("recovered" if n<=means(earlier[k])[1] else "still open")
 if k in colors:score+=f" · Color {colors[k][0]:.1f} → {colors[k][1]:.1f}"
 if m.get("canopy"):text+=" · OSM open roof with inferred supports"
 if any(c["gain"] for c in cells) and (dest/("zoom-"+k+".jpg")).exists():text+=f' <a href="zoom-{k}.jpg">Inspect changes</a>'
 if (dest/("overlay-"+k+".jpg")).exists() and not m.get("canopy"):text+=f' <a href="overlay-{k}.jpg">See projected checks</a>'
 html+=f'<article><b>{k}</b> · #{v["camera"] or "—"} · {state}{score} · {text}<a href="{k}.jpg"><img loading="lazy" src="{k}.jpg" width="1928" height="303" style="height:auto"></a></article>'
(dest/"index.html").write_text(html,encoding="utf-8")
with open(dest/"coverage.csv","w",newline="") as f:
 w=csv.writer(f);w.writerow(["building","frame","combined","hidden","hidden_px","previous_px","combined_px","scored_views","roofline","walls_changed_by_context","combined_external","hidden_external","previous_chroma","combined_chroma","prior_to_vertical_px"]);w.writerows([r+list(colors.get(r[0],["",""]))+[means(earlier[r[0]])[1]] for r in rows])
print(sorted([(round(n-o,2),k) for k,_,_,_,b,o,n,*_ in rows if b!=""])[:4],sorted([(round(n-o,2),k) for k,_,_,_,b,o,n,*_ in rows if b!=""])[-4:])
print(collections.Counter(v["direct"] for v in meta.values()))
print(sum(r[9]>0 for r in rows),sum(r[9] for r in rows))