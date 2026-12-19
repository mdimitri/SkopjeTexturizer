"""Run with python -m tools.check_novo_recipes. Exercise all edited survey addresses."""
from concurrent.futures import ProcessPoolExecutor
from shapely.geometry import Polygon
from backend.grammar.novo import MEMBERS, storeys
from backend.grammar.studio import generate
from backend.grammar.api import KITS, REGISTERS, CROWNS
import traceback

def check(key):
    try:
        s=MEMBERS[key]
        w,d=s["size"]
        cases=[
            (s["levels"], w, d, dict(adaptive_recipe=True)),
            (s["levels"]+1, w+5, d+3, dict(revision=1, mode="wing,recess", stepping="ascending", changes=1, detail=1, around=True)),
            (2, 18, 12, dict(register=next(iter(REGISTERS)), roof=next(iter(CROWNS)), side="window_wing",
                 rear="window_wing", front_angle=90, kit=next(iter(KITS)),revision=2,mode="chamfer")),
        ]
        for n,width,depth,opts in cases:
            tree,blocks,_=generate(key,n,width,depth,opts.get("changes",0),opts.get("around",False),1,
                    **{k:v for k,v in opts.items() if k not in ("changes","around")})
            assert tree.params["survey_models"][key]=="edited"
            assert blocks[0]._novo==(key,storeys(s,n)) and blocks[0]._splice["frame"]
            assert blocks and blocks[0].levels==storeys(s,n)
            for b in blocks:
                assert Polygon(b.footprint_local).is_valid and b.height>0
                assert all(f.pieces for f in b.facades)
                import json
                json.dumps(b.model_dump(mode="json"), allow_nan=False)
        return None
    except Exception:
        return key,n,traceback.format_exc()[-380:]

if __name__=="__main__":
    with ProcessPoolExecutor(3) as pool:
        failures=[]
        for i,result in enumerate(pool.map(check,MEMBERS),1):
            if result:failures.append(result)
            if i%10==0:print(i,"checked",len(failures),"failed",flush=True)
    print(i,"tested",len(failures),"failed")
    for result in failures[:6]:print(result)
    assert not failures
