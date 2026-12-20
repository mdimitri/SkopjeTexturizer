"""Star Aerodrom, Venijamin Macukovski residential sites. Inventory centres in metres."""
import math

STREET="Venijamin Macukovski"
A,B,C,D,E,F=284663562,236534582,284663566,284663568,236534581,284663563
LABELS={num:f"{STREET} {addr}" for num,addr in zip((A,B,C,D,E,F),(28,20,1,5,22,26))}
PLANS={A:("osm_284663562",54.74,17.05,6,-57.82),
       B:("osm_236534582",60.0,22.58,6,-58.85),
       C:("osm_284663566",69.46,19.12,7,-58.6),
       D:("osm_284663568",67.07,17.75,7,-58.48),
       E:("osm_236534581",49.02,20.07,6,-58.62),
       F:("osm_284663563",54.84,16.32,5,-57.88)}
VIEWS={A:[0,2,6],B:[6,9,3],C:[3,15,0],D:[15,4,0],E:[7,1,10],F:[9,11,10]}
LIMITS={num:((20,125),(14,36),(4,18)) for num in PLANS}
WHITE="#e9e9df"
MINT="#b1c2a8"
CREAM="#dfdfd1"
STONE="#a9a9a0"
PINE="#647268"
DARK="#4b514a"
GLASS="#637781"



def closeups(num,w,d,n):
    side=1 if num in (C,D) else -1
    yaw=0 if side>0 else 180
    x={A:0,B:0,C:-w*.25,D:-w*.37,E:-w*.25,F:0}[num]
    h=n*2.96
    return [[x,2.1,side*(d/2+13),yaw,4,36],
            [x+4*side,h*.59,side*(d/2+15),yaw-10,0,45],
            [-9,h+15,19,23,-34,57],[9,h+11,-18,-157,-26,45]]

def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,T0,N,_=PLANS[number]
    w=W if width is None else width
    d=T0 if depth is None else depth
    n=N if levels is None else levels
    if not (all(lo<=value<=hi for (lo,hi),value in zip(LIMITS[number],(w,d,n))) and
            int(n)==n and 0<=changes<=4 and stage in (1,2,3,4,5)):
        raise ValueError("outside family 104 bounds")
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
    wall={A:"#b55b40",B:"#f0e2c8",C:"#e6ddcd",D:"#e6e2dd",E:"#e5c4a4",F:"#dec086"}[number]
    trim={A:"#cf9978",B:"#c48770",C:"#aa8767",D:"#a18795",E:"#bc8974",F:"#c9a166"}[number]
    sheet={A:"#557576",B:"#a45850",C:"#606368",D:"#c9c7bc",E:"#995350",F:"#636363"}[number]
    old=number in (A,B,E,F)
    inset=.97 if old else .29
    lower=2 if old else 1
    count=max(1,round(w/{A:18.25,B:20,C:34,D:33,E:24.51,F:18.3}[number]))
    span=w/count
    # Lower walls are inset, including at the short ends.
    def retreat(k):return inset if k<lower else 0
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


    rise=min(2.94,d*{A:.134,B:.119,C:.075,D:.098,E:.129,F:.097}[number])
    def dormer(x,s,L):
        z=s*(d/2+.38)
        back=z-s*min(3.47,d*.25)
        b=h+.96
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

    def caps(x,j):
        vents=max(1,round(span/(4.8 if number in (B,E) else 7.3)))
        for i in range(vents):
            u=x+span*((i+.5)/vents-.5)
            v=(-1)**i*d*.083
            box(u,h-.05,v,.594,rise+.533,.638,STONE,"chimney")
            box(u,h+rise+.45,v,.699,.135,.755,sheet,"cap")
        if number in (F,D):
            qty=max(2,round(span/(5.23 if number==D else 5.85)))
            for i in range(qty):
                u=x+span*((i+.5)/qty-.5)
                for s in (-1,1):dormer(u,s,min(2.46,span/qty*.6))
        if number==C:
            box(x,h-.09,0,3.54,rise+.672,4.52,wall,"shaft")
            box(x,h+rise+.548,0,3.88,.18,4.91,sheet,"cap")

    def roof():
        for j in range(count):
            x=(j+.5-count/2)*span
            if stage>=5:caps(x,j)
            for s in (-1,1):
                col=sheet
                if number in (B,E) and j==(count-1 if number==B else 0) and s>0:
                    col="#e3daca"
                if stage>=5 and number in (B,E) and s<0:
                    runs=max(2,round(span/8))
                    for i in range(runs):
                        patch=("#98605c",sheet,"#8a7676","#b16f5e")[(i+2*j)%4]
                        plane(x+span*((i+.5)/runs-.5),span/runs,0,s*(d/2+.39),h,rise,patch)
                else:plane(x,span,0,s*(d/2+.39),h,rise,col)
        box(0,h+rise+.12,0,w,.136,.195,sheet,"ridge")

    def deck(f,u,y,L,key):
        depth={A:1.26,B:1.44,C:1.28,D:1.08,E:1.51,F:1.2}[number]
        pane(f,u,y+.192,L*.68,2.24)
        f(u,y,depth*.5-.008,L,.173,depth+.036,trim,"slab")
        guard=.795 if number in (A,D,F) else .19
        tone=wall if number in (A,F) else trim
        f(u,y+.164,depth-.037,L,guard,.1,tone,"solid guard")
        f(u,y+1.123,depth-.037,L,.062,.073,DARK,"rail")
        for t in (-1,1):
            f(u+t*(L/2-.039),y+.164,depth*.5,.087,guard,depth,tone,"side guard")
            f(u+t*(L/2-.039),y+1.121,depth*.5,.073,.065,depth,DARK,"return rail")
            for j in range(5):
                f(u+t*(L/2-.039),y+.161,(j+.83)*depth/5,.033,.975,.036,DARK,"picket")
        if stage>=5 and changes:
            if key%9<changes and number in (A,B,D,E):
                awning={A:"#43836c",B:"#bf9078",D:"#af6a5a",E:"#b1a08a"}[number]
                f(u,y+2.573,depth*.53,L,.105,depth*1.12,awning,"awning")
                f(u,y+2.39,depth*1.064,L,.208,.084,awning,"valance")
                for t in (-1,1):f(u+t*L*.411,y+2.516,depth*.5,.087,.08,depth+.025,DARK,"bracket")
            if number==C and key%9<changes:
                f(u,y+.345,depth-.08,L-.05,.779,.048,"#477a5e","screen")
            if key%14<changes:
                f(u,y+1.105,depth-.043,min(L-.11,1.01),.191,.21,trim,"planter")
        bars=max(3,round(L/.241))
        for j in range(bars):
            f(u+L*((j+.5)/bars-.5),y+.16+guard,depth-.037,.034,.975-guard,.043,DARK,"picket")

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

    def market(f,u,L):
        pane(f,u,.17,L-.175,2.88)
        f(u,.49,.197,L-.109,.297,.081,"#b64f43","panel")
        f(u,.793,.197,L-.109,1.63,.081,"#e8c473","panel")
        f(u,2.467,.218,L-.048,.069,.094,WHITE,"transom")
        f(u,3.073,.364,L,.19,.749,STONE,"canopy")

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

    def rooms(f,width,s,k,y):
        part=width/count
        bays=max(5,round(part/3.09))
        bays+=1-bays%2
        L=part/bays
        for j in range(count):
            for i in range(bays):
                u=(j+(i+.5)/bays-count/2)*part
                a=abs(i-bays//2)
                edge=min(i,j*bays+i,bays-1-i)
                key=i*7+k*11+j*19+s
                stair=s<0 and a==0
                if number in (B,E):isdeck=(a in (1,2) if s<0 else edge==1 or a==0) and k>=1
                elif number in (A,F):isdeck=(a==1 if s<0 else edge==1) and k>=lower
                elif number==C:isdeck=k>=1 and (edge==0 or a==2)
                else:isdeck=k>=1 and a in (1,3)
                if stage>=4:
                    if not k and (stair or number==C and s>0 and a==0):
                        entrance(f,u,L)
                        continue
                    if number==D and not k and u<-.18*width:
                        market(f,u,L)
                        continue
                    if number==D and k and abs(u)>.364*width:
                        f(u,y,.015,L,p,.047,trim,"end bay")
                    if number==A and k==n-1:
                        f(u,y,.062,L,p,.17,sheet,"mansard")
                        if not isdeck and not stair:
                            pane(f,u,y+.82,min(L*.723,1.94),1.37,.144)
                            continue
                    if number in (B,E) and k==n-1:
                        f(u,y+2.81,.791,L-.036,.186,1.668,wall,"eave")
                    if number==F and s<0 and stair:
                        f(u,y,.147,L-.084,p,.34,wall,"shaft")
                        pane(f,u,y+.071,min(L*.73,1.945),p-.143,.309)
                        f(u,y+1.415,.498,min(L*.73,1.945),.082,.054,WHITE,"transom")
                        continue
                if stair:
                    f(u,y,.197,L-.05,p,.433,trim,"stair")
                    pane(f,u,y+.275,min(L*.56,1.56),2.174,.408)
                elif isdeck:deck(f,u,y,L-.109,key)
                else:
                    size=min(1.81,L*.65)
                    pane(f,u,y+.84,size,1.5)
                    if stage>=5:alterations(f,u,y,size,key)

    def ends(f,width,s,k,y):
        if stage>=4 and number==D and s<0 and not k:
            qty=2*max(2,round(width/5))+1
            L=width/qty
            for i in range(qty):
                u=(i+.5-qty/2)*L
                if i==qty//2:entrance(f,u,L)
                else:market(f,u,L)
            return
        if number in (B,E):
            if k>=2 and k<n-1:
                deck(f,0,y,3.55,k)
                pane(f,width*.27,y+1.39,.57,.53)
            else:pane(f,0,y+1,1.39,1.27)
        elif number==A:
            if stage>=5 and k==n-1:
                f(0,y,.024,width,p,.078,CREAM,"gable")
            if k>=2 and k<n-1:
                for t in (-1,1):deck(f,t*width*.36,y,2.1,k)
            for t in (-1,1):pane(f,t*1.52,y+.94,1.4)
        elif number==D:
            f(0,y,-.035,width,p,.1,trim,"return")
            if k:deck(f,0,y,min(4.5,width*.25),k)
            else:pane(f,0,y+.87,1.57,1.52,.118)
        elif number==F:
            if k>=2:
                deck(f,-width*.323,y,2.63,k)
                for t in (-1,1):pane(f,t*.121*width,y+.98,.86,1.18)
            else:pane(f,0,y+.84,1.67)
        else:
            qty=max(5,round(width/2.5))
            for i in range(qty):
                u=(i+.5-qty/2)*width/qty
                if i in (0,qty-1) and k:deck(f,u,y,width/qty-.18,k)
                else:pane(f,u,y+.77,min(1.21,width/qty*.68))

    def main():
        y=.82+p*lower
        box(0,0,0,w-2*inset,y,d-2*inset,trim if not old else wall)
        box(0,y,0,w,h-y,d,wall)
        box(0,y-.12,0,w,.18,d,trim,"belt")
        if stage>=4 and number==C:
            for i in range(7):
                box(0,.35+i*.466,0,w-2*inset+.049,.043,d-2*inset+.049,"#79614d","joint")
        for s in (-1,1):
            for k in range(n):
                y=.82+k*p
                offset=retreat(k)
                width=w-2*offset
                f=facing(0,s*(d/2-offset),s)
                e=facing(s*(w/2-offset),0,s,True)
                if stage>=3:
                    if stage>=4 and number==C and k:
                        for j in range(count):
                            f((j+.5-count/2)*span,y,.034,.249,p,.122,trim,"joint")
                    rooms(f,width,s,k,y)
                    ends(e,d-2*offset,s,k,y)
                    continue
                bays=max(3,round(width/3.05))
                for i in range(bays):
                    u=(i+.5-bays/2)*width/bays
                    pane(f,u,y+.82,1.56)
                end=max(3,round((d-2*offset)/(2.9 if number==C else 4)))
                for i in range(end):
                    u=(i+.5-end/2)*(d-2*offset)/end
                    pane(e,u,y+.82,1.15)
        roof()

    if stage==1:
        count=max(1,round(w/20))
        for j in range(count):
            block((j+.5-count/2)*w/count,0,w/count,d,j,count)
    else:main()
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
    return rows
