"""Star Aerodrom family 126. Metric heights and local site coordinates."""
import math

L12,L10,J34,J78,J24,O40,J7=489591144,489591146,136172517,284663613,37997014,127517705,38002607
PLANS={L12:("osm_489591144",19.4,14.6,5,34),
       L10:("osm_489591146",24.3,16,5,305),
       J34:("osm_136172517",43.5,21.3,9,36),
       J78:("osm_284663613",57.2,21.95,6,307),
       J24:("osm_37997014",41.25,17.04,5,37),
       O40:("osm_127517705",25.23,24.5,10,30),
       J7:("osm_38002607",25.1,23.7,12,30)}
LABELS={L12:"Jane Sandanski 112 lower (inferred)",L10:"Jane Sandanski 110 lower",
        J34:"Jane Sandanski 34 (partial)",J78:"Jane Sandanski 78",J24:"Jane Sandanski 24",
        O40:"23 Oktomvri 40",J7:"Jane Sandanski 7"}
LIMITS={L12:((16,28),(12,22),(4,9)),L10:((19,34),(13,22),(4,9)),
        J34:((31,68),(17,31),(6,15)),J78:((39,88),(18,32),(4,11)),
        J24:((29,75),(14,26),(4,9)),O40:((19,36),(19,35),(6,16)),J7:((21,35),(20,34),(7,18))}
VIEWS={L12:[1,5,0],L10:[3,4,6],J34:[5,7,0],J78:[11,9,0],J24:[5,0,9],
       O40:[7,11,0],J7:[3,7,8]}


def closeups(num,w,d,n):
    if num==O40:
        return [[w/2+12,2,-1,-90,2,43],[w/2+22,n*2,2,-86,0,45],
                [19,3*n+27,15,-51,-51,53],[-16,3*n+19,-24,145,-31,47]]
    s=-1 if num==J34 else 1
    x={L12:0,L10:-.119,J34:.227,J78:.165,J24:0,J7:0}[num]*w
    return [[x,2.1,s*(d/2+13),0 if s==1 else 180,2,37],[x+5*s,max(3,2*n),s*(d/2+16),-12 if s==1 else 168,0,44],
            [x+9,3*n+22,16,-29,-50,55],[x-10,3*n+12,-21,149,-32,45]]

P=2.95
WHITE,IRON,GLASS,STONE="#eeeae0","#41494d","#596673","#a39d92"


def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number])) and 0<=changes<=4 and stage in range(7 if number in (J78,J24,O40) else 6)):
        raise ValueError("outside family 126 limits")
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

    def terrace(f,u,y,size,depth,tint,closed,open_rail=False):
        f(u,y,depth*.5-.036,size,.171,depth+.079,WHITE,"slab")
        if open_rail:
            if stage>=3:
                for k in range(1,9):f(u+size*(k/9-.5),y+.149,depth-.046,.029,.837,.049,tint,"picket")
            for k in range(5):f(u,y+.24+.198*k,depth-.057,size,.044,.055,tint,"rail")
            for s in (-1,1):
                f(u+s*(size-.079)*.5,y+.141,depth-.052,.064,.967,.073,tint,"post")
                f(u+s*(size-.079)*.5,y+1.062,depth*.5,.062,.054,depth,tint,"return rail")
        else:
            f(u,y+.161,depth-.046,size,.816,.112,tint,"parapet")
            for s in (-1,1):
                f(u+s*(size-.101)*.5,y+.161,depth*.5,.101,.836,depth,tint,"parapet")
        f(u,y+.949,depth-.043,size,.079,.124,IRON,"rail")
        if closed:
            f(u,y+.995,.5*depth,size,p-.995,depth,tint,"enclosure")
            pane(f,u,y+1.162,size-.213,1.529,depth-.043)
        else:
            pane(f,u,y+.241,min(4.09,size*.792),2.127)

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
    def facade(f,a,mid,nx,nz):
        def arc(j,y):
            # Bay face supported between paired, splayed side walls.
            run=a*.381
            depth=min(1.218,a*.202)
            half=a*.287
            splay=run-half
            box(x,y,F+depth*.5,a*.568,pitch,depth+.051,color,"oriel")
            for s in (-1,1):
                u=x+s*(run+half)*.5
                ang=-s*math.atan2(splay,depth)
                box(u,y,F+depth*.5,.135,pitch,math.hypot(splay,depth)+.119,color,"return",yaw=ang)
            if j<n-1:
                if k%2:
                    glazing(face(x,F+depth,0,1),0,y+.817,a*.538,1.533,"#d4c7b9",bars=2,split=0)
                else:
                    for s in (-1,1):pane(f,s*a*.144,y+.881,a*.185,1.312,depth)
        for j in range(n):
            y=bottom(j)
            state=(number+j*11+nx*3+nz*7+k*5)%17
            closed=changes>0 and state<changes*2
            def win(u=.0,size=.27,h=1.382,sill=.828,t=0):
                pane(f,u*a,y+sill,min(2.274,size*a),h,t)
            def deck(u,size,depth,tint,rail=False):
                terrace(f,u*a,y,min(3.488,a*size),depth,tint,closed,rail)
            if stage>=5:
                if not j:
                    if number in (L10,L12):
                        if nz>0 and role=="red":
                            entry(f,-.065*a,min(2.57,a*.559),base,1.572,"#bca285")
                            win(.343,.196)
                        elif nz>0 and role=="tip":
                            glazing(f,0,base+.457,a*.839,1.831,WHITE,bars=2)
                        elif a>=3:win(0,.387)
                    elif number==J34:
                        if nz<0 and role=="stair":
                            entry(f,0,min(a-.746,2.553),base,1.84,WHITE)
                        elif a>4:
                            for s in (-1,1):win(s*.241,.228)
                    elif number==J78:
                        if nz>0 and role=="street":
                            tone=("#326350",WHITE,"#514d49","#787260")[k%4]
                            cells=max(3,round(a/3.477))
                            for m in range(cells):
                                u=a*((m+.5)/cells-.5)
                                if m==cells//2:
                                    entry(f,u,a/cells*.687,base,1.603,tone)
                                else:
                                    glazing(f,u,.319,a/cells*.916,2.628,WHITE,"#525c5f",False,2,.75)
                            f(0,3.012,.415,a*.983,.204,1.117,tone,"awning")
                            f(0,3.187,.067,a*.983,.589,.186,tone,"fascia")
                        elif nx<0 and role=="street":glazing(f,0,.352,a*.914,2.681,WHITE,bars=4)
                        elif a>=3:
                            count=max(1,round(a/4.49))
                            for m in range(count):win((m+.5-count*.5)/count,.523/count)
                    elif number==J24:
                        if nz>0 and role=="centre":
                            entry(f,0,min(2.64,a-.652),base,1.955,IRON)
                            if stage>=6:
                                radius=min(a*.466,2.095)
                                for t in range(17):
                                    ang=(t-8)*.081
                                    x1=radius*math.sin(ang)
                                    y1=base+2.693+radius*.928*(math.cos(ang)-.775)
                                    box(x1,y1,F+1.236,radius*.089,.134,2.511,"#725d4a","hood",roll=-ang)
                                    for v in (.146,1.316,2.478):
                                        box(x1,y1+.098,F+v,radius*.096,.071,.104,"#cfc9ab","rib",roll=-ang)
                                continue
                            for m in range(-4,5):
                                f(m*a*.096,base+2.693,.842,a*.098,.494-.022*m*m,1.754,"#37504c","hood")
                        elif nz>0:
                            if stage>=6:
                                glazing(f,0,1.065,a*.919,2.492,"#b09a87","#5e5c54",bars=3,split=.786)
                                f(0,.055,.076,a,.977,.221,"#835e49","dado")
                                f(0,3.575,.081,a,.316,.171,"#805141","frieze")
                            else:glazing(f,0,.827,a*.919,2.738,"#504643","#555155",bars=4,split=.732)
                            f(0,3.782,.377,a*.987,.166,.918,"#796f66","fascia")
                        elif nz<0:win(0,.364)
                    elif number==O40:
                        f(0,0,.042,a,ground+.31,.103,"#88837e","dado")
                        if stage>=6 and nz<0 and role=="centre" and k==3:
                            glazing(f,-.227*a,.062,a*.399,2.817,WHITE,"#434849",True,1,.781)
                            glazing(f,.149*a,.861,a*.331,2.018,WHITE,bars=1,split=.676)
                            f(0,2.927,.476,a*.953,.223,1.037,"#9f9890","awning")
                        elif nx==1 and role=="stair" or nz<0 and role=="centre" and k==3:
                            entry(f,0,min(a-.691,3.117),base,1.637,STONE)
                        elif nz<0 and a>=4.5:
                            glazing(f,0,.644,a*.916,2.517,WHITE,bars=4)
                        elif a>=2.89:win(0,.412)
                    elif role=="core" and a>=6:
                        entry(f,0,min(a*.326,3.18),base,1.871,"#917b69")
                        for s in (-1,1):glazing(f,s*a*.324,.437,a*.281,2.682,IRON,bars=2)
                    elif a>2.42:
                        f(0,0,.034,a,base+ground,.114,"#92877c","dado")
                    continue
                if changes and state<changes+1:
                    if number in (L10,L12) and role=="reveal" and nz==1:condenser(f,.162*a,y+.169)
                    if number==J34 and role=="bay" and nz:condenser(f,.342*a,y+.159)
                    if number==J78 and role=="street" and nz==1 and (stage<6 or j>1):condenser(f,.289*a,y+.081 if j==1 else y+.174)
                    if number==O40 and role=="centre" and nz and (stage<6 or a>5):condenser(face(x,F+.437 if nz>0 else B-.437,0,nz) if stage>=6 else f,-.273*a,y+.161)
                    if number==J7 and role=="core" and a>5:condenser(f,.381*a,y+.17)
                if number==J24 and nz==1 and role=="bay" and j<n-1:
                    depth=min(1.218,a*.202)
                    f(0,y,depth*.5,a*.604,.168,depth+.135,"#b69c8d","oriel apron")
                    if changes and state<changes+2:condenser(face(x,F+depth,0,1),.093*a,y+.189)
            if number in (L10,L12):
                if nz>0:
                    if role=="red":
                        deck(-.071,.473,1.431,"#c49d79",True)
                        win(.343,.196)
                    elif role=="reveal":
                        f(-a*.227,y,.102,a*.227,pitch,.233,color,"pier")
                        win(.162,.272)
                    elif role=="tip":
                        win(-.215,.326)
                        deck(.302,.392,.906,"#c7aa85",True)
                    else:win(0,.411)
                elif nx>0 and role=="tip":
                    f(0,y,.048,a,pitch,.132,"#c9a67c","end")
                elif a>4.7:
                    for s in (-1,1):win(s*.218,.227)
                elif a>2.112:win(0,.344)
            elif number==J34:
                if nz and role=="stair":
                    f(0,y,.174,a*.184,pitch,.395,WHITE,"pier")
                    for s in (-1,1):win(s*.264,.214,1.954,.456)
                elif nz and role in ("bay","tower"):
                    for s in (-1,1):
                        win(s*.342,.142)
                        deck(s*.102,.202,1.355,"#b88268" if s<0 else "#cabaaa",s>0)
                elif a>5.86:
                    for s in (-1,1):win(s*.141,.121)
                elif a>2.719:win(0,.351)
            elif number==J78:
                f(0,y,.021,a,.291,.134,WHITE,"beam")
                if role=="street" and nz==1:
                    if stage>=6 and j==1:
                        for m in range(3):
                            u=(m-1)*a*.307
                            f(u,y,.061,a*.307,pitch,.183,"#a46b55","panel")
                            f(u-a*.139,y,.131,.32,pitch,.343,WHITE,"pier")
                            glazing(face(x+u,F+.136,0,1),0,y+.757,a*.254,1.833,WHITE if m else IRON,bars=2,split=.751)
                            if m==0 and changes:
                                for sign in (-1,1):
                                    condenser(face(x+u,F+.136,0,1),sign*.549,y+.159)
                    elif j==1:
                        glazing(f,0,y+.619,a*.903,1.954,WHITE,bars=6,split=0)
                    elif not j:
                        glazing(f,0,.305,a*.937,2.973,WHITE,bars=7)
                    else:
                        for s in (-1,1):
                            f(s*a*.461,y,.117,.301,pitch,.264,WHITE,"frame")
                        deck(-.286,.226,1.432,WHITE)
                        if stage>=6:
                            for q in (-.097,.071,.261,.401):
                                win(q,.113)
                            f(.161*a,y,.071,.191,pitch,.192,WHITE,"pier")
                            f(-.286*a,y+.159,1.422,a*.227,.849,.107,WHITE,"fascia")
                        else:
                            win(.026,.146)
                            win(.289,.146)
                elif nx==-1 and role=="street":
                    f(-a*.447,y,.039,.334,pitch,.157,WHITE,"pier")
                    if j:win(-.265,.211)
                    else:glazing(f,0,.299,a*.847,3.019,bars=3)
                elif a>=3.127:
                    count=max(1,round(a/3.84))
                    for i in range(count):win((i+.5-count*.5)/count,.505/count)
            elif number==J24:
                if nz>0:
                    if role=="bay":
                        if j:arc(j,y)
                        else:glazing(f,0,.816,a*.941,2.783,"#b4a694",bars=2)
                    elif j:win(0,.663)
                elif nz<0:
                    if role=="bay":
                        for s in (-1,1):win(s*.238,.272)
                    else:win(0,.451)
                elif a>6.49:win(.267,.089)
            elif number==O40:
                if nx>0 and role=="centre":
                    f(0,y,.394,a*.319,pitch,.844,color,"pier")
                    win(0,.159,t=.796)
                    for s in (-1,1):deck(s*.331,.316,1.719,red)
                elif nx>0 and role=="stair":
                    glazing(f,0,y+.114,a*.49,pitch-.267,IRON,"#56504e",bars=1)
                elif nz and role=="centre" and a>5:
                    if stage>=6:
                        f(0,y,.033,a*.294,pitch,.096,"#754541","inset")
                        for sign in (-1,1):
                            v=sign*a*.322
                            f(v,y,.213,a*.347,pitch,.461,"#ded2c3","wing")
                            pane(f,v,y+.817,a*.22,1.348,.437)
                        pane(f,0,y+.872,a*.157,1.245,.078)
                        continue
                    f(0,y,.096,a*.261,pitch,.236,red,"bay")
                    for t in (-1,1):win(t*.273,.191)
                    win(0,.165,t=.176)
                elif nz and role=="tail" and abs(mid)<w*.5 and (B<-.44*d and nz<0 or F>.44*d and nz>0):
                    deck(-.257*nz,.438,1.49,red)
                    win(.221*nz,.24)
                elif a>3.751:win(0,.291)
            else:
                if role=="core" and a>5:
                    f(0,y,.176,.114*a,pitch,.404,"#b7b2aa","spine")
                    win(0,.081,1.176,.896,.334)
                    for s in (-1,1):
                        deck(.169*s,.211,1.416,"#ab9477",True)
                        win(s*.387,.113)
                elif role=="brick" and nx and a>2.856:
                    win(.246,.149)
                    f(0,y,.037,a,.092,.153,WHITE,"band")
                elif role=="blade" and nz and a>2.48:
                    win(.212,.272,1.276,.817)
    def quad(A,B,C,D,tint):
        for p in (A,B,C,A,C,D):mesh["xyz"].extend(p)
        mesh["colors"].extend([tint,tint])
    def fold(x,z,a,h,b,tint,rise,along_z=False,jump=0):
        # Paired sealed roof halves. A higher lip on the second half
        # forms the short vertical flashing visible over the end wall.
        trim=WHITE if number in (L10,L12,O40,J7) else tint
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


    def crown():
        stone="#afa394"
        def flue(u,v,rise=1.974,size=.479):
            box(u,top+.128,v,size,rise,size,STONE,"vent")
            box(u,top+rise+.057,v,size+.093,.153,size+.093,IRON,"cap")
        if number in (L10,L12):
            if role=="joint":return
            # Keep back eaves inside the shared line.
            if role=="red":
                fold(x,z+.223,b+.036,top+.118,e+.391,cap,1.518,True)
                box(x,top+.088,F+.469,b*.782,.233,1.672,"#cabba9","eave")
                flue(x+.183*b,z,1.678)
            else:
                tone="#9c8c79" if number==L10 else "#9b8677"
                hip(x,z+.221,b+.094,top+.196,e+.419,1.137,tone)
                box(x,top+.053,F+.194,b+.101,.307,.973,"#d4c8b3","eave")
                if role=="tip":flue(x-.118*b,z,1.287)
            if role=="tip":
                box(x+.173*b,top+.064,F+.564,b*.683,.199,1.354,"#cbbbab","eave")
        elif number==J34:
            if role=="tower":
                for side in (-1,1):
                    fold(x,z+side*e*.25,b+.448,top+.133,e*.507,"#d6cebe",1.148,True)
                    flue(x+.069*b,z+.261*e*side,1.377)
            elif role=="stair":
                box(x,top+.094,z,b*.824,1.66,.47*e,"#b5aea2","attic")
                box(x,top+1.732,z,b*.866,.194,.496*e,WHITE,"roof")
                for s in (-1,1):flue(x+.19*b*s,z+.122*e,2.139)
            else:
                fold(x,z,b+.067,top+.131,e+.664,"#d6cebe",1.119)
                for s in (-1,1):
                    box(x,top+.047,z+s*e*.5,b*.447,.221,3.126,"#cfc4b4","eave")
                    flue(x+.217*s*b,z,1.584)
        elif number==J78:
            length=b+.076
            depth=e+.233
            hip(x,z,length,top+.182,depth,1.358,"#a35749")
            if role=="street":
                box(x-.286*b,top+.111,F+.684,b*.254,.223,1.704,WHITE,"eave")
                box(x,top+.113,F+.092,b+.016,.157,.847,WHITE,"cornice")
                flue(x+.237*b,z,1.582)
            if role in ("west","east"):
                fold(x,z,b*.366,top+.192,e+.283,cap,1.682,True)
                flue(x-.307*b,z,1.561)
        elif number==J24:
            if not k:
                # The green upper cladding slopes behind the projecting lights.
                roofbase=top-pitch
                fold(0,0,w+.406,top+.129,d*1.019,"#8a9480",1.43)
                for s in (-1,1):
                    for i in range(max(4,round(w/6.184))):
                        count=max(4,round(w/6.184))
                        if i==count//2 and s>0:continue
                        flue(w*.965*((i+.5)/count-.5),s*d*.094,1.841)
                box(0,top+.141,d*.341,.077*w,1.458,.181*d,"#aba395","lantern")
                box(0,top+1.562,d*.341,.087*w,.158,.196*d,IRON,"roof")
            if role=="bay":
                box(x,top-pitch+.033,F+.112,b,pitch,.248,cap,"cladding")
                for t in (-1,1):
                    u=x+t*b*.159
                    depth=min(1.218,b*.202)
                    box(u,top-pitch+.147,F+.5*depth,b*.296,pitch-.141,depth+.187,color,"dormer")
                    pane(face(u,F+depth+.094,0,1),0,top-pitch+.547,b*.223,1.782)
                    box(u,top-.021,F+depth*.5,b*.318,.149,depth+.479,"#827a64","eave")
        elif number==O40:
            if not k:
                for s in (-1,1):
                    fold(.113*w,s*.223*d,.739*w,top+.131,.478*d,"#a36b54",1.773)
                    fold(-.351*w,s*.262*d,.304*w,top+.124,.404*d,"#955641",1.399,True)
                    flue(.186*w,s*.218*d,2.176)
                    flue(-.117*w,s*.135*d,1.864)
                    cx=.367*w
                    fold(cx,s*.223*d,.306*w,top+.171,.428*d,"#784f42",2.231)
                box(.362*w,top+.134,0,.276*w,.487,.157*d,cap,"stair roof")
        elif number==J7:
            if role=="core":
                hip(0,0,w*.439,top+.146,d*.436,1.126,"#806f62")
                for s in (-1,1):
                    fold(.299*w*s,0,.213*w,top+.162,.809*d,"#88483f",1.033,True)
                    fold(0,.307*d*s,w*.424,top+.157,.211*d,"#84423b",1.186)
                    flue(.271*w*s,.227*d*s,1.443)
            else:
                box(x,top+.092,z,b+.117,.353,e+.171,"#9c8874","upstand")
                box(x,top+.429,z,b+.217,.171,e+.247,cap,"roof")
    h=n*P
    color={L12:"#dbd0c0",L10:"#ded5c4",J34:"#dcdbd0",J78:"#bc6d55",J24:"#c8ada0",
           O40:"#d8caba",J7:"#d4cebf"}[number]
    cap={L12:"#b6aca1",L10:"#9a8d7e",J34:"#857a75",J78:"#925c4e",J24:"#516654",
         O40:"#654d42",J7:"#804331"}[number]
    if stage>=2:
        red={L12:"#965f52",L10:"#a55644",J34:"#99534b",J78:"#bd6652",J24:"#ad9280",
             O40:"#703f3a",J7:"#a45645"}[number]
        pitch={L12:2.834,L10:2.851,J34:2.938,J78:2.851,J24:2.897,O40:2.854,J7:2.832}[number]
        p=pitch
        # Lower wings share datum and floor spacing with the two family 123 blocks.
        base={L12:.451,L10:.496,J34:.413,J78:.215,J24:.664,O40:.357,J7:.271}[number]
        ground={J78:3.806,J24:3.679,O40:3.214,J7:3.582}.get(number,pitch)
        def bottom(j):
            return base if j==0 else base+ground+pitch*(j-1)
        top=bottom(n)
        pieces=[]
        def part(l,r,back,front,tint,role):
            assert l<r and back<front
            pieces.append((l*w,r*w,back*d,front*d,tint,role))
        def groups(l,r,target,minimum=1):
            count=max(minimum,round(w*(r-l)/target))
            span=(r-l)/count
            for i in range(count):
                yield l+span*i,span,i,count
        if number in (L10,L12):
            if number==L12:
                back=-7.35896/14.6
                part(-.5,-.31,back,.496,color,"cheek")
                part(-.31,.086,back,.506,red,"red")
                part(.086,.308,back,.393,WHITE,"reveal")
                part(.308,.5,back,.311,color,"tip")
            else:
                back=-7.85467/16
                part(-.5,-.328,back,.309,color,"cheek")
                part(-.328,-.073,back,.486,red,"red")
                part(-.073,-.067,back,.486,red,"joint")
                part(-.067,.257,-.342,.393,WHITE,"reveal")
                part(.257,.5,-.197,.314,color,"tip")
        elif number==J34:
            part(-.5,-.224,-.48,.427,color,"tower")
            for x,a,i,count in groups(-.224,.5,15.7):
                part(x,x+a*.315,-.334,.454,red,"stair")
                part(x+a*.315,x+a,-.191,.482,color,"bay")
        elif number==J78:
            # Continuous street bar, three transverse wings and two back links.
            for x,a,i,count in groups(-.5,.5,14.31,3):
                part(x,x+a,.094,.456,color,"street")
            part(-.5,-.187,-.467,.094,red,"west")
            part(-.187,.125,-.451,-.211,color,"link")
            part(.125,.381,-.456,.094,"#cd9782","east")
            part(.381,.5,-.461,-.223,red,"return")
        elif number==J24:
            part(-.051,.051,-.479,.416,color,"centre")
            for s in (-1,1):
                for x,a,i,count in groups(.051,.5,6.148,2):
                    l,r=(x,x+a) if s>0 else (-x-a,-x)
                    part(l,r,-.469,.424 if i%2 else .461,color,"bay")
        elif number==O40:
            part(-.5,-.203,-.448,-.084,color,"tail")
            part(-.5,-.203,.049,.454,color,"tail")
            for s in (-1,1):
                l,r=(-.203,.164) if s==-1 else (.164,.46)
                part(l,r,-.453,.454,color,"centre")
            part(.46,.496,-.129,.133,red,"stair")
        else:
            part(-.402,.402,-.401,.401,color,"core")
            for s in (-1,1):
                for t in (-1,1):
                    l,r=(.281,.402) if s>0 else (-.402,-.281)
                    lz,rz=(.401,.499) if t>0 else (-.499,-.401)
                    part(l,r,lz,rz,color,"blade")
                    l,r=(.402,.496) if s>0 else (-.496,-.402)
                    lz,rz=(.231,.401) if t>0 else (-.401,-.231)
                    part(l,r,lz,rz,red,"brick")
        def exposed(i,nx,nz):
            l,r,B,F,_,_=pieces[i]
            side=nx or nz
            lo,hi,border=(B,F,r if nx>0 else l) if nx else (l,r,F if nz>0 else B)
            spans=[(lo,hi)]
            for j,(L,R,Y,Z,_,_) in enumerate(pieces):
                if i==j:continue
                a,c,edge=(Y,Z,L if nx>0 else R) if nx else (L,R,Y if nz>0 else Z)
                if abs(border-edge)>.0001:continue
                spans=[(v,t) for u,q in spans for v,t in ((u,min(a,q)),(max(u,c),q)) if v+.001<t]
            for l,r in spans:
                mid=(l+r)/2
                if nz<0 and number in (L10,L12) and border<-.45*d:continue
                f=face(border,mid,nx,0) if nx else face(mid,border,0,nz)
                yield f,r-l,mid
        for k,(l,r,B,F,tint,role) in enumerate(pieces):
            x=(l+r)/2
            z=(B+F)/2
            b,e=r-l,F-B
            box(x,0,z,b,base,e,STONE,"plinth")
            box(x,base,z,b,top-base,e,tint)
            box(x,top,z,b,.163,e,cap,"roof")
            if stage>=4:crown()
            for nx,nz in ((0,1),(0,-1),(-1,0),(1,0)):
                for f,span,mid in exposed(k,nx,nz):
                    if span<1.6:continue
                    if stage>=3:
                        facade(f,span,mid,nx,nz)
                        continue
                    cells=max(1,round(span/3.233))
                    unit=span/cells
                    for j in range(n):
                        for i in range(cells):pane(f,(i+.5-cells/2)*unit,bottom(j)+.797,min(1.698,unit*.544))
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
