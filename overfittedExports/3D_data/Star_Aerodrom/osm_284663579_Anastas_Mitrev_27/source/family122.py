"""Star Aerodrom, mixed-height sites. Inventory centres in metres."""
import math

STREET="Star Aerodrom"
A,B,C,D,E,F,G=284742281,476196276,284663564,284663579,236535214,236535215,284663576
LABELS={A:"Apartments 284742281",B:"Venijamin Macukovski 4 school",C:"Venijamin Macukovski 2A",
        D:"Anastas Mitrev 27",E:"Venijamin Macukovski 4",F:"Venijamin Macukovski 6",G:"Anastas Mitrev 24"}
PLANS={A:("osm_284742281",26.26,13.94,5,33.24),
       B:("osm_476196276",65.79,126.14,3,32.05),
       C:("osm_284663564",52.98,19.31,6,-58.25),
       D:("osm_284663579",46.19,22.09,6,-58.57),
       E:("osm_236535214",52.64,17.85,6,-58.22),
       F:("osm_236535215",52.2,18.84,6,-58.31),
       G:("osm_284663576",45.18,21.57,5,-58.32)}
LIMITS={A:((18,58),(11,24),(4,14)),B:((46,106),(86,179),(2,6)),
        C:((22,114),(14,37),(4,18)),D:((19,96),(15,39),(4,18)),
        E:((19,110),(12,34),(4,18)),F:((21,97),(14,36),(4,18)),
        G:((19,99),(15,41),(4,18))}
VIEWS={A:[1,3,0],B:[0,13,23],C:[1,0,6],D:[6,2,11],E:[7,10,12],F:[2,7,13],G:[12,1,13]}
WHITE="#e9e9df"
MINT="#b1c2a8"
CREAM="#dfdfd1"
STONE="#a9a9a0"
PINE="#647268"
DARK="#4b514a"
GLASS="#637781"


def closeups(num,w,d,n):
    x,z,yaw={A:(0,21,0),B:(-43,-21,90),C:(0,-24,180),D:(0,25,0),
             E:(0,-24,180),F:(0,-24,180),G:(11,26,0)}[num]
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
        raise ValueError("outside family 122 bounds")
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


    wall={A:"#e1d3be",B:"#c18866",C:"#d4b68f",D:"#e2dbca",E:"#ded2bf",F:"#e4d3c7",G:"#ead7c0"}[number]
    trim={A:"#ceac93",B:"#9d998e",C:"#975745",D:"#965843",E:"#c3a78a",F:"#d49f8c",G:"#c7976e"}[number]
    sheet={A:"#9d796b",B:"#a65747",C:"#837b73",D:"#546468",E:"#9e5954",F:"#944d46",G:"#b4a994"}[number]
    raw={
        B:[(-19.85,-7.72,-55.34,-9.45),(-27.43,-19.85,-9.45,3.06),
           (-19.85,-7.72,-9.45,3.06),(-19.14,-8.65,3.06,18.86),
           (-21.97,-4.65,18.86,70.8),(-7.72,7.35,-9.95,1.63),
           (7.35,38.36,-38.47,-12.45),(7.35,34.24,-12.45,1.63)]}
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



    def deck(f,u,y,L,offset,key):
        guard={A:"#c8a576",C:"#e5d5bb",D:"#af8a70",E:"#dfd7c8",F:"#dda68b",G:"#e4d8bf"}[number]
        dep={A:.88,C:1.415,D:.99,E:1.38,F:1.18,G:1.16}[number]
        pane(f,u,y+.21,L*.71,2.24,offset)
        f(u,y,offset+dep*.5-.005,L,.184,dep+.044,STONE,"slab")
        if stage>=5 and number in (C,E,F,G):
            f(u,y+.174,offset+dep-.035,L,.565,.089,guard,"solid guard")
            for q in range(3):f(u,y+.783+q*.102,offset+dep-.035,L,.043,.063,WHITE,"rail")
            for q in (-1,1):f(u+q*(L/2-.051),y+.651,offset+dep-.035,.051,.451,.067,WHITE,"rail")
            if changes and key%9<changes:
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

    def elevations(f,R,end,s,levels,H,j):
        count=max(1,round(R/3.12))
        if number==B:
            if j==6 and not end:return
            for i in range(count):
                L=R/count
                u=(i+.5-count/2)*L
                f(u-L*.458,0,.079,.226,H,.182,STONE,"post")
                for k in range(levels):
                    if stage>=4 and not k and R>9 and i==count//2 and j in (0,2,4,5,7):
                        entrance(f,u,L)
                        continue
                    y=.98+k*p
                    f(u,y-.31,.072,L,.257,.17,STONE,"beam")
                    pane(f,u,y+.576,L*.772,1.719)
                    f(u,y+1.763,.184,L*.77,.062,.066,STONE,"transom")
            return
        if end:count+=1-count%2
        if number in (C,E,F) and not end:
            count=max(1,round(R/17.64))*6
        if number==G and not end:count=max(1,round(R/22.59))*7
        L=R/count
        if number==A:
            f(0,H-p,.036,R,p,.093,trim,"top cladding")
            f(0,H-2*p,.21,R,.225,.46,trim,"belt")
        for i in range(count):
            u=(i+.5-count/2)*L
            a=min(i,count-i-1)
            mid=i-count//2
            if number==D and end and a<2:
                f(u,.82,.039,L,H-.82,.099,trim,"panel")
                if a==0:continue
            if number in (C,E,F) and not end and s<0 and i%6==3:
                f(u,0,.93,L*1.29,H+1.43,1.88,CREAM,"stair tower")
                f(u,H+1.38,.93,L*1.4,.163,2.27,trim,"cap")
                if stage>=4:
                    def tower(x,y,z,*args):f(x,y,z+1.86,*args)
                    entrance(tower,u,L)
                    f(u,3.53,1.95,L*1.52,.23,1.56,trim,"canopy")
                    for r in range(2*(n-1)):
                        f(u,3.84+p*r*.5,2.035,L,.054,.072,WHITE,"transom")
                if stage==4 and number==C:
                    for m in range(18):
                        def pt(q,r):
                            angle=q*math.pi/18
                            return f.map(u+r*L*math.cos(angle),H+.356+r*1.5*math.sin(angle),1.887+.153*math.cos(angle)**2)
                        quad(pt(m,.305),pt(m,.495),pt(m+1,.495),pt(m+1,.305),GLASS)
                        for point in (pt(m,.305),pt(m+1,.305),f.map(u,H+.343,2.058)):mesh["xyz"].extend(point)
                        mesh["colors"].append(trim)
                if stage>=5 and number==C:
                    for m in range(18):
                        def pt(q,r):
                            angle=q*math.pi/18
                            return f.map(u+r*L*math.cos(angle),H+.356+r*1.76*math.sin(angle),2.041)
                        quad(pt(m,.305),pt(m+1,.305),pt(m+1,.495),pt(m,.495),GLASS)
                        for point in (pt(m+1,.305),pt(m,.305),f.map(u,H+.343,2.041)):mesh["xyz"].extend(point)
                        mesh["colors"].append(trim)
                        quad(pt(m,.495),pt(m+1,.495),pt(m+1,.524),pt(m,.524),WHITE)
                    f(u,H+.315,1.939,L*.72,.455,.196,trim,"arch backing")
                f(u,3.83,1.896,L*1.07,H-3.46,.146,trim,"infill")
                for t in (-1,1):f(u+t*L*.4,3.83,1.98,L*.19,H-3.46,.11,GLASS,"pane","clear")
                continue
            if number==G and not end and s>0 and i%7==3:
                f(u,0,.347,L,H,.72,CREAM,"stair")
                if stage>=4:
                    def lobby(x,y,z,*args):f(x,y,z+.696,*args)
                    entrance(lobby,u,L)
                    if stage>=5:
                        for t in (-1,1):
                            for m in range(9):
                                lobby(u+t*(m+.5)*L*.064,3.456-.046*m,.93,L*.077,.191,1.907,trim,"pediment")
                    for k in range(1,n):
                        for r in range(3):lobby(u,1.54+p*k+.62*r,.17,L*.49,.062,.083,CREAM,"transom")
                for k in range(1,n):pane(f,u,.94+k*p,L*.45,2.49,.703)
                continue
            if number==F and end and s>0 and abs(mid)<2:
                f(u,H-3*p,.677,L,3*p,1.385,wall,"oriel")
            for k in range(levels):
                key=17*i+7*k+s
                y=.82+p*k
                v=0
                if stage>=4:
                    if not k and number in (A,D) and not end and i==count//2:
                        entrance(f,u,L)
                        continue
                    if number==E and end:
                        f(u,y,.065,L,.166,.151,WHITE,"belt")
                        f(u-L*.458,y,.062,.209,p,.137,WHITE,"pier")
                    if number==D and end and a==2 and k<=1:
                        for r in range(10):f(u+(r-4.5)*.167,y+.737,.238,.027,.88,.032,DARK,"bar")
                        for y0 in (.737,1.602):f(u,y+y0,.117,1.644,.048,.259,DARK,"rail")
                if number==A and k==n-1:v=.083
                if number==D and end and a<2:v=.088
                if number==F and end and s>0 and abs(mid)<2 and k>=n-3:v=1.365
                terrace=k>0 and (
                    number==A and (end and not mid and k<n-2 or not end and a%3==1) or
                    number in (C,E,F) and not end and i%6 in (0,1,5) or
                    number==F and end and s>0 and not mid and k>=n-3 or
                    number==D and not end and a%4==1 or
                    number==G and not end and i%7 in (1,5))
                if stage>=4 and terrace and number==F and end:
                    def out(x,y0,z,*args):f(x,y0,z+v,*args)
                    out.map=lambda x,y0,z:f.map(x,y0,z+v)
                    rounded(out,u,y,L)
                elif terrace:deck(f,u,y,L-.058,v,key)
                else:
                    pane(f,u,y+.736,min(1.75,L*.681),1.53,v)
                    if stage>=5 and not v:alterations(f,u,y,min(1.75,L*.681),key+6*i+int(number)%29)

    def school(x,z,L,T,H,j):
        # The long classroom ridges turn with each wing. Panels sit on the
        # east slope as seen in the rotated tile, with their bases keyed in.
        span=L/2+.24
        rise=L*.081
        for sign in (-1,1):
            a,b=sorted((x,x+sign*span))
            c,e=z-T/2,z+T/2
            def height(X):return H+.164+rise*(1-abs(X-x)/span)
            def slab(a,b,c,e,lift,bottom,col):
                points=((a,c),(a,e),(b,e),(b,c))
                low=[(u,bottom,v) for u,v in points]
                top=[(u,height(u)+lift,v) for u,v in points]
                quad(*top,col)
                quad(*reversed(low),CREAM)
                for k in range(4):quad(low[k-1],low[k],top[k],top[k-1],WHITE)
            slab(a,b,c,e,0,H,sheet)
            if sign>0:
                rows=max(2,round(T*.64/1.46))
                cols=max(2,round(L*.29/.99))
                for i in range(cols):
                    u=x+L*.08+i*L*.29/cols
                    for k in range(rows):
                        v=z+T*(-.39)+k*T*.64/rows
                        slab(u,u+L*.29/cols-.041,v,v+T*.64/rows-.054,.055,H+.127,"#3d4953")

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


    def roof_details(x,z,L,T,H,rise):
        if number in (C,D):
            qty=max(2,round(L/(4.8 if number==D else 5.94)))
            for t in (-1,1):
                for i in range(qty):
                    u=x+L*((i+.5)/qty-.5)
                    if number==C and t<0 and any(abs(u-L*((q+.58)/max(1,round(L/17.64))-.5))<4 for q in range(max(1,round(L/17.64)))):continue
                    dormer(u,t,min(2.42,L/qty*.58),z+t*(T*.5+.321),T)
        if number==B:return
        qty=max(2,round(L/6.78))
        for i in range(qty):
            u=x+L*((i+.5)/qty-.5)
            v=z+(-1)**i*T*.1
            box(u,H-.05,v,.49,rise+.532,.57,STONE,"vent")
            box(u,H+rise+.45,v,.581,.114,.684,trim,"cap")

    def crown(L,T,H,rise):
        # Bend in the roof profile towards the eaves.
        for t in (-1,1):
            edge=t*(T/2+.24)
            join=t*T*.301
            plane(0,L,join,edge,H,rise*.69,sheet)
            box(0,H,t*T*.1505,L,.156+rise*.69,T*.301,trim,"attic")
            plane(0,L,0,join,H+rise*.69,rise*.31,sheet)
            for i in range(max(2,round(L/6.47))):
                u=L*((i+.5)/max(2,round(L/6.47))-.5)
                dormer(u,t,2.01,edge,T)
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

    def wing(j,a,b,c,e):
        x,z,L,T=(a+b)/2,(c+e)/2,b-a,e-c
        levels=n if number!=B or j in (0,4) else max(1,n-1)
        H=p*levels+.82
        if number==B and j==6:H+=2.76
        box(x,0,z,L,H,T,wall)
        rise=min(2.42,T*{A:.146,B:.074,C:.064,D:.092,E:.108,F:.097,G:.056}[number])
        if stage>=5:roof_details(x,z,L,T,H,rise)
        if stage>=5 and number==A:crown(L,T,H,rise)
        elif stage>=5 and number==B and j==4:school(x,z,L,T,H,j)
        elif stage>=5 and number==B and j==6:
            for t in (-1,1):
                plane(x,L,z,z+t*(T*.5+.24),H,rise,sheet)
            box(x+L*.235,H,z+T*.165,L*.255,rise+.047,T*.175,DARK,"vent")
            for r in range(2):
                box(x+L*.235,H+rise+.034,z+T*(.124+.08*r),L*.239,.11,T*.059,GLASS,"rooflight")
        elif stage>=5 and number in (C,E,F):
            qty=max(3,round(L/10.94))
            palette={C:("#756e65","#827d77","#726c69","#666260","#887f74"),
                     E:("#704846","#955454","#a36557","#aba097","#c6c1b6"),
                     F:("#814346","#545054","#ad5f53","#ad6963","#95625c")}[number]
            for i in range(qty):
                for t in (-1,1):
                    col=palette[(i+(t>0 and number!=C))%5]
                    plane(x+L*((i+.5)/qty-.5),L/qty,z,z+t*(T/2+.24),H,rise,col)
        elif stage>=5 and number==G:
            for t in (-1,1):
                plane(x-.349*L,L*.302,z,z+t*(T/2+.24),H,rise,"#938382" if t<0 else "#b1a09a")
            hip(x+.151*L,z,L*.698-.48,T,H,rise,"#cec6b8")
            box(x-.198*L,H,z,.127,rise+.191,T+.447,STONE,"fire wall")
        elif number in (D,G):hip(x,z,L,T,H,rise,sheet)
        elif number==B and j in (0,1,2,3,5):box(x,H,z,L,.186,T,"#696461","deck")
        else:
            for t in (-1,1):plane(x,L,z,z+t*(T/2+.24),H,rise,sheet)
        for f,R,end,s,mid in facades(j):
            if R<2:continue
            if stage>=3:
                elevations(f,R,end,s,levels,H,j)
                continue
            qty=max(1,round(R/3.2))
            if number==A:f(0,H-p,.036,R,p,.093,trim,"top cladding")
            if number==D and end:
                for t in (-1,1):f(t*.372*R,.82,.039,R*.25,H-.82,.099,trim,"panel")
            for i in range(qty):
                u=(i+.5-qty/2)*R/qty
                for k in range(levels):pane(f,u,1.58+p*k,min(1.63,R/qty*.68),v=.083 if (number==A and k==n-1 or number==D and end) else 0)
    if stage==1:
        count=max(1,round(w/20))
        for j in range(count):
            block((j+.5-count/2)*w/count,0,w/count,d,j,count)
    else:
        for j,part in enumerate(parts):wing(j,*part)
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
    return rows
