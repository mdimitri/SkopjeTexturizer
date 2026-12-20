"""Star Aerodrom, mixed-height sites. Inventory centres in metres."""
import math

STREET="Star Aerodrom"
A,B,C,D,E,F=284663593,38001270,236535217,284663589,284663570,284497926
LABELS={A:"Anastas Mitrev 5",B:"Kuzman Josifovski Pitu 15 commercial",C:"Venijamin Macukovski 2",
        D:"Apartments 284663589",E:"Venijamin Macukovski 21",F:"Kuzman Josifovski Pitu 15 apartments"}
PLANS={A:("osm_284663593",65.55,16.64,7,-57.5),
       B:("osm_38001270",45.36,22.1,8,37.94),
       C:("osm_236535217",54.33,17.76,6,-58.15),
       D:("osm_284663589",65.54,14.75,2,-57.44),
       E:("osm_284663570",46.3,17.5,6,-58.22),
       F:("osm_284497926",42.61,33.36,9,41.05)}
LIMITS={A:((21,118),(12,32),(4,18)),B:((24,80),(16,37),(5,16)),
        C:((22,114),(14,37),(4,18)),D:((19,118),(10,28),(1,4)),
        E:((19,110),(12,34),(5,18)),F:((31,72),(25,49),(5,18))}
VIEWS={A:[3,9,1],B:[7,10,4],C:[2,0,14],D:[6,7,9],E:[10,5,11],F:[4,6,0]}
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
        raise ValueError("outside family 113 bounds")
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


    wall={A:"#e2e3e3",B:"#be8460",C:"#e0ca9e",D:"#b39870",E:"#e6ddc9",F:"#c9b292"}[number]
    trim={A:"#505160",B:"#715455",C:"#955541",D:"#776248",E:"#8b7b63",F:"#574e46"}[number]
    sheet={A:"#c8c7c4",B:"#985746",C:"#974d42",D:"#ad6c54",E:"#9e7569",F:"#827a6e"}[number]
    raw={
        F:[(-21.21,7.58,-16.3,6.14),(7.58,19.22,-4.77,-.19),
           (7.58,21.4,-.19,6.14),(-3.52,21.4,6.14,17.06)]}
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

    def deck(f,u,y,L,offset,key):
        guard={A:"#768698",C:"#e8dece",E:"#ccc4a8",F:"#dfdfd8"}[number]
        dep={A:1.28,C:1.18,E:1.31,F:1.05}[number]
        pane(f,u,y+.21,L*.71,2.24,offset)
        f(u,y,offset+dep*.5-.005,L,.184,dep+.044,STONE,"slab")
        if stage>=5 and number==A:
            f(u,y+.174,offset+dep-.035,L,.883,.089,("#6f93a0","#556582","#8f9da3")[key%3],"guard glass","clear")
            for t in (-1,1):f(u+t*L*.235,y+.175,offset+dep-.035,.039,.885,.11,WHITE,"post")
        elif stage>=5:
            f(u,y+.174,offset+dep-.035,L,.558,.089,guard,"solid guard")
            for q in range(3):f(u,y+.782+q*.102,offset+dep-.035,L,.043,.063,WHITE,"rail")
            for q in (-1,1):f(u+q*(L/2-.051),y+.651,offset+dep-.035,.051,.451,.067,WHITE,"rail")
            if number==F and changes and key%8<changes:
                pane(f,u,y+1.161,L-.195,1.598,offset+dep-.105)
                f(u,y+2.743,offset+dep-.076,L,.22,.209,CREAM,"header")
        else:f(u,y+.174,offset+dep-.035,L,.883,.089,guard,"solid guard")
        f(u,y+1.056,offset+dep-.035,L,.068,.086,DARK,"rail")
        for t in (-1,1):
            f(u+t*(L/2-.048),y+.174,offset+dep*.5,.087,.883,dep-.044,guard,"side guard")
            f(u+t*(L/2-.048),y+1.056,offset+dep*.5,.08,.068,dep,DARK,"return rail")

    def office(f,R,end,s,H):
        count=round(R/(2.52 if end else 1.77))
        L=R/count
        def glass(u,y,size,height,off=0):
            f(u,y,.055+off,size,height,.15,"#465e83","pane","clear")
            f(u-size*.5,y,.13+off,.081,height,.085,"#634d46","mullion")
        for i in range(count):
            u=(i+.5-count/2)*L
            a=min(i,count-i-1)
            if not end and a==0:continue
            if end and i in (1,2) or not end and a in (1,2):
                glass(u,.15,L,H-1.42)
                for k in range(n*2-1):f(u,.24+k*p/2,.132,L,.068,.075,DARK,"transom")
                continue
            bow=0
            if stage>=4 and not end:
                bow=max(0,1.3*(1-(u/(R*.38))**2))
                f(u,4.52,bow*.5-.013,L,H-4.52,bow+.04,wall,"curved screen")
                if i==count//2:
                    entrance(f,u,L)
                    glass(u,3.54,L,.995)
                else:glass(u,.03,L,4.52)
            else:glass(u,.03,L,4.52)
            f(u,2.43,.123,L,.085,.075,DARK,"transom")
            for k in range(1,n):
                y=5.1+(k-1)*p
                glass(u,y,L*.48 if end else L,1.3,bow)

    def apartments(f,R,end,s,H,j):
        count=max(1,round(R/(3.54 if number==D else 3.02)))
        if not end and number in (A,C):
            count=max(1,round(R/(32.77 if number==A else 18.1)))*(10 if number==A else 6)
        L=R/count
        if number==A:
            f(0,0,.03,R,3.8,.087,STONE,"plinth")
        for i in range(count):
            u=(i+.5-count/2)*L
            a=min(i,count-i-1)
            off=0
            if number==A and (end and a or not end and s<0 and a%10 in (1,2,3)):
                f(u,3.78,.05,L,H-3.78,.11,trim,"end cladding")
                off=.1
            if number==C and not end and s<0 and i%6==3:
                f(u,0,.93,L*1.29,H+1.43,1.88,CREAM,"stair tower")
                f(u,H+1.38,.93,L*1.4,.163,2.27,trim,"cap")
                if stage>=4:
                    def tower(x,y,z,*args):f(x,y,z+1.86,*args)
                    entrance(tower,u,L)
                    f(u,3.53,1.95,L*1.52,.23,1.56,trim,"canopy")
                    for r in range(2*(n-1)):
                        f(u,3.84+p*r*.5,2.035,L,.054,.072,WHITE,"transom")
                if stage>=5:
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
            if number==E and a<2:
                f(u,H-2*p,.633,L,2*p,1.293,wall,"upper bay")
                f(u,H-2*p,.633,L,.135,1.43,WHITE,"soffit")
            if stage>=4 and number==A and not end and s>0:
                if i%10==4:
                    f(u,3.72,.954,L*.29,H-3.72,1.954,trim,"screen")
                    for r in range(round((H-3.72)/.176)):
                        f(u,3.73+.176*r,1.928,L*.304,.041,.093,STONE,"louvre")
                if i%10 in (0,9):f(u-L*.451,3.74,.653,.23,H-3.74,1.34,WHITE,"fin")
            for k in range(n):
                y=.82+p*k
                if stage>=4 and not k and not end:
                    if (number==A and s>0 and i%10==4 or
                        number in (D,E) and i%6==3 or
                        number==F and i==count//2 and R>8):
                        entrance(f,u,L)
                        continue
                    if number==F and R>8:
                        f(u,0,.036,L,3.68,.092,DARK,"arcade")
                        pane(f,u,.22,L-.19,2.92,.082)
                        f(u-L*.443,0,.482,.273,3.75,.998,CREAM,"pier")
                        f(u,3.51,.49,L,.285,1.162,STONE,"header")
                        continue
                v=off
                if number==A and not k:v=.074
                if number==E and a<2 and k>=n-2:v=1.27
                if number==F and k==n-1:v=.41
                outside=not end or number==F
                terrace=(outside and k>0 and
                         (number==A and a%10 in (0,4,5,8,9) or
                          number==C and i%6 in (1,5) or
                          number==E and a%4==2 or
                          number==F and R>9 and a%4==1 and k not in (1,n-1)))
                if stage>=4 and number==A and not end and s>0 and i%10==4:continue
                if terrace:deck(f,u,y,L-.06,v,i*7+k)
                else:
                    pane(f,u,y+.764,min(1.71,L*.63),1.565,v)
                    if stage>=5 and not v:
                        alterations(f,u,y,min(1.71,L*.63),i*13+k*7+s+j)
                        if number==F:
                            f(u-L*.465,y,.113,.153,2.96,.233,trim,"pier")
                            f(u,y,.085,L,.221,.209,CREAM,"belt")

    def fixtures(x,z,L,T,H,rise,j):
        if number==B:
            # Sample grid over true hip planes. Stop short of the valleys.
            a,b=L/2+.24,T/2+.24
            sx=min(T*.34,L*.22)
            nx,ny=round(L/1.05),round(T/1.69)
            for i in range(nx):
                for k in range(ny):
                    u=L*((i+.5)/nx-.5)
                    v=T*((k+.5)/ny-.5)
                    fx,fz=(a-abs(u))/sx,(b-abs(v))/b
                    if min(fx,fz)<.14 or abs(fx-fz)<.15 or abs(v)<.95 and fx>fz:continue
                    X,Z=L*.474/nx,T*.478/ny
                    def corner(t,q):
                        xx,zz=u+t*X,v+q*Z
                        return x+xx,H+.201+rise*min((a-abs(xx))/sx,(b-abs(zz))/b),z+zz
                    top=[corner(-1,-1),corner(-1,1),corner(1,1),corner(1,-1)]
                    low=[(l,y-.059,r) for l,y,r in top]
                    quad(*top,"#34404d")
                    quad(*reversed(low),DARK)
                    for m in range(4):quad(top[m-1],low[m-1],low[m],top[m],STONE)
            return
        if number==F:
            if j in (0,3):
                qty=max(1,round(L/8))
                for i in range(qty):
                    u=x+L*((i+.5)/qty-.5)
                    box(u,H,z,2.38,.962,T*.724,trim,"stair")
                    box(u,H+.944,z,2.6,.176,T*.758,STONE,"hood")
            return
        if number==A:
            qty=max(1,round(L/32))
            for i in range(qty):
                u=x+L*((i+.5)/qty-.5)
                box(u,H-.09,z,6.53,1.98,4.05,wall,"shaft")
                box(u,H+1.85,z,6.88,.187,4.3,sheet,"cap")
        if number==D:
            box(x,0,z,L+.076,.458,T+.064,"#938059","base")
            for s in (-1,1):
                f=facing(x+s*L/2,z,s,True)
                for q in (-1,1):
                    f(q*T*.168,H-.82,.028,.34,.175,.064,DARK,"vent")
            return
        qty=max(2,round(L/6.44))
        for i in range(qty):
            u=x+L*((i+.5)/qty-.5)
            v=z+(-1)**i*T*.1
            box(u,H-.05,v,.49,rise+.532,.57,STONE,"vent")
            box(u,H+rise+.45,v,.581,.114,.684,trim,"cap")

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
        H=h+(2.2 if number==B else 0)
        box(x,0,z,L,H,T,wall)
        rise=min(2.42,T*{A:.043,B:.091,C:.126,D:.118,E:.133,F:.127}[number])
        if stage>=5:fixtures(x,z,L,T,H,rise,j)
        if number in (D,B):hip(x,z,L,T,H,rise,sheet)
        elif number==F:
            for t in (-1,1):plane(x,L,z,z+t*(T/2+.24),H,.225,sheet)
            box(x,H-2.37,z,L+.84,2.4,T+.84,trim,"penthouse")
        elif stage>=5 and number in (C,E):
            qty=max(2,round(L/(18 if number==C else 10)))
            for i in range(qty):
                for t in (-1,1):
                    if number==E:col=("#96564c","#9f7775","#8b7571","#b2aa9c","#d1c7bb")[(i+(t<0))%5]
                    elif t<0 and i<qty*.62:col="#c2b9ae"
                    else:col=sheet
                    plane(x+L*((i+.5)/qty-.5),L/qty,z,z+t*(T/2+.24),H,rise,col)
        else:
            for t in (-1,1):plane(x,L,z,z+t*(T/2+.24),H,rise,sheet)
        if stage>=4 and number==D:
            for t in (-1,1):
                box(x,H,z+t*(T*.5+.242),L+.56,.147,.162,DARK,"gutter")
            qty=max(2,round(L/8))
            for i in range(qty):
                u=x+L*((i+.5)/qty-.5)
                box(u,H-.12,z-T*.14,.55,rise+.715,.544,trim,"stack")
        if stage>=4 and number==E:
            qty=max(2,round(L/4.4))
            for i in range(qty):
                for s in (-1,1):dormer(x+L*((i+.5)/qty-.5),s,min(2.46,L/qty*.67))
        for f,R,end,s,mid in facades(j):
            if R<2:continue
            if end and number==D:
                if stage>=3:
                    for side in (-1,1):
                        f(side*.24*R,0,.065,.187,H,.145,wall,"pier")
                        f(side*.46*R,0,.062,.105,H,.136,trim,"pipe")
                continue
            if stage>=3:
                if number==B:office(f,R,end,s,H)
                else:apartments(f,R,end,s,H,j)
                continue
            qty=max(1,round(R/3.2))
            if number==A:
                if end:
                    f(0,3.8,.038,R*.704,H-3.8,.09,trim,"end cladding")
                f(0,0,.033,R,3.8,.091,STONE,"plinth")
            for i in range(qty):
                u=(i+.5-qty/2)*R/qty
                for k in range(n):pane(f,u,1.58+p*k,min(1.63,R/qty*.68),v=.081 if number==A else 0)

    if stage==1:
        count=max(1,round(w/20))
        for j in range(count):
            block((j+.5-count/2)*w/count,0,w/count,d,j,count)
    else:
        for j,part in enumerate(parts):wing(j,*part)
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
    return rows
