"""Star Aerodrom, mixed-height sites. Inventory centres in metres."""
import math

STREET="Star Aerodrom"
A,B,C,D,E,F=242205063,660789862,1174843243,354570873,284468249,1112336213
LABELS={A:"Vladimir Komarov 18A1",B:"Parking annex 660789862",C:"Kindergarten 1174843243",D:"Treta Makedonska Brigada 41",E:"Civic block 284468249",F:"Unfinished church 1112336213"}
PLANS={A:("osm_242205063",32.71,22.69,7,-50.42),
       B:("osm_660789862",10.07,10.7,1,5.02),
       C:("osm_1174843243",48.06,43.2,2,37.92),
       D:("osm_354570873",56,46.5,8,31.14),
       E:("osm_284468249",56.2,18.91,3,5.77),
       F:("osm_1112336213",29.86,24.17,3,1.52)}
LIMITS={A:((24,57),(17,42),(4,16)),B:((7,21),(8,20),(1,3)),
        C:((33,86),(31,72),(1,4)),D:((36,94),(32,78),(5,16)),
        E:((40,98),(14,37),(2,6)),F:((23,49),(19,39),(2,5))}
VIEWS={A:[0,1,3],B:[0,2,5],C:[0,1,3],D:[3,7,5],E:[6,13,9],F:[11,2,4]}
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
            int(n)==n and 0<=changes<=4 and stage in (1,2,3,4,5,7)):
        raise ValueError("outside family 155 bounds")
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



    wall={A:"#e1ddce",B:"#c6b28f",C:"#d2d49b",D:"#e4dfd3",E:"#dfcd9f",F:"#bc7858"}[number]
    trim={A:"#8e3435",B:"#816452",C:"#72504a",D:"#9b8e82",E:"#bca67d",F:"#9e9a8d"}[number]
    sheet={A:"#9b5854",B:"#9d6553",C:"#c78e7a",D:"#bdb9b6",E:"#8b5a4f",F:"#a4a39e"}[number]
    base=.82
    if number==E and stage>=2:p=3.62
    # Dimensions in native metres relative to each inventory origin
    layouts={
        A:[(-8.61,17.61,-9.72,3.69,n),(-15.1,-8.61,-3.25,3.69,n),(-15.1,-1.55,3.69,12.97,n)],
        B:[(-5.035,5.035,-5.35,5.35,n)],
        C:[(-21.58,-3,-24.53,15.71,n),(-3,11.67,3.61,15.71,n),(11.67,26.48,-11.63,18.67,n)],
        D:[(-28,-12,-26.28,5.9,n),(12,28,-26.28,5.9,n),(-28,28,5.9,20.22,n)],
        E:[(-25.11,-18.92,-6.02,8.17,n),(-18.92,11.12,-10.74,8.17,n),(11.12,31.09,-1.67,8.17,max(1,n-1))],
        F:[(-13.12,7.77,-12.16,12.01,n),(7.77,14.55,-7.16,6.31,n-1),(14.55,16.74,-3.21,2.14,n-1)]}
    parts=[(a*w/W,b*w/W,c*d/T0,e*d/T0,q) for a,b,c,e,q in layouts[number]]

    def exposed(left,right,at,end,s):
        intervals=[(left,right)]
        for a,b,c,e,_ in parts:
            if end:a,b,c,e=c,e,a,b
            if abs((c if s>0 else e)-at)>.001:continue
            intervals=[(l,r) for i,j in intervals for l,r in [(i,min(a,j)),(max(b,i),j)] if r-l>.015]
        return intervals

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
        guard=WHITE if number in (A,C,E) else wall
        f(u,y+.18,v+dep-.064,L,.866,.119,guard,"parapet")
        for t in (-1,1):
            f(u+t*(L/2-.063),y+.18,v+dep*.5,.12,.87,dep,guard,"side")
        f(u,y+1.043,v+dep-.064,L,.067,.141,trim,"rail")
        if stage>=5 and number==D:
            f(u,y+1.155,v+dep-.064,L,.062,.083,DARK,"rail")
            for t in (-1,1):f(u+t*L*.432,y+1.047,v+dep-.064,.055,.126,.059,DARK,"bar")
            if changes and int((u+2*y)*3)%11<changes:
                pane(f,u,y+1.201,L*.731,1.545,v+dep-.134)
                f(u,y+2.807,v+dep*.5,L,.109,dep+.133,WHITE,"hood")
                for t in (-1,1):f(u+t*L*.379,y+1.021,v+dep*.5,.087,1.798,dep,wall,"return")
        pane(f,u,y+.224,L*.759,2.273,v)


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


    def crown(x,z,L,T,H,rise,j):
        if number==A:
            if j==0:
                for t in (-1,1):
                    count=max(3,round(L/4.44))
                    for i in range(count):
                        if t>0 and i/count<.295:continue
                        dormer(x+L*((i+.5)/count-.5),t,min(2.902,L/count*.704),z+t*T/2,T)
            if j==2:
                for t in (-1,1):dormer(x+L*.212*t,1,2.538,z+T*.5,T)
                box(x,H+rise-.041,z,L*.408,.442,T*.184,CREAM,"ridge")
        if number==B:
            a=x-L*.396
            box(a,0,z+T*.219,L*.369,H*.778,T*.478,wall,"store")
            hip(a,z+T*.219,L*.369,T*.478,H*.762,.772,sheet)
            box(x,H-.041,z,.481,rise+.638,.524,trim,"vent")
            box(x,H+rise+.565,z,.602,.119,.608,DARK,"cap")
        if number==C:
            count=max(5,round(L/1.53))
            for i in range(count):
                u=x+L*((i+.5)/count-.5)
                for k in range(10):
                    box(u,H+.142+rise*(.9-k*.1),z+(k-4.5)*(T+.258)/10,
                        .058,rise*.116+.056,(T+.258)/10,"#dab09d","seam")
        if number==D:
            for i in range(max(1,round(max(L,T)/6.43))):
                offset=(i+.5)/max(1,round(max(L,T)/6.43))-.5
                a,b=(x,z+offset*T*.811) if j<2 else (x+offset*L*.877,z)
                box(a,H-.163,b,.583,rise+.927,.647,STONE,"stack")
                box(a,H+rise+.737,b,.685,.129,.743,trim,"cap")
        if number==E:
            for t in (-1,1):
                box(x,H-.531,z+t*T/2,L,.611,.123,wall,"parapet")
                box(x,H-.031,z+t*T/2,L,.146,.253,trim,"coping")
            if j==1:
                box(x-L*.181,H-.071,z,L*.196,rise+.295,T*.315,wall,"head")
                box(x-L*.181,H+rise+.186,z,L*.196+.412,.166,T*.315+.48,STONE,"hood")

    def arcade(f,L,H,count):
        # Pier strips and real through openings. Narrow voussoirs follow the intrados.
        step=L/count
        r=min(.624,.244*step)
        for i in range(count):
            u=(i+.5-count/2)*step
            f(u,.252,0,step,H*.295,.444,wall,"base")
            for t in (-1,1):
                f(u+t*(r+step*.5)/2,H*.295+.234,0,step*.5-r,H*.704,.444,wall,"jamb")
            for m in range(12):
                dx=((m+.5)/6-1)*r
                y=H*.623+math.sqrt(max(0,r*r-dx*dx))
                f(u+dx,y,0,r/6,H+.217-y,.442,wall,"arch")
                f(u+dx,y-.016,.213,r/6,.184,.128,"#cd906a","brick")
            for t in (-1,1):
                f(u+t*r,H*.295+.201,.196,.146,H*.329,.162,"#cf8d66","jamb")
        f(0,H+.183,0,L,.168,.502,STONE,"lintel")
        f(0,H*.295+.12,.202,L,.118,.185,"#cc8764","sill")
    def street(f,L,end,s,q,j):
        if L<1.9:return
        H=base+q*p
        if number==B:
            if not end and s<0:
                f(0,.01,.039,2.081,2.496,.148,trim,"door")
                if stage>=4:
                    for t in (-1,1):
                        f(t*.492,.075,.126,.949,2.356,.081,"#645f54","leaf")
                        f(t*.095,.899,.171,.041,.455,.093,WHITE,"handle")
                f(0,2.501,.311,2.484,.162,.756,DARK,"hood")
            if end and s<0:
                for i in range(5):f(0,1.942+i*.092,.048,1.904,.061,.125,trim,"louvre")
            return
        if number==C:
            if stage==7 and j==1:H-=.591
            if stage>=4:
                f(0,H-.117,.336,L,.197,.765,CREAM,"coping")
                count=max(1,round(L/.226))
                for i in range(count):
                    for k in range(1,q):f((i+.5-count/2)*L/count,base+k*p-.347,.516,.093,.598,.068,"#906f56","slat")
            f(0,H-.422,.266,L,.342,.622,trim,"fascia")
            for k in range(1,q):f(0,base+k*p-.347,.248,L,.598,.518,trim,"belt")
        if number==A:
            if stage>=4:
                f(0,H-.155,.473,L,.256,1.052,WHITE,"cornice")
                f(0,H-p-.091,.18,L,.148,.428,CREAM,"course")
            f(0,H-2*p,.036,L,p,.086,trim,"band")
        if stage>=5 and number==D and j<2 and not end and s<0:
            f(0,base+p-.24,.885,L,.18,1.891,STONE,"slab")
            if j==1:
                f(0,2.567,2.01,L,.177,4.217,"#a9b5b6","shelter")
                for t in (-1,1):f(t*.466*L,0,3.825,.096,2.594,.099,trim,"post")
        if number==D:
            f(0,base+p-.416,.056,L,.511,.172,trim,"belt")
        m=max(1,round(L/{A:3.26,C:3.615,D:3.116,E:3.85}.get(number,3.55)))
        if number==D and j<2 and not end and s<0:m=max(5,2*round(L/6.4)+1)
        cell=L/m
        for i in range(m):
            u=(i+.5-m/2)*cell
            mid=i==m//2
            edge=i==0 or i==m-1
            for k in range(q):
                y=base+k*p
                size=min(1.776,cell*.6)
                v=.081 if number==A and k==q-2 else 0
                if number==A:
                    if k==0 and j==2 and not end and s>0:
                        if mid:entrance(f,u,cell)
                        else:pane(f,u,.304,cell-.243,2.408)
                        continue
                    if k==q-1 and edge:
                        deck(f,u,y,cell,v,1.226)
                        continue
                    if end and s<0 and j==2 and not edge and k<q-2:continue
                if number==C:
                    if not k and end and s<0 and j==0 and i==m-2:
                        entrance(f,u,cell)
                        continue
                    if i%5==4:continue
                    size=cell*.816
                if number==D:
                    if k==0:
                        if stage>=4 and j<2 and ((not end and s<0) or (end and i<m*.327)):continue
                        if j==2 and s<0 and not end and mid:entrance(f,u,cell)
                        elif not end and s>0:pane(f,u,.13,cell*.861,2.72)
                        else:pane(f,u,1.662,size,.845)
                        continue
                    if j<2 and not end and s<0:
                        if mid:deck(f,0,y,cell*2.99,0,1.474)
                        elif abs(i-m//2)>1 and k>q-3:pane(f,u,y+.526,size)
                        continue
                    if (not end and (i%6==1 or (j==2 and s<0 and i in (m//2,m//2-1)))):
                        deck(f,u,y,cell,0,1.237)
                        continue
                    size=cell*.659
                if number==E:
                    if j==1 and not end and s<0 and mid and not k:
                        entrance(f,u,cell)
                        if stage>=4:
                            for t in (-1,1):
                                f(u+t*cell*.951,0,2.194,.437,3.54,.468,wall,"column")
                            f(u,3.461,1.213,cell*2.33,.415,2.696,trim,"portico")
                            f(u,.016,1.292,cell*2.296,.194,2.819,STONE,"landing")
                        continue
                    if stage>=5:
                        f(u,y+.364,.121,cell*.817,.122,.367,trim,"sill")
                        for t in (-1,1):f(u+t*cell*.181,y+.491,.173,.059,2.177 if not k else 1.59,.055,CREAM,"muntin")
                        if k==0:
                            for m0 in range(6):f(u,y+.504+m0*.406,.027,cell,.056,.075,trim,"course")
                    pane(f,u,y+.491,cell*.723,2.186 if k==0 else 1.597)
                    continue
                if stage>=5:
                    if number in (A,D):
                        def flush(a,b,c,*args):f(a,b,c+v,*args)
                        alterations(flush,u,y+.039,size,13*i+7*k+s)
                    if number==C:
                        for t in (-1,1):
                            f(u+t*size*.252,y+.557,.191,.067,1.463,.066,trim,"mullion")
                            f(u+t*size*.507,y+.535,.177,.116,1.501,.377,trim,"reveal")
                pane(f,u,y+.557,size,1.463,v)


    def vault(x,z,y,r,length,tall,along=True):
        # Extrude a pointed section, keeping the springing and intrados open.
        def at(a,m,thick):
            u=(r+thick)*math.cos(a)
            v=y+tall*math.sin(a)+thick*math.sin(a)+.216*tall*(1-abs(math.cos(a)))**3
            return (x+m,v,z+u) if along else (x+u,v,z+m)
        for i in range(24):
            l,rgt=i*math.pi/24,(i+1)*math.pi/24
            pts=[at(a,m,k) for k in (0,.336) for m in (-length/2,length/2) for a in (l,rgt)]
            for a,b,c,e in [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]:
                if (a,b)==(0,2) and i:continue
                if (a,b)==(1,5) and i!=23:continue
                ordered=[pts[t] for t in (a,b,c,e)]
                quad(*(ordered if along else ordered[::-1]),STONE if a>=4 else trim)

    def arches(H):
        for t in (-1,1):
            vault(.0,t*.329*d,H+.451,w*.172,d*.341,h*.349,False)
            vault(t*.277*w,0,H+.493,d*.191,w*.248,h*.362)
            for s in (-1,1):
                box(w*.179*t,H,d*.18*s,.852,h*.579,.854,STONE,"post")
            vault(.182*w*t,0,h*.986,d*.174,.785,h*.198)
        for t in (-1,1):
            box(-.235*w,0,t*d*.186,.424*w,H,.391,wall,"aisle")
            box(-.42*w,.19,t*d*.126,.911,H,.431,STONE,"pier")
            vault(-.421*w,t*d*.322,H-.015,d*.156,.618,h*.209)
        vault(-.421*w,0,H*.685,d*.107,.677,H*.268)
    def sanctuary():
        # East apses and nave remain roofless where the concrete is incomplete.
        H=h*.514
        if stage>=4:
            for a,b,c,e,_ in parts:box((a+b)*.5,0,(c+e)*.5,b-a,.263,e-c,STONE,"slab")
            arches(H)
        else:box(.05*w,0,0,w,.263,d,STONE,"slab")
        for t in (-1,1):
            if stage>=5:
                arcade(facing(-.09*w,.482*d*t,t),.697*w,H,8)
                for j in range(3):
                    box(w*.179*t,h+.36,.181*d+j*.106,.061,1.128,.062,DARK,"rebar")
                vault(.0,t*.176*d,h*.987,w*.178,.882,h*.216,False)
                box(.25*w,.071,.392*d*t,.623,H+.464,.199*d,trim,"pier")
                box(.373*w,H+.237,.25*d*t,.269*w,.36,.91,STONE,"beam")
                vault(.339*w,t*.181*d,H+.403,w*.087,d*.243,h*.177,False)
                for a in (.242,.43):box(w*a,.03,t*.192*d,.52,H+.556,.71,trim,"pier")
            else:box(-.09*w,.25,.482*d*t,.697*w,H,.029*d,wall,"brick")
            box(-.09*w,H+.241,.482*d*t,.703*w,.32,.034*d,STONE,"beam")
            for a in (-.414,-.137,.246):
                box(w*a,0,t*d*.473,.559,H+.61,.622,STONE,"pier")
            box(-.42*w,.262,t*d*.287,.039*w,H,.405*d,trim,"west")
            box(.325*w,.262,t*d*.281,.248*w,H,.049*d,wall,"apse")
        if stage>=5:
            arcade(facing(.461*w,0,1,True),.587*d,H,5)
            box(.488*w,.048,-.018*d,.128*w,H*.742,.196*d,wall,"apse")
            vault(.499*w,-.018*d,H*.729,d*.093,w*.121,h*.149)
        else:box(.461*w,.264,0,.026*w,H,.587*d,wall,"apse")
        for t in (-1,1):
            for a in (-.18,.181):
                box(w*a,.261,t*d*.181,.813,h,.819,STONE,"column")
            box(0,h,t*d*.181,w*.381,.508,.843,STONE,"beam")
        box(-.42*w,H,0,.039*w,.663,d*.914,STONE,"lintel")
        if stage<4:
            for t in (-1,1):plane(-.081*w,.724*w,0,t*d*.488,H+.589,h*.445,trim)
    def elevation(f,L,end,s,q,j):
        if stage>=3:return street(f,L,end,s,q,j)
        if number in (B,F) or L<2:return
        m=max(1,round(L/3.32))
        for i in range(m):
            for k in range(q):pane(f,(i+.5-m/2)*L/m,base+.542+k*p,min(1.663,L/m*.721))


    def teaching_roofs(j,x,z,L,T,H):
        # The long folds run north-south locally. Smaller returns turn through 90 degrees.
        if j==1:
            y=H-.591
            box(x,y-.193,z,L,.22,T,trim,"fascia")
            for s in (-1,1):plane(x,L,z-.079*T,z+s*(T/2+.189),y,.89,sheet)
            box(x,y+1.031,z-.079*T,L,.094,.149,trim,"ridge")
            return
        split=x+(-.233 if j==0 else -.329)*L
        edge=x-L/2-.217
        right=x+L/2+.229

        def fold(a,b,base_y,rise,material):
            mid=(a+b)*.5
            z0,z1=z-T*.5-.26,z+T*.5+.26
            box(mid,base_y-.17,z,b-a,.192,T+.52,trim,"fascia")
            for u,v,hu,hv in ((a,mid,base_y,base_y+rise),(mid,b,base_y+rise,base_y)):
                A,B,C,D=(u,hu,z0),(u,hu,z1),(v,hv,z1),(v,hv,z0)
                quad(A,B,C,D,material)
                for pos in (z0,z1):
                    face=[(u,hu,pos),(v,hv,pos),(v,base_y-.111,pos),(u,base_y-.111,pos)]
                    quad(*(face if pos==z0 else face[::-1]),wall)
                count=max(1,round(T/1.49))
                for i in range(count):
                    c=z0+(i+.5)*(z1-z0)/count
                    quad((u,hu+.021,c),(u,hu+.021,c+.042),(v,hv+.021,c+.042),(v,hv+.021,c),"#e0b298")
            box(mid,base_y+rise-.041,z,.128,.092,T+.566,trim,"ridge")
        fold(edge,split,H+.08,.436,"#916e63")
        fold(split,right,H+.224,min(1.412,.097*L),sheet)
        box((split+right)/2,H-.031,z,right-split,.145,T+.07,wall,"upstand")

    def court_wing(j,a,b,c,e,q):
        # Inside elevations are stepped behind the control line. The setback at the
        # gallery stays usable even at the smallest allowed wing width.
        t=1 if j==0 else -1
        L,T,H=b-a,e-c,base+p*q
        outer,inner=(a,b) if j==0 else (b,a)
        start=base+p-.24
        cuts=(0,.235,.367,.729,.832,1)
        for i,recess in enumerate((.33,2.38,1.91,.123,1.38)):
            depth=min(.205*L,recess)
            l,r=c+cuts[i]*T,c+cuts[i+1]*T
            size=r-l
            u=(r+l)/2
            face=inner-t*depth
            center=(outer+face)*.5
            box(center,start,u,L-depth,H-start,size,wall)
            if i:
                box(center,0,u,L-depth,start,size,wall,"base")
            else:
                box(center,0,u,.339*L,start,size,trim,"core")
                for side in (-1,1):
                    box(center+side*.411*(L-depth),0,l+.49,.507,start,.55,STONE,"column")
            f=facing(face,u,t,True)
            out=facing(outer,u,-t,True)
            count=max(1,round(size/3.32))
            for k in range(1 if i==0 else 0,q):
                for g in range(count):
                    pane(out,(g+.5-count/2)*size/count,base+k*p+.729,size/count*.634,1.19)
            if i in (1,3):
                f(0,0,.087,size*.763,H+.78,.193,"#424853","stair")
                for k in range(q):
                    pane(f,0,k*p+.45,min(2.53,size*.657),2.412,.179)
                f(0,H+.604,.218,size+.39,.331,.616,STONE,"head")
            elif i==2:
                bays=max(2,round(size/3.91))
                unit=size/bays
                for k in range(q):
                    y=base+k*p
                    if k==0:
                        entrance(f,0,min(2.8,size*.41))
                        continue
                    f(0,y-.139,depth*.5,size,.224,depth+.059,STONE,"gallery")
                    f(0,y+.082,depth-.069,size,.578,.133,trim,"apron")
                    for zrail in (.747,.908,1.089):
                        f(0,y+zrail,depth-.077,size,.048,.057,DARK,"rail")
                    for g in range(bays+1):
                        f((g-bays/2)*unit,y+.555,depth-.077,.063,.583,.069,DARK,"post")
                    for g in range(bays):pane(f,(g+.5-bays/2)*unit,y+.14,unit*.607,2.311)
                    for side in (-1,1):f(side*(size*.5-.064),y+.031,depth*.5,.123,1.001,depth,wall,"return")
            else:
                count=max(1,round(size/3.32))
                for k in range(1,q):
                    for g in range(count):
                        pane(f,(g+.5-count/2)*size/count,base+k*p+.689,size/count*.511,1.279)
            if i==0:
                end=facing(center,c,-1)
                length=L-depth
                dep=1.932 if j==1 else 1.552
                for k in range(1,q):
                    y=base+k*p
                    deck(end,0,y,.594*length,0,dep)
                    for s in (-1,1):
                        end(s*.386*length,y-.119,.391,length*.173,p,.823,wall,"tower")
                        if k>q-4:end(s*.386*length,y-.119,.898,length*.173,p,.331,wall,"brow")
                    if k==q-3:end(0,y-.182,dep*.531,length*.95,.263,dep*1.126,STONE,"ledge")
                if j==1:
                    end(0,2.732,1.796,length,.182,3.83,"#a6afb3","shelter")
                    for s in (-1,1):end(s*.463*length,0,3.498,.121,2.747,.153,DARK,"post")
            roof_width=L*.482-depth
            box(face-t*roof_width*.5,H-.04,u,roof_width,.401 if i in (1,4) else .627,size,STONE if i==2 else sheet,"cap")
            box(face-t*roof_width*.5,H+(.34 if i in (1,4) else .56),u,roof_width+.09,.08,size+.08,WHITE,"coping")
        # One continuous pitched outer roof behind the succession of inner caps.
        roof_x=outer+t*L*.277
        for sign in (-1,1):
            x0=roof_x+sign*L*.294
            a1,a2=sorted((roof_x,x0))
            y0,y1=(H+1.418,H+.201) if sign>0 else (H+.201,H+1.418)
            quad((a1,y0,c),(a1,y0,e),(a2,y1,e),(a2,y1,c),sheet)
            quad((x0,H,c),(x0,H+.201,c),(x0,H+.201,e),(x0,H,e),CREAM)
            for z0 in (c,e):
                pts=[(a1,y0,z0),(a2,y1,z0),(a2,H,z0),(a1,H,z0)]
                quad(*(pts if z0==c else pts[::-1]),CREAM)
        box(roof_x,H+1.356,(c+e)*.5,.165,.099,T,STONE,"ridge")
        for i in range(4):box(roof_x+.5,H-.04,c+T*(i+.54)/4,.427,1.979,.535,STONE,"stack")

    def civic_corner(a,b,c,e,q):
        # Shaded base and two occupied upper levels projecting across the corner.
        H=base+p*q
        out=min(1.47,(b-a)*.201)
        y=base+p-.113
        box((a+b)/2,0,(c+e)*.5,b-a,y,e-c,wall,"base")
        box((a+b-out)/2,y,(c+e-out)*.5,b-a+out,H-y,e-c+out,wall,"upper")
        box((a+b-out)/2,y-.262,(c+e-out)*.5,b-a+out+.257,.29,e-c+out+.238,trim,"soffit")
        for t in (a-.589*out,b-.326):
            box(t,0,c-.524*out,.399,y,.431,wall,"pier")
            box(t,y-.482,c-.524*out,.573,.371,.623,trim,"capital")
        def lights(f,L,upper):
            count=max(1,round(L/3.613))
            cell=L/count
            for k in range(1 if upper else 0,q if upper else 1):
                y0=base+p*k+.479
                H0=1.469 if upper else 2.384
                for i in range(count):
                    u=(i+.5-count/2)*cell
                    pane(f,u,y0,cell*.693,H0)
                    for t in (-1,1):f(u+t*cell*.173,y0,.183,.059,H0,.075,CREAM,"muntin")
                    f(u,y0-.133,.195,cell*.826,.136,.474,trim,"sill")
                f(0,y0+H0+.097,.075,L,.14,.196,trim,"course")
        for shift in (0,out):
            lights(facing(a-shift,(c+e-shift)/2,-1,True),e-c+shift,bool(shift))
            lights(facing((a+b-shift)/2,c-shift,-1),b-a+shift,bool(shift))
            lights(facing((a+b-shift)/2,e,1),b-a+shift,bool(shift))
        hip((a+b-out)/2,(c+e-out)/2,b-a+out,e-c+out,H,1.45,"#bab5a7")
        L=(b-a)+out
        x=(a+b-out)/2
        box(x,H-.081,c+.152*(e-c),L,2.573,.462*(e-c),wall,"tower")
        box(x,H+2.449,c+.152*(e-c),L+.214,.147,.462*(e-c)+.314,trim,"coping")
        for i in range(5):box(a-out-.044,H+.37+i*.389,c+.152*(e-c),.154,.112,.44*(e-c),trim,"rib")
    def mass(j,a,b,c,e,q):
        x,z,L,T,H=(a+b)/2,(c+e)/2,b-a,e-c,base+p*q
        if stage==7 and number==D and j<2:return court_wing(j,a,b,c,e,q)
        if stage==7 and number==E and j==0:return civic_corner(a,b,c,e,q)
        if stage>=4 and number==D and j<2:
            gap=base+p-.264
            box(x,gap,z,L,H-gap,T,wall)
            box(x,0,z+T*.151,L,gap,T*.698,wall,"base")
            box(x,0,c+T*.122,L*.284,gap,T*.297,trim,"core")
            for t in (-1,1):box(x+t*.412*L,0,c+.632,.603,gap,.622,STONE,"column")
        else:
            box(x,0,z,L,H-(.591 if stage==7 and number==C and j==1 else 0),T,wall)
            box(x,0,z,L+.029,base,T+.032,STONE,"base")
        if stage>=4 and number==E and j==0:
            box(x,H-.138,c+T*.262,L,2.426,T*.536,wall,"tower")
            box(x,H+2.251,c+T*.262,L+.275,.177,T*.536+.325,trim,"coping")
            for t in range(5):box(a-.046,H+.321+t*.373,c+T*.262,.181,.14,T*.467,trim,"course")
        rise=min(L,T)*{A:.183,B:.205,C:.051,D:.113,E:.148,F:.031}[number]
        if stage==7 and number==C:teaching_roofs(j,x,z,L,T,H)
        elif stage==7 and number==E and j==1:
            seam=a+L*.425
            hip((a+seam)/2,z,seam-a-.27,T,H,1.971,"#bbb7ac")
            hip((seam+b)/2,z,b-seam-.27,T,H,2.255,sheet)
        elif number in (C,F):plane(x,L+.17,c-.129,e+.129,H,rise,sheet)
        elif stage>=5 and number==E and j==0:hip(x,z,L,T,H,rise,STONE)
        else:hip(x,z,L,T,H,rise,sheet)
        if stage>=5 and not (stage==7 and number==C):crown(x,z,L,T,H,rise,j)
        for t in (-1,1):
            side=e if t>0 else c
            for l,r in exposed(a,b,side,False,t):
                elevation(facing((l+r)/2,side,t),r-l,False,t,q,j)
            side=b if t>0 else a
            for l,r in exposed(c,e,side,True,t):
                elevation(facing(side,(l+r)/2,t,True),r-l,True,t,q,j)
    if stage==1:
        count=max(1,round(w/20))
        for j in range(count):
            block((j+.5-count/2)*w/count,0,w/count,d,j,count)
    elif stage>=3 and number==F:sanctuary()
    else:
        for j,part in enumerate(parts):mass(j,*part)
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
    return rows
