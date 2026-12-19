from render_import import *
from bato_design import build
import math,csv
out=here/'bato_review'
frames={int(r['idx']):r for r in csv.DictReader(open(ds/'manifest.csv',encoding='utf-8-sig'))}
addresses=[39,41,43]
models=[build(read(f'bato_review/{a}-pose.json'),a) for a in addresses]
def title(img,s):
    res=cv2.copyMakeBorder(img,34,0,1,1,cv2.BORDER_CONSTANT,value=(44,34,24))
    cv2.putText(res,s,(12,23),0,.57,(245,245,245),1,cv2.LINE_AA)
    return res
def save(name,pic):
    cv2.imwrite(str(out/(name+'.jpg')),pic,[1,97])
    cv2.imwrite(str(out/(name+'-small.jpg')),cv2.resize(pic,None,fx=.54,fy=.54,interpolation=cv2.INTER_AREA))
crops={39:[(1209,580,80),(371,350,112),(1211,340,65),(385,650,130)],41:[(382,380,30),(398,770,0),(390,460,30),(1213,260,5)],43:[(393,380,40),(396,440,48),(1216,510,25),(384,0,0)]}
with closing(Camera()) as cam:
    cam.start()
    print(cam.device)
    cam.page.evaluate((here/'viewer.js').read_text().replace('-65,76,-93','95,68,-9').replace('1.55','1.45').replace('0xfff7ee,2.3','0xfff7ee,1.72'),[{k:q[k] for k in ('boxes','angle','center')} for q in models])
    for a,model in zip(addresses,models):
            count=model['studio']['levels']-1
            for face in range(4):
                decks=[r for r in model['boxes'] if r[8]==face and r[7]=='slab' and max(r[3],r[5])>4]
                assert len(decks)==2*(count-int(face%2 and a!=41)),(a,face,len(decks))
            assert all(min(r[3:6])>0 for r in model['boxes'])
    overview=[]
    for j,(a,m) in enumerate(zip(addresses,models)):
        def draw(c):
            pixels=cam.page.evaluate("c=>window.render(c)",dict(c,id=j))
            return cv2.imdecode(np.frombuffer(base64.b64decode(pixels),np.uint8),1)
        panels=[]
        for i,x,y in crops[a]:
            c=m['studio']['registration']['cameras'][str(i)]['camera']
            photo=cv2.imread(str(ds/frames[i]['file']))
            row=np.hstack([title(pic[y:y+560,x:x+510],s) for pic,s in [(photo,f'Bato {a}   /   photo {i}'),(draw(c),f'Bato {a}   /   preview')]])
            panels.append(row)
        save(str(a),np.vstack(panels[:2]))
        save(str(a)+'-extra',np.vstack(panels[2:]))
        def orbit(u,v,y,cy):
            r=m['angle']
            return draw(dict(b=j,y=cy,orbit=[u*math.cos(r)+v*math.sin(r),y-cy,-u*math.sin(r)+v*math.cos(r)]))
        h=m['studio']['registration']['params'][6]
        side=-1 if a==41 else 1
        overview.append([title(orbit(42,side*76,22,22)[:,375:905],f'Bato {a}   /   stair elevation'),title(orbit(-47,-side*72,34,22)[:,375:905],f'{a}   /   opposite corner, partly inferred'),title(orbit(-33,side*46,h+48,h-5)[:,320:960],f'{a}   /   roof, inferred')])
    for k,name in enumerate(['lineup','reverse','roofs']):save(name,np.hstack([row[k] for row in overview]))
