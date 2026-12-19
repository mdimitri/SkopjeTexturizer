"""Cross-check wall relief against camera-local relative ranges, for two archived runs."""
import sys
import json
from pathlib import Path
import numpy as np
from backend.facade_atlas.multiview import store, read, write, evidence


def deviation(model,view,landmarks):
    # Compare in the OSM plane. Account for front-to-back occlusion by selecting
    # the nearest hit. Each camera keeps its own unknown depth zero.
    samples = np.asarray(landmarks)
    if len(samples)<8:
        return
    u = samples[:,0]*view["width"]
    ranges = samples[:,1]
    obs = view["distance"]*(1-np.median(ranges)/ranges)
    stacks = [s for wing in model["hierarchy"]["hypotheses"][0]["wings"] for s in wing["stacks"]]
    widths = np.array([s["width"] for s in model["sections"]])
    bounds = np.r_[0,widths.cumsum()]
    z = np.array([s["offset"]-.65 for s in stacks])
    if model["front"]!=view["face"]:
        bounds = bounds[-1]-bounds[::-1]
        z = z[::-1]
    x = view["eye"]+(u[:,None]-view["eye"])*(1-z/view["distance"])
    mask = (x>=bounds[:-1])&(x<=bounds[1:])
    hit = mask.any(1)
    if hit.sum()<5:
        return
    prediction = np.where(mask,z,-100).max(1)
    # At a gap in projection, interpolate the incident edge returns.
    prediction = np.interp(u,u[hit],prediction[hit])
    difference = obs-prediction
    return float(np.median(abs(difference-np.median(difference))))


def main(job,old,cache,out):
    root = store.home()/"multi"/str(job)
    current = read(root/"current.json")["version"]
    views = evidence(job,root,6,lambda *a:None)
    scores = {}
    for key,p in read(root/current/"solution.json").items():
        if not p.get("blindDonor"):
            continue
        models = {}
        for run,folder in (("before",old),("after",current)):
            models[run+"Direct"] = read(root/folder/"solution.json")[key]
            models[run+"Blind"] = read(root/folder/("blind-"+key+".json"))
        scores[key] = {}
        for idx,face in p["train"]:
            v = next(v for v in views if v["idx"]==idx and v["face"]==face and v["osm"]==key)
            obs = read(root/"structural"/cache/(v["scene"]+"-"+str(v["label"])+".json"))
            row = {tag:deviation(model,v,obs["ranges"]) for tag,model in models.items()}
            if None not in row.values():
                scores[key][idx] = row
    write(Path(out)/"relief.json",scores)
    for k,data in scores.items():
        print(k,len(data),[round(float(np.mean([r[t] for r in data.values()])),3) for t in models])
    print({t:round(float(np.mean([np.mean([r[t] for r in data.values()]) for data in scores.values() if data])),3) for t in models})


if __name__=="__main__":
    main(int(sys.argv[1]),*sys.argv[2:])
