"""Star Aerodrom 117, metric site review recipes."""
import math

J58,J20,J18,G,K17,S15=189887858,127517693,127517717,1462026871,660789865,958603640
PLANS={J58:("osm_189887858",41.6,15,8,37),
       J20:("osm_127517693",24.7,17.5,5,302),
       J18:("osm_127517717",23.8,16.6,5,302),
       G:("osm_1462026871",38.7,16.3,1,212),
       K17:("osm_660789865",38.7,16.9,8,122),
       S15:("osm_958603640",44.4,17.3,10,302)}
LABELS={J58:"Jane Sandanski 58",J20:"Jane Sandanski 20",J18:"Jane Sandanski 18",
        G:"Garages 1462026871",K17:"Vasko Karangeleski 17",S15:"Metodija Satorov Sarlo 15 (partial)"}
LIMITS={J58:((26,72),(12,26),(5,14)),J20:((18,38),(14,28),(4,9)),
        J18:((18,38),(14,28),(4,9)),G:((23,66),(13,29),(1,1)),
        K17:((27,68),(13,26),(5,16)),S15:((31,72),(14,27),(5,17))}
VIEWS={J58:[4,3,6],J20:[1,6,4],J18:[5,10,8],G:[5,12,0],K17:[0,1,9],S15:[14,15,3]}
EXTRA_VIEWS={S15:[("osm_958603641",4),("osm_958603639",2)]}


def closeups(num,w,d,n):
    x,z={J58:(.237,.483),J20:(0,.42),J18:(0,.401),G:(-.373,.393),
         K17:(0,.463),S15:(0,.478)}[num]
    x*=w
    z*=d
    return [[x,2.1,z+12,0,2,35],[x+3,max(1.64,2.91*n*.65),z+14,-12,0,39],
            [x+9,3*n+22,z+14,-29,-50,55],[x-10,3*n+12,z-22,149,-32,45]]

P=2.95
WHITE,IRON,GLASS,STONE="#eeeae0","#41494d","#596673","#a39d92"


def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number])) and 0<=changes<=4 and stage in range(6)):
        raise ValueError("outside family 117 limits")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    def box(x,y,z,a,b,c,color,tag="wall",finish=None,roll=0,yaw=0):
        assert min(a,b,c)>0,(a,b,c,tag)
        row=[round(v,5) for v in (x,y+b/2,z,a,b,c)]+[color,tag,0,roll,yaw]
        if finish:row.append({"finish":finish})
        rows.append(row)
    def face(x,z,nx,nz):
        def f(u,y,t,a,b,c,color,tag="wall",finish=None):
            box(x+nz*u+nx*t,y,z-nx*u+nz*t,a if nz else c,b,c if nz else a,color,tag,finish)
        return f
    def pane(f,u,y,a,b=1.48,t=0):
        f(u,y-.047,t+.043,a+.13,b+.094,.102,WHITE,"frame")
        f(u,y,t+.109,a,b,.056,"#627078","pane","clear")


        if stage>=5:
            count=max(1,round(a/1.065))
            for i in range(1,count):
                f(u+a*(i/count-.5),y,t+.142,.048,b,.047,WHITE,"mullion")
            state=round(u*13+y*7+a*3+number)%17
            if changes and state<changes*2:
                drop=b*(.226+.082*state)
                f(u,y+b-drop,t+.171,a+.071,drop,.039,"#d4cfbe","screen")
                f(u,y+b-.021,t+.132,a+.095,.104,.123,WHITE,"roller")
            f(u,y-.081,t+.087,a+.143,.059,.209,STONE,"sill")

    def glazing(f,u,y,a,b,frame=IRON,glass="#667378",entry=False,bars=0,split=.64):
        f(u,y,.037,a,b,.09,frame,"frame")
        f(u,y+.062,.091,a-.12,b-.124,.058,glass,"pane","clear")
        for j in range(bars):
            f(u+a*((j+1)/(bars+1)-.5),y,.128,.057,b,.041,frame,"mullion")
        if split:f(u,y+b*split,.128,a,.066,.038,frame,"transom")
        if entry:
            f(u,y,.15,a,.12,.3,STONE,"threshold")
            for sign in (-1,1):
                f(u+sign*.109,y+.91,.145,.036,.375,.08,"#d4c9a5","pull")

    def terrace(f,u,y,size,depth,tint,closed,open_rail=False):
        f(u,y,depth*.5-.036,size,.171,depth+.079,WHITE,"slab")
        if open_rail:
            for k in range(5):f(u,y+.24+.198*k,depth-.057,size,.044,.055,tint,"rail")
            for s in (-1,1):
                f(u+s*(size-.079)*.5,y+.141,depth-.052,.064,.967,.073,tint,"post")
                f(u+s*(size-.079)*.5,y+1.062,depth*.5,.062,.054,depth,tint,"return rail")
        else:
            f(u,y+.161,depth-.046,size,.816,.112,tint,"parapet")
            for s in (-1,1):
                f(u+s*(size-.101)*.5,y+.161,depth*.5,.101,.836,depth,tint,"parapet")
        f(u,y+.949,depth-.043,size,.079,.124,IRON,"rail")
        if closed:
            f(u,y+.995,.5*depth,size,p-.995,depth,tint,"enclosure")
            pane(f,u,y+1.162,size-.213,1.529,depth-.043)
        else:
            pane(f,u,y+.241,min(4.09,size*.792),2.127)

    def quad(A,B,C,D,tint):
        for p in (A,B,C,A,C,D):mesh["xyz"].extend(p)
        mesh["colors"].extend([tint,tint])
    def fold(x,z,a,h,b,tint,rise,along_z=False,jump=0):
        # Paired sealed roof halves. A higher lip on the second half
        # forms the short vertical flashing visible over the end wall.
        trim=WHITE if number in (J20,J18) else tint
        if along_z:a,b=b,a
        for sign in (-1,1):
            H=h+rise+(jump if sign>0 else 0)
            lo=-a*.5*sign
            hi=-lo
            v=sign*b*.5
            def p(u,y,v):
                return (x+v,y,z-u) if along_z else (x+u,y,z+v)
            A,B,C,D=p(lo,H,0),p(lo,h+.19,v),p(hi,h+.19,v),p(hi,H,0)
            E,F,G,J=p(lo,h-.11,0),p(lo,h-.11,v),p(hi,h-.11,v),p(hi,h-.11,0)
            quad(A,B,C,D,tint)
            quad(E,J,G,F,trim)
            quad(E,F,B,A,trim)
            quad(F,G,C,B,trim)
            quad(G,J,D,C,trim)
            quad(J,E,A,D,trim)
        box(x,h+rise+jump-.064,z,.121 if along_z else a,.111,a if along_z else .121,STONE,"ridge")
    def finalize():
        if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
        return rows
    def hip(x,z,a,h,b,rise,tint):
        # Four joined slopes spanning a low, horizontal ridge.
        def tri(A,B,C):
            for point in (A,B,C):mesh["xyz"].extend(point)
            mesh["colors"].append(tint)
        run=max(a*.164,a*.5-b*.438)
        y=h+.144
        L,R=x-a/2,x+a/2
        B,F=z-b/2,z+b/2
        p,q=(x-run,h+rise,z),(x+run,h+rise,z)
        quad(p,(L,y,F),(R,y,F),q,tint)
        quad(q,(R,y,B),(L,y,B),p,tint)
        tri((L,y,F),p,(L,y,B))
        tri((R,y,B),q,(R,y,F))
        box(x,h-.087,z,a,.232,b,"#887464","fascia")
        box(x,h+rise-.063,z,2*run,.137,.139,tint,"ridge")


    def roof():
        def flue(x,z,H,b=.576):
            box(x,h+.063,z,b,H,b*.832,STONE,"vent")
            box(x,h+H,z,b+.044,.144,b*.899,IRON,"cap")
        if number==J58:
            for i in range(sections):
                x=(i+.5-sections/2)*a
                box(x,h+.074,0,.517*a,.31,.944*d,"#b5aea2","attic")
                box(x,h+.329,0,.546*a,.147,.986*d,"#d1c7b7","roof")
                for s in (-1,1):
                    edge=(s==-1 and i==0) or (s==1 and i==sections-1)
                    y=h-1.08 if edge else h+.065
                    box(x+s*.38*a,y,0,.252*a,.321,.959*d,"#a3998c","deck")
                    box(x+s*.38*a,y+.312,0,.257*a,.116,.971*d,"#c6bcac","roof")
                    box(x+s*.34*a,y+.408,-d*.074,.179*a,.685,.352*d,"#926553","attic")
                    box(x+s*.34*a,y+1.061,-d*.074,.198*a,.147,.377*d,"#8a5042","roof")
                    flue(x+s*.119*a,.159*d,1.121)
                box(x,h+.39,-d*.047,.224*a,1.559,d*.356,"#a9a094","headhouse")
                box(x,h+1.901,-d*.047,.238*a,.161,d*.371,cap,"roof")
        elif number==J20:
            # Added attic range along the stair side only.
            fold(0,-d*.208,w+.658,h+.144,d*.521,"#888279",1.293)
            box(0,h+.104,.206*d,.915*w,1.619,.386*d,"#c6b7a3","attic")
            fold(0,.202*d,.947*w,h+1.671,.433*d,cap,1.438)
            for s in (-1,1):
                X=w*.167*s
                box(X,h+.121,.358*d,w*.161,2.117,d*.278,cap,"dormer")
                fold(X,.353*d,.169*w,h+2.146,d*.307,cap,1.103,True)
                pane(face(X,d*.497,0,1),0,h+.597,min(1.913,.104*w),1.324)
                pane(face(.325*w*s,d*.399,0,1),0,h+.287,.106*w,1.238)
                box(s*w*.347,h+.067,d*.453,w*.248,.203,d*.196,WHITE,"eave")
                box(s*w*.347,h+.196,d*.538,w*.245,.763,.114,IRON,"parapet")
                flue(s*w*.19,-d*.173,1.496)
            box(0,h+.134,-.198*d,w*.132,2.161,.532*d,"#635b52","lantern")
            glazing(face(0,-.464*d,0,-1),0,h+.202,w*.116,1.836,IRON,"#56616b",bars=2)
            fold(0,-.198*d,.143*w,h+2.225,.551*d,cap,.898,True)
        elif number==J18:
            for sign in (-1,1):
                X=w*.253*sign
                fold(X,0,w*.494,h+.128,d*1.019,"#998573",1.598)
                for side in (-1,1):
                    for ratio in (-.127,.106):
                        flue(X+w*ratio,side*d*.149,1.679)
            box(0,h+.111,0,.073*w,1.337,d*.776,STONE,"ridge cover")
            box(0,h+1.39,0,w*.08,.137,.785*d,WHITE,"flashing")
        elif number==K17:
            hip(0,0,w*1.012,h+.154,d*1.034,1.281,"#514b4c")
            box(-.027*w,h+.093,-.012*d,.621*w,1.187,.541*d,"#736b66","attic")
            for s in (-1,1):
                hip((s*.155-.027)*w,-.012*d,.31*w,h+1.253,.553*d,1.132,"#574e49")
                flue(s*.177*w,-.016*d,2.856)
                box(s*w*.31,h+.366,.118*d,.123*w,.822,.187*d,cap,"housing")
        else:
            hip(0,0,w+.511,h+.152,d*1.039,1.348,"#e0dbca")
            box(.012*w,h+.093,.193*d,w*.534,1.493,d*.208,"#c3b9a7","headhouse")
            box(.012*w,h+1.554,.193*d,w*.549,.17,d*.217,WHITE,"roof")
            count=max(5,round(w/4.551))
            for k in range(count):
                x=w*.847*((k+.5)/count-.5)
                for side in (-1,1):
                    flue(x+.321*side,d*(-.066+side*.071),1.563,.502)
            for s in (-1,1):
                box(s*(w*.5+.469),h,0,1.299,.181,d*.215,cap,"canopy")
    def condenser(f,u,y,size=.91):
        f(u,y,.157,size,.536,.375,"#dbd9cc","condenser")
        f(u-size*.112,y+.051,.35,size*.618,.437,.046,IRON,"grille")
        for j in range(7):
            f(u-size*.112,y+.082+j*.057,.383,size*.618,.017,.025,STONE,"grille")
        for s in (-1,1):
            f(u+s*size*.34,y-.051,.163,.067,.068,.37,IRON,"bracket")
    def entry(f,u,width,height,deep,shade):
        # Stair starts at grade and ends at the raised sill.
        steps=max(3,round(height/.155))
        tread=.293
        extent=steps*tread+.49
        for k in range(steps):
            run=extent-tread*k
            f(u,k*height/steps,run/2-.022,width+.407,height/steps,run+.055,"#aaa39a","step")
        glazing(f,u,height,width*(.941 if number==K17 else .801),2.489,WHITE if number==K17 else IRON,"#454b50",True,3,.763)
        f(u,height+2.538,deep*.5-.041,width+.528,.208,deep+.086,shade,"canopy")
        for s in (-1,1):
            v=u+s*(width*.5+.108)
            for k in range(steps):
                f(v,(k+1)*height/steps-.021,extent-tread*(k+.5),.05,.941,.051,IRON,"post")
                f(v,(k+1)*height/steps+.88,extent-tread*(k+.5),.066,.064,tread+.021,IRON,"rail")
                if k:
                    f(v,k*height/steps+.886,extent-tread*k,.061,height/steps+.043,.061,IRON,"rail")
    def elevation(f,b,q,side,j,y,low):
        u=(1 if q>len(fields)//2 else -1)*side
        code=(number+side*7+j*19+q*5+i)%13
        closed=changes>0 and code<changes*2
        door=stage>=5 and side>0 and not j and q==(4 if number==K17 else 2)
        if stage>=5:
            if door:
                wid=min(3.964,b-.61)
                if number==S15:wid=min(2.61,b*.214)
                depth={J58:1.602,J20:2.896,J18:2.588,K17:1.932,S15:1.714}[number]
                entry(f,0,wid,base,depth,IRON if number!=J18 else "#843f30")
                if number==K17:
                    f(0,base+2.722,depth*.34,b+1.315,.166,depth*.791,"#252827","cap")
                if number!=S15:return
            if j and changes and code<changes and not low:
                if number==J58 and q in (0,4):condenser(f,0,y+.275)
                if number in (J20,J18) and q in (1,3):condenser(f,-u*b*.228,y+1.442,min(.86,b*.267))
                if number==K17 and q in (1,3,5,7):condenser(f,0,y+.211)
                if number==S15 and q in (0,4):condenser(f,-b*.176,y+.124)
        if number==J58:
            if q==2:
                if stage>=5:
                    for s in (-1,1):
                        f(s*b*.401,y,.061,b*.198,p,.159,"#ded7ce","panel")
                    f(0,y,.054,b*.621,.385,.157,"#bbb4aa","band")
                    glazing(f,0,y+.436,b*.549,p-.569,WHITE,"#7f8581",bars=2)
                    return
                glazing(f,0,y+.116,b*.612,p-.301,WHITE,"#6e7778",bars=1)
            elif q in (1,3) and j:
                terrace(f,0,y,b*.968,1.065,"#ad6f56",closed)
            else:
                pane(f,0,y+(.522 if low else 1.032),min(2.161,b*.69),1.102 if low else 1.239)
        elif number in (J20,J18):
            if q==2:
                if side<0 and j:
                    terrace(f,0,y,b*.919,min(1.917,d*.125),"#b9ab9d",j==n-1 and number==J20)
                else:pane(f,0,y+.785,min(1.153,b*.357),1.291)
            elif q in (1,3):
                pane(f,u*b*.151,y+.872,min(1.19,b*.338),1.459)
            else:
                pane(f,u*b*.258,y+.678,min(1.248,b*.176),1.776)
                f(u*b*.409,y,.101,b*.077,p,.253,WHITE,"pier")
                f(0,y,-.021,b,.129,.125,"#bdb7aa","joint")
        elif number==K17:
            if q in (0,8) or (q==4 and side<0):
                depth=min(d*.109,1.816) if q!=4 else .939
                terrace(f,0,y,b*.953,depth,IRON,False,True)
                for s in (-1,1):
                    f(s*(b*.5-.089),y,depth*.5,.177,p,depth+.056,"#635e57","cheek")
            elif q in (2,6):
                if side>0:
                    f(0,y+.134,.218,b*.213,p-.345,.486,IRON,"screen")
                    f(0,y+.229,.469,b*.204,p-.547,.071,"#ac805e","panel")
                else:
                    terrace(f,0,y,b*.301,.742,"#a48064",closed,True)
                if stage>=5 and side>0:
                    for k in range(10):
                        f(0,y+.272+k*.229,.512,b*.207,.028,.062,"#6b5039","grille")
                for s in (-1,1):pane(f,s*b*.31,y+.876,min(1.202,b*.214),1.423)
            elif q==4:
                for s in (-1,1):pane(f,s*b*.224,y+.46,b*.381,2.067)
                f(0,y+.731,.172,b*.812,.491,.132,IRON,"rail")
            else:pane(f,0,y+.891,min(b*.493,1.574),1.416)
        else:
            if q in (1,3):
                terrace(f,-u*b*.287,y,min(2.239,b*.296),1.037,WHITE,closed)
                for s in (0,1):pane(f,u*b*(.042+.256*s),y+.849,min(b*.188,1.331),1.417)
            elif q==2:
                if not door:
                    f(0,y,.031,b*.157,p,.149,"#684b3e","shaft")
                    pane(f,0,y+.529,b*.086,2.016,.093)
                for s in (-1,1):
                    terrace(f,s*b*.185,y,min(2.142,b*.126),1.151,WHITE,False)
                    pane(f,s*b*.359,y+.839,min(b*.106,1.322),1.392)
            else:
                for s in (-1,1):pane(f,s*b*.186,y+.801,min(1.286,b*.21),1.359)
    def flank(f,b,side,j):
        y=base+j*p
        if number==J58:
            if stage>=5:
                f(0,y,.031,b*.411,p if j<n-1 else p-1.132,.099,"#e1dbcb","spine")
            if j and j<n-1:
                for s in (-1,1):terrace(f,s*b*.356,y,min(b*.24,3.257),1.318,"#ab6c57",changes>0 and (j*7+s)%8<changes)
            for s in (-1,1):
                pane(f,s*b*.108,y+.581,b*.117,1.125 if j==n-1 else 1.397)
        elif number==K17:
            if side<0:return
            f(0,y,.044,b*.516,p,.141,"#bcb8ad","panel")
            f(0,y+.197,.141,b*.109,p-.342,.341,"#a67950","screen")
            for s in (-1,1):pane(f,s*b*.189,y+.936,b*.102,1.211,.098)
        elif number==S15:
            f(0,y,.061,b*.562,p,.19,"#d4c6b5","stripe")
            terrace(f,0,y,b*.153,1.203,WHITE,False,True)
            for s in (-1,1):
                pane(f,s*b*.191,y+.81,b*.083,1.396,.132)
                pane(f,s*b*.367,y+1.013,b*.074,1.196)
        else:
            for s in (-1,1):
                pane(f,s*b*.334,y+.806,min(1.674,b*.124),1.514)
                pane(f,s*b*.112,y+.656,min(1.515,b*.102),1.754)
            f(0,y,-.018,b,.106,.157,"#b4aea2","band")
    h=n*P
    color={J58:"#d3c7b1",J20:"#dedbd1",J18:"#d4d1c5",G:"#978e7e",K17:"#b3afaa",S15:"#806755"}[number]
    cap={J58:"#756f66",J20:"#544d4e",J18:"#74665a",G:"#746e69",K17:"#494544",S15:"#b5a99a"}[number]
    if stage>=2:
        if number==G:
            # Roof plane above surrounding pavement. Lower parking level extends
            # below local grade, including the opening through each end.
            floor=-1.071
            ceiling=1.521
            box(0,floor-.13,0,w,.134,d,STONE,"slab")
            box(0,ceiling,0,w+.142,.243,d+.142,cap,"roof")
            for sign in (-1,1):
                box(0,floor,sign*(d/2-.138),w,ceiling-floor,.28,color)
                f=face(0,sign*d/2,0,sign)
                for s in (-1,1):pane(f,s*w*.385,.562,1.219,.576)
                if stage>=3:
                    count=max(4,round(w/4.439))
                    pitch=w*.682/count
                    for k in range(count):
                        u=(k+.5-.5*count)*pitch
                        f(u,1.036,.025,pitch*.791,.236,.101,"#3e3836","slot")
                        f(u,1.219,.071,pitch*.809,.089,.172,"#654c3d","hood")
                        for l in range(9):f(u+pitch*(l-4)*.091,1.046,.089,.039,.217,.045,IRON,"grille")
                    for k in range(count+1):f((k-.5*count)*pitch,0,.026,.148,1.498,.121,"#a49d90","joint")
                for side in (-1,1):
                    box(sign*(w/2-.156),floor,side*(d/4+1.151),.31,ceiling-floor,d/2-2.302,color)
                box(sign*(w*.5-1.446),floor,0,.219,ceiling-floor,4.629,"#312c29","portal")
                if stage>=5:
                    gate=face(sign*(w*.5-1.3365),0,sign,0)
                    rust="#9d593c" if sign<0 else "#696a66"
                    for s in (-1,1):
                        gate(s*2.345,floor,.769,.253,ceiling-floor,1.574,"#a19a8c","pier")
                        gate(s*1.093,floor,.065,2.146,.421,.137,rust,"kick plate")
                        for k in range(13):
                            gate(s*(.055+k*.176),floor+.362,.078,.047,ceiling-floor-.402,.099,rust,"bar")
                    for k in (0,1,2):
                        gate(0,floor+.361+k*1.061,.12,4.52,.101,.117,rust,"rail")
            if stage>=4:
                panels=max(6,round(w/3.421))
                bays=max(3,round(d/4.194))
                for i in range(panels):
                    for j in range(bays):
                        x=w*((i+.5)/panels-.5)
                        z=d*((j+.5)/bays-.5)
                        tone=("#726964","#807975","#77716b","#6f6a66")[(i*13+j*3)%4]
                        box(x,ceiling+.23,z,w/panels-.021,.076,d/bays-.019,tone,"membrane")
                for s in (-1,1):
                    box(0,ceiling+.228,s*d*.497,w+.122,.161,.193,"#958f82","edge")
                    box(s*w*.499,ceiling+.221,0,.166,.166,d+.141,"#958f82","edge")
            return rows
        p={J58:2.955,J20:2.987,J18:2.919,K17:3.018,S15:2.924}[number]
        base={J58:.483,J20:1.123,J18:1.189,K17:.255,S15:.278}[number]
        h=base+p*n
        sections=max(1,round(w/20.67)) if number==J58 else 1
        a=w/sections
        for i in range(sections):
            X=a*(i+.5-sections/2)
            if number==J58:
                fields=[(-.5,-.257,.861,color),(-.257,-.117,.814,"#b37861"),
                        (-.117,.117,.764,"#87685a"),(.117,.257,.814,"#b37861"),(.257,.5,.861,color)]
            elif number in (J20,J18):
                gap=.071 if number==J20 else .083
                red="#ac5946" if number==J20 else "#aa523c"
                fields=[(-.5,-.248,.871,color),(-.248,-gap,.981,red),(-gap,gap,.664,"#754335"),
                        (gap,.248,.981,red),(.248,.5,.871,color)]
            elif number==K17:
                half=[(.053,.151,.981,"#c6c2ba"),(.151,.29,.955,"#827e79"),
                      (.29,.387,.983,"#b7b2ac"),(.387,.493,.79,"#48453f")]
                fields=[(-r,-l,c,t) for l,r,c,t in reversed(half)]+[(-.053,.053,.886,"#a4a19a")]+half
            else:
                fields=[(-.5,-.343,.954,color),(-.343,-.178,.94,"#d4c9b5"),(-.178,.178,.963,color),
                        (.178,.343,.94,"#d4c9b5"),(.343,.5,.954,color)]
            for q,(l,r,c,tint) in enumerate(fields):
                x,b,span=X+(l+r)*a/2,(r-l)*a,d*c
                raised=number in (J20,J18) and q in (1,3)
                height=h
                if number==J58 and q in (0,4) and ((i==0 and q==0) or (i==sections-1 and q==4)):
                    height=h-1.132
                box(x,0,0,b,base+p,span-1.76 if raised else span,"#67635f" if number==K17 else STONE,"plinth")
                box(x,base+p,0,b,height-p-base,span,tint)
                box(x,height,0,b,.179,span+.139,cap,"roof")
                for side in (-1,1):
                    for j in range(n):
                        z=side*(span/2-(.88 if not j and raised else 0))
                        f=face(x,z,0,side)
                        y=base+p*j
                        if stage>=3:
                            elevation(f,b,q,side,j,y,height<h and j==n-1)
                            continue
                        count=max(1,round(b/3.164))
                        for k in range(count):
                            pane(f,(k+.5-count/2)*b/count,y+.756,b/count*.54,1.017 if height<h and j==n-1 else 1.486)
        for side in (-1,1):
            c=fields[0][2]
            f=face(side*w*fields[-1][1],0,side,0)
            count=max(2,round(c*d/3.218))
            for j in range(n):
                if stage>=3:
                    flank(f,c*d,side,j)
                    continue
                for k in range(count):pane(f,(k+.5-count/2)*c*d/count,base+p*j+.71,c*d/count*.493,1.439)
        if stage>=4:roof()
        return finalize()
    box(0,0,0,w,h,d,color)
    box(0,h,0,w+.25,.22,d+.25,cap,"roof")
    for nx,nz,size in [(0,1,w),(0,-1,w),(1,0,d),(-1,0,d)]:
        f=face(nx*w/2,nz*d/2,nx,nz)
        count=max(2,round(size/3))
        for i in range(count):
            u=(i+.5-count/2)*size/count
            for j in range(n):
                y=P*j
                pane(f,u,y+.75,size/count*.71,1.66)
    return rows
