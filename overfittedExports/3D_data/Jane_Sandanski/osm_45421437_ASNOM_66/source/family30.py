"""ASNOM low-rise sites and the separate utility building by the church."""
import math

HALL,OFFICE,LODGE,UTILITY=45421437,1458613879,1167130531,1360423594
PLANS={HALL:("osm_45421437",45.61,20.22,3,37.22),
       OFFICE:("osm_1458613879",20.16,13.3,2,218.72),
       LODGE:("osm_1167130531",16.61,12.21,1,218.2),
       UTILITY:("osm_1360423594",11.68,9.04,1,129.36)}
LABELS={HALL:"ASNOM 66",OFFICE:"ASNOM 74\u0411",LODGE:"ASNOM 64\u0411",UTILITY:"Service building / osm_1360423594"}
VIEWS={HALL:[5,1,7],OFFICE:[6,5,7],LODGE:[3,0,2],UTILITY:[0,1,4]}
P=3.12
IVORY,WHITE,STONE,IRON="#ebe7db","#f4f1e8","#b2aa9e","#4b514c"
PEACH,RED,GREEN="#db926b","#925252","#566854"


def closeups(num,w,d,n):
    x={HALL:w*.179,OFFICE:-w*.094,LODGE:w*.14,UTILITY:0}[num]
    h=n*P
    reach=max(10,w*.48)
    return [[x,1.93,d*.5+12,0,2,43],[x-2.9,max(1.7,h*.56),d*.5+9,0,0,47],
            [reach*.62,h+reach,reach*.92,-35,-42,58],[-reach*.52,h+reach*.78,-reach,153,-38,58]]


def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not (7.5<=w<=96 and 7<=d<=42 and 1<=n<=12 and 0<=changes<=4 and stage in range(6)):
        raise ValueError("outside family 30 limits")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    def box(x,y,z,a,b,c,color,tag="wall",finish=None,roll=0,yaw=0):
        assert min(a,b,c)>0,(a,b,c,tag)
        row=[round(v,5) for v in (x,y+b/2,z,a,b,c)]+[color,tag,0,roll,yaw]
        if finish:row.append({"finish":finish})
        rows.append(row)
    def face(x,z,nx,nz):
        def f(u,y,t,a,b,c,color,tag="wall",finish=None):
            box(x+nz*u+nx*t,y,z-nx*u+nz*t,a if nz else c,b,c if nz else a,color,tag,finish)
        return f
    def pane(f,u,y,a,b=1.48,t=0):
        f(u,y-.047,t+.043,a+.13,b+.094,.102,WHITE,"frame")
        f(u,y,t+.109,a,b,.056,"#627078","pane","clear")


    def condenser(f,u,y,size=.91):
        f(u,y,.157,size,.536,.375,"#dbd9cc","condenser")
        f(u-size*.112,y+.051,.35,size*.618,.437,.046,IRON,"grille")
        for j in range(7):
            f(u-size*.112,y+.082+j*.057,.383,size*.618,.017,.025,STONE,"grille")
        for s in (-1,1):
            f(u+s*size*.34,y-.051,.163,.067,.068,.37,IRON,"bracket")
    def glazing(f,u,y,a,b,frame=IRON,glass="#667378",entry=False,bars=0,split=.64):
        f(u,y,.037,a,b,.09,frame,"frame")
        f(u,y+.062,.091,a-.12,b-.124,.058,glass,"pane","clear")
        for j in range(bars):
            f(u+a*((j+1)/(bars+1)-.5),y,.128,.057,b,.041,frame,"mullion")
        if split:f(u,y+b*split,.128,a,.066,.038,frame,"transom")
        if entry:
            f(u,y,.15,a,.12,.3,STONE,"threshold")
            for sign in (-1,1):
                f(u+sign*.109,y+.91,.145,.036,.375,.08,"#d4c9a5","pull")
    def quad(a,b,c,e,tint):
        for p in (a,b,c,a,c,e):mesh["xyz"].extend(p)
        mesh["colors"].extend([tint,tint])
    def fold(x,z,a,h,b,tint,rise,along_z=False,jump=0):
        # Paired sealed roof halves. A higher lip on the second half
        # forms the short vertical flashing visible over the end wall.
        trim=cap if number==UTILITY else "#afa696"
        if along_z:a,b=b,a
        for sign in (-1,1):
            H=h+rise+(jump if sign>0 else 0)
            lo=-a*.5*sign
            hi=-lo
            v=sign*b*.5
            def p(u,y,v):
                return (x+v,y,z-u) if along_z else (x+u,y,z+v)
            A,B,C,D=p(lo,H,0),p(lo,h+.19,v),p(hi,h+.19,v),p(hi,H,0)
            E,F,G,J=p(lo,h-.11,0),p(lo,h-.11,v),p(hi,h-.11,v),p(hi,h-.11,0)
            quad(A,B,C,D,tint)
            quad(E,J,G,F,trim)
            quad(E,F,B,A,trim)
            quad(F,G,C,B,trim)
            quad(G,J,D,C,trim)
            quad(J,E,A,D,trim)
        box(x,h+rise+jump-.064,z,.121 if along_z else a,.111,a if along_z else .121,STONE,"ridge")
    def finalize():
        if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
        return rows
    def hip(x,z,a,h,b,rise,tint):
        # Four joined slopes spanning a low, horizontal ridge.
        def tri(A,B,C):
            for point in (A,B,C):mesh["xyz"].extend(point)
            mesh["colors"].append(tint)
        run=max(a*.164,a*.5-b*.438)
        y=h+.144
        L,R=x-a/2,x+a/2
        B,F=z-b/2,z+b/2
        p,q=(x-run,h+rise,z),(x+run,h+rise,z)
        quad(p,(L,y,F),(R,y,F),q,tint)
        quad(q,(R,y,B),(L,y,B),p,tint)
        tri((L,y,F),p,(L,y,B))
        tri((R,y,B),q,(R,y,F))
        box(x,h-.087,z,a,.232,b,"#887464","fascia")
        box(x,h+rise-.063,z,2*run,.137,.139,tint,"ridge")


    color={HALL:"#dedcd3",OFFICE:"#9ea98a",LODGE:"#e1ddc2",UTILITY:"#e5dfd7"}[number]
    cap={HALL:"#acafb4",OFFICE:"#a96553",LODGE:"#a29989",UTILITY:"#874d45"}[number]
    h=n*P
    if stage>=2:
        # X sections share boundaries. The sign of Z is toward the
        # street, so a shorter positive limit sets a bay back.
        if number==HALL:
            count=max(1,round(w/22))
            weights=[.64]+[v for i in range(count) for v in (1.,.345 if i<count-1 else .691)]
            strips=[(wt/sum(weights),.5 if i%2 else .41,.5 if i%2 else .394)
                    for i,wt in enumerate(weights)]
        elif number==OFFICE:
            strips=[(.806,.497,.5),(.194,.158,.5)]
        elif number==LODGE:
            strips=[(.256,.194,.5),(.536,.388,.5),(.208,.517,.382)]
        else:
            strips=[(.253,.34,.22),(.433,.484,.5),(.314,.411,.195)]
        x0=-w*.5
        for i,(ratio,front,back) in enumerate(strips):
            a=ratio*w
            x=x0+a*.5
            x0+=a
            z=(front-back)*d*.5
            b=(front+back)*d
            tint=color
            levels=n
            H=h
            if number==HALL:
                top=n>1
                levels=max(1,n-1)
                H=levels*P+(.5 if i%2 else 0)
                recess=min(2.94,d*.19) if top and i==0 else .63 if top else 0
                cut=min(2.4,a*.286) if stage>=5 and i==len(strips)-1 and top else 0
                box(x-cut*.5,0,z-recess/2,a-cut,P if top else H,b-recess,"#aca497")
                if top:
                    box(x,P,z,a,H-P if levels>1 else .34,b,tint)
                    box(x,H,z,a,2.1,b,cap,"crown")
                    H+=2.1
                if i==0 and top:
                    for side in (-1,1):
                        box(x+side*a*.427,0,front*d-.43,.31,P,.33,IVORY,"column")
            else:
                recess=0
                if number==UTILITY:
                    H+=(.153,.64,.24)[i]
                    if not i:tint="#6a5a58"
                if number==LODGE:H+=.52 if i==1 else 0
                if number==OFFICE and i==1:tint="#64765b"
                if stage>=5 and number==OFFICE and i==0 and n>1:
                    recess=.658
                    box(x,0,z-recess/2,a,P,b-recess,tint)
                    box(x,P,z,a,H-P,b,tint)
                    box(x,P-.284,front*d-.311,a,.3,.75,"#7c8868","spandrel")
                else:
                    box(x,0,z,a,H,b,tint)
            if stage<3:
                box(x,H,z,a,.193,b+.45,cap,"roof")
            elif number==HALL:
                rise=.19+b*.032
                fold(x,z,a,H,b+.5,cap,rise)
                if i%2:
                    for side in (-1,1):
                        X=x+side*a*.145
                        Z=z-b*.196
                        span=min(1.28,a*.19,b*.19)
                        box(X,H,Z,span,rise+.12,span,IRON,"skylight")
                        box(X,H+rise+.12,Z,span*.92,.096,span*.92,"#dbe1db","pane","clear")
            elif number==OFFICE:
                hip(x,z,a+.44,H,b+.52,.165+min(a,b)*(.077 if i else .135),cap)
            elif number==LODGE:
                if i==0:
                    hip(x,z,a+.41,H,b+.35,.2+min(b,a)*.225,cap)
                elif i==1:
                    hip(x,z,a+.45,H,b+.45,.2+min(a,b)*.227,"#847b70")
                    fold(x+a*.1,z+.356*b,a*.527,H,b*.526,cap,.18+min(a,b)*.145,True)
                else:
                    fold(x,z,a+.45,H,b+.45,"#776f68",.22+min(a,b)*.346,True)
            else:
                if i==1 and stage>=4:
                    # Wedge closes the end walls beneath the asymmetric fall.
                    def wedge(y,tint,top):
                        def pts(U,V,T):
                            return (x+U*(a/2+.084),H+y+(.068*a if U==1 and T else 0)+top*T,z+V*(b/2+.181))
                        for U in (-1,1):
                            quad(pts(U,-U,0),pts(U,-U,1),pts(U,U,1),pts(U,U,0),tint)
                            quad(pts(U,U,0),pts(U,U,1),pts(-U,U,1),pts(-U,U,0),tint)
                        quad(pts(-1,-1,1),pts(-1,1,1),pts(1,1,1),pts(1,-1,1),cap)
                    wedge(-.095,IVORY,.172)
                    if stage>=5:
                        box(x,H+.013+a*.034,z,(a+.2)*math.hypot(1,.068),.132,b+.42,cap,"fascia",roll=math.atan(.068))
                    else:
                        box(x,H+.021,z,a+.18,.115,b+.381,cap,"fascia")
                elif i==1:
                    # Single continuous fall rising toward the narrow annex.
                    slope=.078
                    roll=math.degrees(math.atan(slope))
                    box(x,H-.079,z,a,.08+a*slope/2,b,"#e3ddd2","crown")
                    box(x,H-.04+a*slope/2,z,(a+.18)*math.hypot(1,slope),.206,b+.4,cap,"roof",roll=roll)
                else:
                    fold(x,z,a+.21,H,b+.38,cap,.19+a*(.115 if i else .052),True)
            if stage>=5:
                frontwall=face(x,front*d,0,1)
                f=frontwall
                if number==HALL and top:
                    f(0,H-2.161,.196,a,2.161,.438,cap,"crown")
                    last=i==len(strips)-1
                    ribs=max(3,round(a/.219))
                    for r in range(ribs):
                        f((r+.5-ribs/2)*a/ribs,H-2.128,.435,.047,2.102,.058,"#c0c5ca","rib")
                    f(0,H-.077,.464,a,.128,.116,"#858e92","flashing")
                    if last:
                        for k in range(3):
                            vent=face(x,front*d+.46,0,1)
                            glazing(vent,k*a*.134-a*.423,H-.791,min(a*.104,.688),.527,IRON,"#354045",split=0)
                        f(a*.19,0,.035,.136,H-2.1,.15,"#a18a69","pipe")
                        if changes:condenser(f,-a*.356,P+.193,min(a*.252,.91))
                    elif i%2:
                        reach=min(3.21,d*.18)
                        left=i==1
                        f(0,P-.246,reach*.5-.38,a*.917,.176,reach+.82,"#7f867d" if left else "#385154","awning")
                        for sign in (-1,1):
                            f(sign*a*.431,0,reach-.211,.097,P-.208,.097,IRON,"column")
                            if not left and changes and a>6:
                                f(sign*a*.289,0,reach-.22,a*.304,.852,.446,"#644639","planter")
                                for j in range(6):
                                    f(sign*a*.289,.027+j*.138,reach+.015,a*.31,.11,.053,"#a76a4d","slat")
                if number==OFFICE:
                    if not i:
                        if n>1:
                            f(0,P-.138,.019,a,.47,.12,"#84956d","spandrel")
                            if changes:condenser(f,-a*.434,P-.144)
                            if changes>=2:condenser(f,-a*.022,P+.193)
                            if changes>=3:condenser(face(x,front*d-recess,0,1),a*.246,P-.922)
                        g=face(x-a/2,z,-1,0)
                        if n>1:g(0,P,.013,b,H-P,.06,"#e3dfc7","cladding")
                    else:
                        f(0,2.546,.471,a,.167,1.04,"#5a655d","awning")
                    base=face(x,front*d-recess,0,1)
                    if i:base(0,0,.05,a,.382,.118,"#293834","plinth")
                    else:
                        for sign in (-1,1):
                            size=a*.5-.87
                            base(sign*(a*.5-size*.5),0,.05,size,.345,.118,"#293834","plinth")
                if number==LODGE and i==1:
                    F=face(x+a*.1,z+.619*b,0,1)
                    F(0,H-.808,-.06*b,a*.52,.746,.12*b+.01,"#8a806f","infill")
                    glazing(F,0,H-.797,a*.502,.663,"#96896b","#61706c",bars=4,split=0)
                    for sign in (-1,1):
                        F(sign*a*.25,0,-.106,.102,H-.693,.105,"#7a705b","column")
                    # Pair on front hip, rear of cross-gable.
                    span=min(a,b)
                    for sign in (-1,1):
                        X=x+sign*span*.08
                        Z=z+.111*b
                        box(X,H,Z,.127*span,.194+span*.214,.122*span,IRON,"skylight")
                        box(X,H+.194+span*.214,Z,.108*span,.054,.107*span,"#a6babb","pane","clear")
                    if changes:condenser(F,0,H-.719,.78)
                if number==UTILITY:
                    if not i:
                        for j in range(max(4,round(a/.091))):
                            f((j+.5)*a/max(4,round(a/.091))-a*.5,2.39,.017,.024,H-2.5,.048,"#483f3d","rib")
                        f(a*.249-min(.38,a*.11),.95,.128,.12,.038,.071,IRON,"pull")
                    elif i==1:
                        span=min(2.08,a*.408)
                        if changes:condenser(f,-a*.241,H-.757)
                        f(a*.087,2.431,.083,span+.115,.166,.218,WHITE,"hood")
                        for j in range(7 if changes else 1):
                            f(a*.087,2.37-j*.065,.165,span,.066,.048,"#cccac2","shutter")
                        f(-a*.465,0,.057,.128,H,.141,cap,"drain")
                    else:
                        f(a*.258,1.353,.072,.44,.523,.182,STONE,"cabinet")
                        f(a*.258,1.41,.17,.368,.407,.031,IVORY,"hatch")
                        f(-a*.257,2.837,.074,.163,.198,.177,IRON,"lamp")
            for sign in (-1,1):
                for j in range(levels):
                    y=j*P
                    Z=z+sign*b/2-(recess if sign>0 and not j else 0)
                    f=face(x,Z,0,sign)
                    if stage>=5 and number==HALL and sign<0 and j==0:
                        f=face(x-cut*.5,Z,0,sign)
                        cells=max(1,round((a-cut)/3.2))
                        for k in range(cells):pane(f,(k+.5-cells/2)*(a-cut)/cells,.74,(a-cut)/cells*.68)
                        continue
                    if stage>=4 and sign>0:
                        if number==HALL:
                            if j:
                                slots=max(2,round(a/1.26))
                                glazing(f,0,y+2.32,a*.94,.682,"#bca682","#988f78",bars=slots-1,split=0)
                                if i==len(strips)-1:
                                    glazing(f,a*.335,y+.217,a*.205,2.079,"#af966e",split=.38)
                                else:
                                    for k in range(max(1,round(a/4.2))):
                                        u=(k+.5)*a/max(1,round(a/4.2))-a*.5
                                        glazing(f,u,y+.87,min(.85,a*.29),1.216,STONE,split=0)
                            elif i!=len(strips)-1:
                                cells=max(1,round(a/2.1))
                                for c in range(cells):
                                    u=(c+.5-cells/2)*a/cells
                                    door=c==cells//2
                                    glazing(f,u,.01 if door else .218,a/cells*.91,2.674 if door else 2.466,
                                            IRON,"#4c585b",door,1,.778)
                        elif number==OFFICE and not i:
                            cells=max(3,round(a/1.46))
                            for k in range(cells):
                                door=not j and k==cells//2
                                u=(k+.5-cells/2)*a*.934/cells
                                glazing(f,u,y+(.016 if door else .387),a*.934/cells-.023,2.714 if door else 2.343,
                                        "#c6b689","#56646a" if door else "#869495",door,int(door),.69 if door else .526)
                        elif number==LODGE:
                            cells=max(1,round(a/2.12))
                            for k in range(cells):
                                door=i==1 and not j and k==cells//2
                                u=(k+.5-cells/2)*a*.908/cells
                                glazing(f,u,y+(.018 if door else .321),a*.908/cells-.048,2.77 if door else 2.467,
                                        "#887559","#464d45" if door else "#697565",door,1,.743 if door else .683)
                        elif number==UTILITY:
                            if i==1:
                                glazing(f,a*.087,y+1.24,min(2.08,a*.408),1.21,WHITE,"#424b51",bars=2,split=0)
                            elif not i:
                                glazing(f,-a*.174,y+1,min(a*.489,1.66),1.02,WHITE,bars=2,split=0)
                                if not j:
                                    f(a*.249,0,.052,min(1.13,a*.348),2.355,.129,WHITE,"door")
                        continue
                    if stage>=4 and number==UTILITY:continue
                    if number==UTILITY and sign>0:
                        if i==1:pane(f,0,y+1.24,min(2.08,a*.57),1.04)
                        elif not i:pane(f,0,y+.95,a*.36,.87)
                        continue
                    if number==OFFICE and sign>0 and i==1:continue
                    cells=max(1,round(a/(1.59 if number==OFFICE else 2.71)))
                    for c in range(cells):
                        u=(c+.5-cells/2)*a/cells
                        pane(f,u,y+.48,a/cells*.817,2.04)
            for sign in (-1,1):
                if sign<0 and i or sign>0 and i<len(strips)-1:continue
                if stage>=4 and number==UTILITY:continue
                g=face(x+sign*a/2,z,sign,0)
                cells=max(1,round((b-recess)/3.3))
                if stage>=5 and number==HALL and top and sign<0:
                    glazing(g,0,H-1.727,b*.61,.955,IRON,"#6e746e",bars=max(2,round(b/1.71)),split=.48)
                for j in range(levels):
                    if stage>=5 and number==HALL and sign>0 and not j and cut:continue
                    for c in range(cells):
                        v=(c+.5-cells/2)*(b-recess)/cells+sign*recess*.5
                        pane(g,v,j*P+.84,min(1.61,(b-recess)/cells*.7))
        return finalize()
    box(0,0,0,w,h,d,color)
    box(0,h,0,w+.25,.22,d+.25,cap,"roof")
    for nx,nz,size in [(0,1,w),(0,-1,w),(1,0,d),(-1,0,d)]:
        f=face(nx*w/2,nz*d/2,nx,nz)
        count=max(2,round(size/3))
        for i in range(count):
            u=(i+.5-count/2)*size/count
            for j in range(n):
                y=P*j
                pane(f,u,y+.75,size/count*.71,1.66)
    return rows
