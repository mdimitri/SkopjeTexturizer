import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
targets={
38:[(0,29,14.84,258,23),(0,2.7,16,268,187),(-10,26,13,187,49),(10,26,13,321,57)],
40:[(-10,47,12.6,185,13),(10,47,12.6,262,70),(-2.2,47.5,13.7,216,10),(0,1.5,11,220,218),(-10,1.5,12,145,214)],
42:[(-10,35,11.7,159,9),(10,35,11.7,287,8),(0,1.5,9,217,164),(-10,1.5,11.7,134,168),(10,1.5,11.7,302,163)]}
def adjust(m):
 s=m['studio'];v=next(iter(s['fit']['views'].values()));c=v['camera']
 a=np.array(targets[s['address']]);ctr=m['center']
 q=Rotation.from_euler('y',m['angle']).apply(a[:,:3])
 def fit(x):
    u,w,y,p,l=x
    pos=q+[ctr[0]-c['x']-u,-c['y'],c['z']+w-ctr[1]]
    cam=Rotation.from_euler('YXZ',[-c['yaw']-y,c['pitch']+p,c['roll']],degrees=True).inv().apply(pos)
    pix=[240,135]+cam[:,:2]*[1,-1]*240/(-cam[:,2:]*np.tan(np.radians((c['fov']+l)/2)))
    return np.r_[(pix-a[:,3:]).ravel()/4,x/[3,3,7,5,8]]
 lim=np.array([5,5,16,10,14])
 delta=least_squares(fit,np.zeros(5),bounds=(-lim,lim),loss='soft_l1').x
 v.update(marks=a.tolist(),previewWidth=480,delta=(fit(delta)[:-5]*4).reshape(-1,2).tolist())
 for k,value in zip(['x','z','yaw','pitch','fov'],delta):c[k]+=value
