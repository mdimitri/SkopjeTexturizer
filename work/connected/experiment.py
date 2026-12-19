from combined import *
import hashlib
from contextlib import closing
one=mv.read(a/"solution.json")
two=mv.read(b/"solution.json")
assert len(one)==91 and len(two)==103 and not one.keys()&two.keys()
prior=one|two
vs=[]
for j in (1,2):
 cache=root/("views%d.json"%j)
 if not cache.exists():mv.write(cache,observed(j))
 vs.extend(mv.read(cache))
records=mv.read(a/"wall-bank.json")+mv.read(b/"wall-bank.json")
models={}
extra={v["osm"] for v in vs if v["survey"]==2}
for k in one.keys():
 f=root/"edges"/(k+".json")
 if f.exists():models[k]=mv.read(f)
todo={k:m for k,m in prior.items() if k not in models}
fit(todo,vs,files(first)|files(second),root/"fits")
for k in todo:models[k]=mv.read(root/"fits"/(k+".json"))
models={k:models[k] for k in prior}
mv.write(root/"models.json",models)
print("Trials",collections.Counter((m["roofTrial"]["accepted"],m["roofTrial"]["tried"]) for m in models.values()))
def emit(k):
 m=models[k]
 path=root/"new"/(k+".json")
 if not path.exists():
  boxes=mv.geometry(m)
  blocks=[("LOD0",boxes),("LOD1",mv.geometry(m,1)),("collision",[b for b in boxes if b[7] in ("structure","roofMesh")])]
  assets=[tower_asset.export(root/"new"/(k+"-"+name+".glb"),rows) for name,rows in blocks]
  mv.write(path,dict(m,boxes=boxes,assets=assets))
 path=root/"previous"/(k+".json")
 if not path.exists():mv.write(path,dict(prior[k],boxes=mv.geometry(prior[k])))
with ThreadPoolExecutor(5) as pool:list(pool.map(emit,models))
print("exported")
history=mv.read(old/"history.json")
shapes={k:wr.shape(w) for k,w in wr.survey.scene(lambda p:(store.ROOT/p).read_bytes(),lambda x:None).items() if k in models}

stations=collections.defaultdict(set)
excluded=collections.defaultdict(set)
links=collections.defaultdict(set)
def remember(k,src,i,c):
 stations[k].add(tuple(round(c[x],1) for x in ("x","z")))
 links[k].add((src,i))
for v in vs:remember(v["osm"],datasets[v["survey"]-1],v["idx"]%100000,v["camera"])
with closing(sqlite3.connect("file:work/facade_atlas/atlas.sqlite?mode=ro",uri=True)) as main:
 main.row_factory=sqlite3.Row
 for j in sorted(set(r["job"] for r in history)):
  for r in mv.rows(main,j):
   remember(r["osm"],r["dataset"],r["idx"],json.loads(r["metadata"])["camera"])
lookup={}
for dataset in set(datasets)|{r["dataset"] for r in history}:
 for f in csv.DictReader(open(store.ROOT/"captures"/dataset/"manifest.csv",encoding="utf-8-sig")):
  t=(dataset,int(f["idx"]))
  links[f["osm_building_id"]].add(t)
  lookup[t]=f
def pano(t):
 f=lookup[t]
 return tuple(f[x] for x in ("pano_lat","pano_lng"))
digest=collections.defaultdict(str)
def sha(t):
 if t not in digest:
  digest[t]=hashlib.sha256((store.ROOT/"captures"/t[0]/lookup[t]["file"]).read_bytes()).hexdigest()
 return digest[t]
baseline=mv.read(old/"results.json")
meta={}
for k,m in models.items():
 ds=datasets[int(k in two)]
 photos={sha(t) for t in links[k]}
 panos={pano(t) for t in links[k]}
 good=[r for r in records+history if discovery.eligible(r) and r["osm"]!=k and
       not photos.intersection(r["hashes"]) and not stations[k].intersection(map(tuple,r["stations"])) and
       not panos.intersection(pano((r["dataset"],i)) for i in r["views"])]
 blind=wr.draft(k,shapes,{},good)
 assert not blind["train"] and all(f.get("donor")!=k for f in blind["faces"])
 # Use adjacent donors' satellite creases only, never the hidden roof, its pose, or its observations.
 sources=[r["osm"] for r in blind["neighbors"]]
 blind["sources"]=sources
 slopes=[]
 for other in sources:
  if other not in models or stations[k]&stations[other] or links[k]&links[other]:continue
  if panos.intersection(map(pano,links[other])) or photos.intersection(map(sha,links[other])):continue
  ov=prior[other].get("overhead") or {}
  values=[r["light"]["pitch"] for r in ov.get("creases",[]) if r.get("light")]
  if ov.get("registered") and values:slopes.append([other,float(np.median(values))])
 if slopes:
  blind["roofBreaks"]=[dict(pitch=p) for key,p in slopes]
 try:opts=cr.candidates(blind)
 except (ValueError,RuntimeError,ArithmeticError,cr.sh.errors.GEOSException):opts=[]
 blind.pop("roofBreaks",None)
 if opts:
  blind["connected"]=dict(opts[0],source="neighbor" if slopes else "prior",donors=slopes)
 mv.write(root/"hidden"/(k+".json"),dict(blind,boxes=mv.geometry(blind)))
 options=[v for v in vs if v["osm"]==k and v["pixels"]>=6000 and v["incidence"]>=.26]
 def quality(v):
  return v["pixels"]*v["incidence"]*(1 if v.get("pitch") else .33)
 options.sort(key=quality,reverse=True)
 def cross(p):return sorted({(f["survey"],f["prototype"][0]) for f in p["faces"] if f.get("survey") and f["survey"]!=ds})
 meta[k]=dict(direct=m.get("support") or ("context" if m.get("inferred") else "specialist"),
    blind=blind["support"],directTransfer=cross(m),hiddenTransfer=cross(blind),excluded=len(photos),
    district="A" if k in one else "B",camera=baseline[k]["camera"] if k in baseline else (options[0]["idx"] if options else None),views=len(m["train"]),scores={})
mv.write(dest/"meta.json",meta)
print("hidden",collections.Counter(v["blind"] for v in meta.values()),flush=True)
