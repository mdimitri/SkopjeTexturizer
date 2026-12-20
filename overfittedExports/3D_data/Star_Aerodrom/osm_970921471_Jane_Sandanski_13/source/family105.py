"""Star Aerodrom residential buildings. Coordinates and dimensions are metres."""
import math

J76,J13,V29,K42,V25=136173361,970921471,127517683,127517690,127517713
PLANS={J76:("osm_136173361",20.55,17.8,17,307.6),
       J13:("osm_970921471",88.4,20.8,9,33.85),
       V29:("osm_127517683",61.9,39.5,7,301.4),
       K42:("osm_127517690",71.8,16.4,5,211),
       V25:("osm_127517713",76.8,15.2,5,213)}
LABELS={J76:"Jane Sandanski 76",J13:"Jane Sandanski 13",
        V29:"Vladimir Komarov 29",K42:"Kosta Novakovikj 42",V25:"Vladimir Komarov 25"}
LIMITS={J76:((14,38),(14,32),(7,28)),J13:((52,127),(16,36),(5,16)),
        V29:((44,87),(32,54),(4,12)),K42:((26,114),(12,32),(3,12)),
        V25:((26,114),(12,32),(3,12))}
VIEWS={J76:[9,3,2],J13:[6,7,10],V29:[18,1,3],K42:[14,5,16],V25:[2,3,10]}
P=2.95
WHITE,IRON,GLASS,STONE="#eeeae0","#41494d","#596673","#a39d92"


def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number])) and 0<=changes<=4 and stage in range(6)):
        raise ValueError("outside family 105 limits")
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
        f.point=lambda u,y,t:(x+nz*u+nx*t,y,z-nx*u+nz*t)
        return f
    def pane(f,u,y,a,b=1.48,t=0):
        f(u,y-.047,t+.043,a+.13,b+.094,.102,WHITE,"frame")
        f(u,y,t+.109,a,b,.056,"#627078","pane","clear")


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
    def finalize():
        if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
        return rows
    def fold(x,z,a,h,b,tint,rise,along_z=False,jump=0):
        # Paired sealed roof halves. A higher lip on the second half
        # forms the short vertical flashing visible over the end wall.
        trim=WHITE if number==V29 else tint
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
        if number==K42:
            for s in (-1,1):
                glazing(f,u+s*width*.248,height,width*.392,2.489,IRON,"#454b50",True,1,.763)
        else:
            glazing(f,u,height,width*.728,2.489,IRON,"#454b50",True,3,.763)
        f(u,height+2.538,deep*.5-.041,width+.528,.208,deep+.086,shade,"canopy")
        for s in (-1,1):
            v=u+s*(width*.5+.108)
            for k in range(steps):
                f(v,(k+1)*height/steps-.021,extent-tread*(k+.5),.05,.941,.051,IRON,"post")
                f(v,(k+1)*height/steps+.88,extent-tread*(k+.5),.066,.064,tread+.021,IRON,"rail")
                if k:
                    f(v,k*height/steps+.886,extent-tread*k,.061,height/steps+.043,.061,IRON,"rail")
    def shop(f,size,signed):
        units=max(4,round(size/3.2))
        pitch=size/units
        for k in range(units):
            u=(k+.5-units*.5)*pitch
            door=k==units//2 or k==1
            if signed and k>1 and not door:
                f(u,.704,.019,pitch*.816,2.541,.109,"#36393a","panel")
                f(u,.802,.069,pitch*.736,2.324,.035,"#515354","inset")
            else:
                glazing(f,u,.032 if door else .297,pitch*.932,3.257 if door else 2.992,
                        IRON,"#475e61",door,1,.727)
            f(u-pitch*.5+.095,0,.066,.165,4.21,.167,"#303335","pier")
    def terrace(f,u,y,size,depth,tint,closed,skew=0):
        # The slab front and parapet use the same end depths. Adjacent
        # floors may reverse the splay without moving the base wall.
        if skew:
            def at(U,Y,T):return f.point(u+U*size/2,y+Y,T)
            def band(Y,h,cl,thick):
                def corners(Y):
                    left,right=depth-skew,depth+skew
                    return (at(-1,Y,left),at(1,Y,right),
                            at(1,Y,right-thick if thick else -.061),
                            at(-1,Y,left-thick if thick else -.061))
                down=corners(Y)
                top=corners(Y+h)
                quad(*top,cl)
                quad(*reversed(down),cl)
                for k in range(4):quad(down[k-1],down[k],top[k],top[k-1],cl)
            band(0,.177,WHITE,0)
            band(.177,.244,tint,.111)
            band(.421,.656,"#687479",.069)
            band(1.077,.059,IRON,.096)
        else:
            f(u,y,depth*.5-.036,size,.177,depth+.079,WHITE,"slab")
            f(u,y+.165,depth-.046,size,.901,.112,tint,"parapet")
            f(u,y+1.052,depth-.043,size,.079,.124,IRON,"rail")
        for side in (-1,1):
            t=depth+side*skew
            f(u+side*(size-.111)*.5,y+.166,t*.5,.111,.966,t,tint,"parapet")
        if closed and not skew:
            f(u,y+1.073,.5*depth,size,P-1.073,depth,tint,"enclosure")
            if stage>=5:
                count=max(1,round(size/1.065))
                f(u,y+1.135,depth+.003,size-.107,1.675,.066,WHITE,"frame")
                for k in range(count):
                    span=(size-.155)/count
                    f(u+span*(k+.5-count/2),y+1.229,depth+.038,span-.071,1.505,.045,
                      GLASS if (k+int(y*4))%6>changes else "#b8b6a5","pane","clear")
            else:pane(f,u,y+1.183,size-.239,1.539,depth-.065)
        else:
            if stage>=5:
                glazing(f,u,y+.183,min(5.77,size*.819),2.403,IRON if number==J13 else WHITE,GLASS,bars=max(1,round(size/1.62)),split=0)
            else:pane(f,u,y+.241,min(4.09,size*.792),2.127)
    def face_at(f,t):
        return lambda u,y,v,*args:f(u,y,t+v,*args)
    def facade(f,size,index,side=False):
        rust="#a2664e"
        if number==J76:
            if side:
                f(0,base,.743,.464,L*P,1.56,WHITE,"spine")
            if stage>=5 and index==1 and not side:
                entry(f,0,min(4.34,size*.757),base,d*.15+.67,"#904a3c")
            for j in range(L):
                y=base+j*P
                if side:
                    for side_sign in (-1,1):
                        u=side_sign*size*.218
                        if j:
                            terrace(f,u,y,size*.386,1.32,rust,(index+side_sign+j)%8<changes+2)
                        else:
                            pane(f,u,y+.348,size*.274,1.653)
                elif index==1:
                    if j:
                        terrace(f,0,y,size*.967,.883,rust,(j+2)%7<changes+1)
                elif (j in (2,3) or j in (L//2,L//2+1)) and j<L-2:
                    terrace(f,0,y,min(5.34,size*.716),1.136,rust,j%4<changes)
                else:
                    for s in (-1,1):
                        if stage>=5:
                            limit=min(2.329,size*.239)
                            glazing(f,s*size*.156,y+1.073,limit,1.174,WHITE,"#7b8182",bars=1,split=0)
                            if changes and (j*5+index+s)%17<changes:
                                f(s*size*.156,y+1.551,.153,limit,.695,.086,"#cdcbc1","shutter")
                            if changes and (j*7+index+3*s)%11<changes:
                                condenser(f,s*size*.156,y+.322,min(.799,size*.209))
                        else:pane(f,s*size*.156,y+1.009,size*.239,1.218)
            return
        if number==J13:
            pale=index==1
            count=max(3,round(size/(4.214 if pale else 3.076)))
            pitch=size/count
            for k in range(count):
                u=(k+.5-count/2)*pitch
                if not pale and not side:
                    f(u-pitch*.5+.131,base,.587,.408,L*P,1.271,tint,"pier")
                for j in range(L):
                    y=base+j*P
                    pattern=(k+index*5)%9
                    if pale and not side and (pattern!=8 and (k+j)%5):
                        skew=.493 if (k+j)%2 else -.493
                        terrace(f,u,y,.938*pitch,1.508,WHITE,False,skew)
                    elif not pale and ((pattern in (2,5,7)) or (side and k%3==0)):
                        terrace(f,u,y,pitch*.798,1.107,"#593734",False)
                    elif stage>=5:
                        v=u
                        wid=pitch*(.648 if not pale else .587)
                        frame=IRON if not pale else WHITE
                        if not pale and not side:
                            # Recessed red loggias alternate with flush insulated bays.
                            tone="#b3604a" if pattern<3 else tint
                            if j in (2,L-2) and pattern in (0,1,8):tone="#e3ddd1"
                            f(u,y,.519,pitch-.229,P,1.133,tone,"infill")
                            surface=face_at(f,1.077)
                        else:
                            surface=f
                        glazing(surface,v,y+.692,wid,1.676,frame,GLASS,bars=1,split=0)
                        if changes and (k+j*3)%11<changes:
                            surface(u,y+1.294,.158,wid,1.081,.089,"#969994","shutter")
                        if pale and changes and (k+j)%5==0:
                            condenser(f,u,y+.117,.838)
                    else:
                        pane(f,u,y+.704,pitch*(.561 if not pale else .587),1.574)
            return
        if core and not side:
            if stage>=5:
                entry(f,0,min(3.83,size*.709),base,1.317,STONE)
                if number==K42:
                    f(0,base,1.139,.182,2.658,.181,STONE,"post")
            for j in range(1,L):
                for s in (-1,1):pane(f,s*size*.328,base+j*P+.828,.189*size,1.507)
        else:
            count=max(2,round(size/3.512))
            pitch=size/count
            for k in range(count):
                u=(k+.5-count/2)*pitch
                if stage>=5:
                    if k%2==0:
                        glazing(f,u,.179,pitch*.581,.663,STONE,"#444443",bars=2,split=0)
                    if k>0:f(u-pitch/2,base,.043,.115,L*P,.105,"#bdb7a5","rib")
                stack=(k%4==1 or (k==count-1 and count>4)) if number==K42 else (
                    k==count//2 or k==count-2 and count>=6) if number==V29 else (k+index//2)%4==2
                for j in range(L):
                    y=base+j*P
                    if stage>=5 and not j and not side and number==V29 and k==count-1 and index in (0,2):
                        entry(f,u,min(3.46,pitch*.749),base,1.482,"#975f52")
                    elif stack and not side and (j or number==V25):
                        closed=changes and (j*5+k+index)%9<2*changes
                        terrace(f,u,y,min(4.012,pitch*.946),1.104 if number==K42 else .935,
                                "#c3bdb3" if number==V29 else "#b1ae9e" if number==K42 else "#88857d",closed)
                    elif stage>=5:
                        span=pitch*(.421 if side else .746)
                        sill=.647 if not side else .941
                        glazing(f,u,y+sill,span,1.634,WHITE,"#758083",bars=1 if side else 2,split=.683 if j%3==0 else 0)
                        if changes and not side and (k*2+j*5+index)%13<changes:
                            f(u,y+sill+.711,.157,span,.923,.073,"#d4d0c0","shutter")
                        if changes and not side and (j*7+index+k)%9<changes:
                            condenser(f,u,y+.044,min(pitch*.319,.736))
                    else:
                        pane(f,u,y+.517,pitch*(.417 if side else .772),1.814)
        for j in range(1,L+1):
            f(0,base+j*P-.135,.042,size,.199,.166,"#c9c4b8","course")
        for s in (-1,1):
            f(s*(size/2-.078),base,.049,.145,L*P,.144,"#c0bdb4","pier")
    h=n*P
    color={J76:"#d3c7b2",J13:"#a64b37",V29:"#bd7866",K42:"#b26a57",V25:"#ab6950"}[number]
    cap={J76:"#574340",J13:"#414340",V29:"#9d4c30",K42:"#83817d",V25:"#845846"}[number]
    if stage>=2:
        # x interval and the rear/front offsets, measured in metres.
        if number==J76:
            parts=[(-w/2,-.134*w,-.478*d,.5*d),(-.134*w,.134*w,-.406*d,.371*d),
                   (.134*w,w/2,-.478*d,.5*d)]
        elif number==J13:
            parts=[(-w/2,w*.059,-d*.437,d*.421),(w*.059,w/2,-d*.414,d*.406)]
        elif number==V29:
            parts=[(l*w/W,r*w/W,B*d/D,F*d/D) for l,r,B,F in [
                   (-28.4,-9.9,-19.8,9.7),(-9.9,14,-6.6,9.8),
                   (14,25.7,-6.6,19.7),(25.7,33.5,-6.6,8.5)]]
        else:
            count=max(2,round(w/(17.95 if number==K42 else 19.2)))
            pitch=w/count
            gap=min(5.43,pitch*(.289 if number==K42 else .244))
            parts=[]
            for j in range(count):
                l=-w*.5+j*pitch
                r=l+pitch
                front=.493 if j%2 else .5
                parts.append((l+(gap/2 if j else 0),r-(gap/2 if j<count-1 else 0),-.492*d,front*d))
                if j<count-1:
                    parts.append((r-gap/2,r+gap/2,-.341*d,(.32 if number==K42 else .338)*d))
        base={J13:4.408,J76:.75,K42:1.174,V25:1.281,V29:1.393}[number]
        if number==J13:
            box(0,0,0,w,base,d,"#414549","podium")
            box(0,base-.181,0,w+.187,.192,d+.25,"#343637","trim")
        for i,(l,r,B,F) in enumerate(parts):
            a,x,z,b=r-l,(l+r)/2,(F+B)/2,F-B
            core=number in (K42,V25) and i%2
            L=n-int(number==J13)
            H=base+L*P
            tint=("#dfd9c8" if i else "#a14536") if number==J13 else (
                "#975a3f" if number==J76 and i==1 else color)
            if number!=J13:box(x,0,z,a,base,b,"#908879","plinth")
            box(x,base,z,a,H-base,b,tint)
            if stage<4:
                box(x,H,z,a,.201,b+.242,cap,"roof")
            elif number==J76:
                if i==1:
                    box(x,H,z,a,2.526,b*.713,STONE,"core")
                    box(x,H+2.438,z,a+.562,.293,b*.76,"#756759","roof")
                    g=face(x,z+b*.356,0,1)
                    pane(g,0,H+.387,a*.552,1.33)
                else:
                    hip(x,z,a,H,b+.51,1.241,"#958f82")
                    box(x,H-.151,z,a,.293,b+.531,"#8d827b","fascia")
                    for side in (-1,1):
                        box(x+side*a*.217,H,z-b*.184,.56,1.712,.666,STONE,"vent")
            elif number==J13:
                pad=.864 if not i else 1.681
                box(x,H,z,a,.236,b+pad*2,"#d4cfc5","roof")
                for sign in (-1,1):
                    box(x,H+.208,z+sign*(b*.5+pad-.084),a,.349,.165,IRON,"coping")
                    box(x+sign*(a*.5-.083),H+.209,z,.156,.354,b+pad*2,IRON,"coping")
                count=max(1,round(a/23))
                for k in range(count):
                    X=x+(k+.5-count/2)*a/count
                    box(X,H+.207,z,a/count*.393,.846,b*.413,"#ece4d9","plant")
                    box(X,H+1.052,z,a/count*.393+.192,.129,b*.413+.203,STONE,"lid")
                    for q in range(3):
                        box(X+(q-1)*.706,H+1.163,z,.343,.468,.386,"#867e78","vent")
                for sign in (-1,1):
                    Z=F if sign==1 else B
                    count=max(4,round(a/2.144))
                    for k in range(count+1):
                        box(x+(k/count-.5)*a,H+.166,Z+sign*pad,.086,.117,pad*1.791,IRON,"outrigger")
                    box(x,H+.211,Z+sign*pad*1.837,a,.118,.123,IRON,"fascia")
            elif number==V29:
                brick="#994939" if i>=2 else "#ad684a"
                if i==0:
                    hip(x,B+b*.246,a+.351,H,b*.494+.336,2.534,brick)
                    fold(x,F-b*.249,a+.448,H,b*.533,brick,1.844)
                    # Rounded street-end cap above the upper loggia.
                    Z=F-b*.253
                    box(l+a*.124,H,Z,a*.271,1.852 if stage<5 else 1.981,b*.159 if stage<5 else b*.198,WHITE,"head")
                    pane(face(l-a*.011,Z,-1,0),0,H+.126,b*.126,1.453)
                    for seg in range(14):
                        t=math.pi*(seg+.5)/14
                        radial=b*.093
                        rows.append([l+a*.074,H+1.716+radial*.436*math.sin(t),Z+radial*math.cos(t),
                                     a*.318,.235,radial*.253,WHITE,"arched cap",
                                     math.atan2(.436*math.cos(t),math.sin(t)),0,0])
                elif i==1:
                    fold(x,z,a,H,b+.484,brick,1.94)
                    for side in (-1,1):
                        fold(x+side*a*.218,z+b*.297,a*.213,H,b*.466,brick,1.886,True)
                else:
                    fold(x,z,a+.147,H,b+.531,brick,1.951,True)
                    box(x,H,z+b*.209,.658,2.51,.737,STONE,"vent")
            elif number==K42:
                if core:
                    box(x,H,z,a,.212,b+.337,STONE,"roof")
                else:
                    tint_top=("#928c84","#c9c4bb","#d7cec4","#b5aca1")[(i//2)%4]
                    box(x,H,z,a,.233,b+.755,tint_top,"roof")
                    for s in (-1,1):box(x,H+.181,z+s*(b*.5+.299),a,.338,.161,WHITE,"coping")
                    box(x,H+.211,z,a*.243,.884,b*.216,STONE,"head")
                    box(x,H+1.091,z,a*.243+.228,.158,b*.216+.253,"#a16a54" if i==4 else "#9c968b","roof")
                    for k in range(4 if i==0 else 2):
                        box(x+(k-1.5)*.873,H+.217,z-b*.214,.338,.649,.426,"#655f57","vent")
            else:
                if core:
                    fold(x,z,a,H,b+.364,"#aaa39a",.693)
                else:
                    fold(x-a*.166,z,a*.668,H,b+.515,"#ab9e8e",1.258)
                    fold(x+a*.334,z,a*.332,H,b+.518,"#934d40" if i in (2,4) else "#bdb5a8",1.258)
                    if i:
                        fold(x+.162*a,z+.326*b,a*.276,H,b*.421,"#803b2f" if i<=4 else STONE,1.382,True)

            if stage>=5 and number==J13:
                for wall in (-1,1):
                    shop(face(x,wall*d/2,0,wall),a,not i and wall>0)
                end=1 if i else -1
                shop(face(end*w*.5,0,end,0),d,False)
            if stage>=5 and number==V29 and i==0:
                # The narrow viewed end has grouped window bays and an inset attic opening.
                f=face(l,z,-1,0)
                f(b*.245,H-1.837,.38,b*.216,1.93,.89,WHITE,"head")
                glazing(face_at(f,.81),b*.245,H-1.665,b*.177,1.425,WHITE,GLASS,bars=3)
            for sign in (-1,1):
                f=face(x,z+sign*b/2,0,sign)
                if stage>=5 and number==J13 and not i:
                    # Keep the more solid brick end facing the boulevard.
                    inset=.256*a if sign>0 else 0
                    if inset:
                        amount=max(2,round(inset/3.519))
                        X=x-a/2+inset/2
                        box(X,base,F+.456,inset,P*L,.937,"#ab5e43","brick end")
                        g=face(X,F+.924,0,1)
                        for k in range(amount):
                            u=(k+.5-amount/2)*inset/amount
                            for j in range(L):
                                glazing(g,u,base+j*P+.788,inset/amount*(.335 if k==1 else .635),1.397,IRON,GLASS,bars=0 if k==1 else 1,split=0)
                    facade(face(x+inset/2,F if sign>0 else B,0,sign),a-inset,i)
                    continue
                if stage>=3:
                    facade(f,a,i)
                    continue
                count=max(1,round(a/3.334))
                for j in range(L):
                    for k in range(count):
                        pane(f,(k+.5-count/2)*a/count,base+j*P+.751,a/count*.652,1.66)
            if stage>=5 and number==V29:
                for side in (-1,1):
                    if not (0<=i+side<len(parts)):continue
                    other=parts[i+side]
                    for near,far in ((other[3],F),(B,other[2])):
                        if far-near<4.96:continue
                        usable=far-near-2.316
                        count=max(1,round(usable/3.833))
                        stride=usable/count
                        g=face(l if side<0 else r,(near+far)/2,side,0)
                        for j in range(L):
                            g(0,base+(j+1)*P-.141,.039,far-near,.192,.153,"#c9c4b8","course")
                            for q in range(count):
                                u=(q+.5-count/2)*stride
                                glazing(g,u,base+j*P+.897,min(stride*.565,1.467),1.393,WHITE,GLASS,bars=1,split=0)
            for sign in (-1,1):
                if sign<0 and i or sign>0 and i<len(parts)-1:continue
                f=face(x+sign*a/2,z,sign,0)
                if stage>=3:
                    facade(f,b,i,True)
                    continue
                count=max(1,round(b/3.84))
                for j in range(L):
                    for k in range(count):
                        pane(f,(k+.5-count/2)*b/count,base+j*P+.678,b/count*.587)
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
