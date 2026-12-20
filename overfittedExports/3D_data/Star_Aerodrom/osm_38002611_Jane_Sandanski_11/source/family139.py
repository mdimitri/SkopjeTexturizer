"""Star Aerodrom 139. +Y up, local plan coordinates X and Z in metres."""
import math

P11,J9,J11,V17,T21,T19=38001277,38002610,38002611,643292014,284742266,284742268
PLANS={P11:("osm_38001277",51.72,26.06,4,38.7),J9:("osm_38002610",72.37,13.49,4,32.95),
       J11:("osm_38002611",98.22,24.92,7,34.57),V17:("osm_643292014",36.55,14.36,9,31.37),
       T21:("osm_284742266",31.06,12.99,2,-58),T19:("osm_284742268",32.33,13.88,2,-60.16)}
LABELS={P11:"23 Oktomvri 11",J9:"Jane Sandanski 9",J11:"Jane Sandanski 11",V17:"Vangel Todorovski 17",
        T21:"Treta Makedonska Brigada 21",T19:"Treta Makedonska Brigada 19"}
LIMITS={P11:((38,83),(22,46),(3,8)),J9:((44,118),(11,24),(3,8)),
        J11:((74,146),(21,42),(4,12)),V17:((27,68),(12,26),(5,14)),
        T21:((23,52),(10,22),(1,3)),T19:((23,52),(10,22),(1,3))}
VIEWS={38001277:[2,8,4],38002610:[5,3,0],38002611:[0,2,12],643292014:[9,0,1],284742266:[0,1,7],284742268:[2,4,0]}
EXTRA_VIEWS={J11:[("osm_38002610",9)]}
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
        raise ValueError("outside family 139 limits")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    pitch={P11:3.707,T19:2.81,T21:2.777}.get(number,P)
    base={P11:.599,J9:.601,J11:.694,V17:.741,T21:.482,T19:.613}[number]
    wall={P11:"#e1c180",J9:"#dfd7c7",J11:"#ded8ca",V17:"#d2cfc0",T21:"#c8b7a3",T19:"#dad1ba"}[number]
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





    def cap(g,x,z,y,B,D,rise,paint):
        g(x,y,z,B,rise,D,STONE,"room")
        g(x,y+rise-.041,z,B+.179,.141,D+.191,paint,"cap")
        for sign in (-1,1):
            g(x+sign*(B*.5-.062),y+rise+.08,z,.127,.141,D+.091,paint,"coping")
            g(x,y+rise+.08,z+sign*(D*.5-.055),B,.139,.118,paint,"coping")

    def vent(g,x,z,y):
        g(x,y,z,.531,.768,.528,STONE,"flue")
        g(x,y+.718,z,.572,.198,.576,DARK,"vent")
        g(x,y+.874,z,.614,.112,.621,PALE,"cap")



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

    def opening(g,x,y,L,b=1.431,t=0):
        pane(g,x,y,L,b,t)
        if stage>=5:
            g(x,y-.067,t+.082,L+.183,.076,.246,CREAM,"sill")
            if L>1.17:resident(g,x,y,t,L)
            elif changes and round(17*x+12*y)%11<changes:
                g(x,y+b-.417,t+.147,L,.431,.073,PALE,"blind")


    def deck(g,x,y,L,reach,paint):
        g(x,y-.182,reach*.474,L,.241,reach*1.082,BRICK if number==V17 else PALE,"slab")
        pane(g,x,y+.096,L*.737,2.186)
        a=.669 if number==V17 else .441
        g(x,y+.039,reach-.062,L,a,.139,paint,"parapet")
        g(x,y+1.009,reach-.047,L,.071,.072,DARK,"rail")
        for s in (-1,1):
            u=x+s*(L*.5-.061)
            g(u,y+.031,reach*.495,.106,a,reach,paint,"return")
            g(u,y+1.009,reach*.495,.064,.073,reach,DARK,"rail")
            g(u,y+a,reach-.047,.054,1.05-a,.063,DARK,"post")
        if stage>=5:
            key=round(x*19+y*23+L*17+x*y+number)%39
            if key<changes*(2 if number==V17 else 5):
                pane(g,x,y+1.062,L-.139,1.617,reach-.133,CREAM)
                for side in (-1,1):
                    end=g.offset(x+side*(L*.5-.061),reach*.482,side*math.pi/2)
                    pane(end,0,y+1.063,.797*reach,1.621,-.061,PALE)
            elif key%9<changes:
                g(x,y+2.473,reach*.493,L-.106,.114,reach+.091,"#8d4a47","awning")
                g(x,y+2.359,reach*.968,L-.104,.154,.118,PALE,"valance")
            if number==V17:
                g(x,y-.174,reach-.029,L,.197,.101,"#ab4039","trim")
            if key%6<changes:
                g(x,y+a,reach-.161,.611*L,.233,.237,"#934b3a","planter")
        count=round(L/.282)
        for k in range(count):
            g(x+L*((k+.5)/count-.5),y+a,reach-.052,.035,1.051-a,.04,DARK,"post")

    def shops(g,L):
        count=2*round(L/5.921)+1
        step=L/count
        for k in range(count):
            x=(k+.5-count/2)*step
            if k==count//2:entrance(g,x,step,DARK)
            else:pane(g,x,.192,step-.196,2.342,.015,DARK)
            g(x-step*.498,.051,.096,.131,2.841,.227,PALE,"pier")
        g(0,2.712,.163,L,.599,.442,DARK,"fascia")
        g(0,3.239,.792,L,.162,1.728,PALE,"canopy")

        if stage>=5:
            for sign in (-1,1):
                g(sign*.43*L,0,.973,.182,3.319,.193,STONE,"pier")
            for k in range(count):
                x=(k+.5-count/2)*step
                g(x,2.185,.169,step,.082,.162,CREAM,"transom")
                if k%4==1:
                    g(x,2.712,.619,step,.203,1.348,"#744c44","awning")

    def curved(g,x,y,z,L,D,rise,paint):
        for i in range(12):
            u,v=i/12,(i+1)/12
            a,b=y+rise*4*u*(1-u),y+rise*4*v*(1-v)
            p=g.point
            def vertex(t,h,sign):return p(x+(t-.5)*L,h,z+sign*D*.5)
            t0,t1,t2,t3=vertex(u,a,-1),vertex(u,a,1),vertex(v,b,1),vertex(v,b,-1)
            q0,q1,q2,q3=vertex(u,a-.098,-1),vertex(u,a-.098,1),vertex(v,b-.098,1),vertex(v,b-.098,-1)
            quad(t0,t1,t2,t3,paint)
            quad(q3,q2,q1,q0,paint)
            quad(q1,q2,t2,t1,DARK)
            quad(q3,q0,t0,t3,DARK)
            if i==0:quad(q0,q1,t1,t0,DARK)
            if i==11:quad(q2,q3,t3,t2,DARK)
        for side in (-1,1):
            g(x+side*.49*L,y-.124,z,.087,.134,D+.066,PALE,"rafter")

    def arch(g,x,span):
        # Arched head above an independently addressable ground-floor light.
        R=.322*span
        y=2.506
        pane(g,x,.879,2*R,1.631,.009,DARK)
        if stage>=5:
            for k in range(5):g(x+(k-2)*R*.374,.888,.153,.031,1.597+.633*R,.036,DARK,"bar")
            for h0 in (1.202,2.256):g(x,h0,.153,2*R,.032,.035,DARK,"bar")
        for k in range(12):
            u,v=k*math.pi/12,(k+1)*math.pi/12
            a,b=R*math.cos(u),R*math.sin(u)
            c,e=R*math.cos(v),R*math.sin(v)
            p=g.point
            tri(p(x,y,.117),p(x+a,y+b,.117),p(x+c,y+e,.117),GLASS)
            def point(t,r):return p(x+r*math.cos(t),y+r*math.sin(t),.147)
            quad(point(u,R),point(u,R+.069),point(v,R+.069),point(v,R),DARK)

    def institution(f):
        H=base+pitch
        B=w*.986
        D=d*.844
        f(0,0,0,B,H,D,"#c79773","base")
        f(0,H,0,B,h-H,D,wall)
        f(0,h,0,B,.177,D,STONE,"eaves")
        if stage>=4:
            f(0,h+.101,.201,B+.683,.312,d+.771,"#969089","roof")
            for side in (-1,1):
                f(0,h-.121,d*.493*side+.201,B+.716,.446,.411,"#847b70","fascia")
                for sign in (-1,1):
                    x=sign*B*.245
                    z=side*d*.247
                    A=.471*B
                    C=.393*d
                    nx=round(A/1.211)
                    nz=round(C/1.919)
                    f(x,h+.367,z,A,.169,C,STONE,"panelbed")
                    for i in range(nx):
                        for k in range(nz):
                            f(x+A*((i+.5)/nx-.5),h+.513,z+C*((k+.5)/nz-.5),A/nx-.063,.125,C/nz-.086,"#343c50","panel")
                f(side*.293*B,h+.402,0,.136*B,.511,.106*d,PALE,"hatch")
        for g,j,L in faces(f,B,D):
            if j==1:continue # adjoining glazed office
            if stage>=3 and j==0:
                entrance(g,0,3.839,PALE)
                g(0,3.337,1.277,6.42,.373,2.713,CREAM,"canopy")
                g(0,H,1.063,2.176,h-H,2.257,wall,"core")
            if stage>=5:
                if j==0:
                    g(0,H-.511,.688,L,.232,1.589,CREAM,"cornice")
                    if stage>=6:
                        g(0,H-.414,.722,L,.429,1.544,PALE,"beam")
                        g(0,H-.927,1.463,4.474,.587,2.978,PALE,"cap")
                        g(0,H-.445,2.113,2.127,.529,1.918,wall,"core")
                        for sign in (-1,1):
                            v=sign*L*.235
                            g(v,0,.134,.318,H,.361,STONE,"pilaster")
                            g(sign*1.908,0,.311,.281,3.396,.711,STONE,"jamb")
                            g(sign*1.842,.186,.524,.227,3.118,.787,PALE,"trim")
                    for i in range(1,n):
                        for k in range(16):
                            a,b=(k/16-.5)*math.pi,((k+1)/16-.5)*math.pi
                            u,v=1.077*math.sin(a),1.081*math.cos(a)
                            U,V=1.077*math.sin(b),1.081*math.cos(b)
                            m=g.offset((u+U)/2,2.183+(v+V)/2,math.atan2(v-V,U-u))
                            m(0,base+i*pitch,0,.234,pitch,.121,wall,"curve")
                            m(0,base+i*pitch+.804,.064,.242,1.951,.091,STONE,"belt")
                            if i!=1:continue
                            p=g.point
                            tri(p(0,h,2.183),p(u,h,2.183+v),p(U,h,2.183+V),STONE)
                            tri(p(0,H,2.183),p(U,H,2.183+V),p(u,H,2.183+v),PALE)
                if j==3:
                    if stage>=6:
                        for k in range(3):
                            z=1.371+k*2.761
                            curved(g,0,3.252,z,5.352,2.768,.922,BLUE)
                            for sign in (-1,1):
                                g(sign*2.628,0,z+1.329,.117,3.211,.113,PALE,"support")
                        g(0,H,.419,1.777,h-H,.889,STONE,"shaft")
                        for i in range(1,n):pane(g,0,base+i*pitch+.116,1.202,pitch-.277,.858,DARK)
                    else:curved(g,0,3.252,1.471,5.352,3.18,.922,BLUE)
                    if stage<6:
                        for sign in (-1,1):g(sign*2.628,0,2.936,.117,3.211,.113,PALE,"support")
            count=max(5,round(L/1.76))
            step=L/count
            for i in range(n):
                y=base+i*pitch
                if i and stage<3:g(0,y+.804,.064,L,1.951,.176,STONE,"belt")
                for k in range(count):
                    x=(k+.5-count/2)*step
                    if j==3 and abs(x)>.204*L:continue
                    if stage>=6 and j==3 and i and abs(x)<1.296:continue
                    if stage>=5 and j==3 and i==0 and abs(x)<1.803:
                        if k==count//2:entrance(g,0,3.317,STONE)
                        continue
                    if j==0 and abs(x)<1.821:continue
                    if stage>=3:
                        if i==0:arch(g,x,step)
                        else:
                            q=(1.253 if (abs(x)>.334*L or abs(x)<.203*L) else .573) if j==0 else .188
                            g(x,y,-.021+q/2,step,pitch,q+.047,wall,"wing")
                            g(x,y+.804,q+.058,step,1.951,.176,STONE,"belt")
                            tint="#345890"
                            if stage>=5:
                                tint=("#325bb3","#244eaf","#4468bf","#1e354a","#3661af")[(k+2*i+number)%5]
                                g(x,y+.857,q+.185,step*.761,.094,.237,DARK,"sill")
                                for side in (-1,1):g(x+side*.361*step,y+.871,q+.17,.063,1.751,.139,PALE,"frame")
                            g(x,y+.916,q+.163,step*.685,1.61,.107,tint,"pane","clear")
                        continue
                    if i:
                        g(x,y+.916,.163,step*.685,1.61,.107,"#345890","pane","clear")
                    else:pane(g,x,.936,step*.667,1.691,.004,DARK)

    def nine(f):
        H=base+pitch
        count=max(2,round(w/23.747))
        L=w/count
        f(0,0,0,w,H,d*.961,STONE,"base")
        f(0,H,0,w,h-H,.753*d,wall)
        f(0,h,0,w,.194,.753*d,PALE,"eaves")
        if stage>=5:
            for side in (-1,1):
                g=f.offset(w*.5*side,0,side*math.pi/2)
                shops(g,d*.92)
                for i in range(1,n):
                    for s in (-1,1):opening(g,s*d*.196,base+i*pitch+.836,1.232)
        for k in range(count):
            u=(k+.5-count/2)*L
            if stage>=4:
                g=f.offset(u,0)
                color="#a35c4f" if k==0 else "#93837a"
                roof_field(g,L-.027,.824*d,h+.165,.918,color,L*.076)
                for side in (-1,1):
                    cap(g,side*L*.296,.37*d,h-.039,L*.351,.231*d,.204,STONE)
                    vent(g,L*.23*side,-.233*d,h+.166,.977)
                if stage>=6:
                    g(L*.024,h-.306,d*.198,.159*L,.534,.474*d,wall,"dormer")
                    g(L*.024,h-.289,.43*d,.175*L,.199,.297,STONE,"lintel")
                roof_field(g.offset(L*.024,d*.205,math.pi/2),.46*d,.159*L,h+.174,1.636,"#a89180",0)
                for z in (-.166,.021,.185):vent(g,z*L,-.028*d,h+.256,1.161)
            if stage>=3:shops(f.offset(u,d*.4805),L)
            for side in (-1,1):
                g=f.offset(u,side*d*.3765,math.pi if side<0 else 0)
                for sign in (-1,1):
                    x=sign*.293*L
                    g(x,H,.691,.387*L,h-H,1.522,wall,"wing")
                    if stage>=6:
                        g(x-sign*.174*L,H,1.521,.066*L,h-H,.827,wall,"cheek")
                        g(x+sign*.168*L,H,1.462,.043*L,h-H,.333,PALE,"cheek")
                    if stage>=5:
                        g(x,H,1.461,.056*L,h-H,.168,PALE,"fin")
                        g(x-sign*.079*L,h-.161,1.987,.157*L,.166,1.278,STONE,"canopy")
                    for i in range(1,n):
                        y=base+i*pitch
                        if stage>=3:
                            deck(g.offset(0,1.444),x-sign*.079*L,y,min(.138*L,3.038),1.061,CREAM)
                            g(x+sign*.063*L,y+.054,1.469,.125*L,.777,.119,BRICK,"spandrel")
                            opening(g,x+sign*.063*L,y+.913,min(2.44,.109*L),1.356,1.449)
                        else:
                            for v in (-1,1):
                                opening(g,x+v*.071*L,y+.913,1.647,1.356,1.449)
                for i in range(1,n):
                    if stage>=6:
                        if i==n-1:
                            g(.024*L,h-.431,.587,.159*L,.359,1.287,wall,"dormer")
                            pane(g,0,base+i*pitch+.533,1.927,1.707,0,COCOA)
                        else:deck(g,0,base+i*pitch,min(.131*L,3.142),.882,PALE)
                    elif stage>=5:
                        g(0,base+i*pitch,.159,.178*L,.366,.438,PALE,"sill")
                        opening(g,0,base+i*pitch+.414,1.951,2.129)
                    else:opening(g,0,base+i*pitch+.721,1.476,1.779)

    def eleven(f):
        count=round(w/24.58)
        L=w/count
        for k in range(count):
            x=(k+.5-count/2)*L+.011*w
            z=d*(.253 if k==count-1 else -.082)
            D=(.613 if k==count-1 else .691)*d
            m=f.offset(x,z)
            m(0,0,0,L*.779,h,D,wall)
            m(0,h,0,L*.779,.172,D,STONE,"cap")
            if stage>=4:
                # The raised inner edge throws a shadow down the central gutter.
                for side in (-1,1):
                    g=m.offset(side*.229*L,0)
                    paint="#a26454" if side<0 else "#bbb0a4" if k==count-2 else "#a17c71"
                    mono(g,.311*L,D+.247,h+.134,1.876 if side<0 else 2.621,paint)
                    vent(g,0,.142*D,h+.129,1.957)
                    vent(g,0,-.099*D,h+.131,2.382)
                cap(m,0,0,h+.114,.156*L,D,.511,"#97897c")
                if k==count-1:
                    mono(m.offset(.421*L,0),.067*L,.587*D,h-.058,3.113 if stage>=6 else 2.618,STONE)
                    if stage>=6:
                        m(.421*L,h-.331,0,.067*L,.332,.587*D,wall,"lintel")
                    for sign in (-1,1):mono(m.offset(.382*L,.42*D*sign),.058*L,.133*D,h-.041,.703,STONE)
            if k:
                prev=-.082*d
                m(-.5*L,0,(prev-z)*.5,L*.242,h-.794,.212*d,PALE,"link")
                if stage>=4:cap(m,-.5*L,(prev-z)*.5,h-.829,L*.242,.212*d,.276,STONE)
            for g,j,span in faces(m,L*.779,D):
                if j%2 and not (k==0 and j==3 or k==count-1 and j==1):continue
                if stage>=3:
                    if j%2:
                        if stage>=5:
                            for side in (-1,1):
                                g(side*.286*span,base,1.391,.167,h-base+.164,.131,CREAM,"fin")
                        g(0,base,.668,.586*span,h-base,1.46,wall,"wing")
                        for s in (-1,1):
                            g(s*.426*span,base,.339,.133*span,h-base,.759,wall,"cheek")
                    else:
                        shops(g,span)
                        if stage>=5:
                            g(0,base+pitch,.232,span*.133,h-base-pitch,.587,STONE,"shaft")
                            for i in range(1,n):
                                pane(g,0,base+i*pitch+.552,min(.11*span,1.929),1.886,.519,DARK)
                        for s in (-1,1):g(s*.307*span,base+pitch,.522,span*.364,h-base-pitch,1.132,wall,"wing")
                for i in range(n):
                    y=base+i*pitch
                    if stage>=3:
                        if j%2:
                            for side in (-1,1):
                                for u in (.044,.427):
                                    t=1.392 if u==.044 else .705
                                    if stage>=6:
                                        g(side*u*span,y,t,.056*span,.631,.164,"#aa705b","spandrel")
                                        opening(g,side*u*span,y+.647,.051*span,1.548,t+.076)
                                        g(side*u*span,y+2.274,t,.057*span,.653,.169,PALE,"lintel")
                                    else:
                                        g(side*u*span,y,t,.067*span,.976,.164,BRICK,"spandrel")
                                        opening(g,side*u*span,y+1.045,.061*span,1.512,t+.076)
                        elif i>0:
                            for side in (-1,1):
                                deck(g.offset(0,1.078),side*.216*span,y,min(.157*span,3.153),1.056,CREAM)
                                opening(g,side*.389*span,y+.816,1.58,1.472,1.078)
                        continue
                    if j%2:
                        for sign in (-1,1):opening(g,sign*.044*span,y+.692,.071*span,1.574)
                    else:
                        for q in (-.356,-.229,.229,.356):opening(g,q*span,y+.818,1.289)

    def vangel(f):
        B=w*.984
        D=d*.819
        f(0,0,0,B,base,D,STONE,"base")
        f(0,base,0,B,h-base,D,wall)
        f(0,h,0,B,.156,D,BRICK,"eaves")
        count=max(2,round(B/18.217))
        L=B/count
        if stage>=4:
            for k in range(count):
                x=(k+.5-count/2)*L
                m=f.offset(x,0)
                mono(m.offset(0,D*.23),L-.013,D*.597,h+.119,-.632,"#b6aba2")
                mono(m.offset(0,-D*.297),L-.013,D*.464,h+.118,.873,"#878384")
                cap(m,0,-.422*D,h+.067,.303*L,D*.346,1.387,"#857e79")
                for sign in (-1,1):
                    vent(m,.244*L*sign,.072*D,h+.141,1.247)
                    m(0,h-.119,D*.522*sign,L,.279,.381,"#ab4b43","fascia")
        for g,j,span in faces(f,B,D):
            if j==3:continue # the rounded yellow terraces belong to the adjacent block
            if j==1:
                step=max(1,n-3)
                if stage>=5:
                    g(0,base+pitch*step,.219,D*.791,pitch*(n-step),.529,"#979690","projection")
                    g(0,base+pitch*step-.071,.262,D*.816,.219,.618,"#af483d","belt")
                for i in range(n):
                    for k in (-1,1):opening(g,k*.139*D,base+i*pitch+.841,.984,1.312,.477 if stage>=5 and i>=step else 0)
                continue
            for k in range(count):
                x=(k+.5-count/2)*L
                g(x,0,.314,L*.212,h,.783,"#999c9b","core")
                for i in range(n):
                    y=base+i*pitch
                    if stage>=3 and j==2 and i==0:
                        entrance(g.offset(0,.697),x,.205*L,STONE)
                        if stage>=5:
                            curved(g,x,2.972,1.571,L*.247,1.966,.428,STONE)
                            g(x,0,1.543,L*.257,.148,1.932,PALE,"step")
                    if stage>=5 and i==0:
                        g(x-L*.473,0,.044,.126,h,.138,STONE,"pipe")
                    for sign in (-1,1):
                        if stage>=3:
                            deck(g,x+sign*.207*L,y,min(.163*L,3.276),1.139,"#aeaba4")
                        if stage<3 or j!=2 or i>0:opening(g,x+sign*.055*L,y+.87,.873,1.355,.702)
                        opening(g,x+sign*.366*L,y+.784,1.273,1.431)

    def low(f):
        D=.839*d
        f(0,0,0,w,base,D,STONE,"base")
        f(0,base,0,w,h-base,D,wall)
        f(0,h,0,w,.123,D,COCOA,"eaves")
        if stage>=4:
            m=f.offset(0,-.727)
            A=w+.918
            C=D+2.291
            R=D*(.139 if number==T21 else .16)
            m(0,h+.057,0,A,.173,C,COCOA,"soffit")
            roof_field(m,A,C,h+.214,R,"#a09788" if number==T21 else "#918677",0)
            for sign in (-1,1):m(0,h+.133,C*.497*sign,A,.198,.227,"#88483a","gutter")
            vents=round(w/4.093)
            for i in range(vents):
                vent(m,((i+.5)/vents-.5)*w,C*(.073 if i%2 else -.076),h+.109,R+.431)
        count=round(w/4.083)
        for g,j,span in faces(f,w,D):
            if j%2:continue
            if stage>=6 and j==2:
                g(0,h-.201,1.418,w,.336,.328,COCOA,"beam")
                for sign in (-1,1):
                    g(sign*w*.469,0,1.519,.113,h,.106,STONE,"downpipe")
            if stage>=5:
                for sign in (-1,1):g(w*.481*sign,0,.062,.105,h,.153,COCOA,"pipe")
                g(0,h-.196,.149,w,.247,.322,COCOA,"eaves")
            for i in range(n):
                y=base+i*pitch
                for k in range(count):
                    x=(k+.5-count/2)*w/count
                    if stage>=3 and j==2:
                        if i==0 and k==count//2:entrance(g,x,2.146,COCOA)
                        else:
                            if stage>=6:
                                if i==0:
                                    g(x-.779,0,.23,1.231,base+.126,.613,STONE,"landing")
                                    g(x-.779,0,.646,1.364,(base+.126)*.666,.322,STONE,"step")
                                    g(x-.779,0,.943,1.466,(base+.126)*.333,.316,STONE,"step")
                                g(x-.779,y+.112,.019,1.119,.112,.163,COCOA,"threshold")
                            pane(g,x-.779,y+.116,.976,2.125,.011,COCOA)
                            opening(g,x+.611,y+.821,1.036,1.331)
                        if i:
                            g(x,y-.16,.756,w/count,.215,1.608,STONE,"gallery")
                            g(x,y+1.016,1.479,w/count,.077,.077,DARK,"rail")
                            g(x-w/count*.477,y,1.46,.163,pitch,.186,STONE,"support")
                            if stage>=5:
                                span=w/count
                                g(x,y+.175,1.475,span,.059,.067,DARK,"rail")
                                for z in range(16):g(x+span*((z+.5)/16-.5),y+.041,1.474,.031,.996,.037,DARK,"picket")
                                if k==count-1:g(x+span*.477,y,1.46,.163,pitch,.186,STONE,"support")
                                for sign in (-1,1):
                                    if (sign<0 and not k or sign>0 and k==count-1):
                                        g(x+sign*.478*span,y+1.016,.724,.068,.071,1.548,DARK,"rail")
                                        if stage>=6:
                                            for a in range(7):
                                                g(x+sign*.478*span,y+.035,.131+.202*a,.036,1.036,.039,DARK,"picket")
                        if stage>=5 and i==0:
                            g(x-w/count*.477,0,1.46,.203,base+pitch,.213,STONE,"support")
                            if k==count-1:g(x+w/count*.477,0,1.46,.203,base+pitch,.213,STONE,"support")
                            g(x,base+pitch-.245,1.46,w/count,.128,.256,COCOA,"beam")
                    else:opening(g,x,y+.783,1.379,1.314)

    def structure(f):
        if number==P11:institution(f)
        elif number==J9:nine(f)
        elif number==J11:eleven(f)
        elif number==V17:vangel(f)
        else:low(f)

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
    t=number in (V17,T19,T21)
    z=(-1 if t else 1)*(d/2+13)
    x=w*.236 if number==V17 else 0
    h=n*(3.707 if number==P11 else P)
    return [[x,1.882,z,180 if t else 0,2,47],[x,h*.577,z,180 if t else 0,1,39],
            [.222*w,h+18,.436*d+16,-18,-38,57],[-.244*w,h+16,-.479*d-14,153,-34,54]]
