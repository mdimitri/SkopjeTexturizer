from combined import *
prior=mv.read(a/"solution.json")
vs=mv.read(root/"views1.json")+mv.read(root/"views2.json")
fit({k:m for k,m in prior.items() if m.get("family")=="apartment-slab"},vs,files(first)|files(second),root/"tiers")