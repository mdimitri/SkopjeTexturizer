"""Star Aerodrom, mixed-height sites. Inventory centres in metres."""
import math

STREET="Star Aerodrom"
A,B,C,D,E,F=174467383,38002601,284663583,284663572,236534580,477572507
LABELS={A:"Bojmija 1",B:"Vladimir Komarov 8",C:"Petar Acev 26",
        D:"Venijamin Macukovski 17",E:"Venijamin Macukovski 24",F:"Warehouse 477572507"}
PLANS={A:("osm_174467383",65.2,32.25,8,36.83),
       B:("osm_38002601",86.1,12.86,5,39.5),
       C:("osm_284663583",45.59,21.67,6,-57.82),
       D:("osm_284663572",41.41,16.55,3,-58.63),
       E:("osm_236534580",49.78,11.79,2,-58.45),
       F:("osm_477572507",29.96,14.84,1,-58.45)}
LIMITS={A:((42,117),(23,49),(4,18)),B:((25,135),(10,32),(3,15)),
        C:((20,114),(14,37),(4,18)),D:((19,90),(12,30),(2,10)),
        E:((19,104),(9,27),(2,8)),F:((18,70),(11,31),(1,3))}
VIEWS={A:[8,2,13],B:[1,8,6],C:[1,5,7],D:[5,0,6],E:[10,6,2],F:[2,8,0]}
WHITE="#e9e9df"
MINT="#b1c2a8"
CREAM="#dfdfd1"
STONE="#a9a9a0"
PINE="#647268"
DARK="#4b514a"
GLASS="#637781"



def closeups(num,w,d,n):
    if num==F:
        return [[w/2+14,2,-1,-90,1,39],[-w/2-13,2,1,90,3,44],
                [9,20,16,-25,-37,57],[-8,16,-17,152,-28,48]]
    x={A:14,B:31,C:-w*.25,D:-w*.25,E:-w/3}[num]
    side=1 if num==C else -1
    yaw=0 if side>0 else 180
    h=n*2.96
    return [[x,2.1,side*(d/2+13),yaw,4,36],
            [x+4*side,h*.59,side*(d/2+15),yaw-10,0,45],
            [-9,h+15,19,23,-34,57],[9,h+11,-18,-157,-26,45]]

def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,T0,N,_=PLANS[number]
    w=W if width is None else width
    d=T0 if depth is None else depth
    n=N if levels is None else levels
    if not (all(lo<=value<=hi for (lo,hi),value in zip(LIMITS[number],(w,d,n))) and
            int(n)==n and 0<=changes<=4 and stage in (1,2,3,4,5)):
        raise ValueError("outside family 107 bounds")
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

    wall={A:"#d2c8b1",B:"#c6c2b9",C:"#e8d3a7",D:"#deac86",E:"#bdb4a1",F:"#ccc4b1"}[number]
    trim={A:"#844b46",B:"#8d8a82",C:"#a27558",D:"#927259",E:"#836757",F:"#84796c"}[number]
    sheet={A:"#9d6459",B:"#74736f",C:"#b77a5b",D:"#83807b",E:"#b46c51",F:"#a7a5a0"}[number]
    parts=[(-w/2,w/2,-d/2,d/2)]
    if number==A:
        parts=[(a*w/W,b*w/W,c*d/T0,e*d/T0) for a,b,c,e in [
            (-32,19.28,3.06,15.57),(-32,-2.63,-4.31,3.06),
            (-32,-14.41,-11.63,-4.31),(-2.63,33.2,-16.68,3.06)]]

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

    def shed(L,T,H):
        # Split the ends into actual portals. Views through the open leaves
        # terminate on a short internal partition, not a painted black panel.
        box(0,0,0,L,.09,T,STONE,"floor")
        for t in (-1,1):
            box(0,0,t*(T/2-.117),L,H,.234,wall)
            f=facing(t*L/2,0,t,True)
            f(0,H-.59,-.106,T,.59,.22,wall,"lintel")
            f(0,0,-.116,T*.168,H-.59,.241,wall,"pier")
            f(0,0,-2.7,T,H-.5,.17,"#45433d","partition")
            for side in (-1,1):
                f(side*.455*T,0,-.1,T*.09,H-.59,.213,wall,"pier")
                u=side*.245*T
                sliding=(.064 if stage>=4 else .099)*T if t>0 else 0
                if stage>=5:
                    if t>0:sliding=T*(.018+.011*changes)
                    f(u,H-.652,.174,T*.361,.123,.114,"#985137","lintel")
                    for sy in (-1,1):
                        f(u+sy*T*.164,.08,.134,.104,H-.636,.148,"#934d38","post")
                if stage>=4:
                    qty=round(.328*T/.195)
                    for i in range(qty):
                        f(u-side*sliding+.325*T*((i+.5)/qty-.5),.09,.154,.034,H-.692,.076,CREAM,"rib")
                    if t<0:
                        for k in range(round((H-.8)/.193)):
                            f(u,.27+k*.193,.226,.324*T,.079,.102,trim,"louver")
                f(u-side*sliding,.059,.067,.328*T,H-.615,.142,STONE,"gate")
                f(u,H-.572,.106,.424*T,.1,.24,trim,"track")
        f=facing(0,-T/2,-1)
        pane(f,0,H-1.11,2.1,.69)

    def balcony(f,u,y,L,deep,base,guard,key):
        pane(f,u,y+.21,L*.69,2.24)
        f(u,y,deep*.5-.005,L,.184,deep+.044,base,"slab")
        if stage>=5 and number==D:
            f(u,y+.174,deep-.035,L,.621,.089,wall,"solid guard")
            for q in range(2):f(u,y+.795+q*.134,deep-.035,L,.046,.054,DARK,"rail")
            for q in (-1,1):f(u+q*(L*.5-.062),y+.745,deep-.035,.053,.346,.065,DARK,"rail")
        else:f(u,y+.174,deep-.035,L,.883,.089,guard,"solid guard")
        f(u,y+1.056,deep-.035,L,.068,.086,DARK,"rail")
        for t in (-1,1):
            f(u+t*(L/2-.048),y+.174,deep*.5,.087,.883,deep-.044,guard,"side guard")
            f(u+t*(L/2-.048),y+1.056,deep*.5,.08,.068,deep,DARK,"return rail")

    def access(f,u,L,levels):
        span=min(L-.12,2.38)
        opening=min(1.59,span*.772)
        dark="#4f504d"
        f(u,0,.053,span,2.62,.147,dark,"jamb")
        pane(f,u,.116,opening,2.27,.124)
        f(u,1.9,.314,opening,.07,.07,CREAM,"transom")
        for t in (-1,1):
            f(u+t*.126,.873,.313,.048,.566,.091,WHITE,"handle")
        f(u,.016,.563,span,.097,1.21,STONE,"threshold")
        if number!=E:f(u,2.55,.563,span+.083,.121,1.24,trim,"canopy")
        if number==A:return
        top=levels*p+.82
        if number==B:
            for k in range(1,levels):
                balcony(f,u,k*p+.82,span,.673,wall,DARK,k)
            return
        f(u,2.679,.081,span,top-2.91,.197,trim,"shaft")
        for k in range(1,levels):
            y=2.75+(k-1)*p
            H=(top-.4-y) if k==levels-1 else p-.064
            pane(f,u,y,span-.211,H,.174)
            for i in range(1,max(2,round(H/.63))):
                f(u,y+i*H/max(2,round(H/.63)),.372,span-.141,.049,.067,trim,"transom")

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

    def elevation(f,R,end,s,levels,j):
        if end and number==E:return
        if stage>=5 and end and number in (B,C,D):
            # The source end cameras show the gallery opposite the bare wall.
            base=f
            def f(u,*args):base(-u,*args)
            if number==C:
                f(0,3*p+.764,.292,R,.223,.638,trim,"belt")
                for i in range(max(1,round(R/1.26))):
                    u=R*((i+.5)/max(1,round(R/1.26))-.5)
                    f(u,3*p+.506,.258,.139,.293,.534,trim,"bracket")
        f(0,0,.031,R,.843,.089,"#81786c","plinth")
        groups=max(1,round(R/{A:17,B:21.5,C:22.8,D:20.7,E:16.6}[number])) if not end else 1
        span=R/groups
        qty=max(3,round(span/3.03))
        qty+=1-qty%2
        if number==D and end:
            width=min(R*.466,7.36)
            f(-R*.201,0,.015,R*.592,levels*p+.82,.044,"#e4d7bf","blank")
            if stage>=4:
                for t in (-1,1):
                    f(R*.25+t*(width/2+.065),.83,.496,.173,p*levels,1.04,wall,"return")
            for k in range(levels):
                balcony(f,R*.25,.82+k*p,width,1.036,wall,trim,k)
            return
        if number==B and end:
            for k in range(levels):
                if stage>=5:
                    f(-1.23,k*p+1.032,.204,2.025,.483,.44,trim,"apron")
                    f(-1.23,k*p+1.681,.402,2.025,.057,.063,DARK,"rail")
                    for q in range(9):f(-1.23+.229*(q-4),k*p+1.472,.401,.036,.221,.042,DARK,"picket")
                pane(f,-1.23,1.61+p*k,1.87)
                pane(f,1.57,1.9+p*k,.66,.64)
            return
        if number==C and end:
            for k in range(levels):
                pane(f,-R*.156,1.74+p*k,1.05)
                if k:balcony(f,R*.21,.82+k*p,3.55,1.265,wall,trim,k)
            return
        L=span/qty
        for g in range(groups):
            for i in range(qty):
                u=(g+.5-groups/2)*span+(i+.5-qty/2)*L
                a=abs(i-qty//2)
                if stage>=4:
                    if not end and a==0 and s==(1 if number==C else -1):
                        if number!=A:
                            access(f,u,L,levels)
                            continue
                        elif R>9:access(f,u,L,levels)
                    if number in (B,D,E) and i%2==1:
                        size=min(1.59,L*.61)
                        f(u,.175,.094,size,.508,.106,DARK,"vent")
                        for b in range(7):
                            f(u+(b-3)*size*.138,.176,.158,.031,.512,.041,STONE,"grille")
                    if number==B and i in (0,1):
                        f(u,.828,.033,L,levels*p,.083,("#a4a19b" if g%2 else "#e1ddcf"),"panel")
                for k in range(levels):
                    y=.82+k*p
                    if stage>=4 and number==A and k==0 and not end and s<0 and a==0 and R>9:continue
                    if number==A and k<=1:
                        pane(f,u,y-.43,L-.238,2.41)
                        if stage>=4:
                            f(u,y+2.113,.086,L,.379,.25,trim,"fascia")
                            f(u,y+1.463,.193,L-.153,.077,.081,DARK,"transom")
                    elif ((number==A and not end and a in (0,2) and R>10)
                          or (number==B and a==1 and k)
                          or (number==C and a in (1,3) and k)
                          or (number==D and not a and k and g==0)):
                        balcony(f,u,y,L-.12,1.39 if number==C else 1.046,
                                wall,"#b5b39f" if number in (A,B) else trim,k)
                    elif stage>=4 and number==D and not a and k==0 and s>0:
                        pane(f,u,y+.87,min(1.87,L*.56))
                    else:
                        size=min(L*.652,1.794)
                        pane(f,u,y+.81,size)
                        if stage>=5:
                            alterations(f,u,y-.02,size,g*13+k*11+i*7+s)
                            if number==E and i%2==0:
                                f(u,y+2.393,.156,size+.21,.126,.371,trim,"roller")
                if stage>=5 and number in (D,E) and i==0:
                    f(u-L*.433,0,.041,.096,levels*p+.82,.125,DARK,"pipe")

    def equipment(j,x,z,L,T,H,rise):
        if number==F:
            ribs=max(3,round(L/.68))
            for i in range(ribs):
                u=x+L*((i+.5)/ribs-.5)
                for t in (-1,1):
                    plane(u,.042,z,z+t*(T/2+.24),H+.039,rise,sheet)
            return
        qty=max(1,round(L/{A:6.9,B:4.7,C:5.7,D:6.1,E:4.6}[number]))
        for i in range(qty):
            u=x+L*((i+.5)/qty-.5)
            v=z+(-1)**(j+i)*min(2.1,T*.173)
            box(u,H-.07,v,.524,rise+.512,.61,trim,"vent")
            box(u,H+rise+.405,v,.63,.156,.746,DARK,"cap")
        if number==A and j in (1,2):
            box(x,H-2.292,z,L+.049,2.315,T+.056,trim,"attic")
        if number in (A,B):
            box(x,H+rise+.125,z,L,.094,.184,sheet,"ridge")
        if number==C:
            count=max(1,round(L/22.8))
            for i in range(count):
                u=x+L*((i+.5)/count-.5)
                box(u,H-.095,z+T*.214,3.54,rise+.315,T*.482,wall,"shaft")
                box(u,H+rise+.189,z+T*.214,3.93,.229,T*.493,sheet,"roof")

    def wing(j,a,b,c,e):
        x,z,L,T=(a+b)/2,(c+e)/2,b-a,e-c
        levels=n-int(number==A and j in (1,2))
        H=levels*p+.82
        if number==F:H+=.63
        if number==F and stage>=3:shed(L,T,H)
        else:box(x,0,z,L,H,T,wall)
        rise=min(2.56,T*{A:.084,B:.044,C:.131,D:.096,E:.172,F:.078}[number])
        if number in (C,D,E):hip(x,z,L,T,H,rise,sheet)
        else:
            for t in (-1,1):plane(x,L,z,z+t*(T/2+.24),H,rise,sheet)
        if stage>=5:equipment(j,x,z,L,T,H,rise)
        for f,R,end,s,mid in facades(j):
            if R<2:continue
            if stage>=3:
                if number!=F:elevation(f,R,end,s,levels,j)
                continue
            if number==F:
                if end:
                    for side in (-1,1):
                        f(side*.24*R,0,.052,R*.31,H-.57,.163,STONE,"gate")
                elif s<0:
                    pane(f,0,H-1.11,2.1,.69)
                continue
            qty=max(1,round(R/3.2))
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
