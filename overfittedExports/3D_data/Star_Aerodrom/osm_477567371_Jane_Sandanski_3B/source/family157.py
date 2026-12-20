"""Star Aerodrom 157. Metre-based, with local X/Z plan and Y up."""
import math

M,H,E,R,C,S,W=1174585302,35541790,475562237,477567371,40010240,475562235,475562236
PLANS={M:("osm_1174585302",43.94,16.63,1,33.12),H:("osm_35541790",43.61,11.67,2,33.12),
       E:("osm_475562237",28.18,11.58,1,30.23),R:("osm_477567371",45.74,16.26,1,-85.35),
       C:("osm_40010240",32.49,12.28,2,-85.35),S:("osm_475562235",12.37,13.46,1,29.52),
       W:("osm_475562236",31.27,13.66,1,27.47)}
LABELS={M:"Market 1174585302",H:"Jane Sandanski 77/1-44",E:"East warehouse",R:"Jane Sandanski 3B",
        C:"Jane Sandanski 3A",S:"Central warehouse",W:"West warehouse"}
LIMITS={M:((33,66),(13,24),(1,2)),H:((32,66),(10,18),(1,4)),E:((21,41),(10,18),(1,2)),
        R:((36,65),(13,24),(1,2)),C:((24,48),(10,19),(1,4)),S:((10,20),(11,19),(1,2)),
        W:((24,48),(11,21),(1,2))}
EXTRA_VIEWS={R:[("osm_37977912",2),("osm_37977912",4)],
             C:[("osm_1174585302",6),("osm_35541790",6)],
             S:[("osm_35541790",4),("osm_35541790",7),("osm_1174585302",1)],
             W:[("osm_1176332294",8),("osm_1176332294",2),("osm_1176332294",5)]}
VIEWS={M:[0,1,7],H:[0,2,7],E:[0,1,2],R:[0,2,3],C:[0,1,2],S:[0,1,2],W:[0,1,2]}
CREAM,PALE,BLUE,DARK,GLASS="#ede9df","#d7cabb","#64818a","#434044","#64737d"
SAND,COCOA,STONE,BRICK,GOLD="#d6b89a","#745141","#ada195","#a95449","#d09634"
P=2.927

def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,width0,D,N,_=PLANS[number]
    w=width0 if width is None else width
    d=D if depth is None else depth
    n=N if levels is None else levels
    if not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number]))
            and n==int(n) and changes in range(5) and stage in range(1,7)):
        raise ValueError("outside family 157 limits")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    pitch={M:4.261,H:3.027,E:4.236,R:3.769,C:3.152,S:4.794,W:4.212}[number]
    base={H:.412,C:.387}.get(number,.184)
    wall={M:"#dfc499",H:"#e4d7c9",E:"#bca48a",R:"#d5ddd8",C:"#cebba9",S:"#a48677",W:"#b8bdb2"}[number]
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
        if not (stage>=5 and number==R and hip):tri(A,B,U,paint if hip else wall)
        tri(E,V,C,paint if hip else wall)
        f(0,y+rise-.044,0,L-2*tip+0,.118,.181,paint,"ridge")


    def faces(f,L,D):
        for j,(x,z) in enumerate(((0,D/2),(L/2,0),(0,-D/2),(-L/2,0))):
            yield f.offset(x,z,j*math.pi/2),j,(D if j%2 else L)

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
        if stage>=5 and number==C:return
        for k in range(3):g(x,0,.514+.266*k,L+.31,y*(3-k)/3,.748,STONE,"step")


    def structure(f):
        if number==M:
            hall(f.offset(-.014*w,.077*d),w,.59*d,0)
            hall(f.offset(.115*w,-.4225*d),.264*w,.409*d,1)
        elif number==R:
            hall(f.offset(-.181*w,-.007*d),.731*w,.654*d,0)
            hall(f.offset(.319*w,.007*d),.269*w,d,1)
        elif number==H:hall(f.offset(.002*w,-.01*d),w,.991*d,0)
        elif number==W:
            for k,(q,b) in enumerate(((-.194,.612),(.226,.228),(.42,.16))):
                hall(f.offset(q*w,0),b*w,d,k)
        else:hall(f,w,d,0)

    def spans(k,B,D):
        for j,L in enumerate((B,D,B,D)):
            if number==H and j==0:
                yield j,-B/2,-.08*B
                yield j,.184*B,B/2
            elif number==M and j==2:
                if not k:
                    yield j,-B/2,-.261*B
                    yield j,.003*B,B/2
            elif number==M and k and j==0:continue
            elif number==C and j==3:continue
            elif number==R and j in ((1,3) if k else (1,)):continue
            elif number in (W,E,S) and j%2 and not (
                    number==W and j==3 and k==0 or number==E and j==1):continue
            else:yield j,-L/2,L/2

    def market_roof(f,B,D,rise,tone):
        # The projecting ridge meets the main ridge along two explicit valleys.
        X=B*.129
        lo,hi=X-.132*B,X+.132*B
        p=f.point
        y=h+.096
        z=-D/2
        e=z-.409*d
        A,L,U,G,J,V,R0,F0=[p(x,y,t) for x,t in (
            (-B/2,z),(lo,z),(lo,e),(hi,e),(hi,z),(B/2,z),(B/2,-z),(-B/2,-z))]
        P,Q,T,K=[p(x,y+rise,t) for x,t in ((-B/2,0),(X,0),(B/2,0),(X,e))]
        quad(A,P,Q,L,tone)
        quad(L,Q,K,U,"#833e3d")
        quad(G,K,Q,J,tone)
        quad(J,Q,T,V,"#874443")
        quad(F0,R0,T,P,tone)
        tri(A,F0,P,wall)
        tri(V,T,R0,wall)
        tri(U,K,G,wall)
        f(0,y+rise-.041,0,B,.114,.181,tone,"ridge")
        f(X,y+rise-.041,e/2,.172,.118,-e,tone,"ridge")
        for a,b in ((lo,X),(hi,X)):
            quad(p(a-.109,y+.02,z),p(b-.109,y+rise+.02,0),
                 p(b+.109,y+rise+.02,0),p(a+.109,y+.02,z),"#674644")

    def strip(f,x1,x2,z1,z2,D,rise,paint,lift=.04):
        # Closed raised panel following one pitch.
        p=f.point
        def points(extra):
            return [p(x,h+.096+rise*(1-2*abs(z)/D)+extra,z)
                    for x,z in ((x1,z1),(x1,z2),(x2,z2),(x2,z1))]
        low,up=points(-.04),points(lift)
        quad(*up,paint)
        quad(*reversed(low),paint)
        for i in range(4):quad(up[i-1],low[i-1],low[i],up[i],paint)

    def tiles(f,k,B,D,rise,tone):
        if number==M:
            if k:return
            for sign in (-1,1):
                for i in range(4):
                    x=-B*.361+i*.062*B
                    f(x,h+.044,sign*.15*D,.399,1.773,.394,COCOA,"flue")
                    f(x,h+1.768,sign*.15*D,.525,.151,.519,DARK,"vent")
            return
        if number==S:
            f=f.offset(0,0,math.pi/2)
            B,D=D,B
        if number in (E,W,S,R):
            if number==R and k:return
            if number==S:
                strip(f,-B/2,B/2,-D*.498,-.034,D,rise,"#725158")
            count=round(B/(.826 if number==W and not k else 1.229))
            for i in range(1,count):
                x=B*(i/count-.5)
                for z in (-D/2,D/2):
                    strip(f,x-.026,x+.026,min(0,z),max(0,z),D,rise,STONE if number==W and k==2 else tone,.077)
            if number==R:
                for i,z in enumerate((-.074*D,.071*D)):
                    x=B*(-.376+i*.077)
                    f(x,h,z,.424,2.127,.436,DARK,"flue")
                    f(x,h+2.10,z,.563,.095,.571,PALE,"cap")
        if number==H:
            count=round(B*.299/1.316)
            for i in range(count):
                x=-.328*B+B*.299*i/count
                strip(f,x,x+B*.299/count-.081,.127*D,.331*D,D,rise,"#5c5453",.113)
            cap=f.offset(.006*B,-.331*D,math.pi/2)
            cap(0,h-.065,0,D*.394,.341,2.304,tone,"projection")
            roof_field(cap,D*.394,2.304,h+.262,1.218,tone,.781)
        if number==C:
            for a,b in ((-.496,.23),(.25,.492)):
                count=round(B*(b-a)/1.366)
                for i in range(count):
                    x=B*(a+i*(b-a)/count)
                    for j in range(4):
                        if j==1 and a>0:continue
                        z=D*(-.48+j*.24)
                        strip(f,x,x+B*(b-a)/count-.046,z,z+D*.226,D,rise,
                              "#37404e" if j<2 else "#575762",.105)
            for i in range(3):
                x=B*(.287+i*.071)
                f(x,h+.01,-.121*D,.779,1.402,.788,DARK,"curb")
                f(x,h+1.377,-.121*D,.973,.128,.987,PALE,"cap")

    def junction(f,B,D,tone):
        # Ridge spur from the left hall to the transverse hip. The common
        # ridge is high enough to meet the cap without a vertical gable.
        p=f.point
        x=-B/2
        y=h+.096
        t=-d*.014
        u=min(4.7,B*.399)
        Q=p(x,y+1.733,t)
        K=p(x+u,y+2.116,0)
        A=p(x,y,t-.327*d)
        G=p(x,y,t+.327*d)
        F=p(x,y,-D/2)
        J=p(x,y,D/2)
        tri(A,Q,K,tone)
        tri(G,K,Q,tone)
        tri(A,K,F,tone)
        tri(G,J,K,tone)
        f(x,y+1.706,t,.154,.183,.199,tone,"ridge")

    def fitout(g,k,j,L,paint):
        g(0,h-.136,.062,L,.171,.188,DARK,"gutter")
        if L>4.5:
            x=L/2-.133
            g(x,.114,.082,.112,h-.129,.126,STONE,"leader")
            for y in (.406,h-.49):
                g(x,y,.084,.162,.083,.194,DARK,"strap")
        if number in (W,E,S):
            if number==W and j==3 or number==S and j in (0,2):
                count=8 if number==S else 11
                for a in range(count):
                    g(0,h+.387+a*.083,.051,1.128,.047,.145,DARK,"louvre")
            if j==0:
                for u in (-L*.462,L*.462):
                    g(u,.031,.18,.186,.851,.431,STONE,"guard")
                    g(u,.716,.193,.193,.112,.449,PALE,"reflector")
            return
        if number in (M,R):
            if number==M and j==0 or number==R and j==2:
                bays=max(2,round(L/(7.144 if number==M else 6.622)))
                depth=1.521 if number==M else 1.174
                for a in range(bays):
                    x=(a+.5-bays/2)*L/bays
                    g(x,3.151,depth*.495,L/bays-.024,.152,depth+.029,PALE,"marquise")
                    g(x,3.084,depth,L/bays-.014,.247,.131,paint,"fascia")
                    g(x-L/bays*.478,2.964,depth*.491,.091,.198,depth+.012,COCOA,"rib")
            return
        if j==2:
            bays=max(2,round(L/(3.969 if number==H else 3.461)))
            x=(bays//2+.5-bays/2)*L/bays
            canopy=L/bays+.622
            g(x,2.737,.983,canopy,.171,2.093,STONE,"porch")
            g(x,2.641,1.985,canopy,.241,.156,paint,"edging")
            for sign in (-1,1):
                g(x+sign*(canopy*.5-.161),0,1.798,.222,2.789,.241,PALE,"post")
            if number==C:
                # Sloping approach to the raised door sill replaces steps.
                q=g.offset(x,0).point
                B=canopy/2-.34
                y=base*.448
                a,b,c,e=q(-B,y,.119),q(-B,.014,3.686),q(B,.014,3.686),q(B,y,.119)
                quad(a,b,c,e,STONE)
                for sign in (-1,1):
                    u=B*sign
                    A,F,G,J=q(u,0,.119),q(u,0,3.686),q(u,.014,3.686),q(u,y,.119)
                    if sign>0:quad(A,J,G,F,STONE)
                    else:quad(A,F,G,J,STONE)
            else:
                g(x,2.703,.838,canopy*.418,.116,1.107,CREAM,"soffit")

    def hall(f,B,D,k):
        f(0,0,0,B,h,D,wall)
        f(0,0,0,B+.033,.265,D+.034,STONE,"plinth")
        tone={M:"#ab5448",H:"#d5c7ac",E:"#b47b60",W:("#527f6a","#9f6b56","#95877d")[k],
              S:"#a85e49",C:"#52565e",R:"#656977" if k else "#557a85"}[number]
        rise={M:1.757,H:1.923,E:1.328,W:1.557,S:2.182,C:1.408,R:2.116 if k else 1.733}[number]
        f(0,h-.065,0,B,.173,D,tone,"fascia")
        if stage>=4 and number==M:
            if not k:market_roof(f,B,D,rise,tone)
        elif number==S or number==M and k:
            roof_field(f.offset(0,0,math.pi/2),D,B,h+.096,rise,tone,0)
        else:
            roof_field(f,B,D,h+.096,rise,tone,{H:3.882,R:4.7 if k else 0}.get(number,0))
        if stage>=4:tiles(f,k,B,D,rise,tone)
        if stage>=5:
            if number==R and k:
                junction(f,B,D,tone)
                for sign in (-1,1):
                    g=f.offset(-B/2,sign*D*.412,-math.pi/2)
                    pane(g,0,1.453,.973,1.081)
            if number==E:
                strip(f,-B/2,B/2,-D/2,-.048,D,rise,"#93695e",.023)
            if number==H:
                for i in range(round(B*.299/1.316)+1):
                    x=-.328*B+B*.299*i/round(B*.299/1.316)
                    strip(f,x-.04,x+.04,.121*D,.337*D,D,rise,PALE,.156)
            if number==S:
                f(-.374*B,h,-.411*D,.346,1.029,.326,DARK,"stack")
                f(-.374*B,h+.982,-.411*D,.457,.089,.455,PALE,"cap")
            if number==W and k:
                for sign in (-1,1):
                    strip(f,-B/2,-B/2+.189,min(0,D*.5*sign),max(0,D*.5*sign),D,rise,PALE,.122)
            if number==C:
                for q in (-.24,0,.24):
                    strip(f,-B/2,B/2,q*D-.051,q*D+.051,D,rise,PALE,.123)

        for j,a,b in spans(k,B,D):
            g=f.offset(0,0,j*math.pi/2).offset((a+b)/2,(B if j%2 else D)/2)
            elevation(g,k,j,b-a,tone)
            if stage>=5:fitout(g,k,j,b-a,tone)

    def shutter(g,x,B,y=0):
        g(x,y,.067,B,3.396,.178,DARK,"portal")
        g(x,y+.039,.154,B-.273,3.156,.116,"#898884","shutter")
        for a in range(13):
            g(x,y+.162+a*.244,.212,B-.293,.043,.039,"#686765","slat")
        g(x,y+3.156,.179,B+.082,.303,.343,STONE,"hood")

    def service(g,k,j,L,paint):
        bays=max(1,round(L/{W:5.676,S:5.99,E:4.782}[number]))
        C0=L/bays
        for a in range(bays):
            x=(a+.5-bays/2)*C0
            door=j==0 and (number==E and a%3!=0 or number==S and a==0 or (
                number==W and (k==1 or k==0 and a%2==0)))
            if door:
                shutter(g,x,min(C0-.581,3.976))
                if stage>=5:
                    span=min(C0-.581,3.976)
                    for sign in (-1,1):
                        g(x+sign*(span/2-.102),.084,.18,.137,3.14,.159,STONE,"track")
                    if number!=S:
                        for a1 in (-1,0,1):
                            g(x+a1*.261*span,1.934,.227,span*.216,.328,.074,GLASS,"pane","clear")
            elif j==0 and a==bays-1:
                g(x,0,.048,1.462,2.463,.16,DARK,"frame")
                g(x,.036,.13,1.276,2.341,.097,paint,"door")
                g(x+.44,.889,.182,.148,.073,.121,STONE,"pull")
            for i in range(n):
                y=base+i*pitch
                g(x,y+pitch-.221,.024,C0-.016,.213,.138,paint,"lintel")
                if i or not door:
                    pane(g,x,y+pitch-1.339,min(2.667,C0-.644),.782,0,DARK)
            g(x-C0/2+.102,0,.041,.199,h,.199,STONE,"pier")

    def commerce(g,k,j,L,paint):
        count=max(1,round(L/(3.428 if number==R else 3.125)))
        span=L/count
        public=number==M and not k and j in (0,1) or number==R and j in (2,3)
        portal=(number==M and j==0 or number==R and j==2)
        for a in range(count):
            u=(a+.5-count/2)*span
            if portal and a==(count//2 if number==M or k else count//3):
                entrance(g,u,span-.49,paint)
            elif public:
                pane(g,u,.363,span-.239,2.351,0,DARK)
                g(u,2.132,.109,span-.134,.092,.147,PALE,"transom")
            elif stage>=5 and j==0 and k and number==R and a==1:
                g(u,0,.063,1.437,2.554,.162,DARK,"frame")
                g(u,.044,.168,1.241,2.388,.116,STONE,"door")
            else:pane(g,u,1.744,span*.639,.781,0,STONE)
            for i in range(1,n):pane(g,u,i*pitch+1.052,span*.67,1.553)
        if public:
            g(0,2.885,.159,L,.591,.399,paint,"fascia")
            g(0,2.832,.176,L,.078,.426,CREAM,"edging")

    def accommodation(g,k,j,L,paint):
        count=max(2,round(L/(3.969 if number==H else 3.461)))
        span=L/count
        for a in range(count):
            x=(a+.5-count/2)*span
            for i in range(n):
                y=base+i*pitch
                if j==2 and a==count//2 and not i:
                    entrance(g,x,span-.49,COCOA if number==H else BLUE)
                elif number==H:
                    pane(g,x,y+.743,span*.531,1.629,0,COCOA)
                    g(x,y+.674,.102,span*.62,.099,.272,PALE,"sill")
                else:
                    for side in (-1,1):
                        pane(g,x+side*span*.204,y+.931,span*.307,1.419)
                if stage>=5 and (j!=2 or a!=count//2 or i):
                    key=(number+i*17+j*11+a*7)%29
                    if key<changes*4:
                        depth=.294+key%4*.223
                        g(x,y+2.407-depth,.158,span*.75 if number==C else span*.59,
                          depth,.106,PALE,"blind")
                    if number==C:g(x,y+.841,.092,span*.793,.096,.264,STONE,"sill")
            if number==C and a%3==0:
                g(x-span*.462,0,.076,.26,h,.222,PALE,"pier")

    def elevation(g,k,j,L,paint):
        if stage>=3:
            if number in (W,E,S):return service(g,k,j,L,paint)
            if number in (M,R):return commerce(g,k,j,L,paint)
            return accommodation(g,k,j,L,paint)
        count=max(1,round(L/3.35))
        for a in range(count):
            u=(a+.5-count/2)*L/count
            for i in range(n):
                pane(g,u,base+.871+i*pitch,min(1.52,L/count*.658))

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
    rear=number in (H,R,C)
    r=180 if rear else 0
    z=(d/2+12)*(-1 if rear else 1)
    x=.25*w if number==R else (-.184*w if number==W else 0)
    h=n*(4.28 if number in (S,E,W,M) else 3.271)
    return [[x,1.64,z,r,3,44],[-w*.272,h*.627,z,r,3,49],
            [.222*w,h+13,.436*d+11,-18,-38,57],[-.244*w,h+12,-.479*d-12,153,-34,54]]
