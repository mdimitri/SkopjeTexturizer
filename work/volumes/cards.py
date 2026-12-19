from refit import *
from contextlib import closing
from backend.facade_atlas.camera_check import Camera
import base64,math
folder=store.ROOT/"photogrammetry"/"facade_review_194"
folder.mkdir(exist_ok=True)
frames=cameras()
meta=mv.read(archive/"results.json")
models=mv.read(root/"models.json")
cams={v['idx']:v['camera'] for v in vs}
script=(src/"review.py").read_text(encoding="utf-8").split('cam.page.evaluate("""')[1].split('"""')[0]
script=script.replace("const meshes=models.map","if(window.destroy)window.destroy();window.destroy=()=>renderer.dispose();const meshes=models.map")
def pick(k):
 m=models[k]
 opts=[v for v in vs if v["osm"]==k and v["idx"] in frames]
 def quality(v):return v['pixels']*v['incidence']**.7*min(1,v['coverage']*3)
 opts.sort(key=quality,reverse=True)
 chosen=[]
 if opts:chosen=[opts[0]["idx"]]
 elif not opts:
  # Score the angular proximity of the target center to the optical axis.
  scored=[]
  for i,c in cams.items():
   if i not in frames:continue
   x,z=np.subtract(m["center"],[c["x"],c["z"]])
   d=math.hypot(x,z)
   diff=abs((math.degrees(math.atan2(x,z))-c["yaw"]+180)%360-180)
   if diff>.38*c["fov"] or d<7:continue
   scored.append((diff+abs(d-36)*.38-(40 if frames[i]["osm_building_id"]==k else 0),i))
  chosen=[min(scored)[1]]
 for v in opts:
  if len(chosen)>=2:break
  i=v["idx"]
  if i==chosen[0] or v['pixels']<16000:continue
  if v["face"]!=opts[0]["face"] or abs(v['eye']-opts[0]['eye'])>12:chosen.append(i)
 return chosen,opts
def title(pic,txt):
 pic=cv2.copyMakeBorder(pic,35,0,1,1,cv2.BORDER_CONSTANT,value=(47,33,23))
 cv2.putText(pic,txt,(12,25),0,.64,(250,246,230),1,cv2.LINE_AA)
 return pic
def side(a,b,w):
 return np.hstack([cv2.resize(t,(w,round(w*t.shape[0]/t.shape[1])),interpolation=cv2.INTER_AREA) for t in (a,b)])
def photo(i):
 f=frames[i]
 return cv2.imread(str(store.ROOT/"captures"/f["dataset"]/f["file"]))
def name(i):return "AB"[i//100000]+" #"+str(i%100000)
def make(cam,k,num,model):
 choices,opts=pick(k)
 record=dict(k=k,num=num,views=[],district=meta[k]['district'],weak=meta[k]['camera'] is None,observations=len(opts),pixels=max([v["pixels"] for v in opts],default=0),changed=len(model.get("volumeFinish",{})),volumes=len(model.get("volumes",[])))
 small=[]
 for j,i in enumerate(choices):
  image=photo(i)
  c=dict(cams[i],id=0)
  mesh=cv2.imdecode(np.frombuffer(base64.b64decode(cam.page.evaluate("c=>window.render(c)",c)),np.uint8),1)
  image=cv2.resize(image,(1280,720),interpolation=cv2.INTER_AREA)
  mask=(np.max(abs(mesh.astype(float)-[237,230,220]),axis=2)>14).astype(np.uint8)
  x,y,w,h=cv2.boundingRect(mask)
  if min(w,h)<7:print('check empty',num,k,i)
  r=max(155,w*.56,h*.66)
  a=max(0,min(1280-round(2*r),round(x+w/2-r)))
  b=max(0,min(720-round(r*1.52),round(y+h/2-r*.76)))
  area=np.s_[b:b+round(r*1.52),a:a+round(2*r)]
  source=image[area];render=mesh[area]
  text=("%03d   "%num)+k+"   /   "+name(i)
  if record["weak"]:text+="   /   weak or obscured"
  pair=np.hstack([title(source,text),title(render,"Isolated refit   /   same camera")])
  file=("%03d"%num)+("-alt" if j else "")+".jpg"
  cv2.imwrite(str(folder/file),pair,[1,95])
  record["views"].append(dict(file=file,frame=name(i),idx=i,path=str((Path("..")/"captures"/frames[i]['dataset']/frames[i]['file']).as_posix())))
  def fit(im):
   s=min(355/im.shape[1],245/im.shape[0])
   h,w=[round(t*s) for t in im.shape[:2]]
   pic=np.full((245,355,3),(37,27,19),np.uint8)
   pic[(245-h)//2:(245-h)//2+h,(355-w)//2:(355-w)//2+w]=cv2.resize(im,(w,h),interpolation=cv2.INTER_AREA)
   return pic
  small.append(np.hstack([fit(source),fit(render)]))
 if len(small)>1:extra=cv2.resize(small[1],(440,152),interpolation=cv2.INTER_AREA)
 else:
  top=cv2.imread(str(archive/("top-"+k+".jpg")))
  extra=np.hstack([cv2.resize(top[:,:482],(212,213)),cv2.resize(top[:,-482:],(212,213))])
 space=np.full((245,440,3),(37,27,19),np.uint8)
 space[:extra.shape[0],:extra.shape[1]]=extra
 cv2.putText(space,("Second view "+name(choices[1]) if len(choices)>1 else "Overhead / prior roof"),(6,234),0,.48,(255,240,229),1,cv2.LINE_AA)
 proof=title(np.hstack([small[0],space]),text if len(small)==1 else str(num)+"   "+k+"   "+name(choices[0]))
 (out/"inspect").mkdir(exist_ok=True)
 cv2.imwrite(str(out/"inspect"/("%03d.jpg"%num)),proof,[1,92])
 mv.write(out/"inspect"/("%03d.json"%num),record)
order=sorted(meta,key=lambda k:(meta[k]["district"],meta[k]["camera"] is None,k))
mv.write(out/"order.json",order)
with closing(Camera()) as cam:
 cam.start()
 print(cam.device)
 for n,k in enumerate(order,1):
  if (out/"inspect"/("%03d.json"%n)).exists():continue
  path=root/"new"/(k+".json")
  while not path.exists():time.sleep(2)
  m=mv.read(path)
  cam.page.evaluate(script,[{x:m[x] for x in ("boxes","angle","center")}])
  make(cam,k,n,m)
  print(n,k,flush=True)
