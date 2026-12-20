"""Education and sport in Jane Sandanski. Metres relative to inventory origin."""
import math

STREET="Jane Sandanski"
SCHOOL,K1,K2,HALL=179484774,475240711,488874778,179484771
LABELS={SCHOOL:"School",K1:"Kindergarten west",K2:"Kindergarten east",HALL:"Sports hall"}
PLANS={SCHOOL:("osm_179484774",76.06,80.34,2,37.03),
       K1:("osm_475240711",81.37,37.52,2,126.5),
       K2:("osm_488874778",62.69,33.88,2,216.37),
       HALL:("osm_179484771",26.92,30.23,2,37.0)}
EXTRA_VIEWS={HALL:[("osm_179484774",5)]}
VIEWS={SCHOOL:[3,11,4],K1:[0,4,9],K2:[0,4,7],HALL:[0,1,2]}
WHITE="#e9e9df"
MINT="#b1c2a8"
CREAM="#dfdfd1"
STONE="#a9a9a0"
PINE="#647268"
DARK="#4b514a"
GLASS="#637781"



def closeups(num,w,d,n):
    x,z,yaw,roof={SCHOOL:(-21,36.3,0,9),K1:(-25,-16.9,180,-17),
                   K2:(.4,17.6,0,-3),HALL:(8.1,8,0,-4)}[num]
    side=-1 if yaw else 1
    return [[x,2.1,z+side*12,yaw,2,35],
            [x+side*10,3.8,z+side*17,yaw-8,0,37],
            [roof+7,27,19,-21,-48,59],
            [roof-8,22,-23,154,-35,55]]

def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w=W if width is None else width
    d=D if depth is None else depth
    n=N if levels is None else levels
    if not (18<=w<=125 and 18<=d<=110 and 1<=n<=5 and int(n)==n and 0<=changes<=4 and stage in (1,2,3,4,5)):
        raise ValueError("outside family 29 bounds")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    p=3.48
    h=p*n+.48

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
        box(x,0,z,L,h,T,MINT if j%2 else CREAM)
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
    # Orthogonal survey runs. Pair neighbouring intervals exactly so rescaling
    # never opens cracks or creates hidden windows at a party wall.
    raw={
        SCHOOL:[(-51.25,-42,20,36.3),(-42,-16,25.75,36.3),
                (-11,-1.7,-32,25.75),(-1.7,23.7,1.8,19.5),(-18.3,23.7,-44,-32),
                (12.6,23.7,-32,-4),(12.6,17.5,-4,1.8),(12.6,17.5,19.5,25.75),
                (-16,-12,25.75,34.2),(-12,24.71,25.75,36.3)],
        K1:[(-42,-30,-13.6,2.7),(-30,-9.6,-12.4,8.8),(-30,-21,-16.9,-12.4),
            (-16.4,0,12,20.5),(-9.6,22.3,-8,8.8),(-12,-7,8.8,12),
            (22.3,39.4,-14.5,8.8),(25,39.4,8.8,12.9)],
        K2:[(-31.25,-22,-16.3,.44),(-22,-10.4,-16.3,9.1),(-10.4,10,-9,9.1),
            (-7.7,8.5,11.8,17.6),(10,31.4,-9,11),(-5,0,9.1,11.8)],
        HALL:[(-11.3,5.25,-14.3,15.8),(5.25,11,-10.8,8),(11,15.5,-10.8,-.8)]}[number]
    if stage>=5 and number==SCHOOL:
        raw[9:]=[(-12,-7,25.75,36.3),(-7,-4.3,25.75,34.4),(-4.3,24.71,25.75,36.3)]
    parts=[(a*w/W,b*w/W,c*d/D,e*d/D) for a,b,c,e in raw]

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

    def quad(A,B,C,D,color):
        for pt in (A,B,C,A,C,D):mesh['xyz'].extend(pt)
        mesh['colors'].extend((color,color))

    def gable(x,z,L,T,H,end,col,j):
        span,run=(L,T) if end else (T,L)
        rise=min(2.12,span*({SCHOOL:.182,HALL:.112,K1:.105,K2:.138}[number]))
        reach=span/2+.18
        def xyz(u,y,v):return (x-v,y,z+u) if end else (x+u,y,z+v)
        for side in (-1,1):
            l,r=sorted((0,side*reach))
            a,b=-run/2,run/2
            A,B,C,D=[xyz(u,H,v) for u,v in [(a,l),(b,l),(b,r),(a,r)]]
            E,F,G,J=[xyz(u,H+.15+(rise if not v else 0),v) for u,v in [(a,l),(b,l),(b,r),(a,r)]]
            for pts,color in [((E,J,G,F),col),((A,B,C,D),STONE),
                              ((A,E,F,B),WHITE),((D,C,G,J),WHITE),
                              ((A,D,J,E),CREAM),((B,F,G,C),CREAM)]:
                quad(*pts,color)
            X,_,Z=xyz(0,H,side*reach)
            box(X,H,Z,.114 if end else run,.175,run if end else .114,STONE,"fascia")
        box(x,H+rise+.12,z,.13 if end else run,.095,run if end else .13,col,"ridge")

        # Dark rectangular banks on the sun-facing slopes. Construct a slab
        # through the roof skin, then inset modules on its slanted top.
        if stage>=5 and ((number==SCHOOL and j==3) or (number==HALL and j==0)):
            cross=min(reach*.74,5.75)
            bank=min(run*.69,10.4) if end else min(run*.87,21)
            nu,nv=int(bank/1.26),int(cross/.96)
            def module(u,v,du,dv,cap,tint):
                def corners(lift):
                    return [xyz(u+t*du/2,H+.15+rise*(1-abs(v+s*dv/2)/reach)+lift,v+s*dv/2)
                            for t,s in [(-1,-1),(-1,1),(1,1),(1,-1)]]
                base,top=corners(-.012),corners(cap)
                quad(*top,tint)
                for k in range(4):quad(base[k-1],base[k],top[k],top[k-1],DARK)
            for i in range(nu):
                for k in range(nv):
                    if not end and abs(i+.5-nu/2)>nu*.37 and k>nv*.56:continue
                    du,dv=bank/nu,cross/nv
                    u,v=(i+.5-nu/2)*du,(reach*.12+(k+.5)*dv)*(-1 if end else 1)
                    if end and nv>2 and k==nv//2:continue
                    module(u,v,du-.018,dv-.018,.065,"#979c98")
                    module(u,v,du-.072,dv-.074,.079,"#374553")

    def portal(f,u,L):
        tone={SCHOOL:"#4d3e37",K1:"#3e7367",K2:"#845947",HALL:"#576b72"}[number]
        width=min(L*.84,2.7)
        f(u,0,.065,width+.25,2.94,.145,tone,"portal")
        f(u,2.4,.15,width,.38,.07,GLASS,"pane","clear")
        for t in (-1,1):
            f(u+t*width*.25,.16,.15,width*.47,2.13,.065,GLASS,"pane","clear")
            f(u+t*.126,.86,.206,.04,.62,.055,WHITE,"handle")
        f(u,0,.57,width+.35,.115,1.22,STONE,"threshold")
        shade=min(L-.05,3.8)
        f(u,2.95,.85,shade,.17,1.78,tone,"canopy")
        f(u,3.08,.87,shade+.12,.1,1.85,WHITE,"canopy")

    def elevation(f,R,end,s,mid,j,count,H,main):
        primary=(j,s)=={SCHOOL:(1,1),K1:(2,-1),K2:(3,1),HALL:(1,1)}[number] and not end
        secondary=(j,s)=={SCHOOL:(4,-1),K1:(3,1),K2:(0,-1),HALL:(0,-1)}[number] and not end
        bays=max(1,round(R/(4 if number==SCHOOL else 3.2)))
        B=R/bays
        trim={SCHOOL:"#c6bbaa",K1:"#e5b448",K2:"#cb7a4c",HALL:"#b0ada4"}[number]
        f(0,0,.03,R,.35,.08,STONE,"plinth")
        if stage>=5:
            if number==K1 and primary:
                f(0,3.2,1.23,R+.14,.12,2.52,PINE,"canopy")
                f(0,3.26,2.44,R+.19,.16,.18,WHITE,"fascia")
                for t in range(bays+1):
                    f((R-.29)*(t/bays-.5),0,2.26,.105,3.23,.105,PINE,"post")
            if number==K2 and primary:
                f(0,3.16,.47,R,.19,1.02,"#974632","canopy")
                for i in range(bays+1):
                    f((R-.16)*(i/bays-.5),2.88,.42,.094,.3,.88,CREAM,"bracket")
            if main and H>5:
                f(0,H-2.24,.085,R,.21,.23,STONE,"stringcourse")
                if end and s<0 or not end and s>0:
                    f(0,1.04,.04,R*.28,.69,.14,DARK,"vent")
                    for i in range(6):f(0,1.08+i*.108,.134,R*.28,.034,.07,STONE,"louver")
            if number==SCHOOL and j==10 and not end and s>0:
                for k in range(count):pane(f,0,k*p+1.12,min(R*.5,1.18),1.85)
                return
        for i in range(bays):
            u=(i+.5-bays/2)*B
            door=i==(round(.78*(bays-1)) if number==SCHOOL and primary else bays//2) and (primary or secondary)
            if door:portal(f,u,B)
            if main:
                if not door or H>5:pane(f,u,H-2,.78*B,1.3)
                f(u-B*.47,0,.083,.15,H,.195,trim,"pier")
                continue
            for k in range(count):
                if door and k==0:continue
                y=.94+k*p
                L=B*(.883 if number==SCHOOL else .8)
                pane(f,u,y,L,2.1)
                f(u,y+.61,.19,L,.061,.08,WHITE,"transom")
                if L>2.42:
                    for side in (-1,1):f(u+side*L*.25,y,.19,.05,2.1,.07,WHITE,"mullion")
                f(u,y-.13,.14,L+.21,.099,.31,WHITE,"sill")
                if stage>=5 and changes and (j*5+i+3*k)%11<changes:
                    drop=.29+.18*((i+j+k)%3)
                    f(u,y+2.1-drop,.195,L,drop,.09,CREAM,"blind")
                    f(u,y+2.1-drop,.206,L,.044,.104,STONE,"hem")
                if number in (K1,K2):
                    color=(trim,"#769783","#c9785f")[(i+j)%3]
                    f(u,y-.56,.046,L+.16,.43,.1,color,"panel")
            if i:f(u-B/2,0,.085,.18,H,.195,trim,"pier")
        if stage>=5 and number==K2 and end and R>4:
            f(0,H-.22,.08,R,.205,.18,"#995044","fascia")
        if number==SCHOOL:
            for k in range(1,count):f(0,p*k,.061,R,.3,.16,trim,"stringcourse")

    def section(j,a,b,c,e):
        x,z,L,T=(a+b)/2,(c+e)/2,b-a,e-c
        low=j in {SCHOOL:(0,1),K1:(0,2,3,5,7),K2:(3,5),HALL:(1,2)}[number]
        count=max(1,n-int(low))
        H=count*p+.48
        main=number==HALL and j==0
        wall={SCHOOL:"#a2563d",K1:MINT if low else CREAM,K2:"#e6d4ad",HALL:"#b57d5e"}[number]
        box(x,0,z,L,H,T,wall)
        if stage==2:box(x,H,z,L,.22,T,STONE,"cap")
        else:
            end=j in {SCHOOL:(0,2,5,6,7),K1:(2,5),K2:(5,),HALL:(0,1,2)}[number]
            col={SCHOOL:"#d8d8d0",K1:"#bdbdb7" if j>=6 else "#dddacf",
                 K2:"#ae5746",HALL:"#dedbd0"}[number]
            fields=3 if (number,j)==(K1,4) else 2 if (number,j)==(K2,4) else 1
            for i in range(fields):
                gable(x+L*((i+.5)/fields-.5),z,L/fields,T,H+.12*(i%2),end,col,j)
                if i%2:box(x+L*((i+.5)/fields-.5),H,z,L/fields,.12,T,wall)
        for f,R,end,s,mid in facades(j):
            if R<2.2:continue
            if stage>=4:
                elevation(f,R,end,s,mid,j,count,H,main)
                continue
            bays=max(1,round(R/(4 if number==SCHOOL else 3.2)))
            B=R/bays
            for i in range(bays):
                u=(i+.5-bays/2)*B
                if main:pane(f,u,H-2,.67*B,1.3)
                else:
                    for k in range(count):pane(f,u,1.1+k*p,.76*B,1.9)

    if stage==1:
        count=max(1,round(w/20))
        for j in range(count):
            block((j+.5-count/2)*w/count,0,w/count,d,j,count)
    else:
        for j,part in enumerate(parts):section(j,*part)
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
    return rows
