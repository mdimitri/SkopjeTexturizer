from drawing import *
import hashlib
from package import pack
from cad import save
rows=dict(read(root/'drawings.json'))
for n in (110,113,116):
 f=folder(n);target=Path('overfittedExports')/f.name
 for path in f.rglob('*'):
    if path.is_file():assert path.read_bytes()==(target/path.relative_to(f)).read_bytes()
 for p in (f,target):
    new=d/'previous'/p.parent.name/p.name
    new.parent.mkdir(exist_ok=True,parents=True)
    assert p.resolve().parent in [root.resolve(),Path('overfittedExports').resolve()] and p.name.startswith(obj[n]['id']+'_') and not new.exists()
    p.rename(new)
 pack(n)
 rows[n]=save(n)[1]
(root/'drawings.json').write_text(json.dumps(list(rows.items())))
