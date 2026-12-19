"""Camera-independent image features followed by projected geometry checks.

Coordinates of the frozen fields are rectified pixels. The search compares
the same physical balcony, level and wall transition across candidates.
"""
from collections import defaultdict
from copy import deepcopy
from math import hypot, radians, tan
from statistics import median

import cv2
import numpy as np
from scipy.signal import find_peaks


def read(db,key,label,geometry):
    # Existing camera-only mocks and older archives need not contain crops.
    if not geometry["wall"].get("warp"):
        return None
    import sqlite3
    try:
        row=db.execute("select crop,valid from observations where key=? and label=?",(key,label)).fetchone()
    except sqlite3.OperationalError as e:
        if "no such column" in str(e):
            return None
        raise
    if not row or not row[0] or not row[1]:
        return None
    image=cv2.imdecode(np.frombuffer(row[0],np.uint8),0)
    mask=cv2.imdecode(np.frombuffer(row[1],np.uint8),0)
    if image is None or mask is None or min(mask.shape)<16:
        return None
    return Field(image,mask,geometry)


class Field:
    def __init__(self,image,mask,geometry):
        wall=geometry["wall"]
        cam=geometry["camera"]
        ring=geometry["footprint"]
        j=wall["face"]
        a,b=ring[j],ring[(j+1)%len(ring)]
        dx,dz=b[0]-a[0],b[1]-a[1]
        length=max(.01,hypot(dx,dz))
        dx,dz=dx/length,dz/length
        x,z=cam["x"]-a[0],cam["z"]-a[1]
        self.eye=x*dx+z*dz
        self.height=cam["y"]
        self.distance=max(.1,abs(x*dz-z*dx))
        self.h,self.w=mask.shape
        self.sx=(self.w-1)/wall["width"]
        self.sy=(self.h-1)/wall["height"]
        # Occlusion and ownership edges are exclusion boundaries. Erode
        # before differentiating so an edge on a tree never supplies a vote.
        valid=(mask>0).astype(np.uint8)
        border=max(2,min(8,round(.09*min(self.sx,self.sy))))
        self.valid=cv2.erode(valid,np.ones((border*2+1,border*2+1),np.uint8),
                             borderType=cv2.BORDER_CONSTANT,borderValue=0)
        self.boundary=valid-self.valid
        gray=cv2.GaussianBlur(image.astype(np.float32),(3,3),.75)
        def edge(axis):
            grad=np.abs(cv2.Sobel(gray,cv2.CV_32F,axis,1-axis,ksize=3,scale=.25))
            return np.clip((grad-8)/42,0,1)*self.valid
        # A long horizontal ridge is distinct from an isolated window edge.
        # Build the ridge image without access to any proposed slab locations.
        self.ridges=edge(0)
        self.ridges=cv2.dilate(self.ridges,np.ones((3,1),np.uint8))*self.valid
        self.uprights=edge(1)
        support=self.valid.sum(0)
        response=self.uprights.sum(0)/np.maximum(.15*self.h,support)
        self.lines=find_peaks(response,height=.12,prominence=.06,distance=max(2,.18*self.sx))[0]
        self.profiles=[]
        depth=wall.get("evidence",{}).get("depth",[])
        # A paint boundary without a corroborating depth step is a seam,
        # not evidence for a projecting plane. No interpolation across gaps.
        step=wall["width"]/max(1,len(depth))
        for i in range(2,len(depth)-1):
            left=depth[i-2:i]
            right=depth[i:i+2]
            if None in left+right:
                continue
            delta=median(right)-median(left)
            spread=max(abs(left[1]-left[0]),abs(right[1]-right[0]))
            if abs(delta)<max(.026,1.12*spread):
                continue
            close=self.lines[abs(self.lines-i*step*self.sx)<self.sx*max(.68,1.5*step)]
            if not len(close):
                continue
            u=int(close[np.argmax(response[close])])
            if support[u]<.23*self.h:
                continue
            self.profiles.append((u/self.sx,float(delta)))
        # Retain the strongest signed edge at each image seam.
        self.profiles=list(dict(sorted(self.profiles,key=lambda p:abs(p[1]))).items())

    def plane_checks(self,model):
        zones=sorted(next((p["relief"]["strips"] for p in model if p.get("relief")),[]),
                     key=lambda q:q["x"])
        edges=[]
        for a,b in zip(zones,zones[1:]):
            dl,dr=a["projection"],b["projection"]
            if abs(dr-dl)<.28 or a.get("inferred") or b.get("inferred"):
                continue
            x=b["x"]
            # The near edge of a return is visible first.
            d=max(dl,dr)
            if d>=self.distance:
                continue
            projected=self.eye+(x-self.eye)*self.distance/(self.distance-d)
            edges.append((projected,(dr-dl)/self.distance))
        pairs=sorted((abs(u-v),i,j) for i,(u,_) in enumerate(self.profiles)
                     for j,(v,_) in enumerate(edges) if abs(u-v)<1.25)
        used=set()
        records=[dict(at=round(u,2),order="nearer" if d>0 else "farther",error=1.,
                      offset=None,matched=False) for u,d in self.profiles]
        for gap,i,j in pairs:
            if j in used or records[i]["offset"] is not None:
                continue
            used.add(j)
            u,d=self.profiles[i]
            v,z=edges[j]
            sign=d*z>0
            error=.6*min(1,gap/.85)+.4*min(1,abs(z-d)/max(.04,abs(d))) if sign else 1.
            records[i].update(error=round(error,3),matched=sign,offset=round(v-u,3))
        return records

    def slabs(self,model,shifts=(0.,)):
        rows=[p for p in model if p.get("rail") and p.get("role")=="opening" and not p.get("inferred")]
        if not rows:
            return []
        t=np.linspace(.075,.925,17)
        x=np.array([p["x"]+p["w"]*t for p in rows])
        dz=np.array([np.clip(tan(radians(p.get("angle",0)))*p["w"]*.5,
                               -p["d"]+.04,p["d"]-.04) for p in rows])
        z=np.array([p.get("plane",0)+p["d"] for p in rows])[:,None]+dz[:,None]*(1-2*t)
        f=self.distance/np.maximum(.1,self.distance-z)
        u=np.rint((self.eye+(x-self.eye)*f)*self.sx).astype(int)
        y=np.array([p["y"] for p in rows])[:,None]
        high=np.array([p.get("railHeight",1.)+.06 for p in rows])[:,None]
        observations=[]
        for shift in shifts:
            def at(vertical):
                v=np.rint(self.h-1-(self.height+(y+vertical+shift-self.height)*f)*self.sy).astype(int)
                ok=(u>=0)&(u<self.w)&(v>=0)&(v<self.h)&(f<3)
                ix=v.clip(0,self.h-1),u.clip(0,self.w-1)
                return self.ridges[ix],ok&(self.valid[ix]>0)
            lo,m=at(-.2)
            hi,n=at(.06)
            rail,r=at(high)
            ok=m&n
            strength=(.55*np.maximum(lo,hi)+.25*np.minimum(lo,hi)+.2*rail*r)*ok
            support=ok.sum(1)
            observations.append((strength.sum(1)/np.maximum(1,support),support))
        return [dict(cell=p["cell"],bay=p["bay"],support=round(int(observations[0][1][i])/len(t),3),
                 fit=[round(float(s[i]),4) if n[i]>=10 else None for s,n in observations]) for i,p in enumerate(rows)]

    def align(self,item,model):
        """One robust adjustment per independently observed stack."""
        offsets=(0.,-.36,-.24,-.12,.12,.24,.36)
        groups=defaultdict(list)
        for record in self.slabs(model,offsets):
            if None not in record["fit"]:
                groups[record["bay"]].append(record["fit"])
        moves={}
        for bay,scores in groups.items():
            if len(scores)<3:
                continue
            values=np.array(scores)
            gains=values-values[:,:1]
            k=int(np.argmax(np.median(gains,0)-np.abs(offsets)*.12))
            if (np.median(gains[:,k])>.09 and (gains[:,k]>.04).mean()>=.65
                    and np.median(values[:,k])>.31):
                moves[bay]=offsets[k]
        if not moves:
            return
        from .completion import overlaps
        fixed=[p for p in model if p.get("role")=="opening"]
        strips=next((p["relief"]["strips"] for p in model if p.get("relief")),[])
        for p in fixed:
            if not p.get("rail") or p["bay"] not in moves:
                continue
            q=dict(p,y=p["y"]+moves[p["bay"]])
            mid=q["x"]+q["w"]*.5
            top=min([s["roof"]["top"] for s in strips if s.get("roof") and s["x"]<=mid<s["x"]+s["w"]]+[(self.h-1)/self.sy])
            if (q["y"]<0 or q["y"]+q["h"]>top or p.get("locked")
                or any(overlaps(q,b) for b in fixed if b["bay"]!=p["bay"])):
                moves.pop(p["bay"])
        if not moves:
            return
        g=deepcopy(item)
        if "design" in g:
            for bay,shift in moves.items():
                station=g["design"]["stations"][int(bay)]
                offsets=station.setdefault("offsets",{})
                for k in range(station["start"],station["start"]+station["count"]):
                    offsets[str(k)]=round(offsets.get(str(k),0.)+shift,4)
        else:
            for p in g["parts"]:
                if p.get("rail"):
                    p["y"]+=moves.get(p["bay"],0.)
        return g,moves

    def describe(self,model):
        return dict(occlusionBoundaryPixels=int(self.boundary.sum()),uprights=len(self.lines),
                    planes=self.plane_checks(model),slabs=self.slabs(model))
