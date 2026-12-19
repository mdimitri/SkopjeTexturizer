from combined import *
from contextlib import closing
from backend.facade_atlas import vertical_assembly as va,wall_partition as wp
def update(models,vs,locations):
 changed=[]
 with closing(va.Silhouettes()) as renderer:
  for k,current in models.items():
   if current.get("connected",{}).get("source")!="deck":continue
   f=root/"furnished"/(k+".json")
   if not f.exists():
    obs=wp.observations([v for v in vs if v["osm"]==k],locations)
    result=cr.furnish(current,obs,renderer)
    print("roof rooms",k,len(result["connected"]["equipment"]),flush=True)
    mv.write(f,result)
   new=mv.read(f)
   if new!=current:
    models[k]=new
    changed.append(k)
 def export(k):
  m=models[k]
  boxes=mv.geometry(m)
  blocks=[("LOD0",boxes),("LOD1",mv.geometry(m,1)),("collision",[b for b in boxes if b[7] in ("structure","roofMesh")])]
  assets=[tower_asset.export(root/"new"/(k+"-"+name+".glb"),rows) for name,rows in blocks]
  mv.write(root/"new"/(k+".json"),dict(m,boxes=boxes,assets=assets))
 with ThreadPoolExecutor(4) as pool:list(pool.map(export,changed))
 mv.write(root/"models.json",models)
 print("roof room updates",len(changed))
 return changed
