from refit import *
from backend.facade_atlas import surface_refit as sr
archive=dest
prior=root
out=out.parent/"round3"
root=out/"trial"
dest=out/"review"
for f in [root,root/"previous",root/"new",root/"hidden",dest,dest/"scores"]:f.mkdir(exist_ok=True,parents=True)
if __name__=="__main__":
 models=mv.read(prior/"models.json")
 sr.run(models,vs,out.parent/"reading",root/"surface",5,report)
 mv.write(root/"candidates.json",models)
 for i,k in enumerate(mv.read(out.parent/"final/order.json"),1):
  s=models[k].get("surfaceRefit",{})
  if s:print(i,k,[p["mode"] for p in s.get("panels",[])],len(s.get("inserts",[])),sum(len(p["cells"]) for p in s.get("decks",[])),len(s.get("suspect",[])),s.get("chapel"))
