"""Star Aerodrom 145. Metre-based, with local X/Z plan and Y up."""
import math

V,C,B,S,K=39301459,1338095385,179607962,647029284,1316984208
PLANS={V:("osm_39301459",35.24,9.95,2,76.71),C:("osm_1338095385",9.23,10.9,2,.7),
       B:("osm_179607962",5.62,4.34,4,32.23),S:("osm_647029284",14.95,7.55,1,4.23),
       K:("osm_1316984208",23.21,30.49,2,31.52)}
LABELS={V:"Vangel Todorovski 5",C:"Saint Stephen",B:"Bell tower",S:"Park service building",K:"Kindergarten"}
LIMITS={V:((24,52),(8,16),(1,3)),C:((8,14),(9,17),(2,3)),
        B:((5,8),(4,6),(3,5)),S:((10,26),(6,12),(1,2)),K:((19,36),(25,49),(2,3))}
VIEWS={39301459:[9,3,7],179607962:[6,7,2],647029284:[2,4,7],1316984208:[0,2,8],1338095385:[2,7,6]}
CREAM,PALE,BLUE,DARK,GLASS="#ede9df","#d7cabb","#64818a","#434044","#64737d"
SAND,COCOA,STONE,BRICK,GOLD="#d6b89a","#745141","#ada195","#a95449","#d09634"

def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w=W if width is None else width
    d=D if depth is None else depth
    n=N if levels is None else levels
    if not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number]))
            and n==int(n) and changes in range(5) and stage in range(1,7)):
        raise ValueError("outside family 145 limits")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    pitch={V:2.646,C:3.568,B:4.607,S:3.061,K:3.344}[number]
    base={V:.205,C:.272,B:.274,S:.372,K:.981}[number]
    wall={V:"#cebbab",C:"#f1ede4",B:"#e7d8b8",S:"#d4d3bc",K:"#e8e4de"}[number]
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


    def structure(f):
        if number in (V,S):low(f)
        elif number==K:school(f)
        elif number==C:chapel(f)
        else:tower(f)

    def arch(g,x,y,L,b,t,paint,fill=DARK):
        # Semicircular top on vertical jambs. Void infill leaves the belfry open.
        r=L/2
        if fill:
            g(x,y,t+.02,L,b,.126,fill,"pane" if fill==GLASS else "reveal")
        p=g.point
        for sign in (-1,1):
            g(x+sign*(r+.062),y,t+.046,.139,b+.025,.239,paint,"jamb")
        for i in range(14):
            a,A=math.pi*i/14,math.pi*(i+1)/14
            def pt(k,angle,s):
                return p(x+k*math.cos(angle),y+b+k*math.sin(angle),t+s)
            quad(pt(r,a,.156),pt(r+.135,a,.156),pt(r+.135,A,.156),pt(r,A,.156),paint)
            quad(pt(r,a,.156),pt(r,A,.156),pt(r,A,-.063),pt(r,a,-.063),paint)
            quad(pt(r+.135,A,.156),pt(r+.135,a,.156),pt(r+.135,a,-.063),pt(r+.135,A,-.063),paint)
            if fill:tri(p(x,y+b,t+.083),pt(r,a,.083),pt(r,A,.083),fill)

    def low(f):
        park=number==S
        rise=d*(.205 if park else .105)
        f(0,0,0,w,base,d,STONE,"plinth")
        f(0,base,0,w,h-base,d,wall)
        f(0,h,0,w+.511,.156,d+.612,COCOA,"eaves")
        roof_field(f,w+.584,d+.691,h+.149,rise,"#b06a4e" if park else "#766763",0)
        if stage>=5:
            for s in (-1,1):
                f(s*(w/2-.078),0,-d/2-.071,.128,h+.074,.174,COCOA,"drain")
                f(0,h+.053,s*(d/2+.319),w+.588,.101,.121,DARK,"gutter")
            if park:
                # Remnants of painted motifs on the closed park gable.
                g=f.offset(-w/2,0,-math.pi/2)
                for k,paint in enumerate(("#7c9996","#b37258","#b49f72","#759588","#968584")):
                    x=d*(k*.179-.357)
                    y=base+.25+((k*17)%5)*.167
                    p=g.point
                    def dot(i):
                        a=i*math.pi/5
                        return p(x+.44*math.cos(a),y+.552*math.sin(a),.111+.002*k)
                    for i in range(10):tri(p(x,y,.111+.002*k),dot(i),dot(i+1),paint)
                    g(x,base,.104,.082,y-base,.052,paint,"stripe")
                door=f.offset(.102*w,-d/2,math.pi)
                door(0,base+2.169,.076,1.457,.134,.221,STONE,"lintel")
                door(.407,base+.843,.113,.193,.054,.107,PALE,"latch")
            else:
                for s in (-1,1):
                    end=f.offset(s*(w/2+.323),0,s*math.pi/2)
                    end(0,h+.157,0,d+.489,.084,.093,DARK,"tie")
                    end(0,h+.143,0,.088,rise,.079,COCOA,"kingpost")
                    end(0,h+.448,0,d*.637,.063,.071,"#956147","tie")
        if park and stage>=3:
            g=f.offset(0,-d/2,math.pi)
            for k in range(round(w/3.3)):
                x=((k+.5)/round(w/3.3)-.5)*w
                if stage>=4 and abs(x+.102*w)<1.487:continue
                if stage>=5:
                    for m in range(8):
                        g(x,base+.751+.148*m,.142,1.151,.056,.063,"#91887b","louvre")
                g(x,base+.682,.061,1.167,1.332,.138,STONE,"shutter")
            vent(f,.143*w,-.069*d,h,rise+.643)
        if park and stage>=4:
            g=f.offset(-w/2,0,-math.pi/2)
            for u in (-.288,.265):
                g(u*d,base+.615,.011,1.016,1.19,.079,"#b7b19e","panel")
            g(0,base,.022,d,.267,.098,"#627563","band")
            for sign in (-1,1):
                f(.102*w+sign*.659,base,-d/2,.132,2.284,.302,STONE,"jamb")
            f(.102*w,0,-d/2-.186,1.542,base,.519,STONE,"step")
        if park:
            f(.102*w,base,-d/2,1.203,2.218,.18,"#866457","door")
        else:
            pane(f.offset(w/2,0,math.pi/2),-.213*d,base+1.708,.604,.946,0,COCOA)
            count=round(w/3.122)
            if stage>=3:
                for s in (-1,1):
                    end=f.offset(s*(w/2+.291),0,s*math.pi/2)
                    for k in range(-31,32):
                        u=k*d/64
                        end(u,h+.141,0,d/63.9,rise*(1-2*abs(u)/(d+.691)),.058,COCOA,"gable")
                g=f.offset(0,-d/2,math.pi)
                mono(g.offset(0,.813),w+.288,1.792,base+pitch-.216,.227,"#994333")
                for k in range(count+1):
                    g((k/count-.5)*(w-.184),0,1.544,.121,base+pitch-.124,.136,COCOA,"support")
            if stage>=4:
                for k in range(count):
                    x=w*((k+.5)/count-.5)
                    vent(f,x,(.159 if k%3==1 else -.302)*d,h,rise*.55+.577)
            for g,j,L in faces(f,w,d):
                if j%2:continue
                for i in range(n):
                    for k in range(count):
                        x=L*((k+.5)/count-.5)
                        if stage>=4 and j==2 and k%3==1:
                            if i==0:
                                g(x-.688,base,.067,.977,2.202,.147,COCOA,"door")
                                g(x-.688,0,.261,1.071,base,.559,STONE,"step")
                            else:pane(g,x-.688,base+i*pitch+1.212,.876,.923)
                            pane(g,x+.539,base+i*pitch+1.212,.98,.923)
                            continue
                        if stage>=5:
                            y=base+i*pitch+1.212
                            g(x,y-.092,.089,1.943,.078,.26,STONE,"sill")
                            g(x,y+.747,.133,1.799,.046,.069,PALE,"transom")
                            if changes and (k*7+i*19+j)%14<changes:
                                g(x,y,.162,1.829,.925,.068,COCOA,"blind")
                        pane(g,x,base+i*pitch+1.212,1.794,.923)

    def cross(f,y,paint):
        f(0,y-.09,0,.098,1.165,.098,paint,"cross")
        for a in (0,math.pi/2):f.offset(0,0,a)(0,y+.61,0,.761,.099,.098,paint,"cross")

    def octagon(f,r):
        for i in range(8):
            a=i*math.pi/4
            yield f.offset(r*math.sin(a),r*math.cos(a),a),2*r*math.tan(math.pi/8)

    def spire(f,y,r,rise,paint):
        for g,l in octagon(f,r):
            tri(g.point(-l/2,y,0),g.point(l/2,y,0),f.point(0,y+rise,0),paint)
            tri(g.point(l/2,y,0),g.point(-l/2,y,0),f.point(0,y,0),COCOA)
            g(0,y-.136,0,l+.051,.165,.122,paint,"eaves")
        cross(f,y+rise-.006,CREAM if number==B else COCOA)

    def tower(f):
        y=h-pitch
        f(0,0,0,w,base,d,STONE,"plinth")
        f(0,base,0,w,y-base,d,wall)
        f(0,y-.213,0,w+.467,.294,d+.467,PALE,"cornice")
        if stage>=5:
            for g,j,L in faces(f,w,d):
                for s in (-1,1):
                    g(s*(L/2-.161),base,.059,.308,y-base,.211,PALE,"quoin")
                top=y-pitch
                arch(g,0,top+.248,.678*L,2.553,.007,CREAM,"#9f907c")
                g(0,top+.173,.138,.747*L,.145,.313,PALE,"sill")
                if j==3:
                    g(0,0,.318,.568*L,base,.738,STONE,"step")
                    g(0,base+3.362,.226,.663*L,.142,.522,PALE,"hood")
                    roof_field(g.offset(0,.271,math.pi/2),.587,L*.657,base+3.484,.608,"#87765e",0)
                    g(0,base+.018,.136,.061,2.943,.088,STONE,"meeting")
            f(0,y-.326,0,w+.238,.11,d+.238,STONE,"band")
            f(0,y+.031,0,w+.13,.142,d+.13,wall,"band")
        for g,j,L in faces(f,w,d):
            for i in range(n-1):
                if stage>=4:
                    z=base+i*pitch
                    if i==n-2:
                        for k in (-1,0,1):
                            arch(g,k*.184*L,z+.417,.096*L,3.376-abs(k)*.862,.203 if stage>=5 else .035,PALE,GLASS)
                    elif i==0:
                        arch(g,0,z,.267*L,2.736,.047,PALE,COCOA)
                    else:arch(g,0,z+.554,.163*L,2.996,.056,CREAM,GLASS)
                    continue
                pane(g,0,base+i*pitch+.662,.843,3.226,0,STONE)
        if stage>=3:
            r=.461*min(w,d)
            for g,l in octagon(f,r):
                if stage>=4:arch(g,0,y,l-.446,pitch-.478-(l-.446)/2,.089,wall,None)
                if stage>=5:
                    g(l/2,y+.136,-.022,.412,.311,.447,PALE,"foot")
                    g(l/2,h-1.189,-.022,.438,.191,.456,PALE,"capital")
                    # Spandrels between the arch curve and the flat cornice.
                    p=g.point
                    R=(l-.446)/2
                    def edge(i):
                        a=i*math.pi/14
                        return R*math.cos(a),h-.478-R+R*math.sin(a)
                    for i in range(14):
                        X,Y=edge(i)
                        x,z=edge(i+1)
                        for t in (.134,-.103):
                            verts=(p(x,z,t),p(X,Y,t),p(X,h-.266,t),p(x,h-.266,t))
                            quad(*(verts if t>0 else reversed(verts)),wall)
                g(l/2,y,-.022,.315,pitch,.361,wall,"column")
                g(0,h-.548,0,l+.038,.614,.405,wall,"frieze")
            if stage>=5:
                f(0,h-.666,0,2*r,.189,.178,COCOA,"beam")
                f(0,h-1.672,0,.131,1.129,.129,DARK,"hanger")
                for i in range(8):
                    side=f.offset(0,0,i*math.pi/4)
                    side(0,h-2.117,.243,.233,.645,.137,"#725c36","bell")
                    side(0,h-2.21,.308,.342,.147,.165,"#826c44","lip")
                f(0,h-1.689,0,.617,.14,.601,"#886d47","bell")
            spire(f,h+.042,r+.226,.867,DARK)
            return
        for a in (-1,1):
            for t in (-1,1):
                f(a*w*.411,y,t*d*.411,.351,pitch,.351,wall,"column")
        f(0,h-.136,0,w+.294,.232,d+.294,PALE,"cap")
        roof_field(f,w+.378,d+.378,h+.081,.841,DARK,w*.388)
        cross(f,h+.917,CREAM)

    def chapel(f):
        f(0,0,0,w,base,d,STONE,"plinth")
        eave=base+.904*pitch
        if stage>=3:
            f(0,base,-.12*d,w,eave-base,d*.76,wall)
            for k in range(6):
                f(w*(k/5-.5)*.961,base,.475*d,.157,eave-base,.149,COCOA,"support")
            f(0,eave-.154,.475*d,w,.154,.167,COCOA,"beam")
        else:f(0,base,0,w,eave-base,d,wall)
        f(0,eave,0,w+.624,.19,d+.624,COCOA,"fascia")
        roof_field(f.offset(0,0,math.pi/2),d+.678,w+.678,eave+.189,1.614,BRICK,w*.386)
        if stage>=3:
            r=min(w,d)*.284
            for g,l in octagon(f,r):
                g(0,eave,-.211,l+.044,h-eave,.446,wall,"lantern")
                if stage>=4:arch(g,0,eave+1.599,.507,h-eave-2.139,.061,CREAM,GLASS)
                else:pane(g,0,eave+1.436,.504,h-eave-1.771,.014,COCOA)
            if stage>=4:
                front=f.offset(0,d*.26)
                arch(front,0,base,1.392,2.117,.079,COCOA,COCOA)
                for s in (-1,1):
                    arch(front,s*.314*w,base+.731,.735,1.544,.047,COCOA,GLASS)
                    side=f.offset(s*w/2,-.12*d,s*math.pi/2)
                    for k in (-1,0,1):
                        arch(side,k*.217*d,base+.831,.696,1.446,.062,PALE,GLASS)
            if stage>=5:
                front(0,base,.212,.077,2.766,.073,"#8d6a53","meeting")
                for sign in (-1,1):
                    front(sign*.16,base+.841,.236,.053,.379,.114,GOLD,"pull")
                    front(sign*.369,base+.165,.168,.469,1.883,.127,"#573629","panel")
                    for i in range(3):
                        front(sign*.369,base+.357+i*.533,.237,.372,.393,.063,COCOA,"panel")
                f(0,0,d*.51,.519*w,.149,.48,STONE,"step")
                rear=f.offset(0,-d*.5,math.pi)
                for k in (-1,0,1):
                    arch(rear,k*.232*w,.986,.591,1.713,.042,COCOA,GLASS)
                for g,l in octagon(f,r):
                    g(0,h-.197,.039,l+.082,.149,.194,BRICK,"cornice")
                    g(l/2,eave+1.123,.042,.177,h-eave-1.223,.173,PALE,"pilaster")
                for k in range(6):
                    x=w*(k/5-.5)*.961
                    f(x,base,.475*d,.241,.439,.239,STONE,"foot")
                    f(x,eave-.413,.475*d,.279,.267,.24,COCOA,"capital")
            spire(f,h,r+.356,1.173,"#aa583a")
            return
        f(0,eave,0,w*.569,h-eave,d*.511,wall,"lantern")
        f(0,h,0,w*.569+.41,.162,d*.511+.41,COCOA,"fascia")
        roof_field(f,w*.569+.442,d*.511+.442,h+.156,1.129,BRICK,w*.237)
        cross(f,h+1.248,COCOA)

    def school(f):
        # Local -Z street, +X activity wing. Fractions correspond to the roof fields.
        def block(x,z,L,D,H,paint):
            f(x*w,0,z*d,L*w,base,D*d,STONE,"plinth")
            f(x*w,base,z*d,L*w,H-base,D*d,paint)
            f(x*w,H-.046,z*d,L*w+.148,.153,D*d+.148,"#aaa79f","roof")
        if stage>=3:
            block(-.126,-.331,.740,.338,h,wall)
            block(.370,-.284,.252,.244,h-.491,wall)
        else:block(0,-.331,.992,.338,h,wall)
        block(.254,.138,.484,.600,h-.439,wall)
        if stage>=4:
            block(-.263,.070,.261,.464,h-.984,PALE)
            block(-.444,-.091,.101,.142,h-pitch,wall)
            block(-.094,.084,.173,.492,base+pitch,PALE)
        else:block(-.263,.060,.261,.444,h-.984,PALE)
        block(-.114,.401,.548,.198,h+.224,wall)
        front=f.offset(0,-d/2,math.pi)
        if stage>=3:
            green="#8dbf80"
            front(-.134*w,base+pitch-.264,.941,w*.451,1.063 if stage>=4 else 1.193,1.986,green,"portal")
            if stage>=4:
                front(-.327*w,0,1.543,.059*w,base,.801,STONE,"pier")
            front(-.327*w,base,1.543,.059*w,pitch-.17,.801,green,"pier")
            front(.371*w,base+pitch,.804,.256*w,.277,1.68,wall,"canopy")
            east=f.offset(.496*w,.138*d,math.pi/2)
            east(.095*d,base,.037,.407*d,pitch,.118,"#537dc6","panel")
            east(0,base+pitch-.183,.641,.598*d,.201,1.37,STONE,"deck")
            mono(east.offset(0,.718),.6*d,1.558,h-.31,.217,"#879692")
        if stage>=4:
            for u in (-.188,.342):
                front(u*w,0,.837,2.78,base,1.692,STONE,"landing")
                for k in range(6):
                    front(u*w,0,1.798+k*.291,2.751,base*(6-k)/7,.317,STONE,"step")
            rear=f.offset(-.114*w,.50*d)
            west=f.offset(-.496*w,-.331*d,-math.pi/2)
            for side,L in ((rear,.548*w),(west,.338*d)):
                count=round(L/3.122)
                for i in range(n):
                    for k in range(count):pane(side,L*((k+.5)/count-.5),base+i*pitch+.893,1.771,1.762)
            t=round(.599*d/2.661)
            for k in range(t+1):
                east((k/t-.5)*.597*d,base+pitch,1.238,.091,h-.27-base-pitch,.092,"#616665","support")
            east(0,base+pitch+.932,1.245,.597*d,.071,.074,DARK,"rail")
            for k in range(t*14):east(((k+.5)/(t*14)-.5)*.596*d,base+pitch,1.245,.029,.964,.033,DARK,"picket")
        if stage>=6:
            # Sloping walk behind the green pier, connecting the recessed corner.
            R=.195*w-1.356
            ramp=front.offset(-.188*w-1.341-R/2,.544,-math.pi/2)
            mono(ramp,1.043,R,0,base-.174,STONE)
            for k in range(5):
                ramp(.49,base*(1-k/4)-.046 if k<4 else .06,R*(k/4-.5),.059,.918,.064,DARK,"railPost")
            p=ramp.point
            for sign in (-1,1):
                x=.49+sign*.035
                a,b=-R/2,R/2
                v=(p(x,base+.816,a),p(x,base+.904,a),p(x,.989,b),p(x,.899,b))
                quad(*(v if sign>0 else reversed(v)),DARK)
            # Reveal end door behind the green return.
            entry=front.offset(-.286*w,-.094*d)
            pane(entry,0,base+.061,1.296,2.526)
            front(-.281*w,0,-.047*d,.067*w,base,.094*d,STONE,"landing")
            front(-.324*w,base+pitch-.26,-.048*d,.065*w,.875,.097*d,green,"return")
            front(-.327*w,base+pitch+.798,1.834,.777,.526,.414,CREAM,"condenser")
            front(-.327*w,base+pitch+.848,2.052,.423,.409,.046,STONE,"grille")
            # End flashing and roof turns.
            for x,z,L,D,H in ((-.126,-.331,.74,.338,h),(.254,.138,.484,.600,h-.439),
                               (-.263,.070,.261,.464,h-.984),(-.114,.401,.548,.198,h+.224)):
                for s in (-1,1):
                    f((x+s*.5*L)*w,H+.077,z*d,.136,.214,d*D+.113,wall,"parapet")
                    f(x*w,H+.077,(z+s*.5*D)*d,w*L,.233,.123,wall,"parapet")
            for k in range(t+1):
                east((k/t-.5)*.597*d,h-.256,.637,.088,.128,1.388,"#758784","rafter")
        if stage>=5:
            # Roof returns and a raised service head above the right-hand entry.
            f(-.368*w,h-.045,-.429*d,.132*w,.722,.134*d,wall,"head")
            f(-.368*w,h+.653,-.429*d,.132*w+.146,.122,.134*d+.151,STONE,"coping")
            for x,z,H in ((.224,.134,h-.439),(.355,-.073,h-.439),(-.038,-.415,h)):
                vent(f,x*w,z*d,H,.398)
            for u in (-.188,.342):
                for s in (-1,1):
                    front(u*w+s*.162,base+.718,.156,.054,.569,.123,PALE,"pull")
                    front(u*w+s*1.319,base+.876,.914,.056,.059,1.595,DARK,"rail")
                    front(u*w+s*1.319,base,.146,.055,.911,.055,DARK,"post")
                    for k in range(6):
                        level=base*(6-k)/7
                        front(u*w+s*1.319,level-.029,1.798+k*.291,.059,1.079,.066,DARK,"post")
                        if stage==5:
                            front(u*w+s*1.319,level+.869,1.798+k*.291,.068,.186,.333,DARK,"rail")
                    if stage>=6:
                        rail=front.offset(u*w+s*1.319,0)
                        a,b=1.536,3.319
                        p=rail.point
                        U,T=base+.911,.911+(1.798-b)*(base/7)/.291+base*6/7
                        for q in (-.033,.033):
                            v=(p(q,U-.041,a),p(q,U+.041,a),p(q,T+.041,b),p(q,T-.041,b))
                            quad(*(v if q>0 else reversed(v)),DARK)
                        for q in (-.041,.041):
                            v=(p(-.033,U+q,a),p(-.033,T+q,b),p(.033,T+q,b),p(.033,U+q,a))
                            quad(*(v if q>0 else reversed(v)),DARK)
                front(u*w,base+2.088,.141,2.136,.064,.071,CREAM,"transom")
            front(.016*w,.385,.026,.148*w,.367,.117,DARK,"basement")
            for k in (-1,0,1):front((.016+k*.037)*w,.368,.086,.061,.419,.065,PALE,"mullion")
            if stage==5:
                front(-.281*w,base+pitch+.798,1.172,.748,.546,.426,CREAM,"condenser")
                front(-.281*w,base+pitch+.854,1.396,.438,.421,.046,STONE,"grille")
            east(0,.029,.712,d*.594,base-.024,1.529,STONE,"landing")
            east(0,base+.978,1.423,d*.594,.056,.067,DARK,"rail")
            for k in range(t*14):east(((k+.5)/(t*14)-.5)*.591*d,base-.017,1.423,.032,1.043,.038,DARK,"post")
            if stage>=6:count=t=round(.599*d/2.611)
            for i in range(n):
                y=base+pitch*i
                for m in range(count):
                    x=.599*d*((m+.5)/count-.5)
                    t=.19 if stage==5 else .151+(.086 if not i and m>=count//3 else 0)
                    east(x,y+2.138,t,1.411,.063,.104 if stage>=6 else .164,CREAM,"transom")
                if i:
                    for u in (-.188,.013):
                        front(u*w,y+2.356,.142,w*.119,.073,.085,CREAM,"transom")
                        for sign in (-1,1):front((u+sign*.026)*w,y+.826,.165,.075,2.053,.052,CREAM,"mullion")
        for i in range(n):
            y=base+i*pitch
            for u in (-.188,.013,.342):
                if stage>=3 and not i and u!=.013:
                    pane(front,u*w,y+.069,2.079,2.496)
                    if stage>=6 and u<0:
                        for sign in (-1,1):
                            front(u*w+sign*.504,y+.082,.128,.071,2.451,.071,CREAM,"mullion")
                else:pane(front,u*w,y+.841,w*.119 if u<.1 else 1.432,1.997)
            if stage>=3:
                for a in (() if stage>=5 and i else (.69,1.746)):
                    front(-.426*w,y+a,-.094*d+.051,1.419,.714,.147,"#946841","shutter")
            g=f.offset(.496*w,.138*d,math.pi/2)
            count=round(.599*d/2.611)
            for k in range(count):
                pane(g,.599*d*((k+.5)/count-.5),y+.419,1.379,2.121,
                     .086 if stage>=3 and not i and k>=count//3 else 0)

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
    h=n*{V:2.646,C:3.568,B:4.607,S:3.061,K:3.344}[number]
    r=max(w,d)*.31+8
    views=[[0,1.616,-d/2-r,180,4,50],[w/2+r,2,0,-90,5,49],
           [.222*w,h+13,.436*d+11,-18,-38,57],[-.244*w,h+12,-.479*d-12,153,-34,54]]
    if number==B:views[:2]=[[-35,h*.45,0,90,3,33],[-10,h-2.242,-8,129,4,38]]
    if number==S:views[1]=[-w/2-r,1.741,0,90,4,47]
    if number==C:views[0]=[0,2,d/2+12,0,9,47]
    return views
