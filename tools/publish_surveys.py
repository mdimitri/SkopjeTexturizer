"""Package approved families from their reviewed local stages."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import math, json, shutil, hashlib, subprocess, sys, re, time
from tempfile import TemporaryDirectory
from tools.family_cycle import family, review_base, review_stage, location, site_record, address
from tools.package_capitol import write, drawing, district_fields, tower_asset, verify
from tools.novo_lighting import unpack
from tools.star_book import CONTEXT

def xy(pt):
    lat,lon=pt
    return [math.radians(lon-21.43)*6378137*math.cos(math.radians(42)),math.radians(lat-42)*6378137]

def same(raw,ref):
    a,b=unpack(raw)
    c,d=unpack(ref)
    a["nodes"][0]["name"]=c["nodes"][0]["name"]
    return a==c and b==d

def publish(job):
    f,num=job
    m=family(f)
    key,w,d,n,a=m.PLANS[num]
    s=6 if 20<=f<=22 else review_stage(f,num)
    label=address(f,num)
    district="Star_Aerodrom" if f>=101 else "Jane_Sandanski"
    root=Path("overfittedExports/3D_data")/district
    root.mkdir(exist_ok=True)
    stem=key+"_"+re.sub(r"[^\w]+","_",label).strip("_")
    target=root/stem
    ref=(location(f,num)/f"pass{s}.glb").read_bytes()
    if target.exists():
        assert same((target/(stem+".glb")).read_bytes(),ref)
        return stem
    assert not list(root.glob(key+"_*"))
    r=site_record(m,num)
    settings=dict(number=num,stage=s)
    boxes=m.build(**settings)
    with TemporaryDirectory(dir=review_base(f)) as tmp:
        out=Path(tmp)/stem
        src=out/"source"
        src.mkdir(parents=True)
        for mod in (m,tower_asset):shutil.copy(mod.__file__,src)
        shutil.copy(Path(m.__file__).with_name(f"FAMILY{f}.md"),src/"review.md")
        write(src/"evidence.json",r)
        write(out/"recipe.json",settings)
        (src/"rebuild.py").write_text(f"""from pathlib import Path
import sys,json
from family{f} import build
from tower_asset import export
p=Path(__file__).resolve().parents[1]
dst=Path(sys.argv[1]) if len(sys.argv)>1 else p/'rebuilt'
dst.mkdir(exist_ok=True,parents=True)
export(dst/(p.name+'.glb'),build(**json.loads((p/'recipe.json').read_bytes())))
""","utf8")
        path=out/(stem+".glb")
        meta=tower_asset.export(path,boxes)
        raw=path.read_bytes()
        assert same(raw,ref),stem
        subprocess.run([sys.executable,"-B",str(src/"rebuild.py"),tmp],check=True)
        assert (Path(tmp)/path.name).read_bytes()==raw
        checks=json.loads((review_base(f)/f"family{f}_stage{s}_checks.json").read_bytes())
        rows=[t for t in checks if t["number"]==num and t["stage"]==s]
        tests=[t for t in rows if t["settings"]]
        assert len(tests)==16 and any(t["sha256"]==hashlib.sha256(unpack(raw)[1]).hexdigest() for t in rows if not t["settings"])
        write(out/"checks.json",tests)
        x,north=xy(r["center"])
        angle=math.radians(-a)
        uncertainty="Approximate camera alignment, unseen elevations and roof details. See source/review.md."
        if f==157 or int(key[4:]) in CONTEXT:uncertainty="Contextual facade. "+uncertainty
        meta.update(osm=key,address=label,status=f"approved pass {s:02}",family=f,
            site=dict(stem=stem,x=x,north=north,angle=angle,ring=list(map(xy,r["polygon"]))),
            projection=dict(originLat=42,originLon=21.43,radius=6378137,axes=["east","north","yawRadians"]),
            sha256=hashlib.sha256(raw).hexdigest(),units="metres, Y up",uncertainty=uncertainty,
            material="Linear vertex colors. Read all material primitives and index accessor offsets.",
            attribution="© OpenStreetMap contributors, https://www.openstreetmap.org/copyright")
        meta["nightLighting"]=verify(raw,dict(asset=meta,boxes=boxes))
        district_fields(meta)
        meta["district"]=district.replace("_"," ")
        write(out/"manifest.json",[meta])
        (out/(stem+".json")).write_text(json.dumps(dict(asset=meta,boxes=boxes,center=[x,north],angle=angle,studio=settings),allow_nan=False)+"\n","utf8")
        drawing(boxes,out,stem)
        for attempt in range(6):
            try:
                out.rename(target)
                break
            except PermissionError:
                if attempt==5:raise
                time.sleep(.25*(attempt+1))
    return stem

if __name__=="__main__":
    jobs=[(f,num) for f in [*range(20,32),*range(101,158)] for num in family(f).PLANS]
    assert len(jobs)==431
    errors=[]
    with ProcessPoolExecutor(6) as pool:
        tasks=[pool.submit(publish,j) for j in jobs]
        for i,t in enumerate(tasks,1):
            try: print(i,t.result(),flush=True)
            except Exception as e:
                errors.append(jobs[i-1])
                print("ERROR",jobs[i-1],repr(e),flush=True)
    if errors:raise RuntimeError(errors)
