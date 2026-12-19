from group import *
from scipy.optimize import least_squares
# Hand traced roof runs in the rotated tile crops. x0,x1,front,back,storeys,cladding, roof fill
# Z increases towards the photographed long elevation. Each block gets one tile translation.
traces={
11:[(222,390,252,95,6,'grey','rose'),(392,555,312,158,7,'silver','light'),(558,730,311,154,7,'grey','rose')],
13:[(132,289,293,131,6,'silver','tan'),(294,451,292,130,6,'silver','tan'),(455,634,218,67,6,'grey','light')],
15:[(164,350,278,123,9,'grey','rose'),(355,551,281,123,9,'grey','rose')],
17:[(197,272,264,128,9,'silver','tan'),(273,363,264,128,9,'silver','tan'),(365,554,251,105,8,'grey','grey')],
19:[(80,244,270,124,8,'grey','light'),(245,396,276,127,9,'grey','rose'),(398,547,277,125,9,'grey','rose'),(549,698,279,128,9,'grey','grey')],
21:[(292,482,319,165,9,'blue','rose')],
35:[(135,292,235,84,6,'grey','tan'),(294,461,232,82,6,'silver','light'),(477,645,294,141,6,'grey','light')],
37:[(130,271,278,115,6,'grey','tan'),(272,422,278,113,6,'silver','tan'),(424,578,280,112,6,'grey','grey'),(580,710,277,114,5,'sand','tan')]}
# 17 and 35 have deep street-side steps which are hard to see under tree shadow
traces[17]=[(197,362,269,126,9,'silver','tan'),(364,554,251,104,9,'grey','grey')]
offset={11:(436,196),13:(437,188),15:(360,204),17:(370,191),19:(390,201),21:(387,242),35:(406,198),37:(413,199)}
def plan(n):
 x,z=offset[n]
 rows=[[(l-x)/8,(r-x)/8,(f-z)/8,(b-z)/8,k,c,t] for l,r,f,b,k,c,t in traces[n]]
 if n==17:rows[0][2:4]=[12.6,-6.5];rows[1][2:4]=[6.1,-12.4]
 if n==35:rows[2][0]=8.8;rows[2][1]-=1.2
 for j,gap in enumerate({11:[0,3.8],13:[4.0,0],15:[3.8],17:[3.9],19:[1.6,0,3.7],21:[],35:[2.8,3.5],37:[2.3,3.7,1.8]}[n]):
    if gap:
        mid=(rows[j][1]+rows[j+1][0])/2
        rows[j][1]=mid-gap/2;rows[j+1][0]=mid+gap/2
 if n==37:rows[2][2]=11.5;rows[3][2]=10.
 if n==15:rows[1][2]-=1.2
 return rows
# Annotated tips in street captures. Run index, horizontal fraction, courses below top, pixel.
obs={
11:{310:[(2,1,0,592,163),(2,1,1.77,571,243)],316:[(1,.78,0,667,43),(1,.81,5.35,722,261)]},
13:{330:[(0,1,0,408,85),(0,1,1.77,385,183),(1,0,0,494,108)],471:[(0,0,0,463,111),(0,1,0,713,22),(0,0,1.77,455,171),(0,1,1.77,738,98)]},
15:{476:[(0,1,0,427,125),(0,1,1.77,398,177),(1,0,0,475,154),(1,1,0,774,145),(1,.33,1.77,567,206)],1244:[(0,1,0,474,97),(1,0,0,515,105),(1,1,0,809,7),(1,0,1.77,518,147)]},
17:{453:[(0,1,0,320,45),(0,1,1.77,310,83),(1,0,0,359,88),(1,1,0,511,156),(1,0,1.77,353,132)],445:[(0,0,0,153,72),(0,1,0,329,84),(1,0,0,364,107),(1,1,0,556,119)]},
19:{532:[(1,0,0,288,87),(1,0,1.77,273,120),(2,1,0,600,123),(2,1,1.77,617,152),(3,0,0,630,126),(3,1,0,762,139)],539:[(2,1,0,546,106),(2,1,1.77,541,150),(3,0,0,604,125),(3,0,1.77,602,173),(3,1,0,790,180)]},
21:{441:[(0,0,0,334,11),(0,.14,1.77,374,88),(0,.47,0,447,95),(0,0,8,275,323)],438:[(0,0,0,741,77),(0,.14,1.77,823,159),(0,.5,0,886,127),(0,0,8,800,465)]},
35:{339:[(2,0,0,512,153),(2,1,0,780,172),(2,0,1.77,499,236),(2,.43,1.77,624,242),(1,1,0,488,218)],1199:[(2,0,0,391,145),(2,1,0,542,184),(2,0,1.77,390,198),(2,.43,1.77,460,208),(1,1,0,354,176)]},
37:{293:[(2,0,0,280,79),(2,0,1.77,229,173),(2,1,0,611,119),(3,0,0,642,173),(3,1,0,875,195),(3,1,1.77,908,284)],298:[(2,0,0,505,92),(2,0,1.77,511,154),(2,1,0,682,109),(3,1,0,838,152),(3,1,1.77,885,210),(1,1,0,456,88)]}}
def fit(n,shared):
 rows=plan(n)
 cams={i:camera(n,i) for i in obs[n]}
 p,o=shared
 def residual(x,save=False):
    dx,dz,dh,scale=x[:4]
    err=list(x[:4]/[1.45,1.45,.82,.055])
    runs=[[l*(1+scale)+dx,r*(1+scale)+dx,f+dz,b+dz,k,c,t] for l,r,f,b,k,c,t in rows]
    views={}
    for j,(i,c) in enumerate(cams.items()):
        dc=x[4+j*3:7+j*3]
        camera2=dict(c)
        for key,v in zip(('yaw','pitch','fov'),dc):camera2[key]+=v
        err.extend(dc/[1.5,1.5,1.8])
        pts=[];target=[]
        for a,u,h,X,Y in obs[n][i]:
            l,r,z,b,k,*_=runs[a]
            pts.append([l+(r-l)*u,(k-h)*p+dh+.32,z-o*(1-min(1,h/1.77))])
            target.append([X,Y])
        diff=project(n,camera2,pts)*(1 if i in (310,330,476,539,438,339,293) else .7)-target if pts else np.empty((0,2))
        err.extend((diff/6).ravel())
        views[i]=dict(camera=camera2,delta=diff.tolist())
    if save:return dict(runs=runs,pitch=p,slope=o,dh=dh,views=views,params=x.tolist())
    return np.array(err)
 bounds=np.r_[3,3,1.5,.1,np.tile([4,4,5],len(cams))]
 f=least_squares(residual,np.zeros_like(bounds),bounds=(-bounds,bounds),loss='soft_l1',max_nfev=28)
 return f.cost,residual(f.x,True)
def solve():
 with ThreadPoolExecutor(5) as pool:
    def evaluate(x):
        return sum(a for a,b in pool.map(lambda n:fit(n,x),obs))+((x[0]-2.94)/.09)**2+((x[1]-.65)/.25)**2
    from scipy.optimize import minimize
    s=minimize(evaluate,[2.94,.65],method='L-BFGS-B',bounds=[(2.78,3.13),(.23,1.12)],options={'eps':.001,'maxiter':6,'maxls':4})
    print(s.x)
    for n,(cost,reg) in zip(obs,pool.map(lambda n:fit(n,s.x),obs)):
        (d/f'fit{n}.json').write_text(json.dumps(reg,indent=2))
        print(n,np.round(reg['params'][:4],2),[np.round(np.linalg.norm(v['delta'],axis=1),1).tolist() for v in reg['views'].values() if v['delta']])
if __name__=='__main__':solve()
