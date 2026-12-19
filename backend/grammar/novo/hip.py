"""Cut a continuous hipped roof into planes over the edited plan, including recesses."""
from shapely import constrained_delaunay_triangles
from shapely.geometry import Polygon, Point
from shapely.geometry.polygon import orient
from ..roofs import frame_of
import numpy as np


def extensions(plan, rule, height):
    """Rebuild roofs of added wings after placement, in world coordinates."""
    from shapely.ops import unary_union
    from ..compose import stand
    if not plan["add"] or rule["type"]=="flat":
        return []
    body=unary_union([Polygon(t) for t in plan["add"]])
    out=[]
    for wing in getattr(body,"geoms",[body]):
        if wing.area<5 or wing.geom_type!="Polygon" or wing.interiors:
            continue
        if rule["type"]=="canopy":
            # Keep the forecourt open. Cover the slab edge and support the
            # apron with columns inside its own perimeter.
            inset=wing.buffer(-.85)
            posts=[]
            if not inset.is_empty:
                from shapely.ops import polylabel
                for region in getattr(inset,"geoms",[inset]):
                    if region.geom_type!="Polygon":continue
                    for x,y in list(region.exterior.coords)[:-1]:
                        if all((x-u)**2+(y-v)**2>36 for u,v in posts):
                            posts.append((x,y))
                    if not posts:
                        posts.append(list(polylabel(region,tolerance=.2).coords)[0])
            out.append(dict(posts=posts,edge=rule["edge"],finish=rule["finish"],
                            outline=list(wing.exterior.coords),color=plan["cap"]))
            continue
        ring=list(orient(wing).exterior.coords)[:-1]
        prism=stand(ring,height,1,"extension")
        if not prism.facades:continue
        face,_,u0,u1,v0,v1=frame_of(prism)
        if min(u1-u0,v1-v0)<1:continue
        if rule["type"]=="hip":
            # Stop at the party wall. A global overhang would penetrate the host.
            cover=mesh(prism,min(rule["pitch"],2.6/min(u1-u0,v1-v0)),0,plan["cap"])
            if cover:out.append(cover)
            continue
        along=(np.array(face.p1)-face.p0)/face.length
        inward=-np.array(face.normal)
        count=max(1,round((u1-u0)/rule["span"]))
        step=(u1-u0)/count
        for i in range(count):
            cen=np.array(face.p0)+along*(u0+step*(i+.5))+inward*(v0+v1)/2
            w,d=step*.55,min(6,(v1-v0)*.62)
            if w<4 or d<3:continue
            corners=[cen+x*along*w/2+z*inward*d/2 for x,z in [(-1,-1),(1,-1),(1,1),(-1,1)]]
            if not wing.contains(Polygon(corners).buffer(.48)):continue
            out.append(dict(center=cen.tolist(),axis=along.tolist(),size=[w,rule["height"],d],
                            finish=rule["finish"],color=plan["cap"]))
    return out


def mesh(block, pitch, overhang, color):
    face, _, x0, x1, z0, z1 = frame_of(block)
    along = (np.array(face.p1) - face.p0) / face.length
    inward = -np.array(face.normal)
    origin = np.array(face.p0) + along*(x0-overhang) + inward*(z0-overhang)
    w, d = x1-x0+2*overhang, z1-z0+2*overhang
    points = np.array(block.footprint_local)-origin
    body = Polygon(np.column_stack((points@along,points@inward))).buffer(overhang,join_style=2)
    if body.geom_type != "Polygon":
        return None
    h = min(w,d)*.5
    a,b,c,e = (0,0),(w,0),(w,d),(0,d)
    f,g,j,k = (h,h),(w-h,h),(w-h,d-h),(h,d-h)
    planes = [[a,b,g,f],[b,c,j,g],[c,e,k,j],[e,a,f,k]]
    xyz=[]
    def vertex(pt,base=False):
        x,z=pt
        p=origin+along*x+inward*z
        y=-.03 if base else .12+2*pitch*max(0,min(x,z,w-x,d-z))
        return [float(p[0]),block.height+y,float(-p[1])]
    for plane in planes:
        cut=body.intersection(Polygon(plane))
        if cut.area < .00001:continue
        for tri in constrained_delaunay_triangles(cut).geoms:
            for pt in list(orient(tri).exterior.coords)[:3]:
                xyz.extend(vertex(pt))
        for line in getattr(cut,"geoms",[cut]):
            if line.geom_type!="Polygon":continue
            pts=list(orient(line).exterior.coords)
            for u,v in zip(pts,pts[1:]):
                mid=((u[0]+v[0])/2,(u[1]+v[1])/2)
                if body.boundary.distance(Point(mid))>1e-6:continue
                xyz.extend(vertex(u,True)+vertex(v,True)+vertex(v))
                xyz.extend(vertex(u,True)+vertex(v)+vertex(u))
    return dict(xyz=xyz,color=color) if xyz else None
