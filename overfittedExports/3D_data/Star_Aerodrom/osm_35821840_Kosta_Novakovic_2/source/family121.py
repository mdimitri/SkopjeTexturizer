"""Star Aerodrom 121. Kosta Novakovic in local metric coordinates."""
import math

K14,K4,K2,K6,K12=39301482,35821860,35821840,35821853,39301483
PLANS={K14:("osm_39301482",29.02,29.06,9,31.61),K4:("osm_35821860",32.01,15.29,2,31.99),
       K2:("osm_35821840",31.76,14.33,2,31.89),K6:("osm_35821853",30.24,14.29,2,31.98),
       K12:("osm_39301483",31.21,14.52,2,31.91)}
LABELS={K14:"Kosta Novakovic 14",K4:"Kosta Novakovic 4",K2:"Kosta Novakovic 2",
        K6:"Kosta Novakovic 6",K12:"Kosta Novakovic 12"}
LIMITS={K14:((22,48),(22,49),(4,15)),K4:((19,52),(11,19),(1,4)),K2:((21,49),(12,23),(2,3)),
        K6:((19,50),(11,21),(1,4)),K12:((21,55),(11,21),(1,4))}
VIEWS={K14:[3,6,2],K4:[0,9,4],K2:[3,9,1],K6:[3,4,8],K12:[1,8,7]}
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
        raise ValueError("outside family 121 limits")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    pitch=P if number==K14 else 3.385
    base=.875 if number==K14 else .287
    wall={K14:CREAM,K2:"#e2e4e6",K4:"#d0bfaa",K6:"#d4bea3",K12:"#e2d4c3"}[number]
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

    def balcony(face,u,y,bay):
        lip=1.094
        face(u,y-.203,.553,bay-.014,.224,1.321,PALE,"slab")
        face(u,y,.041,bay-.044,pitch-.182,.146,"#ac5346","field")
        pane(face,u,y+.084,bay*.657,2.184,.113,COCOA)
        face(u,y+pitch-.19,.533,bay-.019,.172,1.31,CREAM,"soffit")
        for side in (-1,1):
            x=u+side*(bay*.5-.077)
            if stage>=6:
                for k in range(6):face(x,y,.089+k*.198,.041,1.071,.041,DARK,"picket")
                for t in (.068,1.04):face(x,y+t,.552,.071,.082,1.122,DARK,"return")
            else:face(x,y,.556,.086,1.094,1.103,DARK,"side guard")
        for z in (.068,1.04):face(u,y+z,lip,bay-.087,.082,.077,DARK,"rail")
        posts=round(bay/.215)
        for i in range(posts):
            face(u+bay*((i+.5)/posts-.5),y+.056,lip,.037,1.012,.045,DARK,"post")

    def condenser(f,x,y,t):
        f(x,y,t+.163,.773,.571,.377,PALE,"condenser")
        f(x-.107,y+.051,t+.356,.442,.456,.036,"#7f7974","grille")
        for sign in (-1,1):
            f(x+sign*.278,y-.051,t+.155,.056,.073,.399,STONE,"bracket")

    def adapt(f,u,y,t,L,seed):
        if not changes:return
        if seed%15<3*changes:
            b=.287+.357*(seed%4)
            f(u,y+1.481-b,t+.134,L+.027,b,.064,PALE if seed%3 else CREAM,"blind")
        if seed%13<changes and number in (K14,K2):
            condenser(f,u+L*.228,y-.668,t)

    def gable_detail(g,L,rise,y):
        m=round(d/.229)
        for k in range(m):
            x=d*((k+.5)/m-.5)
            b=rise*(1-abs(x)/L)
            g(x,h-.41,.028,.026,b+.527,.052,"#503f37","board joint")
        for sign in (-1,1):
            def p(x,t):return g.point(sign*x,y+rise*(1-x/L)+t,.062)
            quad(p(0,-.078),p(L,-.078),p(L,.063),p(0,.063),CREAM if number==K12 else DARK)

    def detail(f,j,L):
        if j%2:
            if number==K2:
                sign=1 if j==1 else -1
                f(sign*.128*d,.108,.086,.099,h,.192,STONE,"downpipe")
                if changes:
                    for m,x in enumerate((-.112,.181,-.419)):
                        if m>=changes+1:continue
                        condenser(f,sign*x*d,h-(1.281 if m<2 else 4.26),.023)
                return
            f(0,pitch+.223,.089,L,.044,.048,"#8a7567","joint")
            x=.435*L if number!=K12 else .328*L
            f(x,.116,.147,.122,h-.342,.126,STONE,"downpipe")
            if number==K12 and j==3:
                f(0,.043,.194,1.284,2.528,.116,DARK,"portal")
                pane(f,0,.244,1.211,2.134,.221,COCOA)
                for k in range(10):f((k-4.5)*.117,.151,.387,.025,2.329,.078,DARK,"bars")
                for k in range(12):f(0,.289+.187*k,.397,1.292,.028,.067,DARK,"bars")
                for i in (-1,1):f(-2.656+i*.521,.284,.111,.584,.697,.103,STONE,"hatch")
            elif number==K6 or number==K12:
                for k in range(7):f((k-3)*.188,1.116,.306,.031,1.546,.074,DARK,"bars")
                for y in (1.223,2.428):f(0,y,.294,1.306,.041,.086,DARK,"rail")
            if number==K4 and j==3:
                for i in range(n):
                    f(0,base+i*pitch+.818,.211,1.347,1.527,.215,"#302b28","reveal")
                    f(-.322,base+i*pitch+.822,.337,.617,1.499,.066,"#525451","pane","clear")
                    f(0,base+i*pitch+.82,.334,.058,1.52,.077,STONE,"frame")
        else:
            for x in (-L/2+.299,L/2-.299):
                f(x,.113,.062,.141,h-.045,.173,STONE,"downpipe")
                f(x,h-.127,.249,.144,.171,.41,STONE,"elbow")
            if number!=K2:
                f(0,pitch+.167,.074,L,.144,.19,"#a6907c","belt")

    def garage(f,L):
        u=-L/2+L*.132
        size=.249*L
        f(u,.098,-w*.132,size,3.239,.167,DARK,"garage")
        for i in range(10):f(u,.213+i*.273,-w*.132+.097,size,.047,.061,STONE,"shutter")
        for sign in (-1,1):
            x=u+sign*size*.5
            f(x,0,-.062*w,.188,3.419,w*.14,STONE,"jamb")
            f(x,0,2.446,.164,.649,4.92,STONE,"cheek")
            for i in range(8):f(x,.137,.272+i*.595,.197,.47,.248,GOLD if i%2 else DARK,"stripe")
        f(u,3.365,-.062*w,size,.416,w*.142,PALE,"beam")

    def slope(f,x,y,v,z,b,s):
        p=f.point
        # A narrow hollow-looking section with two visible faces at grazing angles.
        for sign in (-1,1):
            t=z+sign*.031
            quad(p(x,y,t),p(x+v,y-s,t),p(x+v,y-s+b,t),p(x,y+b,t),"#434952")
            quad(p(x,y,t),p(x,y+b,t),p(x+v,y-s+b,t),p(x+v,y-s,t),"#434952")
        for e in (0,b):
            quad(p(x,y+e,z-.031),p(x,y+e,z+.031),p(x+v,y-s+e,z+.031),p(x+v,y-s+e,z-.031),"#434952")

    def escape(face,j):
        sign=1 if j==1 else -1
        steel="#434952"
        u=sign*.056*d
        run=min(5.632,d*.5-.541)
        for i in range(1,n):
            y=base+i*pitch
            height=y if i==1 else pitch
            x0=u-sign*.954
            if stage>=5 and i>1:
                face(x0-sign*run/2,y-height-.167,1.996,run+1.362,.163,1.383,steel,"walkway")
                face(x0-sign*run/2,y-height+.989,2.638,run+1.362,.074,.074,steel,"rail")
                for k in range(7):face(x0-sign*(k/6)*run,y-height-.129,2.638,.072,1.161,.072,steel,"post")
            face(u,y-.182,.682,1.934,.177,1.433,steel,"landing")
            if stage>=6:
                face(u+sign*.872,0,1.317,.086,y-.146,.088,steel,"support")
                face(u,base+i*pitch+.903,.188,.064,.431,.091,PALE,"pull")
            for x in (u+sign*.896,x0):
                face(x,y-.188,1.334,.066,1.302,.069,steel,"post")
            for t in (.38,.733,1.085):
                face(u,y+t,1.334,1.842,.053,.064,steel,"rail")
                face(u+sign*.905,y+t,.662,.071,.053,1.404,steel,"return")
            count=round(height/.184)
            for k in range(count):
                x=x0-sign*run*(k+.5)/count
                h0=y-height*(k+1)/count
                if stage>=5:h0+=.088
                face(x,h0-.053,.695,run/count+.012,.071,1.317,steel,"tread")
                if k%4==0 or k==count-1:
                    face(x,h0-.081,1.329,.064,1.282 if stage>=6 else 1.251,.063,steel,"post")
            for z in (.125,1.329):
                for b in ((-.18,.38,.733,1.085) if z>1 else (-.18,)):
                    if stage>=5:
                        slope(face,x0,y+b+(.177 if stage<6 else .028 if b<0 else 0),-sign*run,z,.189 if b<0 else .058,height)
                        continue
                    def p(k,dy):return face.point(x0-sign*run*k,y-height*k+b+dy,z)
                    quad(p(0,0),p(1,0),p(1,.181 if b<0 else .058),p(0,.181 if b<0 else .058),steel)

    def link(f):
        gap=18.177-d/2-.133
        length=.217*w
        x=-.107*w
        z=-d/2-gap*.5
        f(x,0,z,length,3.127,gap,STONE,"link")
        f(x,3.119,z,length+.322,.27,gap+.133,PALE,"canopy")
        for sign in (-1,1):
            face=f.offset(x+sign*.5*length,z,sign*math.pi/2)
            count=max(3,round(gap/2.187))
            bay=gap/count
            for i in range(count):
                u=(i+.5-count/2)*bay
                if i==count//2:entrance(face,u,bay,DARK)
                else:pane(face,u,.14,bay-.137,2.449,0,STONE)
                face(u,2.693,.079,bay,.376,.174,"#527078","band")

    def tower(f):
        H=base+pitch
        for x,z,L,D in ((.074,-.15,1,.54),(-.176,.35,.5,.46)):
            if stage>=5 and z>0:
                f(-.242*w,0,z*d,w*.368,H,D*d,PALE,"plinth")
                f(.008*w,0,.291*d,.132*w,H,.342*d,PALE,"plinth")
            else:f(x*w,0,z*d,w*L,H,D*d,PALE,"plinth")
            f(x*w,H,z*d,w*L,h-H,D*d,wall)
            f(x*w,h,z*d,w*L,.148,D*d,STONE,"eaves")
        # Six exposed planes with clockwise local x and outward local z.
        for j,(x,z,L,theta) in enumerate(((-.176,.58,.5*w,0),(.074,.35,.46*d,1),
                (.324,.12,.5*w,0),(.574,-.15,.54*d,1),(.074,-.42,w,2),(-.426,.08,d,3))):
            face=f.offset(x*w,z*d,theta*math.pi/2)
            if stage>=5 and j==1:garage(face,L)
            count=max(5,round(L/2.888))
            bay=L/count
            for a in range(count):
                u=bay*(a+.5-count/2)
                color=wall
                if j>=4 and abs(u)<L*.181:color="#969598"
                if j>=4 and a==1:color="#c67875"
                t=.221 if color==wall else .443
                if stage>=6 and j==1:
                    if a==0 or a==count-1:
                        for i in range(1,n):
                            y=base+i*pitch
                            balcony(face,u,y,bay)
                            if i==n-1 or (changes and (i+2*a)%7<changes):
                                face(u,y+1.079,1.035,bay-.173,1.608,.079,"#5b839d","pane","clear")
                                face(u,y+1.041,1.076,.071,1.682,.081,PALE,"mullion")
                        if a==count-1:
                            pane(face,u,1.086,bay*.425,1.441)
                        continue
                    face(u,H,.152,bay-.014,h-H,.334,CREAM,"field")
                    for i in range(1,n):
                        y=base+i*pitch
                        if a==count//2:
                            pane(face,u,y+.588,.662,1.967,.319)
                        else:
                            pane(face,u,y+.897,1.063,.849,.319)
                            if changes and i%3<changes:condenser(face,u+.221,y+.197,.319)
                elif stage>=3 and ((j>=4 and min(a,count-1-a)==2) or
                        (j in (0,3) and min(a,count-1-a)==0) or
                        (j in (1,2) and min(a,count-1-a)==1)):
                    for i in range(1,n):
                        y=base+i*pitch
                        balcony(face,u,y,bay)
                        if stage>=5 and changes:
                            seed=i*31+j*19+a*23+i*a
                            if seed%15<changes:
                                pane(face,u,y+1.078,bay-.208,1.55,.964,STONE)
                            elif seed%11<changes:
                                face(u,y+pitch-.375,.986,bay-.077,.222,.541,COCOA,"awning")
                            if seed%9<changes:
                                face(u+.107,y+.906,1.187,.877,.192,.191,COCOA,"planter")
                else:
                    face(u,H,t/2-.022,bay-.014,h-H,t+.044,color,"field")
                    for i in range(1,n):
                        width=min(bay*.453,1.3)
                        y=base+i*pitch+.895
                        pane(face,u,y,width,1.37,t)
                        if stage>=5:adapt(face,u,y-.094,t,width,i*37+a*11+j*103+a*i)
                if stage>=5:
                    if j==1 and (a+.5)*bay<L*.26:continue
                    if j<4:
                        for k in range(8):face(u,.176+k*.441,.037,bay,.047,.094,STONE,"joint")
                    else:
                        face(u,H-.974,.113,bay,.076,.106,DARK,"transom")
                        face(u,H-.107,.077,bay,.133,.216,PALE,"lintel")
                if stage>=6 and j==3 and a in (1,2):
                    face(u,.348,.079,bay-.241,2.88,.166,STONE,"louver")
                    for k in range(17):face(u,.402+.166*k,.174,bay-.332,.057,.091,PALE,"slat")
                elif stage>=3 and ((j==1 and a==count//2) or (j==5 and a==count//2)):
                    entrance(face,u,bay,DARK)
                elif j>=4:pane(face,u,.084,bay-.201,H-.311,0,DARK)
                else:pane(face,u,1.076,bay*.42,1.47)

    def hall(f):
        if stage>=3 and number==K4:link(f)
        f(0,0,0,w,h,d,wall)
        f(0,h,0,w,.133,d,STONE,"eaves")
        for face,j,L in faces(f,w,d):
            face(0,0,.014,L,.361,.088,STONE,"base")
            if stage>=5:detail(face,j,L)
            if j%2:
                if number==K2:
                    if stage>=3:
                        escape(face,j)
                        if j==1:entrance(face,.265*L,2.202,CREAM)
                    face(0,pitch+.151,.012,L,.149,.087,CREAM,"belt")
                    for i in range(n):
                        face((1 if j==1 else -1)*.056*d,base+i*pitch,.083,1.219,2.184,.195,"#63717b","door")
                    continue
                if stage>=3 and j==1 and number in (K12,K6):
                    x=-2.251 if number==K12 else 2.533
                    face(x,.109,.131,1.477,2.378,.169,COCOA,"door")
                    face(x,2.431,.273,1.714,.146,.551,STONE,"lintel")
                panel={K4:"#cbbaa0",K12:"#c8a980",K6:"#935f4c"}[number]
                face(0,.229,.027,L-.024,h-.242,.097,CREAM if number==K4 else wall,"render")
                if number==K12:face(0,.302,.073,L,pitch-.218,.11,CREAM,"finish")
                face(0,.104,.096,1.522,h-.109,.122,panel,"infill")
                for i in range(n):
                    y=base+i*pitch
                    pane(face,0,y+.868,1.222,.748 if number==K12 and j==3 and i else 1.423,.142,COCOA)
                continue
            count=max(3,round(w/{K2:4.67,K4:3.556,K6:3.921,K12:3.95}[number]))
            bay=w/count
            for a in range(count):
                u=bay*(a+.5-count/2)
                for i in range(n):
                    if stage>=3 and not i:
                        if number==K4 and j==2 and abs(u-.107*w)<.109*w+1.168:continue
                        if number in (K12,K6) and j==0 and a==count//2:
                            entrance(face,u,bay*.615,COCOA)
                            continue
                    width=min(2.1,bay*.55)
                    if stage>=5:
                        v=1.393 if number==K2 else width
                        y=base+i*pitch+.893
                        adapt(face,u,y+.111,.021,v,a*29+j*41+i*23+number%97)
                        face(u,y-.074,.116,v+.23,.088,.276,PALE,"sill")
                        if number!=K2:
                            for sign in (-1,1):
                                face(u+sign*.243*v,y,.151,.062,1.606,.061,COCOA,"mullion")
                    pane(face,u,base+i*pitch+.893,1.393 if number==K2 else width,1.605,.021,
                         CREAM if number==K2 else COCOA)

    def tower_roof(f):
        y=h+.147
        r=min(w,d)*.062
        steel="#a19896"
        def p(x,z,dy=0):return f.point(w*x,y+dy,d*z)
        a,b,c=p(-.431,-.43),p(.581,-.43),p(-.431,.587)
        u,v,t=p(-.191,-.198,r),p(.417,-.198,r),p(-.191,.408,r)
        quad(a,u,v,b,steel)
        quad(c,t,u,a,steel)
        e,g=p(.58,-.061),p(-.056,.58)
        tri(b,v,e,steel)
        tri(c,g,t,steel)
        quad(u,t,p(-.145,.416,r),p(-.145,-.143,r),PALE)
        quad(u,p(-.145,-.143,r),p(.431,-.143,r),v,PALE)
        tri(v,p(.431,-.143,r),e,PALE)
        tri(t,g,p(-.145,.416,r),PALE)
        tri(e,p(.431,-.143,r),p(.431,-.143),STONE)
        tri(g,p(-.145,.416),p(-.145,.416,r),STONE)
        # Attic partitions at the inward edge of each roof pitch.
        f(.114*w,y,-.172*d,.623*w,r,.056*d,STONE,"attic")
        f(-.168*w,y,.134*d,.05*w,r,.558*d,STONE,"attic")
        for x,z,L,D in ((-.055,-.052,.199,.177),(.469,.019,.138,.136),(-.097,.489,.144,.123)):
            f(w*x,y,d*z,w*L,r*.824,d*D,STONE,"landing")
            f(w*x,y+r*.792,d*z,w*L+.235,.146,d*D+.218,"#c6bdb2","cap")
        for j in (0,1):
            count=max(5,round((w if j==0 else d)*.624/2.278))
            for a in range(count):
                x=-.159+.573*(a+.5)/count
                z=-.181 if a%3 else -.121
                u,v=(x*w,z*d) if j==0 else (z*w,x*d)
                f(u,y,v,.491,r+.362,.422,STONE,"flue")
                f(u,y+r+.32,v,.569,.155,.557,DARK,"vent")
                f(u,y+r+.458,v,.618,.081,.592,PALE,"cap")
        for u,v,span in ((-.176,.578,.5),(.324,.119,.5),(.074,-.419,1)):
            f(u*w,y,v*d,span*w,.268,.192,PALE,"curb")
        for u,v,span in ((.074,.35,.46),(.574,-.15,.54),(-.426,.08,1)):
            f(u*w,y,v*d,.199,.268,span*d,PALE,"curb")

    def hall_roof(f):
        hip=number==K2
        rise=min(3.008,{K2:.24,K4:.144,K6:.157,K12:.122}[number]*d)
        y=h+.139
        e=.807 if hip else .421
        paint={K2:"#aa6651",K4:"#98847a",K6:"#cbbfb2",K12:"#cbbdb2"}[number]
        f(0,h+.053,0,w+2*e,.101,d+2*e,PALE,"soffit")
        roof_field(f,w+2*e,d+2*e,y,rise,paint,.462*d if hip else 0)
        if hip:
            x,z=.348*w,.224*d
            f(x,y,z,.523,rise*.956,.642,STONE,"flue")
            f(x,y+rise*.931,z,.642,.188,.769,DARK,"cap")
            g=f.offset(w/2,.265*-d,math.pi/2)
            g(0,2.875,.843,3.257,.118,1.862,CREAM,"soffit")
            roof_field(g.offset(0,.841),3.292,1.942,2.993,.544,paint,.664)
        else:
            for sign in (-1,1):
                g=f.offset(sign*(w/2+e),0,sign*math.pi/2)
                paint=COCOA if number==K4 else "#72513f" if number==K6 else "#814e36"
                g(0,h-.427,-e*.49,d,.572,e+.051,paint,"fascia")
                L=d/2+e
                if stage>=5:gable_detail(g,L,rise,y)
                tri(g.point(-L,y,.009),g.point(L,y,.009),g.point(0,y+rise,.009),paint)
        for sign in (-1,1):
            f(0,h+.091,sign*(d/2+e),w+2*e,.157,.128,DARK,"gutter")

    def structure(f):
        if number==K14:tower(f)
        else:hall(f)
        if stage>=4:
            if number==K14:tower_roof(f)
            else:hall_roof(f)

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
    x,z,yaw={K14:(.211*w,-d/2-13,180),K2:(w/2+17,0,-90),K4:(-.39*w,-d/2-8,157),
             K6:(-w/2-15,0,90),K12:(w/2+15,0,-90)}[number]
    h=n*(P if number==K14 else 3.385)
    return [[x,2.185,z,yaw,5,49],
            [-.16*w,h*.546,d/2+12,0,1,39],
            [w*.19,h+12,d*.5+14,-26,-38,57],
            [-w*.32,h+11,-d*.5-13,151,-33,58]]
