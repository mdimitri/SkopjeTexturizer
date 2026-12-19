from east import *
from backend.facade_atlas.camera_check import Camera
import base64
from contextlib import closing
def save(name,im):
 cv2.imwrite(str(d/(name+'.jpg')),im,[1,96])
def title(img,s):
 res=cv2.copyMakeBorder(img,31,0,1,1,cv2.BORDER_CONSTANT,value=(44,34,24))
 cv2.putText(res,s,(11,22),0,.55,(245,245,245),1,cv2.LINE_AA)
 return res
def resize(im,w):
 return cv2.resize(im,(w,round(im.shape[0]*w/im.shape[1])),interpolation=cv2.INTER_AREA)
targets=[int(t) for t in sys.argv[1:]] or list(picks)
with closing(Camera()) as cam:
 cam.start();print(cam.device)
 js=(d.parent/'osm_38004600/viewer.js').read_text().replace('-65,76,-93','-56,85,91').replace('camera.fov=39','camera.fov=c.lens??39')
 def draw(c):
    pixels=cam.page.evaluate("c=>window.render(c)",dict(c,id=0))
    return cv2.imdecode(np.frombuffer(base64.b64decode(pixels),np.uint8),1)
 with ThreadPoolExecutor(4) as pool:
    models=list(pool.map(build,targets))
 for n,m in zip(targets,models):
    a=m['angle']
    sx,sz=-40*math.cos(a)+88*math.sin(a),40*math.sin(a)+88*math.cos(a)
    cam.page.evaluate(js.replace('-56,85,91',f'{sx},64,{sz}').replace('1.55','1.28'),[{k:m[k] for k in ('boxes','angle','center')}])
    reg=m['studio']['fit'];runs=reg['runs']
    w=runs[-1][1]-runs[0][0];cx=(runs[-1][1]+runs[0][0])/2
    pairs=[]
    for i,rec in reg['views'].items():
        pic=photo(int(i));fit=draw(rec['camera'])
        pair=np.hstack([title(resize(a,800),f'ASNOM {n}   /   '+s) for a,s in [(pic,'photo '+i),(fit,'model   /   '+i)]])
        pairs.append(pair)
    if pairs:save(str(n),np.vstack(pairs));save(f'check{n}',resize(np.vstack(pairs),820))
    def orbit(u,v,y,cy,lens):
        a=m['angle']
        return draw(dict(b=0,y=cy,lens=lens,orbit=[u*math.cos(a)+v*math.sin(a),y-cy,-u*math.sin(a)+v*math.cos(a)]))
    cy=max(r[4] for r in runs)*1.5
    dist=max(64,w*1.29)
    front=orbit(-dist*.29,dist,cy+3,cy,38)
    rear=orbit(dist*.39,-dist,cy+24,cy,38)
    top=orbit(0,.01,cy+985,cy,4.43)
    save('orbit'+str(n),np.hstack([title(resize(a,750),f'ASNOM {n}   /   '+s) for a,s in [(front,'contextual elevation' if n in inner else 'street elevation'),(rear,'reverse   /   inferred')]]))
    sat=cv2.imread(str(d/f'sat{n}.jpg'))
    save('top'+str(n),np.hstack([title(cv2.copyMakeBorder(resize(sat,800),72,72,0,0,cv2.BORDER_CONSTANT),f'{n}   /   satellite'),title(resize(top,800),'roof study')]))
