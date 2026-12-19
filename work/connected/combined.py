from joint import *
from backend.facade_atlas import multiview as mv,wall_runs as wr,connected_roof as cr,discovery as discovery,tower_asset, survey
import numpy as np,cv2,collections
from concurrent.futures import ThreadPoolExecutor
old=src/"partition"
first=src/"isolated/multi/1"
a=first/mv.read(old/"current.json")["version"]
second=store.home()/"multi"/"2"
b=out/"base"
dest=out/"review"
root=out/"trial"
for folder in [dest,root,root/"previous",root/"hidden",root/"new"]:folder.mkdir(exist_ok=True,parents=True)
def report(s,i,n,*args):
 if i%100==0 or "individual photographs" not in s:print(s,i,n,flush=True)
def observed(j):
 path=[None,first,second][j]
 return [dict(v,idx=v["idx"]+100000*(j-1),survey=j) for v in mv.evidence(j,path,6,report)]
def files(path):
 return {p.name:p for p in (path/"profiles").glob("*/*.json")}
def cameras():
 return {int(r["idx"])+j*100000:dict(r,dataset=dset) for j,dset in enumerate(datasets) for r in manifest(dset)}
def fit(ms,vs,locations,cache):
 from contextlib import closing
 from backend.facade_atlas import vertical_assembly as va,wall_partition as wp
 groups=collections.defaultdict(list)
 for v in vs:
  groups[v["osm"]].append(v)
 with closing(va.Silhouettes()) as renderer:
  for i,(k,m) in enumerate(ms.items()):
   f=cache/(k+".json")
   if f.exists():continue
   obs=wp.observations(groups[k],locations)
   try:options=cr.candidates(m)
   except (ValueError,RuntimeError,ArithmeticError,cr.sh.errors.GEOSException) as e:
    print("fallback",k,e)
    options=[]
   print("testing",i,len(ms),k,len(obs),len(options),flush=True)
   chosen=cr.complete(cr.pick(m,options,obs,renderer),obs,renderer)
   chosen=cr.parapets(chosen,obs,renderer)
   chosen["roofTrial"]=dict(tried=len(options),views=len(obs),accepted=bool(chosen.get("connected")))
   mv.write(f,chosen)
def firstpass():
 fit(mv.read(a/"solution.json"),observed(1),files(first),root/"initial")
if __name__=="__main__":firstpass()