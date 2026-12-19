"""Bounded joint registration of a surveyed prism and a single photograph."""
import math
import cv2
import numpy as np
from shapely.geometry import Polygon, Point


CAMERA = ("x","z","yaw","pitch","fov")


def _architectural(strip, support, torch):
    """Rectified intensity samples at 5 px/m, from ground up. Missing cells do not vote."""
    def edges(axis):
        diff = strip.diff(dim=axis)
        valid = support.narrow(axis,1,diff.shape[axis]) & support.narrow(axis,0,diff.shape[axis])
        return (diff.sign()*(diff.abs()-10).clamp(0,65))*valid

    def repeat(edge,axis,lo,hi):
        # Linear correlation from the padded power spectrum. A large lag
        # cannot manufacture evidence by wrapping the image at its border.
        n = 2*edge.shape[axis]
        power = torch.fft.rfft(edge,n=n,dim=axis).abs().square().sum(dim=3-axis)
        corr = torch.fft.irfft(power,n=n)
        ratio = (corr[:,lo:hi]/corr[:,:1].clamp_min(1e4)).clamp(0,1)
        score,lag = ratio.max(1)
        return score,(lag+lo)*.2

    vertical,horizontal = edges(2),edges(1)
    floor,pitch = repeat(horizontal,1,12,23)
    bay,spacing = repeat(vertical,2,6,31)
    straight = (vertical.sum(1).abs().sum(1)/vertical.abs().sum((1,2)).clamp_min(1e4))
    # A continuous horizontal break above a supported base suggests shop fascia.
    rows = horizontal.abs().mean(2)
    peak,pos = rows[:,12:28].max(1)
    ground = ((peak-rows.mean(1))/25).clamp(0,1)*(support[:,:12].float().mean((1,2))>.2)
    enough = (support.float().mean((1,2))>.12)
    return torch.stack((floor*enough,pitch,bay*enough,spacing,straight*enough,
                        ground*enough,(pos+12)*.2),1)


def _evidence(values):
    floor,pitch,bay,spacing,vertical,ground,plinth = map(float,values)
    return dict(pitch=round(pitch,2) if floor>.16 else None, floor_score=round(floor,3),
                spacing=round(spacing,2) if bay>.16 else None, bay_score=round(bay,3),
                vertical=round(vertical,3),ground=round(plinth,2) if ground>.22 else None,
                ground_score=round(ground,3))


def solve(image,mask,labels,depth,walls,target,points,cam,height,roof,locked,device):
    """Fit visible outlines and architectural repetition. Return reviewable alternatives.

    Relative translation of one wall is ambiguous. Camera shifts, envelope
    changes and local edits compete in one regularised objective. Keep a
    conservative prior if only one independent boundary supports the change.
    """
    import torch
    import torch.nn.functional as F
    prior = np.asarray(points,dtype=np.float64)
    size = len(prior)
    counts = np.bincount(labels.ravel(),minlength=len(walls)+1)
    faces = sorted([(int(counts[i]),f.index,i) for i,(name,f,*_) in enumerate(walls,1)
                    if name==target and counts[i]>=450 and f.length>2],reverse=True)[:4]
    def skip(reason):
        return dict(accepted=False,reason=reason,confidence="limited",trials=0,alternatives=[])
    if not faces or faces[0][0]<1100 or size<3 or size>180:
        return skip("Insufficient supported outline or complex footprint")
    if not Polygon(prior).is_valid or np.min(np.linalg.norm(prior-np.roll(prior,1,0),axis=1))<.25:
        return skip("Short edges require manual review")
    selected = [k for _,k,_ in faces]
    n = len(faces)
    main = selected[0]
    center = prior.mean(0)
    along = prior[(main+1)%size]-prior[main]
    length = np.linalg.norm(along)
    along /= length
    across = np.array([-along[1],along[0]])
    axes = np.stack((along,across))
    local = (prior-center)@axes.T
    sides = np.array([prior[(k+1)%size]-prior[k] for k in selected])
    depth_visible = bool(np.any(abs(sides@across)>.35*np.linalg.norm(sides,axis=1)))
    camera = np.array([cam[k] for k in CAMERA],float)
    H,W = mask.shape
    yy,xx = np.where(labels==faces[0][2])
    inv = np.linalg.inv(walls[faces[0][2]-1][-1])
    coord = inv@np.array([np.median(xx)*2,np.median(yy)*2,1.])
    middle = np.clip(coord[0]/max(coord[2],1e-8),0,length)
    # A 24 m strip centred on the visible part, even for long cropped blocks.
    start = max(0,min(middle-12,length-24))
    metrics = [v for v in range(5) if not locked]+[5,6,7,8]
    if depth_visible:
        metrics.append(9)
    if roof:
        metrics.append(10)
    # east, north, yaw, pitch, horizontal FOV, building translation along/across,
    # rotation, front scale, depth scale, eave, then per-vertex displacements.
    scales = np.array([.6,.6,1.6,1.8,2.,1.6,1.2,2.5,.075,.07,1.]+[1.]*size*2)
    moves = np.eye(len(scales))[metrics]
    # A pair of adjacent corners moves one plane (including an existing
    # projecting wing or setback) without scaling every other face.
    local_moves = []
    for k in selected:
        nxt = (k+1)%size
        normal = prior[nxt]-prior[k]
        normal = np.array([normal[1],-normal[0]])/np.linalg.norm(normal)
        for indices,directions in [([k,nxt],[normal]),([k],[along,across]),([nxt],[along,across])]:
            for vec in directions:
                v = np.zeros_like(scales)
                v[11:].reshape(-1,2)[indices] = vec
                local_moves.append(v)
        # Also test a rigid translation of a three-sided projection. This
        # preserves its front and both returns while adjusting the two joins.
        if size>=6 and np.linalg.norm(sides[selected.index(k)])<.65*np.ptp(local[:,0]):
            wing = np.zeros_like(scales)
            wing[11:].reshape(-1,2)[[(k-1)%size,k,nxt,(nxt+1)%size]] = normal
            local_moves.append(wing)
    moves = np.vstack((moves,local_moves))
    base = np.zeros((1,len(scales)))
    def build(params):
        scaled = params*scales
        r = np.radians(scaled[:,7])
        co,si = np.cos(r),np.sin(r)
        rot = np.stack((co,si,-si,co),1).reshape(-1,2,2)
        pol = ((1+scaled[:,None,8:10])*local)@axes@rot+center
        pol += (scaled[:,5:7]@axes)[:,None,:]+scaled[:,11:].reshape(-1,size,2)
        return pol,camera+scaled[:,:5],np.clip(height+scaled[:,10],2,300)

    tensor = lambda a:torch.as_tensor(a,dtype=torch.float32,device=device)
    owner = np.isin(labels,[i for i,(name,*_) in enumerate(walls,1) if name==target])
    other = np.where(owner|~np.isfinite(depth)|(depth<=0),1e4,depth)
    gray = cv2.cvtColor(image,cv2.COLOR_BGR2GRAY)
    channels = tensor(np.stack((mask/255.,gray,cv2.resize(other,(W,H),interpolation=cv2.INTER_NEAREST))))[None]
    t = torch.linspace(.025,.975,40,device=device)
    outline = torch.stack((torch.stack((t*0,t),1),torch.stack((t*0+1,t),1),
                           torch.stack((t,t*0),1),torch.stack((t,t*0+1),1)))
    # For shared corners use image gradient, not a false expectation of sky.
    shared = tensor([[(k-1)%size in selected,(k+1)%size in selected,False,False] for k in selected]).bool()
    u = torch.arange(120,device=device)*.2+start
    v = torch.arange(144,device=device)*.2+.1
    step = tensor([2/W,2/H])
    def score(params):
        pol,cameras,heights = build(params)
        b = len(params)
        c = tensor(cameras)
        high = tensor(heights)
        p = tensor(pol-cameras[:,None,:2])
        a = p[:,selected]
        delta = p[:,[(k+1)%size for k in selected]]-a
        yaw,pitch,fov = torch.deg2rad(c[:,2:]).T
        sy,cy,sp,cp = yaw.sin(),yaw.cos(),pitch.sin(),pitch.cos()
        f = W/2/(fov*.5).tan()
        proj = torch.stack((cy*f,sy*sp*f,sy*cp,-sy*f,cy*sp*f,cy*cp,f*0,-cp*f,sp),1).reshape(b,3,3)
        axis = torch.zeros((b,n,3,3),device=device)
        axis[:,:,0,:2] = delta
        axis[:,:,1,2] = high[:,None]
        axis[:,:,2,:2] = a
        axis[:,:,2,2] = -cam["y"]
        plane = axis@proj[:,None]
        def sample(xyz):
            d = xyz[...,2]
            loc = xyz[...,:2]/d.clamp_min(.3)[...,None]*step
            return loc,d
        def read(loc):
            pixel = F.grid_sample(channels,loc.reshape(1,b,-1,2)+step*.5,
                                  align_corners=False,mode="bilinear")
            return pixel.reshape(3,*loc.shape[:-1])
        xyz = outline[None,None,:,:,0:1]*plane[:,:,None,None,0]+outline[None,None,:,:,1:]*plane[:,:,None,None,1]+plane[:,:,None,None,2]
        loc,d = sample(xyz)
        center_uv,_ = sample(plane[:,:,2]+.5*(plane[:,:,0]+plane[:,:,1]))
        tangent = (loc[:,:,:,1:]-loc[:,:,:,:-1])/step
        tangent = torch.cat((tangent,tangent[:,:,:,-1:]),3)
        normal = F.normalize(torch.stack((-tangent[...,1],tangent[...,0]),-1),dim=-1)
        normal *= (((center_uv[:,:,None,None]-loc)/step*normal).sum(-1,keepdim=True)).sign()
        offset = normal*step*7
        inward,outer = read(loc+offset),read(loc-offset)
        near,far = read(loc+offset*.32),read(loc-offset*.32)
        usable = ((loc.abs()+offset.abs()<.995).all(-1)&(d>.3)&(inward[2]>d-.5))
        if not roof:
            usable[:,:,3]=False
        gradient = ((near[1]-far[1]).abs()/65).clamp(0,1)
        boundary = .47*(inward[0]-outer[0])+.25*(near[0]-far[0])+.28*gradient
        boundary = torch.where(shared[None,:,:,None],gradient*.4, boundary)
        # Retain independent sets of edge samples for acceptance checks.
        valid = usable.reshape(b,n,4,20,2)
        count = valid.sum(3)
        edge = ((boundary*usable).reshape(b,n,4,20,2).sum(3)/count.clamp_min(7))
        edge = torch.where(count>=4,edge,0)
        weights = tensor([math.sqrt(f[0]/faces[0][0]) for f in faces])[None,:,None,None]
        quality = (edge*weights).sum((1,2))/weights.sum()
        span = delta[:,0].norm(dim=-1).clamp_min(.1)
        xx = u[None,:]/span[:,None]
        yy = v[None,:]/high[:,None]
        q = (xx[:,None,:,None]*plane[:,None,None,0,0]+yy[:,:,None,None]*plane[:,None,None,0,1]+plane[:,None,None,0,2])
        uv,z = sample(q)
        wall_mask,intensity,obstacle = read(uv)
        supported = (wall_mask>.9)&(obstacle>z-.5)&(z>.3)&(xx[:,None,:]<=1)&(yy[:,:,None]<=1)
        features = _architectural(intensity,supported,torch)
        architecture = features[:,[0,2,4,5]]@tensor([.50,.24,.25,.13])
        support = supported.float().mean((1,2))
        penalty = tensor((params[:,:11]**2).sum(1)*.025+(params[:,11:]**2).sum(1)*.048)
        final = quality.mean(1)+architecture+.48*support-penalty
        supported_edges = ((edge.min(-1).values>.22)&~shared[None]).sum((1,2))
        return torch.cat((final[:,None],quality,features,supported_edges[:,None],support[:,None],
                          edge.mean(-1).flatten(1)),1).cpu().numpy()

    with torch.inference_mode():
        pool = base
        history = {}
        for step_size in (1.5,.75,.35):
            deltas = np.vstack((base,moves*step_size,-moves*step_size))
            samples = (pool[:,None]+deltas).reshape(-1,len(scales))
            if step_size==1.5:
                # Large silhouette errors can lie entirely outside a narrow
                # edge stencil. Seed both visible ends over several metres.
                seeds = np.zeros((51 if locked else 255,len(scales)))
                sweep = np.arange(-8,9)*.25
                seeds[:,8] = np.tile(sweep,len(seeds)//17)
                seeds[:,5] = np.tile(np.repeat([-1.5,0,1.5],17),len(seeds)//51)
                if not locked:
                    seeds[:,3] = np.repeat([-1.5,-.75,0,.75,1.5],51)
                samples = np.vstack((samples,seeds))
            samples = np.unique(samples[(abs(samples)<=2.01).all(1)].round(5),axis=0)
            samples = np.array([s for s in samples if tuple(s) not in history])
            for pos in range(0,len(samples),96):
                group = samples[pos:pos+96]
                history.update(zip(map(tuple,group),score(group)))
            ranked = sorted(history,key=lambda k:-history[k][0])
            pool = np.array([tuple(base[0]),*ranked[:5]])
    original = history[tuple(base[0])]
    alternatives = []
    baseline = Polygon(prior)
    for key in ranked:
        if not any(key) or history[key][0]<original[0]+.015:
            continue
        param = np.array(key)
        pol,candidates,levels = build(param[None])
        points = pol[0]
        c = candidates[0]
        # Reject invalid rings, camera crossings and implausible area changes.
        shape = Polygon(points)
        if (not 20<c[4]<155 or abs(c[3])>=85 or not shape.is_valid or not shape.exterior.is_ccw or not .72<shape.area/baseline.area<1.34
            or shape.distance(Point(*c[:2]))<.6 or np.linalg.norm(points-prior,axis=1).max()>6
            or np.linalg.norm(points-np.roll(points,1,0),axis=1).min()<.25):
            continue
        if any(np.linalg.norm(points-old["footprint"],axis=1).max()<.25 and
               abs(levels[0]-old["height"])<.3 and
               np.max(abs(c-np.array([old["camera"][k] for k in CAMERA])))<.35 for old in alternatives):
            continue
        values = history[key]
        gain = values[1:3]-original[1:3]
        strong = (gain.min()>.10 and values[10]>=2 and values[11]>=max(.10,original[11]-.05)
                  and (values[12:]-original[12:]).min()>-.27)
        alternatives.append(dict(camera=dict(zip(CAMERA,c.tolist())),footprint=points.tolist(),
            height=round(float(levels[0]),2),score=round(float(values[0]),3),
            edges=int(values[10]),evidence=_evidence(values[3:10]),supported=bool(strong),
            changes=[name for name,flag in zip(["camera","shift","rotation","width","depth","height","corners"],
                     [any(param[:5]),any(param[5:7]),param[7],param[8],param[9],param[10],any(param[11:])]) if flag]))
        if len(alternatives)==3:
            break
    accept = bool(alternatives and alternatives[0]["supported"])
    return dict(accepted=accept,confidence="supported" if accept else "limited",
                reason="Supported outline improvement" if accept else "Keep prior · insufficient independent edges",
                trials=len(history),before=round(float(original[0]),3),evidence=_evidence(original[3:10]),
                seed=dict(camera={k:cam[k] for k in CAMERA},height=height,footprint=prior.tolist()),
                alternatives=alternatives,depth_visible=depth_visible,face=main)
