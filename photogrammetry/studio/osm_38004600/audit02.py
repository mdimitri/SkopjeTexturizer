from register02 import *
def fins(f):
    boxes=read(f+'/model.json')['boxes']
    out={}
    for face,labels in [(2,'R BAL'.replace(' ','')),(1,'VQPU')]:
        rows=sorted([b for b in boxes if b[8]==face and b[7]=='pier' and b[4]>40],key=lambda b:b[0 if face==2 else 2])
        if face==2: rows=[rows[k] for k in (0,2,3,5)]
        assert len(rows)==4
        for key,(x,y,z,w,h,d,*_) in zip(labels,rows):
            out[key]=(x,y+h/2,z-d/2) if face==2 else (x+w/2,y+h/2,z)
    return out
reg=read('registration02.json')
data={}
for mode in ['01-original','01-adjusted','02-adjusted']:
    mesh=fins(mode[:2])
    errors={}
    for i,(off,a) in marks.items():
        c=camera(i) if mode.endswith('original') else reg['cameras'][str(i)]['camera']
        keys=[k for k in a if k in mesh]
        delta=project(np.array([mesh[k] for k in keys]),c)-off-np.array([a[k] for k in keys])
        errors[i]=dict(zip(keys,np.linalg.norm(delta,axis=1).tolist()))
    values=[v for e in errors.values() for v in e.values()]
    data[mode]=dict(median_px=float(np.median(values)),n=len(values),errors_px=errors)
    print(mode,len(values),np.median(values))
(root/'02/landmark_errors.json').write_text(json.dumps(data,indent=2))
