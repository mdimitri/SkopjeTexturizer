"""Star Aerodrom, mixed-height sites. Inventory centres in metres."""
import math

STREET="Star Aerodrom"
A,B,C,D,E,F,G,J=284663574,284742326,236535216,284663575,284663581,284663585,284497923,38060369
LABELS={A:"Anastas Mitrev 20",B:"Courtyard 284742326",C:"Venijamin Macukovski 8",
        D:"Anastas Mitrev 22",E:"Anastas Mitrev 23",F:"Petar Acev 22",
        G:"Kuzman Josifovski Pitu 22",J:"Kuzman Josifovski Pitu 24"}
PLANS={A:("osm_284663574",41.77,18.67,6,-58.21),
       B:("osm_284742326",43.62,22.75,1,-56.32),
       C:("osm_236535216",48.69,15.24,5,-58.53),
       D:("osm_284663575",35.25,19.4,4,30.69),
       E:("osm_284663581",40.57,18.,7,-58.48),
       F:("osm_284663585",41.38,17.21,3,-58.47),
       G:("osm_284497923",46.25,14.62,8,39.37),
       J:("osm_38060369",46.5,14.69,8,39.13)}
LIMITS={A:((22,83),(14,32),(5,15)),B:((25,82),(15,39),(1,3)),
        C:((24,82),(12,27),(4,15)),D:((24,74),(14,32),(3,12)),
        E:((21,82),(14,32),(5,16)),F:((23,76),(13,29),(3,10)),
        G:((24,83),(12,27),(5,17)),J:((24,83),(12,27),(5,17))}
VIEWS={A:[6,8,3],B:[0,11,3],C:[3,2,6],D:[2,11,1],E:[2,5,0],F:[1,2,0],
       G:[1,10,8],J:[1,2,6]}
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
            int(n)==n and 0<=changes<=4 and (stage in (1,2,3,4,5) or (stage==6 and number in (G,J)))):
        raise ValueError("outside family 134 bounds")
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



    wall={A:"#f2e7ca",B:"#c9b8a4",C:"#d6c6ab",D:"#e4ddd4",E:"#eee7d7",F:"#e4e6d9",G:"#c2af8a",J:"#c2ac88"}[number]
    trim={A:"#ceb3a0",B:"#706253",C:"#b7a690",D:"#867c77",E:"#ce8e73",F:"#abbd86",G:"#eee9dd",J:"#edeae1"}[number]
    sheet={A:"#9f5a53",B:"#946650",C:"#944e45",D:"#a16654",E:"#9e574e",F:"#8a867c",G:"#844f50",J:"#865256"}[number]
    rise=min(2.84,d*{A:.126,B:.088,C:.155,D:.077,E:.104,F:.139,G:.127,J:.128}[number])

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



    def roof_details(x,z,L,T,H):
        count=max(1,round(L/21))
        for i in range(count):
            u=x+(i+.5-count/2)*L/count
            if number==B:
                for t in (-1,1):
                    box(u,H-.112,z+t*(T/2+.134),L+.265,.177,.142,trim,"gutter")
                box(u,H-.04,z,.669,rise+.512,.716,trim,"stack")
                box(u,H+rise+.458,z,.773,.159,.818,DARK,"outlet")
                continue
            if number==D:
                box(u,H+.02,z-T*.319,.483,rise+.673,.527,STONE,"stack")
                box(u,H+rise+.649,z-T*.319,.565,.166,.644,DARK,"cap")
                continue
            for t in (-1,1):
                a=u+t*L/count*.21
                b=T*(.12 if number==G else -.129)
                box(a,H-.03,b,.502,rise+.576,.584,trim,"stack")
                box(a,H+rise+.537,b,.613,.109,.701,DARK,"cap")
        if number in (G,J):
            for t in (-1,1):
                box(0,H-.117,t*(T/2+1.36),L+1.45,.304,.176,WHITE,"eave")
        if number==A:
            box(w*.189,H+rise-.006,0,L*.3,.194,.262,STONE,"flashing")

    def closures(f,u,y,L,v,dep):
        k=round((y-.71)/p)
        variant=(math.floor(u*1.713)+k*5+number)%11
        amount={A:6,C:3,D:2,E:3,F:2,G:1,J:5}.get(number,0)
        if changes and variant<amount+changes-2:
            pane(f,u,y+1.156,L-.187,1.486,v+dep-.094)
            for t in (-1,1):
                f(u+t*(L/2-.05),y+1.066,v+dep*.5,.089,1.639,dep,wall,"enclosure")
            f(u,y+2.702,v+dep*.5,L,.107,dep+.083,wall,"hood")
        elif number in (C,D,E,A):
            for m in range(1,12):
                f(u+(m/12-.5)*L,y+.231,v+dep-.066,.045,.821,.056,DARK,"baluster")
            return True
        return False

    def doors(f,u,step):
        f(u,.026,.267,step*.785,.101,.57,STONE,"threshold")
        for t in (-1,1):
            f(u+t*step*.217,0,.222,.104,2.411,.15,DARK,"jamb")
            f(u+t*.121,.808,.211,.038,.631,.123,WHITE,"handle")
        f(u,2.345,.221,step*.462,.099,.149,DARK,"head")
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

    def bow(f,u,y,L,v):
        # Three separately glazed facets supported by a projecting sill.
        for t in (-1,0,1):
            shift=.184 if t==0 else .023
            f(u+t*L*.344,y-.074,v+shift*.5,L*.346,1.59,shift+.077,wall,"bay")
            pane(f,u+t*L*.344,y,L*.317,1.341,v+shift)
            f(u+t*L*.344,y-.139,v+shift*.5+.068,L*.356,.147,shift+.42,trim,"sill")

    def deck(f,u,y,L,v,dep):
        f(u,y,v+dep*.5,L,.192,dep+.038,STONE,"slab")
        guard=WHITE if number in (F,G,J) else wall
        opened=stage>=5 and closures(f,u,y,L,v,dep)
        f(u,y+.18,v+dep-.064,L,.085 if opened else .866,.119,guard,"parapet")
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


    def arcade(s,u,step):
        # The opening is cut out of the lower edge of a solid spandrel.
        for i in range(16):
            def section(m):
                a=(m/8-1)
                x=u+a*step*.451
                y=p+1.317+1.286*math.sqrt(max(0,1-a*a))
                return [(x,y,s*(d/2+.24)),(x,y,s*(d/2+.567)),
                        (x,p*2+.228,s*(d/2+.567)),(x,p*2+.228,s*(d/2+.24))]
            a,b=section(i),section(i+1)
            for k in range(4):
                points=(a[k-1],b[k-1],b[k],a[k])
                quad(*(points if s>0 else points[::-1]),WHITE)
            if i==0:quad(*a,WHITE)
            if i==15:quad(*b[::-1],WHITE)

    def advanced_roof(x,z,L,T,H):
        count=max(1,round(L/22))
        if number in (G,J):
            hip(x,z,L+1.02,T+2.42,H,rise,sheet)
            for i in range(count):
                cx=(i+.5-count/2)*L/count
                cz=T*(.184 if number==J else -.184)
                size=min(5.96,L/count*.287)
                if stage==6:
                    size=min(6.43,L/count*.308)
                    cz=(1 if number==J else -1)*(T*.5+1.45-.43-size*.5)
                box(cx,H,cz,size,rise+.715,size,trim,"stair head")
                box(cx,H+rise+.714,cz,size+.141,.175,size+.141,DARK,"cap")
                for t in (-1,1):
                    box(cx+t*size*.5,H+rise+.887,cz,.125,.188,size+.134,WHITE,"coping")
                    box(cx,H+rise+.887,cz+t*size*.5,size,.188,.132,WHITE,"coping")
        elif number in (A,C,E):
            expansion=1.442 if number!=C else .486
            for i in range(count):
                cx=(i+.5-count/2)*L/count
                start=cx-.5*L/count-(expansion if i==0 else 0)
                end=cx+.5*L/count+(expansion if i==count-1 else 0)
                for t in (-1,1):
                    col=sheet
                    if number==C and i==0:col="#aba59b"
                    plane((start+end)/2,end-start,0,t*(T/2+expansion),H,rise,col)
                    if number==A:
                        for m in (-1,0,1):
                            dormer(cx+m*.284*L/count,t,min(3.83,.237*L/count),t*(T/2+expansion+.22),T)
            box(0,H+rise+.076,0,L+2*expansion,.147,.206,trim,"ridge")
        elif number==F:
            hip(x,z,L+2.18,T,H,rise,sheet)
            for t in (-1,1):
                f=facing(t*L/2,0,t,True)
                for q in (-.48,-.012):f(t*q*T,.674,.538,.219,H-.674,1.203,trim,"screen")
        else:
            hip(x,z,L,T,H,rise,sheet)
            if number==D:
                box(x,H+rise*.58,z,L*.419,rise*.55+.423,T*.348,trim,"attic")
                box(x,H+rise*1.13+.417,z,L*.419+.334,.133,T*.348+.341,STONE,"hood")
            if number==B and x>0:
                out=facing(x+L/2,z,1,True)
                out(-T*.261,2.994,1.06,T*.436,.189,2.198,trim,"awning")
                for t in (-.459,-.06):out(T*t,0,2.041,.103,3.015,.104,trim,"post")


    def pitu_base(L,T):
        # The retail line and structural perimeter are independent. Maintain a
        # usable continuous portico even when the number of bays changes.
        recess=1.48 if number==G else 1.39
        inside_x=L-2*recess
        inside_z=T-2*recess
        box(0,0,0,L+2.03,.102,T+2.03,STONE,"walk")
        box(0,0,0,inside_x,2*p,inside_z,DARK,"shop core")
        box(0,2*p-.121,0,L+1.374,.393,T+1.374,WHITE,"soffit")
        box(0,p-.195,0,inside_x+.702,.237,inside_z+.702,trim,"shop lintel")
        for t in (-1,1):
            for side in (False,True):
                span=(inside_z if side else inside_x)
                face=facing(t*inside_x*.5,0,t,True) if side else facing(0,t*inside_z*.5,t)
                qty=max(3,round(span/3.27))
                unit=span/qty
                for i in range(qty):
                    u=(i+.5-qty/2)*unit
                    for k in range(2):
                        y=p*k+.177
                        face(u,y,.041,unit-.083,2.52,.118,"#39464e","pane","clear")
                        face(u,y+2.061,.124,unit,.082,.084,DARK,"transom")
                        for a in (-1,0,1):
                            face(u+a*unit*.48,y,.117,.075,2.588,.089,DARK,"mullion")
                    if i%3==1:
                        for a in (-1,1):
                            face(u+a*.125,.951,.146,.044,.578,.117,WHITE,"pull")
                            face(u+a*.789,.156,.116,.084,2.181,.097,DARK,"jamb")
            count=max(1,round(L/23))*6
            unit=L/count
            f=facing(0,t*T/2,t)
            for i in range(count):
                u=(i+.5-count/2)*unit
                if i%6 in (0,2,3,5):arcade(t,u,unit)
                else:f(u,p*2-.373,.403,unit,.548,.423,trim,"lintel")
                if i>0:
                    f(u-unit/2,0,.341,max(.405,unit*.106),p*2,.775,WHITE,"arcade pier")
                    f(u-unit/2,.098,.341,max(.495,unit*.106+.11),.226,.872,STONE,"shoe")
            for r in (-1,1):
                f(r*L*.5,0,.307,.682,2*p,.89,WHITE,"corner")
                f(r*(L*.5+.336),0,-.214,.678,2*p,1.116,WHITE,"return")
            side=facing(t*L/2,0,t,True)
            qty=max(3,round(T/3.62))
            for i in range(1,qty):
                side((i/qty-.5)*T,0,.303,.453,p*2,.713,WHITE,"side pier")
            side(0,2*p-.428,.364,T,.489,.649,trim,"head")
            side(0,p-.194,.326,T,.29,.585,trim,"return belt")
            for r in (-1,1):
                side(r*(T/2-.155),p-.185,-recess*.47,.354,.258,recess+1.013,trim,"return tie")

    def street(f,L,end,s,N):
        if number==B:
            bays=max(2,round(L/3.64))
            for i in range(bays):
                u=(i+.5-bays/2)*L/bays
                for k in range(N):
                    if not k and i%3==1:entrance(f,u,min(L/bays*.884,2.182))
                    else:
                        pane(f,u,1.15+p*k,min(L/bays*.715,2.41),1.506)
                        if stage>=5:
                            size=min(L/bays*.715,2.41)
                            f(u,2.703+p*k,.397,size+.27,.148,.837,"#63725a","shade")
                            f(u,2.112+p*k,.179,size,.094,.084,DARK,"transom")
            return
        if number==F and end:
            f(0,0,.043,L,.71,.137,STONE,"base")
            f(-s*L*.25,.71,.061,L*.5,p*N,.128,trim,"wing")
            for k in range(N):deck(f,-s*L*.25,.731+k*p,L*.45,.123,1.182)
            return
        twin=number in (G,J)
        group={A:5,C:6,D:5,E:5,F:5,G:6,J:6}[number]
        count=1 if end else max(1,round(L/(23 if twin or number==C else 20)))
        if end and (number==C or twin):group=3
        step=L/(count*group)
        for i in range(count*group):
            u=(i+.5-count*group/2)*step
            pos=i%group
            mid=pos==group//2
            edge=pos in (0,group-1)
            if number==F and edge and (i==0 or i==count*group-1):
                f(u,0,.056,step,p*N+.82,.127,trim)
                continue
            if number==E and end:
                f(u,0,.037,step,2*p+.46,.151,trim if edge else "#e2d3bb")
            if number in (D,F) and mid:
                entrance(f,u,min(2.412,step*.86))
                for k in range(1,N):
                    pane(f,u,p*k+.41,step*.679,p-.146)
                    if stage>=5:
                        for m in (1,2):f(u,p*k+.41+p*m/3,.184,step*.689,.061,.061,trim,"transom")
                        for t in (-1,1):f(u+t*step*.374,p*k+.41,.127,.137,p,.288,trim,"jamb")
                continue
            if twin and end and not mid:
                start=2*p if stage==6 else 0
                f(u,start,.033,step,p*N+.771-start,.091,wall)
            for k in range(N):
                y=.71+p*k
                L1=min(step*.69,2.078)
                if twin and k<2:
                    if stage==6:continue
                    if stage>=5:
                        if k==0 and pos%3==1:doors(f,u,step)
                        f(u,p*(k+1)-.186,.322,step,.21,.646,WHITE,"belt")
                    if stage>=4 and not end and k==1 and pos in (0,2,3,5):arcade(s,u,step)
                    pane(f,u,.143+p*k,step*.823,2.657)
                    f(u+step*.46,p*k,.261,step*.092,p,.581,WHITE,"pier")
                    continue
                if twin and end:
                    if mid:pane(f,u,y+.634,.897,1.366)
                    f(u,y,.111,step,.143,.278,trim,"joint")
                    continue
                if stage>=4 and number==E and end and k==2:
                    f(u,y-.248,.586,step,.371,1.341,wall,"beam")
                if number==E and end and k<2:
                    if not k and mid:entrance(f,u,min(1.945,step*.894))
                    continue
                if number in (A,C,E) and not k and mid:
                    entrance(f,u,min(step*.912,2.33))
                    continue
                terrace={A:pos in (1,3),C:edge and not end,D:edge,E:edge,
                         F:(pos==3 if s>0 else pos==1),G:pos in (0,2,3,5),J:pos in (0,2,3,5)}[number]
                upper=k>=(2 if number in (A,C,E,G,J) else 1)
                v=(1.03 if upper and number in (A,E) else 0)
                if upper and terrace:
                    deck(f,u,y,step*.934,0,1.368 if number!=F else 1.036)
                else:
                    if v:f(u,y-.175,v/2,step,p,v,wall)
                    if end and number==C:L1=1.328
                    if stage>=5 and number==E and end and k>=2 and mid:
                        bow(f,u,y+.579,L1,v)
                    else:
                        pane(f,u,y+.579,L1,1.41,v)
                        if stage>=5:
                            def raised(a,b,c,*args):f(a,b,c+v,*args)
                            alterations(raised,u,y,L1,13*i+7*k+s)
                            if twin:
                                f(u,y-.175,.095,step,.142,.258,WHITE,"belt")
                                f(u+step*.459,y-.175,.107,.194,p,.263,WHITE,"pier")
                            if number==A and k<2:
                                f(u+step*.449,y-.697,.139,.203,p,.311,trim,"rib")
                            if number==C and end and k<2:
                                f(u+step*.431,y-.71,.107,.223,p,.261,wall,"masonry")

    def elevation(f,L,end,s,N):
        if stage>=3:return street(f,L,end,s,N)
        bays=max(2,round(L/3.3))
        for i in range(bays):
            u=(i+.5-bays/2)*L/bays
            for k in range(N):pane(f,u,1.31+k*p,1.57)

    def shell(x,z,L,T,N,left,right):
        H=N*p+.82
        if stage==6:
            pitu_base(L,T)
            box(x,2*p,z,L,H-2*p,T,wall)
        else:box(x,0,z,L,H,T,wall)
        if stage>=5:roof_details(x,z,L,T,H)
        if stage>=4:advanced_roof(x,z,L,T,H)
        elif number in (A,C,E):
            for t in (-1,1):plane(x,L+.45,z,z+t*(T*.5+.421),H,rise,sheet)
        else:hip(x,z,L,T,H,rise,sheet)
        if number in (A,E):box(x,0,z,L+.076,p*2+.41,T+.071,trim,"base")
        for t in (-1,1):
            elevation(facing(x,z+t*T/2,t),L,False,t,N)
            if (t<0 and left) or (t>0 and right):
                elevation(facing(x+t*L/2,z,t,True),T,True,t,N)
    if stage==1:
        count=max(1,round(w/20))
        for j in range(count):
            block((j+.5-count/2)*w/count,0,w/count,d,j,count)
    elif number==B:
        for i,(l,r,end) in enumerate([(-22.70,-13.19,11.54),(-13.19,7.27,3.54),(7.27,20.92,13.26)]):
            shell((l+r)*w/(2*W),(end-9.49)*d/(2*T0),(r-l)*w/W,(end+9.49)*d/T0,n,i==0,i==2)
    elif number==D:
        shell(-w*.26,-d*.05,w*.48,d*.90,n,True,False)
        shell(w*.24,d*.097,w*.52,d*.806,n-1,False,True)
    else:shell(0,0,w,d,n,True,True)
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
    return rows
