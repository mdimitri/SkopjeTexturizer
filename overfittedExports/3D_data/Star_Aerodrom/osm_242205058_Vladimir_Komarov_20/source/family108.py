"""Star Aerodrom paired towers and a contemporary red slab, metres."""
import math

J74,J72,M4,M2,V20,K9=136173362,136173363,958625701,958625700,242205058,660789866
PLANS={J74:("osm_136173362",21.4,18.6,15,37.7),
       J72:("osm_136173363",22.6,19.3,12,217.7),
       M4:("osm_958625701",24.4,23.5,10,34),
       M2:("osm_958625700",24.4,23.5,10,214),
       V20:("osm_242205058",18.2,21.6,11,41),
       K9:("osm_660789866",45.4,16.9,8,302)}
LABELS={J74:"Jane Sandanski 74",J72:"Jane Sandanski 72",M2:"Milan Zechar 2",
        M4:"Milan Zechar 4 (inferred)",V20:"Vladimir Komarov 20",K9:"Vasko Karangeleski 9"}
LIMITS={J74:((14,38),(14,32),(7,28)),J72:((14,38),(14,32),(7,28)),
        M2:((18,42),(17,36),(5,18)),M4:((18,42),(17,36),(5,18)),
        V20:((14,31),(16,36),(5,20)),K9:((31,84),(13,28),(5,16))}
VIEWS={J74:[5,7,1],J72:[3,8,7],M4:[13,12,0],M2:[3,6,12],V20:[10,4,9],K9:[0,4,8]}
EXTRA_VIEWS={M4:[("osm_38001059",11)],M2:[("osm_38001059",11)]}
P=2.95
WHITE,IRON,GLASS,STONE="#eeeae0","#41494d","#596673","#a39d92"


def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number])) and 0<=changes<=4 and stage in range(6)):
        raise ValueError("outside family 108 limits")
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
    def quad(A,B,C,D,tint):
        for p in (A,B,C,A,C,D):mesh["xyz"].extend(p)
        mesh["colors"].extend([tint,tint])
    def fold(x,z,a,h,b,tint,rise,along_z=False,jump=0):
        # Paired sealed roof halves. A higher lip on the second half
        # forms the short vertical flashing visible over the end wall.
        trim=WHITE if number in (J74,J72) else tint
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


    def roof():
        # All short equipment bases penetrate their own deck.
        def flue(x,z,top,size):
            box(x,H+.13,z,size,top-H-.13,size*.81,STONE,"vent")
            box(x,top-.11,z,size*1.14,.137,size*.98,IRON,"cap")
        if sand:
            a=(.473-gap)*w
            cut=min(d*.126,2.46)
            for s in (-1,1):
                X=s*(gap+.473)*w/2
                hip(X,d*.0045-cut/2,a,H+.141,d*.973-cut+.392,1.116,"#9f9183")
                flue(X-.147*a,d*.095,H+1.672,.592)
                for side in (-1,1):
                    box(s*(.473*w+.612),H,(-cut/2+.0045*d+side*(.973*d-cut)*.203),1.45,.167,(.973*d-cut)*.353,WHITE,"eave")
            fold(0,-d*.007,2*w*gap,H+.156,d*.785,"#84776e",.816,True)
            box(0,H+.101,-.025*d,1.62*gap*w,2.118,d*.401,"#c1b6a4","headhouse")
            box(0,H+2.199,-.025*d,1.67*gap*w,.169,d*.426,"#aea398","roof")
            flue(.431*gap*w,-.076*d,H+2.913,.703)
            if stage>=5:
                if number==J74:
                    box(-.319*gap*w,H+2.281,-.109*d,.194,.841,.24,IRON,"stand")
                    box(-.319*gap*w,H+2.993,-.109*d,1.418,.201,1.258,WHITE,"receiver",roll=.428)
                else:
                    box(0,H+.097,-.279*d,1.59*gap*w,2.43,d*.146,STONE,"shaft")
                    box(0,H+2.49,-.279*d,1.67*gap*w,.179,d*.155,WHITE,"roof")
        elif pair:
            hip(0,0,w*.951,H+.164,d*.994,1.296,"#ddd5be")
            for s in (-1,1):
                for t in (-1,1):
                    # Peripheral dark metal maintenance grids
                    X,Z=s*.411*w,t*d*.432
                    for a in range(5):
                        box(X+(a-2)*.026*w,H+.659,Z,.071,.089,.111*d,IRON,"grate")
                        box(X,H+.722,Z+(a-2)*.026*d,.115*w,.087,.072,IRON,"grate")
                    for i in (-1,1):
                        box(X+i*w*.052,H+.077,Z,.112,.62,.126,IRON,"post")
                if stage>=5:
                    for i in range(2):
                        for j in range(5):
                            flue(w*((j-2)*.111+s*(.021+i*.036)),s*d*(.113+i*.141+.023*(j%2)),H+1.85-.24*i,.561)
                    continue
                for i in range(2):
                    for j in range(3):
                        flue(s*w*(.065+j*.117),s*d*(.079+i*.159),H+1.863-.214*i,.644)
        elif number==V20:
            for s in (-1,1):
                box(s*w*.209,H,.006*d,.171*w,.775,d*.932,"#b2a898","attic")
                box(s*w*.209,H+.751,.006*d,.179*w,.131,d*.943,"#d1c9b8","flashing")
                box(s*w*.407,H,0,.127*w,1.076,d*.239,"#c4b8aa","attic")
                flue(s*w*.092,s*d*.362,H+1.191,.558)
            box(0,H,.044*d,w*.236,2.195,d*.316,"#ab9e8d","headhouse")
            box(0,H+2.169,.044*d,w*.258,.183,d*.328,"#d4c7b9","roof")
            if stage>=5:
                box(0,H+.071,-d*.074,w*.144,1.843,d*.705,"#ab9e8d","shaft")
                box(0,H+1.889,-d*.074,w*.151,.166,d*.731,"#caba9e","roof")
            for j in range(4):box(0,H+1.11+j*.146,.202*d,w*.203,.089,.159,IRON,"louvre")
        else:
            hip(0,0,w*1.007,H+.156,d*.983,1.877,"#743f3a" if stage<5 else "#5b4647")
            count=max(5,round(w/5.38))
            for i in range(count):
                flue(.837*w*((i+.5)/count-.5),d*(.133 if i%2 else -.147),H+2.209,.756)
            for s in (-1,1):
                box(s*w*.269,H-.028,d*.06,.058*w,2.33,d*.318,"#ae7055","headhouse")
                box(s*w*.269,H+2.293,d*.06,.063*w,.151,d*.326,"#73443f","roof")
                for t in (-1,1):
                    box(s*(w*.5+.499),H,d*(.223*t-.002),1.214,.192,d*.29,WHITE,"canopy")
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

    def lobby(f,a,i):
        if i==1:
            f(0,base,-.001,a,P,.058,color,"surround")
            entry(f,0,min(4.418,a*.762),base,1.81,WHITE)
        elif number==J74 and i==0:
            f(0,.021,1.107,a-.17,2.965,2.257,IRON,"porch")
            g=face(-(.473+gap)*w/2,d*.491+2.2355,0,1)
            glazing(g,0,.043,a-.36,2.836,IRON,"#40494d",True,7,.837)
            f(0,2.943,1.262,a-.077,.22,2.59,"#4c5254","canopy")
        else:
            entry(f,0,a*.471,base,1.449,STONE)
            for s in (-1,1):
                glazing(f,s*a*.389,.976,a*.168,1.967,IRON,"#5a5554",bars=1)
    def frontage():
        for sign in (-1,1):
            f=face(0,sign*d*.476,0,sign)
            if pair and number==M2 and sign>0:
                units=max(6,round(w/3.31))
                a=w*.961/units
                for j in range(units):
                    door=j==units-2
                    glazing(f,a*(j+.5-units*.5),.041 if door else .226,a*.953,
                            3.121 if door else 2.943,IRON,"#596664" if not door else "#383332",door,3,.798)
                f(0,3.191,.206,w*.971,.349,.483,"#ca6737","fascia")
                f(w*.308,3.117,.832,w*.223,.137,1.72,IRON,"canopy")
            elif pair:
                entry(f,0,3.682,.31,1.76,WHITE)
                count=max(2,round((.48*w-2.21)/3.125))
                a=(.48*w-2.21)/count
                for s in (-1,1):
                    for j in range(count):
                        glazing(f,s*(2.21+a*(j+.5)),.877,a*.742,1.773,WHITE,"#656869",bars=2)
            else:
                for i,(l,r,*_) in enumerate(fields):
                    x,a=(l+r)*w/2,(r-l)*w
                    if i in (1,7):
                        glazing(f,x,.022,a*.947,2.779,IRON,"#484646",True,3,.791)
                        f(x,2.743,.49,a+.379,.179,1.06,STONE,"canopy")
                    else:
                        count=max(1,round(a/2.865))
                        for j in range(count):
                            u=x+a*((j+.5)/count-.5)
                            door=i in (0,8) and j==count//2
                            glazing(f,u,.029 if door else .509,a/count*.847,2.493 if door else 1.98,
                                    WHITE,"#575351",door,1,.827)
            g=face(sign*w*.493,0,sign,0)
            count=max(2,round(d/3.1))
            for j in range(count):
                glazing(g,d*.901*((j+.5)/count-.5),.769,d/count*.655,1.529,WHITE,"#615f5c",bars=1)
    def facade(f,size,index,y,j,sign,side=False):
        mod=number+j*7+index*3+sign
        enclosed=changes>0 and mod%11<changes*2
        if stage>=5:
            if sand and sign>0 and not side and not j:
                lobby(f,size,index)
                return
            if sand and sign<0 and index==1 and not j:
                entry(f,0,min(size*.673,3.718),base,1.482,STONE)
                return
            if number==V20 and j==0 and sign<0 and not side and index==2:
                entry(f,0,size*.822,base,1.735,STONE)
                return
            if number==K9 and j==L-3 and not side and index in (0,2,4,6,8):
                f(0,y,-.021,size,P,.075,"#d4bd9b","spandrel")
            if pair and index in (0,4) and not side and j%3!=1:
                f(0,y+2.59,.094,size,.36,.225,WHITE,"band")
            if number==V20 and side:
                enclosed=changes>0 and mod%11<changes*4
            if changes and mod%9<changes and j:
                if pair and index==2 and not side:
                    condenser(f,(-1 if mod%2 else 1)*size*.242,y+.092,.783)
                if sand and not side and index!=1 and j>max(3,round(.334*L)):
                    condenser(f,(-1 if mod%2 else 1)*size*.16,y+.333)
                if number==V20 and side:
                    condenser(f,(1 if mod%2 else -1)*size*.144,y+.092,.781)
                if number==K9 and index in (2,4,6) and not side:
                    condenser(f,0,y+.151,.751)
        if sand:
            if side:
                if j==0:
                    pane(f,0,y+.369,size*.566,1.687)
                    return
                f(0,y,.766,.585,P,1.607,"#eee5d7" if number==J74 else "#4b6463","spine")
                for s in (-1,1):
                    closed=changes>0 and (mod+3*s)%11<changes*3+(1 if number==J74 else 0)
                    balcony(f,s*size*.203,y,size*.346,1.264,brick,closed)
            elif index==1:
                if j:
                    balcony(f,0,y,size*.965,1.041,brick,enclosed)
            elif 0<j<=(max(3,round(.334*L)) if number==J74 else 2):
                balcony(f,0,y,size*.714,1.291,brick,enclosed)
            else:
                for s in (-1,1):pane(f,s*size*.161,y+1.089,min(1.861,size*.227),1.173)
        elif pair:
            if side:
                for s in (-1,1):
                    balcony(f,s*size*.204,y,min(3.276,size*.144),1.105,WHITE,(mod+s)%11<changes)
                    pane(f,s*size*.062,y+.587,1.243,1.703,.147)
                    pane(f,s*size*.363,y+.713,1.261,1.468)
                f(0,y,.063,size*.32,P,.164,color,"cladding")
            elif index%2:
                balcony(f,0,y,size*.963,min(d*.095,2.218),WHITE,enclosed)
            elif index==2:
                for s in (-1,1):pane(f,s*size*.25,y+.664,1.265,1.58)
            else:
                hand=(-1 if index==0 else 1)*sign
                f(0,y,.074,size*.409,2.613,.188,color,"panel")
                pane(f,hand*size*.339,y+.832,size*.181,1.397)
                if j%2:pane(f,-hand*size*.318,y+.729,size*.169,1.541)
        elif number==V20:
            if side:
                f(0,y,.063,size,.16,.152,"#bbb4aa","band")
                for s in (-1,1):
                    f(s*size*.306,y,.153,size*.226,P,.348,color,"cladding")
                    pane(f,s*size*.148,y+.698,size*.069,1.566)
                    f(s*size*.423,y,.283,.358,P,.669,"#bdb4a9","pier")
                balcony(f,0,y,size*.204,.842,"#99877b",enclosed)
            elif index in (0,4):
                balcony(f,0,y,size*.804,1.101,"#aea398",enclosed)
            elif index==2:
                for s in (-1,1):pane(f,s*size*.194,y+.812,size*.257,1.517)
        else:
            if side:
                band=WHITE if j<L-2 else "#aa5444"
                f(0,y,.079,size,P,.186,band,"return")
                for s in (-1,1):
                    if j>=L-2:
                        balcony(f,s*size*.223,y,size*.269,1.082,"#c4a684",False)
                    else:
                        pane(f,s*size*.171,y+.783,size*.143,1.387,.132)
            elif index in (1,7):
                glazing(f,0,y,size*.934,P,IRON,"#4d515b",bars=2,split=.516)
            elif index in (3,5):
                balcony(f,0,y,min(4.128,size*.946),1.847,"#d1b594",enclosed)
            elif index in (0,8):
                out=(-1 if index==0 else 1)*sign
                balcony(f,out*size*.387,y,size*.205,.945,"#d7c09c",enclosed)
                for k in (-1,0,1):
                    pane(f,out*size*(-.103+k*.227),y+.842,min(1.48,size*.116),1.449)
            else:
                count=max(1,round(size/3.02))
                for k in range(count):
                    pane(f,(k+.5-count/2)*size/count,y+.811,min(1.467,size/count*.461),1.388)
    h=n*P
    color={J74:"#d6cbb8",J72:"#e1dace",M2:"#aa9073",M4:"#b29b7f",V20:"#914f43",K9:"#a94438"}[number]
    cap={J74:"#574f4d",J72:"#645b55",M2:"#8d8a82",M4:"#88857d",V20:"#837761",K9:"#853e36"}[number]
    if stage>=2:
        sand=number in (J74,J72)
        pair=number in (M4,M2)
        brick="#a6634d" if number==J74 else "#b47760"
        if sand:
            gap=.121 if number==J74 else .145
            back=.482
            fields=[(-.473,-gap,-back,.491,color),(-gap,gap,-.393,.383,brick),
                    (gap,.473,-back,.491,color)]
        elif pair:
            # Alternating painted piers, inset balcony stacks and central spine.
            fields=[(-.467,-.261,-.476,.483,WHITE),(-.261,-.146,-.413,.406,STONE),
                    (-.146,.146,-.488,.493,color),(.146,.261,-.413,.406,STONE),
                    (.261,.467,-.476,.483,WHITE)]
        elif number==V20:
            fields=[(-.454,-.302,-.344,.382,STONE),(-.302,-.139,-.461,.478,color),
                    (-.139,.143,-.496,.5,STONE),(.143,.302,-.461,.478,color),(.302,.454,-.344,.382,STONE)]
        else:
            fields=[(-.5,-.295,-.464,.46,color),(-.295,-.242,-.432,.397,"#54494c"),
                    (-.242,-.146,-.456,.485,color),(-.146,-.068,-.41,.379,"#cea683"),
                    (-.068,.068,-.473,.457,color),(.068,.146,-.41,.379,"#cea683"),
                    (.146,.242,-.456,.485,color),(.242,.295,-.432,.397,"#54494c"),
                    (.295,.5,-.464,.46,color)]
        base=3.951 if pair else 3.064 if number==K9 else .721
        L=n-int(pair or number==K9)
        H=base+L*P
        if pair or number==K9:
            box(0,0,0,w*.986,base,d*.952,"#d4c6af" if not pair else "#bdb7aa","base")
        for i,(l,r,B,F,tint) in enumerate(fields):
            a,x,z,b=(r-l)*w,(l+r)*w/2,(F+B)*d/2,(F-B)*d
            if sand or number==V20:box(x,0,z,a,base,b,STONE,"plinth")
            if sand and i!=1:
                extra=2 if number==J74 else 1
                cut=min(d*.126,2.46)
                box(x,base,z,a,P*(L-extra),b,tint)
                box(x,H-P*extra,z-cut/2,a,P*extra,b-cut,tint)
                box(x,H-P*extra-.152,d*F-cut/2,a,.161,cut+.281,IRON,"coping")
                box(x,H,z-cut/2,a,.19,b-cut+.32,cap,"roof")
            else:
                extra=cut=0
                box(x,base,z,a,P*L,b,tint)
                box(x,H,z,a,.183,b+.269,cap,"roof")
            for sign in (-1,1):
                for j in range(L):
                    Z=z+sign*b/2-(cut if sign>0 and j>=L-extra else 0)
                    f=face(x,Z,0,sign)
                    if stage>=3:
                        facade(f,a,i,base+j*P,j,sign)
                        continue
                    count=max(1,round(a/3.41))
                    for k in range(count):
                        u=(k+.5-count/2)*a/count
                        pane(f,u,base+j*P+.72,a/count*.652,1.56)
            for sign in (-1,1):
                if sign<0 and i or sign>0 and i<len(fields)-1:continue
                for j in range(L):
                    offset=cut if j>=L-extra else 0
                    g=face(x+sign*a/2,z-offset/2,sign,0)
                    if stage>=3:
                        facade(g,b-offset,i,base+j*P,j,sign,True)
                        continue
                    count=max(1,round((b-offset)/3.43))
                    for k in range(count):
                        u=(k+.5-count/2)*(b-offset)/count
                        pane(g,u,base+j*P+.72,(b-offset)/count*.652,1.56)
        if stage>=4:roof()
        if stage>=5 and (pair or number==K9):frontage()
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
