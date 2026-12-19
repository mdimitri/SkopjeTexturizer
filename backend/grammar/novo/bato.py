"""One continuous tower with four recessed balcony banks and folded corners."""
LEFT = "glass glass open glass half glass half half green laundry shutter glass laundry half brick".split()
RIGHT = "brick drape open green green blue open half shutter open laundry shutter dish half glass".split()
LEFT_PAINT = "9c9b9e c8906c 9e6351 c4b696 caa276 c3a581 d6d6d3 e5e2dc e2dfda d3d0cb d3cdc3 b8b6ae d4cfc5 cfc8bb a55d43".split()
RIGHT_PAINT = "9d5844 a45e46 b2b0ac 91625a ccb995 c89e75 e2dfd8 c7b599 ccc6ba b2835c a1826d ac9d89 dad5cc dad7ca cbc2b4".split()

import math
SIDE_L="glass half green open brick glass green laundry drape half shutter open brick glass open".split()
SIDE_R="brick brick shutter open laundry glass brick open half glass laundry green open shutter glass".split()
# Top-down observations. Omitted floors receive a neutral completion.
banks={
(39,0):("glass half shutter laundry half glass","glass glass green half glass"),
(39,2):("open shutter glass half glass open glass","brick green glass half glass open half"),
(43,0):("glass half half laundry open glass half open glass open","glass glass glass green open shutter glass laundry half open"),
(43,1):("glass glass open brick open drape open laundry shutter","glass glass open green open laundry open brick shutter"),
(43,2):("glass glass open open glass open half","glass green glass open half open"),
}
def build(m,address,levels):
    reg=m['reg']
    n=levels-1
    drop=0 if address==41 else 1
    w,d,a,b,s,t,h,g,_=reg["params"]
    pitch=(h-g)/n
    shoulder=h-(1.45 if not drop else pitch+1.15)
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
    box(0,0,0,2*core,shoulder,2*b,'bcae99')
    box(0,shoulder,0,w*2,h-shoulder,b*2,'c3b39b')
    box(0,h,0,w*2,.14,b*2,'807972','roof')
    for sign in (-1,1):
        box(sign*(core+w)/2,shoulder,0,core-w,.12,2*b,'8f8678','roof')
    # Each blank return meets the end terrace at its outer blade.
    for sign in (-1,1):
        for end in (-1,1):
            box(sign*(core+a+.28)/2,0,end*(s+b)/2,a+.28-core,shoulder,b-s,'c9bba5')
            box(sign*(core+a+.28)/2,shoulder,end*(s+b)/2,a+.28-core,.115,b-s,'766e61','roof')
            box(sign*(core+a+.28)/2,0,end*(s+b)/2,a+.31-core,g,b-s+.02,'c9bba5','panel')
    # Inferred maintenance access and parapets, below the projecting fin tips.
    box(0,h+.14,0,4.85,1.36,5.45,'b9b1a3')
    box(0,h+1.50,0,5.12,.15,5.74,'918776','roof')
    for sign in (-1,1):
        if drop:
            box(sign*(w-.08),h+.14,0,.15,.29,2*b,'a89d88','roof')
        for edge in (-1,1):
            box(sign*(a+.20),shoulder+.12,edge*(s+b)/2,.15,.24,b-s,'c9bba5','roof')
            box(sign*(w+a+.28)/2,shoulder+.12,edge*(b-.08),a+.28-w,.24,.15,'c9bba5','roof')
        # Outboard parapets wrap the bays, leaving the central roof uninterrupted.
    if address==39:
        box(3.1,h+.14,4.2,1.48,1.64,1.25,'b2b4ac','equipment')
        box(3.1,h+1.78,4.2,1.62,.12,1.4,'777772','roof')
        box(1.1,h+.14,4.4,.13,4.75,.13,'888982','mast')
        for u in (-.39,.39):
            box(1.1+u,h+2.86,4.4,.19,1.74,.35,'d8d9cb','antenna')
            for level in (3.15,4.12):
                box(1.1+u/2,h+level,4.4,.48,.06,.085,'666764','mast')
    for face in (2,1,3,0):
        front=face in (2,0)
        levels=n if front else n-drop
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
        brick_back=front and face==(0 if address==41 else 2)
        if brick_back:
            nose=rim-1.27
            centre=inner-.1
        span(0,0,back-.08,nose,2*centre,height+.32,('c6b79f' if front and not brick_back else 'a45f46'))
        box(0,height+.32,(back+nose)/2,centre*2,.14,nose-back+.2,'6f695e','roof')
        for sign in (-1,1):
            x=axis*sign
            for u in ([centre,inner,outer] if front and not brick_back else [inner,outer]):
                tip=rim+(.32 if u==centre and front else 0)
                span(sign*u,0,back-.06,tip,.185,height+(.94 if front and u==centre else .55),cement,'pier')
                box(sign*u,height+(.94 if front and u==centre else .55), (back+tip)/2,.22,.05,tip-back+.14,'796c5c','roof')
            if front:
                slot=(centre+inner)/2*sign
                gap=inner-centre-.18
                if brick_back:
                    for j in range(n):
                        light(sign*1.98,g+j*pitch+.82,nose+.04,1.03,1.12,2)
                    gap=0
                box(slot,0,back+.05,gap,height,.12,'282527')
                for edge in ([] if brick_back else (centre+.102,inner-.102)):
                    span(sign*edge,0,back,rim-.08,.028,height,'574e41','reveal')
                box(sign*(outer+.62),0,back+.06,1.12,shoulder-.02,.15,brick,'panel')
                for j in range(n-1):
                    y=g+j*pitch
                    light(sign*(outer+.62),y+1.18,back+.159,.98,.69,2,'beafa0','44403c')
                    if j in [1,3,6,9,11,13]:
                        box(sign*(outer+.62),y+.52,back+.41,.77,.53,.42,'dad3bf','equipment')
                        for l in range(5):box(sign*(outer+.62),y+.58+l*.081,back+.64,.53,.031,.042,'786e62','vent')
                for j in range(n):
                    y=g+j*pitch
                    box(slot,y+.12,rim-1.26,gap,.18,2.38,'6a5d50','slab')
                    box(slot,y+.28,rim-.31,gap,.65,.1,'554c40','parapet')
                    box(slot,y+.98,rim-.29,gap,.041,.067,'92806c','rail')
                width=a+.28-outer-1.18
                for j in range(n+1-drop):
                    y=0 if j==0 else g+(j-1)*pitch
                    box(sign*(a+.28-width/2),y,back+.037,width,min(shoulder-y,g if j==0 else pitch)-.034,.09,['cbbba2','c3b59f','c8b9a2'][j%3],'panel')
                    box(sign*(a+.28-width/2),y,back+.092,width,.036,.049,'908471','joint')
            # Recessed back walls, dark soffits and a continuous abutment to the roof.
            rear=rim-2.22 if front else back+.055
            span(x,0,back-.03,rear,W,height,'827768')
            # Close the penthouse against the lower shoulder and flash its exposed sides.
            span(x,height,back-.1,rim+.04,W+.17,.20,'938b7f','roof')
            box(x,height+.2,rim-.08,W+.17,.26,.18,cement,'parapet')
            box(x,height+.46,rim-.08,W+.19,.045,.24,'756e63','roof')
            if not front:
                if sign==1:
                    span(0,shoulder,w-.04,back+.02,2*inner,height-shoulder,cement)
                    span(0,height,w-.04,back+.02,2*inner,.2,'938b7f','roof')
                span(x,shoulder,w-.03,back+.02,W+.19,height-shoulder,cement)
                span(x,height,w-.05,back,W+.19,.20,'938b7f','roof')
                box(x,height+.2,w+.03,W+.18,.26,.12,cement,'parapet')
                for edge in (-1,1):
                    span(x+edge*W*.5,shoulder,w-.03,back+.02,.18,height-shoulder+.46,cement)
            if front and not brick_back:
                span(slot,height,back,rim-.22,gap+.04,.17,'918979','roof')
                box(slot,height+.17,rim-.3,gap,.26,.16,cement,'parapet')
            span(x,0,back-.01,rim-.68,W,g,'b4aa97')
            light(x,.21,rim-.621,W-.54,g-.51,5,'67645d','374345')
            if front:
                box(x,g-.48,rim-.19,W,.33,.13,'e4ded2','band')
                for du in (-W*.45,W*.45):box(x+du,0,rim-.45,.22,g,.54,'cdbfa9','column')
                box(x,2.1,rim-.535,W-.6,.095,.1,'948576','frame')
            if address==43 and face==1:
                if sign<0:
                    box(x,g-1.05,rim-.48,W,.99,.32,'262426','fascia')
                    for dx in [-1.05,0,1.05]:
                        box(x+dx,g-.7,rim-.30,.81,.065,.05,'e1dfdc','sign')
                else:
                    box(x,1.96,rim-.48,W,.11,.14,'746859','frame')
                    box(x,1.18,rim-.60,W-.62,.92,.07,'938f84','shade')
            box(x,g-.16,rim-.42,W,.14,1.28,'dedad0','canopy')
            for j in range(levels):
                y=g+j*pitch
                k=levels-1-j
                if (address,face) in banks:
                    options=banks[address,face][int(sign<0)].split()
                    mode=options[k] if k<len(options) else ['half','glass','open'][j%3]
                    color='e2ded1' if k%3 else 'd7cdbb'
                    if (face==0 and sign<0 and k==0) or (face==1 and k==0) or (face==2 and k==0 and sign<0):color='9f5441'
                    if address==39 and face==0 and k==2:color='63677a'
                elif address==41 and face==2:
                    mode=(LEFT if sign>0 else RIGHT)[k%15]
                    color=(LEFT_PAINT if sign>0 else RIGHT_PAINT)[k%15]
                elif address==41 and face==1:
                    mode=(SIDE_L if sign>0 else SIDE_R)[k%15]
                    color=('a1604c' if k<2 else 'd7cdbb')
                else:
                    # Only the structure is mirrored. Unknown closures use a conservative rhythm.
                    mode=['open','half','glass','open','laundry','open','glass'][(j+sign*2+face)%7]
                    color=['c6b7a0','e0d9ce','b7ada4','d8d1c6'][j%4]
                if address==43 and face==1 and k in (3,7):mode='half'
                if k==0 and mode not in ('glass','brick'):
                    mode='glass' if (address,face) not in banks else mode
                if k==0:
                    box(x,height-.16,rim-.12,W,.17,.22,cement,'band')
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
                            for slat in range(13):box(cx+part*.23,y+1.24+slat*.112,z+.22,part*.46,.105,.05,'dcd9d0','shade')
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
            if not brick_back:light(0,y+.61,nose+.04,centre*2-.45 if front else 1.16,1.46,3 if front else 1,'b5ad9e','596572' if front else '49423b')
        if address==43 and face==1:
            light(0,g-1.23,nose+.05,1.49,.78,2)
        else:
            light(0,.15,nose+.05,1.95,g-.55,2,dark)
    return dict(angle=m['angle'],center=m['center'],osm=m['osm'],boxes=buff,studio=dict(version='02',levels=n+1,base=g,pitch=pitch,estimatedFaces={41:[0,3],39:[1,3],43:[3]}[address],registration=reg))
