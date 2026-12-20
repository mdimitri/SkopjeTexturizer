"""Star Aerodrom, first five residential sites. Inventory centres in metres."""
import math

STREET="Star Aerodrom"
A,B,C,D,E=958603649,1292629354,1239177963,958625695,958625694
LABELS={A:"Rudi Cajavec 1",B:"Residential bend 1292629354",
        C:"Franjo Kluz 3",D:"Franjo Kluz 7",E:"Franjo Kluz 16"}
PLANS={A:("osm_958603649",92.81,56.73,10,-25),
       B:("osm_1292629354",80.3,33.16,11,81.75),
       C:("osm_1239177963",34.22,19.77,11,32.6),
       D:("osm_958625695",74.21,30.79,10,81.56),
       E:("osm_958625694",59.5,20.45,10,-59.4)}
VIEWS={A:[7,12,1],B:[7,13,6],C:[11,12,6],D:[2,0,1],E:[17,3,11]}
LIMITS={A:((62,135),(41,75),(4,22)), B:((53,128),(24,49),(4,22)),
        C:((21,68),(15,34),(4,22)), D:((47,125),(23,44),(4,22)),
        E:((25,124),(15,35),(4,22))}
WHITE="#e9e9df"
MINT="#b1c2a8"
CREAM="#dfdfd1"
STONE="#a9a9a0"
PINE="#647268"
DARK="#4b514a"
GLASS="#637781"



def closeups(num,w,d,n):
    x,z,yaw,roof={A:(-12,-36,195,5),B:(10,27,0,-12),
                  C:(0,-23,180,4),D:(-7,27,0,20),E:(-9,-25,180,6)}[num]
    h=n*2.96
    side=1 if not yaw else -1
    return [[x,2.4,z,yaw,1,39],[x+5*side,h*.53,z+side*2,yaw-13,1,44],
            [roof+7,h+21,19,-21,-48,59],[roof-8,h+16,-23,154,-35,55]]

def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,T0,N,_=PLANS[number]
    w=W if width is None else width
    d=T0 if depth is None else depth
    n=N if levels is None else levels
    if not (all(lo<=value<=hi for (lo,hi),value in zip(LIMITS[number],(w,d,n))) and
            int(n)==n and 0<=changes<=4 and stage in (1,2,3,4,5)):
        raise ValueError("outside family 101 bounds")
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
        if stage>=5:f(u,y-.065,v+.026,L+.12,H+.126,.169,WHITE,"frame")
        else:f(u,y-.065,v+.052,L+.12,H+.126,.117,WHITE,"frame")
        f(u,y,v+.136,L,H,.063,GLASS,"pane","clear")
        f(u,y,v+.18,.052,H,.057,WHITE,"mullion")

    def block(x,z,L,T,j,total):
        box(x,0,z,L,h,T,"#bca487" if number==E else CREAM)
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
    # Transform measured vertices and ridge controls together. Preserve actual
    # convex and reentrant corners under independent X and Z adjustments.
    outlines={
        A:[(-41.88,-1.5),(-20.35,-14.78),(1.66,-20.95),(37.54,-16.48),
           (50.93,2.16),(32.81,11.81),(25.3,1.44),(2.39,-1.03),(-6,4.1367),(-14.19,9.18),
           (-3.62,26.36),(-18.9,35.78)],
        B:[(-41.38,-5.41),(-27.89,-21),(-13.27,-8.36),(38.92,-8.36),(38.92,12.16),(-21.06,12.15)],
        C:[(-17.11,-9.89),(17.11,-9.89),(17.11,9.89),(-17.11,9.89)],
        D:[(-35.06,-9.34),(17.42,-9.36),(26.41,-18.85),(39.15,-6.78),
           (21.41,11.94),(-35.05,11.94)],
        E:[(-29.41,-10.15),(29.63,-10.49),(28.84,10.59),(-29.86,10.09)]}
    def world(pt,y):
        return pt[0]*w/W,y,pt[1]*d/T0

    def tri(a,b,c,color):
        for pt in (a,b,c):mesh['xyz'].extend(pt)
        mesh['colors'].append(color)

    def wall_frame(a,b):
        x,z=a[0],a[2]
        du,dv=b[0]-x,b[2]-z
        L=math.hypot(du,dv)
        cs,sn=du/L,dv/L
        def f(u,y,v,width,H,T,col=WHITE,tag="wall",finish=None):
            box(x+u*cs+v*sn,y,z+u*sn-v*cs,width,H,T,col,tag,finish)
            rows[-1][10]=-math.atan2(sn,cs)
        return L,f
    # Repeated control points create triangular hips. Equal runs on either
    # side share exactly the same ridge, including the oblique arm joints.
    ridge={
        A:[(-27.9,3.8),(-16,-5),(2,-11),(31,-7),(36,-.8),(36,-.8),
           (31,-7),(2,-11),(-16,-5),(-27.9,3.8),(-16,23),(-16,23)],
        B:[(-27.5,-7),(-27.5,-7),(-17,1.9),(29,1.9),(29,1.9),(-17,1.9)],
        C:[(-7.3,0),(7.3,0),(7.3,0),(-7.3,0)],
        D:[(-35.055,1.3),(19.4,1.3),(32.78,-12.815),(32.78,-12.815),
           (19.4,1.3),(-35.055,1.3)],
        E:[(-19.4,0),(19.3,.05),(19.3,.05),(-19.4,0)]}[number]
    def shell():
        profile=outlines[number]
        for j,r in enumerate(profile):
            t=(j+1)%len(profile)
            a,b=world(r,0),world(profile[t],0)
            p0,p1=world(r,h),world(profile[t],h)
            color=material(j)
            tri(a,p0,p1,color)
            tri(p1,b,a,color)
            roof(j,t,p0,p1,h)
            roof(j,t,a,b,0)
            facade(j,*wall_frame(a,b),color)

    def material(j):
        if number==A:
            if j in (4,10):return "#444551"
            if 5<=j<=9:return "#ada085"
        if number==E:return "#b29877"
        if number in (B,C):return "#e2e2df"
        return CREAM

    def crown(a,b,r1,r2,j,color):
        # Only one copy of each ridge and vent run, even across a bend.
        L,f=wall_frame(a,b)
        tint="#565963" if number==A else STONE
        party=(number==B and j==0)
        if number==C and j==2:L*=13.6/34.22
        if not party:
            lip=.89 if number in (A,D) else .75
            f(L/2,h-.05,lip*.43,L,.147,lip,tint,"gutter")
        if r1==r2 or (r2,r1) in seen:return
        seen.add((r1,r2))
        L,f=wall_frame(r1,r2)
        f(L*.5,h+1.374,0,L,.19,.27,tint,"ridge")
        gap={A:5.7,B:4.9,C:4.4,D:6.4,E:4.35}[number]
        count=max(1,round(L/gap))
        for i in range(count):
            u=(i+.5)*L/count
            for sign in (-1,1):
                if sign<0 and (i+j)%3==0:continue
                v=sign*(1.15+.54*((i+j)%3))
                f(u,h,v,.61,1.98,.67,STONE,"vent")
                f(u,h+1.84,v,.65,.16,.71,DARK,"vent slot")
                f(u,h+1.99,v,.77,.13,.81,tint,"vent cap")

    seen=set()

    def roof(j,t,a,b,y):
        gable=number==D and j in (2,5)
        if gable and not y:return
        rise=1.48 if y else 0
        color=material(j) if gable else "#484958" if number==A else "#c1c0b9"
        r1,r2=world(ridge[j],y+rise),world(ridge[t],y+rise)
        if y and stage>=5:crown(a,b,r1,r2,j,color)
        tri(a,r2,b,color) if y else tri(a,b,r2,color)
        if r1!=r2:
            tri(a,r1,r2,color) if y else tri(a,r2,r1,color)

    def balcony(f,u,y,L,deep,base,guard,key):
        pane(f,u,y+.21,L*.69,2.24)
        f(u,y,deep*.5-.005,L,.184,deep+.044,base,"slab")
        if stage>=5:
            if number==D:
                f(u,y+.174,deep-.035,L,.595,.089,guard,"solid guard")
                for t in range(3):f(u,y+.757+t*.105,deep-.035,L,.041,.053,WHITE,"rail")
                for t in (-1,1):f(u+t*(L/2-.053),y+.731,deep-.035,.052,.341,.053,WHITE,"rail")
            elif number==E:
                for t in range(7):
                    f(u,y+.181+t*.129,deep-.035,L,.081,.084,guard,"slat")
                for t in (-1,1):
                    f(u+t*(L/2-.069),y+.154,deep-.035,.078,.948,.085,DARK,"rail")
            else:
                f(u,y+.174,deep-.035,L,.883,.089,guard,"rail glass","clear")
            if changes and key%19<changes and number in (D,B,C):
                f(u,y+2.59,deep*.51,L,.104,deep+.094,CREAM,"awning")
                f(u,y+2.445,deep-.01,L,.176,.085,STONE,"valance")
                for t in (-1,1):f(u+t*L*.43,y+2.497,deep*.49,.068,.11,deep,DARK,"bracket")
        else:f(u,y+.174,deep-.035,L,.883,.089,guard,"solid guard")
        f(u,y+1.056,deep-.035,L,.068,.086,DARK,"rail")
        for t in (-1,1):
            f(u+t*(L/2-.048),y+.174,deep*.5,.087,.883,deep-.044,guard,"side guard")
            f(u+t*(L/2-.048),y+1.056,deep*.5,.08,.068,deep,DARK,"return rail")

    def shops(f,u,S,door,base):
        tone={A:"#4e4943",B:"#814e3e",C:"#303234",D:"#737873",E:"#695443"}[number]
        f(u,3.14,.216,S,.586,.263,tone,"fascia")
        if door:
            size=min(S-.36,2.13)
            f(u,.03,.184,S-.01,3.619,.162,base,"entrance")
            pane(f,u,.18,size,2.722,.269)
            f(u,2.54,.456,size,.082,.083,DARK,"transom")
            for t in (-1,1):
                f(u+t*.115,.94,.46,.046,.701,.11,WHITE,"handle")
                f(u+t*(S/2-.121),0,.511,.224,3.59,.881,tone,"portal")
            f(u,3.42,.605,S,.28,1.14,tone,"canopy")
            f(u,0,.68,S,.145,1.31,STONE,"threshold")
        else:
            pane(f,u,.232,S-.166,2.85,.137)
            f(u-S/2+.058,.064,.287,.127,3.102,.184,DARK,"shopframe")
            f(u,2.511,.323,S-.132,.072,.089,DARK,"transom")

    def fixtures(f,u,y,size,v,key):
        if not changes:return
        if key%11<changes*(2 if number==D else 1):
            drop=.25+.23*(key%6)
            f(u,y+2.35-drop,v+.235,size+.036,drop,.074,WHITE,"blind")
            f(u,y+2.33-drop,v+.247,size+.069,.041,.092,STONE,"hem")
        if key%17<changes*(3 if number in (A,D) else 2):
            f(u,y+.19,v+.169,.763,.466,.397,WHITE,"condenser")
            for t in (-1,1):
                f(u+t*.257,y+.124,v+.16,.061,.095,.414,DARK,"bracket")
            for i in range(4):f(u,y+.245+.088*i,v+.37,.51,.035,.041,STONE,"grille")

    def housing(j,L,f,color):
        if number==B and j==0:return
        if number==C and j==2:L*=13.6/34.22
        charcoal="#3b3e45"
        sand="#af926e"
        green="#6b9b70"
        base={A:"#4c4a4b",B:"#514948",C:"#363739",D:"#777672",E:"#9e8160"}[number]
        dark_end=number==A and j in (4,10)
        unit={A:3.26,B:2.97,C:2.92,D:3.06,E:3.2}[number]
        count=max(2,round(L/unit))
        width=L/count
        f(L/2,0,.052,L,3.8,.14,base,"podium")
        for i in range(count):
            u=(i+.5)*width
            v=0
            near=min(i,count-i-1)
            if number==A:
                deck=not dark_end and (i%5 in (1,3) if j in (5,6,7,8,9) else i%6 in (0,4))
                strip=charcoal if i%5==1 and not dark_end else color
            elif number in (B,C):
                deck=(near%4==1 or (number==C and ((j==0 and i==0) or (j==3 and i==count-1))))
                strip="#c5c6c6" if near<2 else WHITE
            elif number==D:
                deck=i%5 in (1,4) and (count>=7 or i==1)
                strip=CREAM
            else:
                deck=near%4==0 if j%2==0 else near==0
                strip=sand if i%5==2 else CREAM
            if (i==0 and j in (5,6,7,8,9) or i==count-1 and j in (4,5,6,7,8)) and number==A:deck=False
            if number in (B,D) and near==0:deck=False
            if stage>=5 and number==D and j==4 and i%6 in (1,2):
                f(u,3.35,.96,width,.145,2.01,"#665d56","awning")
                f(u,3.15,1.92,width,.232,.13,"#574f48","valance")
            if stage==3:pane(f,u,.27,width-.22,2.88,.153)
            else:
                door=(i==count//2 or (count>12 and near==3)) and not dark_end
                if number==D and j in (0,1,5):
                    if door:shops(f,u,width,True,base)
                    else:pane(f,u,1.21,width*.63,1.37,.153)
                else:shops(f,u,width,door,base)
                if number in (B,C) and near<2 and not deck:strip="#b9bbbc"
                if number==A and dark_end:deck=False
                if stage>=5 and number==A and j<=3 and deck and i%6==4:
                    strip=CREAM
                if number==D and near==0:deck=False
                if number==A and not dark_end and j<=3 and deck:
                    strip="#66473c"
                if number==E:
                    f(u,3.8,.24,width,p,.52,sand,"podium")
                    f(u,3.8+p,.37,width,.17,.81,base,"belt")
            v=.16 if deck or dark_end else (.45 if near%3==1 else .27)
            if stage>=4 and not deck and not dark_end:
                v={A:.7,B:.56,C:.69,D:.8,E:.56}[number] if i%4!=3 else .38
            f(u,3.78,v/2-.012,width-.012,h-3.78,v+.04,strip,"bay")
            for k in range(1,n):
                y=.82+k*p
                key=i*7+j*31+k*11+k*i
                if stage>=4 and number==E and k==1:
                    pane(f,u,y+.76,min(width*.55,1.7),1.59,max(v,.523))
                    continue
                if stage>=4 and number==D and (i+2*j)%9 in (5,6) and 1<=k<=round(.44*n):
                    f(u,y,v+.025,width,p,.049,green,"panel")
                if number==D and (1<=(i+2*j)%9<=4 and round(.5*n)<=k<=round(.78*n)):
                    f(u,y,v+.025,width,p,.049,green,"panel")
                if deck:
                    guard={A:"#495362",B:"#64707c",C:"#555d68",D:"#797873",E:"#6a594b"}[number]
                    def onbay(a,b,c,*args):f(a,b,c+v,*args)
                    if stage>=4 and number==A and j<=3:
                        guard="#414959"
                    if stage>=4 and number in (B,C) and near==1:
                        f(u-width*.47,y,.476,.152,p,.75,charcoal,"fin")
                    balcony(onbay,u,y,width-.11,1.33 if number in (C,D) else 1.17,
                            sand if number==E else "#9a644e" if stage>=4 and number==A and j<=3 and (stage==4 or i%6!=4) else WHITE,guard,key)
                else:
                    if stage>=4:
                        if dark_end:
                            f(u,y+.19,v+.04,.97,2.73,.086,WHITE,"surround")
                            pane(f,u,y+(.33 if (i+k)%2 else 1.49),.8,1.21,v+.079)
                            continue
                        if number==A and j<=3 or number==E and j%2==0:
                            f(u,y+.677,v+.037,width-.067,1.78,.082,charcoal,"surround")
                        elif number in (B,C) and near<2:
                            f(u,y+.023,v+.037,width,.042,.085,STONE,"joint")
                    size=min(width*(.31 if dark_end else .57),1.85)
                    pane(f,u,y+.82,size,1.52,v+.04)
                    if stage>=5:fixtures(f,u,y,size,v,key)

    def facade(j,L,f,color):
        if stage>=3:return housing(j,L,f,color)
        count=max(1,round(L/3.07))
        size=L/count
        for i in range(count):
            u=(i+.5)*size
            for k in range(n):
                pane(f,u,1.34+k*p,min(size*.64,1.9))

    if stage==1:
        count=max(1,round(w/20))
        for j in range(count):
            block((j+.5-count/2)*w/count,0,w/count,d,j,count)
    else:shell()
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
    return rows
