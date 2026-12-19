"""One continuous tower with four recessed balcony banks and folded corners."""
from design01 import LEFT, RIGHT, LEFT_PAINT, RIGHT_PAINT
from register02 import read
import math
SIDE_L="glass half green open brick glass green laundry drape half shutter open brick glass open".split()
SIDE_R="brick brick shutter open laundry glass brick open half glass laundry green open shutter glass".split()
def build(m):
    w,d,a,b,s,t,h,g,_=read("registration02.json")["params"]
    pitch=(h-g)/15
    buff=[]
    # Face-local u along facade, v out from centre, bottom referenced y.
    def box(u,y,v,width,height,depth,color,tag='structure'):
        if min(width,height,depth)<.002:return
        x,z=(u,-v) if face==2 else (-u,v) if face==0 else (v,u) if face==1 else (-v,-u)
        if face in (1,3):width,depth=depth,width
        buff.append([round(x,4),round(y+height/2,4),round(z,4),round(width,4),round(height,4),round(depth,4),'#'+color,tag,face])
    def span(u,y,start,end,width,height,color,tag='structure'):
        box(u,y,(start+end)/2,width,height,end-start,color,tag)
    def light(x,y,z,W,H,N,trim='dedbd2',tone='586371'):
        box(x,y,z,W,H,.064,tone,'window')
        for n in range(N+1):box(x-W/2+n*W/N,y,z+.065,.072,H,.092,trim,'frame')
        for off in (0,H-.065):box(x,y+off,z+.067,W,.065,.09,trim,'frame')
        box(x,y-.06,z+.075,W+.07,.069,.22,'b4a999','sill')
    face=2
    cement='cebea6'
    dark='423d38'
    brick='ac644c'
    core=a-1.15
    # Solid central mass with two lower shoulders under the raised spine.
    box(0,0,0,2*core,h-1.45,2*b,'bcae99')
    box(0,h-1.45,0,w*2,1.45,b*2,'c3b39b')
    box(0,h,0,w*2,.14,b*2,'807972','roof')
    for sign in (-1,1):
        box(sign*(core+w)/2,h-1.45,0,core-w,.12,2*b,'8f8678','roof')
    # Each blank return meets the end terrace at its outer blade.
    for sign in (-1,1):
        for end in (-1,1):
            box(sign*(core+a+.28)/2,0,end*(s+b)/2,a+.28-core,h-1.45,b-s,'c9bba5')
            box(sign*(core+a+.28)/2,h-1.45,end*(s+b)/2,a+.28-core,.115,b-s,'766e61','roof')
            box(sign*(core+a+.28)/2,0,end*(s+b)/2,a+.31-core,g,b-s+.02,'544f4a','panel')
    # Inferred maintenance access and parapets, below the projecting fin tips.
    box(0,h+.14,0,4.85,1.36,5.45,'b9b1a3')
    box(0,h+1.50,0,5.12,.15,5.74,'918776','roof')
    for sign in (-1,1):
        box(sign*(w-.08),h+.14,0,.15,.29,2*b,'a89d88','roof')
        box(0,h+.14,sign*(b-.08),2*w,.29,.15,'aaa08f','roof')
    for face in (2,1,3,0):
        front=face in (2,0)
        levels=15
        height=g+levels*pitch
        rim=d if front else a+.28
        back=b if front else core
        outer=w if front else s
        inner=2.86 if front else 1.12
        centre=t if front else 1.12
        W=outer-inner-.19
        axis=(inner+outer)/2
        # The central light is shallow. The open slots on either side go back to the core.
        nose=rim-.23 if front else rim-1.02
        span(0,0,back-.08,nose,2*centre,height+.32,('ad9e85' if front else 'a45f46'))
        box(0,height+.32,(back+nose)/2,centre*2,.14,nose-back+.2,'6f695e','roof')
        for sign in (-1,1):
            x=axis*sign
            for u in ([centre,inner,outer] if front else [inner,outer]):
                tip=rim+(.32 if u==centre and front else 0)
                span(sign*u,0,back-.06,tip,.185,height+(.94 if front and u==centre else .55),cement,'pier')
                box(sign*u,height+(.94 if front and u==centre else .55), (back+tip)/2,.22,.05,tip-back+.14,'796c5c','roof')
            if front:
                slot=(centre+inner)/2*sign
                gap=inner-centre-.18
                box(slot,0,back+.05,gap,height,.12,'282527')
                for edge in (centre+.102,inner-.102):
                    span(sign*edge,0,back,rim-.08,.028,height,'574e41','reveal')
                box(sign*(outer+.62),0,back+.06,1.12,h-1.47,.15,brick,'panel')
                for j in range(14):
                    y=g+j*pitch
                    light(sign*(outer+.62),y+1.18,back+.159,.98,.69,2,'beafa0','44403c')
                    if j in [1,3,6,9,11,13]:
                        box(sign*(outer+.62),y+.52,back+.41,.77,.53,.42,'dad3bf','equipment')
                        for l in range(5):box(sign*(outer+.62),y+.58+l*.081,back+.64,.53,.031,.042,'786e62','vent')
                for j in range(15):
                    y=g+j*pitch
                    box(slot,y+.12,rim-1.26,gap,.18,2.38,'6a5d50','slab')
                    box(slot,y+.28,rim-.31,gap,.65,.1,'554c40','parapet')
                    box(slot,y+.98,rim-.29,gap,.041,.067,'92806c','rail')
                width=a+.28-outer-1.18
                for j in range(15):
                    y=0 if j==0 else g+(j-1)*pitch
                    box(sign*(a+.28-width/2),y,back+.037,width,(g if j==0 else pitch)-.034,.09,'524e46' if not j else ['cbbba2','c3b59f','c8b9a2'][j%3],'panel')
                    box(sign*(a+.28-width/2),y,back+.092,width,.036,.049,'908471','joint')
            # Recessed back walls, dark soffits and a continuous abutment to the roof.
            rear=rim-2.22 if front else back+.055
            span(x,0,back-.03,rear,W,height,'827768')
            span(x,height,back-.01,rim,W,.18,'736956','roof')
            span(x,0,back-.01,rim-.68,W,g,'b4aa97')
            light(x,.21,rim-.621,W-.54,g-.51,5,'67645d','374345')
            if front:
                box(x,g-.48,rim-.19,W,.33,.13,'e4ded2','band')
                for du in (-W*.45,W*.45):box(x+du,0,rim-.45,.22,g,.54,'cdbfa9','column')
                box(x,2.1,rim-.535,W-.6,.095,.1,'948576','frame')
            box(x,g-.16,rim-.42,W,.14,1.28,'dedad0','canopy')
            for j in range(levels):
                y=g+j*pitch
                k=levels-1-j
                if face==2:
                    mode=(LEFT if sign>0 else RIGHT)[k]
                    color=(LEFT_PAINT if sign>0 else RIGHT_PAINT)[k]
                elif face==1:
                    mode=(SIDE_L if sign>0 else SIDE_R)[k]
                    color=('a1604c' if k<2 else 'd7cdbb')
                else:
                    # Only the structure is mirrored. Unknown closures use a conservative rhythm.
                    mode=['open','half','glass','open','laundry','open','glass'][(j+sign*2+face)%7]
                    color=['c6b7a0','e0d9ce','b7ada4','d8d1c6'][j%4]
                span(x,y,rear-.025,rim-.085,W,.15,'b4ab9b','slab')
                span(x,y+pitch-.06,rear,rim-.14,W,.055,'655f56','soffit')
                light(x,y+.28,rear+.049,W-.66,2.14,4,'a89d8e','2e3439')
                for edge in (-1,1):
                    span(x+edge*(W/2-.022),y+.15,rear,rim-.28,.047,pitch-.22,'716654','return')
                box(x,y+.075,rim-.13,W,.84,.13,color,'parapet')
                box(x,y+.91,rim-.09,W,.052,.095,'807266','rail')
                box(x,y+1.125,rim-.116,W,.047,.061,'4e4740','rail')
                for l in range(6):
                    box(x-W/2+.065+(W-.13)*l/5,y+.94,rim-.12,.039,.19,.05,dark,'rail')
                if mode in ('open','laundry','dish','half'):
                    for l in range(13):
                        box(x-W/2+.12+(W-.24)*l/12,y+.95,rim-.17,.028,.23,.041,'746f62','rail')
                if mode in ('glass','shutter','brick','half'):
                    part=W*.46 if mode=='half' else W
                    cx=x+(W-part)*.5
                    z=rim-(.24 if mode=='glass' else .38)
                    box(cx,y+.98,z,part,pitch-1.01,.115,brick if mode=='brick' else 'd7d2c8','panel')
                    if mode=='brick':light(x,y+1.25,z+.088,1.03,1.32,1)
                    else:
                        light(cx,y+1.09,z+.09,part-.19,pitch-1.25,2 if mode=='half' else 5,'e1dfd7','798592')
                        if mode=='shutter':
                            for n in range(13):box(cx+part*.23,y+1.24+n*.112,z+.22,part*.46,.105,.05,'dcd9d0','shade')
                if mode in ('blue','green','drape'):
                    for l in range(28):
                        length=1.58 if mode!='drape' else 1.42-.83*((l-13.5)/14)**2
                        color={'blue':['344c94','425fb6','203c84'],'green':['344a42','354d44','2e4038'],'drape':['332920','46362c','41332b']}[mode][l%3]
                        box(x-W/2+W*(l+.5)/28,y+pitch-.12-length,rim-.34+.042*math.sin(2*l),W/28+.006,length,.061,color,'shade')
                if mode in ('laundry','dish'):
                    for l in range(5):
                        box(x-1.38+l*.54,y+1.05,rim-.45,.45,.47+.14*(l%2),.045,['dad4cb','677580','b9b2ad'][l%3],'screen')
        for j in range(levels):
            y=g+j*pitch
            light(0,y+.61,nose+.04,centre*2-.45 if front else 1.16,1.46,3 if front else 1,'b5ad9e','596572' if front else '49423b')
        light(0,.15,nose+.05,1.95,g-.55,2,dark)
    return dict(angle=m['angle'],center=m['center'],osm=m['osm'],boxes=buff,studio=dict(version='02',levels=16,base=g,pitch=pitch,estimatedFaces=[0,3],registration=read("registration02.json")))
