from backend.grammar.novo import MEMBERS,build,limits,EXPORTS
from backend.facade_atlas.tower_asset import export
from tempfile import TemporaryDirectory
from pathlib import Path
import json
from concurrent.futures import ProcessPoolExecutor
def check(id):
 s=MEMBERS[id];base=s['levels'];root=EXPORTS/s['stem']
 try:
    with TemporaryDirectory() as t:
        for n in {base,*limits(s)}:
            items=build(id,n)
            f=Path(t)/str(n)/(s['stem']+'.glb')
            f.parent.mkdir()
            export(f,items)
            if n==base:
                if f.read_bytes() != (root/(s["stem"]+".glb")).read_bytes():
                    return id,"GLB mismatch"
                raw=json.loads((root/(s['stem']+'.json')).read_bytes())['boxes']
                if raw!=items:
                    if not s['residential']:return id,'mismatch'
                    i=next((i for i,(a,b) in enumerate(zip(raw,items)) if a!=b),0)
                    return id,'mismatch',i,str(raw[i])[:80],str(items[i])[:80]
 except Exception as e:
    import traceback
    return id,n,str(e),traceback.format_exc()[-280:]
if __name__=='__main__':
 with ProcessPoolExecutor(5) as pool:
    failures=list(filter(None,pool.map(check,MEMBERS)))
 print(len(MEMBERS),'tested',len(failures),'failed')
 for f in failures:print(f)
 assert not failures
