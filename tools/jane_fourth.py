"""Local fourth-revision comparison for the original Jane Sandanski sites."""
from functools import partial
from importlib import import_module
from PIL import Image,ImageDraw,ImageFont
from tools.family_cycle import base,rc,data,configure_renderer,render_slot,inspection,paste

def sites():
    yield '71A','osm_279717410',74,56,8,35.87,rc.build,rc.pose,[11,3,8],data['osm_279717410']
    for name in ('boulevard','ochre','mint_towers','split_blocks'):
        src=import_module('tools.review_'+name)
        for num,(key,w,d,n,deg) in src.PLANS.items():
            if name=='ochre':
                project=partial(src.project,num=num)
                views=src.indices[num]
            else:
                project=partial(src.camera,num)
                views=src.views[num]
            yield str(num),key,w,d,n,deg,partial(src.build,num),project,views,src.data[key]

def run():
    configure_renderer()
    with rc.renderer() as page:
        for num,key,w,d,n,deg,build,project,indices,record in sites():
            rc.r=record
            root=rc.root=base/'fourth'/num
            root.mkdir(exist_ok=True,parents=True)
            count=len(record['views'])
            extra=inspection(w,d,n)
            extra[1][-1]=45
            extra[3]=[0,n*3+max(w,d)*2.1,.01,None,0,34]
            extra[4]=[.74*w,n*3.4+1.29*w,1.3*w,None,n*1.95,52]
            if num in ('27','29'):extra[1]=[25,18,-47,None,12,43]
            print(num,flush=True)
            with render_slot():
                rc.review([3],generator=build,project=project,extra=extra,finish=lambda _:None,
                          capture_canvas=True,session=page,selected=set(indices)|set(range(count,count+8)))
                rc.review([4],generator=build,project=project,extra=extra,finish=lambda _:None,
                          capture_canvas=True,session=page)
            tile=Image.open(root/'satellite.jpg').rotate(deg,resample=Image.Resampling.BICUBIC)
            dx,dy=[min(254,round(dim*2.7+22)) for dim in (w,d)]
            tile=tile.crop((255-dx,255-dy,255+dx,255+dy))
            im=Image.new("RGB",(1440,6*304),"#152337")
            for j,i in enumerate(list(indices[:3])+[count+3,count+1,count+4]):
                text=['Camera '+str(i)]*3+['Satellite and plan','Facade','Birdseye']
                first=record['views'][i][0] if j<3 else tile if j==3 else root/f'4_{count+(2 if j==4 else 7)}.jpg'
                ImageDraw.Draw(im).text((7,j*304+3),f'Jane Sandanski {num}   /   {text[j]}   /   source or alternate   /   approved   /   revision 4',font=ImageFont.truetype('arialbd.ttf',18),fill='white')
                for k,src in enumerate((first,root/f'3_{i}.jpg',root/f'4_{i}.jpg')):
                    paste(im,src,k*480,j*304+25,479,276)
            im.save(base/f'fourth_{num}.jpg',quality=95)

if __name__=='__main__':run()
