"""Executable, bounded facade rules. No ML imports on the preview path."""
from collections import Counter, defaultdict
from copy import deepcopy
from math import hypot, isfinite
from statistics import median


def rhythm(tokens):
    """Shortest repeated or reflected word plus explicit deviations. '?' is unobserved."""
    n=len(tokens)
    best=(n+1,dict(word=list(tokens),mirror=False,exceptions={},length=n))
    for k in range(1,n//2+1):
        for mirror in (False,True):
            def slot(i):
                return k-1-i%k if mirror and (i//k)%2 else i%k
            votes=[Counter() for _ in range(k)]
            for i,t in enumerate(tokens):
                if t!="?":
                    votes[slot(i)][t]+=1
            if any(not vote for vote in votes):
                continue
            word=[vote.most_common(1)[0][0] for vote in votes]
            errors={str(i):t for i,t in enumerate(tokens) if t!="?" and t!=word[slot(i)]}
            cost=k+1.6*len(errors)+.35*mirror
            if cost<best[0]:
                best=cost,dict(word=word,mirror=mirror,exceptions=errors,length=n)
    return best[1]


def token(rule,index):
    word=rule["word"]
    k=len(word)
    j=index%k
    if rule["mirror"] and index//k%2:
        j=k-1-j
    return rule["exceptions"].get(str(index),word[j])


def profile_peaks(profile):
    # Nonmaximum suppression avoids counting both edges of a single mullion.
    middle=profile[6:-6]
    peaks=[]
    for i in sorted(range(6,len(profile)-6),key=lambda j:-profile[j]):
        if profile[i]<max(9,median(middle)*1.65):
            break
        if all(abs(i-j)>5 for j in peaks):
            peaks.append(i)
        if len(peaks)==5:
            break
    return sorted(round((i+.5)/len(profile),3) for i in peaks)


def infer(detection,geometry,profiles):
    parts=detection["parts"]
    wall=geometry["wall"]
    pitch=detection["pitch"]
    ground=[p for p in parts if p["type"].startswith("ground")]
    upper=[p for p in parts if not p["type"].startswith("ground")]
    if not upper:
        raise ValueError("No above-ground observations")
    origin=min(p["y"]+p["h"]/2 for p in upper)
    elements,assemblies,rhythms={},{},{}
    stacks=defaultdict(list)
    for i,p in enumerate(parts):
        if not p["type"].startswith("ground"):
            stacks[p["bay"]].append((i,p))
    def add(table,kind,value):
        for key,stored in table.items():
            if stored==value:
                return key
        key=kind+str(len(table)+1)
        table[key]=value
        return key
    def assembly(group):
        sample=[p for _,p in group]
        p=sample[0]
        balcony=p["type"].startswith("balcony")
        prof=[median(vals) for vals in zip(*(profiles[i][0] for i,_ in group))]
        cross=[median(vals) for vals in zip(*(profiles[i][1] for i,_ in group))]
        transoms=[round(.18+.7*x,3) for x in profile_peaks(cross)]
        bars=profile_peaks(prof)
        measured=bool(bars)
        if not bars:
            count=round(median(t["panes"] for t in sample))
            bars=[round(i/count,3) for i in range(1,count)]
        frame=add(elements,"E",dict(kind="frame",bars=bars,barEvidence=measured,transoms=transoms,thickness=.075,color=p["frame"]))
        guard=None
        if balcony:
            style=Counter(t["style"] for t in sample).most_common(1)[0][0]
            guard=add(elements,"E",dict(kind="guard",style=style,thickness=.05,
                        height=round(median(t["railHeight"] for t in sample),2),color=p["infill"]))
        def mid(k):
            return round(median(t[k] for t in sample),1)
        return add(assemblies,"A",dict(kind="balcony" if balcony else "window",frame=frame,guard=guard,
                    width=mid("w"),height=mid("h"),recess=abs(mid("z")),depth=mid("d") if balcony else .08,
                    angle=round(median([abs(t["angle"]) for t in sample if t["angle"]] or [0]))))
    stations=[]
    vertical=[]
    for group in sorted(stacks.values(),key=lambda g:g[0][1]["x"]):
        a=assembly(group)
        # A second wing can have a different projected storey period. Using
        # the global pitch as a dictionary key silently merged visible floors.
        period=median(p.get("localPitch",pitch) for _,p in group)
        floors={round((p["y"]+p["h"]/2-origin)/period):p for _,p in group}
        if period!=pitch and len(floors)!=len(group):
            # Anchor the local phase on the lowest slab, away from the
            # rounding boundary of the global origin.
            anchor=min(p["y"]+p["h"]/2 for _,p in group)
            start=round((anchor-origin)/period)
            floors={start+round((p["y"]+p["h"]/2-anchor)/period):p for _,p in group}
        first,last=min(floors),max(floors)
        # Signs encode handedness independently from the reusable assembly.
        seq=["?" if j not in floors else "+" if floors[j]["angle"]>0 else "-" if floors[j]["angle"]<0 else "0"
             for j in range(first,last+1)]
        rule=rhythm(seq)
        rule.pop("length")
        vr=add(rhythms,"R",rule)
        vertical.append(a+"/"+vr)
        stations.append(dict(x=round(median(p["x"]+p["w"]/2 for _,p in group),3),start=first,
                             count=len(seq),unknown=[i for i,t in enumerate(seq) if t=="?"],
                             colors=[floors[j]["color"] if j in floors else None for j in range(first,last+1)]))
        if period!=pitch:
            stations[-1]["pitchScale"]=period/pitch
        if detection.get("relief") or period!=pitch:
            bay=stations[-1]
            bay["plane"]=group[0][1].get("plane",0.)
            bay["heights"]={str(j):round(p["h"],4) for j,p in floors.items()
                            if p["h"]<.68*pitch and p.get("rail")}
            bay["offsets"]={str(j):round(p["y"]+p["h"]/2-origin-j*period,4)
                            for j,p in floors.items()}
    rows=max(t["start"]+t["count"] for t in stations)
    kinds=["B" if assemblies[k.split("/")[0]]["kind"]=="balcony" else "W" for k in vertical]
    design=dict(topology=rhythm(kinds),sequence=rhythm(vertical),stations=stations,origin=round(origin,3),pitch=pitch,rows=rows,
                stagger=0,mirror=False,complete=False,ground=ground,wallColor=detection["wallColor"])
    if detection.get("relief"):
        design["relief"]=deepcopy(detection["relief"])
    outline=geometry["footprint"]
    levels=max(rows,round(wall["height"]/pitch))
    family=dict(name="Tower" if wall["height"]>wall["width"] else "Slab",width=wall["width"],
                height=wall["height"],depthScale=1.,corners=len(outline),storeys=levels)
    return dict(elements=elements,assemblies=assemblies,rhythms=rhythms,design=design,family=family,
                observed=len(parts),sourceWidth=wall["width"],sourceHeight=wall["height"])


def num(value,low,high):
    if not isinstance(value,(float,int)) or not isfinite(value) or not low<=value<=high:
        raise ValueError(f"Value outside {low}–{high}")
    return value


def synthesize(g,geometry):
    """Evaluate the five levels into viewer assemblies and a scaled local prism."""
    scene=deepcopy(geometry)
    wall=scene["wall"]
    f=g["family"]
    d=g["design"]
    width=num(f["width"],2,300)
    height=num(f["height"],2,400)
    sx=width/num(g["sourceWidth"],1,300)
    sy=height/num(g["sourceHeight"],1,400)
    footprint=scene["footprint"]
    i=wall["face"]
    x,z=footprint[i]
    u,v=footprint[(i+1)%len(footprint)]
    length=hypot(u-x,v-z)
    dx,dz=(u-x)/length,(v-z)/length
    for point in footprint:
        a,b=point[0]-x,point[1]-z
        s=(a*dx+b*dz)*width/length
        t=(a*dz-b*dx)*num(f["depthScale"],.25,4)
        point[:]=[x+s*dx+t*dz,z+s*dz-t*dx]
    wall.update(height=height,width=width)
    parts=[dict(x=0,y=0,z=0,w=width,h=height,d=.35,role="masonry",type="wall.cutout",
                color=d["wallColor"],bay="wall",cell="wall")]
    if d.get("relief"):
        relief=deepcopy(d["relief"])
        relief["base"]=num(relief["base"],0,g["sourceHeight"])*sy
        if "proxyHeight" in relief:
            relief["proxyHeight"]=num(relief["proxyHeight"],.1,g["sourceHeight"])*sy
            relief["pitchRise"]=num(relief.get("pitchRise",0),0,4)*sy
        if "rearEaves" in relief:
            line=relief["rearEaves"]
            if not isinstance(line,list) or not 2<=len(line)<=256:
                raise ValueError("Invalid rear eaves")
            for point in line:
                point["x"]=num(point["x"],0,g["sourceWidth"])*sx
                point["h"]=num(point["h"],.1,410)*sy
                if d["mirror"]:point["x"]=width-point["x"]
            if d["mirror"]:line.reverse()
            if any(a["x"]>=b["x"] for a,b in zip(line,line[1:])):
                raise ValueError("Rear eave points out of order")
        for material in relief.get("finishes",[]):
            num(material["runPerDrop"],0,.65)
            num(material["spacing"],.08,.8)
        for strip in relief["strips"]:
            strip["x"]=num(strip["x"],0,g["sourceWidth"])*sx
            strip["w"]=num(strip["w"],0,g["sourceWidth"])*sx
            num(strip["projection"],-10,3)
            roof=strip.get("roof")
            if roof:
                roof["top"]=num(roof["top"],.1,410)*sy
                roof["band"]=num(roof["band"],.01,5)*sy
                num(roof["lip"],0,2)
                if roof.get("cover"):
                    cover=roof["cover"]
                    cover["drop"]=num(cover["drop"],.01,6)*sy
                    num(cover["outset"],0,2)
                    if cover.get("wrap"):
                        back=cover["wrap"]
                        back["drop"]=num(back["drop"],.1,8)*sy
                        back["flare"]=num(back["flare"],.05,3)*sx
                        if d["mirror"]:
                            back["side"]*=-1
            if d["mirror"]:
                strip["x"]=width-strip["x"]-strip["w"]
        for skin in relief.get("skins",[]):
            skin["x"]=num(skin["x"],0,g["sourceWidth"])*sx
            skin["w"]=num(skin["w"],.15,g["sourceWidth"])*sx
            for key in ("drop","start","end"):
                skin[key]=num(skin[key],0,6)*sy
            num(skin["count"],1,20)
            num(skin["slope"],0,2)
            if d["mirror"]:
                skin["x"]=width-skin["x"]-skin["w"]
        if len(relief.get("details",[]))>320:
            raise ValueError("Too many facade details")
        for piece in relief.get("details",[]):
            piece["x"]=num(piece["x"],-6,g["sourceWidth"]+6)*sx
            piece["w"]=num(piece["w"],.001,g["sourceWidth"]+8)*sx
            ceiling=g["sourceHeight"]+8
            if piece.get("upper") and relief.get("upperSurvey"):
                ceiling=num(relief["upperSurvey"]["top"],.1,410)
            piece["y"]=num(piece["y"],-1,ceiling)*sy
            piece["h"]=num(piece["h"],.001,g["sourceHeight"]+8)*sy
            num(piece["d"],.001,5)
            if d["mirror"]:
                piece["x"]=width-piece["x"]-piece["w"]
        if relief.get("overhang"):
            over=relief["overhang"]
            l,r=over["l"]*sx,over["r"]*sx
            over.update(l=width-r if d["mirror"] else l,r=width-l if d["mirror"] else r,
                        base=over["base"]*sy)
        parts[0]["relief"]=relief
    for item in d["ground"]:
        x0=g["sourceWidth"]-item["x"]-item["w"] if d["mirror"] else item["x"]
        parts.append(dict(item,x=x0*sx,y=item["y"]*sy,w=item["w"]*sx,h=item["h"]*sy))
    pitch=num(d["pitch"],1,10)
    if not d["sequence"]["word"] or any(not r["word"] for r in g["rhythms"].values()):
        raise ValueError("Empty cycle")
    for item in d["sequence"]["word"]+list(d["sequence"]["exceptions"].values()):
        if item!="?":
            a,r=item.split("/")
            if a not in g["assemblies"] or r not in g["rhythms"]:
                raise ValueError("Unknown assembly or vertical rule")
    rows=int(num(d["rows"],1,160))
    skipped=0
    if len(d["stations"])*rows>24000:
        raise ValueError("Limit design to 24,000 slots")
    for j,bay in enumerate(d["stations"]):
        key=token(d["sequence"],j)
        if key=="?":
            continue
        aid,rid=key.split("/")
        a=g["assemblies"][aid]
        frame=g["elements"][a["frame"]]
        guard=g["elements"].get(a["guard"])
        rule=g["rhythms"][rid]
        bars=frame["bars"]
        if len(frame["transoms"])>8 or any(not .01<=num(v,0,1)<=.99 for v in frame["transoms"]):
            raise ValueError("Transoms must lie inside the opening")
        if len(bars)>12 or any(not .01<=num(v,0,1)<=.99 for v in bars):
            raise ValueError("Frame divisions must lie inside the opening")
        if d["mirror"]:
            bars=[1-b for b in reversed(bars)]
        period=pitch*num(bay.get("pitchScale",1),.5,1.5)
        for floor in range(rows):
            local=floor-bay["start"]
            hidden=local<0 or local>=bay["count"] or local in bay["unknown"]
            if hidden and not d["complete"]:
                continue
            side=token(rule,local)
            if side=="?" and not d["complete"]:
                continue
            if side not in ("0","+","-","?"):
                raise ValueError("Use +, -, 0 or ? in vertical rules")
            w=num(a["width"],.2,25)*sx
            h=num(bay.get("heights",{}).get(str(floor),a["height"]),.2,10)*sy
            pos=num(bay["x"],0,g["sourceWidth"])+num(d["stagger"],-5,5)*(floor%2)
            center=width-pos*sx if d["mirror"] else pos*sx
            left=center-w/2
            bottom=(num(d["origin"],0,400)+floor*period+num(bay.get("offsets",{}).get(str(floor),0),-6,6))*sy-h/2
            limit=height
            if bay.get("upper") and d.get("relief",{}).get("upperSurvey"):
                limit=num(d["relief"]["upperSurvey"]["top"],.1,410)*sy
            if left<-.05 or left+w>width+.05 or bottom<0 or bottom+h>limit+.05:
                skipped+=1
                continue
            angle=num(a["angle"],0,45)*{"+":1,"-":-1,"0":0,"?":0}[side]*(-1 if d["mirror"] else 1)
            parts.append(dict(x=left,y=bottom,w=w,h=h,z=-num(a["recess"],.07,3),d=num(a["depth"],.05,4),
                    type=a["kind"]+".synthesized",role="opening",plane=num(bay.get("plane",0),-10,3),angle=angle,rail=bool(guard),
                    color=bay["colors"][local] if not hidden else "#637481",frame=frame["color"],
                    bars=bars,transoms=frame["transoms"],panes=len(bars)+1,border=num(frame["thickness"],.015,.3),
                    railHeight=num(guard["height"],.3,1.8) if guard else 1,
                    railSize=num(guard["thickness"],.015,.2) if guard else .05,
                    style=guard["style"] if guard else "panel",infill=guard["color"] if guard else None,
                    bay=str(j),cell=f"{j}-{floor}",assembly=aid,rhythm=rid,element=a["frame"],
                    guard=a["guard"],inferred=hidden))
    podium=parts[0].get("relief",{}).get("podium")
    if podium:
        depth=num(podium["depth"],.01,3)
        num(podium.get("back",0),-3,0)
        scale=num(podium["scale"],.8,1)
        x0=num(podium["anchorX"],-10000,10000)*sx
        if d["mirror"]:x0=width-x0
        y0=num(podium["anchorY"],-10000,10000)*sy
        boundary=parts[0]["relief"]["base"]
        for p in parts[1:]:
            if p["y"]>=boundary:continue
            denominator=1-p.get("plane",0)*(1-scale)/depth
            if denominator<.5:raise ValueError("Invalid podium plane")
            ratio=scale/denominator
            if not .65<ratio<1.2:raise ValueError("Invalid podium perspective")
            p.update(x=x0+(p["x"]-x0)*ratio,y=y0+(p["y"]-y0)*ratio,
                     w=p["w"]*ratio,h=p["h"]*ratio,plane=depth)
            if p["x"]<0 or p["y"]<0 or p["x"]+p["w"]>width or p["y"]+p["h"]>boundary-.14*sy:
                raise ValueError("Opening crosses podium edge")
    # Occlusion completion belongs after camera selection.
    return dict(parts=parts,geometry=scene,skipped=skipped)
