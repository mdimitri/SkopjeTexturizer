from common import *
from backend.facade_atlas import volumes
out=out/"final"
root=out/"trial"
dest=out/"review"
for f in [root,root/"previous",root/"new",root/"hidden",dest,dest/"scores"]:f.mkdir(exist_ok=True,parents=True)
if __name__=="__main__":
 volumes.choose(ms,vs,out.parent/"scan",out.parent/"reading",root/"tested",5,report)
 print('initial fit',collections.Counter(p['mode'] for m in ms.values() for p in m.get('volumes',[])),flush=True)
 mv.write(root/"fit.json",ms)
 volumes.refit(ms,vs,out.parent/"reading",root/"finish",5,report)
 print('refit',sum(len(m.get('volumeFinish',{})) for m in ms.values()),flush=True)
 mv.write(root/"candidates.json",ms)