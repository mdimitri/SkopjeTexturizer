from third import *
from backend.facade_atlas import volumes
import hashlib
from contextlib import closing
models=mv.read(root/"candidates.json")
assert len(models)==194
meta=mv.read(archive/"results.json")
for k,e in meta.items():
 e["scores"]={}
 e.pop("guard",None)
mv.write(dest/"meta.json",meta)
mv.write(root/"models.json",models)
# Use the frozen blind folds from the prior experiment. Never use a donor
# view sharing an image hash, station or panorama with the held-out building.
forms={}
frames=cameras()
for v in vs:
 forms.setdefault(v["osm"],set()).add(v["idx"])
for i,r in frames.items():
 forms.setdefault(r["osm_building_id"],set()).add(i)
def history(k):
 stations=set()
 for i in forms.get(k,()):
  f=frames[i]
  stations.add((f["pano_lat"],f["pano_lng"]))
 for v in vs:
  if v["osm"]==k:stations.add(tuple(round(v["camera"][a],1) for a in ('x','z')))
 return stations
seen={k:history(k) for k in models}
from functools import lru_cache
@lru_cache(maxsize=None)
def digest(i):
 r=frames[i]
 return hashlib.sha256((store.ROOT/"captures"/r["dataset"]/r["file"]).read_bytes()).digest()
def transfer(k):
 model=mv.read(prior/"hidden"/(k+".json"))
 assert not model["train"]
 programs=[]
 for i,face in enumerate(model['faces']):
  donor=face.get("donor")
  if donor not in models or k==donor or seen[k]&seen[donor]:continue
  options=models[donor].get("volumes",[])
  if not options:continue
  width=model['widths'][i]
  height=volumes.height(model)
  candidate=min(options,key=lambda r:abs(width/r['width']-1)+abs(height/r['height']-1))
  sx,sy=width/candidate['width'],height/candidate['height']
  if not (.83<=sx<=1.2 and .85<=sy<=1.15):continue
  if set(map(digest,forms[k]))&set(map(digest,forms[donor])):continue
  cells=[dict(c,x=c["x"]*sx,w=c["w"]*sx,y=c["y"]*sy,h=c["h"]*sy,confirmed=False) for c in candidate["cells"]]
  segments=[dict(s,l=s["l"]*sx,r=s["r"]*sx,top=s["top"]*sy,finish=[[a*sx,b*sx,c] for a,b,c in s["finish"]]) for s in candidate["segments"]]
  programs.append(dict(face=i,width=width,height=height,segments=segments,cells=cells,base=candidate["base"],
    bands=[[a*sy,b*sy,c] for a,b,c in candidate["bands"]],mode="inferred",donor=donor))
 if programs:model['volumes']=programs
 model["boxes"]=mv.geometry(model)
 mv.write(root/"hidden"/(k+".json"),model)
 return len(programs)

old=out.parent/"round2"
second_models=mv.read(old/"trial/models.json")
def copy(source,target):
 if target.exists():return
 try:os.link(source,target)
 except OSError:shutil.copyfile(source,target)
def emit(k):
 m=models[k]
 path=root/"new"/(k+".json")
 prev=root/"previous"/(k+".json")
 copy(prior/"new"/(k+".json"),prev)
 copy(old/"trial/hidden"/(k+".json"),root/"hidden"/(k+".json"))
 if path.exists():return
 boxes=mv.geometry(m)
 saved=mv.read(old/"trial/new"/(k+".json"))
 if boxes==saved["boxes"] and (old/"review/scores"/(k+".json")).exists():
  for name in ("LOD0","LOD1","collision"):
   copy(old/"trial/new"/(k+"-"+name+".glb"),root/"new"/(k+"-"+name+".glb"))
  mv.write(path,dict(m,boxes=boxes,assets=saved["assets"]))
  copy(old/"review"/(k+".jpg"),dest/(k+".jpg"))
  copy(old/"review/scores"/(k+".json"),dest/"scores"/(k+".json"))
  return
 blocks=[("LOD0",boxes),("LOD1",mv.geometry(m,1)),("collision",[b for b in boxes if b[7] in ("structure","roofMesh")])]
 assets=[tower_asset.export(root/"new"/(k+"-"+name+".glb"),rows) for name,rows in blocks]
 mv.write(path,dict(m,boxes=boxes,assets=assets))
 print("changed",k,flush=True)
with ThreadPoolExecutor(5) as pool:list(pool.map(emit,models))
print("done",flush=True)
