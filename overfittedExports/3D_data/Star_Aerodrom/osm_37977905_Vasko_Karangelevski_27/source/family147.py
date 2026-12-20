"""Star Aerodrom 147. Distances in metres and bearings in degrees."""
import math

J114,J104,J52,J96,V25,V23,V27=136174326,136174337,136172827,136174339,37977906,37977907,37977905
PLANS={J114:("osm_136174326",42.4,23.5,8,35.9),
       J104:("osm_136174337",24.1,22.5,9,38.1),
       J52:("osm_136172827",54.4,19.8,3,307.7),
       J96:("osm_136174339",54.5,23.6,3,36.45),
       V25:("osm_37977906",23,27.1,10,34),
       V23:("osm_37977907",24.7,25,10,33.4),
       V27:("osm_37977905",24.3,22.7,10,31.4)}
LABELS={k:("Jane Sandanski " if k>100000000 else "Vasko Karangelevski ")+a
        for k,a in zip(PLANS,("114","104","52","96","25","23","27"))}
LIMITS={J114:((35,63),(20,34),(6,13)),J104:((20,32),(18,31),(6,14)),
        J52:((42,78),(16,28),(3,7)),J96:((42,81),(19,31),(3,7)),
        V25:((19,33),(21,34),(7,15)),V23:((20,35),(21,34),(7,15)),
        V27:((20,35),(20,34),(7,15))}
VIEWS={J114:[3,4,0],J104:[6,2,8],J52:[4,0,1],J96:[0,2,7],
       V25:[3,1,0],V23:[0,1,6],V27:[2,5,0]}


def closeups(num,w,d,n):
    if num in (V25,V23,V27,J104):
        return [[w/2+13,2,0,-90,2,41],[w/2+17,1.87*n,3,-80,1,45],
                [w/2+13,3*n+17,10,-61,-38,55],[0,3*n+19,-21,180,-41,53]]
    s=1 if num==J52 else -1
    x={J52:.305,J114:.293,J96:-.279}[num]*w
    return [[x,2.1,s*(d/2+13),0 if s==1 else 180,2,41],[x+5*s,max(3,1.81*n),s*(d/2+16),-12 if s==1 else 168,0,44],
            [x+9,3*n+22,16,-29,-50,55],[x-10,3*n+12,-21,149,-32,45]]

P=2.95
WHITE,IRON,GLASS,STONE="#eeeae0","#41494d","#596673","#a39d92"


def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number])) and 0<=changes<=4 and (stage in range(6) or stage==7 and number==37977905)):
        raise ValueError("outside family 147 limits")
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
            f(u,y+.995,.5*depth,size,pitch-.995,depth,tint,"enclosure")
            pane(f,u,y+1.162,size-.213,1.529,depth-.043)
        else:
            pane(f,u,y+.241,min(4.09,size*.792),2.127)

    def gallery(f,u,y,size,depth,closed):
        # Solid concrete apron, inset grey display and top capping rail.
        f(u,y,depth*.5-.032,size,.174,depth+.093,WHITE,"slab")
        f(u,y+.166,depth-.068,size,.861,.153,"#d4d0c4","apron")
        f(u,y+.616,depth+.038,size-.187,.391,.078,"#778384","screen")
        f(u,y+1.013,depth-.041,size,.082,.166,WHITE,"rail")
        for sign in (-1,1):
            f(u+sign*(size-.124)*.5,y+.141,.5*depth,.124,.928,depth,"#e0dbcf","return")
        if closed:
            f(u,y+1.016,(depth-.073)*.5,size,pitch-1.016,depth-.018,"#d8d1c5","enclosure")
            pane(f,u,y+1.127,size-.167,1.432,depth-.067)
        else:
            pane(f,u,y+.262,size*.811,2.139)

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
    def tower_entry():
        # A continuous lobby joins both balcony stacks at grade.
        span=d*{V25:.227,V23:.246,V27:.253}[number]*.66
        offset={V25:0,V23:.362,V27:-.456}[number]*span
        x0=w*.406
        box((x0+.294*w)/2,base,0,x0-.294*w,ground-.016,span*2,"#b2aea4","lobby")
        g=face(x0,0,1,0)
        door=min(2.586,span*1.013)
        reach={V25:3.654,V23:2.716,V27:1.946}[number]
        entry(g,offset,door,base,reach,"#625046" if number==V25 else WHITE)
        for side in (-1,1):
            lo,hi=sorted((side*span,offset+side*(door*.5+.127)))
            if hi-lo>1.056:
                glazing(g,(lo+hi)*.5,base+.397,hi-lo-.232,1.949,WHITE,GLASS,False,1,.756)
        if number==V25:
            # Fine triangular hood spanning the glazing.
            fold(x0+reach*.5,0,reach+.24,base+2.679,door+1.106,"#574942",.324)
            for sign in (-1,1):
                g(sign*(door*.5+.156),0,reach-.24,.094,base+2.654,.093,IRON,"post")
                g(sign*(door*.5+.139),base+2.61,reach*.5,.111,.193,reach,IRON,"beam")

    def facade(f,a,mid,nx,nz):
        for j in range(levels):
            y=bottom(j)
            state=(number+k*11+j*7+nx*3+nz*5)%17
            closed=changes>0 and state<changes*2
            def win(u=.0,size=.27,h=1.382,sill=.828,t=0):
                pane(f,u*a,y+sill,min(2.745,size*a),h,t)
            def deck(u,size,depth,tint=WHITE,rail=True):
                terrace(f,u*a,y,min(3.622,a*size),depth,tint,closed,rail)
            if stage>=5:
                if number==J104:
                    if j==0:
                        if nx==1 and role=="link":
                            # Short canopy and basement light positions follow 106.
                            entry(f,0,min(a-.656,2.733),.327,4.23,WHITE)
                            for sign in (-1,1):
                                f(sign*(min(a-.656,2.733)*.5+.081),0,3.951,.177,2.936,.167,STONE,"portico")
                            continue
                        if nz and (role=="north")==bool(nz<0):
                            for sign in (-1,1):
                                glazing(f,sign*a*.174,.346,1.13,.584,IRON,"#40474a",False,1,0)
                    if nz and (role=="north")==bool(nz<0):
                        if changes and state<changes*2+1:
                            condenser(f,(.188 if state%2 else -.192)*a,y+.282,.786)
                        if changes and j%4==1:
                            u=a*.302
                            f(u,y+.994,1.061,1.015,.181,.254,"#875938","planter")
                            f(u,y+1.15,1.061,.942,.164,.236,"#656941","foliage")
                elif number in (J114,J52,J96):
                    if j==0 and ((number==J114 and nz<0 and role=="recess") or
                                 (number==J52 and nz>0 and role=="stair") or
                                 (number==J96 and nz<0 and role=="stair")):
                        entry(f,0,min(a-.595,2.732),base,1.748 if number!=J114 else 2.954,"#d1c5b6")
                        continue
                    if number==J114 and role=="red" and nz<0 and j==levels-1:
                        glazing(face(mid,B+.972-1.4555,0,-1),0,top+.342,b*.376,.821,WHITE,GLASS,False,1,0)
                    if changes and nz and role in ("bay","middle","cross") and state<changes*2:
                        condenser(f,(.241 if role=="bay" else .13)*a,y+.194,.798)
                else:
                    if nx and role=="well" and j:
                        extension=(.073 if nx>0 else .064)*w
                        f(0,y,extension*.5-.034,a*.887,pitch,extension+.087,"#645f59","shaft")
                        if changes and (number==V27 or state<changes*5):condenser(face((r if nx>0 else l)+nx*extension,mid,nx,0),0,y+.336,min(a-.192,.818))
                    if nx and role=="light" and changes and j and state<changes*2:
                        condenser(f,-.147*a,y+.238,.726)
                    if nx and role=="shield" and j==0 and mid>0 and number==V25:
                        glazing(f,0,y+.868,a*.442,.713,WHITE,GLASS,False,2,0)
                    if nx and role=="deck" and j:
                        depth=(1.451 if mid<0 else 1.583) if stage==7 and nx>0 else 1.516 if number==V27 else 1.641
                        f(0,y+.991,depth+.079,a*.933,.101,.116,WHITE,"rail")
                        for sign in (-1,1):
                            f(sign*.393*a,y+.583,depth+.092,.047,.438,.058,WHITE,"post")
                        if changes and (j*11+k+number)%6==0:
                            f(0,y+.967,depth+.182,1.238,.154,.231,"#8d5748","planter")
                            f(0,y+1.105,depth+.18,1.189,.143,.216,"#536637","foliage")
                    if nx and role=="deck" and not j and nx<0:
                        win(0,.61,1.298,.873)
            if number==J104:
                if nx:
                    if role=="link":
                        # East lobby is at grade, galleries span the central cut above.
                        if j:
                            for side in (-1,1):
                                terrace(f,side*a*.231,y,a*.422,2.095,"#8a6c4a",False,True)
                    else:
                        f(0,y,.016,a,pitch,.058,"#f6f3eb","shield")
                elif (role=="north")==bool(nz>0):
                    # Only small lights within the two tower slots.
                    win(.083,.138,.722,1.176)
                else:
                    for side in (-1,1):
                        win(side*.424,.066,1.218,.918)
                        win(side*.193,.083,1.262,.879)
                        win(side*.066,.078,1.272,.849)
                        closed=changes>0 and ((state+side*7)%23<changes or (j==0 and nz<0 and side==-1))
                        deck(side*.302,.104,1.045,"#8b643d")
            elif number==J114:
                if nx:
                    if a>9:
                        win(-.311,.116)
                        deck(.014,.22,1.296,"#cca975",False)
                        win(.292,.119)
                    continue
                sign=1 if mid*nz>0 else -1
                if role=="deck":
                    deck(.021,.855,1.113,WHITE)
                elif role=="recess":
                    closed=changes>0 and state<changes
                    deck(-.071*sign,.662,1.194,"#8a6e52")
                elif role=="bay":
                    win(.064*sign,.498,1.173,1.057)
                elif role=="red":
                    win(-.199*sign,.379,1.281,.948)
                    f(a*.418*sign,y,.084,.144,pitch,.216,"#564d46","chase")
                else:win(0,.582,1.305,.885)
            elif number==J52:
                if nx:
                    if a>8:
                        win(-.233,.147)
                        win(.194,.17)
                    continue
                if role=="stair":
                    win(0,.518,1.74,.547)
                elif role=="west":
                    win(-.317,.136)
                    win(.034,.12)
                    deck(.298,.244,.968,"#ba7c60",False)
                elif role=="east":
                    win(-.226,.271)
                    deck(.179,.401,.989,"#ddd8c9",False)
                else:
                    win(.33,.178)
                    win(.054,.172)
                    deck(-.241,.346,.976,"#ddd4c5",nz<0)
            elif number==J96:
                if nx:
                    if a>9:
                        win(-.275,.171)
                        win(.233,.133)
                    continue
                if role=="stair":win(-.051,.47,1.726,.534)
                elif role=="link":continue
                elif role=="bay":
                    win(.234,.252)
                    deck(-.189,.468,1.036,"#965a44",False)
                else:
                    win(-.246,.292,1.264,.872)
                    win(.202,.305,1.365,.877)
            else:
                if nx:
                    if role=="shield":
                        f(0,y+.024,.019,a,.097,.06,"#99523b","course")
                    elif role=="light":
                        win(0,.799,1.199,.97)
                        f(0,y+.124,.044,a,.634,.125,"#ddd9cf","apron")
                    elif role=="deck" and j:
                        closed=changes>0 and (state<changes*2 or (number==V27 and j in (3,5,8)))
                        if stage==7 and number==V27 and nx>0:
                            # Camera 02 shows unequal infills on the two sides of the well.
                            pattern=(1,3,7,9) if mid<0 else (2,5,8,9)
                            closed=changes>0 and (j in pattern or changes>=3 and state<changes)
                            depth=1.451 if mid<0 else 1.583
                            gallery(f,0,y,a*.974,depth,closed)
                            if closed:
                                f(0,y+1.846,depth+.092,a*.89,.063,.071,WHITE,"transom")
                                for side in (-1,1):
                                    f(side*.237*a,y+1.134,depth+.092,.063,1.408,.076,WHITE,"mullion")
                            else:
                                for m in range(10):
                                    f((m-4.5)*.084*a,y+.55,depth+.038,.044,.52,.057,WHITE,"baluster")
                        else:gallery(f,0,y,a*.974,1.516 if number==V27 else 1.641,closed)
                    continue
                if role!="shield" or a<12:continue
                for sign in (-1,1):
                    f(a*sign*.209,y,.045,a*.084,pitch,.147,"#c0bbb0","shaft")
                    win(.209*sign,.063,1.264,.892,.112)
                    closed=changes>0 and (state+sign*7)%21<changes*2
                    gallery(f,sign*a*.326,y,a*.118,1.266,closed)
                closed=changes>0 and (state+k)%11<changes
                gallery(f,0,y,a*.162,1.083,closed)

    def quad(A,B,C,D,tint):
        for p in (A,B,C,A,C,D):mesh["xyz"].extend(p)
        mesh["colors"].extend([tint,tint])
    def fold(x,z,a,h,b,tint,rise,along_z=False,jump=0):
        # Paired sealed roof halves. A higher lip on the second half
        # forms the short vertical flashing visible over the end wall.
        trim=WHITE if number in (J114,J52,J96) else tint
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
        def flue(u,v,rise,size=.452):
            box(u,top+.142,v,size,rise,size,"#93897e","flue")
            box(u,top+.117+rise,v,size+.142,.112,size+.159,IRON,"cap")
        def curb(u,v,width,length,rise,tone):
            for side in (-1,1):
                box(u,top+.141,v+side*length*.5,width+.194,rise,.184,tone,"parapet")
                box(u+side*width*.5,top+.141,v,.184,rise,length,tone,"parapet")
        if number==J104:
            if role=="link":
                box(x,top+.102,z,b*.592,1.423,e*.844,"#cfc6ba","lift")
                hip(x,z,b*.632,top+1.427,e*.881,.524,"#b5a998")
            else:
                side=-1 if role=="north" else 1
                tone="#8c8175" if side<0 else "#b1a597"
                if side<0:
                    fold(x-b*.25,z+side*.407,b*.5+.228,top,e+1.235,"#c6bda8",1.214,False,.134)
                    fold(x+b*.25,z+side*.407,b*.5+.228,top,e+1.235,tone,1.214,False,.134)
                else:fold(x,z+side*.407,b+.489,top,e+1.235,tone,1.216,False,.131)
                for j in range(4):
                    flue(x+b*(j-1.5)*.242,z+(.823 if j%2 else -.656),1.994)
                for s in (-1,1):
                    box(x+s*b*.302,top-.099,z+side*(e*.5+.604),b*.228,.214,1.49,"#544b45","soffit")
        elif number==J114:
            tone="#a95c51" if x<0 else "#a7675c" if role=="red" else "#877a70"
            if role=="recess":
                curb(x,z,b-.232,e-.241,.361,STONE)
                box(x,top+.138,z,b*.873,1.418,e*.419,"#ad9b89","penthouse")
                fold(x,z,b*.952,top+1.491,e*.453,tone,.83,True)
            else:
                over=1.219 if role=="deck" else .402
                fold(x,z,b,top,e+over*2,tone,.943)
                if role=="red":
                    box(x,top+.118,B+.972,b*.617,1.396,2.911,"#c8af97","dormer")
                    fold(x,B+.972,b*.758,top+1.421,3.297,tone,.828,True)
                if role=="bay":
                    for side in (-1,1):flue(x+side*b*.218,z+side*1.164,1.679)
        elif number==J52:
            if role=="west":
                hip(x,z,b+.185,top,e+1.992,1.061,"#b8ab94")
                for sign in (-1,1):flue(x+sign*.716,z+.653,1.838)
            elif role=="stair":
                curb(x,z,b-.226,e-.224,.403,"#a99480")
                box(x,top+.111,z,b*.85,.77,e*.332,"#c9bdad","head")
            else:
                tone="#9a4c44" if x<0 else "#8b807a" if role=="middle" else "#a57f70"
                fold(x,z-e*.25-.463,b,top,e*.5+.926,tone,.89)
                fold(x,z+e*.25+.573,b,top,e*.5+1.146,"#ac6e5f",.816)
                for side in (-1,1):flue(x+side*.391,z+side*1.337,1.478)
        elif number==J96:
            tone="#a65a50" if x<-.178*w or k==9 else "#93877c"
            if role=="link":curb(x,z,b-.218,e-.222,.359,STONE)
            elif role=="stair":
                hip(x,z,b,top,e,.714,tone)
                flue(x,z+.841,1.414)
            else:
                over=.241 if role=="cross" else 1.085
                fold(x,z,b,top,e+over*2,tone,.927,role=="cross")
                if role=="bay":
                    for side in (-1,1):flue(x+side*.894,z+.452,1.548)
        elif k==0:
            # Hipped perimeter around the service head, with an east renewal strip.
            W0=.954*w+1.076
            D0=.922*d+2.344
            A,B0=W0*.5,D0*.5
            ia,ib=.167*w,.145*d
            H=top+1.993
            Y=top+.147
            box(0,top-.202,0,W0,.354,D0,cap,"rim")
            if stage==7 and number==V27:
                # The east repair is a constant-width strip between opposing
                # hip shoulders. Its course ends against the offset lift wall.
                left,right=-.148*w,.064*w
                back,front=-.213*d,.089*d
                X=(left+right)*.5
                Z=(front+back)*.5
                box(X,top+.127,Z,right-left,H-top-.127,front-back,"#998b7e","head")
                box(X,H-.031,Z,right-left+.19,.147,front-back+.152,"#c4baaf","cap")
                box(X-.033*w,H,Z-.017*d,.085*w,.681,.237*d,STONE,"lift")
                box(X-.033*w,H+.657,Z-.017*d,.085*w+.136,.132,.237*d+.123,"#cfc2b3","lift coping")
                quad((-A,Y,-B0),(left,H,back),(right,H,back),(A,Y,-B0),"#b9a497")
                quad((-A,Y,B0),(A,Y,B0),(right,H,front),(left,H,front),"#c9b9a7")
                for edge,inner,tint in ((A,right,"#a56457"),(-A,left,"#a6958e")):
                    s=1 if edge>0 else -1
                    P,Q=(edge,Y,back),(edge,Y,front)
                    U,V=(inner,H,back),(inner,H,front)
                    corners=((Q,P,U,V) if s>0 else (P,Q,V,U))
                    quad(*corners,tint)
                    for z,t in ((back,-B0),(front,B0)):
                        tri=((edge,Y,t),(edge,Y,z),(inner,H,z))
                        if (t>0)!=(s>0):tri=tuple(reversed(tri))
                        for v in tri:mesh["xyz"].extend(v)
                        mesh["colors"].append("#cdb9aa")
                        q=.134 if z==front else -.134
                        strip=((inner,H+.011,z),(edge,Y+.011,z),(edge,Y+.011,z+q),(inner,H+.011,z+q))
                        quad(*(tuple(reversed(strip)) if q*s>0 else strip),STONE)
                for a,c in ((-.34,-.277),(-.311,.151),(.149,-.283),(.291,.233),(.116,-.094)):
                    flue(w*a,d*c,2.116,.459)
                return
            box(0,top+.126,0,ia*2,H-top-.126,ib*2,"#a59581","head")
            for side in (-1,1):
                tone="#b28e78" if number==V25 else "#b29683" if number==V23 else "#b89e8d"
                quad((-side*A,Y,side*B0),(side*A,Y,side*B0),(side*ia,H,side*ib),(-side*ia,H,side*ib),tone)
                def point(q,upper):
                    return (side*(ia if upper else A),H if upper else Y,-q*side*(ib if upper else B0))
                for i,j in [(-1,-.324),(-.324,.324),(.324,1)]:
                    patch=number==V27 and side>0 and i==-.324
                    quad(point(i,False),point(j,False),point(j,True),point(i,True),"#9f6150" if patch else tone)
                for q in (-1,1):
                    flue(side*w*.247,q*d*.205,2.408,.479)
            box(0,top+1.915,0,ia*2+.134,.144,ib*2+.11,"#877568","head cap")
            box(-.04*w,H-.03,-.032*d,ia*1.27,1.383,ib*1.146,"#917a68","lift")
            hip(-.04*w,-.032*d,ia*1.363,H+1.319,ib*1.228,.587,"#756759")
            flue(.101*w,.092*d,2.897,.518)
    h=n*P
    color={J114:"#e5daca",J104:"#e4d8c0",J52:"#dabda7",J96:"#e5dfcf",
           V25:"#ac553b",V23:"#b05b46",V27:"#ab543c"}[number]
    cap={J114:"#94887b",J104:"#867767",J52:"#955643",J96:"#a6897a",
         V25:"#7c6359",V23:"#786050",V27:"#745f51"}[number]
    if stage>=2:
        base={J114:.806,J104:1.324,J52:.767,J96:.716,V25:.684,V23:.624,V27:.619}[number]
        pitch={J114:2.835,J104:2.805,J52:2.854,J96:2.842,V25:2.841,V23:2.842,V27:2.836}[number]
        ground={J114:2.934,V25:3.027,V23:2.943,V27:2.991}.get(number,pitch)
        def bottom(j):
            return base if j==0 else base+ground+pitch*(j-1)
        total=bottom(n)
        pieces=[]
        def part(l,r,back,front,tint,role):
            assert l<r and back<front
            pieces.append((l*w,r*w,back*d,front*d,tint,role))
        def groups(l,r,target,minimum=1):
            count=max(minimum,round(w*(r-l)/target))
            span=(r-l)/count
            for i in range(count):
                yield l+span*i,span,i,count
        if number==J114:
            for x,a,i,count in groups(-.479,.493,20.411,2):
                flip=1 if i%2==0 else -1
                def wing(l,r,B,F,c,t):
                    if flip<0:l,r=1-r,1-l
                    part(x+l*a,x+r*a,B,F,c,t)
                wing(0,.201,-.367,.302,"#e0dbce","end")
                wing(.201,.416,-.392,.426,"#9d7163","red")
                wing(.416,.587,-.311,.314,"#9f8473","recess")
                wing(.587,.877,-.463,.427,color,"bay")
                wing(.877,1,-.401,.261,"#d1c2a7","deck")
        elif number==J104:
            part(-.484,.484,-.415,-.092,color,"north")
            part(-.272,.272,-.092,.092,"#d0c1ae","link")
            part(-.482,.482,.092,.408,color,"south")
        elif number==J52:
            part(-.459,-.172,-.46,.298,"#e4dcd1","west")
            part(-.172,.048,-.349,.466,color,"middle")
            part(.048,.107,-.268,.416,"#a56852","stair")
            part(.107,.289,-.381,.463,"#dfd9cf","middle")
            part(.289,.346,-.312,.298,"#ab6e52","stair")
            part(.346,.494,-.46,.218,"#d8cdbc","east")
        elif number==J96:
            for x,a,i,count in groups(-.486,.487,17.716,3):
                step=.036 if i==0 else -.029 if i==1 else 0
                part(x,x+.303*a,-.382+step,.347,color,"cross")
                part(x+.303*a,x+.49*a,-.311+step,.255,"#ad7863","stair")
                part(x+.49*a,x+.906*a,-.405+step,.355,"#d5c9b9","bay")
                part(x+.906*a,x+a,-.207,.182,"#bbad9b","link")
        else:
            # Brick tower pair of side shields and independent central galleries.
            span={V25:.227,V23:.246,V27:.253}[number]
            gap={V25:.029,V23:.033,V27:.036}[number]
            part(-.478,.476,-.463,-span,color,"shield")
            part(-.421,.419,-span,-.66*span,"#c0bdb4","light")
            part(-.402,.389,-.66*span,-gap,"#d4d1c9","deck")
            part(-.337,.316,-gap,gap,"#625852","well")
            part(-.402,.389,gap,.66*span,"#d4d1c9","deck")
            part(-.421,.419,.66*span,span,"#cbc8bc","light")
            part(-.478,.476,span,.459,color,"shield")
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
                f=face(border,mid,nx,0) if nx else face(mid,border,0,nz)
                yield f,r-l,mid
        for k,(l,r,B,F,tint,role) in enumerate(pieces):
            x=(l+r)/2
            z=(B+F)/2
            b,e=r-l,F-B
            levels=n
            top=bottom(levels)
            box(x,0,z,b,base,e,STONE,"plinth")
            box(x,base,z,b,top-base,e,tint)
            box(x,top,z,b,.163,e,cap,"roof")
            if stage>=4:crown()
            if stage>=5 and k==0 and number in (V23,V25,V27):
                tower_entry()
                for sign in (-1,1):
                    box(0,top-.701,sign*(d*.461+1.048),w*.954+1.076,.856,.281,"#775c52","fascia")
                    box(sign*(w*.477+.418),top-.701,0,.261,.856,d*.922+2.321,"#775c52","fascia")
                    for i in range(round(d*2.35)):
                        box(sign*(w*.477+.547),top-.663,(i-(round(d*2.35)-1)/2)*(d*.922+2.16)/round(d*2.35),.061,.789,.059,"#675448","rib")
            for nx,nz in ((0,1),(0,-1),(-1,0),(1,0)):
                for f,span,mid in exposed(k,nx,nz):
                    if span<1.6 and not (stage>=5 and role=='well' and nx):continue
                    if stage>=3:
                        facade(f,span,mid,nx,nz)
                        continue
                    cells=max(1,round(span/3.233))
                    unit=span/cells
                    for j in range(levels):
                        for i in range(cells):pane(f,(i+.5-cells/2)*unit,bottom(j)+.597,min(1.698,unit*.544))
        return finalize() if stage>=4 else rows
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
