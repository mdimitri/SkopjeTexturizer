from group import *
from scipy.optimize import least_squares
# Address: roof tile x edges, front/back traces, storeys and facade family.
blocks={75:([102,312,535,761,978],[289,276,303,310],[135,116,146,141],[9,10,11,9],'slab')}
# Points are the top left/right dormer tips or other marked facade references.
marks={75:{
606:[(0,.1,319,288),(0,.91,491,279),(1,.11,548,255),(1,.91,730,245),(2,.13,798,185),(2,.89,1025,171)],
608:[(2,.12,162,119),(2,.89,442,168),(3,.13,506,229),(3,.91,724,256)],
1286:[(0,.91,316,318),(1,.11,362,288),(1,.91,499,257),(2,.12,526,193),(2,.89,741,132),(3,.13,837,164),(3,.91,1224,59)],
1287:[(0,.11,138,369),(0,.91,211,356),(1,.11,239,337),(1,.91,319,318),(2,.12,335,274),(2,.89,458,244),(3,.13,501,274),(3,.91,685,231)]}}
def fit(n,pitch=None):
 X,F,B,K,kind=blocks[n];center,angle,ring=layout(n)
 L=ring[:,0].ptp() if hasattr(ring[:,0],'ptp') else np.ptp(ring[:,0])
 X=(np.array(X)-np.mean([X[0],X[-1]]))/8
 F=(np.array(F)-(np.mean(F)+np.mean(B))*.5)/8
 B=F-(np.array(blocks[n][1])-np.array(B))/8
 views=marks[n];count=len(K)
 def evaluate(q,save=False):
    dx,dz,p,scale=q[:4]
    errors=list((q[:4]-[0,0,pitch or 2.98,1])/[1.5,1.35,.055 if pitch else .1,.035])
    errors.append((np.ptp(X)*scale-L)/3)
    runs=[]
    for j,k in enumerate(K):
        z,h=q[4+j*2:6+j*2]
        errors.extend([z/1.05,h/.72])
        runs.append([X[j]*scale+dx,X[j+1]*scale+dx,F[j]+dz+z,B[j]+dz+z,k,p*k+.5+h])
    saved={}
    for j,(i,refs) in enumerate(views.items()):
        c=camera(n,i)
        if n==89: c["yaw"]+={638:5,639:-12}[i] # manual alignment of end-wall slit in oblique panoramas
        t=4+count*2+j*3
        adj=q[t:t+3]
        errors.extend(adj/[1.3,1.3,1.6])
        for key,v in zip(['yaw','pitch','fov'],adj):c[key]+=v
        xyz=[];targets=[]
        for a,u,x,y,*extra in refs:
            l,r,f,b,k,H=runs[a]
            down,inset=extra or [0,.45]
            xyz.append([l+(r-l)*u,H-down*p,f-inset]);targets.append([x,y])
        delta=project(n,c,xyz)-targets
        errors.extend(delta.ravel()/5)
        saved[i]=dict(camera=c,marks=refs,delta=delta.tolist())
    if save:return dict(runs=runs,pitch=p,params=q.tolist(),views=saved,family=kind,tiles=blocks[n])
    return errors
 start=np.r_[0,0,pitch or 2.98,1,np.zeros(count*2+len(views)*3)]
 span=np.r_[3,3,.18,.08,np.tile([2.4,1.5],count),np.tile([4,4,5],len(views))]
 r=least_squares(evaluate,start,bounds=(start-span,start+span),loss='soft_l1',max_nfev=44)
 data=evaluate(r.x,True)
 print(n,np.round(data['runs'],1),[np.round(np.linalg.norm(v['delta'],axis=1),1).tolist() for v in data['views'].values()])
 (d/f'fit{n}.json').write_text(json.dumps(data,indent=2))
 return data
if __name__=='__main__':fit(75)
