"""Refine individual bays independently of the global floor grammar.

All measurements here are in rectified pixels until emitted in wall metres.
Material estimates exclude detected openings. Unowned pixels never supply colour.
"""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import numpy as np
from scipy.ndimage import gaussian_filter1d, uniform_filter1d
from scipy.signal import find_peaks
from .architecture import runs,paint,median
from .facade_regions import labels


class Survey:
    def __init__(self,crop,valid,geometry,candidate):
        self.wall=wall=geometry['wall']
        self.camera=geometry["camera"]
        a=np.array(geometry["footprint"][wall["face"]])
        unit=(np.array(geometry["footprint"][(wall["face"]+1)%len(geometry["footprint"])])-a)/wall["width"]
        self.eye=float((np.array([self.camera["x"],self.camera["z"]])-a)@unit)
        # Existing transverse footprint corners bound a possible side reveal.
        plan=(np.asarray(geometry["footprint"])-a)@np.column_stack([unit,unit[::-1]*[1,-1]])
        self.return_depth=min([abs(p[1]) for p in plan if abs(p[1])>1.5]+[9.])
        self.v=valid
        self.rgb=crop[:,:,::-1]
        self.g=crop.mean(2).astype(np.float32)
        self.h,self.w=valid.shape
        self.sx,self.sy=self.w/wall['width'],self.h/wall['height']
        self.pitch=candidate["pitch"]*self.sy
        self.label=labels(wall,valid)
        self.open=(self.label==3)|(self.label==7)
        self.panel=candidate["relief"]
        self.parts=candidate["parts"]
        self.details=self.panel["details"]=[]
        self.edges()
        self.tall=self.h/self.pitch>10.5
        self.end=self.h-round(self.panel["base"]*self.sy)
        self.color_base=self.tone(0,self.w,0,self.end,65,True)
        self.old=list(self.parts)
        self.glass=False
        self.limit=self.w
        # Quarantine a possible neighbouring wing only when there is a tall
        # seam, a large persistent colour step, a different opening density,
        # and a one-sided field of terraces. Preserve the underlying OSM edge.
        for x in self.xedges:
            if x<.55*self.w or x>self.w-3*self.sx or self.strength[x]<28:continue
            if (self.label[:,:x]==7).mean()<.045 or (self.label[:,x:]==7).mean()>.02:continue
            left=self.g[:,x-round(3*self.sx):x]
            right=self.g[:,x:x+round(3*self.sx)]
            keep=self.v[:,x-1]&self.v[:,x+1]
            if keep.mean()<.45:continue
            jump=np.median(right[keep],1)-np.median(left[keep],1)
            if np.mean(jump>44)>.61 and abs(self.density[x:].mean()-self.density[:x].mean())>.05:
                self.limit=int(x)
                self.panel["uncertainFrom"]=float(x/self.sx)
                break

    def edges(self):
        v,g=self.v,self.g
        ok=v[:,2:]&v[:,:-2]
        dx=np.abs(g[:,2:]-g[:,:-2])
        self.strength=np.pad(gaussian_filter1d((np.minimum(45,dx)*ok).sum(0)/
             np.maximum(.35*self.h,ok.sum(0)),max(.85,self.sx*.05)),1)
        self.xedges=find_peaks(self.strength,prominence=4,distance=max(2,self.sx*.36))[0]
        self.dy=np.pad(np.abs(g[2:]-g[:-2])*(v[2:]&v[:-2]),((1,1),(0,0)))
        self.dx=np.pad(dx*ok,((0,0),(1,1)))
        self.support=self.v.sum(0)
        self.density=uniform_filter1d(self.open.sum(0)/np.maximum(self.support,self.h*.37),
                                       max(3,round(self.sx*.22)))
        self.tracks=runs(self.density>.17,round(.16*self.sx),.46*self.sx)

    def tone(self,a,b,t,u,percent=50,solid=False):
        box=np.s_[max(0,int(t)):int(u),max(0,int(a)):int(b)]
        mask=self.v[box]
        if solid:
            mask=mask&~self.open[box]
        pixels=self.rgb[box][mask]
        if len(pixels)<4:
            return None
        # Select a representative observed colour to retain hue in shadow.
        values=pixels[::max(1,len(pixels)//5000)].astype(float)
        y=values.mean(1)
        mid=np.percentile(y,percent)
        return paint(np.median(values[abs(y-mid)<=max(6,np.std(y)*.42)],0)
                     if np.min(abs(y-mid))<=max(6,np.std(y)*.42) else values[np.argmin(abs(y-mid))])

    def detail(self,kind,l,r,t,u,d,color,z=0,**data):
        if r-l<.5 or u-t<.45 or not color or len(self.details)>=320:
            return
        # Reproject the measured front from the rectification plane to its
        # actual depth. Otherwise close-up roof details drift above the sky.
        distance=self.wall.get("evidence",{}).get("distance",0)
        if kind in ("dormer","hip","awning","cornice","hood") and distance>2*d:
            factor=1-(z+d)/distance
            x0,y0=self.eye*self.sx,self.h-self.camera["y"]*self.sy
            l,r=x0+(l-x0)*factor,x0+(r-x0)*factor
            t,u=y0+(t-y0)*factor,y0+(u-y0)*factor
        self.details.append(dict(kind=kind,x=round(float(l/self.sx),4),w=round(float((r-l)/self.sx),4),
            y=round(float((self.h-u)/self.sy),4),h=round(float((u-t)/self.sy),4),
            d=round(float(d),4),z=round(float(z),4),color=color,estimated=True,**data))

    def snap(self,x,r=.32):
        choices=self.xedges[abs(self.xedges-x)<self.sx*r]
        return int(max(choices,key=lambda p:self.strength[p]-abs(p-x)*1.25,default=x))

    def spans(self,a,b):
        support=self.open[:,a:b].mean(1)
        return runs(support>.32,2,max(4,.25*self.pitch))

    def aperture(self,a,b,top,bot,rail=False,depth=.16,key="local",ground=False,**extra):
        a,b=max(0,int(a)),min(self.w,int(b))
        t,u=max(0,int(top)),min(self.h,int(bot))
        if (b-a)<.39*self.sx or (u-t)<.35*self.sy or (b-a)>10*self.sx or (u-t)>9*self.sy:
            return
        if self.v[t:u,a:b].mean()<.48:
            return
        shade=self.tone(a,b,t,u,30)
        if not shade:return
        bay=f"{key}-{a}"
        color=self.tone(a,b,t,u,78)
        p=dict(x=a/self.sx,y=(self.h-u)/self.sy,w=(b-a)/self.sx,h=(u-t)/self.sy,
               role="opening",type="ground.glazing" if ground else "balcony.local" if rail else "window.local",
               bay=bay,cell=f"{bay}-{t}",color=shade,frame=color,angle=0.,d=depth if rail else .08,
               z=-.82 if rail else -.18,panes=max(1,round((b-a)/self.sx/.88)),rail=bool(rail))
        if rail:
            p.update(style="horizontal",railHeight=min(1.,.33*self.pitch/self.sy),
                     infill=self.tone(a,b,u-.21*self.pitch,u,65) or color,
                     railEvidence="local aperture, slab or guard pattern")
        p.update(extra)
        return p

    def replace(self,items):
        if not items:return
        def conflict(q):
            for p in items:
                x=min(q["x"]+q["w"],p["x"]+p["w"])-max(q["x"],p["x"])
                y=min(q["y"]+q["h"],p["y"]+p["h"])-max(q["y"],p["y"])
                if x>.28*min(q["w"],p["w"]) and y>.22*min(q["h"],p["h"]):
                    return True
            return False
        self.parts[:]=[p for p in self.parts if not conflict(p)]+items

    def storefront(self):
        # Wide, aligned glazing clusters separated by narrow full-height piers.
        s=self.sx
        series=[(a,b,self.spans(a,b)) for a,b in self.tracks if b-a>1.12*s]
        rows=[(a,b,q) for a,b,q in series if 2<=len(q)<=3 and q[0][1]-q[0][0]>.4*self.pitch]
        if len(rows)<3 or self.wall["height"]>11 or sum(b-a for a,b,_ in rows)<.43*self.w:
            return
        if np.std([q[0][0] for _,_,q in rows])>.19*self.pitch:
            return
        self.glass=True
        self.parts.clear()
        left,right=rows[0][0],rows[-1][1]
        upper=int(np.median([q[0][1] for _,_,q in rows]))
        lower=int(np.median([q[1][0] for _,_,q in rows]))
        height=int(np.median([q[0][1]-q[0][0] for _,_,q in rows]))
        frame=self.tone(left,right,upper,lower,76) or "#acb4b1"
        entrances=[]
        for a,b,q in rows:
            a,b=self.snap(a),self.snap(b)
            t,u=q[0]
            is_door=(b-a)<2*s or len(q)>2 or q[-1][1]-q[1][0]>1.14*height
            if is_door:entrances.append(a)
            for k,(top,bot) in enumerate([(t,u),(max(u+3,min(lower,q[1][0])),min(self.h-2,lower+height*(1.34 if is_door else 1)))]):
                p=self.aperture(a,b,top,bot,ground=k==1,frame=frame,transoms=[.71],key="shop" if k else "cluster")
                if p:self.parts.append(p)
        if not self.parts:
            self.parts[:]=self.old
            return
        # Narrow repeating joints classify panel cladding. Stop seams at glazing.
        middle=self.g[upper:lower]
        if middle.size:
            peaks=find_peaks(self.dx[upper:lower].mean(0),prominence=6,distance=.52*s)[0]
            dx=np.diff(peaks)
            period=dx[(dx>.55*s)&(dx<1.6*s)]
            if len(period)>=4:
                self.panel["joint"]=round(float(np.median(period)/s),3)
        if entrances and lower>upper:
            start=max(left,min(entrances)-1.4*s)
            self.detail("canopy",start,right,lower-.18*self.sy,lower-.08*self.sy,1.42,"#9eb6b6")
        self.detail("cornice",left-.6*s,right+.6*s,0,max(2,rows[0][2][0][0]*.39),.52,"#687579")

    def terrace_tracks(self):
        # Trace independently repeated railing islands. Use the strongest
        # rail row in each period so a deep slab does not spawn two decks.
        s=self.sx
        rail=self.label==7
        found=[]
        for l,r in runs(rail.mean(0)>.045,round(.33*s),.93*s):
            if r-l>9*s:continue
            signal=rail[:,l:r].mean(1)
            rows=runs(signal>.24,3,max(4,.085*self.pitch))
            if not rows:continue
            ids=np.arange(l,r)
            votes=rail[:,l:r].sum(0)
            center=int(np.average(ids,weights=votes))
            nearby=[(a,b) for a,b in self.tracks if a-.48*s<center<b+.48*s]
            if nearby:
                x,u=min(nearby,key=lambda pair:abs(sum(pair)/2-center))
                if u-x<5.6*s:
                    l=max(l,x-round(.18*s)) if r-l>4*s else min(l,x)
                    r=min(r,u+round(.15*s)) if r-l>4*s else max(r,u)
            if r-l>4.5*s:
                # A guard spanning multiple labelled columns ends at the
                # outer jambs of the largest overlapping glazed bay.
                choices=[(x,u) for x,u in self.tracks if min(r,u)-max(l,x)>1.65*s and u-x<5.5*s]
                if choices:
                    x,u=max(choices,key=lambda p:min(p[1],r)-max(p[0],l))
                    l=max(l,x)
                    r=min(r,u)
                    dividers=[v for v in self.xedges if l+2.55*s<v<r-.54*s and self.strength[v]>12]
                    if dividers:r=int(dividers[0])
            if r-l>5.6*s:
                # A slim window with a French guard next to a wide terrace
                # is a separate opening. Prefer the connected dense core.
                active=runs(rail[:,l:r].mean(0)>.135,round(.4*s),1.2*s)
                if active:
                    x,u=max(active,key=lambda p:p[1]-p[0])
                    l,r=l+x,l+u
            a,b=self.snap(l,.43),self.snap(r,.43)
            if b-a<1.38*s:continue
            if len(rows)>=2 and 3.8*s<b-a<5.6*s:
                # A continuous jamb next to a narrow strip at the end of a
                # balcony is an adjacent window. Keep the two units separate.
                seam=[x for x in self.xedges if a+2.55*s<x<b-1.08*s and self.strength[x]>12]
                if seam:b=int(seam[0])
            if b-a>4.35*s:
                interior=[x for x in self.xedges if a+2.7*s<x<b-.63*s and self.strength[x]>12]
                if interior:b=int(interior[0])
            ends=np.array([u for t,u in rows],float)
            if len(rows)<2 and (min(l,self.w-r)>1.3*s or not self.v[:,a:b].mean()>.25):continue
            if len(rows)>=2 and np.ptp(ends)<.76*self.pitch:continue
            if len(rows)>=3:
                # Exclude isolated railing pixels outside the repeated field.
                offsets=ends[:,None]-ends
                residue=np.abs(offsets/self.pitch-np.rint(offsets/self.pitch))
                anchor=ends[np.argmax((residue<.21).sum(1))]
                ends=np.arange(anchor%self.pitch,self.h,self.pitch)
            elif len(rows)==1:
                ends=np.arange(ends[0]%self.pitch,self.h,self.pitch)
            copies=[]
            for y in ends:
                if y<.7*self.pitch or y>self.h-.8*self.pitch:continue
                t,u=round(y-.78*self.pitch),round(y+.14*self.pitch)
                if t<0 or u>self.h or u<=t or self.v[t:u,a:b].mean()<.54:continue
                edges=self.dy[t:u,a:b].mean(1)
                if not len(edges) or (edges.max()<15 and not rail[t:u,a:b].any()):continue
                p=self.aperture(a,b,y-.81*self.pitch,y+.035*self.pitch,True,.95,key="guard")
                if p:copies.append(p)
            if len(copies)>=2:found.extend(copies)
        self.replace(found)

    def local_slabs(self):
        # A long wall can straddle independently phased wings. A single
        # rectified storey pitch will drift off one of them. Estimate a
        # local repeat from transverse edges between two strong uprights.
        s=self.sx
        if self.h<5*self.pitch:return
        jambs=self.xedges[self.strength[self.xedges]>15]
        pad=max(2,round(.65*s))
        for a,b in zip(jambs,jambs[1:]):
            if not 1.65*s<b-a<4.2*s or a<pad or b+pad>self.limit:continue
            if not any(a<(l+r)/2<b for l,r in self.tracks):continue
            # At a recessed plane the window mask may stop before the far
            # edge. Use that plane's jambs when supported by a nearby seam.
            plane=next((q for q in self.panel["strips"] if q["projection"]<-.45
                       and abs(q["x"]*s-a)<.32*s and b<(q["x"]+q["w"]+.22)*s),None)
            if plane:
                b=self.snap(round((plane["x"]+plane["w"])*s),.32)
                if b+pad>self.limit or b-a>4.2*s:continue
            owned=self.v[:,a-pad:b+pad].mean(1)>.91
            if owned.sum()<3.35*self.pitch:continue
            side=[self.g[owned,l:r].mean() for l,r in [(a-pad,a),(b,b+pad)]]
            interior=self.g[owned,a:b].mean()
            if max(side)-interior<23:continue
            # A bright spandrel surrounding dark glass is not enough. Require
            # either a detected setback or a contrasting return at one side.
            if not plane and (abs(side[0]-side[1])<28 or min(side)>interior):continue
            amp=self.dy[:,a:b].mean(1)*owned
            peaks=find_peaks(amp,distance=.55*self.pitch,prominence=15)[0]
            if len(peaks)<4:continue
            # Count inliers to each plausible repeat, allowing missed slabs.
            periods=np.arange(round(.71*self.pitch),round(1.19*self.pitch)+1)
            err=np.abs(peaks[None,:,None]-peaks[:,None,None])/periods
            err=np.abs(err-np.rint(err))
            scores=np.maximum(0,1-(err/.18)**2).sum(1)
            index,k=np.unravel_index(scores.argmax(),scores.shape)
            period=periods[k]
            rows=peaks[err[index,:,k]<.17]
            if len(rows)<4 or len(rows)<.65*len(peaks):continue
            cells=[]
            for y in rows:
                t,u=round(y-.84*period),round(y+.025*period)
                if t<0 or u>self.h or self.v[t:u,a:b].mean()<.8:continue
                cell=self.aperture(a,b,t,u,True,.42,key="slab",localPitch=float(period/self.sy),
                    railEvidence="estimated from repeated slab edges between contrasting jambs")
                if cell:cells.append(cell)
            if len(cells)>=4:self.replace(cells)

    def independent_windows(self):
        # Use local masks on unsynchronised blocks. An opening may have its
        # own top and bottom even if several other stacks share a common pitch.
        s=self.sx
        for l,r in self.tracks:
            spans=self.spans(l,r)
            if not spans or r-l>3.7*s:continue
            a,b=self.snap(l),self.snap(r)
            if b-a<.42*s:continue
            typical=[(t,u) for t,u in spans if .28*self.pitch<u-t<.88*self.pitch]
            if len(typical)<2:continue
            near=[p for p in self.old if p.get("rail") and a<(p["x"]+.5*p["w"])*s<b]
            # A row of partially shadowed recesses can be labelled as small
            # windows. Require a second vertical boundary, a darker return
            # beside the glass, and a repeated wide slab reaching that edge.
            out=[x for x in self.xedges if b+.52*s<x<b+2*s and self.strength[x]>15]
            extended=False
            if out and len(typical)>=3:
                edge=int(out[0])
                ok=0
                for t,u in typical:
                    shade=self.g[t:u,b:edge]
                    wall=self.g[t:u,edge:min(self.w,edge+round(.45*s))]
                    if wall.size and np.mean(shade)<np.mean(wall)-25 and self.v[t:u,b:edge].mean()>.8:
                        ok+=1
                extended=ok>=max(3,len(typical)*.7) and edge-a>2.1*s and np.median(self.g[:,a:b][self.open[:,a:b]])<95 and edge-b>.82*s
                if extended:b=edge
            # A perimeter loggia has only one visible jamb.
            outer=(self.w-b<1.45*s and np.mean(self.g[:,a:b][self.v[:,a:b]])<100)
            if near and not extended and not outer and (len(near)>=3 or self.h<6*self.pitch):continue
            terrace=bool(extended or outer)
            if outer:b=min(self.w,b+round(.62*s))
            found=[]
            for t,u in typical:
                if self.label[t:u,a:b].size==0:continue
                if not terrace and (self.label[t:u,a:b]==7).mean()>.28:continue
                y=(u+t)/2
                if terrace:
                    t,u=y-.49*self.pitch,y+.29*self.pitch
                p=self.aperture(a,b,t,u,terrace,.15 if extended else .48)
                if p:found.append(p)
            if len(found)>=2:
                # Eliminate a second, phase-shifted copy from the coarse grid.
                self.parts[:]=[q for q in self.parts if not (a<(q["x"]+.5*q["w"])*s<b and not q.get("rail"))]
                self.replace(found)

    def tower(self):
        # Paired narrow windows often form one connected semantic island on
        # distant towers. Split on a persistent central pier, preserve decks.
        s=self.sx
        if not self.tall or len(self.tracks)<3:return
        found=[]
        rows=self.pitch
        for a,b in self.tracks:
            a,b=self.snap(a,.48),self.snap(b,.48)
            if not .6*s<b-a<4*s:continue
            zone=self.g[:,a:b]
            ok=self.v[:,a:b].mean(1)>.72
            if ok.sum()<3*rows:continue
            shade=np.median(zone[ok])
            dark=shade<np.percentile(self.g[self.v],68)*.59
            old=[p for p in self.old if a<(p["x"]+.5*p["w"])*s<b and p.get("rail")]
            deck=dark or (len(old)>=3 and shade<np.percentile(self.g[self.v],65))
            edges=[p for p in self.xedges if abs(p-(a+b)/2)<.15*(b-a) and self.strength[p]>12]
            intervals=[(a,b)]
            if edges and b-a>2.42*s and not deck:
                mid=int(max(edges,key=lambda p:self.strength[p]))
                intervals=[(a,mid-3),(mid+3,b)]
            # Find local phase from paired horizontal edges at each digitized height.
            y=np.arange(self.h)
            edge=self.dy[:,a:b].mean(1)*ok
            amp=gaussian_filter1d(edge,1.3)
            phase=np.rint(y%rows).astype(int)
            lag=round(rows*.27)
            score=(amp[np.maximum(y-lag,0)]+amp[np.minimum(y+lag,self.h-1)])*ok
            phase0=np.bincount(phase,weights=score).argmax()
            centers=np.arange(phase0,self.end,rows)
            if old and deck:
                bottoms=np.array([self.h-p["y"]*self.sy for p in old])
                raw=bottoms-.42*rows
                phase0=np.median(raw-np.round((raw-raw[0])/rows)*rows)%rows
                centers=np.arange(phase0,self.end,rows)
            for cy in centers:
                if cy<.32*rows or cy>self.end-.28*rows:continue
                t,u=int(cy-.36*rows),int(cy+.36*rows)
                if ok[max(0,t):u].mean()<.58 or self.open[max(0,t):u,a:b].mean()<.16:continue
                for l,r in intervals:
                    p=self.aperture(l,r,cy-rows*(.4 if deck else .29),cy+rows*(.42 if deck else .29),
                                  deck,.16 if dark else .66,key="tower")
                    if p:found.append(p)
            if deck and dark:
                self.inset=(a,b)
        if len(found)>len(self.parts)*.38:
            self.parts[:]=found

    def match_stacks(self):
        # Horizontal phase is independent of window phase. Compare neighbouring
        # semantic islands with already confirmed parapets over common rows.
        s=self.sx
        groups={}
        for p in self.old:
            if p.get("rail"):groups.setdefault(p["bay"],[]).append(p)
        groups=[g for g in groups.values() if len(g)>=4]
        if len(groups)<2:return
        from scipy.ndimage import gaussian_filter1d
        for a,b in self.tracks:
            if b-a<1.12*s or b-a>3.1*s:continue
            if any(a-4<(p[0]["x"]+.5*p[0]["w"])*s<b+4 for p in groups):continue
            line=self.g[:,a:b].mean(1)
            best=None
            for group in groups:
                q=group[0]
                l=int(q["x"]*s)
                r=l+round(q["w"]*s)
                if abs(a-l)>9*s or r<=l:continue
                mask=(self.v[:,a:b].mean(1)>.8)&(self.v[:,l:r].mean(1)>.8)
                mask[self.end:]=False
                if mask.sum()<3*self.pitch:continue
                def norm(x):
                    d=(x-gaussian_filter1d(x,.19*self.pitch))[mask]
                    return d/max(1,np.linalg.norm(d))
                ref=norm(self.g[:,l:r].mean(1))
                val=max(float(norm(np.roll(line,j))@ref) for j in range(-3,4))
                if not best or val>best[0]:best=val,group
            if not best or best[0]<.36:continue
            copies=[]
            for q in best[1]:
                y=self.h-q["y"]*self.sy
                p=self.aperture(a,b,y-q["h"]*self.sy,y,True,q["d"],key="matched")
                if p:copies.append(p)
            if len(copies)>=3:self.replace(copies)

    def materials(self):
        # Segment the solid substrate using long vertical transitions even on
        # walls where no full row of balconies was detected.
        s=self.sx
        width=self.wall["width"]
        h=self.end
        occupied=self.v[:h].sum(0)
        stable=(occupied>h*.25)
        edges=[int(k) for k in self.xedges if self.strength[k]>10 and stable[k]]
        for a,b in runs(stable,round(s*.3),s*2):edges.extend([a,b])
        if hasattr(self,"inset"):edges.extend(self.inset)
        walls=self.panel["strips"]
        segments=[]
        field=~self.open[:h]&self.v[:h]
        # Fixed-height bins are used for estimation only. The output is a
        # continuous strip or a physical pier, never a bitmap.
        def material(bounds):
            a,b=bounds
            band=field[:,a:b]
            if band.mean()<.065:return None
            return self.tone(a,b,0,h,64,True)
        edges=sorted({0,*edges,self.w})
        intervals=list(zip(edges,edges[1:]))
        with ThreadPoolExecutor(max_workers=4) as pool:
            colors=list(pool.map(material,intervals))
        for (a,b),color in zip(intervals,colors):
            if not color:continue
            z=0.
            rgb=list(bytes.fromhex(color[1:]))
            if (b-a>.48*s and b-a<4.2*s and field[:,a:b].mean()>.48 and
                self.strength[a] > 12 and self.strength[min(self.w-1,b)]>10):
                # Bright uninterrupted flanks are candidate vertical fins.
                z=.19
                if self.tall and np.mean(rgb)>150 and b-a>1.3*s:z=.6
            if self.panel["base"]>0 and not self.tall and not self.panel.get("skins"):
                # Perimeter piers can be red/brown as well as exposed concrete.
                if (b-a>.56*s and rgb[0]-rgb[2]>35 and field[:,a:b].mean()>.38
                    and min(a,self.w-b)<.32*self.w):
                    z=.52
            if hasattr(self,"inset") and self.inset[0]<=(a+b)/2<self.inset[1]:z=-.85
            segments.append((a/s,b/s,color,z))
        new=[]
        for original in walls:
            l,r=original["x"],original["x"]+original["w"]
            cuts=[l,*sorted({x for a,b,_,_ in segments for x in (a,b) if l+.08<x<r-.08}),r]
            for a,b in zip(cuts,cuts[1:]):
                piece=dict(deepcopy(original),x=a,w=b-a)
                mid=(a+b)/2
                match=next((m for m in segments if m[0]<=mid<m[1]),None)
                if a*self.sx>=self.limit:
                    piece.update(color="#a9aeb1",projection=0)
                    piece.pop("roof",None)
                elif match:
                    piece["color"]=match[2]
                    if not piece.get("estimated") and not self.glass and not self.panel.get("skins"):
                        piece["projection"]=max(piece["projection"],match[3]) if match[3]>=0 else match[3]
                if original.get("roof",{}).get("cover",{}).get("wrap"):
                    piece["roof"]=deepcopy(original["roof"])
                    c=piece["roof"]["cover"]
                    if (c["wrap"]["side"]<0 and a!=l) or (c["wrap"]["side"]>0 and b!=r):c.pop("wrap")
                new.append(piece)
        # A double-ended flared silhouette with a masked-out extension can
        # indicate that the mapped front continues across a separate wing.
        # Pull back only that unsupported span, preserving the rear outline.
        turns=[q for q in new if q.get("roof",{}).get("cover",{}).get("wrap")]
        if len(turns)==2:
            for q in turns:
                side=q["roof"]["cover"]["wrap"]["side"]
                boundary=q["x"]+(q["w"] if side>0 else 0)
                region=self.v[:h,:int(boundary*s)] if side<0 else self.v[:h,int(boundary*s):]
                if not region.size or region.mean()>.045:continue
                for piece in new:
                    mid=piece["x"]+.5*piece["w"]
                    if (mid-boundary)*side>0:
                        piece.update(projection=-self.return_depth,source="possible side return",inferred=True)
        self.panel["strips"]=new
        # Interpolate unsupported short roof gaps only between measured
        # sections. Otherwise the global OSM cap becomes a spurious spike.
        if not self.panel.get("skins"):
            known=[j for j,q in enumerate(new) if q.get("roof")]
            for j,k in zip(known,known[1:]):
                if k==j+1 or new[k]["x"]-new[j]["x"]-new[j]["w"]>3.4:continue
                for m in range(j+1,k):
                    q=new[m]
                    limit=max([p["y"]+p["h"]+.05 for p in self.parts
                               if q["x"]<p["x"]+p["w"] and p["x"]<q["x"]+q["w"]]+[0])
                    a,b=new[j]["roof"],new[k]["roof"]
                    q["roof"]=dict(top=max(limit,(a["top"]+b["top"])*.5),color=a["color"],
                                   lip=.1,band=.18,inferred=True)
        for p in self.parts:
            if p["type"].startswith("ground"):continue
            center=p["x"]+.5*p["w"]
            section=next((q for q in new if q["x"]<=center<q["x"]+q["w"]),None)
            if section:
                over=self.panel.get("overhang")
                p["plane"]=over["depth"] if (over and over["l"]<center<over["r"] and p["y"]+.5*p["h"]>=over["base"]) else section["projection"]
        if self.tall or self.h/self.pitch>6:
            for a,b,color,z in segments:
                if not self.tall:
                    tint=bytes.fromhex(color[1:])
                    if tint[0]-tint[2]<42 or b-a<1.4:continue
                if (b-a)<.55:continue
                l,r=int(a*s),int(b*s)
                line=self.g[:h,l:r].mean(1)
                supported=field[:,l:r].mean(1)>.68
                light=line-gaussian_filter1d(line,self.pitch*.09)
                peaks=find_peaks(light*supported,distance=.65*self.pitch,height=12)[0]
                if len(peaks)<3:continue
                for y in peaks:
                    tone=self.tone(l,r,y-1,y+2,74)
                    self.detail("course",l,r,y-1.6,y+1.6,.12,tone,z=max(.24,z))

    def margins(self):
        for side in (-1,1):
            levels=[p for p in self.wall["evidence"].get("lateral",[]) if p["side"]==side]
            if len(levels)<3:continue
            t=np.array([p["at"] for p in levels])
            periodic=np.abs(np.abs(t[:,None]-t)-self.pitch)<.21*self.pitch
            if periodic.sum()<4:continue
            width=np.median([p["width"] for p in levels])
            if len(levels)>=4 and np.std([p["width"] for p in levels])<.38*width:
                for a,b in zip(t,t[1:]):
                    if 1.8*self.pitch<b-a<2.26*self.pitch:
                        mid=(a+b)*.5
                        l=-width*self.sx if side<0 else self.w
                        self.detail("terrace",l,l+width*self.sx,mid-self.sy,mid+.13*self.sy,1.65,"#cac3ae",-1.32,inferred=True)
            for i,p in enumerate(levels):
                if abs(p["width"]-width)>.35*width:continue
                if not periodic[i].any() and np.min(abs(abs(t-t[i])-2*self.pitch))>.24*self.pitch:continue
                l=-width*self.sx if side<0 else self.w
                self.detail("terrace",l,l+width*self.sx,t[i]-self.sy,t[i]+.13*self.sy,1.65,"#cac3ae",-1.32)

    def frontage(self):
        # Break the residential phase where the support changes into a shop
        # or door band. Uprights between dark, tall openings become piers.
        s=self.sx
        y=np.arange(self.h)[:,None]
        commercial=np.isin(self.label,[4,12])&(y>self.h-self.pitch*1.95)
        if commercial.sum()<s*self.sy*3:return
        top=np.nonzero(commercial)[0].min()
        if self.h-top<self.sy*1.8:return
        for a,b in runs(commercial.sum(0)>.55*self.sy,round(.7*s),2*s):
            if b-a>18*s:continue
            tint=self.rgb[top:,a:b].astype(float)
            warm=((tint[:,:,0]-tint[:,:,2]>25)&(tint.mean(2)>55)&self.v[top:,a:b]).mean(0)
            piers=runs(warm>.44,round(.12*s),.27*s)
            cuts=[a]
            for l,r in piers:
                if r-l>1.8*s:continue
                tone=self.tone(a+l,a+r,top,self.h)
                self.detail("pier",a+l,a+r,top,self.h,.28,tone)
                cuts.extend([a+l,a+r])
            cuts.append(b)
            if len(cuts)==2:
                sig=self.dx[top:,a:b].mean(0)
                cuts=[a,*[int(k)+a for k in find_peaks(sig,distance=1.5*s,prominence=9)[0]],b]
            group=[]
            for l,r in zip(cuts,cuts[1:]):
                if (r-l)<.66*s or warm[l-a:r-a].mean()>.43:continue
                p=self.aperture(l,r,top,self.h-2,ground=True,key="entry",frame="#504637",transoms=[.8])
                if p:group.append(p)
            self.replace(group)

    def upper(self):
        s=self.sx
        evidence=self.wall["evidence"]
        # A local crest above the eave with a supported return on both sides.
        sky=np.array(evidence["sky"],float)
        step=self.w/len(sky)
        if self.tall:
            for a,b in runs(np.isfinite(sky)&(sky<-.5),2,1.05*s/step):
                if (b-a)*step>5*s:continue
                height=-np.nanmin(sky[a:b])
                if height>3.5:continue
                self.detail("hood",a*step,b*step,-height*self.sy,.18*self.sy,.82,"#999993")
        top_mask=self.v[:round(self.pitch)].mean(0)>.57
        top_mask[self.limit:]=False
        if (self.label==7).mean()>.045 and top_mask.any():
            a,b=np.flatnonzero(top_mask)[[0,-1]]
            top_mask[a:b]=True
        for a,b in runs(top_mask,round(s*.38),4*s):
            cap=min(self.h,round(self.pitch*1.36))
            roof=self.rgb[:cap,a:b].astype(float)
            signal=self.dy[:cap,a:b].mean(1)
            if not signal.size:continue
            # A thin, blue-grey gridded screen above a recessed penthouse.
            top=roof[:round(.36*self.pitch)]
            cool=(top[:,:,2]-top[:,:,0]>21).mean()
            bars=self.dx[:len(top),a:b].mean(0)
            peaks=find_peaks(bars,distance=.33*s,prominence=11)[0]
            if cool>.3 and len(peaks)>=5 and signal.max()>20 and b-a>6*s:
                at=int(np.argmax(signal[round(.62*self.pitch):]))+round(.62*self.pitch)
                if at<self.pitch*1.3:
                    self.detail("pergola",a,b,0,at,1.64,"#56616a")
                    for strip in self.panel["strips"]:
                        if strip["x"]*s>b+s or (strip["x"]+strip["w"])*s<a-s:continue
                        roofline=strip.setdefault("roof",dict(color="#96908a",band=.16,lip=.11))
                        roofline["top"]=(self.h-at)/self.sy
                    self.parts[:]=[p for p in self.parts if self.h-(p["y"]+.5*p["h"])*self.sy>at]
                    # Require each repeated bay to end above a coherent plinth.
                    band=self.dy.mean(1)
                    ids=np.arange(round(self.h-2*self.pitch),round(self.h-.7*self.pitch))
                    edge=ids[band[ids].argmax()]
                    if band[edge]>max(18,band.mean()*2):
                        self.parts[:]=[p for p in self.parts if self.h-(p["y"]+.5*p["h"])*self.sy<edge]
                        self.detail("plinth",a,b,edge,self.h,.08,self.tone(a,b,edge,edge+.22*self.pitch))
                    continue
            red=(roof[:,:,0]-roof[:,:,2]>34)&(roof.mean(2)<165)
            peak=round(.3*self.pitch)
            line=red.mean(1)
            bottom=int(peak+np.argmax(line[peak:]))
            if line[bottom]>.58 and red[:bottom].mean()>.13 and self.h/self.pitch<6:
                # The eave is continuous, the inclined plane is interrupted by dormers.
                color=self.tone(a,b,bottom-2,bottom+3,45)
                distance=self.wall["evidence"].get("distance",0)
                offset=.86
                shift=(self.h-bottom-self.camera["y"]*self.sy)*offset/max(3,distance)
                self.detail("mansard",a,b,0,bottom+shift,offset,color)
                row=self.open[:max(1,int(bottom*.78)),a:b].mean(0)
                for l,r in runs(row>.23,round(.4*s),.8*s):
                    self.detail("dormer",a+l,a+r,0,bottom*.77,1.03,self.tone(a+l,a+r,2,bottom*.66))
                self.entrance(a,b,bottom)
            elif (self.label[:,a:b]==7).mean()>.045 and self.h>6*self.pitch:
                # Deep shadow beneath a continuous projecting upper floor.
                support=self.v[:round(3*self.pitch),a:b]
                lit=self.g[:len(support),a:b]
                line=(lit*support).sum(1)/np.maximum(1,support.sum(1))
                lo=round(1.25*self.pitch)
                u=lo+int(np.argmin(gaussian_filter1d(line,3)[lo:]))
                if np.median(line)-line[u]>19:
                    self.detail("slab",a,b,u-5,u+2,1.04,self.tone(a,b,u-10,u-4))
                    for p in self.parts:
                        mid=(p["x"]+p["w"]*.5)*s
                        if a<mid<b and self.h-(p["y"]+p["h"]*.5)*self.sy<u:
                            p["plane"]=max(.82,p.get("plane",0))
                    self.panel["overhang"]=dict(l=a/s,r=b/s,base=(self.h-u)/self.sy,depth=.82)

    def entrance(self,a,b,bottom):
        s=self.sx
        self.parts[:]=[p for p in self.parts if not p["type"].startswith("ground") and self.h-(p["y"]+.5*p["h"])*self.sy>bottom]
        for l,r in self.tracks:
            if l<a or r>b:continue
            long=[(t,u) for t,u in self.spans(l,r) if u-t>1.45*self.pitch]
            if not long:continue
            t,u=long[0]
            if u<.56*self.h:continue
            tall=self.aperture(l,r,t,u,key="stairs",frame="#ede9d4",transoms=[.33,.67])
            if not tall:continue
            door=self.aperture(l,r,u+3,self.h-3,ground=True,key="door",frame="#ece6d5")
            self.replace([tall]+([door] if door else []))
            self.detail("hip",l-.48*s,r+.48*s,u-.22*self.pitch,u+.09*self.pitch,1.3,"#894735")
            break
        # Continue a short residential stack to a low level only when a
        # local slab edge and owned pixels are both still visible.
        groups={}
        for p in self.parts:
            if p.get("rail"):groups.setdefault(p["bay"],[]).append(p)
        for group in groups.values():
            if len(group)<2:continue
            q=min(group,key=lambda p:p["y"])
            l,r=round(q["x"]*s),round((q["x"]+q["w"])*s)
            u=round(self.h-q["y"]*self.sy+self.pitch)
            t=round(u-.82*self.pitch)
            if u>=self.h or self.v[t:u,l:r].mean()<.55:continue
            if self.dy[t:u,l:r].mean(1).max()>14:
                p=self.aperture(l,r,t,u,True,q["d"],key="terrace")
                if p:self.replace([p])
        for p in self.parts:
            if not p["rail"]:continue
            x=int(p["x"]*s)
            r=int(x+p["w"]*s)
            y=round(self.h-(p["y"]+p["h"])*self.sy)
            if y<bottom+.32*self.pitch or r<=x or p["bay"].startswith("terrace-"):continue
            # A striped overhang is separate from the repeated slab beneath.
            area=self.rgb[max(0,y-12):y+8,x:r].astype(float)
            if not area.size:continue
            tan=(area[:,:,0]-area[:,:,2]>24)&(area[:,:,0]-area[:,:,1]<38)
            if tan.mean()>.26 and self.dx[max(0,y-12):y+8,x:r].mean()>6:
                self.detail("awning",x,r,y-8,y+5,.98,self.tone(x,r,y-8,y+5,64))


def enhance(candidate,geometry,image,valid):
    wall=geometry["wall"]
    if not wall.get("evidence",{}).get("regions") or not candidate.get("parts"):
        return candidate
    item=deepcopy(candidate)
    item.setdefault("relief",dict(base=0.,baseColor=item["wallColor"],
         strips=[dict(x=0.,w=wall["width"],projection=0.,color=item["wallColor"])]))
    survey=Survey(image,valid,geometry,item)
    if min(survey.sx,survey.sy)<8 or not survey.tracks:return candidate
    if not survey.panel.get("skins"):
        survey.storefront()
        if not survey.glass:
            if survey.tall:
                survey.tower()
            elif survey.panel["base"]>.1:
                survey.match_stacks()
            else:
                survey.independent_windows()
                survey.terrace_tracks()
                survey.frontage()
                survey.local_slabs()
            survey.upper()
        survey.margins()
    if survey.limit<survey.w:
        survey.parts[:]=[p for p in survey.parts if (p["x"]+.5*p["w"])*survey.sx<survey.limit]
    survey.materials()
    if not any(not p["type"].startswith("ground") for p in item["parts"]):return candidate
    item.pop("trial",None)
    return item
