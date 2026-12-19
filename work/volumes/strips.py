import cv2,numpy as np,time
from pathlib import Path
cv2.setNumThreads(1)
folder=Path("work/volumes/final/inspect")
for i in range(1,195):
    a=Path("photogrammetry/facade_review_194")/("%03d-angles.jpg"%i)
    while not a.is_file() or not (folder/("%03d.json"%i)).exists():time.sleep(1)
    photo=cv2.imread(str(a))
    if photo is None:time.sleep(1);photo=cv2.imread(str(a))
    view=cv2.imread(str(folder/("%03d.jpg"%i)))
    h,w=photo.shape[:2]
    pics=[photo[y+15:y+105,x:x+160] for y in range(0,h,105) for x in range(0,w,160)]
    pics=[p for p in pics if p.std()>10]
    if not pics:pics=[photo[:90,:160]]
    cols=6
    r=(len(pics)+cols-1)//cols
    u=min(85,max(48,round(244/r*16/9)))
    v=round(u*9/16)
    strip=np.full((max(224,r*v),920+cols*u,3),(37,27,19),np.uint8)
    strip[:224,:920]=cv2.resize(view,(920,224),interpolation=cv2.INTER_AREA)
    for j,p in enumerate(pics):
        y,x=divmod(j,cols)
        strip[y*v:(y+1)*v,920+x*u:920+(x+1)*u]=cv2.resize(p,(u,v),interpolation=cv2.INTER_AREA)
    cv2.imwrite(str(folder/("all%03d.jpg"%i)),strip,[1,94])
    print(i,flush=True)
