"""Inspect the adjoining 113A sections together at their original OSM poses."""
import math
from PIL import Image, ImageDraw, ImageFont


def assembly(model,stage,rc,data,base,camera,render_slot,paste):
    bearing=model.PLANS[113][4]
    t=math.radians(bearing)
    origin=[41.9838,21.47027]
    rows=[]
    records=[]
    poses={}
    labels=[]
    for num,(key,w,d,n,deg) in model.PLANS.items():
        if abs(deg-bearing)>1e-5:raise ValueError("Assembly requires a shared local bearing")
        record=data[key]
        a,b=record['center']
        e=(b-origin[1])*82727
        north=(a-origin[0])*111319
        dx=math.cos(t)*e-math.sin(t)*north
        dz=-math.sin(t)*e-math.cos(t)*north
        for row in model.build(num,stage=stage):
            row=list(row)
            if row[7]=='roofMesh':
                surf=row[11].copy()
                surf['xyz']=[v+(dx,0,dz)[j%3] for j,v in enumerate(surf['xyz'])]
                row[11]=surf
            else:
                row[0]+=dx
                row[2]+=dz
            rows.append(row)
        for i in model.VIEWS[num]:
            view=list(record['views'][i])
            pose=list(model.camera(num,view) if hasattr(model,'camera') else camera(record,deg,view))
            pose[0]+=dx
            pose[2]+=dz
            poses[id(view)]=pose
            records.append(view)
            labels.append(('113A' if num==113 else 'osm_'+str(num))+f'   /   camera {i}')
    rows.sort(key=lambda r:r[7]=='roofMesh')
    root=base/'family14'/'assembly'
    root.mkdir(exist_ok=True,parents=True)
    rc.root=root
    rc.r=dict(center=origin,views=records)
    extra=[[2,10,64,None,9,38],[0,105,.01,None,17,28],[26,68,49,None,12,43],
           [-38,33,-57,None,9,44],[0,8,-63,None,9,39]]
    with render_slot():
        rc.review([stage],generator=lambda stage:rows,project=lambda v:poses[id(v)],extra=extra,
                  finish=lambda _:None,capture_canvas=True)
    def frame(i):return root/f'{stage}_{i}.jpg'
    font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',18)
    canvas=Image.new('RGB',(1408,6*380),'#152337')
    def panel(j,label,items):
        ImageDraw.Draw(canvas).text((12,j*380+4),f'113A complex    /    {stage:02}    /    '+label,font=font,fill='white')
        for k,it in enumerate(items):paste(canvas,it,704*k,380*j+27,704,352)
    for j in range(4):
        idx=3*j
        panel(j,labels[idx],[records[idx][0],frame(idx)])
    count=len(records)
    tile=Image.open(root/'satellite.jpg').rotate(bearing,resample=Image.Resampling.BICUBIC)
    panel(4,'Roof comparison',[tile.crop((62,155,448,355)),frame(count+1)])
    panel(5,'Oblique and rear',[frame(count+2),frame(count+3)])
    path=base/f'family14_assembly_{stage}.jpg'
    canvas.save(path,quality=95)
    print(path,flush=True)
