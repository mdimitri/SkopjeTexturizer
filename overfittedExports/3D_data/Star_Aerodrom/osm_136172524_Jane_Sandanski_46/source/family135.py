"""Star Aerodrom 135. Distances in metres and bearings in degrees."""
import math

J98,J56,J16,J46,J22,K46,K44,V7=488877136,189887853,489591141,136172524,127517689,127517723,127517707,660789868
PLANS={J98:("osm_488877136",21.01,23.72,6,307),
       J56:("osm_189887853",60.57,17.64,5,37.4),
       J16:("osm_489591141",76.4,25.79,8,36.7),
       J46:("osm_136172524",76.69,29.8,3,305),
       J22:("osm_127517689",68.26,16.76,5,37),
       K46:("osm_127517723",60.5,40.6,5,301),
       K44:("osm_127517707",58.31,39.5,6,301),
       V7:("osm_660789868",45.34,16.87,8,302)}
LABELS={J98:"Jane Sandanski 98 (west)",J56:"Jane Sandanski 56",
        J16:"Jane Sandanski 116 (partial)",J46:"Jane Sandanski 46",
        J22:"Jane Sandanski 22",K46:"Kosta Novakovic 46 (partial)",
        K44:"Kosta Novakovic 44",V7:"Vasko Karangelevski 7"}
LIMITS={J98:((17,32),(19,34),(5,11)),J56:((44,83),(15,26),(4,10)),
        J16:((56,99),(20,38),(6,13)),J46:((54,97),(23,39),(3,7)),
        J22:((49,96),(14,24),(4,10)),K46:((46,78),(34,53),(4,11)),
        K44:((44,78),(34,53),(4,11)),V7:((32,68),(14,26),(5,14))}
VIEWS={J98:[4,3,5],J56:[2,1,4],J16:[13,0,4],J46:[4,9,5],J22:[2,9,5],
       K46:[13,9,1],K44:[8,0,6],V7:[5,2,1]}


def closeups(num,w,d,n):
    if num in (J98,J46):
        return [[-w/2-13,2,0,90,3,41],[-w/2-16,1.971*n,4,79,0,43],
                [-w*.396-11,3*n+22,16,34,-50,55],[-w*.38,3*n+12,-21,149,-32,45]]
    s=1 if num in (J56,K44,K46) else -1
    x={J56:.334,J16:.319,J22:.197,K46:-.158,K44:-.168,V7:.234}[num]*w
    return [[x,2.1,s*(d/2+13),0 if s==1 else 180,2,41],[x+5*s,max(3,1.81*n),s*(d/2+16),-12 if s==1 else 168,0,44],
            [x+9,3*n+22,16,-29,-50,55],[x-10,3*n+12,-21,149,-32,45]]

P=2.95
WHITE,IRON,GLASS,STONE="#eeeae0","#41494d","#596673","#a39d92"


def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number])) and 0<=changes<=4 and stage in range(7 if number in (K44,K46,V7) else 6)):
        raise ValueError("outside family 135 limits")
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
                if number==J98:
                    if not j and nx<0 and a>3.548:
                        if role=="tower":
                            entry(f,0,min(2.612,a*.461),base,1.311,"#7f5644")
                            for s in (-1,1):
                                glazing(f,s*.348*a,base+.113,a*.222,2.573,IRON,"#404443",bars=1)
                        else:glazing(f,0,.49,a*.71,2.395,IRON,bars=2)
                        continue
                elif number==J56:
                    if role=="stair" and nz:
                        if j==0 and nz>0:
                            entry(f,0,min(a-.641,2.273),base,1.531,STONE)
                            continue
                        for side in (-1,1):
                            f(side*.372*a,y,.217,.227*a,pitch,.489,"#945d3d","pier")
                    if not j and nz>0 and role!="stair":
                        f(0,.179,.037,a*.269,.359,.127,IRON,"vent")
                    if changes and state<=changes+1 and role=="bay" and nz:
                        condenser(f,.294*a,y+.159)
                elif number==J16:
                    if not j and role=="stair" and nz<0:
                        entry(f,0,min(a*.555,2.673),base,2.042,"#ceb590")
                        for s in (-1,1):win(s*.378,.143,1.628,.668)
                        continue
                    if not j and role=="red" and nz<0:
                        glazing(f,0,.52,a*.837,2.546,"#886750","#635953",bars=2)
                        continue
                    if changes and state<=changes+2 and nz and role=="red":
                        condenser(f,-.147*a,y+.171)
                elif number==J46:
                    if not j and role=="stair" and nz<0:
                        entry(f,0,min(2.178,a-.687),base,1.559,STONE)
                        continue
                    if not j and nx<0 and a>.394*d:
                        for s in (-1,1):win(s*.112,.077,.926,.973)
                        continue
                    if changes and state<=changes+2 and role=="bay" and nz:
                        condenser(f,.171*a,y+.147)
                elif number==J22:
                    if nz and role=="stair" and not j:
                        entry(f,0,min(2.31,a-.628),base,1.93,"#6e5947")
                        continue
                    if nz and role!="stair" and changes and state<=changes+1:
                        condenser(f,0,y+.151)
                elif number in (K44,K46):
                    if not j and number==K44:
                        f(0,0,.034,a,base+ground,.147,"#a3998a","concrete")
                        if a>3.631 and (nz>0 or nx<0 and role=="east"):
                            count=max(1,round(a/3.211))
                            unit=a/count
                            for m in range(count):
                                u=unit*(m+.5-count*.5)
                                if m==0 and (role=="light" or role=="east" and nx<0):
                                    if stage>=6:
                                        for s in (-1,1):
                                            f(u+s*unit*.438,.013,.341,unit*.103,base+ground,.767,"#b6ad98","jamb")
                                        f(u,2.526,.369,unit*.964,.279,.804,"#c4bbac","lintel")
                                        f(u,.019,.443,unit*.768,.094,.961,STONE,"threshold")
                                    glazing(f,u,.016,unit*.779,2.42,WHITE,"#434849",True,1,.539)
                                else:
                                    f(u,.016,.138,unit*.949,2.174,.163,"#74695f","opening")
                                    for s in (-1,1):
                                        f(u+s*unit*.224,.021,.229,.442*unit,2.079,.062,"#aaa39d","garage")
                                        f(u+s*.117,1.146,.279,.127,.044,.058,IRON,"handle")
                        elif a>=3:glazing(f,0,1.776,a*.361,.586,IRON,bars=1,split=0)
                        continue
                    if not j and number==K46 and role=="light" and nz>0:
                        entry(f,0,min(2.442,a-.683),base,1.618,STONE)
                        continue
                    if a>4.466 and (role in ("light","east","return") or nx and role=="step"):
                        f(0,y+.113,.071,a,pitch-.141,.171,"#bcae99","infill")
                        f(0,y,.034,a,.218,.323,"#b6ad98","band")
                        count=max(2,round(a/2.608))
                        for m in range(count):
                            u=(m+.5)/count-.5
                            if stage>=6:
                                if m%2 or role=="east":
                                    f((u-.47/count)*a,y,.169,a*.161/count,pitch,.156,color,"brick")
                                if not m and (role=="light" and nz==1 or role=="east" and nx<0):
                                    f(u*a,y,.323,a*.928/count,.16,.688,STONE,"slab")
                                    for s in (-1,1):
                                        f((u+.438*s/count)*a,y,.423,a*.062/count,pitch,.944,"#968c78","jamb")
                                    f(u*a,y+.169,.633,a*.87/count,.812,.126,"#c4b8a2","guard")
                                    for i in (-1,0,1):
                                        f(a*(u+i*.282/count),y+.213,.706,a*.243/count,.698,.039,"#d1c9b8","detail")
                                    glazing(face(x+u*a,F+.151,0,1) if nz else face(l-.148,mid+u*a,-1,0),0,y+.254,a*.724/count,2.142,IRON,bars=2)
                                    continue
                            else:
                                f((u-.419/count)*a,y,.169,a*.114/count,pitch,.073,color,"brick")
                            win(u,.666/count,t=.152)
                            if changes and (state+m*3)%17<changes+1:
                                condenser(face(x,F+.148 if nz>0 else B-.148,0,nz) if nz else face(r+.148 if nx>0 else l-.148,mid,nx,0),u*a,y+.222,.757)
                        continue
                elif number==V7:
                    if nz and role=="wall":
                        if not j and nz<0 and k%6==0:
                            entry(f,0,min(a-.688,2.691),base,1.288,IRON)
                            continue
                        f(a*.454,y,.114,.117,pitch,.247,"#786e63","spout")
                        if changes and state<=changes*3:condenser(f,.113*a,y+.23)
            if number==J98:
                if nx<0 and role=="tower":
                    f(0,y,.362,a,pitch,.752,"#b46e64","tower")
                elif nx<0 and a>3.517:
                    deck(.184*(1 if k==0 else -1),.533,1.473,"#b1856f")
                elif nz and a>9:
                    f(-.266*a,y,.121,a*.33,pitch,.278,WHITE,"cheek")
                    deck(-.001,.191,1.425,"#b68c6b")
                    deck(.268,.219,1.438,"#c4a688")
                elif a>3.6:win(0,.334)
            elif number==J56:
                if nz and role=="stair":
                    glazing(f,0,y+.016,a*.459,pitch-.027,"#714c34","#505a5a",bars=1,split=.382)
                elif nz>0:
                    if role=="bay":
                        f(0,y,.093,.421*a,pitch,.219,"#ae705b","panel")
                        win(0,.206,t=.149)
                        for s in (-1,1):win(s*.361,.188)
                    else:win(.276,.245)
                elif nz<0:
                    win(.226,.22)
                    deck(-.216,.424,1.361,WHITE,False)
                elif nx and a>.601*d:
                    win(-.134,.129)
                    deck(.335*nx,.278,1.242,"#b6a387",False)
            elif number==J16:
                if nz:
                    if role=="stair":
                        f(0,y,.229,a*.242,pitch,.501,"#915343","spine")
                        for sign in (-1,1):win(sign*.266,.231,1.983,.474)
                    elif role=="bay":
                        deck(-.153,.609,1.394,"#c19d76")
                        win(.301,.181)
                    else:
                        win(-.153,.341)
                        if j>=2:f(.218*a,y+.113,.076,.181*a,pitch-.125,.157,"#bb8d7a","return")
                elif a>=.6*d:
                    for side in (-1,1):win(.198*side,.138)
                elif a>5.512 and role!="join":win(0,.174)
            elif number==J46:
                if nx and a>.394*d:
                    for s in (-1,1):
                        win(s*.112,.077,.926,.973)
                        deck(s*.397,.169,1.025,"#944c42",False)
                elif nz and role=="stair":
                    glazing(f,0,y+.413,a*.376,2.088,"#a49983","#505959",bars=1)
                    win(.334,.136,.864,1.056)
                elif nz:
                    deck(-.228,.424,1.359,"#a65549",False)
                    win(.204,.238)
            elif number==J22:
                if nx and a>d*.701:
                    f(0,y,.044,a,pitch,.123,"#ccb990","end")
                    deck(0,.114,1.026,"#ab6a56",False)
                    deck(.424*nx,.145,1.345,"#cfbda3")
                    for side in (-1,1):
                        f(a*.151*side,y,.549,.131*a,pitch,1.128,"#a3503b","blade")
                        win(.151*side,.052,1.379,.822,1.087)
                elif nz and role=="stair":
                    glazing(f,0,y+.166,a*.367,2.424,WHITE,bars=1)
                    for s in (-1,1):win(.344*s,.185)
                elif nz:
                    s=(1 if role=="bay" else -1)*nz
                    deck(.263*s,.378,1.451,"#a19d8a")
                    win(-.078*s,.162)
                    win(-.337*s,.149)
            elif number in (K44,K46):
                if stage>=6 and nx and role in ("tip","west") and a>=.227*d:
                    for side in (-1,1):
                        f(a*.315*side,y,.261,.371*a,pitch,.592,color,"blade")
                        f(a*.315*side,y,.271,.378*a,.219,.616,"#b2a287","course")
                f(0,y,.017,a+.047,.239,.181,"#c1b399","band")
                if nx and role in ("tip","west") and a>=.227*d:
                    f(0,y,.135,a*.246,pitch,.316,"#a69783","lift")
                    win(0,.101,1.887,.45,.281)
                elif a>4.466:
                    if role in ("light","east","return") or nx and role=="step":
                        f(0,y+.114,.086,a,pitch-.175,.219,"#c9bca6","infill")
                        f(-.272*a,y+.104,.216,a*.099,pitch-.133,.148,color,"brick")
                        count=max(2,round(a/2.604))
                        for m in range(count):
                            win((m+.5)/count-.5,.665/count,t=.182)
                    else:
                        deck(-.288,.336,1.104,"#c1b79f",False)
                        win(.012,.138)
                        win(.298,.185)
                elif a>2.738:win(0,.396)
            elif number==V7:
                if nz and role=="slot":
                    if stage>=6 and j==1 and k%6==1 and nz<0 and changes>=2:
                        closed=False
                        size=min(a*.914,3.512)
                        reach=min(2.12,d*.078+.539)
                        for m in range(8):
                            f(0,y+2.656-m*.133,(m+.46)*reach/8,size,.178,reach/8+.047,"#495061","awning")
                        f(0,y+1.661,reach,size,.162,.083,IRON,"edge")
                    deck(0,.944,min(2.12,d*.078+.539),"#c9bfae")
                elif nz:
                    win(0,.626,1.26,.981)
                elif nx and a>.662*d:
                    if nx<0:
                        for s in (-1,1):
                            deck(s*.354,.269,1.377,WHITE)
                            win(s*.124,.079,1.117,.897)
                    else:
                        for u in (-.318,-.099,.111,.331):win(u,.084)
    def quad(A,B,C,D,tint):
        for p in (A,B,C,A,C,D):mesh["xyz"].extend(p)
        mesh["colors"].extend([tint,tint])
    def fold(x,z,a,h,b,tint,rise,along_z=False,jump=0):
        # Paired sealed roof halves. A higher lip on the second half
        # forms the short vertical flashing visible over the end wall.
        trim=WHITE if number in (J98,J22,J56,J46,V7) else tint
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
        if number==J98:
            if role=="tower":
                box(x-.511,top+.033,z,b+1.654,.296,e+.651,"#d4c2b1","fascia")
                box(x-.254,top+.231,z,b+.521,1.097,e,"#b17064","attic")
                fold(x-.433,z,b+1.362,top+1.374,e+.598,"#854137",1.523)
                flue(x-.223*b,z+.128*e,3.319)
            else:
                tone="#974737" if role=="joint" else "#a7725e"
                hip(x,z,b+.248,top+.185,e+.219,1.32,tone)
                if role=="side":
                    side=1 if z>0 else -1
                    box(x-.313,top+.052,z+side*e*.5,b+1.655,.208,3.179,"#c9b8a5","eave")
                    for sign in (-1,1):
                        u=x+sign*.252*b
                        v=z+side*.371*e
                        box(u,top+.103,v,b*.171,1.651,2.214,"#c69c83","dormer")
                        pane(face(u,v+side*1.107,0,side),0,top+.355,b*.127,1.136)
                        fold(u,v,b*.203,top+1.807,2.648,"#a35540",.683,True)
        elif number==J56:
            if role=="stair":
                box(x,top+.117,z,b*.734,1.679,e*.524,"#8d6741","lift")
                box(x,top+1.757,z,b*.858,.164,e*.533,IRON,"roof")
            else:
                tone="#bdb5a8" if role=="bay" else "#8a837a"
                box(x,top+.107,z,b+.294,.327,e+.864,tone,"deck")
                curb(x,z,b+.166,e+.783,.644,"#948f86")
                if role=="bay":
                    fold(x,z,b+.311,top+.526,e+1.192,tone,.852)
                    flue(x-.247*b,z,1.864)
        elif number==J16:
            if role=="red":
                fold(x,z,b+.222,top+.112,e+.691,"#905144" if k%6==2 else "#a49786",1.476,True)
                for side in (-1,1):
                    v=z+side*.382*e
                    box(x,top+.106,v,b*.483,1.511,e*.197,"#a1705a","dormer")
                    pane(face(x,v+side*.0985*e,0,side),0,top+.373,b*.376,1.094)
                    fold(x,v,b*.529,top+1.688,e*.214,"#975141",.808,True)
            else:
                tone="#977968" if role=="stair" else "#a2998a"
                hip(x,z,b+.09,top+.186,e+(2.878 if role=="bay" else .231),1.292,tone)
                if role=="bay":flue(x,z,1.841)
        elif number==J46:
            tone="#784538" if k%5 in (0,1,3) else "#a59b90"
            if role=="stair":
                box(x,top+.104,z,b+.083,.978,e+.133,"#cabba7","parapet")
                box(x,top+1.021,z,b+.126,.093,e+.185,"#87765d","edge")
            if role=="bay" or not k:
                if not k:
                    box(x,top+.079,z,b+.236,1.026,e+2.356,"#bea887","eave")
                u=x
                v=z+.092*e
                box(u,top+.139,v,.888*b,2.48,.779*e,"#5f4437","attic")
                for side in (-1,1):
                    glazing(face(u,v+side*.3895*e,0,side),0,top+1.051,b*.782,1.238,"#785340","#535454",bars=3)
                if not k:
                    glazing(face(u-.444*b,v,-1,0),e*.138,top+1.094,e*.368,1.194,"#765543",bars=3)
                fold(u,v,b+.322,top+2.665,.857*e,tone,.739)
                flue(x+.237*b,z,3.703)
        elif number==J22 and not k:
            for side in (-1,1):
                fold(0,side*d*.245,w+2.617,top+.117,d*.524,"#9d968a",1.631)
                for u,span,i,cnt in groups(-.486,.486,6.531):
                    flue((u+span*.5)*w,side*d*.139,1.621,.415)
                    if i%3==0:flue((u+span*.67)*w,side*d*.311,1.748)
        elif number in (K46,K44):
            tone="#a3614c" if role=="east" or number==K46 and role in ("return","brick") else "#908678"
            if role in ("west","east","return"):
                hip(x,z,b+.371,top+.186,e+.684,1.418,tone)
                flue(x+.136*b,z,1.964)
            elif role=="light":
                box(x,top+.083,z,b+.109,.369,e+.39,tone,"deck")
                curb(x,z,b-.064,e-.018,.436,STONE)
            else:
                fold(x,z,b+.171,top+.144,e+2.445,tone,1.392)
                for s in (-1,1):flue(x+b*.241*s,z,1.749)
        elif number==V7 and not k:
            fold(0,0,w+2.945,top+.096,d+.847,"#989189",1.442)
            for x0,a0,i0,c0 in groups(-.492,.492,15.292,3):
                u=(x0+.49*a0)*w
                v=d*.271
                box(u,top+.083,v,.725*w*a0,1.383,d*.411,"#dad2c5","attic")
                box(u,top+1.406,v,.735*w*a0,.184,d*.447,"#bcb2a2","lid")
                for side in (-1,1):
                    flue(u+.216*side*w*a0,-.116*d,1.793)
                    flue(u+.269*side*w*a0,.164*d,1.908)
    h=n*P
    color={J98:"#dabda8",J56:"#e1ddcf",J16:"#dbcebf",J46:"#cbc4b1",
           J22:"#a95344",K46:"#b46445",K44:"#ad6245",V7:"#bdb4a8"}[number]
    cap={J98:"#96594a",J56:"#999184",J16:"#ab8779",J46:"#6e6257",
         J22:"#955445",K46:"#947b6b",K44:"#926052",V7:"#93877a"}[number]
    if stage>=2:
        base={J98:.438,J56:.803,J16:.474,J46:.689,J22:.741,K46:.811,K44:.132,V7:.352}[number]
        pitch={J98:2.923,J56:2.815,J16:2.853,J46:2.842,J22:2.806,K46:2.826,K44:2.803,V7:2.837}[number]
        ground={J98:3.162,J16:3.09,K44:2.794,V7:3.066}.get(number,pitch)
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
        if number==J98:
            part(-.446,.261,-.438,-.152,color,"side")
            part(-.496,.261,-.152,.167,"#b17064","tower")
            part(-.394,.261,.167,.416,"#dfd5c6","side")
            # Align this return with the family 132 western joint in its local frame.
            part(.261,10.551114/21.01,-.182213/23.72,.498,"#c08872","joint")
            part(.261,.441,-.488,-.182213/23.72,"#d4c2b9","stair")
        elif number==J56:
            for x,a,i,count in groups(-.497,.497,19.86,2):
                part(x,x+.381*a,-.467,.326,color,"end")
                part(x+.381*a,x+.495*a,-.362,.22,"#915e43","stair")
                part(x+.495*a,x+a,-.438,.497,"#d9d3c7","bay")
        elif number==J16:
            part(-.5,-.429,-.5,-.058,"#d1c7bb","join")
            part(-.5,-.429,-.058,.458,"#bb795e","low")
            for x,a,i,count in groups(-.429,.49,17.41,3):
                part(x,x+.321*a,-.417,.451,"#98604f","red")
                part(x+.321*a,x+.68*a,-.242,.388,color,"stair")
                part(x+.68*a,x+a,-.368,.468,"#ede3d5","bay")
        elif number==J46:
            for x,a,i,count in groups(-.48,.483,12.129,4):
                step=.119 if i<2 else 0
                part(x,x+.36*a,-.314+step,.221+step,"#ab9e8c","stair")
                part(x+.36*a,x+a,-.217+step,.251+step,color,"bay")
        elif number==J22:
            for x,a,i,count in groups(-.494,.494,21.968,2):
                part(x,x+a*.37,-.465,.494,color,"brick")
                part(x+a*.37,x+a*.555,-.407,.388,"#d1b89a","stair")
                part(x+a*.555,x+a,-.469,.489,"#a45741","bay")
        elif number in (K46,K44):
            # Two opposing returns around the offset central range.
            if number==K46:
                L,P0,Q,R,U,V=-.465,-.188,.21,.418,.534,-.128
                rear,front,tip=-.493,.178,.507
            else:
                L,P0,Q,R,U,V=-.477,-.229,.19,.391,.523,-.162
                rear,front,tip=-.491,.182,.508
            part(L,P0,rear,V,color,"west")
            part(L,P0,V,front,"#a05745","return")
            for x,a,i,count in groups(P0,Q,11.9,2):
                part(x,x+a*.381,V+.031,front-.022,"#c4b8a1","light")
                part(x+a*.381,x+a,V,front,color,"brick")
            part(Q,R,V,front,color,"step")
            part(Q,R,front,tip,"#c6af98","east")
            part(R,U,V,.197,"#a9513e","tip")
        else:
            for x,a,i,count in groups(-.496,.496,10.984,3):
                part(x,x+.321*a,-.484,.411,color,"wall")
                part(x+.321*a,x+.658*a,-.407,.369,"#a3978d","slot")
                part(x+.658*a,x+a,-.484,.421,color,"wall")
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
                if number==J98 and nx>0 and role=="joint":continue
                if number==J16 and role=="join" and (nx<0 or nz<0):continue
                f=face(border,mid,nx,0) if nx else face(mid,border,0,nz)
                yield f,r-l,mid
        for k,(l,r,B,F,tint,role) in enumerate(pieces):
            x=(l+r)/2
            z=(B+F)/2
            b,e=r-l,F-B
            levels=n
            if number==J98 and role=="joint":levels=max(2,n//2)
            if number==J16 and role in ("join","low"):levels=n-3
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
