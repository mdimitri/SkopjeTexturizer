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
def segment():
    net=load(SegformerForSemanticSegmentation,'segformer-b0-facade-cmp').eval().cuda()
    print(net.config.id2label,vp.facade_regions.network().config.id2label)
    for rec,f in zip(records,dirs):
        x,y,w,h=rec['rect']
        v=next(v for v in vs if v['scene']==rec['scene'] and v['label']==rec['label'])
        img,valid=vp.crop(v)
        raw=vp.facade_regions.predict(img)
        current=vp.facade_regions.labels({'evidence':{'regions':raw}},valid)
        cv2.imwrite(str(f/'native.png'),current[y:y+h,x:x+w])
        job=vp.prepare(v)
        probs=vp.predict([p for _,p in job[2]],net)
        # Reuse the exact same tile blender. Pad unused channels with zeros.
        vp.commit(job,np.pad(probs,((0,0),(0,0),(0,0),(0,7))),f/'marco-full.png')
        cv2.imwrite(str(f/'marco.png'),cv2.imread(str(f/'marco-full.png'))[y:y+h,x:x+w,0])
        print(rec['name'],'segformers done')
    vp.facade_regions.network.cache_clear()
@torch.inference_mode()
def grounded():
    dp=load(AutoProcessor,'grounding-dino-tiny')
    dm=load(AutoModelForZeroShotObjectDetection,'grounding-dino-tiny').cuda().eval()
    sp=load(Sam2Processor,'sam2.1-hiera-tiny')
    sm=load(Sam2Model,'sam2.1-hiera-tiny').cuda().eval()
    prompts=['window.','balcony. balcony railing.','entrance door. storefront.']
    for rec,f in zip(records,dirs):
        if (f/'grounded.png').exists():continue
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
            res=dp.post_process_grounded_object_detection(outputs,inputs.input_ids,threshold=.2,text_threshold=.17,target_sizes=[(h,w)])[0]
            boxes=res['boxes'].cpu()
            scores=res['scores'].cpu()
            boxes[:,0::2].clamp_(0,w)
            boxes[:,1::2].clamp_(0,h)
            for i in nms(boxes,scores,.5)[:128]:
                a,b,c,d=boxes[i].tolist()
                if min(c-a,d-b)<3 or (c-a)*(d-b)>.55*w*h:continue
                instances.append(dict(box=[a,b,c,d],score=float(scores[i]),category=cls,prompt=prompt))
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
        (f/'instances.json').write_text(json.dumps(instances,indent=2))
        np.savez_compressed(f/'masks.npz',packed=masks,shape=[h,w])
        cv2.imwrite(str(f/'grounded.png'),pred)
        print(rec['name'],np.bincount(pred[use]),round(time.time()-t,2))
print(torch.cuda.get_device_name())
if not all((f/'marco.png').exists() for f in dirs):segment()
torch.cuda.empty_cache()
grounded()
