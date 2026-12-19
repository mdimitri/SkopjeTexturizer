from common import *
import torch,time,json
torch.set_num_threads(2)
bench=out/'bench'
net=vp.facade_regions.network()
print(torch.cuda.get_device_name(),net.config.id2label)
def patches(img,side,stride=None,overlap=50):
    h,w=img.shape[:2]
    windows=[(0,0,w,h)]
    if stride and max(h,w)>stride+30:
        cols=max(1,int(np.ceil(w/stride)))
        rows=max(1,int(np.ceil(h/stride)))
        for j in range(rows):
            for i in range(cols):
                a=max(0,i*w//cols-overlap)
                b=max(0,j*h//rows-overlap)
                windows.append((a,b,min(w,(i+1)*w//cols+overlap)-a,min(h,(j+1)*h//rows+overlap)-b))
    for a,b,u,t in windows:
        s=(side-32)/max(u,t)
        p,q=round(u*s),round(t*s)
        canvas=np.full((side,side,3),(107,112,115),np.uint8)
        l,r=(side-p)//2,(side-q)//2
        canvas[r:r+q,l:l+p]=cv2.resize(img[b:b+t,a:a+u],(p,q))
        yield (a,b,u,t,l,r,p,q),canvas
def trial(img,side,stride,flip=False,overlap=50):
    stack=list(patches(img,side,stride,overlap))
    ims=[p for _,p in stack]
    if flip:ims.extend([p[:,::-1] for _,p in stack])
    data=[]
    for i in range(0,len(ims),4):
        data.extend(vp.predict(ims[i:i+4],net))
    if flip:data=[(x+y[:,::-1])/2 for x,y in zip(data[:len(stack)],data[len(stack):])]
    h,w=img.shape[:2]
    scores=np.zeros((h,w,13),np.float32)
    weight=np.zeros((h,w),np.float32)
    for i,(((a,b,u,t,l,r,p,q),_),prob) in enumerate(zip(stack,data)):
        roi=np.s_[b:b+t,a:a+u]
        yy,xx=np.mgrid[:t,:u].astype(np.float32)
        scale=prob.shape[0]/side
        field=cv2.remap(prob,((xx+.5)*p/u+l)*scale-.5,((yy+.5)*q/t+r)*scale-.5,cv2.INTER_LINEAR)
        blend=1. if not i else np.minimum(1.,np.minimum(np.minimum(xx+1,u-xx),np.minimum(yy+1,t-yy))/32.)
        scores[roi]+=field*(blend if not i else blend[:,:,None])
        weight[roi]+=blend
    return scores/np.maximum(weight,1.)[:,:,None],len(ims)
settings=dict(full512=(512,None),full768=(768,None),tile512=(512,470),tile768=(768,470),close=(512,280),wide=(512,470,False,88),flip=(512,470,True),closeflip=(512,280,True))
for n in (512,768):vp.predict([np.zeros((n,n,3),np.uint8)]*4,net)
for i in range(1,11):
    f=bench/('%02d'%i)
    img=cv2.imread(str(f/'input.png'))
    ok=cv2.imread(str(f/'use.png'),0)>0
    target=f/'tuning'
    target.mkdir(exist_ok=True)
    stats={}
    acc=[]
    def save(name,p):
        pred=np.argmax(p,2).astype(np.uint8)
        pred[~ok]=0
        cv2.imwrite(str(target/(name+'.png')),pred)
        if name=='tile512':
            same=(cv2.imread(str(f/'cmp.png'),0)==pred)[ok].mean()
            print('match',round(same*100,4))
    for name,args in settings.items():
        torch.cuda.synchronize()
        t=time.perf_counter()
        data,n=trial(img,*args)
        torch.cuda.synchronize()
        stats[name]=dict(ms=round(1000*(time.perf_counter()-t),2),patches=n,settings=args)
        save(name,data)
        if name in ('flip','closeflip','tile768'):acc.append(data)
    save('mix',sum(acc)/len(acc))
    (target/'stats.json').write_text(json.dumps(stats))
    print(i,sum(r['ms'] for r in stats.values()),'ms',torch.cuda.max_memory_allocated()//2**20,'MiB')
