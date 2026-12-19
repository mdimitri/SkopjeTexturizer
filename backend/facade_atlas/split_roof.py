"""Independent, asymmetric roof runs separated by a step or a ridge."""
import math
from collections import defaultdict
import numpy as np


def detect(sky,width):
    # Work in the rectified plane so a receding horizontal eave is not a slope.
    y=np.asarray(sky,float)
    x=(np.arange(len(y))+.5)/len(y)
    x,y=x[np.isfinite(y)],y[np.isfinite(y)]
    if len(x)<11 or np.ptp(x)<.61 or width<6:
        return
    def line(a,b):
        if len(a)<5 or np.ptp(a)<.16:
            return
        slope,base=np.polyfit(a,b,1)
        good=abs(slope*a+base-b)<.35
        if good.sum()<5 or good.mean()<.68 or np.ptp(a[good])<.16:
            return
        slope,base=np.polyfit(a[good],b[good],1)
        if not .11<abs(slope)/width<.76:
            return
        return float(slope),float(base),float(np.minimum(.8,abs(slope*a+base-b)).mean())
    best=None
    for j in range(5,len(x)-4):
        mid=(x[j-1]+x[j])/2
        if not .23<mid<.77 or x[j]-x[j-1]>.19:
            continue
        left,right=line(x[:j],y[:j]),line(x[j:],y[j:])
        if not left or not right or left[0]*right[0]>=0:
            continue
        err=(left[2]*j+right[2]*(len(x)-j))/len(x)
        if err>.235 or (best and err>=best["error"]):
            continue
        ends=[left[1],left[1]+left[0]*mid,right[1]+right[0]*mid,right[0]+right[1]]
        if max(ends)-min(ends)>7 or min(abs(ends[1]-ends[0]),abs(ends[3]-ends[2]))<.75:
            continue
        best=dict(split=float(mid),ends=ends,error=float(err))
    return best


def find(group,profiles):
    proposals=defaultdict(list)
    for v in group:
        p=profiles.get((v["idx"],v["osm"],v["face"]))
        if not p or v["incidence"]<.4:
            continue
        proposal=detect(v["height"]-np.asarray(p["sky"],float),v["width"])
        if proposal:
            proposals[v["face"]].append((v,proposal))
    candidates=[]
    for face,observed in proposals.items():
        independent=[]
        for v,r in sorted(observed,key=lambda pair:-pair[0]["pixels"]*pair[0]["incidence"]):
            if all(math.dist([q["camera"][a] for a in ("x","z")],[v["camera"][a] for a in ("x","z")])>=2
                   for q,_ in independent):
                independent.append((v,r))
        for _,pivot in independent:
            def agrees(r):
                d=np.subtract(r["ends"],pivot["ends"])
                return abs(r["split"]-pivot["split"])<.16 and np.ptp(d)<2.45
            peers=[(v,r) for v,r in independent if agrees(r)]
            if len(peers)<2 and (pivot["error"]>.095 or peers[0][0]["pixels"]<60000):
                continue
            ends=np.median([r["ends"] for v,r in peers],axis=0)
            candidates.append(dict(face=face,ends=ends.tolist(),split=float(np.median([r["split"] for v,r in peers])),
                views=[v["idx"] for v,r in peers],error=float(np.mean([r["error"] for v,r in peers]))))
    return max(candidates,key=lambda r:(len(r["views"]),-r["error"]),default=None)


def build(model,boxes,lod):
    cap=model.get("splitRoof")
    if not cap:
        return boxes
    i=cap["face"]
    ring=np.asarray(model["ring"])-model["center"]
    a=ring[i]
    width=model["widths"][i]
    u=(ring[(i+1)%len(ring)]-a)/width
    normal=np.array([u[1],-u[0]])
    yaw=math.atan2(u[1],u[0])
    h=model["grid"]["pitch"]*model["grid"]["levels"]
    reach=min(12.,width*.68,model["widths"][i-1]*.82,model["widths"][(i+1)%len(ring)]*.82)
    reach=cap.get("reach",reach)
    # Split long core boxes at the wing joint so a lower eave is local to this end.
    drop=cap.get("drop",0.)
    if drop>0:
        body=[]
        for box in boxes:
            b=list(box)
            pos=np.array([b[0],-b[2]])-a
            x,back=pos@u,-pos@normal
            axis=np.array([math.cos(b[10]),math.sin(b[10])])
            axes=np.array([axis,[axis[1],-axis[0]]])
            spans=np.array([b[3],b[5]])
            radius=abs(axes@normal)@spans*.5
            if x<-.5 or x>width+.5 or back-radius>=reach:
                body.append(b)
                continue
            if back+radius>reach and b[7]=="structure" and b[8]==-1:
                dim=int(np.argmax(abs(axes@normal)))
                if abs(axes[dim]@normal)>.995:
                    far=b.copy()
                    cut=reach-(back-radius)
                    far[3+2*dim]-=cut
                    far[0]-=normal[0]*cut*.5
                    far[2]+=normal[1]*cut*.5
                    if far[3+2*dim]>.001:
                        body.append(far)
                    b[3+2*dim]=cut
                    b[0]+=normal[0]*(radius-cut*.5)
                    b[2]-=normal[1]*(radius-cut*.5)
                else:
                    body.append(b)
                    continue
            elif back>reach:
                body.append(b)
                continue
            if b[7]=="roof" and b[8]==i:
                continue
            b[1]*=(h-drop)/h
            b[4]*=(h-drop)/h
            body.append(b)
        boxes=body
        h-=drop
    def put(x,y,z,w,t,d,c,tag,angle=0.):
        pos=a+u*x+normal*z
        boxes.append([float(pos[0]),float(y),float(-pos[1]),float(w),float(t),float(d),c,tag,i,float(angle),yaw])
    ends=np.array(cap["ends"])
    ends-=min(ends)
    mid=width*cap["split"]
    # Each skin runs across many bays. Do not let a wall partition reset the slope.
    for left,right,y0,y1 in [(0,mid,*ends[:2]),(mid,width,*ends[2:])]:
        w=right-left
        slope=(y1-y0)/w
        angle=math.atan(slope)
        x=(left+right)*.5
        base=h+(y0+y1)/2
        over=min(.62,w*.085)
        count=max(5,math.ceil(w/(.45 if lod else .16)))
        parts=model["faces"][i].get("program",[])
        bounds=np.cumsum([c["fraction"] for c in parts])
        for j in range(count):
            dx=w*((j+.5)/count-.5)
            rise=base+dx*slope-h
            cell=parts[min(len(parts)-1,int(np.searchsorted(bounds,(x+dx)/width)))] if parts else {}
            color=cell.get("upper",cell.get("paint",cell.get("color","#b8b2a7")))
            put(x+dx,h+rise/2,-reach/2+.1,w/count+.002,rise+.12,reach+.2,color,"structure")
        put(x,base+.14,-reach/2+.32,(w+over)/math.cos(angle),.25,reach+1.1,"#e3dbca","roof",angle)
        put(x,base+.31,-reach/2+.32,(w+over+.11)/math.cos(angle),.10,reach+1.2,"#585650","roof",angle)
    return boxes


def calibrate(model,group,profiles):
    """Compare adaptive, unchanged and split silhouettes before adjusting pitch."""
    from .roof_projection import landmarks,roof_edges,errors
    from .wall_runs import geometry
    import torch
    if not model.get("skyline") or model.get("manual"):
        return
    cap=find(group,profiles)
    observations=[]
    for v in sorted(group,key=lambda v:-v["pixels"]*v["incidence"]):
        p=profiles.get((v["idx"],v["osm"],v["face"]))
        if not p or v["pixels"]<12000 or v["incidence"]<.4:
            continue
        xy=landmarks(v,p)
        if xy is not None and not any(math.dist([q["camera"][a] for a in ("x","z")],
            [v["camera"][a] for a in ("x","z")])<1.5 for q,_ in observations):
            observations.append((v,xy))
        if len(observations)>=12:
            break
    if not observations or (len(observations)==1 and not cap):
        return
    device="cuda" if torch.cuda.is_available() else "cpu"
    pitch=model["grid"]["pitch"]
    n=model["grid"]["levels"]
    h=pitch*n
    revert=-model["skyline"]["shift"]
    shifts=torch.tensor(np.unique(np.r_[0.,revert,np.arange(-3.6,3.61,.12)]),device=device,dtype=torch.float32)
    weights=torch.tensor([v["incidence"]*math.sqrt(v["pixels"])*min(1.,xy.shape[1]/14) for v,xy in observations],device=device)
    weights/=weights.sum()
    def compare(proposal):
        boxes=geometry(proposal,1)
        return errors(roof_edges(boxes,h-proposal.get("splitRoof",{}).get("drop",0)),model["center"],observations,shifts,device)
    base=compare(model)
    raw=base[:,int(torch.argmin(abs(shifts-revert)))]
    current=base[:,int(torch.argmin(abs(shifts)))]
    best=None
    # Choose the local base elevation independently of the global storey grid.
    if cap:
        mask=torch.tensor([v["face"]==cap["face"] for v,xy in observations],device=device)
        if mask.any():
            candidates=[]
            for drop in np.linspace(0,min(h*.24,6.),9):
                candidate=dict(cap,drop=float(drop))
                test=errors(roof_edges(geometry(dict(model,splitRoof=candidate),1),h-drop),
                    model["center"],observations,torch.zeros(1,device=device),device)[:,0]
                candidates.append((float(test[mask].mean()+.25*test.mean()),candidate))
            cap=min(candidates,key=lambda x:x[0])[1]
        else:
            cap=None
    for option in ([None,cap] if cap else [None]):
        e=base if option is None else compare(dict(model,splitRoof=option))
        loss=(e*weights[:,None]).sum(0)
        # Compare with both original and adjusted pitch. An isolated strong view
        # can expose a large miss concealed by the average of many oblique views.
        worse=(e-torch.minimum(raw,current)[:,None]).clamp_min(0)
        loss+=.35*(worse*weights[:,None]).sum(0)+.16*worse.amax(0)
        loss+=shifts.abs()*(.65 if len(observations)>1 else 2.5)
        if option:
            mask=torch.tensor([v["face"]==option["face"] for v,xy in observations],device=device)
            if not mask.any():
                continue
            loss+=.7*(e[mask].mean(0)-current[mask].mean())
        valid=((h+shifts)/n>=2.4)&((h+shifts)/n<=4.4)
        ix=int(loss.masked_fill(~valid,1e6).argmin())
        proposal=float(loss[ix]),float(shifts[ix]),option
        if best is None or proposal[0]<best[0]:
            best=proposal
    if not best[2] and len(observations)>1:
        # A cropped photograph with many wall pixels can offer almost no usable
        # roof. Rank each station by horizontal skyline support for a second
        # decision on restoring the original measured grid.
        broad=[]
        def quality(item):
            v,xy=item
            return math.sqrt(v["pixels"]*v["incidence"])*min(1.,xy.shape[1]/36)*min(1.,np.ptp(xy[0])/250)
        for v in group:
            p=profiles.get((v["idx"],v["osm"],v["face"]))
            if not p or v["pixels"]<12000 or v["incidence"]<.4:
                continue
            xy=landmarks(v,p)
            if xy is not None:
                broad.append((v,xy))
        independent=[]
        for v,xy in sorted(broad,key=quality,reverse=True):
            if all(math.dist([q["camera"][a] for a in ("x","z")],[v["camera"][a] for a in ("x","z")])>=2
                   for q,_ in independent):
                independent.append((v,xy))
        ranking=torch.tensor(list(map(quality,independent)),device=device)
        ranking=ranking/ranking.sum().clamp_min(.01)
        checks=errors(roof_edges(geometry(model,1),h),model["center"],independent,
            torch.tensor([0.,best[1],revert],device=device),device)
        scores=(checks*ranking[:,None]).sum(0)
        if scores[2]+1.0<scores[:2].min() and (checks[:,2]+1<checks[:,0]).sum()>=2:
            best=(float(scores[2]),revert,None)
        elif scores[1]>scores[0]+.5:
            best=(float(scores[0]),0.,None)
    if best[2]:
        model["splitRoof"]=best[2]
    model["grid"]["pitch"]=round(pitch+best[1]/n,3)
    model["roofReview"]=dict(shift=best[1],views=len(observations),paired=bool(best[2]))

