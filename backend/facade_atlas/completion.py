"""Fill hidden architecture after fitting. Never feed these guesses to discovery."""
from collections import defaultdict
from copy import deepcopy
from math import ceil, floor, hypot
from statistics import median


def for_wall(db,scene,label,parts,geometry,pitch):
    if not pitch or not parts or not any(p.get("role")=="opening" for p in parts):
        return parts
    import cv2
    import numpy as np
    row=db.execute("select valid from observations where key=? and label=?",(scene,label)).fetchone()
    if not row or not row[0]:
        return parts
    valid=cv2.imdecode(np.frombuffer(row[0],np.uint8),0)
    if valid is None:
        return parts
    return complete(parts,geometry,pitch,valid)


def center(p):
    return p["x"]+.5*p["w"]


def middle(p):
    return p["y"]+.5*p["h"]


def overlaps(a,b):
    return (a["x"]<b["x"]+b["w"]+.025 and b["x"]<a["x"]+a["w"]+.025
            and a["y"]<b["y"]+b["h"]+.035 and b["y"]<a["y"]+a["h"]+.035)


def panel_base(parts,pitch):
    """Infer a podium boundary from wide multi-pane stacks that end together."""
    groups=defaultdict(list)
    for p in parts:
        if (p.get("assembly") and not p.get("rail") and p["w"]>pitch and
                len(p.get("bars",()))>=4 and p.get("transoms") and p["h"]>.74*pitch):
            groups[p["bay"]].append(p)
    ends=[min(x["y"] for x in group) for group in groups.values() if len(group)>=2]
    aligned=[y for y in ends if y>1.3*pitch and sum(abs(y-t)<.15*pitch for t in ends)>=2]
    return median(aligned) if aligned else None


def commercial_line(tall,x,pitch):
    """Stop residential terrace propagation along a shared storefront header."""
    nearby=[q for q in tall if q["type"]=="ground.glazing" and q["h"]>=1.15*pitch]
    for j,left in enumerate(nearby):
        for right in nearby[j+1:]:
            distance=min(abs(x-center(q))-.5*q["w"] for q in (left,right))
            if distance>2.5*pitch:continue
            gap=abs(center(right)-center(left))-.5*(left["w"]+right["w"])
            if -.04<=gap<1.5*pitch and abs((left["y"]+left["h"])-(right["y"]+right["h"]))<.13*pitch:
                return True
    return False


def complete(parts,geometry,pitch,valid,*,respect_podium=True,respect_frontage=True):
    """Use only the original donors. Input order and all observed parts survive."""
    import cv2
    import numpy as np
    if not pitch or not 1.65<=pitch<=5.4 or valid.ndim!=2 or not valid.any():
        return parts
    if any(p.get("completion") for p in parts):
        return parts
    wall=geometry["wall"]
    W,H=wall["width"],wall["height"]
    camera=geometry["camera"]
    outline=geometry["footprint"]
    j=wall["face"]
    a,b=outline[j],outline[(j+1)%len(outline)]
    dx,dz=b[0]-a[0],b[1]-a[1]
    length=hypot(dx,dz)
    if length<1 or H<1.6*pitch:
        return parts
    dx,dz=dx/length,dz/length
    x,z=camera["x"]-a[0],camera["z"]-a[1]
    eye=x*dx+z*dz
    distance=abs(x*dz-z*dx)
    if distance<1:
        return parts
    panel=next((p["relief"] for p in parts if p.get("relief")), {})
    strips=panel.get("strips",[])
    limit=min(W,panel.get("uncertainFrom",W))
    base=panel.get("base",0)
    for detail in panel.get("details",[]):
        if detail["kind"]=="plinth":
            base=max(base,detail["y"]+detail["h"])
    h,w=valid.shape
    integral=cv2.integral((valid>0).astype(np.uint8))
    def seen(p,front=False):
        # The mask lives on the survey plane. Reproject a candidate back to
        # this plane. Check both the recess and the slab in front of it.
        depth=p.get("plane",0)+(p.get("d",0) if front else 0)
        if depth>=distance-.1:
            return 1.
        f=distance/(distance-depth)
        x0=eye+(p["x"]-eye)*f
        y0=camera["y"]+(p["y"]-camera["y"])*f
        left,right=max(0,floor(x0*w/W)),min(w,ceil((x0+p["w"]*f)*w/W))
        top,bottom=max(0,floor((1-(y0+p["h"]*f)/H)*h)),min(h,ceil((1-y0/H)*h))
        if left>=right or top>=bottom:
            return 0.
        n=integral[bottom,right]-integral[top,right]-integral[bottom,left]+integral[top,left]
        return float(n)/((bottom-top)*(right-left))

    openings=[p for p in parts if p.get("role")=="opening"]
    if not openings or len(openings)>5000:
        return parts
    output=list(parts)
    cells=defaultdict(list)
    def bins(p):
        for k in range(floor(p["x"]-.04),ceil(p["x"]+p["w"]+.04)):
            yield cells[k]
    def register(p):
        for group in bins(p):
            group.append(p)
    for p in openings:
        register(p)
    blockers=[s for s in strips if s.get("inferred") and s.get("source")=="possible side return"]
    for q in panel.get("details",[]):
        if q["kind"]=="pier":
            register(q)

    podium=panel_base(parts,pitch) if respect_podium else None
    def offer(item,reason,kind,confidence,threshold=.28):
        if (podium and item["y"]<podium-.2*pitch and item["w"]>pitch
                and len(item.get("bars",()))>=4 and item.get("transoms")
                and not item["type"].startswith("ground.")):
            return False
        if len(output)>=min(len(parts)+1200,24000):
            return False
        p=deepcopy(item)
        if panel.get("podium") and p["y"]<base:
            if p["y"]+p["h"]>base-.14 or p.get("rail"):return False
            p["plane"]=panel["podium"]["depth"]
        l,r=p["x"],p["x"]+p["w"]
        if l<0 or r>limit or p["y"]<0 or p["y"]+p["h"]>H or p["h"]<.4:
            return False
        if any(s["x"]<r and s["x"]+s["w"]>l for s in blockers):
            return False
        if any(overlaps(p,q) for group in bins(p) for q in group):
            return False
        coverage=max(seen(p),seen(p,True) if p.get("rail") else 0.)
        if coverage>threshold:
            return False
        p.update(inferred=True,completion=kind,reason=reason,confidence=confidence,
                 coverage=round(coverage,3),cell="context-"+str(len(output)),locked=False)
        # Clear claims of directly measured edges inherited from a donor.
        p.pop("railEvidence",None)
        output.append(p)
        register(p)
        return True

    groups=defaultdict(list)
    ground=[]
    for p in openings:
        if p.get("inferred") or p.get("locked") or center(p)>limit:
            continue
        if p["type"].startswith("ground."):
            ground.append(p)
        elif p["h"]<1.17*pitch and seen(p)>.38:
            groups[p["bay"]].append(p)
    stacks=[]
    for group in groups.values():
        group.sort(key=middle)
        if len(group)<2:
            continue
        gaps=[middle(b)-middle(a) for a,b in zip(group,group[1:])]
        local=[v for v in gaps if .68*pitch<v<1.34*pitch]
        period=median(local) if local else pitch
        if period<1.55 or max(p["h"] for p in group)>period*1.08:
            continue
        if not local and (len(group)<3 or not all(abs(v/period-round(v/period))<.16 for v in gaps)):
            continue
        stacks.append((center(group[0]),period,group))
    if not stacks:
        return parts
    stacks.sort(key=lambda t:t[0])
    # Reserve the podium, including taller display glazing. Exterior walls
    # commonly have no shop at all. Avoid assuming a continuous retail strip.
    tall=[p for p in ground if p["y"]<1.1 and p["h"]>=1.9]
    display=len(tall)>=2 and any(p["w"]>=2.1 for p in tall)
    sill=max(min(2.45,.88*pitch),min(base,1.35*pitch))
    if tall:
        sill=max(sill,min(1.9*pitch,median(p["h"]+p["y"] for p in tall)))
    def stack_limit(x):
        top=min([s.get("roof",{}).get("top",H) for s in strips if s["x"]<=x<s["x"]+s["w"]]+[H])
        return top-.14

    for x,period,group in stacks:
        for lo,hi in zip(group,group[1:]):
            gap=middle(hi)-middle(lo)
            steps=round(gap/period)
            if steps<2 or abs(gap/steps-period)>.17*period:
                continue
            for k in range(1,steps):
                p=lo if k<=steps/2 else hi
                y=middle(lo)+gap*k/steps-.5*p["h"]
                offer(dict(p,y=y),"Same bay visible above and below","gap","medium")
        # No recursion across a blank, visible storey. A candidate at the
        # boundary of foliage can be partially visible and still unsupported.
        for sign,start in [(-1,group[0]),(1,group[-1])]:
            blanks=0
            for n in range(1,min(48,ceil(H/period))+1):
                y=start["y"]+sign*n*period
                if y<sill-.08 or y+start["h"]>stack_limit(x):
                    break
                p=dict(start,y=y)
                if seen(p)>.36:
                    blanks+=1
                    if blanks>=2 or len(group)<3:
                        break
                    continue
                blanks=0
                offer(p,f"{len(group)} visible repeats in this bay, {period:.2f} m pitch",
                      "stack","medium" if n<=2 and len(group)>=3 else "low",.36)

    bridges=[]
    # A fully hidden vertical can inherit a bay only if the surrounding grid
    # predicts its width, use and position. Never extend the mapped ends.
    for i in range(1,len(stacks)-2):
        neighbours=stacks[i-1:i+3]
        a,l,r,b=[q[0] for q in neighbours]
        spacing=(l-a+b-r)*.5
        if spacing<1.1 or spacing>6 or abs(l-a-b+r)>.22*spacing:
            continue
        divisions=round((r-l)/spacing)
        if not 2<=divisions<=5 or abs((r-l)/divisions-spacing)>.14*spacing:
            continue
        exemplars=[group[0] for _,_,group in neighbours]
        if len({bool(p.get("rail")) for p in exemplars})>1:
            continue
        if max(p["w"] for p in exemplars)>1.42*min(p["w"] for p in exemplars):
            continue
        if max(p.get("plane",0) for p in exemplars)-min(p.get("plane",0) for p in exemplars)>.36:
            continue
        for k in range(1,divisions):
            x=l+(r-l)*k/divisions
            for left in stacks[i][2]:
                right=min(stacks[i+1][2],key=lambda q:abs(middle(q)-middle(left)))
                if abs(middle(left)-middle(right))>.16*pitch:
                    continue
                y=(middle(left)+middle(right)-left["h"])*.5
                if y+left["h"]<=stack_limit(x):
                    if offer(dict(left,x=x-left["w"]*.5,y=y,bay=f"gap-{i}-{k}"),
                          "Aligned flanking rows and equal bay spacing on both sides","bay","low",.18):
                        if not any(abs(x-u)<.1 for u,_,_ in bridges):
                            bridges.append((x,pitch,[dict(left,x=x-left["w"]*.5)]))

    # Search for a repeated group or reflection. Two independent pairs
    # must agree before borrowing the hidden portion of an entire vertical.
    axes=[]
    if 4<=len(stacks)<=96:
        refs=[row[2][0] for row in stacks]
        def similar(p,q):
            return (bool(p.get("rail"))==bool(q.get("rail")) and
                    max(p["w"],q["w"])<1.6*min(p["w"],q["w"]) and
                    abs(p["h"]-q["h"])<.32*pitch)
        pairs=[(i,j) for i in range(len(refs)) for j in range(i+1,len(refs))
               if similar(refs[i],refs[j])]
        for sign in (-1,1):
            values=sorted((stacks[j][0]-sign*stacks[i][0],i,j) for i,j in pairs)
            for k,(b,i,j) in enumerate(values):
                votes=[]
                used=set()
                for value,u,t in values[k:k+32]:
                    if value-b>.48:
                        break
                    if u in used or t in used:
                        continue
                    votes.append(value)
                    used.update([u,t])
                if len(votes)<2:
                    continue
                shift=median(votes)
                if sign==1 and shift<2:
                    continue
                axes.append((len(votes)-.4*(max(votes)-min(votes)),sign,shift))
    axes.sort(reverse=True)
    # Work inside the measured extent only. Do not copy a neighbouring
    # wing, a solid wall, a stair core in clear view or an unsupported end.
    for i,((l,lp,left),(r,rp,right)) in enumerate(zip(stacks,stacks[1:])):
        gap=r-l
        flanks=[stacks[j+1][0]-stacks[j][0] for j in range(max(0,i-3),min(len(stacks)-1,i+4))
                if j!=i and .85<stacks[j+1][0]-stacks[j][0]<6.5]
        if len(flanks)<2 or gap<1.6*median(flanks) or gap>22:
            continue
        band=dict(x=l+.51*left[0]["w"],w=gap-.51*(left[0]["w"]+right[0]["w"]),
                  y=sill,h=H-sill)
        if band["w"]<.95 or seen(band)>.48:
            continue
        placed=[u for u,_,_ in bridges if l<u<r]
        def borrow(x,group,reason,mirror=False):
            if not l+.8<x<r-.8 or any(abs(x-u)<.82 for u in placed):
                return
            base=group[0]
            if min(x-l-.5*left[0]["w"],r-x-.5*right[0]["w"])<base["w"]*.5+.04:
                return
            # Adjacent columns can be on different planes. Borrow only a
            # matching station. A central mass break needs its own evidence.
            strip=next((s for s in strips if s["x"]<=x<s["x"]+s["w"]),None)
            if strip and strip.get("inferred"):
                return
            plane=strip["projection"] if strip else 0
            if abs(plane-base.get("plane",0))>.85:
                return
            votes=[]
            for donor in group:
                q=dict(donor,bay=f"vertical-{i}-{len(placed)}",x=x-donor["w"]*.5,plane=plane)
                if q["y"]+q["h"]>stack_limit(x) or seen(q)>.23:
                    continue
                if mirror:
                    q["angle"]=-q.get("angle",0)
                    if q.get("bars"):
                        q["bars"]=[1-u for u in reversed(q["bars"])]
                votes.append(q)
            if len(votes)<2:
                return
            count=sum(offer(q,reason,"bay","low",.23) for q in votes)
            if count:
                placed.append(x)
                bridges.append((x,pitch,[dict(base,x=x-base["w"]*.5)]))
        # A pair of wider, matching balcony stacks can enclose a repeated
        # window group. Check for the same pair on both exterior shoulders.
        if (i>=2 and i+3<len(stacks) and left[0].get("rail") and right[0].get("rail")
            and abs(lp-rp)<.16*pitch):
            outer,inner,other,end=[stacks[j] for j in (i-2,i-1,i+2,i+3)]
            separation=median([inner[0]-outer[0],end[0]-other[0]])
            margin=median([l-inner[0],other[0]-r])
            group=[s[2][0] for s in (outer,inner,other,end)]
            if (not any(q.get("rail") for q in group)
                and max(q["w"] for q in group)<1.55*min(q["w"] for q in group)
                and abs((inner[0]-outer[0])-(end[0]-other[0]))<.22*separation
                and margin>1.3*separation and .72<(gap-separation)/(2*margin)<1.4):
                borrow((l+r-separation)/2,inner[2],"Paired windows between matching balcony stacks")
                borrow((l+r+separation)/2,other[2],"Paired windows between matching balcony stacks")
        # Estimate how many repeated bays fit by checking the whole span,
        # then distribute the residual to both ends rather than drifting.
        if (not placed and not left[0].get("rail") and not right[0].get("rail")
            and abs(lp-rp)<.14*pitch and .65<left[0]["w"]/right[0]["w"]<1.6):
            step=median(flanks)
            if sum(abs(f-step)<.22*step for f in flanks)>=max(2,.65*len(flanks)):
                count=round(gap/step)
                if 2<=count<=7 and abs(gap/count-step)<.22*step:
                    for k in range(1,count):
                        source=left if k<=count/2 else right
                        borrow(l+gap*k/count,source,"Anchored bay grid between two window stacks")
        if not placed and not any(p.get("completion")=="bay" and l<center(p)<r for p in output):
            for score,sign,offset in axes[:12]:
                for u,_,group in stacks:
                    for move in ([offset,-offset] if sign>0 else [offset]):
                        x=sign*u+move
                        borrow(x,group,"Repeated group across a masked strip" if sign>0
                               else "Mirrored bay supported by paired visible stacks",sign<0)
                if placed:
                    break
        if not placed:
            # Infer a low-confidence residential rhythm from a regular
            # adjacent grid. Require several measured intervals and flanking
            # storeys. Use compatible window donors, never a new balcony.
            spacing=median(flanks)
            divisions=round(gap/spacing)
            stable=sum(abs(s-spacing)<.26*spacing for s in flanks)
            if (not 2<=divisions<=7 or stable<max(2,.6*len(flanks))
                or abs(gap/divisions-spacing)>.19*spacing or abs(lp-rp)>.17*pitch):
                continue
            donors=[z for z in (left,right) if not z[0].get("rail")]
            if not donors:
                continue
            for k in range(1,divisions):
                x=l+gap*k/divisions
                group=min(donors,key=lambda q:abs(center(q[0])-x))
                aligned=[p for p in group if any(abs(middle(p)-middle(q))<.2*pitch
                    for q in (right if group is left else left))]
                if len(aligned)>=2:
                    borrow(x,aligned,"Interpolated residential grid across hidden frontage")

    if len(stacks)<2:
        return output
    stacks.extend(bridges)
    stacks.sort(key=lambda t:t[0])
    # Put an entrance at an accessible axis near a likely core. Prefer the
    # middle of the observed building frontage, not the centre of an OSM
    # edge that may also cover an adjacent building. Leave seen walls blank.
    first,last=stacks[0][0],stacks[-1][0]
    axis=(first+last)*.5
    def entrance_rank(stack):
        x,_,group=stack
        score=abs(x-axis)/max(1,last-first)
        if not group[0].get("rail"):
            score-=.14
        if group[0].get("plane",0)<-.28:
            score-=.06
        return score
    def space_at(x):
        return min([abs(x-u) for u,_,_ in stacks if abs(x-u)>.15]+[3.4])
    def headroom(x,w):
        return min([q["y"]-.065 for q in output if q.get("role")=="opening"
                    and abs(center(q)-x)<(q["w"]+w)*.5+.03]+[sill-.05])
    def plain(x,w,y,h,donor,kind):
        plane=0 if base>0 else donor.get("plane",0.)
        return dict(x=x-w*.5,w=w,y=y,h=h,plane=plane,z=-.26,d=.08,
                    type=kind,role="opening",rail=False,angle=0.,panes=max(1,round(w/.9)),
                    bay="podium-"+str(len(output)),color=donor["color"],
                    frame=donor.get("frame","#ababab"),transoms=[])
    if not any(.75<p["w"]<2.6 for p in tall):
        for x,_,group in sorted(stacks,key=entrance_rank):
            donor=group[0]
            width=min(1.86,max(1.14,donor["w"]),space_at(x)*.85)
            if width<1.05:
                continue
            height=min(2.85,headroom(x,width)-.055)
            if height<1.86:
                continue
            p=plain(x,width,.055,height,donor,"ground.entry")
            p.update(panes=2,z=-.41)
            if offer(p,"Possible entrance below the residential bays. Location unverified.",
                     "entry","low",.4):
                break

    for x,_,group in stacks:
        p=group[0]
        if display:
            near=min(tall,key=lambda q:abs(center(q)-x))
            if abs(center(near)-x)<max(7.,pitch*3.):
                side=space_at(x)
                width=min(3.9,side-.3,max(p["w"],near["w"]))
                if width>.84:
                    q=plain(x,width,near["y"],near["h"],near,"ground.display")
                    q.update(transoms=near.get("transoms") or [.76])
                    if offer(q,"Continuation of adjacent ground-level glazing","display","low"):
                        continue
        clear=headroom(x,p["w"])
        if clear<1.62:
            continue
        if p.get("rail") and p["w"]>1.5 and clear>2.16:
            if display and respect_frontage and commercial_line(tall,x,pitch):
                # If an extrapolated display could not fit, leave the use unknown.
                continue
            q=dict(p,y=.27,h=min(2.48,clear-.29),d=min(.85,p["d"]),
                   bay="podium-"+str(len(output)),type="balcony.terrace",
                   plane=0 if base>0 else p.get("plane",0))
            offer(q,"Possible raised terrace under an existing balcony stack","terrace","low")
        else:
            q=plain(x,min(3.6,p["w"]),.73,min(p["h"],clear-.74,1.9),p,"ground.window")
            q.update(panes=p.get("panes",2),bars=p.get("bars"))
            offer(q,"Residential sill and glazing aligned to upper windows","window","low")
    return output
