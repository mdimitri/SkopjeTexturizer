"""Pedestrian streets between facing edges, with paved meeting spaces and crossings."""
from math import atan2

import numpy as np
import shapely as sh
from shapely.geometry import LineString
from shapely.ops import nearest_points

from .commons import frame
from .cancellation import report


def rounded_court(shape,free,center,width):
    """Fillet both sides of the boundary. Never clip a smoothed return back to a corner."""
    from shapely.geometry.polygon import orient

    def gentle(ring):
        coords=np.asarray(ring.coords)[:-1]
        step=np.roll(coords,-1,axis=0)-coords
        old=np.roll(step,1,axis=0)
        turn=np.arctan2(old[:,0]*step[:,1]-old[:,1]*step[:,0],(old*step).sum(1))
        # Paving is on the left on both oriented boundary types. A right turn
        # is re-entrant. Sampled curves get a small angular tolerance.
        return (turn>=-np.pi/15).all()

    for radius in (min(2.4,max(1.5,width*.8)),1.1):
        # Clip before the final inward offset so new building/road corners
        # receive the same radius as returns on the pedestrian network.
        expanded=shape.buffer(radius,quad_segs=12)
        for margin in (radius*.5,0):
            patch=expanded.intersection(free.buffer(margin,quad_segs=12) if margin else free)
            patch=patch.buffer(-radius,quad_segs=12)
            patch=patch.buffer(-.85,quad_segs=12).buffer(.85,quad_segs=12)
            for s in sh.get_parts(patch):
                if s.area<24 or not s.contains(center) or not free.covers(s):
                    continue
                court=orient(s,sign=1)
                if all(gentle(ring) for ring in [court.exterior,*court.interiors]):
                    return court
    return None


def frontage_court(center, fronts, approaches, free, reach, width):
    """Sweep from the meeting point to the visible span of each facade.

    A route widens at the entrance. Facing edges, corners and crossings determine
    the boundary of the court. The inset removes thin leftover slivers.
    """
    from shapely.geometry import MultiPoint
    # The common landing is aligned to the directions of the links.
    anchors=[]
    for route in approaches:
        q=route.interpolate(min(route.length,reach))
        dx=(q.x-center.x)/max(.01,center.distance(q))
        dy=(q.y-center.y)/max(.01,center.distance(q))
        anchors.extend([(center.x+s*dy*reach*.52,center.y-s*dx*reach*.52) for s in (-1,1)])
        anchors.append(q.coords[0])
    half=min(reach,max(width,reach*.32))
    landing=MultiPoint(anchors).convex_hull.buffer(half*.56,quad_segs=1)
    zones=[landing]
    for body,route in zip(fronts,approaches):
        # Trace the actual frontage on both sides of the meeting point. Continue
        # around visible returns, stopping where the wall occludes the pavement.
        ring=body.exterior
        at=ring.project(route.boundary.geoms[-1])
        for sign in (-1,1):
            previous=ring.interpolate(at)
            for d in np.arange(2,reach+2,2):
                q=ring.interpolate((at+sign*d)%ring.length)
                if center.distance(q)>reach*1.65 or LineString([center,q]).intersection(body).length>.12:
                    break
                edge=LineString([previous,q])
                apron=edge.buffer(half,quad_segs=1)
                zones.append(apron)
                zones.append(MultiPoint([center,previous,q]).convex_hull.buffer(width*.7,quad_segs=1))
                previous=q
    for route in approaches:
        zones.append(route.buffer(max(width*.8,half*.56),quad_segs=1))
    return rounded_court(sh.union_all(zones),free,center,width)


def furnish(square,links,width,put):
    from math import cos,sin,ceil
    # Inset the perimeter and orient each seat to its local tangent. Keep the
    # axes clear and face the seat inward, including around a concave return.
    axis=sh.union_all([l.buffer(max(1.05,width*.48)) for l in links if l.intersects(square)])
    seating=square.difference(axis)
    placed=[]
    for island in sh.get_parts(square.buffer(-1.65,join_style=2)):
        if island.is_empty or island.geom_type!="Polygon":
            continue
        ring=island.exterior
        count=max(1,ceil(ring.length/3.4))
        for t in (np.arange(count)+.5)*ring.length/count:
            spot=ring.interpolate(t)
            if not seating.covers(spot.buffer(1.21)) or any(spot.distance(o)<4.8 for o in placed):
                continue
            placed.append(spot)
            a=ring.interpolate((t-1)%ring.length)
            b=ring.interpolate((t+1)%ring.length)
            angle=atan2(b.y-a.y,b.x-a.x)
            sign=-1 if ring.is_ccw else 1
            def piece(tag,mat,x,y,w,d,h,z):
                put(tag,mat,spot.x+x*cos(angle)-y*sin(angle),spot.y+x*sin(angle)+y*cos(angle),w,d,h,z,angle)
            if len(placed)%3:
                piece("plaza seat","timber",0,0,2.1,.52,.11,.4)
                piece("bench back","timber",0,sign*.23,2.1,.08,.36,.53)
                for x in (-.77,.77):
                    piece("bench support","steel",x,0,.1,.42,.4,0)
            else:
                piece("plaza planter","brick",0,0,1.5,1.1,.53,0)
                piece("shrub","turf",0,0,1.35,.96,.46,.53)
            if len(placed)>=max(3,min(14,int(square.area/32))):
                return


def connect(site,solid,inner,street,opts):
    width=opts["walk"]
    put=frame(site)
    # Merge touching podiums and their towers into a single walking destination.
    bodies=list(sh.get_parts(solid))
    paths=[street.buffer(width,quad_segs=2).intersection(inner)]
    if not bodies:
        return paths
    tree=sh.STRtree(bodies)
    centres=sh.get_coordinates(sh.point_on_surface(bodies))
    parent=list(range(len(bodies)))
    def root(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]]
            i=parent[i]
        return i

    edges=[]
    for i,p in enumerate(bodies):
        report("Connecting pedestrian streets",i,len(bodies))
        # Prefer mid-frontage connections. Nearest points alone tend to link corners.
        for j in tree.query(p,predicate="dwithin",distance=72):
            if j<=i:
                continue
            q=bodies[j]
            sight=LineString([centres[i],centres[j]])
            segments=sh.get_parts(sight.difference(p.union(q)))
            line=next((s for s in segments if s.distance(p)<.01 and s.distance(q)<.01),None)
            if line is None:
                line=LineString(nearest_points(p,q))
            if line.length<.2 or any(k!=i and k!=j for k in tree.query(line.buffer(width*.5),predicate="intersects")):
                continue
            cost=line.length+line.intersection(street).length*1.6
            edges.append((cost,i,int(j),line))
    degree=[0]*len(bodies)
    links=[]
    crossings=[]
    crossing_centres=[]
    for cost,i,j,line in sorted(edges,key=lambda edge:edge[:3]):
        ri,rj=root(i),root(j)
        primary=ri!=rj
        # A connected graph alone may leave just one crossing on a long boulevard.
        # Add nearby opposite frontages when the previous crossing is a long walk away.
        segments=[s for s in sh.get_parts(line.intersection(street))
                  if s.geom_type=="LineString" and s.length>=2]
        centres_on_road=[s.interpolate(.5,normalized=True) for s in segments]
        supplement=(line.length<56 and centres_on_road and
                    all(p.distance(q)>=55 for p in centres_on_road for q in crossing_centres))
        if not primary and not supplement and (cost>38 or min(degree[i],degree[j])>=opts["links"]):
            continue
        crossing_centres.extend(centres_on_road)
        parent[ri]=rj
        degree[i]+=1
        degree[j]+=1
        links.append(line)
        paths.append(line.buffer(width*(.78 if primary else .54),quad_segs=2))
        for seg in segments:
            a,b=seg.coords[0],seg.coords[-1]
            angle=atan2(b[1]-a[1],b[0]-a[0])
            crossings.append([list(a),list(b)])
            for t in np.arange(.45,seg.length-.2,.82):
                pt=seg.interpolate(t)
                if street.contains(pt.buffer(1.05)):
                    put("crossing","paint",pt.x,pt.y,.38,2.1,.012,-.026,angle)
    # Connect each component to the continuous perimeter pavement.
    access=street
    connected=set()
    for _,i in sorted((p.distance(access),i) for i,p in enumerate(bodies)):
        if root(i) in connected:
            continue
        connected.add(root(i))
        a,b=nearest_points(bodies[i],access)
        paths.append(LineString([a,b]).buffer(width*.6))
    # Search along the actual routes, including the flanks of wide courtyards.
    free=inner.difference(street.buffer(.65).union(solid.buffer(.85)))
    squares=[]
    count=max(2,min(24,(len(bodies)+2)//3))
    extent=float(opts["plaza"] or 16)
    candidates=[]
    for line in links:
        for section in sh.get_parts(line.intersection(free)):
            if section.length>3:
                candidates.append(section.interpolate(.5,normalized=True))
        for t in (.5,.25,.75):
            candidates.append(line.interpolate(t,normalized=True))
    # Include side courts where the direct link is squeezed between close blocks.
    for body in bodies:
        for edge in sh.get_parts(body.buffer(min(9,extent*.6),quad_segs=2).boundary.intersection(free)):
            if edge.length>6:
                candidates.extend(edge.interpolate(t) for t in np.arange(3,edge.length,12))
    for poly in sh.get_parts(free):
        if poly.area>50:
            candidates.append(poly.representative_point())
    if candidates and len(bodies)>1:
        pts=np.array(candidates)
        nearby=np.bincount(tree.query(pts,predicate="dwithin",distance=32)[0],minlength=len(pts))
        radius=sh.distance(pts,free.boundary)
        merit=np.minimum(radius,extent)+np.minimum(nearby,5)*2
        eligible=(radius>=1.6)&(nearby>=2)&sh.contains(free,pts)
        while eligible.any():
            idx=np.argmax(np.where(eligible,merit,-np.inf))
            eligible[idx]=False
            p=pts[idx]
            if radius[idx]<1.6 or nearby[idx]<2 or not free.contains(p):
                continue
            if any(p.distance(s)<max(12,extent) for s in squares):
                continue
            approaches=[]
            fronts=[]
            for k in sorted(tree.query(p,predicate="dwithin",distance=36),key=lambda k:p.distance(bodies[k]))[:8]:
                end=nearest_points(p,bodies[k])[1]
                route=LineString([p,end])
                if route.intersects(street) or any(t!=k for t in tree.query(route,predicate="intersects")):
                    continue
                approaches.append(route)
                fronts.append(bodies[k])
                if len(approaches)==4:
                    break
            if len(approaches)==1:
                connected_crossing=False
                # A lane may bisect every gap. Connect to an existing marked crossing
                # on this side rather than sending new paths across traffic.
                for link in sorted(links,key=p.distance):
                    if p.distance(link)>32:
                        break
                    dry=link.intersection(free)
                    if dry.is_empty or not link.intersects(street):
                        continue
                    target=nearest_points(p,dry)[1]
                    route=LineString([p,target])
                    if route.length<.1 or (not route.intersects(street) and not route.intersects(solid)):
                        if route.length>.1:
                            approaches.append(route)
                        connected_crossing=True
                        break
                if not connected_crossing:
                    continue
            if not approaches:
                continue
            square=frontage_court(p,fronts,approaches,free,extent,width)
            if square is None or square.distance(solid)>=2 or any(square.distance(s)<2 for s in squares):
                continue
            # Prefer unserved frontage groups over a second court on one block.
            distances=sh.distance(pts,square)
            eligible &= distances>=max(12,extent)
            merit-=np.maximum(0,1-distances/85)*14
            squares.append(square)
            paths.append(square)
            for route in approaches:
                links.append(route)
                paths.append(route.buffer(max(width*.75,1.3)))
            if len(squares)>=count:
                break
    for square in squares:
        furnish(square,links,width,put)
    site["plazas"]=[[list(s.exterior.coords),*[list(r.coords) for r in s.interiors]] for s in squares]
    site["crossings"]=crossings
    site["pedestrian_links"]=[list(line.coords) for line in links]
    return paths
