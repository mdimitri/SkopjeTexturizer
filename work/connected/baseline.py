from joint import *
from backend.facade_atlas import multiview as mv,wall_runs as wr,discovery as discovery,block_context,element_check,vertical_assembly,wall_partition
from copy import deepcopy
def report(s,i,n,*args):
 if i%50==0 or "individual photographs" not in s:print(s,i,n,flush=True)
def base(job=2):
 root=store.home()/"multi"/str(job)
 root.mkdir(exist_ok=True,parents=True)
 old=src/"partition"
 donor=src/"isolated/multi/1"/mv.read(old/"current.json")["version"]
 archive=mv.read(old/"history.json")
 discovery.historical=lambda *args:mv.read(donor/"wall-bank.json")+archive
 work=out/"base"
 work.mkdir(exist_ok=True)
 views=mv.evidence(job,root,6,report)
 def solve():
  aligned=deepcopy(views)
  mv.align_faces(aligned)
  models=mv.fit_buildings(aligned,report,root/"solves")
  targets={r.get("osm_building_id") for r in mv.read(store.ROOT/("cache/capture_plans/"+datasets[1]+".json"))["points"]}
  models={k:m for k,m in models.items() if k in targets}
  models.update(block_context.solve(job,views,models,report,work))
  models.update(wr.solve(job,views,models,report,work,6))
  for m in models.values():m["validation"]={}
  assert models.keys()==targets,targets-models.keys()
  return models
 if not (work/"pre.json").exists():mv.write(work/"pre.json",solve())
 models=mv.read(work/"pre.json")
 for step in (element_check.run,vertical_assembly.run,wall_partition.run,wall_partition.finish_roofs,wall_partition.connect_roofs):
  step(models,views,job,work,6,report)
 mv.write(work/"solution.json",models)
 print("District baseline",len(models))
if __name__=="__main__":
 while True:
  with store.connect() as db:job=store.latest(db)
  if job["state"] in ("partial","failed","complete"):break
  time.sleep(6)
 if job["state"]=="failed":raise RuntimeError(job["message"])
 base(job["id"])