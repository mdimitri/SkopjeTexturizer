from evaluate import store,ds,out
from backend.facade_atlas import multiview as mv, block_context as bc,survey
import collections,json
root=store.home()/"multi"/"1"
info=mv.read(root/"current.json")
models=mv.read(root/info["version"]/"solution.json")
co=mv.read(out/"cohorts.json")
old=set(co["old"])|set(co["pilot"])
views=mv.evidence(1,root,4,lambda *a:None)
ways=survey.scene(lambda p:(store.ROOT/p).read_bytes(),lambda x:None)
def reason(k):
 if k in models:
  if models[k].get("inferred"):return "Context only"
  return "Apartment fit" if models[k].get("family") else "Tower fit"
 a,typ,h,source=ways[k]
 if typ!="apartments":return "Different building use"
 if source!="levels":return "No explicit storey count"
 if len(a)>6:return "Complex outline"
 if k not in co["eligible"]:return "Dimensions or proportions"
 records=bc.independent(bc.outline(ways[k]),[v for v in views if v["osm"]==k])
 if len(records)<3:return "Under three independent long-wall views"
 r=bc.rhythm(bc.outline(ways[k])["widths"][0],records)
 if r["neutral"]<.45 or r["cool"]<.025:return "Palette gate"
 return "No compatible neighbor"
reasons={k:reason(k) for k in co["planned"]}
mv.write(out/"reasons.json",reasons)
print(collections.Counter(reasons.values()))
print(collections.Counter(v for k,v in reasons.items() if k not in old))
print([(k,len(m["train"]),k in old) for k,m in models.items()])
