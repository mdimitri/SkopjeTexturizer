"""Star Aerodrom 138. Distances in metres and bearings in degrees."""
import math

J116,J60,J32,J62,J86,J106,J108=489591142,136172516,136172523,136172520,492439776,604418670,604418671
PLANS={J116:("osm_489591142",24.6,19.5,5,36.7),
       J60:("osm_136172516",65,20.4,5,306.4),
       J32:("osm_136172523",61.8,20.6,9,38.2),
       J62:("osm_136172520",66,17.92,5,308.8),
       J86:("osm_492439776",89.4,22.6,8,308.4),
       J106:("osm_604418670",24.15,22.45,9,38),
       J108:("osm_604418671",24.15,22.45,9,38)}
LABELS={k:"Jane Sandanski "+a for k,a in zip(PLANS,("116 (return)","60","32","62","86","106","108"))}
LIMITS={J116:((21,35),(17,26),(4,9)),J60:((48,96),(17,29),(4,10)),
        J32:((47,90),(17,27),(6,13)),J62:((50,92),(15,26),(4,10)),
        J86:((68,109),(18,29),(6,12)),J106:((20,32),(18,31),(6,14)),
        J108:((20,32),(18,31),(6,14))}
VIEWS={J116:[3,0,1],J60:[1,7,3],J32:[0,2,9],J62:[1,2,8],J86:[0,3,7],
       J106:[10,3,0],J108:[1,6,0]}


def closeups(num,w,d,n):
    s=1 if num in (J60,J62) else -1
    x={J60:.348,J62:.333,J32:-.313,J86:.394}.get(num,0)*w
    return [[x,2.1,s*(d/2+13),0 if s==1 else 180,2,41],[x+5*s,max(3,1.81*n),s*(d/2+16),-12 if s==1 else 168,0,44],
            [x+9,3*n+22,16,-29,-50,55],[x-10,3*n+12,-21,149,-32,45]]

P=2.95
WHITE,IRON,GLASS,STONE="#eeeae0","#41494d","#596673","#a39d92"


def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number])) and 0<=changes<=4 and stage in range(6)):
        raise ValueError("outside family 138 limits")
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
                # Alterations use the same local planes as the affected bays.
                if j==0:
                    if (number==J116 and role=="porch" and nz<0):
                        entry(f,-a*.111,2.351,base,1.67,"#e8e3d9")
                        glazing(f,a*.289,base+.498,a*.292,1.783,WHITE,GLASS,False,1)
                        continue
                    if ((role=="stair" and number in (J60,J62) and nz>0) or
                        (role=="link" and number in (J60,J62) and nz>0) or
                        (role=="path" and number==J32 and nz<0) or
                        (role=="stair" and number==J86 and nz<0)):
                        entry(f,0,min(2.69,a-.63),base,1.415 if number!=J32 else 1.01,"#dad2c5")
                        continue
                    if number in (J106,J108):
                        if nx==1 and role=="link":
                            # Lobby lies below the first residential gallery.
                            entry(f,0,min(a-.656,2.839),.307,4.35,WHITE)
                            for sign in (-1,1):
                                f(sign*(min(a-.656,2.839)*.5+.081),0,3.951,.177,2.909,.167,STONE,"portico")
                            continue
                        if nz and (role=="north")==bool(nz<0):
                            for sign in (-1,1):
                                glazing(f,sign*a*.174,.346,1.13,.584,IRON,"#40474a",False,1,0)
                if number in (J106,J108) and nz and (role=="north")==bool(nz<0):
                    if changes and state<changes*2+1:
                        condenser(f,(.188 if state%2 else -.192)*a,y+.282,.786)
                    if changes and (j+number)%4==1:
                        u=a*.302
                        f(u,y+.994,1.061,1.015,.181,.254,"#9d634d","planter")
                        f(u,y+1.15,1.061,.942,.164,.236,"#656941","foliage")
                if number==J86 and role=="main" and nz and changes and state<changes*2:
                    condenser(f,-.17*a,y+.724,.846)
                if number in (J60,J62) and role=="right" and nz and changes and state<changes*2:
                    condenser(f,(1 if number==J60 else -1)*nz*.316*a,y+.243,.85)
                if number==J32 and role=="end" and nz:
                    sign=1 if mid*nz>0 else -1
                    if changes and state<changes*2:
                        condenser(f,-sign*a*.336,y+.282,.944)
                    f(-sign*a*.076,y+.784,.082,a*.267,.109,.183,"#e7ded5","band")
                if number==J116 and role=="porch" and nz<0 and state<changes*3:
                    condenser(f,.337*a,y+.276,.788)
            if number in (J106,J108):
                if nx:
                    if role=="link":
                        # East lobby is at grade, galleries span the central cut above.
                        if j:
                            for side in (-1,1):
                                terrace(f,side*a*.231,y,a*.422,2.095,"#8a6c4a",False,True)
                    elif number==J108 and role=="north" and j==levels-1 and nx>0:
                        win(-.092,.083,.583,1.29)
                    else:
                        f(0,y,.016,a,pitch,.058,"#f6f3eb","shield")
                elif (role=="north")==bool(nz>0):
                    # Only small lights within the two tower slots.
                    win(.083,.138,.722,1.176)
                else:
                    for side in (-1,1):
                        win(side*.424,.066,1.218,.918)
                        win(side*.193,.083,1.262,.879)
                        win(side*.066,.078,1.272,.849)
                        closed=changes>0 and (state+side*7)%23<changes
                        deck(side*.302,.104,1.045,"#9d784b" if number==J106 else "#856344")
            elif number==J116:
                if nx:
                    if a>6:
                        win(-.246,.155)
                        win(.237,.203)
                elif role=="porch":
                    if nz<0:win(0,.564,1.366,.915)
                    else:deck(0,.6,.971,"#b2755e",False)
                elif role=="side" and a>6:
                    win(-.265,.23)
                    deck(.14,.41,1.154,"#dad0be",False)
                elif role=="joint":win(.03,.443)
                else:win(0,.442,1.364,.841)
            elif number in (J60,J62):
                sense=1 if number==J60 else -1
                if nx:
                    if a>7:
                        win(-.271,.155)
                        win(.279,.131,1.344)
                        if number==J60 or nx<0:deck(0,.22,.893,"#ad694e",False)
                    continue
                sign=sense*nz
                if role=="stair":
                    win(0,.541,1.146,1.015)
                elif role=="link":
                    win(0,.326,1.763,.53)
                elif role=="side":
                    if number==J60:win(0,.558)
                elif role=="cross":
                    win(.262*sign,.223)
                    deck(-.161*sign,.461,1.024,"#e1d7c3" if number==J60 else "#c5b8ab",False)
                elif role=="right":
                    win(.333*sign,.178)
                    win(.075*sign,.173)
                    deck(-.251*sign,.312,1.211,"#ae6851" if nz<0 else "#ded5c7",nz<0)
                else:
                    win(.234*sign,.275)
                    deck(-.159*sign,.475,1.038,"#ae6a52" if nz>0 else "#e2d6c5",False)
            elif number==J32:
                if nx:
                    if stage>=5 and a>10 and j==levels-1:
                        f(0,top-.136,.642,min(a*.22,4.01),.221,1.433,WHITE,'soffit')
                    if a>10:
                        win(-.338,.113)
                        win(.335,.122)
                        deck(0,.202,1.092,"#ba664b",False)
                    continue
                if role=="end":
                    side=1 if mid*nz>0 else -1
                    closed=changes>0 and (j in (1,2,3) or state<changes)
                    f(-side*a*.072,y,.028,a*.264,pitch,.095,"#a85045","brick")
                    deck(side*.269,.412,1.324,"#ebe9e1",False)
                    win(-side*.076,.211,1.248,1.016,.063)
                    win(-side*.336,.16)
                elif role=="center":
                    if k%2:deck(0,.726,1.195,"#ddd7cc",False)
                    else:
                        win(-.213,.339)
                        win(.213,.339)
                elif role=="path":win(0,.371,1.81,.591)
                else:
                    win(0,.548,1.328,.928)
                    f(0,y+.275,.025,a,.11,.086,"#dccfc0","course")
            elif number==J86:
                if nx:
                    if a>8:
                        win(.361,.105)
                        win(.187,.112)
                        deck(-.114,.176,1.143,"#82623e")
                        win(-.339,.099)
                    continue
                if role=="corner":
                    win(-.263*nz,.243)
                    deck(.164*nz,.387,1.345,"#96734c")
                elif role=="main":
                    win(.242,.301,1.404,.811)
                    win(-.189,.216,.692,1.475)
                else:win(0,.484,1.37,.823)

    def quad(A,B,C,D,tint):
        for p in (A,B,C,A,C,D):mesh["xyz"].extend(p)
        mesh["colors"].extend([tint,tint])
    def fold(x,z,a,h,b,tint,rise,along_z=False,jump=0):
        # Paired sealed roof halves. A higher lip on the second half
        # forms the short vertical flashing visible over the end wall.
        trim=WHITE if number in (J116,J60,J32,J62,J86) else tint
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
        if number==J116:
            # Roof returns stay inside both native party lines.
            if role in ("bar","side") and k!=3:
                fold(x,z,b,top,e,"#9f9182",.695,True)
                if k==1:
                    for side in (-1,1):flue(x-.702,z+side*e*.23,1.485)
            elif role=="porch":
                fold(x,z,b,top,e,"#a39c90",.834,True)
                flue(x+.5,z-e*.197,1.303)
            else:
                box(x,top+.15,z,b,.134,e,"#968577","cap")
                curb(x,z,b-.241,e-.236,.36,"#9f8c7c")
        elif number in (J60,J62):
            warm="#bd684f" if number==J60 else "#a56253"
            accent="#989087" if number==J60 else "#a9725e"
            if role=="cross":
                hip(x,z,b,top,e,1.155,"#b6aea2" if number==J60 else "#9d7265")
                flue(x+.62,z+.55,1.827)
                flue(x-.62,z-.55,1.805)
            elif role in ("side","link","stair"):
                box(x,top+.114,z,b,.195,e,"#b3a793","cap")
                curb(x,z,b-.201,e-.201,.513,"#b8ab9d")
                if role=="stair":
                    box(x,top+.194,z,b*.795,1.23,e*.415,"#d4ccbd","lift")
                    fold(x,z,b*.833,top+1.404,e*.448,warm,.568)
            else:
                cut=B+e*.409
                tone=warm if (x>.06*w if number==J60 else x<-.047*w) else accent
                if stage>=5 and number==J62 and -.259*w<x<-.059*w:tone="#c3b4a1"
                hip(x,(B+cut)*.5-.087,b,top,cut-B+.174,.906,warm if k%2 else tone)
                fold(x,(F+cut)*.5+.169,b,top,F-cut+.338,tone,1.142,False,.14)
                for side in (-1,1):
                    flue(x+side*b*.218,cut-.784,1.38)
                    flue(x+side*b*.218,cut+e*.249,2.01)
        elif number==J32:
            if role=="end":
                cut=B+e*.422
                fold(x,(B+cut)*.5-.712,b+.327,top,cut-B+1.424,"#776965",1.097)
                hip(x,(F+cut)*.5+.701,b+.42,top,F-cut+1.402,1.521,"#a76756" if x<0 else "#cabaa6")
                for side in (-1,1):
                    flue(x+side*b*.21,B+.184*e,1.71)
                    flue(x+side*b*.218,F-.273*e,2.106)
            elif role=="path":
                box(x,top+.132,z,b*.95,1.675,e*.617,"#cabdb0","lift")
                fold(x,z,b,top+1.758,e*.649,"#9a8f84",.672,True)
            else:
                fold(x,z,b,top,e,"#a38c7b" if k%2 else "#aba499",.765,True)
                for side in (-1,1):flue(x+.355,z+side*e*.219,1.514)
        elif number==J86:
            if role=="stair":
                box(x,top+.094,z,b*.868,1.131,e*.602,"#d7cabe","lift")
                fold(x,z,b*.944,top+1.151,e*.646,"#998c80",.734,True)
                curb(x,z,b-.21,e-.224,.485,"#a69886")
            else:
                tone="#9d6057" if k==6 else "#8a7f75"
                cut=B+e*.512
                fold(x,(B+cut)*.5-.431,b,top,cut-B+.862,tone,.853)
                fold(x,(F+cut)*.5+.324,b,top,F-cut+.648,"#b8ab96" if k%2 else tone,.847)
                for side in (-1,1):flue(x+side*.574,z+side*e*.241,1.523)
        else:
            if role=="link":
                box(x,top+.102,z,b*.592,1.423,e*.844,"#cfc6ba","lift")
                hip(x,z,b*.632,top+1.427,e*.881,.524,"#b5a998")
            else:
                side=-1 if role=="north" else 1
                tone="#8c8175" if side<0 else "#b1a597"
                fold(x,z+side*.407,b+.489,top,e+1.235,tone,1.216,False,.131)
                for j in range(4):
                    flue(x+b*(j-1.5)*.242,z+(.823 if j%2 else -.656),1.994)
                for s in (-1,1):
                    box(x+s*b*.302,top-.099,z+side*(e*.5+.604),b*.228,.214,1.49,"#544b45","soffit")
    h=n*P
    color={J116:"#dbcebf",J60:"#d3cbbb",J32:"#e5dfd1",J62:"#d4d0c5",
           J86:"#e2d3c0",J106:"#e6ded1",J108:"#e4daca"}[number]
    cap={J116:"#ab8779",J60:"#9e9084",J32:"#b5927b",J62:"#927a70",
         J86:"#ad8473",J106:"#90827c",J108:"#a08679"}[number]
    if stage>=2:
        base={J116:.474,J60:.847,J62:.752,J32:.506,J86:.835,J106:1.291,J108:1.32}[number]
        pitch={J116:2.853,J60:2.82,J62:2.817,J32:2.784,J86:2.853,J106:2.805,J108:2.805}[number]
        ground={J116:3.09,J32:2.876}.get(number,pitch)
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
        if number==J116:
            part(-.443,-.34,-.279,.484,"#bea391","bar")
            part(-.34,.014,-.334,10.34233/19.5,color,"side")
            part(.014,.25,-.471,10.34233/19.5,"#eee2d8","porch")
            part(.25,8.31791/24.6,-.453,10.34233/19.5,"#9f6556","side")
            part(8.31791/24.6,13.74231/24.6,-.395,-1.056847/19.5,"#d1c7bb","joint")
        elif number in (J60,J62):
            flip=1 if number==J60 else -1
            def slab(l,r,b,c,t,role):
                part(l if flip==1 else -r,r if flip==1 else -l,b,c,t,role)
            slab(-.496,-.442,-.314,.311,"#c1b6a2","side")
            slab(-.442,-.306,-.39,.445,color,"cross")
            slab(-.306,-.257,-.438,.221,"#ece4d9","link")
            for x,a,i,count in groups(-.257,.494,23.643,2):
                slab(x,x+a*.334,-.472,.356,color,"left")
                slab(x+a*.334,x+a*.518,-.289,.254,"#bb7259","stair")
                slab(x+a*.518,x+a,-.48,.384,"#dfdcd2","right")
        elif number==J32:
            part(-.498,-.321,-.491,.492,color,"end")
            part(-.321,-.239,-.241,.383,"#a76a58","stone")
            for x,a,i,count in groups(-.239,.239,14.47,2):
                part(x,x+.39*a,-.14,.453,color,"center")
                part(x+.39*a,x+.624*a,-.045,.326,"#b35b4a","path")
                part(x+.624*a,x+a,-.143,.45,color,"center")
            part(.239,.321,-.242,.388,"#a45140","stone")
            part(.321,.498,-.493,.49,color,"end")
        elif number==J86:
            for x,a,i,count in groups(-.499,.499,18.336,4):
                flip=1 if i%2==0 else -1
                off=.014 if flip>0 else -.029
                part(x,x+.339*a,-.355+off,.47,"#ded5c9","main")
                part(x+.339*a,x+.581*a,-.248+off,.36,"#bea29a" if i>=count-2 else "#d7cdbf","stair")
                part(x+.581*a,x+a,-.479+off,.458,"#c58b81" if i>=count-2 else color,"corner")
        else:
            part(-.484,.484,-.415,-.092,color,"north")
            part(-.272,.272,-.092,.092,"#d0c1ae","link")
            part(-.482,.482,.092,.408,color,"south")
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
                if number==J116 and ((role=="joint" and nz==1) or (nx==1 and role=="side" and k==3)):continue
                if number==J86 and k==len(pieces)-1 and nx==1:continue
                f=face(border,mid,nx,0) if nx else face(mid,border,0,nz)
                yield f,r-l,mid
        for k,(l,r,B,F,tint,role) in enumerate(pieces):
            x=(l+r)/2
            z=(B+F)/2
            b,e=r-l,F-B
            levels=n
            if number==J86 and k>=len(pieces)-6:levels=n-3
            top=bottom(levels)
            box(x,0,z,b,base,e,STONE,"plinth")
            box(x,base,z,b,top-base,e,tint)
            box(x,top,z,b,.163,e,cap,"roof")
            if stage>=5 and number==J86 and k==len(pieces)-1:
                # Only the negative-Z section is shared with the offset neighbor.
                f=face(r,d*.207,1,0)
                for j in range(levels):
                    pane(f,0,bottom(j)+.853,1.668)
                    pane(f,d*.153,bottom(j)+1.437,1.163,.718)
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
