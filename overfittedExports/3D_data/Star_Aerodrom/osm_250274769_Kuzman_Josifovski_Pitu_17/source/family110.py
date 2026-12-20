"""Star Aerodrom, mixed-height sites. Inventory centres in metres."""
import math

STREET="Star Aerodrom"
A,B,C,D,E,F=250274769,322459677,284663588,284663565,284663591,236542249
LABELS={A:"Kuzman Josifovski Pitu 17",B:"Vladimir Komarov 5",C:"Anastas Mitrev 1",
        D:"Venijamin Macukovski 1A",E:"Anastas Mitrev 3",F:"Kuzman Josifoski Pitu 26"}
PLANS={A:("osm_250274769",70.83,33.54,2,41.38),
       B:("osm_322459677",50.37,70.64,3,40),
       C:("osm_284663588",67.4,22.8,6,-56.18),
       D:("osm_284663565",65.64,17.22,7,-58.15),
       E:("osm_284663591",65.41,17.34,7,-57.43),
       F:("osm_236542249",58.32,31.4,7,38.26)}
LIMITS={A:((42,118),(23,53),(2,5)),B:((33,86),(46,107),(2,6)),
        C:((20,114),(14,37),(4,18)),D:((19,118),(12,34),(4,18)),
        E:((19,110),(12,34),(4,18)),F:((38,91),(22,49),(4,18))}
VIEWS={A:[0,11,1],B:[15,20,16],C:[10,11,0],D:[10,5,12],E:[6,1,17],F:[12,0,15]}
WHITE="#e9e9df"
MINT="#b1c2a8"
CREAM="#dfdfd1"
STONE="#a9a9a0"
PINE="#647268"
DARK="#4b514a"
GLASS="#637781"



def closeups(num,w,d,n):
    x,z,yaw={A:(0,-30,180),B:(-5,-46,180),C:(-15,26,0),
             D:(0,-23,180),E:(16,24,0),F:(-1,-31,180)}[num]
    h=n*2.96
    return [[x,2.1,z,yaw,4,36],[x+5,h*.59,z,yaw-13 if yaw==0 else yaw+13,0,45],
            [-9,h+15,19,23,-34,57],[9,h+11,-18,-157,-26,45]]

def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,T0,N,_=PLANS[number]
    w=W if width is None else width
    d=T0 if depth is None else depth
    n=N if levels is None else levels
    if not (all(lo<=value<=hi for (lo,hi),value in zip(LIMITS[number],(w,d,n))) and
            int(n)==n and 0<=changes<=4 and (stage in (1,2,3,4,5) or stage==9 and number==A)):
        raise ValueError("outside family 110 bounds")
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

    wall={A:"#bec4ca",B:"#e1c7a9",C:"#d1b598",D:"#e4d3bb",E:"#e3e1dc",F:"#dec6a4"}[number]
    trim={A:"#58626a",B:"#cf9e8c",C:CREAM,D:"#936e5d",E:"#50515a",F:"#b78d68"}[number]
    sheet={A:"#bdbebc",B:"#d7d4ca",C:"#947d72",D:"#a85a52",E:"#d3cdc4",F:"#925648"}[number]
    raw={
        B:[(-23.19,4.61,-32.51,-23),(-18.49,4.61,-23,-10.91),
           (-21.25,-5.06,-10.91,9.94),(-18.32,7.26,9.94,19.42),
           (-5.06,16.82,3.46,9.94),(16.82,27.18,-11.15,12.23),
           (7.26,16.82,9.94,12.23),(7.26,18.55,12.23,38.13)],
        F:[(-26.47,-10.6,-6.23,16.56),(-13.32,-10.6,-14.84,-6.23),
           (-10.6,9.37,-14.84,.8),(9.37,9.86,-14.84,-6),
           (9.37,31.84,-6,9.5)]}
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

    def balcony(f,u,y,L,deep,base,guard,key):
        pane(f,u,y+.21,L*.69,2.24)
        f(u,y,deep*.5-.005,L,.184,deep+.044,base,"slab")
        if stage>=5 and number in (D,F):
            f(u,y+.174,deep-.035,L,.535,.089,guard,"solid guard")
            for q in range(3):f(u,y+.77+q*.102,deep-.035,L,.043,.063,WHITE,"rail")
            for q in (-1,1):f(u+q*(L/2-.051),y+.651,deep-.035,.051,.451,.067,WHITE,"rail")
        elif stage>=5 and number==E and key%3:
            f(u,y+.174,deep-.035,L,.883,.089,GLASS,"guard glass","clear")
        else:f(u,y+.174,deep-.035,L,.883,.089,guard,"solid guard")
        f(u,y+1.056,deep-.035,L,.068,.086,DARK,"rail")
        for t in (-1,1):
            f(u+t*(L/2-.048),y+.174,deep*.5,.087,.883,deep-.044,guard,"side guard")
            f(u+t*(L/2-.048),y+1.056,deep*.5,.08,.068,deep,DARK,"return rail")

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

    def centre(L,T,H):
        setin=1.86
        box(0,0,0,L-2*setin,H,T-2*setin,DARK)
        box(0,3.54,0,L,.276,T,wall,"ledge")
        box(0,H-.94,0,L,.94,T,wall,"cap")
        for end in (False,True):
            R=(T if end else L)-2*setin
            qty=max(5,round(R/3.05))
            groups=max(1,round(R/17))
            for s in (-1,1):
                line=s*((L if end else T)*.5-setin)
                f=facing(line if end else 0,0 if end else line,s,end)
                for i in range(qty):
                    u=(i+.5-qty/2)*R/qty
                    if stage>=5 and changes and not end and i%3==0:
                        f(u,4.914,1.81,R/qty*.875,.297,.395,"#8d7e71","planter")
                    if stage>=4 and i==qty//2:entrance(f,u,R/qty)
                    else:pane(f,u,.27,R/qty-.163,2.978)
                    for k in range(n-1):pane(f,u,4.87+k*p,R/qty-.144,1.94)
                    if i%2==0:f(u-R/qty*.5,0,1.06,.412,3.58,.485,"#a39580","column")
                f(0,3.78,1.76,R,1.159,.199,wall,"parapet")
                for i in range(groups):
                    u=(i+.5-groups/2)*R/groups
                    if stage==9:
                        span=R/groups
                        run=span*.343
                        # The mall has recessed open galleries between folded screens.
                        for side in (-1,1):
                            f(u+side*(run-.14)/2,4.876,1.151,.285,H-4.86,2.371,STONE,"screen return")
                        f(u,3.575,1.844,run+.22,1.52,.68,STONE,"skirt")
                        f(u,H-.66,1.91,run+.22,.655,.87,STONE,"boxed head")
                        if i+1<groups:
                            mid=u+span/2
                            f(mid,5.35,1.756,span-run,.13,.22,DARK,"gallery rail")
                            for k in range(1,6):
                                f(mid+(k-3)*(span-run)/6,4.91,1.756,.075,.48,.08,DARK,"gallery post")
                            f(mid,H-1.42,1.02,span-run,.126,2.11,STONE,"soffit")
                    if stage>=4:
                        W1=R/groups*.343
                        ribs=max(3,round(W1/.26))
                        for r in range(ribs):f(u+W1*((r+.5)/ribs-.5),4.91,1.874,.066,H-5.73,.085,STONE,"rib")
                    f(u,4.91,1.027,R/groups*.343,H-5.73,1.662,wall,"screen")

    def classrooms(f,R,levels,H,j):
        bays=max(1,round(R/3.8))
        L=R/bays
        for i in range(bays):
            u=(i+.5-bays/2)*L
            f(u-L*.465,0,.053,.18,H,.134,WHITE,"pier")
            for k in range(levels):
                if stage>=4 and i==bays//2 and not k and R>9 and j in (0,3,4,5,7):
                    entrance(f,u,L)
                    continue
                size=L*.778
                y=1.257+p*k
                pane(f,u,y,size,2.08)
                if stage>=5 and changes and (i+3*k+j)%9<changes:
                    f(u,y+1.53,.181,size,.53,.077,CREAM,"blind")
                f(u,y+.61,.19,size,.068,.071,WHITE,"transom")

    def housing(f,R,end,s,levels,H,j):
        if R<2.35:return
        qty=max(3,round(R/3.04))
        qty+=1-qty%2
        L=R/qty
        if number in (C,D,E) and end:
            qty=5 if number!=C else 7
            L=R/qty
        for i in range(qty):
            u=(i+.5-qty/2)*L
            a=abs(i-qty//2)
            edge=min(i,qty-1-i)
            if end:deck=number==C and a<2 or number==D and a==0 or number==F and a==1 and R>11
            else:
                deck={C:edge%5 in (0,1),D:edge%5 in (2,4),E:edge%5 in (1,3),
                      F:a%3==1 and R>12}[number]
            if number==C:
                for k in range(levels):f(u,.82+p*k,.027,L,.154,.118,WHITE,"belt")
            if number==D and (end and edge==0 or not end and edge<=1):
                f(u,3.78,.086,L,H-3.78,.194,trim,"end bay")
            if number==E and end and not a:
                f(u,.81,.128,L*1.52,H-.81,.29,trim,"shaft")
            if stage>=4 and number in (C,D,E):
                if number==D and (end and edge==0 or not end and edge<=1):
                    for r in range((levels-1)*5):
                        f(u,3.83+r*p/5,.19,L,.033,.036,"#705142","panel joint")
                stair=(number==C and not end and s<0 and edge%7==3 or
                       number==E and not end and s>0 and edge%10==5)
                if stair:
                    f(u,.0,.122,L-.031,H,.27,STONE,"stair")
                    entrance(f,u,L)
                    for k in range(1,levels):
                        y=.82+p*k
                        pane(f,u,y+.066,L*.766,p-.18,.25)
                        for q in range(1,4):f(u,y+q*p/4,.43,L*.79,.058,.081,WHITE,"transom")
                    continue
                if number==E and not end and edge%5==2:
                    for side in (-1,1):
                        f(u+side*L*.476,3.77,.319,.145,H-3.77,.657,WHITE,"fin")
            for k in range(levels):
                if stage>=4 and k==0:
                    if (number==C and end and not a or
                        number==D and not end and not a or
                        number==E and not end and s<0 and edge%10==5):
                        entrance(f,u,L)
                        continue
                    if number==D and not end and s<0:
                        f(u,0,.043,L,3.76,.095,STONE,"frontage")
                        pane(f,u,.29,L-.28,2.77,.087)
                        f(u,2.59,.281,L-.28,.064,.089,WHITE,"transom")
                        continue
                y=.82+p*k
                if k and deck:
                    guard={C:CREAM,D:trim,E:"#936e5e",F:"#bb996e"}[number]
                    balcony(f,u,y,L-.063,1.394 if number==C else 1.14,wall,guard,i+k)
                else:
                    size=min(L*.63,1.68)
                    offset=.274 if number==E and end and not a else .18 if number==D and k and (end and edge==0 or not end and edge<=1) else 0
                    pane(f,u,y+.789,size,1.59,offset)
                    if stage>=5 and offset==0:
                        alterations(f,u,y,size,i*13+k*7+s+j)
                        if number==C:
                            f(u,y+.677,.147,size+.113,.114,.34,WHITE,"sill")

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
                rows=max(2,round(T*(.46 if j==2 else .56)/1.46))
                cols=max(2,round(L*.29/.99))
                for i in range(cols):
                    u=x+L*.08+i*L*.29/cols
                    for k in range(rows):
                        v=z+T*(-.46 if j==2 else -.108)+k*T*.53/rows
                        slab(u,u+L*.29/cols-.041,v,v+T*.53/rows-.054,.055,H+.127,"#3d4953")

    def dormer(x,s,L):
        z=s*(d/2+.38)
        back=z-s*min(3.47,d*.25)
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

    def mall_roof(x,z,L,T,H):
        box(x,H,z,L,.129,T,STONE,"deck")
        for t in (-1,1):
            X=x+t*L*.25
            def ring(a,b,y):
                return [(X+u*a,H+y,z+v*b) for u,v in ((-1,-1),(-1,1),(1,1),(1,-1))]
            outer=ring(L*.25,T*.5,.125)
            peak=ring(L*(.162 if t<0 else .134),T*(.34 if t<0 else .31),1.87 if t<0 else 1.53) if stage==9 else ring(L*.14,T*.31,1.63)
            inner=ring(L*.064,T*.125,.85)
            base=ring(L*.064,T*.125,.121)
            for k in range(4):
                quad(outer[k-1],outer[k],peak[k],peak[k-1],sheet)
                quad(peak[k-1],peak[k],inner[k],inner[k-1],"#979fa5")
                quad(inner[k-1],inner[k],base[k],base[k-1],DARK)
            box(X,H+.122,z,L*.127,.131,T*.249,"#667783","rooflight")
            if stage==9:
                # Raised monitor in the well. Keep the four inner gutters clear.
                for side in (-1,1):
                    box(X+side*L*.059,H+.235,z,.126,.52,T*.234,DARK,"curb")
                    box(X,H+.235,z+side*T*.115,L*.12,.52,.139,DARK,"curb")
                for s in (-1,1):
                    a,b=X-L*.059,X+L*.059
                    Z=z+s*T*.114
                    pts=[(a,H+.76,Z),(b,H+.76,Z),(b,H+1.3,z),(a,H+1.3,z)]
                    if s<0:pts.reverse()
                    quad(*pts,"#788991")
                    end=X+s*L*.059
                    for point in [(end,H+.76,z-s*T*.114),(end,H+1.3,z),(end,H+.76,z+s*T*.114)]:
                        mesh['xyz'].extend(point)
                    mesh['colors'].append("#697780")
                box(X,H+1.24,z,L*.12,.133,.146,WHITE,"rooflight ridge")
        box(x,H,z,L*.087,1.66,T*.213,wall,"shaft")
        box(x,H+1.6,z,L*.087+.24,.147,T*.213+.24,WHITE,"cap")

    def services(x,z,L,T,H,rise):
        if number in (A,B) or L<4:return
        qty=max(1,round(L/(5 if number==D else 7)))
        for i in range(qty):
            u=x+L*((i+.5)/qty-.5)
            v=z+(-1)**i*T*.1
            box(u,H-.05,v,.49,rise+.532,.57,STONE,"vent")
            box(u,H+rise+.45,v,.581,.114,.684,trim,"cap")
        if number==E:
            towers=max(1,round(L/32))
            for i in range(towers):
                u=x+L*((i+.5)/towers-.5)
                box(u,H,z,4.59,rise+.95,3.8,wall,"shaft")
                box(u,H+rise+.886,z,4.84,.186,4.15,sheet,"cap")
        if number==D:
            bays=max(2,round(L/4.55))
            for i in range(bays):
                for s in (-1,1):
                    dormer(x+L*((i+.5)/bays-.5),s,min(2.55,L/bays*.67))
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
        levels=n if number!=B or j in (5,7) else max(1,n-2)
        H=levels*p+.82
        if number==A:H+=1.36
        if number==B:H+=.54
        if stage>=4 and number==B and j in (5,7):box(x,0,z,L,H,T,CREAM)
        elif stage>=3 and number==A:centre(L,T,H)
        else:box(x,0,z,L,H,T,wall)
        rise=min(2.42,T*{A:.043,B:.051,C:.061,D:.134,E:.072,F:.127}[number])
        if stage>=5:services(x,z,L,T,H,rise)
        if stage>=5 and number==A:mall_roof(x,z,L,T,H)
        elif stage>=5 and number==B and j in (2,5,7):school(x,z,L,T,H,j)
        elif stage>=5 and number==C:
            qty=max(2,round(L/10.94))
            for i in range(qty):
                for t in (-1,1):
                    col=("#948682","#a3958a","#877b75","#665e60")[(i*3+t)%4]
                    plane(x+L*((i+.5)/qty-.5),L/qty,z,z+t*(T/2+.24),H,rise,col)
        elif number in (E,F):hip(x,z,L,T,H,rise,sheet)
        elif number==A:
            for t in (-1,1):hip(x+t*L*.25,z,L*.5-.48,T,H,rise,sheet)
        else:
            for t in (-1,1):plane(x,L,z,z+t*(T/2+.24),H,rise,sheet)
        if stage>=4 and number==F:
            box(x,0,z,L+.12,.422,T+.12,STONE,"plinth")
        for f,R,end,s,mid in facades(j):
            if R<2:continue
            if number==B and j in (5,7) and not end:continue
            if stage>=3:
                if number==B:classrooms(f,R,levels,H,j)
                elif number!=A:housing(f,R,end,s,levels,H,j)
                continue
            qty=max(1,round(R/3.2))
            if number==E and end:f(0,.82,.039,R*.32,H-.82,.099,trim,"panel")
            if number==D and not end:
                for t in (-1,1):f(t*.429*R,3.78,.036,.142*R,H-3.78,.091,trim,"panel")
            for i in range(qty):
                u=(i+.5-qty/2)*R/qty
                for k in range(levels):pane(f,u,1.58+p*k,min(1.63,R/qty*.68))

    if stage==1:
        count=max(1,round(w/20))
        for j in range(count):
            block((j+.5-count/2)*w/count,0,w/count,d,j,count)
    else:
        for j,part in enumerate(parts):wing(j,*part)
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
    return rows
