import os
os.environ['HF_HUB_OFFLINE']='1'
from common import *
import base64, json, time, torch
from PIL import Image
from transformers import AutoProcessor,AutoModelForZeroShotObjectDetection,SegformerForSemanticSegmentation,Sam2Processor,Sam2Model
from torchvision.ops import nms
torch.set_num_threads(2)
bench=out/'bench'
weights=bench/'weights'
records=json.loads((bench/'sample.json').read_bytes())['images']
dirs=[bench/('%02d'%i) for i in range(1,11)]
def load(cls,name):
    return cls.from_pretrained(str(weights/name),local_files_only=True)
@torch.inference_mode()
def segment():
    from transformers import SegformerImageProcessor
    from torch.nn import functional as F
    net=load(SegformerForSemanticSegmentation,'segformer-b0-facade-cmp').eval().cuda()
    proc=load(SegformerImageProcessor,'segformer-b0-facade-cmp')
    for rec,f in zip(records,dirs):
        im=Image.open(f/'input.png').convert('RGB')
        x=proc(images=im,return_tensors='pt').to('cuda')
        scores=F.interpolate(net(**x).logits,size=im.size[::-1],mode='bilinear',align_corners=False)
        pred=scores.argmax(1)[0].byte().cpu().numpy()
        pred[cv2.imread(str(f/'use.png'),0)==0]=0
        cv2.imwrite(str(f/'recipe.png'),pred)
        print(rec['name'],np.bincount(pred.ravel()))
@torch.inference_mode()
def grounded():
    dp=load(AutoProcessor,'grounding-dino-tiny')
    dm=load(AutoModelForZeroShotObjectDetection,'grounding-dino-tiny').cuda().eval()
    sp=load(Sam2Processor,'sam2.1-hiera-tiny')
    sm=load(Sam2Model,'sam2.1-hiera-tiny').cuda().eval()
    prompts=['window. balcony. railing. door. shopfront. wall. roof.']
    for rec,f in zip(records,dirs):
        if (f/'joint.png').exists():continue
        t=time.time()
        im=Image.open(f/'input.png').convert('RGB')
        w,h=im.size
        use=cv2.imread(str(f/'use.png'),0)>0
        pred=np.zeros((h,w),np.uint8)
        confidence=np.zeros((h,w),np.float32)
        instances=[]
        for cls,prompt in enumerate(prompts,1):
            inputs=dp(images=im,text=prompt,return_tensors='pt').to('cuda')
            outputs=dm(**inputs)
            res=dp.post_process_grounded_object_detection(outputs,inputs.input_ids,threshold=.27,text_threshold=.23,target_sizes=[(h,w)])[0]
            boxes=res['boxes'].cpu()
            scores=res['scores'].cpu()
            boxes[:,0::2].clamp_(0,w)
            boxes[:,1::2].clamp_(0,h)
            for i in nms(boxes,scores,.5)[:128]:
                a,b,c,d=boxes[i].tolist()
                if min(c-a,d-b)<3 or (c-a)*(d-b)>.55*w*h:continue
                label=res['text_labels'][i]
                cls=next((k for name,k in [('window',1),('balcony',2),('railing',2),('door',3),('shopfront',3)] if label==name),0)
                if not cls:continue
                instances.append(dict(label=label,box=[a,b,c,d],score=float(scores[i]),category=cls,prompt=prompt))
        print(rec['name'],len(instances),'boxes')
        embeddings=None
        masks=[]
        for j in range(0,len(instances),12):
            group=instances[j:j+12]
            data=sp(images=im,input_boxes=[[r['box'] for r in group]],return_tensors='pt').to('cuda')
            if embeddings is None:embeddings=sm.get_image_embeddings(data.pixel_values)
            res=sm(image_embeddings=embeddings,input_boxes=data.input_boxes,multimask_output=False)
            batch=sp.post_process_masks(res.pred_masks.cpu(),data.original_sizes.cpu())[0].reshape(-1,h,w).numpy()
            for item,mask,q in zip(group,batch,res.iou_scores.flatten().tolist()):
                mask=mask.astype(bool)&use
                masks.append(np.packbits(mask))
                item['quality']=q
                item['pixels']=int(mask.sum())
                score=item['score']*max(.01,q)
                win=mask&(confidence<score)
                pred[win]=item['category']
                confidence[win]=score
        (f/'joint.json').write_text(json.dumps(instances,indent=2))
        np.savez_compressed(f/'joint.npz',packed=masks,shape=[h,w])
        cv2.imwrite(str(f/'joint.png'),pred)
        print(rec['name'],np.bincount(pred[use]),round(time.time()-t,2))
print(torch.cuda.get_device_name())
if not all((f/'recipe.png').exists() for f in dirs):segment()
torch.cuda.empty_cache()
grounded()
