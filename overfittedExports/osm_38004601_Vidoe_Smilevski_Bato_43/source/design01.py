"""Bato, tower 600. Long elevation facing camera 382. Local metres."""
# Order is from the top down, looking at the facade.
LEFT = "glass glass open glass half glass half half green laundry shutter glass laundry half brick".split()
RIGHT = "brick drape open green green blue open half shutter open laundry shutter dish half glass".split()
LEFT_PAINT = "9c9b9e c8906c 9e6351 c4b696 caa276 c3a581 d6d6d3 e5e2dc e2dfda d3d0cb d3cdc3 b8b6ae d4cfc5 cfc8bb a55d43".split()
RIGHT_PAINT = "9d5844 a45e46 b2b0ac 91625a ccb995 c89e75 e2dfd8 c7b599 ccc6ba b2835c a1826d ac9d89 dad5cc dad7ca cbc2b4".split()
def build(m):
    rows=[]
    for b in m['boxes']:
        if b[8]==2:continue
        b=list(b)
        b[1]*=.954
        b[4]*=.954
        rows.append(b)
    def box(x,y,z,w,h,d,c,tag="structure"):
        rows.append([round(x,4),round(y+h*.5,4),round(-z,4),round(w,4),round(h,4),round(d,4),'#'+c,tag,2])
    sand='c8b698'
    brick='ac6049'
    dark='494742'
    def window(x,y,z,w,h,n,trim="d4cfc0",tone="526273"):
        box(x,y,z,w,h,.064,tone,"window")
        for j in range(n+1):
            box(x+w*(j/n-.5),y,z+.048,.054,h,.064,trim,"frame")
        for dy in (0,h-.06):box(x,y+dy,z+.05,w,.06,.10,trim,"frame")
        box(x,y-.07,z+.086,w+.08,.07,.22,'b3ab9d',"sill")
    base=3.54
    step=2.82
    top=base+15*step
    # Twin vertical voids, with a projecting stair tower between.
    box(0,0,9.98,2.77,top+.5,3.35,'b4a07e')
    for s in (-1,1):
        for u in (1.45,2.65,8.94):
            box(s*u,0,10.26,.19,top+(.92 if u<2 else .56),4.09,sand,'pier')
        box(s*2,0,8.5,1.08,top,.29,'393737')
        box(s*10.51,0,8.52,2.95,top-step,.34,sand)
        box(s*9.48,0,8.73,.91,top-step,.14,brick)
        box(s*5.79,0,9.23,6.14,top,1.76,'918475')
        box(s*5.79,top,10.23,6.18,.19,3.93,'767069','roof')
        box(s*5.8,0,10.92,6.08,base,1.85,'dad2be')
        window(s*5.82,.22,11.876,3.16,2.77,3,dark,'384440')
        box(s*5.82,3.02,11.95,6.12,.31,.36,'ddd8c9','canopy')
    for j in range(15):
        y=base+j*step
        window(0,y+.61,11.69,2.51,1.46,3,'bfbab1','697482')
        for s in (1,-1):
            box(s*2.04,y,10.02,1.13,.14,3.14,'8e8272','slab')
            box(s*2.04,y+.15,11.5,1.08,.67,.11,'8a7b65','parapet')
            if j<14:
                window(s*9.5,y+1.23,8.85,.85,.67,2)
                box(s*11,y,8.701,1.96,.041,.045,'897e6a','joint')
                if j in (2,4,7,10,12):
                    box(s*9.51,y+.52,9.03,.69,.52,.45,'dedbd1','equipment')
                    for t in range(5):box(s*9.51,y+.61+t*.066,9.27,.45,.028,.03,'8a8984','vent')
            x=s*5.79
            idx=14-j
            mode=(LEFT if s>0 else RIGHT)[idx]
            tint=(LEFT_PAINT if s>0 else RIGHT_PAINT)[idx]
            box(x,y,11.05,6.13,.16,2.23,'bbb2a4','slab')
            box(x,y+.13,12.05,6.06,.87,.15,tint,'parapet')
            box(x,y+1.04,12.12,6.09,.05,.077,dark,'rail')
            for n in range(5):box(x-3+n*1.5,y+.93,12.12,.04,.14,.04,dark,'rail')
            window(x,y+.25,10.17,4.27,2.19,4,'a79b8a','37414a')
            if mode in ('glass','shutter','brick'):
                box(x,y+1,11.91,6.04,1.82,.19,brick if mode=='brick' else 'd8d6ca','panel')
                if mode=='glass':window(x,y+1.07,12.05,5.91,1.65,5,'bcb8ae','747e85')
                elif mode=='brick':window(x,y+1.22,12.05,.94,1.25,1)
                else:
                    window(x-.72,y+1.12,12.06,2.7,1.47,2)
                    for n in range(14):box(x+1.81,y+1.1+n*.113,12.07,2.17,.105,.055,'c6c4bd','shade')
            elif mode=='half':
                box(x+1.59,y+1,11.78,2.79,1.77,.16,'dedbcf','panel')
                window(x+1.56,y+1.15,11.89,2.28,1.23,2)
            elif mode in ('green','blue','drape'):
                for n in range(24):
                    h=(1.03 if mode=='drape' else 1.64)-.25*((n-11.5)/12)**2
                    box(x-2.875+n*.25,y+2.7-h,11.95+.054*(n%2),.251,h,.057,{'green':'344c42','blue':'34468f','drape':'353537'}[mode],'shade')
            elif mode in ('laundry','dish'):
                for n,c in enumerate(['dbd7c8','6b7783','c7b9b1','d4d7cf']):
                    box(x-.8+n*.56,y+1.08,11.62,.49,.45+.12*(n%2),.05,c,'screen')
    box(0,top,10.1,5.32,.19,3.8,'918473','roof')
    window(0,.1,11.72,2.23,2.82,2,dark)
    result={k:v for k,v in m.items() if k not in ('boxes','assets')}
    return dict(result,boxes=rows,studio=dict(version='01',face=2,levels=16,base=base,pitch=step,left=LEFT,right=RIGHT))
