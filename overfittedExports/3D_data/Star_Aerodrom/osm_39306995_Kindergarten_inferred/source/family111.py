"""Star Aerodrom 111, metric building-local procedural review models."""
import math

V21,J12,V36,V33,KG,K48=35541939,38001059,127517711,127517686,39306995,127517680
PLANS={V21:("osm_35541939",19.8,17.6,12,33),
       J12:("osm_38001059",125.4,108.7,9,122),
       V36:("osm_127517711",100.4,28.4,5,212),
       V33:("osm_127517686",61.5,39.9,6,303),
       KG:("osm_39306995",45.2,36.1,1,32),
       K48:("osm_127517680",58.2,36.3,6,122)}
LABELS={V21:"Vladimir Komarov 21",J12:"Jane Sandanski 12",V36:"Vladimir Komarov 36",
        V33:"Vladimir Komarov 33",KG:"Kindergarten (inferred)",K48:"Kosta Novakovik 48"}
LIMITS={V21:((15,34),(14,27),(7,23)),J12:((102,152),(93,132),(6,13)),
        V36:((70,132),(22,38),(4,9)),V33:((47,94),(33,58),(4,10)),
        KG:((34,69),(28,54),(1,3)),K48:((47,85),(33,54),(4,10))}
VIEWS={V21:[0,1,3],J12:[4,8,0],V36:[18,8,22],V33:[4,0,11],KG:[14,12,7],K48:[4,7,16]}


def closeups(num,w,d,n):
    x,z={V21:(0,.5),J12:(-.28,-.078),V36:(-.084,.317),V33:(.27,.512),
         KG:(.323,.5),K48:(-.22,.165)}[num]
    x*=w
    z*=d
    return [[x,2.1,z+12,0,2,35],[x+3,max(2.1,2.9*n*.65),z+14,-12,0,39],
            [x+9,2.95*n+22,z+14,-29,-50,55],[x-10,2.95*n+12,z-22,149,-32,45]]


P=2.95
WHITE,IRON,GLASS,STONE="#eeeae0","#41494d","#596673","#a39d92"


def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number])) and 0<=changes<=4 and stage in range(6)):
        raise ValueError("outside family 111 limits")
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


        if stage>=5:
            count=max(1,round(a/1.065))
            for i in range(1,count):
                f(u+a*(i/count-.5),y,t+.142,.048,b,.047,WHITE,"mullion")
            state=round(u*13+y*7+a*3+number)%17
            if changes and state<changes*2:
                drop=b*(.226+.082*state)
                f(u,y+b-drop,t+.171,a+.071,drop,.039,"#d4cfbe","screen")
                f(u,y+b-.021,t+.132,a+.095,.104,.123,WHITE,"roller")
            f(u,y-.081,t+.087,a+.143,.059,.209,STONE,"sill")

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
    def balcony(f,u,y,size,depth,tint,closed,guard=False):
        f(u,y,depth*.5-.036,size,.177,depth+.079,WHITE,"slab")
        f(u,y+.165,depth-.046,size,.901,.112,tint,"parapet")
        f(u,y+1.052,depth-.043,size,.079,.124,IRON,"rail")
        for side in (-1,1):
            f(u+side*(size-.111)*.5,y+.166,depth*.5,.111,.966,depth,tint,"parapet")
        if closed:
            f(u,y+1.073,.5*depth,size,P-1.073,depth,tint,"enclosure")
            pane(f,u,y+1.183,size-.239,1.539,depth-.065)
        else:
            pane(f,u,y+.241,min(4.09,size*.792),2.127)

    def quad(A,B,C,D,tint):
        for p in (A,B,C,A,C,D):mesh["xyz"].extend(p)
        mesh["colors"].extend([tint,tint])
    def fold(x,z,a,h,b,tint,rise,along_z=False,jump=0):
        # Paired sealed roof halves. A higher lip on the second half
        # forms the short vertical flashing visible over the end wall.
        trim=WHITE if number in (V33,K48,J12) else tint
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


    def roof(i,l,b,r,g,x,z,a,c):
        def vent(X,Z,size,rise):
            box(X,h+.098,Z,size,rise,size*.865,STONE,"flue")
            box(X,h+rise+.061,Z,size+.114,.115,size*.865+.127,IRON,"cap")
        if number==V21:
            if i==2:
                box(0,h+.062,0,.196*w,2.411,.569*d,"#b2a898","headhouse")
                box(0,h+2.434,0,.212*w,.172,.577*d,"#d4c7b9","roof")
                for k in range(5):box(0,h+1.184+.155*k,.284*d,.128*w,.061,.116,IRON,"louvre")
            elif i<2:
                box(x,h,z,a,.289,c,"#b6ad9e","deck")
                vent(x,.204*d,.57,1.08)
                for side in (-1,1):
                    box(x,h,z+side*c*.491,a,.619,.166,"#c5bbaf","coping")
                    box(x+side*a*.49,h,z,.198,.594,c,"#c5bbaf","coping")
                box(x*1.76,h,0,w*.24,.215,d*.268,STONE,"canopy")
            else:
                box(x,h,z+math.copysign(.171,z),a,.322,c+.439,"#b68770","roof")
        elif number==J12:
            rise=2.295+.142*(i%3)
            hip(x,z,a+.298,h+.175,c+.357,rise,"#92574b")
            # Street gables tracked to the exposed extent of each step.
            left=units[i-1][2] if i else l
            size=r-left
            for sign in (-1,1):
                X=(left+r)/2+size*.281*sign
                width=min(size*.206,4.443)+.39
                box(X,h-.078,g-.046*c,width-.148,.953,.096*c+2.824,WHITE,"gable")
                fold(X,g-.046*c,width,h+.849,.096*c+2.977,cap,1.482,True)
                vent(x+a*.167*sign,z,.71,rise+.638)
            if not i:
                for s in (-1,1):
                    fold(x+a*.343*s,b+c*.102,a*.315,h+.173,c*.308,cap,2.966)
        elif number==V36:
            runs=max(1,round(a/25.38))
            step=a/runs
            for q in range(runs):
                X=l+step*(q+.5)
                hip(X,z,step-.015,h+.149,c+.632,2.393,"#a86c51")
                box(X,h+.087,z+.093*c,step*.254,2.611,c*.177,"#905a47","core")
                box(X,h+2.685,z+.093*c,step*.264,.175,c*.185,STONE,"cap")
                for sign in (-1,1):
                    vent(X+sign*.273*step,z+.113*c,.685,2.52)
                    vent(X+sign*.171*step,z-.194*c,.567,2.179)
        elif number==KG:
            if i==0:
                pieces=max(3,round(a/6.62))
                for k in range(pieces):
                    fold(l+a*(k+.5)/pieces,z,a/pieces-.021,h+.168,c+.611,"#8d4649",.667+.145*(k%2))
            elif i==1:
                fold(x,z,a+.424,h+.16,c+.622,"#ba6b50",2.125)
                for side in (-1,1):
                    fold(x+side*a*.22,z-c*.31,a*.147,h+.21,c*.431,"#8b4d40",1.716,True)
            else:fold(x,z,a+.223,h+.151,c+.207,"#99574e",.916,True)
        else:
            long=a>=c
            shade=cap if i else "#9d5a48"
            fold(x,z,a+.372,h+.156,c+.482,shade,2.37,not long)
            if long:
                count=max(2,round(a/5.263))
                for k in range(count):
                    X=l+(k+.5)*a/count
                    if stage>=5 and number==K48 and i==0:
                        modules=max(1,round(a/13.3))
                        shaft=l+(modules//2+.5)*a/modules
                        if abs(X-shaft)<3.07:continue
                    if stage>=5 and any(B==g and L-1.42<X<R+1.42 for L,B,R,G in units):continue
                    box(X,h+.081,g-.119*c,2.381,1.155,.24*c+.64,"#c3ab8d","dormer")
                    fold(X,g-.119*c,2.74,h+1.189,.24*c+.807,cap,1.218,True)
                    pane(face(X,g+.321,0,1),0,h+.185,1.865,.836)
            else:
                if stage>=5 and number==V33 and i==2:
                    box(x,h+.022,g+.241,a,.177,.727,cap,"coping")
                for sign in (-1,1):
                    X=x+sign*.395*a
                    fold(X,z,c*.169,h+.939,c*.263,shade,1.302)
                vent(x,z+.223*c,.698,2.825)
    def condenser(f,u,y,size=.91):
        f(u,y,.157,size,.536,.375,"#dbd9cc","condenser")
        f(u-size*.112,y+.051,.35,size*.618,.437,.046,IRON,"grille")
        for j in range(7):
            f(u-size*.112,y+.082+j*.057,.383,size*.618,.017,.025,STONE,"grille")
        for s in (-1,1):
            f(u+s*size*.34,y-.051,.163,.067,.068,.37,IRON,"bracket")
    def entry(f,u,width,height,deep,shade):
        # Stair starts at grade and ends at the raised sill.
        steps=max(3,round(height/.155))
        tread=.293
        extent=steps*tread+.49
        for k in range(steps):
            run=extent-tread*k
            f(u,k*height/steps,run/2-.022,width+.407,height/steps,run+.055,"#aaa39a","step")
        glazing(f,u,height,width*.728,2.489,IRON,"#454b50",True,3,.763)
        f(u,height+2.538,deep*.5-.041,width+.528,.208,deep+.086,shade,"canopy")
        for s in (-1,1):
            v=u+s*(width*.5+.108)
            for k in range(steps):
                f(v,(k+1)*height/steps-.021,extent-tread*(k+.5),.05,.941,.051,IRON,"post")
                f(v,(k+1)*height/steps+.88,extent-tread*(k+.5),.066,.064,tread+.021,IRON,"rail")
                if k:
                    f(v,k*height/steps+.886,extent-tread*k,.061,height/steps+.043,.061,IRON,"rail")

    def stairs(f,span,j,y,z,nz):
        if j==0:
            entry(f,0,min(2.62,span*.788),base,2.57,STONE)
            return
        f(0,y,-.021,span,pitch,.104,"#453732","well")
        f(0,y,.201,span,.171,.484,STONE,"landing")
        f(0,y,2.166,span,.171,.135,STONE,"beam")
        for k in range(7):
            f((k-3)*span*.147,y+.141,2.166,.037,.962,.04,WHITE,"baluster")
        f(0,y+1.068,2.166,span,.062,.07,IRON,"rail")
        for sign in (-1,1):
            length=math.hypot(.75*span,2.829)
            box(0,y+1.563-length/2,z+nz*2.176,.059,length,.061,"#b8aa96","brace",
                roll=sign*math.atan2(.75*span,2.829))
        if j==n-1:return
        steps=18
        for k in range(steps):
            side=1 if k<9 else -1
            inset=.407+(.177*(k if k<9 else steps-1-k))
            f(.231*span*side,y+.147+k*P/steps,inset,span*.455,.174,.283,STONE,"step")
        f(0,y+.152+8*P/steps,1.986,span,.167,.398,STONE,"landing")
    def shop(f,size):
        count=max(4,round(size/3.37))
        a=size/count
        for i in range(count):
            u=(i+.5-count*.5)*a
            door=i==count//2
            glazing(f,u,.04 if door else .347,a*.922,2.825 if door else 2.533,
                    IRON,"#4d5153",door,3,.794)
            f(u,2.873,.164,a,.316,.39,"#69453e","fascia")
        f(0,3.051,.755,a*1.627,.155,1.612,IRON,"canopy")
    def wall(f,size,nx,nz,x,z):
        edge_code=number+round(2*x+3*z)
        long=number==V36 and nz and size>20
        sections=max(1,round(size/25.4)) if long else 1
        for j in range(n):
            y=base+j*pitch
            def stack(u,a,c,tint):
                closed=changes and (edge_code+j*19+round(u*8))%13 < changes*2
                balcony(f,u,y,a,c,tint,closed)
            if number==V21:
                if stage>=5 and abs(x)<.1 and nz:
                    stairs(f,size,j,y,z,nz)
                    continue
                if nx and size<8:continue
                if nx:
                    if stage>=5 and changes and (j+nx)%7<changes:
                        condenser(f,size*.281,y+.849,.723)
                    for side in (-1,1):
                        pane(f,side*size*.212,y+.719,min(size*.113,2.09),1.661)
                        stack(side*size*.069,size*.133,.941,"#ad9c84")
                elif abs(x)<.1:
                    f(0,y,-.021,size,pitch,.104,"#453732","well")
                    f(0,y,1.103,size,.171,2.252,STONE,"landing")
                    for k in range(7):
                        f((k-3)*size*.147,y+.141,2.166,.037,.962,.04,WHITE,"baluster")
                    f(0,y+1.068,2.166,size,.062,.07,IRON,"rail")
                elif abs(x)<w*.318:
                    u=-math.copysign(size*.239,x*nz)
                    f(u,y,.035,size*.522,pitch,.091,"#c9b8a4","panel")
                    pane(f,u,y+.815,min(size*.419,2.02),1.677,.071)
                elif j:stack(0,size*.773,1.354,"#b7a089")
                else:pane(f,0,y+.49,size*.612,1.165)
                continue
            if number==KG:
                units=max(1,round(size/3.88))
                for i in range(units):
                    u=(i+.5-units*.5)*size/units
                    a=size/units
                    f(u-a*.5+.116,y,.112,.23,pitch,.272,WHITE,"column")
                    if stage>=5:
                        if j==0 and ((nz>0 and z>.43*d and i==units-2) or (nx<0 and i==units//2)):
                            entry(f,u,min(2.683,a*.677),base,2.183,"#9f563d")
                            continue
                        if nz<0 and z<-.43*d:
                            f(u,y+.074,-.021,a-.061,pitch-.159,.112,WHITE,"infill")
                            glazing(f,u,y+1.722,a*.587,1.214,IRON,"#4f4f4b",bars=1)
                            continue
                        if nz and abs(z)>.403*d:
                            f(u,y+3.156,.672,a,.112,1.405,"#99624e","visor")
                    f(u,y+.076,.019,a-.201,.742,.143,"#557282" if nx<0 else "#cabfab","panel")
                    glazing(f,u+.056,y+.875,a*.822,2.15,WHITE,"#58686d",bars=2,split=.739)
                continue
            f(0,y-.037,.044,size,.148,.144,"#d4c7b5" if number!=V36 else "#875847","band")
            if number==J12:
                if stage>=5 and not j and nz<0 and z<-.452*d:
                    for side in (-1,1):
                        f(side*size*.343,0,.573,size*.314,P+base,1.241,color,"pier")
                        f(side*size*.343,0,.636,size*.315,.244,1.289,STONE,"plinth")
                    entry(f,0,min(4.311,size*.264),base,1.73,WHITE)
                    continue
                if stage>=5 and not j and size>11.5:
                    if nz>0 or nx<0:
                        shop(f,size)
                    else:
                        entry(f,0,min(3.964,size*.285),base,1.917,STONE)
                        for s in (-1,1):
                            glazing(f,s*size*.291,.952,min(size*.172,2.69),1.389,WHITE,"#545b5a",bars=2)
                    continue
                if nz and nz<0 and z<-.452*d:
                    for sign in (-1,1):
                        f(sign*size*.343,y,.573,size*.314,P,1.241,color,"pier")
                        f(sign*size*.343,y,.636,size*.315,.159,1.289,WHITE,"band")
                    f(0,y,-.015,size*.372,P,.114,WHITE,"inset")
                    for k in range(3):pane(f,(k-1)*size*.107,y+.737,size*.081,1.635,.07)
                elif size>12 and ((nz>0 and size>13.88) or nx<0 or nz<0):
                    for sign in (-1,1):
                        pane(f,sign*size*.086,y+1.029,min(2.162,size*.128),1.284)
                        if stage>=5 and changes and (edge_code+sign+j)%9<changes:
                            condenser(f,sign*size*.092,y+.224)
                        stack(sign*size*.281,min(size*.206,4.443),1.46,WHITE)
                elif size>6:
                    for sign in (-1,1):pane(f,sign*size*.182,y+1.336,1.143,.801)
                continue
            if number==V36:
                for i in range(sections):
                    a=size/sections
                    u=(i+.5-sections*.5)*a
                    if stage>=5 and not j and nz>0 and a>=16:
                        entry(f,u,min(a*.224,3.877),base,1.619,"#764d49")
                        for sign in (-1,1):
                            for ratio in (.184,.326):
                                pane(f,u+sign*a*ratio,y+.839,a*.081,1.347)
                        continue
                    if a<11:
                        pane(f,u,y+.769,min(1.603,a*.522),1.559)
                        continue
                    for sign in (-1,1):
                        v=u+sign*a*.38
                        f(v,y+.1,.162,a*.157,P-.102,.364,"#c09d81","brick")
                        f(u+sign*a*.263,y,.029,a*.084,P,.094,"#814b3b","spandrel")
                        pane(f,u+sign*a*.266,y+.965,min(a*.076,1.85),1.252,.068)
                        pane(f,u+sign*a*.19,y+.945,min(a*.053,1.123),1.346)
                        if stage>=5 and changes and (edge_code+j+sign)%8<changes:
                            condenser(f,u+sign*a*.264,y+.226,.766)
                        if j:stack(u+sign*a*.083,a*.141,1.269,"#764d49")
                        else:pane(f,u+sign*a*.083,y+.921,a*.076,1.358)
                continue
            # The two brick blocks differ in end treatment and wing depth.
            end=(number==V33 and z>.43*d and nz>0)
            if end:
                if stage>=5 and not j:
                    entry(f,size*.273,size*.281,base,1.348,"#873e31")
                    glazing(f,-size*.114,base+.072,size*.316,2.404,WHITE,"#65686c",bars=3)
                    continue
                if stage>=5 and j==n-1:
                    f(0,y,.371,size,P,.865,color,"attic")
                    f(0,y,.465,size,.213,1.023,WHITE,"coping")
                    pane(f,-size*.251,y+.694,size*.173,1.352,.803)
                    pane(f,size*.17,y+.694,size*.174,1.352,.803)
                    continue
                stack(0,min(size*.293,3.892),1.275,"#a79884")
                pane(f,size*.364,y+.544,size*.094,1.754)
                continue
            modules=max(1,round(size/13.3))
            a=size/modules
            for i in range(modules):
                u=(i+.5-modules*.5)*a
                if stage>=5:
                    if nz>0 and size>31*w/W and i==(0 if number==V33 else modules//2):
                        if j==0:
                            entry(f,u,3.523,base,1.919,"#816458")
                        else:
                            f(u,y,.563,3.081,P,1.181,"#a89482","stair")
                            pane(f,u,y+.356,1.934,2.19,1.128)
                        if j==n-1:
                            f(u,h-.05,-.679,3.126,3.192,4.217,STONE,"shaft")
                            f(u,h+3.081,-.679,3.296,.26,4.416,"#d4c8b3","roof")
                        for side in (-1,1):
                            pane(f,u+side*a*.298,y+.831,min(2.119,a*.179),1.459)
                        continue
                    if number==K48 and nx<0 and x<-.498*w:
                        f(0,y,.079,a*.298,P,.18,"#cfbd9d","return")
                        pane(f,0,y+.742,a*.178,1.658,.149)
                        if j%2:pane(f,-a*.307,y+.693,a*.156,1.674)
                        continue
                    if a>9 and changes and (j+edge_code+3*i)%9<changes:
                        condenser(f,u+a*.284,y+.174,.781)
                if a<7.8:
                    pane(f,u,y+.743,min(1.671,a*.573),1.545)
                    continue
                f(u,y,.042,a*.334,P,.136,"#d4c4ae","frame")
                for sign in (-1,1):
                    f(u+sign*a*.438,y,.051,.23,P,.193,"#ded2bf","pier")
                    pane(f,u+sign*a*.284,y+.824,min(1.784,a*.144),1.483)
                if j<n-1 and (number==V33 or (i+nx)%2==0):
                    stack(u,min(a*.282,3.742),1.129,"#afa79d" if number==V33 else "#c9b097")
                else:
                    pane(f,u,y+.668,min(2.477,a*.262),1.808,.102)
    h=n*P
    color={V21:"#954338",J12:"#a34f3e",V36:"#c4b099",V33:"#b47257",KG:"#ddd2bc",K48:"#b97a5d"}[number]
    cap={V21:"#9e988c",J12:"#8e5247",V36:"#775948",V33:"#96493d",KG:"#ad5f45",K48:"#9f5c48"}[number]
    if stage>=2:
        # Plan vertices in metres, CCW seen from below. Each perimeter
        # edge receives its own outward normal. Rectangles can overlap.
        plans={
          V21:[(-9.8,-7.3,-1.47,7.3),(1.47,-7.3,9.8,7.3),(-1.47,-5.7,1.47,5.7),
               (-5.9,-8.7,-1.47,-7.3),(1.47,-8.7,5.9,-7.3),
               (-5.9,7.3,-1.47,8.7),(1.47,7.3,5.9,8.7)],
          J12:[(-57.5,-55.7,-30.2,-23.8),(-44.5,-31.3,-12.5,-8.6),
               (-22.8,-13.7,5.9,8.2),(-3.2,2.9,26.4,20.4),
               (17,17.9,52,34),(36.9,30.3,67.9,53)],
          V36:[(-52,-1.7,-26.4,15.6),(-27.7,-12.8,48.4,9.1)],
          V33:[(-28.6,-19.4,-11.1,7.6),(-11.1,-5.6,32.9,7.6),(14.6,7.6,26.6,20.5)],
          KG:[(-24.1,-18,21.1,-5.8),(-23.1,4.7,21.1,18.1),(11.3,-5.8,21.1,4.7)],
          K48:[(-30.1,-7,14.7,6.1),(-23.4,-18.3,-11.7,-7),(14.7,-7,28.1,18)]}
        units=[(l*w/W,b*d/D,r*w/W,g*d/D) for l,b,r,g in plans[number]]
        pitch=3.831 if number==KG else P
        base={V21:.79,J12:.44,V36:.616,V33:1.021,KG:.218,K48:1.14}[number]
        h=base+n*pitch
        for i,(l,b,r,g) in enumerate(units):
            a,c,x,z=r-l,g-b,(r+l)/2,(b+g)/2
            box(x,0,z,a,base,c,STONE,"plinth")
            box(x,base,z,a,n*pitch,c,color)
            box(x,h,z,a,.151+i*.009,c,cap,"roof")
            if stage>=4:roof(i,l,b,r,g,x,z,a,c)
        # Remove party-wall intervals before assigning bays.
        edges={}
        for i,(l,b,r,g) in enumerate(units):
            for nx,nz,v,lo,hi in [(0,1,g,l,r),(0,-1,b,l,r),(1,0,r,b,g),(-1,0,l,b,g)]:
                spans=[(lo,hi)]
                for j,(L,B,R,G) in enumerate(units):
                    if i==j:continue
                    p,q,m,o=(L,R,B,G) if nx else (B,G,L,R)
                    if not p<=v+.001*(nx+nz)<=q:continue
                    spans=[(s,t) for l0,r0 in spans for s,t in ((l0,min(m,r0)),(max(o,l0),r0)) if t>s+.001]
                edges.setdefault((nx,nz,v),[]).extend(spans)
        for (nx,nz,v),spans in edges.items():
            merged=[]
            for l,r in sorted(spans):
                if merged and l<=merged[-1][1]+.01:merged[-1][1]=max(merged[-1][1],r)
                else:merged.append([l,r])
            for l,r in merged:
                size,mid=r-l,(l+r)/2
                x,z=(v,mid) if nx else (mid,v)
                f=face(x,z,nx,nz)
                if size<1.85:continue
                if stage>=3:
                    wall(f,size,nx,nz,x,z)
                    continue
                count=max(1,round(size/3.24))
                for i in range(count):
                    for j in range(n):
                        pane(f,(i+.5-count/2)*size/count,base+pitch*j+.732,size/count*.566,1.493)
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
