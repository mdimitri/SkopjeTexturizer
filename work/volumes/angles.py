from pathlib import Path
import csv,json,cv2,math,numpy as np,collections
from concurrent.futures import ThreadPoolExecutor
src=Path("work/connected/trial")
target=Path("photogrammetry/facade_review_194")
read=lambda p: json.loads(p.read_bytes())
order=read(Path("work/volumes/final/order.json"))
frames={}
seen=collections.defaultdict(dict)
for j,ds in enumerate(["skopje_region_20261218_120750_345353","skopje_region_20261218_152913_324959"]):
    p=Path("captures")/ds
    for r in csv.DictReader(open(p/"manifest.csv",encoding='utf-8-sig')):
        n=j*100000+int(r['idx'])
        frames[n]=p/r["file"]
        seen[r["osm_building_id"]][n]=0
    for v in read(src/("views%d.json"%(j+1))):
        hits=seen[v["osm"]]
        hits[v["idx"]]=max(hits.get(v['idx'],0),v["pixels"])
cv2.setNumThreads(1)
def render(n):
    k=order[n-1]
    samples=sorted(seen[k].items(),key=lambda item:-item[1])
    if not samples:
        import time
        while not (Path("work/volumes/final/inspect")/("%03d.json"%n)).exists():time.sleep(2)
        samples=[(read(Path("work/volumes/final/inspect")/("%03d.json"%n))['views'][0]['idx'],0)]
    cols=min(7,len(samples))
    rows=math.ceil(len(samples)/cols)
    sheet=np.full((rows*105,cols*160,3),(37,27,19),np.uint8)
    for i,(idx,count) in enumerate(samples):
        tile=cv2.imread(str(frames[idx]),cv2.IMREAD_REDUCED_COLOR_8)
        if tile is None:raise ValueError(idx)
        a,b=divmod(i,cols)
        x,y=b*160,a*105
        sheet[y+15:y+105,x:x+160]=cv2.resize(tile,(160,90))
        cv2.putText(sheet,"AB"[idx//100000]+str(idx%100000)+" "+str(count),(x+3,y+12),0,.38,(242,238,230),1,cv2.LINE_AA)
    cv2.imwrite(str(target/("%03d-angles.jpg"%n)),sheet,[1,90])
    return len(samples)
with ThreadPoolExecutor(5) as pool:
    for n,count in enumerate(pool.map(render,range(1,len(order)+1)),1):print(n,count,flush=True)
