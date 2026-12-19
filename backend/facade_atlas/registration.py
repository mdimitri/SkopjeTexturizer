"""Camera-space search over independent stack geometry, with a renderer veto."""
from collections import defaultdict
from copy import deepcopy
import numpy as np
from . import rules, camera_check
from .facade_regions import labels


def proposals():
    """Progressively test rigid motion, extent, slab depth and joint changes."""
    from scipy.stats import qmc
    samples=qmc.Halton(5,scramble=False).random(100)[1:]*2-1
    moves=[[0.]*5]
    for scale in (1.,.55,.28,.14):
        for j in range(5):
            for sign in (-1,1):
                move=[0.]*5
                move[j]=scale*sign
                moves.append(move)
    for i,x in enumerate(samples[:60]):
        moves.append((x*(1-i/85)).tolist())
    return np.array(moves,np.float32)


def project(geometry):
    wall=geometry["wall"]
    cam=geometry["camera"]
    outline=np.array(geometry["footprint"])
    i=wall["face"]
    a=outline[i]
    unit=(outline[(i+1)%len(outline)]-a)/wall["width"]
    delta=np.array([cam["x"],cam["z"]])-a
    return float(unit@delta),cam["y"],float(abs(unit[0]*delta[1]-unit[1]*delta[0]))


def solve(graph,geometry,image,mask,device):
    """Sample both jambs, head and sill, including projected balcony front.

    Each opening gets one vote regardless of its area. Invalid rays cannot
    create an edge. Require enough independent valid samples to change a bay.
    """
    import torch
    import torch.nn.functional as F
    eye,alt,dist=project(geometry)
    if dist<3:return []
    wall=geometry["wall"]
    H,W=wall["height"],wall["width"]
    h,w=mask.shape
    valid=mask>0
    if min(h/H,w/W)<5:return []
    groups=defaultdict(list)
    for p in rules.synthesize(graph,geometry)["parts"]:
        if p.get("assembly"):groups[p["bay"]].append(p)
    parts=[p for group in groups.values() for p in group]
    if not parts:return []
    def tensor(x):return torch.as_tensor(x,device=device,dtype=torch.float32)
    gray=tensor(image).mean(2)[None,None]
    ok=tensor(valid)[None,None]
    # Suppress the artificial silhouette at ownership and occlusion edges.
    support=-F.max_pool2d(-ok,5,1,2)
    dx=F.pad((gray[:,:,:,2:]-gray[:,:,:,:-2]).abs(),(1,1))
    dy=F.pad((gray[:,:,2:]-gray[:,:,:-2]).abs(),(0,0,1,1))
    edges=torch.cat((dx,dy),1).clamp(max=57)*support/57
    edges=.6*edges+.4*F.max_pool2d(edges,3,1,1)
    sem=labels(wall,valid) if wall.get("evidence",{}).get("regions") else np.zeros_like(mask)
    field=torch.cat((edges,support,tensor(np.isin(sem,(3,7,8)))[None,None]*support),1)
    moves=tensor(proposals())[:,:,None]
    u,v,dw,dh,dz=moves.unbind(1)
    def column(k):return tensor([p[k] for p in parts])
    x,y,width,height,plane,rail,depth=map(column,("x","y","w","h","plane","rail","d"))
    left=x+.5*width+.32*u-width*(1+.22*dw)/2
    bottom=y+.5*height+.32*v-height*(1+.21*dh)/2
    right=left+width*(1+.22*dw)
    top=bottom+height*(1+.21*dh)
    z=plane+rail*(depth+.36*dz)
    factor=dist/(dist-z).clamp_min(.1)
    limit=(left>=0)&(bottom>=0)&(right<=W)&(top<=H)&(z<dist-.5)
    limit&=(rail==0)|((depth+.36*dz>=.15)&(depth+.36*dz<=3.5))
    limit&=(right-left>=.25)&(right-left<=25)&(top-bottom>=.25)&(top-bottom<=10)
    l,r=[(eye+(q-eye)*factor)/W*2-1 for q in (left,right)]
    t,b=[1-(alt+(q-alt)*factor)/H*2 for q in (top,bottom)]
    f=torch.linspace(.09,.91,12,device=device)
    xs=l[...,None]+(r-l)[...,None]*f
    ys=t[...,None]+(b-t)[...,None]*f
    def read(x,y):
        grid=torch.stack(torch.broadcast_tensors(x,y),-1)
        return F.grid_sample(field,grid.reshape(1,-1,12,2),align_corners=False)[0].reshape(4,len(moves),-1,12)
    def line(x,y,axis):
        values=read(x,y)
        return values[axis].mean(-1),values[2].mean(-1)
    a,va=line(l[...,None],ys,0)
    c,vc=line(r[...,None],ys,0)
    d,vd=line(xs,t[...,None],1)
    e,ve=line(xs,b[...,None],1)
    center=read(xs,ys)
    interior=center[3].mean(-1)
    outside=(read(xs,(t-.13*(b-t))[...,None])[3]+read(xs,(b+.13*(b-t))[...,None])[3]).mean(-1)*.5
    support=(va+vc+vd+ve)/4
    score=(a+c)*.19+d*.18+e*.24+.2*torch.minimum(a,c)+.12*(interior-outside)
    score+=rail*.15*e
    score-=.025*(u.abs()+v.abs()+dw.abs()+dh.abs()+rail*dz.abs())
    observed=support[0]>.64
    score=torch.where((support>=support[0]-.08)&limit,score,-1.)
    scores=(score-score[0]).cpu().numpy()
    seen=observed.cpu().numpy()
    # Do not let an invalid starting pose make every alternative look good.
    seen&=(score[0].cpu().numpy()>=0)
    scores[:,~limit.all(dim=0).cpu().numpy() & ~seen]=0
    moves=proposals()
    events=defaultdict(list)
    j=0
    for bay,group in groups.items():
        subset=slice(j,j+len(group))
        j+=len(group)
        use=seen[subset]
        if not use.any() or use.mean()<.4:continue
        costs=scores[:,subset][:,use]
        gain=costs.mean(1)
        gain[(costs<-.065).mean(1)>.25]=0
        best=.023 if use.sum()>1 else .055
        for k in range(1,len(gain)):
            if gain[k]>best+.004:
                events[k].append((bay,moves[k].tolist(),float(gain[k])))
                best=gain[k]
    return sorted(events.items())


def assemble(graph,geometry,changes):
    g=deepcopy(graph)
    design=g["design"]
    seq=design["sequence"]
    for bay,(move,gain) in changes.items():
        u,v,dw,dh,dz=move
        i=int(bay)
        aid,rid=rules.token(seq,i).split("/")
        station=design["stations"][i]
        station["x"]+=u*.32
        offsets=station.setdefault("offsets",{})
        for j in range(station["start"],station["start"]+station["count"]):
            key=str(j)
            offsets[key]=offsets.get(key,0.)+v*.32
        for key in station.get("heights",{}):station["heights"][key]*=1+.21*dh
        a=deepcopy(g["assemblies"][aid])
        a["width"]*=1+.22*dw
        a["height"]*=1+.21*dh
        if a["guard"]:a["depth"]+=.36*dz
        key="registered"+bay
        g["assemblies"][key]=a
        seq["exceptions"][bay]=key+"/"+rid
    tokens=[rules.token(seq,j) for j in range(len(design["stations"]))]
    design["sequence"]=rules.rhythm(tokens)
    used={s.split("/")[0] for s in tokens}
    g["assemblies"]={k:a for k,a in g["assemblies"].items() if k in used}
    return g


def search(db,key,label,data,image,mask,device,camera,progress):
    graph=data["graph"]
    geo=data["geometry"]
    events=solve(graph,geo,image,mask,device)
    if not events:return []
    base=rules.synthesize(graph,geo)["parts"]
    changes={}
    trials=[]
    for step,items in events:
        for bay,move,gain in items:changes[bay]=(move,gain)
        candidate=assemble(graph,geo,changes)
        try:parts=rules.synthesize(candidate,geo)["parts"]
        except ValueError:continue
        if len(parts)!=len(base):continue
        # Reject new collisions across independent stations.
        if collisions(parts)-collisions(base):continue
        trials.append((step,candidate,parts,len(changes)))
    if not trials:return []
    progress(f"Wall {label} · 100 local geometry trials · replaying {len(trials)} finalists")
    src=db.execute("""select dataset,file,valid from frames f join jobs j on f.job=j.id
        join observations o on o.key=f.result_key where f.result_key=? and o.label=? limit 1""",(key,label)).fetchone()
    costs=camera.compare(src,geo,[base]+[q[2] for q in trials])
    best=costs[0]
    history=[]
    for (step,candidate,_,count),cost in zip(trials,costs[1:]):
        if cost+.012<best:
            best=cost
            history.append((step,candidate,dict(before=costs[0],after=best,step=step,stacks=count)))
    return history


def collisions(parts):
    p=[q for q in parts if q.get("assembly")]
    if not p:return set()
    x,y,w,h=np.array([[q["x"],q["y"],q["w"],q["h"]] for q in p]).T
    def overlap(a,b):return np.minimum.outer(a+b,a+b)-np.maximum.outer(a,a)
    i,j=np.where(np.triu((overlap(x,w)>.065)&(overlap(y,h)>.065),1))
    return set(zip(i,j))
