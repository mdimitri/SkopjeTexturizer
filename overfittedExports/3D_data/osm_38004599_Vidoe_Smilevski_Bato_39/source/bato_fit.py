from render_import import *
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from concurrent.futures import ThreadPoolExecutor
out=here/'bato_review'
out.mkdir(exist_ok=True)
views=json.loads((repo/'work/connected/trial/views1.json').read_bytes())
# Crop origin, elevation, outer and inner fin tips left to right, then visible slab/grade points
marks={
39:{
1209:(580,0,[(138,136),(193,145),(246,152),(295,159)],[(1,5,205,269)]),
1211:(340,0,[(215,155),(261,185),(298,199),(334,232)],[]),
371:(350,2,[(228,245),(261,246),(294,246),(327,247)],[(0,6,226,344)]),
385:(740,2,[(88,302),(127,294),(165,285),(211,272)],[])},
43:{
393:(390,0,[(153,191),(215,193),(276,193),(335,194)],[(1,10,212,522),(2,10,274,521),(2,0,275,570)]),
396:(440,1,[(160,110),(239,123),(271,126),(342,139)],[(0,9,119,492),(3,9,445,496),(1,0,273,578),(2,0,318,578)]),
1216:(510,1,[(83,154),(154,128),(185,116),(270,86)],[(0,9,56,504),(3,9,375,492),(1,0,170,579),(2,0,215,580)]),
384:(0,2,[(238,118),(296,172),(340,213),(374,247)],[]) }}
def fit(address):
 osm='osm_'+str(38004599+(address-39)//2)
 base=json.loads((repo/f'work/volumes/round3/trial/new/{osm}.json').read_bytes())
 if address==41:return base,read('registration02.json')
 n={39:12,43:10}[address]
 obs=marks[address]
 prior=np.array([8.65,12.7,15.1,9.55,7,1.56,3.35+2.87*n,3.35,0])
 def solve(values,save=False):
    w,d,a,b,s,t,h,g,rot=values[:9]
    pitch=(h-g)/n
    result=list((values[:9]-prior)/[.34,.45,.5,.4,.32,.13,.85,.2,.04])
    cameras={}
    for j,(idx,(off,face,tips,extra)) in enumerate(obs.items()):
        c=dict(next(r['camera'] for r in views if r['osm']==osm and r['idx']==idx))
        dc=values[9+j*5:14+j*5]
        for k,v in zip(['yaw','pitch','fov','x','z'],dc):c[k]+=v
        result.extend(dc/[1.35,1.55,1.8,1,1])
        edge,inner,z,top=(s,1.12,a+.28,h-pitch) if face==1 else (w,2.86,d,h)
        def pt(i,y):
            u=[edge,inner,-inner,-edge][i]
            return [( -u,y,z),(z,y,u),(u,y,-z)][face]
        points=[pt(i,top+.55) for i in range(4)]+[pt(i,top-step*pitch if step else 0) for i,step,x,y in extra]
        local=Rotation.from_euler('y',base['angle']+rot).apply(points)+[base['center'][0]-c['x'],-c['y'],c['z']-base['center'][1]]
        q=Rotation.from_euler('YXZ',[-c['yaw'],c['pitch'],c['roll']],degrees=True).inv().apply(local)
        uv=[640-off,360]+q[:,:2]*[1,-1]*640/(-q[:,2:]*np.tan(np.radians(c['fov']/2)))
        diff=uv-np.array(tips+[(x,y) for i,step,x,y in extra])
        result.extend(diff.flatten()/3)
        cameras[str(idx)]=dict(camera=c,residual=diff.tolist())
    return dict(params=values[:9].tolist(),cameras=cameras) if save else result
 start=np.r_[prior,np.zeros(5*len(obs))]
 span=np.r_[[.8,1,1,.75,.7,.25,1.55,.45,.1],np.tile([4,4,5,2,2],len(obs))]
 sol=least_squares(solve,start,bounds=(start-span,start+span),loss='soft_l1',max_nfev=50)
 reg=solve(sol.x,True)
 base['angle']+=reg['params'][-1]
 return base,reg
if __name__=='__main__':
 with ThreadPoolExecutor(2) as pool:
    for address,(base,reg) in zip([39,41,43],pool.map(fit,[39,41,43])):
        (out/f'{address}-pose.json').write_text(json.dumps(dict(angle=base['angle'],center=base['center'],osm=base['osm'],reg=reg),indent=2))
        print(address,np.round(reg['params'],2))
        if address!=41:
            for i,c in reg['cameras'].items():print(i,np.round(np.linalg.norm(c['residual'],axis=1),1))
