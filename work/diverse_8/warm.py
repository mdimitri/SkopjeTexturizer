import sys
sys.path.insert(0,".")
from backend.facade_atlas import store,multiview as mv,apartment_family as af,apartment_structure as st,wall_runs as wr
from collections import defaultdict
for j in (7,6,1,0):
 if not j:
  from evaluate import out
  j=1
 root=store.home()/"multi"/str(j)
 vs=mv.evidence(j,root,6,lambda *a:None)
 g=defaultdict(list)
 for v in vs:g[v["osm"],v["face"]].append(v)
 active=[v for group in g.values() for v in wr.independent(group)]
 print(root,len(active),flush=True)
 profiles=af.measure(j,active,print)
 st.prepare(j,active,profiles,print)