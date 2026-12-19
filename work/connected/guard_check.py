import sys
sys.path.insert(0,"work/connected")
from combined import *

from backend.facade_atlas import roof_review as rr, vertical_assembly as va
import contextlib
vs=mv.read(root/"views1.json")
ms=mv.read(a/"solution.json")
lookup=files(first)
with contextlib.closing(va.Silhouettes()) as renderer:
 for k in ["osm_173694038","osm_38004424","osm_38004443","osm_38004599"]:
  m,metrics=rr.validate(ms[k],mv.read(root/"edges"/(k+".json")),[v for v in vs if v["osm"]==k],lookup,renderer)
  print(k,m is not ms[k],metrics,flush=True)
