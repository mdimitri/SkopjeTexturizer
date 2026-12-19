"""Paired staggered apartment blocks on ASNOM. Metres, X follows ridge."""
from .frame_blocks import ridge

PLANS={74:("osm_45421428",77.6,20.8,6,-54.7),
       64:("osm_45421432",78.2,21.7,6,-52.3)}


def build(number,width=None,depth=None,levels=None,changes=2,stage=2):
    _,W,D,N,_=PLANS[number]
    w,d,n=width or W,depth or D,levels or N
    if not (42<=w<=124 and 18<=d<=30 and 4<=n<=14 and 0<=changes<=4 and stage in (0,1,2)):
        raise ValueError("outside core block range")
    s=1 if number==74 else -1
    pitch=2.86
    h=3.12+(n-1)*pitch
    ivory,brick,dark,steel="#ece9df","#894d49","#4a4644","#777977"
    rows=[]
    mesh=dict(xyz=[],colors=[])
    def box(x,y,z,a,b,c,color,tag="wall",roll=0,yaw=0,finish=None):
        assert min(a,b,c)>0,(a,b,c,tag)
        row=[round(v,5) for v in (x,y+b/2,z,a,b,c)]+[color,tag,0,roll,yaw]
        if finish:row.append({"finish":finish})
        rows.append(row)
    def face(x,z,sign):
        def f(u,y,t,a,b,c,color,tag="wall",finish=None):
            box(x+u,y,z+sign*t,a,b,c,color,tag,finish=finish)
        return f
    def window(f,u,y,a,b=1.37,t=0):
        f(u,y-.053,t+.056,a+.12,b+.12,.14,dark,"frame")
        f(u,y,t+.145,a,b,.065,"#6b808d","pane","clear")
    if stage==0:
        box(0,0,0,w,h,d*.78,ivory)
        for sign in (-1,1):
            f=face(0,sign*d*.39,sign)
            count=round(w/3.5)
            for i in range(count):
                for j in range(n):window(f,w*((i+.5)/count-.5),j*pitch+1,1.66)
        return rows
    if stage==2:
        detailed(box,face,window,mesh,number,w,d,n,changes,h,pitch,s,ivory,brick,dark)
        rows.append([0,0,0,1,1,1,ivory,"roofMesh",0,0,0,mesh])
        return rows
    run=w/2
    for side in (-1,1):
        cx=side*run/2
        offset=2.66 if number==74 else 3.16
        z=-s*side*offset
        half=(d-2*offset)*.5
        l,r=cx-run/2,cx+run/2
        box(cx,0,z,run,h,half*2,ivory,"wing")
        ridge(mesh,box,l,r,z-half-.42,z+half+.42,h,2.52,"#a4a19a",ivory)
        modules=max(1,round(run/19.4))
        span=run/modules
        for m in range(modules):
            x=l+(m+.5)*span
            f=face(x,z+s*half,s)
            f(0,0,1.44,2.62,h+2.55,3.04,brick,"shaft")
            f(0,h+2.55,-.48,3.61,2.3,7.88,brick,"head")
            f(0,h+4.85,-.48,3.78,.17,8.05,dark,"cap")
            for sign in (-1,1):
                g=face(x,z+sign*half,sign)
                for k in (-2,-1,0,1,2):
                    if not k and sign==s:continue
                    for i in range(n):
                        u=k*span/5
                        window(g,u,.94+i*pitch,1.85)
                        if i and abs(k)==1:
                            g(u,i*pitch,.57,2.7,.18,1.14,ivory,"slab")
                            g(u,i*pitch+.18,1.08,2.7,.86,.11,brick,"parapet")
    rows.append([0,0,0,1,1,1,ivory,"roofMesh",0,0,0,mesh])
    return rows

def detailed(box,face,window,mesh,num,w,d,n,changes,h,pitch,s,ivory,brick,dark):
    # Two displaced bars share a wall at x=0. Each stair serves one section.
    run=w/2
    cores=max(1,round(run/19.4))
    span=run/cores
    offset=2.63 if num==74 else 3.13
    half=(d-2*offset)*.5
    metal="#68655e"
    for side in (-1,1):
        cx=side*run/2
        l,r=cx-run/2,cx+run/2
        z=-s*side*offset
        H=h+(.18 if side<0 and num==64 else 0)
        back=z-s*half
        front=z+s*half
        box(cx,0,z,run,H,2*half,ivory,"wing")
        box(cx,0,z,run+.055,.44,2*half+.07,"#b7b2a7","base")
        paint="#aca89f" if side<0 else "#bbb8ae"
        rise=2.75 if num==64 else 2.34
        ridge(mesh,box,l,r,z-half-.62,z+half+.62,H,rise,paint,ivory)
        # Gable service apertures at the ends, visible on 64.
        for j in range(2,n+1):
            box(side*(w/2+.055),H+1.04-(n-j)*pitch,z,.13,.61,.62,dark,"vent")
            box(side*(w/2+.132),H+1.1-(n-j)*pitch,z,.04,.48,.48,"#465561","grille")
        for m in range(cores):
            idx=m+(cores if side>0 else 0)
            x=l+(m+.5)*span
            shaft=face(x,front,s)
            red=("#864946" if num==74 else "#744342") if idx%2==0 else "#814746"
            reach=2.78 if side<0 else 2.46
            capH=H+(1.77 if num==74 else 2.04)
            shaft(0,0,(reach-.35)/2,2.38,capH,reach+.35,red,"shaft")
            shaft(0,capH,reach-3.74,3.54,2.28,7.92,red,"head")
            top="#a35d57" if num==64 and side<0 else "#ccc6ba" if num==64 else "#96928a"
            shaft(0,capH+2.28,reach-3.74,3.71,.155,8.06,top,"cap")
            shaft(0,capH-.09,reach+.135,3.58,.105,.23,dark,"lip")
            for sign in (-1,1):
                shaft(sign*1.14,0,reach+.045,.074,capH,.092,"#633937","joint")
                for j in range(1,n):
                    box(x+sign*1.218,j*pitch+.43,front+s*(reach-.82),.068,1.66,.47,"#515659","pane",finish="clear")
                box(x+sign*1.8,capH+.64,front+s*.85,.081,.67,1.38,dark,"louvre")
            # Street and garden elevations have different balcony rhythms.
            for direction in (s,-s):
                street=direction==s
                f=face(x,front if street else back,direction)
                for k in (-1,1):
                    u=k*span*(.191 if street else .26)
                    bw=min(2.84,span*.149)
                    edge=1.13 if street else 1.53
                    for j in range(1,n):
                        y=3.12+(j-1)*pitch
                        mode=(idx*5+j*3+k+(num==64)*4+int(street))%13
                        f(u,y,edge/2,bw,.17,edge,ivory,"slab")
                        window(f,u-.49,y+.24,.77,2.16)
                        window(f,u+.46,y+1,.89,1.4)
                        closed=mode<changes*2
                        if closed or mode%3:
                            f(u,y+.17,edge-.072,bw,.74,.148,red if mode%2 else "#b8ab99","panel")
                        for sign in (-1,1):
                            f(u+sign*(bw/2-.055),y+.17,edge/2,.11,.95,edge,ivory,"cheek")
                        if closed:
                            window(f,u,y+.97,bw-.19,1.67,edge-.16)
                            for sign in (-1,1):
                                f(u+sign*(bw/2-.04),y+1.1,edge/2,.077,1.76,edge,"#73808a","pane","clear")
                        else:
                            f(u,y+1.15,edge-.03,bw,.072,.077,dark,"rail","alloy")
                            low=.91 if mode%3 else .17
                            for q in range(-5,6):
                                f(u+q*bw/11,y+low,edge-.03,.036,1.15-low,.04,metal,"picket","alloy")
                            if changes and mode==8:f(u,y+1,edge+.07,bw*.82,.24,.25,"#765543","planter")
                        if j==n-1:
                            dormer(mesh,box,x+u,front if street else back,direction,bw,H,edge,paint)
                    win=k*span*(.374 if street else .115)
                    for j in range(1,n):
                        y=3.12+(j-1)*pitch
                        width=1.72 if street else 1.36
                        window(f,win,y+.86,width,1.39)
                        f(win,y+.86,.19,.075,1.39,.06,dark,"divider")
                        f(win,y+.75,.12,width+.22,.088,.32,"#b4afa7","sill")
                        if changes and (j+idx+k)%6<changes:
                            f(win,y+1.65,.21,width+.05,.62,.06,"#dbdbd1","blind")
                        if changes and (j+2*idx-k)%5==0:
                            f(win,y+.22,.19,.8,.42,.42,ivory,"compressor")
                            for q in range(4):f(win,y+.27+q*.087,.415,.44,.03,.033,metal,"grille")
                    # Shop glazing / residential plinth, clear of the stair shaft.
                    if street:
                        start=1.25
                        length=span/2-start
                        center=k*(start+length/2)
                        f(center,2.88,.5,length,.22,1.11,ivory,"lintel")
                        cells=max(3,round(length/1.94))
                        for q in range(cells):
                            v=k*(start+length*(q+.5)/cells)
                            if q==0:
                                window(f,v,.19,length/cells-.2,2.42)
                                f(v,.18,.21,.067,2.42,.09,ivory,"jamb")
                                f(v,0,.49,length/cells,.16,1.04,metal,"step")
                                f(v,2.79,.81,length/cells+.1,.11,1.68,dark,"canopy")
                            else:
                                window(f,v,.54,length/cells-.23,2.04)
                                f(v,2.03,.185,length/cells-.15,.065,.09,ivory,"transom")
                    else:
                        window(f,u,.8,2.1,1.63)
                        window(f,win,.8,1.31,1.63)
                    f(k*(span/2-.15),0,.085,.092,H,.16,metal,"drain")
                if not street:
                    for j in range(n):
                        window(f,0,j*pitch+.92,1.02,1.44)
            box(x+span*.344,H+1.63,z,.58,1.73,.63,metal,"vent stack")
            box(x+span*.344,H+3.36,z,.79,.12,.87,dark,"cowl")


def dormer(mesh,box,x,z,s,bw,h,edge,paint):
    # Cross gable carried into the slope over each balcony stack.
    from .frame_blocks import quad
    a=x-bw/2-.19
    b=x+bw/2+.19
    tip=z+s*(edge+.24)
    end=z-s*2.35
    eave=h+.32
    peak=h+1.1
    for q in (a,b):
        near,far=sorted([tip,end])
        left,right=sorted([q,x])
        low=eave if q<x else peak
        high=peak if q<x else eave
        A,B,C,D=(left,low,near),(right,high,near),(right,high,far),(left,low,far)
        quad(mesh,A,D,C,B,paint)
        quad(mesh,(left,h-.095,near),A,B,(right,h-.095,near),"#ece8df")
        quad(mesh,(left,h-.095,far),(right,h-.095,far),C,D,"#ece8df")
        box(q,h-.095,(near+far)/2,.095,eave-h+.1,far-near,"#655850","verge")
    box(x,h-.16,(tip+end)/2,bw+.42,.12,abs(tip-end),"#625852","soffit")
    box(x,h+.01,tip+s*.013,bw-.09,.25,.07,"#564d46","attic grille")
