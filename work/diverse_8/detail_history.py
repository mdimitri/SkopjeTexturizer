import sys
sys.path.insert(0,".")
from backend.facade_atlas import store,multiview as mv,wall_runs as wr,discovery as d
db=store.connect()
records=[]
for j in (7,6,1):
 root=store.home()/"multi"/str(j)
 path=store.home()/"architecture"/str(j)/d.revision(db,j)
 views=mv.evidence(j,root,6,lambda *a:None)
 shapes,bank=wr.learn(j,views,print,path,6)
 records.extend(bank.values())
 print(j,len(bank),sum(map(d.eligible,bank.values())),flush=True)
mv.write(store.ROOT/"work/diverse_8/detail/history.json",records)