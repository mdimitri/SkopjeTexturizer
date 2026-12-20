"""Star Aerodrom, mixed-height sites. Inventory centres in metres."""
import math

STREET="Star Aerodrom"
A,B,C,D,E,F,G,J=38002604,1115010659,1451081683,1451081684,284663594,284928808,35541953,958633143
LABELS={A:"Vladimir Komarov 10",B:"Below-grade entrance 1115010659",C:"Garage row 1451081683",
        D:"Garage row 1451081684",E:"Treta Makedonska Brigada 29",F:"Simeon Kavrakirov 2",
        G:"Vladimir Komarov 13",J:"Venijamin Macukovski 34"}
PLANS={A:("osm_38002604",21.09,19.25,12,-48.48),
       B:("osm_1115010659",21.47,19.69,1,-49.97),
       C:("osm_1451081683",49.1,6.65,1,41.84),
       D:("osm_1451081684",45.93,7.29,1,40.73),
       E:("osm_284663594",22.2,14.4,6,31.39),
       F:("osm_284928808",22.26,14.82,3,31.25),
       G:("osm_35541953",20.35,17.31,12,-48.83),
       J:("osm_958633143",52.85,18.64,8,-59.09)}
LIMITS={A:((16,42),(14,37),(6,20)),B:((18,42),(15,32),(1,1)),
        C:((16,77),(5.5,10),(1,1)),D:((16,77),(5.5,10),(1,1)),
        E:((17,49),(11,27),(4,14)),F:((17,49),(11,27),(2,8)),
        G:((16,42),(14,37),(6,20)),J:((25,87),(14,39),(5,17))}
VIEWS={A:[10,3,0],B:[1,3,2],C:[0,8,7],D:[6,0,4],E:[4,6,1],F:[1,9,2],
       G:[4,0,3],J:[2,5,6]}
WHITE="#e9e9df"
MINT="#b1c2a8"
CREAM="#dfdfd1"
STONE="#a9a9a0"
PINE="#647268"
DARK="#4b514a"
GLASS="#637781"



def closeups(num,w,d,n):
    if num==B:
        return [[-10,-.18,5,90,-7,57],[-7,-.65,5,90,-7,62],
                [-17,10,8,79,-34,61],[-5,13,16,24,-44,55]]
    sign=-1 if num in (C,J) else 1
    yaw=180 if sign<0 else 0
    return [[0,2.1,sign*(d*.5+11),yaw,2,34],
            [3,2.9*n*.65,sign*(d*.5+14),yaw-12*sign,0,38],
            [9,2.95*n+22,16,-29,-50,55],
            [-10,2.95*n+12,-16,149,-32,45]]

def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,T0,N,_=PLANS[number]
    w=W if width is None else width
    d=T0 if depth is None else depth
    n=N if levels is None else levels
    if not (all(lo<=value<=hi for (lo,hi),value in zip(LIMITS[number],(w,d,n))) and
            int(n)==n and 0<=changes<=4 and stage in (1,2,3,4,5)):
        raise ValueError("outside family 140 bounds")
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
        if number in (B,C,D):return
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



    wall={A:"#afa391",B:"#b9ad97",C:"#dfdbca",D:"#beb7a6",E:"#e5c4aa",F:"#dccdaa",G:"#b8a790",J:"#cccbd0"}[number]
    trim={A:"#827869",B:"#887963",C:"#938271",D:"#857264",E:"#b47a61",F:"#977655",G:"#867864",J:"#8b96a2"}[number]
    sheet={A:"#565351",B:"#878c6c",C:"#a39e94",D:"#99958b",E:"#934c4a",F:"#755858",G:"#b5b4ac",J:"#c6c3be"}[number]
    rise=min(2.84,d*{A:.018,B:.013,C:.043,D:.037,E:.139,F:.132,G:.021,J:.136}[number])

    def ramp():
        # Local positive X runs down the approach into the landscaped slab.
        a,b,c=-11.34*w/W,1.64*w/W,10.13*w/W
        m,q,r=-6.91*d/T0,-10.95*d/T0,8.74*d/T0

        if stage>=3:
            width=min(6.76,d*.352)
            z0,z1=r-width-.42,r-.42
            run=b-a
            slope=-3.02/run
            box((a+b)/2,-3.412,(m+z0)/2,run,3.682,z0-m,wall,"concrete")
            box((a+b)/2,-3.412,z1+.21,run,3.682,.42,wall,"retaining")
            box((b+c)/2,-3.412,(q+r)/2,c-b,3.682,r-q,wall,"concrete")
            plane((a+b)/2,run,m,z0,.27,rise,sheet)
            plane((b+c)/2,c-b,q,r,.27,rise,sheet)
            quad((a,.04,z0),(a,.04,z1),(b,-2.98,z1),(b,-2.98,z0),STONE)
            f=facing(b,(z0+z1)/2,-1,True)
            f(0,-2.98,.034,width,2.669,.114,"#242323","portal")
            f(0,-.34,.154,width+.158,.532,.361,wall,"lintel")
            if stage>=4:
                for t in (-1,1):
                    f(t*width*.497,-2.962,.224,.186,2.677,.372,trim,"jamb")
                    f(t*width*.256,-2.849,.166,.092,2.569,.154,trim,"post")
                f(0,-1.685,.166,width,.099,.156,trim,"rail")
                for z in (z0-.169,z1+.171):
                    box((a+b)/2,.252,z,run,.469,.358,wall,"kerb")
                box((b+c)/2,.211,r-.161,c-b,.472,.345,wall,"kerb")

            if stage>=5:
                quad((a,.04,z1),(a,.04,z0),(a,-3.412,z0),(a,-3.412,z1),wall)
                quad((a,-3.412,z1),(a,-3.412,z0),(b,-3.412,z0),(b,-3.412,z1),STONE)
                for i in range(1,round(run/.427)):
                    x=a+run*i/round(run/.427)
                    y=.04+slope*(x-a)
                    box(x,y-.025,(z0+z1)/2,.046,.039,width,trim,"joint")
                for t in (-1,1):
                    f(t*width*.433,-2.889,.532,.084,.815,.156,"#963e34","barrier post")
                    for i in range(1,8):
                        f(t*(i-.5)*width*.061,-2.156,.521,width*.062,.082,.114,
                          WHITE if i%2 else "#af453f","barrier")
                for i in range(3):
                    x=a+run*(.193+i*.289)
                    z=(m+z0)/2
                    box(x,.238,z,1.66,.814,1.56,wall,"vent")
                    box(x,1.046,z,1.831,.115,1.738,STONE,"hood")
                    for k in range(4):box(x,.671+.091*k,z+.774,1.426,.049,.107,DARK,"vent slot")
            return
        box((a+b)/2,-3.412,(m+r)/2,b-a,3.682,r-m,wall,"concrete")
        box((b+c)/2,-3.412,(q+r)/2,c-b,3.682,r-q,wall,"concrete")
        plane((a+b)/2,b-a,m,r,.27,rise,sheet)
        plane((b+c)/2,c-b,q,r,.27,rise,sheet)

    def garage():
        height=2.631 if number==C else 2.741
        box(0,0,0,w,height,d,wall)
        plane(0,w+.352,(-1 if number==C else 1)*(d/2+.299),
              (1 if number==C else -1)*(d/2+.299),height,rise,sheet)


        if stage>=3:
            lane=-1 if number==C else 1
            f=facing(0,lane*d/2,lane)
            count=round(w/(3.18 if number==C else 3.31))
            step=w/count
            for i in range(count):
                u=(i+.5-count/2)*step
                f(u,.016,.047,step-.283,2.288,.114,trim,"door")
                for t in (-1,1):
                    f(u+t*(step/2-.117),0,.072,.191,height,.169,wall,"jamb")



            if stage>=4:
                rear=facing(0,-lane*d/2,-lane)
                for i in range(count):
                    u=(i+.5-count/2)*step
                    for t in (-1,1):
                        a=u+t*.485
                        rear(a,1.857,.011,.401,.309,.062,"#403e36","vent")
                        for m in (-1,0,1):rear(a+.103*m,1.849,.047,.034,.331,.056,wall,"grille")
                        rear(a,1.986,.046,.414,.034,.058,wall,"grille")
                    f(u,.037,.122,.048,2.236,.051,DARK,"seam")
                    f(u+.153,1.087,.147,.165,.053,.117,DARK,"latch")


            if stage>=5:
                colours=("#b3aa96","#96867b","#a69f95","#746553","#935441")
                for i in range(count):
                    u=(i+.5-count/2)*step
                    paint=colours[(i*i+3*i+int(lane)+number)%len(colours)]
                    for t in (-1,1):
                        f(u+t*step*.224,.093,.109,step*.389,2.156,.047,paint,"leaf")
                        for y in (.378,1.903):
                            f(u+t*(step/2-.229),y,.156,.284,.064,.073,DARK,"hinge")
                    if i%4==0:
                        rear(u,0,.066,.136,height,.168,trim,"drain")
                for t in (-1,1):
                    box(t*(w/2+.033),height-.117,0,.086,.374,d+.597,trim,"barge")
                for i in range(1,count):
                    x=-w/2+i*step
                    z0,z1=-lane*(d/2+.296),lane*(d/2+.296)
                    y=height+.181
                    a,b=(z0,z1) if lane>0 else (z1,z0)
                    ya,yb=(y,y+rise) if lane>0 else (y+rise,y)
                    quad((x-.037,ya,a),(x-.037,yb,b),
                         (x+.037,yb,b),(x+.037,ya,a),trim)
                    for t in (-1,1):
                        u=x+t*.037
                        quad((u,ya-.063,a),(u,yb-.063,b),(u,yb,b),(u,ya,a),trim)

    def advanced_roof():
        if number in (A,G):
            outer=w+2.644
            plane(0,outer,-d/2-1.318,d/2+1.318,h,rise,sheet)
            for s in (-1,1):
                box(0,h-.149,s*(d/2+1.244),outer,rise+.438,.191,wall,"coping")
                box(s*(w/2+1.244),h-.15,0,.187,rise+.439,d+2.655,wall,"coping")
            x,z=(.118*w,-.19*d) if number==A else (.113*w,-.081*d)
            box(x,h,z,w*.189,rise+1.466,d*.367,wall,"stair")
            box(x,h+rise+1.447,z,w*.189+.472,.207,d*.367+.437,STONE,"cap")
        elif number==E:
            for t in (-1,1):
                plane(-.51,w+1.337,0,t*(d*.5+1.29),h,rise,sheet)
            box(w*.336,h,-d*.219,w*.214,rise+.533,d*.436,wall,"roof head")
            box(w*.336,h+rise+.514,-d*.219,w*.214+.217,.201,d*.436+.179,DARK,"cap")
        elif number==F:
            for t in (-1,1):plane(0,w+2.51,0,t*(d*.5+1.284),h,rise,sheet)
            box(0,h,-d*.214,w*.162,rise+.472,d*.57,wall,"access")
            box(0,h+rise+.45,-d*.214,w*.162+.294,.196,d*.57+.291,trim,"fascia")
        else:
            hip(0,0,w+2.06,d+2.28,h,rise,sheet)
            count=max(1,round(w/25))
            for i in range(count):
                x=(i+.5-count/2)*w/count
                for t in (-1,1):
                    box(x,h,t*(d/2+.451),w/count*.412,.554,1.437,wall,"screen")
                for t in (-3,-1,1,3):
                    box(x+t*w/count*.089,h,.617,.453,rise+.473,.434,STONE,"stack")


    def residential():
        box(0,0,0,w,h,d,wall)
        if stage>=5:roof_detail()
        if stage>=4:advanced_roof()
        elif number in (E,F):
            for t in (-1,1):plane(0,w+.52,0,t*(d*.5+.322),h,rise,sheet)
        elif number==J:hip(0,0,w,d,h,rise,sheet)
        else:plane(0,w+.37,-d/2-.238,d/2+.24,h,rise,sheet)
        for t in (-1,1):
            elevation(facing(0,t*d/2,t),w,False,t)
            elevation(facing(t*w/2,0,t,True),d,True,t)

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


    def alterations(f,u,y,size,key):
        if not changes:return
        if key%11<changes*2:
            drop=.152+.198*(key%7)
            f(u,y+2.037-drop,.181,size+.068,drop,.071,CREAM,"blind")
            f(u,y+2.018-drop,.208,size+.084,.038,.057,STONE,"hem")
        if key%17<changes and number!=J:
            f(u,y+.104,.182,.765,.437,.384,WHITE,"condenser")
            for t in (-1,1):f(u+t*.254,y+.028,.177,.065,.09,.423,DARK,"bracket")
            for i in range(4):f(u,y+.155+i*.102,.371,.523,.036,.055,STONE,"grille")


    def roof_detail():
        if number in (A,G):
            for t in (-1,1):
                for i in (-1,1):
                    box(t*w*.309,h,i*d*.249,.689,1.062,.674,trim,"stack")
                    box(t*w*.309,h+1.049,i*d*.249,.766,.121,.762,DARK,"cap")
        elif number in (E,F):
            for t in (-1,1):
                x=w*t*.233
                box(x,h,.729,.593,rise+.643,.557,wall,"flue")
                box(x,h+rise+.622,.729,.729,.121,.722,trim,"cap")
        elif number==J:
            for t in (-1,1):
                box(0,h-.081,t*(d/2+1.278),w+2.439,.238,.222,trim,"gutter")

    def terrace(f,u,y,L,v,dep):
        k=round((y-.71)/p)
        variant=(math.floor(u*1.713)+k*5+number)%11
        if number in (A,G):
            for i in range(1,14):
                f(u+(i/14-.5)*L,y+.234,v+dep-.064,.037,.816,.046,DARK,"picket")
            return True
        if number==J:
            f(u,y+.271,v+dep-.021,L-.067,.716,.058,"#8495a0","panel")
        if changes and variant<changes+(2 if number==E else 0):
            pane(f,u,y+1.156,L-.187,1.486,v+dep-.094)
            for t in (-1,1):
                f(u+t*(L/2-.05),y+1.066,v+dep*.5,.089,1.639,dep,wall,"enclosure")
            f(u,y+2.702,v+dep*.5,L,.107,dep+.083,wall,"hood")
        elif number in (E,J) and variant%4==1:
            f(u,y+2.504,v+dep*.585,L,.094,dep*1.235,
              "#9c4a42" if number==E else "#536a83","shade")
        return False

    def deck(f,u,y,L,v,dep):
        f(u,y,v+dep*.5,L,.192,dep+.038,STONE,"slab")
        guard=WHITE if number in (E,F,J) else wall
        opened=stage>=5 and terrace(f,u,y,L,v,dep)
        f(u,y+.18,v+dep-.064,L,.085 if opened else .866,.119,guard,"parapet")
        for t in (-1,1):
            f(u+t*(L/2-.063),y+.18,v+dep*.5,.12,.87,dep,guard,"side")
        f(u,y+1.043,v+dep-.064,L,.067,.141,trim,"rail")
        pane(f,u,y+.224,L*.759,2.273,v)


    def street(f,L,end,s):
        if number==E and end and s>0:return
        if number==E and end:
            f(0,3.42,.372,L*.447,h-3.42,.77,wall,"bay")
            for k in range(1,n):
                for t in (-1,1):pane(f,t*L*.085,1.39+p*k,.938,1.217,.752)
            pane(f,-L*.337,.437,2.182,1.818)
            return
        module={A:5,G:5,E:9,F:5,J:8}[number]
        count=1 if end else max(1,round(L/(26 if number in (E,J) else 21)))
        if end and number==J:module=5
        step=L/(module*count)
        for i in range(count*module):
            pos=i%module
            u=(i+.5-count*module/2)*step
            if number in (A,G):
                if pos==2:
                    if s>0 and not end:
                        entrance(f,u,min(step*.942,3.15))
                        for k in range(1,n):deck(f,u,.731+k*p,step*.94,0,.81)
                    else:
                        for k in range(n):pane(f,u,1.248+k*p,1.252)
                else:
                    f(u,0,.508,step,h,1.037,wall)
                    for k in range(n):
                        size=min(step*.674,3.126)
                        pane(f,u,1.341+k*p,size if stage>=5 else step*.674,1.296,1.017)
                        if stage>=5:
                            def front(a,b,c,*args):f(a,b,c+1.017,*args)
                            front(u,1.203+k*p,.149,size+.346,.116,.417,trim,"sill")
                            front(u+step*.459,.61+k*p,.067,.196,p,.184,trim,"pier")
                            alterations(front,u,.628+k*p,size,13*i+7*k+s)
                continue
            if number==F and not end and pos==2:
                entrance(f,u,min(2.373,step*.917))
                for k in range(1,n):
                    pane(f,u,.476+k*p,step*.66,p-.13)
                    if stage>=5:
                        for m in (1,2):f(u,.476+k*p+p*m/3,.192,step*.694,.059,.067,DARK,"transom")
                continue
            for k in range(n):
                y=.71+p*k
                if k==0 and number in (E,J):
                    if pos==module//2:entrance(f,u,min(2.32,step*.898))
                    else:
                        pane(f,u,.201,step*.829,2.433)
                        if stage>=5:
                            accent=("#933b3c","#455770","#757776")[(i//3)%3] if number==J else trim
                            f(u,2.734,.231,step,.319,.561,accent,"fascia")
                            f(u+step*.451,0,.211,.226,2.761,.461,accent,"pilaster")
                    continue
                terrace={E:pos in (2,3,4,7),F:pos==3,J:pos in (1,4,5)}[number]
                if terrace and k>0:
                    deck(f,u,y,step*.931,0,1.146)
                else:
                    v=1.054 if number in (J,E) and k else 0
                    if v:f(u,y-.185,v/2,step,p,v,wall)
                    size=min(step*.592,1.879)
                    pane(f,u,y+.547,size,1.484,v)
                    if stage>=5:
                        def outer(a,b,c,*args):f(a,b,c+v,*args)
                        alterations(outer,u,y,size,13*i+7*k+s)
                        if number==J and pos in (2,3,6):
                            outer(u,y+.474,.323,size+.268,.093,.721,trim,"basket")
                            for m in range(5):outer(u,y+.553+m*.147,.637,size+.241,.056,.059,trim,"bar")
                            for t in (-1,1):outer(u+t*(size*.5+.106),y+.551,.329,.062,.676,.671,trim,"return")
                        if number==E:
                            outer(u+step*.456,y-.165,.034,.114,p,.143,trim,"rib")

    def elevation(f,L,end,s):
        if stage>=3:return street(f,L,end,s)
        if end and number==E and s>0:return
        bays=5 if number in (A,G) else max(2,round(L/3.3))
        for i in range(bays):
            u=(i+.5-bays/2)*L/bays
            for k in range(n):pane(f,u,1.31+k*p,1.77)
    if stage==1:
        count=max(1,round(w/20))
        for j in range(count):
            block((j+.5-count/2)*w/count,0,w/count,d,j,count)
    elif number==B:ramp()
    elif number in (C,D):garage()
    else:residential()
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
    return rows
