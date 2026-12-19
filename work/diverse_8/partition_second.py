from evaluate import store,out
from backend.facade_atlas import multiview as mv,wall_partition as ec,multi_api as api
import shutil,hashlib
dest=out/"partition"
root=store.home()/"multi"/"1"
base=root/mv.read(dest/"before.json")["version"]
history=mv.read(dest/"history.json")
old=api.fingerprint
api.fingerprint=lambda j:hashlib.sha256((old(j)+str(history)).encode()).hexdigest()[:24]
output=root/api.fingerprint(1)
output.mkdir(exist_ok=True)
if not (output/"solution.json").exists():
 for name in ("wall-bank.json","transfer.json","catalogue.json","inventory.json","validation.json","families.json"):
  if (base/name).exists():shutil.copyfile(base/name,output/name)
 models=mv.read(root/mv.read(dest/"first-current.json")["version"]/"solution.json")
 views=mv.evidence(1,root,6,lambda *a:None)
 ec.connect_roofs(models,views,1,output,6,print)
 mv.write(output/"solution.json",models)
mv.run(1)
mv.write(dest/"current.json",mv.read(root/"current.json"))