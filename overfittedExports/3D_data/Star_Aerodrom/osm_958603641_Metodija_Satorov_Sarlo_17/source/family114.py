"""Star Aerodrom 114, six local prototypes in metres."""
import math

MALL,HOSP,J68,J26,R12,S17=189887862,476196730,136173510,37997013,39301466,958603641
PLANS={MALL:("osm_189887862",88.4,71.9,2,217),
       HOSP:("osm_476196730",62.9,51.9,2,123),
       J68:("osm_136173510",68.4,23.1,6,128),
       J26:("osm_37997013",64.8,17.1,5,38),
       R12:("osm_39301466",73.6,21.4,4,32),
       S17:("osm_958603641",45.1,17.4,10,302)}
LABELS={MALL:"Retail centre 189887862",HOSP:"Hospital 476196730",J68:"Jane Sandanski 68",
        J26:"Jane Sandanski 26",R12:"Rudi Cajavec 12",S17:"Metodija Satorov Sarlo 17"}
LIMITS={MALL:((63,112),(54,87),(2,4)),HOSP:((46,88),(39,68),(1,5)),
        J68:((38,91),(17,31),(4,11)),J26:((36,94),(14,27),(4,9)),
        R12:((38,97),(16,28),(3,7)),S17:((31,72),(14,27),(5,17))}
VIEWS={MALL:[5,15,3],HOSP:[13,2,11],J68:[0,1,16],J26:[2,8,11],R12:[0,1,11],S17:[4,5,1]}


def closeups(num,w,d,n):
    x,z={MALL:(0,.196),HOSP:(.03,.311),J68:(0,.454),J26:(.236,.464),
         R12:(0,.463),S17:(0,.478)}[num]
    x*=w
    z*=d
    return [[x,2.1,z+12,0,2,35],[x+3,max(3.12,2.91*n*.65),z+14,-12,0,39],
            [x+9,3*n+22,z+14,-29,-50,55],[x-10,3*n+12,z-22,149,-32,45]]

P=2.95
WHITE,IRON,GLASS,STONE="#eeeae0","#41494d","#596673","#a39d92"


def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number])) and 0<=changes<=4 and stage in range(6)):
        raise ValueError("outside family 114 limits")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    def box(x,y,z,a,b,c,color,tag="wall",finish=None,roll=0,yaw=0):
        assert min(a,b,c)>0,(a,b,c,tag)
        row=[round(v,5) for v in (x,y+b/2,z,a,b,c)]+[color,tag,0,roll,yaw]
        if finish:row.append({"finish":finish})
        rows.append(row)
    def face(x,z,nx,nz):
        def f(u,y,t,a,b,c,color,tag="wall",finish=None):
            box(x+nz*u+nx*t,y,z-nx*u+nz*t,a if nz else c,b,c if nz else a,color,tag,finish)
        return f
    def pane(f,u,y,a,b=1.48,t=0):
        f(u,y-.047,t+.043,a+.13,b+.094,.102,WHITE,"frame")
        f(u,y,t+.109,a,b,.056,"#627078","pane","clear")



        if stage>=5:
            count=max(1,round(a/1.065))
            for i in range(1,count):
                f(u+a*(i/count-.5),y,t+.142,.048,b,.047,WHITE,"mullion")
            state=round(u*13+y*7+a*3+number)%17
            if changes and state<changes*2:
                drop=b*(.226+.082*state)
                f(u,y+b-drop,t+.171,a+.071,drop,.039,"#d4cfbe","screen")
                f(u,y+b-.021,t+.132,a+.095,.104,.123,WHITE,"roller")
            f(u,y-.081,t+.087,a+.143,.059,.209,STONE,"sill")

    def quad(A,B,C,D,tint):
        for p in (A,B,C,A,C,D):mesh["xyz"].extend(p)
        mesh["colors"].extend([tint,tint])
    def fold(x,z,a,h,b,tint,rise,along_z=False,jump=0):
        # Paired sealed roof halves. A higher lip on the second half
        # forms the short vertical flashing visible over the end wall.
        trim=WHITE if number in (J68,J26) else tint
        if along_z:a,b=b,a
        for sign in (-1,1):
            H=h+rise+(jump if sign>0 else 0)
            lo=-a*.5*sign
            hi=-lo
            v=sign*b*.5
            def p(u,y,v):
                return (x+v,y,z-u) if along_z else (x+u,y,z+v)
            A,B,C,D=p(lo,H,0),p(lo,h+.19,v),p(hi,h+.19,v),p(hi,H,0)
            E,F,G,J=p(lo,h-.11,0),p(lo,h-.11,v),p(hi,h-.11,v),p(hi,h-.11,0)
            quad(A,B,C,D,tint)
            quad(E,J,G,F,trim)
            quad(E,F,B,A,trim)
            quad(F,G,C,B,trim)
            quad(G,J,D,C,trim)
            quad(J,E,A,D,trim)
        box(x,h+rise+jump-.064,z,.121 if along_z else a,.111,a if along_z else .121,STONE,"ridge")
    def finalize():
        if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
        return rows
    def hip(x,z,a,h,b,rise,tint):
        # Four joined slopes spanning a low, horizontal ridge.
        def tri(A,B,C):
            for point in (A,B,C):mesh["xyz"].extend(point)
            mesh["colors"].append(tint)
        run=max(a*.164,a*.5-b*.438)
        y=h+.144
        L,R=x-a/2,x+a/2
        B,F=z-b/2,z+b/2
        p,q=(x-run,h+rise,z),(x+run,h+rise,z)
        quad(p,(L,y,F),(R,y,F),q,tint)
        quad(q,(R,y,B),(L,y,B),p,tint)
        tri((L,y,F),p,(L,y,B))
        tri((R,y,B),q,(R,y,F))
        box(x,h-.087,z,a,.232,b,"#887464","fascia")
        box(x,h+rise-.063,z,2*run,.137,.139,tint,"ridge")


    def roof():
        def vent(x,z,a,H):
            box(x,h+.038,z,a,H,a*.826,STONE,"vent")
            box(x,h+H,z,a+.059,.148,a*.864+.072,IRON,"cap")
        if number==MALL:
            # Raised red central bar above the dark membrane and glazed strip
            box(0,h+.153,d*.085,w*.709,1.298,d*.197,"#a36b5f","attic")
            hip(0,d*.085,w*.717,h+1.423,d*.206,.807,"#a35650")
            for side in (-1,1):
                X=w*.257*side
                box(X,h+.16,-d*.035,w*.081,1.197,d*.129,"#a56456","plant")
                fold(X,-d*.035,w*.087,h+1.317,d*.131,cap,.669,True)
                for k in range(3):vent(X+side*.013*k*w,.121*d,.61,2.724)
            box(0,h+.152,-d*.144,w*.113,.725,d*.236,"#48565e","skylight")
            for k in range(8):
                box(0,h+.842,d*(-.257+k*.032),w*.119,.112,.088,IRON,"rib")
            for side in (-1,1):
                for k in range(4):vent(side*w*.386,d*(.109-.046*k),.727,1.121)
        elif number==HOSP:
            # Each outer bar spans several wards and has its own pitch.
            for x,z,length,c,parts in [(-17.25,14,24.5,17.4,3),(18.5,15,19,16,2),
                                (-21.45,-23.25,15.7,8.15,2),(17.85,-23.4,19.7,9.3,2)]:
                step=length*w/(W*parts)
                for k in range(parts):
                    X=x*w/W+step*(k+.5-parts/2)
                    fold(X,z*d/D,step-.018,h+.177,c*d/D+.463,"#9f6452",(1.471+.337*(k%2)) if stage<5 else .641+.125*(k%2),True)
            hip(-.019*w,-.042*d,.483*w,h+.174,.732*d,1.417,"#9f6b56")
            box(-.031*w,h+.113,-.038*d,w*.219,2.154,d*.418,"#915e4e","service")
            box(-.031*w,h+2.251,-.038*d,w*.227,.222,d*.422,"#a77b68","roof")
            vent(.049*w,-.084*d,1.581,2.861)
            vent(.033*w,-.019*d,1.103,2.983)
        elif number==J68:
            for i in range(sections):
                x=(i+.5-sections/2)*a
                for side in (-1,1):
                    hip(x,side*d*.304,a-.012,h+.202,d*.368,1.68,"#9d5148")
                    for sign in (-1,1):
                        X=x+sign*.187*a
                        box(X,h-.064,side*d*.433,a*.14,1.291,d*.147,color,"attic")
                        fold(X,side*d*.433,a*.152,h+1.177,d*.164,cap,1.111,True)
                        pane(face(X,side*d*.5065,0,side),0,h+.134,a*.107,.788)
                fold(x-a*.192,0,a*.498,h+.13,d*.37,cap,1.469,True)
                vent(x-a*.302,0,.776,1.682)
        elif number==J26:
            fold(0,0,w+.491,h+.168,d*1.026,"#6b946d",2.029)
            for i in range(sections):
                x=(i+.5-sections/2)*a
                for sign in (-1,1):
                    f=face(x,sign*.46*d,0,sign)
                    t=h-p
                    f(0,t,.226,a,p,.521,"#78a06e","mansard")
                    ribs=max(6,round(a/.611))
                    for k in range(ribs):
                        f(a*((k+.5)/ribs-.5),t,.49,.038,p,.094,"#598657","standing seam")
                    count=max(5,round(a/3.331))
                    for k in range(count):
                        u=(k+.5-count/2)*a/count
                        if abs(u)<a*.136:continue
                        b=a/count*.701
                        f(u,t+.211,.462,b,2.59,.861,"#5b8056","dormer")
                        pane(f,u,t+.583,b*.829,1.726,.862)
                        f(u,t+2.731,.494,b+.331,.174,1.023,"#406141","flashing")
                for k in range(4):
                    vent(x+(k-1.5)*a*.182,d*((k%2)*.301-.159),.449,1.943)
        elif number==R12:
            hip(0,0,w+.87,h+.195,d+.813,1.966,"#8d7362")
            for i in range(sections):
                x=(i+.5-sections/2)*a
                box(x,h+.057,-.054*d,a*.267,2.215,d*.163,"#9b7866","headhouse")
                box(x,h+2.236,-.054*d,a*.278,.209,d*.181,"#b5a396","flashing")
                for sign in (-1,1):
                    for k in range(2):vent(x+sign*.274*a,d*(.136-.341*k),.567,1.931)
        else:
            hip(0,0,w+.68,h+.161,d*1.019,1.386,"#ddd5c5")
            box(0,h+.112,-.183*d,w*.453,1.481,d*.203,"#ccbda8","headhouse")
            box(0,h+1.566,-.183*d,w*.473,.152,d*.217,WHITE,"roof")
            count=max(5,round(w/4.532))
            for k in range(count):
                x=w*.732*((k+.5)/count-.5)
                for side in (-1,1):
                    vent(x+side*.444,d*(.043+side*.068),.439,1.749)
    def deck(plan,y,thick,tint):
        # Slice the concave outline at its horizontal events. Sorted
        # crossing pairs delimit filled trapezia and keep the plaza open.
        levels=sorted(set(z for x,z in plan))
        edges=list(zip(plan,plan[1:]+plan[:1]))
        top=y+thick
        for b,g in zip(levels,levels[1:]):
            spans=[]
            for (x,z),(u,v) in edges:
                if min(z,v)<=b and max(z,v)>=g:
                    dx=(u-x)/(v-z)
                    spans.append((x+(b-z)*dx,x+(g-z)*dx))
            spans.sort(key=sum)
            for (L,l),(R,r) in zip(spans[::2],spans[1::2]):
                if min(R-L,r-l)>1e-6 and abs(L-l)+abs(R-r)<1e-7:
                    box((R+L)/2,y,(b+g)/2,R-L,thick,g-b,tint,"deck")
                    continue
                def stripe(a,b,c):
                    if abs(a[0]-b[0])<1e-7: return
                    for p in (a,b,c):mesh["xyz"].extend(p)
                    mesh["colors"].append(tint)
                stripe((R,top,b),(L,top,b),(r,top,g))
                stripe((l,top,g),(r,top,g),(L,top,b))
                stripe((L,y,b),(R,y,b),(r,y,g))
                stripe((r,y,g),(l,y,g),(L,y,b))
        return edges
    def line(x,z,nx,nz):
        def f(u,y,t,a,b,c,color,tag="wall",finish=None):
            box(x+nz*u+nx*t,y,z-nx*u+nz*t,a,b,c,color,tag,finish,yaw=math.atan2(nx,nz))
        return f
    def glazing(f,u,y,a,b,frame=IRON,glass="#667378",entry=False,bars=0,split=.64):
        f(u,y,.037,a,b,.09,frame,"frame")
        f(u,y+.062,.091,a-.12,b-.124,.058,glass,"pane","clear")
        for j in range(bars):
            f(u+a*((j+1)/(bars+1)-.5),y,.128,.057,b,.041,frame,"mullion")
        if split:f(u,y+b*split,.128,a,.066,.038,frame,"transom")
        if entry:
            f(u,y,.15,a,.12,.3,STONE,"threshold")
            for sign in (-1,1):
                f(u+sign*.109,y+.91,.145,.036,.375,.08,"#d4c9a5","pull")
    def balcony(f,u,y,size,depth,tint,closed,guard=False):
        f(u,y,depth*.5-.036,size,.177,depth+.079,WHITE,"slab")
        f(u,y+.165,depth-.046,size,.901,.112,tint,"parapet")
        f(u,y+1.052,depth-.043,size,.079,.124,IRON,"rail")
        for side in (-1,1):
            f(u+side*(size-.111)*.5,y+.166,depth*.5,.111,.966,depth,tint,"parapet")
        if closed:
            f(u,y+1.073,.5*depth,size,p-1.073,depth,tint,"enclosure")
            pane(f,u,y+1.183,size-.239,1.539,depth-.065)
        else:
            pane(f,u,y+.241,min(4.09,size*.792),2.127)

    def condenser(f,u,y,size=.91):
        f(u,y,.157,size,.536,.375,"#dbd9cc","condenser")
        f(u-size*.112,y+.051,.35,size*.618,.437,.046,IRON,"grille")
        for j in range(7):
            f(u-size*.112,y+.082+j*.057,.383,size*.618,.017,.025,STONE,"grille")
        for s in (-1,1):
            f(u+s*size*.34,y-.051,.163,.067,.068,.37,IRON,"bracket")
    def entry(f,u,width,height,deep,shade):
        # Stair starts at grade and ends at the raised sill.
        steps=max(3,round(height/.155))
        tread=.293
        extent=steps*tread+.49
        for k in range(steps):
            run=extent-tread*k
            f(u,k*height/steps,run/2-.022,width+.407,height/steps,run+.055,"#aaa39a","step")
        glazing(f,u,height,width*.728,2.489,IRON,"#454b50",True,3,.763)
        f(u,height+2.538,deep*.5-.041,width+.528,.208,deep+.086,shade,"canopy")
        for s in (-1,1):
            v=u+s*(width*.5+.108)
            for k in range(steps):
                f(v,(k+1)*height/steps-.021,extent-tread*(k+.5),.05,.941,.051,IRON,"post")
                f(v,(k+1)*height/steps+.88,extent-tread*(k+.5),.066,.064,tread+.021,IRON,"rail")
                if k:
                    f(v,k*height/steps+.886,extent-tread*k,.061,height/steps+.043,.061,IRON,"rail")
    def curve(X,Z,sign,y,width,reach,closed,hood=False):
        # Elliptical front, with a solid deck composed of contiguous strips.
        count=12
        out=.332
        tint="#b98163" if not hood else "#c5bda2"
        for k in range(count):
            A=math.pi*(k/count-.5)
            B=A+math.pi/count
            l,r=width*.5*math.sin(A),width*.5*math.sin(B)
            b,g=out+reach*math.cos(A),out+reach*math.cos(B)
            mid=(r+l)/2
            depth=(b+g)/2
            box(X+sign*mid,y,Z+sign*depth/2,r-l+.003,.124 if hood else .192,depth+.059,tint,"canopy" if hood else "slab")
            a=math.hypot(r-l,g-b)
            front=line(X+sign*mid,Z+sign*depth,-sign*(g-b)/a,sign*(r-l)/a)
            if hood:
                front(0,y,-.023,a+.028,.123,.093,IRON,"trim")
                continue
            front(0,y,-.035,a+.025,1.083,.141,tint,"parapet")
            front(0,y+1.068,-.031,a+.02,.057,.127,IRON,"rail")
            if closed:
                front(0,y+1.117,-.038,a+.016,p-1.117,.076,"#68777a","pane","clear")
                if k%2==0:front(-a/2,y+1.071,.009,.047,p-1.071,.068,WHITE,"mullion")
        if not hood:
            f=face(X,Z,0,sign)
            for s in (-1,1):
                f(s*(width-.109)/2,y,.166,.133,1.102,out+.067,tint,"parapet")
            pane(f,0,y+.224,width*.671,2.093)

    def gallery(f,u,y,a,projection,metal,curb=False):
        f(u,y,projection/2-.022,a,.201,projection+.096,WHITE,"slab")
        f(u,y+1.173,projection-.042,a,.052,.073,metal,"rail")
        if curb:f(u,y+.187,projection-.058,a,.552,.128,WHITE,"curb")
        bars=max(3,round(a/.211))
        for k in range(bars):
            f(u+a*((k+.5)/bars-.5),y+.192,projection-.042,.031,1.016,.031,metal,"baluster")
    def shop(f,u,y,a,height,main):
        glazing(f,u,y+.031,a-.159,height-.576,IRON,"#4f6065",main,3,.779)
        f(u,y+height-.579,.132,a,.439,.311,"#544441","fascia")
    def property_front(f,i,a,nx,nz):
        groups=max(1,round(a/(4.95 if number==MALL else 3.914)))
        bay=a/groups
        if stage>=5 and number==HOSP:
            f(0,h-.178,.381,a+.081,.322,1.022,WHITE,"eave")
        if number==MALL:
            if stage>=5:
                f(0,0,1.121,a+.08,base,2.407,STONE,"walk")
                (x,z),(X,Z)=edges[i]
                U,V=edges[(i+1)%len(edges)][1]
                reach=math.hypot(U-X,V-Z)
                ax,az=(Z-V)/reach,(U-X)/reach
                if nx*az-nz*ax<-.01:
                    def corner(deep,y,thick,tint):
                        A,B=X+nx*deep,Z+nz*deep
                        C,D=X+ax*deep,Z+az*deep
                        for q in range(2):
                            Y=y+q*thick
                            pts=[(X,Y,Z),(A,Y,B),(C,Y,D)]
                            if not q:pts.reverse()
                            for point in pts:mesh["xyz"].extend(point)
                            mesh["colors"].append(tint)
                        quad((A,y,B),(C,y,D),(C,y+thick,D),(A,y+thick,B),tint)
                    corner(2.324,0,base,STONE)
                    corner(2.428,h-.161,.458,WHITE)
                    corner(2.502,h+.197,.311,"#a13837")
                    length=math.hypot(nx-ax,nz-az)
                    m=line(X+1.084*(nx+ax),Z+1.084*(nz+az),(nz-az)/length,(ax-nx)/length)
                    for k in range(1,n):
                        y=base+k*p
                        corner(2.231,y,.202,WHITE)
                        m(0,y+1.161,0,2.21*length,.071,.074,"#933637","balustrade")
                        bars=round(length*11)
                        for j in range(bars):
                            m((j+.5-.5*bars)*2.162*length/bars,y+.186,0,.033,1.032,.033,"#933637","baluster")
            f(0,h-.161,1.144,a+.114,.458,2.567,WHITE,"cornice")
            f(0,h+.197,1.188,a+.116,.311,2.628,"#a13837","fascia")
        for j in range(n):
            y=base+j*p
            if number==MALL:
                if j:gallery(f,0,y,a,2.205,"#933637")
                for k in range(groups):
                    u=(k+.5-groups/2)*bay
                    if stage>=5:
                        if i==15 and k==groups//2 and not j:
                            entry(f,u,bay*.799,base,2.669,"#993b30")
                            continue
                        shade=["#d9cdb6","#903934","#38626b","#b48d62","#eee6db"][(i+3*k+2*j)%5]
                        if (i+k+j)%4!=2:
                            f(u,y+p-.816,.461,bay-.103,.097,.959,shade,"awning")
                            f(u,y+p-.976,.893,bay-.124,.207,.089,shade,"valance")
                        if j and (i+2*k)%3!=0:
                            f(u,y+.207,.863,bay*.637,.563,.561,"#84604b","planter")
                            f(u,y+.713,.863,bay*.609,.253,.512,"#586747","foliage")
                    shop(f,u,y,bay,p,(k+i)%2==0)
                    f(u-bay*.5+.165,y,1.884,.328,p,.328,WHITE,"pier")
            else:
                f(0,y,-.007,a,.163,.148,WHITE,"band")
                terrace=(abs(nz)>.9 and a>8)
                if j and terrace:gallery(f,0,y,a,1.251,WHITE)
                for k in range(groups):
                    u=(k+.5-groups/2)*bay
                    if stage>=5 and not j and i in (15,5) and k==groups//2:
                        entry(f,u,min(3.229,bay*.78),base,1.873,WHITE)
                        continue
                    door=j and terrace and k%2
                    f(u-bay*.5+.151,y,.061,.302,p,.191,WHITE,"column")
                    if door:glazing(f,u,y+.221,bay*.648,2.624,"#785a45","#586369",bars=1)
                    else:pane(f,u,y+.938,bay*.61,1.537)
    def flats(f,j,i,x,side,c,a):
        y=base+p*j
        code=number+19*i+7*j+side
        def closed(k):return changes and (code+3*k)%13<changes*2
        if number==J68:
            if j==0:
                g=face(x,side*d*.485,0,side)
                count=max(3,round(a/4.42))
                for k in range(count):
                    u=(k+.5-count/2)*a/count
                    bay=a/count
                    if stage>=5:
                        if k==count//2:
                            entry(g,u,min(3.165,bay*.752),base,1.281,IRON)
                            continue
                        if (k+i)%3:
                            g(u,y+2.663,.61,bay-.106,.12,1.382,"#767576","awning")
                            g(u,y+2.507,1.267,bay-.107,.211,.075,IRON,"valance")
                    shop(g,u,y,bay,p,k%2)
                return
            if stage>=5 and j>=2 and changes and code%7<changes:
                condenser(f,a*.387,y+.292)
            f(0,y,.045,a,.239,.159,WHITE,"band")
            f(0,y,.165,a*.128,p,.379,WHITE,"spine")
            pane(f,0,y+.942,a*.072,1.431,.329)
            for s in (-1,1):
                f(s*a*.466,y,.089,.408,p,.221,WHITE,"pier")
                pane(f,s*a*.361,y+.983,a*.159,1.238)
                if j==1:glazing(f,s*a*.189,y+.818,a*.172,1.61,WHITE,"#586466",bars=2)
                else:balcony(f,s*a*.187,y,min(3.627,a*.151),1.236,WHITE,not changes or not closed(s))
        elif number==J26:
            for s in (-1,1):
                if stage>=5:
                    if not j and s<0:entry(f,0,min(a*.203,4.173),base,1.453,STONE)
                    if changes and code%9<changes and j and j<n-1:
                        condenser(face(x,side*(c-.753)*.5,0,side),s*a*.299,y+.162)
                    if j==n-2:
                        curve(x+side*s*a*.176,side*(c-.753)*.5,side,y+p-.014,min(a*.114,3.951),1.532,False,True)
                    if j==n-1:
                        radius=min(.827,a*.034)
                        for k in range(13):
                            angle=math.pi*(k+.5)/13
                            X=x+side*(s*a*.048+math.cos(angle)*radius)
                            box(X,h-.867+radius*math.sin(angle),side*(c*.5+.243),radius*.291,.176,.232,
                                "#915933","arch",roll=side*(angle+math.pi*.5))
                    if j==0:
                        pane(f,s*a*.176,y+.761,a*.082,1.614,-.376)
                        for k in range(2):pane(f,s*a*(.302+.111*k),y+.883,min(1.941,a*(.061 if k else .045)),1.322,-.376)
                        continue
                f(s*a*.048,y,.059,a*.071,p,.214,"#734e41","well")
                if stage>=4:
                    pane(f,s*a*.048,y+.237,min(1.326,a*.052),2.464,.161)
                    if j==n-1:continue
                else:glazing(f,s*a*.048,y+.256,min(1.319,a*.052),2.421,WHITE,"#616468",bars=0)
                for k in range(2):
                    pane(f,s*a*(.302+.111*k),y+.883,min(1.941,a*(.061 if k else .045)),1.322,-.376)
                if j and j<n-1:
                    curve(x+side*s*a*.176,side*(c-.753)*.5,side,y,min(a*.104,3.717),1.311,closed(s))
                elif j==0:pane(f,s*a*.176,y+.761,a*.082,1.614,-.376)
            if j and j<n-1 and i<sections-1:
                if stage>=5:
                    curve(x+a/2,side*(c-.753)*.5,side,y,min(a*.113,4.259),1.706,closed(3))
                    if j==n-2:curve(x+a/2,side*(c-.753)*.5,side,y+p-.013,min(a*.123,4.382),1.835,False,True)
                else:curve(x+a/2,side*(c-.753)*.5,side,y,min(a*.099,4.259),1.314,closed(3))
        elif number==R12:
            if stage>=5:
                g=face(x,side*(c+.753)/2,0,side)
                if not j:entry(g,0,min(3.514,a*.174),base,1.697,"#833c2f")
                else:
                    g(0,y,.12,a*.107,p,.302,"#ab7e5d","spine")
                    pane(g,0,y+.831,a*.065,1.482,.263)
                if changes and code%9<changes:
                    condenser(g,-a*.156,y+.164)
            for s in (-1,1):
                u=s*a*.37
                if stage>=5 and not (closed(s) and (j+i+s)%3==0):
                    for side2 in (-1,1):
                        f(u+side2*a*.119,y+.186,.811,.052,1.02,1.654,IRON,"side guard")
                    if j and changes and (code+s)%7<changes:
                        f(u,y+2.695,.847,a*.223,.126,1.729,"#547262","awning")
                if closed(s) and (stage<5 or (j+i+s)%3==0):
                    f(u,y,.797,a*.246,.197,1.671,WHITE,"slab")
                    f(u,y+.171,.693,a*.245,p-.178,1.414,"#d4c9bf","enclosure")
                    pane(f,u,y+1.156,a*.211,1.582,1.361)
                else:
                    gallery(f,u,y,a*.238,1.627,IRON)
                    pane(f,u,y+.228,a*.168,2.413)
                pane(f,s*a*.158,y+.852,min(1.422,a*.056),1.492,.325)
                f(s*a*.229,y,.691,.416,p,1.479,color,"blade")
        else:
            for s in (-1,1):
                if stage>=5:
                    if changes and (code+s)%7<changes:condenser(f,s*a*.336,y+.149,.736)
                    if s==1 and i<sections-1:
                        if not j:entry(f,side*a*.5,min(a*.161,3.117),base,1.627,IRON)
                        else:
                            f(side*a*.5,y,.093,a*.115,p,.239,"#56443f","spine")
                            pane(f,side*a*.5,y+.336,a*.075,2.157,.19)
                    if ((s==side and i<sections-1) or (s!=side and i>0)):
                        pane(f,s*a*.306,y+.846,1.337,1.283)
                        pane(f,s*a*.046,y+.79,1.172,1.386,.338)
                        gallery(f,s*a*.166,y,min(a*.101,2.687),1.119,IRON,True)
                        pane(f,s*a*.166,y+.216,min(a*.091,2.421),2.107,.327)
                        continue
                for k in range(2):
                    t=.332 if k==0 else .44
                    pane(f,s*a*t,y+.846,1.337,1.283)
                pane(f,s*a*.046,y+.79,1.172,1.386,.338)
                u=s*a*.166
                if closed(s):balcony(f,u,y,min(a*.101,2.687),1.119,WHITE,True)
                else:
                    gallery(f,u,y,min(a*.101,2.687),1.119,IRON,True)
                    pane(f,u,y+.216,min(a*.091,2.421),2.107,.327)
    h=n*P
    color={MALL:"#d7d2c8",HOSP:"#ad6a4e",J68:"#aa5643",J26:"#d4c8b7",R12:"#a9674d",S17:"#806653"}[number]
    cap={MALL:"#9f5d4c",HOSP:"#957665",J68:"#934637",J26:"#63936a",R12:"#9d5643",S17:"#8b7c71"}[number]
    if stage>=2:
        p={MALL:4.091,HOSP:3.462,J68:3.153,J26:3.049,R12:3.126,S17:2.913}[number]
        base={MALL:.363,HOSP:.542,J68:.232,J26:.769,R12:.815,S17:.274}[number]
        h=base+p*n
        # The local boundary goes clockwise around the site.
        if number in (MALL,HOSP):
            outline=[(44.2,38),(44.2,-6.5),(31.2,-20),(8.6,-20),(8.6,-26.4),
                     (1.4,-26.4),(1.4,-31.6),(-37.2,-31.6),(-37.2,6.7),(-42.9,16.9),
                     (-42.9,36.8),(-28.5,36.8),(-28.5,26.1),(-26.8,21.6),(-22.8,16.7),
                     (-18.9,13.8),(15.5,13.8),(21.2,16),(25.6,19.9),(28.4,24.1),(28.4,38)]
            if number==HOSP:
                outline=[(32.4,7),(32.4,18.3),(28,18.3),(28,22.9),(9,22.9),(9,16.2),
                         (-5,16.2),(-5,22.7),(-29.5,22.7),(-29.5,5.3),(-16,5.3),(-16,-19.2),
                         (-29.3,-19.2),(-29.3,-27),(-13.6,-27),(-13.6,-20.3),(8,-20.3),
                         (8,-28),(27.7,-28),(27.7,-18.7),(14,-18.7),(14,7)][::-1]
            plan=[(x*w/W,z*d/D) for x,z in outline]
            edges=deck(plan,h,.211,"#796f69")
            deck(plan,0,base,STONE)
            for i,((x,z),(X,Z)) in enumerate(edges):
                a=math.hypot(X-x,Z-z)
                nx,nz=(z-Z)/a,(X-x)/a
                f=line((x+X)/2,(z+Z)/2,nx,nz)
                f(0,0,-.153,a+.049,h+.201,.331,color,"wall")
                if stage>=3:
                    property_front(f,i,a,nx,nz)
                    continue
                count=max(1,round(a/3.286))
                for j in range(n):
                    for k in range(count):
                        pane(f,(k+.5-count/2)*a/count,base+j*p+.863,a/count*.636,1.666)
        else:
            sections=max(2,round(w/{J68:22.3,J26:31.6,R12:24.6,S17:22.5}[number]))
            a=w/sections
            for i in range(sections):
                x=(i+.5-sections/2)*a
                if number==J68:
                    # Opposed wings separated by open slots above the plinth.
                    box(x,0,0,a,base+p,d*.97,STONE,"podium")
                    for side in (-1,1):
                        box(x,base+p,side*d*.304,a,p*(n-1),d*.341,color)
                        box(x,h,side*d*.304,a,.221,d*.349,cap,"roof")
                    box(x-a*.192,base+p,0,a*.498,p*(n-1),d*.269,color)
                    box(x-a*.192,h,0,a*.498,.182,d*.269,cap,"roof")
                    depth=d*.949
                    fields=[(-.5,.5,color)]
                else:
                    depth=d*({J26:.92,R12:.831,S17:.936}[number])
                    if number==S17:
                        fields=[(-.5,-.233,color),(-.233,.231,"#e0d7c8"),(.231,.5,color)]
                    elif number==R12:
                        fields=[(-.5,-.237,WHITE),(-.237,.237,color),(.237,.5,WHITE)]
                    else:
                        fields=[(-.5,-.126,color),(-.126,.126,"#c39072"),(.126,.5,color)]
                    for l,r,tint in fields:
                        X=x+(l+r)*a/2
                        b=a*(r-l)
                        c=depth+(.753 if l<0<r else 0)
                        box(X,0,0,b,base,c,STONE,"plinth")
                        box(X,base,0,b,h-base,c,tint)
                        box(X,h,0,b,.197,c+.136,cap,"roof")
                for side in (-1,1):
                    if stage>=3:
                        c=depth+(.753 if number==J26 else 0)
                        f=face(x,side*c/2,0,side)
                        for j in range(n):flats(f,j,i,x,side,c,a)
                        continue
                    for l,r,tint in fields:
                        c=depth+(.753 if l<0<r and number!=J68 else 0)
                        f=face(x+(l+r)*a/2,c*side/2,0,side)
                        b=a*(r-l)
                        count=max(1,round(b/3.196))
                        for j in range(n):
                            for k in range(count):
                                pane(f,(k+.5-count/2)*b/count,base+j*p+.764,b/count*.582,1.493)
            for side in (-1,1):
                f=face(side*w/2,0,side,0)
                for j in range(n):
                    if stage>=5 and number==J68:
                        for sign in (-1,1):
                            u=sign*d*.304
                            f(u,base+j*p,.05,d*.336,.226,.13,WHITE,"band")
                            f(u+sign*d*.098,base+j*p,.047,.623,p,.157,WHITE,"pier")
                            pane(f,u,base+j*p+.847,1.513,1.539)
                        continue
                    for sign in (-1,1):pane(f,sign*d*.261,base+j*p+.83,1.417,1.392)
        if stage>=4:roof()
        return finalize()
    box(0,0,0,w,h,d,color)
    box(0,h,0,w+.25,.22,d+.25,cap,"roof")
    for nx,nz,size in [(0,1,w),(0,-1,w),(1,0,d),(-1,0,d)]:
        f=face(nx*w/2,nz*d/2,nx,nz)
        count=max(2,round(size/3))
        for i in range(count):
            u=(i+.5-count/2)*size/count
            for j in range(n):
                y=P*j
                pane(f,u,y+.75,size/count*.71,1.66)
    return rows
