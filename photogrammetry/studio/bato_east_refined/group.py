from pathlib import Path
import json,csv,sys
from scipy.spatial.transform import Rotation
read=lambda p:json.loads(Path(p).read_bytes())
d=Path('photogrammetry/studio/bato_east_refined')
tags=read(d/'tags.json')
ids={int(e['tags']['addr:housenumber']):'osm_'+k for k,e in tags.items() if e['tags'].get('addr:housenumber') in '63 67 73 79 81 85 71 61 65 69 75 77 83 87 91 89'.split()}
ds=sorted(Path('captures').glob('skopje_region_20261218*'))
vs=[read(f'work/connected/trial/views{i}.json') for i in [1]]
import numpy as np,cv2
from concurrent.futures import ThreadPoolExecutor
frames={int(r['idx']):r for r in csv.DictReader(open(ds[0]/'manifest.csv',encoding='utf-8-sig'))}
def photo(i):return cv2.imread(str(ds[0]/frames[i]['file']))
def sheet(name,nums,w=355,cols=4):
 def tile(i):
  im=cv2.resize(photo(i),(w,round(w*9/16)),interpolation=cv2.INTER_AREA)
  cv2.putText(im,str(i),(6,25),0,.74,(0,255,255),2)
  return im
 with ThreadPoolExecutor(6) as pool:tiles=list(pool.map(tile,nums))
 while len(tiles)%cols:tiles.append(tiles[-1]*0)
 cv2.imwrite(str(d/(name+'.jpg')),np.vstack([np.hstack(tiles[i:i+cols]) for i in range(0,len(tiles),cols)]))
inner=[63,67,73,79,81,85,71]
faces={63:1,67:1,73:1,79:1,81:1,85:1,71:1,61:0,65:3,69:3,75:1,77:1,83:1,87:1,91:1,89:1,23:0,25:1,27:0,29:1,31:2,33:0,11:5,13:3,15:0,17:4,19:2,21:1,35:2,37:2}
from functools import lru_cache
@lru_cache(None)
def layout(n):
 r=read(Path('work/volumes/round3/trial/new')/(ids[n]+'.json'))
 ring=np.array(r['ring']);center=ring.mean(0)
 f=faces[n]
 x=ring[(f+1)%len(ring)]-ring[f];x/=np.linalg.norm(x)
 return center,np.arctan2(x[1],x[0]),(ring-center)@np.array([x,[x[1],-x[0]]]).T

picks={11:[310,316,326],13:[330,471,321],15:[476,1244,472],17:[473,453,445],19:[532,539,527],21:[441,438,1229],35:[339,1199,344],37:[293,298,307]}
picks={n:[] for n in [61,65,69,75,77,83,87,91,89]}
def camera(n,i):
 return dict(next(r for r in vs[0] if r['osm']==ids[n] and r['idx']==i)['camera'])
def project(n,c,pts):
 center,a,_=layout(n)
 local=Rotation.from_euler('y',a).apply(pts)+[center[0]-c['x'],-c['y'],c['z']-center[1]]
 q=Rotation.from_euler('YXZ',[-c['yaw'],c['pitch'],c['roll']],degrees=True).inv().apply(local)
 return [640,360]+q[:,:2]*[1,-1]*640/(-q[:,2:]*np.tan(np.radians(c['fov']/2)))
def rectify(n,i):
 r=layout(n)[2]
 im=photo(i)
 x,y=np.meshgrid(np.linspace(-40,40,1200),np.linspace(32,0,480))
 z=np.zeros_like(x)+r[faces[n],1]
 for j,(u,v) in enumerate(r):
    a,b=r[(j+1)%len(r)]
    if a-u>10:z[(x>=u)&(x<=a)]=v
 uv=project(n,camera(n,i),np.c_[x.flatten(),y.flatten(),z.flatten()]).astype(np.float32).reshape(*x.shape,2)
 pic=cv2.remap(im,uv,None,cv2.INTER_LINEAR)
 for k in range(0,1200,75):
    cv2.line(pic,(k,0),(k,479),(126,82,22),1)
    cv2.putText(pic,str(k//15-40),(k+1,469),0,.45,(0,255,255),1)
 for k in range(30,480,45):cv2.putText(pic,str(32-k//15),(555,k),0,.45,(0,255,255),1)
 cv2.putText(pic,f'{n} / {i}',(8,29),0,.7,(0,255,255),2)
 return pic
