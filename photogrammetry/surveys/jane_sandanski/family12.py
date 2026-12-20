"""Jane Sandanski 51 and 47. Local +Z boulevard. Metres."""
import math

PLANS={51:("osm_127328366",18.16,17.66,6,34),47:("osm_127328370",17.13,19.44,6,34.8)}
VIEWS={51:[22,3,0],47:[0,8,5]}


def build(number,width=None,depth=None,levels=None,changes=2,stage=4):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not (14<=w<=48 and 14<=d<=40 and 3<=n<=18 and 0<=changes<=4 and stage in range(6)):
        raise ValueError("outside family 12 recipe limits")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    warm,stone,green,trim,cream="#e9e5d7","#c1beb2","#a4b689","#536546","#f1eee0"
    pitch=2.86
    h=3.28+(n-1)*pitch
    def box(x,y,z,a,b,c,color,tag="wall",finish=None,roll=0):
        assert min(a,b,c)>0,(a,b,c,tag)
        row=[round(v,5) for v in (x,y+b/2,z,a,b,c)]+[color,tag,0,roll,0]
        if finish:row.append({"finish":finish})
        rows.append(row)
    def quad(A,B,C,D,color):
        for v in (A,B,C,A,C,D):mesh['xyz'].extend(v)
        mesh['colors'].extend([color,color])
    def face(x,z,nx,nz):
        def f(u,y,t,a,b,c,color,tag="wall",finish=None):
            box(x+nz*u+nx*t,y,z-nx*u+nz*t,a if nz else c,b,c if nz else a,color,tag,finish)
        return f
    def pane(f,u,y,a,b=1.5,t=0):
        f(u,y-.052,t+.055,a+.11,b+.105,.121,cream,"frame")
        if stage==5 and a>1.3:
            f(u,y+b+.064,t+.129,a+.18,.115,.271,cream,"roller box")
            if a>1.7 and b<2.1:
                f(u,y+b*.76,t+.181,a,.053,.064,cream,"transom")
        tint=("#52636c","#7c8790","#52636e","#83919b")[(number+int(y/pitch)+round(u))%4]
        f(u,y,t+.132,a,b,.056,tint if stage==5 else "#64727c","pane","clear")
        if stage>=2:
            f(u,y,t+.173,.061,b,.043,cream,"mullion")
            f(u,y-.124,t+.133,a+.23,.079,.31,stone,"sill")

    def shed(l,r,a,b,H,left,right,paint):
        A,B,C,D=(l,H,a),(r,H,a),(r,H,b),(l,H,b)
        E,F,G,J=(l,H+left,a),(r,H+right,a),(r,H+right,b),(l,H+left,b)
        quad(E,J,G,F,paint)
        quad(A,B,C,D,stone)
        for pts in ((A,E,F,B),(D,C,G,J),(A,D,J,E),(B,F,G,C)):
            quad(*pts,warm)
        for z in (a,b):
            box((l+r)/2,H+(left+right)/2-.185,z,math.hypot(r-l,right-left)+.1,.23,.17,
                trim,"verge","alloy",math.atan2(right-left,r-l))
    front=d/2-1.42
    back=-d/2
    count=max(1,int(w/14))
    span=w/count
    # Ground floor inset, recessed landings and oriel pairs
    box(0,0,(back+front)/2,w,3.28,front-back,stone)
    box(0,3.28,(back+front)/2,w,h-3.28,front-back,warm)
    def terrace(f,u,y,size,out,closed):
        f(u,y,out/2,size,.19,out,cream,"slab")
        if stage>=2 and not closed:
            f(u,y+.19,out-.068,size,.22,.11,stone,"kick")
        if stage>=4 and not closed:
            for k in (-1,1):
                for i in range(1,4):
                    f(u+k*(size/2-.05),y+.19,out*i/4,.04,.97,.04,trim,"picket")
                f(u+k*(size/2-.19),y-.11,out*.27,.1,.11,out*.56,stone,"bracket")
            if y<h-2*pitch and changes and (int(y)+number)%5<changes:
                f(u,y+.86,out+.04,size*.62,.24,.21,"#92644d","planter")
        if closed:
            if stage>=3:
                for edge in (-1,1):
                    f(u+edge*(size/2-.055),y+.19,out/2,.11,2.61,out,cream,"cheek")
                f(u,y+2.80,out/2,size,.06,out,stone,"lintel")
            f(u,y+.19,out-.08,size,.83,.15,stone)
            pane(f,u,y+1.02,size-.15,1.73,out-.15)
        else:
            for t in (.26,1.16):
                f(u,y+t,out-.05,size,.07,.07,trim,"rail","alloy")
                for sign in (-1,1):
                    f(u+sign*(size/2-.05),y+t,out/2,.065,.07,out,trim,"rail","alloy")
            for j in range(6):
                f(u+(j/5-.5)*(size-.1),y+.19,out-.05,.055,1,.05,trim,"rail")
    for m in range(count):
        cx=span*(m+.5-count/2)
        f=face(cx,front,0,1)
        rear=face(cx,back,0,-1)
        central=.34*span
        wing=(span-central)/2
        mid=(span+central)/4
        f(0,.1,.07,2.1,2.75,.16,trim,"entry")
        pane(f,0,.26,1.72,2.25,.16)
        f(0,2.94,.88,3.52,.21,1.8,trim,"canopy")
        if stage>=3:
            # Raised threshold, canopy ties and a pair of glazed returns
            for j in range(2):
                f(0,j*.103,.98-.1*j,3.55-j*.18,.103,2-.22*j,stone,"step")
            for edge in (-1,1):
                f(edge*1.56,.206,.86,.12,2.74,1.67,trim,"jamb")
                f(edge*1.56,.38,.96,.14,2.31,1.33,"#59716f","pane","clear")
                f(edge*.125,1.03,.39,.043,.55,.084,trim,"handle")
                if stage>=4:
                    for rail_y in (1.05,1.51):
                        f(edge*.125,rail_y,.337,.043,.05,.134,trim,"handle pin")
                f(edge*1.21,2.19,.062,.27,.15,.13,"#ffe7b0","light")
                for k in range(5):
                    f(edge*2.15,.42+k*.4,.116,.65,.182,.238,"#856450","screen")
            f(0,2.84,.93,3.25,.1,1.78,"#825945","soffit")
            if stage>=4:
                for edge in (-1,1):
                    f(edge*1.56,1.22,.93,.16,.07,1.41,trim,"transom")
                    f(edge*1.56,2.17,.93,.16,.07,1.41,trim,"transom")
                    f(edge*.93,.2,.3,.12,2.42,.19,trim,"frame")
                    f(edge*1.14,.86,.078,.33,.6,.16,stone,"intercom")
                    for i in range(4):
                        f(edge*1.14,.9+i*.128,.17,.21,.035,.03,trim,"switch")
                f(0,2.18,.37,1.77,.079,.12,trim,"transom")
                if number==51:
                    for side_sign in (-1,1):
                        for edge in (-1,1):
                            f(side_sign*mid+edge*1.22,.28,.13,.09,.75,.28,trim,"screen post")
                        for i in range(7):
                            f(side_sign*mid,.32+.1*i,.32,2.57,.078,.15,"#774734","slat")
                if number==47:
                    f(0,3.1,1.04,3.82,.15,2.11,cream,"canopy")
            rear(0,0,.7,1.84,2.55,.18,trim,"entry")
            pane(rear,0,.08,1.54,2.14,.79)
            rear(0,2.58,1.2,2.36,.16,1.27,trim,"canopy")
        for sign in (-1,1):
            pane(f,mid*sign,.88,2.18,1.65)
            pane(rear,mid*sign,.88,2.18,1.65)
            if stage:
                f(mid*sign,h-2*pitch,.64,wing,2*pitch,1.28,cream)
                f(mid*sign,h-.12,.78,wing+.14,.84 if stage>=3 else .7,1.65,trim,"fascia")
        if not stage:
            f(0,h,0,span,.5,.21,trim,"fascia")
        for j in range(1,n):
            y=3.28+(j-1)*pitch
            pane(f,-central*.29,y+.8,.86)
            if stage>=3 and j<n-2:
                pane(f,central*.14,y+.73,min(central*.35,2.35),1.71)
            else:
                pane(f,central*.14,y+.38,min(central*.35,2.35) if stage>=3 else central*.35,2.06)
            if stage>=3:
                if j>=n-2:
                    terrace(f,.14*central,y,central*.42,.65,False)
                if changes and (j*2+number)%6<changes:
                    f(-central*.159,y+.21,.21,.71,.46,.43,cream,"ac")
                    for k in range(4):
                        f(-central*.159,y+.26+.094*k,.429,.52,.034,.027,trim,"grille")
            for sign in (-1,1):
                u=sign*mid
                top=stage and j>=n-2
                t=1.28 if top else 0
                pane(f,u+sign*wing*.175,y+.85,min(2.12,wing*.39),1.46,t)
                door=u-sign*wing*.235
                pane(f,door,y+.22,min(wing*.32,2.15) if stage>=3 else wing*.32,2.18,t)
                if stage>=2 and changes and (j*5+number+sign*2)%7<=changes:
                    drop=.45+((j*number+sign)%3)*.41
                    f(u+sign*wing*.175,y+2.31-drop,t+.231,min(2.12,wing*.39)+.08,drop,.055,"#e1dfd4","shutter")
                if stage:
                    out=(1.34 if sign<0 else .81) if not top else (.72 if sign<0 else .44)
                    if stage>=3:
                        if sign<0:
                            out=.98 if top else 1.34
                            if j==n-1:
                                f(door,h-.14,t+out/2,min(wing*.44,3.0),.2,out+.18,cream,"lintel")
                        if number==47 and sign>0 and j==n-1 and changes:
                            # Canvas sunshade and narrow stripes
                            a=min(2.12,wing*.39)+.27
                            for b in range(12):
                                z0,z1=front+t+.10,front+t+.84
                                x=cx+u+sign*wing*.175+a*(b/12-.5)
                                tone="#d3b479" if b%2 else "#f0e2b9"
                                quad((x,y+2.58,z0),(x,y+1.35,z1),(x+a/12,y+1.35,z1),(x+a/12,y+2.58,z0),tone)
                                box(x+a/24,y+1.22,z1,a/12,.13,.06,tone,"valance")
                    if stage>=4:
                        if changes and number==51 and j==n-1 and sign>0:
                            f(door,y+1.3,t+.26,wing*.32,1.11,.07,"#e1e0cf","shutter")
                        if sign<0 and top and number==47:
                            f(door,y+2.42,t+.49,wing*.4,.11,.99,"#b69c72","shade")
                        if j==n-1 and sign>0:
                            f(door,y+2.75,t+.29,wing*.44,.11,.66,trim,"hood")
                    terrace(face(cx,front+t,0,1),door,y,min(wing*.44,3.0) if stage>=3 else wing*.44,out,
                            j<n-2 and (j+number+sign*2)%7<changes)
                if stage==5:
                    if changes and number==51 and sign>0 and j==n-2:
                        f(door,y+1.79,t+.225,min(wing*.32,2.15),.62,.077,"#d4d7cb","shutter")
                    if number==47 and sign>0 and j==n-1 and changes:
                        for k in (-1,1):
                            offset=min(2.12,wing*.39)/2+.084
                            f(u+sign*wing*.175+k*offset,y+1.29,t+.45,.047,.076,.93,trim,"stay")
                        f(u+sign*wing*.175,y+2.55,t+.11,min(2.12,wing*.39)+.36,.137,.24,trim,"housing")
                    if changes and (j*7+number+sign)%9<changes:
                        rear(u,y+1.77,.223,2.03,.568,.072,"#dfddd2","shutter")
                pane(rear,u,y+.8,1.92)
            pane(rear,0,y+.61,1.65,1.5,.64 if stage>=2 else 0)
        if stage:
            f(0,h-.09,.06,central,.56,.27,trim,"fascia")
        if stage<2:
            box(cx,h,(back+front)/2,span,.28,front-back,green,"roof")
        else:
            # Three roof fields. High edges flank a recessed strip. Rear cap crosses the valley.
            l,r=cx-span/2,cx+span/2
            valley=cx+(-.042 if number==47 else -.06)*span
            line=back+min(4.5,.25*d)
            roof="#c6bdab" if number==47 else "#d7d2c5"
            if stage>=4:
                # The left wing has a separate pale front panel and a transverse flashing.
                seam=front-(3.4 if number==47 else 3.02)
                shed(l,valley,line,seam,h,1.15,.42,roof)
                shed(l,valley,seam,front,h,.82,.39,"#ded8c9")
                box((l+valley)/2,h+.72,seam,valley-l,.15,.22,trim,"joint","alloy",
                    math.atan2(-.73,valley-l))
                box((r+valley)/2,h+.69,line,r-valley,.17,.24,trim,"joint","alloy",
                    math.atan2(.76,r-valley))
                for edge in (-1,1):
                    box(cx+.01*span+edge*.18*span,h+.54,(back+line)/2,.18,.18,line-back,trim,"curb")
                box(valley,h+.49,front-.24,.34,.15,.49,trim,"scupper")
            else:
                shed(l,valley,line,front,h,.99 if stage>=3 else 1.63,.37,roof)
            shed(valley,r,line,front,h,.38,1.14 if stage>=3 else 1.82,roof)
            shed(l,r,back,line,h,.64,.59,stone)
            if stage>=3:
                box(valley,h+.4,(line+front)/2,.26,.055,front-line,trim,"valley")
                for x in (l+.08,r-.08):
                    box(x,h+.5,(line+front)/2,.15,.6,front-line,trim,"verge")
                f(-central*.46,0,.065,.09,h,.14,trim,"drain")
                rear(-central*.34,0,.065,.11,h,.14,trim,"drain")
            for sign in (-1,1):
                f(mid*sign,h-.01,.64,wing,.45,1.28,stone,"roof")
                if stage>=3:
                    f(mid*sign,h+.72,.65,wing+.14,.105,1.34,roof,"roof")
                else:
                    f(mid*sign,h+.42,.65,wing+.14,.105,1.34,roof,"roof")
            shed(cx-.17*span,cx+.19*span,back+.27,line+.26,h+.57,1.45,1.75,roof)
            for sign in (-1,1):
                x=cx+sign*span*.265
                z=front-d*(.54 if sign==1 else .27)
                box(x,h,z,.56,2.18,.74,stone,"vent")
                box(x,h+2.18,z,.72,.14,.9,trim,"vent")
                if stage==5:
                    box(x,h+2.025,z,.64,.15,.81,cream,"flue collar")
                    box(x,h+.68,z,.79,.235,.97,trim,"boot")
            for j in range(3):
                rear(0,h+.91+j*.22,-.23,1.23,.085,.14,trim,"vent")
            rear(0,0,.32,central*.62,h,.64,stone,"core")
            rear(0,h,.32,central*.63,.35,.74,trim,"roof")
    for sign in (-1,1):
        side=face(sign*w/2,back,sign,0)
        if stage==5:
            reach=5.1 if number==51 else 6.42
            side(-sign*(d-.14-reach/2),h-.136,.043,reach,.51,.18,trim,"fascia return")
            side(-sign*(d-1.6),.07,.059,.084,h-.12,.129,trim,"leader")
            for z0 in (2.27,5.88):
                side(-sign*z0,.0,.061,.14,h,.148,stone,"joint")
        for j in range(1,n):
            y=3.28+(j-1)*pitch
            stacks=max(1,round((d-6)/10))
            for index in range(stacks):
                u=-sign*(4.2+index*((d-12)/max(1,stacks-1) if stage>=3 else 9))
                pane(side,u,y+.23,1.87,2.18)
                if stage:
                    terrace(side,u,y,2.65,1.14,stage==5 and changes and (j+sign+index*3+number)%9<changes and j<n-1)
                    if stage==5 and number==47 and j==n-2:
                        side(u,y+2.66,.594,2.73,.14,1.23,trim,"hood")
                if stage>=2 and j==n-1 and (stage>=3 or index==stacks-1):
                    side(u,y+2.76,.69,3.04,.16,1.51,trim,"canopy")
            if stage>=4 and changes and j%5==1:
                side(-sign*2.35,y+.5,.2,.73,.47,.42,cream,"condenser")
                for k in range(5):
                    side(-sign*2.35,y+.54+k*.083,.419,.53,.031,.034,trim,"grille")
            if stage>=3 and j==1:
                side(-sign*4.2,.7,.095,2.1,1.57,.22,trim,"screen")
                for k in range(6):
                    side(-sign*4.2,.73+k*.26,.23,2.16,.11,.14,stone,"louvre")
            if sign<0:pane(side,sign*(5.2-d),y+.8,1.1)
    if mesh['xyz']:rows.append([0,0,0,1,1,1,cream,'roofMesh',0,0,0,mesh])
    return rows
