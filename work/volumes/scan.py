from common import *
from backend.facade_atlas import volume_scan as scan
import torch
torch.set_num_threads(1)
target=scan.independent(vs)
print("independent",len(target),flush=True)
while True:
 done=[v for v in target if (parts/(vp.address(v)+".png")).exists()]
 todo=[v for v in done if not (out/"scan"/(vp.address(v)+".json")).exists()]
 if todo:
  print(len(done),len(target),len(todo))
  scan.scan(todo,parts,locations,out/"scan",3,report)
 if len(done)==len(target):break
 time.sleep(8)
