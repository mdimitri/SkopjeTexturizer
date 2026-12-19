"""Place whole neighbourhoods in street coordinates. All lengths are metres."""
import math
import os
from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context

import numpy as np
from shapely import affinity
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from .cancellation import checkpoint, report, publish_blocks


def _rank(xy, halves, obstacles, gap, cost, gpu):
    """Rank candidate orientations before the final spacing pass."""
    if len(obstacles)==0:
        return np.argsort(cost,kind="stable")
    if gpu:
        import torch
        if torch.cuda.is_available():
            with torch.inference_mode():
                pos, half, obs, base = [torch.as_tensor(np.array(a),device="cuda",dtype=torch.float32)
                                        for a in (xy,halves,obstacles,cost)]
                penalty = torch.zeros_like(base)
                for chunk in obs.split(128):
                    overlap = half[:,None,:]+chunk[None,:,2:]+gap-(pos[:,None,:]-chunk[None,:,:2]).abs()
                    penalty += overlap.amin(-1).clamp_min(0).sum(1)
                return (base+penalty*1.7).argsort(stable=True).cpu().numpy()
    penalty = np.zeros(len(xy))
    for chunk in np.array_split(obstacles,math.ceil(len(obstacles)/128)):
        overlap = halves[:,None,:]+chunk[None,:,2:]+gap-np.abs(xy[:,None,:]-chunk[None,:,:2])
        penalty += np.maximum(0,np.minimum(overlap[:,:,0],overlap[:,:,1])).sum(1)
    return np.argsort(cost+penalty*1.7,kind="stable")


def boulevard_offsets(anchors, codes, regular, axis):
    """Relative height changes along the main street or radial belt."""
    weights = {"T": 1.34, "P": 1, "S": .84, "R": .86, "E": .93}
    radius = max(1, max(math.hypot(x, y) for x, y in anchors))
    offsets = []
    for (x, y), zone in zip(anchors, codes):
        band = abs(y-axis) if regular else abs(math.hypot(x, y)-radius*.7)
        offsets.append((.84 + .26/(.5+band))*weights[zone] - 1 if zone in weights else 0)
    # On shallow profiles every change can round away. Preserve the relative
    # strengths and give the strongest change one storey per eight floors.
    peak = max(map(abs, offsets))
    if 0 < peak < .125:
        return [v * .125 / peak for v in offsets]
    return offsets


def assemble(opts, rows, sites, local, civic, opened, regular):
    from .studio import generate

    nx,ny=len(rows[0]),len(rows)
    codes="".join(rows)
    spine=min(ny,opts["spine"]-1) if opts["spine"] else ny//2
    axis=spine-ny/2
    cross=nx//2-nx/2
    scale=opts["yard_scale"]
    gap=max(opts["walk"]*2+.6,opts["margin"]*.74)
    boulevard=(opts["boulevard"]+opts["median"])/2+opts["walk"]+1
    avenue=opts["road"]*opts["cross_axis"]/2+opts["walk"]+1
    # Measure the profile across the occupied plan, including asymmetric forms.
    anchors=[(x+opts["bend"]*.24*y*y,y) for x,y,*_ in sites]
    homes=[p for p,key in zip(anchors,codes) if key in local] or anchors
    low,high=min(y for x,y in homes),max(y for x,y in homes)
    reach=max(1,max(abs(y) for x,y in anchors))
    radii=[math.hypot(x,y) for x,y in homes]
    inner,outer=min(radii),max(radii)
    offsets=boulevard_offsets(anchors,codes,regular,axis)
    profile=opts["skyline"]
    fit=opts["district_fit"]
    gpu=os.getenv("SKOPJE_RTX_DISTRICTS")=="1"

    def prepare(k):
        checkpoint()
        key=codes[k]
        x,y=anchors[k]
        t=sites[k][2]
        mirror=fit!="aligned" and (x>0 if fit=="paired" else (k%nx+k//nx)%2==1)
        child=None
        parts,edits,fixes=[],[],[]
        if key in opened:
            shape=box(-26*scale,-16*scale,26*scale,16*scale)
            angles=[0]
        else:
            conf=dict(opts,seed=opts["seed"]+k,amenity="off",_cell=True,adjustments=fixes)
            if key in civic:
                conf.update(name=civic[key],pattern="",levels=None,width=None,depth=None)
                mirror=False
            else:
                conf.update(pattern=opts["pattern"] or local[key],urban=True,mirror=mirror)
                def apply_skyline(lots):
                    # Work on the actual local storeys, after both families and
                    # the neighbourhood's own height rhythm have been assigned.
                    avenue=1+offsets[k]
                    north=(2*y-low-high)/(high-low) if high>low else 0
                    distances=[math.hypot(x,y)]*len(lots)
                    near,far=inner,outer
                    if profile=="crest" and far-near<1e-6:
                        # Around a ring the plot centres are equidistant. Raise
                        # the inward-facing buildings within each group instead.
                        centres=np.array([b.centroid_local for b in lots])
                        delta=centres-centres.mean(axis=0)
                        theta=0 if opts.get("front_angle") is not None else math.pi*t/2
                        co,si=math.cos(theta),math.sin(theta)
                        distances=delta @ [x*co+y*si,y*co-x*si]
                        near,far=min(distances),max(distances)
                    for lot,distance in zip(lots,distances):
                        crest=1.42-.72*(distance-near)/(far-near) if far-near>1e-6 else 1
                        multiplier={"original":1,"avenue":avenue,"crest":crest,"terraces":1+.42*north}[profile]
                        multiplier*=1+opts["grade"]*y/reach
                        if multiplier==1:
                            continue
                        levels=max(1,min(50,round(lot.levels*multiplier)))
                        lot.height=lot.height/lot.levels*levels
                        lot.levels=levels
                conf["_skyline"]=apply_skyline
            child,parts,edits=generate(**conf)
            shape=unary_union([Polygon(b.footprint_local).buffer(0) for b in parts])
            angle=90*t
            angles=[0] if opts.get("front_angle") is not None else [angle] if fit!="adaptive" or not regular else [angle,angle+90,angle+180,angle+270]
        l,b,r,u=shape.bounds
        cx,cy=(l+r)/2,(b+u)/2
        shape=affinity.translate(shape,-cx,-cy)
        poses=[]
        for a in angles:
            poly=affinity.rotate(shape,a,origin=(0,0))
            # A rotated L-shaped or mixed group can project farther west
            # or south of its anchor than east or north. Reserve both sides.
            left,bottom,right,top=poly.bounds
            poses.append((poly,a,max(-left,right),max(-bottom,top)))
        return dict(k=k,key=key,child=child,parts=parts,edits=edits,fixes=fixes,
                    x=x,y=y,poses=poses,origin=(cx,cy),mirror=mirror and key in local)

    # Keep cancellation context and diagnostic lists request-local. Merge in plot order.
    with ThreadPoolExecutor(max_workers=min(4,len(codes))) as pool:
        futures=[pool.submit(copy_context().run,prepare,k) for k in range(len(codes))]
        from concurrent.futures import as_completed
        report("Building neighbourhoods",0,len(futures))
        for i,future in enumerate(as_completed(futures),1):
            cell = future.result()
            # Until fitting has resolved orientations, stage each finished group
            # around its requested plot centre on a provisional grid.
            k = cell["k"]
            turn=cell["poses"][0][1]
            co,si=math.cos(math.radians(turn)),math.sin(math.radians(turn))
            cx,cy=cell["origin"]
            pitch=max(95,opts.get("repeat",1)*((opts["width"] or 24)+6)*3,
                      opts.get("district_rows",1)*((opts["depth"] or 15)+8)*2)
            dx=cell["x"]*pitch*opts["stretch"]-(co*cx-si*cy)
            dy=cell["y"]*pitch-(si*cx+co*cy)
            publish_blocks(k,cell["parts"],offset=(dx,dy),rotation=turn,prefix=f"{k%nx}-{k//nx}-")
            report("Building neighbourhoods",i,len(futures))
        cells=[f.result() for f in futures]
    # Rotate groups at their prescribed anchors. Never relocate a plot to a
    # free corner: that changes the form, and can even reverse the skyline.
    limits=np.array([avenue, boulevard]) if regular else np.zeros(2)
    stretch=opts["stretch"]
    pitch=np.median([c["poses"][0][2:] for c in cells],axis=0)*2+gap
    obstacles=[]
    for done,c in enumerate(cells):
        report("Fitting neighbourhood footprints",done,len(cells))
        x,y=c["x"],c["y"]
        point=np.array([x-cross if regular else x,y-axis if regular else y])
        curb=np.where(point>=0,1,-1)*limits
        pos=point*pitch+curb
        poses=c["poses"]
        if len(poses)>1:
            halves=np.array([[w,d] for _,_,w,d in poses])
            costs=[.24*(d if abs(y-axis)<=abs(x-cross) else w)+i*.32
                   -(1 if i==2 and y<axis else 0) for i,(_,_,w,d) in enumerate(poses)]
            pick=_rank(np.broadcast_to(pos,halves.shape),halves,np.asarray(obstacles),gap,np.array(costs),gpu)[0]
        else:
            pick=0
        _,angle,w,d=poses[pick]
        obstacles.append((*pos,w,d))
        c.update(point=point,curb=curb,half=np.array([w,d]),angle=angle)

    # A common pitch preserves circles, diagonals and intentional empty cells.
    # Each pair needs separation on just one axis.
    if regular:
        # Keep a common grid, with independent row and column widths and
        # enough clearance beside both streets even on curved rows.
        pitch=2*np.max([c["half"] for c in cells],axis=0)+gap+.01
        pitch[0]*=stretch
        for c in cells:
            c["position"]=(c["point"]*pitch+c["curb"]).tolist()
        return cells
    spacing=0.
    for i,c in enumerate(cells):
        for other in cells[:i]:
            delta=np.abs(c["point"]-other["point"])
            need=c["half"]+other["half"]+gap+.01
            spacing=max(spacing,min(need[delta>1e-8]/delta[delta>1e-8]))
    for c in cells:
        c["position"]=(c["point"]*spacing*[stretch,1]).tolist()
    return cells


def place(cell,nx):
    i,j=cell["k"]%nx,cell["k"]//nx
    x,y=cell["position"]
    cx,cy=cell["origin"]
    angle=math.radians(cell["angle"])
    co,si=math.cos(angle),math.sin(angle)
    def rotate(p):
        return [co*p[0]-si*p[1],si*p[0]+co*p[1]]
    def move(p):
        a,b=rotate([p[0]-cx,p[1]-cy])
        return [a+x,b+y]
    child=cell["child"]
    child.params.update(origin=move([0,0]),cell=[i,j],rotation=cell["angle"],mirrored=cell["mirror"])
    for node in child.walk():
        if node.level=="volume" and node.params.get("outline"):
            node.params["outline"]=list(map(move,node.params["outline"]))
    for b in cell["parts"]:
        b.id=f"{i}-{j}-{b.id}"
        for wing in getattr(b,"_wings",{}).get("items",[]):
            wing["frame"]=list(map(move,wing["frame"]))
        splice=getattr(b,"_splice",None)
        if splice:
            splice["frame"]=list(map(move,splice["frame"]))
            splice["edges"]=[list(map(move,edge)) for edge in splice["edges"]]
            for contact in splice["contacts"]:
                contact["footprint"]=[list(map(move,tri)) for tri in contact["footprint"]]
            for key in ("add","cut","masks"):
                splice[key]=[list(map(move,tri)) for tri in splice[key]]
        b.footprint_local=list(map(move,b.footprint_local))
        b.osm_footprint_local=b.footprint_local
        b.centroid_local=move(b.centroid_local)
        for f in b.facades:
            f.p0,f.p1,f.normal=move(f.p0),move(f.p1),rotate(f.normal)
        for e in b.facade_elements:
            e.id=f"{i}-{j}-{e.id}"
