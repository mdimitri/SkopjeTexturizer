"""Star Aerodrom, mixed-height sites. Inventory centres in metres."""
import math

STREET="Star Aerodrom"
A,B,C,D,E,F=284742331,38001273,1176331801,242205055,1451078842,284663596
LABELS={A:"Hall 284742331",B:"Bojmija 8",C:"Vladimir Komarov 7A",
        D:"Vladimir Komarov 18V",E:"Garages 1451078842",F:"3-ta Makedonska Brigada 31"}
PLANS={A:("osm_284742331",25.67,22.5,3,32.68),
       B:("osm_38001273",25.83,24.68,14,38.95),
       C:("osm_1176331801",32.5,24.74,9,-49.7),
       D:("osm_242205055",31.26,23.5,5,29.77),
       E:("osm_1451078842",49.36,8.57,1,-47.46),
       F:("osm_284663596",38.03,15.03,5,32.41)}
LIMITS={A:((19,53),(17,48),(2,6)),B:((18,66),(16,44),(6,23)),
        C:((19,74),(14,45),(4,18)),D:((24,71),(18,43),(4,14)),
        E:((14,97),(6,12),(1,1)),F:((21,87),(12,34),(4,18))}
VIEWS={A:[6,7,3],B:[6,7,1],C:[7,9,2],D:[5,11,0],E:[4,10,5],F:[8,0,1]}
WHITE="#e9e9df"
MINT="#b1c2a8"
CREAM="#dfdfd1"
STONE="#a9a9a0"
PINE="#647268"
DARK="#4b514a"
GLASS="#637781"


def closeups(num,w,d,n):
    x,z,yaw={A:(2,26,0),B:(0,-34,180),C:(-4,-28,180),
             D:(5,25,0),E:(-9,19,0),F:(8,-22,180)}[num]
    h=n*2.96
    return [[x,2.1,z,yaw,4,36],[x+5,h*.59,z,yaw-13 if yaw==0 else yaw+13,0,45],
            [-9,h+15,19,23,-34,57],[9,h+11,-18,-157,-26,45]]

def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,T0,N,_=PLANS[number]
    w=W if width is None else width
    d=T0 if depth is None else depth
    n=N if levels is None else levels
    if not (all(lo<=value<=hi for (lo,hi),value in zip(LIMITS[number],(w,d,n))) and
            int(n)==n and 0<=changes<=4 and stage in (1,2,3,4,5)):
        raise ValueError("outside family 116 bounds")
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
        f.map=lambda u,y,v: (x+s*v,y,z+u) if end else (x+u,y,z+s*v)
        return f

    def pane(f,u,y,L,H=1.48,v=0):
        f(u,y-.065,v+.052,L+.12,H+.126,.117,WHITE,"frame")
        f(u,y,v+.136,L,H,.063,GLASS,"pane","clear")
        f(u,y,v+.18,.052,H,.057,WHITE,"mullion")

    def block(x,z,L,T,j,total):
        box(x,0,z,L,h,T,CREAM)
        box(x,h,z,L,.22,T,STONE,"cap")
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


    wall={A:"#daa580",B:"#dcd5c7",C:"#e4e0d9",D:"#e2dbca",E:"#ded9cb",F:"#ba9f8c"}[number]
    trim={A:"#6a4841",B:"#b79078",C:"#c78b51",D:"#995052",E:"#83594a",F:"#975949"}[number]
    sheet={A:"#ad6654",B:"#67656c",C:"#5d5354",D:"#a56f5b",E:"#847f74",F:"#857d71"}[number]
    raw={
        A:[(-12.84,-2.36,-11.25,11.25),(-2.36,2.1,-11.25,-.61),
           (-2.36,12.83,1.31,11.25),(2.1,12.83,-11.25,1.31),(-2.36,2.1,-.61,1.31)],
        D:[(-13.94,1.44,-13.18,3.84),(1.44,17.32,-2.21,3.84),
           (-7.49,17.32,3.84,10.32)]}
    parts=[(a*w/W,b*w/W,c*d/T0,e*d/T0) for a,b,c,e in raw.get(number,[(-W/2,W/2,-T0/2,T0/2)])]

    def facades(j):
        a,b,c,e=parts[j]
        for end in (False,True):
            for side in (-1,1):
                line=(a if side<0 else b) if end else (c if side<0 else e)
                spans=[(c,e) if end else (a,b)]
                for A,B,C,E in parts:
                    contact=(B if side<0 else A) if end else (E if side<0 else C)
                    if contact!=line:continue
                    lo,hi=(C,E) if end else (A,B)
                    spans=[pair for i,k in spans for pair in ((i,min(k,lo)),(max(i,hi),k)) if pair[1]>pair[0]]
                for i,k in spans:
                    mid=(i+k)/2
                    yield facing(line if end else mid,mid if end else line,side,end),k-i,end,side,mid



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

    def storefront(f,u,L,v,door):
        def front(x,y,z,*args):f(x,y,z+v,*args)
        if door:entrance(front,u,L)
        else:
            front(u,0,.033,L,3.126,.082,DARK,"shop")
            pane(front,u,.189,L-.209,2.677,.067)
            front(u,2.44,.253,L-.193,.062,.047,WHITE,"transom")
        front(u,3.01,.167,L,.523,.344,trim if number in (D,F) else STONE,"fascia")
    def deck(f,u,y,L,offset,key):
        guard={B:CREAM,C:"#65788e",D:CREAM,F:"#eee9e1"}[number]
        dep={B:1.04,C:1.17,D:.97,F:1.21}[number]
        pane(f,u,y+.21,L*.71,2.24,offset)
        f(u,y,offset+dep*.5-.005,L,.184,dep+.044,STONE,"slab")
        if stage>=5 and number==C:
            f(u,y+.174,offset+dep-.035,L,.883,.089,guard,"balcony glass","clear")
            for t in (-1,1):f(u+t*L*.31,y+.174,offset+dep-.035,.039,.885,.112,DARK,"post")
        elif stage>=5 and number in (B,F) and changes and key%8<changes:
            f(u,y+.174,offset+dep-.035,L,.883,.089,guard,"solid guard")
            pane(f,u,y+1.156,L-.188,1.652,offset+dep-.113)
            f(u,y+2.766,offset+dep-.072,L,.224,.19,CREAM,"header")
        else:f(u,y+.174,offset+dep-.035,L,.883,.089,guard,"solid guard")
        f(u,y+1.056,offset+dep-.035,L,.068,.086,DARK,"rail")
        for t in (-1,1):
            f(u+t*(L/2-.048),y+.174,offset+dep*.5,.087,.883,dep-.044,guard,"side guard")
            f(u+t*(L/2-.048),y+1.056,offset+dep*.5,.08,.068,dep,DARK,"return rail")


    def rounded(f,u,y,L):
        pane(f,u,y+.21,L*.62,2.24)
        def segment(v0,v1,inner,outer,col):
            def ring(v,r):
                return [f.map(u+L*.49*r*math.cos(m*math.pi/14),y+v,1.103*r*math.sin(m*math.pi/14)-.019) for m in range(15)]
            a,b,c,d=ring(v0,inner),ring(v0,outer),ring(v1,outer),ring(v1,inner)
            for i in range(14):
                quad(b[i],b[i+1],c[i+1],c[i],col)
                quad(a[i],d[i],d[i+1],a[i+1],col)
                quad(b[i],a[i],a[i+1],b[i+1],STONE)
                quad(c[i],c[i+1],d[i+1],d[i],CREAM)
            for i in (0,-1):quad(a[i],b[i],c[i],d[i],col)
        segment(0,.153,.015,1,CREAM)
        segment(.151,1.069,.9,1,CREAM)
        segment(1.055,1.12,.894,1.008,STONE)
    def dormer(x,s,L,z,depth):
        back=z-s*min(3.47,depth*.32)
        b=h+.96
        a=x-L/2
        box(x,h-.13,(z+back)/2,L,1.103,abs(z-back),wall,"dormer")
        f=facing(x,z,s)
        pane(f,0,h+.153,L*.578,.622)
        for t in (-1,1):
            X=x+t*L*.55
            Y=b+.56
            z0,z1=sorted((z+s*.185,back))
            left,right=sorted((x,X))
            lo,hi=(Y,b+.08) if left==x else (b+.08,Y)
            p0,p1,p2,p3=(left,lo,z0),(left,lo,z1),(right,hi,z1),(right,hi,z0)
            q0,q1,q2,q3=[(u,b-.045,v) for u,_,v in (p0,p1,p2,p3)]
            quad(p0,p1,p2,p3,sheet)
            quad(q0,q3,q2,q1,CREAM)
            quad(p0,p3,q3,q0,wall)
            quad(p1,q1,q2,p2,wall)
            quad(p0,q0,q1,p1,trim)
            quad(p2,q2,q3,p3,trim)

    def apartment_hip(x,z,L,T,H,rise):
        def ring(a,b,y):
            return [(x+u*a,H+y,z+v*b) for u,v in ((-1,-1),(-1,1),(1,1),(1,-1))]
        outer=ring(L*.5+.306,T*.5+.306,.158)
        rim=ring(L*.16,T*.134,rise+.155)
        inner=ring(L*.148,T*.12,rise+.152)
        base=ring(L*.148,T*.12,.147)
        box(x,H,z,L+.61,.159,T+.61,DARK,"deck")
        for i in range(4):
            quad(outer[i-1],outer[i],rim[i],rim[i-1],sheet)
            quad(rim[i-1],rim[i],inner[i],inner[i-1],DARK)
            quad(inner[i-1],inner[i],base[i],base[i-1],DARK)
        for t in (-1,1):
            for i in range(4):
                u=x+L*((i+.5)/4-.5)
                v=z+t*T*.245
                box(u,H-.024,v,.46,rise+.073,.543,DARK,"vent")
        box(x,H+.13,z,L*.295,.171,T*.239,STONE,"well floor")

    def services(x,z,L,T,H,rise,j):
        if number==A and j==2:
            for i in range(3):
                u=x+L*(i-1)*.142
                box(u,H-.03,z-T*.19,1.21,rise+.252,1.49,STONE,"curb")
                box(u,H+rise+.209,z-T*.19,1.27,.152,1.56,GLASS,"rooflight")
        elif number==B:
            for t in (-1,1):
                u=x+t*L*.351
                box(u,H-.1,z,L*.282,1.164,T*.93,sheet,"shoulder")
                box(u,H+.994,z,L*.295,.168,T*.952,CREAM,"coping")
                box(u,H+1.15,z-T*.257,L*.276,.122,T*.429,sheet,"deck")
                box(u,H+1.15,z+T*.151,L*.276,.122,T*.362,sheet,"deck")
                box(u,H+1.22,z-T*.173,.78,.721,.662,DARK,"stack")
        elif number==D and j==2:
            qty=max(2,round(L/3.46))
            for i in range(qty):
                u=x+L*((i+.5)/qty-.5)
                dormer(u,1,min(2.315,L/qty*.718),z+T/2+.319,T)
        elif number==E:
            qty=max(2,round(L/5))
            for i in range(qty):
                u=x+L*((i+.5)/qty-.5)
                box(u,H+.138,z-T*.296,L/qty-.063,.229,T*.342,("#867868","#9b8679","#795f53")[i%3],"cap")
            box(x,H+.036,z+T*.5+.192,L,.151,.183,DARK,"gutter")
        elif number==F:
            qty=max(2,round(L/9.67))
            for i in range(qty):
                u=x+L*((i+.5)/qty-.5)
                box(u,H-.038,z-.232*T,L/qty*.847,rise+.25,T*.475,wall,"shaft")
                box(u,H+rise+.193,z-.232*T,L/qty*.872,.142,T*.486,sheet,"cap")
                box(u,H-.038,z+.087*T,.482,rise+.491,.503,trim,"vent")
    def alterations(f,u,y,size,key):
        if not changes:return
        if key%11<changes*2:
            drop=.152+.198*(key%7)
            f(u,y+2.35-drop,.181,size+.068,drop,.071,CREAM,"blind")
            f(u,y+2.331-drop,.208,size+.084,.038,.057,STONE,"hem")
        if key%17<changes:
            f(u,y+.169,.182,.765,.437,.384,WHITE,"condenser")
            for t in (-1,1):f(u+t*.254,y+.11,.177,.065,.09,.423,DARK,"bracket")
            for i in range(4):f(u,y+.212+i*.102,.371,.523,.036,.055,STONE,"grille")

    def elevations(f,R,end,s,levels,H,j):
        count=max(1,round(R/(2.03 if number==A else 3.04)))
        if number in (B,C):count+=1-count%2
        L=R/count
        if number==D and stage<4:f(0,3.04,.132,R,.586,.289,trim,"fascia")
        if number==F and not end:
            f(0,.1,.326,L,H-.1,.679,trim,"core")
        for i in range(count):
            u=(i+.5-count/2)*L
            a=min(i,count-i-1)
            mid=i-count//2
            if stage>=4 and number==B:
                storefront(f,u,L,0,not mid)
                pane(f,u,4.27,L-.162,1.76)
                f(u,6.32,.132,L,.29,.294,STONE,"ledge")
            if number==B and a==0:
                f(u,6.7,.252,L,H-6.7,.524,trim,"corner")
                L1=L*.38
                for k in range(2,levels):pane(f,u,1.58+p*k,L1,1.45,.51)
                continue
            if number==B and mid==0:
                f(u,.12,.044,L,H-.12,.099,"#71808a","central bay")
            if number==F and not end and abs(u)<L*.54:
                if stage>=4:
                    def portal(x,y,z,*args):f(x,y,z+.659,*args)
                    entrance(portal,u,L)
                continue
            for k in range(levels):
                key=17*i+7*k+s
                y=.82+p*k
                if stage>=4:
                    if number==B and k<2:continue
                    if k==0:
                        if number==A and i==count//2 and not end and s>0 and R>8:
                            entrance(f,u,L)
                            continue
                        if number==C and (end and s<0 or not end and s<0 and i<3):
                            storefront(f,u,L,.21,i==1)
                            continue
                        if number==D:
                            storefront(f,u,L,0,i==count//2)
                            continue
                        if number==F and (end and s>0 or not end and s>0 and i>=count-2):
                            storefront(f,u,L,0,i==count-1)
                            continue
                if number==C and not k:continue
                if number==C and ((a==0 and end) or (a==1 and not end)) and k%2:
                    f(u,y, .65,L,p,1.336,trim,"oriel")
                    pane(f,u,y+.777,L*.65,1.46,1.31)
                    continue
                terrace=k>0 and (
                    number==B and abs(mid)==1 or
                    number==C and ((a==0 and end) or (a==1 and not end) or end and not mid) or
                    number==D and R>8 and a%4==0 or
                    number==F and not end and a%4 in (0,1))
                if stage>=5 and terrace and number==D:rounded(f,u,y,L)
                elif terrace:deck(f,u,y,L-.058,0,key)
                else:
                    v=.095 if number==B and mid==0 else 0
                    pane(f,u,y+.736,min(1.75,L*.681),1.53,v)
                    if stage>=5 and not v:
                        if number!=A:alterations(f,u,y,min(1.75,L*.681),key)
                        if number==A:
                            f(u,y+.64,.118,L*.726,.115,.294,trim,"sill")
                            f(u,y+2.271,.068,L*.741,.115,.172,trim,"lintel")
                        if number==F:f(u,y,.055,L,.115,.127,trim,"course")

    def wing(j,a,b,c,e):
        x,z,L,T=(a+b)/2,(c+e)/2,b-a,e-c
        levels=1 if number==A and j in (3,4) else n
        H=p*levels+.82
        if number==E:H=2.58
        box(x,0,z,L,H,T,wall)
        rise=min(2.42,T*{A:.113,B:.023,C:.112,D:.156,E:.016,F:.047}[number])
        if stage>=5:services(x,z,L,T,H,rise,j)
        if number==B:
            hip(x,z,L,T,H,rise,sheet)
            box(x,H,z,L*.37,2.095,T*.81,CREAM,"tower")
            hip(x,z,L*.37,T*.81,H+2.095,1.08,"#af5c52")
        elif number==C:
            box(x,0,z,L+.42,4.14,T+.42,"#595f68","podium")
            if stage>=5:apartment_hip(x,z,L,T,H,rise)
            else:hip(x,z,L,T,H,rise,sheet)
        elif stage>=5 and number==D and j in (1,2):
            if j==2:
                centre=z-T/2
                plane(x,L,centre,z+T/2+.24,H,1.76,sheet)
                left,right,back,_=parts[1]
                plane((left+right)/2,right-left,centre,back-.24,H,1.76,sheet)
                # The short link stops at the main wing. Close its raised edge.
                box((left+a)/2,H,centre,(left-a),1.923,.18,wall,"junction")
        elif number==A and j in (0,1):hip(x,z,L,T,H,rise,sheet)
        elif number==E:plane(x,L+.24,z-T*.5-.15,z+T*.5+.15,H,rise,sheet)
        else:
            for t in (-1,1):plane(x,L,z,z+t*(T/2+.24),H,rise,sheet if levels>1 else STONE)
        for f,R,end,s,mid in facades(j):
            if R<2:continue
            if number==E:
                if stage>=3 and not end and s>0:
                    qty=max(2,round(R/3.15))
                    for i in range(qty):
                        u=R*((i+.5)/qty-.5)
                        f(u,.032,.039,R/qty-.18,2.266,.106,trim,"door")
                        f(u,.032,.106,.064,2.266,.046,DARK,"mullion")
                        if stage>=4:
                            for q in (-1,1):
                                f(u+q*.116,.817,.142,.037,.355,.113,STONE,"pull")
                                for y in (.396,1.8):
                                    f(u+q*(R/qty*.5-.128),y,.103,.188,.08,.063,DARK,"hinge")
                            f(u,2.29,.073,R/qty,.174,.186,STONE,"header")
                if not end and s<0:
                    qty=max(2,round(R/6.4))
                    for i in range(qty):pane(f,R*((i+.5)/qty-.5),2.06,1.24,.291)
                continue
            if stage>=3:
                elevations(f,R,end,s,levels,H,j)
                continue
            qty=max(1,round(R/3.2))
            if number==D:f(0,3.04,.132,R,.586,.289,trim,"fascia")
            for i in range(qty):
                u=(i+.5-qty/2)*R/qty
                for k in range(levels):
                    if number==C and not k:continue
                    pane(f,u,1.58+p*k,min(1.63,R/qty*.68))
    if stage==1:
        count=max(1,round(w/20))
        for j in range(count):
            block((j+.5-count/2)*w/count,0,w/count,d,j,count)
    else:
        for j,part in enumerate(parts):wing(j,*part)
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
    return rows
