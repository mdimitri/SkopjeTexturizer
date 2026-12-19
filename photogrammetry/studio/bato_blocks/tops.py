from group import *
from backend.facade_atlas.roof_tiles import sat,PROJ
def top(n):
 center,a,r=layout(n)
 win=sat.window(PROJ.to_latlon(*center),67)
 x,z=np.meshgrid(np.arange(-50,50,.125),np.arange(-26,26,.125))
 u=np.cos(a)*x+np.sin(a)*z
 v=np.sin(a)*x-np.cos(a)*z
 uv=win.px(np.stack([u,v],-1)).astype('f')
 pic=cv2.remap(cv2.cvtColor(win.image,cv2.COLOR_RGB2BGR),uv,None,cv2.INTER_CUBIC)
 cv2.imwrite(str(d/f'sat{n}.jpg'),pic)
 cv2.polylines(pic,[(r*8+[400,208]).astype('i')],True,(0,210,230),1)
 for t in range(0,800,80):cv2.putText(pic,str(t//8-50),(t,405),0,.5,(0,255,255),1)
 cv2.putText(pic,str(n),(6,25),0,.8,(0,255,255),2)
 return pic
if __name__=='__main__':
 with ThreadPoolExecutor(4) as pool:tiles=list(pool.map(top,picks))
 for j in [0,4]:cv2.imwrite(str(d/f'tops{j}.jpg'),np.vstack([np.hstack(tiles[i:i+2]) for i in [j,j+2]]))
