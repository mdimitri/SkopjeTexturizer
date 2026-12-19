from pathlib import Path
import numpy as np,json
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
root=Path(__file__).parent
read=lambda f:json.loads((root/f).read_bytes())
m=read("baseline.json")
views=read("views.json")
# Hand-marked visible fin tips, corner eaves and slab endpoints in the original frames.
marks={
382:([397,30],dict(L=(175,109),R=(316,126),A=(236,108),B=(260,110),C=(116,141),D=(361,168),J=(374,495),G=(376,537),K=(320,218))),
386:([397,30],dict(L=(175,87),R=(304,138),A=(239,105),B=(259,112),C=(104,102),D=(334,190),K=(307,251))),
390:([397,30],dict(L=(195,153),R=(319,78),A=(235,118),B=(255,105),D=(394,86),J=(375,493),G=(383,545),K=(330,190))),
1213:([397,30],dict(L=(187,70),C=(114,57),A=(224,108),R=(284,165))),
385:([284,0],dict(L=(182,195),R=(278,140),B=(241,162),D=(338,152))),
398:([780,0],dict(U=(141,130),V=(306,60),E=(113,159),F=(330,70),P=(202,104),Q=(229,92))),
384:([396,0],dict(U=(208,220),V=(303,218),E=(193,235),F=(319,231),P=(246,219),Q=(262,219))),
388:([365,0],dict(U=(243,218),V=(329,236),E=(214,225),P=(280,226),Q=(294,229))),
392:([422,0],dict(U=(184,236),V=(269,213),F=(300,219),P=(217,227),Q=(231,222))),
1216:([780,0],dict(U=(222,202),V=(365,169),E=(169,229),P=(277,189),Q=(302,184)))}
camera=lambda i:views[str(i)]['walls'][0]['camera']
prior=np.array([9.,12.,15.4,9.45,6.35,1.52,45.84,3.54,12.25])
def points(p):
 w,d,a,b,s,t,h,g,z=p
 return dict(L=(w,h+.55,-d),R=(-w,h+.55,-d),A=(t,h+.94,-d-.32),B=(-t,h+.94,-d-.32),
 C=(a+.28,h-1.45,-b),D=(-a-.28,h-1.45,-b),J=(-w,g,-d),G=(-w,0,-d),K=(-w,h-5.6*(h-g)/15,-d),
 U=(a+.28,h+.55,s),V=(a+.28,h+.55,-s),P=(a+.28,h+.55,1.12),Q=(a+.28,h+.55,-1.12),
 E=(a+.28,h-1.45,b),F=(a+.28,h-1.45,-b))
def project(pts,c):
 local=Rotation.from_euler('y',m['angle']).apply(pts)+[m['center'][0]-c['x'],-c['y'],c['z']-m['center'][1]]
 q=Rotation.from_euler('YXZ',[-c['yaw'],c['pitch'],c['roll']],degrees=True).inv().apply(local)
 return [640,360]+q[:,:2]*[1,-1]*640/(-q[:,2:]*np.tan(np.radians(c['fov']/2)))
def solve():
 def errors(x,save=False):
  p=x[:9]
  residual=list((p-prior)/[.42,.65,.65,.48,.48,.18,.72,.24,.3])
  cameras={}
  for n,(i,(offset,mark)) in enumerate(marks.items()):
   c=dict(camera(i))
   delta=x[9+n*5:14+n*5]
   for key,val in zip(('yaw','pitch','fov','x','z'),delta):c[key]+=val
   residual.extend(delta/[1,1.4,1.3,.7,.7])
   u=np.array([points(p)[k] for k in mark])
   target=np.array(list(mark.values()))+offset
   diff=project(u,c)-target
   residual.extend(diff.flatten()/3.)
   if save:
    print(i, np.round(delta,2),np.round(np.linalg.norm(diff,axis=1),1))
    cameras[i]=dict(camera=c,marks=mark,offset=offset,residual=diff.tolist())
  if save:return dict(params=p.tolist(),cameras=cameras)
  return residual
 fit=least_squares(errors,np.r_[prior,np.zeros(5*len(marks))],loss='soft_l1',max_nfev=30,bounds=(np.r_[prior-[.6,.8,.9,.9,.65,.25,1.25,.25,.5],np.tile([-3,-3,-3,-1.7,-1.7],len(marks))],np.r_[prior+[.6,.8,.9,.9,.65,.25,1.25,.55,.5],np.tile([3,3,3,1.7,1.7],len(marks))]))
 print(fit.x[:9])
 return errors(fit.x,True)
if __name__=="__main__":
 (root/'registration02.json').write_text(json.dumps(solve(),indent=2))
