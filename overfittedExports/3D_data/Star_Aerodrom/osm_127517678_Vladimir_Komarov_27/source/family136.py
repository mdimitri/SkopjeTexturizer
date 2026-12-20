"""Star Aerodrom 136. +Y up, local plan coordinates X and Z in metres."""
import math

A16,A8,A4,K27,B4,O,J5=38003575,38003578,38003579,127517678,38001271,152809021,38002606
PLANS={A16:("osm_38003575",78.75,22.72,8,-8.14),A8:("osm_38003578",70.43,17.13,9,-55.31),
       A4:("osm_38003579",67.71,19.31,5,-54.91),K27:("osm_127517678",71.4,14.11,5,30.52),
       B4:("osm_38001271",32.26,26.56,16,39.16),O:("osm_152809021",53.7,27.26,5,38.52),
       J5:("osm_38002606",59.05,64.32,7,33.11)}
LABELS={A16:"ASNOM 16",A8:"ASNOM 8",A4:"ASNOM 4",K27:"Vladimir Komarov 27",B4:"Bojmija 4",
        O:"Office 11",J5:"Jane Sandanski 5"}
LIMITS={A16:((56,114),(18,33),(5,14)),A8:((45,105),(14,26),(5,14)),
        A4:((52,102),(16,28),(4,11)),K27:((43,115),(11,24),(4,11)),
        B4:((23,48),(21,42),(8,25)),O:((38,83),(22,46),(3,9)),J5:((45,92),(48,98),(4,13))}
VIEWS={38003575:[2,12,13],38003578:[6,1,7],38003579:[2,11,5],127517678:[1,2,13],38001271:[2,3,4],152809021:[3,2,4],38002606:[2,7,6]}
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
        raise ValueError("outside family 136 limits")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    pitch=3.633 if number==O else P
    base={A16:.542,A8:.634,A4:.512,K27:1.381,B4:.746,O:.562,J5:.632}[number]
    wall={A16:"#ae5c49",A8:"#c6bdad",A4:"#d0c8b9",K27:"#b87964",B4:"#c78f6c",O:"#678797",J5:"#be7353"}[number]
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

    def opening(g,x,y,L,b=1.47,t=0):
        pane(g,x,y,L,b,t)
        if stage>=5:
            g(x,y-.078,t+.114,L+.194,.093,.233,CREAM,"sill")
            if number!=J5:resident(g,x,y,t,L)
            elif changes:
                key=round(13*x+y*19)%23
                if key<changes*2:g(x,y+b-.552,t+.159,L+.006,.554,.061,PALE,"blind")


    def deck(g,x,y,L,reach,guard,bars=False):
        g(x,y-.162,reach*.479,L,.222,reach*1.063,PALE,"slab")
        pane(g,x,y+.136,L*.671,2.127)
        depth=.262 if bars else .843
        g(x,y+.046,reach-.069,L,depth,.151,guard,"parapet")
        g(x,y+1.012,reach-.073,L,.082,.069,DARK,"rail")
        for side in (-1,1):
            u=x+side*(L/2-.078)
            g(u,y+.041,reach*.491,.146,depth,reach,guard,"return")
            g(u,y+1.011,reach*.498,.076,.084,reach,DARK,"rail")
            g(u,y+depth,reach-.068,.051,1.05-depth,.052,DARK,"post")
            g(u,y+depth,.031,.053,1.046-depth,.058,DARK,"post")
        if stage>=5:
            key=(round(x*37+y*41+x*y)+number+round(113*L))%47
            if changes and key<changes*({K27:9,A8:4,J5:3}.get(number,6)):
                pane(g,x,y+1.069,L-.147,1.582,reach-.117,PALE if key%2 else CREAM)
                for side in (-1,1):
                    end=g.offset(x+side*(L*.5-.076),reach*.482,side*math.pi/2)
                    pane(end,0,y+1.063,.771*reach,1.587,-.061,PALE)
            elif changes and key%9<changes:
                g(x,y+2.487,.477*reach,L-.106,.114,reach+.118,COCOA,"awning")
                g(x,y+2.352,.966*reach,L-.113,.153,.127,PALE,"valance")
            if bars and (key%5<2 or number==A8):
                g(x,y+.332,reach-.008,L-.114,.468,.084,("#96624e",PALE,STONE)[key%3],"infill")
            if number==K27:
                for u in (-1,1):
                    for z in (.341,.711):g(x+u*.181*L,y+z,reach+.008,.241,.205,.048,STONE,"relief")
        if bars:
            count=max(5,round(L/.294))
            for k in range(count):
                g(x+L*((k+.5)/count-.5),y+.282,reach-.064,.032,.782,.037,DARK,"picket")

    def street(f,B,D,H,jdoor):
        for g,j,L in faces(f,B,D):
            count=round(L/2.991)
            span=L/count
            for k in range(count):
                x=(k+.5-count/2)*span
                if k==count//2 and j in jdoor:entrance(g,x,span,STONE)
                else:pane(g,x,.192,span-.161,H-.462,0,DARK)
            g(0,H-.378,.291,L+.216,.394,.682,STONE,"fascia")

    def apartments(g,L,index,j):
        # A staircase with dwellings on both sides.
        a16=number==A16
        old=number==K27
        paint=CREAM if a16 and index%2 else wall
        B=L*(.121 if a16 else .14 if not old else .098)
        q=1.063 if a16 else .639 if old else .813
        if stage>=3:
            B=L*(.197 if a16 else .119 if number==A4 else .143)
            q=1.647 if a16 else .621 if old else 1.343
            if a16:
                g(0,0,.964,B,h,1.987,wall,"core")
                for side in (-1,1):
                    for i in range(n):
                        pane(g,side*B*.396,base+i*pitch+.052,B*.154,2.716,1.948,DARK)
            else:
                g(0,0,.071,B,h,.174,PALE if old else STONE,"core")
                for s in (-1,1):
                    g(s*B*.501,base,.571,.214,h-base,1.218,PALE if old else BRICK,"cheek")
            if stage>=6 and number==A8:
                for s in (-1,1):
                    g(s*B*.474,base,1.033,.243,h-base+.348,.684,PALE,"rib")
            if j==(0 if old else 2):
                entrance(g.offset(0,1.945 if a16 else .151),0,B*(.581 if a16 and stage>=5 else .874),COCOA if a16 else PALE)
                if stage>=5:
                    t=1.945 if a16 else .151
                    g(0,2.822,t+.777,B+.212,.383,1.773,STONE,"lintel")
                    for side in (-1,1):
                        g(side*(.301 if a16 else .457)*B,0,t+.421,.214,2.977,.854,PALE,"jamb")
        else:g(0,base,.056,B,h-base,.164,wall if a16 else STONE,"core")
        if stage>=4:
            rise=1.223 if number in (A8,A4) else .749
            cap(g,0,-.496,h-.038,B+.128,4.947 if a16 else 3.994,rise,COCOA if a16 else STONE)
            if j==2:
                vent(g,B*.226,-1.471,h+rise+.052)
            for s in (-1,1):
                g(s*(L+B)*.25,h-.152,q*.527,(L-B)*.5,.338,q+.611,DARK if a16 else STONE,"eaves")
                if number in (A4,A8):
                    x=s*L*.411
                    cap(g,x,-.222,h+.116,L*.157,3.966,1.263 if number==A4 else .744,DARK)
                    pane(g.offset(0,1.762),x,h+.271,L*.121,.82 if number==A4 else .403)
        for side in (-1,1):
            if stage>=5 and a16:
                paint=CREAM if index%2 and side==1 else wall
            wing=(L-B)/2
            x=side*(B+wing)*.5
            if stage>=3:
                left=side*B*.5
                terrace=min(4.185,wing*.39) if a16 else min(3.488,wing*.349) if not old else min(2.27,wing*.326)
                mid=left+side*(terrace*.5 if a16 or old else wing-terrace*.5)
                field=wing-terrace
                center=x+side*terrace*.5*(1 if a16 or old else -1)
                if stage>=5 and a16 and paint==wall:
                    inner=field*.598
                    center-=side*.201*field
                    extra=center+side*.5*field
                    for i in range(n):
                        deck(g,extra,base+pitch*i,.402*field-.024,1.283,PALE,True)
                    field=inner
                if stage>=5:
                    # Carry the projected masonry to its plinth.
                    g(center,0,q*.487,field-.024,base,q+.057,STONE,"base")
                g(center,base,q*.487,field-.024,h-base,q+.057,paint,"wing")
                count=max(1,round(field/(2.723 if old else 2.337)))
                if stage>=5 and not old and not a16:
                    count=max(2,count-1)
                    for k in range(count+1):
                        z=center+field*(k/count-.5)
                        g(z,base,q+.029,.093,h-base,.194,PALE,"joint")
                    for k in range(5):
                        g(center+side*(.401*field-k*.075),base,q+.085,.031,h-base,.052,STONE,"rib")
                    if stage>=6:
                        g(mid+side*(terrace*.5-.091),base,.818,.177,h-base,1.701,PALE,"divider")
                        for i in range(n):
                            y=base+i*pitch
                            g(mid-side*(terrace*.5-.081),y+.078,1.276,.216,1.121,1.159,"#865546","return")
                            g(mid+side*(terrace*.5-.083),y+.156,1.452,.184,.731,.822,"#a76754","return")
                            g(center,y+pitch-.219,q+.098,field,.151,.216,PALE,"trim")
                        for k in range(6):
                            g(center-side*(field*.481-k*.069),base,q+.051,.034,h-base,.047,STONE,"rib")
                    else:g(mid+side*(terrace*.5-.104),base,.919,.192,h-base,1.899,"#955740","cheek")
                if old:
                    g(x,0,.048,wing,base,.158,STONE,"base")
                    pane(g,center if stage>=5 else x,.337,2.141,.759,q if stage>=5 else .104,DARK)
                    if stage>=5:
                        for k in range(9):g(center+(k-4)*.231,.324,q+.148,.036,.773,.084,STONE,"bar")
                        g(center+side*.124,base,q+.026,.164,h-base,.151,PALE,"rib")
                if not a16 and not old:
                    g(mid,base,.26,terrace,h-base,.562,"#985b45","recess")
                for i in range(n):
                    y=base+i*pitch
                    if a16 or old:
                        g(center,y,q+.037,field,.151 if a16 else .236,.183,PALE,"belt")
                    if old:
                        deck(g,mid,y,terrace-.036,.941,CREAM)
                    elif i==0:
                        opening(g,mid,y+.761,terrace*.568,1.518,0 if a16 else .527)
                    else:
                        deck(g.offset(0,0 if a16 else .527),mid,y,terrace-.034,1.785 if a16 else 1.276,PALE if a16 else COCOA,True)
                    if stage>=5:
                        if a16 and side<0:
                            g(0,y+.016,1.946,B*.596,.133,.178,PALE,"belt")
                        elif old:
                            g(center,y+pitch-.136,q+.113,field,.135,.426,PALE,"cornice")
                        elif not a16:
                            g(center,y,q+.042,field,.128,.124,PALE,"belt")
                    if a16 and paint==wall:continue
                    for k in range(count):
                        u=center+field*((k+.5)/count-.5)
                        opening(g,u,y+.778,min(1.84 if old else 1.178,.696*field/count),1.526,q)
                continue
            g(x,base,q*.482,wing-.013,h-base,q+.057,paint,"wing")
            count=max(2,round(wing/3.162))
            step=wing/count
            for k in range(count):
                u=side*(B*.5+step*(k+.5))
                for i in range(n):
                    y=base+i*pitch
                    if a16 and k==count-1:continue
                    opening(g,u,y+.786,min(1.748,step*.653),1.481,q)
        for i in range(n):
            if stage>=3:
                if a16 or i==0 and j==(0 if old else 2):continue
                if stage>=6 and number in (A4,A8):
                    if number==A8:
                        g(0,base+i*pitch,.514,.901*B,pitch,1.016,STONE,"infill")
                        pane(g,0,base+pitch*i+.337,B*.833,1.931,1.019,DARK)
                        g(0,base+i*pitch+2.439,1.134,B,.311,.319,PALE,"belt")
                        g(0,base+i*pitch+1.794,1.156,B*.832,.044,.089,DARK,"mullion")
                    else:
                        pane(g,0,base+pitch*i+.351,B*.778,1.646,.153,COCOA)
                        g(0,base+i*pitch+.271,.277,B*.876,.126,.289,STONE,"sill")
                else:pane(g,0,base+pitch*i+.286,B*.814,1.897,.153,DARK)
            else:pane(g,0,base+pitch*i+.261,B*.776,2.053,.128,DARK)

    def strip(f):
        if number==A16:
            plan=[(-.5,-.172,-.219,.531),(-.172,-.116,-.469,.531),(-.116,.5,-.469,.299)]
        elif number==A4:
            plan=[(-.49,-.183,-.539,.248),(-.183,-.094,-.539,.461),(-.094,.509,-.288,.461)]
        elif number==A8:
            plan=[(-.5,-.142,-.391,.455),(-.142,.5,-.456,.393)]
        else:plan=[(-.5,.5,-.465,.465)]
        for a,b,c,e in plan:
            g=f.offset((a+b)*w*.5,(c+e)*d*.5)
            g(0,0,0,(b-a)*w,h,(e-c)*d,wall)
            g(0,h,0,(b-a)*w,.163,(e-c)*d,STONE,"eaves")
            if stage>=4:
                L=(b-a)*w
                D=(e-c)*d
                count=max(1,round(L/10.024))
                for k in range(count):
                    x=(k+.5-count/2)*L/count
                    color=("#995148" if number==A16 and (b<0 or k==count-2) or
                           number==A8 and b<0 and k==count-1 or
                           number==K27 and k==count//2-1 else ("#ada397","#b8ac9b","#c8c0b3")[k%3])
                    roof_field(g.offset(x,0,math.pi/2),D+.179,L/count-.045,h+.151,.357,color,.432)
                    g(x,h+.135,0,L/count-.116,.133,D,STONE,"curb")
                    if L/count>5:
                        vent(g,x+.832,-.227*D,h+.159)
                    g(x-L/count*.5,h+.111,0,.136,.221,D+.227,STONE,"flashing")
        if stage>=6 and number in (A4,A8):
            # Seal only the exposed wall of the plan step.
            for left,right in zip(plan,plan[1:]):
                for k in (2,3):
                    a,b=left[k],right[k]
                    if a==b:continue
                    span=abs(b-a)*d
                    turn=1 if (b>a)==(k==2) else -1
                    g=f.offset(w*left[1],(a+b)*d*.5,turn*math.pi/2)
                    g(0,0,.026,span,h,.097,"#a55846","end")
                    g(0,h-.172,.043,span,.233,.295,COCOA,"coping")
                    for i in range(n):
                        g(0,base+i*pitch,.086,span,.118,.121,PALE,"belt")
        # Merge adjacent coplanar runs before deciding how many entrances fit.
        for j in (0,2):
            runs=[]
            for a,b,c,e in plan:
                z=(e if j==0 else c)
                if runs and z==runs[-1][-1]:runs[-1][1]=b
                else:runs.append([a,b,z])
            for a,b,z in runs:
                L=(b-a)*w
                count=max(1,round(L/{A16:25,A4:22,A8:21.5,K27:17.81}[number]))
                for k in range(count):
                    g=f.offset(a*w+L*(k+.5)/count,z*d,j*math.pi/2)
                    apartments(g,L/count,k,j)
        for j in (1,3):
            a,b,c,e=plan[-1 if j==1 else 0]
            g=f.offset(w*(b if j==1 else a),(c+e)*d*.5,j*math.pi/2)
            L=(e-c)*d
            g(0,base,.031,L,h-base,.086,wall if number==K27 else "#b46c50","end")
            if stage>=5:
                g(0,base,.088,1.873,h-base,.129,PALE,"stripe")
            for i in range(n):
                y=base+i*pitch
                if stage>=3:
                    g(0,y,.098,L,.131,.121,PALE,"belt")
                    if number in (A16,A8):
                        deck(g.offset(0,.067),-.217*L,y,min(3.327,L*.216),1.122,PALE,True)
                opening(g,0,y+.808,1.431,1.344,.147 if stage>=5 else .067)

    def linked(f):
        # Only the external edges are fitted. The two interlocks remain solid.
        points=[(-.178,.516),(-.178,.331),(.201,.331),(.201,-.137),(.514,-.137),
                (.514,-.484),(.167,-.484),(.167,-.346),(-.197,-.346),(-.197,.114),
                (-.481,.114),(-.481,.516)]
        for a,b,c,e in ((-.481,-.178,.114,.516),(-.197,.201,-.346,.331),(.167,.514,-.484,-.137)):
            g=f.offset(w*(a+b)/2,d*(c+e)/2)
            g(0,0,0,w*(b-a),h,d*(e-c),wall)
            g(0,h,0,w*(b-a),.127,d*(e-c),STONE,"eaves")
            if stage>=4:
                B=w*(b-a)
                D=d*(e-c)
                for side in (-1,1):
                    x=side*B*.309
                    roof_field(g.offset(x,0,math.pi/2),D+.548,B*.407,h+.123,.784,"#bdb4a7",.116*D)
                    g(x,h-.107,0,.423*B,.247,D+.633,"#9f5344","coping")
                    for k in range(round(D/8)):
                        vent(g,x,((k+.5)/round(D/8)-.5)*D,h+.321)
                cap(g,-.043*B,0,h+.086,.228*B,.775*D,.279,STONE)
                cap(g,0,-.109*D,h+.431,.221*B,.178*D,.776,PALE)
        for j,((a,c),(b,e)) in enumerate(zip(points,points[1:]+points[:1])):
            L=math.hypot((a-b)*w,(c-e)*d)
            g=f.offset((a+b)*w/2,(c+e)*d/2,math.atan2((c-e)*d,(b-a)*w))
            count=max(2,round(L/3.693))
            for k in range(count):
                x=((k+.5)/count-.5)*L
                if stage>=3:
                    bay=L/count
                    if stage>=5:
                        g(x,0,.026,bay,base,.082,STONE,"base")
                        g(x,h-.202,.146,bay,.203,.375,"#843d32","cornice")
                    isdeck=(k==0 and j in (0,2,4,6,8,10) or (k>0 and k<count-1 and k%4==0))
                    if stage>=6:
                        # Keep a solid return where two masses interlock.
                        concave_start=j in (1,3,7,9)
                        concave_end=j in (0,2,6,8)
                        if (concave_start and k==0) or (concave_end and k==count-1):
                            for i in range(n):g(x,base+i*pitch,.039,bay,.159,.119,PALE,"belt")
                            continue
                        if j in (2,4,8) and k==0:
                            g(x+bay*.441,base,.551,.172,h-base,1.197,PALE,"cheek")
                            g(x,h,.513,bay,.165,1.193,COCOA,"cap")
                        if j in (1,5,11) and k==count-1:isdeck=True
                        if k>0 and k<count-1 and not isdeck:
                            g(x+.439*bay,base,.071,.089,h-base,.161,"#8d503d","joint")
                    if stage>=5 and k==count//2 and j in (1,5,11):isdeck=False
                    if isdeck:
                        for i in range(n):
                            deck(g,x,base+pitch*i,bay-.053,1.238,PALE)
                        continue
                    g(x-.334*bay,base,.011,bay*.291,h-base,.096,STONE,"infill")
                    for i in range(n):
                        y=base+pitch*i
                        g(x,y,.019,bay,.159,.119,CREAM,"belt")
                        if i==0 and k==count//2 and j in (1,5,11):
                            entrance(g,x,bay-.087,STONE)
                        else:opening(g,x-.334*bay,y+.726,bay*.218,1.593,.054)
                else:
                    for i in range(n):opening(g,x,base+pitch*i+.736,1.071,1.478)

    def tower(f):
        H=base+pitch
        f(0,0,0,.732*w,H,.886*d,STONE,"podium")
        if stage>=3:street(f,w*.732,d*.886,H,(0,3))
        f(0,H,0,.596*w,h-H,.757*d,PALE)
        f(0,h,0,.596*w,.167,.757*d,STONE,"eaves")
        if stage>=4:
            cap(f,0,0,h+.129,.298*w,.707*d,1.926,"#9e9387")
            for side in (-1,1):
                cap(f,side*.258*w,0,h+.096,w*.211,d*.952,.683,PALE)
                cap(f,side*.257*w,-.127*d*side,h+.816,.191*w,.531*d,1.019 if side<0 else .474,STONE)
                vent(f,-.039*w,side*.171*d,h+2.118)
                cap(f,0,.406*d*side,h-.032,.188*w,.107*d,.524,PALE)
        for g,j,L in faces(f,w*.596,d*.757):
            for side in (-1,1):
                reach=(w if j%2 else d)*(.082 if side<0 else .109)
                g(side*L*.277,H,reach*.473,L*.449,h-H,reach+.129,wall,"wing")
                x=side*.189*L
                g(x,H,reach,L*.26,h-H,.161,PALE,"field")
                if stage>=5:
                    x2=side*.361*L
                    g(x2,H,reach,.067*L,h-H,.237,"#c4ab93","return")
                    for i in range(1,n):opening(g,x2,base+i*pitch+.734,.045*L,1.536,reach+.113)
                    g(x,H,reach+.111,.073,h-H,.067,STONE,"rib")
                    g(side*L*.277,h-.229,reach+.078,L*.454,.357,.662,PALE,"cornice")
                if stage>=3:
                    for i in range(1,n):
                        y=base+i*pitch
                        if side<0 or j%2==0:
                            deck(g.offset(0,reach+.074),x-side*.039*L,y,.143*L,1.219,PALE)
                        else:opening(g,x-side*.05*L,y+.821,1.121,1.349,reach+.074)
                        opening(g,x+side*.078*L,y+.787,1.043,1.421,reach+.074)
                else:
                    for i in range(1,n):opening(g,x,base+i*pitch+.793,1.512,1.421,reach+.074)
            if stage>=5:
                g(0,H,.239,L*.103,h-H,.528,"#896e61","shaft")
            for i in range(1,n):pane(g,0,base+i*pitch+.623,1.284,1.624,.496 if stage>=5 else 0,DARK)

    def wedge(f,points,rise,paint):
        # Clockwise top in XZ, inclines may vary along either axis.
        top=[f.point(*p) for p in points]
        low=[(x,y-rise,z) for x,y,z in top]
        for k in range(1,len(top)-1):
            tri(top[0],top[k],top[k+1],paint)
            tri(low[0],low[k+1],low[k],paint)
        for k in range(len(top)):
            quad(top[k-1],low[k-1],low[k],top[k],paint)

    def atrium(f):
        roof=h+.242
        # A low circular lantern over the red roof, with crossed glazing bars.
        cx,cz=-.079*w,-.042*d
        R=min(.141*w,.269*d)
        g=f.offset(cx,cz,math.pi/4)
        g(0,roof-.122,0,R*1.352,.648,R*1.352,DARK,"drum")
        p=g.point
        for k in range(48):
            a=math.tau*k/48
            b=math.tau*(k+1)/48
            u,v=R*math.cos(a),R*math.sin(a)
            U,V=R*math.cos(b),R*math.sin(b)
            tri(p(0,roof+.603,0),p(U,roof+.603,V),p(u,roof+.603,v),BLUE)
            quad(p(u,roof,v),p(u,roof+.603,v),p(U,roof+.603,V),p(U,roof,V),DARK)
            m=g.offset((u+U)/2,(v+V)/2,math.atan2(v-V,U-u))
            m(0,roof+.484,0,math.hypot(u-U,v-V)+.043,.238,.177,STONE,"curb")
        for k in range(-int(R),int(R)+1):
            s=.918*k
            L=2*math.sqrt(R*R-s*s)
            g(s,roof+.579,0,.093,.092,L,PALE,"mullion")
            g(0,roof+.589,s,L,.105,.093,PALE,"mullion")
        for a,b,c,e in ((-.477,.056,.274,.464),(.074,.332,.274,.464),(.352,.444,-.417,.429),(-.477,-.232,.189,.269)):
            nx=max(1,round((b-a)*w/1.211))
            nz=max(1,round((e-c)*d/1.894))
            dx=(b-a)*w/nx
            dz=(e-c)*d/nz
            f((a+b)*w*.5,roof-.041,(c+e)*d*.5,(b-a)*w,.185,(e-c)*d,STONE,"bed")
            for k in range(nx):
                for i in range(nz):
                    f(a*w+(k+.5)*dx,roof+.113,c*d+(i+.5)*dz,dx-.056,.079,dz-.062,"#374358","panel")

    def office(f):
        red="#c92f32"
        H=base+pitch
        f(0,0,0,.921*w,H,d*.871,DARK,"podium")
        f(0,H,0,.979*w,h-H,d*.944,wall,"body")
        for g,j,L in faces(f,w*.979,d*.944):
            step=L/round(L/(1.118 if j==0 else 2.013))
            count=round(L/step)
            for i in range(1,n):
                for k in range(count):
                    x=(k+.5-count/2)*step
                    paint=("#729ab2","#779fb4","#668ba0","#7799ad")[(k+3*i+k*i)%4]
                    if stage>=5:
                        if j==0 and x<.353*w:
                            key=(k*43+i*37+k*i)%29
                            paint=("#7e9fbd","#698fac","#8196ae","#6488a1","#7491ae")[key%5]
                            for y in (.831,2.634):
                                g(x,base+i*pitch+y,.109,step,.04,.074,DARK,"mullion")
                            if key<changes:
                                g(x,base+i*pitch+.894,.198,step-.146,.676,.237,"#48667c","hopper")
                        elif j==1 or j==0:paint="#94acc6"
                    g(x,base+i*pitch,.039,step-.039,pitch-.053,.104,paint,"pane","clear")
                    g(x-step*.498,base+i*pitch,.081,.062,pitch,.102,DARK,"mullion")
                g(0,base+i*pitch,.085,L,.074,.112,DARK,"rail")
        if stage>=6:
            # Taper the approach to the red vertical. Its wall turns toward the camera.
            f(.354*w,H,.537*d,.671,h-H,d*.159,red,"blade")
            m=f.offset(.354*w,.602*d,-.344)
            m(-.309,H,.044,.843,h-H,.552,red,"return")
            for i in range(1,n):
                for v in (-1,1):
                    m=f.offset(.354*w+v*.328,.578*d,v*math.pi/2)
                    pane(m,0,base+i*pitch+1.227,.976,1.007,0,DARK)
        else:f(.354*w,H,.519*d,.537,h-H,d*.123,red,"blade")
        f(.491*w,H,-.283*d,.566,h-H,.357*d,red,"blade")
        f(0,h,0,w,.203,d,red,"eaves")
        if stage>=4:atrium(f)
        if stage>=5:
            for i in range(1,n):
                if stage>=6:continue
                for v in (-1,1):
                    g=f.offset(.354*w+v*.267,.532*d,v*math.pi/2)
                    pane(g,0,base+i*pitch+1.065,1.131,1.271,0,DARK)
            g=f.offset(.084*w,.464*d)
            if stage>=6:
                # The handrail ends at the stair landing.
                c=round(.921*w/2.991)
                x=((c//2+.5)/c-.5)*.921*w-.084*w
                entry=.921*w/c+1.381
                g(0,0,-.013,.616*w,.317,2.911,PALE,"landing")
                for u,v in ((-.308*w,x-entry*.5),(x+entry*.5,.308*w)):
                    length=v-u
                    for i in range(3):g((u+v)/2,.645+i*.351,1.311,length,.061,.071,STONE,"rail")
                    count=math.ceil(length/1.704)
                    for i in range(count+1):g(u+length*i/count,.301,1.311,.071,1.087,.079,STONE,"post")
                g(x,0,1.612,entry,.154,.567,STONE,"step")
            else:g(0,0,.677,.616*w,.685,1.467,PALE,"ramp")
            for k in range(0 if stage>=6 else 17):
                g((k/16-.5)*.615*w,.601,1.311,.067,1.16,.088,STONE,"post")
            for i in range(0 if stage>=6 else 3):g(0,.837+.421*i,1.311,.618*w,.065,.069,STONE,"rail")
            g(0,0,-.477,.622*w,.308 if stage>=6 else .375,1.939,STONE,"base")
            g(-.214*w,.265 if stage>=6 else .515,.912,.041*w,2.516 if stage>=6 else 2.256,.334,red,"pier")
            f(.446*w,.015,.384*d,.074*w,H,.103*d,red,"pier")
            if stage>=6:
                for i in range(1,n):
                    for z in (-.058,.113,.291):
                        f(.491*w,base+i*pitch+.823,z*d,.369,1.629,.231,DARK,"mullion")
                # Triangulated soffit and lower plate terminate in a closed edge.
                f(.451*w,H-.312,.431*d,.069*w,.617,.131*d,red,"beam")
                for k in range(round(w/2.781)):
                    x=-.449*w+2.643*k
                    f(x,h-.102,.491*d,.041,.219,.086*d,"#8e2727","joint")
        if stage>=3:
            street(f,w*.921,d*.871,H,(0,1))
            for i in range(1,n):
                f(0,base+i*pitch+1.564,.472*d+.132,.978*w,.057,.091,DARK,"rail")
            wedge(f,[(-.493*w,h+.242,.526*d),((.572 if stage>=4 else .613)*w,h+.242,(.666 if stage>=4 else .736)*d),
                     (.481*w,h+.242,-.502*d),(-.493*w,h+.242,-.502*d)],.397,red)
            wedge(f,[(.348*w,H+.133,.413*d),(.348*w,H+.133,.604*d),((.571 if stage>=4 else .611)*w,H+2.248,(.653 if stage>=4 else .712)*d),
                     (.511*w,H+1.444,.394*d)],.422,red)
            wedge(f,[(-.143*w,3.151,.417*d),(-.143*w,3.151,.632*d),(.123*w,5.118,.598*d),
                     (.069*w,4.717,.458*d)],.275,red)
            f(-.14*w,0,.531*d,.427,3.091,.219*d,red,"fin")

    def structure(f):
        if number==O:office(f)
        elif number==J5:linked(f)
        elif number==B4:tower(f)
        else:strip(f)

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
    x,z,yaw={A16:.16,A8:.179,A4:.195,K27:.119,B4:0,O:0,J5:0}[number]*w,d/2+14,0
    if number in (A16,A8,A4):z,yaw=-d/2-14,180
    if number==J5:x,z,yaw=w*.21+18,0,-90
    h=n*(3.633 if number==O else P)
    return [[x,1.83,z,yaw,2,44],[x,h*.611,z,yaw,2,44],
            [.29*w,h+18,.451*d+15,-17,-38,55],[-.273*w,h+15,-.433*d-13,157,-38,56]]
