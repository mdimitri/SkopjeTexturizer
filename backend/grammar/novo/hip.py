"""Cut a continuous hipped roof into planes over the edited plan, including recesses."""
from shapely import constrained_delaunay_triangles
from shapely.geometry import Polygon, Point
from shapely.geometry.polygon import orient
from ..roofs import frame_of
import numpy as np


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
