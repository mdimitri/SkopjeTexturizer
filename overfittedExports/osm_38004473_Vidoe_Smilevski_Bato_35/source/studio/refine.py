from fit import *
# Tie front steps to overhead observations while allowing a relative translation per wing
def refine(n):
 old=read(d.parent/'bato_blocks'/f'fit{n}.json')
 p=old['pitch'];s=old['slope']
 rows=old['runs']
 clicks=obs[n].copy()
 if n==11:
    rows[1][4]=6
    clicks[316]=[(1,.78,0,667,43),(1,.76,4.78,722,261),(1,.76,2.77,697,144),(1,.76,3.8,714,201)]
    clicks[326]=[(0,0,0,675,148),(0,0,1.77,693,205),(0,.41,0,776,135)]
 if n==21:
    clicks[437]=[(0,0,0,296,52),(0,.5,0,440,76),(0,.15,1.77,319,93),(0,.38,8,388,327)]
 def score(x,save=False):
    nr=len(rows);q=3*nr
    costs=list(x[:q]/np.tile([1.3,1.25,.78],nr))
    adj=[[l+x[3*i],r+x[3*i],f+x[3*i+1],b+x[3*i+1],k,c,t] for i,(l,r,f,b,k,c,t) in enumerate(rows)]
    views={}
    for i,(idx,click) in enumerate(clicks.items()):
        c=camera(n,idx)
        dc=x[q+3*i:q+3*i+3]
        for key,val in zip(('yaw','pitch','fov'),dc):c[key]+=val
        costs.extend(dc/[1.5,1.5,2])
        pts=[];target=[]
        for a,u,h,X,Y in click:
            l,r,z,b,k,*_=adj[a]
            pts.append([l+(r-l)*u,(k-h)*p+old['dh']+.32+x[3*a+2],z-s*(1-min(1,h/1.77))])
            target.append([X,Y])
        diff=project(n,c,pts)*(1 if idx in [310,330,476,539,438,339,293] else .7)-target
        costs.extend((diff/4).ravel())
        views[idx]=dict(camera=c,delta=diff.tolist())
    for i in range(1,nr):
        gap=adj[i][0]-adj[i-1][1]
        costs.append(min(gap-1,0)*5)
    if n==17:costs.append((adj[0][2]-adj[1][2]-3.2)/1.1)
    if save:
        old.update(runs=adj,views=views,adjust=x.tolist(),marks=clicks,dh_by_run=[x[3*i+2] for i in range(nr)])
        return old
    return costs
 lim=np.r_[np.tile([2.4,2.5,1.15],len(rows)),np.tile([4,4,5],len(clicks))]
 res=least_squares(score,np.zeros_like(lim),bounds=(-lim,lim),loss='soft_l1')
 reg=score(res.x,True)
 print(n,np.round(reg['adjust'][:len(rows)*3],2),[np.round(np.linalg.norm(v['delta'],axis=1),1).tolist() for v in reg['views'].values()])
 (d/f'fit{n}.json').write_text(json.dumps(reg,indent=2))
if __name__=='__main__':
 for n in (11,17,21):refine(n)
