"""Bake and audit independent GLB light controls. Run with python -m tools.novo_lighting [--bake]."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import struct
import tempfile
import numpy as np
from backend.facade_atlas import tower_asset

ROOT=Path(__file__).resolve().parents[1]/"overfittedExports"/"3D_data"

def unpack(raw):
    magic,version,size,n,kind=struct.unpack_from("<4sIII4s",raw)
    assert (magic,version,size,kind)==(b"glTF",2,len(raw),b"JSON")
    doc=json.loads(raw[20:20+n])
    assert struct.unpack_from("<I4s",raw,20+n)==(len(raw)-28-n,b"BIN\0")
    assert doc["buffers"][0]["byteLength"]==len(raw)-28-n
    return doc,memoryview(raw)[28+n:]

def verify(raw,model):
    doc,payload=unpack(raw)
    mesh=doc["meshes"][0]
    prim=mesh["primitives"][0]
    info=mesh.get("extras",{}).get("nightLighting")
    attrs=prim["attributes"]
    assert not doc.get("images") and not doc.get("textures")
    def array(i):
        acc=doc["accessors"][i]
        view=doc["bufferViews"][acc["bufferView"]]
        assert acc["type"]=="SCALAR"
        return np.frombuffer(payload,"<f4" if acc["componentType"]==5126 else "<u4",acc["count"],view["byteOffset"]+acc.get("byteOffset",0))

    assert all(part["attributes"]==attrs for part in mesh["primitives"])
    triangles=np.concatenate([array(part["indices"]) for part in mesh["primitives"]]).reshape(-1,3)
    assert len(triangles)==model["asset"]["triangles"]
    expected=sum(r[7] in tower_asset.GLAZING or r[7]=="light" for r in model["boxes"])
    if not expected:
        assert info is None and not {"_WINDOW_ID","_FIXTURE_ID"}.intersection(attrs)
        assert triangles.size and triangles.max()<doc["accessors"][attrs["POSITION"]]["count"]
        return dict(count=0,windows=0,fixtures=0,defaultOn=False)
    assert info and info["count"]==expected
    ids=array(attrs[info["attribute"]])
    assert len(ids)==doc["accessors"][attrs["POSITION"]]["count"]
    assert info["count"]>0 and info["count"]==len(info["targets"])==info["windows"]+info["fixtures"]
    assert np.array_equal(np.unique(ids),np.arange(int(len(ids)==24*expected),expected+1))
    assert np.all(ids[triangles]==ids[triangles[:,0],None])
    boxes=[r for r in model["boxes"] if r[7]!="roofMesh"]
    for i,(start,tag,x,y,z) in enumerate(info["targets"],1):
        assert np.all(ids[start:start+24]==i) and start%24==0
        row=boxes[start//24]
        assert tag==row[7] and np.allclose([x,y,z],row[:3],atol=.00001)
    assert np.count_nonzero(ids)==24*info["count"]
    assert not info["defaultOn"]
    return {k:v for k,v in info.items() if k not in ("targets","fields","verticesPerTarget")}

def process(job):
    folder,bake=job
    path=folder/(folder.name+".glb")
    meta=folder/(folder.name+".json")
    model=json.loads(meta.read_bytes())
    manifest_path=folder/"manifest.json"
    manifest=json.loads(manifest_path.read_bytes())
    asset=manifest[0]
    assert asset["site"]["stem"]==folder.name and asset["name"]==path.name
    if bake:
        with tempfile.TemporaryDirectory(dir=folder) as temp:
            built=Path(temp)/path.name
            tower_asset.export(built,model["boxes"])
            raw=built.read_bytes()
            info=verify(raw,model)
            old,old_buf=unpack(path.read_bytes())
            new,new_buf=unpack(raw)
            # Original vertex attributes, indices and material must be bit-identical.
            length=sum(v["byteLength"] for v in old["bufferViews"][:5])
            assert old_buf[:length]==new_buf[:length] and old["materials"]==new["materials"]
            built.replace(path)
        shutil.copyfile(tower_asset.__file__,folder/"source"/"tower_asset.py")
        changes=dict(sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),nightLighting=info)
        asset.update(changes)
        model["asset"].update(changes)
        for out,value in [(meta,model),(manifest_path,manifest)]:
            tmp=out.with_suffix(".tmp")
            tmp.write_text(json.dumps(value,ensure_ascii=False,allow_nan=False,indent=2 if out==manifest_path else None),encoding="utf8")
            tmp.replace(out)
    else:
        raw=path.read_bytes()
        info=verify(raw,model)
    assert len(raw)==asset["bytes"] and hashlib.sha256(raw).hexdigest()==asset["sha256"]
    assert asset["nightLighting"]==model["asset"]["nightLighting"]==info
    return info["windows"],info["fixtures"]

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bake",action="store_true",help="Rebuild GLBs and update local manifests")
    args=parser.parse_args()
    paths=sorted(ROOT.glob("osm_*"))
    assert len(paths)==93
    with ProcessPoolExecutor(4) as pool:
        counts=[]
        for i,count in enumerate(pool.map(process,[(p,args.bake) for p in paths]),1):
            counts.append(count)
            if i%10==0 or i==len(paths):print(i,"/",len(paths),"verified",flush=True)
    print(sum(a for a,b in counts),"window IDs on",sum(a>0 for a,b in counts),"buildings,",
          sum(b for a,b in counts),"lamps on",sum(b>0 for a,b in counts),"canopies")
