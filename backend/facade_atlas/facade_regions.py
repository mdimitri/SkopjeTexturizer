"""Local, optional facade part predictions. The model never owns pixels."""
from functools import lru_cache
import base64

import cv2
import numpy as np

MODEL="Xpitfire/segformer-finetuned-segments-cmp-facade"


@lru_cache(maxsize=1)
def checkpoint():
    from pathlib import Path
    try:
        from huggingface_hub import snapshot_download
        path=Path(snapshot_download(MODEL,local_files_only=True))
        if (path/"model.safetensors").is_file():
            return path,path
        weights=Path(snapshot_download(MODEL,revision="refs/pr/1",local_files_only=True))
        if (weights/"model.safetensors").is_file():
            return path,weights
    except (ImportError,OSError):
        pass


@lru_cache(maxsize=1)
def network():
    from transformers import SegformerForSemanticSegmentation,SegformerConfig
    config,weights=checkpoint()
    model=SegformerForSemanticSegmentation.from_pretrained(
        weights,config=SegformerConfig.from_pretrained(config,local_files_only=True),local_files_only=True,use_safetensors=True).eval()
    if model.config.id2label.get(3)!="window" or model.config.id2label.get(7)!="balcony":
        raise ValueError("Unexpected facade label mapping")
    return model.to("cuda:0")


def predict(photo):
    import torch
    from torch.nn import functional as F
    model=network()
    with torch.inference_mode(),torch.autocast("cuda",dtype=torch.float16):
        image=torch.from_numpy(photo[:,:,::-1].copy()).cuda().float()/255
        image=(image-image.new_tensor([.485,.456,.406]))/image.new_tensor([.229,.224,.225])
        image=F.interpolate(image.permute(2,0,1)[None],(512,512),mode="bilinear",align_corners=False)
        logits=model(image).logits
        if not torch.isfinite(logits).all():
            raise ValueError("Nonfinite facade evidence")
        label=F.interpolate(logits,(512,512),mode="bilinear",align_corners=False)[0].argmax(0)
        return base64.b64encode(cv2.imencode(".png",label.byte().cpu().numpy())[1]).decode()


def labels(wall,valid):
    raw=wall.get("evidence",{}).get("regions")
    if not raw:
        return np.zeros(valid.shape,np.uint8)
    data=cv2.imdecode(np.frombuffer(base64.b64decode(raw),np.uint8),0)
    return cv2.resize(data,valid.shape[::-1],interpolation=cv2.INTER_NEAREST)*valid
