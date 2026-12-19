from evaluate import out,store,ds
from backend.facade_atlas.multiview import read,write
from pathlib import Path
import cv2,numpy as np,collections,csv,json
from html import escape
co=read(out/"cohorts.json")
old=set(co["old"])|set(co["pilot"])
planned=set(co["planned"])
db=store.connect()
root=store.home()/"multi"/str(store.latest(db)["id"])
info=read(root/"current.json")
path=root/info["version"]
models=read(path/"solution.json")
plates=out/"comparisons"
scores=read(plates/"errors.json")
audit=read(plates/"audit.json")
frames={int(r["idx"]):r for r in csv.DictReader(open(store.ROOT/"captures"/ds/"manifest.csv",encoding="utf-8-sig"))}
prior=set(read(out/"prior_photos.json"))
assert read(plates/"survey.json")["version"]==info["version"]
reasons=read(out/"reasons.json") if (out/"reasons.json").exists() else {}
labels=collections.defaultdict(list)
for r in db.execute("select f.idx, o.osm,o.description from observations o join frames f on o.key=f.result_key"):
 labels[r[1]].append((r[0],json.loads(r[2])))
def category(k):
 m=models.get(k)
 if not m:return "OSM only"
 if m.get("inferred"):return "Inferred"
 if k in scores:return "Paired"
 if k in audit:return "Unscored"
 return "Direct only"
def summary(keys):
 comps={k:g for k,g in scores.items() if k in keys and g}
 means={k:{n:float(np.mean([r[n] for r in rows.values()])) for n in ("blind","direct","fixed")} for k,rows in comps.items()}
 return dict(buildings=len(keys),coverage=dict(collections.Counter(category(k) for k in keys)),
    paired=len(means),n=sum(len(comps[k]) for k in means),photos=len({i for k in means for i in comps[k]}),
    average={n:round(float(np.mean([r[n] for r in means.values()])),2) for n in ("blind","direct","fixed")} if means else {},
    blindWins=sum(r["blind"]<r["fixed"] for r in means.values()),directWins=sum(r["direct"]<r["fixed"] for r in means.values()))
allkeys=planned|models.keys()
stats={k:summary(set(group)) for k,group in dict(all=allkeys,planned=planned,new=planned-old,prior=planned&old,incidental=models.keys()-planned).items()}
print(stats,flush=True)
write(out/"statistics.json",stats)
print("Recomputed",sum(bool(v["recomputed"]) for v in audit.values()),"prior photos",sum(int(i) in prior for g in scores.values() for i in g))
print("training frames",sum(len(models[k]["train"]) for k in audit if not audit[k].get("noDonors")))
style="""<!doctype html><meta charset="utf-8"><title>Skopje / survey comparison</title>
<style>body{margin:0 auto;padding:24px;max-width:1600px;font:15px system-ui;background:#10202a;color:#ecf2f4}h1{font-size:26px;margin:0}a{color:#69d8ba}details{margin:10px 0;background:#1a303d;border-radius:6px;padding:12px}summary{cursor:pointer}img{width:100%;margin:5px 0}b{color:#93e5cc}small{color:#bbd4dc}nav{background:#10202a;position:sticky;top:0;padding:12px 0}p{line-height:1.55}input,select{border:1px solid #576972;background:#1c3342;color:white;border-radius:5px;padding:8px}article{display:flex;flex-direction:column}table{border-collapse:collapse;font-variant-numeric:tabular-nums}th,td{text-align:right;padding:8px 18px;border:1px solid #324a56}td:first-child{text-align:left}</style>"""
s=style+"<h1>Skopje · 18 December survey</h1><p>"+ds+" · <a href='neighborhood.html'>Orbit the full neighborhood</a> · <a href='coverage.csv'>Building inventory</a></p>"
s+="<p>Projected roofline error at 1280 × 720, in pixels. Lower is better. Each building has equal weight. The direct fit used the photographs shown. Blind folds exclude the target, shared camera positions and exact duplicates. The regular baseline uses uniform modules. Tallies include only views with at least five roof landmarks.</p>"
s+="<table><tr><th>Set</th><th>Paired</th><th>Views</th><th>Blind ↓</th><th>Direct ↓</th><th>Regular ↓</th></tr>"
for name,group in [("All","all"),("New IDs","new"),("Previously observed","prior")]:
 r=stats[group]
 s+=f'<tr><td>{name}</td><td>{r["paired"]}</td><td>{r["n"]}</td>'+''.join('<td>'+str(r["average"].get(n,"—"))+'</td>' for n in ("blind","direct","fixed"))+'</tr>'
s+="</table><p>New IDs exclude older main Atlas observations, both prior pilot plans and the 500-frame pilot. This is not a guarantee of geographic independence. Shadow, vegetation and ownership errors can bias skyline detection. Unseen elevations remain hypotheses.</p>"
s+="""<nav><input id="filter" placeholder="Find OSM ID"> <select id="group"><option value="">All buildings</option><option>New</option><option>Prior</option></select> <select id="status"><option value="">All outcomes</option><option>Paired</option><option>Direct only</option><option>Inferred</option><option>Unscored</option><option>OSM only</option></select></nav><article>"""
featured=[]
unsupported=[]
def tile(img,label):
 im=cv2.resize(img,(420,236),interpolation=cv2.INTER_AREA)
 im=cv2.copyMakeBorder(im,28,2,2,2,cv2.BORDER_CONSTANT,value=(47,33,22))
 cv2.putText(im,label,(8,20),0,.49,(240,246,247),1,cv2.LINE_AA)
 return im
def photo(i):
 return cv2.imread(str(store.ROOT/"captures"/ds/frames[i]["file"]))
def scoretext(g):
 return " · ".join(n+" "+str(round(float(np.mean([r[n] for r in g.values()])),1)) for n in ("blind","direct","fixed"))
with (out/"coverage.csv").open("w",encoding="utf-8-sig",newline="") as stream:
 writer=csv.writer(stream)
 writer.writerow(["building","plan","history","status","labels","pairedViews","blind_px","direct_px","fixed_px","apartment_filter"])
 for k in sorted(allkeys,key=lambda k:(k not in scores,k in old,k)):
  g=scores.get(k,{})
  tag=category(k)
  hist="Prior" if k in old else "New"
  writer.writerow([k,"planned" if k in planned else "incidental",hist,tag,len(labels[k]),len(g)]+
                  ([round(float(np.mean([r[n] for r in g.values()])),2) for n in ("blind","direct","fixed")] if g else [""]*3)+[reasons.get(k,"")])
  s+=f'<details data-h="{hist}" data-k="{k}" data-s="{tag}"><summary><b>{k}</b> · {hist} · {tag} · {len(labels[k])} wall observations'
  if g:s+=f' · {len(g)} scored · '+scoretext(g)+' px ↓'
  s+='</summary>'
  if k in reasons:s+="<p>Fitter outcome · "+reasons[k]+"</p>"
  plates_k=[]
  for file in sorted(plates.glob(k+"-*.jpg")):
   if "orbit" in file.name:continue
   meta=read(file.with_suffix(".json"))
   i=int(file.stem.split("-")[-1])
   quality=meta["incidence"]*meta["pixels"]**.5*meta["coverage"]**.3
   plates_k.append((quality,i,file))
  if plates_k:
   for q,i,file in sorted(plates_k,reverse=True):
    text=scoretext({"one":g[str(i)]})+' px ↓' if str(i) in g else "Insufficient skyline landmarks"
    s+=f'<p>#{i} · {text}</p><a href="comparisons/{file.name}"><img loading="lazy" src="comparisons/{file.name}"></a>'
   q,i,file=max((r for r in plates_k if str(r[1]) in g),default=max(plates_k))
   crop=cv2.imread(str(file))[:,:1932]
   featured.append((k,i,cv2.resize(crop,(1308,266),interpolation=cv2.INTER_AREA)))
  elif (out/(k+"-direct0.jpg")).is_file():
   for f in sorted(out.glob(k+"-direct*.jpg")):
    s+=f'<img loading="lazy" src="{f.name}">'
  else:
   if labels[k]:
    i,wall=max(labels[k],key=lambda t:t[1]["pixels"]*t[1]["incidence"])
    if wall["pixels"]>15000:
     unsupported.append(tile(photo(i),k+"   /   #"+str(i)+"   /   "+tag))
    s+=f'<p>Largest projected observation · #{i}. Target visibility is uncertain.</p><img loading="lazy" src="../../captures/{ds}/{frames[i]["file"]}">'
   else:s+="<p>No projected observation.</p>"
  s+="</details>"
s+="""</article><script>const boxes=document.querySelectorAll("details"),field=id=>document.getElementById(id);function search(){for(const b of boxes)b.hidden=!b.dataset.k.includes(field("filter").value.trim())||(field("group").value&&field("group").value!==b.dataset.h)||(field("status").value&&field("status").value!==b.dataset.s)}document.oninput=search;</script>"""
(out/"index.html").write_text(s,encoding="utf-8")
for i in range(0,len(featured),4):
 block=featured[i:i+4]
 print(i//4,[(k,n) for k,n,im in block])
 cv2.imwrite(str(out/f"examples{i//4}.jpg"),np.vstack([im for k,n,im in block]),[cv2.IMWRITE_JPEG_QUALITY,96])
for i in range(0,len(unsupported),12):
 page=unsupported[i:i+12]
 while len(page)%3:page.append(np.zeros_like(page[0]))
 cv2.imwrite(str(out/f"other{i//12}.jpg"),np.vstack([np.hstack(page[t:t+3]) for t in range(0,len(page),3)]))
