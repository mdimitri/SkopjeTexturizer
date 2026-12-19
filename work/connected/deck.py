from combined import *
from contextlib import closing
from backend.facade_atlas import vertical_assembly as va,wall_partition as wp
vs=mv.read(root/"views1.json")+mv.read(root/"views2.json")
locations=files(first)|files(second)
with closing(va.Silhouettes()) as renderer:
 for k,m in mv.read(a/"solution.json").items():
  f=root/"complete"/(k+".json")
  if f.exists():continue
  current=mv.read(root/("tiers" if m.get("family")=="apartment-slab" else "revised")/(k+".json"))
  obs=wp.observations([v for v in vs if v["osm"]==k],locations)
  result=cr.complete(current,obs,renderer)
  if result is not current:result["roofTrial"].update(accepted=True)
  print(k,result.get("connected",{}).get("source"),flush=True)
  mv.write(f,result)