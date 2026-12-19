"""Camera-local paint, opening and entrance evidence. Only descriptors leave a view."""
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import cv2
from . import store


def paint(rgb):
    """Select an observed, well-lit paint cluster without averaging opposing hues."""
    if len(rgb)<32:
        return None
    samples=rgb[::max(1,len(rgb)//2000)].astype(float)
    lab=cv2.cvtColor(samples.astype(np.uint8)[None],cv2.COLOR_RGB2LAB)[0].astype(float)
    mid=np.percentile(lab[:,0],68)
    ok=(lab[:,0]>=max(40,mid-38))&(lab[:,0]<249)
    if ok.sum()<16:
        return None
    x=lab[ok]
    q=np.round((x-[0,128,128])/[24,10,10]).astype(int)
    bins,count=np.unique(q,axis=0,return_counts=True)
    chroma=np.linalg.norm(bins[:,1:]*10,axis=1)
    scores=count*(1+.045*np.minimum(42,chroma))*np.clip(bins[:,0]/6,.5,1.35)
    best=bins[scores.argmax()]
    distance=np.linalg.norm((q-best)*[1,2,2],axis=1)
    group=samples[ok][distance<=1]
    return np.median(group,axis=0).astype(int).tolist()


def observe(v,cells):
    with closing(store.connect()) as db:
        pair=db.execute("select crop,valid from observations where key=? and label=?",(v["scene"],v["label"])).fetchone()
    img,mask=[cv2.imdecode(np.frombuffer(x,np.uint8),-1) for x in pair]
    gray=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY)
    h,w=gray.shape
    valid=cv2.erode((mask>0).astype(np.uint8),np.ones((5,5),np.uint8))>0
    gx=cv2.Sobel(gray,cv2.CV_32F,1,0)/8
    gy=cv2.Sobel(gray,cv2.CV_32F,0,1)/8
    # Avoid edges of glass, rails and foliage. Retain saturated painted surfaces.
    smooth=valid&(np.hypot(gx,gy)<8)
    rgb=img[:,:,::-1]
    sx,sy=w/v["width"],h/v["height"]
    result=[]
    left=0.
    for cell in cells:
        right=left+cell["fraction"]
        a,b=round(left*w),round(right*w)
        left=right
        if b-a<6:
            result.append({})
            continue
        def swatch(start,end):
            part=np.s_[round(start*h):round(end*h),a:b]
            return paint(rgb[part][smooth[part]])
        entry=None
        if sy>=6 and sx>=5:
            bottom=h-round(.18*sy)
            top=h-round(2.55*sy)
            if top>0 and bottom-top>8:
                region=np.s_[top:bottom,a:b]
                use=valid[region]
                if use.mean()>.56:
                    edge=((abs(gx[region])>15)&use).mean(0)
                    peaks=np.flatnonzero(edge>.32)
                    best=.0
                    for i in peaks:
                        for j in peaks[(peaks-i>.85*sx)&(peaks-i<2.9*sx)]:
                            span=np.s_[top:bottom,a+i:a+j]
                            if valid[span].mean()<.72:
                                continue
                            header=abs(gy[max(0,top-round(.36*sy)):top+round(.48*sy),a+i:a+j]).mean(1).max()
                            contrast=np.median(gray[region][use])-np.median(gray[span])
                            score=float(edge[i]+edge[j]+min(1.,header/30)+np.clip(contrast/65,0,1))
                            if header>12 and contrast>12 and score>max(1.75,best):
                                best=score
                                entry=dict(center=float((i+j)/2/(b-a)),width=float((j-i)/sx),score=score)
        # Sample recurring horizontal material bands independently of storey count.
        ys,xs=np.where(smooth[:,a:b])
        bands={}
        if len(ys)>80:
            phase=((h-ys)/sy/v["pitch"])%1
            samples=rgb[ys,a+xs]
            for key,lo,hi in (("apron",.05,.31),("lintel",.79,.98)):
                choose=(phase>=lo)&(phase<hi)
                bands[key]=paint(samples[choose])
            # Use dark opening color as a tint only. Do not copy a wall color into glazing.
            dark=samples[samples.mean(1)<=np.percentile(samples.mean(1),19)]
            if len(dark)>24:
                tint=np.median(dark,axis=0)
                bands["glass"]=np.clip(74+.54*(tint-tint.mean()),48,103).astype(int).tolist()
        result.append(dict(paint=swatch(.12,.91),upper=swatch(.01,.20),entry=entry,**bands))
    return result


def estimate(record,views):
    cells=record["program"]
    estimates=[observe(v,cells) for v in views]
    for i,c in enumerate(cells):
        data=[row[i] for row in estimates]
        for field in ("paint","upper","apron","lintel","glass"):
            values=[a[field] for a in data if a.get(field)]
            if not values:
                continue
            arr=np.array(values,float)
            # Medoid preserves real material colors when exposure varies by viewpoint.
            distances=np.linalg.norm(arr[:,None]-arr[None,:],axis=2)
            index=int(np.argmin(np.minimum(distances,65).mean(1)-.16*arr.mean(1)-.32*np.ptp(arr,axis=1)))
            if field=="upper" and (len(values)<2 or (distances[index]<40).sum()<2):
                continue
            c[field]="#%02x%02x%02x"%tuple(values[index])
            c[field+"Views"]=len(values)
        if "paint" in c:
            original=np.array(list(bytes.fromhex(c["color"][1:])),float)
            measured=np.array(list(bytes.fromhex(c["paint"][1:])),float)
            # When the smooth mask selected achromatic glass, retain the colored strip.
            if np.ptp(original)>np.ptp(measured)+15 and original.mean()>65:
                c["paint"]=c["color"]
            elif np.ptp(measured)<12 and measured.mean()<90 and original.mean()>measured.mean()+20:
                c["paint"]=c["color"]
        entries=[a["entry"] for a in data if a.get("entry")]
        if entries:
            best=max(entries,key=lambda e:e["score"])
            votes=sum(abs(e["center"]-best["center"])<.18 for e in entries)
            if votes>=2 or best["score"]>=2.45:
                c["entry"]=dict(best,views=votes)
        # Repeated actual floors are stronger evidence than a dark vertical band.
        slab_floors=[int(f) for f,e in c["slabs"].items() if int(f)>0 and e["views"]>=2]
        if len(slab_floors)>=2 and c["kind"] in ("pier","glazing"):
            c["kind"]="balcony"
        if c["kind"] in ("balcony","loggia") and not c["slabs"] and c["slabViews"]<2:
            c["kind"]="glazing"
    return record


def enrich(records,groups,workers,report):
    def process(r):
        chosen=set(r["views"])
        return estimate(r,[v for v in groups[r["osm"],r["face"]] if v["idx"] in chosen])
    with ThreadPoolExecutor(workers) as pool:
        for i,_ in enumerate(pool.map(process,records)):
            if i%5==0:
                report("Estimating paint, entrance and floor materials",i,len(records))


def specialist(model,bank):
    if model.get("inferred"):
        return
    if not model.get("sections"):
        if not model.get("family"):
            for i,f in enumerate(model["faces"]):
                r=bank.get((model["osm"],i))
                if not r:
                    continue
                paints=[c["paint"] for c in r["program"] if c.get("paint")]
                if paints:
                    f["paint"]=max(paints,key=lambda p:sum(bytes.fromhex(p[1:])))
                    f["panelPaint"]=max(paints,key=lambda p:np.ptp(list(bytes.fromhex(p[1:]))))
        return
    record=bank.get((model["osm"],model["front"]))
    if not record:
        return
    parts=record["program"]
    ends=np.cumsum([p["fraction"] for p in parts])
    width=sum(s["width"] for s in model["sections"])
    x=0
    for s in model["sections"]:
        mid=(x+s["width"]/2)/width
        x+=s["width"]
        c=parts[min(len(parts)-1,int(np.searchsorted(ends,mid)))]
        for field in ("paint","upper","entry","glass","apron","lintel"):
            if field in c:
                s[field]=c[field]
