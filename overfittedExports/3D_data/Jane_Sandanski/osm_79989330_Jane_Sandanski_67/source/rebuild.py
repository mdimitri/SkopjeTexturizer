from pathlib import Path
import json,sys
from gallery_blocks import build
from tower_asset import export
p=Path(__file__).resolve().parents[1]
dst=Path(sys.argv[1]) if len(sys.argv)>1 else p/'rebuilt'
dst.mkdir(exist_ok=True,parents=True)
export(dst/(p.name+'.glb'),build(**json.loads((p/'recipe.json').read_bytes())))
