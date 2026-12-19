"""Paired green residential towers. Survey coordinates, metres, -Z street."""
import math

PLANS={27:("osm_38003218",20.9,17.6,8,34.7),
       29:("osm_38003221",18.65,17.95,8,38.0)}

def build(number,width=None,depth=None,levels=None,changes=2,stage=2):
    _,W,D,N,_=PLANS[number]
    w,d,n=width or W,depth or D,levels or N
    if not (15<=w<=48 and 15<=d<=40 and 5<=n<=24 and 0<=changes<=4 and stage in (0,1,2)):
        raise ValueError("outside tower recipe range")
    rows=[]
    white,green,dark,steel,stone="#ecece2","#b5cc9d","#688162","#69716e","#c9cabe"
    pitch=2.86
    h=(n-1)*pitch+.42
    def box(x,y,z,a,b,c,color,tag="wall",finish=None):
        assert min(a,b,c)>0,(a,b,c,tag)
        row=[round(v,5) for v in (x,y+b/2,z,a,b,c)]+[color,tag,0,0,0]
        if finish:row.append({"finish":finish})
        rows.append(row)
    def face(x,z,nx,nz):
        def f(u,y,t,a,b,c,col,tag="wall",finish=None):
            box(x+u*nz+t*nx,y,z-u*nx+t*nz,a if nz else c,b,c if nz else a,col,tag,finish)
        return f
    def window(f,u,y,a,b=1.48,t=0):
        f(u,y-.065,t+.055,a+.13,b+.13,.14,white,"frame")
        f(u,y,t+.14,a,b,.065,"#6e808a","pane","clear")
        if stage==2:
            leaves=max(2,round(a/.68))
            for k in range(1,leaves):
                f(u+a*(k/leaves-.5),y,t+.19,.058,b,.045,white,"mullion")
            f(u,y-.1,t+.14,a+.23,.07,.29,stone,"sill")
    if stage==2:
        green="#c0d8a9" if number==27 else "#b8d29f"
    if stage==0:
        box(0,0,0,w,h+pitch,d,white)
        for s in (-1,1):
            for f,length in [(face(0,s*d/2,0,s),w),(face(s*w/2,0,s,0),d)]:
                count=round(length/3.5)
                for i in range(count):
                    for j in range(n):window(f,length*((i+.5)/count-.5),j*pitch+1,1.71)
        return rows
    modules=max(1,round(w/19.6))
    span=w/modules
    box(0,0,0,w,h,d,green,"body")
    box(0,0,0,w+.12,.49,d+.12,stone,"plinth")
    for m in range(modules):
        x=span*(m+.5-modules/2)
        core=min(6.6,span*.36)
        bw=min(3.43,span*.188)
        for s in (-1,1):
            f=face(x,s*d/2,0,s)
            f(0,.49,.09,core+2*bw,h-.49,.22,white,"central field")
            f(0,h-.19,.21,span,.26,.49,dark,"eave")
            if stage==2:
                elevation(f,window,number,span,core,bw,n,h,pitch,s,changes,white,dark,steel)
                continue
            for j in range(n-1):
                y=.42+j*pitch
                for k in (-1,1):
                    u=k*core/4
                    window(f,u,y+.94,min(2.07,core*.33),t=.19)
                    bx=k*(core+bw)/2
                    f(bx,y,.85,bw,.18,1.55,stone,"slab")
                    window(f,bx,y+.22,bw-.37,2.24,.19)
                    f(bx,y+.19,1.49,bw,.92,.16,white,"parapet")
            f(0,h,.08,core,pitch,.92,dark,"attic front")
            for k in (-1,1):window(f,k*core*.32,h+.81,core*.21,1.33,.55)
        if stage==2:
            roof(box,x,h,d,span,core,pitch,number)
            continue
        box(x,h,0,core,pitch,d,dark,"attic")
        box(x,h+pitch,0,core+.43,.23,d+1.5,stone,"attic cap")
    for s in (-1,1):
        f=face(s*w/2,0,s,0)
        if stage==2:
            side(f,window,d,n,h,pitch,s,number,changes,white,dark,steel)
            continue
        f(0,.48,.12,d*.31,h-.48,.26,white,"stair")
        count=round(d/4)
        for i in range(count):
            for j in range(n-1):
                window(f,d*((i+.5)/count-.5),.42+j*pitch+.86,1.38,t=.25 if abs(i+.5-count/2)<1 else 0)
    return rows


# (address, observer's left/right), floor index measured from ground.
CLOSED={(27,-1):{0,2,5,6},(27,1):{0},(29,-1):{0,2,5},(29,1):{0,1}}
BLINDS={(27,-1):{2,3},(27,1):{1,3,6},(29,-1):{2,5},(29,1):{3,4,6}}


def cooler(f,u,y,t):
    f(u,y,t+.237,.69,.49,.48,"#dedbcf","condenser")
    f(u-.068,y+.08,t+.49,.36,.33,.041,"#565d5d","grille","alloy")
    for k in (-1,1):f(u+k*.22,y-.08,t+.24,.06,.085,.48,"#535658","bracket")


def balcony(f,window,x,y,w,t,reach,pitch,closed,shade,rail,white,dark):
    edge=t+reach
    f(x,y,t+reach*.5,w,.173,reach+.04,white,"slab")
    f(x,y,edge,w,.19,.1,dark,"fascia")
    window(f,x,y+.24,w-.32,2.24,t)
    if closed:
        f(x,y+.17,edge-.065,w,.83,.14,white,"infill")
        window(f,x,y+1.1,w-.18,1.51,edge-.17)
        f(x,y+pitch-.15,t+reach*.5,w,.15,reach,white,"head")
        for k in (-1,1):
            u=x+k*(w/2-.063)
            f(u,y+.17,t+reach*.5,.13,.86,reach,white,"return")
            f(u,y+1.03,t+reach*.5,.075,1.68,reach-.15,"#869397","pane","clear")
            for z in (t+.09,edge-.07):f(u,y+1,z,.12,1.76,.12,white,"side frame")
    else:
        f(x,y+1.14,edge,w,.073,.087,white,"rail","alloy")
        f(x,y+.27,edge,w,.074,.071,white,"rail","alloy")
        posts=3 if rail else 16
        for i in range(posts+1):
            f(x+(w-.09)*(i/posts-.5),y+.17,edge,.055,1,.061,white,"baluster")
        if rail:
            for i in (-1,0,1):
                f(x+i*w/3,y+.32,edge-.034,w/3-.07,.77,.038,"#697f7e","rail panel","clear")
        for k in (-1,1):
            u=x+k*(w/2-.038)
            f(u,y+1.14,t+reach*.5,.068,.07,reach,white,"rail","alloy")
            for j in range(6):f(u,y+.18,t+reach*(j+.5)/6,.045,.98,.038,white,"baluster")
        if shade:
            f(x,y+1.17,edge-.19,w-.18,1.63,.068,"#cd572e","orange shade")
            for j in range(7):f(x+(j-3)*w*.12,y+1.2,edge-.14,.052,1.58,.075,"#b64d29","fold")


def elevation(f,window,num,span,core,bw,n,h,pitch,s,c,white,dark,steel):
    street=s<0
    if num==27:
        wing=span/2-core/2-bw
        for j in (2,4):
            for k in (-1,1):
                f(k*(span-wing)/2,.42+j*pitch,.07,wing,.1,.19,"#a4b79a","wall break")
    if street and num==29:
        bx=(core+bw)/2
        f(bx,3.16,1.19,bw+.57,.14,2.38,dark,"garden canopy")
        for k in (-1,1):f(bx+k*bw*.4,2.99,1.15,.095,.17,2.26,steel,"bracket")
    for j in range(n-1):
        y=.42+j*pitch
        for k in (-1,1):
            x=k*core*.25
            a=min(2.07,core*.32)
            window(f,x,y+.92,a,1.45,.19)
            seed=(num+5*j+k+2*s)%13
            if (street and j in BLINDS[num,k] and c>=2) or seed<c:
                drop=(.44,.85,1.35)[seed%3]
                f(x,y+2.42-drop,.425,a+.09,drop,.055,"#d1d1c9","shutter")
            if c and (seed%5<c or (street and k==(-1 if num==27 else 1) and j in [2,4,5])):
                cooler(f,x+k*(a/2-.25),y+.19,.21)
            bx=k*(core+bw)/2
            closed=(j in CLOSED[num,k] if street and j<7 else seed<3) if c==2 else seed<2*c
            orange=street and num==29 and k==1 and j==3 and c>=2
            reach=(1.58 if k>0 else 1.42) if street else 1.26
            balcony(f,window,bx,y,bw,.22,reach,pitch,closed and not orange,orange,
                    seed%3!=0,white,dark)
            if j==n-2:
                f(bx,h-.1,.22+reach/2,bw+.13,.14,reach+.12,
                  "#685747" if street and ((num==29)==(k<0)) else dark,"shade hood")
            if not j and not street and k==1:
                f(bx,2.82,1,bw,.13,1.73,dark,"porch hood")
    # The green upper volume projects forward of the lower wall.
    f(0,h,.61,core,pitch,1.24,dark,"penthouse")
    f(0,h-.13,.68,core+.14,.14,1.51,steel,"soffit")
    for k in (-1,1):
        window(f,k*core*.33,h+.86,core*.2,1.2,1.24)
        if num==29:f(k*core*.33,h+1.47,1.47,core*.2+.1,.67,.062,"#c6c5bd","blind")
    top=core*.31
    balcony(f,window,0,h,top,1.24,.89,pitch,False,False,num==27,white,dark)
    if num==29:
        f(0,h+2.57,1.81,top+.3,.118,1.48,white,"top awning")
        for k in (-1,1):f(k*top*.44,h+2.42,1.79,.075,.15,1.39,steel,"bracket")
    elif c>=2:cooler(f,core*.34,h+.26,1.25)
    f(0,h+pitch,1,core+.34,.23,1.76,steel,"penthouse lip")
    for k in (-1,1):
        f(k*(span/2-.14),h-.37,.06,.17,.88,.18,white,"stop")
        f(k*(core/2-.08),h+pitch-.17,1.27,.14,.67,.15,white,"stop")


def side(f,window,d,n,h,pitch,s,num,c,white,dark,steel):
    core=min(5.58,d*.32)
    f(0,0,.51,core,h+.26,1.08,white,"stair bay")
    f(0,h+.26,.56,core+.35,.22,1.54,dark,"stair cap")
    count=max(2,round((d-core)/6.7))
    a=(d-core)/2/count
    for k in (-1,1):
        field=(d-core)/2
        u=k*(core/2+field/2)
        f(u,.49,.036,field,2*pitch-.07,.084,"#bdc9b3","base render")
        f(u,.42+2*pitch,.083,field,.12,.19,white,"string course")
        if num==27:
            f(u,.42+4*pitch,.083,field,.11,.21,white,"string course")
        f(k*(core/2+.065),.5,.34,.15,h-.5,.82,white,"shaft edge")
        f(k*(d/2-.16),.46,.064,.083,h-.46,.14,steel,"drain","alloy")
    for j in range(n-1):
        y=.42+j*pitch
        for k in (-1,1):
            for i in range(count):
                x=k*(core/2+(i+.5)*a)
                window(f,x,y+.92,min(1.38,a-.43),t=.082 if j<2 else 0)
                if (i+j*3+k+num)%5<c:f(x,y+1.31,.32 if j<2 else .24,min(1.47,a-.28),1.13,.061,"#d4d7cc","shutter")
        if j:
            window(f,-core*.26,y+.69,1.22,1.61,1.06)
            balcony(f,window,core*.19,y,core*.39,1.05,1.01,pitch,
                    (j+num+s)%7<c,False,False,white,dark)
    f(0,0,1.18,2.38,2.85,.29,steel,"door")
    for k in (-1,1):
        f(k*.55,.36,1.36,.98,2.11,.11,"#566968","pane","clear")
        f(k*.13,.91,1.47,.05,.54,.093,white,"pull")
    f(0,2.86,1.74,3.54,.18,1.76,dark,"entry canopy")
    for i in range(3):f(0,0,1.53+.31*i,2.91,.36-.12*i,.32,steel,"step")


def roof(box,x,h,d,span,core,pitch,num):
    colors=("#aca594","#9a9892","#c6bdab","#b8b2a1") if num==27 else (
        "#9a8980","#88776f","#bdab99","#cfc5b2")
    for k in (-1,1):
        outer=(span-core)/2
        xx=x+k*(span+core)/4
        for j in range(3):
            z=d*(j-1)/3
            top=h+(.17,.61,.32)[j]+(.26 if k==1 and num==29 else 0)
            box(xx,h,z,outer,top-h,d/3,colors[(j+k)%4],"terrace roof")
            for sign in (-1,1):
                box(xx,top,z+sign*(d/6-.065),outer,.24,.13,"#dbd6c7","curb")
            box(xx+k*(outer/2-.063),top,z,.135,.29,d/3,"#d8d6ca","curb")
            if k==-1 and j!=1:
                box(xx,top+.03,z,outer*.73,.12,d*.22,"#797a74","terrace deck")
    box(x,h,0,core,pitch,d,"#718569","attic")
    for j in range(3):
        z=d*(j-1)/3
        top=h+pitch+(.36 if j==1 else .23)
        box(x,h+pitch,z,core+.28,top-h-pitch,d/3,colors[(j+1)%4],"attic cap")
        for k in (-1,1):
            box(x+k*core/2,top,z,.17,.19,d/3,"#dcd7ca","coping")
            if j!=1:
                box(x+k*core*.21,top,z,.39,.61,.45,"#776f62","vent")
                box(x+k*core*.21,top+.61,z,.53,.09,.59,"#525453","cap")
    for k in (-1,1):
        box(x,h+pitch+.21,k*d/2,core+.21,.13,.15,"#5b635e","flashing","alloy")
        box(x,h+pitch+.32,k*d/6,core+.21,.13,.13,"#686b61","flashing","alloy")
        box(x,h+pitch+.12,k*(d/2+.58),core+.12,.14,1.25,"#bdbdb0","cap return")
    if num==29:
        box(x,h+pitch+.36,0,core*.78,.32,2.41,"#767873","roof light")
        for j in (-1,0,1):
            box(x+j*core*.24,h+pitch+.68,0,.083,.05,2.43,"#c0b9ab","rib")
