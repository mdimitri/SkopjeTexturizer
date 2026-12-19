from group import *
# Family, number of levels, facade, secondary material, transverse wall offsets in metres, eave changes in metres.
profiles={
18:('wing',10,'deddd2','697987',[1,-4,2,-3,1],[0,-1,.6,-1,0]),
8:('wing',9,'dfdcd0','545568',[-3,1,-1,2,-4],[0,.6,-1,.7,0]),
16:('wing',9,'ebe6d9','506780',[1,-3,2,-4,0],[1,-.8,1,-.6,0]),
14:('wing',10,'e7e2d4','567388',[1,-4,1],[1,-1,.7]),
20:('wing',10,'e2ddcc','756e66',[0,-3,1],[.8,-.4,1]),
12:('wing',9,'dedbd1','71808b',[0,2,-1],[0,.8,-1]),
2:('gate',8,'ccae77','bbb5a9',[0,-5,0],[1,-1,.6]),
4:('gate',8,'d0b77e','c9c4b8',[0,-5,0],[1,-1,1]),
28:('cream',6,'e6dfce','bfa989',[0,-1,0],[0,.55,0]),
32:('cream',6,'e5e0d1','c3b099',[0,-2,0,-1,1],[0,-.8,0,-.4,.4]),
38:('tower',9,'ddd6c9','738293',[0,-1,0],[0,2,0]),
40:('tower',16,'dedbcf','62788b',[0,-3,0],[1,2,0]),
42:('tower',12,'dcd9ce','8294a0',[0,-2,0],[0,1.5,.4]),
34:('brick',6,'af6349','d3cbbb',[0,-1,.4],[0,-.3,0]),
36:('brick',6,'aa5b42','d7ccba',[0,-1,0],[0,0,.4]),
51:('shop',8,'d3cec2','a29c8f',[4,-6],[0,.7]),
55:('split',8,'d1c9b8','aaa297',[0,-4,.3],[0,-1,.7]),
1:('brick',9,'ac5740','d9cebb',[0,-1],[0,0]),
3:('shop',6,'cbbda4','998c7a',[-2,1],[0,-.6]),
5:('shop',6,'d6c6b3','a69486',[2,-4],[-.7,0]),
7:('brick',7,'b46047','cfb8a2',[0,-1.5,0],[0,0,.3]),
9:('brick',7,'ba6950','e1c4a8',[0,-1,0],[.4,0,0]),
6:('low',4,'dfdbce','ad907a',[-3,2,2,-3],[0,.3,.2,0]),
10:('low',4,'dedace','928d82',[2,0,-5,-2],[0,.3,-.4,0]),
22:('low',5,'dddcd2','899199',[-2,-4,1,-2,2],[0,0,.8,.2,0]),
24:('low',5,'deded5','8b969f',[1,0,2,-1,0],[0,-.6,.5,-.4,0]),
26:('low',4,'e4ddc9','b49579',[1,1,-2,-1],[0,.4,0,0]),
30:('low',4,'dfd9ca','bbb097',[-1,0,1,-1,1],[0,-.6,.4,0,0])}
matches={18:56,8:18,16:18,14:16,20:18,12:8,2:4,4:2,28:32,32:28,38:42,42:40,40:42,34:36,36:34,51:55,55:51,1:9,3:5,5:3,7:9,9:7,6:4,10:12,22:16,24:18,26:28,30:32}
for i,(kind,levels,color,accent) in enumerate([
('station',2,'d7d4cb','87877e'),('retail',2,'515559','b32629'),('retail',2,'474b50','c02926'),('market',1,'d4cfc5','c34027'),('wash',1,'d6d3c6','be2e2a'),('retail',1,'efebe2','b52d34'),('fuel',1,'d4d0c4','c02d2b'),('market',1,'d8dcde','bc2830'),('fuel',1,'e6e5dc','b12627'),('chapel',1,'e1c9a1','9e6538'),('school',2,'e6d9b8','af8966'),('school',2,'e4d7bb','b69475'),('hall',1,'dfd8c6','bda681'),('school',2,'e4d7bb','ad8965'),('nursery',2,'eee8c8','506988'),('hall',1,'ded4bd','9b8876')],101):profiles[i]=kind,levels,color,accent,[0],[0]
prefer={8:1385,38:73,42:1108,1:498,3:518,36:94,104:1056,108:110882}
def configure(n,stage):
 kind,k,wall,accent,off,up=profiles[n]
 c,a,r=layout(n);W,D=np.ptp(r,axis=0)
 pitch={18:2.99,8:3.03,16:3.04,38:3.02,40:2.91,42:2.95,34:2.93,36:2.93,55:3.08,51:3.05}.get(n,3.0)
 if n>=100:pitch={101:3.36,102:4.7,103:4.5,104:7.7,105:3.8,106:4.6,107:5.25,108:4.7,109:5.1,110:4.8,113:8,115:3.46,116:4.4}.get(n,3.7)
 cuts=np.linspace(-W/2,W/2,len(off)+1)
 if kind in ('gate','split'):cuts=[-W/2,-2.36,2.36,W/2]
 if kind=='tower':cuts=[-W/2,-4.29,4.29,W/2]
 if n==51:cuts=[-W/2,1,W/2]
 if n==18:cuts=[-W/2,-23,-10,5,21,W/2]
 runs=[]
 for i,(l,h) in enumerate(zip(cuts,cuts[1:])):
    f=D/2+off[i];b=-D/2
    if n in [51,3,5]:f,b={51:[(14,-4),(3,-14)],3:[(8,-10),(10,-5)],5:[(12,-5),(6,-12)]}[n][i]
    if n==101:l,h,f,b=-29,25,20,5
    if n==116:l,h,f,b=3,14,7,-7
    if n==106:l,h,f,b=-8,8,7,-9
    if kind=='low':b=f-min(14,D)
    if kind=='wing':b+=2 if i%2 else 0
    if kind=='cream' and i%2:b+=5
    if stage==0:f,b=D/2,-D/2
    runs.append([l,h,f,b,k,k*pitch+(up[i] if stage else 0)])
 cams=sorted(rank[n],key=lambda t:t['i']!=prefer.get(n))
 views={v['i']:dict(camera=v['camera'],pixels=v['pixels']) for v in cams[:2]}
 return dict(family=kind,pitch=pitch,views=views,runs=runs,wall=wall,accent=accent,stage=stage,context=matches.get(n),title=obj[n]['title'],outline=r.tolist())
if __name__=='__main__':
 for n in order:(d/f'fit{n}.json').write_text(json.dumps(configure(n,int(sys.argv[1])),indent=2))
