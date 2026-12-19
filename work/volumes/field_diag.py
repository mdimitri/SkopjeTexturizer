from third import *
from backend.facade_atlas import surface_refit as sr
models=mv.read(prior/"models.json")
order=mv.read(out.parent/"final/order.json")
for n in [1,2,44,110,117,121,138,150,151,152,159,176]:
 k=order[n-1]
 m=models[k]
 rows=mv.geometry(m)
 for i in sorted(set(v["face"] for v in vs if v["osm"]==k and v["pixels"]>39000 and v["coverage"]>.28)):
  group=[v for v in vs if v["osm"]==k and v["face"]==i and v["pixels"]>=7200 and v["coverage"]>=.12 and v["incidence"]>=.37]
  if not group:continue
  group.sort(key=lambda t:-t["pixels"]*t["incidence"])
  data=[t for v in group if (t:=sr.inspect(v,out.parent/"reading"))]
  sub=[b for b in rows if b[8]==i]
  print(n,i,"solid",len(sub),round(volumes.transform(m,i)[2],1),"obs",[(t["v"]["idx"],round(t["brick"],2),round(t["openings"],2),round(t["v"]["coverage"],2),t["split"]) for t in data[:2]])
  if not sub:continue
  result=sr.field_program(m,i,data,sub)
  print("winner",result and [result["mode"],len(result["cells"]),np.round(result["channelGains"],2)])
