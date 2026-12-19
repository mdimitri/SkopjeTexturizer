from group import *
res=[n for n in order if n<100]
groups=[res[i:i+7] for i in range(0,28,7)]+[list(range(101,109)),list(range(109,117))]
for j,ns in enumerate(groups):
 ims=[]
 for n in ns:
    a=read(d/f'fit{n}.json')
    name=obj[n]['title']
    if not (d/f'roof{n}.jpg').exists():break
    panels=[]
    if a['views'] and max(v['pixels'] for v in a['views'].values())>6500:
        im=cv2.imread(str(d/f'{n}.jpg'))[31:481];panels=[im[:,:802],im[:,802:]]
    else:panels=[cv2.imread(str(d/f'{p}{n}.jpg')) for p in ['step2_','reverse']]
    panels+=[cv2.imread(str(d/f'{p}{n}.jpg')) for p in ['sat','roof']]
    line=np.hstack([cv2.resize(pic,(472,266),interpolation=cv2.INTER_AREA) for pic in panels])
    line=cv2.copyMakeBorder(line,40,2,0,0,cv2.BORDER_CONSTANT,value=(48,39,23))
    for k,label in enumerate((['Street view','Model'] if a['views'] and max(v['pixels'] for v in a['views'].values())>6500 else ['Inferred','Reverse'])+['Satellite','Model roof']):
        cv2.putText(line,(name+'   /   ' if k==0 else '')+label,(472*k+10,27),0,.68,(242,243,235),1,cv2.LINE_AA)
    ims.append(line)
 if len(ims)==len(ns):
    im=np.vstack(ims)
    cv2.imwrite(str(d/f'board{j}.jpg'),im,[1,95])
    cv2.imwrite(str(d/f'b{j}.jpg'),cv2.resize(im,None,fx=.48,fy=.48))
