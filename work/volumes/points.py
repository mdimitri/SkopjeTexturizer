from pathlib import Path
import numpy as np,cv2,json,collections,csv
root=Path('work/volumes/bench')
points=json.loads((root/'points.json').read_bytes())
rows=[]
times=collections.defaultdict(list)
accepted=dict(window=[3,8],balcony=[7],wall=[2,5,6,9,10,11],entry=[4,12])
colors=dict(window=(255,209,46),balcony=(38,144,255),wall=(200,200,200),entry=(98,239,166))
for i,r in enumerate(points,1):
 f=root/('%02d'%i)
 ok=cv2.imread(str(f/'use.png'),0)>0
 img=cv2.imread(str(f/'view.png'))
 for name,group in r.items():
    for x,y in group:
        if not ok[y,x]:print('invalid',i,x,y)
        cv2.circle(img,(x,y),5,(0,0,0),2)
        cv2.circle(img,(x,y),4,colors[name],2)
 cv2.imwrite(str(f/'probes.png'),img)
 t=f/'tuning'
 if not (t/'stats.json').exists():continue
 for name,stats in json.loads((t/'stats.json').read_bytes()).items():times[name].append(stats['ms'])
 for file in [f/'native.png',*sorted(t.glob('*.png'))]:
    a=cv2.imread(str(file),0)
    for cls,group in r.items():
        for x,y in group:
            pix=a[y-2:y+3,x-2:x+3]
            v=int(np.bincount(pix.flatten()).argmax())
            rows.append(dict(sample=i,method=file.stem,x=x,y=y,feature=cls,label=v,hit=int(v in accepted[cls])))
if not rows:exit()
with (root/'point-results.csv').open('w',newline='') as fp:
 wr=csv.DictWriter(fp,fieldnames=rows[0].keys());wr.writeheader();wr.writerows(rows)
for name in sorted(set(r['method'] for r in rows)):
 a=[r for r in rows if r['method']==name]
 def score(g):return str(sum(r['hit'] for r in g))+'/'+str(len(g))
 print(name,score(a),*(score([r for r in a if r['feature']==cls]) for cls in accepted),round(np.median(times[name])) if times[name] else '-',' '.join(str(sum(r['hit'] for r in a if r['sample']==i)) for i in range(1,11)))