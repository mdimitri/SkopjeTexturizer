"""Star Aerodrom 130. Exterior studies in metres."""
import math

P10,KG,K1,S12,S16,B6,G=284663622,284742232,35821830,35822062,651196656,38001274,1451078841
PLANS={P10:("osm_284663622",30.84,28.18,9,30),KG:("osm_284742232",43.47,29.28,1,27.79),
       K1:("osm_35821830",24.49,21.51,10,33.05),S12:("osm_35822062",22.96,23.77,17,32.96),
       S16:("osm_651196656",22.96,23.77,21,32.96),B6:("osm_38001274",24.51,21.92,16,39.42),
       G:("osm_1451078841",50.59,9.03,1,-47.6)}
LABELS={P10:"Pandil Siskov 10",KG:"Kindergarten",K1:"Kosta Novakovic 1A",
        S12:"Metodija Satorov Sarlo 12",S16:"Metodija Satorov Sarlo 16",B6:"Bojmija 6",G:"Garages"}
LIMITS={P10:((23,52),(21,43),(5,14)),KG:((29,75),(21,47),(1,2)),K1:((19,43),(17,37),(5,16)),
        S12:((18,38),(19,39),(7,25)),S16:((18,38),(19,39),(7,26)),B6:((19,39),(17,35),(7,24)),
        G:((23,86),(6,12),(1,1))}
VIEWS={P10:[7,6,5],KG:[2,5,4],K1:[7,6,0],S12:[1,2,8],S16:[3,7,5],B6:[5,2,11],G:[9,4,0]}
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
        raise ValueError("outside family 130 limits")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    pitch={KG:3.573,G:2.493}.get(number,P)
    base={KG:.395,G:.103,P10:.765,K1:.737,B6:.854,S12:.762,S16:.782}[number]
    wall={P10:"#c98f64",KG:"#e8cea3",G:"#cbc1ab",K1:CREAM,B6:"#d6c5b3",S12:"#c5b8a7",S16:"#d2c8bc"}[number]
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

    def adapt(g,x,y,L,curve):
        key=(round(y*29)+round(x*17)+round(x*y)+number)%173
        if not changes:return
        if key%13<(2 if number in (S16,S12) else 1)*changes:
            if curve:
                t=.412
                if stage>=6:
                    for side in (-1,1):
                        m=g.offset(x+side*L*.492,t*.485,side*math.pi/2)
                        m(0,y+.868,0,t+.061,1.874,.081,GLASS,"pane","clear")
                        m(-side*t*.48,y+.844,.034,.064,1.983,.082,PALE,"mullion")
                for i in range(8):
                    def v(a):return x+.492*L*math.sin(a),t+1.099*math.cos(a)
                    u,z=v((i/8-.5)*math.pi)
                    U,Z=v(((i+1)/8-.5)*math.pi)
                    m=g.offset((u+U)/2,(z+Z)/2,math.atan2(z-Z,U-u))
                    m(0,y+.868,0,math.hypot(U-u,Z-z)+.014,1.874,.081,GLASS,"pane","clear")
                    m(0,y+.844,.034,.064,1.983,.082,PALE,"mullion")
            else:pane(g,x,y+1.051,L-.283,1.574,.972)
        elif key%11<changes:
            g(x,y+2.529,.535,L-.114,.133,1.221,COCOA,"awning")
            g(x,y+2.413,1.079,L-.107,.154,.118,PALE,"valance")

    def balcony(g,x,y,L,round_end):
        if stage>=5:adapt(g,x,y,L,round_end)
        lip=1.177
        metal=DARK if number in (S16,B6) else CREAM
        guard=PALE if number!=K1 else CREAM
        pane(g,x,y+.094,L*.736,2.19,.015,CREAM)
        if round_end:
            t=.412
            if stage>=6:
                for side in (-1,1):
                    m=g.offset(x+side*L*.49,t*.485,side*math.pi/2)
                    low=.903 if number in (S12,S16) else .118
                    m(0,y-.167,0,t+.055,low+.196,.114,guard,"parapet")
                    m(0,y+1.018,0,t+.053,.064,.071,metal,"rail")
                    for i in (-1,0,1):m(i*.156,y+low-.018,0,.043,1.083-low,.047,metal,"post")
            def v(a):return x+L*.49*math.sin(a),t+1.141*math.cos(a)
            for i in range(12):
                u,z=v((i/12-.5)*math.pi)
                U,Z=v(((i+1)/12-.5)*math.pi)
                m=g.offset((u+U)/2,(z+Z)/2,math.atan2(z-Z,U-u))
                b=math.hypot(u-U,z-Z)
                low=.903 if number in (S12,S16) else .118
                m(0,y-.167,0,b+.021,low+.196,.114,guard,"parapet")
                m(0,y+1.018,0,b+.013,.064,.071,metal,"rail")
                m(0,y+low-.018,0,.045,1.083-low,.047,metal,"post")
                if stage>=6 and number==P10:
                    for a in (-.351,.351):m(a*b,y+.083,0,.028,.967,.029,metal,"picket")
                p=g.point
                tri(p(x,y+.033,t),p(u,y+.033,z),p(U,y+.033,Z),PALE)
                tri(p(x,y-.154,t),p(U,y-.154,Z),p(u,y-.154,z),PALE)
            g(x,y-.168,.165,L,.218,.574,guard,"slab")
        else:
            g(x,y-.188,.514,L,.226,lip+.032,guard,"slab")
            g(x,y,lip-.106,L-.014,.754,.124,guard,"parapet")
            g(x,y+1.013,lip-.115,L,.091,.077,metal,"rail")
            for sign in (-1,1):
                u=x+sign*(L/2-.078)
                g(u,y,.533,.128,.753,1.121,guard,"return")
                if stage>=6:
                    g(u,y+1.013,.522,.068,.091,1.128,metal,"rail")
                    if number==P10:
                        for k in range(6):g(u*(k+.5)/6+x*(1-(k+.5)/6),y+.742,lip-.111,.039,.334,.04,metal,"picket")
                g(u,y+.741,lip-.111,.063,.331,.074,metal,"post")

    def street(f,H):
        for g,j,L in faces(f,w*.811,d*.816):
            count=2*round(L/5.794)+1
            step=L/count
            for k in range(count):
                u=(k+.5-count/2)*step
                if stage>=5 and number in (S12,S16) and (j%2==(1 if number==S16 else 0)) and k in (0,count-1):
                    g(u,.018,.056,step,H-.018,.157,wall,"base")
                    g(u*(1.027),0,.227,.561,H,.641,PALE,"support")
                    pane(g,u,4.039,step-.248,1.911,.129,DARK)
                    continue
                if k==count//2 and (j in (1,3) or number==B6 and j==2):
                    entrance(g,u,step,STONE)
                else:pane(g,u,.493,step-.192,2.397,.011,DARK)
                if stage>=5 and number==B6:
                    g(u,2.893,.144,step,1.127,.412,DARK,"fascia")
                    g(u,H-.367,.171,step,.344,.554,PALE,"cornice")
                if number!=K1:pane(g,u,3.951,step-.146,2.119,.042,DARK)
            g(0,3.041,.103,L,.439,.336,STONE,"fascia")

    def garages(f):
        count=round(w/3.029)
        step=w/count
        f(0,0,0,w,h,d,wall)
        f(0,h,0,w,.114,d,STONE,"eaves")
        g=f.offset(0,d/2)
        for k in range(count):
            u=(k+.5-count/2)*step
            if stage>=3:
                g(u,h-.258,.102,step,.233,.223,STONE,"lintel")
                g(u-step*.484,.011,.061,.118,h-.011,.174,PALE,"pier")
            g(u,.022,.021,step-.119,h-.229,.126,DARK,"portal")
            if stage>=5:
                g(u,1.008,.161,.267,.119,.113,DARK,"latch")
                g(u,.137,.157,.046,1.993,.079,COCOA,"joint")
                for sign in (-1,1):
                    for y in (.402,1.787):g(u+sign*.431*step,y,.143,.187,.091,.112,DARK,"hinge")
                    for i in range(3):g(u+sign*step*(.106+i*.117),.117,.138,.029,h-.476,.039,"#635958","joint")
            for sign in (-1,1):
                g(u+sign*.232*step,.041,.083,step*.456,h-.329,.094,STONE if stage<3 else (STONE,'#897966','#8a5847','#978a6d','#767d78')[k%5],"door")

    def school(f):
        for x,z,L,D in ((-.122,-.169,.469,.571),(-.193,.149,.591,.316),
                        (-.129,.367,.245,.242),(.201,-.182,.246,.541),
                        (.344,-.061,.292,.321)):
            g=f.offset(x*w,z*d)
            g(0,0,0,w*L,h,d*D,wall)
            g(0,h,0,w*L,.148,d*D,STONE,"eaves")
        if stage>=5:
            for x,z,width,j in ((.344,.0995,.292,0),(.324,-.337,.18,1),(-.488,.15,.302,3),(-.129,.489,.244,0)):
                g=f.offset(x*w,z*d,j*math.pi/2)
                span=width*(w if j%2==0 else d)
                if z!=.489:
                    count=max(1,round(span/3))
                    for i in range(n):
                        for k in range(count):
                            u=span*((k+.5)/count-.5)
                            pane(g,u,base+i*pitch+.721,span*.674/count,1.864)
                g(0,2.911,.731,span,.144,1.673,COCOA,"canopy")
                for sign in (-1,1):g(sign*.462*span,0,1.409,.119,2.938,.128,PALE,"support")
        for x,z,L,j in ((-.122,-.455,.469,2),(-.192,.307,.59,0),(.49,-.061,.321,1),
                         (-.357,-.236,.419,3),(.201,-.453,.246,2),(-.129,.488,.245,0)):
            g=f.offset(x*w,z*d,j*math.pi/2)
            span=L*(d if j%2 else w)
            count=max(2,round(span/3.417))
            for k in range(count):
                u=span*((k+.5)/count-.5)
                if z==.307 and -.252*w<x*w+u<-.006*w:continue
                if stage>=3:
                    if k==count//2 and j in (1,2):
                        entrance(g,u,min(3.21,span/count),COCOA)
                        if n==2:pane(g,u,base+pitch+.628,span*.641/count,1.874)
                        continue
                    g(u,.011,.014,span/count,.521,.092,STONE,"base")
                    for i in range(n):
                        pane(g,u,base+pitch*i+.528,span*.83/count,2.254)
                        g(u,base+pitch*i+2.227,.146,span*.835/count,.064,.074,CREAM,"transom")
                else:
                    for i in range(n):pane(g,u,base+pitch*i+.628,span*.641/count,1.874)

    def bent(f):
        H=base+2*pitch
        a,b,c,d0,e,l=[(x*w,z*d) for x,z in ((-.446,.17),(-.178,.17),(.161,.567),(.555,.165),
                                           (.045,-.433),(-.446,-.433))]
        pts=[a,b,c,d0,e,l]
        for j,((u,v),(x,z)) in enumerate(zip(pts,pts[1:]+pts[:1])):
            g=f.offset((u+x)/2,(v+z)/2,math.atan2(v-z,x-u))
            span=math.hypot(x-u,z-v)
            g(0,0,-.116,span,H,.252,"#a65242","plinth")
            g(0,H,-.116,span,h-H,.252,wall)
            if stage>=5:
                g(0,H-.169,.151,span,.232,.365,PALE,"belt")
                g(0,h-.207,.146,span,.193,.359,CREAM,"cornice")
                g(-.481*span,0,.131,.119,h,.164,COCOA,"pipe")
                for i in range(11):g(0,.176+i*.294,.021,span,.024,.044,"#803b2c","joint")
            if stage>=6:
                g(0,h-.362,.161,span,.129,.418,CREAM,"soffit")
                g(0,h-.054,.189,span,.147,.477,PALE,"eaves")
                if j==1:
                    for s in (-1,1):g(.272*span*s,H,.077,.111,h-H,.214,PALE,"pipe")
            count=max(2,round(span/3.047))
            for k in range(count):
                s=(k+.5-count/2)*span/count
                for i in range(n):
                    if stage>=3:
                        edge=(j in (0,1,3,5) and k==0 or j==1 and k==count-1)
                        if i==0 and j==0 and k==1:
                            entrance(g,s,span/count,COCOA)
                            continue
                        if i>=1 and edge:
                            balcony(g,s,base+pitch*i,span/count-.022,j!=1 or k==0)
                            continue
                    if stage>=5:
                        resident(g,s,base+pitch*i+.795,.01,1.267)
                        g(s,base+pitch*i+.727,.112,1.511,.089,.261,CREAM,"sill")
                    pane(g,s,base+pitch*i+.795,1.267,1.581,.01)
        for U,V,T in ((a,b,l),(l,b,e),(b,c,e),(e,c,d0)):
            def p(pt,y):return f.point(pt[0],y,pt[1])
            tri(p(U,h),p(V,h),p(T,h),STONE)
            tri(p(T,0),p(V,0),p(U,0),PALE)

    def tower(f):
        start=1 if number==K1 else 2
        H=base+start*pitch
        f(0,0,0,w*.811,H,d*.816,STONE,"plinth")
        if stage>=3:street(f,H)
        f(0,H,0,w*.746,h-H,d*.746,wall)
        f(0,h,0,w*.748,.158,d*.748,STONE,"eaves")
        for g,j,L in faces(f,w*.746,d*.746):
            run=w if j%2 else d
            for sign in (-1,1):
                u=sign*L*.296
                reach=run*(.098 if sign<0 else .129)
                paint=wall
                if number in (S12,S16):
                    end=(j%2==(1 if number==S12 else 0))
                    paint="#ac6f53" if end else CREAM
                if number==B6:paint="#bd8267"
                if number==K1:paint="#af4647" if j%2 else wall
                g(u,H,reach/2-.022,L*.409,h-H,reach+.044,paint,"wing")
                g(u,h,reach/2,L*.419,.167,reach+.068,STONE,"cap")
                if stage>=5:
                    if number in (S12,S16):
                        for m in (-1,1):
                            v=u+.197*L*m
                            g(v,0,reach+.044,.412,h+1.012,.423,PALE,"fin")
                            g(v,H,reach+.266,.171,h-H+.85,.167,wall,"rib")
                        if end:
                            g(u+sign*L*.154,H,reach+.072,.197,h-H+.311,.168,PALE,"fin")
                    elif number==K1:
                        g(u,H,reach+.033,.136,h-H,.096,CREAM,"trim")
                    else:
                        g(u+sign*.178*L,H,reach+.064,.181,h-H,.203,COCOA,"joint")
                count=max(2,round(L*.409/3.397))
                for k in range(count):
                    x=u+L*.409*((k+.5)/count-.5)
                    solid=number==B6 and (k==0 if sign<0 else k==count-1)
                    if number in (S12,S16) and end and k==(0 if sign<0 else count-1):solid=True
                    outer=k==(0 if sign<0 else count-1)
                    if stage>=3:
                        bay=L*.409/count
                        inside=not outer
                        if number in (S12,S16):
                            if end and outer:
                                for i in range(start,n):g(x,base+i*pitch,reach+.053,bay,.151,.183,PALE,"belt")
                            if inside:
                                g(x,H,reach+.018,bay-.024,h-H,.089,wall,"infill")
                            if not end and outer:
                                for i in range(start,n):balcony(g.offset(0,reach),x,base+pitch*i,bay-.029,True)
                                continue
                        if number==B6 and inside:
                            g(x,H,reach+.029,bay-.021,h-H,.133,PALE,"field")
                            if abs(x)<.294*L and (j+sign)%3:
                                for i in range(start,n):balcony(g.offset(0,reach+.088),x,base+pitch*i,bay-.03,False)
                                continue
                        if number==K1:
                            if outer:
                                for i in range(start,n):balcony(g.offset(0,reach),x,base+i*pitch,bay-.021,False)
                                continue
                            if j%2==0 and abs(x)<.27*L:
                                g(x,H,reach+.016,bay-.03,h-H,.103,"#ad4843","field")
                    if stage>=6 and solid and number==B6:
                        panel=x-sign*.279*bay
                        g(panel,H,reach+.033,.411*bay,h-H,.125,"#dac7af","return")
                        for i in range(start,n):
                            pane(g,panel,base+pitch*i+.839,.319*bay,1.494,reach+.092)
                            g(panel,base+pitch*i+.774,reach+.164,.398*bay,.096,.216,CREAM,"sill")
                        g(x,h-.272,reach+.158,bay,.319,.579,PALE,"cornice")
                    if not solid:
                        for i in range(start,n):
                            t=reach if stage<5 else reach+.101
                            if stage>=6:
                                if number==K1:t=reach+(.06 if not j%2 and abs(x)<.27*L else 0)
                                elif number in (S12,S16):t=reach+.059
                                else:t=reach+.091
                            y=base+i*pitch+.869
                            pane(g,x,y,1.228,1.34,t)
                            if stage>=5:
                                resident(g,x,y,t,1.228)
                                g(x,y-.05,t+.103,1.357,.066,.247,PALE,"sill")
            tone="#698393" if number==B6 else COCOA if number!=K1 else CREAM
            g(0,H,.112,L*.184,h-H,.281,tone,"shaft")
            if stage>=5 and number in (S12,S16):
                if not end:
                    g(0,H,.419,L*.128,h-H,.342,"#8d5848","recess")
                    g(0,h-.276,.426,L*.164,.412,.759,STONE,"cornice")
                else:
                    for m in (-1,1):g(m*L*.067,H,.274,.087,h-H,.114,DARK,"pipe")
            if stage>=5 and number==B6:
                g(0,H,.264,L*.137,h-H,.203,"#61889b","shaft")
                for i in range(start,n):pane(g,0,base+i*pitch+.579,1.386,1.754,.341)
            elif not (stage>=5 and number in (S12,S16) and not end):
                for i in range(start,n):pane(g,0,base+i*pitch+.613,1.332,1.744,.248)

    def stack(f,x,z,y,r):
        f(x,y,z,.462,r,.498,STONE,"flue")
        f(x,y+r-.049,z,.535,.144,.588,DARK,"vent")
        f(x,y+r+.078,z,.577,.099,.621,PALE,"cap")

    def crown(f,x,z,L,D,y,t,color):
        f(x,y,z,L,t,D,STONE,"attic")
        f(x,y+t-.042,z,L+.214,.143,D+.246,color,"cap")
        for sign in (-1,1):
            f(x+sign*(L*.5-.036),y+t+.081,z,.126,.184,D+.13,PALE,"curb")
            f(x,y+t+.081,z+sign*(D*.5-.04),L,.184,.128,PALE,"curb")

    def roof(f):
        y=h+.144
        if number==G:
            roof_field(f,w+.383,d+.374,h+.108,.058*d,"#90655c",0)
            for s in (-1,1):f(0,h+.067,s*(d/2+.189),w+.391,.135,.141,COCOA,"gutter")
        if number==P10:
            r=d*.083
            p=lambda x,z,u=0:f.point(x*w,h+u,z*d)
            a,b,c,l,e,k=[p(x,z) for x,z in ((-.446,.17),(-.178,.17),(.161,.567),(.555,.165),
                                           (.045,-.433),(-.446,-.433))]
            u,v,t=p(-.283,-.154,r),p(-.086,-.154,r),p(.287,.206,r)
            m="#c1b6ae"
            tri(k,a,u,m)
            quad(a,b,v,u,m)
            quad(b,c,t,v,m)
            tri(c,l,t,m)
            quad(l,e,v,t,m)
            quad(e,k,u,v,m)
            for x,z in ((-.294,-.093),(-.20,-.203),(-.114,-.143),(-.018,-.073),
                        (.131,.006),(.206,.121),(.184,.193),(.287,.269)):
                stack(f,x*w,z*d,h,r+.414)
            crown(f,-.147*w,.106*d,.121*w,.122*d,h,1.678,"#ad8b78")
        if number==KG:
            for x,z,L,D,t in ((-.122,-.169,.469,.571,.138),(-.193,.149,.591,.316,.079),
                        (-.129,.367,.245,.242,.064),(.201,-.182,.246,.541,.102),
                        (.344,-.061,.292,.321,.096)):
                g=f.offset(x*w,z*d)
                a,b=L*w+1.027,D*d+1.022
                g(0,y-.044,0,a,.119,b,"#934b42","fascia")
                if a<b:roof_field(g.offset(0,0,math.pi/2),b,a,y+.069,t*d,"#ad5245",a*.419)
                else:roof_field(g,a,b,y+.069,t*d,"#ad5245",b*.419)
        if number==K1:
            roof_field(f,w*.852,d*.912,y,1.648,"#a66154",.246*w)
            crown(f,-.19*w,-.127*d,w*.212,d*.184,y,1.884,STONE)
            for sign in (-1,1):
                g=f.offset(.284*w,.243*d*sign)
                a,b=.197*w,.201*d
                p=g.point
                def top(x,z):
                    if stage>=6:return p(x,y+1.994-2.117*sign*z/b,z)
                    return p(x,y+1.738-1.228*sign*z/b,z)
                A,B,E,F=top(-a,-b),top(-a,b),top(a,b),top(a,-b)
                quad(A,B,E,F,"#904a3e")
                def side(a,b,c,d):
                    if stage>=6:quad(d,c,b,a,BRICK)
                    else:quad(a,b,c,d,BRICK)
                side(p(a,y,-b),p(a,y,b),E,F)
                side(p(-a,y,b),p(-a,y,-b),A,B)
                side(p(-a,y,-b),p(a,y,-b),F,A)
                side(p(a,y,b),p(-a,y,b),B,E)
                if stage>=6:
                    for side in (-1,1):
                        g(0,top(0,b*side)[1]-.077,b*side,a*2+.242,.131,.165,PALE,"fascia")
                    p0,p1=top(a,-b),top(a,b)
                    quad(p0,p1,p(a+.147,p1[1],b),p(a+.147,p0[1],-b),CREAM)
                    quad(p(a+.147,p0[1]-.142,-b),p(a+.147,p0[1],-b),p(a+.147,p1[1],b),p(a+.147,p1[1]-.142,b),CREAM)
                    g(a-.084,y,sign*-.536*b,.176,1.176,.896*b,BRICK,"pier")
                    for k in range(3):pane(g.offset(a,0,math.pi/2),sign*b*(.236+.278*k),y+.316,b*.21,.727)
                stack(f,-.079*w,.173*d*sign,y,2.273)
        if number==B6:
            if stage>=6:
                for sign in (-1,1):
                    crown(f,-.039*w,.409*d*sign,.214*w,.165*d,y,.743,PALE)
                    f(.306*w,y+1.927,sign*.096*d,.231*w,.285,.145,CREAM,"coping")
            crown(f,-.297*w,.019*d,.295*w,.906*d,y,.566,"#928a87")
            crown(f,.002*w,0,.331*w,.759*d,y,1.146,"#928379")
            crown(f,.312*w,-.013*d,.282*w,.957*d,y,1.847,"#c0ab94")
            for sign in (-1,1):
                stack(f,0,sign*.166*d,y+1.214,.939)
                crown(f,.304*w,sign*.212*d,.102*w,.137*d,y+1.896,.473,PALE)
        if number in (S12,S16):
            reverse=number==S16
            local=f.offset(0,0,math.pi/2 if reverse else 0)
            L,D=(d,w) if reverse else (w,d)
            for sign in (-1,1):
                t=1.095 if sign==1 else 2.073
                x=.274*L*sign
                if stage>=6:
                    # Stagger the skyline in the local brick axis.
                    for sz in (-1,1):
                        upper=(sz==1 if number==S12 else sz==-1)
                        cap=2.483 if upper else .749
                        crown(local,.413*L*sign,.256*D*sz,.119*L,.268*D,y,cap,STONE)
                        local(.449*L*sign,y,.315*D*sz,.044*L,cap+.568,.048*D,PALE,"fin")
                        for k in range(3):
                            local(.474*L*sign,y+.244+k*.174,.251*D*sz,.068,.081,D*.171,DARK,"vent")
                    for k in range(2):
                        local(.334*L*sign,y+t+2.344+k*.551,0,.767,.062,.047,STONE,"aerial")
                crown(local,x,.038*D*sign,L*.259,D*.761,y,t,"#ada39a")
                crown(local,x-.044*L,-.184*D,L*.169,D*.222,y+t+.053,.648,STONE)
                for sz in (-1,1):
                    crown(local,.381*L*sign,sz*.287*D,L*.151,D*.184,y,.662,PALE)
                    stack(local,x,sz*.086*D,y+t+.069,.884)
                local(.334*L*sign,y+t+.07,0,.071,3.319,.072,DARK,"aerial")
            crown(local,0,0,L*.212,D*.454,y,1.187,"#867e78")
            for i in range(3):stack(local,0,D*.078*(i-1),y+1.227,.828)

    def structure(f):
        if stage>=4:roof(f)
        if number==G:garages(f)
        elif number==KG:school(f)
        elif number==P10:bent(f)
        else:tower(f)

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
                    if number!=G:pane(side,u,base+.871+i*pitch,1.52)
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,PALE,"roofMesh",0,0,0,mesh])
    return rows

def closeups(number,w,d,n):
    x,z,yaw={P10:(-.318*w,.169*d+13,0),KG:(-.307*w,-d/2-13,180),K1:(w/2+14,0,-90),
             S12:(w/2+17,0,-90),S16:(0,d/2+17,0),B6:(0,-d/2-15,180),G:(.307*w,d/2+11,0)}[number]
    h=n*P
    return [[x,1.825,z,yaw,2,47],
            [-.121*w,h*.523,d/2+12,0,1,39],
            [w*.19,h+12,d*.5+14,-26,-38,57],
            [-w*.32,h+11,-d*.5-13,151,-33,58]]
