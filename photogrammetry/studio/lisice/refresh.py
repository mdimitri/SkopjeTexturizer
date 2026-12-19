from group import *
import runpy
sys.argv=['review.py','110','113','116']
paths=[d/f'fit{n}.json' for n in sys.argv[1:]]
data=[p.read_bytes() for p in paths]
try:
 for p in paths:p.write_text(json.dumps(dict(read(p),stage=1)))
 runpy.run_path(str(d/'review.py'))
finally:
 for p,s in zip(paths,data):p.write_bytes(s)
runpy.run_path(str(d/'review.py'))
runpy.run_path(str(d/'boards.py'))
