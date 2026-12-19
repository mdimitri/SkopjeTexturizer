from evaluate import store,out
from backend.facade_atlas import multiview as mv, block_context
root=store.home()/"multi"/"1"
views=mv.evidence(1,root,6,lambda *a:None)
prior=mv.read(root/mv.read(root/"current.json")["version"]/"solution.json")
path=out/"expanded"
models=block_context.solve(1,views,{k:p for k,p in prior.items() if not p.get("family")},print,path)
mv.write(path/"slabs.json",models)
print(len(models))