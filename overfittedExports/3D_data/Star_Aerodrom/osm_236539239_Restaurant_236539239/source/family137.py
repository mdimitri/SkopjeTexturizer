"""Star Aerodrom, mixed-height sites. Inventory centres in metres."""
import math

STREET="Star Aerodrom"
A,B,C,D,E,F,G,J,K,M=1115010642,284663578,284742298,284742300,958625691,236539239,284663577,284663580,284742292,284742294
LABELS={A:"Petar Acev 16",B:"Anastas Mitrev 29",C:"Petar Acev 9",
        D:"Apartment block 284742300",E:"Petar Acev 6",F:"Restaurant 236539239",
        G:"Anastas Mitrev 26",J:"Anastas Mitrev 25",K:"Simeon Kavrakirov 4",M:"Petar Acev 5"}
PLANS={A:("osm_1115010642",39.09,14.25,5,-59.04),
       B:("osm_284663578",22.73,20.98,6,33.44),
       C:("osm_284742298",39.4,12.78,4,-57.6),
       D:("osm_284742300",24.38,19.62,6,34.87),
       E:("osm_958625691",26.68,18.3,5,-58.5),
       F:("osm_236539239",20.86,19.,1,30.92),
       G:("osm_284663577",21.52,20.2,5,31.93),
       J:("osm_284663580",22.68,19.44,6,31.43),
       K:("osm_284742292",40.52,11.12,4,-56.93),
       M:("osm_284742294",33.52,12.84,6,33.69)}
LIMITS={A:((19,82),(11,27),(4,14)),B:((18,52),(15,38),(4,14)),
        C:((21,82),(10,22),(3,13)),D:((19,54),(15,39),(4,15)),
        E:((19,58),(14,39),(4,15)),F:((15,38),(13,32),(1,3)),
        G:((17,49),(14,39),(4,15)),J:((17,53),(14,38),(4,15)),
        K:((28,81),(9,23),(3,12)),M:((21,71),(10,27),(4,16))}
VIEWS={A:[6,2,5],B:[5,0,11],C:[2,7,11],D:[4,0,7],E:[8,5,11],F:[0,3,7],
       G:[7,0,6],J:[0,8,1],K:[2,9,3],M:[2,10,1]}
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
        raise ValueError("outside family 137 bounds")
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



    wall={A:"#c9ac81",B:"#efe1bd",C:"#e5d39d",D:"#dbcab8",E:"#e3dcd4",F:"#ba8666",G:"#e2ce9f",J:"#e2d4c2",K:"#c28f86",M:"#94969e"}[number]
    trim={A:"#635a4c",B:"#926556",C:"#997160",D:"#ae8c76",E:"#bdb4af",F:"#81442d",G:"#9b8863",J:"#bc9171",K:"#7a4c42",M:"#e4d7bf"}[number]
    sheet={A:"#d6d3c7",B:"#9a5554",C:"#a66053",D:"#cac6bb",E:"#a8a6a4",F:"#955e4c",G:"#aba89d",J:"#b5b3ad",K:"#954842",M:"#69696c"}[number]
    rise=min(2.84,d*{A:.021,B:.111,C:.157,D:.017,E:.106,F:.131,G:.132,J:.031,K:.186,M:.051}[number])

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


    def cover():
        if number in (A,D,J):
            X=1.28 if number==J else .15
            Z=1.342
            plane(0,w+2*X,-d/2-Z,d/2+Z,h,rise,sheet)
            for s in (-1,1):
                box(s*(w/2+X-.078),h-.102,0,.197,rise+.373,d+2*Z,wall,"coping")
                box(0,h-.134,s*(d/2+Z-.063),w+2*X,rise+.457,.154,wall,"parapet")
            if number==J:
                box(0,h-.018,-d*.13,w*.231,1.678,d*.412,wall,"headhouse")
                box(0,h+1.655,-d*.13,w*.231+.453,.186,d*.412+.42,sheet,"cap")
        elif number in (B,C,E,G):
            extra=2.17 if number in (B,G) else (1.078 if number==C else .11)
            hip(0,0,w+extra,d+2.118,h,rise,sheet)
            if number==B:
                box(0,h-.1,0,w*.382,rise+1.047,d*.648,wall,"penthouse")
                box(0,h+rise+.939,0,w*.382+.646,.265,d*.648+.587,trim,"fascia")
            if number==E:
                for t in (-1,1):
                    for i in (-3,-1,1,3):
                        dormer(i*w/8,t,w*.168,t*(d/2+1.097),d)
            if number==G:
                for t in (-1,1):
                    for i in (-3,-1,1,3):
                        dormer(i*w/9,t,w*.135,t*(d/2+1.113),d)
        elif number==F:
            hip(0,0,w,d,h,rise,sheet)
            plane(0,w*.627,-d/2+.319,-d/2-2.163,2.978,.528,sheet)
            for i in (-3,-1,1,3):
                box(i*w*.099,0,-d/2-2.017,.156,3.185,.157,trim,"post")
        elif number==K:
            a=w*.165
            box(-w*.5+a*.5,h,0,a,.185,d,STONE,"concrete")
            for t in (-1,1):plane(a*.5,w-a+.389,0,t*(d*.5+.423),h,rise,sheet)
        elif number==M:
            for t in (-1,1):plane(0,w+.341,0,t*(d*.5+1.334),h,rise,sheet)
            box(0,h+rise+.118,0,w+.341,.08,.189,DARK,"ridge")

    def roof():
        if number in (B,C,E,F,G):hip(0,0,w,d,h,rise,sheet)
        elif number in (M,K):
            for t in (-1,1):plane(0,w+.57,0,t*(d*.5+.37),h,rise,sheet)
        else:plane(0,w+.37,-d/2-.238,d/2+.24,h,rise,sheet)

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



    def finish_roof():
        if number==B:
            for t in (-1,1):
                f=facing(0,d*.324*t,t)
                for i in (-1,0,1):pane(f,i*w*.105,h+rise-.412,w*.088,.894)
        if number==F:
            f=facing(0,-d/2,-1)
            for i in (-3,-1,1,3):
                f(i*w*.099,2.826,.961,.148,.182,2.27,trim,"beam")
            for t in (-1,1):f(t*.198*w,.134,2.017,.211*w,.119,.162,trim,"rail")
        count=max(1,round(w/19))
        for i in range(count):
            for t in (-1,1):
                x=(i+.5-count/2+t*.186)*w/count
                z=d*.116*t
                if number in (B,J,E,G):x=t*.347*w;z=d*.196
                y=h+rise+.581
                box(x,h-.16,z,.561,y-h+.16,.569,trim,"stack")
                box(x,y,z,.682,.129,.711,DARK,"cap")
            if number in (B,J,E,G):break
        if number==K:
            f=facing(-w/2,0,-1,True)
            f(0,1+(n-1)*p,.311,d,.243,.449,STONE,"slab")
            f(0,1.243+(n-1)*p,.222,d,.821,.203,"#be7153","brick")
        if number==A:
            for i in range(count):
                x=(i+.5-count/2)*w/count
                box(x,h-.018,-d*.229,1.89,.758,1.424,wall,"housing")
                box(x,h+.736,-d*.229,2.011,.137,1.572,STONE,"lid")

    def terrace(f,u,y,L,v,dep):
        k=round((y-.71)/p)
        variant=(math.floor(u*1.713)+k*5+number)%11
        amount={A:2,B:1,C:5,D:2,G:1,J:1,K:5,M:2}.get(number,0)
        if changes and variant<amount+changes-2:
            pane(f,u,y+1.156,L-.187,1.486,v+dep-.094)
            for t in (-1,1):
                f(u+t*(L/2-.05),y+1.066,v+dep*.5,.089,1.639,dep,wall,"enclosure")
            f(u,y+2.702,v+dep*.5,L,.107,dep+.083,wall,"hood")
            return False
        if number in (J,M):
            f(u,y+.216,v+dep-.053,L-.033,.838,.057,"#485968","smoked guard")
        elif number==D:
            for i in range(5):f(u,y+.286+i*.185,v+dep-.064,L,.044,.058,DARK,"rail")
            for t in (-1,1):f(u+t*L*.294,y+.232,v+dep-.064,.059,.84,.061,DARK,"post")
        else:
            for m in range(1,12):
                f(u+(m/12-.5)*L,y+.231,v+dep-.066,.045,.821,.056,DARK,"baluster")
        return True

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


    def deck(f,u,y,L,v,dep):
        f(u,y,v+dep*.5,L,.192,dep+.038,STONE,"slab")
        guard=WHITE if number in (E,J,M) else wall
        opened=stage>=5 and terrace(f,u,y,L,v,dep)
        f(u,y+.18,v+dep-.064,L,.085 if opened else .866,.119,guard,"parapet")
        for t in (-1,1):
            f(u+t*(L/2-.063),y+.18,v+dep*.5,.12,.87,dep,guard,"side")
        f(u,y+1.043,v+dep-.064,L,.067,.141,trim,"rail")
        pane(f,u,y+.224,L*.759,2.273,v)


    def street(f,L,end,s):
        if number==A and end:
            for i,size in zip((-1,0,1),(1.29,.873,.619)):
                for k in range(n):pane(f,i*L*.124,p*k+1.173,size,1.336)
            return
        if number==E and end:return
        if number==D and end and s>0:return
        if number in (C,K) and end and s>0:
            for k in range(n):
                pane(f,L*.196,1.417+p*k,.563,1.161)
                deck(f,-L*.171,.694+p*k,L*.273,0,1.103)
            return
        if number==K and end and s<0:
            bays=max(2,round(L/3.89))
            for i in range(bays):
                u=(i+.5-bays/2)*L/bays
                pane(f,u,.116,L/bays*.864,.727)
                for k in range(n-1):
                    y=1+k*p
                    f(u,y,.08,L/bays,p,.182,"#555249","shadow")
                    f(u,y,.224,L/bays,1.04,.214,"#bc7155","brick")
                    f(u,y-.203,.312,L/bays,.302,.459,STONE,"slab")
                    for t in (-1,1):
                        f(u+t*(L/bays*.5-.101),y,.299,.192,p,.388,STONE,"pier")
            return
        module={A:5,B:5,C:5,D:7,E:7,F:7,G:5,J:7,K:5,M:5}[number]
        count=1 if end else max(1,round(L/(24 if number in (G,J,B,D,E) else 19)))
        step=L/(module*count)
        for i in range(module*count):
            u=(i+.5-module*count/2)*step
            pos=i%module
            mid=pos==module//2
            edge=pos in (0,module-1)
            if number==F:
                if mid:entrance(f,u,min(step*.884,2.52))
                else:
                    pane(f,u,.417,step*.837,2.172)
                    if stage>=5:
                        for t in (-1,1):f(u+t*step*.432,.256,.154,.122,2.543,.366,trim,"post")
                        for y0 in (.314,1.862,2.556):f(u,y0,.197,step*.918,.102,.127,trim,"transom")
                for k in range(1,n):pane(f,u,p*k+1.01,step*.747,1.76)
                continue
            if number==M and (mid or end):
                f(u,0,.043,step,h,.118,trim)
            if number==K and not end and u<-w*.322:continue
            for k in range(n):
                y=.71+p*k
                L1=min(step*.69,2.212)
                if stage>=4 and mid and not k and not end and number==M:
                    for m in range(5):f(u,0,1.76+.255*m,step*.925,.452-.087*m,.292,STONE,"step")
                    f(u,.016,.83,step*.925,.436,1.675,STONE,"landing")
                    for t in (-1,1):
                        f(u+t*step*.431,.44,.856,.06,1.04,.061,DARK,"post")
                        f(u+t*step*.431,1.45,.84,.065,.067,1.71,DARK,"rail")
                if mid and not k and (not end or number==B):
                    if stage>=4 and number==M:
                        def up(a,b,c,*args):f(a,b+.431,c,*args)
                        entrance(up,u,min(2.39,step*.89))
                    else:entrance(f,u,min(2.39,step*.89))
                    continue
                if number==D and not k:
                    pane(f,u,.186,step*.839,2.453)
                    continue
                if number==B and mid and k<3:
                    pane(f,u,y-.173,L1,2.743)
                    continue
                terrace={A:pos==1,C:pos==3,B:pos==1 and k>=3,D:pos in (1,5),E:False,
                         G:pos in (1,4),J:edge or pos==2,K:pos==3,M:pos in (1,3) and not end}[number]
                projected=(number in (J,G) or (number==E and edge) or (number==B and k>=3) or
                           (number==D and not edge) or (number==M and not end and edge))
                if terrace and k>0:
                    deck(f,u,y,step*.908,0,1.238)
                    continue
                v=.984 if k and projected else (.103 if number==M and (mid or end) else 0)
                if v>.14:f(u,y-.135,v*.5,step,p,v,wall)
                size=L1 if not mid else L1*.586
                pane(f,u,y+.576,size,1.39,v)
                if stage>=5:
                    def mounted(a,b,c,*args):f(a,b,c+v,*args)
                    alterations(mounted,u,y,size,13*i+7*k+s)
                    if number==E:
                        f(u,y+2.043,v+.157,size+.142,.159,.334,CREAM,"shutter")
                        if edge:f(u+step*.405,y-.117,v+.028,.123,p,.131,trim,"strip")
                    if number==J:
                        for t in (-1,1):
                            f(u+t*(size*.5+.086),y+.51,v+.146,.105,1.541,.31,trim,"jamb")
                    if number==G and k==n-2:
                        f(u,y+2.639,.587,step,.273,1.23,wall,"belt")

    def elevation(f,L,end,s):
        if stage>=3:return street(f,L,end,s)
        bays=max(2,round(L/3.3))
        if end and number==E:return
        if end and number==A:bays=3
        for i in range(bays):
            u=(i+.5-bays/2)*L/bays
            if end and number==A:u*=.386
            for k in range(n):pane(f,u,1.31+k*p,.917 if end and number==A else 1.57)
    if stage==1:
        count=max(1,round(w/20))
        for j in range(count):
            block((j+.5-count/2)*w/count,0,w/count,d,j,count)
    else:
        box(0,0,0,w,h,d,wall)
        if number in (A,C,G,J):box(0,0,0,w+.06,.84,d+.06,trim,"base")
        if stage>=5:finish_roof()
        if stage>=4:cover()
        else:roof()
        for t in (-1,1):
            elevation(facing(0,t*d/2,t),w,False,t)
            elevation(facing(t*w/2,0,t,True),d,True,t)
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
    return rows
