from drawing import *
import re
home=Path('overfittedExports')
viewer=home/'Novo_Lisice_3D'
sites=read(viewer/'index.json')['sites']
titles=['ASNOM 2–32','ASNOM 34–42','ASNOM 44–74','Bato 1–9, 51 and 55','Bato 11–37','Bato 39–43','Bato 61–91','Western services and church','School and kindergarten']
def group(s):
 a=s['name']
 if a.startswith(('Bato','ASNOM')):
    n=int(a.split()[1].split('/')[0])
    if a.startswith('ASNOM'):return 0 if n<=32 else 1 if n<=42 else 2
    return 3 if n<=9 or n in (51,55) else 4 if n<=37 else 5 if n<=43 else 6
 if a.startswith(('School','Kindergarten')):return 8
 if a=='Neighbourhood annex':return 6
 return 7
sites.sort(key=lambda s:(group(s),int((re.findall(r'\d+',s['name'])or [999])[0]),s['name']))
assert len(sites)==len(set(s['id'] for s in sites))==93
groups=[[] for _ in titles]
for i,s in enumerate(sites):
 s.update(page=i+8,key=chr(65+group(s)),code=f'{i+8:02}')
 groups[group(s)].append(s)
tmp=Path('tmp/pdfs/all93')
dest=Path('output/cad/Novo_Lisice_93')
for p in (dest/'Buildings',dest/'Plans',tmp):p.mkdir(exist_ok=True,parents=True)
def source(s):return home/s['stem']
def transform(s,x,y):
 u,v,a=s['mapped']
 return u+x*math.cos(a)-y*math.sin(a),v+x*math.sin(a)+y*math.cos(a)
def local(s):
 u,v,a=s['mapped']
 for x,y in s['ring'][:-1]:yield (x-u)*math.cos(a)+(y-v)*math.sin(a),-(x-u)*math.sin(a)+(y-v)*math.cos(a)
def bounds(ss):
 x,y=zip(*(p for s in ss for p in s['ring']))
 return min(x),min(y),max(x),max(y)
def loadproj(s):
 import gzip
 return json.loads(gzip.decompress((tmp/(s['id']+'.gz')).read_bytes()))
