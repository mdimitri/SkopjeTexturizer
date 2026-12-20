"""Star Aerodrom 154. Metre-based, with local X/Z plan and Y up."""
import math

A14,V1,A6,V11,H,J2G,J2V=38003585,38001275,38003581,1176332294,242205060,474533809,474533810
PLANS={A14:("osm_38003585",84.05,15.07,8,-8.38),V1:("osm_38001275",98.28,40.97,10,-47.70),
       A6:("osm_38003581",81.79,14.93,8,-56.37),V11:("osm_1176332294",33.52,26.26,6,-50.53),
       H:("osm_242205060",21.95,23.70,1,33.84),J2G:("osm_474533809",9.14,10.76,1,28.92),
       J2V:("osm_474533810",10.94,11.44,1,28.67)}
LABELS={A14:"ASNOM 14",V1:"Vladimir Komarov 1A",A6:"ASNOM 6",V11:"Vladimir Komarov 11",H:"Courtyard shops 242205060",J2G:"Jane Sandanski 2G",J2V:"Jane Sandanski 2V"}
LIMITS={A14:((61,122),(12,23),(4,13)),V1:((78,139),(34,63),(6,15)),A6:((61,122),(12,21),(4,14)),V11:((27,55),(22,39),(3,10)),H:((17,34),(19,35),(1,2)),J2G:((8,16),(9,17),(1,2)),J2V:((9,18),(9,18),(1,1))}
VIEWS={38001275:[12,2,4],38003581:[2,4,5],38003585:[0,7,12],242205060:[1,3,2],474533809:[0,3,6],474533810:[0,4,3],1176332294:[1,0,4]}
CREAM,PALE,BLUE,DARK,GLASS="#ede9df","#d7cabb","#64818a","#434044","#64737d"
SAND,COCOA,STONE,BRICK,GOLD="#d6b89a","#745141","#ada195","#a95449","#d09634"
P=2.927

def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w=W if width is None else width
    d=D if depth is None else depth
    n=N if levels is None else levels
    if not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number]))
            and n==int(n) and changes in range(5) and (stage in range(1,7) or stage==7 and number==38001275)):
        raise ValueError("outside family 154 limits")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    pitch={V1:2.961,V11:3.027,H:3.277,J2V:3.23,J2G:3.192}.get(number,P)
    base={A14:.639,A6:.926,V1:.274,V11:.633}.get(number,.207)
    wall={A14:"#b46852",A6:"#e6e2d9",V1:"#d8b185",V11:"#dbc9b2",H:"#e4d7b8",J2G:"#eadaca",J2V:"#bbaa98"}[number]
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


    def vault(g,B,D,y,rise,paint):
        for i in range(12):
            def arc(j,t):
                a=j*math.pi/12
                return g.point(-B*.5*math.cos(a),y+rise*math.sin(a),t)
            quad(arc(i,-D/2),arc(i,D/2),arc(i+1,D/2),arc(i+1,-D/2),paint)
            tri(g.point(0,y,D/2),arc(i+1,D/2),arc(i,D/2),wall)
            tri(g.point(0,y,-D/2),arc(i,-D/2),arc(i+1,-D/2),wall)
        g(0,y-.189,0,B,.192,D,paint,"eave")

    def crescent(g,x,y,L,t):
        # Rounded head over a rectangular light-addressable pane.
        p=g.point
        for i in range(10):
            def tip(j,R):
                angle=math.pi*j/10
                return p(x+R*math.cos(angle),y+R*math.sin(angle),t+.127)
            R=L*.5
            tri(p(x,y,t+.127),tip(i,R),tip(i+1,R),GLASS)
            quad(tip(i,R),tip(i,R+.091),tip(i+1,R+.091),tip(i+1,R),CREAM)
        g(x,y-.04,t+.135,.056,L*.5+.053,.052,CREAM,"mullion")

    def terrace_turn(g,B,D):
        p=g.offset(-B/2,D/2)
        def band(y,R,I,H,paint):
            def arc(j,r,b):
                a=j*math.pi/20
                return p.point(-r*math.cos(a),b,r*math.sin(a))
            for j in range(10):
                a,b,c,e=arc(j,R,y),arc(j+1,R,y),arc(j+1,I,y),arc(j,I,y)
                A,F,C,E=arc(j,R,y+H),arc(j+1,R,y+H),arc(j+1,I,y+H),arc(j,I,y+H)
                quad(a,b,F,A,paint)
                quad(e,E,C,c,paint)
                quad(A,F,C,E,paint)
                quad(a,e,c,b,paint)
                if j==0:quad(a,A,E,e,paint)
                if j==9:quad(b,c,C,F,paint)
        for i in range(1,n+1):
            y=base+i*pitch
            band(y-.123,1.535,.022,.179,STONE)
            if i==n:continue
            band(y,1.524,1.381,.338,"#9ba6bc")
            band(y+.977,1.479,1.421,.061,CREAM)
            for m in range(11):
                a=m*math.pi/20
                p(-1.456*math.cos(a),y+.309,1.456*math.sin(a),.045,.697,.045,PALE,"baluster")

    def roof(g,k,B,D,y):
        if stage>=6 and number==V1 and k==0:terrace_turn(g,B,D)
        if number in (A14,A6):
            if B<2.8:return
            cells=max(1,round(B/(12.31 if number==A14 else 9.84)))
            C=B/cells
            for i in range(cells):
                u=(i+.5-cells/2)*C
                paint=(["#ab6251","#9e8071","#dbd3bc","#b86951","#8c524c","#ded7c3"]
                       if number==A14 else ["#8a6c58","#977f72","#837260","#995d54","#a48a7a","#c3b39e"])
                tone=paint[(i+k*(4 if number==A14 else 3))%len(paint)]
                if stage>=5:
                    if number==A14 and k==1 and i>0:tone="#d9cdb9"
                    if number==A6:
                        tone="#a46352" if k==2 and i==0 else ("#e0dbcc" if k==3 else tone)
                    g(u+C*.5-.066,y,-D*.368,.144,1.019,D*.227,COCOA,"divider")
                cy=y+.24+(i+2*k)%3*.174
                g(u,y+.08,0,C-.018,cy-y-.08,D+.122,tone,"deck")
                g(u,cy-.021,-D*.412,C-.28,.684,D*.192,"#675d5a","parapet")
                if number==A6:
                    mono(g.offset(u,0),C-.04,D*.462,cy-.026,.45,"#776860")
                for j in range(1+(i+k)%2):
                    vent(g,u+C*(j-.5)*.352,D*.212,cy-.102,.996)
        elif number==V1:
            if k>3:return
            g(0,y+.112,0,B,.293,D,"#d4cfc5","roof")
            if k==2:
                if stage==7:
                    g(0,y+.397,-D*.203,B-.15,.231,D*.589,"#c7c1b4","elbow")
                    for sign in (-1,1):
                        g(sign*(B/2-.155),y+.548,-D*.237,.176,.261,D*.488,PALE,"flashing")
                return
            r=g if k else g.offset(0,0,-math.pi/2)
            X,Z=(B,D) if k else (D,B)
            count=max(1,round(X/4.191))
            for sign in (-1,1):
                for i in range(count):
                    if i%7==6 or (stage==7 and not k and sign<0 and i>=count*.54):continue
                    p=r.offset((i+.5-count/2)*X/count,sign*Z*.404,math.pi if sign<0 else 0)
                    vault(p,X/count*.959,Z*.229,y+.527,1.392,"#e8e4d7")
            cap(r,0,0,y+.372,X*.621,Z*.106,.731,STONE)
        elif number==H:
            roof_field(g,B+.162,D+.224,y+.11,2.184 if k==0 else 1.917,
                       "#ac6451" if k else "#985b44",min(B,D)*.424)
            vent(g,B*.119,D*.127,y,2.854)
        elif number==V11:
            if k==0:roof_field(g.offset(0,0,math.pi/2),D+.132,B+.151,y+.11,2.672,"#57565c",B*.46)
            elif stage>=6 and k==1:
                # The south pitch runs over both the front step and its chamfer.
                p=g.point
                x,z=B/2,D/2
                y+=.112
                A=p(-x,y,-z)
                U=p(-x,y+2.127,0)
                V=p(.43*x,y+2.127,0)
                C=p(x,y,-z)
                E=p(x,y,z)
                F=p(-x+.254*w,y,z+.23*d)
                G=p(-x,y,z+.23*d)
                quad(A,U,V,C,"#605f65")
                tri(C,V,E,"#605f65")
                tri(E,V,F,"#66646c")
                quad(F,V,U,G,"#65646a")
                tri(A,G,U,"#605f65")
            elif stage>=6 and k==2:return
            elif k==1:roof_field(g,B+.145,D+.153,y+.11,2.127,"#605f65",D*.334)
            else:mono(g,B,D,y+.105,-1.703,"#605f65")
        else:
            dz=-.094*D if number==J2V else -.174*D
            cap(g,-.089*B,dz,y+.09,2.189 if number==J2G else 2.73,2.49,
                2.551 if number==J2G else 2.831,COCOA)
            vent(g,.188*B,.131*D,y+.041,2.402)

    def structure(f):
        # Exposed wall intervals are obtained from the occupied cells.
        cells=[]
        def block(l,r,a,b,top,paint):
            cells.append((w*l,w*r,d*a,d*b,top,paint))
        if number==A14:
            block(-.513,.103,-.456,.264,h,wall)
            block(.103,.487,-.254,.544,h-.421,wall)
            block(.103,.125,-.456,-.254,h,wall)
        elif number==A6:
            for i,(l,r,a,b) in enumerate(((-.5,-.177,-.393,.492),(-.177,.141,-.5,.376),
                                           (.141,.371,-.408,.5),(.371,.5,-.474,.416))):
                block(l,r,a,b,h-(.429,0,.313,.777)[i],wall)
        elif number==V1:
            block(-.341,-.127,-.595,.405,h,wall)
            block(-.127,.272,-.037,.405,h-.18,wall)
            block(.272,.362,-.324,.405,h-.32,wall)
            block(.362,.569,-.324,.211,h-.32,wall)
            if stage<3:block(-.431,-.341,-.566,.369,3.636,PALE)
            block(.362,.541,.211,.405,3.412,PALE)
        elif number==V11:
            block(-.473,-.016,-.548,.452,h,wall)
            block(-.016,.527,-.351,.222,h-.29,wall)
            block(-.016,.238,.222,.452,h-.29,wall)
        elif number==H:
            block(-.43,.172,-.439,.561,h,wall)
            block(.172,.57,-.439,.088,h+.31,wall)
        else:
            block(-.5,.5,-.5,.5,h,wall)
        for k,(l,r,a,b,top,paint) in enumerate(cells):
            g=f.offset((l+r)/2,(a+b)/2)
            B,D=r-l,b-a
            g(0,0,0,B,top,D,paint)
            g(0,top-.041,0,B,.157,D,DARK,"roof")
            if number==V11 and stage>=5:
                if k==1:
                    X,Z=.289*w,.23*d
                    chamfer=f.offset(.238*w,.222*d)
                    p=chamfer.point
                    if stage<6:tri(p(0,top+.121,0),p(0,top+.121,Z),p(X,top+.121,0),"#605f65")
                    tri(p(0,0,0),p(X,0,0),p(0,0,Z),wall)
                    side=chamfer.offset(X*.5,Z*.5,math.atan2(Z,X))
                    span=math.hypot(X,Z)
                    side(0,0,-.093,span,top+.121,.192,wall)
                    elevations(side,3,0,span,top,0)
                if k<2:
                    for m in range(5):
                        vent(g,B*(.169 if not k else (m-2)*.128),D*((m-2)*.112 if not k else .084),
                             top,3.126 if not k else 2.606)
            if number in (J2G,J2V):
                roof_field(g,B+.276,D+.276,top+.11,1.756 if number==J2G else 2.133,
                           "#ac6754" if number==J2V else "#a36951",min(B,D)*.41)
            if stage>=4:roof(g,k,B,D,top)
            for j,(u,v,t) in enumerate(((l,r,b),(-b,-a,r),(-r,-l,-a),(a,b,-l))):
                parts=[(u,v,0)]
                for ll,rr,aa,bb,other,_ in cells:
                    start,end,at=((ll,rr,aa),(-bb,-aa,ll),(-rr,-ll,-bb),(aa,bb,-rr))[j]
                    if at!=t:continue
                    nxt=[]
                    for x,z,bottom in parts:
                        if start>=z or end<=x:nxt.append((x,z,bottom))
                        else:
                            if start>x:nxt.append((x,start,bottom))
                            if other<top:nxt.append((max(x,start),min(z,end),other))
                            if end<z:nxt.append((end,z,bottom))
                    parts=nxt
                for x,z,bottom in parts:
                    L=z-x
                    if L<1.6 or top-bottom<2.66:continue
                    if number==V11 and stage>=5 and (k,j) in ((1,0),(2,1)):continue
                    side=f.offset(0,0,j*math.pi/2).offset((x+z)/2,t)
                    facade(side,k,j,L,top,bottom)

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

    def balcony(g,x,y,L,paint,t=1.213,turn=0):
        p=g.offset(x,0)
        pane(p,0,y+.142,L*.694,2.126)
        p(0,y-.123,t*.494,L,.179,t+.076,STONE,"slab")
        light=number==V1 and stage>=6
        if light:
            p(0,y,t,L,.337,.147,"#9ba6bc","parapet")
            for m in range(16):
                p((m-7.5)*L/16,y+.293,t,.038,.721,.046,PALE,"baluster")
        else:p(0,y,t,L,.76,.147,paint,"parapet")
        p(0,y+.975,t,L,.059,.067,PALE,"rail")
        for sign in (-1,1):
            if sign==turn:continue
            p(sign*(L/2-.056),y,t*.5,.129,.791,t,paint,"return")
            p(sign*(L/2-.056),y+.948,t*.5,.053,.081,t+.057,PALE,"rail")
            p(sign*(L/2-.056),y+.716,t,.061,.282,.076,PALE,"post")


    def crown(g,C,top,first,last,count,paint):
        left=C*(first-count/2)
        right=C*(last+1-count/2)
        width=right-left
        p=g.offset((left+right)*.5,0)
        y0=base+(n-3)*pitch
        out=2.237 if first==1 else 2.084
        p(0,y0-.286,out*.49,width,.314,out+.146,paint,"soffit")
        p(0,top-.134,out*.497,width+.191,.286,out+.219,paint,"coping")
        for a in range(first,last+1):
            x=(a-(first+last)/2)*C
            outer=a in (first,last)
            if outer:
                p(x,y0,.5*out-.024,C-.011,top-y0,out+.048,paint,"crown")
            else:
                p(x,y0,.545,C-.027,top-y0,1.128,wall,"recess")
            for floor in range(3):
                y=y0+floor*pitch
                if outer:
                    u=x+(.171 if a==first else -.171)*C
                    p(u,y+.041,out+.018,C*.272,pitch-.077,.121,wall,"inset")
                    pane(p,u,y+.733,C*.231,1.971,out+.073,CREAM)
                else:
                    pane(p,x,y+.139,C-.247,2.369,1.091,PALE)
                    p(x,y+.064,out*.723,C-.022,.152,out*.546,CREAM,"ledge")
                    p(x,y+.132,out-.173,C-.081,.921,.118,wall,"apron")
                    p(x,y+1.013,out-.175,C-.037,.081,.166,CREAM,"coping")
        if last-first>1:p(0,y0,out-.091,.41,top-y0,.247,paint,"fin")

    def elevations(g,k,j,L,top,bottom):
        retail=number in (J2G,J2V,H)
        paint={J2G:COCOA,J2V:"#76735d",H:"#436379",V1:"#687ba0",A14:"#8e4d39",A6:"#b15646",V11:"#ab8567"}[number]
        front={J2G:2,J2V:3,H:1,V1:3,V11:3,A6:2,A14:2}[number]
        count=max(1,round(L/(4.073 if number==V1 else 3.386)))
        C=L/count
        door=j==front and L>5.46 and k!=2
        show=retail and j in ((1,0) if number==H else (2,3))
        if bottom==0:
            g(0,0,.063,L,.247,.168,STONE,"socle")
        if stage>=5 and show:
            eave={H:1.961,J2V:1.646,J2G:1.19}[number]
            g(0,3.056,eave*.481,L,.157,eave+.122,PALE,"marquise")
            g(0,2.973,eave,L+.061,.226,.173,paint,"edging")
            for sign in (-1,1):
                g(sign*(L/2-.304),0,eave-.135,.164,3.119,.174,paint,"column")
        screened=stage==7 and number==V1 and j==3 and k==0
        if screened:
            crown(g,C,top,1,4,count,paint)
            if count>=10:crown(g,C,top,6,7,count,paint)
        for a in range(count):
            boxed=screened and (1<=a<=4 or count>=10 and 6<=a<=7)
            x=C*(a+.5-count/2)
            rhythm=(a+k+j)%5
            if number==V1:rhythm=(a if j==3 else a+1)%5
            if number==V1 and j==3 and k==0:rhythm=(0,1,2,2,1,0,2,2,1,2)[a%10]
            bay=number==V1 and rhythm==1 or number in (A14,A6) and j%2==0 and rhythm==0
            loggia=number==V1 and rhythm==2 or number==V11 and (a+j)%3==0 or (
                    number in (A14,A6) and j%2==0 and rhythm in (1,4))
            turn=0
            if number==V1 and stage>=6 and k==0:
                if j==3 and a==count-1:turn=1
                if j==0 and a==0:turn=-1
                if turn:bay,loggia=False,True
            if C<2.8 or L<6.2:bay=loggia=False
            t=0
            if bay and top>5:
                t=.856 if number==V1 else .691
                y0=max(pitch+base,bottom)
                g(x,y0,t/2-.022,C-.109,top-y0-(pitch*3 if boxed else 0),t+.044,paint,"bay")
            if stage>=5:
                if number in (A14,A6) and j%2==0 and rhythm in (2,3) and L>6.2:
                    g(x,0,-.012,C-.012,top,.048,CREAM if number==A14 else "#c1bbb1","panel")
                    for i in range(n):
                        g(x,base+i*pitch,.035,C-.016,.117,.092,PALE,"course")
                if number==V11 and j==3 and a==count//2:
                    g(x,0,0,C-.124,top,.047,paint,"spine")
                if number==V1 and top>6:
                    g(x,top-.214,.586,C-.003,.258,1.244,paint,"cornice")
                    if not screened and j==3 and k==0 and a in (1,2,3,4,6,7):
                        y0=(n-3)*pitch+base
                        g(x,y0-.167,.792,C-.005,.391,1.636,paint,"header")
                        if a in (1,4,6,7):
                            for sign in (-1,1):
                                g(x+sign*(C/2-.338),y0,.764,.622,top-y0,1.561,paint,"blade")
            for i in range(n):
                y=base+i*pitch
                if boxed and i>=n-3:continue
                if y+.71<bottom or y+2.38>top:continue
                if i==0:
                    if door and a==count//2:
                        entrance(g,x,min(2.712,C-.416),paint)
                        continue
                    if show or number==V1:
                        B=C-.32
                        pane(g,x,.32,B,2.214,0,paint)
                        if stage>=5:
                            g(x,2.093,.138,B,.089,.133,CREAM,"transom")
                            g(x,.158,.095,B+.205,.171,.282,STONE,"sill")
                        g(x,2.646,.214,C-.012,.426,.464,paint,"fascia")
                        continue
                if stage>=5 and number==V1 and bay and i and j==3:
                    # Segmented curved oriel extending from a flat spandrel.
                    for m in range(5):
                        a0,a1=math.pi*(m/5-.5),math.pi*((m+1)/5-.5)
                        u0,u1=[C*.471*math.sin(q) for q in (a0,a1)]
                        z0,z1=[.804+.751*math.cos(q) for q in (a0,a1)]
                        arc=g.offset(x+(u0+u1)/2,(z0+z1)/2,math.atan2(z0-z1,u1-u0))
                        Q=math.hypot(u1-u0,z1-z0)
                        arc(0,y,-.066,Q+.106,min(pitch,top-y),.168,paint,"curve")
                        pane(arc,0,y+.794,Q-.131,1.757,.012,PALE)
                        arc(0,y+.533,.071,Q+.147,.21,.196,STONE,"course")
                    g(x,y,.693,C-.105,.212,1.461,paint,"orielSlab")
                    if i==n-1:g(x,top-.138,.741,C-.053,.233,1.567,paint,"orielRoof")
                elif i>0 and loggia:
                    if turn:
                        g(x,y-.123,.734,C,.178,1.503,STONE,"corner")
                        if i==n-1:g(x,top-.123,.734,C,.178,1.503,STONE,"corner")
                    balcony(g,x,y,C-.106,paint if number==V1 or (i+a)%5==0 else PALE,
                            1.456 if number==V1 else 1.127,turn)
                    if stage>=5:
                        t=1.456 if number==V1 else 1.127
                        if not turn and changes and (a*7+i*3+k+number)%11<changes:
                            E=min(pitch,top-y)-.944
                            pane(g,x,y+.776,C-.296,E,t-.099,PALE)
                            for sign in (-1,1):
                                side=g.offset(x+sign*(C/2-.114),t/2,sign*math.pi/2)
                                pane(side,0,y+.776,t-.132,E,-.058,PALE)
                        elif number==V1:
                            for m in range(7):
                                g(x+C*(m-3)*.131,y+.686,t,.043,.336,.046,PALE,"picket")
                elif bay and i and number==A14:
                    g(x,y,t,C-.107,.129,.117,PALE,"course")
                    for sign in (-1,1):
                        pane(g,x+sign*C*.399,y+.127,C*.136,2.565,t,DARK)
                else:
                    B=min(C*.562,1.336 if bay else 1.877)
                    if number==V1 and rhythm==0 and C>2.8:
                        for sign in (-1,1):
                            pane(g,x+sign*.729,y+.751,.866,1.321,t,COCOA)
                            if stage>=6:crescent(g,x+sign*.729,y+2.072,.866,t)
                    else:
                        pane(g,x,y+.831,B,1.39,t)
                        if i and B>1.18:resident(g,x,y+.831,t,B)

    def facade(g,k,j,L,top,bottom):
        if stage>=3:return elevations(g,k,j,L,top,bottom)
        count=max(1,round(L/3.36))
        for a in range(count):
            x=L*((a+.5)/count-.5)
            for i in range(n):
                y=base+i*pitch
                if y+.71>=bottom and y+2.38<top:
                    pane(g,x,y+.74,min(1.43,L/count*.69))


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
    h=n*P
    if number==V1:
        return [[-.341*w-16,1.83,-d*.095,90,5,51],[-.341*w-21,.643*h,0,90,8,51],
                [-w*.42,h+24,d*.44+18,24,-33,58],[w*.32,h+26,-d*.53-24,-158,-31,64]]
    sign=1 if number==H else -1
    x={A14:-.205*w,A6:-.32*w,V11:-.261*w}.get(number,0)
    z=sign*(.5*d+14)
    v=180 if sign<0 else 0
    shots=[[x,1.7,z,v,4,50],[x,h*.611,z,v,2,45],
           [.22*w,h+18,.436*d+16,-18,-38,57],[-.244*w,h+16,-.479*d-14,153,-34,54]]
    if number in (H,V11,J2V):
        side=1 if number==H else -1
        shots[0]=[side*(w/2+14),1.81,0,-90*side,2,51]
    return shots
