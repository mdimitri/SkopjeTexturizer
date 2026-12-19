"""Jane Sandanski 45, metres. Positive Z faces the boulevard."""
import math


STONE="#e9e9de"
IVORY="#f3f0e2"
OLIVE="#9fb678"
DARK="#475641"
METAL="#535959"


def build(width=None,depth=None,levels=None,changes=2,stage=5):
    w=20.6 if width is None else width
    d=22.7 if depth is None else depth
    n=11 if levels is None else levels
    if not (16<=w<=48 and 18<=d<=40 and 5<=n<=25 and 0<=changes<=4 and stage in (2,3,4,5)):
        raise ValueError("outside Jane Sandanski 45 recipe")
    rows=[]
    mesh=dict(xyz=[],colors=[])
    pitch=2.86
    h=pitch*n+.45

    def box(x,y,z,a,b,c,color,tag="wall",finish=None,roll=0):
        assert min(a,b,c)>0,(a,b,c,tag)
        row=[round(v,5) for v in (x,y+b/2,z,a,b,c)]+[color,tag,0,roll,0]
        if finish:row.append({"finish":finish})
        rows.append(row)

    def face(x,z,nx,nz):
        def f(u,y,t,a,b,c,col,tag="wall",finish=None):
            box(x+u*nz+t*nx,y,z-u*nx+t*nz,a if nz else c,b,c if nz else a,col,tag,finish)
        return f

    def window(f,u,y,a,b=1.46,t=0):
        f(u,y-.06,t+.05,a+.13,b+.13,.116,IVORY,"frame")
        f(u,y,t+.13,a,b,.065,"#6b7b84","pane","clear")
        if stage>=3:
            f(u,y-.09,t+.17,a+.18,.083,.32,"#bdbeb5","sill")
            if a>1.17:
                f(u,y,t+.18,.056,b,.058,IVORY,"mullion")
            if b<1.6:f(u,y+b+.06,t+.185,a+.14,.12,.17,"#cccfc3","roller box")

    # Each pair has four corner masses around its own recessed landing strip.
    pairs=1 if w<30 else 2
    span=w/pairs
    slot=min(2.42,span*.116)
    wing=(span-slot)/2
    for m in range(pairs):
        cx=span*(m+.5-pairs/2)
        box(cx,0,0,span,h-.32,d*.225,OLIVE,"waist")
        box(cx,0,-.015*d,slot,h+.50,.61*d,DARK,"landing core")
        if stage>=4:service_link(box,cx,span,slot,d,h)
        for front in (1,-1):
            f=face(cx,front*(.29 if front>0 else .32)*d,0,front)
            for i in range(n):
                y=.45+i*pitch
                if stage>=3 and i==0:
                    f(0,0,.022,slot,2.88,.15,DARK,"portal")
                    for sign in (-1,1):
                        f(sign*slot*.217,.205,.152,slot*.395,2.24,.088,"#394a50","pane","clear")
                        f(sign*.081,1.08,.219,.054,.525,.069,STONE,"pull")
                    f(0,2.83,.922,slot+.005,.136,1.9,METAL,"awning")
                    f(0,.01,1.16,slot,.18,2.38,"#b1b1a9","step")
                    if stage>=4:
                        f(0,.004,2.61,slot,.09,.53,"#a0a297","lower step")
                        f(0,2.52,.146,slot-.26,.211,.085,"#616c70","pane","clear")
                        f(0,2.76,.86,.54,.07,.29,"#fff2cd","light")
                        f(slot*.457,1.24,.178,.114,.238,.124,METAL,"intercom")
                        for sign in (-1,1):
                            u=sign*(slot/2-.068)
                            for t in (.23,2.18):f(u,.19,t,.05,.844,.054,DARK,"handrail leg")
                            f(u,1.02,1.21,.06,.073,2.045,METAL,"handrail","alloy")
                    if stage==5:
                        # Keep a deeper lit reveal entirely within the landing width.
                        f(0,2.77,1.93,slot-.02,.21,.115,OLIVE,"fascia")
                        for sign in (-1,1):
                            u=sign*(slot*.5-.064)
                            f(u,.19,.075,.105,2.61,.14,STONE,"stone jamb")
                            f(sign*.29*slot,.194,.216,.047,2.28,.069,METAL,"sidelight")
                            f(u,2.74,.93,.091,.13,1.81,DARK,"awning support")
                            f(u,.84,1.21,.04,.043,2.0,METAL,"rail")
                        f(0,.188,.77,slot*.67,.02,.66,"#756f64","mat")
                        f(0,.006,(d*.21+2.84)/2,slot,.06,d*.21-2.84,"#b5b4ab","walk")
                    continue
                window(f,0,y+.34,slot-.26,2.1)
                f(0,y,.48,slot,.17,1.0,STONE,"landing")
                f(0,y+1.09,.92,slot,.074,.084,METAL,"landing rail")
                for q in range(-4,5):f(q*slot/10,y+.17,.92,.037,.92,.044,METAL,"picket")
            for s in (-1,1):
                center=cx+s*(wing+slot)/2
                edge=d*(.50 if s<0 else .477) if front>0 else d*(.482 if s<0 else .50)
                inside=.1125*d
                z=front*(edge+inside)/2
                length=edge-inside
                height=h+{(1,-1):.25,(1,1):-.24,(-1,-1):-.36,(-1,1):.02}[front,s]
                box(center,0,z,wing,height,length,STONE,"wing")
                box(center,0,z,wing+.045,.53,length+.045,"#b8b8ac","plinth")
                f=face(center,front*edge,0,front)
                count=max(2,round(wing/4.44))
                for j in range(count):
                    u=front*((j+.5-count/2)*wing*.72/count-s*wing*.064)
                    f(u,.53,.053,1.94,height-.53,.125,"#d4d7c9","reveal")
                    for i in range(n):
                        y=.45+i*pitch
                        window(f,u,y+.88,1.39,t=.11)
                        if stage>=3 and changes and (i+3*j+s+front)%6==0:
                            f(u+.15,y+.275,.32,.72,.44,.47,IVORY,"condenser")
                            for q in range(4):f(u+.14,y+.336+q*.087,.568,.5,.031,.042,METAL,"grille")
                        if changes and (i+3*j+s+front)%7<changes*2:
                            cover=.35+.26*((i+j)%5)
                            f(u,y+2.34-cover,.31,1.44,cover,.06,"#deded7","blind")
                if stage>=4:
                    vents(box,center,z,wing,length,height,front,s)
                    for level in range(2,n,3):
                        f(0,level*pitch+.405,.015,wing,.061,.066,"#c9ccc0","joint")
                    f(-s*front*wing*.393,.48,.073,.087,height-.48,.16,"#9fa597","drain")
                if stage==5:
                    stepped_roof(box,mesh,center,z,wing,length,height,front,s,pairs)
                    # Terminate the inner vertical with a fold under the drain.
                    f(-s*front*wing*.393,.33,.13,.149,.27,.25,METAL,"shoe")
                else:
                    crown(box,mesh,center,z,wing,length,height,front,s,stage,pairs)
                if (m==0 and s<0) or (m==pairs-1 and s>0):
                    side=face(center+s*wing/2,z,s,0)
                    if stage>=3:
                        terraces(side,window,n,pitch,s,front,length,changes,stage)
                        continue
                    balcony=front*s*length*.085
                    for i in range(n):
                        y=.45+i*pitch
                        for q in (-1,1):
                            window(side,length*.354*q,y+.94,1.18)
                        if i==0:
                            window(side,balcony,y+.82,2.04)
                            continue
                        side(balcony,y,.68,2.96,.17,1.38,IVORY,"slab")
                        window(side,balcony,y+.23,2.35,2.12)
                        side(balcony,y+.17,1.30,2.94,.83,.131,OLIVE,"apron")
        for sign in (-1,1):
            if (sign<0 and m==0) or (sign>0 and m==pairs-1):
                side=face(cx+sign*span/2,0,sign,0)
                if stage>=4:
                    side(0,0,.12,d*.218,h-.34,.26,OLIVE,"waist fascia")
                    for i in range(n):
                        y=.45+i*pitch
                        window(side,.35,y+.92,1.33,t=.25)
                        if changes and (i+sign)%3==0:
                            side(-1.48,y+.46,.45,.72,.44,.47,IVORY,"condenser")
                            for q in range(4):side(-1.48,y+.52+q*.087,.69,.49,.032,.044,METAL,"grille")
                        side(0,y+.34,.4,1.95,.104,.42,STONE,"ledge")
                        for k in (-1,1):side(k*.89,y+.44,.536,.04,.861,.042,METAL,"guard")
                        for q in range(3):side(0,y+.72+q*.289,.536,1.89,.042,.044,METAL,"guard")
                else:
                    for i in range(n):window(side,0,.45+i*pitch+.92,1.33)
    rows.append([0,0,0,1,1,1,IVORY,"roofMesh",0,0,0,mesh])
    return rows


def crown(box,mesh,x,z,w,d,h,front,side,stage,pairs):
    # The left street cornice rises towards the stair slot.
    rise=min(w*.146,1.55) if front==1 and side<0 else .23
    if stage>=4 and front==1 and side<0:rise=min(w*.171,1.68)
    extra=.23 if stage<4 or pairs==1 else 0
    a,b=x-w/2-extra,x+w/2+extra
    p,q=z-d/2-.27,z+d/2+.27
    low=h+.20
    high=low+rise
    A,B,C,D=(a,low,p),(b,high,p),(b,high,q),(a,low,q)
    E,F,G,H=(a,h,p),(b,h,p),(b,h,q),(a,h,q)
    for points,col in [((A,D,C,B),"#9e998f" if side<0 else "#bbb3a6"),
                       ((E,F,G,H),IVORY),((E,A,B,F),IVORY),((G,C,D,H),IVORY),
                       ((E,H,D,A),IVORY),((F,B,C,G),IVORY)]:
        u,v,t,r=points
        for pt in (u,v,t,u,t,r):mesh["xyz"].extend(pt)
        mesh["colors"].extend([col,col])
    if stage>=4:
        for edge in (p,q):box(x,h-.16,edge,w+2*extra,.19,.68,OLIVE,'eave')
    for edge in (p,q):
        box(x,(low+high)/2-.13,edge,math.hypot(w+2*extra,rise),.21,.19,DARK,"rake",
            roll=math.atan2(rise,w+2*extra))
    for edge,H in ((a,low),(b,high)):
        box(edge,H-.13,z,.16,.21,q-p,DARK,"cornice")

def terraces(f,window,n,pitch,s,front,length,changes,stage):
    # Grow another service bay on deeper wings without lengthening slabs.
    bay_count=max(1,round(length/8.1))
    spacing=length/bay_count
    for j in range(bay_count):
        center=(j+.5-bay_count/2)*spacing
        bx=center+s*front*spacing*.067
        width=min(3.1,spacing*.356)
        deep=1.36 if front>0 else 1.15
        f(center,0,.056,spacing,n*pitch,.117,STONE if front>0 else "#dedfd5","field")
        for i in range(n):
            y=.45+i*pitch
            for sign in (-1,1):
                u=bx+sign*spacing*.314
                window(f,u,y+.97,min(1.13,spacing*.159),1.42,.12)
            if i==0:
                window(f,bx,y+.77,width-.23,1.67,.12)
                continue
            code=(i*5+s*2+front*6+j)%17
            if stage>=4:code=(code+(i//3)*s+front*j)%17
            if stage==5:
                # The west line is more enclosed. Keep the rust shade on its east counterpart.
                deep=(1.44 if front==1 else 1.22) + (.11 if s==-1 else 0)
                code=(code+(4 if s==1 else -1))%17
            closed=code<changes*2 and not(front>0 and s==1 and i==n-1)
            f(bx,y,deep/2,width,.154,deep,IVORY,"slab")
            f(bx,y+.025,deep,width,.12,.074,METAL,"slab nose")
            window(f,bx-width*.235,y+.227,.78,2.25,.126)
            window(f,bx+width*.175,y+.966,width*.43,1.46,.126)
            f(bx,y+.154,deep-.065,width,.54,.11,IVORY if i%3 else "#b8c5a5","apron")
            for sign in (-1,1):
                f(bx+sign*(width/2-.06),y+.154,deep/2,.116,.87,deep,STONE,"return")
            if closed:
                window(f,bx,y+.76,width-.19,1.92,deep-.15)
                if stage>=4:
                    for side in (-1,1):
                        f(bx+side*width*.244,y+.75,deep+.058,.065,1.93,.063,IVORY,"mullion")
                    if code%2:f(bx,y+2.01,deep+.106,width-.21,.68,.069,"#c4c6bc","blind")
                for sign in (-1,1):
                    f(bx+sign*(width/2-.04),y+.97,deep/2,.085,1.77,deep,"#79878e","pane","clear")
            else:
                f(bx,y+1.12,deep-.02,width,.07,.07,METAL,"rail","alloy")
                for q in range(-5,6):
                    f(bx+q*width/11,y+.69,deep-.02,.041,.44,.049,METAL,"post")
                if stage>=4 and changes and code in (8,11,15):
                    f(bx,y+1.01,deep+.058,width*.69,.21,.23,"#8b6246","planter")
                if changes and front>0 and s==1 and i==n-1:
                    f(bx,y+1.15,deep-.12,width-.14,1.43,.08,"#ab5139","shade")
            if stage==5:
                for hand in (-1,1):
                    edge=bx+hand*(width/2-.06)
                    f(edge,y+1.12,deep/2,.063,.071,deep,METAL,"return rail")
                    f(edge,y+.94,deep*.8,.043,.19,.043,METAL,"bracket")
                    f(edge,y-.075,.47,.12,.17,.77,"#b8bbae","corbel")
                    if closed:
                        f(edge,y+.98,deep*.49,.067,1.76,.063,IVORY,"return post")
                        f(edge,y+2.71,deep/2,.082,.11,deep,IVORY,"head")
                if closed:
                    f(bx,y+2.72,deep,width,.12,.12,IVORY,"head")
                elif changes and front>0 and s==1 and i==n-1:
                    f(bx,y+2.57,deep-.12,width-.085,.17,.21,METAL,"roller")
                elif changes and code%5==1 and i<n-1:
                    f(bx,y+2.33,deep-.12,width-.22,.39,.08,"#d4c491","shade")
                    f(bx,y+2.67,deep-.12,width-.11,.21,.24,METAL,"roller")
                elif changes and code%5==2:
                    u=bx+width*.21
                    f(u,y+.19,deep+.08,.71,.434,.41,IVORY,"condenser")
                    for k in range(4):f(u,y+.26+.079*k,deep+.293,.48,.038,.03,METAL,"grille")
            if i==n-1:f(bx,y+2.72,deep/2,width+.1,.12,deep+.22,METAL,"hood")

def service_link(box,cx,span,slot,d,h):
    # The tile has a raised, offset L in the gap between four roofs.
    zspan=d*.225
    box(cx,h-.32,0,span,.14,zspan,"#a9a69c","waist roof")
    box(cx,h+.50,-d*.015,slot,.13,.61*d,"#bdb5a8","landing cap")
    for s in (-1,1):
        for face in (-1,1):
            box(cx+s*(span+slot)/4,h-.18,face*(zspan/2-.095),(span-slot)/2,
                .28,.16,"#c6c3b4","flashing")
        box(cx+s*(span/2-.07),h-.18,0,.115,.39,zspan,METAL,"fascia")
        box(cx+s*(slot/2-.075),h+.63,-d*.015,.12,.19,.61*d,IVORY,"coping")
    width=min(6.7,span*.334)
    length=zspan-.66
    left=cx-width*.27
    box(left,h-.18,-length*.21,width*.46,1.77,length*.58,"#cfcabe","stair room")
    box(left,h+1.59,-length*.21,width*.46+.19,.18,length*.58+.16,"#9f9b8d","stair cap")
    right=cx+width*.23
    box(right,h-.18,0,width*.54,1.94,length,"#d4d1c5","stair room")
    box(right,h+1.76,0,width*.54+.2,.19,length+.16,"#b9ad9e","stair cap")
    for j in range(4):
        box(right,h+1.015+.125*j,length/2+.047,width*.34,.066,.132,METAL,"louvre")


def vents(box,x,z,wing,length,h,front,side):
    count=2 if front*side<0 else 1
    rise=min(wing*.171,1.68) if front>0 and side<0 else .23
    for i in range(count):
        u=(.34+.09*i)*wing
        y=h+.20+rise*u/wing
        v=z+length*(i-(count-1)/2)*.34
        box(x-wing/2+u,y-.16,v,.58,1.24,.61,"#79786f","stack")
        box(x-wing/2+u,y+1.08,v,.79,.124,.81,METAL,"stack cap")
        box(x-wing/2+u,y-.14,v,.85,.25,.83,"#918f84","collar")

def stepped_roof(box,mesh,x,z,w,d,h,front,side,pairs):
    """Split the four high sheets into upper fields, notches and weathered lower aprons."""
    extra=.22 if pairs==1 else 0
    a,b=x-w/2-extra,x+w/2+extra
    p,q=z-d/2-.27,z+d/2+.27
    rise=min(w*.171,1.68) if front==1 and side<0 else .23

    def patch(x0,x1,z0,z1,col,high=True):
        def height(u):
            return h+.20+rise*(u-a)/(b-a) if high else h+.12
        l,r=height(x0),height(x1)
        A,B,C,D=(x0,l,z0),(x1,r,z0),(x1,r,z1),(x0,l,z1)
        E,F,G,H=(x0,h,z0),(x1,h,z0),(x1,h,z1),(x0,h,z1)
        for points,tint in [((A,D,C,B),col),((E,F,G,H),IVORY),((E,A,B,F),IVORY),
                            ((G,C,D,H),IVORY),((E,H,D,A),IVORY),((F,B,C,G),IVORY)]:
            v1,v2,v3,v4=points
            for pt in (v1,v2,v3,v1,v3,v4):mesh["xyz"].extend(pt)
            mesh["colors"].extend([tint,tint])
        for edge in (z0,z1):
            box((x0+x1)/2,(l+r)/2-.062,edge,math.hypot(x1-x0,r-l),.087,.093,
                DARK if high else "#adac9b","rake",roll=math.atan2(r-l,x1-x0))
        for u,y0 in ((x0,l),(x1,r)):
            box(u,y0-.081,(z0+z1)/2,.094,.11,z1-z0,DARK,"curb")
        if high:
            for i in range(1,5):
                u=x0+(x1-x0)*i/5
                box(u,height(u)-.01,(z0+z1)/2,.035,.038,z1-z0,"#928f81","seam")

    if side<0:
        u=b-w*(.32 if front>0 else .29)
        cut=p+.25*d if front>0 else q-.29*d
        patch(a,u,p,q,"#9f9e98")
        patch(u,b,p,cut,"#747b7c" if front>0 else "#a5a29b",front<0)
        patch(u,b,cut,q,"#a4a39e" if front>0 else "#737779",front>0)
    elif front>0:
        cut=p+.19*d
        patch(a,b,p,cut,"#8d908b",False)
        patch(a,b,cut,q,"#b9aa98")
        box(x,h+.12,(p+cut)/2,w*.37,.12,(cut-p)*.71,"#575952","service hatch")
    else:
        patch(a,b,p,q,"#b7b0a2")
    for edge in (p,q):
        box(x,h-.16,edge,w+2*extra,.19,.68,OLIVE,"eave")
        box(x,h-.26,edge,w+2*extra,.041,.65,IVORY,"soffit")
