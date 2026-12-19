from group import *
from backend.facade_atlas.roof_tiles import sat
def tile(n):
 c,a,r=layout(n);scale=max(23,*np.ptp(r,0)*[.64,1.04])
 win=sat.window(PROJ.to_latlon(*c),scale*1.25)
 x,z=np.meshgrid(np.linspace(-scale,scale,960),np.linspace(-scale*.5625,scale*.5625,540))
 uv=win.px(np.stack([np.cos(a)*x+np.sin(a)*z,np.sin(a)*x-np.cos(a)*z],-1)).astype('f')
 im=cv2.remap(win.image[:,:,::-1],uv,None,cv2.INTER_CUBIC)
 cv2.imwrite(str(d/f'sat{n}.jpg'),im)
 cv2.polylines(im,[(r*480/scale+[480,270]).astype('i')],True,(70,210,220),2)
 row=[cv2.resize(im,(330,186))]
 for v in rank[n][:2]:
    a=cv2.resize(photo(v['i']),(330,186))
    cv2.putText(a,str(v['i']),(6,21),0,.57,(0,255,255),2)
    row.append(a)
 while len(row)<3:row.append(im[:186,:330]*0)
 cv2.putText(row[0],str(n),(6,24),0,.72,(0,255,255),2)
 return np.hstack(row)
groups=[[n for n in order if n<100],list(range(101,117))]
if __name__=='__main__':
 with ThreadPoolExecutor(5) as pool:
    for j,g in enumerate(groups):
        for i in range(0,len(g),7):
            print(j,i,flush=True)
            cv2.imwrite(str(d/f'src{j}_{i}.jpg'),np.vstack(list(pool.map(tile,g[i:i+7]))))
