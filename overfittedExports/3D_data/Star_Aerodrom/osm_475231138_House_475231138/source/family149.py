"""Star Aerodrom, mixed-height sites. Inventory centres in metres."""
import math

STREET="Star Aerodrom"
A,B,C,D,E,F,G=284742330,284742329,475231135,475231136,475231138,638016422,958633144
LABELS={A:"Venijamin Macukovski 16",B:"Venijamin Macukovski 14",C:"Apartment 475231135",D:"House 475231136",E:"House 475231138",F:"House 638016422",G:"Venijamin Macukovski 34 (958633144)"}
PLANS={A:("osm_284742330",17.54,12.75,2,30.25),
       B:("osm_284742329",17.96,11.57,2,32.63),
       C:("osm_475231135",16.74,11.36,6,31.21),
       D:("osm_475231136",12.8,12.85,2,32.14),
       E:("osm_475231138",12.96,15.48,2,32.2),
       F:("osm_638016422",12.8,10.89,2,32.54),
       G:("osm_958633144",44.47,16.9,8,-58.8)}
LIMITS={A:((12,34),(10,24),(2,6)),B:((13,35),(9,23),(2,6)),
        C:((13,34),(9,22),(4,15)),D:((10,26),(9,23),(2,6)),
        E:((10,26),(12,29),(2,6)),F:((10,25),(8,21),(2,6)),
        G:((24,80),(13,32),(5,16))}
VIEWS={A:[1,2,0],B:[5,1,2],C:[0,5,2],D:[1,2,5],E:[3,5,2],F:[3,7,0],G:[0,1,4]}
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
        raise ValueError("outside family 149 bounds")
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



    wall={A:"#e2dbce",B:"#efe6d6",C:"#f1eada",D:"#c8a479",E:"#b79a69",
          F:"#e2d3b9",G:"#d7d9de"}[number]
    trim={A:"#b98578",B:"#905854",C:"#b04538",D:"#896051",E:"#7b5849",
          F:"#b8874f",G:"#818692"}[number]
    sheet={A:"#ae7361",B:"#ac6d5a",C:"#e5ded4",D:"#a56652",E:"#ae7058",
           F:"#a76552",G:"#b6b7b9"}[number]
    rise=min(2.84,d*{A:.158,B:.202,C:.019,D:.165,E:.156,F:.178,G:.095}[number])
    base=.82
    if number==C and stage>=2:
        n-=1
        base=1.36
        h=base+p*n

    def roof():
        if stage>=5 and number==G:
            count=max(1,round(w/22))
            for j in range(count):hip(w*((j+.5)/count-.5),0,w/count-.48,d,h,rise,sheet)
        elif number==C:plane(0,w+.57,-d*.5-.34,d*.5+.34,h,rise,sheet)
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
        guard=WHITE if number in (C,F,G) else wall
        if stage>=5 and number==C:grille(f,u,y+.19,L,v+dep-.064)
        else:f(u,y+.18,v+dep-.064,L,.866,.119,guard,"parapet")
        if stage>=5 and number==G:
            f(u,y+.263,v+dep-.014,L*.911,.624,.086,"#8294a0","panel")
            if changes and int((u+2*y)*3)%11<changes:
                pane(f,u,y+1.11,L-.206,1.654,v+dep-.132)
                f(u,y+2.803,v+dep*.5,L,.101,dep+.11,WHITE,"hood")
                for t in (-1,1):f(u+t*(L/2-.063),y+1.039,v+dep*.5,.087,1.831,dep,wall,"jamb")
        if stage>=5 and number==C and y>h-p-.1:
            f(u,y+2.589,.854,L,.142,1.823,"#c28e55","shade")
        for t in (-1,1):
            f(u+t*(L/2-.063),y+.18,v+dep*.5,.12,.87,dep,guard,"side")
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


    def raised_entry(f,L):
        f(0,0,.25,2*L,base+p,.549,trim,"reveal")
        pane(f,0,base,2.035,2.42,.549)
        f(0,0,.956,2.651,base,1.97,STONE,"landing")
        for i in range(8):
            f(0,0,2.083+i*.295,2.651,base*(8-i)/9,.317,CREAM,"step")
            for t in (-1,1):
                f(t*1.301,0,2.083+i*.295,.127,base*(8-i)/9+.932,.316,WHITE,"side")


    def roof_detail():
        if number==C:
            for t in (-1,1):
                box(0,h-.02,t*d/2,w+.28,.599,.221,WHITE,"parapet")
                box(t*w/2,h-.02,0,.219,.599,d,WHITE,"parapet")
            box(-w*.058,h,0,w*.194,1.14,d*.31,wall,"lift")
            box(-w*.058,h+1.12,0,w*.194+.35,.174,d*.31+.31,STONE,"cap")
            return
        if number==G:
            count=max(1,round(w/22))
            for j in range(count):
                x=w*((j+.5)/count-.5)
                for i in range(-2,3):
                    a=x+i*(w/count)*.171
                    box(a,h-.093,.012,.321,rise+.648,.412,STONE,"vent")
                    box(a,h+rise+.534,.012,.412,.101,.515,DARK,"cap")
                for t in (-1,1):
                    box(x,h-.14,t*(d/2+.486),w/count,.193,1.16,WHITE,"eave")
            return
        if number==A:
            # Warm lane-facing tiles, paler replacement sheets on the garden face.
            a=w/2+.24
            b=d/2+.24
            r=a-min(d*.34,w*.22)
            quad((-a,h+.179,b),(a,h+.179,b),(r,h+.179+rise,0),(-r,h+.179+rise,0),"#b9aaa0")
        if number==B:dormer(-w*.242,1,3.126,d*.5,d)
        for t in ((-1,1) if number in (A,B,D) else (-1,)):
            x=w*.189*t
            box(x,h-.15,-d*.074,.53,rise+.833,.59,trim,"chimney")
            box(x,h+rise+.673,-d*.074,.68,.118,.697,DARK,"cap")
        for t in (-1,1):
            f=facing(0,t*d/2,t)
            f(0,h-.082,.218,w+.59,.126,.173,trim,"gutter")
            u=w*(.274 if number==B else .481)*t
            f(u,.164,.099,.098,h-.171,.227,trim,"drain")

    def grille(f,u,y,L,v):
        # Alternating upright and inset cross pieces approximate the pierced guards.
        m=max(3,round(L/.294))
        a=L/m
        for j in range(m):
            x=u+a*(j+.5-m/2)
            f(x,y,v,.047,.849,.076,CREAM,"picket")
            for t in (-1,1):
                f(x,y+.397+t*(.171 if j%2 else .072),v,a+.016,.041,.093,WHITE,"link")
        for z in (0,.832):f(u,y+z,v,L,.042,.083,WHITE,"rail")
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

    def street(f,L,end,s):
        front=not end and s==(-1 if number in (A,B) else 1)
        bays=max(2,round(L/3.73))
        if front:
            bays=2*max(1,round((L-3.45)/8.42))+1
            if number==C:bays=2*max(3,round(L/5.62))
        if stage>=4 and front:
            if number==B:dormer(.056*w,-1,min(w*.286,5.1),-.5*d,d)
            if number==C:
                f(0,h-.138,.383,2*L/bays,.623,.796,trim,"crown")
            if number in (D,E):
                u=L*(.5-.5/bays)
                for t in (-1,1):
                    f(u+t*L*.467/bays,p+base,.607,.152,h-p-base,1.281,wall,"cheek")
                f(u,h-.05,.686,L/bays+.22,.167,1.463,trim,"eaves")
            if number==F:
                f(0,0,.099,L,.653,.23,"#8a806f","plinth")
        if number==G:
            modules=max(1,round(L/22)) if not end else 1
            group=7 if not end else 5
            bays=group*modules
        cell=L/bays
        for i in range(bays):
            mid=i==bays//2
            edge=i in (0,bays-1)
            u=cell*(i+.5-bays/2)
            for k in range(n):
                y=base+k*p
                size=min(2.16,cell*.6)
                v=0
                if number==G:
                    pos=i%group
                    if k==0:
                        if not end and pos==3:entrance(f,u,cell)
                        else:pane(f,u,.27,cell*.812,2.52)
                        continue
                    if (end and pos==2) or (not end and pos in (1,4,5)):
                        deck(f,u,y,cell-.021,0,1.173)
                        continue
                    v=.056 if stage>=4 and k==n-1 else .878
                    f(u,y,v*.5,cell,p,v+.014,wall,"bay")
                if front:
                    if number==C:
                        centre=i in (bays//2-1,bays//2)
                        if centre and k==0:
                            if mid:
                                if stage>=4:raised_entry(f,cell)
                                else:entrance(f,0,cell*1.41)
                            continue
                        if edge and k:
                            deck(f,u,y,cell,0,1.192)
                            continue
                        v=.636 if centre else .137
                        f(u,y,v*.5,cell,p,v+.011,trim if k<n-1 or centre else wall,"bay")
                    else:
                        door=i==0 if number in (D,E) else mid
                        if door and not k:
                            if stage>=4 and number in (A,F):
                                f(u,0,.079,cell,base+p,.181,"#e1c7bb" if number==A else wall,"portal")
                                f(u,.107,.194,1.641,2.363,.1,"#904a33","door")
                                for j in range(3):pane(f,u+(.346 if stage>=5 and number==A else -.346),.733+j*.531,.583,.412,.245)
                                f(u,.01,.301,1.971,.118,.63,STONE,"step")
                            else:entrance(f,u,min(cell,3.349))
                            continue
                        if door and number in (A,F):
                            f(u,y-.175,.088,cell,p+.175,.197,"#dcc2ae" if number==A else wall,"stair")
                            pane(f,u,y-.081,cell*.519,2.61,.189)
                            if stage>=4:
                                for j in range(1,8 if number==A else 4):
                                    f(u,y-.081+2.61*j/(8 if number==A else 4),.368,cell*.519,.052,.064,CREAM,"grid")
                                for t in (-1,1):f(u+t*cell*.087,y-.081,.366,.04,2.61,.069,CREAM,"grid")
                            continue
                        if number==A:
                            size=min(2.53,cell*.797) if k else cell*.302
                        if number==B and i==bays//2+1:size*=.603
                        if number in (D,E) and i==bays-1 and k:
                            deck(f,u,y,cell*.96,0,1.181)
                            continue
                        if number==F:
                            v=.137
                            f(u,y,v/2,cell*.655,p,v+.01,trim,"panel")
                if stage>=4 and number==G and k==n-1:
                    f(u,y-.115,.45,cell,.174,1.016,trim,"setback")
                    f(u,y+.114,.907,cell,.739,.083,"#859599","panel")
                    for t in (-1,1):f(u+t*(cell*.5-.072),y,.89,.059,.91,.086,trim,"bar")
                if stage>=4 and number==E and end and s<0 and i==1 and k:
                    deck(f,u,y,cell*.91,0,.885)
                    continue
                if stage>=5:
                    if number==C and front and centre:
                        pane(f,u,y+.159,size,2.136,v)
                        f(u,y+.109,v+.141,size+.164,.091,.391,WHITE,"sill")
                        grille(f,u,y+.177,size+.156,v+.303)
                        continue
                    if number==F and front:
                        for t in (-1,1):f(u+t*size*.167,y+.58,v+.179,.044,1.47,.062,WHITE,"divider")
                    if number==A and front and k:
                        f(u,y+.561,.038,cell*.906,1.522,.089,"#94a9a7","infill")
                        v=.082
                    def flush(a,b,c,*args):f(a,b,c+v,*args)
                    alterations(flush,u,y+.036,size,i*13+k*7+s+2*int(end))
                pane(f,u,y+.58,size,1.47,v)

    def elevation(f,L,end,s):
        if stage>=3:return street(f,L,end,s)
        bays=max(2,round(L/{C:3,D:4.15,E:4.75,F:4.18}.get(number,3.55)))
        if number==C and s>0 and not end:f(0,base,.043,L,h-base,.102,trim,"finish")
        for i in range(bays):
            u=(i+.5-bays/2)*L/bays
            for k in range(n):pane(f,u,base+.51+k*p,1.58,v=.094 if number==C and s>0 and not end else 0)
    if stage==1:
        count=max(1,round(w/20))
        for j in range(count):
            block((j+.5-count/2)*w/count,0,w/count,d,j,count)
    else:
        box(0,0,0,w,h,d,wall)
        box(0,0,0,w+.06,base,d+.06,STONE,"base")
        roof()
        if stage>=5:roof_detail()
        for t in (-1,1):
            elevation(facing(0,t*d/2,t),w,False,t)
            elevation(facing(t*w/2,0,t,True),d,True,t)
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
    return rows
