"""Conservative single-frame occlusion test against each projected wall."""
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np

from .survey import encode

MODEL = "depth-anything/Depth-Anything-V2-Small-hf"


class Depth:
    def __init__(self):
        from huggingface_hub import snapshot_download
        import transformers
        self.path = Path(snapshot_download(MODEL, local_files_only=True))
        self.version = f"{self.path.name}/{transformers.__version__}/depth1"
        self.model = None

    def predict(self, images):
        import torch
        if self.model is None:
            from transformers import AutoImageProcessor, AutoModelForDepthEstimation
            self.processor = AutoImageProcessor.from_pretrained(self.path, local_files_only=True)
            self.model = AutoModelForDepthEstimation.from_pretrained(
                self.path, local_files_only=True, use_safetensors=True).eval().to("cuda:0")
        with torch.inference_mode():
            inputs = self.processor(images=[cv2.cvtColor(im,cv2.COLOR_BGR2RGB) for im in images],
                                    return_tensors="pt").to("cuda:0")
            with torch.autocast(device_type="cuda", dtype=torch.float16):
                pred = self.model(**inputs).predicted_depth
            out = pred.float().cpu().numpy()
        if not np.isfinite(out).all():
            raise RuntimeError("Invalid relative depth. Retry or disable Foreground filter.")
        return out


def predict_batch(db,model,todo,report):
    import torch
    ready,groups = {},{}
    for idx,_,_,im,key,_ in todo:
        ident = key+model.version
        row = db.execute("select png from relative_depth where key=?",(ident,)).fetchone()
        if row:
            ready[idx] = cv2.imdecode(np.frombuffer(row[0],np.uint8),-1).astype(np.float32)/256.
        else:
            groups.setdefault(im.shape,[]).append((idx,ident,im))
    for items in groups.values():
        n = len(items)
        while items:
            report(f"CUDA foreground depth · {len(items[:n])} frame(s) from #{items[0][0]}")
            try:
                predictions = model.predict([im for _,_,im in items[:n]])
            except torch.cuda.OutOfMemoryError:
                if n==1:
                    raise RuntimeError("Insufficient GPU memory for foreground depth. Free VRAM and resume.")
                n = max(1,n//2)
                torch.cuda.empty_cache()
                continue
            with db:
                for (idx,ident,_),pred in zip(items[:n],predictions,strict=True):
                    raw = np.clip(np.rint(pred*256),0,65535).astype(np.uint16)
                    db.execute("insert or ignore into relative_depth values(?,?)",(ident,encode(".png",raw)))
                    ready[idx] = raw.astype(np.float32)/256.
            del items[:n]
    return ready


def rejection(mask, labels, distance, prediction):
    """Return only coherent, much nearer regions inside semantic building pixels.

    The network predicts relative inverse depth. Fit its scale and offset locally
    on each wall so a receding wall is not itself mistaken for an obstruction.
    """
    size = labels.shape[::-1]
    inv = cv2.resize(prediction, size, interpolation=cv2.INTER_LINEAR)
    eligible = (cv2.resize(mask,size,interpolation=cv2.INTER_NEAREST)>0) & (labels>0) & (distance>0)
    result = np.zeros_like(labels,dtype=np.uint8)
    span = float(np.percentile(prediction,99)-np.percentile(prediction,1))
    if span<=1e-5:
        return np.zeros_like(mask)
    for label in np.flatnonzero(np.bincount(labels[eligible])>=800):
        ys,xs = np.nonzero(eligible & (labels==label))
        stride = max(1,len(xs)//12000)
        q = 1./distance[ys,xs].astype(np.float32)
        near = inv[ys,xs]
        x,y = q[::stride],near[::stride]
        x0 = np.median(x)
        slope = 0.
        if np.ptp(x)>.04*x0:
            # Median slopes across depth bins tolerate a foreground patch.
            groups = np.array_split(np.argsort(x),9)
            a,b = np.array([(np.median(x[i]),np.median(y[i])) for i in groups]).T
            slopes = [(b[j]-b[i])/(a[j]-a[i]) for i in range(9)
                      for j in range(i+1,9) if a[j]-a[i]>.025*x0]
            if slopes:
                slope = float(np.clip(np.median(slopes),0,1.5*span/x0))
        residual = near-slope*(q-x0)
        base = np.median(residual[::stride])
        noise = np.median(np.abs(residual[::stride]-base))
        # Leave space for railings, projections, and depth-edge uncertainty.
        high = residual-base > max(.095*span,6*noise,.16*abs(base))
        if high.sum()<40 or high.mean()>.35:
            continue
        x1,y1 = xs.min(),ys.min()
        patch = np.zeros((ys.max()-y1+1,xs.max()-x1+1),np.uint8)
        patch[ys[high]-y1,xs[high]-x1] = 1
        n,components,stats,_ = cv2.connectedComponentsWithStats(patch,8)
        keep = (stats[:,cv2.CC_STAT_AREA]>=max(40,len(xs)*.001)) & (stats[:,2:4].min(1)>=4)
        keep[0] = False
        result[ys,xs] = keep[components[ys-y1,xs-x1]]*255
    return cv2.bitwise_and(mask,cv2.resize(result,mask.shape[::-1],interpolation=cv2.INTER_NEAREST))


def observe(scene, args, prediction, reference):
    raw = None
    if reference is None:
        raw = scene.observe(*args)
        reference = raw[3]
        if not reference:
            return raw
    def decode(key):
        return cv2.imdecode(np.frombuffer(reference[key],np.uint8),cv2.IMREAD_UNCHANGED)
    path,image,mask,*rest = args
    reject = rejection(mask,decode("labels"),decode("depth"),prediction)
    count = int(np.count_nonzero(reject))
    if raw is None or count:
        raw = scene.observe(path,image,cv2.subtract(mask,reject),*rest)
    record = raw[3]
    if record:
        record["rejected"] = encode(".png",reject)
        meta = json.loads(record["metadata"])
        meta["foreground_pixels"] = count
        record["metadata"] = json.dumps(meta)
    return raw


def revision():
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
