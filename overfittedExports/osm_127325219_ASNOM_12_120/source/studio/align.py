from group import *
from scipy.optimize import least_squares
# Correspondences in 330x186 preview coordinates. Height fractions in model local frame.
marks={4:[(-15,1,11,101,28),(15,1,11,212,27),(0,.03,6,157,150)],38:[(-11,.93,12,126,37),(11,.93,12,205,32),(0,.08,10,160,113)],
40:[(-12,1,12,119,10),(12,.97,12,168,31),(0,.03,9,142,134)],
42:[(-12,.97,11,90,6),(12,.97,11,190,20),(0,.02,10,143,128)],
18:[(-7,1,12,135,0),(5,1,12,159,0),(21,1,12,208,2),(24,.2,12,220,90)],
34:[(2,1,9,151,35),(18,1,9,218,37),(12,.15,9,186,120)],
55:[(-10,1,11,143,60),(10,1,11,211,47),(0,.06,7,181,119)],
3:[(-27,1,8,90,52),(-3,1,8,173,49),(-9,.08,8,147,122)],
102:[(-10,1,8,93,53),(10,1,8,182,61),(0,.04,8,134,126)],
103:[(-11,1,8,104,57),(11,.94,8,191,91),(0,.06,8,148,117)],
104:[(-9,1,8,105,73),(9,1,8,283,62),(0,.07,8,184,121)],
115:[(-13,1,20,218,73),(0,.43,21,283,93),(0,0,21,279,122)]}
for n,refs in marks.items():
 path=d/f'fit{n}.json';a=read(path)
 i=next(iter(a['views']));rec=a['views'][i];cam=next(v['camera'] for v in rank[n] if v['i']==int(i))
 def fit(q,save=False):
    c=dict(cam)
    for k,t in zip(['x','z','yaw','pitch','fov'],q):c[k]+=t
    pts=[[x,y*max(r[-1] for r in a['runs']),z] for x,y,z,u,v in refs]
    delta=project(n,c,pts)*330/1280-np.array(refs)[:,3:]
    if save:
        rec.update(camera=c,marks=refs,delta=delta.tolist());path.write_text(json.dumps(a,indent=2));return
    return np.r_[delta.ravel()/4,q/[3,3,4,4,6]]
 lim=np.array([9,9,12,9,13])
 fit(least_squares(fit,np.zeros(5),bounds=(-lim,lim),loss='soft_l1').x,True)
