import sys
sys.path.insert(0,"work/connected")
from combined import *
from backend.facade_atlas import volume_parts as vp
prior=root
archive=dest
out=Path("work/volumes").resolve()
dest=out/"review"
root=out/"trial"
parts=out/"parts"
for path in [root,dest,root/"new",root/"previous",root/"hidden",dest/"scores"]:path.mkdir(exist_ok=True,parents=True)
ms=mv.read(prior/"models.json")
vs=[v for j in (1,2) for v in mv.read(prior/("views%d.json"%j)) if v["osm"] in ms]
locations=files(first)|files(second)
cv2.setNumThreads(1)
