"""Star Aerodrom 124. Exterior studies in metres."""
import math

K8,V1,V6,V16,V12,B2=35821909,174464026,38002605,38001269,38002602,38001272
PLANS={K8:("osm_35821909",32.54,14.51,2,31.97),V1:("osm_174464026",58.92,83.17,9,39.32),
       V6:("osm_38002605",73.95,18.65,6,-50.76),V16:("osm_38001269",73.65,16.28,5,-49.25),
       V12:("osm_38002602",74.98,15.33,6,-50.73),B2:("osm_38001272",32.29,25.96,16,40.04)}
LABELS={K8:"Kosta Novakovic 8",V1:"Vladimir Komarov 1",V6:"Vladimir Komarov 6",
        V16:"Vladimir Komarov 16",V12:"Vladimir Komarov 12",B2:"Bojmija 2"}
LIMITS={K8:((21,49),(11,19),(1,4)),V1:((48,96),(61,121),(5,15)),V6:((44,123),(13,28),(4,11)),
        V16:((44,119),(12,26),(3,10)),V12:((44,121),(12,24),(4,11)),B2:((25,51),(20,38),(7,23))}
VIEWS={K8:[7,3,9],V1:[1,5,12],V6:[10,6,0],V16:[6,1,2],V12:[13,4,6],B2:[1,0,11]}
CREAM,PALE,BLUE,DARK,GLASS="#ede9df","#d7cabb","#64818a","#434044","#64737d"
SAND,COCOA,STONE,BRICK,GOLD="#d6b89a","#745141","#ada195","#a95449","#d09634"
P=2.903

def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w=W if width is None else width
    d=D if depth is None else depth
    n=N if levels is None else levels
    if not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number]))
            and n==int(n) and changes in range(5) and stage in range(1,7)):
        raise ValueError("outside family 124 limits")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    pitch=3.385 if number==K8 else P
    base={K8:.287,V1:.817,B2:.945,V6:1.101,V12:1.217,V16:1.161}[number]
    wall={K8:CREAM,V1:"#c6a579",V6:"#d4bea3",V16:"#ddd5ca",V12:"#e0dcd2",B2:"#e2d4c3"}[number]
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

    def balcony(g,x,y,L,paint,tall=False):
        lip={V12:1.324,V16:1.103,V6:.981,V1:1.478,B2:1.028}[number]
        if stage>=5:adapt(g,x,y,L,lip)
        g(x,y-.162,lip*.46,L,.188,lip+.203,PALE,"slab")
        g(x,y+pitch-.159,lip*.46,L,.162,lip+.208,PALE,"soffit")
        pane(g,x,y+.095,L*.675,2.214,.02,COCOA if number==V1 else CREAM)
        if number==V1:
            # Faceted horizontal curve built from short lengths of parapet.
            for k in range(8):
                a=(k/8-.5)*L
                b=a+L/8
                def z(v):return lip+.277*(1-(v/L*2)**2)
                m=g.offset(x+(a+b)*.5,(z(a)+z(b))*.5,math.atan2(z(a)-z(b),b-a))
                length=math.hypot(b-a,z(a)-z(b))
                m(0,y-.139,0,length+.021,1.171,.187,paint,"curved guard")
                m(0,y-.161,-.193,length+.03,.191,.499,paint,"slab")
        else:
            g(x,y,lip-.049,L-.034,.991,.139,paint,"guard")
            g(x,y+.981,lip-.055,L-.039,.081,.099,DARK,"rail")
        for sign in (-1,1):
            u=x+sign*(L*.5-.064)
            g(u,y,lip*.49,.125,1.015,lip,paint,"return")
            if tall:g(u,y,lip*.291,.111,pitch-.149,lip*.591,wall,"reveal")

    def shop(g,u,span):
        g(u,.04,.021,span,3.456,.121,STONE,"shop")
        pane(g,u,.169,span-.194,2.551,.077,DARK)
        g(u,2.154,.218,span-.101,.083,.061,PALE,"transom")
        g(u,2.813,.168,span,.441,.398,COCOA,"band")

    def core(g,x,L,top):
        tone="#7399b1" if number==V12 else "#ae7359" if number==V6 else "#aaa29b"
        g(x,0,.056,L,top,.137,tone,"stair")
        entrance(g.offset(0,.122),x,min(2.222,L-.077),PALE)
        for i in range(1,round((top-base)/pitch)):
            pane(g,x,base+(i-.036)*pitch,L*.822,1.391,.12)
        for sign in (-1,1):g(x+sign*(L*.5-.044),0,.193,.151,top,.436,tone,"reveal")

    def ochre(g,j,L,index):
        sections=max(1,round(L/18.424))
        if j==1:sections=1
        span=L/sections
        for k in range(sections):
            u=(k+.5-sections/2)*span
            shaft=(index==0 and j==0 or index==1 and j==2)
            cells=max(4,2*round(span/6.261))
            step=span/cells
            for a in range(cells):
                x=u+(a+.5-cells/2)*step
                if shaft and a in (cells//2-1,cells//2):
                    if a==cells//2:
                        reach=min(2.763,L*.088)
                        g(u,0,reach*.477,1.716*step,h+.938,reach*1.014,"#c4a16c","shaft")
                        g(u,h+.878,reach*.477,1.799*step,.256,reach+.341,PALE,"cap")
                        face=g.offset(u,reach*.984)
                        if stage>=6:
                            for sign in (-1,1):
                                face(sign*.706*step,0,.149,.153,h+.83,.317,SAND,"jamb")
                            face(0,h+.279,.137,step*1.521,.129,.412,PALE,"lintel")
                        entrance(face,0,step*1.127,COCOA)
                        for i in range(1,n):
                            y=base+i*pitch
                            pane(face,0,y,1.331*step,pitch-.106,.03,COCOA)
                            if stage>=5:
                                for sign in (-1,1):face(sign*.344*step,y,.164,.081,pitch,.086,PALE,"mullion")
                                face(0,y+1.316,.171,1.334*step,.069,.086,PALE,"transom")
                    continue
                active=(shaft and ((index==0 and ((k==0 and a==cells-1) or (k==1 and a==0))) or
                          index==1 and a in (0,cells-1))) or (not shaft and a in (1,cells-2))
                paint="#d5b667"
                if active:
                    for i in range(1,n):balcony(g,x,base+i*pitch,step-.031,paint)
                else:
                    t=.398 if a%2 else .144
                    g(x,base+pitch,t/2-.011,step-.024,pitch*(n-1),t+.022,wall,"field")
                    for i in range(1,n):
                        Y=base+i*pitch
                        if stage>=6 and a%3==0:
                            pane(g,x,Y+.793,1.114,1.49,t,COCOA)
                            resident(g,x,Y+.793,t,1.114,i)
                        else:
                            for sign in (-1,1):pane(g,x+.212*step*sign,Y+.895,.826,1.233,t,COCOA)
                        if stage>=6:g(x,Y+.106,t+.009,step,.057,.086,"#b58f68","joint")
                if j==1 or index==1 and j==0:
                    shop(g,x,step)
                    if stage>=5 and j==1:
                        g(x,2.625,.609,step,.126,1.231,"#994133","awning")
                        g(x,2.511,1.175,step,.167,.112,"#994133","valance")
                else:pane(g,x,1.1,step*.556,1.618)

    def tower_base(f,H):
        for sign in (-1,1):
            L=w*.339
            D=d*.262
            for face,j,span in faces(f.offset(sign*w*.314,d*.349),L,D):
                if j==2 or (j==3 and sign>0) or (j==1 and sign<0):continue
                count=max(2,round(span/2.721))
                for a in range(count):
                    u=span*((a+.5)/count-.5)
                    shop(face,u,span/count)
                    pane(face,u,H-2.214,span/count-.137,1.97,.027,PALE)
                face(0,H-2.357,.104,span,.178,.277,STONE,"belt")
        entrance(f.offset(0,d*.3885),.064*w,3.008,PALE)
        for g,j,L in faces(f,w*.676,d*.777):
            if j==0:continue
            count=max(3,round(L/3.3))
            for a in range(count):
                x=(a+.5-count/2)*L/count
                if j%2 and x*(2-j)<-.202*d:continue
                pane(g,x,.76,1.79,1.792)
                pane(g,x,4.522,1.953,1.684)

    def resident(g,x,y,t,L,i):
        if not changes:return
        key=(round(x*19)+i*31+round(y*11)+number+i*round(x))%149
        if key%19<changes*3:
            b=.287+.29*(key%4)
            g(x,y+1.398-b,t+.146,L+.025,b,.071,PALE if key%2 else CREAM,"blind")
        if key%13<changes*(3 if number==V6 else 1):
            u=x+L*.228
            g(u,y-.677,t+.166,.753,.531,.359,PALE,"condenser")
            g(u-.114,y-.645,t+.351,.421,.463,.049,"#847b76","grille")
            for sign in (-1,1):
                g(u+sign*.262,y-.738,t+.147,.061,.084,.381,DARK,"bracket")

    def adapt(g,x,y,L,lip):
        key=(round(x*31)+round(y*13)+number+round(x*y))%149
        if not changes:return
        if key%17<changes*(5 if number==V6 else 2):
            t=lip-.154
            pane(g,x,y+1.056,L-.194,1.585,t,PALE)
            for sign in (-1,1):
                g(x+sign*(L/2-.078),y+.994,lip*.481,.079,1.711,.892*lip,GLASS,"pane","clear")
        elif key%11<changes*2:
            g(x,y+2.457,lip*.571,L-.095,.086,lip*1.272,COCOA,"awning")
            g(x,y+2.338,lip*1.189,L-.104,.147,.105,
              "#416856" if number==V12 else PALE,"valance")
        if number in (V12,V16,B2) and key%9<changes:
            g(x+.135,y+.791,lip+.024,.887,.226,.221,COCOA,"planter")

    def girder(g,x,y,z,X,Y,paint):
        length=math.hypot(X-x,Y-y)
        a=(Y-y)*.023/length
        b=(x-X)*.023/length
        p=g.point
        quad(p(x-a,y-b,z),p(X-a,Y-b,z),p(X+a,Y+b,z),p(x+a,y+b,z),paint)
        quad(p(x+a,y+b,z-.006),p(X+a,Y+b,z-.006),p(X-a,Y-b,z-.006),p(x-a,y-b,z-.006),paint)

    def escape(g,L,H):
        steel="#75533e"
        run=.634*L
        t=1.667
        for sign in (-1,1):
            g(sign*L*.474,H,t,.089,h-H,.096,steel,"post")
        for i in range(2,n):
            y=base+i*pitch
            g(-.401*L,y-.137,.943,L*.198,.159,1.621,steel,"landing")
            for z in (.229,t):g(0,y-.137,z,L,.159,.229,steel,"beam")
            for k in range(4):
                x=(k/3-.5)*L*.952
                g(x,y,t,.063,1.073,.068,PALE,"post")
                if k<3:
                    for side in (-1,1):
                        girder(g,x,y+.556-.47*side,t,x+.317*L,y+.556+.47*side,PALE)
            for b in (.069,1.029):g(0,y+b,t,L,.063,.078,PALE,"rail")
            if i>=n-1:continue
            for sign in (-1,1):
                level=y+(.5*pitch if sign==-1 else 0)
                reach=.636 if sign==1 else 1.335
                for m in range(9):
                    u=sign*run*((m+.5)/9-.5)
                    g(u,level+(m+1)*pitch/18-.106,reach,run/9+.017,.109,.697,steel,"tread")
                    if m%4==0:g(u,level+(m+1)*pitch/18-.069,reach+.321,.057,.978,.062,steel,"post")
                for b in (.021,.967):
                    girder(g,-sign*run/2,level+b,reach+.319,sign*run/2,level+b+pitch/2,PALE)
            g(.404*L,y+pitch*.5-.109,.952,.196*L,.121,1.432,steel,"turn")

    def hall(f):
        f(0,0,0,w,h,d,wall)
        f(0,h,0,w,.128,d,STONE,"eaves")
        for g,j,L in faces(f,w,d):
            g(0,0,.027,L,.451,.084,STONE,"base")
            if stage>=3:
                g(0,h-.346,.022,L,.109,.106,PALE,"cornice")
                for x in (-L/2+.24,L/2-.24):g(x,0,.079,.114,h,.162,STONE,"downpipe")
                if j%2:
                    for m in (-1,0,1):
                        g(m*.226*L,h-.557+(.33 if m==0 else .19),.084,1.127,.254,.178,DARK,"vent")
                if stage>=5:
                    if j%2:
                        g(-L*.196,.054,.099,.441,.572,.146,DARK,"vent")
                        for i in range(n):
                            g(0,base+i*pitch+.866,.163,1.349,.077,.356,PALE,"sill")
                            if changes and i%3<changes:g(0,base+i*pitch+2.041,.146,1.253,.332,.069,SAND,"blind")
                    else:g(0,h+.046,.336,L,.149,.154,STONE,"gutter")
                if j==1 and (stage<5 or n>1):
                    g(0,base+pitch-.048,.167,.698,.479,.341,PALE,"condenser")
            if j%2:
                for i in range(n):
                    y=base+i*pitch+.931
                    pane(g,0,y,1.203,1.411)
                    if j==1 and i==0:
                        for sign in (-1,1):pane(g,sign*2.311,y,1.179,1.378)
                        if stage>=5:
                            g(-.382*d,.021,.063,1.474,2.426,.182,STONE,"frame")
                            g(-.382*d,.066,.123,1.291,2.281,.106,CREAM,"door")
                            g(-.382*d,.936,.196,.269,.069,.083,DARK,"pull")
                        else:entrance(g,-.382*d,1.381,PALE)
            else:
                count=round(w/3.637)
                for k in range(count):
                    u=w*((k+.5)/count-.5)
                    for i in range(n):
                        if j==0 and not i and abs(u+.113*w)<.113*w+.927:continue
                        pane(g,u,base+i*pitch+.928,1.581,1.473)

    def apartments(f):
        count=max(2,round(w/18.51))
        span=w/count
        H=h-pitch if number in (V6,V12) else h
        f(0,0,0,w,base,.784*d,STONE,"base")
        f(0,base,0,w,H-base,.784*d,wall)
        f(0,H,0,w,.184,.784*d,STONE,"eaves")
        for j in (0,2):
            g=f.offset(0,d*.392*(1-j),j*math.pi/2)
            for k in range(count):
                if number==V6 and count==4 and stage>=5:
                    edges=(-.5,-.233,.098,.283,.5)
                    idx=k if j==0 else count-1-k
                    span=(edges[idx+1]-edges[idx])*w
                    x=(edges[idx+1]+edges[idx])*w*.5*(1-j)
                else:x=(k+.5-count/2)*span
                side=k if j==0 else count-1-k
                t=.049*d
                if number==V6:t=d*(.049 if side==0 and j==2 else .106)
                if number==V16:t=d*(.102 if (side+j//2)%2==0 else .015)
                if stage>=6 and number==V6:
                    opening=min(2.946,.171*span)
                    back=g.offset(x,.013)
                    core(back,0,opening,H)
                    for q in (-1,1):
                        F=(.171*span-opening)/2
                        if F>.01:g(x+q*(opening+F)*.5,base,t*.5,F,H-base,t,wall,"reveal")
                        back(q*(opening/2-.117),.012,.224,.129,H-.042,.438,PALE,"trim")
                    for i in range(1,n-1):
                        back(0,base+i*pitch+.557,.285,opening-.201,.063,.071,PALE,"transom")
                elif stage>=3:core(g,x,span*.171,H)
                for sign in (-1,1):
                    u=x+sign*.293*span
                    supported=stage>=5 and number==V6 and j==0 and k==count-1 and sign==-1
                    bottom=(base+pitch if supported else base) if stage>=3 else .022
                    if supported:
                        for m in (-1,1):
                            g(u+span*.174*m,.001,t*.773,.33,bottom,.354,STONE,"support")
                        pane(g,u,base+.855,span*.216,1.438,0)
                        g(u,bottom-.223,t*.488,.414*span,.243,t+.064,STONE,"beam")
                    g(u,bottom,t*.5-.013,.414*span,H-bottom,t+.026,wall,"wing")
                    g(u,H,t*.5,.414*span,.193,t+.063,STONE,"eaves")
                    if stage>=3 and not supported:
                        g(u,.023,t*.313,.414*span,base,t*.632,PALE,"plinth")
                        for sign2 in (-1,1):g(u+sign2*span*.111,.401,t*.634,.763,.448,.076,DARK,"vent")
                    for i in range(n-int(H<h)):
                        if supported and i==0:continue
                        if stage>=5 and number==V6:
                            for q in range(5):
                                g(u,base+i*pitch+.133*q,t+.011,span*.412,.013 if stage>=6 else .021,.042,
                                  "#beac99" if stage>=6 else "#a79176","joint")
                            if stage>=6:
                                for q in (-1,1):
                                    g(u+span*.174*q,base+i*pitch,t+.011,.118,pitch,.131,PALE,"brick return")
                                g(u,base+i*pitch+.019,t+.042,span*.413,.083,.19,CREAM,"belt")
                        for a in (-1,1):
                            v=u+.095*span*a
                            active=(number==V12 and a==sign or number==V6 and sign==1 and a==1 or
                                    number==V16 and sign==a and (k+j//2)%2==0)
                            if active and stage>=3:
                                color={V12:"#7298b1",V6:wall,V16:"#cabfae"}[number]
                                balcony(g.offset(0,t),v,base+i*pitch,span*.182,color,number==V6)
                            else:
                                size=1.798 if stage<5 else min(2.597,span*(.161 if number==V6 else .131))
                                y=base+i*pitch+.815
                                pane(g,v,y,size,1.456,t)
                                if stage>=5:
                                    resident(g,v,y,t,size,i)
                                    g(v,y-.045,t+.122,size+.134,.067,.277,PALE,"sill")
                                    if number==V6:g(v-.237*size,y,t+.136,.065,1.457,.093,CREAM,"mullion")
        for sign in (-1,1):
            g=f.offset(sign*w/2,0,sign*math.pi/2)
            if stage>=5 and number==V16 and sign<0:
                g(.277*d,base,.266,d*.175,H-base,.566,STONE,"end bay")
                for i in range(n):pane(g,.277*d,base+i*pitch+.8,1.493,1.373,.551,PALE)
            g(0,.451,.031,d*.221,H-.451,.125,"#7598ae" if number==V12 else SAND,"field")
            for i in range(n-int(H<h)):
                for a in (-1,1):pane(g,.041*d*a,base+i*pitch+1.23,.554,.674,.091)
        if H<h:
            if stage>=3:
                for sign in (-1,1):
                    g=f.offset(0,sign*.374*d,0 if sign==1 else math.pi)
                    for a in range(count*4):
                        pane(g,w*.965*((a+.5)/(count*4)-.5),H+.883,w*.183/count,1.456)
            f(0,H,0,w-.931,pitch,.748*d,PALE,"attic")
            f(0,h,0,w-.853,.169,.762*d,STONE,"eaves")

    def elbow(f):
        # The parking area extends further into the mapped envelope than the roof.
        arms=((-.248*w,-.227*d,.839*d,.253*w,1),(.191*w,.187*d,.811*w,.187*d,0))
        for index,(x,z,L,D,turn) in enumerate(arms):
            local=f.offset(x,z,turn*math.pi/2)
            local(0,0,0,L,h,D,wall)
            local(0,h,0,L,.161,D,STONE,"eaves")
            for g,j,B in faces(local,L,D):
                if j==3:
                    if stage>=6:
                        Lend=.16*w if index==0 else .088*d
                        g=g.offset((-B+Lend)*.5 if index==0 else (B-Lend)*.5,0)
                        count=max(1,round(Lend/2.746))
                        for a in range(count):
                            u=Lend*((a+.5)/count-.5)
                            for i in range(n):pane(g,u,base+i*pitch+.814,1.147,1.449,.022,COCOA)
                    continue
                if index==0 and j==0:
                    B-=.181*d
                    g=g.offset(.0905*d,0)
                if stage>=3:
                    if index==1 and j==2:
                        B-=w*.093
                        g=g.offset(-w*.0465,0)
                    ochre(g,j,B,index)
                    continue
                count=max(3,round(B/3.168))
                for k in range(count):
                    u=B*((k+.5)/count-.5)
                    for i in range(n):pane(g,u,base+i*pitch+.832,1.36,1.473,0,COCOA)

    def tower(f):
        H=base+pitch*2
        f(0,0,0,w*.676,H,d*.777,STONE,"plinth")
        for sign in (-1,1):
            f(sign*w*.314,.014,d*.349,w*.339,H-.014,d*.262,PALE,"retail")
        if stage>=3:tower_base(f,H)
        if stage>=6:
            face=f.offset(0,d*.3885)
            face(0,H-.391,d*.015,.302*w,.348,.039*d,PALE,"beam")
            face(0,H-.582,d*.031,.257*w,.219,.138,STONE,"fascia")
            for x in (-.116,-.036):
                pane(face,x*w,1.608,1.082,.854,.017,PALE)
                for k in range(6):face(x*w+(k-2.5)*.177,1.574,.178,.034,.927,.095,DARK,"bar")
            for m in (-1,1):
                face(.081*w*m,3.682,.173,.794,.628,.386,CREAM,"condenser")
                face(.081*w*m,3.712,.379,.533,.521,.048,STONE,"grille")
            for sign in (-1,1):
                g=f.offset(sign*w*.314,.48*d)
                for m in (-1,1):
                    g(m*w*.155,0,.19,.298,H-.11,.428,STONE,"pier")
                g(0,3.494,.178,.339*w,.873,.38,PALE,"fascia")
                g(0,4.217,.276,.344*w,.163,.76,STONE,"trim")
            face(-.027*w,3.018,.046,.069,H-3.418,.099,DARK,"downpipe")
        if stage>=5:
            f(.314*w,2.895,.516*d,.344*w,.163,.099*d,PALE,"canopy")
            for sign in (-1,1):f((.314+.157*sign)*w,0,.554*d,.081,2.921,.082,PALE,"post")
        f(0,H,0,w*.693,h-H,d*.838,wall)
        f(0,h,0,w*.702,.198,d*.851,STONE,"eaves")
        for g,j,L in faces(f,w*.693,d*.838):
            count=max(7,round(L/2.805))
            if stage>=5 and j==0:count=count if count%2 else count+1
            for a in range(count):
                bay=L/count
                u=(a+.5-count/2)*bay
                solid=(j%2==0 and a in (0,count-1)) or j%2==1 and a==0
                paint="#ca9263" if a==0 and j%2==0 or a==count-1 and j%2 else wall
                t=.297 if a in (0,count-1) else .155
                if j%2 and a==count//2:paint=COCOA
                if stage>=3:
                    if j==0 and a in (count//2-1,count//2+1) or j==2 and a==2 or j%2 and a==count//2+1:
                        for i in range(2,n):balcony(g,u,base+i*pitch,bay-.033,PALE,True)
                        continue
                    if j==0 and a==count//2:
                        paint=COCOA
                        if stage>=5:escape(g,bay-.065,H)
                        if stage>=6:
                            for i in range(2,n):
                                g(-.28*bay,base+i*pitch,.18,1.056,2.067,.169,COCOA,"access")
                g(u,H,t/2-.022,bay,h-H,t+.044,paint,"field")
                if not solid:
                    for i in range(2,n):
                        pane(g,u,base+i*pitch+.825,1.287,1.447,t)
                        if stage>=5 and not(j==0 and a==count//2):resident(g,u,base+i*pitch+.825,t,1.287,i)

    def vent(g,x,z,y,r):
        g(x,y,z,.431,r,.437,STONE,"flue")
        g(x,y+r-.064,z,.519,.139,.528,DARK,"vent")
        g(x,y+r+.05,z,.603,.083,.614,PALE,"hood")

    def crown(g,x,z,W,D,y,r,paint):
        g(x,y,z,W,r,D,STONE,"attic")
        g(x,y+r-.044,z,W+.191,.173,D+.213,paint,"cap")
        for sign in (-1,1):
            g(x+sign*(W/2-.055),y+r+.069,z,.146,.299,D+.089,PALE,"curb")
            g(x,y+r+.069,z+sign*(D/2-.056),W,.299,.147,PALE,"curb")

    def roof_slab(f):
        count=round(w/18.51)
        span=w/count
        y=h+.186
        if number==V12:
            for i in range(count):
                u=span*(i+.5-count/2)
                paint="#ac5854" if i==round(.333*(count-1)) else "#a5a29a" if i==0 else "#bbb0a3"
                s=.866*d
                f(u,h+.117,0,span,.129,s,STONE,"eaves")
                roof_field(f.offset(u,0),span,s,y+.06,.106*d,paint,0)
                for q in (-1,1):vent(f,u+q*span*.191,q*.117*d,y,.116*d)
                f(u+span*.49,y,0,.136,.11*d,s*.411,STONE,"firewall")
            return
        colors=("#ad655b","#a9a8a4","#bcb9ac","#917e75","#d4cabe")
        for i in range(count*2):
            x=span*((i+.5)*.5-count/2)
            for sign in (-1,1):
                if number==V6:
                    k=((0,1,1,4,0,0,1,1),(4,1,3,2,4,4,1,2))[int(sign>0)][i%8]
                    depth=.47*d if i else .391*d
                    rise=.047*d if k in (1,3) else .076*d
                else:
                    k=((0,0,0,0,0,1,1,0),(0,0,3,0,0,4,4,0))[int(sign>0)][i%8]
                    depth=(.406 if (sign==-1 and i%3==1 or sign==1 and i in (0,1,count*2-1)) else .495)*d
                    rise=.097*d
                g=f.offset(x,0,0 if sign==1 else math.pi)
                length=span*.5
                a,b=-length/2,length/2
                p=g.point
                g(0,y-.078,depth/2,length,.114,depth,STONE,"eaves")
                quad(p(a,y+.036,depth),p(b,y+.036,depth),p(b,y+rise,0),p(a,y+rise,0),colors[k])
                for s in (a,b):tri(p(s,y+.036,0),p(s,y+.036,depth),p(s,y+rise,0),STONE)
                g(0,y+.024,0,length,rise,.129,STONE,"ridge")
                if i%2==0:vent(g,.143*span,.147*d,y,rise+.258)
            if number==V6 and i in (2,3,6):
                crown(f,x,-.036*d,.461*span,.219*d,y,1.464,colors[3])

    def roof_elbow(f):
        clay="#a86051"
        y=h+.16
        for turn,(x,z,L,D) in enumerate(((.191*w,.187*d,.811*w,.187*d),(-.248*w,-.227*d,.839*d,.253*w))):
            g=f.offset(x,z,turn*math.pi/2)
            count=max(2,round(L/18.931))
            module=L/count
            for i in range(count):
                u=module*(i+.5-count/2)
                m=g.offset(u,0)
                m(0,y-.038,0,module,.174,D+.668,STONE,"eaves")
                roof_field(m,module-.019,D+.664,y+.127,1.57 if i%2 else 1.692,clay,D*.276)
                sign=1 if turn else -1
                crown(g,u,sign*.383*D,.317*module,.367*D,y,1.873,"#978584")
                roof_field(m.offset(0,-sign*.412*D,math.pi/2),D*.445,module*.452,y+.126,1.377,clay,D*.178)
                for side in (-1,1):vent(g,u+side*.202*module,-sign*D*.121,y,1.936)

    def roof_tower(f):
        y=h+.193
        crown(f,-.235*w,.062*d,.229*w,.786*d,y,.465,"#918980")
        crown(f,.021*w,.021*d,.278*w,.811*d,y,1.048,"#716969")
        crown(f,.262*w,-.039*d,.229*w,.972*d,y,2.035,"#c0aa8c")
        for sign in (-1,1):
            crown(f,.252*w,sign*.23*d,w*.126,.123*d,y+2.118,.454,"#967d68")
            vent(f,.064*w,sign*.164*d,y+1.084,.959)
        for k in range(5):vent(f,-.038*w,d*(k-2)*.061,y+1.051,.647)

    def structure(f):
        if number==K8:hall(f)
        elif number==V1:elbow(f)
        elif number==B2:tower(f)
        else:apartments(f)
        if stage>=4:
            if number==K8:roof_field(f,w+.794,d+.769,h+.123,d*.128,'#aca39a',0)
            elif number==V1:roof_elbow(f)
            elif number==B2:roof_tower(f)
            else:roof_slab(f)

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
    x,z,yaw={K8:(w/2+17,0,-90),V1:(.133*w,-.227*d,-90),V6:(-.108*w,d/2+13,0),
             V16:(-.368*w,d/2+13,0),V12:(-.368*w,d/2+13,0),B2:(0,d/2+19,0)}[number]
    h=n*(3.385 if number==K8 else P)
    return [[x,2.185,z,yaw,5,49],
            [-.069*w,h*.546,d/2+12,0,1,39] if number!=V1 else [x,h*.625,z-8,yaw,1,45],
            [w*.19,h+12,d*.5+14,-26,-38,57],
            [-w*.32,h+11,-d*.5-13,151,-33,58]]
