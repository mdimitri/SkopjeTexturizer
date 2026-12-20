"""Star Aerodrom 156. Distances in metres and bearings in degrees."""
import math

J90,J94,J118,J92,L50,L48=492441632,136174332,489591139,136174335,489593266,489593264
PLANS={J90:("osm_492441632",106.2,29.3,3,306.9),
       J94:("osm_136174332",79,31.8,3,37.35),
       J118:("osm_489591139",42.7,21.5,8,37.5),
       J92:("osm_136174335",57.1,25.9,3,37),
       L50:("osm_489593266",16.7,14.4,3,36.5),
       L48:("osm_489593264",16.6,14.6,3,36.9)}
LABELS={k:"Jane Sandanski "+a for k,a in zip(PLANS,("90","94","118 (main)","92 (context)","50 (return)","48 (context return)"))}
LIMITS={J90:((76,137),(23,38),(3,7)),J94:((59,106),(26,40),(3,7)),
        J118:((36,63),(18,28),(6,13)),J92:((46,78),(21,33),(3,7)),
        L50:((14,25),(13,21),(3,7)),L48:((14,25),(13,21),(3,7))}
EXTRA_VIEWS={J94:[("osm_489591141",2)],
             J92:[("osm_489591139",0),("osm_489591139",4),("osm_489591142",4)],
             L50:[("osm_136172526",15),("osm_136172523",0)],
             L48:[("osm_136172523",0),("osm_489593263",5),("osm_136172523",12)]}
VIEWS={J90:[3,4,2],J94:[0,2,5],J118:[0,1,3],J92:[0,1,2],L50:[2,3,0],L48:[0,1,2]}


def closeups(num,w,d,n):
    x={J90:.101,J94:-.123,J92:-.27,J118:-.217,L50:.087,L48:-.111}[num]*w
    return [[x,2.1,d/2+13,0,2,41],[x-3,max(3,1.81*n),-d/2-16,170,0,44],
            [x+9,3*n+22,16,-29,-50,55],[x-10,3*n+12,-21,149,-32,45]]

P=2.95
WHITE,IRON,GLASS,STONE="#eeeae0","#41494d","#596673","#a39d92"


def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number])) and 0<=changes<=4 and stage in range(6)):
        raise ValueError("outside family 156 limits")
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
            if a<1.772 or role=="neck":continue
            if stage>=5:
                if number==J118:
                    if role=="stair" and nz>0:
                        if not j:
                            # One access between mirrored stair strips. The extra odd
                            # group on wider variants receives an independent door.
                            if (k//5)%2==0:
                                paired=k+6<len(pieces) and pieces[k+5][-1]=="stair"
                                entry(f,.5*a if paired else 0,3.012 if paired else min(2.162,a-.602),base,3.587,"#8d7261")
                            continue
                        f(.386*a,y,.066,.171,pitch,.171,"#a38c71","shaft")
                    if role=="light" and nz:
                        f(0,y+.016,.008,a,.861,.069,"#cfc7ba","panel")
                        if changes and state<=2*changes:condenser(f,-.052*a,y+.202,.776)
                    elif role=="red" and nz<0:
                        if j==0:
                            f(0,y+2.464,.923,a+.089,.157,1.936,"#725249","hood")
                            for i in (-1,1):
                                f(i*a*.403,0,1.791,.077,y+2.501,.077,"#6b5445","post")
                        if changes and state<changes*2:condenser(f,.336*a,y+.199,.72)
                    if role=="end" and nz<0:
                        f(0,y,.031,a,.198,.126,"#c9bfb1","course")
                    if role=="deck" and nz and j and changes>1 and state in (4,8):
                        depth=1.391 if nz<0 else 1.271
                        f(0,y+.884,depth+.099,1.235,.189,.298,"#865441","trough")
                        f(0,y+1.062,depth+.101,1.177,.095,.244,"#687543","foliage")
                elif number in (L48,L50):
                    if role=="stair" and nz>0:
                        if not j:
                            entry(f,0,min(a-.641,2.139),base,1.486 if number==L48 else 1.941,"#cabba7")
                            continue
                        for i in (-1,1):f(a*.419*i,y,.092,.116,pitch,.229,"#887769","flashing")
                    if role=="wing":
                        if nz<0:
                            win(0,.419,1.166,.921)
                            continue
                        if nz>0 and changes and state<=changes*3:condenser(f,.088*a,y+.169,.739)
                    if role=="join" and nx and a>=2.418 and a<4.131:
                        win(0,.29,1.048,.989)
                        continue
                    if number==L48 and nz>0 and role=="flats" and j:
                        f(.177*a,y+.026,.046,.452*a,.763,.112,"#be8e72","panel")
                    if number==L50 and nx<0 and role=="flats":
                        f(0,y,.016,a,.147,.148,"#d1bdae","band")
                else:
                    if role=="stair" and nz>0:
                        if not j:
                            entry(f,0,min(a-.631,2.158),base,{J90:2.536,J94:3.202,J92:2.674}[number],"#a88368")
                            continue
                        f(-.406*a,y,.114,.177,pitch,.264,"#986854","rib")
                    if role=="end" and nz<0 and not j:
                        entry(f,0,2.016,base,1.447,"#b6a58e")
                        for sign in (-1,1):win(.311*sign,.168)
                        continue
                    if role=="deck" and nz<0 and changes and state<changes*3:
                        condenser(f,.114*a,y+.186)
                    if role=="light" and nz>0 and a>=2.473:
                        f(0,y+.041,.038,a*.56,.752,.089,"#c7af91","panel")
                        if changes and state<=changes*2:condenser(f,.207*a,y+.174,.716)
                    if role=="deck" and nz>0 and j and changes>1:
                        if number==J90 and not closed and state%3==0:
                            f(0,y+2.462,.701,min(a*.828,3.874),.147,1.469,"#ad6047","shade")
                            f(0,y+2.292,1.369,min(a*.828,3.874),.19,.079,"#a65d42","valance")
                        if number==J94 and not closed and state%2==1:
                            f(0,y+.901,1.473,1.539,.213,.331,"#915740","trough")
                            f(0,y+1.097,1.473,1.433,.118,.254,"#637046","plants")
                        if number==J92 and state in (1,3,7):
                            terrace(f,0,y,a*.776,1.465,"#cfbca1",True)
                            continue
                    if number==J92 and role=="wing" and nz>0 and j:
                        deck(0,.71,1.242,"#b6815c",False)
                        continue
            if number==J118:
                if nx:
                    if role=="east" and nx>0 and a>7:
                        win(.297,.145)
                        deck(-.071,.366,1.261,"#d4c6ad",False)
                    elif a>10:
                        win(.321,.154)
                        win(-.301,.178)
                        deck(.014,.251,1.262,"#c1ae92",False)
                    continue
                if role=="end":
                    win(.018,.436,1.142,1.012)
                elif role=="light":
                    win(-.027,.417,1.181,.932)
                    f(a*.372,y,.056,.252,pitch,.171,WHITE,"rib")
                elif role=="red":
                    if nz<0:win(.036,.391)
                    else:deck(0,.761,1.106,"#c1af91",False)
                elif role=="deck":
                    terrace(f,0,y,a*.913,1.391 if nz<0 else 1.271,
                            "#c0aa8b" if nz<0 else "#d7c6a9",closed or (nz<0 and j==1),nz>0)
                elif role=="stair":
                    if j or nz<0:win(.031,.379,1.671,.557)
                elif role=="east":win(0,.452)
                elif role=="join" and nz<0:win(0,.37,1.246,.863)
            elif number in (L48,L50):
                if nx:
                    if a<4.131:continue
                    if role=="join":
                        win(-.016,.299,1.159,.981)
                    elif role=="wing":
                        win(.267,.207)
                        deck(-.144,.415,1.257,"#bc9c85" if number==L50 else "#d1bcb1",False)
                    else:
                        for i in (-1,1):win(i*.219,.223)
                elif role=="stair":
                    if j:win(.01,.489,1.793,.517)
                elif role=="flats":
                    if number==L50:
                        deck(0,.696,1.267,"#c2af9e",True)
                    else:
                        win(-.237,.264)
                        win(.183,.376)
                elif role=="deck":
                    if number==L48:
                        deck(.016,.812,1.368,"#b87861",False)
                    else:win(0,.559)
                elif role=="wing" and nz>0:win(0,.499)
            elif nx:
                if a<4.711:continue
                if a>9.2:
                    win(-.312,.126)
                    win(.299,.128)
                    deck(0,.302,1.171,"#d5bba4",number==J94)
                elif a>6.04:
                    for side in (-1,1):win(.226*side,.214)
                else:win(0,.312)
            elif role=="stair":
                if j or nz<0:win(.011,.431,1.768,.468)
            elif role=="deck":
                if nz>0:
                    deck(.012,.737,1.268 if number==J90 else 1.417,"#b18367" if number==J92 else "#dec8b3",number!=J92)
                else:
                    win(-.182,.329)
                    win(.229,.216,1.231,.994)
            elif role=="light":
                win(0,.427)
            elif role=="flats":
                if nz<0 and (number==J94 or k%3==0):
                    deck(0,.764,1.201,"#e1d7bc",False)
                else:
                    win(-.236,.274,1.134,.917)
                    win(.179,.401)
            elif role=="end":
                win(-.321,.152)
                win(.313,.156)
                if nz>0:deck(0,.294,1.423,"#d0b198",number==J90)
                else:win(.036,.161)
            elif role in ("elbow","wing"):
                if a>6:
                    for i in (-1,1):win(.239*i,.238)
                else:win(.019,.419)
    def quad(A,B,C,D,tint):
        for p in (A,B,C,A,C,D):mesh["xyz"].extend(p)
        mesh["colors"].extend([tint,tint])
    def fold(x,z,a,h,b,tint,rise,along_z=False,jump=0):
        # Paired sealed roof halves. A higher lip on the second half
        # forms the short vertical flashing visible over the end wall.
        trim=WHITE if number in (J118,J90,J94,J92) else tint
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
        if role=="join":
            if number==J118:
                # Match return 489591140, leave the meeting line free of overhangs.
                curb(x,z,b-.241,e-.232,.328,"#aca193")
            else:
                tone="#86665c" if number==L50 else "#806558"
                hip(x,z+.063,b+.048,top,e-.127,.795,tone)
                flue(x-.049*b,z+.288,1.394)
        elif number==J118:
            tone="#92877c" if x<0 else "#bbb0a1"
            if role=="stair":
                curb(x,z,b-.218,e-.266,.397,"#aaa092")
                box(x,top+.139,z,b*.844,1.178,e*.438,"#c4b8aa","head")
                fold(x,z,b*.916,top+1.287,e*.485,"#8e8279",.542,True)
            else:
                reach=1.433 if role=="deck" else .322
                fold(x,z,b,top,e+reach*2,tone,.862,False,.124 if role=="light" else 0)
                if role in ("end","deck","red"):
                    flue(x,z-.704,1.682)
        elif number in (L48,L50):
            if role=="stair":
                box(x,top+.113,z,b,.591,e,"#c8af97","stair")
                fold(x,z,b+.142,top+.692,e+.264,"#906f62",.69,True)
            else:
                over=1.282 if (role=="deck" and number==L48) or (role=="flats" and number==L50) else .138
                tint=("#76584e" if x<0 else "#a28675") if number==L50 else ("#7b695d" if x<0 else "#a08370")
                axis=1 if number==L50 else -1
                offset=.611*axis if role=="wing" else 0
                fold(x+offset,z+.5*over,b+abs(offset)*2,top,e+over+.147,tint,.813)
                flue(x,z-.317,1.328)
        elif role=="neck":
            curb(x,z,b-.247,e-.214,.231,STONE)
        elif role in ("end","wing","elbow"):
            tone=("#a9584a" if role=="end" else "#bea999") if number==J90 else "#d2c2a8" if number==J94 else "#98534b"
            if role=="end":
                hip(x,z,b,top,e+2.886,1.321,tone)
                for i in (-1,1):flue(x+i*b*.206,z-.457,1.944)
            else:
                fold(x,z,b,top,e+.619,tone,.947,True)
                flue(x+.169*b,z+.245,1.536)
        elif role=="stair":
            curb(x,z,b-.273,e-.271,.348,STONE)
            box(x,top+.124,z,b*.793,.747,e*.249,"#b19e8c","head")
            hip(x,z,b*.901,top+.844,e*.291,.517,"#8f8277")
        else:
            if number==J90:
                tone="#ae594d" if -.029*w<x<.152*w else "#8b8076"
            elif number==J94:
                tone="#d0c0ad" if -.017*w<x<.247*w else "#9d8b7b"
            else:tone="#948778" if x<-.142*w else "#ad9d8f"
            cut=B+.504*e
            reach=1.311 if role=="deck" else .321
            over=1.308 if role=="flats" else .254
            fold(x,(B+cut-over)*.5,b,top,cut-B+over,tone,.834)
            fold(x,(F+cut+reach)*.5,b,top,F-cut+reach,"#a96254" if number==J94 and .199*w<x<.329*w else tone,.931)
            flue(x-.146*b,cut+e*.104,1.431)
            if role=="light" and number==J90 and x>w*.35:
                box(x,top+.122,z+.217*e,b*.61,1.374,e*.176,"#dfcaba","dormer")
                if stage>=5:
                    pane(face(x,z+.305*e,0,1),0,top+.338,b*.419,.874)
                hip(x,z+.217*e,b*.674,top+1.462,e*.206,.442,"#c8594a")
    h=n*P
    color={J90:"#e1dacc",J94:"#e6dfce",J118:"#ddd3c4",J92:"#ded6ca",L50:"#e0d4c6",L48:"#ddd3bf"}[number]
    cap={J90:"#908070",J94:"#a29583",J118:"#94877a",J92:"#998775",L50:"#806259",L48:"#806353"}[number]
    if stage>=2:
        base={J90:.784,J94:.817,J92:.813,J118:.477,L50:.843,L48:.843}[number]
        pitch={J90:2.856,J94:2.871,J92:2.853,J118:2.853,L50:2.854,L48:2.854}[number]
        ground=3.09 if number==J118 else pitch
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
        if number in (J90,J94,J92):
            left,right,offset,unit={J90:(-.193,.477,-.042,17.912),J94:(-.273,.462,-.127,19.438),J92:(-.449,.218,-.141,18.836)}[number]
            if number==J90:
                part(-.506,-.389,.012,.464,color,"end")
                part(-.389,-.287,.081,.423,"#bca18e","wing")
                part(-.287,-.216,-.071,.488,"#ded5c7","elbow")
                part(-.216,left,-.032,.201,"#b99981","neck")
            elif number==J94:
                part(-.493,-.327,.057,.434,"#e8e1d6","end")
                part(-.327,left,-.012,.476,"#d4c3a9","elbow")
            else:
                part(right,.247,-.033,.162,"#bda58e","neck")
                part(.247,.411,.018,.482,"#dacaaf","end")
                part(.411,.501,.068,.412,"#b79979","wing")
            for x,a,i,count in groups(left,right,unit,2):
                back=offset-.293+(.026 if i%2 else 0)
                front=offset+.227+(.059 if i in (0,count-1) else 0)
                part(x,x+.301*a,back+.023,front,color,"flats")
                part(x+.301*a,x+.458*a,back+.081,front-.082,"#b56e56" if number!=J94 else "#b67e61","stair")
                part(x+.458*a,x+.765*a,back+.039,front-.045,"#d5bb9b","deck")
                part(x+.765*a,x+a,back-.032,front+.029,"#e9dfcf","light")
        elif number==J118:
            # At native size the lower connector meets 489591140 at x = 21.22358 m.
            for x,a,i,count in groups(-.449,.392,18.187,2):
                flip=1 if i%2==0 else -1
                def piece(lo,hi,B,F,tint,role):
                    if flip<0:lo,hi=1-hi,1-lo
                    part(x+lo*a,x+hi*a,B,F,tint,role)
                piece(0,.224,-.443,.33,"#d9cdbd","end")
                piece(.224,.409,-.378,.261,"#a35643","red")
                piece(.409,.623,-.469,.326,"#eee5d9","light")
                piece(.623,.827,-.324,.428,"#b98465","deck")
                piece(.827,1,-.219,.278,"#cabbab","stair")
            part(.392,21.22358/W,-10.75421/D,-1.00421/D,"#cbbbab","join")
            part(.392,.462,-1.00421/D,.391,color,"east")
        else:
            # North edge meets the family 153 terminal at its actual local coordinates.
            if number==L50:
                left,right,back=-7.80563/W,2.93037/W,-7.19543/D
                part(right,.46,-.233,.274,"#eaddc7","wing")
                split=-.107
            else:
                left,right,back=-1.90319/W,7.81201/W,-7.25835/D
                part(-.416,left,-.271,.351,"#dbc3ab","wing")
                split=.162
            part(left,right,back,-.185,"#cdbfaa","join")
            part(left,split,-.185,.361,color,"flats")
            part(split,split+.169,-.185,.408,"#a46753","stair")
            part(split+.169,right,-.185,.328,color,"deck")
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
            levels=(5 if number==J118 else 3) if role=="join" else n
            top=bottom(levels)
            box(x,0,z,b,base,e,STONE,"plinth")
            box(x,base,z,b,top-base,e,tint)
            box(x,top,z,b,.163,e,cap,"roof")
            if stage>=4:crown()
            for nx,nz in ((0,1),(0,-1),(-1,0),(1,0)):
                if role=="join" and (nx>0 if number==J118 else nz<0):continue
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
