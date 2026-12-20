"""Star Aerodrom 148. Metre-based, with local X/Z plan and Y up."""
import math

F,T,J,V,M,R,S=144204246,284742279,37977912,38001268,242205062,35541926,958603638
PLANS={F:("osm_144204246",19.77,20.03,9,31.27),T:("osm_284742279",20.34,16.59,8,33.43),
       J:("osm_37977912",62.73,62.37,7,36.09),V:("osm_38001268",19.38,19.49,12,34.02),
       M:("osm_242205062",34.62,22.68,7,41.23),R:("osm_35541926",20.47,21.24,12,38.89),
       S:("osm_958603638",49.92,17.45,11,-59.41)}
LABELS={F:"Franjo Kluz 11B",T:"3 Makedonska Brigada 31B",J:"Jane Sandanski 3",
        V:"Vladimir Komarov 19",M:"Vladimir Komarov 18B",R:"Vladimir Komarov 23",
        S:"Metodija Satorov Sarlo 9"}
LIMITS={F:((16,30),(16,28),(5,13)),T:((17,32),(13,26),(5,13)),
        J:((52,97),(51,96),(4,11)),V:((16,27),(16,30),(6,18)),
        M:((28,51),(19,34),(5,11)),R:((16,29),(18,29),(6,19)),
        S:((39,78),(13,26),(5,16))}
VIEWS={35541926:[5,3,4],37977912:[4,7,9],38001268:[0,6,4],144204246:[0,1,4],242205062:[2,8,5],284742279:[0,2,8],958603638:[0,1,4]}
CREAM,PALE,BLUE,DARK,GLASS="#ede9df","#d7cabb","#64818a","#434044","#64737d"
SAND,COCOA,STONE,BRICK,GOLD="#d6b89a","#745141","#ada195","#a95449","#d09634"
P=2.927

def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w=W if width is None else width
    d=D if depth is None else depth
    n=N if levels is None else levels
    if not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number]))
            and n==int(n) and changes in range(5) and (stage in range(1,7) or stage==7 and number==958603638)):
        raise ValueError("outside family 148 limits")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    pitch={V:2.883,R:2.824,J:2.798,M:3.164}.get(number,P)
    base={F:.989,T:1.034,J:.673,V:.614,M:.203,R:.927,S:.682}[number]
    wall={F:"#e5dfd3",T:"#eae6df",J:"#ba6d4e",V:"#c7b397",M:"#e4d7c6",R:"#ad554d",S:"#ceb19a"}[number]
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


    def opening(g,x,y,L,b=1.414):
        pane(g,x,y,L,b)
        if stage>=5:
            g(x,y-.092,.089,L+.143,.091,.266,PALE,"sill")
            if number!=J or L>1.3:resident(g,x,y,0,L)
            if number==V:g(x,y+1.436,.067,L+.086,1.083,.165,PALE,"spandrel")

    def entrance(g,x,L,paint,t=1.38):
        y=min(.49,base*.448)
        g(x,0,.112,L,2.733,.313,paint,"portal")
        g(x,y,.267,L-.316,2.509-y,.083,GLASS,"pane","clear")
        g(x,y,.316,.079,2.522-y,.087,CREAM,"meeting")
        g(x,2.172,.321,L-.281,.082,.101,PALE,"transom")
        g(x,2.621,t/2,L+.296,.174,t+.063,paint,"canopy")
        for s in (-1,1):
            g(x+s*.134,y+.782,.352,.057,.532,.132,PALE,"pull")
            g(x+s*(L/2-.078),0,.212,.176,2.733,.535,paint,"jamb")
        for k in range(3):g(x,0,.514+.266*k,L+.31,y*(3-k)/3,.748,STONE,"step")


    def balcony(g,x,y,L,paint,t=1.213):
        p=g.offset(x,0)
        pane(p,0,y+.142,L*.694,2.126)
        p(0,y-.123,t*.494,L,.179,t+.076,STONE,"slab")
        if stage==7 and number==S:
            i=round((y-base)/pitch)
            corner=abs(x)>.4*w or abs(x)<.46*d
            enclosed=changes and (i*7+round(x*2)+number)%17<changes*(2 if corner else 1)
            p(0,y,t,L,.502 if enclosed else .354,.148,paint,"parapet")
            for sign in (-1,1):
                p(sign*(L/2-.066),y,t*.5,.135,.559,t+.044,paint,"return")
                p(sign*(L/2-.066),y+.453,t,.054,.609,.078,CREAM,"post")
                p(sign*(L/2-.066),y+1.016,t/2,.078,.073,t+.059,PALE,"rail")
            if enclosed:
                pane(p,0,y+.524,L-.151,pitch-.71,t-.098,PALE)
                for sign in (-1,1):
                    edge=p.offset(sign*(L/2-.065),t*.5,sign*math.pi/2)
                    pane(edge,0,y+.523,t-.134,pitch-.699,-.063,PALE)
            else:
                for m in range(12):
                    p(L*(m-5.5)/12,y+.322,t,.04,.729,.043,CREAM,"picket")
                p(0,y+.971,t,L,.089,.092,PALE,"rail")
                p(0,y+.422,t,L,.061,.084,PALE,"rail")
            if i==n-1:p(0,h-.108,t*.5,L+.094,.238,t+.115,wall,"cap")
            return
        p(0,y,t,L,.76,.147,paint,"parapet")
        if stage>=5:
            key=(round(19*x)+round(y*47)+number)%19
            enclosed=changes and key<changes*(3 if number in (F,R) else 2)
            if stage>=6:
                if number==T and abs(x)<.01:enclosed=False
                if number==R and abs(x)<2:
                    enclosed=changes and (round((y-base)/pitch)*7+(5 if x<0 else 0))%11<changes*2
                if number==S:enclosed=changes and key<changes
            if enclosed:
                pane(p,0,y+.778,L-.091,pitch-.969,t-.121)
                for sign in (-1,1):
                    edge=p.offset(sign*(L/2-.075),t*.5,sign*math.pi/2)
                    pane(edge,0,y+.781,t-.125,pitch-.967,-.078)
            else:
                for k in range(7):
                    p(L*(k/7-.428),y+.726,t,.039,.266,.041,PALE,"post")
                if changes and key==10 and number not in (J,T):
                    mono(p.offset(0,t*.53),L,t+.051,y+2.142,.268,"#577568")
            if number==V:
                # Small repeated chevron relief across the solid balcony fronts.
                m=p.point
                for k in range(4):
                    u=L*(k*.25-.5)
                    tri(m(u,y+.734,t+.079),m(u+.125*L,y+.564,t+.079),m(u+.25*L,y+.734,t+.079),COCOA)
            if number!=T and y>h-pitch-.104:
                p(0,h-.108,t*.5,L+.094,.238,t+.115,wall,"cap")
        p(0,y+.975,t,L,.059,.067,PALE,"rail")
        for sign in (-1,1):
            p(sign*(L/2-.056),y,t*.5,.129,.791,t,paint,"return")
            p(sign*(L/2-.056),y+.948,t*.5,.053,.081,t+.057,PALE,"rail")
            p(sign*(L/2-.056),y+.716,t,.061,.282,.076,PALE,"post")

    def sarlo_roof(f):
        # The short central ridge rises and steps towards the street.
        p=f.point
        Y=h+.166
        r=w*.5+.207
        b=d*.5+.249
        sections=((-r,-w*.132,-.037,1.874),(-w*.132,w*.071,.099,2.242),
                  (w*.071,r,-.024,2.036))
        for j,(a,c,q,v) in enumerate(sections):
            X=a+(.395*d if j==0 else 0)
            Z=c-(.37*d if j==2 else 0)
            L=p(X,Y+v,q*d)
            R=p(Z,Y+v,q*d)
            quad(p(a,Y,-b),L,R,p(c,Y,-b),"#938f89")
            quad(p(a,Y,b),p(c,Y,b),R,L,"#c9bdae")
            if j==0:tri(p(a,Y,-b),p(a,Y,b),L,PALE)
            if j==2:tri(p(c,Y,-b),R,p(c,Y,b),"#a7a29c")
            f((X+Z)/2,Y+v-.053,q*d,Z-X,.138,.212,STONE,"ridge")
            if j:
                left=sections[j-1]
                prior=p(a,Y+left[3],left[2]*d)
                tri(p(a,Y,-b),L,prior,STONE)
                tri(p(a,Y,b),prior,L,STONE)
        cap(f,-.039*w,.209*d,h+.145,.068*w,.178*d,2.543,STONE)
        for i,(u,t) in enumerate(((-.397,-.193),(-.324,-.12),(-.289,-.015),(-.249,-.196),
                                  (-.171,-.032),(-.149,-.206),(-.076,-.155),(.021,-.131),
                                  (.119,-.119),(.161,-.218),(.187,-.021),(.258,-.189),(.285,-.011),
                                  (.332,-.119),(.377,-.221),(.295,.239),(.423,.333),(-.364,.277))):
            vent(f,u*w,t*d,h,2.426+.124*(i%3) if abs(t)<.226 else 1.784)

    def crown(f):
        if number==F:
            roof_field(f.offset(0,0,math.pi/2),d+.317,w+.32,h+.172,2.284,PALE,0)
            roof_field(f.offset(-.254*w,.264*d,math.pi/2),.438*d,.459*w,h+.234,2.704,"#974846",0)
            for k in (-1,0,1):
                roof_field(f.offset(.312*w,k*.277*d),.412*w,.268*d,h+.182,1.576,"#ada39b",.116*w)
            cap(f,-.118*w,-.037*d,h+.112,.386*w,.156*d,2.33,STONE)
        elif number==T:
            cap(f,0,-.116*d,h+.14,.206*w,.267*d,1.627,PALE)
            for sign in (-1,1):
                mono(f.offset(sign*.299*w,-.244*d),.393*w,.466*d,h+.18,.948,STONE)
            # Semicircular terminal shell over the upper loggia.
            p=f.offset(0,d/2).point
            r=min(.112*w,2.413)
            def pt(k,a,t):return p(k*math.cos(a),h-.71+k*math.sin(a),t)
            for i in range(24):
                a,A=i*math.pi/24,(i+1)*math.pi/24
                quad(pt(r,a,1.71),pt(r,a,-2.066),pt(r,A,-2.066),pt(r,A,1.71),PALE)
                quad(pt(r-.119,a,1.71),pt(r-.119,A,1.71),pt(r-.119,A,-2.066),pt(r-.119,a,-2.066),wall)
                for t in (1.71,-2.066):
                    v=(pt(r-.119,a,t),pt(r,a,t),pt(r,A,t),pt(r-.119,A,t))
                    quad(*(v if t>0 else reversed(v)),wall)
        elif number==S:
            if stage==7:sarlo_roof(f)
            else:
                roof_field(f,w+.414,d+.498,h+.166,2.202,"#aba59a",.413*d)
                cap(f,0,.138*d,h+.145,.087*w,.312*d,2.661,STONE)
            for s in (-1,1):
                f(0,h-.362,s*d/2,w+.471,.448,.856,"#974541","cornice")
        else:
            cap(f,0,0,h+.179,.204*w,.54*d,1.866,STONE)
            for s in (-1,1):
                mono(f.offset(s*.284*w,0,s*math.pi/2),.824*d,.361*w,h+.164,1.117,PALE)
                for t in (-1,1):
                    f(s*.19*w,h-.049,t*.443*d,.239*w,.604,.19*d,wall,"attic")
                    if number==R:
                        g=f.offset(s*w/2,0,s*math.pi/2)
                        g(0,h-.082,.59,.232*d,1.063,1.382,STONE,"attic")
                        g(t*.473*d,base,.124,.047*d,h-base+.436,.384,STONE,"pier")

    def pitched(f,sx,sz):
        if number==J:
            for i,(l,r,a,b) in enumerate(((-30.77,-11.09,12.94,32.24),(-11.09,9.43,-19.94,18.4),
                                        (12.86,31.96,-30.13,-10.79))):
                for sign in (-1,1):
                    g=f.offset(((l+r)/2+sign*(r-l)*.25)*sx,(a+b)*sz/2,math.pi/2)
                    roof_field(g,(b-a)*sz+.207,(r-l)*sx/2,h+.132,1.297,
                               "#974f48" if not i and sign<0 else "#93877e",0)
            mono(f.offset(11.145*sx,-15.365*sz),3.431*sx,9.161*sz,h+.128,.527,STONE)
        else:
            roof_field(f.offset(-2.78*sx,1.85*sz),30.52*sx,15.92*sz,h+.127,2.148,"#9f5c48",5.343*sx)
            roof_field(f.offset(10.565*sx,-6.075*sz,math.pi/2),14.026*sz,12.344*sx,h+.151,2.056,"#a66650",4.48*sz)
            for k in range(round(29*sx/3.718)):
                x=(-17.51+(k+.5)*29/round(29*sx/3.718))*sx
                roof_field(f.offset(x,7.208*sz,math.pi/2),5.146*sz,2.475,h+.15,1.495,"#985445",0)
            cap(f,5.693*sx,-2.08*sz,h+.106,4.089,3.555,2.045,STONE)

    def structure(f):
        if number in (M,J):
            articulated(f)
            return
        f(0,0,0,w,base,d,STONE,"plinth")
        if number in (V,R):
            cut=min(2.147,d*.114)
            f(0,base,0,w,h-base,d-cut*2,wall)
            for s in (-1,1):
                for a in (-1,1):
                    f(.277*w*s,base,(d-cut)*a/2,.446*w,h-base,cut,wall)
        elif number==T:
            split=base+round(n*.5)*pitch
            f(0,base,0,w,split-base,d,"#b2624a")
            f(0,split,0,w,h-split,d,wall)
        else:f(0,base,0,w,h-base,d,wall)
        f(0,h,0,w+.142,.186,d+.132,PALE,"roof")
        if stage>=4:crown(f)
        if stage>=5:
            if number==S:
                for k in range(0 if stage==7 else round(w/2.853)):
                    u=((k+.5)/round(w/2.853)-.5)
                    vent(f,u*w,(.112 if k%2 else -.167)*d,h,2.652-1.583*abs(u))
            elif number in (V,R):
                for sign in (-1,1):
                    vent(f,sign*.206*w,(-.114 if number==R else .104)*d,h,2.215)
                    if number==V:cap(f,sign*.324*w,-.248*d,h,.186*w,.144*d,1.427,STONE)
                    else:cap(f,-.252*w,sign*.264*d,h,.217*w,.127*d,1.628,STONE)
            else:
                for sign in (-1,1):
                    for k in (-.311,.088,.334):
                        vent(f,sign*.267*w,k*d,h,2.067 if number==F else 1.417)
        for g,j,L in faces(f,w,d):
            if number in (V,R):high(g,j,L,cut)
            elif number==S:sarlo(g,j,L)
            else:compact(g,j,L)

    def compact(g,j,L):
        if number==T and j==1:
            if stage>=4:
                for k in range(n):g(0,base+k*pitch,.072,L,.076,.129,PALE,"band")
            if stage>=3:g(0,base,.027,L,h-base,.082,wall,"flank")
            return
        if stage>=6 and number==T:
            for sign in (-1,1):
                g(sign*.494*L,base,.526,.157,h-base,1.204,wall,"return")
                if j==0:
                    g(sign*min(.11*L,2.366),base,.801,.126,h-base-pitch,1.739,wall,"return")
                if j==2:
                    g(sign*.143*L,base,.139,.161,h-base,.327,wall,"fin")
        if stage>=4:
            if number==F:
                for u in (-.438,-.172,.239):
                    g(u*L,h-.109,.511,min(2.506,L*.123),.224,1.284,wall,"cap")
            else:
                for sign in (-1,1):
                    g(sign*.434*L,h-.127,.511,min(.131*L,2.847),.221,1.211,wall,"cap")
                if j==0:
                    for sign in (-1,1):
                        g(sign*min(.11*L,2.366),h-pitch,.814,.126,pitch-.665,1.754,wall,"springer")
        for i in range(n):
            y=base+i*pitch
            if stage>=5 and i==0 and j==2:
                entrance(g,0,2.142 if number==F else 2.448,STONE)
            if number==F:
                for u in (-.438,-.291,-.172,-.033,.115,.239):
                    if stage>=5 and i==0 and j==2 and u in (-.033,.115):continue
                    if stage>=3 and u in (-.438,-.172,.239):
                        balcony(g,u*L,y,min(2.446,L*.119),wall,1.116)
                        continue
                    opening(g,u*L,y+.88,1.121 if u==-.291 else 1.493)
            else:
                for sign in (-1,1):
                    if stage>=3:
                        balcony(g,sign*.434*L,y,min(.129*L,2.788),PALE,1.056)
                        for u in (.216,.317):opening(g,sign*u*L,y+.831,1.193)
                    else:
                        for u in (.216,.351,.439):opening(g,sign*u*L,y+.831,1.193)
                if stage>=3 and j==0:
                    balcony(g,0,y,min(L*.218,4.633),PALE,1.514)
                    continue
                if stage>=5 and not i and j==2:continue
                pane(g,0,y+.024,1.921,pitch-.135,0,DARK)

    def high(g,j,L,cut):
        if stage>=6:
            if number==R and j%2:
                for sign in (-1,1):
                    g(sign*.114*L,base,.639,.13,h-base,1.503,STONE,"return")
                    g(sign*.428*L,base,.114,.156,h-base,.286,STONE,"drain")
            elif number==V:
                for sign in (-1,1):
                    g(sign*.455*L,base,.608,.221,h-base,1.445,wall,"return")
                    g(sign*.319*L,base,.587,.225,h-base,1.293,wall,"return")
                    g(sign*.091*L,base,.177,.034*L,h-base,.474,"#bc9e7d","reveal")
        if j%2 and number==R:
            for i in range(n):
                y=base+i*pitch
                for sign in (-1,1):
                    opening(g,sign*.169*L,y+.872,1.148)
                    if stage>=3:balcony(g,sign*.056*L,y,.109*L,STONE,1.266)
                    else:opening(g,sign*.06*L,y+.672,1.562)
            return
        for i in range(n):
            y=base+i*pitch
            for sign in (-1,1):
                if stage>=3:
                    pos=.382 if number==V else .348
                    balcony(g,sign*pos*L,y,min(L*.158,3.519),wall if number==V else STONE)
                    opening(g,sign*.176*L,y+.765,1.687)
                    if i==0:
                        g(sign*.269*L,base,.168,.088*L,h-base,.419,wall if number==V else STONE,"fin")
                else:
                    for u in (.176,.373):opening(g,sign*u*L,y+.847,1.429)
            if stage>=3 and not i:
                g(0,base,(-cut if not j%2 else 0)+.03,.104*L,h-base,.091,COCOA,"reveal")
            if stage>=5 and j==0 and not i:
                entrance(g.offset(0,-cut),0,min(2.237,L*.093),STONE,cut+.508)
                continue
            opening(g.offset(0,0 if j%2 else -cut),0,y+.893,1.121)

    def sarlo(g,j,L):
        if j%2:
            g(0,base,.021,L*.273,h-base,.074,"#aa5c50","panel")
            for sign in (-1,1):
                for i in range(n):
                    if stage>=3:balcony(g,sign*.433*L,base+i*pitch,min(2.335,L*.127),"#a65047",1.002)
                    for u in (.071,.219,.311):opening(g,sign*u*L,base+i*pitch+.855,1.095)
            return
        g(0,base,.061,.071*w,h-base,.142,"#913e41","stair")
        if stage>=6:
            for sign in (-1,1):
                for u in (.036,.101,.174,.298,.492):
                    g(sign*u*L,base,.616,.151,h-base,1.364,"#974641" if u!=.101 else wall,"return")
                for u,span in ((.215,.183),(.411,.169)):
                    g(sign*u*L,h-.581,.663,L*span,.533,1.754,"#923940","cornice")
                g(sign*.036*L,base,.724,.179,h-base,1.554,"#903741","jamb")
        for i in range(n):
            y=base+i*pitch
            if stage>=5 and not i:entrance(g,0,min(w*.063,3.519),COCOA)
            elif stage>=6:
                g(0,y+.038,.251,.069*w,pitch-.041,.238,"#47758b","pane","clear")
                g(0,y+.091,.378,.069*w,.093,.075,PALE,"transom")
                g(0,y+.126,.381,.066,pitch-.096,.083,PALE,"mullion")
            else:pane(g,0,y+.011,.061*w,pitch-.161,.14,DARK)
            if stage>=5:
                for sign in (-1,1):
                    for u in (.143,.335,.411):
                        for m in (0,.376,.722):g(sign*u*L,y+m,.031,.067*L,.033,.066,"#af9280","joint")
            for sign in (-1,1):
                for u in (.069,.143,.204,.267,.335,.411,.463):
                    if u in (.204,.267,.463) and not i:
                        g(sign*u*L,base,.026,L*.059,h-base,.06,"#a65047","panel")
                    if stage>=3 and u in (.069,.204,.267,.463):
                        balcony(g,sign*u*L,y,min(.057*L,3.399),PALE if u==.069 else "#a65047",1.469 if stage==7 and u==.463 else 1.213)
                        continue
                    opening(g,sign*u*L,y+.844,1.371)

    def articulated(f):
        # Exposed wall intervals are specified along the measured footprint, excluding shared contacts.
        def block(l,r,a,b):
            L,D=(r-l)*sx,(b-a)*sz
            g=f.offset((l+r)*sx/2,(a+b)*sz/2)
            g(0,0,0,L,base,D,STONE,"plinth")
            g(0,base,0,L,h-base,D,wall)
            g(0,h,0,L,.135,D,STONE,"roof")
        if number==J:
            sx,sz=w/62.73,d/62.37
            block(-30.77,-11.09,12.94,32.24)
            block(-11.09,9.43,-19.94,18.4)
            block(9.43,12.86,-19.94,-10.79)
            block(12.86,31.96,-30.13,-10.79)
            path=[(-30.77,32.24),(-11.09,32.24),(-11.09,18.4),(9.43,18.4),(9.43,-10.79),
                  (31.96,-10.79),(31.96,-30.13),(12.86,-30.13),(12.86,-19.94),
                  (-11.09,-19.94),(-11.09,12.94),(-30.77,12.94)]
        else:
            sx,sz=w/34.62,d/22.68
            block(-17.96,4.47,-6,9.7)
            block(4.47,12.4,.83,9.7)
            block(4.47,16.66,-12.98,.83)
            path=[(-17.96,9.7),(12.4,9.7),(12.4,.83),(16.66,.83),(16.66,-12.98),
                  (4.47,-12.98),(4.47,-6),(-17.96,-6)]
        if stage>=4:pitched(f,sx,sz)
        if stage>=5:
            if number==J:
                for x,z,L in ((-21.01,22.591,19.36),(-.811,-.78,38.34),(22.402,-20.47,19.33)):
                    for k in range(round(L*sz/5.117)):
                        vent(f,(x+(3.161 if k%2 else -3.266))*sx,(z+((k+.5)/round(L*sz/5.117)-.5)*L)*sz,h,1.788)
            else:
                for i in range(3):vent(f,(i*7.012-12.31)*sx,1.422*sz,h,2.925)
                for k in (-1,0,1):
                    roof_field(f.offset((10.598+k*3.147)*sx,-10.761*sz,math.pi/2),4.701*sz,2.47,h+.146,1.396,"#a76a4f",0)
        for idx,((x,z),(X,Z)) in enumerate(zip(path,path[1:]+path[:1])):
            g=f.offset(.5*(x+X)*sx,.5*(z+Z)*sz,math.atan2(z-Z,X-x))
            L=math.hypot((x-X)*sx,(z-Z)*sz)
            count=max(1,round(L/(4.464 if number==J else 3.154)))
            if stage>=6 and number==M:
                if idx in (4,6):
                    for k in range(count):
                        if k>0 and k%3==0:
                            g((k/count-.5)*L,.17,.157,.109,h-.173,.138,STONE,"drain")
                if idx==6:
                    g(-.216*L,base+pitch,.232,.331*L,.161,.623,"#7f3933","cornice")
            if number==M:g(0,base+(n-2)*pitch,.021,L,pitch,.058,"#954a46","band")
            for i in range(n):
                y=base+i*pitch
                for k in range(count):
                    u=((k+.5)/count-.5)*L
                    if stage>=3:
                        if number==J:
                            if stage>=5 and not i and k==count//2 and idx in (0,2,6):
                                entrance(g,u,2.182,STONE)
                                continue
                            if not k:g(0,y,.024,L,.112,.067,PALE,"tie")
                            if (k==0 and idx in (0,2,5,7,9,11)) or (k==count-1 and idx in (4,6,8,10)):
                                balcony(g,u,y,min(3.21,L/count-.151),PALE,1.299)
                                continue
                            if count>3 and k in (1,count-2):continue
                        else:
                            if not i:
                                if stage>=5:
                                    span=L/count
                                    g(u-span/2+.102,0,.151,.193,2.854,.371,PALE,"pier")
                                    g(u,y+2.115,.137,span-.121,.096,.073,COCOA,"transom")
                                    if k%3==1:
                                        for s in (-1,1):g(u+s*.145,1.017,.157,.041,.478,.144,PALE,"pull")
                                        g(u,0,.287,span-.212,base,.663,STONE,"step")
                                    else:g(u,y+.114,.116,span-.096,.369,.086,COCOA,"panel")
                                pane(g,u,y+.086,L/count-.209,2.541,0,COCOA)
                                g(u,y+2.642,.189,L/count,.521,.477,"#7f3933","fascia")
                                continue
                            if (idx==6 and k==count-1) or (idx==0 and k%3==1) or (idx==3 and k==0):
                                balcony(g,u,y,min(3.664,L/count-.13),wall,1.331)
                                continue
                    if stage>=6 and number==M and idx==6 and k in (0,2) and k<count-3 and i<n-2:
                        pane(g,u,y+.178,1.204,2.193,0,DARK)
                        for a in range(8):
                            g(u+.183*(a-3.5),y+.147,.261,.033,.946,.044,DARK,"picket")
                        for a in (.138,1.064):
                            g(u,y+a,.273,1.474,.062,.073,DARK,"rail")
                        for sign in (-1,1):
                            g(u+sign*.719,y+.142,.13,.057,.96,.311,DARK,"guard")
                        continue
                    if stage>=5 and number==M and idx==6 and i==1 and k in (count-3,count-2):
                        balcony(g,u,y,L/count-.062,PALE,1.381)
                        g(u,y+2.789,.701,L/count,.154,1.52,CREAM,"canopy")
                        continue
                    opening(g,u,y+.887,min(1.502,L/count*.614))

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
    h=n*(3.164 if number==M else P)
    r=14
    sign=-1 if number in (M,F) else 1
    if number==J:return [[0,2,d*.3+14,0,7,46],[w*.151+15,.58*h,0,-90,2,48],
                         [18,h+36,54,-22,-37,61],[-21,h+34,-46,162,-36,59]]
    x=-.187*w if number==M else 0
    z=(-.265*d if number==M else sign*d/2)+sign*r
    views=[[x,1.711,z,180 if sign<0 else 0,4,50],[x,h*.541,z,180 if sign<0 else 0,2,47],
           [.222*w,h+18,.436*d+16,-18,-38,57],[-.244*w,h+16,-.479*d-14,153,-34,54]]
    if number==R:views[1]=[w/2+r,h*.671,0,-90,3,44]
    return views
