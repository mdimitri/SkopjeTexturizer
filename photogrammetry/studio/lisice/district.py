"""Bake the local basemap and verify the transforms of the exported district."""
import sys,json,hashlib,math
from pathlib import Path
import cv2,numpy as np
from shapely.geometry import Polygon
from backend.geometry import LocalProjection
from backend.satellite_tiles import load_region
sys.path.append('work/learning-500/vendor')
import osmium as osm
d=Path(__file__).parent
out=Path('overfittedExports/Novo_Lisice_3D')
out.mkdir(exist_ok=True)
proj=LocalProjection(42,21.43)
read=lambda p:json.loads(p.read_bytes())
around=read(d.parent/'bato_even/around.json')
sites=[]
for f in sorted(out.parent.glob('osm_*')):
 k=f.name.split('_')[1]
 if k not in around:continue
 a=read(f/(f.name+'.json'));info=a['asset']
 glb=f/(f.name+'.glb')
 assert hashlib.sha256(glb.read_bytes()).hexdigest()==info['sha256']
 x,y=a['center'];ang=a['angle']
 poly=Polygon([proj.to_local(*p) for p in around[k]['points']]).buffer(0)
 dist=poly.centroid.distance(__import__('shapely').Point(x,y))
 st=f/'source/settings.json'
 if st.exists():
    local=read(st)['ring']
    C,S=math.cos(ang),math.sin(ang)
    fit=Polygon([(x+u*C+v*S,y+u*S-v*C) for u,v in local]).buffer(0)
    error=poly.hausdorff_distance(fit)
 else:
    local=[((i-x)*math.cos(ang)+(j-y)*math.sin(ang),(i-x)*math.sin(ang)-(j-y)*math.cos(ang))for i,j in poly.exterior.coords]
    error=max(abs(min(w)+max(w))/2 for w in zip(*local))
 if error>.1 or dist>5: print(f.name,'centre',round(dist,3),'outline',round(error,3))
 name=info['address'].split(',')[0].replace('Bul. Vidoe Smilevski Bato','Bato').replace('Vidoe Smilevski Bato','Bato')
 # Preserve the fitted face direction. Snap only the rigid pose, never resize.
 ox,oy,oa=x,y,ang
 if error>.1:
    pts=np.array(poly.minimum_rotated_rectangle.exterior.coords)
    ox,oy=poly.minimum_rotated_rectangle.centroid.coords[0]
    axis=math.atan2(*(pts[1]-pts[0])[::-1])
    oa=axis+round((ang-axis)/(math.pi/2))*(math.pi/2)
 name=name.removeprefix('Bul. ')
 sites.append(dict(mapped=[ox,oy,oa],id=k,stem=f.name,name=name,x=x,north=y,angle=ang,ring=list(poly.exterior.coords),error=error,triangles=info['triangles'],description=info['description'],uncertainty=info['uncertainty']))
assert len(sites)==len({s['id'] for s in sites})==93
X,Y=zip(*(q for s in sites for q in s['ring']))
cx,cy=(min(X)+max(X))/2,(min(Y)+max(Y))/2
L=math.ceil(max(np.ptp(X),np.ptp(Y))+390)
print('extent',min(X),max(X),min(Y),max(Y),L,'worst',max(s['error']for s in sites),flush=True)
B=(cx-L/2,cy-L/2,cx+L/2,cy+L/2)
sat,tr=load_region((*proj.to_latlon(*B[:2]),*proj.to_latlon(*B[2:])),level=1)
lat,lon,la,lo=tr['bounds_latlon']
satB=(*proj.to_local(lat,lon),*proj.to_local(la,lo))
cv2.imwrite(str(out/'satellite.jpg'),cv2.resize(sat,(4096,4096))[:,:,::-1],[1,94])
N=5000;scale=N/L
img=np.full((N,N,3),(205,219,191),np.uint8)
ways=[]
for w in osm.FileProcessor('work/learning-500/macedonia.osm.pbf').with_locations().with_filter(osm.filter.EntityFilter(osm.osm.WAY)).with_filter(osm.filter.KeyFilter('highway','landuse','leisure','amenity','natural','area:highway')):
 if len(w.nodes)<2 or not w.nodes[0].location.valid():continue
 node=w.nodes[0]
 if abs(node.lat-42)>0.05 or abs(node.lon-21.48)>.05:continue
 p=np.array([proj.to_local(n.lat,n.lon)for n in w.nodes if n.location.valid()])
 if len(p)<2 or (p.max(0)<B[:2]).any() or (p.min(0)>B[2:]).any():continue
 q=np.rint((p-[B[0],B[3]])*[scale,-scale]).astype(np.int32)
 tags=dict(w.tags);h=tags.get('highway')
 if h:
    width={'primary':8,'secondary':7.4,'tertiary':7,'residential':5.7,'unclassified':5,'service':3.7,'footway':1.65,'steps':1.7,'cycleway':2.1,'path':1.4,'pedestrian':3.1,'living_street':4}.get(h,3.8)
    ways.append((width,q))
 elif w.is_closed():
    palette={'grass':(184,207,166),'park':(176,201,158),'garden':(181,205,160),'wood':(144,178,134),'parking':(183,188,183),'pitch':(149,184,147),'playground':(222,198,161),'paved':(211,209,196),'school':(212,219,199),'kindergarten':(211,221,192)}
    color=next((palette[v]for v in tags.values()if v in palette),None)
    if color:cv2.fillPoly(img,[q],color,cv2.LINE_AA)
for border in [True,False]:
 for w,q in sorted(ways,key=lambda t:t[0]):
    color=(221,219,207) if w<3.5 else (165,174,175) if w<6 else (138,151,157)
    cv2.polylines(img,[q],False,(237,232,218) if border else color,round(scale*(w+(1.15 if border else 0))),cv2.LINE_AA)
cv2.imwrite(str(out/'map.png'),cv2.resize(img,(4096,4096),interpolation=cv2.INTER_AREA)[:,:,::-1])
(out/'index.json').write_text(json.dumps(dict(sites=sites,bounds=B,satellite=satB),ensure_ascii=False),encoding='utf8')
print(len(ways),sum(s['triangles'] for s in sites))
