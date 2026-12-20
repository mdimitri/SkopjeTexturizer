"""Star Aerodrom 127. Exterior studies in metres."""
import math

P6,F2,P4,C,P5,P7,M21=1316984207,144204243,958634682,1545139497,958634685,958634686,284663598
PLANS={P6:("osm_1316984207",45.83,17.05,10,-53.74),F2:("osm_144204243",42.92,18.42,5,-58.05),
       P4:("osm_958634682",45.83,17.05,10,-53.74),C:("osm_1545139497",28.92,24.29,7,74.96),
       P5:("osm_958634685",45.28,16.76,11,-59.38),P7:("osm_958634686",34.46,25.68,7,31.54),
       M21:("osm_284663598",50.53,11.15,5,-57.96)}
LABELS={P6:"Pandil Siskov 6",F2:"Franjo Kluz 2",P4:"Pandil Siskov 4",C:"Construction frame",
        P5:"Pandil Siskov 5",P7:"Pandil Siskov 7",M21:"Bulevar 3ta Makedonska Brigada 21"}
LIMITS={P6:((32,69),(13,28),(4,16)),F2:((28,68),(13,28),(3,10)),P4:((32,69),(13,28),(4,16)),
        C:((19,53),(16,38),(4,12)),P5:((32,72),(13,28),(4,18)),P7:((25,56),(20,38),(4,12)),
        M21:((32,82),(9,18),(3,10))}
VIEWS={P6:[1,6,2],F2:[11,0,9],P4:[10,0,5],C:[1,8,11],P5:[3,1,12],P7:[3,1,7],M21:[1,11,7]}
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
        raise ValueError("outside family 127 limits")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    pitch=3.012 if number==C else P
    base={F2:1.168,P6:.911,P4:.842,C:.457,P5:.639,P7:.974,M21:1.224}[number]
    wall={P6:"#b49785",P4:"#a9a09a",P5:"#807575",P7:"#e9bf73",F2:"#e2ce9f",M21:"#c3ab97",C:"#ac5c40"}[number]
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

    def skeleton(f):
        nx=max(4,round(w/5.239))
        nz=max(3,round(d/5.689))
        for i in range(n+1):
            y=base+i*pitch
            f(0,y-.247,0,w,.247,d,"#bcae9c","deck")
        f(0,0,0,w,.246,d,STONE,"base")
        core_z=-.245 if stage>=6 else -.045
        f(.079*w,0,core_z*d,.197*w,h,.27*d,STONE,"core")
        # Reproduce historical study panes only. No glazing is supported in the final shell.
        for sign in ((-1,1) if stage<6 else ()):
            pane(f.offset(.079*w,core_z*d+sign*.135*d,0 if sign==1 else math.pi),
                 0,base+1.236,1.653,.971,.016,STONE)
        for a in range(nx+1):
            for b in range(nz+1):
                x=(w-2.112)*(a/nx-.5)
                z=(d-1.955)*(b/nz-.5)
                f(x,0,z,.418,h,.478,"#a6998a","pier")

        if stage>=5:
            for g,j,L in faces(f,w,d):
                count=nx if not j%2 else nz
                for k in range(count):
                    u=(k+.5-count/2)*(L-2)/count
                    if k%4==0:continue
                    span=(L-2)/count
                    g(u,h-pitch-.128,.247,span,.177,1.108,COCOA,"platform")
                    for sign in (-1,1):
                        g(u+sign*(span*.5-.041),h-pitch-.111,.713,.067,1.173,.073,DARK,"post")
                    for i in range(7):
                        g(u,h-pitch+.154*i,.724,span,.071,.053,"#51706c","net")
                for i in range(n-2):
                    g(0,base+i*pitch-.146,.026,L,.188,.107,STONE,"nose")
            if stage>=6:
                for a in range(nx):
                    x=(w-2.112)*((a+.5)/nx-.5)
                    f(x,h+.027,0,.146,.119,d-1.071,COCOA,"form")
                for a in range(nx+1):
                    for b in (0,nz):
                        x=(w-2.112)*(a/nx-.5)
                        z=(d-1.955)*(b/nz-.5)
                        f(x,h,z,.252,.363,.262,STONE,"starter")
            for i in range(nx+1):
                x=(w-2.112)*(i/nx-.5)
                for k in range(1,n):f(x,base+k*pitch-.519,0,.341,.322,d-.925,STONE,"beam")
            for j in range(nz+1):
                z=(d-1.955)*(j/nz-.5)
                f(0,h+.023,z,w-.885,.141,.233,COCOA,"form")
                for i in range(nx):
                    x=(w-2.112)*((i+.5)/nx-.5)
                    f(x,h-.039,z,.216,.239,.417,STONE,"block")
        if stage>=4:
            for a in range(nx+1):
                for b in range(nz+1):
                    x=(w-2.112)*(a/nx-.5)
                    z=(d-1.955)*(b/nz-.5)
                    for k in (-1,1):
                        for l in (-1,1):f(x+.137*k,h-.071,z+.151*l,.036,2.189,.036,DARK,"rebar")
                    for i in range(5):f(x,h+.173+i*.404,z,.339,.038,.373,COCOA,"tie")
            for g,j,L in faces(f,w,d):
                g(0,h-.177,.034,L,.271,.156,"#987354","form")
                for i in range(round(L/.711)):
                    x=L*((i+.5)/round(L/.711)-.5)
                    g(x,h-.324,.041,.134,.167,1.273,"#a38163","joist")
        if stage>=3:
            for g,j,L in faces(f,w-2.112,d-1.955):
                count=nz if j%2 else nx
                bay=L/count
                for a in range(count):
                    u=(a+.5-count/2)*bay
                    if j%2 and a in (0,count-1) and (stage<6 or a==0):
                        g(u+.296*bay*(-1 if a==0 else 1),0,.074,.422*bay,h,.319,STONE,"shear")
                    for i in range(n-2):
                        if not j%2 and (a==count//2 or a==count-1):continue
                        if j==3 and a==count//2:continue
                        if stage>=6:
                            for q in range(3):g(u,base+i*pitch+.266*q,.17,bay-.41,.026,.031,"#aa826e","joint")
                        y=base+i*pitch
                        g(u,y,.037,bay-.38,.852,.26,wall,"blockwork")
                        g(u,y+2.189,.037,bay-.38,pitch-2.399,.26,wall,"lintel")
                        for sign in (-1,1):
                            g(u+sign*(bay*.388-.109),y+.817,.037,.179*bay,1.396,.26,wall,"jamb")
                        g(u,y+.823,.037,.611,1.385,.26,wall,"pier")

    def resident(g,u,y,t,L,i):
        if not changes:return
        key=(round(u*21)+i*17+round(i*u)+number)%149
        freq={P5:3,P6:0,F2:1,M21:2,P7:2,P4:2}[number]
        if key%17<2*changes:
            shade=.298+.309*(key%4)
            g(u,y+1.407-shade,t+.149,L+.02,shade,.063,PALE,"blind")
        if key%13<freq*changes:
            x=u+L*.216
            g(x,y-.697,t+.161,.714,.512,.357,PALE,"condenser")
            g(x-.104,y-.661,t+.35,.431,.437,.057,"#847b76","grille")
            for sign in (-1,1):
                g(x+sign*.242,y-.743,t+.159,.074,.071,.382,STONE,"bracket")

    def adapt(g,u,y,L,lip):
        key=(round(u*27)+round(y*u)+round(y*17)+number)%113
        if not changes:return
        if number in (F2,M21,P4) and key%9<(3 if number==F2 else 1)*changes:
            pane(g,u,y+1.076,L-.298,1.56,lip-.156,CREAM)
            if number==M21:
                for s in (-1,1):
                    g(u+s*(L*.5-.088),y+.919,lip*.463,.094,1.758,lip*.907,GLASS,"pane","clear")
        elif number!=P6 and key%13<changes:
            g(u,y+2.436,lip*.578,L-.137,.119,lip*1.216,STONE,"awning")
            g(u,y+2.321,lip*1.166,L-.124,.136,.092,COCOA,"valance")
        if number in (P5,P7,M21) and key%9<changes:
            g(u+.183,y+.784,lip+.037,.761,.201,.217,COCOA,"planter")

    def crescent(g,u,y,L,cap=False):
        # Semi-elliptic edge with a local radial floor carried to the wall.
        paint="#903440"
        t=.327
        def v(theta):return u+.49*L*math.sin(theta),t+1.327*math.cos(theta)
        for k in range(12):
            x,z=v(math.pi*(k/12-.5))
            X,Z=v(math.pi*((k+1)/12-.5))
            m=g.offset((x+X)/2,(z+Z)/2,math.atan2(z-Z,X-x))
            a=math.hypot(X-x,Z-z)
            m(0,y-.114,0,a+.029,.849 if cap else 1.033,.133,paint,"fascia")
            m(0,y+(.699 if cap else .875),0,a+.037,.109,.155,"#72313a","coping")
            p=g.point
            tri(p(u,y+.041,t),p(x,y+.041,z),p(X,y+.041,Z),PALE)
            tri(p(u,y-.108,t),p(X,y-.108,Z),p(x,y-.108,z),PALE)
        g(u,y-.129,t*.426,L,.186,t+.137,PALE,"slab")
        if not cap:
            pane(g,u,y+.063,L*.638,2.073,.022,COCOA)
            if changes and round(y)%7<changes:
                g(u,y+.962,1.588,.712,.208,.232,COCOA,"planter")

    def arch(g,u,bay):
        p=g.point
        for k in range(12):
            def v(a):return u+bay*.689*math.sin(a),2.537+.954*math.cos(a)
            x,y=v(math.pi*(k/12-.5))
            X,Y=v(math.pi*((k+1)/12-.5))
            quad(p(x,y,.173),p(x,y,1.913),p(X,Y,1.913),p(X,Y,.173),COCOA)
            quad(p(x,y-.138,1.913),p(X,Y-.138,1.913),p(X,Y,1.913),p(x,y,1.913),DARK)
        for sign in (-1,1):g(u+sign*.681*bay,0,1.845,.087,2.495,.097,COCOA,"support")

    def end_marks(g,u,t,L):
        p=g.point
        for i in range(1,n-1,2):
            for sign in (1,-1):
                y=base+i*pitch+(1-sign)*pitch
                v=base+i*pitch+(1+sign)*pitch
                a,b=u-L*.481,u+L*.481
                quad(p(a,y,t+.017),p(b,v,t+.017),p(b,v+.089,t+.017),p(a,y+.089,t+.017),PALE)

    def balcony(g,u,y,bay,paint,edge):
        lip={P6:1.319,P4:1.17,P5:1.285,P7:1.088,M21:1.01,F2:.792}[number]
        guard={P6:"#343332",P4:"#806a5c",P5:"#423944",P7:"#953e3b",F2:"#c8b880",M21:paint}[number]
        bg={P6:"#735d51",P4:"#968370",P5:"#a44238",P7:wall,F2:"#9e8f74",M21:paint}[number]
        if stage>=5:
            adapt(g,u,y,bay,lip)
            if number==P5:g(u,y+pitch-.291,lip*.421,bay-.027,.184,lip*.961,BRICK,"lintel")
        g(u,y,.042,bay-.032,pitch-.027,.13,bg,"recess")
        g(u,y-.191,.488*lip,bay,.217,lip+.112,PALE,"slab")
        g(u,y+pitch-.16,.493*lip,bay-.021,.149,lip+.119,PALE,"soffit")
        pane(g,u,y+.117,.641*bay,2.139,.11)
        low=.19 if number in (P4,P5) else .898
        g(u,y,lip-.059,bay-.057,low,.121,guard,"parapet")
        for sign in (-1,1):
            x=u+sign*(bay*.5-.076)
            if number in (P4,P5,P6,F2) and sign!=edge:
                g(x,y,.481*lip,.135,pitch-.116,.951*lip,paint,"reveal")
            elif not(stage>=6 and number==P6 and sign==edge):g(x,y,lip*.477,.113,.921,lip*.951,guard,"return")
            g(x,y+low-.018,lip-.081,.057,1.083-low,.081,DARK,"post")
        g(u,y+1.001,lip-.081,bay-.077,.077,.081,DARK,"rail")
        if number in (P4,P5):
            g(u,y+.174,lip-.074,bay-.21,.864,.068,"#58535c","glass","clear")

    def shop(g,u,bay):
        g(u,.026,.067,bay-.022,3.319,.144,DARK,"shop")
        pane(g,u,.134,bay-.211,2.723,.143,DARK)
        if stage>=5:g(u,2.149,.287,bay-.132,.072,.118,PALE,"transom")
        g(u,2.971,.179,bay,.361,.357,STONE,"fascia")

    def lower(g,j,u,bay,a,count,k):
        if number in (M21,F2):return
        if number in (P6,P4):
            if number==P4 and j%2==0 and -.377*w-bay*.467<u*(1-j)<-.246*w+bay*.467:return
            if j==0 and a==count//2:entrance(g,u,bay,DARK)
            else:shop(g,u,bay)
        if number==P5:
            if j==2 and k==round(count*.267):
                if stage>=5:
                    entrance(lambda x,y,*args:g(x,y+.427,*args),u,bay,BRICK)
                    g(u,0,.621,bay,.441,1.297,STONE,"landing")
                    for m in range(3):g(u,0,1.438+m*.321,bay,.351-m*.117,.336,STONE,"stair")
                else:entrance(g,u,bay,BRICK)
            elif stage>=6 and j==2:
                g(u,0,.111,bay-.02,base+pitch,.243,"#766968","podium")
                pane(g,u,.496,bay*.779,2.369,.232,DARK)
                g(u,2.863,.431,bay,.376,.943,COCOA,"lintel")
                if k%5==3:g(u,.097,.434,bay-.117,.728,.169,STONE,"guard")
            else:pane(g,u,.929,bay*.637,1.855,.029,DARK)
        if number==P7:
            if j==1 and a==count//2:
                entrance(g,u,bay,COCOA)
                if stage>=5:arch(g,u,bay)
            else:pane(g,u,1.237,bay*.488,1.242)

    def strip(g,j,L):
        end=j%2==1 or j>2
        if number in (P4,P5,P6):
            count=max(5 if end else 10,round(L/2.83))
            start=1
        elif number==M21:
            count=max(3,round(L/3.456))
            start=0
        elif number==F2:
            count=max(4,round(L/(4.627 if end else 3.285)))
            start=0
        else:
            count=max(2,round(L/3.223))
            start=1
        H=base+pitch*start
        bay=L/count
        for a in range(count):
            u=(a+.5-count/2)*bay
            k=min(a,count-1-a)
            c=abs(a+.5-count/2)
            paint=wall
            mute=False
            depth=.196
            span=min(1.59,bay*.591)
            if stage>=5 and number==M21:H=base;start=0
            if number==P6:
                if (end and a==count-2) or (not end and k%5 in (0,1)):paint="#756766"
                depth=.331 if paint==wall else .157
            if number==P4:
                if c<1.6:paint=CREAM
                elif k<2:paint="#8c7c75"
                mute=end and k==1
                depth=.421 if c<1.6 else .234
            if number==P5:
                paint=CREAM if end else "#a49b99" if k%4==0 else wall
                mute=end and k==0 or not end and k==0
                depth=.346 if paint==wall else .182
                if k in (0,3) and not end:
                    g(u+(bay*.473 if a<count/2 else -bay*.473),H,.221,.136,h-H,.539,BRICK,"trim")
            if number==P7:
                depth=.062 if j==1 and c<1 else .462
                span=1.27 if k%2 else .924
            if number==M21:
                mute=end and k==0
                if j==2 and u<-.19*w:paint="#d6aa59"
                if j==0 or end:paint="#d0c3b4"
                span=min(2.427,.664*bay)
            if number==F2:
                span=min(2.474,bay*.585) if a%2 else 1.278
                depth=.227 if k%3 else .101
            if stage>=5:
                if number in (P4,P6):depth=.769 if paint==wall else .579
                if number==P5:depth=.642 if paint==wall else .471
                if number==P4 and k==1:end_marks(g,u,depth,bay)
                if number==P7 and j==1 and k==0:
                    pane(g,u,1.227,bay*.489,1.242)
                    for i in range(1,n):crescent(g,u,base+i*pitch,bay)
                    crescent(g,u,h,bay,True)
                    continue
                if number in (F2,M21):
                    g(u,.308,.054,.691,.518,.127,DARK,"vent")
            if stage>=3:
                lower(g,j,u,bay,a,count,k)
                active=False
                if number==P6:active=(k==0 or end and a==count//2 or not end and k%5 in (2,4))
                if number==P4:active=(end and (k==0 or a==count//2) or not end and k%5 in (2,4))
                if number==P5:active=(end and c<1 or not end and k%5 in (1,3))
                if number==P7:active=(j==1 and k==0 or j==0 and k%4==1 or j==2 and k==0)
                shaft=(number==F2 and j==2 and a==count//2 or
                       number==M21 and j==2 and k==round(.18*count))
                if stage>=5 and number==M21 and j==2 and a>count//2:
                    if k==round(.18*count) or k==round(.18*count)-1:
                        shaft=False
                        start=1
                        H=base+pitch
                        g(u,H-.236,.722,bay,.252,1.633,STONE,"beam")
                        g(u-bay*.424,0,1.216,.308,H,.351,PALE,"support")
                        if k==round(.18*count):entrance(g,u,bay*.812,DARK)
                        else:g(u,0,.091,bay,H,.214,PALE,"return")
                    else:
                        start=0
                        H=base
                if shaft:
                    g(u,.022,.126,bay-.041,h-.022,.269,DARK,"stair")
                    entrance(g.offset(0,.248),u,bay*.881,DARK)
                    for i in range(1,n):
                        pane(g,u,base+i*pitch-.429,.88*bay,pitch-.118,.25,DARK)
                        if stage>=5:
                            for q in range(3):g(u,base+i*pitch+.061+.712*q,.393,bay,.069,.081,DARK,"transom")
                    continue
                if number==F2:active=(end and a==count-1 or not end and k%5==1)
                if number==M21:active=(not end and (abs(k-round(.18*count))==1 or c<1))
                if stage>=5 and number==P5 and not end and k%5==2:active=True
                if stage>=6 and number==P5 and not end:
                    active=(k%5==3 or k%5==2 and k<5 or k%5==1 and k>=5)
                    if k%5==1 and k<5:
                        g(u+.469*bay,H,.421,.139,h-H,.959,BRICK,"trim")
                    depth=.962 if paint==wall else .764
                if stage>=6 and number==P6:
                    if not end and k==0:
                        active=False
                        depth=.959
                        paint="#716363"
                        span=.842
                    if not end and k%5==2:active=False
                    if end and k==0:
                        for i in range(1,n):
                            y=base+i*pitch
                            x=u+(-1 if a==0 else 1)*(bay*.5+.425)
                            g(x,y-.182,.678,.977,.212,1.387,PALE,"turn")
                            g(x,y,1.227,.967,.896,.132,DARK,"guard")
                            g(x+(-1 if a==0 else 1)*.421,y,.643,.118,.896,1.274,DARK,"guard")

                if stage>=5 and number==P4 and end and a==count//2:active=False
                if active:
                    edge=(-1 if a==0 else 1) if k==0 else 0
                    for i in range(start,n):balcony(g,u,base+i*pitch,bay,paint,edge)
                    continue
            g(u,H,depth*.5-.007,bay-.014,h-H,depth+.014,paint,"field")
            if stage>=6 and number==P6 and not end and k==0:
                for i in range(start,n):
                    for q in (-1,1):pane(g,u+q*bay*.209,base+i*pitch+.897,.57,1.317,depth)
                continue
            if not mute:
                for i in range(start,n):
                    y=base+i*pitch+.834
                    pane(g,u,y,span,1.416,depth)
                    if stage>=5:
                        resident(g,u,y,depth,span,i)
                        g(u,y-.047,depth+.106,span+.174,.067,.227,PALE,"sill")
                        if number==P5:g(u,y-.692,depth+.019,bay,.043,.063,STONE,"joint")

    def stack(f,x,z,y,r):
        f(x,y,z,.421,r,.492,STONE,"flue")
        f(x,y+r-.062,z,.523,.119,.586,DARK,"vent")
        f(x,y+r+.05,z,.583,.08,.644,PALE,"cap")

    def crown(f,x,z,L,D,y,t,color):
        f(x,y,z,L,t,D,STONE,"attic")
        f(x,y+t-.042,z,L+.214,.143,D+.246,color,"cap")
        for sign in (-1,1):
            f(x+sign*(L*.5-.036),y+t+.081,z,.126,.184,D+.13,PALE,"curb")
            f(x,y+t+.081,z+sign*(D*.5-.04),L,.184,.128,PALE,"curb")

    def roof(f):
        y=h+.153
        r=min(.129*d,2.573)
        metal="#b7afa9"
        if number in (P4,P6,P5):
            hip=d*.493 if number!=P5 else 0
            roof_field(f,w,d,y,r,metal,hip)
            if number==P5:
                crown(f,.016*w,-.037*d,.269*w,.369*d,y,r+.416,"#aba297")
                for sign in (-1,1):
                    for x in (-.395,-.299,.272,.375):stack(f,x*w,sign*.15*d,y,r*.944)
                    f(0,y-.071,d*.498*sign,w,.287,.179,STONE,"eaves")
            else:
                x=.024*w if number==P6 else -.039*w
                crown(f,x,-.057*d,.111*w,.194*d,y,r+.362,metal)
                for k in (-1,1):
                    stack(f,x+k*.036*w,-.059*d,y+r+.451,.479)
                    xs=(-.347,-.142,.046,.174,.307) if number==P6 else (-.304,-.173,-.113,.088,.192,.362)
                    for i,a in enumerate(xs):
                        v=k*d*(.207 if i%2 else .158)
                        stack(f,a*w,v,y,r*.927)
                        if (i+k)%3==0:stack(f,a*w+.734,v,y,r*.883)
                if number==P6:
                    for side in (-1,1):stack(f,side*w*.427,-d*.139,y,r*.659)
        elif number==F2:
            for a,b,col in ((-.5,-.027,"#875a5b"),(-.027,.371,"#cac4b8"),(.371,.5,"#927978")):
                g=f.offset((a+b)*w*.5,0)
                roof_field(g,(b-a)*w,d,y,r,col,0)
            crown(f,-.147*w,-.029*d,.54*w,.216*d,y,r+.267,"#9c928a")
            crown(f,.254*w,.126*d,.237*w,.188*d,y,r+.164,"#ccc2b2")
            for x in (-.37,-.215,-.112,.043):stack(f,x*w,-.033*d,y+r+.324,.632)
        elif number==M21:
            roof_field(f,w,d,y,.938,"#8a8076",0)
            crown(f,-.023*w,0,.341*w,.623*d,y,1.19,"#ab6e5f")
            for x in (-.392,-.28,-.091,.028,.107,.194,.284,.376):
                for sign in (-1,1):
                    t=1.317 if -.191<x<.146 else .209
                    stack(f,x*w,d*.166*sign,y+t,.784)
            for x,z,L in ((-.078,-.514,.421),(-.174,.514,.237),(.285,.514,.178)):
                f(x*w,h-.045,z*d,L*w,.194,.921*d*.218,"#a16a61","eaves")
        else:
            y=h+.144
            crown(f,-.234*w,.124*d,.584*w,.463*d,y,.837,"#8f8781")
            crown(f,-.043*w,-.015*d,.194*w,.221*d,y,1.291,"#77696a")
            crown(f,.185*w,-.447*d,.464*w,.212*d,y,1.071,PALE)
            crown(f,.257*w,-.041*d,.271*w,.781*d,y,.978,CREAM)
            for x,z in ((-.226,.095),(-.366,.197),(.263,.165),(.284,-.269),(.051,-.419)):
                stack(f,x*w,z*d,y+(.868 if x<0 else 1.032),.589)
            for x,z,L,turn in ((-.066,.426,w,0),(.434,-.074,d,1),(.173,-.574,.521*w,2),
                                (-.088,-.361,.426*d,3),(-.327,-.148,.479*w,2),(-.566,.139,.575*d,3)):
                g=f.offset(x*w,z*d,turn*math.pi/2)
                g(0,h-.238,.173,L+.779,.863,1.121,"#902d3a","fascia")
                g(0,h+.561,.206,L+.832,.1,1.204,"#73323a","cap")

    def structure(f):
        if number==C:return skeleton(f)
        if stage>=4:roof(f)
        if number==P7:
            for x,z,L,D in ((-.066,.139,1,.575),(.173,-.361,.521,.426)):
                f(x*w,0,z*d,w*L,h,d*D,wall)
                f(x*w,h,z*d,w*L,.149,d*D,STONE,"eaves")
            for j,(x,z,L,turn) in enumerate(((-.066,.426,1*w,0),(.434,-.074,d,1),
                    (.173,-.574,.521*w,2),(-.088,-.361,.426*d,3),
                    (-.327,-.148,.479*w,2),(-.566,.139,.575*d,3))):
                strip(f.offset(x*w,z*d,turn*math.pi/2),j,L)
            return
        H=base+pitch if number in (P4,P5,P6) else base
        if number==P4:
            for a,b in ((-.5,-.377),(-.246,.5)):f(w*(a+b)/2,0,0,w*(b-a),H,d,STONE,"base")
        else:f(0,0,0,w,H,d,STONE,"plinth")
        f(0,H,0,w,h-H,d,wall)
        f(0,h,0,w,.158,d,STONE,"eaves")
        for g,j,L in faces(f,w,d):strip(g,j,L)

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
    x,z,yaw={P6:(.213*w,d/2+13,0),P4:(-.316*w,-d/2-13,180),P5:(.211*w,-d/2-13,180),
             F2:(0,-d/2-14,180),M21:(.337*w,-d/2-14,180),C:(w/2+16,0,-90),
             P7:(.435*w+17,-.061*d,-90)}[number]
    h=n*P
    return [[x,2.185,z,yaw,5,49],
            [-.069*w,h*.546,d/2+12,0,1,39],
            [w*.19,h+12,d*.5+14,-26,-38,57],
            [-w*.32,h+11,-d*.5-13,151,-33,58]]
