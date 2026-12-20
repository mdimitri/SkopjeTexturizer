"""Star Aerodrom 123 review recipes. Coordinates and dimensions in metres."""
import math

A20,A18,J64,J12,J10,K50,D4=38003574,38003587,136172518,489591143,489591145,127517701,127517699
PLANS={A20:("osm_38003574",84.2,19.4,8,35),
       A18:("osm_38003587",77.3,15.2,4,34),
       J64:("osm_136172518",63.4,26.5,9,39),
       J12:("osm_489591143",60.1,20.3,8,34),
       J10:("osm_489591145",80.8,21.2,8,305),
       K50:("osm_127517701",72.7,15.3,5,32),
       D4:("osm_127517699",102.2,25.8,5,302)}
LABELS={A20:"ASNOM 20",A18:"ASNOM 18",J64:"Jane Sandanski 64",J12:"Jane Sandanski 112",
        J10:"Jane Sandanski 110",K50:"Kosta Novakovic 50 (partial)",D4:"Angel Dimovski 4"}
LIMITS={A20:((53,128),(16,28),(5,13)),A18:((45,114),(12,23),(3,8)),J64:((44,102),(22,38),(6,15)),
        J12:((43,97),(17,31),(6,13)),J10:((53,132),(17,30),(6,13)),
        K50:((41,114),(12,24),(4,9)),D4:((64,154),(21,33),(4,9))}
VIEWS={A20:[14,16,9],A18:[0,1,7],J64:[4,16,13],J12:[10,12,11],J10:[10,14,7],
       K50:[0,4,14],D4:[4,9,5]}


def closeups(num,w,d,n):
    s=-1 if num in (A20,A18,J64,J12) else 1
    x={A20:-w*.109,A18:w*.336,J64:w*.294,J12:-w*.234,J10:w*.319,K50:0,D4:0}[num]
    return [[x,2.1,s*(d/2+13),0 if s==1 else 180,2,37],[x+5*s,max(3,2*n),s*(d/2+16),-12 if s==1 else 168,0,44],
            [x+9,3*n+22,16,-29,-50,55],[x-10,3*n+12,-21,149,-32,45]]

P=2.95
WHITE,IRON,GLASS,STONE="#eeeae0","#41494d","#596673","#a39d92"


def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number])) and 0<=changes<=4 and stage in range(7 if number==D4 else 6)):
        raise ValueError("outside family 123 limits")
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
    def dining(f,b):
        shade="#4b3931"
        extent=2.076
        height=.871
        f(0,0,.988,b*1.127,height,2.186,"#bcae96","foundation")
        f(0,3.291,1.176,b*1.179,.197,2.513,shade,"veranda")
        for t in (-1,1):
            u=t*b*.31
            glazing(f,u,height,b*.47,2.413,shade,"#424b46",False,4,.828)
            f(t*.539*b,height,extent/2,.137,2.483,extent+.122,"#5c655c","screen")
            f(t*.539*b,height,extent,.146,2.489,.154,shade,"post")
            f(u,height,extent,b*.449,.931,.099,shade,"rail")
            f(u,height+.101,extent+.058,b*.428,.721,.052,"#54604c","glass")
        glazing(f,0,height,.144*b,2.386,shade,"#504d44",True,1,.778)
        entrance_width=1.856
        for k in range(6):
            run=.31*(6-k)
            f(0,height*k/6,extent+run/2-.022,entrance_width,height/6,run+.104,"#ab9581","step")
            for t in (-1,1):
                u=t*(entrance_width-.076)/2
                f(u,height*(k+1)/6-.07,extent+run-.15,.05,.937,.057,IRON,"post")
                f(u,height*(k+1)/6+.837,extent+run-.15,.06,.062,.358,IRON,"rail")
                f(u,height*k/6+.859,extent+run,.054,height/6+.031,.062,IRON,"rail")
        fold(w*.446+1.183,z,2.537,3.416,3.991,shade,.624)
    def housing(f,b,role,sign):
        for j in range(levels):
            y=base+p*j
            state=(number+j*11+sign*7+k*3)%17
            closed=changes>0 and state<changes*2
            def win(u,a,yy=.792,hh=1.433,t=0):
                pane(f,u*b,y+yy,min(a*b,2.184),hh,t)
            def deck(u,a,tint,rail=False,depth=1.21):
                terrace(f,u*b,y,min(a*b,3.717),depth,tint,closed,rail)
            if stage>=5:
                if number==A20 and role!="joint":
                    for t in (-1,1):
                        f(t*b*.073,y+.227,.217,b*.042,.293,.123,"#dfd7c6","spandrel")
                if j and changes and state<changes*2:
                    if number==A20 and role!="joint":condenser(f,b*.224,y+.139)
                    if number==A18 and role!="link" and j<levels-1:condenser(f,b*.239,y+.185)
                    if number==J64 and role in ("body","north","south"):condenser(f,b*.236,y+.168)
                    if number in (J10,J12) and role=="court":condenser(f,-b*.377,y+.171)
                    if number==J10 and role=="fin":condenser(f,0,y+.142)
                    if number in (K50,D4) and role in ("body","bay"):condenser(f,-b*.336,y+.176)
                if not j and sign<0:
                    if number==A20 and role!="joint":
                        basef=face(x,z-e*.5-.729,0,-1)
                        entry(basef,0,min(2.774,b*.081),base,1.173,IRON)
                    elif number==A18 and role!="link":
                        entry(f,0,min(b*.219,3.612),base,1.173,"#745144")
                        for t in (-1,1):
                            glazing(f,t*b*.306,.376,b*.296,2.315,WHITE,bars=3)
                        continue
                    elif number==J64 and role in ("body","north"):
                        entry(f,0,min(b*.26,3.511),base,1.707,IRON)
                        for t in (-1,1):win(t*.326,.157)
                        continue
                    elif number==J12 and role=="court":
                        if k==2:entry(f,0,b*.31,base,1.542,"#69594a")
                        else:glazing(f,0,.164,b*.869,2.461,WHITE,bars=5)
                        if k==2:
                            for t in (-1,1):win(t*.36,.128)
                        continue
                if not j and sign>0:
                    if number==J10 and role=="stack":
                        entry(f,0,min(2.813,b*.616),base,1.326,"#79614a")
                        continue
                    if number==K50 and role=="link":
                        entry(f,0,min(2.923,b*.631),base,1.521,"#675e52")
                        continue
                    if number==D4 and role=="body":
                        f(0,0,-.021,b,p,.119,"#575453","base")
                        for t in (-1,1):
                            glazing(f,t*b*.286,.214,b*.368,p-.41,IRON,"#525c63",bars=4)
                        glazing(f,0,.169,b*.162,2.589,IRON,"#4f5b5e",True,1)
                        continue
            if number==A20 and role!="joint":
                f(0,y,.362,b*.108,p,.771,WHITE,"shaft")
                for t in (-1,1):
                    f(t*b*.073,y,.096,b*.041,p,.208,IRON,"screen")
                    f(t*b*.136,y,.224,b*.086,p,.461,red,"brick")
                    f(t*b*.406,y,.178,b*.089,p,.387,red,"brick")
                    win(t*.223,.069)
                    if j:deck(t*.31,.106,"#c1ae95",True,1.389)
                    else:win(t*.31,.077)
            elif number==A18 and role!="link":
                if j==levels-1:f(0,y,.057,b,p,.155,"#d4c7b5","attic")
                for t in (-1,1):
                    win(t*.41,.051,t=.099 if stage<5 or j==levels-1 else 0)
                    win(t*.243,.082,t=.099 if stage<5 or j==levels-1 else 0)
                    deck(t*.081,.156,"#b8a595",True)
            elif number==J64 and role in ("body","north","south","shoulder"):
                for t in (-1,1):
                    f(t*.367*b,y,.141,b*.097,p,.314,red if role!="body" else WHITE,"strip")
                    win(t*.237,.136)
                    deck(t*.088,.166,"#aa725e",False,1.448)
            elif number in (J12,J10):
                if role=="lower":
                    for t in (-1,1):win(t*.329,.121)
                    deck(0,.224,"#c2af8c",True)
                elif role in ("court","stack"):
                    if role=="court":
                        win(-.377,.129)
                        win(.007,.112)
                        deck(-.191,.191,"#ddd1bb",True,1.344)
                        deck(.267,.231,"#e1d3bb",True,1.344)
                    else:
                        deck(0,.441,"#b69572",True,1.476)
                        win(.352,.158)
                        win(-.352,.158)
                elif role in ("stair","turret"):
                    win(-.274,.231)
                    deck(.161,.447,"#b79669",True,1.673)
                else:win(0,.441)
            elif number==K50 and role=="bay":
                for t in (-1,1):
                    win(t*.327,.189)
                    deck(t*.105,.202,"#b4ab96",False,1.021)
            elif number==D4 and role=="body":
                if stage>=6 and j:
                    slab="#a79d8f"
                    for t in (-1,1):
                        f(t*b*.45,y,.343,b*.085,p,.735,"#b7b0a7","pier")
                        u=t*b*.346
                        extent=.539 if (k)%2 else .867
                        f(u,y,extent*.5,b*.139,p,extent+.037,slab,"oriel")
                        pane(f,u,y+.786,b*.126,1.371,extent)
                        tint=("#827a72","#b9b09e","#d6cdb9","#8b857b")[(state+t)%4]
                        depth=1.46 if t>0 else 1.314
                        closed=(state+3*t)%8<changes*2
                        terrace(f,t*.153*b,y,b*.211,depth,tint,closed,not closed)
                        f(t*b*.264,y,depth*.5,.135,p,depth+.065,"#c4baaa","return")
                    f(0,y,.145,.081*b,p,.316,"#a39c91","spine")
                    if j==levels-1:f(0,y+p-.067,.827,b*.891,.181,1.798,STONE,"eave")
                elif j:
                    for t in (-1,1):
                        win(t*.346,.139)
                        deck(t*.155,.169,"#bbb4a7",False,1.126)
                else:glazing(f,0,.316,b*.914,2.173,bars=max(2,round(b/1.524)))
                f(0,y,.042,b,.133,.154,"#c9bfb1","band")
            elif number==D4 and role=="stub":
                win(0,.344)
            else:
                win(0,.334)
    def flank(f,b,sign):
        if number in (D4,J64) and role in ("head","north","south"):
            f(0,0,.021,b,base,.124,"#6e655a","plinth")
        for j in range(levels):
            y=base+p*j
            if stage>=5 and not j:
                if number==A20 and sign>0:
                    dining(f,b)
                    continue
                if number==D4:
                    f(0,0,.012,b,base+p,.108,"#65625d","base")
                    if role=="stub":
                        glazing(f,0,.431,b*.678,2.163,IRON,bars=3)
                        f(0,2.535,.734,b*.711,.229,1.523,"#817c6c","awning")
                        for t in (-1,1):
                            f(t*b*.331,.113,1.411,.091,2.439,.088,IRON,"post")
                    else:
                        u=sign*b*.285
                        glazing(f,u,.761,2.646,2.228,"#8e3b32","#595052",True,1,.786)
                        f(u,2.933,.408,2.983,.148,.946,"#6e665b","canopy")
                        f(u,0,.526,2.664,.767,1.189,"#858074","landing")
                        length=6.341
                        angle=math.atan2(.761,length)
                        xpos=x+sign*(pieces[k][2]*.5+1.109+length/2)
                        zz=z+e/2-b/2-sign*u
                        box(xpos,.191,zz,math.hypot(.761,length),.211,1.856,"#92867d","ramp",roll=-sign*angle)
                        for t in (-1,1):
                            for m in range(9):box(xpos+sign*length*(m/8-.5),.761*(1-m/8)-.054,zz+t*.881,.061,.942,.061,"#984535","post")
                            box(xpos,1.196,zz+t*.881,math.hypot(.761,length)+.079,.057,.063,"#993a32","rail",roll=-sign*angle)
                        glazing(f,-u,.591,b*.325,1.972,IRON,bars=3)
                    continue
            if number==J64 and role!="shoulder":
                if role=="bridge":continue
                f(0,y,.024,b*.36,p,.083,WHITE,"panel")
                pane(f,b*.259,y+.809,b*.128,1.393)
                if j<levels-2:
                    f(-b*.277,y,.227,b*.217,p,.51,red,"oriel")
                    pane(f,-b*.277,y+.764,b*.169,1.382,.438)
            elif number==A20:
                f(0,y,.067,b*.208,p,.181,red,"brick")
                for t in (-1,1):terrace(f,t*b*.273,y,b*.266,1.123,"#b9a799",(j+t+2)%8<changes,True)
            elif number==A18:
                if j==levels-1:f(0,y,.087,b,p,.191,"#d7cdb5","attic")
                for t in (-1,1):pane(f,t*b*.139,y+.232 if j<levels-1 else y+.78,.774,2.086 if j<levels-1 else .798,.149 if j==levels-1 else 0)
            elif number==J10 and sign<0:
                for t in (-1,1):
                    f(t*b*.239,y,1.013,b*.269,p,2.09,WHITE if t>0 else red,"bay")
                    pane(f,t*b*.307,y+.891,1.164,1.292,2.026)
                pane(f,0,y+.329,1.205,1.858)
            elif number==K50:
                pane(f,0,y+.185,.831,2.18)
                f(b*.314,y,.207,b*.279,p,.453,"#ac926e","brick")
                pane(f,b*.314,y+.709,1.147,1.281,.415)
            elif number==D4:
                deep=.807 if stage>=6 else .126
                f(0,y,deep*.5 if stage>=6 else .071,b*.279,p,deep+.063,"#bfb9ad","panel")
                pane(f,0,y+.669,1.44,1.436,deep)
                if stage>=6:
                    if role=="stub":
                        u=-sign*b*.21
                        f(u,y,.086,b*.131,p,.186,"#8a847b","slot")
                        pane(f,u,y+.756,b*.101,1.714,.131)
                        if changes and j%2==0:condenser(f,u,y+.073,.693)
                    else:
                        pane(f,sign*b*.273,y+.483,b*.148,1.813)
                        f(sign*b*.382,y,.062,.141,p,.18,"#92877c","pipe")
                if role=="head":
                    pane(f,b*.253,y+.439,b*.137,1.805)
            else:
                for t in (-1,1):pane(f,t*b*.234,y+.852,min(1.751,b*.175),1.345)

    def quad(A,B,C,D,tint):
        for p in (A,B,C,A,C,D):mesh["xyz"].extend(p)
        mesh["colors"].extend([tint,tint])
    def fold(x,z,a,h,b,tint,rise,along_z=False,jump=0):
        # Paired sealed roof halves. A higher lip on the second half
        # forms the short vertical flashing visible over the end wall.
        trim=WHITE if number in (J10,J12,A18) else tint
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


    def covering():
        def vent(X,Z,rise=1.914):
            box(X,top+.077,Z,.467,rise,.516,STONE,"vent")
            box(X,top+rise+.005,Z,.526,.181,.592,IRON,"cap")
        def dormer(X,side,breadth,depth=1.91):
            Z=z+side*(e/2-.224)
            box(X,top+.121,Z,breadth,1.549,depth,"#bfae9a","attic")
            glazing(face(X,Z+side*depth/2,0,side),0,top+.301,breadth*.827,1.132,WHITE,bars=1,split=0)
            fold(X,Z,breadth+.243,top+1.653,depth+.317,cap,.603,True)
        def mono():
            lo=top+.27
            hi=lo+1.611
            left=x-b*.52
            right=x+b*.52
            Z=z+e*.572*(1 if role=="south" else -1)
            back=(z+(.507*e if role=="north" else -.507*e)) if stage>=5 else 2*z-Z
            A,B,C,D=(left,lo,Z),(left,hi,back),(right,hi,back),(right,lo,Z)
            E,F,G,H=[(u,top+.089,v) for u,_,v in (A,B,C,D)]
            def panel(a,b,c,d,cc):
                if Z<z:quad(a,b,c,d,cc)
                else:quad(d,c,b,a,cc)
            panel(A,B,C,D,cap)
            panel(E,H,G,F,WHITE)
            panel(A,D,H,E,WHITE)
            panel(B,A,E,F,WHITE)
            panel(C,B,F,G,WHITE)
            panel(D,C,G,H,WHITE)
            box(x,hi-.074,back,b*1.044,.139,.125,IRON,"ridge")
        if number==A20 and role!="joint":
            tone="#a55e4d" if role=="wing" else "#a19081" if not k else "#b1a597"
            fold(x,z,b+.02,top+.129,e+.927,tone,1.825)
            for s in (-1,1):
                dormer(x+s*b*.276,-1,min(3.018,b*.142),2.581)
                fold(x+s*b*.247,z+.261*e,b*.262,top+.13,e*.701,tone,1.893,True)
                vent(x+s*.163*b,z-.059*e,2.074)
                box(x,top+.067,z+s*e*.5,b*.194,.293,2.233,"#c9bdaa","eave")
        elif number==A18 and role!="link":
            tone="#9c8b7f" if role!="west" else "#876360"
            fold(x,z,b+.71,top+.129,e+1.279,tone,1.324,False,.23)
            for s in (-1,1):
                vent(x+s*.143*b,z,1.814)
                box(x,top+.028,z+s*(e*.5+.469),b*.347,.216,1.751,"#b3a38e","eave")
            if role=="inner":fold(x+b*.153,z+e*.394,b*.198,top+.124,e*.471,"#995347",1.17,True)
        elif number==J64:
            if role in ("north","south"):mono()
            else:
                tone="#9b5846" if role=="body" and tint==red else "#816c61"
                hip(x,z,b+.423,top+.181,e+.624,1.794,tone)
                for s in (-1,1):vent(x+s*b*.217,z)
                if role=="body":
                    dormer(x,-1,b*.246)
                    box(x,top+.128,z+e*.5,b*.351,.178,3.575,STONE,"eave")
        elif number==J12:
            if role=="turret":
                fold(x,z,b+.156,top+.164,e+.934,"#d1c7af",1.121,True)
                for s in (-1,1):dormer(x,s,b*.575,2.951)
            elif role=="court":
                fold(x,z,b+.056,top+.128,e+1.891,"#d4cbb7",1.42)
                dormer(x,-1,b*.206)
                for s in (-1,1):vent(x+s*b*.297,z,1.764)
            else:
                hip(x,z,b+.112,top+.168,e+.116,1.216,"#b6aca1")
        elif number==J10:
            tone="#a45544" if abs(x-.088*w)<w*.104 else "#9a8d7e"
            fold(x,z,b+.023,top+.145,e+.284,tone,1.143,role!="stack")
            if role=="stair":
                vent(x,z+.131*e)
                if not k:
                    for s in (-1,1):fold(x-b*.391,z+s*e*.239,b*.521+2.552,top+.156,e*.302,tone,1.388)
            if role=="stack":
                for s in (-1,1):dormer(x,s,b*.484,2.218)
        elif number==K50:
            tone=("#978678","#957c70","#ab6757","#a69787")[(k//2)%4]
            fold(x,z,b+.017,top+.113,e+.812,tone,1.424)
            if role=="bay":
                for s in (-1,1):
                    hip(x,z+s*e*.318,b*.486,top+.177,e*.611,1.558,tone)
                    vent(x+s*b*.153,z,1.638)
        elif number==D4:
            fold(x,z,b+.01,top+.126,e+.331,"#e3ddd2",.812,role=="head",.137)
            if role=="body":
                for s in (-1,1):
                    box(x,top+.034,z+s*(e/2+.451),b*.692,.248,1.884,"#dad2c5","eave")
                vent(x+b*.167,z,1.246)

    h=n*P
    color={A20:"#d3cabe",A18:"#aa5945",J64:"#d8cfc6",J12:"#d8d1c5",
           J10:"#cbbfb2",K50:"#b7a792",D4:"#b3ada3"}[number]
    cap={A20:"#9a5842",A18:"#564b41",J64:"#756c68",J12:"#775449",
         J10:"#714734",K50:"#645c55",D4:"#675e57"}[number]
    if stage>=2:
        red={A20:"#aa553e",A18:"#aa513a",J64:"#bc735e",J12:"#965f52",
             J10:"#a55644",K50:"#b38e6c",D4:"#b5aa9a"}[number]
        p={A20:2.912,A18:2.896,J64:2.944,J12:2.834,
           J10:2.851,K50:2.84,D4:2.92}[number]
        base={A20:.564,A18:.337,J64:.453,J12:.451,J10:.496,K50:1.291,D4:.163}[number]
        pieces=[]
        def part(l,r,back,front,tint,role,levels=n):
            assert l<r and back<front
            pieces.append(((l+r)*w/2,(back+front)*d/2,(r-l)*w,(front-back)*d,tint,role,levels))
        def groups(l,r,target,minimum=1):
            count=max(minimum,round(w*(r-l)/target))
            span=(r-l)/count
            for i in range(count):
                yield l+span*i,span,i,count
        if number==A20:
            for x,a,i,count in groups(-.5,.143,27.1):
                part(x,x+a,-.439,.219,color,"trunk")
            part(.143,.184,-.424,.521,color,"joint")
            for x,a,i,count in groups(.184,.446 if stage>=5 else .5,26.8):
                part(x,x+a,-.107,.523,color,"wing")
        elif number==A18:
            part(-.5,-.151,-.551,.231,color,"west")
            part(-.151,-.107,-.097,.369,"#c0ab91","link",n-1)
            part(-.107,.144,-.189,.509,color,"inner")
            part(.144,.188,-.161,.371,"#c0ab91","link",n-1)
            part(.188,.5,-.313,.376,color,"east")
        elif number==J64:
            part(-.5,-.282,-.374,.338,color,"shoulder",n-1)
            for x,a,i,count in groups(-.282,.259,17.1):
                part(x,x+a,-.154,.359,red if i%2 else color,"body",n-2)
            part(.259,.316,-.026,.321,color,"throat",n-3)
            part(.316,.5,-.432,-.049,color,"north")
            part(.316,.5,-.049,.011,red,"bridge",n-2)
            part(.316,.5,.011,.384,color,"south")
        elif number==J12 and stage>=3:
            part(-.5,-.445,-.371,.277,color,"shoulder")
            part(-.445,-.348,-.474,.261,red,"turret")
            for x,a,i,count in groups(-.348,.006,10.65):
                part(x,x+a,-.315,.153,color,"court")
            part(.006,.103,-.461,.283,red,"turret")
            part(.103,.158,-.371,.277,color,"shoulder")
            part(.158,.5,-.064,.5,"#dbd0c0","lower",n-3)
        elif number==J12:
            for x,a,i,count in groups(-.5,.158,19.7):
                part(x,x+.29*a,-.486,.259,red,"turret")
                part(x+.29*a,x+.83*a,-.321,.146,color,"court")
                part(x+.83*a,x+a,-.412,.275,color,"shoulder")
            part(.158,.5,-.064,.5,"#dbd0c0","lower",n-3)
        elif number==J10:
            for x,a,i,count in groups(-.5,.372,17.7,2):
                part(x,x+a*.317,-.477,.426,red,"stair")
                part(x+a*.317,x+a*.697,-.272,.369,color,"stack")
                part(x+a*.697,x+a,-.457,.297,color,"fin")
            part(.372,.5,-.319,.5,"#ded5c4","lower",n-3)
        elif number==K50:
            for x,a,i,count in groups(-.5,.5,18.3):
                part(x,x+a*.685,-.487,.472,"#c1b19b","bay")
                part(x+a*.685,x+a,-.298,.327,red,"link")
        else:
            part(-.484,-.437,-.496,-.139,WHITE,"stub")
            part(-.437,-.322,-.496,.487,WHITE,"head")
            for x,a,i,count in groups(-.322,.354,17.287):
                part(x,x+a,-.288,.336,color,"body")
            part(.354,.454,-.481,.412,WHITE,"head")
            part(.454,.516,-.481,-.139,WHITE,"stub")
        def grid(f,width):
            count=max(1,round(width/3.07))
            pitch=width/count
            for j in range(levels):
                for i in range(count):pane(f,(i+.5-count/2)*pitch,base+j*p+.782,pitch*.507)
        for k,(x,z,b,e,tint,role,levels) in enumerate(pieces):
            top=base+p*levels
            box(x,0,z,b,base,e,STONE,"plinth")
            box(x,base,z,b,top-base,e,tint)
            box(x,top,z,b,.175,e+.191,cap,"roof")
            if stage>=4:covering()
            for sign in (-1,1):
                f=face(x,z+sign*e/2,0,sign)
                if stage>=3:
                    if not (number==J64 and ((role=="north" and sign>0) or (role=="south" and sign<0) or role=="bridge")) and not (number in (J10,J12) and role=="lower" and sign>0):
                        housing(f,b,role,sign)
                    if (sign<0 and k==0) or (sign>0 and k==len(pieces)-1) or (number==J64 and role=="north" and sign>0):
                        flank(face(x+sign*b/2,z,sign,0),e,sign)
                    if number==D4 and role=="head" and x*sign>0:
                        end=.139*d
                        exposed=z+e/2+end
                        flank(face(x+sign*b/2,.5*exposed-end,sign,0),exposed,sign)
                    continue
                grid(f,b)
                if (sign<0 and k==0) or (sign>0 and k==len(pieces)-1):
                    grid(face(x+sign*b/2,z,sign,0),e)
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
