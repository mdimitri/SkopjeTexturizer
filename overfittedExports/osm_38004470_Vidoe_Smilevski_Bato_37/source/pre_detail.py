from design import build
from group import config,n,d
from tower_asset import export
from pathlib import Path
import sys
out=Path(sys.argv[1]) if len(sys.argv)>1 else d.parent/'rebuilt'
out.mkdir(parents=True,exist_ok=True)
export(out/config['name'],build(n)['boxes'])
