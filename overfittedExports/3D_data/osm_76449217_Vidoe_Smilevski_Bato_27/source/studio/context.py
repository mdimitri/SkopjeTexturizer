from group import *
from scipy.optimize import least_squares
# OSM-aligned section bounds left, right, forward, rear, cladding. Last four coordinates trace the roof in local tile crops.
sections={
23:[(-11.5,11.5,9.3,-9.3,'blue',266,463,284,126)],
25:[(-47.7,-30,10.5,-10.9,'grey',5,144,287,156),(-28,-11,10.5,-10.9,'silver',147,323,286,159),(-9,7.3,10.5,-10.9,'grey',326,414,283,162),(8,23,.3,-10.9,'silver',421,537,237,112),(24.5,40.4,.3,-10.9,'grey',539,687,237,115)],
27:[(-25.9,-9.9,10.6,-10.6,'silver',201,339,251,119),(-8,8,10.6,-10.6,'grey',342,482,253,119),(9.9,25.9,9.0,-11.7,'sand',483,620,228,92)],
29:[(-21.7,-1.2,4.6,-11.7,'sand',219,362,278,141),(.1,18.4,12.8,-5.7,'silver',365,503,307,171)],
31:[(-16.6,-3.9,4.5,-11.5,'silver',278,357,253,127),(-2.8,20.2,12.4,-5.3,'grey',359,577,262,134)],
33:[(-28.7,-13.6,11.6,-4.3,'grey',172,258,293,176),(-12,4.7,11.6,-4.3,'silver',259,444,289,172),(5.4,21.3,2.8,-10.1,'grey',450,603,255,140)]}
def context(n):
 rows=sections[n]
 k=9 if n==23 else 4
 parent=read(d/('fit21.json' if n==23 else 'fit35.json'))
 p=parent['pitch'];s=parent['slope']
 runs=[[l,r,z,b,k,c,'grey'] for l,r,z,b,c,*_ in rows]
 trace=[[L,R,F,B,k,c,'grey'] for l,r,z,b,c,L,R,F,B in rows]
 service=[[(L+R)/2,(F+B)/2,min(58,(R-L)*.48),min(36,(F-B)*.31)] for L,R,F,B,*_ in trace]
 if n==23:service=[[362,208,92,34]]
 views={}
 if n==23:
    for i,marks in [(437,[[70,106],[218,205]]),(1239,[[33,3],[205,132]])]:
        c=camera(n,i)
        def fun(q,save=False):
            cc=dict(c)
            for key,v in zip(['yaw','pitch','fov'],q):cc[key]+=v
            delta=project(n,cc,[[-11.5,k*p+.32,8.64],[11.5,k*p+.32,8.64]])*.7-marks
            return dict(camera=cc,delta=delta.tolist()) if save else np.r_[delta.ravel()/8,q/1.7]
        views[i]=fun(least_squares(fun,[0,0,0],loss='soft_l1',bounds=(-4,4)).x,True)
 data=dict(runs=runs,pitch=p,slope=s if n==23 else .42,dh=0,views=views,trace=trace,service=service,estimatedFaces='all, contextual',parent=21 if n==23 else 35)
 (d/f'fit{n}.json').write_text(json.dumps(data,indent=2))
if __name__=='__main__':
 for n in inner:context(n)
