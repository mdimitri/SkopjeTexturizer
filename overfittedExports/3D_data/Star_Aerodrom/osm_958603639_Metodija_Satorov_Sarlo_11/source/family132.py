"""Star Aerodrom 132. Distances in metres and bearings in degrees."""
import math

M,J98,V6,S11,E,J30=38002609,488877137,39301490,958603639,39301497,136172526
PLANS={M:("osm_38002609",30.3,24.6,3,33),
       J98:("osm_488877137",72.92,24.2,6,307),
       V6:("osm_39301490",34.83,11.76,1,302),
       S11:("osm_958603639",44.07,17.19,10,301),
       E:("osm_39301497",21.31,12.19,2,6),
       J30:("osm_136172526",70.5,20.78,9,37)}
LABELS={M:"Jane Sandanski / retail centre",J98:"Jane Sandanski 98 (partial)",
        V6:"Vangel Todorovski 6 (partial)",S11:"Metodija Satorov Sarlo 11",
        E:"Vasko Karangelevski / community building",J30:"Jane Sandanski 30"}
LIMITS={M:((25,45),(20,38),(2,5)),J98:((53,98),(19,34),(5,11)),
        V6:((24,52),(10,17),(1,3)),S11:((32,68),(14,26),(6,16)),
        E:((16,33),(10,18),(2,4)),J30:((48,98),(17,31),(6,16))}
VIEWS={M:[4,9,0],J98:[7,2,0],V6:[8,0,9],S11:[0,2,5],
       E:[0,8,1],J30:[1,15,12]}


def closeups(num,w,d,n):
    s=1 if num in (M,V6,J98) else -1
    x={M:.106,J98:.207,V6:.173,S11:0,E:0,J30:.276}[num]*w
    return [[x,2.1,s*(d/2+13),0 if s==1 else 180,2,41],[x+5*s,max(3,1.81*n),s*(d/2+16),-12 if s==1 else 168,0,44],
            [x+9,3*n+22,16,-29,-50,55],[x-10,3*n+12,-21,149,-32,45]]

P=2.95
WHITE,IRON,GLASS,STONE="#eeeae0","#41494d","#596673","#a39d92"


def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number])) and 0<=changes<=4 and stage in range(7 if number in (V6,J30,M) else 6)):
        raise ValueError("outside family 132 limits")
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
                if number==M and a>2.294:
                    if not j and (nz>0 or nx>0):
                        tone={"shop":"#314361","left":"#c9b188","corner":"#445077","right":"#9d876f"}[role]
                        count=max(1,round(a/2.276))
                        for m in range(count):
                            u=a*((m+.5)/count-.5)
                            isdoor=m==count//2
                            glazing(f,u,y+.029 if isdoor else y+.228,a/count-.103,2.722 if isdoor else 2.523,
                                    tone,"#364554",isdoor,1,.757)
                            f(u-a*.5/count+.035,0,.147,.129,ground+.125,.319,tone,"pier")
                        f(0,2.932,.421,a+.079,.151,1.311,STONE,"hood")
                        f(0,3.073,.161,a+.036,.497,.342,tone,"fascia")
                        continue
                    if stage>=6 and j and role!="shop" and (nz>0 or nx>0):
                        f(0,y+.102,.288,a+.108,.194,.784,"#676459","ledge")
                        for sign in (-1,1):
                            f(sign*(a-.154)*.5,y,.163,.189,pitch,.432,"#d4d0c4","pier")
                    if j and role=="shop" and (nz>0 or nx>0):
                        if j==levels-1:
                            f(0,y+.142,1.038,a,.513,.148,"#869994","fascia")
                            for m in range(round(a/1.398)):
                                u=a*((m+.5)/round(a/1.398)-.5)
                                f(u,y+.664,.814,.652,.083,.46,"#554332","ledge")
                                f(u,y+.231,.824,.103,.461,.107,IRON,"support")
                        else:
                            for m,tone in enumerate(("#423c46","#774d49","#4d5b6d")):
                                f((m-1)*a/3,y+.357,1.468,a*.316,.763,.132,tone,"panel")
                elif number==J98:
                    if not j and role=="stair" and nz==1:
                        entry(f,0,min(2.861,a-.775),base,1.723,"#a59079")
                        continue
                    if role=="bay" and nz and changes and state<=changes+1:
                        condenser(f,.034*a,y+.172)
                    if role=="joint" and nx==-1:continue
                elif number==V6 and nz==1:
                    cells=max(3,round(a/7.9))
                    unit=a/cells
                    for i in range(cells):
                        u=(i+.481-cells*.5)*unit
                        if not j:
                            f(u,base,.152,1.023,2.182,.186,"#614e3a","door")
                            f(u,base+.197,.253,.853,1.889,.039,"#836c53","inset")
                            f(u-.368,base+.933,.271,.139,.043,.073,STONE,"handle")
                            f(u,.016,.312,1.243,base,.681,STONE,"step")
                        f(u,y+2.289,.447,1.872,.108,.912,"#7f7467","hood")
                        for sign in (-1,1):
                            f(u+sign*.694,y+2.188,.286,.091,.146,.587,"#685745","bracket")
                elif number==S11:
                    if not j:
                        if role=="core" and nz:
                            entry(f,0,min(3.43,a*.488),base,2.159,IRON)
                            for sign in (-1,1):glazing(f,sign*.388*a,base+.11,a*.172,2.781,IRON,bars=1)
                        elif a>=5:
                            count=max(2,round(a/3.342))
                            for m in range(count):
                                win((m+.5-count*.5)/count,.465/count,1.562,.986)
                        continue
                    if nz and role=="core":
                        for m in range(6):
                            f(a*.966*(m/5-.5),y,.163,.101,pitch,.157,"#74858c","fin")
                    if nz and role!="core" and changes and state<=changes+1:
                        condenser(f,(-1 if role=="east" else 1)*nz*a*(-.091),y+.183,.744)
                elif number==E:
                    if role=="stair" and nz<0 and not j:
                        entry(f,0,min(2.196,a-.421),base,1.378,"#735e46")
                        glazing(f,0,y+2.796,a*.268,pitch-2.788,"#946e45","#4b4945",bars=1)
                        continue
                    if role=="annex" and nx==1 and changes:
                        condenser(f,.337*a,y+2.263)
                elif number==J30:
                    if not j:
                        if nz<0 and role in ("link","core"):
                            entry(f,0,min(a-.667,2.762),base,2.021,"#4f5c50")
                            if a>6.233:
                                for sign in (-1,1):win(.334*sign,.188)
                        elif a>3.619:
                            count=max(1,round(a/3.717))
                            for m in range(count):win((m+.5-count*.5)/count,.609/count,1.534,.757)
                        continue
                    if role=="link" and nz and changes and state<=changes+1:
                        condenser(face(x,F+.951 if nz>0 else B-.951,0,nz) if stage>=6 else f,.362*a,y+.178)
            if number==M:
                if a<2.294:continue
                qty=max(2,round(a/1.717))
                topdeck=role=="shop" and j==levels-1
                frame="#413930" if topdeck else "#677374"
                glass="#3d4d63" if not j else "#506269"
                glazing(f,0,y+.147,a-.213,(pitch if j else ground)-.343,frame,glass,bars=qty-1,split=.766 if not j else 0)
                f(0,y,.094,a+.193,.284,.355,"#d1d1c5","belt")
                if j and role=="shop" and nz>=0:
                    reach=1.114 if topdeck else 1.416
                    f(0,y,reach*.5,a+.138,.179,reach+.127,"#969f98","deck")
                    f(0,y+.126,reach,a+.139,.31,.096,"#749493" if topdeck else "#8c594d","edge")
                    for i in range(qty+1):
                        f((a-.061)*(i/qty-.5),y+.355,reach,.067,.841,.107,frame,"post")
                    for m in range(4):f(0,y+.548+.193*m,reach,a,.045,.112,frame,"bar")
            elif number==J98:
                if nz and role=="red":
                    win(.164,.338,1.336,.932)
                elif nz and role=="stair":
                    f(0,y,.11,a*.451,pitch,.251,"#a56b61","spine")
                    win(.0,.287,1.894,.453,.211)
                elif nz and role=="bay":
                    deck(-.291,.36,1.546,"#c0a789")
                    win(.033,.182)
                    if k%6==2:deck(.317,.291,1.649,WHITE,False)
                    else:win(.319,.171)
                elif nx>0 and role=="stair" and a>d*.59:
                    for side in (-1,1):
                        f(side*.372*a,y,.162,a*.228,pitch,.38,"#9f5f52","tower")
                        win(side*.369,.086,1.482,.799,.342)
                        deck(side*.161,.158,1.525,WHITE)
                    win(0,.098)
                elif role=="joint" and nz:
                    win(0,.502)
            elif number==V6:
                if role=="long" and nz>0:
                    count=max(3,round(a/7.9))
                    unit=a/count
                    for i in range(count):
                        u=(i+.5-count/2)*unit
                        f(u,y,.031,unit-.064,pitch,.099,"#d8c99e" if i%2 else "#c0aa8d","panel")
                        f(u-unit*.486,y,.101,.148,pitch,.232,"#8d805e","pier")
                        f(u-(.282 if stage>=6 else .211)*unit,y+.656,.094,.341*unit,1.277,.132,"#e3dbbf","shutter")
                        for m in range(5):f(u-(.282 if stage>=6 else .211)*unit,y+.733+.221*m,.169,.337*unit,.037,.039,STONE,"lath")
                        win((u+.189*unit)/a,.224/count,1.066,.899,.079)
                elif nz<0 and a>=4.512:win(0,.291,.793,1.152)
                elif nx and a>5.99:
                    f(0,y+.213,.126,a*.876,.154,.347,"#897a67","course")
            elif number==S11:
                if role=="core" and nz:
                    glazing(f,0,y+.029,a-.249,pitch-.027,"#77878d","#546872",bars=4,split=.321)
                elif not nz and a>.7*d:
                    for side in (-1,1):
                        win(.406*side,.059,1.343)
                        win(.261*side,.058,1.343)
                        deck(.121*side,.103,1.094,WHITE,False)
                        f(side*.191*a,y,.512,a*.026,pitch,1.094,WHITE,"reveal")
                    f(0,y,.564,.133*a,pitch,1.191,WHITE,"spine")
                elif nz:
                    sign=1 if role=="west" else -1
                    sign*=nz
                    f(sign*.281*a,y,.043,.271*a,pitch,.146,"#d7d4c6","stripe")
                    win(-sign*.39,.062)
                    deck(-sign*.262,.161,1.129,"#999c9b")
                    win(-sign*.091,.074)
                    deck(sign*.068,.137,1.264,WHITE,False)
                    win(sign*.202,.061,t=.107)
                    terrace(face(x,F+.105 if nz==1 else B-.105,0,nz),sign*.346*a,y,min(3.008,.141*a),1.248,WHITE,closed,True)
            elif number==E:
                def group(u,size,count,short=False):
                    tint="#875431" if j==0 else "#938365"
                    f(u,y+.8,.126,size+.427,.141,.472,tint,"sill")
                    f(u,y+3.031,.137,size+.439,.172,.603,tint,"hood")
                    for i in range(count):
                        offset=u+size*((i+.5)/count-.5)
                        if stage>=5:
                            for q in range(2 if short else 4):
                                f(offset,y+1.179+q*.449+(.904 if short else 0),.139,size/count*.649,.038,.057,tint,"bar")
                        glazing(f,offset,y+(1.733 if short else .925),size/count*.621,1.235 if short else 2.051,tint,"#535552",bars=1,split=.692)
                if role=="stair" and nz<0:
                    glazing(f,0,y+.064,a*.268,pitch-.077,"#946e45","#4b4945",bars=1,split=.49)
                elif role=="back" and nz>0:
                    for index in (-1,0,1):
                        group(index*.312*a,a*.176,3 if index else 2,not j and index<0)
                elif nz<0 and a>3.1:
                    for sign in (-1,1):group(sign*.235*a,.373*a,3)
                elif nx>0 and a>4.1:group(0,min(a*.633,2.994),3)
            elif number==J30:
                if role=="core" and nz:
                    win(0,.366,2.005,.344)
                elif role in ("west","east") and nz:
                    sign=(1 if role=="west" else -1)*nz
                    f(0,y,.124,.236*a,pitch,.287,"#a0594a","shaft")
                    win(0,.106,t=.253)
                    deck(sign*.301,.33,1.581,"#d6ccc0",False)
                    deck(-sign*.304,.332,1.376,WHITE,False)
                    for t in (-1,1):
                        f(t*.492*a,y,.625,.234,pitch,1.311,WHITE,"blade")
                elif nx and a>.66*d:
                    f(0,y,.119,a*.194,pitch,.281,"#af5a4d","stripe")
                    for sign in (-1,1):
                        win(.161*sign,.093)
                        win(.342*sign,.074)
                    win(0,.076,t=.255)
                elif nz and role=="link":
                    if stage>=6:
                        f(0,y,.023,a*.429,pitch,.11,"#705f56","stair")
                        glazing(face(x,F+.076 if nz>0 else B-.076,0,nz),0,y+.254,a*.285,2.273,IRON,"#536165",bars=2,split=.439)
                        for sign in (-1,1):
                            v=.361*a*sign
                            f(v,y,.421,.278*a,pitch,.894,WHITE,"projection")
                            f(v,y+.051,.904,.253*a,.722,.107,"#a66155","panel")
                            win(.361*sign,.194,t=.854)
                        continue
                    f(0,y,.126,a*.473,pitch,.305,"#ab5647","stair")
                    win(0,.232,1.944,.592,.243)
                    for sign in (-1,1):win(.361*sign,.194)
                elif nz:
                    for sign in (-1,1):
                        deck(.224*sign,.371,1.512,"#dccebe",sign<0)
    def quad(A,B,C,D,tint):
        for p in (A,B,C,A,C,D):mesh["xyz"].extend(p)
        mesh["colors"].extend([tint,tint])
    def fold(x,z,a,h,b,tint,rise,along_z=False,jump=0):
        # Paired sealed roof halves. A higher lip on the second half
        # forms the short vertical flashing visible over the end wall.
        trim=WHITE if number in (S11,J30,J98) else tint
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
        if number==M:
            if role=="shop":
                hip(x+.224,z+.209,b+2.488,top+.147,e+2.678,.932,"#644639")
                box(x+.219,top+.027,z+.218,b+2.684,.274,e+2.887,"#533c33","fascia")
                for m in (-.121,.202):flue(x+m*b,z-.235*e,1.336,.556)
                box(x,top+.196,z-.283*e,b*.389,1.175,e*.189,"#777471","plant")
                box(x,top+1.317,z-.283*e,b*.402,.117,e*.198,"#ac9b89","lid")
            else:
                tone="#9c7767" if role!="left" else "#8d7e74"
                box(x,top+.055,z,b+.338,.227,e+.364,tone,"roof")
                curb(x,z,b-.051,e-.034,1.186,"#e0dbd0")
                if role=="right":flue(x,z,1.351)
        elif number==J98:
            tone=("#935346","#b67a62","#966357","#9e9186","#968675")[min(4,(k+2)//3)]
            box(x,top+.061,z,b+.144,.271,e+.542,"#d4c6b5","fascia")
            if role=="bay":
                hip(x,z,b+.142,top+.392,e+3.516,1.226,tone)
                for side in (-1,1):flue(x+side*.28*b,z,1.473)
            elif role=="stair":
                fold(x,z,b+.207,top+.411,e+.542,tone,1.471,True)
                flue(x+.099*b,z,1.953)
            else:
                hip(x,z,b+.246,top+.414,e+.522,1.107,tone)
        elif number==V6:
            main=role=="long"
            hue="#948d7e" if main else "#9d8e7f"
            rise=1.392 if main else .906
            fold(x,z,b+.937,top+.12,e+1.032,hue,rise,not main)
            if main:
                span=round(b/.537)
                for i in range(span+1):
                    u=x+(b+.851)*(i/span-.5)
                    for sign in (-1,1):
                        half=(e+1.032)*.5
                        def a0(h1,h2):return (u+h1,top+.12+(rise if not h2 else .19)+.019,z+h2*sign)
                        q=[a0(-.037,0),a0(-.037,half),a0(.037,half),a0(.037,0)]
                        quad(*(q if sign>0 else list(reversed(q))),"#b8ae98")
                flue(x-.341*b,z,1.797,.304)
        elif number==S11:
            if not k:
                fold(0,0,w+.536,top+.113,d+.519,"#a19e94",.492)
                curb(0,0,w+.047,d+.046,.394,"#b7b7ab")
                width=w*.157
                box(0,top+.149,-.239*d,width,1.632,d*.451,"#95978e","service")
                box(0,top+1.721,-.239*d,width+.254,.191,d*.459,"#c0b9a8","lid")
                for side in (-1,1):
                    count=max(5,round(w/4.468))
                    for i in range(count):
                        u=.918*w*((i+.5)/count-.5)
                        if side<0 and abs(u)<width*.5+.427:continue
                        flue(u,d*side*(.059+.062*(i%2)),1.126 if i%2 else 1.314,.493)
        elif number==E:
            if role=="stair":
                box(x,top+.035,z,b,1.297,e,"#c8af7c","attic")
                box(x,top+1.273,z,b+.205,.167,e+.19,"#86755e","coping")
                flue(x-.084*b,z,1.963,.29)
            elif role=="back":
                fold(x,z,b+.094,top+.103,e+.157,"#73695b",.777)
            else:
                box(x,top+.093,z,b+.083,.194,e+.123,"#897a66","deck")
                curb(x,z,b-.106,e-.127,.678,"#ceb884")
                if role=="annex":
                    box(x-.104*b,top+.019,z,2.597*b,.171,e+.946,"#b68c49","eave")
        else:
            if role in ("west","east"):
                for side in (-1,1):
                    tone="#a05447" if role=="west" or side>0 else "#93877c"
                    fold(x,z+side*.25*e,b+.592,top+.106,e*.503+2.145,tone,1.235,True)
                    flue(x+.088*b,z+.211*e*side,1.747)
                    box(x,top+.024,z+side*.501*e,b+.331,.26,3.456,WHITE,"eave")
            elif role=="core":
                box(x,top+.106,z,b,1.591,e,"#8c7967","service")
                box(x,top+1.652,z,b+.229,.194,e+.26,"#b4a489","lid")
            else:
                if stage>=6 and role=="link":
                    box(x,top+.036,z,b,.229,e+2.174,"#c7c0b2","eave")
                tone="#897c72" if x<0 else "#aba499"
                hip(x,z,b+.09,top+.214,e+3.327 if role=="bay" else e+.317,1.284,tone)
                for s in (-1,1):
                    flue(x+.238*b*s,z,1.699)
    h=n*({M:3.473,E:3.847}.get(number,P))
    color={M:"#bebfba",J98:"#d8caba",V6:"#cbbdab",S11:"#858887",E:"#d8bd81",J30:"#dbd8cb"}[number]
    cap={M:"#625349",J98:"#936553",V6:"#887d70",S11:"#a6a29a",E:"#6b655a",J30:"#9f988e"}[number]
    if stage>=2:
        base={M:.13,J98:.438,V6:.266,S11:.264,E:.735,J30:.483}[number]
        pitch={M:3.139,J98:2.923,V6:2.734,S11:2.819,E:3.873,J30:2.881}[number]
        ground={M:3.522,J98:3.162,S11:3.44}.get(number,pitch)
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
        if number==M:
            part(-.46,-.261,.169,.565,"#ded5c7","corner")
            part(-.261,-.055,-.432,.565,"#dfdcd1","left")
            part(-.055,.282,-.432,.254,color,"shop")
            part(.282,.524,-.432,-.09,"#d1cdbf","right")
        elif number==J98:
            part(-.5,-.443,-.49,.304,"#b97966","joint")
            for x,a,i,count in groups(-.443,.5,16.9,3):
                part(x,x+.22*a,-.349,.312,"#a66458","red")
                part(x+.22*a,x+.714*a,-.396,.243 if i==count-2 else .369,color,"bay")
                part(x+.714*a,x+a,-.476,.318,"#dad2c5","stair")
        elif number==V6:
            part(-.5,.5,-.163,.486,color,"long")
            part(-.5,-.344,-.483,-.163,"#c0a885","end")
            part(-.069,.138,-.426,-.163,"#ae9380","shed")
            part(.228,.441,-.46,-.163,"#c6af8a","shed")
        elif number==S11:
            part(-.5,-.085,-.489,.489,"#767976","west")
            part(-.085,.085,-.519,.483,"#879096","core")
            part(.085,.5,-.489,.489,"#81837f","east")
        elif number==E:
            part(-.5,.5,.064,.496,color,"back")
            part(-.439,-.087,-.416,.064,"#d1ae6d","west")
            part(-.087,.087,-.514,.064,"#ccb273","stair")
            part(.087,.441,-.424,.064,"#d1b472","east")
            part(.441,.533,-.477,.064,"#ccaa68","annex")
        else:
            part(-.475,-.296,-.395,.491,color,"west")
            part(.296,.474,-.384,.491,color,"east")
            part(-.031,.031,-.209,.482,"#b56759","core")
            for s in (-1,1):
                for x,a,i,count in groups(.031,.296,9.43,2):
                    l,r=(x,x+a) if s>0 else (-x-a,-x)
                    if i%2:part(l,r,-.184,.471,"#e3ddd2","bay")
                    else:part(l,r,-.135,.391,"#d6cebc","link")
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
                if number==J98 and nx==-1 and role=="joint" and mid<0:continue
                f=face(border,mid,nx,0) if nx else face(mid,border,0,nz)
                yield f,r-l,mid
        for k,(l,r,B,F,tint,role) in enumerate(pieces):
            x=(l+r)/2
            z=(B+F)/2
            b,e=r-l,F-B
            levels=n
            if number==M and role!="shop":levels=n-1
            if number==J98 and role=="joint":levels=max(2,n//2)
            if number==E and role=="annex":levels=1
            top=bottom(levels)
            box(x,0,z,b,base,e,STONE,"plinth")
            box(x,base,z,b,top-base,e,tint)
            box(x,top,z,b,.163,e,cap,"roof")
            if stage>=4:crown()
            if stage>=5 and number==M and role=="shop":
                glazing(face(l,z,-1,0),0,top-pitch+.213,e-.225,pitch-.538,IRON,"#4a5458",bars=round(e/1.54))
                glazing(face(r,(B-.09*d)*.5,1,0),0,top-pitch+.213,-.09*d-B-.137,pitch-.538,IRON,"#505e66",bars=4)
                for side in ((1,) if stage>=6 else (-1,1)):
                    box(r+side*.943,.016,F+.997,.141,top-.041,.151,"#714b36","post")
                for t in range(1,levels):
                    dep=1.114 if t==levels-1 else 1.416
                    box(r+dep/2,bottom(t),F+dep/2,dep+.088,.179,dep+.089,"#939f98","corner deck")
                    for i in range(4):
                        box(r+dep/2,bottom(t)+.548+.193*i,F+dep,dep,.045,.112,IRON,"rail")
                        box(r+dep,bottom(t)+.548+.193*i,F+dep/2,.112,.045,dep,IRON,"rail")
                    box(r+dep,bottom(t)+.145,F+dep,.116,1.081,.116,IRON,"post")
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
