from all_sites import *
import numpy as np,cv2,base64,csv
from contextlib import closing
from backend.facade_atlas.camera_check import Camera
stage=Path('work/novo93_refine')
def save(p,im):assert cv2.imwrite(str(p),im,[1,95])
def panel(im,text,w=800,h=None):
    im=cv2.resize(im,(w,h or round(w*9/16)),interpolation=cv2.INTER_AREA)
    im=cv2.copyMakeBorder(im,31,0,1,1,cv2.BORDER_CONSTANT,value=(44,34,24))
    cv2.putText(im,text,(10,22),0,.55,(244,244,238),1,cv2.LINE_AA);return im
def path(s,sfx):return stage/s['stem']/(s['stem']+sfx+'.jpg')
def review(cam,s,m,num):
    a=m['angle'];n=s['page'];name=s['name']
    def draw(c):
        return cv2.imdecode(np.frombuffer(base64.b64decode(cam.page.evaluate('c=>window.render(c)',dict(c,id=num))),np.uint8),1)
    bs=np.array([b[:6]for b in m['boxes']if b[7]!='roofMesh'])
    x,h,z=2*np.max(abs(bs[:,:3])+bs[:,3:6]/2,0);h/=2
    dist=max(15,x*1.04+z*.55,h*1.74+z*.55)
    def orbit(u,v,y,cy,lens=37):
        return draw(dict(b=num,y=cy,lens=lens,orbit=[u*math.cos(a)+v*math.sin(a),y-cy,-u*math.sin(a)+v*math.cos(a)]))
    front=orbit(-.34*dist,dist,.5*h+.17*dist,.5*h)
    back=orbit(.46*dist,-dist,.5*h+.39*dist,.5*h)
    top=orbit(0,.01,985+h*.5,h*.5,math.degrees(2*math.atan(max(z,x*.5625)*.57/985)))
    save(path(s,'-both-sides'),np.hstack([panel(front,name+' / revision 03',750),panel(back,'Reverse / inferred',750)]))
    save(stage/s['stem']/'cycle3.jpg',front)
    save(stage/s['stem']/'overhead.jpg',top)
    save(stage/s['stem']/'oblique.jpg',orbit(.75*dist,.76*dist,h*.56+dist*.68,h*.55,38))
    if path(s,'-roof').exists():
        old=cv2.imread(str(path(s,'-roof')))
        save(path(s,'-roof'),np.hstack([old[:,:802],panel(top,name+' / roof 03')]))
    u=m['studio'];views=u.get('fit',{}).get('views',u.get('registration',{}).get('cameras',{}))
    if not views:return
    if n in [66,67,68]:
        ds=sorted(Path('captures').glob('skopje_region_20261218*'))
        frames={j*10000+int(q['idx']):p/q['file'] for j,p in enumerate(ds) for q in csv.DictReader(open(p/'manifest.csv',encoding='utf-8-sig'))}
        items=[]
        for key,r in views.items():
            i=int(key);im=cv2.imread(str(frames[i%100000]))
            items.append(np.hstack([panel(im,name+' / photo '+key),panel(draw(r['camera']),'Model / '+key)]))
        save(path(s,'-street'),np.vstack(items))
    elif path(s,'-street').exists():
        old=cv2.imread(str(path(s,'-street')));items=[]
        for i,(key,r) in enumerate(views.items()):
            if (i+1)*481>len(old):break
            items.append(np.hstack([old[i*481:(i+1)*481,:802],panel(draw(r['camera']),name+' / model 03 / '+key)]))
        if items:save(path(s,'-street'),np.vstack(items))
if __name__=='__main__':
 picks=[s for s in sites if (s['page'] in [26,27,28])==('tower'in sys.argv)]
 js=(d.parent/'osm_38004600/viewer.js').read_text().replace('camera.fov=39','camera.fov=c.lens??39').replace('-65,76,-93','-45,78,74').replace('1.55','1.45').replace('window.render=(c)=>','window.release=()=>{renderer.dispose();renderer.forceContextLoss()};window.render=(c)=>')
 with closing(Camera()) as cam:
    cam.start();print(cam.device,flush=True)
    for i in range(0,len(picks),4):
        subset=picks[i:i+4]
        models=[read(stage/s['stem']/(s['stem']+'.json'))for s in subset]
        cam.page.evaluate(js,[{k:m[k]for k in ('boxes','angle','center')}for m in models])
        for j,(s,m)in enumerate(zip(subset,models)):review(cam,s,m,j)
        cam.page.evaluate('window.release()')
        print(i+len(subset),flush=True)
