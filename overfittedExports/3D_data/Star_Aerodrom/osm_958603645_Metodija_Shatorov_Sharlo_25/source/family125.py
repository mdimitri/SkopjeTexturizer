"""Star Aerodrom, mixed-height sites. Inventory centres in metres."""
import math

STREET="Star Aerodrom"
A,B,C,D,E,F=1265446422,958603637,958603642,958603643,958603644,958603645
LABELS={num:f"Metodija Shatorov Sharlo {no}" for num,no in zip((A,B,C,D,E,F),(18,7,19,21,23,25))}
PLANS={A:("osm_1265446422",49.4,28.69,9,-14.32),
       B:("osm_958603637",49.91,17.45,9,-59.37),
       C:("osm_958603642",44.07,17.16,9,-58.75),
       D:("osm_958603643",44.07,17.16,10,-58.75),
       E:("osm_958603644",44.07,17.16,10,-58.75),
       F:("osm_958603645",44.07,17.16,10,-58.75)}
LIMITS={A:((36,79),(22,46),(5,18)),B:((25,96),(13,32),(5,18)),
        C:((22,91),(12,34),(5,18)),D:((24,91),(13,34),(5,18)),
        E:((24,91),(13,34),(5,18)),F:((24,91),(13,34),(5,18))}
VIEWS={A:[3,6,0],B:[3,1,12],C:[7,10,3],D:[9,2,0],E:[13,4,0],F:[13,4,10]}
WHITE="#e9e9df"
MINT="#b1c2a8"
CREAM="#dfdfd1"
STONE="#a9a9a0"
PINE="#647268"
DARK="#4b514a"
GLASS="#637781"


def closeups(num,w,d,n):
    x,z,yaw={A:(8,-22,180),B:(-13,-22,180),C:(11,23,0),D:(0,23,0),
             E:(0,24,0),F:(0,24,0)}[num]
    h=n*2.96
    return [[x,2.1,z,yaw,5,39],[x+5,h*.59,z,yaw-13 if yaw==0 else yaw+13,0,45],
            [-9,h+15,19,23,-34,57],[9,h+11,-18,-157,-26,45]]

def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,T0,N,_=PLANS[number]
    w=W if width is None else width
    d=T0 if depth is None else depth
    n=N if levels is None else levels
    if not (all(lo<=value<=hi for (lo,hi),value in zip(LIMITS[number],(w,d,n))) and
            int(n)==n and 0<=changes<=4 and stage in (1,2,3,4,5)):
        raise ValueError("outside family 125 bounds")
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


    wall={A:"#e4ddd2",B:"#a58b7e",C:"#916f64",D:"#af6051",E:"#b75946",F:"#ad604e"}[number]
    trim={A:"#595359",B:"#735045",C:"#714637",D:"#92504c",E:"#a44236",F:"#86423a"}[number]
    pale={A:"#cfc7bd",B:"#d7c6ad",C:"#e7dccc",D:"#d4b28d",E:"#e5c6a5",F:"#e5cab0"}[number]
    sheet={A:"#afa9a7",B:"#c6bdb0",C:"#cac2b7",D:"#99989c",E:"#93959c",F:"#c3baae"}[number]
    rise=min(2.42,d*(.049 if number==A else .097))
    H=h
    points=[(-13.86,-17.4),(-4.22,-6.69),(23.22,-6.56),(22.81,11.2),
            (-8.83,11.38),(-26.18,-6.8)] if number==A else [(-W/2,-T0/2),(W/2,-T0/2),(W/2,T0/2),(-W/2,T0/2)]
    roof=[(-15.62,-7.41),(-6.52,2.38),(14.29,2.38),(14.29,2.38),
          (-6.52,2.38),(-15.62,-7.41)] if number==A else [(-W*.329,0),(W*.329,0),(W*.329,0),(-W*.329,0)]

    def world(pt,y):return pt[0]*w/W,y,pt[1]*d/T0

    def tri(a,b,c,color):
        for pt in (a,b,c):mesh['xyz'].extend(pt)
        mesh['colors'].append(color)


    def deck(f,u,y,L,offset,key):
        guard={A:"#49515a",B:"#c6ab90",C:"#e6caaa",D:"#965346",E:"#aa523f",F:"#965047"}[number]
        dep={A:1.04,B:1.31,C:1.28,D:1.02,E:1.12,F:1.09}[number]
        pane(f,u,y+.21,L*.71,2.24,offset)
        f(u,y,offset+dep*.5-.005,L,.184,dep+.044,STONE,"slab")
        if stage>=5:
            base=.283 if number==A else .531 if number in (B,C) else .453
            f(u,y+.174,offset+dep-.035,L,base,.089,guard,"solid guard")
            for r in range(3):
                f(u,y+.17+base+(r+1)*(.883-base)/4,offset+dep-.035,L,.047,.067,DARK if number==A else WHITE,"rail")
            for t in (-1,1):
                f(u+t*(L/2-.05),y+.128+base,offset+dep-.035,.051,.953-base,.079,DARK,"post")
            if changes and key%21<changes:
                pane(f,u,y+1.156,L-.188,1.652,offset+dep-.113)
                f(u,y+2.766,offset+dep-.072,L,.224,.19,CREAM,"header")
        else:f(u,y+.174,offset+dep-.035,L,.883,.089,guard,"solid guard")
        f(u,y+1.056,offset+dep-.035,L,.068,.086,DARK,"rail")
        for t in (-1,1):
            f(u+t*(L/2-.048),y+.174,offset+dep*.5,.087,.883,dep-.044,guard,"side guard")
            f(u+t*(L/2-.048),y+1.056,offset+dep*.5,.08,.068,dep,DARK,"return rail")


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


    def stairs(f,u,L,j):
        window=number in (D,E,F) and j==3
        f(u,0,.341,L,H,.71,trim,"stair")
        def landing(x,y,z,*args):f(x,y,.681+z,*args)
        entrance(landing,u,L)
        if stage>=5:
            f(u,H-.175,.681,L,.442,1.405,trim,"crown")
            f(u,H+.221,.681,L,.114,1.479,wall,"coping")
            for t in (-1,1):
                f(u+t*L*.446,.009,1.139,.153,2.788,.643,pale,"support")
        for t in (-1,1):
            landing(u+t*L*.461,3.54,.088,.124,H-3.54,.202,pale,"stair reveal")
        for k in range(1,n):
            y=.82+p*k
            if window:
                size=L*{D:.682,E:.844,F:.732}[number]
                landing(u,y,.037,size,p,.086,"#4c6b72","pane","clear")
                landing(u,y,.091,.053,p,.054,CREAM,"mullion")
                for q in (0,1):landing(u,y+q*p*.5,.089,size,.066,.059,CREAM,"transom")
            else:pane(landing,u,y+.21,L*.62,2.14)

    def elevation(f,R,j):
        end=j in ((0,3) if number==A else (0,2))
        count=max(3,round(R/2.98))
        if end:count+=1-count%2
        if not end and number in (B,C):count=max(1,round(R/(24.95 if number==B else 22.03)))*8
        if not end and number in (D,E,F):count=max(1,round(R/44))*14+1
        L=R/count
        if number==A:f(0,0,.043,R,3.8,.11,"#877973","podium")
        for i in range(count):
            u=(i+.5-count/2)*L
            a=min(i,count-i-1)
            mid=i-count//2
            if stage>=4 and not end:
                shaft=(number==A and j in (2,4) and i==count//2 or
                       number in (B,C) and a%8==(3 if number==B else 2) or
                       number in (D,E,F) and (not mid or abs(mid)%14==0))
                if shaft:
                    stairs(f,u,L,j)
                    continue
            field=False
            if number==A:
                field=end and i%2==1
            if number in (B,C):
                field=not end and a>=(count//2-2) or end and a!=0
            if number in (D,E,F):
                field=(end and a<2 or not end and a%7 in (1,2))
            if field:
                f(u,3.78,.208,L,H-3.78,.437,trim if number==A else pale,"bay")
            if stage>=5 and not end:
                cap=(number in (D,E,F) and (a%7 in (1,2) or abs(mid)<=2))
                if cap:
                    f(u,H-.175,.681,L,.442,1.405,trim,"crown")
                    f(u,H+.221,.681,L,.114,1.479,wall,"coping")
                elif not (number==A and (j==1 and i==count-1 or j==2 and i==0)):
                    f(u,H-.191,.683,L,.224,1.43,pale,"ledge")
            if number==A and end and a==0:continue
            for k in range(n):
                y=.82+p*k
                if stage>=4 and not k and not end:
                    if (number==B and j==1 or number==C and j==3 and a in (1,3)):
                        f(u,0,.071,L,3.607,.164,DARK,"shop")
                        pane(f,u,.17,L-.169,2.995,.147)
                        f(u,2.495,.337,L-.183,.066,.088,STONE,"transom")
                        continue
                    if number in (D,E,F) and a%7 in (3,4):
                        f(u,0,.04,L,3.772,.1,trim,"plinth")
                        pane(f,u,1.093,L*.831,1.814,.09)
                        f(u,3.42,.553,L,.332,1.171,wall,"header")
                        continue
                off=.419 if field and k else .095 if number==A and not k else 0
                terrace=k>0 and not end and (
                    number==A and (a%4 in (0,2) and (j!=1 or i<count-1) and (j!=2 or i>0)) or
                    number==B and a%8 in (0,2,5) or
                    number==C and a%8 in (1,4,6) or
                    number==D and a%7 in (0,3,5) or
                    number==E and a%7 in (0,3,4,6) or
                    number==F and a%7 in (3,4,6))
                if stage>=4 and number in (D,E,F) and terrace:
                    f(u-L*.468,y,.492,.174,p,1.027,wall,"reveal")
                if terrace:deck(f,u,y,L-.057,off,13*i+7*k+j)
                else:
                    pane(f,u,y+.755,min(1.63,L*.628),1.46,off)
                    if stage>=5 and k:
                        def surface(x,y0,z,*parts):f(x,y0,z+off,*parts)
                        alterations(surface,u,y,min(1.63,L*.628),13*i+7*k+j)
                        f(u,y+.646,off+.125,min(1.83,L*.693),.103,.307,CREAM,"sill")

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


    def rooftop():
        if number==A:
            box(w*.129,H-.06,d*.011,w*.246,rise+1.39,d*.277,wall,"shaft")
            box(w*.129,H+rise+1.271,d*.011,w*.246+.48,.192,d*.277+.53,sheet,"cap")
            box(-w*.254,H-.062,-d*.144,w*.083,rise+.643,d*.091,wall,"vent")
        elif number in (B,C,F):
            pos={B:-.138,C:.097,F:-.104}[number]*d
            length={B:.448,C:.421,F:.466}[number]*w
            box(0,H-.046,pos,length,rise+.71,1.35,STONE,"ridge shaft")
            box(0,H+rise+.619,pos,length+.24,.181,1.56,CREAM,"ridge cap")
            qty=max(3,round(length/3.62))
            for i in range(qty):
                u=length*((i+.5)/qty-.5)
                box(u,H+rise+.79,pos,.572,.352,.637,trim,"vent")
        else:
            box(0,H-.05,d*.053,w*.136,rise+1.098,d*.205,CREAM,"stair head")
            box(0,H+rise+1.028,d*.053,w*.139,.145,d*.226,sheet,"top")
            if number==D:
                box(0,H+rise+1.126,d*.053,w*.109,.108,d*.154,"#484648","hood")
        q=max(3,round(w/5.09))
        for i in range(q):
            x=w*((i+.5)/q-.5)
            if number==A and x<0:continue
            for sign in (-1,1):
                if number==A and sign<0:continue
                z=sign*d*(.215+.084*((i+number)%2))
                y=H+rise*(1-abs(z)/(d*.5))
                box(x,H-.031,z,.365,y-H+.526,.41,STONE,"vent")
                box(x,y+.463,z,.461,.113,.497,DARK,"vent cap")

    def edge(j):
        a,b=points[j-1],points[j]
        p0,p1=world(a,0),world(b,0)
        q0,q1=world(a,H),world(b,H)
        r0,r1=world(roof[j-1],H+rise),world(roof[j],H+rise)
        quad(p0,q0,q1,p1,wall)
        col="#cec5bb" if number in (D,E) and j==3 else sheet
        tri(q1,q0,r0,col)
        if r0!=r1:tri(q1,r0,r1,col)
        dx,dz=p1[0]-p0[0],p1[2]-p0[2]
        R=math.hypot(dx,dz)
        cs,sn=dx/R,dz/R
        def f(u,y,v,L,Y,T,color=WHITE,tag="wall",finish=None):
            box(p0[0]+(u+R/2)*cs+v*sn,y,p0[2]+(u+R/2)*sn-v*cs,L,Y,T,color,tag,finish)
            rows[-1][10]=-math.atan2(sn,cs)
        f(0,0,-.153,R,H,.29,wall)
        f(0,H-.132,.122,R,.194,.276,trim,"fascia")
        if stage>=3:
            elevation(f,R,j)
            return
        qty=max(2,round(R/3.2))
        if number in (B,C,D,E,F):
            f(0,0,.052,R*(.29 if number==C else .22),H,.112,pale,"panel")
        for i in range(qty):
            u=(i+.5-qty/2)*R/qty
            for k in range(n):pane(f,u,1.58+p*k,min(1.63,R/qty*.68),v=.101 if number!=A and abs(u)<R*(.145 if number==C else .11) else 0)

    if stage==1:
        count=max(1,round(w/20))
        for j in range(count):
            block((j+.5-count/2)*w/count,0,w/count,d,j,count)
    else:
        for j in range(len(points)):edge(j)
        if stage>=5:rooftop()
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
    return rows
