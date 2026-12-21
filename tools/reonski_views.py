"""Load the exported Reonski Centar packages back through the production survey viewer.
python -m tools.reonski_views 201"""
import sys
from pathlib import Path

from tools.complex_views import run
from tools.family_cycle import family

DATA = Path("overfittedExports/3D_data/Reonski_Centar")
ROOT = Path("overfittedExports/renders/reonski_centar/viewer")

if __name__ == "__main__":
    groups = []
    for fid in map(int, sys.argv[1:]):
        ids = list(family(fid).PLANS)
        groups.append((f"family{fid}", ids, 200, 160))
    paths = sorted(DATA.glob("osm_*/osm_*.glb"))
    (DATA/"GLB_paths.txt").write_text("".join(str(p.resolve())+"\n" for p in paths), encoding="utf8")
    run(groups, DATA, ROOT)
