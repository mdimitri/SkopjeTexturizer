"""Site-specific Star Aerodrom review geometry, family 120."""
import math

C,J,O,A,B,G=179607964,136172521,127517696,127517685,284497916,189887857
PLANS={C:("osm_179607964",22,14.1,5,2),
       J:("osm_136172521",100.6,28.3,8,304),
       O:("osm_127517696",120.9,18,7,33),
       A:("osm_127517685",121.1,16.9,5,301),
       B:("osm_284497916",81.5,35.8,3,7),
       G:("osm_189887857",42.8,28.3,4,37)}
LABELS={C:"St Elijah church",J:"Jane Sandanski 36",O:"23 Oktomvri 38",A:"Angel Dimovski 8",
        B:"Jane Sandanski 32a (partial)",G:"Parking 189887857"}
LIMITS={C:((19,29),(12,18),(4,6)),J:((58,150),(22,38),(5,13)),O:((53,158),(14,27),(4,10)),
        A:((52,148),(14,23),(4,10)),B:((46,110),(25,48),(2,5)),G:((30,70),(21,42),(2,7))}
VIEWS={C:[0,1,6],J:[9,23,20],O:[2,15,22],A:[15,5,4],B:[6,15,19],G:[4,13,10]}


def closeups(num,w,d,n):
    if num==C:return [[-w/2-13,2.4,0,90,8,39],[w/2+12,6,4,-72,6,47],[10,32,14,-33,-52,55],[-10,27,-16,151,-44,50]]
    s=-1 if num in (O,A) else 1
    x={J:-w*.251,O:-w*.167,A:w*.157,B:0,G:-w*.18}[num]
    return [[x,2.1,s*(d/2+13),0 if s==1 else 180,2,37],[x+5*s,max(3,2*n),s*(d/2+16),-12 if s==1 else 168,0,44],
            [x+9,3*n+22,16,-29,-50,55],[x-10,3*n+12,-21,149,-32,45]]

P=2.95
WHITE,IRON,GLASS,STONE="#eeeae0","#41494d","#596673","#a39d92"


def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number])) and 0<=changes<=4 and stage in range(7 if number==G else 6)):
        raise ValueError("outside family 120 limits")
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


        if stage>=5 and number in (A,J,O,B):
            count=max(1,round(a/1.065))
            for i in range(1,count):
                f(u+a*(i/count-.5),y,t+.142,.048,b,.047,WHITE,"mullion")
            state=round(u*13+y*7+a*3+number)%17
            if changes and state<changes*2:
                drop=b*(.226+.082*state)
                f(u,y+b-drop,t+.171,a+.071,drop,.039,"#d4cfbe","screen")
                f(u,y+b-.021,t+.132,a+.095,.104,.123,WHITE,"roller")
            f(u,y-.081,t+.087,a+.143,.059,.209,STONE,"sill")

    h=n*P
    color={C:"#dbbe8a",J:"#c3c0b9",O:"#c9b394",A:"#a85c42",B:"#c6b5a5",G:"#b5b4ae"}[number]
    cap={C:"#696360",J:"#6b6057",O:"#68584c",A:"#897c73",B:"#928679",G:"#656f77"}[number]

    def quad(A,B,C,D,tint):
        for p in (A,B,C,A,C,D):mesh["xyz"].extend(p)
        mesh["colors"].extend([tint,tint])
    def finalize():
        if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
        return rows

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
            if stage>=5:
                for k in range(1,9):f(u+size*(k/9-.5),y+.149,depth-.046,.029,.837,.049,tint,"picket")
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
        glazing(f,u,height,width*.728,2.489,IRON,"#454b50",True,3,.763)
        f(u,height+2.538,deep*.5-.041,width+.528,.208,deep+.086,shade,"canopy")
        for s in (-1,1):
            v=u+s*(width*.5+.108)
            for k in range(steps):
                f(v,(k+1)*height/steps-.021,extent-tread*(k+.5),.05,.941,.051,IRON,"post")
                f(v,(k+1)*height/steps+.88,extent-tread*(k+.5),.066,.064,tread+.021,IRON,"rail")
                if k:
                    f(v,k*height/steps+.886,extent-tread*k,.061,height/steps+.043,.061,IRON,"rail")
    def housing(f,b,q,side,base,i,end):
        for j in range(n):
            y=base+p*j
            state=(number+i*11+side*7+j*3)%11
            closed=changes>0 and state<changes*2
            if stage>=5:
                if j and changes and (j*5+i*4+q+side)%14<changes:
                    if number==J:condenser(f,b*.356,y+.178)
                    if number==O and q==1:condenser(f,-b*.321,y+.171)
                    if number==A and q==1:condenser(f,b*.314,y+.219)
                if side<0 and not j:
                    if number==O and q==1:
                        entry(f,0,min(2.84,b*.258),base,1.782,"#6f554d")
                        for s in (-1,1):
                            pane(f,s*b*.337,y+.76,min(1.558,b*.18),1.45)
                            if not end:f(s*(b*.281*.5-.088),0,2.016,.189,base+p,.226,"#765347","pier")
                        continue
                    if number==A and q==2 and not end:
                        entry(f,0,b*.768,base,2.752,"#8e7968")
                        continue
                if number==J and not j and (side>0 or end):
                    if side>0:entry(f,0,3.076,base,1.394,IRON)
                    else:glazing(f,0,.143,b*.944,p-.214,"#963734","#606964",bars=6)
                    if side>0:
                        for s in (-1,1):pane(f,s*b*.363,y+.824,min(1.605,b*.155),1.357)
                    continue
            if number==J:
                for s in (-1,1):
                    pane(f,s*b*.363,y+.824,min(1.605,b*.155),1.357)
                    tint=("#985345","#c1b09c","#ad6950","#e1ddd2")[(state+s)%4]
                    if j:
                        terrace(f,s*b*.102,y,b*.199,1.411,tint,closed if s<0 else False,s>0)
                    else:pane(f,s*b*.113,y+.389,b*.174,1.95)
                f(-b*.226,y,.341,b*.048,p,.718,"#9d968a","pier")
            elif number==O:
                f(0,y+.524,.027,b,.145,.079,"#d4c393","course")
                if q==1:
                    if end and side<0:
                        for k in range(4):pane(f,(k-1.5)*b*.226,y+.741,(.119 if k in (0,3) else .156)*b,1.469)
                    else:
                        for s in (-1,1):pane(f,s*b*.337,y+.76,min(1.558,b*.195),1.45)
                        bw=b*.281
                        if j or side>0:
                            terrace(f,0,y,bw,2.035,"#735549",closed,True)
                            for s in (-1,1):f(s*(bw*.5-.088),y,2.016,.189,p,.226,"#765347","pier")
                        else:pane(f,0,y+.522,1.482)
                else:
                    s=side*(1 if q==0 else -1)
                    pane(f,-s*b*.21,y+.773,min(1.616,b*.295),1.441)
                    terrace(f,s*b*.227,y,b*.327,1.204,"#69453e",closed,True)
                    f(-s*b*.48,y,.074,b*.052,p,.183,"#663d37","joint")
            else:
                f(0,y-.041,.022,b,.189,.135,"#ada396","frame")
                if q==1:
                    for s in (-1,1):
                        pane(f,s*b*.318,y+.887,b*.227,1.434)
                        terrace(f,s*b*.104,y,b*.207,1.278,"#bbb6a9",
                                (state+s*4)%11<changes*3)
                        f(s*b*.462,y,.055,.177,p,.16,"#aa9783","frame")
                else:
                    pane(f,0,y+.764,min(1.178,b*.429))
    def fold(x,z,a,h,b,tint,rise,along_z=False,jump=0):
        # Paired sealed roof halves. A higher lip on the second half
        # forms the short vertical flashing visible over the end wall.
        trim=color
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
    def section_roof(X,a,offset,span,i,end,top):
        def stack(x,z,rise):
            box(x,top+.128,z,.388,rise,.539,STONE,"vent")
            box(x,top+rise+.078,z,.498,.14,.604,IRON,"cap")
        if number==J:
            tint=("#a9584d","#ac9689","#82766d","#c0b49a","#ac584d","#8c7e77","#a1978b","#9a8b7b")[i%8]
            fold(X,offset,a+.043,top+.133,span+.991,tint,1.321,True,.319)
            for s in (-1,1):
                stack(X-a*.036,offset+s*span*.182,2.127)
                box(X,top+.109,offset+s*(span*.5+.598),a*.437,.23,1.752,tint,"canopy")
            if end:
                sign=-1 if not i else 1
                fold(X+sign*a*.443,offset,a*.433,top+.22,d*.274,tint,1.843)
        elif number==O:
            fold(X,0,a+.039,top+.133,d*.918,"#a16a57",1.852)
            fold(X,-d*.161,a*(.571 if end else .327),top+.147,d*.744,"#98604f",2.093,True)
            fold(X,d*.264,a*.256,top+.144,d*.687,"#905e51",1.84,True)
            for s in (-1,1):
                stack(X+s*.314*a,s*d*.068,2.313)
                stack(X+s*.259*a,s*d*.123,2.025)
        else:
            tint=("#a05c52","#867768","#ad6758","#918477","#9b5b4b","#a45949")[i%6]
            fold(X,0,a*.735,top+.121,d*.964,tint,.904)
            for s in (-1,1):
                fold(X+s*a*.42,0,a*.161,top+.137,d*.529,"#82746d",.786,True)
                stack(X+s*.092*a,d*.019,1.282)
                box(X,top+.084,s*.459*d,.323*a,.187,.134*d,STONE,"canopy")
    def grid(f,width,base,count,height):
        pitch=width/count
        for k in range(count):
            for j in range(height):
                pane(f,(k+.5-count/2)*pitch,base+j*p+.888,min(1.6,pitch*.604))
    def church():
        # East apse, transept, nave and a lower western narthex.
        H=.477*h
        X=.196*w
        R=min(.187*w,.316*d)
        D=H+.289*h
        def shell(x,a,b,levels,tint,sides=8):
            def ring(y,r):
                return [(x+math.cos((i+.5)*math.tau/sides)*r*a,y,
                         math.sin((i+.5)*math.tau/sides)*r*b) for i in range(sides)]
            last=None
            for y,r in levels:
                loop=ring(y,r)
                if last:
                    for k in range(sides):
                        quad(last[k-1],loop[k-1],loop[k],last[k],tint)
                last=loop
        box(-.032*w,0,0,.828*w,H,d*.774,color)
        box(-.389*w,0,0,.222*w,H*.74,d*.959,"#c9ac82")
        box(-.389*w,H*.74,0,.242*w,.175,d*.984,cap,"roof")
        box(.112*w,0,0,.439*w,H+.298,d,color)
        box(.112*w,H+.286,0,.458*w,.219,d*1.03,cap,"roof")
        box(-.22*w,H-.047,0,.421*w,.217,d*.818,cap,"roof")
        shell(.338*w,.175*w,.311*d,[(0,1),(H,1)],color)
        shell(.338*w,.18*w,.322*d,[(H,1),(H+.93,.68),(H+1.768,.001)],cap)
        shell(X,R,R,[(H-.021,1),(D,1)],"#d4bf9e")
        shell(X,R,R,[(D-.159,1.043),(D+.139,1.043)],IRON)
        shell(X,R,R,[(D+R*.806*math.sin(j*math.pi/24),1.019*math.cos(j*math.pi/24)+.0001)
                     for j in range(13)],cap,40)
        if stage>=3:
            # Faceted transept barrels and a shorter western vault.
            def barrel(x,z,Y,r,t,run,rotate=False):
                def spot(k,s):
                    dx=r*math.cos(k*math.pi/20)
                    y=Y+t*math.sin(k*math.pi/20)
                    dz=run*s/2
                    return (x+dz,y,z-dx) if rotate else (x+dx,y,z+dz)
                for k in range(20):
                    if stage>=4:quad(spot(k,-1),spot(k+1,-1),spot(k+1,1),spot(k,1),cap)
                    else:quad(spot(k,1),spot(k+1,1),spot(k+1,-1),spot(k,-1),cap)
                    for s in (-1,1):
                        mid=(x+run*s/2,Y,z) if rotate else (x,Y,z+run*s/2)
                        for vertex in ((mid,spot(k,s),spot(k+1,s)) if s>0 or stage<4 else (mid,spot(k+1,s),spot(k,s))):mesh["xyz"].extend(vertex)
                        mesh["colors"].append(color)
            barrel(.112*w,0,H+.369,.169*w,H*.334,d*1.024)
            barrel(-.147*w,0,H+.058,d*.209,H*.291,.492*w,True)
            barrel(-.392*w,0,H*.74+.068,d*.268,H*.291,w*.242,True)
            for s in (-1,1):
                f=face(-.209*w,s*.387*d,0,s)
                for sign in (-1,1):pane(f,sign*.057*w,1.288,.521,H*.371)
            for sign in (-1,1):
                pane(face(.338*w+.175*w*math.cos(math.pi/8),0,1,0),sign*d*.045,H*.262,.471,H*.326)
        for side in (-1,1):
            f=face(.112*w,side*d/2,0,side)
            for s in (-1,1):pane(f,s*w*.081,H*.291,.521,H*.39)
        if stage>=4:
            for k in range(8):
                t=k*math.pi/4
                co,si=math.cos(t),math.sin(t)
                for off,ww,hh,cc,tag in ((.034,.823,H*.332,"#c0a885","reveal"),(.099,.482,H*.269,"#534e45","pane")):
                    z=R*math.cos(math.pi/8)+off
                    box(X+co*z,D-.482-hh,si*z,.101,hh,ww,cc,tag,yaw=-t)
                for j in range(3):
                    z=R*math.cos(math.pi/8)+.143
                    box(X+co*z,D-.748-j*.465,si*z,.11,.08,.512,"#cab997","bar",yaw=-t)
            for k in range(40):
                t=math.pi*(2*k+1)/40
                for j in range(12):
                    # Folded metal seam with a finite width around the crown.
                    def rib(a,s):
                        ang=a*math.pi/24
                        r=R*1.022*math.cos(ang)+.021
                        return (X+math.cos(t)*r-s*.028*math.sin(t),D+R*.806*math.sin(ang),
                                math.sin(t)*r+s*.028*math.cos(t))
                    quad(rib(j,-1),rib(j+1,-1),rib(j+1,1),rib(j,1),"#4c4540")
            box(X,D+R*.801-.341,0,.101,1.411,.091,IRON,"finial")
            box(X,D+R*.801+.692,0,.102,.107,.743,IRON,"cross")
        if stage>=5:
            west=face(-w*.5,0,-1,0)
            west(0,0,.574,4.479,.145,1.169,STONE,"step")
            west(0,.141,.327,4.029,.146,.724,"#b8ab97","step")
            west(0,.284,.037,2.218,2.593,.121,"#4f3526","door")
            for s in (-1,1):
                west(s*.551,.357,.132,.934,2.423,.099,"#765039","door")
                west(s*1.286,.282,.129,.387,2.564,.316,"#e2cb9e","pier")
                west(s*1.286,2.713,.167,.518,.132,.435,STONE,"cap")
                west(s*.119,1.336,.229,.052,.322,.143,IRON,"pull")
                pane(west,s*d*.276,1.499,.534,1.947)
            for k in range(19):
                ang=(k+.5)*math.pi/19
                box(-w*.5-.147,2.85+1.285*math.sin(ang)-.177,1.285*math.cos(ang),
                    .216,.354,.32,"#e2cb9e","voussoir",roll=ang-math.pi*.5,yaw=-math.pi*.5)
                z=(k-9)*.116
                west(z,2.856,.046,.128,math.sqrt(1.23-z*z),.13,"#574337","arch")
            for s in (-1,1):
                for f,span,height in ((face(.112*w,s*d/2,0,s),.439*w,H+.298),
                                      (face(-.192*w,s*d*.387,0,s),.167*w,H),
                                      (face(-.389*w,s*d*.4795,0,s),.222*w,.74*H)):
                    f(0,0,.026,span,.419,.171,"#948370","footing")
                    for k in range(1,int(height/.42)):
                        f(0,.42*k,.008,span,.037,.023,"#b9a17f","course")
                    f(0,height-.178,.033,span,.165,.172,"#ccb38c","cornice")
        return finalize()
    def garage():
        # Wide vehicle openings flank the central stair core.
        axes=[-.493,-.419,-.277,-.109,-.036,.036,.109,.277,.419,.493]
        run=min(26,w-11.932)
        lane=min(d*.202,4.489)
        z0=d*.247
        z1=z0+lane
        for j in range(n+1):
            if stage<6 or j in (0,n):
                box(0,j*p-.032,0,w,.243,d,color,"deck")
            else:
                y=j*p-.032
                box(0,y,0,w,.243,z0*2,color,"deck")
                for sign in (-1,1):
                    box(0,y,sign*(z1+d*.5)/2,w,.243,d*.5-z1,color,"deck")
                    for side in (-1,1):
                        box(side*(w+run)/4,y,sign*(z1+z0)/2,(w-run)/2,.243,lane,color,"deck")
        if stage>=6:
            # One ramp per direction. Each floor has landings beyond the opening.
            length=math.hypot(run,p)
            for s in (-1,1):
                f=face(0,s*.211*d,0,s)
                for j in range(n-1):
                    y=(j+.5)*p
                    z=s*(z0+lane*.5)
                    angle=s*math.atan2(p,run)
                    box(0,y-.031,z,length+.059,.241,lane-.029,"#838485","ramp",roll=angle)
                    for side in (-1,1):
                        zz=z+side*(lane-.172)/2
                        box(0,y+.142,zz,length,.153,.158,"#cfbb88","kerb",roll=angle)
                        box(0,y+.279,zz,length,.641,.109,STONE,"guard",roll=angle)
                for j in range(n):
                    f(0,p*(j+1)-.302,0,w,.291,.43,"#827e78","beam")
                    for k in range(5):f(w*(k-2)*.172,p*(j+1)-.368,0,1.126,.074,.115,"#eee9d9","light")
                    for k in range(9):
                        f(w*(k-4)*.098,p*j+.201,-.047*d,.104,.019,.081*d,"#d4cbb6","stripe")
        for x in axes:
            for z in (-.489,-.211,.211,.489):
                box(w*x,0,d*z,.446,h,.464,color,"pier")
        box(0,0,(-.01 if stage>=6 else -.091)*d,.107*w,h,d*.385,"#8a8882","core")
        for s in (-1,1):
            grid(face(0,(-.01 if stage>=6 else -.091)*d+s*d*.1925,0,s),w*.107,0,2,n)
        if stage>=3:
            for j in range(1,n):
                y=j*p+.174
                for sign in (-1,1):
                    for f,span in ((face(0,sign*d/2,0,sign),w),(face(sign*w/2,0,sign,0),d)):
                        for dy in (.207,1.059):f(0,y+dy,-.17,span,.071,.061,"#bdbeb9","rail")
                        posts=round(span/1.473)
                        for i in range(posts):
                            f(span*((i+.5)/posts-.5),y,-.17,.071,1.131,.064,"#cccec9","post")
            for s in (-1,1):
                for i in (0,):
                    z=s*d*(i*.21+.105)
                    f=face(-w/2,z,-1,0)
                    for j in range(n):
                        size=d*.205
                        f(0,j*p,.116,size,p,.246,"#514e4a","screen")
                        f(0,j*p+.159,.219,size-.226,p-.355,.136,"#a6a199","field")
                        for k in range(12):
                            f(size*((k+.5)/12-.5),j*p+.179,.309,.056,p-.383,.079,"#d5cdc1","grille")
            for sign in (-1,1):
                for s in (-1,1):
                    box(sign*w*.297,p-.21,d*.488*s,.392*w,.379,.593,"#d9b752","beam")
        if stage>=4:
            top=h+3.263
            box(0,h+.121,0,w*.952,3.126,d*.947,"#6e777c","loft")
            box(0,top-.058,0,w*.972,.254,d*.957,"#a3998d","roof")
            box(-.027*w,top+.139,-.047*d,.081*w,1.687,d*.389,"#d1c7b8","service")
            box(-.027*w,top+1.792,-.047*d,.091*w,.207,d*.406,"#ece4d6","roof")
            for s in (-1,1):
                for f,span in ((face(0,s*d*.4735,0,s),w),(face(s*w*.476,0,s,0),d)):
                    glazing(f,0,h+.298,.933*span,2.597,"#b7b9b8","#768591",bars=round(span/1.26),split=0)
                    f(0,top-.337,.143,span*.972,.477,.441,"#88939e","rim")
                    f(0,h+.211,2.254,span+4.512,.337,.289,"#ae372f","truss")
                    m=round(span/3.421)
                    for k in range(m+1):
                        f(span*(k/m-.5)*.973,h+.221,1.138,.156,.297,2.41,"#a33a32","truss")
            slope=math.atan2(2.011,2.14)
            for s in (-1,1):
                for j in range(round(w/1.118)):
                    x=w*((j+.5)/round(w/1.118)-.5)*.942
                    box(x,h+1.439-.042,s*(d*.4735+1.167),3.079,.084,.09,WHITE,
                        "rafter",roll=-s*slope,yaw=-1.571)
        if stage>=5:
            f=face(0,d*.492,0,1)
            for s in (-1,1):
                glazing(f,s*w*.072,.212,.064*w,p-.222,IRON,"#4e585a",bars=2)
                for x in (.112,.412):
                    f(s*x*w,0,2.311,.313,.971,5.307,"#b0a599","retaining")
                    f(s*x*w,.939,2.311,.157,.111,5.301,"#a34937","rail")
            glazing(f,0,.212,.061*w,p-.211,WHITE,"#544e44",True,1,.756)
            for j in range(n):
                f=face(-.5*w,0,-1,0)
                for k in range(6):
                    f(0,p*j+.331+k*.399,.359,d*.411,.051,.056,"#dbcdbd","grille")
            for s in (-1,1):
                box(0,top+.176,s*d*.473,w*.973,.239,.149,IRON,"rim")
                box(s*w*.48,top+.176,0,.164,.239,d*.959,IRON,"rim")
                box(-.027*w,top+1.918,d*(s*.064-.044),.053*w,.19,d*.052,"#6e6c6a","vent")
        return finalize()
    def office():
        box(0,0,0,w*.987,h,d*.965,"#a7423a")
        box(0,h*.559,0,w,.448*h,d,"#c8c9c4","cladding")
        box(0,h,0,w+.341,.203,d+.487,"#b7b2ac","roof")
        box(0,0,d*.462,w*.125,h+.268,d*.116,"#982f28","entry")
        for side in (-1,1):
            for s in (-1,1):
                grid(face(w*.254*s,d*.4825*side,0,side),w*.38,.026,max(3,round(w*.38/3.2)),1)
        if stage>=3:
            for s in (-1,1):
                for f,size in ((face(0,d*.5*s,0,s),w),(face(w*.5*s,0,s,0),d)):
                    m=round(size/.623)
                    for k in range(m):
                        f(size*((k+.5)/m-.5),.559*h,.021,.061,h*.439,.067,"#a6aaa6","seam")
                    f(0,h*.548,.066,size,.166,.182,IRON,"edge")
                f=face(s*.4935*w,0,s,0)
                for k in range(3):
                    glazing(f,(k-1)*d*.268,.756,d*.159,2.804,bars=3)
                for k in range(round(w/5.153)):
                    f=face(0,s*d*.4825,0,s)
                    u=w*((k+.5)/round(w/5.153)-.5)
                    if abs(u)>w*.074:
                        f(u,0,.052,.283,h*.561,.173,"#862e27","pier")
        if stage>=4:
            box(0,h+.173,d*.31,w*.078,3.013,d*.358,"#c7c0b3","service")
            box(0,h+3.164,d*.31,w*.081,.162,d*.363,"#b9b0a1","cap")
            box(0,h+.189,0,w,.161,.313,WHITE,"ridge")
            for s in (-1,1):
                x=w*.294*s
                nx=max(10,round(w*.354/1.657))
                nz=max(3,round(d*.43/3.95))
                for j in range(nz):
                    z=.04*d+(j+.5)*.451*d/nz
                    box(x,h+.173,z,w*.359,.177,d*.404/nz,"#a39c93","rack")
                    for i in range(nx):
                        for k in (-1,1):
                            u=x+w*.354*((i+.5)/nx-.5)
                            box(u,h+.325,z+k*d*.098/nz,w*.354/nx-.103,.082,d*.174/nz,"#50545a","solar")
        if stage>=5:
            f=face(0,d*.52,0,1)
            glazing(f,0,.033,w*.097,3.319,WHITE,"#51585e",True,5,.794)
            f(0,3.329,1.116,w*.121,.207,2.351,"#aea99c","canopy")
            glazing(f,0,3.675,w*.091,h-4.097,IRON,"#5a626b",bars=4)
            for s in (-1,1):
                f(w*s*.056,0,2.178,.199,3.394,.192,IRON,"pier")
                box(0,h+.191,d*.502*s,w+.323,.254,.151,"#968c85","edge")
                box(w*.498*s,h+.184,0,.157,.274,d+.425,"#968c85","edge")
        return finalize()
    def apartments():
        # Image-backed section widths, independent of the total length.
        count=max(3,round(w/{J:12.583,O:20.13,A:19.61}[number]))
        if stage>=3 and number==O:count=max(3,round(w/22.771))
        a=w/count
        base={J:.244,O:1.324,A:1.352}[number]
        top=base+n*p
        for i in range(count):
            X=a*(i+.5-count/2)
            end=i in (0,count-1)
            if number==J:
                centre=d*(-.144 if end else .048 if i%2 else -.041)
                fields=[(-.5,.5,.619 if end else .582,centre,color)]
            elif number==O:
                fields=[(-.5,-.255,.839,0,color),(-.255,.255,.966 if end else .872,
                         -.015*d if end else .033*d,color),(.255,.5,.839,0,color)]
            else:
                fields=[(-.5,-.337,.484,0,color),(-.337,.337,.876,0,color),(.337,.5,.484,0,color)]
            for q,(l,r,frac,offset,tint) in enumerate(fields):
                b=(r-l)*a
                x=X+(r+l)*a*.5
                span=frac*d
                if stage>=5 and number==A and q==0 and i>1:
                    box(x,base+p,offset,b,p*(n-1),span,tint)
                    box(x,top,offset,b,.185,span+.326,cap,"roof")
                    for side in (-1,1):
                        f=face(x,offset+side*span/2,0,side)
                        f(side*(.5*b-.106),0,0,.212,base+p,.211,"#ae9b87","pier")
                        for j in range(1,n):
                            pane(f,0,base+j*p+.764,min(1.178,b*.429))
                            f(0,base+j*p-.041,.022,b,.189,.135,"#ada396","frame")
                    continue
                box(x,0,offset,b,base,span,STONE,"plinth")
                box(x,base,offset,b,n*p,span,tint)
                box(x,top,offset,b,.185,span+.326,cap,"roof")
                for side in (-1,1):
                    f=face(x,offset+side*span/2,0,side)
                    if stage>=3:
                        housing(f,b,q,side,base,i,end)
                        continue
                    grid(f,b,base,max(1,round(b/3.01)),n)
            if stage>=4:
                section_roof(X,a,offset,span,i,end,top)
            if end:
                sign=-1 if not i else 1
                _,_,frac,offset,_=fields[0]
                f=face(sign*w/2,offset,sign,0)
                if stage>=3 and number==J:
                    f(0,base+p,.704,d*.247,p*(n-1),1.451,color,"stair")
                    for j in range(n):
                        for s in (-1,1):pane(f,s*d*.049,base+j*p+.811,1.284,1.354,1.417 if j else 0)
                    continue
                grid(f,frac*d,base,max(2,round(frac*d/3.141)),n)
        return finalize()

    if stage>=2:
        p={C:2.95,J:2.839,O:2.844,A:2.838,B:3.393,G:2.854}[number]
        h=n*p
        if number==C:return church()
        if number==G:return garage()
        if number==B:return office()
        return apartments()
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
