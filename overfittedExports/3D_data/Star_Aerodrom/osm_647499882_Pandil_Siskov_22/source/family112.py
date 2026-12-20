"""Star Aerodrom 112. Per-site local geometry in metres."""
import math

F4,P22,V2,P1,K10,K17=669008858,647499882,958625690,958634683,35821855,958633150
PLANS={F4:("osm_669008858",45.12,19.23,11,-57.37),P22:("osm_647499882",42.6,17.22,8,-10.91),
       V2:("osm_958625690",66.2,12.21,9,-11),P1:("osm_958634683",45.26,16.76,11,-59),
       K10:("osm_35821855",29.74,11.82,2,31.84),K17:("osm_958633150",68.23,19.4,11,-62.1)}
LABELS={F4:"Franjo Kluz 4",P22:"Pandil Siskov 22",V2:"Vangel Todorovski 2",
        P1:"Pandil Siskov 1",K10:"Kosta Novakovic 10",K17:"Kosta Novakovic 17"}
LIMITS={F4:((32,68),(14,29),(5,18)),P22:((31,68),(13,27),(4,14)),V2:((48,99),(10,22),(4,15)),
        P1:((32,72),(13,28),(5,18)),K10:((17,49),(9,20),(1,4)),K17:((44,102),(14,29),(5,18))}
VIEWS={F4:[9,5,2],P22:[2,3,11],V2:[1,2,9],P1:[13,4,10],K10:[7,8,2],K17:[3,17,5]}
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
        raise ValueError("outside family 112 limits")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    pitch=P
    base=.551
    wall={F4:PALE,P22:CREAM,V2:"#f2d5a5",P1:"#c4b8aa",K10:"#d0bfae",K17:CREAM}[number]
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

    def loggia(f,u,y,size,tone,j,k,a):
        lip={F4:.963,P22:.795,V2:1.111,P1:1.228,K17:1.127}[number]
        paint={F4:"#766254",P22:"#925946",V2:"#da8c6b",P1:"#b49c82",K17:GOLD if k in (1,2) else "#68636a"}[number]
        if number==K17 and stage==6:
            paint="#d7a544" if k==1 else "#817b7e" if j==0 else "#696469"
            lip=1.258 if j==0 else 1.032
        if number==V2 and a%3==0:paint=PALE
        low=.825 if number==P22 else .24 if number==F4 else .613
        f(u,y-.163,lip*.49,size-.012,.187,lip+.103,paint,"slab")
        f(u,y,.061,size*.802,2.411,.145,DARK,"frame")
        f(u,y+.081,.155,size*.719,2.222,.116,GLASS,"pane","clear")
        f(u,y+.047,.206,.063,2.323,.071,PALE,"mullion")
        f(u,y+pitch-.161,lip*.49,size-.014,.162,lip+.105,paint,"soffit")
        f(u,y,lip-.061,size-.022,low,.117,paint,"solid guard")
        f(u,y+1.031,lip-.069,size-.02,.081,.093,CREAM if number in (P1,K17) else DARK,"rail")
        for sign in (-1,1):
            x=u+sign*(size*.5-.068)
            f(x,y+low-.034,lip-.065,.062,1.103-low,.093,DARK,"post")
            if number==V2 and ((a==0 and sign==-1) or (stage>=5 and j==1 and k==0 and sign==1)):
                f(x,y,lip*.49,.125,low,lip,paint,"return")
                f(x,y+1.04,lip*.49,.061,.061,lip,DARK,"return rail")
            else:f(x,y,lip*.46,.113,pitch-.139,lip*.931,tone,"reveal")
        if stage>=5:
            key=37*a+13*j+int(y/pitch)*7
            if (key%17<changes or number==P1 and key%9<changes):
                f(u,y+1.106,lip-.083,size-.199,pitch-1.26,.092,GLASS,"pane","clear")
                for k in (-1,0,1):
                    f(u+k*(size-.239)/3,y+1.036,lip-.032,.058,pitch-1.15,.087,CREAM,"mullion")
                f(u,y+2.356,lip-.029,size-.143,.073,.071,CREAM,"transom")
            elif key%8<changes:
                awn="#438475" if number==V2 else PALE
                f(u,y+2.649,lip*.492,size-.144,.158,lip+.095,awn,"awning")
                f(u,y+2.433,lip-.052,size-.126,.246,.139,awn,"blind")
                if number in (V2,P1):
                    for k in range(6):
                        f(u+(k-2.5)*(size-.174)/6,y+2.439,lip+.019,(size-.172)/12,.24,.016,CREAM,"stripe")
            if number not in (P22,F4):
                f(u,y+.771,lip-.061,size-.097,.048,.073,PALE,"rail")
                for k in range(5):f(u+(k-2)*size*.155,y+.666,lip-.071,.036,.388,.058,DARK,"post")

        if number==F4:
            for i in range(5):f(u,y+.349+i*.137,lip-.06,size-.097,.049,.051,DARK,"slat")

    def condenser(f,u,y,t):
        f(u,y,t+.127,.719,.476,.281,CREAM,"ac")
        for line in range(4):
            f(u,y+.076+line*.098,t+.263,.472,.033,.049,STONE,"grille")

    def trims(f,u,y,t,step,a,j,i):
        key=13*a+5*i+17*j
        if key%11<changes and number!=K10:
            condenser(f,u+.127*step,y+.194,t)
        if key%17<changes:
            depth=.313 if key%2 else .778
            f(u,y+2.396-depth,t+.149,min(step*.531,1.802),depth,.117,PALE,"blind")
        if number==V2:
            f(u,y+.689,t+.13,step*.622,.105,.348,COCOA,"sill")
            for k in range(4):
                f(u,y+.813+k*.148,t+.277,step*.602,.074,.059,"#653933","rail")
            for k in (-1,1):
                f(u+k*step*.267,y+.74,t+.271,.046,.612,.057,DARK,"post")
        if number==P1:
            for dy in (.289,.622):
                f(u,y+dy,t+.016,step,.034,.052,"#96846f","joint")
        if number in (P22,K17) and a%4==0:
            f(u+step*.45,y,t+.039,.066,pitch,.095,STONE,"downpipe")

    def street(f,j,u,step,a,count):
        mid=min(a,count-1-a)
        if number==F4:
            if stage>=5:
                for k in range(13):
                    f(u,.256+k*.461,.011,step,.031,.053,"#644d35","joint")
                if j!=1 and a%5<changes:
                    f(u,.313+pitch,.087,.527,.372,.197,STONE,"bracket")
                    condenser(f,u,.28+pitch,.142)
                if j!=1 and (a+2*j)%5<changes:f(u,4.817,.263,.529*step,.822,.097,CREAM,"blind")
            if j==2 and a in (round(count*.28),round(count*.76)):
                entrance(f,u,step,COCOA)
            elif j==1:
                f(u,0,.091,step-.16,5.971,.21,DARK,"shop")
                pane(f,u,.159,step-.302,4.963,.19,DARK)
            else:
                f(u,0,.059,step*.609,5.418,.139,"#524c43","panel")
                pane(f,u,.721,step*.527,1.699,.134)
            if j!=1:pane(f,u,base+pitch+.618,step*.536,1.556,.138)
            return
        if number==K10:
            if stage>=5:
                f(u-step*.475,0,.074,.147,h,.211,wall,"pier")
                for k in range(1,n):f(u,k*pitch+.271,.093,step,.108,.223,STONE,"belt")
                if (a+2*j)%6<changes and a!=count//2:
                    f(u,2.411,.124,step*.612,.159,.304,STONE,"housing")
                    f(u,1.977,.201,step*.596,.47,.129,PALE,"blind")
            if j==0 and a==count//2:
                entrance(f,u,step,COCOA)
            else:pane(f,u,1.138,step*.563,1.262,.111 if stage>=4 else .073,STONE)
            return
        entry=(j==2 and (number==P22 and a==count//2+1 or
                         number==V2 and a in (round((.307 if stage<5 else .506)*count),round((.66 if stage<5 else .766)*count)) or
                         number==K17 and mid==round(.209*count)) or
               j==0 and number==P1 and mid==count//2-3)
        if number==K17 and stage==6:
            if not j and mid==count//2-1 and a%4==1:
                return entrance(f,u+(-.144 if u<0 else .144),step-.349,DARK)
            if j==2 and mid==count//2-1:
                f(u,0,.057,step-.04,2.973,.145,"#837e79","panel")
                pane(f,u,.16,step*.562,2.479,.145,DARK)
                f(u,.11,.44,step-.162,.111,.906,STONE,"step")
                f(u,.716,.301,.072,.76,.116,DARK,"pull")
                condenser(f,u,2.789,.087)
                return
            if j==0 and a%4==1:
                entrance(f,u,step,DARK)
                return
        if entry:
            if stage>=5 and number==K17:
                for s in (-1,1):
                    x=u+s*(step/2+.11)
                    f(x,0,1.441,.117,.204,2.964,STONE,"curb")
                    for k in range(4):
                        f(x,.883-.163*k,1.421,.061,.041,2.956,CREAM,"rail")
                    for k in range(3):f(x,.191,.144+k*1.325,.069,.724,.07,CREAM,"post")
            if stage>=5 and number==V2:
                for s in (-1,1):f(u+s*(step/2-.078),0,1.861,.083,2.794,.091,DARK,"post")
                f(u,2.731,1.43,step+.022,.093,1.047,GLASS,"canopy")
            entrance(f,u,step,DARK if number!=P1 else STONE)
        elif number==K17 and j==2 or number==P22 and j in (0,3):
            pane(f,u,1.018,step*.584,1.592)
        else:
            f(u,0,.089,step-.07,3.257,.201,DARK,"shop")
            pane(f,u,.164,step-.267,2.563,.181,DARK)
            if stage>=5:
                f(u,2.093,.326,step-.192,.088,.097,CREAM,"transom")
                if number==P1 and ((j==0 and a>=count-2) or (j==2 and a<=2)):
                    f(u,2.763,.927,step,.111,1.927,"#7e7770","awning")
                    f(u,2.577,1.842,step,.242,.112,PALE,"fascia")
                elif number==K17 and j==0 and a%4<changes:
                    condenser(f,u,2.769,.399)
            f(u,2.76,.188,step-.043,.46,.452,"#48586d" if number==V2 and mid<3 else STONE,"fascia")

    def strip(f,j,L):
        end=j%2
        if number==K10 and end:
            if stage>=5:
                for k in range(1,n):f(0,k*pitch+.244,.004,L,.046,.049,STONE,"joint")
                for k in (-1,1):f(k*(L*.5-.122),0,.046,.116,h,.123,COCOA,"trim")
                f(1.528,2.646,.051,.37,.391,.181,DARK,"vent")
                for k in range(4):f(1.528,2.685+k*.081,.147,.366,.036,.031,STONE,"grille")
            f(0,0,.011,1.328,h,.098,"#8d887d","panel")
            for i in range(n):pane(f,0,i*pitch+1.013,1.081,1.43,.055,STONE)
            return
        start=2 if number==F4 else 0 if number==K10 else 1
        H=start*pitch+base
        limit=n-1 if number==F4 and stage>=4 else n
        topY=base+pitch*limit
        step0={F4:2.51,P22:2.79,V2:2.873,P1:3.177,K10:3.593,K17:3.206}[number]
        count=max(3,round(L/step0))
        if number in (P1,K17) and not end:count=max(12,2*round(count/2))
        step=L/count
        if number==K17 and stage==6 and not end:
            f(0,0,.514,.347,h,1.065,"#898688","pier")
            f(0,0,1.03,.094,h,.146,STONE,"downpipe")
            if j==0:
                for i in range(count):
                    f((i+.5-count/2)*step,2.852,.41,step-.031,.535,.184,
                      "#7d4d47" if i%7<3 else "#414e63","fascia")
        for a in range(count):
            u=(a+.5-count/2)*step
            k=min(a,count-1-a)
            c=abs(u/step)
            if stage>=3 and not (number==V2 and j==0 and a in (2,count//2,count-3)):
                street(f,j,u,step,a,count)
                if number==F4:active=k%4==1 or j==0 and a==count-1
                elif number==P22:active=not end and (k==0 or k%5==3 or a==count//2) or end and a==count//2
                elif number==V2:active=(j==0 and k%7 in (3,4) or j==2 and (a%6 in (2,3) or a==0) or j==1 and a==count-1)
                elif number==P1:active=(not end and c in (.5,2.5) or end and k==0)
                elif number==K17 and stage==6:
                    if end:active=a==count//2
                    elif j==2:active=k==1 or c==.5 or k>=3 and (c-.5)%5 in (2,3)
                    else:active=k==1 or k>=3 and (c-.5)%4 in (0,3)
                elif number==K17 and stage>=5:active=(not end and (k==1 or c==.5 or c>=2.5 and k%5 in ((3,4) if j==0 else (4,))) or end and a==count//2)
                elif number==K17:active=(not end and (k%5 in (1,4) or c==.5 or j==0 and k%5==3) or end and a==count//2)
                else:active=False
                if active:
                    for i in range(start,limit):loggia(f,u,base+i*pitch,step,wall,j,k,a)
                    continue
            t=.123
            paint=wall
            if number==F4:
                t=.439 if k%4 else .18
                paint="#867663" if k%4==0 else wall
                f(u-step*.416,H,.286,step*.167,topY-H,.594,PALE,"pier")
            if number==P22:
                t=.416 if k%3 else .09
                paint="#b1aeaa" if k%4==1 else CREAM
            if number==V2:
                if j==0 and a in (2,count//2,count-3):
                    f(u,0,.294,step,h,.649,DARK,"shaft")
                    for i in range(n):
                        y=i*pitch+base
                        f(u,y,.622,step-.089,pitch-.1,.139,BLUE,"pane","clear")
                        f(u,y,.693,.099,pitch,.093,CREAM,"mullion")
                        f(u,y+pitch*.435,.706,step,.063,.079,CREAM,"transom")
                    continue
                paint="#d98763" if k%3==1 or end and k==1 else wall
                t=.313 if k%3!=1 else .462
            if number==P1:
                if k==0 and not end:
                    f(u,H,.198,step,h-H,.43,"#a99d90","flank")
                    continue
                paint="#d8cbb1" if c<4 else wall
                t=.638 if c<4 and k%3==2 else .279
            if number==K17:
                paint="#99979a" if j==2 and k>=4 or end and k==1 else CREAM
                t=.557 if k%5 in (0,3) else .273
            if number==K10:
                paint="#9c9184"
                t=.064
            f(u,H,t/2-.012,step-.007,topY-H,t+.024,paint,"field")
            for i in range(max(start,1) if stage>=3 else 0,limit):
                y=base+i*pitch
                width=step*(.531 if number!=P22 else .438 if a%2 else .613)
                if stage>=5:trims(f,u,y,t,step,a,j,i)
                pane(f,u,y+.857,min(1.87,width),1.497,t if i>=start else 0)

    def vents(f,y,rise,pairs,edge=.4):
        for i in range(pairs):
            x=2*w*edge*((i+.5)/pairs-.5)
            for s in (-1,1):
                if s==1 and i%3==2:continue
                z=s*d*(.155 if i%2 else .081)
                H=rise*(1-2*abs(z)/d)+.584
                X=x+s*.271
                f(X,y-.063,z,.374,H+.088,.52,STONE,"vent")
                f(X,y+H,z,.506,.122,.654,PALE,"cap")
                f(X,y+H+.109,z,.308,.038,.44,DARK,"outlet")

    def scallops(f,y,l,x,r):
        metal="#7f6967"
        rise=min(2.917,d*.168)
        mid=(l+x)/2
        # The ridge and slopes terminate exactly on the oblique party line.
        A,B=f.point(l,y,-d/2),f.point(r,y,-d/2)
        C,D=f.point(r,y,d/2),f.point(x,y,d/2)
        U,V=f.point(mid,y+rise,0),f.point(r,y+rise,0)
        quad(A,U,V,B,metal)
        quad(D,C,V,U,metal)
        tri(A,D,U,wall)
        tri(B,V,C,wall)
        f((r+mid)/2,y+rise-.041,0,r-mid,.119,.158,metal,"ridge")
        for sign in (-1,1):
            face=f.offset(0,0,0 if sign==1 else math.pi)
            start,stop=(x,r) if sign==1 else (-r,-l)
            if sign==-1 and stage>=5:stop-=.054*w
            sections=max(5,round((stop-start)/6.447))
            bay=(stop-start)/sections
            for i in range(sections):
                def points(k):
                    u=start+bay*(i+(k+.023)/10.046)
                    dy=.126+(.772 if i%3 else .973)*math.sin(math.pi*k/10)
                    inner=.5*d*(1-dy/rise)
                    return (face.point(u,y-.016,d/2+.577),face.point(u,y+dy,d/2+.577),
                            face.point(u,y+dy,inner),face.point(u,y-.016,d/2))
                for k in range(10):
                    a,b,c,e=points(k)
                    A,B,C,E=points(k+1)
                    quad(a,A,B,b,"#ce8262")
                    quad(b,B,C,c,metal)
                    quad(a,e,E,A,wall)
                    if k==0:quad(e,a,b,c,wall)
                    if k==9:quad(A,E,C,B,wall)
        vents(f,y,rise,max(5,round(w/6.491)),.36)

    def penthouse(f,y):
        # The top floor opens to pergolas on the two long elevations.
        low=y-pitch
        f(0,low,0,w,pitch,.661*d,wall,"penthouse")
        roof_field(f,w,.674*d,y,1.386,"#a39d92",0)
        count=max(2,round(w/14.476))
        bay=w/count
        for sign in (-1,1):
            face=f.offset(0,sign*d/2,0 if sign==1 else math.pi)
            depth=.1695*d
            for a in range(count):
                u=bay*(a+.5-count/2)
                face(u,low-.187,.11,bay,.203,1.114,STONE,"terrace")
                T=bay*.494
                face(u,low,-depth*.5,T,pitch,depth+.164,PALE,"pavilion")
                face(u,y-.07,-depth*.5,T+.193,.224,depth+.571,STONE,"cap")
                for k in (-1,0,1):
                    pane(face,u+k*T*.292,low+.673,min(1.22,T*.214),1.691,.084)
                for side in (-1,1):
                    xx=u+side*(T+bay)*.25
                    pane(face,xx,low+.066,(bay-T)*.389,2.284,-depth)
                    face(xx,low,.021,(bay-T)*.5,.57,.181,PALE,"guard")
                    face(xx,low+.967,.014,(bay-T)*.5,.078,.051,DARK,"rail")
                    for k in range(4):
                        px=xx+(k-1.5)*(bay-T)/8
                        face(px,low+.551,.014,.07,.456,.072,DARK,"post")
                        face(px,y-.159,-depth*.5,.121,.142,depth+.656,STONE,"pergola")
                    face(xx,y-.188,.146,(bay-T)*.5,.162,.148,STONE,"lintel")
        vents(f,y,1.386,max(5,round(w/5.476)))

    def top(f,l,x,r):
        y=h+.147
        if number==V2:
            scallops(f,y,l,x,r)
        elif number==F4:penthouse(f,y)
        elif number==P22:
            rise=min(3.21,d*.151)
            roof_field(f,w+.623,d+.948,y,rise,"#705958",.474*d)
            vents(f,y,rise,max(4,round(w/6.679)),.322)
        elif number==K10:
            rise=min(2.096,d*.137)
            roof_field(f,w+.277,d+.738,y,rise,"#674e46",0)
            if stage>=5:
                for sign in (-1,1):
                    f(0,h-.066,sign*(d/2+.266),w+.286,.237,.274,COCOA,"gutter")
                    for k in (-1,1):
                        f(k*(w/2-.188),.063,sign*(d/2+.165),.114,h,.193,COCOA,"downpipe")
                for k in (-1,1):
                    f(k*w*.081,h-.061,d*.116,.291,rise+.276,.356,COCOA,"vent")
                    f(k*w*.081,h+rise+.209,d*.116,.406,.099,.444,STONE,"cap")
            for sign in (-1,1):
                face=f.offset(sign*w/2,0,sign*math.pi/2)
                count=max(22,round(d/.264))
                for i in range(count):
                    u=(i+.5-count/2)*d/count
                    face(u,y-.191,.168,d/count-.008,rise*(1-2*abs(u)/(d+.738))+.166,
                         .099,COCOA if i%3 else "#694533","board")
        else:
            rise=min(2.29,d*(.109 if number==P1 else .099))
            metal="#b5b0a7" if number==K17 else "#c4bcb0"
            roof_field(f,w+.614,d+1.516,y,rise,metal,0)
            for sign in (-1,1):
                face=f.offset(0,sign*d/2,0 if sign==1 else math.pi)
                face(0,y-.131,.462,w+.542,.182,1.523,CREAM,"fascia")
                if number==K17:
                    p=lambda u,v:face.point(u,y+rise*(1-v)+.027,v*(d/2+.758)-(d/2 if stage>=5 else 0))
                    quad(p(-.061,0),p(-.061,1),p(.061,1),p(.061,0),DARK)
            vents(f,y,rise,max(6,round(w/4.051)),.46)

    def structure(f):
        H=base+pitch*(2 if number==F4 else 0 if number==K10 else 1)
        low={F4:"#8a7259",P22:"#645f5d",V2:STONE,P1:"#ae9d8b",K10:"#92877b",K17:"#a9a7a5"}[number]
        l,r,x=-w/2,w/2,-w/2
        if number==V2:
            l,r,x=-.536*w,.464*w,-.387*w
            # The west party line meets an angled adjoining wing.
            A,B,C=(x,0,d/2),(x,0,-d/2),(l,0,-d/2)
            a,b,c=(x,h,d/2),(x,h,-d/2),(l,h,-d/2)
            quad(C,A,a,c,wall)
            quad(C,c,b,B,wall)
            tri(a,b,c,DARK)
            tri(A,C,B,STONE)
        if number==F4 and stage>=3:
            f(l+.003,0,0,.0194,h+.154,d,PALE,"joint")
            if stage>=5:
                for sign in (-1,1):
                    f(r-.317,h-pitch,sign*.402*d,.531,pitch,.195*d,PALE,"fin")
                    f(r-.337,h-.1,sign*.402*d,.712,.201,.198*d,STONE,"cap")
        center=(x+r)/2
        f(center,0,0,r-x,H,d,low,"podium")
        section=h-pitch if number==F4 and stage>=4 else h
        f(center,H,0,r-x,section-H,d,wall)
        f(center,section,0,r-x,.156,d,DARK,"roof")
        if stage>=4:top(f,l,x,r)
        for j in range(4):
            if j==3 and number in (V2,F4):continue
            u,z,L=[(center,d/2,r-x),(r,0,d),((r+l)/2,-d/2,r-l),(l,0,d)][j]
            strip(f.offset(u,z,j*math.pi/2),j,L)

    f=basis(0,0)
    if stage>=2:structure(f)
    else:
        f(0,0,0,w,h,d,wall)
        f(0,h,0,w,.156,d,DARK,"roof")
        for j in range(4):
            if j==3 and number==F4:continue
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
    x,sign={F4:(.21*w,-1),P22:(-.073*w,-1),V2:(-.09*w,-1),
            P1:(.15*w,1),K10:(0,1),K17:(-.274*w,-1)}[number]
    h=n*P
    yaw=0 if sign==1 else 180
    z=sign*d/2
    return [[x,2.185,z+sign*13,yaw,2.8,38],
            [-x+sign*4,h*.542,-z-sign*14,(180-yaw)+15,1,39],
            [w*.19,h+16,d*.5+16,-26,-38,57],
            [-w*.32,h+13,-d*.5-13,151,-33,58]]
