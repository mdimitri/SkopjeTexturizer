"""Architectural candidates extracted in a single camera's wall coordinates."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import base64
import math
import logging
import cv2
import numpy as np
from . import architecture, volume_parts as vp

log=logging.getLogger(__name__)


def local_geometry(v,labels,profile,image,valid):
    sky=profile.get("sky") or [None]*64
    depth=profile.get("depth") or [None]*len(sky)
    rgb=cv2.resize(image,(len(sky),24),interpolation=cv2.INTER_AREA)
    use=cv2.resize(valid.astype(np.uint8),(len(sky),24),interpolation=cv2.INTER_AREA)
    colors=[architecture.paint(np.median(column[ok>0,::-1],axis=0)) if np.any(ok) else ""
            for column,ok in zip(rgb.transpose(1,0,2),use.T)]
    evidence=dict(sky=sky,depth=depth,colors=colors,distance=v["distance"],
                  regions=base64.b64encode(cv2.imencode(".png",labels)[1]).decode())
    return dict(wall=dict(width=v["width"],height=v["height"],face=v["face"],evidence=evidence),
                footprint=v["ring"],camera=v["camera"])


def independent(views,maximum=4):
    grouped=defaultdict(list)
    for v in sorted(views,key=lambda a:a["pixels"]*a["incidence"]*min(1,a["coverage"]*3),reverse=True):
        if not vp.usable(v) or v["pixels"]<12000 or v["incidence"]<.35 or v["coverage"]<.045:
            continue
        peers=grouped[v["osm"],v["face"]]
        if len(peers)<maximum and all(math.hypot(*(v["camera"][a]-q["camera"][a] for a in ("x","z")))>=1.8 for q in peers):
            peers.append(v)
    return [v for group in grouped.values() for v in group]


def read_camera(v,path):
    image,valid=vp.crop(v)
    data=cv2.imread(str(path/(vp.address(v)+".png")))
    if data is None or valid.shape!=data.shape[:2]:
        raise ValueError("Missing or incompatible camera evidence")
    return image,valid,data


def single(v,path,profiles,device):
    from . import multiview as mv
    img,valid,p=read_camera(v,path)
    file=profiles.get(vp.address(v)+".json")
    geometry=local_geometry(v,p[:,:,0],mv.read(file) if file else {},img,valid)
    floors=max(1,round(v["height"]/(v.get("pitch") or 3.12)))
    if not valid.any() or min(img.shape[:2])<36:
        return dict(parts=[],reason="insufficient coverage")
    with np.errstate(invalid="ignore",divide="ignore"):
        result=architecture.detect(img,valid.astype(np.uint8)*255,geometry,floors,device)
    return dict(parts=result.get("parts",[]),pitch=result.get("pitch"),relief=result.get("relief") or {})


def scan(views,path,profiles,output,workers,report,device="cuda"):
    from . import multiview as mv
    def visit(v):
        f=output/(vp.address(v)+".json")
        if f.exists():
            return
        try:
            result=single(v,path,profiles,device)
            mv.write(f,result)
        except (ValueError,IndexError,ZeroDivisionError,OverflowError) as exc:
            log.warning("Incomplete geometry at %s: %s",vp.address(v),exc)
            mv.write(f,dict(parts=[],reason=str(exc)))
    items=independent(views)
    with ThreadPoolExecutor(max(1,min(4,workers))) as pool:
        for i,_ in enumerate(pool.map(visit,items)):
            if i%5==0:
                report("Single-camera structural candidates",i,len(items))
    report("Single-camera structural candidates",len(items),len(items))
