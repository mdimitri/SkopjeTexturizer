"""Camera-local architectural part evidence. No shared image or segmentation atlas."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import cv2
import numpy as np
from . import store, facade_regions


def address(v):
    return v["scene"]+"-"+str(v["label"])


def crop(v):
    with closing(store.connect()) as db:
        pair=db.execute("select crop,valid from observations where key=? and label=?",
                        (v["scene"],v["label"])).fetchone()
    if not pair:
        raise ValueError("Missing wall "+address(v))
    img,mask=[cv2.imdecode(np.frombuffer(x,np.uint8),-1) for x in pair]
    return img,mask>0


def usable(v):
    return v["pixels"]>=2000 and v["incidence"]>=.20 and v["width"]>=1.15


def prepare(v):
    img,valid=crop(v)
    return tiles(v,img,valid)


def tiles(v,img,valid):
    x,y,w,h=cv2.boundingRect(valid.astype(np.uint8))
    if min(w,h)<8:
        return v,valid,[]
    img=img.copy()
    img[~valid]=(107,112,115)
    windows=[(x,y,w,h)]
    # Broad context plus close looks at openings. Overlap inside this one camera only.
    if max(h,w)>500:
        cols=max(1,int(np.ceil(w/470)))
        rows=max(1,int(np.ceil(h/470)))
        for j in range(rows):
            for i in range(cols):
                a=max(0,i*w//cols-50)
                b=max(0,j*h//rows-50)
                windows.append((x+a,y+b,min(w,(i+1)*w//cols+50)-a,min(h,(j+1)*h//rows+50)-b))
    patches=[]
    for a,b,u,t in windows:
        # Keep architectural proportions. Very elongated walls are tiled above.
        s=480/max(u,t)
        p,q=max(1,round(u*s)),max(1,round(t*s))
        canvas=np.full((512,512,3),(107,112,115),np.uint8)
        l,r=(512-p)//2,(512-q)//2
        canvas[r:r+q,l:l+p]=cv2.resize(img[b:b+t,a:a+u],(p,q))
        patches.append(((a,b,u,t,l,r,p,q),canvas))
    return v,valid,patches


def predict(batch,net):
    import torch
    images=np.stack(batch)[:,:,:,::-1].copy()
    with torch.inference_mode(),torch.autocast("cuda",dtype=torch.float16):
        data=torch.from_numpy(images).cuda().float()/255
        data=(data-data.new_tensor([.485,.456,.406]))/data.new_tensor([.229,.224,.225])
        logits=net(data.permute(0,3,1,2)).logits.float()
        if not torch.isfinite(logits).all():
            raise ValueError("Nonfinite facade evidence")
        return torch.softmax(logits,1).permute(0,2,3,1).cpu().numpy()


def combine(job,predictions):
    _,valid,patches=job
    scores=np.zeros((*valid.shape,13),np.float32)
    weight=np.zeros(valid.shape,np.float32)
    for i,(((a,b,u,t,l,r,p,q),_),prob) in enumerate(zip(patches,predictions)):
        roi=np.s_[b:b+t,a:a+u]
        yy,xx=np.mgrid[:t,:u].astype(np.float32)
        scale=prob.shape[0]/512
        field=cv2.remap(prob,((xx+.5)*p/u+l)*scale-.5,((yy+.5)*q/t+r)*scale-.5,cv2.INTER_LINEAR)
        w=1. if not i else np.minimum(1.,np.minimum(np.minimum(xx+1,u-xx),np.minimum(yy+1,t-yy))/32.)
        scores[roi]+=field*(w if not i else w[:,:,None])
        weight[roi]+=w
    scores/=np.maximum(weight,1.)[:,:,None]
    label=scores.argmax(-1).astype(np.uint8)
    confidence=scores.max(-1)
    # The second score preserves balcony evidence when facade wins narrowly.
    result=np.stack([label,confidence*255,scores[:,:,7]*255],-1).astype(np.uint8)
    result[~valid]=0
    return result


def single_image(img,valid):
    import base64
    import torch
    keep=cv2.resize(valid.astype(np.uint8),img.shape[1::-1],interpolation=cv2.INTER_NEAREST)>0
    job=tiles(None,img,keep)
    net=facade_regions.network()
    batch=[t[1] for t in job[2]]
    scores=[]
    step=6
    while len(scores)<len(batch):
        try:
            scores.extend(predict(batch[len(scores):len(scores)+step],net))
        except torch.cuda.OutOfMemoryError:
            if step==1:raise
            step=max(1,step//2)
            torch.cuda.empty_cache()
    label=combine(job,scores)[:,:,0]
    return base64.b64encode(cv2.imencode(".png",label)[1]).decode()


def commit(job,predictions,path):
    result=combine(job,predictions)
    temp=path.with_suffix(".tmp")
    temp.write_bytes(cv2.imencode(".png",result,[cv2.IMWRITE_PNG_COMPRESSION,2])[1].tobytes())
    temp.replace(path)


def run(views,path,workers,report):
    import torch
    if not facade_regions.checkpoint() or not torch.cuda.is_available():
        report("Facade parts unavailable. Keeping existing meshes",0,0)
        return False
    path.mkdir(exist_ok=True,parents=True)
    by_key={address(v):v for v in views if usable(v)}
    pending=[v for k,v in by_key.items() if not (path/(k+".png")).exists()]
    n=len(by_key)
    report("CUDA facade parts",n-len(pending),n)
    if not pending:
        return True
    net=facade_regions.network()
    with ThreadPoolExecutor(max(1,workers)) as pool:
        chunk=max(4,min(16,workers*2))
        def load(i):
            return [pool.submit(prepare,v) for v in pending[i:i+chunk]]
        todo=load(0)
        writes=[]
        for i in range(0,len(pending),chunk):
            jobs=[t.result() for t in todo]
            todo=load(i+chunk)
            patches=[pic for _,_,p in jobs for _,pic in p]
            predictions=[]
            j=0
            size=6
            while j<len(patches):
                try:
                    predictions.extend(predict(patches[j:j+size],net))
                    j+=size
                except torch.cuda.OutOfMemoryError:
                    if size==1:
                        raise
                    size=max(1,size//2)
                    torch.cuda.empty_cache()
            for f in writes:
                f.result()
            report("CUDA facade parts",n-len(pending)+i,n)
            writes=[]
            j=0
            for job in jobs:
                count=len(job[2])
                writes.append(pool.submit(commit,job,predictions[j:j+count],path/(address(job[0])+".png")))
                j+=count
        for f in writes:
            f.result()
    report("CUDA facade parts",n,n)
    return True
