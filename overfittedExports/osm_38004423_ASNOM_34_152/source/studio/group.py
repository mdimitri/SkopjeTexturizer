from pathlib import Path
import numpy as np,cv2,sys,json,csv,math
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from scipy.spatial.transform import Rotation
from backend.facade_atlas.survey import PROJ
d=Path(__file__).parent
read=lambda p:json.loads(Path(p).read_bytes())
obj={int(k):v for k,v in read(d/'objects.json').items()}
ids={n:v['id'] for n,v in obj.items()}
ds=sorted(Path('captures').glob('skopje_region_20261218*'))
frames={j*10000+int(r['idx']):p/r['file'] for j,p in enumerate(ds) for r in csv.DictReader(open(p/'manifest.csv',encoding='utf-8-sig'))}
def photo(i):return cv2.imread(str(frames[i%100000]))
if not (d/'rank.json').exists():
 data={n:{} for n in ids}
 for j in [0,1]:
    for v in read(f'work/connected/trial/views{j+1}.json'):
        if v['osm'] not in ids.values():continue
        n=next(n for n in ids if ids[n]==v['osm'])
        c=v['camera'];key=(round(c['x']),round(c['z']))
        if data[n].get(key,{}).get('pixels',0)<v['pixels']:
            data[n][key]=dict(camera=c,i=j*10000+v['idx'],pixels=v['pixels'],face=v['face'],ring=v['ring'])
 rank={n:sorted(a.values(),key=lambda v:-v['pixels']) for n,a in data.items()}
 (d/'rank.json').write_text(json.dumps(rank))
rank={int(k):v for k,v in read(d/'rank.json').items()}
order=sorted(ids,key=lambda n:-sum(v['pixels'] for v in rank[n]))
def ring(n):
 r=np.array(rank[n][0]['ring'] if rank[n] else [PROJ.to_local(*p) for p in obj[n]['points'][:-1]])
 return r
faces={}
for n in ids:
 r=ring(n);L=np.linalg.norm(np.roll(r,-1,axis=0)-r,axis=1)
 faces[n]=next((v['face'] for v in rank[n] if L[v['face']]>=.68*max(L)),int(L.argmax()))
@lru_cache(None)
def layout(n):
 r=ring(n);x=r[(faces[n]+1)%len(r)]-r[faces[n]];x/=np.linalg.norm(x)
 z=np.array([x[1],-x[0]])
 if (r[faces[n]]-r.mean(0))@z<0:x=-x;z=-z
 mat=np.array([x,z]);q=r@mat.T;ctr=(q.max(0)+q.min(0))/2
 return ctr@mat,np.arctan2(x[1],x[0]),q-ctr
def project(n,c,pts):
 center,a,_=layout(n)
 local=Rotation.from_euler('y',a).apply(pts)+[center[0]-c['x'],-c['y'],c['z']-center[1]]
 q=Rotation.from_euler('YXZ',[-c['yaw'],c['pitch'],c['roll']],degrees=True).inv().apply(local)
 return [640,360]+q[:,:2]*[1,-1]*640/(-q[:,2:]*np.tan(np.radians(c['fov']/2)))
if __name__=='__main__':
 for n in order:
    print(n,obj[n]['title'],obj[n]['tags'].get('building:levels'),np.ptp(layout(n)[2],0).round().astype(int),len(ring(n)),sum(v['pixels'] for v in rank[n])//1000,[(v['i'],v['face']) for v in rank[n][:3]])
