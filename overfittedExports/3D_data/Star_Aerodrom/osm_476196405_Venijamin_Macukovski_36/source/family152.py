"""Star Aerodrom, mixed-height sites. Inventory centres in metres."""
import math

STREET="Star Aerodrom"
A,B,C,D,E,F,G=476196405,475231131,670943012,1512281053,284742313,475231122,475231134
LABELS={A:"Venijamin Macukovski 36",B:"Apartment 475231131",C:"3 Makedonska Brigada 29A",D:"Terminal booth 1512281053",E:"Apartment 284742313",F:"House 475231122",G:"House 475231134"}
PLANS={A:("osm_476196405",18.86,9.58,8,-1.95),
       B:("osm_475231131",31.64,15.64,6,34.79),
       C:("osm_670943012",21.69,14.37,3,31.35),
       D:("osm_1512281053",2.97,2.8,1,-10.08),
       E:("osm_284742313",15.52,13.27,6,31.04),
       F:("osm_475231122",13.55,14.03,2,30.59),
       G:("osm_475231134",15.31,11.67,2,32.59)}
LIMITS={A:((15,38),(8,20),(5,16)),B:((20,62),(12,32),(4,16)),
        C:((16,41),(11,28),(2,8)),D:((2.5,6),(2.4,6),(1,1)),
        E:((13,32),(10,26),(4,15)),F:((11,28),(10,28),(2,6)),
        G:((11,32),(9,23),(2,6))}
VIEWS={A:[2,3,0],B:[0,2,8],C:[6,5,0],D:[0,2,1],E:[3,4,6],F:[4,3,1],G:[2,0,7]}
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
        raise ValueError("outside family 152 bounds")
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
                for k in range(n):pane(f,u,1.31+k*p,1.62 if number!=D else .88)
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



    wall={A:"#a4a9b5",B:"#c6c1bd",C:"#c0afa0",D:"#b6b9b9",E:"#dfcfc4",
          F:"#d3d0c8",G:"#e4d4bc"}[number]
    trim={A:"#52515c",B:"#846654",C:"#8a765c",D:"#676d72",E:"#49454a",
          F:"#92766e",G:"#a66f54"}[number]
    sheet={A:"#b9b5b3",B:"#bdbab5",C:"#ad7560",D:"#a2a4ac",E:"#565966",
           F:"#ad6950",G:"#a76552"}[number]
    rise=min(2.84,d*{A:.021,B:.106,C:.15,D:.04,E:.044,F:.147,G:.178}[number])
    base=.82
    if number==D and stage>=2:base=.213;h=2.964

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
        guard=WHITE if number in (A,F,E) else wall
        if stage>=5 and number in (A,F,E):
            if number==E:f(u,y+.18,v+dep-.064,L,.848,.094,"#63767e","screen","clear")
            for j in range(6 if number==A else 4):
                f(u,y+.314+j*(.131 if number==A else .196),v+dep-.064,L,.071,.068,DARK if number!=A else CREAM,"rail")
            for t in (-1,1):f(u+t*(L*.5-.084),y+.156,v+dep-.064,.064,.962,.067,trim,"endpost")
        else:f(u,y+.18,v+dep-.064,L,.866,.119,guard,"parapet")
        for t in (-1,1):
            f(u+t*(L/2-.063),y+.18,v+dep*.5,.12,.87,dep,guard,"side")
        f(u,y+1.043,v+dep-.064,L,.067,.141,trim,"rail")
        pane(f,u,y+.224,L*.759,2.273,v)


    def shell(x,z,L,T,first,last):
        # The street capture is a later epoch than the red roof in the tile.
        for k in range(n):
            y=k*p
            box(x,y,z,L,.241,T,STONE,"slab")
            if k==n-1 and stage<4:continue
            cnt=max(1,round(L/3.15))
            for i in range(cnt+1):
                if not first and not i:continue
                a=x+(i/cnt-.5)*(L-.44)
                for t in (-1,0,1):
                    b=z+t*(T*.5-.236)
                    if stage>=4 and k==n-1:
                        for dx in (-.127,.127):
                            for dz in (-.121,.121):
                                box(a+dx,y,b+dz,.035,1.746,.035,DARK,"rebar")
                    else:box(a,y,b,.418,p,.368,wall,"column")
                    if stage>=4 and t==1 and k<n-1:
                        for dx in (-.242,.242):
                            box(a+dx,y+.061,b+.084,.076,p+.354,.307,trim,"form")
            if stage>=4 and k==n-1:continue
            box(x,y,z-T*.371,L*.95,p,.236,wall,"shear")
        if stage>=5:
            for k in range(n-1):
                y=k*p
                for t in (-1,1):
                    box(x,y+p-.246,z+t*(T*.5-.24),L,.248,.456,wall,"beam")
                if last:
                    count=max(2,round(L/3.2))
                    for i in range(count):
                        a=x+L*((i+.5)/count-.5)
                        if i==count//2 and k==0:continue
                        b=z+T*.313
                        box(a,y,b,L/count,.941,.204,"#a9765b","infill")
                        box(a,y+2.301,b,L/count,.662,.204,wall,"lintel")
                        box(a-L/count*.349,y+.931,b,L/count*.302,1.395,.204,wall,"pier")
            if last:
                for i in range(4):
                    box(x+L*.318,p*(n-1)+.22+i*.081,z,.394,.081,T*.412,trim,"form")
        if last:box(x,0,z,L*.216,p*(n-1),T*.332,wall,"core")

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


    def roof_detail(x,z,L,T,first,last):
        if number==D:
            box(0,h-.097,0,L+.694,.424,T+.694,"#949da1","crown")
            box(0,h+.305,0,L+.791,.095,T+.791,STONE,"cap")
            return
        if number in (A,E):
            for t in (-1,1):
                box(x,h-.193,z+t*(T*.5+.238),L,.405,.722,trim,"edge")
                if (first if t<0 else last):
                    box(x+t*L*.5,h-.193,z,.52,.412,T+.616,trim,"edge")
            if last:
                box(x,h-.094,z,L*.272,1.076,T*.329,wall,"core")
                box(x,h+.939,z,L*.272+.29,.133,T*.329+.308,sheet,"cap")
            if number==A and last:
                # The two inner step returns also face the shopping lane.
                for u,v,span in ((-.329,.0965,.355),(-.152,.387,.226)):
                    return_face=facing(u*w,-v*d,-1,True)
                    for k in range(n):
                        y=base+k*p
                        if not k:
                            pane(return_face,0,.111,span*d*.812,2.781)
                        elif k%2:pane(return_face,0,y+.34,min(1.727,span*d*.632),1.934)
                        else:
                            return_face(0,y,.178,d*span,p,.397,"#e4973d","panel")
                            pane(return_face,0,y+.524,min(2.14,d*span*.693),1.49,.371)
            return
        if number==G:dormer(.213*L,-1,min(3.13,L*.236),-T*.5,T)
        count=max(1,round(L/5.92)) if number==B else 2
        for i in range(count):
            u=L*.626*((i+.5)/count-.5)
            box(u,h-.148,.04*T,.533,rise+.862,.562,wall,"flue")
            box(u,h+rise+.689,.04*T,.648,.104,.671,DARK,"cap")
        if number==F:
            for t in (-1,1):
                box(0,h-.11,t*(T/2+.577),L+.533,.169,1.241,trim,"eaves")
    def street(f,L,end,s):
        if number==D:
            if stage>=4:
                f(0,2.38,.156,L+.347,.526,.382,"#929aa6","fascia")
                f(0,2.827,.241,L+.517,.138,.562,CREAM,"lip")
            if end and s<0:
                f(0,.067,.078,1.072,2.24,.177,trim,"door")
                pane(f,0,1.13,.811,.974,.17)
            else:
                pane(f,0,1.04,L*.763,1.173)
                f(0,.937,.153,L*.885,.093,.37,trim,"counter")
                if stage>=5:
                    f(0,1.752,.185,L*.796,.055,.061,trim,"transom")
                    for t in (-1,1):f(t*.38*L,1.036,.177,.081,1.171,.104,trim,"frame")
            return
        front=not end and s==(-1 if number in (B,F) else 1)
        bays=max(1,round(L/3.12))
        if number==B:bays=max(5,round(L/3.448))
        if number==E:bays=max(5,2*round(L/6.2)+1)
        if number==F and front:bays=max(4,2*round(L/7.09))
        if number==G and front:bays=max(3,round(L/3.825))
        if stage>=4 and number==E and (front or end):
            bays=max(7,2*round(L/5.)+1)
        cell=L/bays
        if stage>=4 and number==F and end and s<0:
            f((.5 if bays%2==0 else 0)*cell,base+p,.397,cell+.257,(n-1)*p,.811,wall,"projection")
        for i in range(bays):
            u=(i+.5-bays/2)*cell
            last=i==bays-1
            mid=i==bays//2
            edge=not i or last
            for k in range(n):
                y=base+k*p
                size=min(1.82,cell*.596)
                v=0
                if number==A:
                    if stage>=5 and k and not end and s>0 and not edge:
                        alterations(f,u,y+.017,size,13*i+7*k+s)
                    if stage>=4 and end and s<0 and i==0 and k:
                        f(u,y,.175,cell,p,.37,"#e1a647","spine")
                        pane(f,u,y+.101,cell*.179,p-.206,.368)
                        continue
                    if k==0:
                        if s<0 and not end and L>w*.53 and mid:entrance(f,u,cell)
                        else:
                            f(u,0,.086,cell,p+base,.191,trim,"base")
                            pane(f,u,.154,cell*.825,2.74,.184)
                        continue
                    if not end and s<0 and i==0 and L>w*.531:
                        f(u,y,.227,cell,p,.482,"#dc9c40","spine")
                        pane(f,u,y+.063,cell*.188,p-.125,.47)
                        continue
                    if stage>=4 and not end and s>0 and not edge:
                        pane(f,u,y+.52,size)
                        continue
                    if (k+i)%2==0 and (s<0 or edge):
                        deck(f,u,y,cell-.02,0,1.016)
                        continue
                    v=.816
                    f(u,y,v*.5,cell,p,v+.014,"#df913e" if k%2 else trim,"box")
                elif number==B:
                    if not k and not end and s>0 and mid:
                        entrance(f,u,cell)
                        continue
                    if front and i in (1,bays-2):
                        f(u,y,.061,cell*.914,p,.155,trim,"timber")
                        if stage>=4:
                            for q in range(5):f(u,y+q*p/5,.141,cell*.914,.032,.05,DARK,"joint")
                            f(u,y,.201,.133,p,.131,WHITE,"downpipe")
                        continue
                    if stage>=4 and front and edge:
                        v=.452
                        f(u,y,.211,cell,p,.497,"#55515a","return")
                    if end and edge and k:
                        deck(f,u,y,cell,0,1.09)
                        continue
                    size=cell*.415
                elif number==E:
                    if not k and front and mid:
                        if stage>=4:
                            pane(f,u,.113,cell*.807,2.563)
                            for t in (-1,1):f(u+t*cell*.458,.03,.379,.179,2.946,.763,wall,"cheek")
                            f(u,2.976,.372,cell,.73,.756,wall,"hood")
                        else:entrance(f,u,cell)
                        continue
                    if k and (front or end):
                        if i in (1,bays-2):
                            deck(f,u,y,cell*.927,0,.912)
                            continue
                        v=.51
                        f(u,y,.229,cell,p,.562,wall,"frame")
                        f(u,y,.5,cell*.727,p,.128,trim,"panel")
                        v=.57
                elif number==F:
                    if stage>=4 and end and s<0 and mid and k:
                        if k>1:pane(f,u,y+.416,size,1.417,.8)
                        continue
                    if front and edge:
                        if stage>=4:f(u,y,.051,cell,p,.151,"#676869","back")
                        deck(f,u,y,cell,.121 if stage>=4 else 0,1.272)
                        continue
                    if front:f(u,y,.023,size,.542,.079,trim,"panel")
                    if end and s<0 and mid and not k:
                        entrance(f,u,cell)
                        continue
                elif number==G:
                    if front and last:
                        f(u,y,.231,cell,p,.491,trim,"brick")
                        v=.477
                    if stage>=4 and front and i==0 and k:
                        deck(f,u,y,cell,0,.931)
                        continue
                    if stage>=4 and front and last:
                        for t in (-1,1):pane(f,u+t*.218*cell,y+.531,cell*.266,1.544,v)
                        continue
                    if front and mid and not k:
                        entrance(f,u,cell)
                        continue
                if stage>=5:
                    if number==E and not k and (front or end):
                        size*=.646
                        f(u,y+.441,.119,size+.186,.094,.314,STONE,"sill")
                    if number==F and front:
                        f(u,y+2.118,.026,size,.825,.081,trim,"panel")
                    if number==B and front and i in (2,bays-3) and changes:
                        f(u,y+.118,.175,.866,.396,.388,WHITE,"condenser")
                        for a in range(4):f(u,y+.15+a*.098,.377,.617,.041,.046,STONE,"louvre")
                        for t in (-1,1):f(u+t*.266,y+.058,.174,.071,.089,.42,DARK,"bracket")
                    elif number!=A:
                        def outer(a,b,c,*args):f(a,b,c+v,*args)
                        alterations(outer,u,y+.011,size,13*i+7*k+s)
                pane(f,u,y+.532,size,1.542,v)

    def elevation(f,L,end,s):
        if stage>=3:return street(f,L,end,s)
        bays=max(2,round(L/{C:3,D:2.22,E:3.01,F:3.71}.get(number,3.55)))
        if number==D:bays=1
        for i in range(bays):
            u=(i+.5-bays/2)*L/bays
            for k in range(n):pane(f,u,base+.563+k*p,min(L/bays*.67,1.56))


    def shopping_end():
        # Tile-derived candidate. Keep the existing origin and use the original
        # OSM dimensions as the procedural control reference, not as the envelope.
        left,right=-10.64*w/W,17.74*w/W
        north,south=-11.63*d/T0,6.42*d/T0
        orange="#e59c41"
        sun="#ebb552"
        dark="#464452"
        beam="#707381"
        sill=base+p
        segments=((0,.318,0),(.318,.626,.135),(.626,1,.297))
        for index,(lo,hi,offset) in enumerate(segments):
            z1,z2=south-(south-north)*hi,south-(south-north)*lo
            x1=left+(right-left)*offset
            L=right-x1
            T=z2-z1
            z=(z1+z2)/2
            x=(x1+right)/2
            inset=min(2.82,L*.176) if index<=1 else .672
            box(x,sill-.239,z,L,h-sill+.239,T,wall)
            box(x+inset*.5,0,z,L-inset,sill-.193,T,dark,"base")
            box(x,sill-.283,z,L+.049,.126,T+.036,beam,"soffit")
            box(x,h,z,L,.22,T,STONE,"deck")
            for side in (-1,1):
                box(x+side*(L/2-.078),h+.171,z,.158,.411,T,CREAM,"coping")
            if index==0:box(x,h+.173,z2-.071,L,.431,.149,WHITE,"coping")
            if index==2:box(x,h+.17,z1+.075,L,.431,.149,WHITE,"coping")
            f=facing(x1,z,-1,True)
            if index==0:
                # Deep shop reveal below the yellow staircase and entrance landing.
                pane(f,.03,.529,T*.739,2.608,-inset)
                f(0,.01,-inset*.5-.255,T+.04,.493,inset-.491,STONE,"landing")
                for m in range(3):
                    f(0,0,-.339+.326*m,T+.042,.496-.153*m,.352,CREAM,"step")
                for t in (-1,1):
                    f(t*T*.451,.48,-inset*.51,.295,sill-.644,inset+.046,beam,"reveal")
                    f(t*T*.463,.466,-.844,.103,.971,.947,dark,"guard")
                f(0,3.073,-1.08,T+.219,.242,3.511,dark,"canopy")
                f(0,3.189,.672,T+.231,.217,.151,orange,"edge")
            else:
                pane(f,0,.189,T*.837,2.685,-inset)
                f(0,.02,-inset+.194,T*.897,.134,.531,STONE,"plinth")
            for k in range(1,n):
                y=base+k*p
                if index==0:
                    spine=.627*T
                    u=.184*T
                    f(u,y,.211,spine,p,.469,sun,"spine")
                    pane(f,u,y+.108,min(.899,T*.129),p-.227,.44)
                    deck(f,-T*.309,y,T*.356,0,1.286)
                else:
                    m=max(2,round(T/3.412))
                    for g in range(m):
                        u=T*((g+.5)/m-.5)
                        if (g+k)%2:
                            f(u,y,.545,T/m-.009,p,1.117,orange if g==0 else dark,"projection")
                            pane(f,u,y+.627,T/m*.639,1.452,1.103)
                        else:deck(f,u,y,T/m-.028,0,1.157)
            # Window boxes on the two orthogonal returns.
            if index>0:
                reach=(right-left)*(offset-segments[index-1][2])
                # The exposed side of the previous (wider) body faces north.
                back=facing(x1-reach/2,z2,-1)
                for k in range(1,n):
                    pane(back,0,base+p*k+.54,min(1.562,reach*.617))
            # Keep the eastern boundary solid, without projecting bays.
            service=facing(right,z,1,True)
            service(0,0,.015,T,.451,.046,STONE,"plinth")
            service(0,h-.201,.034,T,.255,.079,CREAM,"course")
            if index==0:
                # The storefront return starts at the recessed shopfront.
                side=facing(x,south,1)
                count=max(4,round(L/3.24))
                for i in range(count):
                    u=L*((i+.5)/count-.5)
                    pane(side,(L-inset)*((i+.5)/count-.5)+inset*.5,.221,(L-inset)/count*.822,2.638)
                    for k in range(1,n):pane(side,u,base+p*k+.54,min(1.813,L/count*.606))
            if index==2:
                side=facing(x,north,-1)
                count=max(3,round(L/3.25))
                for i in range(count):
                    u=L*((i+.5)/count-.5)
                    pane(side,(L-inset)*((i+.5)/count-.5)+inset*.5,.221,(L-inset)/count*.822,2.638)
                    for k in range(1,n):pane(side,u,base+p*k+.54,min(1.813,L/count*.606))
        box(w*.237,h+.201,-d*.214,w*.206,1.077,d*.319,wall,"core")
        box(w*.237,h+1.23,-d*.214,w*.206+.335,.152,d*.319+.34,STONE,"cap")
        for t in (-1,1):box(w*.267,h+.137,d*.441*t,.752,1.014,.762,trim,"vent")
        # A small pitched skylight mounted above the flat roof.
        plane(w*.079,w*.139,-d*.49,-d*.27,h+.211,.341,"#a4a8ae")
    def mass(x,z,L,T,first,last):
        if stage>=3 and number==C:return shell(x,z,L,T,first,last)
        box(x,0,z,L,h,T,wall)
        box(x,0,z,L+.012,base,T+.029,STONE,"base")
        if number in (A,D,E):plane(x,L+.015,z-T*.5-.132,z+T*.5+.132,h,rise,sheet)
        else:hip(x,z,L,T,h,rise,sheet)
        if stage>=5:roof_detail(x,z,L,T,first,last)
        for t in (-1,1):
            elevation(facing(x,z+t*T/2,t),L,False,t)
            if (first if t<0 else last):
                elevation(facing(x+t*L/2,z,t,True),T,True,t)
    if stage==1:
        count=max(1,round(w/20))
        for j in range(count):
            block((j+.5-count/2)*w/count,0,w/count,d,j,count)
    elif stage==7 and number==A:shopping_end()
    elif number==A:
        for i,(l,r,t) in enumerate(((0,.171,.419),(.171,.348,.774),(.348,1,1.))):
            mass(w*((l+r)/2-.5),d*(1-t)*.5,w*(r-l),t*d,i==0,i==2)
    elif number==C:
        # Keep the inventory origin instead of re-centring an asymmetric plan.
        for i,(l,r,t) in enumerate(((-11.53,-5.21,-4.46),(-5.21,-2.93,-3.5),(-2.93,10.16,-7.77))):
            mass(w*(l+r)/43.38,d*(6.6+t)/28.74,w*(r-l)/21.69,d*(6.6-t)/14.37,i==0,i==2)
    else:mass(0,0,w,d,True,True)
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
    return rows
