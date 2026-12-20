"""Star Aerodrom 133. Metres in a clockwise local plan, +Y up, +Z south."""
import math

A,S,V15,V9,V7,L,H1,H8,H10=284742287,284742324,35541940,35541958,35541964,475231120,284742289,958633145,958633147
PLANS={A:("osm_284742287",21.14,17.94,6,36.18),S:("osm_284742324",28.17,13.68,6,30.85),
       V15:("osm_35541940",17.84,20.59,9,39.55),V9:("osm_35541958",18.31,20.34,9,41.32),
       V7:("osm_35541964",18.36,20.57,11,40.72),L:("osm_475231120",16.63,15.89,1,31.37),
       H1:("osm_284742289",13.59,10.48,2,32.54),H8:("osm_958633145",11.97,10.03,3,32.74),
       H10:("osm_958633147",13.43,13.45,3,32.82)}
LABELS={A:"Corner apartments 284742287",S:"Simeon Kavrakirov 16",V15:"Vladimir Komarov 15",V9:"Vladimir Komarov 9",
        V7:"Vladimir Komarov 7",L:"Gabled hall 475231120",H1:"Petar Acev 1",H8:"Petar Acev 8",H10:"Petar Acev 10"}
LIMITS={A:((18,34),(15,29),(4,10)),S:((20,47),(11,24),(5,10)),
        **{v:((15,29),(17,32),(5,16)) for v in (V15,V9,V7)},L:((13,25),(12,26),(1,1)),
        **{v:((10,20),(9,18),(2,4)) for v in (H1,H8,H10)}}
VIEWS={284742287:[3,6,5],284742324:[8,5,1],35541940:[5,3,8],35541958:[5,0,8],35541964:[5,8,9],475231120:[1,3,2],284742289:[6,2,4],958633145:[1,3,6],958633147:[2,3,6]}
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
        raise ValueError("outside family 133 limits")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    pitch=3.171 if number==L else P
    base={A:.589,S:1.101,V15:1.36,V9:1.329,V7:.683,L:.132,H1:.438,H8:.571,H10:.412}[number]
    wall={A:"#929799",S:"#cdc3a6",V15:"#bcae9c",V9:"#d0c3ad",V7:"#b06a51",L:PALE,H1:"#d5b987",H8:"#ded1bf",H10:"#e8d8c8"}[number]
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


    def entrance(f,u,span,paint):
        y=.116
        b=min(3.92,span-.082)
        f(u,0,.131,b,2.89,.291,DARK,"portal")
        f(u,y,.278,b-.266,2.489,.083,GLASS,"pane","clear")
        f(u,y,.328,.078,2.491,.115,CREAM,"mullion")
        f(u,2.694,.711,b+.116,.203,1.553,paint,"canopy")
        f(u,0,.616,b+.144,y,1.296,STONE,"step")
        if stage>=5:
            f(u,2.191,.323,b-.141,.092,.11,paint,"transom")
            f(u,2.651,.948,b*.473,.051,.172,CREAM,"light")
        for s in (-1,1):
            f(u+s*(b/2-.097),0,.315,.161,2.794,.62,paint,"jamb")
            f(u+s*.161,.993,.377,.048,.522,.129,CREAM,"pull")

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



    def opening(g,x,y,span=1.48,b=1.402,t=0):
        pane(g,x,y,span,b,t)
        if stage>=5:
            g(x,y-.092,t+.119,span+.219,.091,.267,CREAM,"sill")
            if number!=L:resident(g,x,y,t,span)


    def deck(g,x,y,span,reach,guard):
        g(x,y-.162,reach*.475,span,.188,reach*1.055,guard,"slab")
        g(x,y+.012,reach-.069,span,.937,.146,guard,"parapet")
        for side in (-1,1):
            g(x+side*(span*.5-.056),y+.011,reach*.492,.117,.928,reach,guard,"return")
        pane(g,x,y+.086,span*.674,2.218)
        if stage>=6 and number in (V7,V15,V9):
            g(x,y+.159,reach+.007,span-.056,.056,.057,PALE,"joint")
            g(x,y+.661,reach+.007,span-.056,.049,.058,PALE,"joint")
        if stage>=5:
            g(x,y+.924,reach-.048,span,.081,.167,COCOA if number in (H1,S) else DARK,"rail")
            key=(round((x+y)*23)+number+round(3*x*y))%29
            if number in (V7,V15,V9,S):
                if key<changes*(7 if number==V7 else 5):
                    pane(g,x,y+.948,span-.177,1.688,reach-.191,PALE if key%2 else CREAM)
                    for side in (-1,1):
                        m=g.offset(side*(span*.5-.064)+x,reach*.443,side*math.pi/2)
                        pane(m,0,y+.945,.816*reach,1.692,-.063)
                elif key%6<changes:
                    g(x,y+.251,reach+.033,span-.094,.462,.071,PALE if key%3 else STONE,"panel")
            elif number==H1:
                for side in (-1,1):
                    g(x+side*span*.472,y+2.493,.779,.067,.109,1.737,COCOA,"bracket")
                    g(x+side*span*.481,y+.948,1.027,.049,1.644,.049,PALE,"stay")

    def bow(g,x,y,span):
        # Elliptical open guard, with no full-height support in front.
        c=g.offset(x,0)
        def curve(a):return span*.494*math.sin(a),1.394*math.cos(a)
        for k in range(12):
            u,v=curve(math.pi*(k/12-.5))
            U,V=curve(math.pi*((k+1)/12-.5))
            m=c.offset((u+U)/2,(v+V)/2,math.atan2(v-V,U-u))
            b=math.hypot(u-U,v-V)
            m(0,y-.211,0,b+.021,.246,.151,PALE,"edge")
            m(0,y+.942,0,b+.015,.063,.071,DARK,"rail")
            m(0,y+.017,0,.044,.951,.047,DARK,"post")
            if stage>=5:
                for s in (-1,1):m(s*b*.369,y+.021,0,.029,.957,.041,DARK,"picket")
                m(0,y+.143,0,b+.021,.052,.079,DARK,"rail")
                key=(round(x*19)+round(y*47)+number)%17
                if changes and key<changes*2:m(0,y+.203,.035,b+.043,.648,.051,"#487161","screen")
            p=c.point
            tri(p(0,y+.021,0),p(u,y+.021,v),p(U,y+.021,V),PALE)
            tri(p(0,y-.192,0),p(U,y-.192,V),p(u,y-.192,v),CREAM)
        pane(c,0,y+.128,span*.614,2.212)

    def apartments(f):
        # The corner and No.16 share an upper overhang, but on different levels.
        top=base+pitch*(1 if number==A else 3)
        B=w*(.719 if number==A else .899)
        D=d*(.779 if number==A else .697)
        U=B*(1.031 if number==A else 1.073)
        T=D*(1.041 if number==A else 1.259)
        f(0,0,0,B,top,D,PALE if number==A else wall,"base")
        f(0,top,0,U,h-top,T,wall if number==A else "#e6ceaf","wing")
        f(0,h,0,U,.12,T,COCOA,"eaves")
        if stage>=5 and number==A:
            # Glazed stair bay at the rear junction with the taller block.
            g=f.offset(-.389*U,-T/2,math.pi)
            g(0,0,.742,2.349,h+1.08,1.678,DARK,"tower")
            for m,j,L in faces(g.offset(0,.742),2.349,1.678):
                if j==2:continue
                for i in range(n):
                    pane(m,0,base+i*pitch+.031,L-.181,pitch-.181,0,DARK)
            g(0,h+1.022,.782,2.561,.197,1.816,COCOA,"cap")
        if stage>=5 and number==S:
            for v in (-1,1):
                g=f.offset(0,D*.5*v,math.pi if v<0 else 0)
                reach=(T-D)*.5
                for side in (-1,1):
                    for k in range(4):
                        x=side*B*(.084+k*.131)
                        g(x,top-.354,reach*.464,.249,.41,reach*1.114,PALE,"bracket")
                        g(x,.122,.019,.707,.404,.104,DARK,"vent")
                    g(side*B*.061,0,.121,.133,top,.261,COCOA,"pipe")
        for i in range(n):
            upper=base+pitch*i>=top
            for g,j,L in faces(f,U if upper else B,T if upper else D):
                if number==A and j==3:continue
                y=base+i*pitch
                if stage>=3 and number==A:
                    if stage>=5:
                        g(0,y-.137,.132,L,.233,.329,PALE,"belt")
                    count=2*max(2,round(L/5.339))+1
                    if stage>=5 and j==0:count=max(7,count)
                    step=L/count
                    for k in range(count):
                        x=(k+.5-count/2)*step
                        if stage>=5 and j==2 and k==count-1:continue
                        if not upper and j==0 and k==1:
                            entrance(g,x,step,PALE)
                        elif upper and (j!=1 and k%2==0 or j==1 and k in (1,count-2)):
                            bow(g,x,y,step-.057)
                        else:
                            g(x,y,.089,step-.032,pitch,.234,wall if upper else PALE,"infill")
                            opening(g,x,y+.771,step*.568,1.421,.201)
                            if stage>=5 and upper:
                                for sign in (-1,1):g(x+sign*.448*step,y,.185,.092,pitch,.132,PALE,"trim")
                    continue
                if number==S and j==2:
                    if stage>=6:
                        offset=0 if upper else (T-D)/2
                        g(0,0 if not i else y,offset/2+.065,U*.106,pitch+base if not i else pitch,offset+.244,COCOA,"shaft")
                        for sign in (-1,1):
                            g(sign*.051*U,0 if not i else y,offset+.201,.139,pitch+base if not i else pitch,.168,"#8a4734","trim")
                        if i==0:entrance(g.offset(0,offset+.179),0,U*.098,COCOA)
                        else:
                            pane(g,0,y+.024,U*.091,2.739,offset+.181,DARK)
                            g(0,y+.956,offset+.314,U*.092,.081,.072,COCOA,"transom")
                    elif stage>=3:
                        t=.015 if upper else .029
                        g(0,0 if not i else y,t,L*.101,pitch+base if not i else pitch,.301,COCOA,"shaft")
                        if i==0:entrance(g.offset(0,.176),0,L*.102,COCOA)
                        else:pane(g,0,y+.038,L*.092,2.706,t+.145,DARK)
                    else:
                        if i==0:g(0,0,.187,L*.101,h,.403,COCOA,"shaft")
                        pane(g,0,y+.142,L*.093,2.597,.371,DARK)
                count=max(2,round(L/7.393))
                for sign in (-1,1):
                    for k in range(count):
                        x=L*sign*(.063+.429*(k+.5)/count)
                        if stage>=3 and upper and number==S and j%2==0 and k==count//2:
                            deck(g,x,y,min(.399*L/count,3.713),1.035,"#e8cdb2")
                        else:opening(g,x,y+.818,min(1.692,.319*L/count),1.296)

    def tower(f):
        brick=number==V7
        B=w*(.841 if not brick else .923)
        D=d*(.871 if not brick else .931)
        f(0,0,0,B*.942,base,D*.946,DARK,"base")
        f(0,base,0,B,h-base,D,CREAM if not brick else STONE)
        f(0,h,0,B,.17,D,STONE,"eaves")
        for g,j,L in faces(f,B,D):
            if not j%2 and not brick:
                if stage>=6 and j==0:
                    g(0,base,.636,.112*L,h-base,1.343,CREAM,"cheek")
                    g(0,h,1.034,.112*L,.244,.837,PALE,"cap")
                elif stage>=5 and j==0:
                    g(0,base,.438,.164,h-base,.944,PALE,"spine")
                    for s in (-1,1):
                        g(s*.202*L,base,.491,.192,h-base,1.041,PALE,"rib")
                for s in (-1,1):
                    g(s*.344*L,base,.379,L*.307,h-base,.794,CREAM,"cheek")
                    for i in range(n):
                        if stage>=6 and j==0:deck(g,s*.127*L,base+i*pitch,.139*L,1.217,CREAM)
                        elif stage>=3 and j==0:deck(g,s*.094*L,base+i*pitch,.186*L,1.217,CREAM)
                        else:opening(g,s*.094*L,base+i*pitch+.172,.154*L,2.084)
                continue
            run=L*.259 if brick else L*.363
            span=L*.133 if brick else L*.089
            if stage>=3:
                g(0,0,.071,L,base,.237,CREAM if not brick else STONE,"plinth")
                for sign in (-1,1):g(sign*span,base,.371,.244,h-base,.871,STONE,"rib")
                if j==3:
                    entrance(g.offset(0,.174),0,1.927*span,PALE)
                    if stage>=6:
                        for k in (-1,1):
                            g(k*.48*span,.116,.513,.068,2.521,.115,CREAM,"mullion")
                        g(0,2.936,.844,span*2.08,.097,1.745,STONE,"fascia")
                        g(0,1.134,.535,span*1.824,.092,.146,CREAM,"transom")
                if stage>=6 and brick:
                    start=base+pitch if j==3 else base
                    g(0,start,.624,.247,h-start+.251,1.336,STONE,"spine")
                    for v in (-1,1):
                        g(v*span*.965,base,.657,.206,h-base+.718,1.407,PALE,"fin")
            for s in (-1,1):
                u=s*(span+run/2)
                g(u,base,.348,run,h-base,.772,wall,"wing")
                g(u+s*run*.508,base,.385,.318,h-base,.878,STONE,"fin")
                if stage>=5:
                    if brick:
                        g(u+s*run*.556,base,.724,.512,h-base+.617,.413,STONE,"fin")
                        g(s*span,base,.886,.225,h-base+1.196,.663,STONE,"rib")
                        if s<0:g(0,h+.016,.537,span*2,1.112,1.093,STONE,"pediment")
                    else:
                        groups=max(2,round(run/3.403))
                        for k in range(groups-1):
                            v=u+run*((k+1)/groups-.5)
                            g(v,base,.749,.203,h-base,.244,STONE,"rib")
                        for k in range(12):g(u+(k-5.5)*run*.037,.222,.304,.044,.828,.061,PALE,"bar")
                for i in range(n):
                    y=base+i*pitch
                    if stage>=3:
                        g(u,y,.754,run,.148,.154,PALE,"belt")
                        if not brick and i==0:pane(g,u,.251,run*.441,.748,.153,DARK)
                    if brick:
                        x=u+s*run*(.363 if i>=n-4 else -.363)
                        opening(g,x,y+.651,.933,1.768,.731)
                    else:
                        count=max(2,round(run/3.403))
                        for k in range(count):
                            opening(g,u+run*((k+.5)/count-.5),y+.834,.732*run/count,1.342,.731)
                    if stage>=5 and not brick:
                        g(u,y+.317,.746,run,.197,.229,wall,"belt")
                        if changes:
                            for k in range(count):
                                x=u+run*((k+.5)/count-.5)
                                key=round(x*17+y*23+x*y)%17
                                if key<3*changes:
                                    drop=.418+.143*(key%7)
                                    g(x,y+2.177-drop,.901,.741*run/count,drop,.108,CREAM,"blind")
                    if s==-1 or brick:
                        if stage>=3:
                            if j==3 and i==0:continue
                            if brick:deck(g,s*.064*L,y,.119*L,1.231,STONE)
                            elif j==3:deck(g,0,y,span*1.838,.854,"#acaeb4")
                            else:opening(g,0,y+.474,1.207,1.834)
                        else:opening(g,s*.064*L if brick else 0,y+.498,1.347,1.713)

    def small(f,hall_id=L):
        hall=stage>=4 and number==hall_id
        B=w*(.791 if number==H1 else .911)
        D=d*(.878 if number==H1 else .891)
        f(0,0,0,B,h,D,wall)
        f(0,h,0,B,.117,D,COCOA,"eaves")
        if stage>=5:
            f(0,0,0,B+.039,.393,D+.048,STONE,"base")
            for g,j,L in faces(f,B,D):
                if stage>=6 and number==H10 and j==2:
                    g(0,h-.068,.024,L,.061,.071,PALE,"belt")
                else:g(0,h-.136,.111,L,.149,.297,COCOA,"cornice")
                g(-.472*L,0,.059,.119,h,.169,COCOA,"pipe")
            if hall:
                g=f.offset(0,-D/2,math.pi)
                g(-.189*B,2.416,.718,.494*B,.14,1.481,"#865648","canopy")
                g(-.189*B,0,1.289,.457*B,2.452,.138,STONE,"gate")
                for k in range(24):g(-.189*B+(k-11.5)*B*.018,0,1.384,.057,2.381,.077,PALE,"bar")
                g(.231*B,1.746,.14,.739,.579,.387,PALE,"condenser")
                g(.219*B,1.799,.337,.42,.457,.057,DARK,"grille")
            if number==H8:
                for j in range(6):
                    f(-.507*B,h+.08+.156*j,.316*D,.114,.091,D*.392,DARK,"louvre")
            if number==H10:
                m=f.offset(0,-D/2,math.pi)
                for k in range(6):m(-.243*B+.072*B*k,.038,.034,.069*B,.718,.093,"#bb9875","stone")
                m(.387*B,.024,.066*D,.112,base+pitch,.154,COCOA,"pipe")
                for sign in (-1,0,1):
                    if stage>=6:
                        z=d*.921/2+.232-D/2
                        m(sign*.066*B,h-.236,.483*z,.052*B,.947,z+.055,wall,"reveal")
                        m(sign*.066*B,h-.202,z,.042*B,.883,.095,DARK,"vent")
                    else:m(sign*.065*B,h-.904,.041,.04*B,.696,.119,DARK,"vent")
        if number==H8:
            f(-.406*B,0,.316*D,B*.194,h+1.273,D*.42,wall,"tower")
        if number==H10:
            f(-.198*B,0,-.483*D,B*.379,base+pitch,D*.169,wall,"porch")
        for g,j,L in faces(f,B,D):
            if hall and j in (2,3):continue
            for i in range(n):
                y=base+i*pitch
                if number==H10 and j==2:
                    if i==1:
                        opening(g,.051*L,y+1.07,1.016,.873)
                        opening(g,.286*L,y+.921,1.198,1.261)
                    continue
                if stage>=3 and number==H1 and j==0 and i>0:
                    for side in (-1,1):
                        x=L*(.211 if side==1 else -.241)
                        span=L*(.341 if side==1 else .27)
                        deck(g,x,y,span,1.134,wall)
                        g(x,y+2.557,.779,span+.415,.129,1.717,DARK,"awning")
                    continue
                count=max(2,round(L/(3.314 if hall else 3.966)))
                for k in range(count):
                    x=L*((k+.5)/count-.5)
                    if number==H8 and (j==3 and x>.081*D or j==0 and x<-.282*B):continue
                    if number==H1 and j in (1,3) and i>0:continue
                    if stage>=3:
                        if i==0 and k==((count-1)//2 if number==H8 else count//2) and j==(1 if hall else 3 if number in (H8,H10) else 0):
                            entrance(g,x,min(1.831,L/count-.139) if stage>=5 and not hall else L/count-.139,COCOA)
                            continue
                        if hall and j==1:
                            pane(g,x,.283,.918*L/count,2.341)
                            continue
                    opening(g,x,y+.816,1.226,1.394)

    def cap(f,x,z,y,B,D,rise,paint):
        f(x,y,z,B,rise,D,STONE,"room")
        f(x,y+rise-.041,z,B+.178,.135,D+.191,paint,"cap")
        for side in (-1,1):
            f(x+side*B*.491,y+rise+.073,z,.139,.176,D+.12,PALE,"curb")
            f(x,y+rise+.073,z+side*D*.489,B+.039,.176,.132,PALE,"curb")

    def pitched(f,B,D,y,rise,paint,hip):
        f(0,y-.039,0,B,.157,D,COCOA,"soffit")
        roof_field(f,B,D,y+.104,rise,paint,hip)

    def roof(f):
        y=h+.104
        if number==A:
            pitched(f,.749*w+.786,.811*d+2.848,y,2.447,"#814b43",0)
            cap(f,-.276*w,-.227*d,y,.121*w,.163*d,1.946,COCOA)
        elif number==S:
            pitched(f,.969*w+.619,.891*d+1.062,y,2.371,"#98463d",.923)
            if stage>=5:
                B=.891*d+1.062
                p=lambda x,z:f.point(x*w,y+2.494-4.742*z,z*B)
                quad(p(-.34,0),p(-.34,.392),p(.119,.392),p(.119,0),"#b9aaa1")
                for v in (-1,1):
                    m=f.offset(0,v*.348*d,math.pi if v<0 else 0)
                    m(0,y,.041,1.997,1.799,.224,wall,"dormer")
                    m(0,y+1.746,.077,2.361,.163,.801,COCOA,"cap")
                    pane(m,0,y+.674,1.284,.891,.149,DARK)
            for s in (-1,1):
                for v in (-1,1):
                    g=f.offset(s*.29*w,v*.314*d,math.pi/2)
                    pitched(g,d*.345,w*.109,y+.076,1.793,"#863c39",0)
        elif number in (V15,V9):
            cap(f,0,0,y,.845*w,.875*d,.155,"#c0b9ae")
            length=.364 if number==V15 else .625
            cap(f,w*(-.188 if number==V15 else -.051),-.045*d,y+.208,length*w,.161*d,1.611,STONE)
            for s in (-1,1):
                cap(f,0,s*.457*d,y,w*.817,.066*d,.239,CREAM)
                for k in (-1,1):
                    cap(f,s*.211*w,k*.217*d,y+.213,.042*w,.044*d,.765,PALE)
        elif number==V7:
            cap(f,-.231*w,0,y,.472*w,.939*d,.201,STONE)
            cap(f,-.235*w,0,y+.254,w*.152,d*.549,1.763,STONE)
            pitched(f.offset(.221*w,0,math.pi/2),d*.971,.541*w,y,.944,"#a65449",.141*d)
            for s in (-1,1):
                cap(f,-.349*w,s*.228*d,y+.227,w*.159,d*.229,.881,PALE)
                cap(f,0,s*.407*d,y,w*.243,d*.191,1.242,STONE)
        elif number==L:
            pitched(f.offset(0,0,math.pi/2),d*.908+.55,w*.936+.583,y,w*.137,"#9f8478",0)
        elif number==H1:
            pitched(f,.819*w+.585,.918*d+.682,y,d*.193,"#ae7056",min(w,d)*.429)
        else:
            # Roof ridge terminates over the road gable.
            if stage>=5 and number==H10:
                if stage>=6:
                    g=f.offset(0,0,math.pi/2)
                    g(.144,h-.005,0,d*.891-.342,.229,.957*w,COCOA,"soffit")
                    roof_field(g,d*.921+.464,.957*w,y+.104,w*.166,"#9d5a48",0)
                    # Fill the thin strip below the projecting gable.
                    f(0,h-.017,-.445*d,.915*w,.226,.031*d+.462,wall,"gable")
                else:pitched(f.offset(0,0,math.pi/2),d*.921+.464,.957*w,y,w*.166,"#9d5a48",0)
            else:pitched(f.offset(.188*w,0,math.pi/2),d*.921+.464,.583*w,y,w*.113,"#9d5a48",0)
            for side in (-1,1):
                if side==1 and number==H8:continue
                pitched(f.offset(-.267*w,side*.271*d),.474*w,d*.392,y,d*.096,"#8d574b",0)
            if number==H8:
                cap(f,-.367*w,.283*d,h+1.241,w*.188,.367*d,.211,DARK)
            else:
                f(-.198*w*.911,base+pitch-.027,-.483*d*.891,.367*w,.157,d*.164,COCOA,"cap")

    def structure(f):
        if stage>=4:roof(f)
        if number in (A,S):apartments(f)
        elif number in (V15,V9,V7):tower(f)
        else:small(f)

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
    t={A:0,S:2,V15:3,V9:3,V7:3,H10:3,H8:3,H1:0,L:1}[number]
    eye=[[0,1.947,d/2+13,0,3,40],[w/2+14,2,0,-90,3,39],[0,2,-d/2-13,180,4,43],[-w/2-14,2,0,90,3,39]][t]
    return [eye,[.087*w,n*1.57,d/2+11,0,1,39],
            [.242*w,n*P+11,.5*d+11,-23,-36,53],
            [-.264*w,n*P+11,-.5*d-12,156,-34,54]]
