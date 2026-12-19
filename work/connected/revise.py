from combined import *
from contextlib import closing
from backend.facade_atlas import vertical_assembly as va,wall_partition as wp
vs=mv.read(root/"views1.json")+mv.read(root/"views2.json")
locations=files(first)|files(second)
with closing(va.Silhouettes()) as renderer:
 for k,m in mv.read(a/"solution.json").items():
  f=root/"revised"/(k+".json")
  if f.exists():continue
  current=mv.read(root/"initial"/(k+".json"))
  group=[v for v in vs if v["osm"]==k]
  obs=wp.observations(group,locations)
  if any(v["survey"]==2 for v in group):
   opts=cr.candidates(m)
   result=cr.pick(m,opts,obs,renderer)
   count=len(opts)
  elif m.get("family")=="wall-runs" and (abs((m.get("roofReview") or {}).get("shift",0))>.06 or m["overhead"].get("creases")):
   opts=cr.candidates(m)
   if not any(o.get("source") in ("ridge","eave") for o in opts):
    mv.write(f,current)
    continue
   result=cr.pick(m,opts,obs,renderer)
   count=len(opts)
  else:
   mv.write(f,current)
   continue
  result["roofTrial"]=dict(tried=count,views=len(obs),accepted=result is not m)
  print(k,count,result.get("connected",{}).get("source"),flush=True)
  mv.write(f,result)