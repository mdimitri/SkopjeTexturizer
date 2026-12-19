from combined import *
from contextlib import closing
from backend.facade_atlas import vertical_assembly as va,wall_partition as wp
vs=mv.read(root/"views1.json")+mv.read(root/"views2.json")
locations=files(first)|files(second)
with closing(va.Silhouettes()) as renderer:
 for k,m in mv.read(a/"solution.json").items():
  f=root/"edges"/(k+".json")
  if f.exists():continue
  current=mv.read(root/"complete"/(k+".json"))
  obs=wp.observations([v for v in vs if v["osm"]==k],locations)
  result=cr.parapets(current,obs,renderer)
  print(k,result.get("edgeCorrection"),flush=True)
  mv.write(f,result)