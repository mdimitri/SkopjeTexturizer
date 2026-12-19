from evaluate import store,out
from backend.facade_atlas import multiview as mv,discovery as d,multi_api as api
import hashlib
dest=out/"verified"
root=store.home()/"multi"/"1"
if not (dest/"before.json").exists():mv.write(dest/"before.json",mv.read(root/"current.json"))
history=mv.read(dest/"history.json")
d.historical=lambda *args:history
old=api.fingerprint
api.fingerprint=lambda j:hashlib.sha256((old(j)+str(history)).encode()).hexdigest()[:24]
mv.run(1)
mv.write(dest/"current.json",mv.read(root/"current.json"))