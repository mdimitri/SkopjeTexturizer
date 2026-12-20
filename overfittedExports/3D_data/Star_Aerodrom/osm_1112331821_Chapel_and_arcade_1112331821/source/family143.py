"""Star Aerodrom, mixed-height sites. Inventory centres in metres."""
import math

STREET="Star Aerodrom"
A,B,C,D,E,F,G,J,K,M,R=231126038,284742291,284742311,284742322,284742327,475231124,475231129,475231133,475231137,1112331821,1112331820
LABELS={A:"Petar Acev 11",B:"Petar Acev 3",C:"House 284742311",
        D:"Frame 284742322",E:"Venijamin Macukovski 10",F:"House 475231124",
        G:"House 475231129",J:"Anastas Mitrev 2",K:"Venijamin Macukovski 18",M:"Chapel and arcade 1112331821",R:"Three Holy Hierarchs"}
PLANS={A:("osm_231126038",14.09,13.08,2,33.36),
       B:("osm_284742291",12.27,10.82,2,32.83),
       C:("osm_284742311",15.32,12.86,3,30.76),
       D:("osm_284742322",15.4,11.9,4,31.17),
       E:("osm_284742327",19.75,12.23,3,32.32),
       F:("osm_475231124",19.45,12.33,2,-58.79),
       G:("osm_475231129",17.47,13.06,2,-57.11),
       J:("osm_475231133",16.82,12.19,2,-60.44),
       K:("osm_475231137",13.17,12.94,2,-57.39),
       M:("osm_1112331821",15.07,15.03,2,39.16),
       R:("osm_1112331820",13.58,14.13,7,41.68)}
LIMITS={A:((10,27),(10,22),(2,5)),B:((10,26),(8,21),(2,4)),
        C:((11,28),(10,22),(2,6)),D:((12,35),(9,27),(2,8)),
        E:((13,39),(10,24),(2,8)),F:((14,38),(10,23),(2,5)),
        G:((13,33),(10,22),(2,5)),J:((12,34),(10,23),(2,6)),
        K:((10,26),(10,25),(2,5)),M:((13,24),(13,23),(2,3)),R:((13,22),(13,22),(6,9))}
VIEWS={A:[2,3,7],B:[0,2,1],C:[0,2,3],D:[0,1,6],E:[0,4,5],F:[2,4,7],
       G:[7,4,0],J:[2,0,6],K:[0,4,6],M:[0,5,4],R:[0,2,3]}
WHITE="#e9e9df"
MINT="#b1c2a8"
CREAM="#dfdfd1"
STONE="#a9a9a0"
PINE="#647268"
DARK="#4b514a"
GLASS="#637781"


def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,T0,N,_=PLANS[number]
    w=W if width is None else width
    d=T0 if depth is None else depth
    n=N if levels is None else levels
    if not (all(lo<=value<=hi for (lo,hi),value in zip(LIMITS[number],(w,d,n))) and
            int(n)==n and 0<=changes<=4 and stage in (1,2,3,4,5)):
        raise ValueError("outside family 143 bounds")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    p=2.96
    h=p*n+.82

    def box(x,y,z,L,H,T,col=WHITE,tag="wall",finish=None):
        assert min(L,H,T)>0,(L,H,T,tag)
        row=[round(q,5) for q in (x,y+H/2,z,L,H,T)]+[col,tag,0,0,0]
        if finish:row.append({"finish":finish})
        rows.append(row)

    def facing(x,z,s,end=False):
        def f(u,y,v,L,H,T,col=WHITE,tag="wall",finish=None):
            if end:box(x+s*v,y,z+u,T,H,L,col,tag,finish)
            else:box(x+u,y,z+s*v,L,H,T,col,tag,finish)
        return f

    def pane(f,u,y,L,H=1.48,v=0):
        f(u,y-.065,v+.052,L+.12,H+.126,.117,WHITE,"frame")
        f(u,y,v+.136,L,H,.063,GLASS,"pane","clear")
        f(u,y,v+.18,.052,H,.057,WHITE,"mullion")

    def block(x,z,L,T,j,total):
        box(x,0,z,L,h,T,CREAM)
        box(x,h,z,L,.22,T,STONE,"cap")
        if number in (D,E):return
        for t in (-1,1):
            f=facing(x,z+t*T/2,t)
            bays=max(2,round(L/3.2))
            for i in range(bays):
                u=(i+.5-bays/2)*L/bays
                for k in range(n):pane(f,u,1.31+k*p,1.62)
            if j==(0 if t<0 else total-1):
                e=facing(x+t*L/2,z,t,True)
                for k in range(n):pane(e,0,1.4+k*p,.94)
    def quad(A,B,C,D,color):
        for pt in (A,B,C,A,C,D):mesh['xyz'].extend(pt)
        mesh['colors'].extend((color,color))

    def plane(x,L,z1,z2,H,rise,col):
        a,b=x-L/2,x+L/2
        l,r=sorted((z1,z2))
        A,B,C,D=(a,H,l),(b,H,l),(b,H,r),(a,H,r)
        y0,y1=H+.16+(rise if z1==l else 0),H+.16+(rise if z1==r else 0)
        E,F,G,J=(a,y0,l),(b,y0,l),(b,y1,r),(a,y1,r)
        for points,tint in [((E,J,G,F),col),((A,B,C,D),STONE),
                            ((A,E,F,B),WHITE),((D,C,G,J),WHITE),
                            ((A,D,J,E),CREAM),((B,F,G,C),CREAM)]:
            quad(*points,tint)
        box(x,H+.021,z2,L,.168,.135,DARK,"fascia")

    def hip(x,z,L,T,H,rise,col):
        a,b=x-L/2-.24,x+L/2+.24
        c,e=z-T/2-.24,z+T/2+.24
        setback=min(T*.34,L*.22)
        box(x,H,z,L+.48,.163,T+.48,trim,"fascia")
        y=H+.16
        corners=[(a,y,c),(a,y,e),(b,y,e),(b,y,c)]
        r1,r2=(a+setback,y+rise,z),(b-setback,y+rise,z)
        quad(corners[1],corners[2],r2,r1,col)
        quad(corners[3],corners[0],r1,r2,col)
        for pts in ((corners[0],corners[1],r1),(corners[2],corners[3],r2)):
            for point in pts:mesh["xyz"].extend(point)
            mesh["colors"].append(col)
        box(x,y+rise-.077,z,b-a-2*setback,.139,.166,col,"ridge")



    wall={A:"#d0b095",B:"#ddcaa7",C:"#ded2a6",D:"#beb7a6",E:"#c3bbac",F:"#e5dfcd",G:"#ddd4b5",J:"#e2dbbc",K:"#e4ded2",M:"#efe3d5",R:"#ece0d1"}[number]
    trim={A:"#387183",B:"#bd976d",C:"#496355",D:"#a55e42",E:"#385651",F:"#675244",G:"#906145",J:"#76583d",K:"#878075",M:"#b77450",R:"#a76647"}[number]
    sheet={A:"#8d8986",B:"#995854",C:"#a06453",F:"#97938e",G:"#995c4d",J:"#935846",K:"#92604f"}.get(number,"#a56b51")
    rise=min(2.94,d*{A:.051,B:.21,C:.107,F:.239,G:.177,J:.183,K:.168}.get(number,.035))

    def tri(a,b,c,color):
        for pt in (a,b,c):mesh['xyz'].extend(pt)
        mesh['colors'].append(color)


    def dome(x,z,y,r,Y):
        if stage>=5 and r>=min(w,d)*.14 and (number==M or y>h*.55):ribs(x,z,y,r,Y)
        for i in range(32):
            def point(a,m):
                angle=math.pi*a/16
                sigma=math.pi*m/16
                return (x+r*math.cos(angle)*math.cos(sigma),y+Y*math.sin(sigma),
                        z+r*math.sin(angle)*math.cos(sigma))
            for m in range(7):
                quad(point(i,m),point(i,m+1),point(i+1,m+1),point(i+1,m),trim)
            tri(point(i,7),(x,y+Y,z),point(i+1,7),trim)

    def construction(nx,nz):
        for k in range(n):
            for i in range(nx+1):
                box((i/nx-.5)*(w-1.153),p*(k+1)-.237,0,.411,.321,d-.19,wall,"beam")
            for j in range(nz+1):
                box(0,p*(k+1)-.225,(j/nz-.5)*(d-1.143),w-.2,.334,.423,wall,"beam")
        if number==D:
            for t in (-1,1):
                f=facing(0,t*(d/2-.543),t)
                for i in range(nx):
                    step=(w-1.153)/nx
                    u=(i+.5-nx*.5)*step
                    f(u,.17,0,step-.346,.808,.218,trim,"brick")
                    f(u-step*.297,.974,0,step*.273,1.712,.221,trim,"infill")
                box(t*(w/2-.562),.203,0,.218,1.75,d*.619,trim,"side")
        else:
            for t in (-1,1):
                for k in range(1,n):
                    box(0,.204+k*p,t*(d/2-.092),w,.923,.081,trim,"mesh")
                    box(t*(w/2-.071),.204+k*p,0,.08,.921,d,trim,"mesh")


    def local_face(x,z,nx,nz):
        def f(u,y,v,L,H,T,col=WHITE,tag="wall",finish=None):
            box(x+nz*u+nx*v,y,z-nx*u+nz*v,L,H,T,col,tag,finish)
            rows[-1][10]=math.atan2(nx,nz)
        def world(u,y,v):
            return x+nz*u+nx*v,y,z-nx*u+nz*v
        return f,world

    def arch(f,world,u,b,width,rise,head,depth,color):
        for j in range(12):
            def ring(m):
                a=(m-6)/6
                y=b+rise*math.sqrt(max(0,1-a*a))
                return [world(u+a*width*.5,h0,v) for h0,v in
                        ((y,depth-.256),(y,depth),(head,depth),(head,depth-.256))]
            a,c=ring(j),ring(j+1)
            for k in range(4):quad(a[k-1],c[k-1],c[k],a[k],color)
            if not j:quad(*a,color)
            if j==11:quad(*c[::-1],color)

    def openings(x,z,r,count,base,Y,bell=False):
        for j in range(count):
            angle=2*math.pi*j/count
            nx,nz=math.cos(angle),math.sin(angle)
            a=r*math.cos(math.pi/count)
            size=r*math.sin(math.pi/count)*1.17
            f,world=local_face(x+a*nx,z+a*nz,nx,nz)
            if bell:f(0,base,.04,size,Y,.148,"#403120","opening")
            else:pane(f,0,base,size,Y)
            arch(f,world,0,base+Y*.733,size+.075,Y*.253,base+Y+.115,.311,wall)
            for t in (-1,1):
                f(t*(size*.5+.057),base,.15,.117,Y+.102,.326,wall,"jamb")

    def arcade(pts,height):
        x,z=pts[0]
        a,b=pts[1]
        span=math.hypot(a-x,b-z)
        f,world=local_face((x+a)*.5,(z+b)*.5,(b-z)/span,(x-a)/span)
        qty=max(6,round(span/1.94))
        step=span/qty
        f(0,0,.643,span+.16,.221,1.435,STONE,"walk")
        f(0,height-.243,.634,span+.21,.253,1.461,trim,"soffit")
        for i in range(qty+1):
            u=(i-qty*.5)*step
            f(u,.183,1.116,.261,height-.371,.338,wall,"pier")
            if i<qty:
                arch(f,world,u+step*.5,height-1.339,step-.243,.936,height-.194,1.306,wall)
                pane(f,u+step*.5,.564,step*.556,height-2.124)

    def timber(nx,nz):
        wood="#aa7d4a"
        first=n if number==D else max(1,n-1)
        for k in range(first,n+1):
            for t in (-1,1):
                box(0,p*k-.16,t*(d*.5+.102),w+.574,.264,.216,wood,"formwork")
                box(t*(w*.5+.107),p*k-.16,0,.232,.264,d+.584,wood,"formwork")
            for i in range(nx*4+1):
                x=(i/(nx*4)-.5)*w
                box(x,p*k-.197,0,.103,.119,d+1.93,wood,"joist")
            for j in range(nz*4+1):
                z=(j/(nz*4)-.5)*d
                box(0,p*k-.235,z,w+1.843,.117,.103,wood,"joist")
        for i in range(nx+1):
            for j in range(nz+1):
                for t in (-1,1):
                    box((i/nx-.5)*(w-1.153)+t*.127,p*n,(j/nz-.5)*(d-1.143),.032,.941,.033,DARK,"rebar")

    def details():
        if number in (A,B,C,J):
            for t in (-1,1):
                box(0,h-.149,t*(d*.5+.539),w+.351,.181,1.205,trim,"fascia")
        if number in (F,G,J,K):
            for t in (-1,1):
                x=w*.236*t
                box(x,h-.011,0,.519,rise+.653,.571,trim,"flue")
                box(x,h+rise+.635,0,.653,.103,.704,STONE,"cap")
        if number in (J,K):
            f=facing(0,-d*.5,-1)
            f(0,2.788,1.719,5.247,.15,3.519,trim,"shelter")
            for t in (-1,1):f(t*2.479,0,3.343,.101,2.862,.117,DARK,"post")
        if number==C:
            f=facing(0,d*.5,1)
            f(0,3.442,.183,w,.184,.517,trim,"belt")
        if number==G:
            f=facing(d*0+w*.5,0,1,True)
            f(0,2.752,.997,d*.786,.111,2.152,trim,"pergola")
            for t in (-1,1):f(d*.357*t,0,1.932,.112,2.783,.127,trim,"post")


    def cross(x,z,top,size):
        bronze="#675141"
        box(x,top-.073,z,size*.142,size*1.073,size*.142,bronze,"stem")
        for t in (0,1):
            box(x,top+size*(.32 if t else .646),z,size*.126,size*.122,size*(.427 if t else .712),bronze,"arms")
        box(x,top+.921*size,z,size*.176,size*.116,size*.188,bronze,"finial")

    def ribs(x,z,y,r,Y):
        cross(x,z,y+Y,max(.803,r*.473))
        for i in range(8):
            def point(a,m,delta):
                angle=math.pi*(i+a)/4
                sigma=math.pi*m/16
                return (x+(r+delta)*math.cos(angle)*math.cos(sigma),y+(Y+delta)*math.sin(sigma),
                        z+(r+delta)*math.sin(angle)*math.cos(sigma))
            for m in range(7):
                for a in (-.023,.023):
                    quad(point(a,m,-.041),point(a,m,.047),point(a,m+1,.047),point(a,m+1,-.041),"#694839")
                quad(point(-.023,m,.047),point(-.023,m+1,.047),point(.023,m+1,.047),point(.023,m,.047),"#805744")

    def liturgy():
        size=min(w,d)
        openings(0,0,size*.241,12,h*.801-2.428,2.079)
        for t in (-1,1):
            for side in (False,True):
                x=t*w*.405 if side else 0
                z=0 if side else t*d*.405
                r=.177*size
                drum(x,z,0,r,h*.396,wall)
                drum(x,z,h*.341,r+.126,.222,CREAM)
                dome(x,z,h*.396,r+.082,.079*size)
                for i in (-1,0,1):
                    a=i*math.pi/6
                    nx,nz=(t*math.cos(a),math.sin(a)) if side else (math.sin(a),t*math.cos(a))
                    f,world=local_face(x+nx*r*.966,z+nz*r*.966,nx,nz)
                    door=not i and side and t<0
                    wide=.641 if not door else 1.43
                    top=4.036 if not door else 3.051
                    if door:f(0,.132,.093,wide,top-.136,.209,"#66412e","portal")
                    else:pane(f,0,1.237,wide,top-1.237)
                    arch(f,world,0,top-.477,wide+.166,.479,top+.164,.371,wall)
                    for sign in (-1,1):f(sign*(wide*.5+.137),0,.211,.125,top+.165,.362,CREAM,"pilaster")
        for t in (-1,1):
            for q in (-1,1):
                bell=t<0 and q>0
                x,z=t*w*.343,q*d*.343
                radius=size*(.141 if bell else .161)
                drum(x,z,h*(1.093 if bell else .708)-2.746,radius+.144,.234,wall,8)
                drum(x,z,h*.186,radius+.144,.273,CREAM,8)
                drum(x,z,0,radius+.119,.521,STONE,8)
                for m in range(3):
                    a=(m-1)*math.pi/4+math.atan2(q,t)
                    nx,nz=math.cos(a),math.sin(a)
                    f,world=local_face(x+nx*radius*.924,z+nz*radius*.924,nx,nz)
                    f(0,h*.296,.033,.089,.897,.107,DARK,"slot")
                    f(0,h*.296+.547,.036,.527,.094,.113,DARK,"slot")

    def chapel_details(pts,H):
        x,z=pts[0]
        a,b=pts[-1]
        span=b-z
        f,world=local_face(x,(z+b)/2,-1,0)
        for i in (-1,1):
            u=i*span*.386
            pane(f,u,.622,1.079,H-1.672)
            arch(f,world,u,H-1.684,1.314,.656,H-.277,.318,wall)
        for t in (-1,1):
            g=facing(t*.216*w,b,1)
            for i in (-1,0,1):pane(g,i*w*.123,1.217,.934,1.691)


    def shoring(nx,nz):
        box(0,-.214,0,w,.261,d,STONE,"raft")
        for i in range(nx):
            x=(i+.5-nx*.5)*(w-1.153)/nx
            for t in (-1,1):
                box(x,p*(n-1)+.229,t*(d*.5-.42),.093,p-.39,.103,"#926745","shore")
                if number==D:
                    box(x,p+.235,t*(d*.5-.813),1.121,.694,.812,trim,"brick pallet")
                else:
                    box(x,p+.206,t*(d*.5-.124),.11,p-.207,.112,trim,"safety post")
        if number==E:
            for t in (-1,1):
                for i in range(1,n):
                    box(0,p*i+1.106,t*(d*.5-.061),w,.096,.112,trim,"rail")
        box(-.11*w,.219,0,.165*w,p*n-.21,.17*d,wall,"core")

    def additions():
        if number==A:
            box(-w*.26,0,d*.5+.89,w*.423,2.698,1.856,wall,"garage")
            box(-w*.26,.044,d*.5+1.84,w*.383,2.319,.093,"#574337","gate")
            box(-w*.26,2.657,d*.5+.89,w*.459,.153,2.043,"#974b3a","awning roof")
        if number==B:
            f=facing(0,d*.5,1)
            f(-w*.328,2.907,.838,w*.27,.133,1.801,"#ab6a48","porch")
        if number==C:
            f=facing(0,d*.5,1)
            for k in range(1,n):
                f(-w*.263,k*p+3.263,.746,w*.464,.153,1.658,trim,"sunshade")
        if number==F:
            f=facing(w*.5,0,1,True)
            f(0,0,.074,d,.472,.187,STONE,"base")
            f(.082*d,h+.089,.168,1.527,.118,.414,DARK,"sill")
        if number==G:
            f=facing(w*.5,0,1,True)
            for t in (-1,1):
                f(t*d*.357,2.559,1.011,.092,.218,2.144,trim,"rafter")
        if number in (J,K):
            f=facing(0,-d*.5,-1)
            for i in range(-4,5):f(i*.572,2.689,1.71,.077,.113,3.519,DARK,"beam")
            if number==K:f(0,.042,.022,w,.471,.142,STONE,"base")
    def alterations(f,u,y,size,key):
        if not changes:return
        if key%11<changes*2:
            drop=.152+.198*(key%7)
            f(u,y+2.037-drop,.181,size+.068,drop,.071,CREAM,"blind")
            f(u,y+2.018-drop,.208,size+.084,.038,.057,STONE,"hem")
        if key%17<changes:
            f(u,y+.104,.182,.765,.437,.384,WHITE,"condenser")
            for t in (-1,1):f(u+t*.254,y+.028,.177,.065,.09,.423,DARK,"bracket")
            for i in range(4):f(u,y+.155+i*.102,.371,.523,.036,.055,STONE,"grille")


    def works():
        nx=max(2,round(w/4.64))
        nz=max(2,round(d/4.27))
        for k in range(n):
            for i in range(nx+1):
                for j in range(nz+1):
                    box((i/nx-.5)*(w-1.153),p*k,(j/nz-.5)*(d-1.143),.398,p,.412,wall,"column")
            box(0,p*k,0,w,.235,d,wall,"slab")
        plane(0,w,-d/2,d/2,p*n,.021,wall)
        if stage>=5:shoring(nx,nz)
        if stage>=4:timber(nx,nz)
        if stage>=3:construction(nx,nz)


    def drum(x,z,y,r,Y,col,sides=12):
        def vertex(i,v):
            angle=2*math.pi*(i-.5)/sides
            return x+r*math.cos(angle),v,z+r*math.sin(angle)
        for i in range(sides):
            a,b,c,e=vertex(i,y),vertex(i,y+Y),vertex(i+1,y+Y),vertex(i+1,y)
            quad(a,b,c,e,col)
            tri(c,b,(x,y+Y,z),col)
            tri(a,e,(x,y,z),col)

    def sanctuary():
        r=min(w,d)
        box(0,0,0,w*.821,h*.477,d*.821,wall)
        for t in (-1,1):
            for q in (-1,1):
                bell=t<0 and q>0
                height=h*(1.093 if bell else .708)
                drum(t*w*.343,q*d*.343,0,r*(.141 if bell else .161),height,wall,8)
                if stage>=3:dome(t*w*.343,q*d*.343,height,r*(.144 if bell else .166),r*(.083 if bell else .093))
                if stage>=4:openings(t*w*.343,q*d*.343,r*(.141 if bell else .161),8,height-2.527,2.216,bell)
        drum(0,0,h*.444,r*.241,h*.357,wall)
        if stage>=3:dome(0,0,h*.801,r*.244,r*.162)
        if stage>=5:liturgy()
        hip(0,0,w*.873,d*.873,h*.47,1.655,trim)

    def chapel():
        height=h*.656
        pts=[(-8.37*w/W,-1.68*d/T0),(6.7*w/W,-9.18*d/T0),(6.7*w/W,5.85*d/T0),(-8.37*w/W,5.84*d/T0)]
        for i,(x,z) in enumerate(pts):
            a,b=pts[i-1]
            quad((a,0,b),(a,height,b),(x,height,z),(x,0,z),wall)
            tri((x,height,z),(a,height,b),(.11*w,height+1.673,.044*d),trim)
        box(w*.179,height-.129,-d*.213,w*.356,2.117,d*.294,wall,"lantern")

        if stage>=3:
            radius=min(w,d)*.164
            drum(w*.179,-d*.213,height+1.844,radius,1.773,wall,10)
            dome(w*.179,-d*.213,height+3.617,radius*1.044,radius*.612)
            drum(-w*.505,d*.139,0,radius,height,wall,10)
            dome(-w*.505,d*.139,height,radius*1.032,radius*.685)

            if stage>=4:
                if stage>=5:chapel_details(pts,height)
                arcade(pts,height)
                openings(-w*.505,d*.139,radius,10,.913,height-1.549)
                openings(w*.179,-d*.213,radius,10,height+2.123,1.238)

    def house():
        if stage>=5:additions()
        if stage>=4:details()
        box(0,0,0,w,h,d,wall)
        if number in (C,F):
            for t in (-1,1):plane(0,w+.521,0,t*(d*.5+.437),h,rise,sheet)
        elif number==A:plane(0,w+.32,-d*.5-.271,d*.5+.271,h,rise,sheet)
        else:hip(0,0,w,d,h,rise,sheet)
        for t in (-1,1):
            elevation(facing(0,t*d/2,t),w,False,t)
            elevation(facing(t*w/2,0,t,True),d,True,t)

    def entrance(f,u,L):
        size=min(1.69,L*.72)
        f(u,.02,.095,L-.041,3.54,.249,trim,"entrance")
        pane(f,u,.17,size,2.38,.207)
        f(u,2.19,.406,size,.063,.078,WHITE,"transom")
        for t in (-1,1):
            f(u+t*.116,.89,.417,.045,.67,.085,DARK,"pull")
            f(u+t*(size*.5+.09),.126,.336,.14,2.62,.341,wall,"jamb")
        f(u,2.71,.766,L-.037,.166,1.614,trim,"canopy")
        f(u,.016,.765,L,.12,1.569,STONE,"threshold")


    def deck(f,u,y,L,v,dep):
        f(u,y,v+dep*.5,L,.192,dep+.038,STONE,"slab")
        guard=WHITE if number in (B,C,J) else wall
        if stage>=5 and number==B and y>2:
            for i in range(1,14):f(u+(i/14-.5)*L,y+.222,v+dep-.067,.062,.863,.059,trim,"picket")
        f(u,y+.18,v+dep-.064,L,.109 if stage>=5 and number==B and y>2 else .866,.119,guard,"parapet")
        for t in (-1,1):
            f(u+t*(L/2-.063),y+.18,v+dep*.5,.12,.87,dep,guard,"side")
        f(u,y+1.043,v+dep-.064,L,.067,.141,trim,"rail")
        pane(f,u,y+.224,L*.759,2.273,v)


    def street(f,L,end,s):
        if number==F and end:
            for k in range(n):pane(f,.082*L,1.39+p*k,1.428,1.419)
            pane(f,.082*L,h+.211,1.223,.762)
            return
        if number in (G,K) and end:
            for k in range(n):pane(f,-L*.171,1.528+k*p,1.213,1.089)
            return
        bays=max(3,round(L/3.82))
        step=L/bays
        for i in range(bays):
            u=(i+.5-bays/2)*step
            pos=i%bays
            entry={A:bays-1,B:0,C:bays//2,F:bays//2,G:0,J:bays//2,K:bays//2}[number]
            for k in range(n):
                y=.71+p*k
                if not end and i==entry and not k:
                    entrance(f,u,min(step*.781,2.369))
                    continue
                terrace={A:i==0,B:i==bays-1,C:i in (0,1),F:False,G:False,J:i==0,K:False}[number]
                if not end and terrace and (k or number==B):
                    deck(f,u,y,step*.934,0,1.228)
                    continue
                if not end and number==J and i==entry:
                    pane(f,u,y-.329,1.187,2.439)
                    continue
                if not end and number==G and i==bays-1:continue
                size=min(2.162,step*.63)
                if number==A:size=step*.779
                if number==K:size=min(size,1.106)
                pane(f,u,y+.632,size,1.331)
                if stage>=5 and not (number==A and k==0):
                    alterations(f,u,y,size,13*i+7*k+s)
                    f(u,y+.517,.143,size+.276,.111,.319,trim,"sill")
    def elevation(f,L,end,s):
        if stage>=3:return street(f,L,end,s)
        bays=max(2,round(L/3.3))
        for i in range(bays):
            u=(i+.5-bays/2)*L/bays
            for k in range(n):pane(f,u,1.31+k*p,1.57)
    if stage==1:
        count=max(1,round(w/20))
        for j in range(count):
            block((j+.5-count/2)*w/count,0,w/count,d,j,count)
    elif number in (D,E):works()
    elif number==M:chapel()
    elif number==R:sanctuary()
    else:house()
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
    return rows
