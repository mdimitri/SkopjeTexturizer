from pathlib import Path
import cv2,numpy as np,json,csv
root=Path('work/volumes/bench')
points=json.loads((root/'points.json').read_bytes())
meta=json.loads((root/'sample.json').read_bytes())['images']
scores=[]
for i,(r,m) in enumerate(zip(points,meta),1):
    f=root/('%02d'%i)
    d=cv2.imread(str(root.parent/'parts'/(m['scene']+'-'+str(m['label'])+'.png')))
    l,t,w,h=m['rect']
    labels,prob,bal=cv2.split(d[t:t+h,l:l+w])
    for name,group in r.items():
        for x,y in group:
            s=np.s_[y-2:y+3,x-2:x+3]
            label=int(np.bincount(labels[s].flatten()).argmax())
            scores.append([i,name,x,y,label,float(np.mean(prob[s])/255),float(np.mean(bal[s])/255)])
with (root/'balconies.csv').open('w',newline='') as stream:
    wr=csv.writer(stream);wr.writerow(['sample','class','x','y','label','primary_score','balcony_score']);wr.writerows(scores)
for threshold in [1.,.4,.3,.2,.15,.1,.05,.025]:
    hits=[r for r in scores if r[-1]>=threshold or r[4]==7]
    print(threshold,len([r for r in hits if r[1]=='balcony']),'false positives',len([r for r in hits if r[1]!='balcony']),[r[:2] for r in hits if r[1]!='balcony'][:6])
from collections import Counter
print(Counter(r[4] for r in scores if r[1]=='balcony'))
