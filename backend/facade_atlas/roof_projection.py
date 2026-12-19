"""Evaluate the projected top envelope of all wings against each camera independently."""
from itertools import product
import math
import numpy as np


def landmarks(v,p):
    sky=np.asarray(p["sky"],float)
    w,h=p["shape"]
    x=(np.arange(len(sky))+.5)*w/len(sky)
    q=np.asarray(p["warp"])@np.stack([x,sky*h/v["height"],np.ones_like(x)])
    c=v["camera"]
    u,t=q[:2]/q[2]*np.array([[1280/c["width"]],[720/c["height"]]])
    valid=(u>=0)&(u<1280)&(t>5)&(t<680)
    if valid.sum()>=5:
        return np.stack([u[valid],t[valid]])


def roof_edges(boxes,height):
    # Top and bottom corners of the roof skins include the real tilt and yaw.
    corners=np.array(list(product([-.5,.5],repeat=3)))
    edges=np.array([(i,i^bit) for bit in (1,2,4) for i in range(8) if not i&bit])
    selected=[b for b in boxes if b[7] in ("roof","structure","wall") and b[1]+b[4]/2>=height-.35]
    dims=np.array([b[:6] for b in selected])
    xyz=corners[None,:,:]*dims[:,None,3:]
    tilt,yaw=np.array([[b[9],b[10]] for b in selected]).T[:,:,None]
    x,y,z=xyz.transpose(2,0,1)
    x,y=x*np.cos(tilt)-y*np.sin(tilt),x*np.sin(tilt)+y*np.cos(tilt)
    pts=np.stack([x*np.cos(yaw)+z*np.sin(yaw),y,z*np.cos(yaw)-x*np.sin(yaw)],axis=2)
    return (pts+dims[:,None,:3])[:,edges].reshape(-1,2,3)


def errors(edges,center,observations,shifts,device):
    import torch
    from scipy.spatial.transform import Rotation
    def tensor(x):
        return torch.as_tensor(x,device=device,dtype=torch.float32)
    pts=tensor(edges)
    rows=[]
    for v,xy in observations:
        c=v["camera"]
        rot=Rotation.from_euler("YXZ",[-c["yaw"],c["pitch"],c["roll"]],degrees=True).as_matrix()
        delta=tensor([center[0]-c["x"],-c["y"],c["z"]-center[1]])
        matrix=tensor(rot)
        vertices=(pts+delta)@matrix
        focal=640/math.tan(math.radians(c["fov"])/2)
        u,t=tensor(xy)
        batches=[]
        for group in shifts.split(5):
            moved=vertices[None]+group[:,None,None,None]*matrix[1]
            depth=-moved[...,2]
            px=640+focal*moved[...,0]/depth.clamp_min(.1)
            py=360-focal*moved[...,1]/depth.clamp_min(.1)
            x1,x2=px.unbind(2)
            y1,y2=py.unbind(2)
            span=x2-x1
            r=(u-x1[...,None])/torch.where(span.abs()<1e-5,1e-5,span)[...,None]
            visible=(r>=0)&(r<=1)&(depth.amin(2)[...,None]>.1)
            line=y1[...,None]+r*(y2-y1)[...,None]
            top=line.masked_fill(~visible,720.).amin(1).clamp(0,720)
            residual=(top-t).abs()
            batches.append(.75*residual.median(1).values+.25*residual.clamp_max(120).mean(1))
        rows.append(torch.cat(batches))
    return torch.stack(rows)


def refine(model,group,profiles):
    import torch
    from .wall_runs import geometry
    if not model["train"] or model["heightSource"]=="OSM":
        return
    observations=[]
    for v in sorted(group,key=lambda v:-v["pixels"]*v["incidence"]):
        p=profiles.get((v["idx"],v["osm"],v["face"]))
        if not p or v["incidence"]<.4 or v["pixels"]<12000:
            continue
        xy=landmarks(v,p)
        if xy is not None and not any(math.dist([q["camera"][a] for a in ("x","z")],
            [v["camera"][a] for a in ("x","z")])<2 for q,_ in observations):
            observations.append((v,xy))
        if len(observations)>=10:
            break
    if not observations:
        return
    g=model["grid"]
    levels=g["levels"]
    h=levels*g["pitch"]
    limit=min(5.5,levels*.58)
    device="cuda" if torch.cuda.is_available() else "cpu"
    shifts=torch.linspace(-limit,limit,33,device=device)
    valid=((h+shifts)/levels>=2.4)&((h+shifts)/levels<=4.4)
    proposals=[]
    for roof,relief in [(1.,1.),(.5,.55),(0.,1.),(1.,.15),(0.,0.)]:
        faces=[dict(f,roofScale=roof,program=[dict(c,plane=c["plane"]*relief)
            for c in f.get("program",[])]) for f in model["faces"]]
        boxes=geometry(dict(model,faces=faces),1)
        err=errors(roof_edges(boxes,h),model["center"],observations,shifts,device)
        if not proposals:
            original=err[:,16]
        losses=(err-original[:,None]).clamp_min(0)
        penalty=losses.mean(0)+losses.max(0).values
        cost=err.mean(0)+.24*penalty+shifts.abs()*(1.4 if len(observations)>1 else 2.8)+(1-relief)*1.3
        idx=int(cost.masked_fill(~valid,1e6).argmin())
        proposals.append((float(cost[idx]),faces,float(shifts[idx]),float(err[:,idx].mean()),roof,relief))
    _,faces,shift,score,roof,relief=min(proposals,key=lambda x:x[0])
    model["faces"]=faces
    g["pitch"]=round((h+shift)/levels,3)
    model["skyline"]=dict(views=[v["idx"] for v,_ in observations],before=float(original.mean()),
        after=score,shift=shift,roofScale=roof,reliefScale=relief)
