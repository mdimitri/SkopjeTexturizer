"""Star Aerodrom, mixed-height sites. Inventory centres in metres."""
import math

STREET="Star Aerodrom"
A,B,C,D,E,F,G,J=284663584,284663587,284742328,1115010645,1115010653,284742283,284742285,284742310
LABELS={A:"Petar Acev 24",B:"Petar Acev 20",C:"Apartment 284742328",D:"House 1115010645",E:"House 1115010653",F:"Apartment 284742283",G:"House 284742285",J:"House 284742310"}
PLANS={A:("osm_284663584",22.86,21.86,6,31.4),
       B:("osm_284663587",25.01,19.01,7,-58.4),
       C:("osm_284742328",18.5,15.94,7,-57.56),
       D:("osm_1115010645",12.11,11.6,3,-57.4),
       E:("osm_1115010653",11.46,10.25,2,-58.3),
       F:("osm_284742283",16.53,13.4,7,33.27),
       G:("osm_284742285",15.73,12.28,3,34.35),
       J:("osm_284742310",13.1,12.55,3,31.47)}
LIMITS={A:((16,44),(15,39),(4,16)),B:((18,51),(14,39),(5,16)),
        C:((15,38),(12,32),(4,15)),D:((10,26),(9,23),(2,6)),
        E:((9,24),(8,21),(2,6)),F:((13,32),(10,27),(4,16)),
        G:((12,31),(10,24),(2,6)),J:((10,27),(10,25),(2,6))}
VIEWS={A:[1,8,2],B:[6,1,0],C:[2,3,1],D:[0,2,3],E:[3,2,4],F:[2,5,0],G:[1,5,7],J:[2,6,1]}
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
        raise ValueError("outside family 146 bounds")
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



    wall={A:"#d8cdbb",B:"#f1e7de",C:"#e2d5ca",D:"#cfc4c1",E:"#dacdbc",
          F:"#f3e7d8",G:"#ebc6af",J:"#e2ceb2"}[number]
    trim={A:"#a56151",B:"#985d4c",C:"#45594d",D:"#9b786d",E:"#a88576",
          F:"#89685c",G:"#ad6e5f",J:"#82675b"}[number]
    sheet={A:"#9a5d59",B:CREAM,C:"#b7b3b0",D:"#a26859",E:"#856564",
           F:"#935054",G:"#a05f55",J:"#9b9792"}[number]
    rise=min(2.84,d*{A:.108,B:.012,C:.12,D:.176,E:.12,F:.132,G:.165,J:.034}[number])
    base=.82
    if number==G and stage>=2:
        n-=1
        base=1.64
        h=base+p*n

    def roof():
        if number in (B,J,E):plane(0,w+.57,-d*.5-.34,d*.5+.34,h,rise,sheet)
        else:hip(0,0,w,d,h,rise,sheet)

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
        openrail=stage>=4 and (number in (F,C) or (number==D and y>h-p-.1))
        if openrail:
            if number==C:f(u,y+.18,v+dep-.064,L,.866,.076,"#789392","railGlass","clear")
            else:
                m=max(3,round(L/.164))
                for i in range(m):f(u+L*((i+.5)/m-.5),y+.18,v+dep-.064,.035,.872,.048,DARK,"bar")
        else:f(u,y+.18,v+dep-.064,L,.866,.119,guard,"parapet")
        for t in (-1,1):
            f(u+t*(L/2-.063),y+.18,v+dep*.5,.12,.87,dep,trim if openrail and number==C else guard,"side")
        f(u,y+1.043,v+dep-.064,L,.067,.141,trim,"rail")
        pane(f,u,y+.224,L*.759,2.273,v)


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


    def crowns():
        if number==B:
            box(0,h-.04,d*.293,w*.171,1.66,d*.536,CREAM,"core")
            box(0,h+1.6,d*.293,w*.171+.38,.172,d*.536+.36,DARK,"cap")
            for t in (-1,1):
                box(0,h-.03,t*d*.5,w+.52,.559,.171,WHITE,"parapet")
                box(t*w*.5,h-.03,0,.171,.559,d,WHITE,"parapet")
            # Extended landing over the projecting glass strip.
            for j in range(7):
                box(0,h+1.56,d*.56+.188*j,w*.171*math.sqrt(1-(j/7)**2),.204,.21,trim,"hood")
            return
        if number==E:
            box(-w*.184,h-.16,d*.267,w*.58,.665,d*.477,wall,"step")
            plane(-w*.184,w*.58+.16,d*.031,d*.533,h+.457,.392,trim)
            return
        if number==J:
            plane(-w*.257,w*.487,-d*.50,-.031,h+.06,rise+.088,"#975b54")
            for i in range(3):
                for j in range(3):
                    x=-w*.428+i*w*.151
                    z=d*(.117+j*.146)
                    y=h+.241+rise*(.5-z/(d+.68))
                    box(x,h-.16,z,w*.115,y-h+.183,d*.11,STONE,"rack")
                    box(x,y,z,w*.126,.092,d*.126,"#3d4349","collector")
            return
        if number==A:
            for t in (-1,1):dormer(w*.185*t,-1,2.52,-d*.5,d)
        if number==C:
            for t in (-1,1):dormer(0,t,3.535,t*d*.5,d)
        if number==D:
            dormer(-w*.355,1,1.99,d*.5,d)
        if number==F:
            box(0,h-.14,d*.31,w*.286,1.235,d*.436,wall,"rise")
            plane(0,w*.286+.33,d*.09,d*.557,h+1.052,.82,sheet)
        for t in ((1,) if number in (C,G) else (-1,1)):
            x=t*w*.152
            box(x,h-.17,.04*d,.651,rise+.942,.572,trim,"flue")
            box(x,h+rise+.749,.04*d,.756,.097,.689,DARK,"cap")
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


    def framed_stair(f,L):
        start=base+p
        span=max(3.42,min(5.31,L*.246))
        f(0,0,.053,L,start,.161,trim,"podium")
        count=max(5,round(L/3.19))
        for i in range(count):
            u=L*((i+.5)/count-.5)
            pane(f,u,1.343,L/count*(.758 if i%3==0 else .498),1.224,.139)
        f(0,start-.24,.745,L,.265,1.548,WHITE,"cantilever")
        f(0,start-.417,.861,span,.363,1.811,trim,"stairBase")
        for t in (-1,1):
            f(t*(span*.5-.213),start-.34,.89,.453,h-start+.61,1.822,trim,"cheek")
        f(0,h-.201,.864,span,.38,1.778,trim,"head")
        for k in range(1,n):
            y=base+k*p
            f(0,y,-.021,span-.537,p,.153,"#c4b5a7","landingBack")
            pane(f,-span*.103,y+.29,span*.297,1.691,.058)
            f(0,y+.021,.532,span-.676,.157,1.084,"#bfa690","landing")
            for t in range(6):
                f(0,y+.231+t*.48,1.68,span-.445,.051,.056,STONE,"lattice")
            if changes:
                f(span*.195,y+.498,.224,.721,.454,.373,WHITE,"condenser")
                for t in (-1,1):f(span*.195+t*.201,y+.425,.224,.074,.094,.44,DARK,"bracket")
        bay=(L-span)/2
        cells=max(2,round(bay/3.546))
        step=bay/cells
        for sign in (-1,1):
            for i in range(cells):
                u=sign*(span/2+step*(i+.5))
                for k in range(1,n):
                    y=base+k*p
                    if i==cells-1:
                        depth=1.626 if sign>0 else 1.458
                        deck(f,u,y,step,0,depth)
                        closure(f,u,y,step,depth,k,sign)
                    else:
                        f(u,y,.568,step,p,1.168,wall,"wing")
                        pane(f,u,y+.581,step*.663,1.58,1.154)
                        def mounted(a,b,c,*args):f(a,b,c+1.154,*args)
                        alterations(mounted,u,y+.139,step*.663,k*7+i*13+sign)
        f(0,h-.061,.796,L+.47,.223,1.813,CREAM,"eave")

    def closure(f,u,y,step,depth,k,side):
        if changes and ((k*3+side)%7<changes+1 or (k==1 and side<0)):
            pane(f,u,y+1.109,step-.243,1.676,depth-.136)
            f(u,y+2.791,depth*.5,step,.155,depth+.103,WHITE,"hood")
            for t in (-1,1):
                f(u+t*(step/2-.066),y+1.031,depth*.5,.135,1.801,depth,wall,"return")
                f(u+t*step*.256,y+1.115,depth+.056,.065,1.68,.093,WHITE,"mullion")
            if (k+side)%3==0:
                for i in range(8):f(u,y+2.133+i*.082,depth+.112,step-.222,.065,.074,STONE,"slat")
        elif changes and (k+side)%2==0:
            f(u,y+2.558,depth*.609,step,.102,depth*1.287,"#91aaab","shade")
            for t in (-1,1):f(u+t*step*.421,y+2.501,depth*.503,.067,.088,depth*1.076,trim,"arm")

    def headhouse():
        end=d*.5+1.17
        radius=min(2.287,w*.085)
        back=-d*.047
        box(0,h-.063,(end+back)/2,2*radius,1.86,end-back,CREAM,"head")
        box(0,h+1.781,(end+back)/2,2*radius+.227,.207,end-back+.16,"#dfdcd0","cap")
        for t in (-1,1):
            box(0,h-.038,t*d*.5,w+.52,.567,.181,WHITE,"parapet")
            box(t*w*.5,h-.038,0,.171,.567,d,WHITE,"parapet")
            box(t*radius,h+1.949,(end+back)/2,.121,.143,end-back+.11,STONE,"rim")
        for k in range(16):
            l=math.pi*k/16
            r=math.pi*(k+1)/16
            def point(a,y):return (math.cos(a)*radius,y,end+math.sin(a)*radius)
            quad(point(l,h-.099),point(l,h+1.983),point(r,h+1.983),point(r,h-.099),CREAM)
            for y,alpha,beta in ((h+1.983,r,l),(h-.099,l,r)):
                for vertex in (point(alpha,y),point(beta,y),(0,y,end)):
                    mesh["xyz"].extend(vertex)
                mesh["colors"].append("#e3dfd1")
        for t in (-1,1):
            box(t*radius*.813,h-.36,d*.5+.802,.22,.355,1.646,trim,"outrigger")
        box(-.263*w,h-.066,-.171*d,1.632,1.098,1.663,STONE,"service")
        box(-.263*w,h+1.016,-.171*d,1.792,.153,1.793,WHITE,"cap")
    def street(f,L,end,s):
        if stage==7 and number==B and end and s>0:return framed_stair(f,L)
        if stage>=4:
            if number==A and end:
                for t in (-1,1):
                    f(t*L*.358,base,.051,L*.285,h-base,.129,trim,"brick")
                    for k in range(n):f(t*L*.358,base+k*p,.121,L*.285,.195,.093,WHITE,"belt")
            if number==B and end and s>0:
                for t in (-1,1):
                    f(t*L*.105,base+p,.549,.315,h-base-p,1.14,trim,"cheek")
                for i in range(6*(n-1)):f(0,base+p+i*p/6,1.08,L*.215,.054,.107,STONE,"screen")
            if number==C and end:
                for t in (-1,1):
                    f(t*L*.49,0,.06,.153,h,.17,trim,"leader")
                    f(t*L*.248,base+p,.036,.13,h-base-p,.124,WHITE,"joint")
            if number==D and end and s<0:
                for t in (-1,1):f(L*(1/3+t*.161),base,.571,.214,h-base,1.165,wall,"cheek")
                f(L/3,h-.128,.677,L/3+.337,.19,1.456,trim,"eaves")
            if number==E and s<0:
                f(-L*.317,0,.4,L*.302,3.35,.86,trim,"service")
                if stage>=5:
                    for m in range(8):f(-L*.317,.064+m*.335,.853,L*.247,.314,.065,STONE,"shutter")
                f(-L*.317,3.28,.532,L*.302+.29,.151,1.12,STONE,"cap")
            if number==F and not end:
                for t in (-1,1):
                    f(t*L*.47,base+p,.05,.391,h-base-p,.142,trim,"pier")
                    f(t*L*.187,base+p,.539,.199,h-base-p,1.12,wall,"return")
            if number==G and not end and s>0:
                f(.109*L,base+p,.65,L*.773,.226,1.5,trim,"lip")
            if number==J and not end and s>0:
                f(0,base+p,.54,L,.222,1.116,wall,"projection")
                f(0,h-.05,.674,L+.16,.17,1.4,trim,"eaves")
        if number==F and end and s<0:return
        if number==B and s<0 and end:return
        front=end and s==1 if number==C else end and s<0 if number==D else not end and s>0
        bays=max(2,round(L/{C:4,D:3.85,G:5,J:4.5}.get(number,3.55)))
        if front and number in (F,G,D,J):
            bays=3 if number!=F else 6
            bays+=2*max(0,round((L/(T0 if end else W)-1)*2))
        if number==A and not end:bays=max(6,2*round(L/7.6))
        if number==B:bays=max(5,2*round(L/8)+1)
        cell=L/bays
        for i in range(bays):
            u=(i+.5-bays/2)*cell
            last=i==bays-1
            mid=i==bays//2
            for k in range(n):
                y=base+k*p
                size=min(2.23,cell*.61)
                if number in (B,F) and k==0:
                    f(u,.02,.061,cell,base+p-.02,.15,trim,"base")
                if not k:
                    if front and ((number in (A,B,C,E) and mid) or (number==D and i==0) or (number in (F,G) and last)):
                        entrance(f,u,cell)
                        continue
                    if number==J and end and s>0 and mid:
                        entrance(f,u,cell)
                        continue
                    if number==C or (number==F and front and i>=bays//2-1):
                        pane(f,u,.26,cell-.15,2.85,.158)
                        continue
                v=.14 if number in (B,F) and not k else 0
                if number==A and not end:
                    if i in (1,bays-2):
                        f(u,y,.254,cell,p,.543,CREAM,"pier")
                        f(u,y+.19,.537,cell-.39,p-.25,.052,trim,"brick")
                        continue
                    if i==0 or last:
                        v=.54
                        f(u,y,v*.5,cell,p,v+.014,trim,"wing")
                    if i>=2 and i<bays-2:
                        u1=u*(1.28 if stage<4 or bays==6 else 1.036)
                        pane(f,u1,y+.69,size*.78)
                        if stage>=5:
                            alterations(f,u1,y+.125,size*.78,13*i+7*k+s)
                            if k==1:
                                for j in range(10):f(u1+size*.078*(j-4.5),y+.51,.297,.036,1.13,.052,DARK,"bar")
                                for j in (.52,1.61):f(u1,y+j,.156,size*.78,.059,.342,DARK,"rail")
                        continue
                if number==B and end and mid:
                    f(u,y,.23,cell,p,.495,trim,"stair")
                    pane(f,u,y+.441,cell*.71,1.88,.482)
                    continue
                if number==B and front and mid:
                    if stage>=5:
                        f(u,y,.476,cell,p,1.002,trim,"core")
                        pane(f,u,y+.26,cell*.844,2.58,.982)
                    else:pane(f,u,y+.26,cell*.844,2.58)
                    continue
                if number==F and front and k and i in (bays//2-1,bays//2):
                    deck(f,u,y,cell,v,1.25)
                    if stage>=5 and changes and (k==2 or (k+i*3)%9<changes):
                        pane(f,u,y+1.109,cell-.19,1.781,1.133)
                        f(u,y+2.82,1.211,cell,.174,.303,trim,"head")
                    continue
                if number==C and not end and k and (i==0 or last):
                    deck(f,u,y,cell*.91,0,1.31)
                    continue
                if number==D and front and last:
                    deck(f,u,y,cell,0,1.18)
                    continue
                if number==J and front and k and i!=bays-2:
                    deck(f,u,y,cell,0,1.09)
                    if stage>=5:
                        for t in (-1,1):f(u+t*(cell/2-.078),y,.544,.148,p,1.121,wall,"cheek")
                        if k==n-1 and last:f(u,y+1.061,1.064,cell-.149,1.878,.075,trim,"screen")
                    continue
                if number==G and front and k and i>=bays//2:
                    deck(f,u,y,cell,0,1.42)
                    if stage>=5:f(u,h-.165,.738,cell,.22,1.59,trim,"eaves")
                    continue
                if number==B and k and ((end and (last or i==0)) or (front and abs(i-bays//2)==1)):
                    deck(f,u,y,cell,0,1.36)
                    if stage==7:closure(f,u,y,cell,1.36,k,1 if u>0 else -1)
                    continue
                if stage>=4:
                    if number==D and front and i==0:
                        if k==1:
                            pane(f,u,y-.97,1.37,1.83)
                            for a in range(1,7):f(u,y-.97+a*.263,.179,1.37,.039,.043,WHITE,"tile")
                        continue
                    if number==E and s<0 and not k and u-size/2<-L*.165:continue
                    if number==G and front:size=cell*.735
                    if number==F and front:
                        size=cell*(.713 if i in (1,bays-2) else .364)
                        if i==1 or i==bays-2:f(u,y+.014,.049,size*.71,.503,.154,trim,"spandrel")
                    if number==A and end and abs(u)>L*.208:v=.118
                pane(f,u,y+.61,size,1.48,v)
                if stage>=5 and not v:alterations(f,u,y+.064,size,13*i+7*k+s+int(end)*3)
    def elevation(f,L,end,s):
        if stage>=3:return street(f,L,end,s)
        if number==F and end and s<0:return
        bays=max(2,round(L/{C:4,D:3.85,G:5,J:4.5}.get(number,3.55)))
        for i in range(bays):
            u=(i+.5-bays/2)*L/bays
            for k in range(n):pane(f,u,base+.51+k*p,1.58)
    if stage==1:
        count=max(1,round(w/20))
        for j in range(count):
            block((j+.5-count/2)*w/count,0,w/count,d,j,count)
    else:
        box(0,0,0,w,h,d,wall)
        box(0,0,0,w+.06,base,d+.06,STONE,"base")
        roof()
        if stage==7 and number==B:headhouse()
        elif stage>=5:crowns()
        for t in (-1,1):
            elevation(facing(0,t*d/2,t),w,False,t)
            elevation(facing(t*w/2,0,t,True),d,True,t)
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
    return rows
