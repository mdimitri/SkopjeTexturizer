"""Star Aerodrom 118. Site-specific metric exterior models."""
import math

P18,P8,P3,P2,F6,S8=958625698,284742247,958634684,284742262,647499878,669008855
PLANS={P18:("osm_958625698",70.72,14.4,11,-98.42),P8:("osm_284742247",45.8,17.1,10,-53.68),
       P3:("osm_958634684",45.27,16.76,11,-59.41),P2:("osm_284742262",38.8,15.82,10,-58.71),
       F6:("osm_647499878",40.1,20.14,11,-58.09),S8:("osm_669008855",42.04,17.61,10,-58.63)}
LABELS={P18:"Pandil Siskov 18",P8:"Pandil Siskov 8",P3:"Pandil Siskov 3",
        P2:"Pandil Siskov 2",F6:"Franjo Kluz 6",S8:"Metodija Satorov Sarlo 8"}
LIMITS={P18:((48,106),(12,23),(5,18)),P8:((32,68),(13,28),(4,16)),P3:((32,72),(13,28),(5,18)),
        P2:((28,62),(12,26),(4,16)),F6:((32,67),(14,29),(5,18)),S8:((32,73),(13,30),(4,16))}
VIEWS={P18:[10,12,2],P8:[0,6,9],P3:[4,6,1],P2:[0,4,2],F6:[6,0,7],S8:[0,4,3]}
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
        raise ValueError("outside family 118 limits")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    pitch=P
    base=.551
    wall={P18:CREAM,P8:"#92796b",P3:"#aea6a0",P2:"#d9d4c9",F6:PALE,S8:"#d7b699"}[number]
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

    def resident(f,u,y,t,size,j,i,a):
        seed=(number+121*i+37*j+a*71+i*a*17)%137
        if not changes:return
        if seed%19<4*changes:
            shade=(.242,.527,1.027,1.377)[seed%4]
            f(u,y+1.489-shade,t+.156,size+.044,shade,.055,
              COCOA if number==P18 and seed%3 else CREAM,"blind")
        if seed%11<changes*(2 if number in (P8,P18) else 1):
            x=u+size*.171
            f(x,y-.716,t+.159,.759,.523,.384,PALE,"condenser")
            f(x-.111,y-.691,t+.358,.437,.456,.067,"#928d86","grille")
            for sign in (-1,1):
                f(x+.287*sign,y-.765,t+.181,.061,.071,.395,STONE,"bracket")

    def decoration(f,u,t,step,H,top,j,a,k,count):
        if number==P2:
            def slash(x,z):
                p=f.point
                l,r=u-step*.487,u+step*.487
                quad(p(l,x,t+.022),p(r,z,t+.022),
                     p(r,z+.11,t+.022),p(l,x+.11,t+.022),"#8c867d")
            if j%2 and k==0:
                for i in range(2):
                    for s in (-1,1):
                        l=H+i*.49*(top-H)
                        slash(l+(1-s)*.245*(top-H),l+(1+s)*.245*(top-H))
            if not j%2 and t<.3:
                for i in range(1,n-1,2):
                    y=base+i*pitch
                    q=(k+i//2)%2
                    slash(y+q*pitch*2,y+(1-q)*pitch*2)
        if number==P3 and j%2:
            floor=round(n*(.34 if a<count/2 else .731))
            if a in (count//2-1,count-2):
                start=H if a<count/2 else top
                end=base+pitch*floor
                f(u+step*.466,min(start,end),t+.019,.128,abs(end-start),.083,"#f4cb70","trim")
            if a<count-1:
                f(u,base+pitch*floor-.11,t+.02,step,.143,.087,"#f4cb70","trim")
        if number==S8:
            f(u-step*.437,H,t+.011,.047,top-H,.055,"#a47461","joint")
            for i in range(1,n):
                for v in (.084,.256):
                    f(u,base+pitch*i+v,t+.013,step,.046,.048,
                      "#93443a" if t>.35 else "#bf9d85","joint")
        if number==P8 and j%2 and k==1:
            f(u-.432*step,H,t-.01,.154,top-H,.162,CREAM,"reveal")

    def steps(f,u,step,paint,depth,rise):
        local=f.offset(0,depth)
        entrance(lambda x,y,*args:local(x,y+rise,*args),u,step,paint)
        local(u,0,.561,step,rise+.016,1.191,STONE,"base")
        for i in range(4):
            local(u,0,1.311+i*.323,step,rise*(4-i)/4,.334,STONE,"stair")
        for sign in (-1,1):
            x=u+sign*(step/2-.078)
            local(x,0,1.841,.134,rise+.341,1.426,paint,"cheek")
            local(x,rise+.871,1.841,.061,.071,1.386,paint,"handrail")
            for t in (1.262,2.426):local(x,rise+.307,t,.061,.597,.061,paint,"stanchion")

    def balcony(f,u,y,size,tone,j,i,a):
        lip={P18:1.168,P8:.915,P3:1.313,P2:.967,F6:.806,S8:1.217}[number]
        paint={P18:"#a9a39c",P8:CREAM if j==0 else wall,P3:"#dfb955" if i%4==0 else "#93868a",
               P2:"#807f80",F6:"#85705e",S8:BRICK}[number]
        back="#e4ba51" if number==P3 else DARK if number in (P18,P2,F6) else tone
        low=.132 if number in (F6,P3) else .684
        f(u,y-.163,lip*.49,size-.012,.187,lip+.103,paint,"slab")
        f(u,y,.061,size-.094,pitch-.141,.145,back,"frame")
        f(u,y+.081,.155,size*.64,2.222,.116,GLASS,"pane","clear")
        f(u,y+.047,.206,.063,2.323,.071,PALE,"mullion")
        f(u,y+pitch-.161,lip*.49,size-.014,.162,lip+.105,paint,"soffit")
        f(u,y,lip-.061,size-.022,low,.117,paint,"guard")
        metal=CREAM if number in (P3,S8) else DARK
        f(u,y+1.031,lip-.069,size-.02,.081,.093,metal,"rail")
        for sign in (-1,1):
            x=u+sign*(size*.5-.068)
            f(x,y+low-.034,lip-.065,.062,1.103-low,.093,metal,"post")
            if number in (P2,P3,P18,F6) and not (stage>=6 and number==P18 and j==3 and ((a==0)==(sign==-1))):
                f(x,y,lip*.461,.114,pitch-.139,lip*.968,tone,"reveal")
            else:
                f(x,y,lip*.481,.112,low,lip*.959,paint,"side guard")
                f(x,y+1.03,lip*.48,.086,.084,lip*.976,metal,"return rail")
        if number in (P3,F6):
            for m in range(8):f(u+(m-3.5)*size*.114,y+.11,lip-.07,.043,.958,.041,metal,"picket")

        if stage>=5:
            seed=(number+41*i+71*a+53*j)%107
            if number==P2:
                f(u,y+.664,lip-.075,size-.161,.391,.052,"#47565c","balustrade")
            if seed%15<changes or number==S8 and j%2 and i==2 and changes:
                t=lip-.154
                pane(f,u,y+1.073,size-.312,1.596,t,PALE)
                if number in (S8,P8):
                    for sign in (-1,1):
                        f(u+sign*(size/2-.078),y+.671,lip*.463,.096,2.035,lip*.898,GLASS,"pane","clear")
            elif seed%11<changes:
                f(u,y+pitch-.417,lip-.171,size-.254,.289,.207,COCOA,"valance")
            if number==P3:
                f(u+size*.418,y,.216,.127,pitch-.139,.462,"#d1af4c","cheek")
            if number==P18:
                f(u,y+.829,lip-.066,size-.036,.053,.077,STONE,"rail")

    def shop(f,u,step):
        f(u,0,.098,step-.067,3.257,.229,DARK,"shop")
        pane(f,u,.154,step-.213,2.58,.192,DARK)
        f(u,2.817,.257,step-.029,.408,.586,STONE,"fascia")

        if stage>=5:
            f(u,2.165,.343,step-.155,.093,.132,DARK,"transom")
            if number==P2:
                for y in (.212,2.699):f(u,y,.344,step-.042,.142,.131,BRICK,"trim")

    def retail(f,H):
        for j,(x,z,L) in enumerate(((-.022*w,.825*d,1.128*w),
                                     ((.542 if stage>=5 else .5)*w,0,d),(0,-d/2,w),((-.586 if stage>=5 else -.569)*w,0,d))):
            face=f.offset(x,z,j*math.pi/2)
            count=max(4,round(L/2.822))
            bay=L/count
            for a in range(count):
                u=(a+.5-count/2)*bay
                if stage>=5 and j==0:
                    if a==count//3:entrance(face,u,bay,DARK)
                    else:shop(face,u,bay)
                    pane(face.offset(0,-.325*d),u,base+pitch+.19,bay-.226,2.396,0,DARK)
                    if a%2==0 or a==count-1:
                        face(u+(.377 if a==count-1 else -.377)*bay,0,-.114,.43,H,.537,STONE,"support")
                    face(u,base+pitch,-.095,bay,1.015,.104,"#52646b","balustrade")
                    face(u,base+pitch+1,-.095,bay,.083,.118,DARK,"rail")
                    face(u,H-.421,-.113,bay,.457,.379,PALE,"beam")
                    continue
                if j==0 and a>=2:
                    if a==count//3:entrance(face,u,bay,DARK)
                    else:shop(face,u,bay)
                    pane(face,u,base+pitch-.124,bay-.116,2.523,.015,DARK)
                else:
                    if j==2 and a in (2,count-3):entrance(face,u,bay,COCOA)
                    else:pane(face,u,.596,bay*.591,1.842)
                    pane(face,u,base+pitch+.59,bay*.544,1.551)
        for sign in (-1,1):
            x=(sign*.564-.022)*w
            face=f.offset(x,.662*d,sign*math.pi/2)
            length=d*.326
            count=max(2,round(length/2.671))
            for a in range(count):
                u=(a+.5-count/2)*length/count
                shop(face,u,length/count)
                if stage>=5:
                    face(u,base+pitch,-.059,length/count,1.035,.119,"#52646b","balustrade")
                    face(u,H-.437,-.081,length/count,.49,.204,PALE,"beam")
                    continue
                pane(face,u,base+pitch+.077,length/count-.119,2.246,0,DARK)

    def ground(f,j,u,a,k,c,step,count):
        if number==F6:return
        if number==P3:
            if j%2:
                shop(f,u,step)
                return
            if (c-.5)*step<.213*w:return
            if (c-1.5)*step<.213*w:
                if stage>=5:steps(f,u,step,STONE,0,.392)
                else:entrance(f,u,step,STONE)
            else:shop(f,u,step)
        elif number==P2:
            if j==0 and a==count//2+1:entrance(f,u,step,DARK)
            else:shop(f,u,step)
        elif number==P8:
            if j==2 and k==round(.238*count):entrance(f,u,step,COCOA)
            elif not (j%2 and k==0):pane(f,u,1.102,step*.488,1.463)
        elif number==P18:
            if j==2 and k==round(.2*count):
                if stage>=5:steps(f,u,step,DARK,0,.29)
                else:entrance(f,u,step,DARK)
            elif j==4 or stage>=6 and j==3 and a>=2:shop(f,u,step)
            else:pane(f,u,1.035,step*.619,1.391,.02,COCOA)
            if stage>=5 and j==2 and k!=round(.2*count):
                for i in range(-3,4):f(u+i*step*.089,.986,.191,.043,1.511,.104,COCOA,"bars")
        elif stage>=5 and j==0 and c==0:steps(f,u,step,BRICK,.274,.531)
        elif j==0 and c==0:entrance(f.offset(0,.274),u,step,BRICK)
        elif k>0:pane(f,u,1.186,step*.471,1.468)

    def strip(f,j,L):
        end=j%2==1 or j>2
        if number in (P2,P8) and end:count=max(5,2*round((L/3-1)/2)+1)
        elif number==S8 and not end:count=max(11,2*round((L/2.896-1)/2)+1)
        else:count=max(2,2*round(L/(5.05 if number==F6 else 5.841)))
        if stage>=6 and number==P18 and j==3:count=max(5,2*round((L/2.826-1)/2)+1)
        step=L/count
        start=2 if number==F6 else 1
        H=base+pitch*start
        limit=n-int(stage>=4 and number==F6)
        top=h if limit==n else h-pitch
        for a in range(count):
            u=(a+.5-count/2)*step
            c=abs(a+.5-count/2)
            k=min(a,count-1-a)
            if stage>=3:ground(f,j,u,a,k,c,step,count)
            paint=wall
            depth=.174
            mute=False
            if number==S8:
                if not end:
                    mute=k==0
                    if k in (1,2) or j==2 and c<2:paint=BRICK
                    if j==0 and c==0:
                        f(0,0,.131,step,h,.302,"#437080","shaft")
                        for i in range(1,n):
                            y=base+i*pitch
                            f(0,y,.287,step-.12,pitch-.118,.098,"#3d6879","pane","clear")
                            f(0,y,.338,.082,pitch,.065,PALE,"mullion")
                            f(0,y+1.451,.338,step,.082,.065,PALE,"transom")
                        continue
                depth=.435 if paint==BRICK else .258
            if number==P18:
                paint=STONE if k%5==1 else CREAM
                depth=.432 if k%3 else .159
                if stage>=6 and j==3:
                    paint=STONE if c==0 else CREAM
                    depth=.163 if c==0 else .533
            if number==P3:
                paint="#b7aeb1" if (k%4==0 or end and a>count*.5) else "#a29a99"
                depth=.432 if k%3 else .219
            if number==P8:
                paint=CREAM if (j==0 and k%4>0 or end and c<2 or j==2 and c<1) else wall
                if stage>=5 and end and c>1:paint=wall
                mute=end and k==0
                depth=.369 if paint==wall else .134
            if number==P2:
                paint="#8f8985" if c<1 or end and c<2 else wall
                mute=end and k==0
                depth=.213 if paint==wall else .366
            if number==F6:
                paint="#aa9b88" if k%4==1 else wall
                depth=.163 if k%3==1 else .432
                f(u+.416*step,H,.274,step*.157,top-H,.582,PALE,"pier")
            if stage>=3:
                active=False
                if number==P8:active=(end and c==0 or j==0 and k%4==0 or j==2 and k%5==2)
                if number==P2:active=(end and c==0 or not end and (c<1 or k==2))
                if number==P3:active=(not end and (c<1 or k%5 in (1,3)))
                if number==S8:active=(end and c<1 or j==0 and c==1 or j==2 and c==2)
                if number==F6:active=(end and c<1 or not end and (k in (2,3) or c<1) or j==2 and k==0)
                if number==P18:active=(j==4 and k==0 or j in (0,2) and (k%5==1 or c<1) or j==3 and c<1)
                if stage>=5:
                    if number==P18 and j==2:active=k%5 in (1,3) or c<1
                    if stage>=6 and number==P18 and j==3:active=k==0
                    if number==P2 and not end and c<2:paint="#888282"
                    if number==P3 and not end and c<1 and a<count/2:active=False
                if active:
                    for i in range(start,limit):balcony(f,u,base+i*pitch,step,paint,j,i,a)
                    continue
            f(u,H,depth/2-.012,step-.014,top-H,depth+.024,paint,"field")
            if stage>=5:decoration(f,u,depth,step,H,top,j,a,k,count)
            for i in range(start if stage>=3 or number in (P18,F6,P3) else 0,limit):
                if mute:continue
                width=.417 if number==S8 and k in (1,2) else .583
                if stage>=5:
                    if number==P18 and j==4:width=.439
                    if stage>=6 and number==P18 and j==3:
                        width=.414 if c==0 else .491
                        if c==0 and i%2:
                            f(u,base+i*pitch+.432,depth+.079,step*.441,2.098,.088,COCOA,'recess')
                    if number==P8 and end:width=.425
                    resident(f,u,base+i*pitch+.818,depth,min(1.823,width*step),j,i,a)
                pane(f,u,base+i*pitch+.818,min(1.823,width*step),1.481,depth if i>=start else 0)

    def folded(f):
        # Clockwise in plan, with a concave turn at B.
        A,B,C,D,E,G=[(a*w,b*d) for a,b in
            ((.484,.445),(-.276,.407),(-.337,.911),(-.511,.338),(-.404,-.489),(.484,-.511))]
        pts=[B,A,G,E,D,C]
        H=base+pitch
        for j,((u,v),(x,z)) in enumerate(zip(pts,pts[1:]+pts[:1])):
            L=math.hypot(x-u,z-v)
            face=f.offset((u+x)/2,(v+z)/2,math.atan2(v-z,x-u))
            face(0,0,-.116,L,H,.242,"#b19b85","podium")
            face(0,H,-.116,L,h-H,.242,wall)
            strip(face,j,L)
        for U,V,T in ((B,A,G),(B,G,E),(B,E,D),(B,D,C)):
            def p(pt,y):return f.point(pt[0],y,pt[1])
            tri(p(U,h),p(V,h),p(T,h),DARK)
            tri(p(T,0),p(V,0),p(U,0),STONE)

        if stage>=4:
            metal="#b4a9a4"
            r=min(d*.126,2.677)
            u,v=p((-.324*w,.041*d),h+r),p((.364*w,.041*d),h+r)
            a,b,c,e,g,l=[p(pt,h) for pt in (A,B,C,E,G,D)]
            quad(b,a,v,u,metal)
            tri(a,g,v,metal)
            quad(g,e,u,v,metal)
            for x,z in ((e,l),(l,c),(c,b)):tri(x,z,u,metal)
            f(.02*w,h+r-.06,.041*d,.688*w,.134,.18,metal,"ridge")
            f(.045*w,h,-.024*d,.481*w,r+.39,.296*d,STONE,"attic")
            f(.045*w,h+r+.365,-.024*d,.489*w,.125,.307*d,metal,"cap")
            for sign in (-1,1):
                x=w*(.045+sign*.221)
                f(x,h,sign*.276*d,.071*w,r+.216,.324*d,PALE,"landing")
                f(x,h+r+.166,sign*.276*d,.073*w,.142,.339*d,metal,"cap")
            for i in range(round(w/3.05)):
                outlet(f,w*((i+.5)/round(w/3.05)-.5)*.599,d*.061,h,r+.718)
            for x in (-.37,-.103,.14,.348):
                for sign in (-1,1):outlet(f,x*w,.341*d*sign,h,r*.618)

    def notched(f,y,rise,metal,breaks):
        # A hip with selected bays recut into a setback roof terrace.
        # Each cut is expressed in roof fractions for one face only.
        end=min(.164*w,.448*d)
        L=w/2-end
        for sign in (-1,1):
            face=f.offset(0,0,0 if sign==1 else math.pi)
            def p(u,v):return face.point(u,y+rise*(1-2*v/d),v)
            cuts=breaks.get(sign,())
            pts=[(-w/2,-L,0)]+[(s*L,s*L,q) for s,q in cuts]+[(w/2,L,0)]
            for (a,l,c),(b,r,nxt) in zip(pts,pts[1:]):
                z=(.5-c)*d
                quad(p(a,z),p(b,z),p(r,0),p(l,0),metal)
                if c:
                    face((a+b)/2,y-.001,z,(b-a),2*rise*c,.064,PALE,"curb")
                    face((a+b)/2,y+.024,d*.495,b-a,.327,.137,PALE,"guard")
                if c!=nxt:
                    A,B=p(b,z),p(b,(.5-nxt)*d)
                    tri(A,B,face.point(b,y,min(z,(.5-nxt)*d)),STONE)
            tri(face.point(w/2,y,-d/2),p(L,0),p(w/2,d/2),metal)
        f(0,y+rise-.037,0,L*2,.124,.168,metal,"ridge")


    def outlet(f,x,z,y,r):
        f(x,y,z,.431,r,.469,STONE,"flue")
        f(x,y+r-.064,z,.502,.123,.546,DARK,"vent")
        f(x,y+r+.05,z,.589,.086,.588,PALE,"hood")

    def crown(f):
        y=h+.142
        r=min(.129*d,2.697)
        metal="#bab1a9"
        if number==S8:
            notched(f,y,r,metal,{1:[(-.944,.095),(-.629,0),(.594,.109),(.899,0)],
                                 -1:[(-.948,.152),(-.606,0),(.517,.152),(.861,0)]})
            f(0,y,-.041*d,.231*w,r+.148,.234*d,metal,"attic")
            f(0,y+r+.121,-.041*d,.24*w,.151,.239*d,metal,"cap")
            f(.028*w,y,.209*d,.112*w,r+.207,.124*d,PALE,"stair head")
            f(.028*w,y+r+.18,.209*d,.12*w,.141,.129*d,metal,"cap")
            for x in (-.36,-.25,-.145,.147,.259,.367):
                for sign in (1,-1):outlet(f,x*w,sign*.211*d,y,r*.863)
        elif number==P8:
            notched(f,y,r,"#c9bfb7",{sign:[(-.954,.066),(-.722,0),(.277,.067),(.546,0)] for sign in (-1,1)})
            f(0,y,-.159*d,w*.479,r+.344,.097*d,STONE,"attic")
            f(0,y+r+.272,-.159*d,w*.493,.164,.109*d,PALE,"cap")
            for x in (-.36,-.294,-.226,-.117,-.038,.052,.161,.223,.318):
                for i in (0,1):outlet(f,x*w+i*.462,(.111-i*.109)*d,y,r+.402-i*.144)
        elif number==P2:
            roof_field(f,w,d,y,r,metal,d*.498)
            f(.018*w,y,-.11*d,.666*w,r+.651,.249*d,"#928985","attic")
            roof_field(f.offset(.018*w,-.11*d),w*.681,d*.258,y+r+.651,.41,metal,0)
            for x in (-.284,.016,.321):
                f(x*w,y,-.222*d,.912,r+1.173,.073*d,PALE,"landing")
                f(x*w,y+r+1.155,-.222*d,1.121,.15,.085*d,DARK,"cap")
            for x in (-.281,-.062,.172,.252):
                outlet(f,x*w,d*.186,y,r*.934)
        elif number==P3:
            roof_field(f,w,d,y,r,metal,0)
            count=max(3,round(w/14.89))
            for sign in (-1,1):
                for k in range(count):
                    x=w*((k+.5)/count-.5)
                    roof_field(f.offset(x,sign*.311*d,math.pi/2),.385*d,w/count-.069,y,r*.773,metal,.147*d)
                for x in (-.349,-.244,-.137,.128,.203,.248,.291,.388):
                    outlet(f,x*w,sign*.176*d,y,r+.348)
            f(-.024*w,y,0,.343*w,r+.322,d*.136,STONE,"attic")
            f(-.024*w,y+r+.31,0,.35*w,.147,d*.143,metal,"cap")
        elif number==F6:
            y-=pitch
            # The inner roof remains continuous between the six hip fields.
            f(0,y,0,w,.19,d,DARK,"terrace")
            for j,(a,b) in enumerate(((-.498,-.216),(-.216,.216),(.216,.498))):
                for sign in (-1,1):
                    x=(a+b)*w*.5
                    k=(b-a)*w
                    t=.376*d if j!=1 else .462*d
                    z=sign*t/2
                    f(x,y,z,k,pitch,t,PALE,"attic")
                    f(x,y+pitch,z,k+.042,.169,t+.181,metal,"eaves")
                    roof_field(f.offset(x,z),k+.042,t+.181,y+pitch+.169,r*.571,metal,t*.424)
                    for i in range(max(2,round(k/3.2))):
                        u=k*((i+.5)/max(2,round(k/3.2))-.5)
                        pane(f.offset(x,sign*t,math.pi if sign<0 else 0),u,y+.487,1.551,1.98)
                    outlet(f,x+k*.167,z,y+pitch,r*.699)
                    if j!=1:
                        for i in range(5):
                            u=x+(i/4-.5)*(k-.187)
                            f(u,y+.143,.491*d*sign,.122,pitch-.141,.127,PALE,"trellis")
                            f(u,y+pitch-.122,.432*d*sign,.126,.159,.156*d,PALE,"beam")
                        f(x,y+pitch-.133,.491*d*sign,k,.192,.197,PALE,"lintel")
                        f(x,y,.49*d*sign,k,1.119,.12,STONE,"guard")
            f(0,y+pitch,0,.169*w,r*.821,.144*d,STONE,"head")
            f(0,y+pitch+r*.821,0,.176*w,.136,.151*d,metal,"cap")

    def structure(f):
        if number==P18:return folded(f)
        H=base+pitch*(2 if number==F6 else 1)
        if number==P3:
            for a,b in ((-.5,-.211),(.21,.5)):
                f((a+b)*w/2,0,0,(b-a)*w,H,d,STONE,"podium")
            for x in (-.193,-.056,.061,.196):
                for z in (-.455,-.15,.15,.455):
                    f(w*x,0,d*z,.634,H,.531,STONE,"pier")
                f(w*x,H-.369,0,.674,.401,d,STONE,"beam")
        elif number==F6:
            f(0,0,0,w,H,d,"#89725a","base")
            if stage>=5:
                f(-.022*w,H-pitch-.126,d*.662,1.135*w,.172,d*.332,STONE,"deck")
                f(.521*w,0,0,.042*w,H,d,"#89725a","return")
            f(-.022*w,0,d*.662,1.128*w,H-pitch if stage>=5 else H,d*.326,"#89725a","retail")
            f((-.543 if stage>=5 else -.532)*w,0,0,.086*w if stage>=5 else .074*w,H,d,"#89725a","retail")
            f(-.022*w,H,d*.662,1.135*w,.158,d*.332,STONE,"deck")
            if stage>=3:retail(f,H)
        else:f(0,0,0,w,H,d,BRICK if number==S8 else STONE if number==P2 else wall,"base")
        top=h-pitch if stage>=4 and number==F6 else h
        f(0,H,0,w,top-H,d,wall)
        f(0,top,0,w,.146,d,DARK,"roof")
        if stage>=4:crown(f)
        for face,j,L in faces(f,w,d):strip(face,j,L)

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
    x,sign={P18:(.246*w,-1),P8:(-.167*w,-1),P3:(-.277*w,1),
            P2:(.135*w,1),F6:(-.159*w,1),S8:(0,1)}[number]
    h=n*P
    yaw=0 if sign==1 else 180
    z=sign*d/2
    return [[x,2.185,z+sign*13,yaw,2.8,38],
            [-x+sign*4,h*.542,-z-sign*14,(180-yaw)+15,1,39],
            [w*.19,h+16,d*.5+16,-26,-38,57],
            [-w*.32,h+13,-d*.5-13,151,-33,58]]
