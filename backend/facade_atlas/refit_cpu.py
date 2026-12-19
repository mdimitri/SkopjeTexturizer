"""CPU processes generate draw lists. Only the parent owns a CUDA context."""
import math
import numpy as np
from . import cross, rules, setbacks


def intensity(color):
    return sum(int(color[j:j+2],16) for j in (1,3,5))/3


def primitives(g,geometry):
    """Project glass and rails onto the surveyed wall, including signed slab tilt.

    A rectified proxy for ranking. The viewer performs the actual 3D comparison.
    """
    out=rules.synthesize(g,geometry)
    wall=geometry["wall"]
    a=np.asarray(geometry["footprint"][wall["face"]])
    b=np.asarray(geometry["footprint"][(wall["face"]+1)%len(geometry["footprint"])])
    cam=geometry["camera"]
    along=(b-a)/wall["width"]
    loc=np.array([cam["x"],cam["z"]])-a
    cx,cy=loc@along,cam["y"]
    distance=max(1.,abs(loc[0]*along[1]-loc[1]*along[0]))
    boxes=[]
    openings=[]
    def box(x,y,w,h,tone):
        boxes.append([x,y,x+w,y+h,tone])
    relief=out["parts"][0].get("relief")
    if relief:
        floor=relief["base"]
        box(0,0,wall["width"],floor,intensity(relief["baseColor"]))
        for strip in relief["strips"]:
            box(strip["x"],floor,strip["w"],wall["height"]-floor,intensity(strip["color"]))
    for p,projected in zip(out["parts"][1:],setbacks.project(out["parts"][1:],geometry)):
        x,y,w,h=(p[k] for k in ("x","y","w","h"))
        openings.append((x+w/2,y+h/2,w,h,int(bool(p.get("rail")))))
        x,y,w,h=(projected[k] for k in ("x","y","w","h"))
        frame=intensity(p["frame"])
        glass=intensity(p["color"])
        box(x,y,w,h,glass*.8)
        ratio=distance/(distance-p["z"])
        left=max(x,cx+(x-cx)*ratio)
        bottom=max(y,cy+(y-cy)*ratio)
        right=min(x+w,cx+(x+w-cx)*ratio)
        top=min(y+h,cy+(y+h-cy)*ratio)
        if right>left and top>bottom:
            box(left,bottom,right-left,top-bottom,glass)
        border=min(.09,w*.1,h*.1)
        for u in [0,*p.get("bars",[]),1]:
            box(x+u*(w-border),y,border,h,frame)
        for v in [0,*p.get("transoms",[]),1]:
            box(x,y+v*(h-border),w,border,frame)
        if p.get("fascia"):
            box(x,y+h*.82,w,h*.18,intensity(p["fascia"]))
        if p.get("rail"):
            x,y,w,h=(p[k] for k in ("x","y","w","h"))
            delta=min(p["d"]-.04,abs(math.tan(math.radians(p["angle"])))*w/2)
            delta=math.copysign(delta,p["angle"])
            count=6 if abs(delta)>.02 else 1
            for j in range(count):
                front=p["d"]+p.get("plane",0)+delta*(1-(2*j+1)/count)
                factor=distance/max(.5*distance,distance-front)
                x0=cx+(x+w*j/count-cx)*factor
                y0=cy+(y-cy)*factor
                span=w*factor/count
                high=p["railHeight"]*factor
                box(x0,y0-.2,span,.26,frame)
                if p["style"]!="pickets":
                    box(x0,y0,span,high*(.56 if p["style"]=="horizontal" else .95),intensity(p["infill"]))
                else:
                    for t in range(math.ceil(span/.16)):
                        box(x0+t*.16,y0,.045,high,65)
                box(x0,y0+high,span,.07,64)
    return boxes,len(openings),out["skipped"],intensity(g["design"]["wallColor"]),openings


def candidate(base,other,ref,geometry,tones):
    try:
        g=cross.transfer(base,other,ref,geometry,tones)
        if not g or g==base:
            return
        plan=primitives(g,geometry)
        if not plan[1] or len(plan[0])>30000:
            return
        return g,plan,ref
    except (ValueError,IndexError,ZeroDivisionError):
        return



def build_batch(args):
    chosen, donors, geometry, tones = args
    return [candidate(chosen, source, ref, geometry, tones) for source,ref in donors]
