from common import *
from backend.facade_atlas import volume_scan as scan,volume_read as vr
selected={vp.address(v) for v in scan.independent(vs)}
allv=[v for v in vs if vp.usable(v)]
while True:
 net=set(f.stem for f in parts.glob("*.png"))
 done=set(f.stem for f in (out/"scan").glob("*.json"))
 read=set(f.stem for f in (out/"reading").glob("*.json"))
 todo=[v for v in allv if (key:=vp.address(v)) in net and key not in read and (key not in selected or key in done)]
 if todo:
  print(len(net),len(done),len(read),len(todo))
  vr.run(todo,parts,out/"scan",out/"reading",4,report)
 if len(read)+len(todo)>=len(allv):break
 time.sleep(8)
