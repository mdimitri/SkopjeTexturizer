"""Star Aerodrom, mixed-height sites. Inventory centres in metres."""
import math

STREET="Star Aerodrom"
A,B,C,D,E,F,G=284742304,284742325,284742302,284742308,1503395126,284663571,284742306
LABELS={A:"Petar Acev 15",B:"Residential block 284742325",C:"Simeon Kavrakirov 10",
        D:"Petar Acev 21",E:"Anastas Mitrev restaurant",F:"Venijamin Macukovski 19",G:"Simeon Kavrakirov 12"}
PLANS={A:("osm_284742304",42.39,14.82,5,-59.04),
       B:("osm_284742325",38.,16.26,5,-59.34),
       C:("osm_284742302",37.67,12.64,5,32.29),
       D:("osm_284742308",37.27,13.42,4,-58.59),
       E:("osm_1503395126",21.18,19.51,1,30.68),
       F:("osm_284663571",22.5,20.36,6,-59.16),
       G:("osm_284742306",37.9,12.21,5,31.39)}
LIMITS={A:((22,83),(11,24),(4,14)),B:((20,79),(12,32),(4,15)),
        C:((20,82),(10,26),(4,15)),D:((19,80),(10,27),(3,14)),
        E:((15,38),(14,31),(1,3)),F:((17,49),(15,39),(5,18)),
        G:((19,84),(10,26),(4,16))}
VIEWS={A:[3,7,10],B:[2,9,0],C:[5,6,0],D:[5,1,7],E:[0,7,2],F:[1,6,9],G:[0,1,10]}
WHITE="#e9e9df"
MINT="#b1c2a8"
CREAM="#dfdfd1"
STONE="#a9a9a0"
PINE="#647268"
DARK="#4b514a"
GLASS="#637781"


def closeups(num,w,d,n):
    x,z,yaw={A:(-6,21,0),B:(-34,-1,90),C:(9,-22,180),D:(-7,22,0),
             E:(-21,.5,90),F:(-24,-1,90),G:(-8,-21,180)}[num]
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
        raise ValueError("outside family 128 bounds")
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


    wall={A:"#e2e0d1",B:"#a35d43",C:"#c6ba9e",D:"#e3d8c2",E:"#e5b492",F:"#dfb974",G:"#c6b59b"}[number]
    trim={A:"#797672",B:"#aaa497",C:"#877455",D:"#9b624c",E:"#644439",F:"#77553a",G:"#976e39"}[number]
    sheet={A:"#bbb9ae",B:"#935957",C:"#a76e5a",D:"#99564b",E:"#636463",F:"#98918b",G:"#995a4b"}[number]
    rise=min(2.42,d*{A:.043,B:.083,C:.151,D:.143,E:.016,F:.093,G:.131}[number])
    H=h
    points=[(-7.91,-9.76),(10.37,-9.82),(10.4,9.69),(-10.57,9.5),(-10.78,-5.96)]

    def world(pt,y):return pt[0]*w/W,y,pt[1]*d/T0

    def tri(a,b,c,color):
        for pt in (a,b,c):mesh['xyz'].extend(pt)
        mesh['colors'].append(color)

    def edge(j):
        a,b=points[j-1],points[j]
        p0,p1=world(a,0),world(b,0)
        q0,q1=world(a,H),world(b,H)
        quad(p0,q0,q1,p1,wall)
        tri(q1,q0,(0,H+rise,0),sheet)
        dx,dz=p1[0]-p0[0],p1[2]-p0[2]
        R=math.hypot(dx,dz)
        cs,sn=dx/R,dz/R
        def f(u,y,v,L,Y,T,color=WHITE,tag="wall",finish=None):
            box(p0[0]+(u+R/2)*cs+v*sn,y,p0[2]+(u+R/2)*sn-v*cs,L,Y,T,color,tag,finish)
            rows[-1][10]=-math.atan2(sn,cs)
        f(0,0,-.153,R,H,.29,wall)
        f(0,H-.132,.122,R,.194,.276,trim,"fascia")

        if j:face(f,R,False,1,j)


    def deck(f,u,y,L,offset,key):
        guard={A:"#a2a19a",B:"#a35d42",C:"#918977",D:"#e2dbca",F:"#77786b",G:"#b58b53"}[number]
        dep={A:1.04,B:1.29,C:1.135,D:1.22,F:1.188,G:1.19}[number]
        pane(f,u,y+.21,L*.71,2.24,offset)
        f(u,y,offset+dep*.5-.005,L,.184,dep+.044,STONE,"slab")
        f(u,y+.174,offset+dep-.035,L,.114 if number==F and stage>=5 else .883,.089,guard,"solid guard")
        f(u,y+1.056,offset+dep-.035,L,.068,.086,DARK,"rail")
        for t in (-1,1):
            f(u+t*(L/2-.048),y+.174,offset+dep*.5,.087,.883,dep-.044,guard,"side guard")
            f(u+t*(L/2-.048),y+1.056,offset+dep*.5,.08,.068,dep,DARK,"return rail")


        if stage>=5:
            enclosed=(number==A and key%4!=3 or number==G and u>0 and key%3!=0 or
                      number in (C,D,B) and key%5==1)
            if enclosed:
                for t in (-1,1):
                    f(u+t*(L/2-.048),y+1.12,offset+dep*.5,.087,1.57,dep,CREAM,"side")
                pane(f,u,y+1.196,L-.186,1.438,offset+dep-.094)
                f(u,y+2.69,offset+dep*.5,L,.094,dep+.081,CREAM,"shade")
            elif number==F:
                for m in range(1,13):
                    f(u+(m/13-.5)*L,y+.162,offset+dep+.017,.043,.94,.055,DARK,"baluster")
            elif number==G:
                for m in range(4):
                    f(u,y+.256+.209*m,offset+dep+.012,L-.145,.031,.034,CREAM,"joint")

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
            quad(p0,p1,p2,p3,WHITE if stage>=5 else sheet)
            quad(q0,q3,q2,q1,CREAM)
            quad(p0,p3,q3,q0,wall)
            quad(p1,q1,q2,p2,wall)
            quad(p0,q0,q1,p1,trim)
            quad(p2,q2,q3,p3,trim)


    def cover():
        if number==A:
            for a,b,col in [(-.5,-.4,"#9f7560"),(-.4,.27,sheet),(.27,.5,STONE)]:
                plane((a+b)*w*.5,(b-a)*w,-d/2-.23,d/2+.23,H,rise,col)
            for i in range(max(1,round(w/20))):
                x=(i+.5)*w/max(1,round(w/20))-w*.5
                box(x,H-.1,-d*.214,3.54,1.52,4.84,wall,"headhouse")
                box(x,H+1.414,-d*.214,3.97,.168,5.25,trim,"fascia")
        elif number==F:
            hip(-.715,0,w+1.43,d,H,rise,sheet)
        elif number==B:
            for s in (-1,1):
                plane(0,w+.54,s*.066*d,s*(d/2+.455),H,rise,sheet)
            box(0,H,0,w+.54,rise+.163,d*.132,"#745453","central spine")
        else:
            count=max(1,round(w/19))
            for i in range(count):
                x=(i+.5-count/2)*w/count
                color=WHITE if number==C and x>=0 else sheet
                for s in (-1,1):
                    edge=d/2+(.944 if number in (C,G) else .28)
                    plane(x,w/count,0,s*edge,H,rise,color)
                    if number==C and x>=0:
                        for t in (-2,-1,1,2):
                            dormer(x+t*w/count*.196,s,min(w/count*.171,3.178),s*(edge+.32),d)
            box(0,H+rise+.12,0,w,.091,.192,trim,"ridge")


    def features():
        if number==E:
            for t in (-1,1):
                box(-w*.138,H-.022,t*d*.206,w*.61,.344,.118,DARK,"flashing")
            box(-w*.08,H-.08,0,1.92,.98,1.66,STONE,"extract")
            box(-w*.08,H+.81,0,2.14,.214,1.87,DARK,"hood")
            return
        count=max(1,round(w/19))
        for i in range(count):
            for t in (-1,1):
                x=(i+.5-count/2+t*.211)*w/count
                z=-d*.19
                if number==C and x>0:continue
                if number==A:z=d*.16
                y=H+rise*.77+.64
                box(x,H-.1,z,.61,y-H+.1,.633,wall,"flue")
                box(x,y,z,.716,.137,.742,DARK,"cowl")
        if number==B:
            for t in (-1,1):
                f=facing(t*w/2,0,t,True)
                for side in (-1,1):
                    f(side*1.22,0,1.076,.221,2.861,1.064,STONE,"wing")
                    f(side*1.224,2.84,.961,.184,.236,1.992,STONE,"edge")
                f(0,2.86,1.95,2.62,.24,.135,CREAM,"fascia")
        if number==F:
            f=facing(-w/2,0,-1,True)
            f(0,.78+(n-3)*p-.175,.678,d,.189,1.517,wall,"beam")
            for t in (-1,1):
                f(t*d*2/7,.012,.162,d/7+.421,.624,.353,trim,"plinth")
        if number==G:
            for t in (-1,1):
                f=facing(0,t*d/2,t)
                for i in range(count):
                    x=(i+.5-count*.5)*w/count
                    f(x,0,1.66,min(2.26,w/count*.168),.092,.462,STONE,"step")
                    for side in (-1,1):
                        f(x+side*w/count*.103,.267,.683,.113,H-.431,.186,CREAM,"trim")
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


    def elevations(f,R,end,s,j):
        if number==E:
            if j==1:
                for t in (0,1,2,3):pane(f,R*(.131+t*.098),.116,R*.09,2.77)
                for t in (-.39,-.134):pane(f,R*t,1.58,1.28,1.14)
            elif j==4:
                if stage>=4:entrance(f,-.047*R,min(2.42,R*.157))
                if stage>=4:f(.31*R,2.77,.805,.38*R,.55,1.65,wall,"portal")
                for t in (.139,.311,.487) if stage>=4 else ():f(t*R,0,1.55,.085,2.8,.085,trim,"post")
                pane(f,.23*R,1.52,1.29,1.22)
                if stage>=5:
                    for side in (-1,1):
                        f(-.295*R+side*R*.184,0,.19,.068*R,H+.41,.513,wall,"pier")
                    f(-.295*R,3.012,.187,.42*R,H-2.604,.529,wall,"parapet")
                    f(-.295*R,.03,.35,.341*R,.559,.71,trim,"sill")
                    for t in (1,2,3):f(.31*R,.153*t,1.55,.37*R,.09,.061,trim,"rail")
                pane(f,-.295*R,.21,R*.306,2.75)
            else:
                for i in range(round(R/4)):
                    pane(f,(i+.5-round(R/4)/2)*R/round(R/4),1.31,1.71,1.25)
            return
        if number==A and end:
            for k in range(n):pane(f,-s*R*.11,1.53+k*p,.556,.79)
            return
        module={A:5,B:5 if end else 6,C:5,D:6,F:7,G:5}[number]
        count=1 if end else max(1,round(R/(22 if number in (F,A) else 18.9)))
        step=R/(module*count)
        for i in range(module*count):
            u=(i+.5-module*count/2)*step
            pos=i%module
            key=pos==module//2
            edge=pos in (0,module-1)
            offset=0
            paint=wall
            if number==C and u>0:paint=WHITE
            if number in (G,C):
                if not key:
                    offset=.678
                    f(u,0,offset/2,step-.035,H,offset,paint)
                else:
                    f(u,0,0,step,H,.123,"#986c3b" if number==G else paint)
                    offset=.061
            if number==B and (edge or key):
                f(u,0,0,step,H,.143,STONE)
                offset=.071
            if number==B:
                for y0 in range(n):f(u,.618+p*y0,.084,step,.174,.062,CREAM,"belt")
            for k in range(n):
                y=.78+k*p
                v=offset
                L=min(2.21,step*.73)
                if number==F and end and s<0:
                    if k<n-3 and pos not in (1,5):continue
                    if k>=n-3 and not key:
                        v=1.38
                        f(u,y,v*.5,step,p,v,wall)
                        L=.94
                    elif key:
                        deck(f,u,y,step*.91,0,k)
                        continue
                stair=key and (number in (G,C,D,A) or (number==B and end))
                if stage>=4 and not k and (stair or (number==F and key and end and s>0)):
                    def landing(a,b,c,*args):f(a,b,c+v,*args)
                    entrance(landing,u,min(step,3.41))
                    continue
                if stair and k==0:continue
                if number==B and end and not edge and not key:continue
                terrace=edge and k>0 and (number!=A or u*s>0)
                if number==A:terrace=k>0 and pos in (1,4)
                if number==F and end and s<0:terrace=False
                if terrace:
                    deck(f,u,y,step*.892,v,13*i+7*k+s)
                elif stair:
                    pane(f,u,y-.335,L*.84,1.38,v)
                else:
                    pane(f,u,y+.6,L,1.437,v)
                    if stage>=5:
                        def surface(a,b,c,*args):f(a,b,c+v,*args)
                        alterations(surface,u,y,L,13*i+7*k+s+int(end)*3)

    def face(f,R,end,s,j):
        if stage>=5 and number==D and end and s<0:
            f(-R*.178,0,.112,.58,.735,.271,STONE,"meter")
            f(-R*.178,.74,.134,.674,.086,.328,trim,"lid")
        if end and number in (C,D,G):return
        if stage>=3:
            elevations(f,R,end,s,j)
            return
        qty=1 if number==A and end else max(1,round(R/3.2))
        if number==C and not end:
            f(-s*R*.25,0,.041,R*.5,H,.097,CREAM,"renovated")
        for i in range(qty):
            u=(i+.5-qty/2)*R/qty
            for k in range(n):
                y=1.31+p*k
                pane(f,u,y,.61 if number==A and end else min(1.63,R/qty*.68),
                     .856 if number==A and end else 1.48,.089 if number==C and u*s<0 else 0)

    def envelope():
        if number==E:
            for j in range(len(points)):edge(j)
            return
        box(0,0,0,w,H,d,wall)
        if stage>=4:cover()
        elif number==F:hip(0,0,w,d,H,rise,sheet)
        elif number==A:plane(0,w,-d/2-.23,d/2+.23,H,rise,sheet)
        else:
            for s in (-1,1):plane(0,w,0,s*(d/2+.22),H,rise,sheet)
        for s in (-1,1):
            face(facing(0,s*d/2,s),w,False,s,0)
            face(facing(s*w/2,0,s,True),d,True,s,1)
    if stage==1:
        count=max(1,round(w/20))
        for j in range(count):
            block((j+.5-count/2)*w/count,0,w/count,d,j,count)
    else:envelope()
    if stage>=5:features()
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
    return rows
