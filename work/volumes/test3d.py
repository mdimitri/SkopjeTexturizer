from common import *
from backend.facade_atlas import volumes
volumes.choose(ms,vs,out/"scan",out/"reading",root/"tested",5,report)
print(collections.Counter(p["mode"] for m in ms.values() for p in m.get("volumes",[])))
mv.write(root/"candidates.json",ms)