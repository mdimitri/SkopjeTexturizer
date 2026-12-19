"""Fit learned rules to the original wall mask. Never mutate the input discovery."""

import cv2
import numpy as np
import torch
import torch.nn.functional as F

from . import cross
from .refit_cpu import intensity, primitives, build_batch


def colors(photo,valid):
    values=photo[valid>0]
    def paint(p):
        return "#%02x%02x%02x"%tuple(np.percentile(values,p,axis=0)[::-1].astype(int))
    return paint(78),paint(22)


class Judge:
    def __init__(self,geometry,photo,mask,device):
        self.device=device
        w,h=geometry["wall"]["width"],geometry["wall"]["height"]
        scale=min(18,448/max(w,h))
        self.w,self.h=max(8,round(w*scale)),max(8,round(h*scale))
        self.sx,self.sy=self.w/w,self.h/h
        size=(self.w,self.h)
        image=cv2.resize(photo,size,interpolation=cv2.INTER_AREA).mean(2)
        valid=cv2.resize(mask,size,interpolation=cv2.INTER_AREA)>245
        valid=cv2.erode(valid.astype(np.uint8),np.ones((3,3),np.uint8))>0
        y,x=np.indices(valid.shape)
        hold=(x//8+3*(y//8))%5==0
        self.usable=bool((valid&hold).sum()>=60 and (valid&~hold).sum()>=200)
        self.target=torch.as_tensor(image.copy(),device=device,dtype=torch.float32)
        self.masks=torch.tensor(np.stack((valid&~hold,valid&hold,valid)),dtype=torch.float32,device=device)
        self.masks/=self.masks.sum((1,2),keepdim=True).clamp_min(1)

    def raster(self,plans):
        """Bounded GPU draw list. Last primitive wins, independent of thread order."""
        w,h=self.w,self.h
        rects=[]
        for i,(boxes,_,_,wall,*_) in enumerate(plans):
            rects.append([0,0,w/self.sx,h/self.sy,wall,i])
            rects.extend([*b,i] for b in boxes)
        q=np.asarray(rects,dtype=np.float32)
        x0,y0,x1,y1=np.rint(q[:,:4]*[self.sx,self.sy,self.sx,self.sy]).astype(np.int64).T
        x1=np.minimum(w,np.maximum(x0+1,x1))
        y1=np.minimum(h,np.maximum(y0+1,y1))
        x0,y0=x0.clip(0,w),y0.clip(0,h)
        width=(x1-x0).clip(0)
        counts=width*(y1-y0).clip(0)
        offsets=counts.cumsum()-counts
        total=int(counts.sum())
        if total>6000000 and len(plans)>1:
            mid=len(plans)//2
            return torch.cat([self.raster(plans[:mid]),self.raster(plans[mid:])])
        if total>16000000:
            raise ValueError("Excessive overlapping geometry")
        origin=q[:,5].astype(np.int64)*w*h+(h-1-y0)*w+x0
        data=torch.as_tensor(np.stack([counts,offsets,width,origin]),device=self.device)
        ids=torch.repeat_interleave(data[0],output_size=total)
        at=torch.arange(total,device=self.device)-data[1,ids]
        stride=data[2,ids]
        index=data[3,ids]+at%stride-(at//stride)*w
        buf=torch.zeros(len(plans)*w*h,device=self.device,dtype=torch.long)
        buf.scatter_reduce_(0,index,ids,reduce="amax")
        return torch.as_tensor(q[:,4].copy(),device=self.device)[buf.view(-1,h,w)]

    def scores(self,plans):
        batches=[]
        for j in range(0,len(plans),8):
            layers=self.raster(plans[j:j+8])
            # Do not let unsupported pixels supply edges or colour differences.
            residual=(layers-self.target)*(self.masks[2]>0)
            from ..grammar.structural_score import screen
            smooth=F.avg_pool2d(residual,3,1,1)
            loss=.48*residual.abs().clamp_max(80)+.34*smooth.abs().clamp_max(80)
            loss+=.18*(residual-smooth).abs().clamp_max(60)
            loss=.32*loss+.68*screen(layers,self.target,self.masks[2]>0)
            batches.append((loss.flatten(1)@self.masks.flatten(1).T).cpu().tolist())
        return sum(batches,[])


def compatible(raw,plan):
    """Guard against trading away structure for a lower mean colour error."""
    if not plan[1] or plan[2]>raw[2]+max(1,raw[1]*.1):
        return False
    if not raw[1]:
        return True
    if not raw[1]*.9<=plan[1]<=raw[1]*1.2:
        return False
    a,b=np.asarray(raw[4]),np.asarray(plan[4])
    if not .67<=np.prod(b[:,2:4],axis=1).sum()/np.prod(a[:,2:4],axis=1).sum()<=1.5:
        return False
    # Match openings one to one, allowing a local correction of their centres.
    # A missing rail cannot be satisfied by a plain window at the same position.
    from scipy.spatial import cKDTree
    dist,ix=cKDTree(b[:,:2]).query(a[:,:2])
    matched=(dist<=np.maximum(.55,np.minimum(1.05,.42*a[:,3])))&(a[:,4]==b[ix,4])
    rails=a[:,4]>0
    return (len(np.unique(ix[matched]))>=.75*len(a) and
            matched[rails].sum()>=.8*rails.sum() and b[:,4].sum()<=rails.sum()*1.25+1)


@torch.inference_mode()
def fit(target,library,refs,geometry,photo,mask,device,pool):
    base=target["graph"]
    judge=Judge(geometry,photo,mask,device)
    attempted=[0]*5
    def skip(reason):
        return dict(outcome="skipped",reason=reason,attempted=attempted,path=[],checks=0)
    if not judge.usable or not refs:
        return skip("Insufficient independent prototypes or visible pixels")
    tones=colors(photo,mask)
    if base:
        glass=[c for station in base["design"]["stations"] for c in station["colors"] if c]
        tones=(base["design"]["wallColor"],sorted(glass,key=intensity)[len(glass)//2] if glass else tones[1])
    else:
        tones=("#%02x%02x%02x"%tuple(np.median(photo[mask>0],axis=0)[::-1].astype(int)),tones[1])
    raw=primitives(base,geometry) if base else ([],0,0,intensity(tones[0]))
    before=judge.scores([raw])[0]
    score=before
    chosen=base
    path=[]
    trials=[]
    seen={cross.digest(raw[0])}
    for turn in range(3):
        candidates=[]
        donors=[(library.records[r["id"]]["graph"],r) for r in refs
                if (chosen or r["level"]==4) and (turn==0 or r["level"]!=4)]
        batches=[(chosen,donors[i:i+4],geometry,tones) for i in range(0,len(donors),4)]
        for result in (v for batch in pool.map(build_batch,batches) for v in batch):
            if not result:
                continue
            graph,plan,ref=result
            signature=cross.digest(plan[0])
            if signature in seen or not compatible(raw,plan):
                continue
            seen.add(signature)
            attempted[ref["level"]]+=1
            candidates.append(result)
        if not candidates:
            break
        scores=judge.scores([r[1] for r in candidates])
        best=min(range(len(scores)),key=lambda i:scores[i][0])
        for i,(_,_,r) in enumerate(candidates):
            trials.append(dict(level=r["level"],idx=r["idx"],round=turn+1,train=round(scores[i][0],4)))
        # Select on fit pixels, then veto on the reserved spatial blocks.
        check=scores[best]
        if score[0]-check[0]<.025 or score[1]-check[1]<.01 or score[2]-check[2]<.025:
            break
        chosen,_,winner=candidates[best]
        path.append(dict(winner,loss=round(check[2],4)))
        score=check
    outcome="improved" if path else "retained"
    if not base:
        outcome="provisional" if path and before[2]-score[2]>.5 else "unsupported"
        if outcome=="unsupported":
            chosen=None
            score=before
            path=[]
    result=dict(outcome=outcome,attempted=attempted,path=path,checks=len(trials),trials=trials,
                before=round(before[2],4),after=round(score[2],4),
                validation=[round(before[1],4),round(score[1],4)],baseline="discovery" if base else "plain wall")
    if path:
        result["graph"]=chosen
        if not base:
            result["plainColor"]=tones[0]
    return result
