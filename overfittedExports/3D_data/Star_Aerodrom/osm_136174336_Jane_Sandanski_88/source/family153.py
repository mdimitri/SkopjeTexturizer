"""Star Aerodrom 153. Distances in metres and bearings in degrees."""
import math

J66,A6,J50,J88,J40,BAKE,CAFE,J48=1148476089,127517716,489593265,136174336,136172826,1499931512,1576221216,489593263
PLANS={J66:("osm_1148476089",22.6,21.6,8,37.6),
       A6:("osm_127517716",40.1,12,5,32.3),
       J50:("osm_489593265",61,19.1,4,36.5),
       J88:("osm_136174336",138,26.3,5,34.1),
       J40:("osm_136172826",20.6,21.3,8,36.8),
       BAKE:("osm_1499931512",16.9,7.8,1,306.5),
       CAFE:("osm_1576221216",18.8,7.8,1,306.2),
       J48:("osm_489593263",55.2,16.9,4,36.9)}
LABELS={J66:"Jane Sandanski 66",A6:"Angel Dimovski 6",J50:"Jane Sandanski 50",
        J88:"Jane Sandanski 88",J40:"Jane Sandanski 40",BAKE:"Bakery pavilion",
        CAFE:"Retail pavilion",J48:"Jane Sandanski 48"}
LIMITS={J66:((19,31),(18,32),(5,13)),A6:((32,66),(11,19),(3,9)),
        J50:((44,83),(16,28),(3,8)),J88:((84,170),(20,38),(4,9)),
        J40:((17,30),(18,29),(6,15)),BAKE:((13,23),(7,12),(1,2)),
        CAFE:((14,27),(7,12),(1,2)),J48:((43,76),(15,26),(3,8))}
VIEWS={J66:[0,1,3],A6:[4,3,0],J50:[2,3,0],J88:[6,0,1],J40:[0,1,4],
       BAKE:[2,1,0],CAFE:[0,2,1],J48:[3,0,1]}


def closeups(num,w,d,n):
    if num in (J66,A6):
        s=-1 if num==J66 else 1
        return [[s*(w/2+13),2,0,-90*s,2,41],[s*(w/2+17),1.87*n,3,-90*s+10,1,45],
                [w/2+13,3*n+17,10,-61,-38,55],[0,3*n+19,-21,180,-41,53]]
    s=1 if num in (CAFE,A6) else -1
    x={J50:.202,J40:.183,J88:-.214,J48:-.276}.get(num,0)*w
    return [[x,2.1,s*(d/2+12),0 if s==1 else 180,2,41],[x+5*s,max(3,1.81*n),s*(d/2+16),-12 if s==1 else 168,0,44],
            [x+9,3*n+22,16,-29,-50,55],[x-10,3*n+12,-21,149,-32,45]]

P=2.95
WHITE,IRON,GLASS,STONE="#eeeae0","#41494d","#596673","#a39d92"


def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number])) and 0<=changes<=4 and (stage in range(6) or stage==7 and number==136174336)):
        raise ValueError("outside family 153 limits")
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
            if changes and state<changes*2 and not (number==J66 and role in ('west','east') and b==1.461):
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
            if stage>=3:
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
            f(u,y+.995,.5*depth,size,pitch-.995,depth,tint,"enclosure")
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
    def facade(f,a,mid,nx,nz):
        for j in range(levels):
            y=bottom(j)
            state=(number+k*11+j*7+nx*3+nz*5)%17
            closed=changes>0 and state<changes*2
            def win(u=.0,size=.27,h=1.382,sill=.828,t=0):
                pane(f,u*a,y+sill,min(2.745,size*a),h,t)
            def deck(u,size,depth,tint=WHITE,rail=True):
                terrace(f,u*a,y,min(3.622,a*size),depth,tint,closed,rail)
            if stage>=5:
                if number in (J48,J50,J88):
                    if role=="landing" and nz<0 and a>=2.256:
                        if not j:
                            entry(f,0,min(2.162,a-.606),base,1.486 if number==J48 else 1.941,"#cabba7")
                            continue
                        for i in (-1,1):
                            f(a*.418*i,y,.092,.116,pitch,.229,"#887769","flashing")
                    elif role=="flats" and nz<0 and a>2.42:
                        if k%2==0 and j and number!=J88:
                            f(-a*.195,y+.03,.031,.532*a,.783,.193,"#c79e84" if number==J48 else "#c1b19b","panel")
                        if changes and state<=changes*2 and not (k%2 and number==J48):
                            condenser(f,a*.261,y+.197,min(.84,a*.372))
                    elif role=="bay" and nz<0 and a>2.604 and number==J50 and k%2:
                        terrace(f,0,y,min(3.753,a*.83),1.33,"#ded2ba",closed,False)
                        continue
                    elif role=="bay" and nz>0 and number==J88:
                        if k%2==0 and j in (1,levels-1):
                            terrace(f,0,y,min(4.44,a*.832),1.692,"#c69871",closed,True)
                            continue
                    elif role=="nose" and nx<0:
                        f(-.238*a,y,.085,a*.424,pitch,.192,"#cc9358","panel")
                        win(-.228,.161,1.367,.827,.166)
                        continue
                    elif role=="return" and nx<0 and a>2.7:
                        win(0,.381,1.477,.806)
                        continue
                    if role=="terminal" and nx and a>3 and a<.458*d:
                        win(0,.414)
                        continue
                elif number==J40:
                    if role=="lobby" and nz<0:
                        if not j:
                            entry(f,0,min(2.832,a-.621),base,3.669,"#c7c0b3")
                            continue
                        for sign in (-1,1):f(a*sign*.358,y,.054,.271,pitch,.143,"#c0b5ac","rib")
                    elif role=="north" and nz<0 and j and changes and state<changes*2:
                        condenser(f,(.306 if mid>0 else -.306)*a,y+.282,.793)
                elif number==A6:
                    if role=="bay" and nz<0 and not j:
                        entry(f,0,min(a-.641,2.139),base,1.529,"#8a765b")
                        continue
                    if nz>0 and role=="side" and a>2.298 and j and changes and state<=changes*2:
                        condenser(f,.114*a,y+.172,.772)
                    if nx>0 and a>.621*d:
                        if j==levels-1:
                            f(-.231*a,y+pitch-.238,1.017,.512*a,.123,2.117,"#514437","shade")
                            for i in range(-2,3):
                                pos=-a*.231+i*.817
                                f(pos,y+.176,1.109,.735,.809,.107,"#baa994","inset")
                                f(pos,y+.246,1.168,.558,.644,.036,"#8d8275","relief")
                elif number==J66:
                    if not j and (nx or nz<0) and a>5:
                        f(0,y+2.997,.288,a+.183,.309,.706,"#72675e","fascia")
                        if nx<0:
                            f(0,y+2.914,.764,a,.102,1.624,"#6b7565","awning")
                    elif not j and nz>0 and role=="hub":
                        entry(f,0,min(a-.847,2.62),base,2.848,"#b7aaa0")
                        continue
                    if nx<0 and role=="slot":
                        glazing(f,0,y,a-.216,pitch,IRON,"#798896",False,1,.834)
                        continue
                    if nx and role=="north" and a>.251*d and j and changes and state<=changes*3:
                        condenser(f,.162*a,y+.184,.762)
                    if nx and role in ("west","east") and a>.392*d and j:
                        for u0 in (-.121,.121):
                            f(u0*a,y+2.258,.135,.201*a,.141,.201,WHITE,"roller")
                            if changes and (j==levels-1 or state<changes*2):
                                f(u0*a,y+1.508,.178,.192*a,.773,.039,"#d1caba","shade")
                elif number in (BAKE,CAFE) and a>1.82:
                    if (nz or nx>0) and number==BAKE:
                        f(0,y+2.931,.193,a+.129,.686,.491,"#aa8d64","frieze")
                        f(0,y+2.908,.322,a+.084,.077,.467,"#ded5b4","edge")
                        if nx>0:
                            for q in (-1,1):
                                f(q*.324*a,y,.153,a*.249,1.095,.346,"#a18c6f","case")
                                f(q*.324*a,y+1.046,.253,a*.257,.086,.557,"#d1c8b7","counter")
                    if (nx>0 or nz>0) and number==CAFE:
                        if nx>0:f(0,y+2.808,.164,a+.174,1.331,.708,"#313738","marquee")
                        count=max(1,round(a/.348))
                        for i in range(count):
                            f(a*((i+.5)/count-.5),y+2.612,.499,a/count-.009,.132,1.091,
                              "#b7a688" if i%2 else "#d2c49f","awning")
                        for sign in (-1,1):f(sign*.453*a,y+.011,.564,.048,2.677,.064,IRON,"support")
                        f(0,y+2.45,.966,a,.21,.076,"#b5906e","hem")
            if number in (CAFE,BAKE):
                if a<1.835:continue
                if nx<0:
                    if j:win(0,.52,1.023,1.077)
                    else:glazing(f,0,y+.021,1.437,2.447,IRON,"#566366",True,1)
                    continue
                count=max(1,round(a/(1.523 if number==BAKE else 2.013)))
                if stage>=5 and nx>0 and number==BAKE:count=max(3,count if count%2 else count-1)
                frame="#b19672" if number==BAKE else "#363b3e"
                width0=a/count
                for i in range(count):
                    u=width0*(i+.5-count*.5)
                    active=nx and i==count//2 and not j
                    glass="#5c6262" if number==CAFE else "#756e61"
                    glazing(f,u,y+(.014 if active else .137),width0-.038,2.783 if active else 2.66,frame,glass,active,1 if active or number==CAFE else 0,.832)
                    f(u-width0*.5+.039,y,.078,.099,ground-.047,.223,frame,"post")
                f(0,y+2.812,.111,a+.107,.462,.334,frame,"fascia")
            elif number==J66:
                if a<2.117:continue
                if not j and (nx or nz<0) and a>5:
                    count=max(2,round(a/2.29))
                    for i in range(count):
                        u=(i+.5-count*.5)*a/count
                        door=i==1
                        glazing(f,u,y+.092,a/count-.137,2.861,IRON,"#5a6666",door,1,.752)
                    continue
                f(0,y-.012,.031,a,.284,.194,"#e1dacc","beam")
                for side in (-1,1):
                    f(a*side*.475,y+.015,.059,.303,pitch,.153,WHITE,"pier")
                if nx and role in ("west","east") and a>.396*d:
                    for side in (-1,1):
                        terrace(f,side*a*.374,y,min(a*.234,2.971),1.436,"#d4cfc5",closed and side<0)
                        win(.121*side,.167 if stage>=5 else .193,1.461,.755)
                elif nx and role=="north" and a>.251*d:
                    win(.215,.338,1.388,.881)
                elif nz<0 and role=="north":
                    for i in (-1,0,1):
                        if i==0:deck(0,.213,1.284,"#d4d0c6",False)
                        else:
                            win(.411*i,.121)
                            win(.218*i,.147,1.162,.935)
                elif nz>0:
                    if role=="hub":win(0,.443,1.728,.484)
                    elif a>4:
                        win(-.25,.331)
                        deck(.19,.427,1.324,"#dfd7c8",False)
                elif nx:win(0,.356,1.766,.397)
            elif number==J40:
                if nx:
                    if a>6:
                        deck(-.164*nx,.409,1.093,"#d6cdb9",False)
                        win(.237*nx,.232)
                    elif role=="beam":
                        win(.012,.414,1.457,.84)
                    continue
                if role=="north" and nz<0:
                    sign=1 if mid>0 else -1
                    # Mirrored concrete stair lights flanked by blind brick.
                    f(.286*a*sign,y,.057,.424*a,pitch,.135,"#c0b8a8","screenWall")
                    win(.308*sign,.263,1.228,.963,.123)
                    for t in (-.475,.077):
                        f(a*t*sign,y,.074,.268,pitch,.188,"#c2b9a2","pier")
                    f(-a*.195*sign,y,.075,a*.567,.226,.179,"#c4b8a7","course")
                elif role=="lobby":
                    win(.018,.371,1.882,.458)
                elif role=="south":
                    sign=1 if mid>0 else -1
                    win(.27*sign,.207)
                    deck(-.148*sign,.464,1.241,"#ddd4bd",False)
                elif role=="service":
                    win(0,.479)
            elif number==A6:
                if a<2.293:continue
                f(0,y,.048,a+.043,.228,.201,"#b6a48a","course")
                if nx:
                    if a<.623*d:continue
                    f(0,y,.051,.23,pitch,.221,"#9f947e","pier")
                    f(.468*a,y,.062,.27,pitch,.237,"#a49580","pier")
                    terrace(f,-a*.231,y,min(4.715,.435*a),1.084,"#b7b0a1",nx>0 and j==levels-1 or closed,False)
                elif role=="bay" and nz>0:
                    terrace(f,0,y,a-.097,1.414,"#cfc2b0",closed,True)
                elif role=="bay":
                    if j:win(0,.392,1.781,.449)
                else:win(0,.568)
            else:
                if a<2.27 or role=="bridge":continue
                if nx:
                    if a<.459*d:continue
                    if number==J88 and role=="nose":
                        f(-.278*a,y,.033,a*.415,pitch,.126,"#c69263","panel")
                        win(-.273,.124,1.431,.784,.11)
                    elif role in ("return","terminal"):
                        for i in (-1,1):win(i*.224,.182)
                    else:
                        win(.213,.14)
                        win(-.238,.128,1.139,.957)
                elif role=="landing":
                    if j or nz>0:win(.047,.426,1.808,.541)
                elif role=="terminal":
                    if nz<0 and a>5:
                        for i in (-1,1):win(.23*i,.24)
                elif role in ("nose","return"):
                    if a>9:
                        for i in (-1,0,1):win(i*.309,.144)
                    else:win(.041,.363)
                elif role=="bay":
                    if nz>0:
                        depth={J50:1.291,J48:1.414,J88:1.66}[number]
                        deck(0,.81,depth,"#b77664" if number==J48 else "#c5b196",number==J50)
                        if number==J88 and a>5.984:
                            for i in (-1,1):win(.404*i,.116,1.214,.951)
                    else:
                        for i in [-1,1]:win(i*.223,.31,1.355,.884)
                elif role=="flats":
                    if nz>0 and number==J88:
                        win(-.257,.283)
                        deck(.206,.423,1.189,"#d6ccbb",False)
                    elif number==J48 and nz<0 and k%2:
                        deck(0,.774,1.067,"#af7361",False)
                    else:
                        win(-.193,.423)
                        win(.278,.244,1.133,.925)

    def quad(A,B,C,D,tint):
        for p in (A,B,C,A,C,D):mesh["xyz"].extend(p)
        mesh["colors"].extend([tint,tint])
    def fold(x,z,a,h,b,tint,rise,along_z=False,jump=0):
        # Paired sealed roof halves. A higher lip on the second half
        # forms the short vertical flashing visible over the end wall.
        trim=WHITE if number in (J66,J40,J88,J48,J50) else tint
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


    def crown():
        def flue(u,v,rise,size=.452):
            box(u,top+.142,v,size,rise,size,"#93897e","flue")
            box(u,top+.117+rise,v,size+.142,.112,size+.159,IRON,"cap")
        def curb(u,v,width,length,rise,tone):
            for side in (-1,1):
                box(u,top+.141,v+side*length*.5,width+.194,rise,.184,tone,"parapet")
                box(u+side*width*.5,top+.141,v,.184,rise,length,tone,"parapet")
        if stage==7 and number==J88:
            if k:return
            # Western spur, broad cross ridge and asymmetric inner returns
            # traced independently of the count of residential modules.
            fold(-.410*w,.207*d,.038*w,top,.455*d,"#9c4941",.966,True)
            hip(-.329*w,.165*d,.124*w,top,.62*d,1.219,"#aca08e")
            box(-.303*w,top+.128,-.102*d,.063*w,.332,.126*d,STONE,"curb")
            fold(-.303*w,-.102*d,.063*w,top+.451,.126*d,"#b6aea1",.513)
            cuts=(-.267,-.167,-.036,.138,.244,.335,.428,.478)
            for i,(l,r) in enumerate(zip(cuts,cuts[1:])):
                L=(r-l)*w
                u=(r+l)*.5*w
                tone=("#aba28f","#b09e8c","#955047","#975049","#93483f","#995849","#ad9987")[i]
                back=(-.39,-.448,-.489,-.434,-.392,-.449,-.362)[i]*d
                front=(.196,.157,.211,.152,.182,.264,.198)[i]*d
                if i==2 or i==4:
                    fold(u,(front+back)*.5,L,top,front-back,tone,1.696 if i==2 else 1.231,True)
                else:
                    hip(u,(back+front)*.5,L,top,front-back,1.41 if i!=3 else 1.814,tone)
                for side in (-1,1):
                    q=.176 if i in (0,2,5) else .293
                    flue(u+side*q*L,back*.594 if side>0 else front*.347,1.723+.064*i)
            for j,(l,r,B,F,_,kind) in enumerate(pieces[2:]):
                mid=.5*(l+r)
                if kind=="landing":
                    Z=B+.058*d
                    box(mid,top+.11,Z,r-l,1.166,.212*d,"#b9ae9d","stair")
                    fold(mid,Z,r-l,top+1.251,.225*d,"#8e5147" if mid>-.14*w else STONE,.487)
                elif kind=="bay":
                    hip(mid,F-.007*d,r-l,top,.164*d,.561,"#d4c6b5")
                else:
                    box(mid,top+.118,F-.029*d,r-l,.209,.118*d,"#cbbbab","curb")
        elif number==J66:
            if role in ("west","east"):
                sign=1 if role=="east" else -1
                fold(x+.816*sign,z+.213,b+1.723,top,e+.676,"#ae7468",1.219)
                f=face(x+sign*(b*.5+1.652),z+.213,sign,0)
                f(0,top-.127,-.048,e+.726,.558,.181,"#c4c0b9","edge")
                for i in (-1,1):flue(x+b*.192*i,z+.391*i,1.744)
            elif role=="hub":
                curb(x,z,b-.232,e-.216,.376,"#a09687")
                box(x,top+.141,z-.622,b*.968,1.818,e*.428,"#c4b099","plant")
                hip(x,z-.622,b+.154,top+1.842,e*.519,.614,"#877568")
            elif role=="north":
                fold(x,z-.513,b+.761,top,e+1.277,"#a36457",.911)
                for i in (-1,1):flue(x+.219*b*i,z-.47,1.616)
            else:curb(x,z,b-.23,e-.249,.252,STONE)
        elif number==A6:
            if role=="bay":
                left=k==1
                right=k==len(pieces)-2
                coverage=w*.985/(len(pieces)/3)
                offset=.657*(int(right)-int(left))
                if stage>=5 and right:
                    box(.492*w,top-.176,-.041*d,1.291,.334,.931*d,"#aa9681","fascia")
                tone="#998c7c" if right else "#a45c4a" if x<0 else "#915e4d"
                hip(x+offset,-.044*d,coverage+.055+abs(offset)*2,top,d*1.058,1.194,tone)
                for i in (-1,1):
                    flue(x+i*1.147,z+1.091*i,1.744)
                if x<0:
                    box(x,top+.142,-.31*d,2.489,1.127,d*.251,"#a58976","dormer")
                    box(x,top+1.256,-.31*d,2.713,.167,d*.307,tone,"roof")
                    pane(face(x,-.4355*d,0,-1),0,top+.263,1.827,.809)
        elif number==J40:
            if role=="beam":
                box(x,top+.072,z,b*.473,2.127,e*.916,"#c0ab9d","plant")
                hip(x,z,b*.504,top+2.157,e*.956,.636,"#7f7062")
            elif role in ("lobby","service"):
                curb(x,z,b-.22,e-.218,.443,STONE)
            else:
                side=-1 if x<0 else 1
                tint="#965046" if x<0 else "#b57361" if role=="north" else "#cab7a3"
                if role=="north":
                    hip(x+side*.594,z-.101,b+1.372,top,e+.241,1.092,tint)
                else:
                    fold(x+side*.448,z+.642,b+1.073,top,e+1.379,tint,1.192)
                for sign in (-1,1):flue(x+sign*b*.21,z-.572,1.826)
        elif number in (BAKE,CAFE):
            if k:return
            if number==BAKE:
                box(.004*w,top+.13,0,.898*w,.196,d*.959,"#81837e","roof")
                curb(.004*w,0,w*.886,d*.948,.288,"#bca985")
                for i in (-.188,.286):
                    flue(i*w,.212*d,.793,.591)
                    box(i*w,top+.152,.212*d,.921,.242,.934,STONE,"curb")
            else:
                box(.022*w,top+.109,-.025*d,.86*w,.189,d*.941,"#c1b399","roof")
                for i in range(-2,3):
                    box(w*(.022+.166*i),top+.284,-.025*d,.067,.088,d*.951,STONE,"seam")
                for sign in (-1,1):
                    box(.022*w,top+.197,d*(-.025+sign*.462),w*.871,.166,.208,IRON,"gutter")
        elif role=="terminal":
            hip(x,z-.171,b+.293,top,e+.252,1.56,"#995448" if number==J50 else "#865245")
            flue(x+.216*b,z-.473,1.918)
        elif role=="bridge":
            curb(x,z,b-.208,e-.217,.312,STONE)
        elif number==J88:
            if role in ("nose","return"):
                hip(x,z,b+.421,top,e+.617,1.474,"#a95643" if role=="nose" else "#aea18d")
            elif role=="landing":
                box(x,top+.112,z,b-.042,.449,e-.087,"#9d7163","stair")
                hip(x,z,b+.139,top+.518,e+.344,.767,"#98604f")
            else:
                tint="#b0997e" if x<-.145*w or x>.425*w else "#98574c"
                fold(x,z+.562,b,top,e+1.488,tint,1.304,True)
                for s in (-1,1):flue(x+s*b*.193,z-.605,1.806)
        else:
            palette=("#a9584a","#985348","#c1ad9c","#a95d51") if number==J50 else ("#9f6053","#88786c","#a2604e","#876956")
            tone=palette[((k-2)//3)%len(palette)]
            if role=="landing":
                box(x,top+.104,z,b,.613,e,"#c8af97","stair")
                fold(x,z,b+.17,top+.692,e+.317,tone,.744,True)
            else:
                reach=1.288 if role=="bay" else .265
                fold(x,z+reach*.5,b,top,e+reach+.426,tone,1.163)
                flue(x+.117*b,z+.546,1.73)
    h=n*P
    color={J66:"#a75b46",A6:"#ad705a",J50:"#e6decf",J88:"#ddd6c9",J40:"#ad694e",BAKE:"#d6ba99",CAFE:"#4f5050",J48:"#e3dcd1"}[number]
    cap={J66:"#958477",A6:"#7c5948",J50:"#ae644e",J88:"#a46f50",J40:"#8a7666",BAKE:"#786a59",CAFE:"#535756",J48:"#a76552"}[number]
    if stage>=2:
        base={J66:.211,A6:.719,J50:.843,J48:.843,J88:.813,J40:.638,BAKE:.151,CAFE:.123}[number]
        pitch={J66:2.913,A6:2.843,J50:2.854,J48:2.854,J88:2.962,J40:2.803,BAKE:3.353,CAFE:3.318}[number]
        ground={J66:3.703,J40:3.022,BAKE:3.597,CAFE:3.614}.get(number,pitch)
        def bottom(j):
            return base if j==0 else base+ground+pitch*(j-1)
        total=bottom(n)
        pieces=[]
        def part(l,r,back,front,tint,role):
            assert l<r and back<front
            pieces.append((l*w,r*w,back*d,front*d,tint,role))
        def groups(l,r,target,minimum=1):
            count=max(minimum,round(w*(r-l)/target))
            span=(r-l)/count
            for i in range(count):
                yield l+span*i,span,i,count
        if number==J66:
            part(-.394,.371,-.461,-.163,"#b0604c","north")
            part(-.297,.349,-.163,-.064,"#93857b","slot")
            part(-.46,-.162,-.064,.374,color,"west")
            part(-.162,.052,-.064,.31,"#dbccc0","hub")
            part(.052,.411,-.064,.396,"#a95f50","east")
        elif number==A6:
            for x,a,i,count in groups(-.492,.493,10.03,3):
                part(x,x+.348*a,-.439,.424,color,"side")
                part(x+.348*a,x+.692*a,-.481,.352,"#aa735d","bay")
                part(x+.692*a,x+a,-.401,.441,color,"edge")
        elif number in (J50,J48):
            sign=1 if number==J50 else -1
            def span(l,r,back,front,tint,label):
                if sign<0:l,r=-r,-l
                part(l,r,back,front,tint,label)
            span(-.491,-.315,-.033,.5,"#dbd0c0","terminal")
            span(-.315,-.284,.026,.29,"#ae8672","bridge")
            for x,a,i,count in groups(-.284,.489,12.4,3):
                step=(.04 if i==count-1 else -.012 if i==0 else .015)
                span(x,x+a*.344,-.418+step,.302,color,"flats")
                span(x+a*.344,x+a*.593,-.44+step,.216,"#a36454","landing")
                span(x+a*.593,x+a,-.366+step,.279,"#ebdfce","bay")
        elif number==J88:
            part(-.429,-.391,-.007,.423,"#e1cfc3","nose")
            part(-.391,-.267,-.139,.465,"#cfbb9d","return")
            for x,a,i,count in groups(-.267,.478,17.713,4):
                step=.038 if i in (0,count-2) else -.037
                part(x,x+.426*a,-.462,.221+step,color,"flats")
                part(x+.426*a,x+.657*a,-.493,.126,"#c79c71","landing")
                part(x+.657*a,x+a,-.408,.254+step,"#d1c5b2","bay")
        elif number==J40:
            part(-.472,-.121,-.481,-.085,color,"north")
            part(.121,.464,-.485,-.085,"#ac624d","north")
            part(-.121,.121,-.346,-.085,"#978678","lobby")
            part(-.376,.389,-.085,.106,"#e4d8c8","beam")
            part(-.472,-.072,.106,.483,"#ad6550","south")
            part(-.072,.104,.106,.314,"#d8c4ac","service")
            part(.104,.449,.106,.445,color,"south")
        elif number==BAKE:
            part(-.412,-.19,-.371,.277,"#998370","service")
            part(-.19,.166,-.361,.404,color,"case")
            part(.166,.425,-.303,.412,"#dbc1a1","front")
        else:
            part(-.388,-.146,-.419,.387,"#474445","service")
            part(-.146,.318,-.391,.321,color,"case")
            part(.318,.434,-.353,.274,"#605953","front")
        def exposed(i,nx,nz):
            l,r,B,F,_,_=pieces[i]
            side=nx or nz
            lo,hi,border=(B,F,r if nx>0 else l) if nx else (l,r,F if nz>0 else B)
            spans=[(lo,hi)]
            for j,(L,R,Y,Z,_,_) in enumerate(pieces):
                if i==j:continue
                a,c,edge=(Y,Z,L if nx>0 else R) if nx else (L,R,Y if nz>0 else Z)
                if abs(border-edge)>.0001:continue
                spans=[(v,t) for u,q in spans for v,t in ((u,min(a,q)),(max(u,c),q)) if v+.001<t]
            for l,r in spans:
                mid=(l+r)/2
                f=face(border,mid,nx,0) if nx else face(mid,border,0,nz)
                yield f,r-l,mid
        for k,(l,r,B,F,tint,role) in enumerate(pieces):
            x=(l+r)/2
            z=(B+F)/2
            b,e=r-l,F-B
            levels=n-1 if (number in (J48,J50) and role in ("terminal","bridge")) or (number==J66 and role in ("north","slot")) else n
            top=bottom(levels)
            box(x,0,z,b,base,e,STONE,"plinth")
            box(x,base,z,b,top-base,e,tint)
            box(x,top,z,b,.163,e,cap,"roof")
            if stage>=4:crown()
            for nx,nz in ((0,1),(0,-1),(-1,0),(1,0)):
                for f,span,mid in exposed(k,nx,nz):
                    if span<1.6:continue
                    if stage>=3:
                        facade(f,span,mid,nx,nz)
                        continue
                    cells=max(1,round(span/3.233))
                    unit=span/cells
                    for j in range(levels):
                        for i in range(cells):pane(f,(i+.5-cells/2)*unit,bottom(j)+.597,min(1.698,unit*.544))
        return finalize() if stage>=4 else rows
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
