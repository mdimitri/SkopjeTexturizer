from pathlib import Path
import sys,json,base64,cv2,numpy as np
from contextlib import closing
here=Path(__file__).resolve().parent
repo=here.parents[2]
sys.path.insert(0,str(repo))
from backend.facade_atlas.camera_check import Camera
from backend.facade_atlas.tower_asset import export
read=lambda name: json.loads((here/name).read_bytes())
meta=read("views.json")
m=read("baseline.json")
ds=repo/"captures"/next(iter(read("surveys.json")))
