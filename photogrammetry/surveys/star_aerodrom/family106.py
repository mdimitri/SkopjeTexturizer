"""Five Star Aerodrom residential studies. Metres in a local east/up/south frame."""
import math

VT,S26,S30,K22,K7=1001530936,958603648,958603646,35819545,284663620
PLANS={VT:("osm_1001530936",58.5,19.5,11,-14),
       S26:("osm_958603648",66,16.9,10,35),
       S30:("osm_958603646",50.1,17.8,11,3.3),
       K22:("osm_35819545",80.3,11.3,8,31.5),
       K7:("osm_284663620",65.6,13.8,9,-58.3)}
LABELS={VT:"Vangel Todorovski 5",S26:"Metodija Satorov Sarlo 26",S30:"Metodija Satorov Sarlo 30",
        K22:"Kosta Novakovic 22",K7:"Kosta Novakovic 7"}
LIMITS={VT:((38,91),(14,31),(4,18)),S26:((42,102),(14,32),(4,18)),
        S30:((32,82),(14,30),(4,18)),K22:((46,128),(10,22),(4,15)),K7:((42,98),(12,26),(4,16))}
VIEWS={VT:[6,5,4],S26:[0,14,12],S30:[3,4,12],K22:[2,8,7],K7:[4,1,6]}
CREAM,PALE,BLUE,DARK,GLASS="#ede9df","#d7cabb","#297386","#46464a","#69747b"
ROSE,BLUSH,STONE,BRICK,OLIVE="#ab5f56","#c58378","#ada195","#a76851","#647354"
P=2.915


def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    advanced=stage==6 and number in (VT,S26)
    if stage==6:stage=5
    _,W,D,N,_=PLANS[number]
    w=W if width is None else width
    d=D if depth is None else depth
    n=N if levels is None else levels
    if not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number]))
            and n==int(n) and changes in range(5) and stage in range(1,6)):
        raise ValueError("outside family 106 limits")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    pitch=P
    base=1.169 if number==K22 else .699
    wall={VT:ROSE,S26:BLUSH,S30:"#c9bfb1",K22:BRICK,K7:CREAM}[number]
    h=n*pitch+base

    def basis(x,z,theta=0):
        c,s=math.cos(theta),math.sin(theta)
        def f(u,y,t,a,b,q,color,tag="wall",finish=None):
            assert min(a,b,q)>0,(a,b,q,tag)
            rows.append([round(v,5) for v in (x+c*u+s*t,y+b/2,z-s*u+c*t,a,b,q)]
                        +[color,tag,0,0,theta]+([{"finish":finish}] if finish else []))
        def offset(u,t,turn=0):
            return basis(x+c*u+s*t,z-s*u+c*t,theta+turn)
        f.offset=offset
        f.point=lambda u,y,t:(x+c*u+s*t,y,z-s*u+c*t)
        return f

    def pane(f,u,y,a,b=1.5,t=0,paint=CREAM):
        f(u,y-.04,t+.038,a+.124,b+.113,.108,paint,"frame")
        f(u,y,t+.098,a,b,.059,GLASS,"pane","clear")
        f(u,y,t+.128,.056,b,.048,paint,"mullion")

    def tri(a,b,c,paint):
        for p in (a,b,c):mesh["xyz"].extend(p)
        mesh["colors"].append(paint)

    def quad(a,b,c,d,paint):
        tri(a,b,c,paint)
        tri(a,c,d,paint)

    def roof_field(f,L,D,y,rise,paint,hip):
        # Four eaves in the local frame with an optional hipped end.
        l,r=-L/2,L/2
        a,b=-D/2,D/2
        p=f.point
        A,B,C,E=p(l,y,a),p(l,y,b),p(r,y,b),p(r,y,a)
        tip=min(hip,L*.399)
        U,V=p(l+tip,y+rise,0),p(r-tip,y+rise,0)
        quad(A,U,V,E,paint)
        quad(B,C,V,U,paint)
        tri(A,B,U,paint if hip else wall)
        tri(E,V,C,paint if hip else wall)
        f(0,y+rise-.044,0,L-2*tip+.041,.118,.181,paint,"ridge")

    def entrance(f,u,span,paint):
        y=.116
        b=min(3.92,span-.082)
        f(u,0,.131,b,2.89,.291,DARK,"portal")
        f(u,y,.278,b-.266,2.489,.083,GLASS,"pane","clear")
        f(u,y,.328,.078,2.491,.115,CREAM,"mullion")
        f(u,2.694,.711,b+.116,.203,1.553,paint,"canopy")
        f(u,0,.616,b+.144,y,1.296,STONE,"step")
        for s in (-1,1):
            f(u+s*(b/2-.097),0,.315,.161,2.794,.62,paint,"jamb")
            f(u+s*.161,.993,.377,.048,.522,.129,CREAM,"pull")

    def stack(j,a,bays):
        # Skip tower bays (emitted before calling stack). Recesses
        # on the lounge side and cantilevers on the older brick slab.
        end=j%2
        k=min(a,bays-1-a)
        middle=abs(a+.5-bays/2)
        if number==VT:return not end and (k in (0,2) or middle==(.5 if j==2 else 1.5))
        if stage>=4 and number==S26:
            return (not end and (middle==.5 or k%5 in (0,3) and middle>2.5)) or (end and k==0)
        if stage==5 and number==K7 and j==1:return a==0
        if stage>=4 and number==K7:
            return (not end and (k==0 or k%4==3 and middle>1.5 or middle==1.5))
        if number==S26:return (not end and (middle==.5 or k%5 in (0,3)) or end and k==0)
        if stage>=4 and number==S30 and j==0:return k in (0,2) or middle==1.5
        if number==S30:return not end and (k in (0,2) or middle==1.5 or (j==2 and k%5==4))
        if number==K22:return not end and (a%7 in (1,5) or j==0 and a%7==0 and (a//7)%2)
        return not end and (k==0 or k%4==3 or middle==.5)

    def terrace(f,u,y,step,j,a,tone,top):
        brick=number==K22
        lip={VT:1.04,S26:1.092,S30:1.334,K7:1.113,K22:1.631}[number]
        width=step-.044 if not brick or a%7==1 else step*.796
        rail={VT:tone,S26:PALE,S30:DARK,K7:OLIVE,K22:STONE}[number]
        f(u,y-.153,lip/2,width,.161,lip+.071,rail,"slab")
        f(u,y,.041,width*.777,2.4,.109,DARK,"frame")
        f(u,y+.098,.106,width*.693,2.171,.099,GLASS,"pane","clear")
        f(u,y+.063,.187,.062,2.265,.082,PALE,"mullion")
        if not brick:
            for s in (-1,1):
                if stage==5 and number==K7 and j==1 and a==0 and s==-1:continue
                f(u+s*(width/2-.066),y,lip*.481,.127,pitch-.138,lip*.969,tone,"reveal")
        b=.209 if number==S30 else .543
        f(u,y,lip-.046,width,b,.129,rail,"solid guard")
        f(u,y+1.013,lip-.04,width,.077,.075,DARK,"rail")
        for s in (-1,1):
            x=u+s*(width/2-.062)
            f(x,y+b-.021,lip-.04,.071,1.08-b,.087,DARK,"post")
            if brick or stage==5 and number==K7 and j==1 and a==0 and s==-1:
                f(x,y,lip/2,.095,b,lip,STONE,"side guard")
                f(x,y+1.009,lip/2,.065,.074,lip,DARK,"return rail")
        if number==S30:
            for m in range(1,11):
                f(u+width*(m/11-.5),y+.192,lip-.04,.035,.845,.038,DARK,"picket")
        if stage==5:
            key=(j*31+int((y-base)/pitch+.05)*7+a*13)%17
            if number!=S30:
                for m in (1,2,3,4,5):
                    f(u+width*(m/6-.5),y+b-.013,lip-.033,.036,1.079-b,.052,DARK,"picket")
            if key<changes:
                f(u,y+1.092,lip-.114,width-.161,1.616,.094,GLASS,"pane","clear")
                for m in (-1,0,1):
                    f(u+m*(width/2-.121),y+1.057,lip-.043,.059,1.695,.071,CREAM,"screen joint")
                f(u,y+2.681,lip*.493,width-.03,.095,lip+.021,PALE,"visor")
                if brick:
                    for m in (-1,1):
                        f(u+m*(width/2-.089),y+1.075,lip*.487,.077,1.654,lip*.938,GLASS,"screen")
            elif 7<=key<7+changes:
                f(u,y+2.56,lip*.451,width-.175,.153,lip*.928,PALE,"awning")
                f(u,y+2.356,lip*.879,width-.184,.266,.063,STONE,"valance")
        if y+pitch>top-.05:
            f(u,top-.161,lip/2,width,.166,lip+.083,tone,"cap")

    def street(f,j,a,bays,u,step):
        mid=min(a,bays-1-a)
        entry=(number in (VT,S26) and j==(0 if number==VT else 2) and mid==round(bays*.24-.5)
               or number==S30 and j==2 and mid==round(bays*.224-.5)
               or number==K7 and j==0 and mid==bays//2-1)
        if stage==5 and number==K7 and j==1:
            f(u,0,.136,step,base+pitch,.283,OLIVE,"plinth")
            if a in (1,bays-1) or a==bays//2:
                pane(f,u,1.022,step*(.901 if a==bays//2 else .608),1.79,.288)
            return
        if entry:
            entrance(f,u,step,wall)
            if stage==5:
                f(u,2.638,.386,step-.12,.101,.816,DARK,"transom")
                f(u+min(3.92,step-.082)/2-.097,1.242,.654,.117,.274,.087,DARK,"intercom")
                if number==S26:
                    f(u,2.966,.671,step,.183,1.519,wall,"ledge")
                    for i in range(5):f(u+(i-2)*step*.175,3.126,.645,.256,.374,.298,"#586341","hedge")
            return
        if not j%2 and number in (VT,S30,K7):
            f(u,0,.097,step-.015,base+pitch,.225,OLIVE if number==K7 else STONE,"shop")
            if stage!=5 or number!=VT or mid>=2:pane(f,u,.312,step-.243,2.392,.223,DARK)
            f(u,2.872,.247,step-.032,.456,.529,OLIVE if number==K7 else wall,"fascia")
            if stage==5:
                f(u,2.19,.379,step-.094,.082,.14,PALE,"transom")
                if number==K7 and j==0:
                    f(u,2.694,.709,step-.047,.17,1.472,OLIVE,"canopy")
                    f(u,2.502,1.41,step-.059,.233,.097,STONE,"valance")
                if number==VT and mid<2:
                    f(u,0,.148,step,3.31,.449,STONE,"plinth")
                    for i in (-1,1):
                        f(u+i*.328,1.418,.387,.639,.126,.118,ROSE,"relief")
        else:pane(f,u,base+.89,min(1.686,step*.627))

    def notched(f,y,rise,metal,breaks):
        # A hip with selected bays recut into a setback roof terrace.
        # Each cut is expressed in roof fractions for one face only.
        end=min(.134*w,.42*d)
        L=w/2-end
        for sign in (-1,1):
            face=f.offset(0,0,0 if sign==1 else math.pi)
            def p(u,v):return face.point(u,y+rise*(1-2*v/d),v)
            cuts=breaks.get(sign,())
            pts=[(-w/2,-L,0)]+[(s*w,s*w,q) for s,q in cuts]+[(w/2,L,0)]
            for (a,l,c),(b,r,nxt) in zip(pts,pts[1:]):
                z=(.5-c)*d
                quad(p(a,z),p(b,z),p(r,0),p(l,0),metal)
                if c:
                    face((a+b)/2,y-.001,z,(b-a),2*rise*c,.064,PALE,"curb")
                    face((a+b)/2,y-.014,d*.492,b-a,.411,.157,CREAM,"guard")
                if c!=nxt:
                    A,B=p(b,z),p(b,(.5-nxt)*d)
                    tri(A,B,face.point(b,y,min(z,(.5-nxt)*d)),STONE)
            tri(face.point(w/2,y,-d/2),p(L,0),p(w/2,d/2),metal)
        f(0,y+rise-.037,0,L*2,.124,.168,metal,"ridge")


    def surveyed_cap(f,top):
        # Positions follow relative eave, skylight and flue alignment in the
        # rotated orthophoto. Heights and system behind dark panels are inferred.
        y=top+.156
        is_vangel=number==VT
        metal="#aaa8a1" if is_vangel else "#b8b6b0"
        rise=min(2.435,d*(.126 if is_vangel else .115))
        a,b=(.254,.349) if is_vangel else (.114,.188)
        cuts=[(-b,.101),(-a,0),(a,.101),(b,0)]
        notched(f,y,rise,metal,{-1:cuts})
        for lo,hi in ((-.5,-b),(-a,a),(b,.5)):
            f(w*(lo+hi)/2,top-.179,-.5*d-.511,(hi-lo)*w,.376,1.638,wall,"coping")
        f(0,top-.181,.5*d+.511,w,.354,1.643,wall,"coping")

        def room(x,z,L,D,H,paint):
            f(x*w,y-.033,z*d,w*L,H+.033,D*d,PALE,"headhouse")
            f(x*w,y+H-.027,z*d,w*L+.124,.137,D*d+.153,paint,"cap")

        def light(x,z,L,D,H):
            m=max(3,round(w*L/.798))
            for i in range(m):
                f(x*w+(i+.5-m/2)*w*L/m,y+H+.099,z*d,w*L/m-.051,.093,d*D,"#575660","skylight")
            f(x*w,y+H+.181,z*d,w*L,.042,.085,STONE,"strap")

        def vent(x,z,extra=.54):
            H=rise*min(1-2*abs(z),(.5-abs(x))/min(.134,.42*d/w))+extra
            f(x*w,y-.06,z*d,.366,H+.078,.488,STONE,"vent")
            f(x*w,y+H,z*d,.462,.153,.571,CREAM,"cap")
            f(x*w,y+H+.142,z*d,.295,.042,.388,DARK,"outlet")

        if is_vangel:
            # Raised central spine steps forward in the two matching stair bays.
            room(0,-.078,.246,.136,rise+.261,"#928e88")
            for sign in (-1,1):
                room(.152*sign,-.132,.119,.191,rise+.445,metal)
                room(.207*sign,-.038,.117,.208,rise+.721,CREAM)
                light(.207*sign,-.041,.066,.132,rise+.721)
                room(.151*sign,-.21,.04,.063,rise+.772,STONE)
                for x,z in ((.043,-.092),(.084,-.093),(.114,.026),(.161,.098),
                            (.045,.142),(.143,.212),(.275,.094),(.363,-.141),
                            (.396,-.248),(.414,.005),(.403,.282),(.321,.039)):
                    extra=.912 if x<.11 and z<0 else .646
                    vent(sign*x,z,extra)
        else:
            # Two stair heads interrupt a long raised band across the +Z pitch.
            for sign in (-1,1):
                room(.081*sign,.122,.158,.113,rise+.187,"#a4a19e")
                room(.191*sign,.079,.062,.105,rise+.249,metal)
                room(.274*sign,.131,.103,.273,rise+.412,"#9c9b97")
                room(.274*sign,.273,.072,.237,rise+.669,PALE)
                light(.274*sign,.273,.055,.194,rise+.669)
                room(.336*sign,.085,.025,.123,rise+.168,STONE)
                for x,z in ((.073,.113),(.147,-.157),(.178,-.036),(.234,-.198),
                            (.287,-.109),(.342,-.007),(.397,.164),(.431,.012),
                            (.452,-.209),(.237,.032)):
                    vent(x*sign,z,.934 if z>0 and x<.34 else .514)
        # Flush expansion joint follows the two grades through the middle.
        for sign in (-1,1):
            p=lambda x,z:f.point(x,y+rise*(1-2*z/d)+.029,sign*z)
            quad(p(-.062*sign,0),p(-.062*sign,d/2),p(.062*sign,d/2),p(.062*sign,0),DARK)

    def crown(f,top):
        if advanced:
            surveyed_cap(f,top)
            return
        metal="#aaa8a1"
        y=top+.156
        if stage==5 and number in (S30,VT,S26):
            stacks=max(3,round(w/7.44))
            for i in range(stacks):
                x=w*((i+.5)/stacks-.5)*.892
                z=-.211*d if i%2 else .188*d
                height=3.619 if number==S30 else min(2.251,d*.112)+.285
                f(x,y-.05,z,.337,height,.372,STONE,"vent")
                f(x,y+height-.092,z,.511,.13,.462,DARK,"cap")
        if number in (VT,S26):
            rise=min(2.251,d*.112)
            roof_field(f,w+.472,d+.229,y,rise,metal,d*.444)
            # Outer eaves and a taller central fascia separated by two
            # shorter reveal sections at the penthouse terraces.
            a,b=(.265,.365) if number==VT else (.124,.199)
            for s in (-1,1):
                face=f.offset(0,d*s/2,0 if s==1 else math.pi)
                for lo,hi in ((-.5,-b),(-a,a),(b,.5)):
                    face((lo+hi)*w/2,top-.179,.517,(hi-lo)*w,.376,1.634,wall,"coping")
                for sign in (-1,1):
                    face(sign*(a+b)*w/2,top-.264,.371,(b-a)*w,.331,1.071,PALE,"reveal")
            for s in (-1,1):
                x=w*(.183 if number==VT else .266)*s
                width=min(w*.106,5.276)
                f(x,y-.033,d*.043,width,rise+.665,d*.292,PALE,"headhouse")
                f(x,y+rise+.592,d*.043,width+.189,.216,d*.303,metal,"cap")
                f(x,y+rise+.791,d*.056,width*.697,.103,d*.178,"#626873","skylight")
        elif number==S30:
            # Raised penthouse centred between the two stair towers.
            f(0,y,-.101*d,.954*w,2.411,.611*d,PALE,"penthouse")
            f(0,y,.287*d,.355*w,2.621,.207*d,CREAM,"penthouse")
            for k,(z,L,D,extra) in enumerate(((-.101*d,.954*w,.611*d,0),(.287*d,.355*w,.207*d,.21))):
                f(0,y+2.403+extra,z,L+.214,.191,D+.362,CREAM,"cap")
                roof_field(f.offset(0,z),L+.214,D+.362,y+2.591+extra,.638,metal,0)
                for s in (-1,1):
                    if s==-1 and k:continue
                    face=f.offset(0,z+s*D/2,0 if s==1 else math.pi)
                    bays=max(2,round(L/3.152))
                    for a in range(bays):
                        x=L*((a+.5)/bays-.5)
                        if not k and s==1 and abs(x)<.255*w:continue
                        pane(face,x,y+.242,L/bays*.678,1.814)
            for s in (-1,1):
                face=f.offset(0,s*d/2,0 if s==1 else math.pi)
                face(0,y,.222,w,.643,.18,CREAM,"parapet")
                face(0,y+.947,.217,w,.08,.096,DARK,"rail")
                for a in range(round(w/1.49)):
                    face(-w/2+.116+a*1.49,y+.606,.222,.063,.382,.087,DARK,"post")
        elif number==K22:
            cores=max(2,round(w/20))
            size=w/cores
            for i in range(cores):
                x=(i+.5-cores/2)*size
                f(x,y-.023,0,size-.077,.179,d+.111,"#62595a","deck")
                f(x,y+.017,.244*d,size/7,1.278,d*.527,STONE,"headhouse")
                f(x,y+1.24,.244*d,size/7+.197,.201,d*.566,DARK,"cap")
                for s in (-1,1):
                    f(x,y,d*s/2,size,.433,.168,STONE,"coping")
                for s in (-1,1):
                    f(x+size*.285*s,y,-d*.219,.476,.778,.639,STONE,"vent")
        else:
            if stage==5:
                a=(.381*w,y,-d/2)
                b=(.381*w,y,d/2)
                c=(.538*w,y,d/2)
                m=(.419*w,y+.923,.193*d)
                for u,v in ((a,b),(b,c),(c,a)):tri(u,v,m,"#918880")
                span=math.hypot(w*.157,d)
                edge=f.offset(.4595*w,0,math.pi/2+math.atan2(w*.157,d))
                edge(0,top-.119,.29,span,.349,.616,OLIVE,"coping")
            # Gables overlap a lower central ridge, cut short before
            # the diagonal end. Shorten the last bays as the plan narrows.
            x0,x1=-.462*w,.381*w
            roof_field(f.offset((x0+x1)/2,0),x1-x0,d,y,1.216,"#77716d",d*.37)
            for side,right in ((1,.538*w),(-1,x1)):
                count=round((right-x0)/8.64)
                step=(right-x0)/count
                for a in range(count):
                    x=x0+(a+.5)*step
                    extent=.328*d
                    if side>0 and x+step/2>x1:
                        extent=max(.722,min(extent,d*(right-x)/(.157*w)*.67))
                    distance=extent+1.489
                    f(x,y-.128,side*(d/2-extent/2+.561),step*.848,.242,extent+1.122,
                      OLIVE if abs(x)<.191*w else CREAM,"eave")
                    roof_field(f.offset(x,side*(d/2-extent/2+.624),-math.pi/2),distance,
                               step*.866,y+.088,.857,"#8e8781",0)

    def district(f):
        cap=n-1 if number==K7 or stage>=3 and number==S30 else n
        top=base+cap*pitch
        if number==K7:
            # Three rectangular walls plus one oblique end.
            l,r,q=-.462*w,.538*w,.381*w
            f((l+q)/2,0,0,q-l,top,d,CREAM)
            def corner(y):return (q,y,-d/2),(q,y,d/2),(r,y,d/2)
            a,b,c=corner(0)
            A,B,C=corner(top)
            quad(b,c,C,B,CREAM)
            quad(c,a,A,C,CREAM)
            tri(A,B,C,DARK)
            tri(c,b,a,CREAM)
            edges=[(l,d/2,r,d/2),(r,d/2,q,-d/2),(q,-d/2,l,-d/2),(l,-d/2,l,d/2)]
            f((l+q)/2,top,0,q-l,.163,d,DARK,"roof")
        else:
            corners=[(-w/2,d/2),(w/2,d/2),(w/2,-d/2),(-w/2,-d/2)]
            edges=[a+b for a,b in zip(corners,corners[1:]+corners[:1])]
            f(0,0,0,w,top,d,wall)
            f(0,top,0,w+.162,.163,d+.189,DARK,"roof")
        if stage>=4:crown(f,top)
        for j,(x,z,X,Z) in enumerate(edges):
            side=basis((x+X)/2,(z+Z)/2,math.atan2(z-Z,X-x))
            elevation(side,j,math.hypot(X-x,Z-z),cap,top)

    def elevation(f,j,span,cap,top):
        end=j%2
        if number==K22 and end:
            f(0,0,.063,span,base,.151,STONE,"base")
            for i in range(cap):
                y=base+i*pitch
                f(0,y,.031,span,.097,.083,PALE,"belt")
                if stage==5:
                    for a in range(1,11):
                        f(0,y+a*pitch/11,.012,span,.021,.036,"#c18a72","course")
                for a in range(2):
                    u=span*((-.19 if j==1 else .19)+a*.104)
                    if stage==5:
                        f(u,y,.133,span*.101,pitch,.284,STONE,"reveal")
                        for sign in (-1,1):
                            f(u+.433*sign,y,.277,.081,pitch,.241,PALE,"rib")
                    pane(f,u,y+.559,.751,1.671,.283 if stage==5 else .033)
            return
        if number==K22:
            cores=max(2,round(span/20))
            bays=cores*7
        elif number==K7:
            bays=max(4,round(span/3.026))
        else:
            bays=max(4,2*round(span/6.62))
        step=span/bays
        for a in range(bays):
            u=(a+.5)*step-span/2
            q=u/span
            m=abs(q)
            tone=wall
            depth=.162
            core=False
            if number in (VT,S26):
                if end:
                    if m<.245:tone=PALE
                elif number==VT:
                    if (.056<m<.389 if j==2 else .188<m<.41):tone=PALE
                    core=j==2 and abs(a+.5-bays/2)==round(bays*.228-.5)+.5
                else:
                    if .091<m<.372:tone=PALE
                depth=.683 if tone==wall else .292
            elif number==S30:
                core=j==0 and abs(a+.5-bays/2)==round(bays*.195-.5)+.5
                if end:tone=STONE if m<.22 else wall
                else:tone=CREAM if j==0 else wall
                depth=.621 if a%3 else .237
            elif number==K22:
                if a%7==3 and j==0:core=True
                tone=BRICK if a%7 in (0,2,4,6) else "#b1a597"
                depth=.355 if tone==BRICK else .111
            else:
                tone=OLIVE if (m<.237 if not end else m<.322) else CREAM
                depth=.37 if a%3 else .093
            if core:
                t={S30:1.381,K22:2.144,VT:.655}[number]
                high=top+(1.988 if number==S30 else 1.422 if number==K22 else 0)
                color={S30:"#737478",VT:BLUE,K22:"#b2a898"}[number]
                f(u,0,t/2-.022,step,high,t+.044,color,"shaft")
                if stage>=4 and number==S30:
                    f(u,high-.184,t*.5,step,2.409,t+1.601,color,"headhouse")
                    f(u,high+2.164,t*.5,step+.278,.185,t+1.759,CREAM,"cap")
                if stage>=3:
                    for side in (-1,1):
                        f(u+side*(step/2-.081),0,t+.077,.153,high,.163,PALE,"reveal")
                if stage==5 and number==K22:
                    for i in range(cap):
                        f(u,base+i*pitch,t+.023,step,.043,.083,STONE,"joint")
                    f(u+.362*step,0,t+.077,.083,high,.177,DARK,"downpipe")
                if number==VT:
                    for i in range(cap):
                        y=base+i*pitch
                        f(u,y,t+.041,step-.233,pitch-.204,.092,"#487a7c","pane","clear")
                        f(u,y,t+.093,.064,pitch,.078,CREAM,"mullion")
                continue
            start=0 if number==K22 else 1
            last=cap
            if stage>=3:
                if number==K22:
                    if stage!=5 or j!=0 or a%7!=2:
                        f(u,0,.144,step,.999,.304,STONE,"base")
                        if stage==5:
                            for m0 in range(7):
                                f(u+(m0-3)*step/7,0,.307,.037,.985,.083,"#807872","groove")
                    if j==0 and a%7==2:
                        entrance(f,u,step,STONE)
                        start=1
                else:street(f,j,a,bays,u,step)
                if stage==5 and number in (VT,S26) and not end:
                    notch=(.265<m<.365 if number==VT else .124<m<.199)
                    if notch:
                        y=top-pitch
                        f(u,y,.653,step,.146,1.323,PALE,"deck")
                        pane(f,u,y+.225,step*.718,2.296,.035)
                        f(u,y+.142,1.251,step,.661,.121,wall,"solid guard")
                        f(u,y+1.142,1.251,step,.073,.079,DARK,"rail")
                        for m0 in range(5):
                            f(u+(m0-2)*step/5,y+.763,1.251,.051,.412,.064,DARK,"post")
                    last=cap-int(notch)
                else:last=cap
                if stack(j,a,bays):
                    for i in range(start,last):
                        terrace(f,u,base+i*pitch,step,j,a,tone,top)
                    continue
            f(u,base+start*pitch,depth/2-.005,step-.013,(last-start)*pitch,depth+.01,tone,"bay")
            for i in range(start if stage>=3 else 0,last):
                t=depth if i>=start else 0
                y=base+i*pitch
                if number==K7 and not end and i and i<cap-3 and .041<m<.121:
                    f(u,y,t+.026,step-.01,pitch,.069,CREAM,"panel")
                    t+=.062
                width=min(step*.581,1.783)
                if number==K7 and stage==5 and j==1:
                    if a==1:
                        pane(f,u,y+1.436,.416,.532,t)
                        continue
                    width=min(step*.478,1.231)
                pane(f,u,y+.868,width,1.498,t)
                if stage!=5:continue
                f(u,y+.766,t+.092,width+.227,.108,.26,PALE,"sill")
                key=(a*7+j*11+i*3)%13
                if key<changes:
                    drop=.337+key*.381
                    f(u,y+2.316,t+.121,width+.15,.163,.246,CREAM,"roller")
                    f(u,y+2.357-drop,t+.192,width+.029,drop,.058,PALE,"blind")
                if 6<=key<6+changes or changes and number==S30 and end and i%3==1:
                    x=u+step*.289
                    f(x,y+.164,t+.183,.749,.442,.41,CREAM,"ac")
                    for m0 in range(4):
                        f(x,y+.216+m0*.084,t+.398,.631,.025,.048,STONE,"grille")
                if number==K22:
                    f(u,y,t+.053,step,.234,.135,PALE,"belt")
                    f(u,y+.19,t+.061,step*.756,.556,.142,STONE,"spandrel")
                elif number in (VT,S26):
                    for dy in (.182,.422,.662):
                        f(u,y+dy,t+.016,step-.044,.034,.048,"#94584f" if tone==wall else STONE,"course")
                elif number in (S30,K7):
                    f(u-step*.47,y,t+.04,.063,pitch,.108,DARK,"downpipe")

    f=basis(0,0)
    if stage>=2:district(f)
    else:
        f(0,0,0,w,h,d,wall)
        f(0,h,0,w+.162,.162,d+.189,DARK,"roof")
        for j in range(4):
            span=d if j%2 else w
            side=f.offset(*[(0,d/2),(w/2,0),(0,-d/2),(-w/2,0)][j],j*math.pi/2)
            bays=max(1,round(span/3.18))
            for a in range(bays):
                u=span*((a+.5)/bays-.5)
                for i in range(n):
                    pane(side,u,base+.871+i*pitch,1.52)
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,PALE,"roofMesh",0,0,0,mesh])
    return rows
def closeups(number,w,d,n):
    x,sign={VT:(.231*w,1),S26:(-.258*w,-1),S30:(.21*w,-1),K22:(-.13*w,1),K7:(0,1)}[number]
    h=n*P
    yaw=0 if sign==1 else 180
    z=sign*d/2
    return [[x,2.185,z+sign*13,yaw,2.8,38],
            [-x+sign*4,h*.542,-z-sign*14,(180-yaw)+15,1,39],
            [w*.19,h+16,d*.5+16,-26,-38,57],
            [-w*.32,h+13,-d*.5-13,151,-33,58]]
