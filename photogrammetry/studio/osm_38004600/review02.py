from render_import import *
from design02 import build
from register02 import camera,marks,project,points,prior
import math
m=build(m)
dest=here/'02'
dest.mkdir(exist_ok=True)
(dest/'model.json').write_text(json.dumps(m))
export(dest/'tower.glb',m['boxes'])
reg=m['studio']['registration']
params=reg['params']
def label(a,text):
 a=cv2.copyMakeBorder(a,29,0,1,1,cv2.BORDER_CONSTANT,value=(47,34,26))
 cv2.putText(a,text,(10,20),0,.51,(255,246,236),1,cv2.LINE_AA)
 return a
with closing(Camera()) as cam:
 cam.start()
 print(cam.device)
 old=read('01/model.json')
 cam.page.evaluate((here/'viewer.js').read_text().replace('-65,76,-93','95,68,-9').replace('1.55','1.38').replace('0xfff7ee,2.3','0xfff7ee,1.72'),[{k:q[k] for k in ('boxes','angle','center')} for q in (old,m)])
 def draw(c,n=1):
  pixels=cam.page.evaluate("c=>window.render(c)",dict(c,id=n))
  return cv2.imdecode(np.frombuffer(base64.b64decode(pixels),np.uint8),1)
 for i,r in meta.items():
  if not r['walls']:continue
  key={'1218':'398','389':'385'}.get(i,i)
  c=reg['cameras'].get(key,{}).get('camera',camera(int(i)))
  photo=cv2.imread(str(ds/r['row']['file']))
  latest=draw(c)
  prev=draw(c,0)
  cv2.imwrite(str(dest/(i+'.jpg')),latest,[1,96])
  clips=[photo,prev,latest]
  cv2.imwrite(str(dest/(i+'-full.jpg')),np.hstack(clips),[1,94])
  def crop(x,y,w,h):
   pic=np.hstack([label(q[y:y+h,x:x+w],s) for q,s in zip(clips,['Photo A '+i,'01 / same camera','02 / Bato 600'])])
   cv2.imwrite(str(dest/(i+'-crop.jpg')),pic,[1,97])
  if i in ['382','386','390','1213']:crop(265 if i=='1213' else 482 if i=='390' else 365,32,494,590)
  elif i in ['385','392','398','384','388','1216','371','402','396','1210']:
   crop({'385':335,'392':492,'398':860,'384':454,'388':425,'1216':865,'371':0,'402':860,'396':714,'1210':0}[i],0 if i in ['398','371','402','1210'] else 90,420,556 if i in ['398','371','402','1210'] else 490)
 for j,(u,v,y) in enumerate([(43,-81,24),(-63,69,24),(54,73,31),(-42,37,96)]):
  a=m['angle']
  q=draw(dict(b=1,y=22,orbit=[u*math.cos(a)+v*math.sin(a),y-22,-u*math.sin(a)+v*math.cos(a)]))
  cv2.imwrite(str(dest/f'orbit{j}.jpg'),q[:,310:970],[1,97])
