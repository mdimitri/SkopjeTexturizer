"""Star Aerodrom 151. Metre-based, with local X/Z plan and Y up."""
import math

J2B,J2A,H,K,C,M,A=474533811,474533812,475231121,647499873,647499874,242205061,38003582
PLANS={J2B:("osm_474533811",11,9.81,1,30.95),J2A:("osm_474533812",12.74,12.14,1,30.80),
       H:("osm_475231121",17.33,12.57,1,30.85),K:("osm_647499873",7.85,12.3,1,-7.26),
       C:("osm_647499874",9.35,14.99,1,-7.26),M:("osm_242205061",23.33,32.07,8,42.57),
       A:("osm_38003582",25.14,10.44,8,-6.87)}
LABELS={J2B:"Jane Sandanski 2B",J2A:"Jane Sandanski 2A",H:"Tree-lined shop 475231121",
        K:"Fuel station kiosk",C:"Fuel station canopy",M:"Vladimir Komarov 18A",A:"ASNOM 10"}
LIMITS={J2B:((9,17),(8,15),(1,1)),J2A:((10,20),(9,17),(1,1)),
        H:((14,28),(10,22),(1,2)),K:((6,11),(10,17),(1,1)),
        C:((8,14),(12,22),(1,1)),M:((19,36),(26,48),(5,13)),A:((21,41),(9,17),(4,13))}
VIEWS={J2B:[7,1,0],J2A:[1,0,3],H:[1,0,4],K:[4,1,2],C:[1,2,4],M:[6,1,4],A:[0,2,3]}
CREAM,PALE,BLUE,DARK,GLASS="#ede9df","#d7cabb","#64818a","#434044","#64737d"
SAND,COCOA,STONE,BRICK,GOLD="#d6b89a","#745141","#ada195","#a95449","#d09634"
P=2.927

def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w=W if width is None else width
    d=D if depth is None else depth
    n=N if levels is None else levels
    if not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number]))
            and n==int(n) and changes in range(5) and stage in range(1,7)):
        raise ValueError("outside family 151 limits")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    pitch={J2A:3.298,J2B:3.244,H:3.277,C:4.793,K:3.194,M:3.044,A:2.821}[number]
    base={K:.226,C:.139,H:.117,M:.216,A:.822}.get(number,.274)
    wall={J2A:"#b9a593",J2B:"#bdac87",H:"#e4d7b8",C:"#759097",K:"#eeebdf",M:"#e4d9c8",A:"#b46852"}[number]
    h=n*pitch+base

    def basis(x,z,theta=0):
        c,s=math.cos(theta),math.sin(theta)
        def f(u,y,t,a,b,q,color,tag="wall",finish=None):
            assert min(a,b,q)>0,(a,b,q,tag)
            rows.append([round(v,5) for v in (x+c*u+s*t,y+b/2,z-s*u+c*t,a,b,q)]
                        +[color,tag,0,0,theta]+([{"finish":finish}] if finish else []))
        def offset(u,t,turn=0):
            return basis(x+c*u+s*t,z-s*u+c*t,theta+turn)
        f.offset=offset
        f.point=lambda u,y,t:(x+c*u+s*t,y,z-s*u+c*t)
        return f

    def pane(f,u,y,a,b=1.5,t=0,paint=CREAM):
        f(u,y-.04,t+.038,a+.124,b+.113,.108,paint,"frame")
        f(u,y,t+.098,a,b,.059,GLASS,"pane","clear")
        f(u,y,t+.128,.056,b,.048,paint,"mullion")

    def tri(a,b,c,paint):
        for p in (a,b,c):mesh["xyz"].extend(p)
        mesh["colors"].append(paint)

    def quad(a,b,c,d,paint):
        tri(a,b,c,paint)
        tri(a,c,d,paint)

    def roof_field(f,L,D,y,rise,paint,hip):
        # Four eaves in the local frame with an optional hipped end.
        l,r=-L/2,L/2
        a,b=-D/2,D/2
        p=f.point
        A,B,C,E=p(l,y,a),p(l,y,b),p(r,y,b),p(r,y,a)
        tip=min(hip,L*.399)
        U,V=p(l+tip,y+rise,0),p(r-tip,y+rise,0)
        quad(A,U,V,E,paint)
        quad(B,C,V,U,paint)
        tri(A,B,U,paint if hip else wall)
        tri(E,V,C,paint if hip else wall)
        f(0,y+rise-.044,0,L-2*tip+0,.118,.181,paint,"ridge")


    def faces(f,L,D):
        for j,(x,z) in enumerate(((0,D/2),(L/2,0),(0,-D/2),(-L/2,0))):
            yield f.offset(x,z,j*math.pi/2),j,(D if j%2 else L)

    def resident(g,x,y,t,L):
        key=(round(x*37)+round(y*31)+round(x*y)+number)%131
        if not changes:return
        if key%17<changes*3:
            drop=(key%4)*.277+.332
            g(x,y+1.341-drop,t+.148,L+.044,drop,.074,CREAM if key%3 else PALE,"blind")
        if key%13<changes:
            u=x+.154*L
            g(u,y-.691,t+.151,.734,.482,.343,PALE,"condenser")
            g(u-.124,y-.658,t+.333,.411,.436,.059,STONE,"grille")
            for sign in (-1,1):g(u+sign*.252,y-.749,t+.166,.059,.079,.369,DARK,"bracket")





    def cap(g,x,z,y,B,D,rise,paint):
        g(x,y,z,B,rise,D,STONE,"room")
        g(x,y+rise-.041,z,B+.179,.141,D+.191,paint,"cap")
        for sign in (-1,1):
            g(x+sign*(B*.5-.062),y+rise+.08,z,.127,.141,D+.091,paint,"coping")
            g(x,y+rise+.08,z+sign*(D*.5-.055),B,.139,.118,paint,"coping")

    def mono(g,B,D,y,rise,paint):
        # A closed slant on the local Z axis. A negative rise reverses the rake.
        x,z=B/2,D/2
        p=g.point
        a,b=y+max(rise,0)+.176,y+max(-rise,0)+.176
        top=[p(-x,a,-z),p(-x,b,z),p(x,b,z),p(x,a,-z)]
        low=[(u,y,v) for u,_,v in top]
        quad(*top,paint)
        quad(*reversed(low),wall)
        for k in range(4):quad(top[k-1],low[k-1],low[k],top[k],wall)
        for sign,t in ((-1,a),(1,b)):g(0,t-.038,z*sign,B+.074,.098,.153,paint,"flashing")

    def vent(g,x,z,y,rise):
        g(x,y,z,.462,rise,.497,STONE,"flue")
        g(x,y+rise-.041,z,.571,.091,.564,DARK,"vent")
        g(x,y+rise+.041,z,.591,.085,.597,PALE,"cap")


    def balcony(g,x,y,L,paint,t=1.213):
        p=g.offset(x,0)
        if stage>=5:
            key=(number+round(37*x+19*y))%23
            if key<changes*(4 if number==A else 1):
                pane(p,0,y+.79,L-.104,pitch-.945,t-.113)
                for s in (-1,1):
                    pane(p.offset(s*(L/2-.055),t/2,s*math.pi/2),0,y+.79,t-.127,pitch-.945,-.075)
            if y>=h-pitch-.03:p(0,h-.123,t/2,L+.127,.234,t+.117,wall,"cap")
        pane(p,0,y+.142,L*.694,2.126)
        p(0,y-.123,t*.494,L,.179,t+.076,STONE,"slab")
        p(0,y,t,L,.76,.147,paint,"parapet")
        p(0,y+.975,t,L,.059,.067,PALE,"rail")
        for sign in (-1,1):
            p(sign*(L/2-.056),y,t*.5,.129,.791,t,paint,"return")
            p(sign*(L/2-.056),y+.948,t*.5,.053,.081,t+.057,PALE,"rail")
            p(sign*(L/2-.056),y+.716,t,.061,.282,.076,PALE,"post")

    def handles(g,x,y,t):
        for s in (-1,1):
            g(x+s*.147,y+.883,t+.166,.048,.479,.132,PALE,"pull")

    def hose(g):
        # Loop from the top arm to a side holster. Swept square section at 31 mm.
        pts=[(.298,1.688),(.298,2.073),(.361,2.155),(.594,2.166),
             (.773,2.087),(.854,1.895),(.809,.446),(.783,.272),
             (.722,.172),(.612,.171),(.529,.251),(.493,.409),(.49,.982)]
        rings=[]
        for i,(x,y) in enumerate(pts):
            a,b=pts[max(0,i-1)],pts[min(i+1,len(pts)-1)]
            t=math.atan2(b[1]-a[1],b[0]-a[0])
            rings.append([g.point(x+v*math.sin(t),base+y-v*math.cos(t),.063+z)
                          for v,z in ((.016,.016),(-.016,.016),(-.016,-.016),(.016,-.016))])
        for a,b in zip(rings,rings[1:]):
            for k in range(4):quad(a[k-1],b[k-1],b[k],a[k],DARK)
        g(.298,base+1.655,.063,.078,.426,.072,STONE,"arm")
        g(.431,base+.889,.063,.163,.301,.157,DARK,"holster")

    def rounded(g,x,y,L):
        c=g.offset(x,0)
        pane(c,0,y+.116,L*.618,2.143)
        p=c.point
        for i in range(14):
            a,A=math.pi*(i/14-.5),math.pi*((i+1)/14-.5)
            u,v=L*.5*math.sin(a),1.236*math.cos(a)
            U,V=L*.5*math.sin(A),1.236*math.cos(A)
            m=c.offset((u+U)/2,(v+V)/2,math.atan2(v-V,U-u))
            m(0,y-.157,0,math.hypot(u-U,v-V)+.03,1.178,.133,wall,"parapet")
            tri(p(0,y+.02,0),p(u,y+.02,v),p(U,y+.02,V),PALE)
            tri(p(0,y-.134,0),p(U,y-.134,V),p(u,y-.134,v),CREAM)

    def structure(f):
        if number in (K,C):station(f)
        elif number in (J2A,J2B):retail(f)
        elif number==H:hall(f)
        elif number==M:corner(f)
        else:courtyard(f)

    def station(f):
        steel="#385975"
        if number==C:
            f(0,h,0,w,.128,d,"#939799","roof")
            for sign in (-1,1):
                for a in (-1,1):f(a*w*.337,0,sign*d*.313,.186,h,.182,steel,"column")
            if stage>=3:
                f(.337*w,0,0,1.249,base,.833*d,STONE,"island")
                for a in (-1,1):
                    f(a*w*.337,h-.265,0,.165,.266,d*.949,steel,"girder")
                for k in range(7):
                    f(0,h-.136,(k/6-.5)*d*.948,w*.962,.142,.156,steel,"rafter")
                for s in (-1,0,1):
                    p=f.offset(.337*w,s*.231*d,math.pi/2)
                    p(0,base,0,.814,1.107,.553,STONE,"dispenser")
                    p(0,base+1.062,0,.871,.579,.615,DARK,"meter")
                    if stage>=5:hose(p)
                    if stage>=4:
                        p(0,base+.008,0,.889,.143,.658,DARK,"toe")
                        p(0,base+1.637,0,.912,.082,.655,PALE,"cap")
                        for sign in (-1,1):
                            p(0,base+1.149,sign*.314,.718,.389,.036,STONE,"display")
                            p(0,base+1.328,sign*.331,.509,.113,.055,"#576664","readout")
                if stage>=5:
                    for sign in (-1,1):
                        f(.337*w,base,sign*d*.379,.581,.561,.423,"#92463b","safetyBox")
                        f(.337*w,base+.532,sign*d*.379,.603,.068,.459,DARK,"lid")
                        f(.337*w,base,sign*d*.313,.289,.188,.281,steel,"foot")
                        f(-.337*w,0,sign*d*.313,.371,.21,.391,STONE,"foot")
                if stage>=4:
                    count=round(w/.197)
                    for k in range(count):
                        f(((k+.5)/count-.5)*w,h-.041,0,.066,.213,d,"#73746e","rib")
                    for u in (-1,1):
                        for v in (-1,0,1):
                            f(u*w*.197,h-.201,v*d*.316,.578,.093,.422,PALE,"housing")
                            f(u*w*.197,h-.228,v*d*.316,.432,.048,.314,CREAM,"light")
            return
        f(0,0,0,w,base,d,STONE,"plinth")
        f(0,base,0,w,h-base,d,wall)
        f(0,h-.245,0,w+.769,.652,d+.861,steel,"fascia")
        g=f.offset(w/2,0,math.pi/2)
        for sign in (-1,1):
            pane(g,sign*d*.269,base+.966,d*.333,1.747,0,steel)
        pane(g,0,base+.087,1.747,2.619,0,steel)
        if stage>=3:
            f(0,h+.387,0,w+.54,.078,d+.686,"#c1bdb1","roof")
            g(0,0,.327,2.418,base,.722,STONE,"step")
            if stage>=5:
                handles(g,0,base,0)
                g(0,base+.047,.121,1.779,.323,.078,steel,"kick")
                g(0,base+2.118,.125,1.824,.092,.084,steel,"transom")
                for sign in (-1,1):
                    g(sign*d*.269,base+2.264,.126,d*.342,.057,.086,steel,"transom")
                    g(sign*d*.469,base,.061,.101,h-base,.129,steel,"trim")
                    g(sign*d*.449,base,.294,.237,.856,.231,"#a33e34","safetyBox")
                    g(sign*d*.449,base+.822,.298,.117,.146,.114,DARK,"handle")
                g(0,0,.512,d,.105,1.083,PALE,"apron")
            if stage>=4:
                for side,j,L in faces(f,w+.769,d+.861):
                    count=round(L/.197)
                    for k in range(count):
                        side(((k+.5)/count-.5)*L,h-.234,.025,.048,.603,.059,"#4c7698","rib")
                for sign in (-1,1):
                    f(0,h+.421,sign*(d/2+.260),w+.509,.121,.121,PALE,"coping")
                f(-.371*w,h+.445,0,.183,.053,d+.445,DARK,"channel")
                cap(f,-.203*w,-.24*d,h+.43,1.321,1.162,.289,PALE)
            for sign in (-1,1):
                side=f.offset(0,sign*d/2,0 if sign>0 else math.pi)
                for k in (-1,0,1):
                    pane(side,.213*w*k,base+1.879,.781,.654,0,steel)
                g(sign*d*.269,base+.885,.106,d*.352,.104,.299,steel,"sill")

    def retail(f):
        f(0,0,0,w,base,d,STONE,"plinth")
        f(0,base,0,w,h-base,d,wall)
        f(0,h,0,w+.213,.206,d+.167,DARK,"eaves")
        roof_field(f,w+.215,d+.178,h+.204,1.706 if number==J2A else 1.367,
                   "#955845" if number==J2A else "#ae735a",w*.432)
        if stage>=4:
            t=1.784 if number==J2A else 1.275
            corner=f.offset(-w/2,-d/2,math.pi)
            corner(t/2,h-.294,t/2,t,.189,t,DARK,"canopy")
            dark="#745b45" if number==J2A else "#4b4d4c"
            panel_height=1.418 if number==J2A else 1.176
            corner((t-.233)/2,h-.113,t-.259,t-.233,panel_height,.181,dark,"fascia")
            corner(t-.259,h-.113,(t-.233)/2,.181,panel_height,t-.233,dark,"fascia")
            if number==J2A:
                shade=f.offset(-w*.208,-d/2,math.pi)
                mono(shade.offset(0,2.219),w*.394,1.234,h-.835,.32,"#706d61")
                for a in (-1,1):shade(a*w*.182,0,2.694,.091,h-.63,.112,DARK,"support")
            else:
                g=f.offset(w/2,0,math.pi/2)
                g(0,0,.066,1.341,2.412,.16,COCOA,"door")
                g(0,2.398,.366,1.577,.129,.842,STONE,"canopy")
            vent(f,-.128*w,.076*d,h,2.338)
        if stage>=5:
            rear=f.offset(0,d/2)
            for k in (-1,1):
                rear(k*w*.188,base+1.566,.044,1.024,.719,.136,STONE,"vent")
                for m in range(5):rear(k*w*.188,base+1.621+.123*m,.114,.962,.058,.065,DARK,"louvre")
            if number==J2A:
                rear(-w*.376,0,.071,1.188,2.249,.191,COCOA,"door")
                rear(-w*.376,2.199,.391,1.521,.175,.866,DARK,"canopy")
            else:
                g=f.offset(w/2,0,math.pi/2)
                g(.424,.973,.182,.183,.043,.115,PALE,"latch")
        for g,j,L in faces(f,w,d):
            if j<2:continue
            if stage>=3:
                limit=0 if j!=2 or number==J2B else .372*w
                t=1.784 if number==J2A else 1.275
                g(limit/2,h-.294,t/2,L-limit,.189,t+.156,DARK,"canopy")
                g(limit/2,h-.113,t-.259,L-limit,1.418 if number==J2A else 1.176,.181,
                  "#745b45" if number==J2A else "#4b4d4c","fascia")
                if stage>=4:
                    for m in (-1,0,1):
                        x=limit/2+m*(L-limit)/3
                        tint=("#c09442","#80756b","#b49963") if number==J2A else ("#9e9989","#c2ae78","#8e9795")
                        g(x,h+.027,t-.153,(L-limit)/3-.125,.907,.113,tint[m+1],"cladding")
                for a in (-1,1):
                    u=limit/2+a*((L-limit)/2-.32)
                    g(u,0,t-.372,.153,h-.148,.162,DARK,"column")
            count=round(L/(2.842 if number==J2A else 2.329))
            for k in range(count):
                x=((k+.5)/count-.5)*L
                if stage>=3 and number==J2A and j==2 and x<-.142*L:continue
                if stage>=5:
                    g(x,base+2.214,.119,L/count-.151,.093,.113,PALE,"transom")
                    if k==count//2 and j==(2 if number==J2B else 3):handles(g,x,base,0)
                    else:g(x,base+.067,.109,L/count-.094,.301,.173,STONE,"kick")
                    g(x,h-.313,.476,.248,.082,.351,CREAM,"light")
                if stage>=3 and k==count//2 and j==(2 if number==J2B else 3):
                    pane(g,x,base+.035,L/count-.289,2.612,0,CREAM)
                    g(x,0,.374,L/count+.014,base,.867,STONE,"step")
                else:pane(g,x,base+.228,L/count-.279,2.492,0,DARK)

    def hall(f):
        f(0,0,0,w,base,d,STONE,"plinth")
        f(0,base,0,w,h-base,d,wall)
        f(0,h,0,w+.436,.135,d+.439,COCOA,"eaves")
        roof_field(f,w+.536,d+.481,h+.129,1.971,"#9f6549",3.916)
        if stage>=3:
            wing=f.offset(.348*w,.337*d,math.pi/2)
            wing(0,h,0,.344*d,.124,.304*w,wall,"attic")
            mono(wing,.366*d,.319*w,h+.119,1.774,"#796f60")
            front=f.offset(0,d/2)
            annex=front.offset(-.138*w,1.072)
            annex(0,0,0,.49*w,base,2.143,STONE,"plinth")
            annex(0,base,0,.49*w,2.496,2.139,wall)
            mono(annex,.499*w,2.412,base+2.487,.411,"#a34c3a")
            for k in range(5):pane(annex.offset(0,1.07),.094*w*(k-2),base+.573,.088*w,1.724)
            pane(front,(.187 if stage>=6 else .124)*w,base+.024,1.057,2.294,0,COCOA)
            pane(front,.297*w,base+.122,.981,2.216,0,CREAM)
            pane(front,.43*w,base+.917,1.22,1.404)
        if stage>=4:
            west=f.offset(-w/2,0,-math.pi/2)
            for k in (-.326,-.11,.124,.362):
                if abs(k)<.2:pane(west,k*d,base+1.573,.653,.592)
                else:pane(west,k*d,base+1.017,1.493,1.384)
            vent(f,-.217*w,.051*d,h,2.811)
            if stage>=5:
                if stage>=6:
                    for side in (-1,1):
                        front((.187*w+side*.607),base,.116,.147,2.519,.278,PALE,"jamb")
                    front(.187*w,base+2.318,.116,1.357,.177,.282,PALE,"lintel")
                    for i in range(6):front(.43*w+.183*(i-2.5),base+.91,.177,.032,1.413,.054,DARK,"bar")
                    for i in (.932,2.277):front(.43*w,base+i,.142,1.334,.064,.148,DARK,"guard")
                    annex(0,base+2.479,1.175,w*.495,.184,.198,"#914c3a","fascia")
                    for a in (-1,1):annex(a*.239*w,0,1.021,.151,base+2.527,.236,PALE,"trim")
                for x in (.187 if stage>=6 else .124,.297):
                    handles(front,x*w,base,0)
                    front(x*w,0,.199,1.156,base,.438,PALE,"step")
                for k in range(5):
                    annex((k-2)*.094*w,base+1.949,1.217,.088*w,.082,.086,CREAM,"transom")
                annex(0,base+.381,1.137,.489*w,.205,.226,PALE,"sill")
                for s in (-1,1):
                    front(s*(w/2-.081),0,.068,.124,h,.146,COCOA,"pipe")
                for k in range(round(1.62*d)):
                    z=k/round(1.62*d)*(.301*d)
                    front(0,h+.144+1.971*z/(d*.5+.241),.214-z,.607*w,.056,.076,"#b37754","tile")
            mono(front.offset(.159*w,.602),.232*w,1.486,base+2.503,.263,"#9f4f41")
            rear=f.offset(0,-d/2,math.pi)
            for k in (-1,0,1):pane(rear,w*k*.247,base+1.676,1.117,.636)
            if n==2:
                for g,j,L in faces(f,w,d):
                    for k in range(round(L/3.5)):
                        pane(g,((k+.5)/round(L/3.5)-.5)*L,base+pitch+.985,1.248,1.298)
        for j in range(2):
            if stage>=3 and not j:continue
            g=f.offset(w/2 if j else 0,0 if j else d/2,j*math.pi/2)
            L=d if j else w
            for k in range(4):pane(g,L*((k+.5)/4-.5),base+.931,1.477,1.311)

    def courtyard(f):
        f(0,0,0,w,base,d,STONE,"plinth")
        f(0,base,0,w,h-base,d,wall)
        f(0,h,0,w+.248,.157,d+.337,STONE,"roof")
        if stage>=4:
            mono(f.offset(0,0),w*.194,d+.104,h+.151,.582,"#974846")
            for sign in (-1,1):
                g=f.offset(sign*.288*w,0)
                mono(g,.368*w,d+.177,h+.154,.317,"#afa39a")
                g(0,h-.097,-.477*d,.336*w,.303,.173,DARK,"fascia")
                for k in (-1,1):vent(g,k*w*.093,.096*d,h,1.197)
                cap(f,sign*.292*w,-d*.437,h,.19*w,.251*d,.772,DARK)
        for g,j,L in faces(f,w,d):
            if j%2:
                for i in range(n):pane(g,0,base+i*pitch+.918,1.393,1.329)
                continue
            if stage>=3:
                for sign in (-1,1):
                    g(sign*.311*L,base,.488,.128*L,h-base+.612,1.032,"#b35b46","blade")
                    for a in (-1,1):
                        g((.311+a*.064)*L*sign,base,.553,.151,h-base+.612,1.177,DARK,"reveal")
            if stage>=5:
                for a in (-1,1):
                    for i in range(n):
                        g(a*.311*L,base+i*pitch,1.02,.12*L,.082,.077,PALE,"tie")
                if j==2:
                    pane(g,0,.142,2.101,2.361,.115,DARK)
                    handles(g,0,.127,.115)
                    g(0,0,.582,2.353,.15,1.218,STONE,"step")
                    g(0,2.627,.741,3.126,.223,1.549,DARK,"canopy")
            g(0,base,.024,.259*L,h-base,.122,CREAM,"core")
            for a in (-1,1):
                for i in range(n):
                    y=base+i*pitch
                    for u in (.052,.191,.421):
                        if stage>=3 and u!=.052:
                            balcony(g,u*L*a,y,min(3.008,.105*L),PALE,1.179)
                            continue
                        if stage>=5 and u==.052:
                            if not i and j==2:continue
                            resident(g,u*L*a,y+.814,.076,1.223)
                        pane(g,u*L*a,y+.814,1.223,1.503,.076 if u==.052 else 0)

    def corner(f):
        sx,sz=w/23.33,d/32.07
        def block(l,r,a,b):
            L,D=(r-l)*sx,(b-a)*sz
            g=f.offset((l+r)*sx/2,(a+b)*sz/2)
            g(0,0,0,L,base,D,STONE,"plinth")
            g(0,base,0,L,h-base,D,wall)
            g(0,h,0,L,.135,D,STONE,"roof")
        block(-9.76,4.42,-17.17,2.7)
        block(-9.76,-1.62,2.7,10.35)
        block(-1.62,13.56,2.7,14.9)
        if stage>=4:
            roof_field(f.offset(-2.67*sx,-3.41*sz,math.pi/2),27.683*sz,14.427*sx,h+.126,2.156,"#995945",0)
            roof_field(f.offset(5.97*sx,8.802*sz,math.pi/2),12.492*sz,15.337*sx,h+.141,2.192,"#a6614e",0)
            cap(f,.676*sx,6.195*sz,h+.127,4.613*sx,5.151*sz,2.229,"#a26656")
            for k in (-8.542,-2.131,2.626):vent(f,-3.982*sx,k*sz,h,2.447)
        path=[(-9.76,10.35),(-1.62,10.35),(-1.62,14.9),(13.56,14.9),
              (13.56,2.7),(4.42,2.7),(4.42,-17.17),(-9.76,-17.17)]
        for idx,((x,z),(X,Z)) in enumerate(zip(path,path[1:]+path[:1])):
            g=f.offset(.5*(x+X)*sx,.5*(z+Z)*sz,math.atan2(z-Z,X-x))
            L=math.hypot((x-X)*sx,(z-Z)*sz)
            count=max(1,round(L/3.148))
            if stage>=6 and idx in (2,7) and count%2==0:count+=1
            g(0,base+(n-3)*pitch,.036 if stage>=6 and idx==0 else .021,L,pitch,.058,"#924846","band")
            if stage>=6:
                if idx==2:
                    end=(count//2+.5)/count*L-L/2
                    for a in (-1,1):
                        g(end+a*.729,base+pitch,.398,.113,h-pitch-base,.936,wall,"return")
                    # Translucent shop rain cover with exposed perimeter bars.
                    g(0,2.671,1.071,.346*L,.121,2.172,"#7598a4","glazedRoof")
                    g(0,2.643,2.109,.348*L,.13,.157,DARK,"beam")
                    for a in (-1,1):
                        g(a*.164*L,0,2.079,.119,2.736,.119,DARK,"support")
                    for k in range(7):g((k-3)*.056*L,2.764,1.075,.068,.071,2.212,DARK,"rafter")
                    for u in (-.417,.119):
                        g(u*L,base+pitch,.094,.127,h-base-pitch,.219,PALE,"pipe")
                if idx==7:
                    # Raised red pediment centred over the west window strip.
                    crest=g.offset(-.079*L,0)
                    crest(0,h-.312,.428,.374*L,.948,1.047,"#954a46","pediment")
                    roof_field(crest.offset(0,.381,math.pi/2),1.526,.394*L,h+.625,1.317,PALE,0)
                    p=crest.point
                    tri(p(-.197*L,h+.628,1.148),p(.197*L,h+.628,1.148),p(0,h+1.946,1.148),"#954a46")
                    for k in range(16):
                        a,A=k*math.pi/16,(k+1)*math.pi/16
                        tri(p(0,h+.422,1.166),p(.821*math.cos(a),h+.422+.62*math.sin(a),1.166),
                            p(.821*math.cos(A),h+.422+.62*math.sin(A),1.166),PALE)
                    for a in (-1,1):
                        g(a*.281*L,base+(n-2)*pitch,.306,.436*L,2*pitch,.683,wall,"attic")
                if idx==0:
                    g(0,base+pitch,.022,L,(n-1)*pitch,.061,wall,"end")
            if stage>=5:
                if idx in (2,7):
                    g(0,h-.341,.564,L,.446,1.199,"#9f544a","cornice")
                    g(0,h+.028,.59,L,.153,1.304,PALE,"coping")
                if idx==7:
                    mono(g.offset(-.291*L,1.424),.334*L,2.968,2.788,.228,"#929a93")
                    for sign in (-1,1):
                        g((-.291+.154*sign)*L,0,2.652,.138,2.891,.139,PALE,"support")
            for i in range(n):
                y=base+i*pitch
                for k in range(count):
                    u=((k+.5)/count-.5)*L
                    if stage>=6 and idx==0 and i and k<count-1:continue
                    if not i:
                        if stage>=5:
                            g(u,y+2.144,.148,L/count-.144,.069,.083,PALE,"transom")
                            g(u-L/count*.5+.086,0,.099,.156,2.798,.334,STONE,"pier")
                            if k==count//2:
                                handles(g,u,y,0)
                                g(u,0,.393,L/count,base,.851,STONE,"step")
                        pane(g,u,y+.086,L/count-.213,2.477,0,COCOA)
                        g(u,y+2.588,.14,L/count,.45,.513,"#753a34","fascia")
                    elif stage>=3 and ((idx==2 and k in (count//2,count-1)) or
                            (idx==7 and k==count//2 and i>=n-3) or (idx in (3,5) and k==count//2)):
                        if stage>=5 and i>=n-2:
                            rounded(g,u,y,min(2.789,L/count-.132) if k==count-1 else 1.463)
                            continue
                        balcony(g,u,y,min(3.273,L/count-.13) if k==count-1 else 1.509,wall,
                                1.482 if k==count-1 else .882)
                    else:
                        t=.641 if stage>=6 and idx==7 and i>=n-2 else 0
                        pane(g,u,y+.852,min(1.482,L/count*.494),1.417,t)
                        if stage>=5:resident(g,u,y+.852,t,min(1.482,L/count*.494))

    f=basis(0,0)
    if stage>=2:structure(f)
    else:
        f(0,0,0,w,h,d,wall)
        f(0,h,0,w,.156,d,DARK,"roof")
        for j in range(4):
            span=d if j%2 else w
            side=f.offset(*[(0,d/2),(w/2,0),(0,-d/2),(-w/2,0)][j],j*math.pi/2)
            bays=max(1,round(span/3.11))
            for a in range(bays):
                u=span*((a+.5)/bays-.5)
                for i in range(n):
                    pane(side,u,base+.871+i*pitch,1.52)
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,PALE,"roofMesh",0,0,0,mesh])
    return rows







def closeups(number,w,d,n):
    t=number in (J2A,J2B,A)
    z=(-1 if t else 1)*(d/2+12)
    h=n*(2.821 if number==A else 3.044)
    views=[[0,1.749,z,180 if t else 0,3,46],[w/2+13,2,0,-90,4,50],
           [.222*w,h+13,.436*d+11,-18,-38,57],[-.244*w,h+12,-.479*d-12,153,-34,54]]
    if number in (C,K):views[:2]=[[w/2+12,1.716,0,-90,4,57],[w/2+4,1.3,1,-90,8,66]]
    if number in (M,A):
        views[1]=[-w/2-13,.674*h,0,90,3,48] if number==M else [0,.67*h,z,180,4,51]
    if number in (J2A,J2B):views[1]=[-w/2-11,1.958,0,90,3,48]
    return views
