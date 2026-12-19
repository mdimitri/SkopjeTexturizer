from all_sites import *
import shutil
from concurrent.futures import ThreadPoolExecutor
stage=Path('work/novo93_refine');stage.mkdir(exist_ok=True)
def copy(s):
 f=source(s)
 if not (stage/f.name).exists():shutil.copytree(f,stage/f.name)
with ThreadPoolExecutor(5)as pool:list(pool.map(copy,sites))
f=next(stage.glob('osm_*_67'))/'source/fit67.json'
a=read(f);a['tiles'][4]=4
for r in a['runs']:r[4:]=[4,4*a['pitch']+.2]
a['confidence']='Four levels inferred from six comparable court buildings. Supersedes eight OSM levels.'
f.write_text(json.dumps(a,indent=2))
