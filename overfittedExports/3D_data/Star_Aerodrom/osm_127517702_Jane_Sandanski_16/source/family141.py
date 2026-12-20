"""Star Aerodrom 141. Distances in metres and bearings in degrees."""
import math

J86,J38,J16,J14,J54,J84,COURT=492439777,669305201,127517702,127517710,136172829,489591137,1338004183
PLANS={J86:("osm_492439777",23.5,17.0,5,308.4),
       J38:("osm_669305201",20.6,21.3,10,36.7),
       J16:("osm_127517702",25.4,14.7,5,299.5),
       J14:("osm_127517710",23.3,15.4,5,301),
       J54:("osm_136172829",64.4,18.6,3,308.1),
       J84:("osm_489591137",42.4,24.7,8,37.1),
       COURT:("osm_1338004183",22.1,9.6,1,307.2)}
LABELS={k:"Jane Sandanski "+a for k,a in zip(PLANS,("86 (return)","38","16","14","54","84 (partial)"))}
LABELS[COURT]="Sports court outbuilding (use uncertain)"
LIMITS={J86:((19,34),(14,26),(4,9)),J38:((17,30),(18,29),(6,15)),
        J16:((21,35),(13,22),(4,9)),J14:((20,32),(13,22),(4,9)),
        J54:((48,96),(15,26),(3,7)),J84:((35,63),(20,34),(6,13)),
        COURT:((17,32),(8,14),(1,2))}
VIEWS={J86:[1,0,6],J38:[1,7,0],J16:[0,7,5],J14:[5,0,2],
       J54:[2,0,7],J84:[2,5,8],COURT:[2,0,7]}


def closeups(num,w,d,n):
    s=1 if num in (J54,J86) else -1
    x={J54:.307,J84:.211,J38:.191,COURT:.114}.get(num,0)*w
    return [[x,2.1,s*(d/2+13),0 if s==1 else 180,2,41],[x+5*s,max(3,1.81*n),s*(d/2+16),-12 if s==1 else 168,0,44],
            [x+9,3*n+22,16,-29,-50,55],[x-10,3*n+12,-21,149,-32,45]]

P=2.95
WHITE,IRON,GLASS,STONE="#eeeae0","#41494d","#596673","#a39d92"


def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number])) and 0<=changes<=4 and stage in range(6)):
        raise ValueError("outside family 141 limits")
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
                if number==COURT:
                    if role=="gate" and nx<0:
                        glazing(f,0,y+.742,a*.586,1.634,WHITE,"#586466",False,3,.761)
                        f(0,y+.626,.221,a*.634,.149,.527,WHITE,"counter")
                        f(0,y+2.581,.417,a*.747,.19,.855,"#407060","hood")
                        for sign in (-1,1):
                            f(sign*a*.31,y+.745,.049,.12,1.864,.129,WHITE,"jamb")
                    if j==0 and role=="hall" and nz:
                        entry(f,0,min(2.558,a*.246),base,1.256,"#416554")
                        for sign in (-1,1):
                            glazing(f,sign*a*.329,y+.881,a*.227,1.699,IRON,GLASS,False,2,.741)
                            if nz>0:f(sign*a*.455,0,.129,.153,top+.036,.163,IRON,"post")
                        continue
                    if j==0 and role=="store" and nz>0:
                        f(0,base,.037,a*.576,2.528,.116,"#643d36","shutter")
                        for i in range(13):
                            f(0,base+.092+i*.187,.098,a*.575,.053,.044,"#9d7160","rib")
                        f(0,0,.188,a*.587,base,.392,STONE,"threshold")
                        continue
                if number==J86:
                    if nz>0 and role=="slot" and j==0:
                        entry(f,0,min(a-.746,2.624),base,1.433,"#c4b8aa")
                        continue
                    if role=="rose" and nz and (state<changes*2):
                        condenser(f,.242*a,y+.259,.789)
                    if role=="slot" and nz<0 and j<levels-1 and changes:
                        f(0,y+.945,1.553,1.074,.159,.265,"#885544","box")
                        f(0,y+1.068,1.553,.991,.151,.239,"#5a6c45","foliage")
                elif number==J38:
                    if role=="lobby" and nz<0:
                        if not j:
                            entry(f,0,min(a-.678,2.836),base,3.719,"#b9ae9c")
                            continue
                        for sign in (-1,1):
                            f(sign*.357*a,y,.053,.266,pitch,.163,"#ccc3b2","shaft")
                    if role=="north" and nz<0 and changes and state<=changes*2:
                        condenser(f,a*.301*(1 if mid>0 else -1),y+.243,.834)
                elif number in (J14,J16):
                    if role=="spine" and nz:
                        if nz<0 and not j:
                            entry(f,0,min(a*.318,2.476),base,1.487,"#894736")
                        else:
                            glazing(f,0,y+.938,a*.198,1.351,"#ddd5cc",GLASS,False,1,.696)
                        for sign in (-1,1):
                            f(sign*.193*a,y,.091,.092,pitch,.213,"#7f4438","downpipe")
                        if state<changes*2:
                            condenser(f,.307*a,y+.211,.796)
                    if nx and a>7:
                        for sign in (-1,1):
                            f(sign*a*.249,y,.087,.167,pitch,.213,"#a05341","reveal")
                elif number==J54 and nz:
                    if nz>0 and not j and role in ("stair","link"):
                        entry(f,0,min(2.636,a-.612),base,1.44,"#c8beae")
                        continue
                    if role=="cheek" and state<changes*2:
                        condenser(f,.125*a,y+.26,.782)
                elif number==J84 and nz:
                    if nz<0 and role=="core" and not j:
                        entry(f,.045*a,min(a-.973,2.613),base,1.964,"#bab5a6")
                        continue
                    if role=="light":
                        f(0,y,.009,a,pitch,.025,"#ccd2cb" if mid>0 else "#ded9cb","shield")
                    if role=="core" and state<changes*3:
                        condenser(f,-.147*nz*a,y+.225,.804)
            if number==J86:
                if nx:
                    if a>9:
                        win(-.311,.123)
                        win(.323,.124)
                        deck(-.062,.193,1.287,"#8a693e")
                    elif role=="side" and a>5:
                        deck(.121,.406,1.206,"#805f3b")
                    continue
                if role=="slot":
                    closed=changes>0 and state<changes
                    deck(0,.718,(1.583 if stage>=5 else 1.319) if nz<0 else 1.091,"#8b633d")
                elif role=="join":
                    if nz>0:win(0,.475)
                elif role=="stair":
                    win(0,.484,.694,1.47)
                elif role=="rose":
                    win(-.04,.49,1.225,.904)
                else:
                    win(.028,.602,.821 if j>=levels-2 else 1.298,1.345 if j>=levels-2 else .837)
            elif number==J38:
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
            elif number in (J14,J16):
                brick="#b45237" if number==J14 else "#b56646"
                if nx:
                    if a<7:continue
                    f(0,y,.031,a*.537,pitch,.103,"#ded5c8","shield")
                    win(-.116,.112,1.447,.722,.079)
                    win(.121,.122,1.408,.763,.079)
                    for sign in (-1,1):
                        deck(sign*.381,.206,.814,brick,False)
                elif role=="spine":
                    if stage<5:f(0,y,.021,a*.351,pitch,.077,brick,"panel")
                    else:
                        if nz>0 or j:f(0,y,-.021,a*.351,pitch,.083,brick,"panel")
                    for sign in (-1,1):
                        win(sign*.326,.214,1.318,.847)
                        f(sign*.326*a,y,.027,a*.254,.746,.079,brick,"panel")
                else:
                    sign=nz*(1 if role=="east" else -1)
                    f(-.161*a*sign,y,.046,a*.664,pitch,.128,"#e3dbcf","shield")
                    win(-.284*sign,.173,1.345,.842,.108)
                    if number==J14:
                        win(.015*sign,.131,1.207,1.017,.108)
                    deck(.301*sign,.322,.928 if number==J16 else .793,brick,False)
            elif number==J54:
                if nx:
                    if a>7:
                        win(-.207,.185)
                        win(.241,.162)
                    continue
                if role=="terminal":
                    for side in (-1,1):win(side*.312,.131)
                    deck(0,.332,1.002,"#b8715a",False)
                elif role=="cross":
                    win(.245*nz,.256)
                    deck(-.167*nz,.427,.965,"#eae3dc",False)
                elif role=="link":
                    win(0,.386,1.816,.517)
                else:
                    win(.024,.493,1.228 if role=="stair" else 1.42,.84)
            elif number==J84:
                if nx:
                    if a>9:
                        win(-.301,.116)
                        deck(.016,.197,1.226,"#b4a589",False)
                        win(.276,.122)
                    continue
                if role=="slot":
                    deck(.034,.721,1.214,"#c8b592",nz<0)
                elif role=="light":
                    win(0,.509,1.246,.997)
                elif role=="core":
                    win(.113*nz,.418,1.312,.911)
                    f(-.426*nz*a,y,.086,.206,pitch,.203,"#6e6964","stack")
                elif role=="edge":
                    win(.026,.517)
                else:win(0,.37)
            elif number==COURT:
                if nx:
                    if nx>0 and role=="store":
                        for u in (-.37,.37): f(a*u,y,.059,.173,ground if not j else pitch,.154,"#713427","pier")
                        f(0,y+1.178,.062,a,.167,.168,"#e2cb99","stripe")
                    continue
                if role=="store":
                    if nz<0:
                        for u in (-.205,.205):glazing(f,a*u,y+2.104,a*.337,.66,IRON,GLASS,False,2,0)
                elif role=="hall":
                    for u in (-.299,0,.299):
                        glazing(f,a*u,y+.871,a*.263,1.689,"#704338","#526365",False,2,.753)
                elif role=="gate":
                    glazing(f,0,y+.861,a*.61,1.554,WHITE,GLASS,False,2,.728)

    def quad(A,B,C,D,tint):
        for p in (A,B,C,A,C,D):mesh["xyz"].extend(p)
        mesh["colors"].extend([tint,tint])
    def fold(x,z,a,h,b,tint,rise,along_z=False,jump=0):
        # Paired sealed roof halves. A higher lip on the second half
        # forms the short vertical flashing visible over the end wall.
        trim=WHITE if number in (J38,J54,J84,J86) else tint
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
        if number==J86:
            if role=="join":
                curb(x,z,b-.241,e-.232,.432,"#a79a86")
                box(x,top+.141,z,b,.158,e,"#978979","cap")
            elif role in ("side","rose"):
                extra=.977 if k==5 else 0
                fold(x+extra*.5,z,b+extra,top,e+.989,"#8a7f75" if k!=5 else "#b8ab96",.991,stage<5)
                for side in (-1,1):flue(x+.40,z+e*side*.253,1.565)
            elif role=="slot":
                box(x,top-.109,z,b,.304,e+(3.243 if stage>=5 else 2.663),"#dfd5c9","soffit")
                fold(x,z,b,top,e+(3.243 if stage>=5 else 2.663),"#a6907f",.946,stage<5)
            else:
                box(x,top+.109,z,b,1.114,e*.481,"#b6a48c","lift")
                fold(x,z,b,top+1.193,e*.516,"#a5927c",.771,True)
                curb(x,z,b-.21,e-.214,.44,STONE)
        elif number==J38:
            if role=="beam":
                box(x,top+.072,z,b*.473,2.127,e*.916,"#c0ab9d","plant")
                hip(x,z,b*.504,top+2.157,e*.956,.636,"#7f7062")
            elif role in ("lobby","service"):
                curb(x,z,b-.22,e-.218,.443,STONE)
            else:
                side=-1 if x<0 else 1
                tint="#965046" if x<0 else "#b27462"
                if role=="north":
                    hip(x+side*.594,z-.101,b+1.372,top,e+.241,1.092,tint)
                else:
                    fold(x+side*.448,z+.642,b+1.073,top,e+1.379,tint,1.192)
                for sign in (-1,1):flue(x+sign*b*.21,z-.572,1.826)
        elif number in (J14,J16):
            if k:return
            # Single ridge over all three spans with projecting crossheads.
            tone="#a15f50" if number==J16 else "#ac9580"
            fold(0,0,w*.96+1.986,top,d*.922+2.078,tone,1.24,False,.124)
            for sign in (-1,1):
                box(0,top-.17,sign*(d*.461+.989),w*.96+1.986,.447,.177,cap,"fascia")
                box(sign*(w*.48+.95),top-.17,0,.165,.447,d*.922+2.078,cap,"fascia")
                for i in range(4):
                    flue(w*(i-1.5)*.212,sign*d*(.189 if i%3==0 else .109),1.847,.411)
                box(0,top-.012,sign*(d*.461+1.048),w*.338,.369,.861,cap,"cornice")
            box(0,top+1.157,0,w*.377,.52,1.002,"#c9b9a2" if number==J16 else "#624e45","ridge light")
        elif number==J54:
            if role=="terminal":
                hip(x,z,b+.338,top,e+1.947,1.016,"#9f9282")
                for sign in (-1,1):flue(x+sign*b*.215,z+.272,1.735)
            elif role=="link":
                fold(x,z,b,top,e,"#d1c5b3",.543,True)
            else:
                tone="#bd856b" if x<0 or x>.314*w else "#a16b5d"
                split=B+e*.49
                hip(x,(B+split)*.5-.211,b,top,split-B+.422,.756,tone)
                fold(x,(F+split)*.5+.533,b,top,F-split+1.066,"#bba586" if .112*w<x<.314*w else tone,.894)
                if role=="cross":
                    for sign in (-1,1):flue(x+sign*.736,z+sign*e*.179,1.449)
        elif number==J84:
            if role=="join":
                curb(x,z,b-.233,e-.233,.324,STONE)
                return
            if role=="core":
                box(x,top+.124,z,b*.899,1.408,e*.397,"#c1b19b","lift")
                fold(x,z,b*.967,top+1.483,e*.417,"#9b8b7c",.758,True)
                curb(x,z,b-.223,e-.22,.461,STONE)
                return
            tone="#a08f80" if x<0 else "#b8ad99"
            bump=1.338 if role=="slot" else .384
            over=.982 if k==len(pieces)-1 else 0
            fold(x+.5*over,z,b+over,top,e+2*bump,tone,.907,True)
            for sign in (-1,1):flue(x+.296,z+sign*.211*e,1.421)
        else:
            if k==1:
                fold(.121*w,0,w*.754+.325,top,d+.445,"#547064",.867)
            if role=="gate":
                hip(x,z,b+.616,top,e+.375,.681,"#587265")
    h=n*P
    color={J86:"#e2d3c0",J38:"#aa694d",J16:"#c28464",J14:"#bd7558",
           J54:"#ded7c9",J84:"#dbd1c6",COURT:"#ad5340"}[number]
    cap={J86:"#ad8473",J38:"#807367",J16:"#985b47",J14:"#884335",
         J54:"#a48a79",J84:"#998779",COURT:"#88654b"}[number]
    if stage>=2:
        base={J86:.835,J38:.62,J16:.735,J14:.689,J54:.771,J84:.832,COURT:.206}[number]
        pitch={J86:2.853,J38:2.775,J16:2.829,J14:2.839,J54:2.854,J84:2.841,COURT:3.133}[number]
        ground={COURT:3.451,J84:2.92,J38:3.017}.get(number,pitch)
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
        if number==J86:
            # Local X seam is the family 138 end plane.
            part(-12.042038/23.5,-.294,-.127,.416,"#d4c7b9","join")
            part(-.294,-.122,-.497,.479,"#dbd6ca","side")
            part(-.122,.059,-.408,.466,"#975b56","rose")
            part(.059,.186,-.376,.301,"#bb8075","slot")
            part(.186,.317,-.42,.379,"#dfd0c0","stair")
            part(.317,.474,-.49,.411,"#e2daca","side")
        elif number==J38:
            part(-.467,-.119,-.491,-.067,color,"north")
            part(.119,.463,-.492,-.067,"#b46a4e","north")
            part(-.119,.119,-.338,-.067,"#a19d8a","lobby")
            part(-.367,.374,-.067,.109,"#dfd6c6","beam")
            part(-.496,-.056,.109,.467,"#af6348","south")
            part(-.056,.112,.109,.322,"#d5c9b8","service")
            part(.112,.484,.109,.449,color,"south")
        elif number in (J16,J14):
            delta=.015 if number==J16 else -.006
            part(-.478,-.179,-.45,.445,color,"west")
            part(-.179,.166,-.516+delta,.505,"#ded2c5","spine")
            part(.166,.479,-.463,.451,color,"east")
        elif number==J54:
            part(-.481,-.269,-.482,.162,"#cfccbb","terminal")
            part(-.269,-.202,-.364,.363,"#e7e2d7","link")
            for x,a,i,count in groups(-.202,.497,15.018,2):
                part(x,x+.47*a,-.467,.427,color,"cross")
                part(x+.47*a,x+.727*a,-.354,.318,"#a96955","stair")
                part(x+.727*a,x+a,-.417,.443,"#d0c2b9","cheek")
        elif number==J84:
            part(-21.29/42.4,-.413,5.2/24.7,.497,"#c0ab9d","join")
            for x,a,i,count in groups(-.413,.472,18.678,2):
                side=1 if i%2 else -1
                part(x,x+.211*a,-.439 if side<0 else -.311,.392,"#c4bcb2","edge")
                part(x+.211*a,x+.439*a,-.302,.344,"#dccfbe","slot")
                part(x+.439*a,x+.703*a,-.395,.432,"#b88d87" if side<0 else "#938886","core")
                part(x+.703*a,x+a,-.45 if side>0 else -.243,.336,"#dad8cd","light")
        else:
            part(-.497,-.253,-.436,.457,"#995747","gate")
            part(-.253,.183,-.447,.269,"#994339","hall")
            part(.183,.496,-.465,.451,"#ae4f3d","store")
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
                if role=="join" and nx<0:continue
                f=face(border,mid,nx,0) if nx else face(mid,border,0,nz)
                yield f,r-l,mid
        for k,(l,r,B,F,tint,role) in enumerate(pieces):
            x=(l+r)/2
            z=(B+F)/2
            b,e=r-l,F-B
            levels=n
            if number==J84 and role=="join":levels=n-3
            if number==COURT and role=="gate":levels=1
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
