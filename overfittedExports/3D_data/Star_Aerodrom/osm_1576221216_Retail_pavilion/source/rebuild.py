from pathlib import Path
import sys,json
from family153 import build as original
from complex_detail import BASE, IDS, refine
def build(number,stage,**settings):
    base=BASE[IDS.index(number)] if stage==8 else stage
    return refine(number,original(number,stage=base,**settings),settings.get('changes',2))
from tower_asset import export
p=Path(__file__).resolve().parents[1]
dst=Path(sys.argv[1]) if len(sys.argv)>1 else p/'rebuilt'
dst.mkdir(exist_ok=True,parents=True)
export(dst/(p.name+'.glb'),build(**json.loads((p/'recipe.json').read_bytes())))
