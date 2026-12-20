"""Star Aerodrom 144. Distances in metres and bearings in degrees."""
import math

J84,J18,J100,J9,A12,J7,J10,PETKA=489591138,489591140,136174325,44660204,38003576,38002608,38084121,922282960
PLANS={J84:("osm_489591138",18,16.9,5,37.1),
       J18:("osm_489591140",20.9,19.7,5,37.5),
       J100:("osm_136174325",46.3,25.8,5,36.1),
       J9:("osm_44660204",42.8,31.1,2,34.5),
       A12:("osm_38003576",47.4,14.7,8,351.3),
       J7:("osm_38002608",25.4,22.6,11,37.4),
       J10:("osm_38084121",47,13.6,5,303),
       PETKA:("osm_922282960",9.6,5.4,1,2.6)}
LABELS={k:"Jane Sandanski "+a for k,a in zip(PLANS,("84 (return)","118 (return)","100","9A"))}
LABELS.update({A12:"ASNOM 12",J7:"Jane Sandanski 7",J10:"Jane Sandanski 10",PETKA:"St. Paraskeva chapel"})
LIMITS={J84:((16,26),(14,24),(4,9)),J18:((17,29),(16,28),(4,10)),
        J100:((35,63),(20,34),(4,10)),J9:((34,61),(25,41),(2,4)),
        A12:((41,72),(13,22),(6,13)),J7:((21,35),(19,31),(8,16)),
        J10:((39,62),(12,20),(4,9)),PETKA:((8,13),(5,7),(1,1))}
VIEWS={J84:[2,0,1],J18:[2,4,3],J100:[0,7,5],J9:[2,3,1],
       A12:[7,4,2],J7:[0,10,2],J10:[0,1,5],PETKA:[0,1,2]}


def closeups(num,w,d,n):
    if num==PETKA:
        return [[-w/2-9,2,0,90,4,44],[2,5,12,-10,1,45],
                [9,16,6,-57,-43,55],[-8,14,-10,142,-33,45]]
    s=-1 if num in (A12,J18) else 1
    x={J100:.319,J9:-.194,A12:-.17,J10:.274}.get(num,0)*w
    return [[x,2.1,s*(d/2+13),0 if s==1 else 180,2,41],[x+5*s,max(3,1.81*n),s*(d/2+16),-12 if s==1 else 168,0,44],
            [x+9,3*n+22,16,-29,-50,55],[x-10,3*n+12,-21,149,-32,45]]

P=2.95
WHITE,IRON,GLASS,STONE="#eeeae0","#41494d","#596673","#a39d92"


def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number])) and 0<=changes<=4 and stage in range(7 if number in (J10,A12,J7,J9) else 6)):
        raise ValueError("outside family 144 limits")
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

    def radial(cx,z,r,theta):
        sn,cs=math.sin(theta),math.cos(theta)
        def f(u,y,t,a,b,c,color,tag="wall",finish=None):
            box(cx+sn*(r+t)+cs*u,y,z+cs*(r+t)-sn*u,a,b,c,color,tag,finish,yaw=theta)
        return f
    def lancet(f,u,y,a,b):
        glazing(f,u,y,a,b,WHITE,"#414e51",False,0,0)
        count=48 if stage>=5 and a>1 else 10
        for i in range(count):
            half=(a-.124)*.5
            v=half*(i/5-.9) if count==10 else half*((2*i+1)/count-1)
            f(u+v,y+b-.08,.095,half*(.202 if count==10 else 2.01/count),math.sqrt(half**2-v*v)+.02,.054,"#414e51","arch")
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
    def arcade(f,a,y):
        count=max(3,round(a/5.38))
        unit=a/count
        for i in range(count):
            u=(i+.5-count/2)*unit
            for sign in (-1,1):
                f(u+sign*(unit*.5-.132),0,1.828,.269,y+3.438,.411,WHITE,"post")
            bars=64 if stage>=6 else 32
            for j in range(bars):
                t=(j+.5)/(bars/2)-1
                drop=1.938*(1-math.sqrt(1-t*t))
                f(u+t*unit*.5,y+3.357-drop,1.828,unit/bars+.003,.313+drop,.345,WHITE,"arch")
        f(0,y+3.493,.921,a,.264,1.99,WHITE,"arcade")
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
                if number in (J84,J18,J100,A12,J7,J10):
                    street=-1 if number in (J18,A12) else 1
                    if nz==street and role=="recess" and j==0:
                        if number==J10:
                            if stage>=6:
                                advance=.236*d+.302
                                f(0,0,advance*.5-.036,a-.078,base+2.672,advance+.057,"#dfd9cf","lobby")
                                door=face(mid,F+advance,0,1)
                                entry(door,0,min(a-.611,2.351),base,2.944,WHITE)
                                f(0,base+2.538,(advance+2.944)*.5,a+.806,.347,advance+3.031,WHITE,"hood")
                                for side in (-1,1):
                                    f(side*(a*.5+.188),0,advance+2.663,.254,base+2.651,.27,WHITE,"post")
                                continue
                            depth=4.135
                            entry(f,0,min(1.71,a-.578),base,depth,WHITE)
                            f(0,base+2.538,depth*.5,a+.54,.322,depth,WHITE,"hood")
                            for sign in (-1,1):
                                f(sign*(a*.5+.071),0,depth-.198,.238,base+2.651,.27,WHITE,"post")
                        else:
                            entry(f,0,min(a-.641,2.978),base,2.253 if number==J100 else 1.913,"#c9c4b8")
                        continue
                    if number==J100 and role=="deck" and nz:
                        f(0,y+.923,1.317,min(3.622,a*.872),.168,.112,WHITE,"course")
                    if number in (J18,J84) and role=="block" and nz and state<changes*2:
                        condenser(f,.282*a,y+.202,.769)
                    if number==J100 and role=="block" and nz and state<changes*2:
                        condenser(f,.232*a,y+.358,.757)
                    if number in (A12,J7) and role=="recess" and nz and state<changes*3:
                        condenser(f,.186*a,y+.235,.78)
                    if number==J10 and nz:
                        if role=="turret" and j:
                            # Projecting brick window bay over the entrance.
                            if stage>=6:
                                q=min(.383*a,1.53)
                                face_z=F if nz>0 else B
                                for i in (-1,0,1):
                                    angle=math.pi*(i*.25+(nz<0))
                                    g=radial(mid,face_z,q,angle)
                                    g(0,y,-.106,q*.836,pitch,.229,"#ae624a","oriel")
                                    g(0,y,.009,q*.867,.203,.114,WHITE,"band")
                                    if i==0:
                                        pane(g,0,y+.804,q*.654,1.293)
                                    if i==1 and changes and state<changes*2:condenser(g,0,y+.304,.694)
                                    if j==levels-1:
                                        g(0,top,-.106,q*.836,1.486,.229,"#ae624a","head")
                                        g(0,top+1.452,-.106,q*.881,.112,.314,IRON,"cap")
                                height=pitch+(1.475 if j==levels-1 else 0)
                                # Inner core and end cheeks of the octagonal bay.
                                f(0,y,q*.448,q*1.216,height,q*.923,"#ad5e49","bay")
                                for sign in (-1,1):
                                    f(sign*q*.828,y,q*.178,q*.341,height,q*.458,"#ad5e49","cheek")
                                continue
                            R=a*.306
                            f(0,y,R*.493,2*R,pitch,R*1.017,"#a6533c","bay")
                            f(0,y,R,2*R,.177,.125,"#e7dacc","course")
                            pane(f,0,y+.719,a*.302,1.469,R)
                            for sign in (-1,1):
                                f(sign*.258*a,y+.195,R+.026,.104,pitch-.191,.089,"#e69775","edge")
                            if j==levels-1:f(0,y+pitch,R*.503,2*R,1.539,R*1.018,"#a6533c","head")
                            if changes and state<changes*2:condenser(f,.038*a,y+.219,.711)
                            continue
                        if role=="edge" and not j:
                            f(0,y,.041,a,pitch,.104,"#dfd9cf","band")
                            win(.189,.318,1.219,.783,.106)
                            win(-.221,.275,1.219,.783,.106)
                            glazing(f,0,.285,1.261,.463,IRON,GLASS,False,1,0)
                            continue
                    if stage>=6 and number==J7 and nx and a>9 and j:
                        for sign in (-1,1):
                            v=sign*a*.38
                            f(v,y,.418,a*.077,pitch,.869,"#d4cbb3","return")
                            win(sign*.38,.059,1.886,.493,.862)
                            f(v,y+.113,.886,a*.081,.167,.123,"#b6a48c","band")
                            f(sign*.326*a,y,.289,.106,pitch,.702,WHITE,"fin")
                        if j==levels-1:
                            f(0,top-.189,.771,a*.741,.273,1.631,"#9f4b39","canopy")
                    elif number==J7 and nx and a>9 and j:
                        for sign in (-1,1):
                            v=sign*a*.393
                            f(v,y,.231,a*.063,pitch,.524,"#dfd5c2","return")
                            win(sign*.393,.052,1.802,.593,.498)
                    if number==J7 and not j:
                        f(0,y+3.047,.344,a,.243,.795,"#8a6a55","lintel")
                elif number==J9 and not j and nz>0:
                    if role=="arcade":arcade(f,a,y)
                    if role in ("arcade","shop","east"):
                        count=max(3,round(a/5.38)) if stage>=6 and role=="arcade" else max(3,round(a/3.73))
                        unit=a/count
                        for i in range(count):
                            u=(i+.5-count/2)*unit
                            if i==count//2:
                                entry(f,u,min(2.664,unit-.611),base,1.356,"#a59a8b")
                            else:glazing(f,u,y+.211,unit*.892,2.969,IRON,"#455357",False,3,.779)
                        continue
                elif number==PETKA:
                    if role=="nave" and nx<0:
                        f(0,y,.051,1.705,2.592,.146,"#99724b","portal")
                        for sign in (-1,1):
                            f(sign*.354,y,.133,.669,2.439,.075,"#775436","door")
                            f(sign*.846,y,.134,.211,2.613,.363,WHITE,"pilaster")
                        f(0,y+2.58,.294,2.003,.228,.84,cap,"hood")
                        f(0,0,.211,2.235,y,.594,STONE,"threshold")
                    if role=="cross" and nz or role=="apse" and nx>0:
                        for sign in (-1,1):f(sign*a*.452,y,.092,.183,pitch,.248,WHITE,"pilaster")
                        f(0,top-.072,.128,a+.095,.174,.307,WHITE,"trim")
                    if nx and a>2:
                        for sign in (-1,1):f(sign*a*.475,y,.137,.069,pitch,.075,"#8a5847","pipe")
            if number in (J84,J18):
                if nx:
                    if a>6:
                        win(-.3,.141)
                        if a>9:
                            deck(.032,.223,1.187,"#997752",number==J84)
                        win(.302,.131)
                elif role=="recess":
                    if (nz==1)==(number==J84):win(-.092,.385,1.538,.65)
                    else:deck(0,.614,1.203,"#c9b9a2",False)
                elif role=="red":
                    win(.046,.387)
                elif role=="western":
                    deck(.055,.668,.986,"#d1c5ba",False)
                else:
                    win(.019,.529,1.258,.96)
            elif number==J100:
                if nx:
                    if a>7:
                        win(-.296,.115)
                        deck(.035,.262,1.281,WHITE,False)
                        win(.323,.108)
                    continue
                if role=="deck":
                    closed=changes>0 and state<changes*2
                    deck(0,.872,1.332,"#636b6a",True)
                    for sign in (-1,1):
                        f(sign*(a*.49-.09),y,.606,.142,pitch,1.319,WHITE,"return")
                elif role=="recess":
                    win(.046,.377,1.996,.364)
                    f(0,y+.056,.119,a,.195,.315,"#d8ae5d","band")
                elif role=="end":
                    win(.063,.333,1.161,1.043)
                elif role=="block":
                    win(.068,.417,.894,1.235)
                else:win(0,.54)
            elif number==J9:
                count=max(3,round(a/5.38)) if stage>=6 and role=="arcade" and nz==1 else max(1,round(a/(3.766 if not j else 5.451)))
                unit=a/count
                for i in range(count):
                    u=(i+.5-count/2)*unit
                    if j:
                        if role=="arcade" and nz==1:
                            if stage>=5:
                                size=min(unit*.693,3.682)
                                lancet(f,u,y+.213,size,1.281)
                                f(u,y+.241,.121,.092,1.104+size*.5,.087,WHITE,"mullion")
                                f(u,y+1.191,.125,size,.109,.089,WHITE,"transom")
                            else:lancet(f,u,y+.394,unit*.691,1.485)
                        elif role!="west" and (i%2==0 or count<3):
                            glazing(f,u,y+.472,unit*.517,2.447,"#c3c0b9",GLASS,False,2,.81)
                    else:
                        glazing(f,u,y+.22,unit*.916,3.027,IRON,"#455457",False,2,.819)
                if not j:
                    f(0,y+3.311,.41,a,.28,.992,WHITE,"marquee")
            elif number==A12:
                if nx:
                    if a>7:
                        deck(-.242,.265,1.127,"#694433")
                        deck(.227,.249,1.147,"#754a37")
                elif role=="blade":
                    if stage>=6 and k%5==4 and k==len(pieces)-1:
                        f(0,y+.107,.044,a,.143,.126,"#c0a796","course")
                        f(-.355*nz*a,y,.043,.144,pitch,.146,"#813e33","edge")
                        continue
                    if stage>=5 and k%5==4:
                        deck(0,.764,1.034,"#885544")
                        continue
                    f(0,y+.105,.015,a,.136,.092,"#d1bdb0","band")
                    for sign in (-1,1):
                        f(sign*.39*a,y,.097,a*.184,pitch,.229,"#623f39","channel")
                        f(sign*.39*a,y+.129,.206,a*.153,pitch-.207,.037,"#443e3d","panel")
                elif role=="recess":
                    win(-.241,.207,1.348,.822)
                    win(.243,.167,1.14,1.04)
                else:
                    closed=changes and (state<changes*3 or (k%5==1 and j in (2,4,5)))
                    if stage>=6:
                        closed=changes and ((k%5==1 and j in (2,4,5)) or state<changes)
                        if not closed:
                            f(0,y+1.015,1.677,min(3.622,a*.902),.131,.116,"#d9d4c6","rail")
                    deck(0,.902,1.722 if stage>=5 else 1.454,"#794c3f" if closed else "#6c5549")
            elif number==J7:
                if not j:
                    if a>=2.6:
                        count=max(1,round(a/3.24))
                        for i in range(count):
                            glazing(f,(i+.5-count/2)*a/count,y+.18,a/count*.883,2.871,IRON,GLASS,False,2,.76)
                    continue
                if nx:
                    if a<9:continue
                    for sign in (-1,1):
                        f(sign*a*.454,y,.082,a*.091,pitch,.204,"#a6573e","pier")
                        f(sign*a*.454,y,.18,a*.091,.135,.11,"#d9bfb1","course")
                        if stage<6:win(sign*.317,.053,1.111,1.128)
                        deck(sign*.162,.142,1.549 if stage>=6 else 1.147,"#947050")
                    win(0,.079)
                elif role=="corner":
                    sign=1 if mid*nz>0 else -1
                    f(sign*.335*a,y,.107,a*.325,pitch,.238,"#af5f48","pier")
                    f(sign*.335*a,y,.208,a*.325,.091,.102,"#dbc3ab","course")
                    win(-.114*sign,.237,.99,1.219)
                elif role=="deck":
                    deck(0,.808,1.622 if stage>=5 else 1.303,"#937354")
                else:
                    win(.214,.246)
                    win(-.211,.222)
            elif number==J10:
                if nx:
                    if a>7:
                        win(-.292,.136)
                        win(.292,.125)
                    continue
                f(0,y,.051,a,.226,.139,"#e8ddd0","course")
                if role=="turret":
                    win(-.124,.336,1.362,.802)
                    f(a*.33,y,.107,.116,pitch,.233,"#e3dbcd","pier")
                elif role=="deck":
                    closed=changes and state<changes
                    deck(0,.776,1.39,"#8d7261")
                    f(-.206*a,y+.116,1.341,a*.331,.938,.168,"#e9dfd1","panel")
                elif role=="recess":
                    win(0,.527,1.681,.557)
                else:
                    win(-.213,.311)
                    win(.211,.224)
            else:
                if role=="cross" and nz:lancet(f,0,y+.924,.526,2.211)
                if role=="apse" and nx>0:lancet(f,0,y+1.261,.324,1.469)
                if role=="nave" and nz:lancet(f,0,y+1.261,.389,1.774)


    def quad(A,B,C,D,tint):
        for p in (A,B,C,A,C,D):mesh["xyz"].extend(p)
        mesh["colors"].extend([tint,tint])
    def fold(x,z,a,h,b,tint,rise,along_z=False,jump=0):
        # Paired sealed roof halves. A higher lip on the second half
        # forms the short vertical flashing visible over the end wall.
        trim=WHITE if number in (J100,J84,J18,J9,PETKA,J7) else tint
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
        if number in (J84,J18,J100):
            if role=="join":
                curb(x,z,b-.241,e-.232,.328,"#aca193")
            elif role=="recess":
                box(x,top+.141,z,b*.844,1.046,e*.332,"#c6b6a4","head")
                fold(x,z,b*.922,top+1.141,e*.366,"#ac9f8c",.604,True)
                curb(x,z,b-.198,e-.208,.364,STONE)
            else:
                rise=.764 if number!=J100 else .819
                tone="#c0b49f" if number==J100 or k%2 else "#a49b8b"
                over=1.38 if role=="deck" else .366
                fold(x,z,b,top,e+over*2,tone,rise)
                if role in ("red","block","western"):
                    for sign in (-1,1):flue(x+sign*b*.19,z+.179,1.595)
        elif number==J9:
            if role=="arcade":
                fold(x,z,b+.338,top,e+.523,"#88483f",.98)
            elif role=="atrium":
                curb(x,z,b-.27,e-.27,.456,STONE)
                for side in (-1,1):
                    box(x,top+.128,z+side*e*.339,b,1.034,e*.316,"#93857b","head")
                for i in range(7):
                    box(x+b*(i-3)*.131,top+.153,z,b*.12,.593,e*.354,"#75838b","skylight")
            elif role=="shop":
                hip(x,z,b+.224,top,e+.266,.994,"#877a70")
            else:
                fold(x,z,b+.246,top,e+.372,"#77685c",.896,True)
        elif number==A12:
            tone="#a05c4b" if x<-.142*w else "#776560" if x<.238*w else "#cec2aa"
            if role=="blade":
                box(x,top+.139,z,b,.941,e*.821,"#79554a","shaft cap")
                fold(x,z,b+.223,top+.994,e*.872,tone,.695,True)
                flue(x+.318,z-.536,2.035)
            else:
                fold(x,z,b,top,e+(2.97 if role=="deck" else .67),tone,1.033)
                if role=="recess":
                    for sign in (-1,1):flue(x+sign*b*.246,z-.716,1.624)
        elif number==J7:
            if role=="corner":
                curb(x,z,b-.211,e-.211,.837,"#e8dac7")
                for sign in (-1,1):
                    box(x,top+.147,z+sign*e*.415,b,.922,e*.165,"#bb724d","pier")
            elif role=="recess":
                hip(x,z,b,top,e,1.045,"#8a5042")
                box(x,top+.097,z,b*.887,1.536,e*.525,"#9e6d5f","lift")
                fold(x,z,b*.943,top+1.603,e*.559,"#844135",.611)
            else:
                fold(x,z,b,top,e+2.797,"#8f5043",1.358)
                for sign in (-1,1):flue(x+.081,z+sign*e*.18,1.829)
        elif number==J10:
            if role=="turret":
                for side in (-1,1):
                    box(x,top+.102,z+side*e*.365,b,1.539,e*.271,"#a65840","turret")
                    hip(x,z+side*e*.365,b+.195,top+1.578,e*.286,.537,"#814b3b")
            if role=="deck":
                fold(x,z,b,top,e+2.972,"#926254",1.103)
            elif role=="edge":
                hip(x,z,b+.27,top,e+.384,1.271,"#bca28c" if k==5 else "#876e65")
            else:fold(x,z,b,top,e,"#866e65",.917)
            if role=="recess":flue(x,z,1.482)
        else:
            if role!="cross":
                fold(x,z,b+.274,top,e+.297,cap,.877 if role!="apse" else .566)
                return
            fold(x,z,b+.43,top,e+.443,cap,.943,True)
            # Faceted drum with scalloped copper eaves.
            def lip(i):
                t=i*math.pi/32
                R=(rad+.11)/math.cos(((t+math.pi/8)%(math.pi/4))-math.pi/8)
                return (R*math.sin(t),top+2.932+.163*math.cos(8*t),R*math.cos(t))
            for i in range(64):
                A,B=lip(i),lip(i+1)
                def foot(p):return (p[0],top+2.711,p[2])
                def inner(p):return (p[0]*.63,top+3.156,p[2]*.63)
                quad(foot(A),foot(B),B,A,WHITE)
                quad(A,B,inner(B),inner(A),cap)
                for p in (inner(A),inner(B),(0,top+3.317,0)):mesh["xyz"].extend(p)
                mesh["colors"].append(cap)
            box(0,top+2.686,0,.084,1.593,.086,"#a7834e","cross")
            box(0,top+3.896,0,.707,.092,.09,"#b8a475","cross")
    h=n*P
    color={J84:"#dabbae",J18:"#d9cdbe",J100:"#bf853d",J9:"#e2ddd0",
           A12:"#a55843",J7:"#ece5d7",J10:"#ae5c43",PETKA:"#f4f3ef"}[number]
    cap={J84:"#a09382",J18:"#928879",J100:"#968779",J9:"#7b7c73",
         A12:"#7d573e",J7:"#ac5340",J10:"#874a3f",PETKA:"#a54633"}[number]
    if stage>=2:
        base={J84:.832,J18:.477,J100:1.034,J9:.479,A12:.442,J7:.271,J10:1.264,PETKA:.147}[number]
        pitch={J84:2.841,J18:2.853,J100:2.835,J9:3.587,A12:2.838,J7:2.832,J10:2.846,PETKA:4.396}[number]
        ground={J84:2.92,J18:3.09,J9:3.726,J7:3.582}.get(number,pitch)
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
        if number==J84:
            part(-.474,-.263,-.47,.252,"#915e59","western")
            part(-.263,.043,-.489,.285,"#9f635c","recess")
            part(.043,.246,-.411,.441,"#eadfd0","block")
            part(.246,9.0085/18,-8.3983375/16.9,-1.3224375/16.9,"#c0ab9d","join")
            part(.246,9.0085/18,-1.3224375/16.9,.486,"#e8e4d7","block")
        elif number==J18:
            part(-10.4/20.9,-.277,.1/19.7,.5,"#cbbbab","join")
            part(-.423,-.277,-.449,.1/19.7,"#d1bca7","side")
            part(-.277,-.067,-.493,.376,"#a95944","red")
            part(-.067,.181,-.382,.311,color,"recess")
            part(.181,.476,-.402,.421,"#d7cbbb","block")
        elif number==J100:
            for x,a,i,count in groups(-.467,.468,21.074,2):
                sign=i%2
                off=.047 if sign else 0
                part(x,x+.172*a,-.377+off,.242,"#e4dcca","edge")
                part(x+.172*a,x+.411*a,-.354,.196,"#dac293","deck")
                part(x+.411*a,x+.611*a,-.43,.327,"#deaa45","block")
                part(x+.611*a,x+.79*a,-.435,.239,"#bd8732" if sign else "#933f33","recess")
                part(x+.79*a,x+a,-.413,.2,"#a85b3f","end")
        elif number==J9:
            part(-.511,-.214,-.177,.191,"#a8a394","west")
            part(-.511,.052,.191,.484,"#e3ddd0","arcade")
            part(-.214,.052,-.344,.191,"#dad6c8","atrium")
            part(.052,.302,-.515,.242,color,"shop")
            part(.302,.489,-.515,.242,"#e4ded2","east")
        elif number==A12:
            for x,a,i,count in groups(-.493,.493,23.72,2):
                part(x,x+.193*a,-.492,.465,color,"blade")
                part(x+.193*a,x+.378*a,-.368,.406,color,"deck")
                part(x+.378*a,x+.608*a,-.314,.351,"#e4ddcb","recess")
                part(x+.608*a,x+.792*a,-.373,.381,"#d6ccc0","deck")
                part(x+.792*a,x+a,-.481,.462,color,"blade")
        elif number==J7:
            part(-.471,-.267,-.478,.481,color,"corner")
            part(-.267,-.047,-.36,.346,"#a9543e","deck")
            part(-.047,.182,-.341,.341,"#d8cbbd","recess")
            part(.182,.304,-.368,.361,"#d9d4c6","deck")
            part(.304,.481,-.486,.483,color,"corner")
        elif number==J10:
            for x,a,i,count in groups(-.493,.494,23.4,2):
                part(x,x+.167*a,-.386,.348,color,"deck")
                part(x+.167*a,x+.338*a,-.427,.491,"#a55b40","turret")
                part(x+.338*a,x+.44*a,-.292,.253,"#934932","recess")
                part(x+.44*a,x+.596*a,-.418,.486,"#ab573f","turret")
                part(x+.596*a,x+.778*a,-.341,.312,color,"deck")
                part(x+.778*a,x+a,-.451,.441,color,"edge")
        else:
            part(-.49,-.167,-.354,.354,color,"nave")
            part(-.167,.167,-.489,.489,color,"cross")
            part(.167,.376,-.365,.365,color,"east")
            part(.376,.491,-.242,.242,color,"apse")
            rad=d*.238
            for i in range(4):
                box(0,total,0,rad*2,2.733,rad*.828,color,"drum",yaw=i*math.pi/4)
            if stage>=3:
                for i in range(8):lancet(radial(0,0,rad,i*math.pi/4),0,total+.68,.362,1.624)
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
                if role=="join" and nx==(1 if number==J84 else -1):continue
                f=face(border,mid,nx,0) if nx else face(mid,border,0,nz)
                yield f,r-l,mid
        for k,(l,r,B,F,tint,role) in enumerate(pieces):
            x=(l+r)/2
            z=(B+F)/2
            b,e=r-l,F-B
            levels=n
            if number==J9 and role=="west":levels=n-1
            top=bottom(levels)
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
