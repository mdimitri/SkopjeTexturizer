from pathlib import Path
import collections,json
read=lambda p: json.loads(p.read_bytes())
src=Path("work/diverse_8")
old=src/"partition"
out=Path("work/volumes/round2")
root=out/"trial"
dest=out/"review"
a=src/"isolated/multi/1"/read(old/"current.json")["version"]
ms=read(a/"solution.json")

import csv,numpy as np,cv2,html
direct=read(root/"models.json")
rows=read(dest/"results.json")
prev=read(src/"detail/results.json")
original=read(Path("work/volumes/final/review")/"results.json")
def label(k):
 m=direct[k]
 s=m.get("connected") or {}
 a=s.get("source","retained")
 if a=="deck" and s.get("equipment"):return "deck + roof features"
 if a=="deck" and m.get("splitRoof"):return "deck + paired slabs"
 if a=="deck" and m.get("roofBreaks"):return "deck + prior ridges"
 if s.get("tiers"):return "stepped wings"
 if a=="hypothesis" and s["equipment"]:return "roof features"
 return a
with open(dest/"measurements.csv","w",encoding="utf-8-sig",newline="") as stream:
 w=csv.writer(stream)
 w.writerow(["district","building","photo_survey","photo","blind_source","direct_support","roof","blind_error_px_lower_better","previous_px","direct_px","change_px","historical_detail_px","angles_deg_inferred","enclosures","satellite_aligned","joint_camera_views"])
 for k,e in rows.items():
  m=direct[k]
  s=m.get("connected") or {}
  for i,q in (e["scores"] or {"":{}}).items():
   historic=prev.get(k,{}).get("scores",{}).get(i,{}).get("direct")
   w.writerow([e["district"],k,"AB"[int(i)//100000] if i else "",int(i)%100000 if i else "",e["blind"],e["direct"],label(k),
      q.get("blind"),q.get("previous"),q.get("direct"),round(q["direct"]-q["previous"],2) if q else "",historic,
      "|".join(str(r["pitch"]) for r in s.get("ridges",m.get("roofBreaks",[]))) or s.get("pitch"),len(s.get("equipment",[])),m.get("overhead",{}).get("registered"),m.get("roofTrial",{}).get("views")])
for district in ["A","B","AB"]:
 keys=[k for k,e in rows.items() if e["district"] in district]
 scores=[(k,i,s) for k in keys for i,s in rows[k]["scores"].items()]
 print(district,len(keys),'reference photo',sum(rows[k]["camera"] is not None for k in keys),"scored buildings",sum(bool(rows[k]["scores"]) for k in keys),"scored views",len(scores))
 print("errors",[(a,round(float(np.median([s[a] for k,i,s in scores])),2),round(float(np.mean([s[a] for k,i,s in scores])),2)) for a in ("blind","previous","direct")])
 print("wins ties losses",collections.Counter(int(np.sign(s["previous"]-s["direct"])) for k,i,s in scores))
 print("blind",collections.Counter(rows[k]["blind"] for k in keys),"direct",collections.Counter(rows[k]["direct"] for k in keys))
 print("roof",collections.Counter(label(k) for k in keys),"accepted",sum("connected" in direct[k] for k in keys),"registered",sum(bool(direct[k].get("overhead",{}).get("registered")) for k in keys))
 print("donor roofs",sum(bool(read(root/"hidden"/(k+".json")).get("connected",{}).get("donors")) for k in keys))
 if district=="A":
  print("baseline mismatch",[(k,i,s["previous"],original[k]["scores"][i]["direct"]) for k,i,s in scores if s["previous"]!=original[k]["scores"][i]["direct"]][:16])
  print("historical",[(k,i,round(s["direct"]-prev[k]["scores"][i]["direct"],2)) for k,i,s in scores if s["direct"]>prev[k]["scores"][i]["direct"]])
print("losses",[(k,i,s) for k,i,s in scores if s["direct"]>s["previous"]][:16])
print("wins",[(k,i,s) for k,i,s in scores if s["direct"]<s["previous"]][:16])
print("roofs",[(k,label(k),rows[k]["camera"]) for k in keys if label(k) not in ("deck","retained")])
def img(k,prefix=""):
 return cv2.imread(str(dest/(prefix+k+".jpg")))
def montage(keys,name,prefix=""):
 cv2.imwrite(str(dest/(name+".jpg")),np.vstack([img(k,prefix) for k in keys]),[cv2.IMWRITE_JPEG_QUALITY,96])
def sortkey(k):
 return (rows[k]["camera"] is None,label(k) in ("deck","retained"),k)
order=sorted(rows,key=sortkey)
gallery="""<!doctype html><meta charset=utf-8><title>Two Skopje districts · 194 buildings</title>
<style>body{background:#121d28;color:#e3ecf2;font:16px system-ui;margin:0 auto;width:min(96vw,1600px)}
header{position:sticky;top:0;background:#121d28;padding:10px 0;border-bottom:1px solid #7592a4}
input,select,a{font:inherit;color:#9ae3ff;background:#172b3b;border:0;padding:5px 10px}
h2{font-size:17px;margin:14px 0 4px}small{color:#b4cad8}img{width:100%;display:block}section{margin-bottom:20px;content-visibility:auto;contain-intrinsic-size:auto 770px}
</style><header><b>Skopje · structural volumes</b> <input placeholder="Find OSM ID or #photo" oninput="filterCases()" id="query">
<select onchange="filterCases()" id="scope"><option value="">All buildings</option><option value="A">District A</option><option value="B">District B</option></select>
<select onchange="filterCases()" id="mode"><option value="">All roofs</option><option>ridge</option><option>stepped wings</option><option>roof features</option><option>deck</option><option>retained</option><option>paired slabs</option></select>
<a href="measurements.csv">CSV</a>  <span id="stats"></span>
<br><small>Reference · blind · previous · direct. Skyline error in pixels ↓ lower is better. Pitch is estimated. A and B have separate photo numbers.</small></header>"""
for k in order:
 e=rows[k]
 district=e["district"]
 idx=e["camera"]
 source="AB"[idx//100000]+" #"+str(idx%100000) if idx is not None else "orbit only"
 summary=" · ".join("#%s %g / %g / %g"%(int(i)%100000,q["blind"],q["previous"],q["direct"]) for i,q in e["scores"].items()) or "No scored skyline"
 gallery+=f'<section data-d="{district}" data-m="{label(k)}"><h2>{district} · {k} · {source} · {label(k)} · {len(direct[k].get("surfaceRefit",{}).get("panels",[]))+len(direct[k].get("volumes",[]))} revised walls <small> &nbsp; {summary}</small></h2>'
 for prefix in ("","top-"):
  file=prefix+k+".jpg"
  gallery+=f'<img loading="lazy" src="{file}" alt="{file}" onclick="window.open(this.src)">'
 gallery+='</section>'
gallery+="""<script>
function filterCases(){
 let n=0;
 for(const x of document.querySelectorAll('section')){
 x.hidden=!(x.textContent.includes(query.value.trim()) && x.dataset.d.includes(scope.value)&&x.dataset.m.includes(mode.value))
 if(!x.hidden)n++
 }
 stats.textContent=n+' / 194'
}
filterCases()
</script>"""
(dest/"index.html").write_text(gallery,encoding="utf-8")
visible={}
for v in read(Path("work/connected/trial")/"views1.json")+read(Path("work/connected/trial")/"views2.json"):
 if v["osm"] in rows and v["idx"]==rows[v["osm"]]["camera"]:
  size=v["camera"]["width"]*v["camera"]["height"]
  key=v["osm"]
  if v['coverage']>=.12:visible[key]=max(visible.get(key,0),v["pixels"]/size)
for d in "AB":
 ids=[k for k in order if rows[k]["district"]==d and rows[k]["camera"] is not None and visible.get(k,0)>.065]
 print("street mosaic",d,len(ids))
 slots=int(np.ceil(np.sqrt(max(1,len(ids)))))
 grid=np.full((slots*500,slots*800,3),(37,27,19),np.uint8)
 for j,k in enumerate(ids):
  y,x=divmod(j,slots)
  piece=img(k)
  pair=np.vstack([piece[:,:482],piece[:,-482:]])
  grid[y*500:y*500+500,x*800:x*800+800]=cv2.resize(pair,(800,500))
 cv2.imwrite(str(dest/("mosaic-"+d+".jpg")),grid,[cv2.IMWRITE_JPEG_QUALITY,92])
# Ordered proof sheets with a stable index for visual review.
for i in range(0,len(order),30):
 cells=[]
 for k in order[i:i+30]:
  street=img(k); top=img(k,"top-")
  def fit(image,w,h):return cv2.resize(image,(w,h),interpolation=cv2.INTER_AREA)
  strip=np.vstack([fit(street,(4*124),78),fit(top,4*124,133)])
  cells.append(strip)
 while len(cells)%3:cells.append(np.zeros_like(cells[-1]))
 sheet=np.vstack([np.hstack(cells[n:n+3]) for n in range(0,len(cells),3)])
 cv2.imwrite(str(dest/("proof-%d.jpg"%i)),sheet)
(dest/"order.txt").write_text("\n".join(f"{i} {k} {label(k)}" for i,k in enumerate(order)),encoding="utf-8")