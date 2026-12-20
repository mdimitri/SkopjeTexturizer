"""Star Aerodrom 129. Metric local coordinates, bearings in degrees."""
import math

M39,M37,C,V13,A2,A40,K31=660789861,660789860,488118852,660789867,127517695,127517714,127517721
PLANS={M39:("osm_660789861",39.45,34.6,1,32),
       M37:("osm_660789860",40.5,27.3,8,31),
       C:("osm_488118852",48.9,13.35,2,38),
       V13:("osm_660789867",36.62,16.9,8,302),
       A2:("osm_127517695",40.56,13.3,5,32),
       A40:("osm_127517714",41.2,12.58,5,31),
       K31:("osm_127517721",40.49,12.42,5,31)}
LABELS={M39:"3 Makedonska Brigada 39 / pavilion",M37:"3 Makedonska Brigada 37 / apartments",
        C:"Jane Sandanski / former cafe (inferred)",V13:"Vasko Karangelevski 13",
        A2:"Angel Dimovski 2",A40:"Angel Dimovski 40",K31:"Vladimir Komarov 31 (partial)"}
LIMITS={M39:((30,59),(26,48),(1,2)),M37:((31,64),(23,43),(5,14)),
        C:((32,66),(11,19),(1,3)),V13:((29,54),(13,26),(5,14)),
        A2:((31,64),(12,21),(3,10)),A40:((32,65),(11,20),(3,10)),K31:((31,64),(11,20),(3,10))}
VIEWS={M39:[11,1,9],M37:[4,2,0],C:[8,11,9],V13:[2,5,1],
       A2:[1,7,9],A40:[0,2,9],K31:[5,10,1]}


def closeups(num,w,d,n):
    s=-1 if num in (C,A40,K31,V13) else 1
    x={M39:.011,M37:-.067,C:-.125,V13:-.13,A2:.25,A40:.25,K31:-.25}[num]*w
    return [[x,2.1,s*(d/2+13),0 if s==1 else 180,2,39],[x+5*s,max(3,1.92*n),s*(d/2+16),-12 if s==1 else 168,0,44],
            [x+9,3*n+22,16,-29,-50,55],[x-10,3*n+12,-21,149,-32,45]]

P=2.95
WHITE,IRON,GLASS,STONE="#eeeae0","#41494d","#596673","#a39d92"


def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number])) and 0<=changes<=4 and stage in range(7 if number in (M37,V13,A2,A40) else 6)):
        raise ValueError("outside family 129 limits")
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
        for j in range(levels):
            y=bottom(j)
            state=(number+k*11+j*7+nx*3+nz*5)%17
            closed=changes>0 and state<changes*2
            def win(u=.0,size=.27,h=1.382,sill=.828,t=0):
                pane(f,u*a,y+sill,min(2.745,size*a),h,t)
            def deck(u,size,depth,tint=WHITE,rail=True):
                terrace(f,u*a,y,min(3.622,a*size),depth,tint,closed,rail)
            if stage>=5:
                if brick:
                    if role=="stairs" and nz==primary:
                        if not j:
                            entry(f,0,min(a-.641,2.597),base,min(a*1.249,4.23),WHITE)
                            continue
                        for q in range(3):
                            u=a*(q-1)*.285
                            f(u,y+.082,.186,a*.252,.927,.094,"#b7aa91" if number==A40 else "#d7d0bc","casting")
                            for s in (-1,1):
                                f(u+s*a*.089,y+.112,.243,.047,.801,.046,STONE,"relief")
                            f(u,y+.683,.244,.139,.161,.053,"#948469","relief")
                    if nz and role in ("left","right"):
                        sign=(-1 if role=="left" else 1)*nz
                        if not j:
                            glazing(f,0,.136,a*.171,min(base-.246,.448),IRON,"#40443f",bars=1,split=0)
                            if nz==primary:
                                f(0,y,.034,a,pitch,.104,"#904b41" if number==A40 else "#a16c61","socle")
                                glazing(face(x,F+.081 if nz>0 else B-.081,0,nz),sign*a*.272,y+.566,a*.404,1.694,WHITE,"#636465",bars=2,split=.318)
                                continue
                        elif changes and state<=changes+1 and nz==primary:
                            condenser(f,0,y+.524)
                elif number==M39 and not j:
                    if role=="bar" and nz>0:
                        glazing(f,a*.342,.074,min(4.5,a*.256),2.924,IRON,"#394443",True,3)
                        for q in range(4):
                            glazing(f,a*(-.408+.172*q),.211,a*.162,2.826,IRON,"#48504a",bars=1)
                        continue
                    if role=="garden" and nz>0:
                        f(0,0,.164,a,.846,.395,"#69513a","screen")
                        for i in range(4):f(0,.122+i*.181,.388,a,.113,.079,"#886145","slat")
                elif number==C and not j:
                    if nz<0 and role=="bridge":
                        entry(f,0,min(a*.635,3.664),base,1.914,IRON)
                        continue
                    if nz<0 and role in ("hall","kitchen"):
                        count=max(1,round(a/3.391))
                        for i in range(count):
                            if i%3==2:
                                for q in range(8):
                                    f(a*((i+(q+.5)/8)/count-.5),y+.066,.067,a/count*.112,2.902,.156,"#b28057","lath")
                    if nz>0 or nx:
                        if a>3.9:
                            for q in range(5):f(0,y+.692+q*.206,.174,a*.56,.162,.083,"#865f41","slat")
                elif number==V13:
                    if nz and role=="slot":
                        if not j and nz==-1 and (k//3)%2==1:
                            entry(f,0,min(2.892,a-.654),base,1.893,"#84776a")
                            continue
                        if stage<6:f(0,y,.287,.144,pitch,.593,"#ad9c92","pier")
                    if nz and role=="wall" and changes and state<=changes+1:
                        condenser(f,0,y+.241)
                elif number==M37:
                    if not j and a>5:
                        count=max(3,round(a/3.804))
                        for i in range(count):
                            u=a*((i+.5)/count-.5)
                            if i==count//2 and (nz>0 or nx==-1):
                                entry(f,u,a/count*.666,base,1.414,"#786150")
                            else:
                                glazing(f,u,y+.174,a/count*.923,2.825,IRON,"#404f54",bars=1,split=.857)
                        f(0,y+3.038,.106,a,.473,.286,"#5e5247","fascia")
                        continue
                    if j and nz>0 and role=="stack" and j>=levels-3:
                        if state<=changes+1 and changes:
                            condenser(face(x,F+.361,0,nz),.114*a,y+.139)
                    elif j and nz and a>7 and state<changes+2 and changes:
                        condenser(f,0,y+.173)
            if brick:
                f(0,y,-.014,a+.052,.182,.238,"#ddd1bb","beam")
                if nz and role in ("left","right"):
                    sign=(-1 if role=="left" else 1)*nz
                    if nz==primary:
                        depth={A2:1.021,A40:1.204,K31:1.144}[number]
                        if stage>=6:
                            width0=min(a*.436,3.519)
                            u=sign*(a*.493-width0*.5)
                            if number==A40 and j==2 and k%5==1:closed=True
                            if closed:
                                terrace(f,u,y,width0,depth,"#c8beaa",True)
                            else:
                                f(u,y,depth*.5-.021,width0,.144,depth+.092,"#d4c7b1","slab")
                                f(u,y+.218,depth-.067,width0,.71,.044,"#858785","guard","clear")
                                f(u,y+.146,depth-.064,width0,.086,.084,WHITE,"rail")
                                f(u,y+.978,depth-.062,width0,.058,.084,WHITE,"rail")
                                for side in (-1,1):
                                    v=u+side*(width0*.5-.029)
                                    f(v,y+.143,depth-.064,.051,.907,.078,WHITE,"post")
                                    f(v,y+.965,.5*depth,.064,.073,depth,WHITE,"rail")
                                    f(v,y+.176,.5*depth,.041,.762,depth,"#858785","guard","clear")
                                f(u,y+.148,depth-.066,.041,.883,.089,WHITE,"post")
                                pane(f,u-sign*width0*.221,y+.264,width0*.383,2.218)
                                pane(f,u+sign*width0*.203,y+.847,width0*.371,1.635)
                        else:deck(.291*sign,.41,depth,"#b6b4a1")
                        f(sign*.113*a,y,.071,.117,pitch,.213,"#cfbca6","jamb")
                    else:
                        win(-sign*.213,.208,1.668)
                        deck(sign*.226,.427,1.221,"#ada897")
                elif nz and role=="stairs":
                    glazing(f,0,y+.073,a*.932,pitch-.117,"#b3a68e","#585554",bars=2,split=.426)
                    f(0,y+.038,.132,a*.932,1.036,.068,"#bfb297","spandrel")
                elif nx and a>.625*d:
                    win(.135,.119,1.781,.616)
                    if number==A40 and j>=levels-2:
                        deck(-nx*.246,.338,.954,"#aa9a7f",False)
                    else:win(-.261,.113)
            elif number==M39:
                bays=max(1,round(a/3.237))
                for i in range(bays):
                    u=a*((i+.5)/bays-.5)
                    f(u-a*.5/bays+.061,y,.084,.144,pitch if j else ground,.184,IRON,"post")
                    if nz<0 and role=="bar":
                        f(u,y+.19,.064,a/bays-.116,2.964,.145,"#39413a","screen")
                    else:
                        glazing(f,u,y+.279,a/bays-.179,2.859,IRON,"#404846",bars=1,split=0)
            elif number==C:
                if not j and nz==-1 and role in ("bridge","hall","kitchen"):
                    count=max(1,round(a/3.391))
                    for i in range(count):
                        u=a*((i+.5)/count-.5)
                        if i%3!=2:glazing(f,u,y+.237,a/count*.856,2.569,"#71482d","#534b43",bars=2)
                elif j and nz:
                    count=round(a/4.2)
                    for i in range(count):win(((i+.5)/count-.5),.591/count,.572,1.171)
                elif a>=3.9:
                    f(0,y+.651,.063,a*.541,1.122,.186,"#624632","shutter")
            elif number==M37:
                if not j:
                    count=max(1,round(a/3.865))
                    for i in range(count):
                        glazing(f,a*((i+.5)/count-.5),y+.147,a/count*.945,3.124,IRON,"#424b52",bars=2)
                elif nz>0 and role=="stack":
                    if j>=levels-(3 if stage>=5 else 4):
                        f(0,y,.169,a,pitch,.412,"#825c47","panel")
                        win(.121,.101,t=.362)
                        win(.348,.102,t=.362)
                        if stage>=6:
                            terrace(face(x,F+.366,0,1),-.265*a,y,min(3.622,a*.209),1.214,"#916e57",closed)
                        else:deck(-.265,.209,1.022,"#916e57",False)
                    else:
                        deck(-.265,.209,1.124)
                        win(.189,.191)
                elif nx<0 and role=="corner":
                    for s in (-1,1):
                        f(s*a*.074,y,.081,a*.146,pitch,.208,"#9e968c","band")
                        f(s*a*.151,y,.154,.351,pitch,.361,"#7f5a48","pier")
                        win(.074*s,.106,t=.171)
                        deck(.353*s,.236,1.067,WHITE,False)
                    f(0,y,.171,.414,pitch,.431,"#856048","pier")
                elif a>7:
                    side=-1 if role=="wing" else 1
                    for u,size in ((-.341,.121),(-.115,.181),(.101,.123)):win(side*u,size)
                    deck(.334*side,.177,.939,WHITE,False)
                elif a>2.65:win(0,.419)
            elif number==V13:
                if nz and role=="slot":
                    if stage>=6:
                        deep=min(2.103,d*.092+.389)
                        half=(a-.175)*.5
                        f(0,y,.5*deep-.011,.144,pitch,deep+.033,"#c6b5a2","divider")
                        for sign in (-1,1):
                            v=sign*(half*.5+.074)
                            glazed=closed if sign<0 else bool(changes and (state+6)%17<changes*2)
                            terrace(f,v,y,half,deep,"#c9bfaf" if not glazed else "#d7cabb",glazed,True)
                    else:deck(0,.967,min(2.103,d*.092+.389),"#c9bfaf")
                elif nz:win(0,.751,1.228,.964)
                elif a>.5*d:
                    for m in (-.35,-.118,.092,.331):win(m,.087)
                    for s in (-1,1):
                        f(s*a*.228,y,.092,.297,pitch,.232,"#ded5c7","pier")
    def quad(A,B,C,D,tint):
        for p in (A,B,C,A,C,D):mesh["xyz"].extend(p)
        mesh["colors"].extend([tint,tint])
    def fold(x,z,a,h,b,tint,rise,along_z=False,jump=0):
        # Paired sealed roof halves. A higher lip on the second half
        # forms the short vertical flashing visible over the end wall.
        trim=WHITE if number in (V13,A2,A40,K31) else tint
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
        if number==M39:
            if role=="bar":
                fold(x,z,b+.631,top+.128,e+1.128,"#6e5150",1.353)
                for m in (-.11,.296):flue(x+m*b,z,1.76)
                if stage>=5:
                    u=-.102*w
                    v=.618*d
                    span=min(w*.201,8.948)
                    for sign in (-1,1):
                        box(u+sign*(span*.5-.623),0,v,1.246,3.784,1.275,"#9f5442","portal")
                    box(u,3.731,v,span,1.517,1.309,"#a65d4b","lintel")
                    for i in range(4):
                        box(u,3.863+i*.333,v+.661,span*.953,.048,.067,"#975141","reveal")
                    for side in (-1,1):
                        box(u+side*(span*.5-.621),0,v-.581,.271,3.251,1.372,"#644639","post")
                        box(u+side*(span*.5-.621),3.114,v-.989,.174,.196,1.998,"#644639","runner")
                # Canvas awning with independent spans over the open dining area.
                aw=.336*w
                length=.574*d
                u=r-aw/2
                t=F+length*.5
                box(u,top-.493,t,aw,.124,length,"#c4b598","shade")
                count=max(4,round(length/3))
                for i in range(count+1):
                    v=F+length*i/count
                    box(u,top-.583,v,aw+.121,.241,.124,"#644639","beam")
                    for side in (-1,1):
                        box(u+side*(aw*.5-.122),0,v,.164,top-.502,.164,IRON,"post")
            else:
                fold(x,z,b+.768,top+.111,e+.991,"#704e45",1.406,True)
                flue(x,z-.352*e,1.877)
        elif number==M37:
            box(x,top+.092,z,b+.231,.211,e+.946,WHITE,"eave")
            xoff=-.05*b if role=="wing" else 0
            box(x+xoff,top+.267,z,b*.898,2.095,e*.782,"#9f988b","attic")
            box(x+xoff,top+2.331,z,b*.939,.137,e*.796,"#a6a296","roof")
            for s in (-1,1):
                count=max(3,round(b/3.18))
                for m in range(count):
                    u=x+xoff+b*.883*((m+.5)/count-.5)
                    v=z+s*e*.415
                    half=min(.963,e*.053)
                    width=.711*b/count
                    box(u,top+.278,v,width,1.833,2*half,"#9a9080","dormer")
                    pane(face(u,v+s*half,0,s),0,top+.516,width*.756,1.388)
                    box(u,top+2.079,v,width+.258,.191,2*half+.458,"#ded2ba","roof")
                flue(x+xoff+s*b*.204,z,2.877)
        elif number==C:
            if not k:
                box(0,base+ground+.063,0,w+.624,.237,d+1.516,"#464441","awning")
                for sign in (-1,1):
                    for i in range(round(w/.778)+1):
                        box(w*(i/round(w/.778)-.5),base+ground+.256,sign*d*.437,.042,.071,d*.24,"#73695f","seam")
            if stage>=5 and not k:
                for s in (-1,1):
                    for i in range(1,12):
                        box((i/12-.5)*w,0,s*(d*.5+.449),.176,base+ground+.13,.176,"#524135","post")
                    box(0,base+ground-.095,s*(d*.5+.449),w,.211,.249,"#654b3f","beam")
            if role in ("hall","kitchen"):
                box(x,top+.107,z,b+.262,.231,e+.437,"#b8ab9d","roof")
                for sign in (-1,1):
                    box(x,top+.313,z+sign*e*.5,b+.246,.275,.123,STONE,"edge")
                    box(x+sign*b*.5,top+.307,z,.119,.292,e,STONE,"edge")
                flue(x+.088*b,z-.254*e,1.124,1.284)
        elif number==V13:
            if not k:
                fold(0,0,w+.972,top+.111,d+.976,"#958c82",1.763)
                for x0,a0,i0,c0 in groups(-.5,.5,9.12,3):
                    for sign in (-1,1):
                        flue(w*(x0+a0*.414),sign*d*.097,2.114)
                        if i0 in (0,c0-1):
                            v=sign*d*.411
                            box(w*(x0+a0*.5),top+.115,v,w*a0*.589,1.956,d*.196,"#aa9983","attic")
                            glazing(face(w*(x0+a0*.5),v+sign*d*.098,0,sign),0,top+.356,w*a0*.522,1.534,WHITE,bars=2)
                            box(w*(x0+a0*.5),top+2.019,v,w*a0*.636,.192,d*.22,WHITE,"roof")
                fold(0,d*.13,.09*w,top+.158,d*.816,"#a9a198",1.967,True)
        elif brick:
            if role in ("left","right"):
                box(x,top+.058,z,b+.343,.339,e+2.842,"#d4c8b3","eave")
                if number==A40:
                    if stage>=5 and k==1:
                        box(0,top+.211,-.014*d,w+.275,.269,d*.923,"#c7bfad","deck")
                    box(x,top+.31,z,b+.298,.193,e+2.819,"#cac1ac","roof")
                elif number==A2:
                    hip(x,z,b+.311,top+.482,e+2.821,1.298,
                        ("#8b8071","#a39687","#944f45","#a4988b")[(2*(k//5)+(role=="right"))%4])
                else:
                    fold(x,z,b+.308,top+.442,e+2.796,"#934e3b",1.619,True)
                flue(x-.179*b,z+.135*e,1.841 if number!=A40 else .862)
            else:
                box(x,top+.097,z,b+.114,.196,e+.21,"#a09787","edge")
                if number==K31 and role=="stairs":
                    hip(x,z,b+.152,top+.33,e+.106,1.474,"#a66152")
    h=n*(4.345 if number==M39 else P)
    color={M39:"#735244",M37:"#d8d5cc",C:"#855939",V13:"#c8b7ab",A2:"#a76555",A40:"#8e4d44",K31:"#ad674b"}[number]
    cap={M39:"#423c33",M37:"#918f87",C:"#5c5852",V13:"#8e8072",A2:"#867971",A40:"#8c8170",K31:"#a38471"}[number]
    if stage>=2:
        base={M39:.114,M37:.141,C:.161,V13:.362,A2:.741,A40:.88,K31:.776}[number]
        pitch={M39:3.781,M37:2.81,C:2.376,V13:2.836,A2:2.791,A40:2.766,K31:2.826}[number]
        ground={M39:3.455,M37:3.585,C:3.113,V13:3.067}.get(number,pitch)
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
        brick=number in (A2,A40,K31)
        if number==M39:
            part(-.624,.006,-.377,-.016,color,"bar")
            part(.006,.377,-.377,.618,"#513c34","garden")
        elif number==M37:
            part(-.578,-.216,-.14,.36,color,"corner")
            part(-.216,.143,-.126,.396,"#c5c2be","stack")
            part(.143,.421,-.621,.37,color,"wing")
        elif number==C:
            part(-.5,-.344,-.372,.376,"#6e5942","shed")
            part(-.344,.009,-.491,.448,color,"hall")
            part(.009,.154,-.256,.336,"#524637","bridge")
            part(.154,.402,-.473,.473,"#946a4c","kitchen")
            part(.402,.5,-.382,.391,"#604537","shed")
        elif number==V13:
            for x,a,i,count in groups(-.5,.5,9.12,3):
                part(x,x+a*.305,-.49,.461,color,"wall")
                part(x+a*.305,x+a*.695,-.396,.38,"#bfae9e","slot")
                part(x+a*.695,x+a,-.49,.461,color,"wall")
        else:
            primary=1 if number==A2 else -1
            inset={A2:.307,A40:.33,K31:.351}[number]
            over={A2:.562,A40:.594,K31:.568}[number]
            def row(l,r,front,back,role):
                part(l,r,*((-back,front) if primary==1 else (-front,back)),color,role)
            for x,a,i,count in groups(-.5,.5,20.23,1):
                row(x,x+.061*a,.372,.42,"end")
                row(x+.061*a,x+.418*a,over,.473,"left")
                row(x+.418*a,x+.582*a,inset,.412,"stairs")
                row(x+.582*a,x+.939*a,over,.473,"right")
                row(x+.939*a,x+a,.372,.42,"end")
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
            levels=1 if number==C and role in ("shed","bridge") else n
            if stage>=5 and number in (M37,V13):levels-=1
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
