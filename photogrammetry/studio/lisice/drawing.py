import sys,json,math,collections
from pathlib import Path
sys.path.insert(0,'work/studydeps')
from notes import notes
d=Path(__file__).parent
root=d/'release'
def read(p):return json.loads(Path(p).read_bytes())
obj={int(k):v for k,v in read(d/'objects.json').items()}
rank={int(k):v for k,v in read(d/'rank.json').items()}
def coverage(n):return sum(r['pixels'] for r in rank[n])
order=sorted([n for n in obj if n<100],key=lambda n:-coverage(n))+list(range(101,117))
def folder(n):return next(root.glob(obj[n]['id']+'_*'))
def model(n):
 f=folder(n)
 return read(f/(f.name+'.json'))
def layer(tag):
 if tag in ('pane','sill','shutter','frame','mullion','enclosure'):return 'GLAZING'
 if tag in ('roofMesh','gutter','cap','ridge','flue','sheet','stair head','pipe'):return 'ROOF'
 if tag in ('deck','corbel','rail','side rail','infill','return','lip','balcony soffit','planter'):return 'TERRACE'
 return 'ENVELOPE'
def project(m,plan):
 polys=[]
 for b in m['boxes']:
    x,y,z,w,h,t,col,tag=b[:8]
    if tag=='roofMesh':
        v=b[11]['xyz']
        for i,c in enumerate(b[11]['colors']):
            tri=v[9*i:9*i+9]
            p=[(a,-e if plan else u) for a,u,e in zip(tri[::3],tri[1::3],tri[2::3])]
            if abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1])))>.0001:polys.append((sum(tri[1 if plan else 2::3])/3,p,c,tag))
        continue
    if tag in ('plant','picket','vent','inner rail') or (plan and tag in ('frame','mullion','shutter','sill','pane','pipe','infill','enclosure')):continue
    a=b[10] if len(b)>10 else 0
    C,S=math.cos(a),math.sin(a)
    corners=[(x+i*C+j*S,z+j*C-i*S) for i,j in [(-w/2,-t/2),(w/2,-t/2),(w/2,t/2),(-w/2,t/2)]]
    if plan:p=[(i,-j) for i,j in corners];depth=y+h/2
    else:
        l,r=min(corners)[0],max(corners)[0]
        p=[(l,y-h/2),(r,y-h/2),(r,y+h/2),(l,y+h/2)]
        depth=max(j for i,j in corners)
    polys.append((depth,p,col,tag))
 polys.sort(key=lambda t:-t[0])
 seen=set();out=[]
 for r,p,c,tag in polys:
    key=tuple(round(q,3) for pt in p for q in pt)
    if key not in seen:out.append((p,c,tag));seen.add(key)
 X,Y=zip(*(q for p,c,t in out for q in p))
 return (min(X),min(Y),max(X),max(Y)),out[::-1]
