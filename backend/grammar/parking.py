"""Meter-based curb widening and courtyard parking. Never count an unplaced stall."""
from math import atan2, ceil, hypot, sqrt, cos, sin
import numpy as np
import shapely as sh
from shapely.geometry import Polygon
from shapely.ops import unary_union
from .commons import frame
from .cancellation import checkpoint


def floor_area(housing):
    # Integrate the union at each floor band so nested tower/podium volumes count once.
    volumes=[(Polygon(b.footprint_local).buffer(0),max(1,round(b.levels or b.height/3))) for b in housing]
    area=0
    last=0
    for top in sorted({n for _,n in volumes}):
        area+=unary_union([p for p,n in volumes if n>=top]).area*(top-last)
        last=top
    return area


def demand(buildings, opts):
    area=floor_area(opts.get("housing",buildings))
    # State Statistical Office, Census 2021, City of Skopje, T-01 and T-22.
    # Gross envelope to usable residential area is a design assumption.
    people_per_household=526502/171171
    area_per_household=14005920/171171
    households=area*.8/area_per_household
    residents=round(households*people_per_household)
    ratio=opts.get("parking_ratio")
    return dict(residents=residents,ratio=ratio,requested=ceil(residents*ratio-1e-9) if ratio is not None else opts["parking"],
                provided=0,lanes=0,lots=0,diagonal=0,central=0,households=round(households),net_fraction=.8,
                people_per_household=round(people_per_household,3),
                usable_m2_per_household=round(area_per_household,2))


def selection_stats(buildings,opts,site):
    """Treat annexes and stepped volumes as one building. Allocate each pad once."""
    groups={}
    for b in buildings:
        key=b.id.partition("#")[0].partition("-annex-")[0]
        groups.setdefault(key,[]).append(b)
    housing={b.id for b in opts.get("housing",buildings)}
    info=site.get("parking_summary") or demand(buildings,opts)
    stats=[]
    for group in groups.values():
        stats.append(dict(ids=[b.id for b in group],gross_m2=round(floor_area(group),2),
                          residential=group[0].id in housing,provided=0))
    def apportion(total,weights):
        # Largest remainders preserve the rounded site totals across arbitrary selections.
        weights=np.asarray(weights,float)
        if not weights.sum():
            return [0]*len(stats)
        raw=total*weights/weights.sum()
        counts=np.floor(raw).astype(int)
        counts[np.argsort(counts-raw,kind="stable")[:total-int(counts.sum())]]+=1
        return counts.tolist()
    residents=apportion(info["residents"],[s["gross_m2"] if s["residential"] else 0 for s in stats])
    requests=apportion(info["requested"],residents)
    for s,n,r in zip(stats,residents,requests):
        s.update(residents=n,requested=r)
    pads=[p[:2] for p,(name,_) in zip(site.get("furniture",[]),site.get("parts",[])) if name=="parking pad"]
    if pads and sum(requests):
        footprints=[unary_union([Polygon(b.footprint_local).buffer(0) for b in group])
                    for group in groups.values()]
        available=np.array(requests)
        for start in range(0,len(pads),128):
            checkpoint()
            pts=sh.points(pads[start:start+128])
            distances=sh.distance(pts[:,None],np.asarray(footprints)[None,:])
            for row in distances:
                row[available<=0]=np.inf
                i=int(row.argmin())
                if np.isfinite(row[i]):
                    available[i]-=1
                    stats[i]["provided"]+=1
    return stats


def allocate(site, info, inner, street, solid, paving, opts):
    put=frame(site)
    walk=opts["walk"]
    site["parking"]=[]
    site["parking_groups"]=[]
    if not info["requested"]:
        return Polygon(),paving,street
    # Keep pedestrian links, plazas and approaches clear. Reroute only the curb pavement.
    curb=street.buffer(walk+.08)
    from shapely.geometry import LineString
    protected=unary_union([solid.buffer(.85),paving.difference(curb),
                            *[LineString(line).buffer(walk*.6) for line in site.get("pedestrian_links",[])],
                            *[Polygon(r[0]).buffer(.6) for r in site.get("plazas",[])]])
    sh.prepare(protected)
    envelope=inner.buffer(.3)
    sh.prepare(envelope)
    sh.prepare(street)
    edges=[]
    for poly in sh.get_parts(street):
        if poly.geom_type!="Polygon":
            continue
        for ring in [poly.exterior,*poly.interiors]:
            for n in range(0,int(ring.length),5):
                p=ring.interpolate(n)
                l,r=ring.interpolate(max(0,n-2)),ring.interpolate(n+2)
                dx,dy=r.x-l.x,r.y-l.y
                length=hypot(dx,dy)
                if length<1:
                    continue
                dx,dy=dx/length,dy/length
                for sign in (-1,1):
                    u,v=-dy*sign,dx*sign
                    if not street.contains(sh.Point(p.x-u,p.y-v)) or street.contains(sh.Point(p.x+u,p.y+v)):
                        continue
                    if opts.get("urban_grid") and abs(p.y)<=(opts["median"]+opts["boulevard"])/2+.2:
                        continue
                    edges.append((p.x,p.y,dx,dy,u,v))
    areas=[]
    occupied=[]
    # Interleave street sectors. Try a short lay-by first, then larger courts with a
    # central 6 m aisle perpendicular to the street and a clear turning apron.
    if edges:
        centres=sh.get_coordinates(sh.centroid(sh.get_parts(solid)))
        ranked={}
        for edge in edges:
            dist=np.sum((centres-edge[:2])**2,axis=1)
            ranked.setdefault(int(dist.argmin()),[]).append((float(dist.min()),edge))
        groups=[sorted(v) for v in ranked.values()]
        edges=[g[j][1] for j in range(max(map(len,groups))) for g in groups if j<len(g)]
    extensions=[]
    # Fit straight curb runs before trying isolated parallel stalls. The reference
    # edge is the old curb. Positive local y points away from the carriageway.
    for kind in ("central","diagonal","lane","lot","extra","single"):
        target=max(1,min(6,info["requested"]//24))
        for i,(x,y,dx,dy,u,v) in enumerate(edges):
            if i%32==0:
                checkpoint()
            need=info["requested"]-info["provided"]
            if not need:
                break
            if kind in ("central","diagonal") and (need<3 or info[kind]>=target):
                break
            if kind=="lane" and info["lanes"]>=max(1,min(5,len(groups)//4)):
                break
            if kind=="lot" and need<4:
                continue
            def pt(a,b):
                return x+dx*a+u*b,y+dy*a+v*b
            def rect(a,b,c,d):
                return Polygon([pt(a,b),pt(c,b),pt(c,d),pt(a,d)])
            if kind in ("central","diagonal"):
                central=kind=="central"
                # 45 degree envelope: perpendicular depth (L+W)/sqrt(2);
                # pitch measured along the curb is W/sin(45).
                pitch=2.6*sqrt(2)
                band=5.6
                count=min(6,need)
                half=((count-1)*pitch+band)/2+.45
                # Check both ends, excluding junctions, curved corners and crossings.
                if not street.covers(rect(-half-4,-2,half+4,-.25)):
                    continue
                if street.intersects(rect(-half-4,.2,half+4,.45)):
                    continue
                existing=next((w for w in (6.,5.,4.5,4.,3.,2.)
                               if street.covers(rect(-half-4,-w+.03,half+4,-.2))),2.)
                # Use the existing road for the first aisle. Flare the opposite lane
                # beyond the island and merge it back at each end.
                aisle=4.5 if central else 6.
                start=max(0.,aisle-existing)
                end=start+band
                depth=end+(aisle if central else 0)
                taper=9 if central else 4
                reserve=rect(-half-taper,-existing,half+taper,depth+walk)
                if (not inner.covers(rect(-half-taper,.1,half+taper,depth+walk))
                    or street.intersects(rect(-half-taper,.3,half+taper,depth))
                    or protected.intersects(reserve)
                    or any(p.intersects(reserve) for p in occupied)):
                    continue
                extended=Polygon([pt(-half-taper,-.15),pt(half+taper,-.15),
                                  pt(half,depth),pt(-half,depth)])
                extensions.append(extended)
                occupied.append(reserve)
                zone=rect(-half,start,half,end)
                areas.append(zone)
                info[kind]+=1
                info["lanes"]+=1
                info["provided"]+=count
                site["parking_groups"].append(dict(kind=kind,spaces=count,entry=[x,y],
                    angle=45,aisle=aisle,width=existing+depth,band=band))
                # Right-hand approach. Changing the curb side reverses the slant.
                sign=1 if dx*v-dy*u>0 else -1
                angle=atan2(dy,dx)-sign*np.pi/4
                for k in range(count):
                    px,py=pt((k-(count-1)/2)*pitch,start+band/2)
                    put("parking pad","concrete",px,py,4.94,2.54,.012,-.014,angle)
                    for side in (-1,1):
                        put("bay stripe","paint",px-side*1.27*sin(angle),
                            py+side*1.27*cos(angle),4.96,.07,.009,0,angle)
                    put("parking edge","paint",px-2.46*cos(angle),py-2.46*sin(angle),
                        .08,2.54,.009,0,angle)
                continue
            lot=kind=="lot"
            for count in ([min(12,need//2*2),4] if lot else [min(3,need),2] if kind!="single" else [1]):
                if count>need:
                    continue
                half=8 if lot else count*3+.4
                depth=4+count/2*2.6 if lot else 2.55
                # A perpendicular lot has a narrower entry throat than its rows.
                if lot:
                    zone=rect(-half,1.8,half,depth).union(rect(-3,-.25,3,2))
                else:
                    zone=rect(-half,-.25,half,depth)
                if not zone.intersects(street) or not envelope.covers(zone):
                    continue
                if street.intersects(rect(-half,.45 if not lot else 1.8,half,depth)):
                    continue
                reserve=rect(-half-.3,.1,half+.3,depth+walk)
                if protected.intersects(reserve) or any(p.intersects(reserve) for p in occupied):
                    continue
                if not street.covers(rect(-2.2,-1,2.2,-.4)):
                    continue
                occupied.append(reserve)
                areas.append(zone)
                site["parking_groups"].append(dict(kind="lot" if lot else "lane",spaces=count,entry=[x,y]))
                info["provided"]+=count
                info["lots" if lot else "lanes"]+=1
                angle=atan2(dy,dx)
                for k in range(count):
                    if lot:
                        a=(-1 if k%2 else 1)*5.5
                        b=1.8+(k//2+.5)*2.6
                        length,width=5,2.6
                    else:
                        a=(k-(count-1)/2)*6
                        b=1.3
                        length,width=6,2.45
                    put("parking pad","concrete",*pt(a,b),length-.06,width-.06,.012,-.014,angle)
                    if lot:
                        for side in (-1,1):
                            put("bay stripe","paint",*pt(a,b+side*1.25),4.9,.09,.009,0,angle)
                    else:
                        for side in (-1,1):
                            put("bay stripe","paint",*pt(a+side*2.94,b),.09,2.35,.009,0,angle)
                    if lot:
                        put("parking edge","paint",*pt(a+np.sign(a)*2.44,b),.09,width-.12,.009,0,angle)
                    else:
                        put("parking edge","paint",*pt(a,b+width/2-.06),length-.12,.09,.009,0,angle)
                break
    area=unary_union(areas)
    for p in sh.get_parts(area):
        site["parking"].append([list(p.exterior.coords),*[list(h.coords) for h in p.interiors]])
    if extensions:
        street=street.union(unary_union(extensions))
    bypass=unary_union([area,*extensions]).buffer(walk,quad_segs=2).intersection(inner).difference(street.union(solid))
    return area,paving.union(bypass).difference(area.union(street)),street
