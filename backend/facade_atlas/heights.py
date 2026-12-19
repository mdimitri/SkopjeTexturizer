"""Single-view eave estimates and one-sided constraints at a cropped roof."""
import cv2
import numpy as np


def visible_minimum(mask, labels, depth, walls, target, *, allow_partial=False):
    """Follow owned wall material continuously to the top border in metres.

    Never use a disconnected strip, a different projected wall or a single
    tall outlier as permission to extend the entire building.
    """
    h,w = mask.shape
    best = None
    for label,(osm,face,height,_,plane) in enumerate(walls,1):
        if osm!=target or face.length<2 or np.count_nonzero(labels==label)<500:
            continue
        # Backproject the top row. Sampling image columns rather than uniform
        # metres retains support on foreshortened and partially visible faces.
        n = 97
        cols = np.linspace(3,w-4,n)
        try:
            q = np.linalg.solve(plane,np.stack((cols,cols*0,np.ones(n))))
        except np.linalg.LinAlgError:
            continue
        xs,down = q[:2]/np.maximum(q[2],1e-8)
        top = height-down
        valid = (q[2]>0)&(q[2]<3.33)&(xs>0)&(xs<face.length)&(top>2)&(top<150)
        if valid.sum()<8:
            continue
        ts = np.linspace(0,1,101)[:,None]
        # Start inside the currently supported height, above the ground clutter.
        anchor = np.minimum(top*.45,height*.65)
        levels = anchor+(top-anchor)*ts
        uv = plane[:,0,None,None]*xs + plane[:,1,None,None]*(height-levels)+plane[:,2,None,None]
        pix = uv[:2]/np.maximum(.3,uv[2])
        x,y = np.rint(pix).astype(np.int64)
        inside = (x>=0)&(x<w)&(y>=0)&(y<h)&(uv[2]>.3)
        x,y = x.clip(0,w-1),y.clip(0,h-1)
        sy,sx = y*labels.shape[0]//h,x*labels.shape[1]//w
        owner = labels[sy,sx]
        blocked = (owner!=label)&(depth[sy,sx]>0)&(depth[sy,sx]<uv[2]-.35)
        hit = (mask[y,x]>0)&inside&~blocked
        anchored = ((owner==label)&hit&(levels<=height+.1)).sum(0)>=4
        # Tolerate small mask holes but reject bridges across sky or occluders.
        gaps = np.cumsum(~hit,axis=0)
        good = valid & anchored & (hit.mean(0)>=.87) & (hit[-6:].sum(0)>=5)
        good &= ((gaps[10:]-gaps[:-10]).max(0)<9) & (blocked.sum(0)<=3)
        # An isolated spire or cable cannot set the bound. Keep only broad runs.
        connected = good.copy()
        connected[1:-1] |= good[:-2]&good[2:]
        groups = np.flatnonzero(np.diff(np.r_[False,connected,False])).reshape(-1,2)
        for a,b in groups:
            if good[a:b].sum()<8 or cols[b-1]-cols[a]<70:
                continue
            # Cover the full supported span, including its more distant end.
            metres = float(np.ceil(top[a:b][good[a:b]].max()*4)/4)
            if best is None or metres>best["metres"]:
                best = dict(metres=metres,face=face.index,votes=int(good[a:b].sum()),sampled=n,
                            span=[int(cols[a]),int(cols[b-1])],kind="minimum",boundary="crop",
                            agreement=round(float(hit[:,a:b].mean()),3))
        if allow_partial and (not best or best["boundary"]=="partial"):
            # A tree, sign or ragged segmentation may obscure the eave.
            # Count only the first connected run above the anchored region.
            # Never jump a gap to a detached patch of sky or another building.
            stops = ((gaps[5:]-gaps[:-5])>=4) | blocked[5:]
            ends = np.where(stops.any(0),np.maximum(0,stops.argmax(0)),100)
            reach = levels[ends,np.arange(n)]
            supported = valid & anchored & (ends>=20) & (reach>=height+1.5)
            groups = np.flatnonzero(np.diff(np.r_[False,supported,False])).reshape(-1,2)
            for a,b in groups:
                if b-a<15 or cols[b-1]-cols[a]<110:
                    continue
                metres = float(np.floor(np.quantile(reach[a:b],.25)*4)/4)
                if best is None or metres>best["metres"]:
                    best = dict(metres=metres,face=face.index,votes=int(b-a),sampled=n,
                                span=[int(cols[a]),int(cols[b-1])],kind="minimum",boundary="partial")
    return best


def resolve_height(mask,labels,depth,walls,target,prior,tagged):
    roof = estimate(mask,labels,walls,target,depth)
    if roof["accepted"]:
        delta = abs(roof["metres"]-prior)
        if delta<.6:
            roof.update(accepted=False,reason="Within 0.6 m of original height")
        elif tagged and (roof["votes"]<16 or delta>prior*.35):
            roof.update(accepted=False,reason="Large disagreement with tagged height")
    roof["kind"] = "roof" if roof.get("accepted") else "prior"
    lower = visible_minimum(mask,labels,depth,walls,target,
                            allow_partial=roof["reason"]=="No consistent visible roof edge")
    if lower:
        roof["minimum"] = lower["metres"]
        if lower["metres"] > roof.get("metres",prior) or not roof["accepted"]:
            extend = lower["metres"]>prior
            edge = "Cropped roof" if lower["boundary"]=="crop" else "Obscured roof"
            return dict(**lower,minimum=lower["metres"],accepted=extend,
                        reason=edge+(" · visible minimum" if extend else " · prior covers visible wall"),
                        roof_trial=roof)
    return roof


def estimate(mask, labels, walls, target, depth=None):
    """Sample vertical lines on currently visible walls in physical coordinates.

    Require agreement between separate traces. A dark band between storeys should
    not end a trace. A roof outside the photograph supplies no upper bound.
    """
    h,w = mask.shape
    support = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((9,3),np.uint8))
    trials = np.arange(.5,100.51,.25)
    candidates = []
    for label,(osm,face,height,source,plane) in enumerate(walls,1):
        if osm!=target or face.length<2 or np.count_nonzero(labels==label)<500:
            continue
        xs = np.linspace(.08,.92,25)*face.length
        uv = (plane[:,0,None,None]*xs + plane[:,1,None,None]*(height-trials[:,None])
              + plane[:,2,None,None])
        u,v = np.rint(uv[:2]/np.maximum(.3,uv[2])).astype(int)
        inside = (u>3)&(u<w-4)&(v>5)&(v<h-5)&(uv[2]>.3)
        x,y = np.clip(u,0,w-1),np.clip(v,0,h-1)
        occupied = (support[y,x]>0)&inside
        seen = (labels[np.minimum(y//2,labels.shape[0]-1),np.minimum(x//2,labels.shape[1]-1)]==label)
        if depth is not None:
            front = depth[y*labels.shape[0]//h,x*labels.shape[1]//w]
            occupied &= seen | (front<=0) | (front>=uv[2]-.35)
        # Highest semantic boundary followed by at least 1.5 m of observed clear pixels.
        steps = np.arange(len(trials))[:,None]
        last = np.max(np.where(occupied,steps,0),axis=0)
        col = np.arange(len(xs))
        end = np.minimum(last+6,len(trials)-1)
        votes = ((last>=8)&(last+6<len(trials)) & inside[end,col] &
                 (v[last,col]>12) & (v[last,col]-v[end,col]>=4) &
                 ((occupied & seen).sum(0)>=5) &
                 (occupied[np.maximum(last[:,None]-np.arange(6),0),col[:,None]].sum(1)>=5))
        # A floating patch above the wall cannot define its eave. Trace from
        # the first supported point, allowing normal holes around windows.
        first = np.argmax(occupied & seen,axis=0)
        traced = (steps>=first)&(steps<=last)
        missing = np.cumsum(traced & ~occupied,axis=0)
        votes &= ((missing[10:]-missing[:-10]).max(0)<10)
        if votes.sum()<9:
            continue
        heights = trials[last[votes]]
        median = float(np.median(heights))
        agree = np.abs(heights-median)<=max(.65,.06*median)
        if agree.mean()<.72 or agree.sum()<9 or np.ptp(u[last[votes],col[votes]][agree])<30:
            continue
        metres = round(float(np.median(heights[agree])),2)
        candidates.append(dict(face=face.index,metres=metres,votes=int(agree.sum()),
                               sampled=25,agreement=round(float(agree.mean()),3)))
    if not candidates:
        return {"reason":"No consistent visible roof edge", "accepted":False}
    best = max(candidates,key=lambda c:c["votes"])
    if any(abs(c["metres"]-best["metres"])>max(1.5,.15*best["metres"]) for c in candidates):
        return dict(best,accepted=False,reason="Different walls suggest different heights")
    return dict(best,accepted=True,reason="Consistent roof edge on visible wall")


def align(cam, mask, labels, walls, target, device):
    """Bounded pose search on the dominant visible wall, independent of roof height."""
    import torch
    sizes = np.bincount(labels.ravel(), minlength=len(walls)+1)
    choices = [(sizes[i],i) for i,(name,face,*_) in enumerate(walls,1)
               if name==target and face.length>3 and sizes[i]>=800]
    if not choices:
        return {},dict(reason="Too little visible wall")
    _,label = max(choices)
    _,face,height,_,plane = walls[label-1]
    a,b = np.array(face.p0),np.array(face.p1)
    t = np.linspace(.08,.92,48)
    one = np.ones_like(t)
    h,w = mask.shape
    f = w/2/np.tan(np.deg2rad(cam["fov"]/2))
    def tensor(arr):
        return torch.as_tensor(arr,dtype=torch.float32,device=device)
    # Opposite sides of each projected boundary must show opposite classes.
    points,groups = [],[]
    for k,(u,y,du,dy) in enumerate([(0*t,t*height,1,0),(one*face.length,t*height,-1,0),
                                     (t*face.length,0*t,0,1)]):
        p = plane @ np.array([u,height-y,one])
        x,v = (p[:2]/np.maximum(p[2],.3)).astype(int)
        lh,lw = labels.shape
        ok = (p[2]>1)&(x>16)&(x<w-16)&(v>16)&(v<h-16)
        # Allow a few pixels of rasterisation uncertainty.
        near = cv2.dilate((labels==label).astype(np.uint8),np.ones((5,5),np.uint8))
        ok &= near[np.clip(v//2,0,lh-1),np.clip(x//2,0,lw-1)]>0
        if ok.sum()<12:
            continue
        groups.append(k)
        delta = np.clip(p[2]*7/f,.06,.5)
        for sign in [1,-1]:
            x,z = a[:,None]+(b-a)[:,None]*(u+sign*du*delta)/face.length
            points.append(np.array([x-cam["x"],y+sign*dy*delta-cam["y"],z-cam["z"],ok]))
    if len(groups)<2:
        return {},dict(reason="Need two visible boundaries",edges=groups)
    offsets = np.array(np.meshgrid([-2,-1,0,1,2],[-1,0,1],[-.6,0,.6],[-.6,0,.6])).reshape(4,-1).T
    if 2 not in groups:
        offsets = offsets[offsets[:,1]==0]
    with torch.inference_mode():
        yaw,pitch,dx,dz = tensor(offsets).T[:,:,None,None,None]
        yaw,pitch = torch.deg2rad(yaw+cam["yaw"]),torch.deg2rad(pitch+cam["pitch"])
        x,y,z,ok = tensor(np.array(points).reshape(-1,2,4,len(t))).unbind(2)
        x,z = x-dx,z-dz
        side,front = x*yaw.cos()-z*yaw.sin(),x*yaw.sin()+z*yaw.cos()
        depth = front*pitch.cos()+y*pitch.sin()
        u = (w/2+f*side/depth.clamp_min(.3)).round().long()
        v = (h/2-f*(y*pitch.cos()-front*pitch.sin())/depth.clamp_min(.3)).round().long()
        inside = (u>=0)&(u<w)&(v>=0)&(v<h)&(depth>.3)
        hit = tensor(mask>0)[v.clamp(0,h-1),u.clamp(0,w-1)]
        votes = (hit[:,:,0]-hit[:,:,1])*inside.all(2)*ok[:,0]
        scores = (votes.sum(-1)/ok[:,0].sum(-1)).cpu().numpy()
    raw = scores.mean(1)
    best = int(np.argmax(raw-.035*np.abs(offsets).sum(1)))
    start = int(np.argmin(np.abs(offsets).sum(1)))
    accept = (raw[best]>.35 and raw[best]-raw[start]>.14 and
              (scores[best]>.25).sum()>=2 and np.min(scores[best]-scores[start])>=-.08)
    shift = dict(zip(("yaw","pitch","x","z"),offsets[best].tolist()))
    return (shift if accept else {}),dict(reason="Boundary alignment improved" if accept else "Pose change unsupported",
        edges=groups,face=face.index,before=float(raw[start]),trial=float(raw[best]),trial_offset=shift)
