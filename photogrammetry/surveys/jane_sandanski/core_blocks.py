"""Paired staggered apartment blocks on ASNOM. Metres, X follows ridge."""
import math
from .frame_blocks import ridge

PLANS={74:("osm_45421428",77.6,20.8,6,-54.7),
       64:("osm_45421432",78.2,21.7,6,-52.3)}


def build(number,width=None,depth=None,levels=None,changes=2,stage=3):
    _,W,D,N,_=PLANS[number]
    w,d,n=width or W,depth or D,levels or N
    if not (42<=w<=124 and 18<=d<=30 and 4<=n<=14 and 0<=changes<=4 and stage in (0,1,2,3,4)):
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
    if stage>=2:
        detailed(box,face,window,mesh,number,w,d,n,changes,h,pitch,s,ivory,brick,dark,stage>=3,stage>=4)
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

def detailed(box,face,window,mesh,num,w,d,n,changes,h,pitch,s,ivory,brick,dark,refined,detail=False):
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
        if refined:rise=3.36 if num==64 else 2.71
        bays={1:[],-1:[]}
        towers=[]
        if not refined:ridge(mesh,box,l,r,z-half-.62,z+half+.62,H,rise,paint,ivory)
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
            top="#a35d57" if num==64 and side<0 else "#ccc6ba" if num==64 else "#96928a"
            capH=H+(1.77 if num==74 else 2.04)
            if refined:
                reach+=.23 if idx%2 else -.09
                towers.append((x,tower(box,shaft,x,front,s,n,pitch,H,reach,red,top,idx,num)))
                if detail:
                    roof=H+(1.42 if num==74 else 1.68)+2.64
                    shaft(0,roof-.02,-1.7,1.52,.244,2.1,metal,"access curb")
                    shaft(0,roof+.21,-1.7,1.69,.13,2.22,top,"access cover")
                    for sign in (-1,1):
                        shaft(sign*1.08,.41,reach+.047,.095,roof-3.2,.084,"#80413b","corner bead")
                    if num==74:
                        shaft(0,H+1.93,reach+.252,1.63,.65,.085,"#453532","head grille")
                        for k in range(5):shaft(0,H+1.94+.127*k,reach+.32,1.65,.045,.089,red,"blade")
                    else:
                        shaft(0,H+1.633,reach+.261,3.54,.195,.116,"#593734","drip")
                        for k in (-1,1):
                            shaft(k*.99,H+.17,reach+.076,.157,1.33,.175,"#a56357","bracket")
            else:
                shaft(0,0,(reach-.35)/2,2.38,capH,reach+.35,red,"shaft")
                shaft(0,capH,reach-3.74,3.54,2.28,7.92,red,"head")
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
                    if refined:
                        u=k*span*((.218,.227,.232,.215)[idx%4] if street else .273)
                        bw=min(2.62 if num==74 else 2.71,span*.144)
                        edge=(1.03 if street else 1.30)+.121*((idx+k+num)%3)
                        bays[direction].append((x+u,bw,edge,idx+k))
                    for j in range(1,n):
                        y=3.12+(j-1)*pitch
                        mode=(idx*5+j*3+k+(num==64)*4+int(street))%13
                        f(u,y,edge/2,bw,.17,edge,ivory,"slab")
                        window(f,u-.49,y+.24,.77,2.16)
                        window(f,u+.46,y+1,.89,1.4)
                        if refined:
                            loggia(f,u,bw,edge,y,j,n,idx,k,num,changes,mode,ivory)
                            continue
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
                    g=f
                    if refined:
                        boundary=abs(u)+(1 if street else -1)*(bw/2+.03)
                        lo,hi=(boundary,span/2) if street else (.86,boundary)
                        t=edge-(.18 if street else .42)
                        f(k*(lo+hi)/2,3.04,t/2,hi-lo-.012,H-3.04,t,ivory,"projecting wall")
                        if street:
                            a,b=1.19,abs(u)-bw/2-.022
                            f(k*(a+b)/2,3.04,t/2,b-a,H-3.04,t,ivory,"recess wall")
                        win=k*(lo+hi)/2
                        g=face(x,(front if street else back)+direction*t,direction)
                    for j in range(1,n):
                        y=3.12+(j-1)*pitch
                        width=1.72 if street else 1.36
                        window(g,win,y+.86,width,1.39)
                        g(win,y+.86,.19,.075,1.39,.06,dark,"divider")
                        g(win,y+.75,.12,width+.22,.088,.32,"#b4afa7","sill")
                        if changes and (j+idx+k)%6<changes:
                            g(win,y+1.65,.21,width+.05,.62,.06,"#dbdbd1","blind")
                        if changes and (j+2*idx-k)%5==0:
                            g(win,y+.22,.19,.8,.42,.42,ivory,"compressor")
                            for q in range(4):g(win,y+.27+q*.087,.415,.44,.03,.033,metal,"grille")
                    # Shop glazing / residential plinth, clear of the stair shaft.
                    if refined and street:
                        shop(f,k,span,idx,num,ivory,detail)
                    elif street:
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
                    if refined:
                        f(k*(span/2-.15),0,.085,.092,3.04,.16,metal,"drain")
                        t=edge-(.18 if street else .42)
                        f(k*(span/2-.15),3.04,(t if street else 0)+.07,.092,H-3.04,.14,metal,"drain")
                    else:f(k*(span/2-.15),0,.085,.092,H,.16,metal,"drain")
                if not street:
                    for j in range(n):
                        window(f,0,j*pitch+.92,1.02,1.44)
            box(x+span*.344,H+1.63,z,.58,1.73,.63,metal,"vent stack")
            box(x+span*.344,H+3.36,z,.79,.12,.87,dark,"cowl")
        if refined:roof_system(mesh,box,l,r,z,half,H,rise,s,paint,bays,towers)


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

def roof_system(mesh,box,l,r,z,half,h,rise,s,paint,bays,towers):
    # Cut both slopes back to the dormer valleys and core walls.
    from .frame_blocks import quad
    overhang=1.49
    depth=half+overhang
    peak=h+rise
    low=h+.16
    def top(a,b,c,d,col,sign):
        if sign>0:quad(mesh,a,b,c,d,col)
        else:quad(mesh,d,c,b,a,col)
    for sign in (-1,1):
        lip=z+sign*depth
        def at(y):
            return lip-sign*depth*(y-low)/(peak-low)
        def panel(a,b,ya,yb):
            if b-a<.0001:return
            top((a,ya,at(ya)),(b,yb,at(yb)),(b,peak,z),(a,peak,z),paint,sign)
        def field(a,b):
            if b-a<.0001:return
            panel(a,b,low,low)
            box((a+b)/2,h+.012,lip,b-a,.16,.18,"#514d47","gutter")
            box((a+b)/2,h-.055,lip-sign*.74,b-a,.086,1.52,"#766959","eave underside")
        cuts=[]
        for x,bw,edge,idx in bays[sign]:
            cuts.append((x-bw/2-.15,x+bw/2+.15,x,edge,idx))
        if sign==s:
            for x,length in towers:
                cuts.append((x-1.77,x+1.77,None,length,0))
        left=l
        for a,b,x,edge,idx in sorted(cuts):
            assert a>=left-.0001 and b<=r+.0001,(a,b,left,r)
            field(left,a)
            left=b
            if x is None:
                # The back wall of the head continues down into the attic.
                height=low+(peak-low)*(overhang+edge)/depth
                panel(a,b,height,height)
                box((a+b)/2,height,at(height),b-a+.13,.15,.29,"#6e6964","head flashing")
                continue
            eave=h+.35
            crest=h+(.94,1.08,1.18)[idx%3]
            tip=lip+sign*(edge+.68-overhang)
            for u,v,hu,hv in ((a,x,eave,crest),(x,b,crest,eave)):
                panel(u,v,hu,hv)
                U,V=(u,hu,at(hu)),(v,hv,at(hv))
                top((u,hu,tip),(v,hv,tip),V,U,"#c6c1b6" if idx%3 else paint,sign)
                # Flashing follows both the valley line and the main slope.
                top((u,hu+.036,at(hu)+sign*.075),(v,hv+.036,at(hv)+sign*.075),
                    (v,hv+.036,at(hv)-sign*.075),(u,hu+.036,at(hu)-sign*.075),"#777571",sign)
                top((u,h-.035,tip),(v,h-.035,tip),(v,hv,tip),(u,hu,tip),"#4c413a",sign)
                box((u+v)/2,(hu+hv)/2-.056,tip,math.hypot(v-u,hv-hu)+.09,.135,.17,
                    "#eee7db","rake",math.atan2(hv-hu,v-u))
            for q in (a,b):
                box(q,h-.04,(tip+at(eave))/2,.09,.39,abs(tip-at(eave)),"#695c53","dormer side")
            box(x,crest-.03,(tip+at(crest))/2,.14,.12,abs(tip-at(crest)),"#726963","dormer ridge")
            box(x,h-.13,(tip+z+sign*half)/2,b-a,.105,edge+.70,"#544e42","soffit")
            box(x,h+.064,tip+sign*.044,b-a-.32,.145,.05,"#302e2e","attic grille")
        field(left,r)
        for q in (l,r):
            # Gable end infill and rake cap.
            A,B,C,D=(q,h,lip),(q,low,lip),(q,peak,z),(q,h,z)
            top(A,B,C,D,"#e5e3d8",sign*(1 if q==l else -1))
            box(q,(low+peak)/2-.04,(lip+z)/2,math.hypot(depth,peak-low),.17,.18,
                "#605d55","rake",math.atan2(-sign*(peak-low),depth),-math.pi/2)
    box((l+r)/2,peak-.053,z,r-l,.16,.26,"#79716b","ridge")

def tower(box,f,x,front,s,n,pitch,h,reach,red,top,idx,num):
    H=h+(1.42 if num==74 else 1.68)
    back=(4.8,4.36,5.15,4.62)[idx%4]
    center=(reach+.24-back)/2
    length=reach+.24+back
    f(0,0,(reach-.30)/2,2.38,H,reach+.30,red,"shaft")
    f(0,h,-back/2,3.54,H-h,back,red,"attic return")
    f(0,H,center,3.54,2.51,length,red,"head")
    f(0,H-.084,center,3.55,.09,length+.05,"#663d39","head soffit")
    f(0,H+2.51,center,3.69,.13,length+.19,top,"cap")
    for k in (-1,1):
        f(k*1.79,H+2.63,center,.095,.105,length+.16,"#625456","coping","alloy")
        f(0,H+2.63,center+k*(length/2+.033),3.55,.105,.091,"#625456","coping","alloy")
        f(k*1.135,.19,reach+.024,.037,H-.19,.06,"#6c413f","joint")
        for j in range(1,n):
            y=(j-.5)*pitch+.71
            box(x+k*1.20,y,front+s*(reach-.85),.098,1.88,.62,"#523934","stair recess")
            box(x+k*1.27,y+.09,front+s*(reach-.85),.07,1.67,.47,"#52626c","pane",finish="clear")
            box(x+k*1.29,y+.93,front+s*(reach-.85),.083,.062,.5,"#bab5a6","transom")
        for j in range(4):
            box(x+k*1.798,H+.81+j*.15,front+s*.49,.105,.076,1.18,"#514747","louvre")
    for j in range(1,n):
        f(0,3.12+(j-1)*pitch,reach+.014,2.3,.028,.03,"#784843","panel seam")
    f(0,.01,reach+.033,2.41,.4,.07,"#684441","plinth")
    return back


def shop(f,k,span,idx,num,ivory,detail=False):
    start=1.27
    length=span/2-start
    center=k*(start+length/2)
    finish=("#e1e0d7","#c4c0af","#b1b8ae")[(idx+k+num)%3]
    f(center,2.87,.50,length,.24,1.15,ivory,"lintel")
    count=max(3,round(length/2.05))
    cell=length/count
    # Stagger the doors between shops. Keep the entrance back from the display glass.
    door=(count-1 if k==1 and idx%2 else 0)
    if num==64 and k<0:door=1
    for j in range(count):
        u=k*(start+cell*(j+.5))
        if j==door:
            f(u,.15,.07,cell-.05,2.59,.16,"#403c37","portal")
            for sign in (-1,1):
                f(u+sign*cell*.237,.21,.17,cell*.438,2.04,.062,"#455355","pane","clear")
                f(u+sign*.087,.96,.248,.041,.59,.074,ivory,"pull","alloy")
                f(u+sign*(cell/2-.053),.16,.41,.105,2.6,.83,finish,"door reveal")
            f(u,.16,.212,.064,2.11,.061,finish,"jamb")
            f(u,2.35,.17,cell-.25,.32,.067,"#718081","pane","clear")
            f(u,0,.62,cell,.16,1.28,"#a4a19b","step")
            f(u,2.72,.88,cell+.16,.119,1.8,"#82796a","canopy")
            f(u,2.66,.86,.54,.07,.19,"#ffe5bc","light")
            if detail:
                for side in (-1,1):
                    for y in (.995,1.496):f(u+side*.087,y,.208,.052,.054,.097,ivory,"pull fixing")
                f(u,2.70,1.758,cell+.18,.176,.105,"#7c483f" if num==74 else "#62584c","visor")
                if num==64:
                    f(u+k*(cell/2-.056),1.04,.862,.111,.31,.095,"#494a44","intercom")
                else:
                    f(u,.183,.199,cell-.19,.158,.092,finish,"kick plate")
        else:
            sill=.46 if num==74 else .71
            f(u,0,.34,cell,sill,.69,"#aa9787","stall riser")
            f(u,sill,.34,cell,2.76-sill,.68,finish,"shop surround")
            f(u,sill+.08,.73,cell-.139,2.02-sill,.11,"#566864" if idx%2 else "#708488","pane","clear")
            f(u,2.2,.73,cell-.139,.48,.11,"#889592","pane","clear")
            if j%2:f(u,sill,.8,.059,2.12-sill,.04,finish,"shop mullion")


def loggia(f,u,bw,edge,y,j,n,idx,k,num,changes,mode,ivory):
    closed=mode<changes*2
    if num==74 and idx==1 and k==1:
        closed=changes>0 and j<n-2
    paint=("#996451","#b78872","#c2b9a3","#a3755b")[(j+k+idx)%4]
    f(u,y+.16,edge-.056,bw,.51,.12,paint,"brick apron")
    for sign in (-1,1):
        f(u+sign*(bw/2-.047),y+.16,edge/2,.095,.96,edge,ivory,"return")
    if closed:
        f(u,y+.66,edge-.095,bw,.33,.16,paint,"infill")
        for q in range(3):
            f(u+(q-1)*bw*.31,y+1,edge-.119,bw*.30,1.66,.079,"#72818a","pane","clear")
        for q in (-1.5,-.5,.5,1.5):
            f(u+q*bw*.31,y+.98,edge-.047,.062,1.76,.08,ivory,"mullion")
        f(u,y+2.64,edge-.066,bw,.12,.19,ivory,"head rail")
        if changes and mode%2:
            f(u,y+1.57,edge+.02,bw-.11,1.14,.083,"#d4caba","shutter")
        for sign in (-1,1):
            f(u+sign*(bw/2-.044),y+.99,edge/2,.087,1.76,edge,"#73838a","pane","clear")
    else:
        f(u,y+1.13,edge-.03,bw,.075,.09,"#d2d2c8","rail","alloy")
        for q in range(-4,5):
            f(u+q*bw/9,y+.67,edge-.03,.041,.46,.05,"#6d6963","picket","alloy")
        if changes and mode%3==0:
            f(u,y+1,edge+.056,bw*.72,.21,.21,"#835844","planter")
        if changes and (mode==8 or (idx==1 and j==n-1 and k==1)):
            for q in range(6):
                f(u,y+2.61-q*.066,edge*(q+.5)/6,bw-.14,.089,edge/6+.04,"#e4decb","awning")
