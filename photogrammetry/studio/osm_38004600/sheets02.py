from render_import import *
from register02 import camera,marks,project,points,prior,read,views
p=here/'02'
reg=read('registration02.json')
def stack(ids,name,width):
 panels=[]
 for i in ids:
  im=cv2.imread(str(p/(str(i)+'-crop.jpg')))
  panels.append(cv2.resize(im,(width,round(im.shape[0]*width/im.shape[1])),interpolation=cv2.INTER_AREA))
 cv2.imwrite(str(p/(name+'.jpg')),np.vstack(panels),[1,95])
stack([382,386,390],'front',1200)
stack([1213,385],'corners',1130)
stack([398,384,392],'side',1050)
stack([388,1216,396],'side2',960)
stack([371,402,1210],'partial',960)
pics=[]
for i in [0,1,2,3]:
 im=cv2.imread(str(p/f'orbit{i}.jpg'))
 im=cv2.copyMakeBorder(im,35,0,1,1,cv2.BORDER_CONSTANT,value=(47,34,26))
 cv2.putText(im,['Front and brick stair elevation','Rear and far end / inferred','Rear and brick stair elevation / partly inferred','Roof and setbacks / inferred'][i],(14,24),0,.61,(255,250,242),1,cv2.LINE_AA)
 pics.append(im)
cv2.imwrite(str(p/'orbit.jpg'),np.vstack([np.hstack(pics[:2]),np.hstack(pics[2:])]),[1,96])
