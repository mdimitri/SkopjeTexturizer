"""Resume the camera-local extraction independently of the 3D hypotheses."""
from . import volume_parts as vp, volume_scan as scan, volume_grammar as grammar
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import cv2


def record(v,parts,local,path):
    from . import multiview as mv
    key=vp.address(v)
    saved=path/(key+".json")
    if saved.exists():
        return
    img,ok,p=scan.read_camera(v,parts)
    photo=local/(key+".json")
    prior=mv.read(photo) if photo.exists() else {}
    width,height=v["width"],v["height"]
    pitch=v.get("pitch") or prior.get("pitch") or 3.1
    if ok.any() and min(img.shape[:2])>=18 and width>=1.55:
        candidate=grammar.survey(img,ok,p,width,height,pitch,prior)
        candidate["materials"]=grammar.materials(img,ok,p,candidate,width,height)
    else:
        candidate=dict(cells=[],support=[],base="#aaa59c",pitch=pitch,materials=[])
    candidate["idx"]=v["idx"]
    candidate["label"]=v["label"]
    candidate["independent"]=bool(prior)
    # Discrete per-camera targets for projection scoring. Keep unobserved samples censored.
    fields=[]
    for mask in [ok,np.isin(p[:,:,0],[3,8]),p[:,:,0]==7,np.isin(p[:,:,0],[4,12]),
                 np.isin(p[:,:,0],[2,5,6,9,10,11])]:
        fields.append(cv2.resize((mask&ok).astype(np.float32),(112,80),interpolation=cv2.INTER_AREA))
    colors=cv2.resize(img[:,:,::-1].astype(np.float32)*ok[:,:,None],(112,80),interpolation=cv2.INTER_AREA)
    colors/=np.maximum(.001,fields[0][:,:,None])
    fields.extend(colors.transpose(2,0,1)/255)
    path.mkdir(exist_ok=True,parents=True)
    save=path/(key+".npy")
    with save.open("wb") as stream:
        np.save(stream,np.uint8(np.clip(np.stack(fields)*255,0,255)))
    mv.write(saved,candidate)


def run(views,parts,local,path,workers,report):
    items=[v for v in views if vp.usable(v)]
    with ThreadPoolExecutor(max(1,workers)) as pool:
        for i,_ in enumerate(pool.map(lambda v:record(v,parts,local,path),items)):
            if i%20==0:report("Reading individual windows and material joints",i,len(items))
    report("Per-camera evidence ready",len(items),len(items))
