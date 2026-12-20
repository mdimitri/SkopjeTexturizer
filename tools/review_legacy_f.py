"""Local review of optional Jane revisions. Never writes a production package."""
import sys
from functools import partial
from pathlib import Path
from PIL import Image,ImageDraw
from tools import review_asnom as brick, review_frame_blocks as frame, review_core_blocks as core, review_gallery as gallery
from tools.family_cycle import base,rc,configure_renderer,render_slot,inspection,paste

def run(name,stage):
    source=dict(brick=brick,core=core,gallery=gallery,frame=frame)[name]
    if name=='brick':
        plans={n:(brick.ids[n],w,d,h,35.87-(90 if n==72 else 0)) for n,(w,d,h,c) in brick.plans.items()}
        indices={68:[2,10],70:[3,0],72:[1,3]}
    else:
        plans=source.PLANS
        indices=source.views
    configure_renderer()
    with rc.renderer() as page:
        for num,(key,w,d,n,deg) in plans.items():
            root=base/'legacyf'/str(num)
            root.mkdir(parents=True,exist_ok=True)
            rc.root=root
            rc.r=source.data[key]
            views=rc.r['views']
            count=len(views)
            chosen=indices[num]
            project=partial(brick.pose,number=num) if name=='brick' else partial(source.camera,num)
            shots=inspection(w,d,n)
            shots[0]=[0,n*1.52,w*.77+d*.5+n*1.56,None,n*1.52,43]
            shots[3]=[0,n*3+w*1.17,.02,None,n*3,32]
            shots[4]=[.36*w,n*3+.73*w+.44*n,.68*w,None,n*1.96,47]
            sign=-1 if num in (68,64,59,24) else 1
            yaw=180 if sign<0 else 0
            shots.extend([[0,2.4,sign*(d*.5+14),yaw,3,36],
                [.22*w,n*1.71,sign*(d*.5+14),yaw,4,43]])
            with render_slot():
                rc.review([stage],generator=partial(source.build,num),project=project,extra=shots,
                    finish=lambda _:None,capture_canvas=True,session=page)
            out=Image.new('RGB',(1280,6*295),'#172438')
            def render(i):return root/f'{stage}_{i}.jpg'
            def row(i,title,items):
                ImageDraw.Draw(out).text((8,i*295+4),f"{name} {num}   /   revision {stage}   /   {title}",fill='white')
                width=1280//len(items)
                for j,item in enumerate(items):paste(out,item,j*width,i*295+20,width,275)
            for i,j in enumerate(chosen[:2]):row(i,f'Camera {j}',[views[j][0],render(j)])
            radius=min(252,int(max(w,d)*2.65+14))
            tile=Image.open(root/'satellite.jpg').rotate(deg,resample=Image.Resampling.BICUBIC)
            tile=tile.crop((255-radius,255-radius,255+radius,255+radius))
            row(2,'Satellite and plan',[tile,render(count+3)])
            for j,(label,ids) in enumerate([('Front and rear',[0,2]),('Roof and detail',[4,7]),('Entry and bays',[8,9])]):
                row(3+j,label,[render(count+k) for k in ids])
            path=base/f'legacyf_{num}_{stage}.jpg'
            out.save(path,quality=95)
            print(path,flush=True)

if __name__=='__main__':run(sys.argv[1],int(sys.argv[2]))
