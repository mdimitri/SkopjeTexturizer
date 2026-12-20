"""Star Aerodrom 109. Independent local metric recipes indexed by OSM way."""
import math

F14,F2,S5,S10,S6,T14=958625693,669008859,958603636,669008856,669008857,35822117
PLANS={F14:("osm_958625693",57.6,19.8,11,-58.9),F2:("osm_669008859",43.14,19.23,11,-57.37),
       S5:("osm_958603636",57.85,17.33,10,-59.9),S10:("osm_669008856",42.03,17.61,10,-58.5),
       S6:("osm_669008857",42.03,17.61,10,-58.5),T14:("osm_35822117",26,24.45,18,35.2)}
LABELS={F14:"Franjo Kluz 14",F2:"Franjo Kluz 2",S5:"Metodija Satorov Sarlo 5A",
        S10:"Metodija Satorov Sarlo 10",S6:"Metodija Satorov Sarlo 6",T14:"Metodija Satorov Sarlo 14"}
LIMITS={F14:((39,92),(14,32),(5,18)),F2:((32,66),(14,29),(5,18)),S5:((42,86),(14,27),(4,16)),
        S10:((32,73),(13,30),(4,16)),S6:((32,73),(13,30),(4,16)),T14:((19,38),(19,38),(7,26))}
VIEWS={F14:[4,8,12],F2:[4,9,1],S5:[0,8,3],S10:[4,5,2],S6:[12,11,5],T14:[1,0,9]}
CREAM,PALE,BLUE,DARK,GLASS="#ede9df","#d7cabb","#387589","#434044","#64737d"
SAND,COCOA,STONE,BRICK,GOLD="#d6b89a","#745141","#ada195","#a95449","#d09634"
P=2.903

def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w=W if width is None else width
    d=D if depth is None else depth
    n=N if levels is None else levels
    if not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number]))
            and n==int(n) and changes in range(5) and stage in range(1,6)):
        raise ValueError("outside family 109 limits")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    pitch=P
    base=.551
    wall={F14:CREAM,F2:PALE,S5:"#dfd4c8",S10:SAND,S6:BRICK,T14:"#ac9d89"}[number]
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
        f(0,y+rise-.044,0,L-2*tip+(.0 if stage>=5 and number==F2 else .041),.118,.181,paint,"ridge")

    def curved(f,u,y,r,paint):
        # Semicircular slab and parapet, with an actual hollow interior.
        def p(m,a,v):
            angle=math.pi*m/16
            return f.point(u+r*a*math.cos(angle),y+v,r*a*math.sin(angle))
        for m in range(16):
            for z in (-.166,0):
                if stage>=5 and z==0:tri(f.point(u,y,0),p(m+1,1,0),p(m,1,0),paint)
                else:tri(f.point(u,y+z,0),p(m,1,z),p(m+1,1,z),paint)
            if stage>=4:
                quad(p(m+1,1,-.166),p(m,1,-.166),p(m,1,.908),p(m+1,1,.908),paint)
            else:quad(p(m,1,-.166),p(m+1,1,-.166),p(m+1,1,.908),p(m,1,.908),paint)
            quad(p(m,.917,0),p(m+1,.917,0),p(m+1,.917,.908),p(m,.917,.908),paint)
            if stage>=5:quad(p(m+1,1,.908),p(m,1,.908),p(m,.917,.908),p(m+1,.917,.908),PALE)
            else:quad(p(m,1,.908),p(m+1,1,.908),p(m+1,.917,.908),p(m,.917,.908),PALE)
        pane(f,u,y+.174,1.311*r,2.139)

    def entrance(f,u,span,paint):
        if stage>=5 and number==S6:
            for i in range(4):
                f(u,0,1.52+.294*i,span+.38,.144*(4-i),.296,STONE,"step")
            for s in (-1,1):
                f(u+s*(span/2+.116),0,1.326,.297,.849,2.669,BRICK,"cheek")
                f(u+s*(span/2+.116),.849,1.326,.316,.061,2.67,PALE,"cap")
            f(u,0,.679,span,.573,1.39,STONE,"landing")
            place=f
            def f(x,y,*args):place(x,y+.568,*args)
        y=.116
        b=min(3.92,span-.082)
        f(u,0,.131,b,2.89,.291,DARK,"portal")
        f(u,y,.278,b-.266,2.489,.083,GLASS,"pane","clear")
        f(u,y,.328,.078,2.491,.115,CREAM,"mullion")
        f(u,2.694,.711,b+.116,.203,1.553,paint,"canopy")
        f(u,0,.616,b+.144,y,1.296,STONE,"step")
        if stage>=5:
            f(u,2.191,.323,b-.141,.092,.11,paint,"transom")
            f(u,2.651,.948,b*.473,.051,.172,CREAM,"light")
            if number==T14:f(u,2.794,.688,b+.121,.747,1.412,STONE,"lintel")
        for s in (-1,1):
            f(u+s*(b/2-.097),0,.315,.161,2.794,.62,paint,"jamb")
            f(u+s*.161,.993,.377,.048,.522,.129,CREAM,"pull")

    def lobby(f,length):
        H=base+2*pitch
        f(0,0,.099,length-.231,H,.245,DARK,"portal")
        frames=max(3,round(length/1.683))
        step=(length-.423)/frames
        for i in range(frames):
            x=(i+.5-frames/2)*step
            f(x,.178,.227,step-.071,H-.419,.087,GLASS,"pane","clear")
            f(x,H*.762,.271,step,.11,.07,DARK,"transom")

    def resident(f,u,y,t,key):
        if key%11<changes:
            f(u,y,t+.115,.713,.478,.264,PALE,"ac")
            for l in range(4):
                f(u,y+.065+l*.098,t+.252,.422,.048,.045,DARK,"vent")
        elif key%13<changes:
            f(u,y+.291,t+.169,.659,.17,.354,COCOA,"box")
            f(u,y+.457,t+.176,.613,.148,.269,"#627046","plant")

    def terrace(f,u,y,size,tone,j,a):
        lip={F14:.983,F2:.846,S5:1.04,S10:1.386,S6:1.321}[number]
        paint={F14:DARK,F2:"#9e856a",S5:PALE,S10:SAND,S6:BRICK}[number]
        f(u,y-.163,lip*.49,size-.012,.187,lip+.103,paint,"slab")
        f(u,y,.061,size*.802,2.411,.145,DARK,"frame")
        f(u,y+.081,.155,size*.719,2.222,.116,GLASS,"pane","clear")
        f(u,y+.047,.206,.063,2.323,.071,PALE,"mullion")
        f(u,y+pitch-.161,lip*.49,size-.014,.162,lip+.105,paint,"soffit")
        low=.176 if number==F14 else .679
        f(u,y,lip-.061,size-.022,low,.117,paint,"solid guard")
        f(u,y+1.031,lip-.069,size-.02,.081,.093,DARK,"rail")
        for s in (-1,1):
            x=u+s*(size*.5-.068)
            f(x,y+low-.034,lip-.065,.062,1.103-low,.093,DARK,"post")
            if number in (F14,S5,S6):
                f(x,y,lip*.46,.113,pitch-.139,lip*.931,tone,"reveal")
            else:
                f(x,y,lip*.481,.112,low,lip*.959,paint,"side guard")
                f(x,y+1.03,lip*.48,.086,.084,lip*.976,DARK,"return rail")
        if number==F14:
            for i in range(7):
                f(u,y+.213+i*.119,lip-.067,size-.035,.076,.044,DARK,"slat")

        if stage>=5:
            key=37*a+13*j+int(y/pitch)*7
            if (key%17<changes or number==S5 and key%9<changes):
                f(u,y+1.106,lip-.083,size-.199,pitch-1.26,.092,GLASS,"pane","clear")
                for k in (-1,0,1):
                    f(u+k*(size-.239)/3,y+1.036,lip-.032,.058,pitch-1.15,.087,CREAM,"mullion")
                f(u,y+2.356,lip-.029,size-.143,.073,.071,CREAM,"transom")
            elif key%8<changes:
                awn=BRICK if number==S5 else GOLD if number==F14 else PALE
                f(u,y+2.649,lip*.492,size-.144,.158,lip+.095,awn,"awning")
                f(u,y+2.433,lip-.052,size-.126,.246,.139,awn,"blind")
                if number in (F14,S5):
                    for k in range(6):
                        f(u+(k-2.5)*(size-.174)/6,y+2.439,lip+.019,(size-.172)/12,.24,.016,CREAM,"stripe")
            if number in (S5,S10,S6):
                f(u,y+.771,lip-.061,size-.097,.048,.073,PALE,"rail")
                for k in range(5):f(u+(k-2)*size*.155,y+.666,lip-.071,.036,.388,.058,DARK,"post")

    def lower(f,u,step,j,a,bays):
        mid=min(a,bays-1-a)
        if number==F2:
            if j==2 and a==round(.626*bays):
                f(u,0,.019,step-.039,2.991,.069,DARK,"garage")
                if stage>=5:
                    for side in (-1,1):f(u+side*(step/2-.117),0,1.48,.204,.486,3.019,STONE,"curb")
                f(u,2.932,.394,step,.133,.832,STONE,"canopy")
                return
            if j==2 and a==bays-2:
                entrance(f,u,step,COCOA)
                return
            pane(f,u,base+.672,step*.638,1.453)
            return
        if number==F14 and j==0 and a in (round(bays*.69),round(bays*.26)):
            entrance(f,u,step,GOLD)
        elif number==S10 and (mid<3 or j==0 and mid>=3):
            f(u,0,.039,step-.162,2.919,.177,"#ccb091","shutter")
            if stage>=5:
                for k in range(9):f(u,.322+k*.279,.132,step-.188,.032,.031,"#977460","joint")
                f(u,1.433,.148,.392,.062,.093,DARK,"pull")
            f(u,2.922,.097,step,.199,.233,BRICK,"lintel")
        elif number==S6 and (j!=0 and u>0 or j==0 and u<0):
            f(u,0,.076,step,pitch+base,.174,BRICK,"base")
            pane(f,u,1.19,1.117,1.496,.165)
        else:
            f(u,0,.078,step-.085,3.126,.167,DARK,"shop")
            pane(f,u,.188,step-.263,2.498,.159,DARK)
            if stage>=5:
                f(u,2.006,.298,step-.214,.087,.085,DARK,"transom")
                if number==F14 and j==2 and mid in (4,5,6):
                    f(u,2.866,.931,step,.164,1.733,"#905555","awning")
                    f(u,2.586,1.743,step,.349,.131,"#905555","fascia")
            f(u,2.786,.246,step-.025,.391,.524,DARK if number==F14 else BRICK if number==S6 else SAND,"fascia")

    def notched(f,y,rise,metal,breaks):
        # A hip with selected bays recut into a setback roof terrace.
        # Each cut is expressed in roof fractions for one face only.
        end=min(.164*w,.448*d)
        L=w/2-end
        for sign in (-1,1):
            face=f.offset(0,0,0 if sign==1 else math.pi)
            def p(u,v):return face.point(u,y+rise*(1-2*v/d),v)
            cuts=breaks.get(sign,())
            pts=[(-w/2,-L,0)]+[(s*L,s*L,q) for s,q in cuts]+[(w/2,L,0)]
            for (a,l,c),(b,r,nxt) in zip(pts,pts[1:]):
                z=(.5-c)*d
                quad(p(a,z),p(b,z),p(r,0),p(l,0),metal)
                if c:
                    face((a+b)/2,y-.001,z,(b-a),2*rise*c,.064,PALE,"curb")
                    face((a+b)/2,y+.024,d*.495,b-a,.327,.137,PALE,"guard")
                if c!=nxt:
                    A,B=p(b,z),p(b,(.5-nxt)*d)
                    tri(A,B,face.point(b,y,min(z,(.5-nxt)*d)),STONE)
            tri(face.point(w/2,y,-d/2),p(L,0),p(w/2,d/2),metal)
        f(0,y+rise-.037,0,L*2,.124,.168,metal,"ridge")

    def skyline(f):
        y=h+.147
        metal="#a6a39c"
        if number in (S10,S6):
            cut=.103 if number==S6 else .087
            v=.711 if number==S6 else .668
            notched(f,y,d*.12,metal,{-1:[(-v-.115,cut),(-v+.117,0),(v-.117,cut),(v+.115,0)]})
            L=w*(.267 if number==S6 else .302)
            z=d*(.133 if number==S6 else .101)
            f(0,y-.037,z,L,d*.117+.417,d*.282,PALE,"headhouse")
            f(0,y+d*.117+.369,z,L+.214,.146,d*.294,metal,"cap")
            f(0,y+d*.117+.443,z+d*.109,L*.42,.23,d*.077,DARK,"vent")
            for sign in (-1,1):
                f(0,h-.107,sign*d/2,w,.192,1.377,BRICK,"coping")
        elif number==S5:
            notched(f,y,min(2.31,d*.097),"#b9b8af",{-1:[(-.695,.108),(-.549,0),(.665,.095),(.792,0)]})
            f(0,y,-.132*d,.289*w,2.127,.211*d,PALE,"headhouse")
            f(0,y+2.106,-.132*d,.302*w,.154,.222*d,metal,"cap")
            count=max(5,round(w*.265/1.26))
            for i in range(count):
                f((i+.5-count/2)*w*.265/count,y+2.253,-.132*d,w*.265/count-.081,.099,.149*d,"#545769","panel")
        elif number==F14:
            cut=[(-.825,.087),(-.69,0),(-.229,.106),(-.076,0),(.06,.099),(.179,0),(.711,.1),(.812,0)]
            notched(f,y,d*.103,metal,{-1:cut,1:cut})
            for sign in (-1,1):
                f(.241*w*sign,y,0,w*.135,d*.102+.326,1.638,STONE,"headhouse")
                f(.241*w*sign,y+d*.102+.303,0,w*.142,.132,1.775,metal,"cap")
        else:
            # Three independent fields. End at the party line.
            for left,right,rise in ((-.5,-.233,1.197),(-.233,.226,1.674),(.226,.5,1.386)):
                roof_field(f.offset(w*(left+right)/2,0),w*(right-left),d,y,rise,metal,0)
            f(0,y,.128*d,w*.157,2.016,d*.178,PALE,"headhouse")
            f(0,y+1.967,.128*d,w*.168,.161,d*.188,"#7b7975","cap")
            for sign in (-1,1):
                face=f.offset(0,sign*d/2,0 if sign==1 else math.pi)
                for k in (-1,1):
                    face(k*w*.286,h-.563,.448,.216*w,.151,1.428,STONE,"cornice")
                    for i in range(7):
                        face(k*w*.286+.032*w*(i-3),h-.474,.926,.075,1.442,.101,CREAM,"fin")
                    face(k*w*.286,h+.921,.467,.219*w,.096,.988,PALE,"lintel")
        count=max(4,round(w/5))
        for i in range(count):
            if number==S5 and abs(i+.5-count/2)<count*.136:continue
            x=(i+.5-count/2)*w*.806/count
            z=d*(.204 if i%2==1 else -.241)
            peak=(d*.077 if number!=F2 else 1.15)+.339
            f(x,y-.054,z,.422,peak,.447,PALE,"vent")
            f(x,y+peak-.101,z,.531,.111,.563,DARK,"cap")

    def crown(f,x,z,c,a,b):
        local=f.offset(x,z)
        local(0,c+.159,0,.331*w,.412,.345*d,STONE,"coping")
        roof_field(local,.33*w,.344*d,c+.565,.539,"#716865",1.651)
        local(-a*w*.072,c+.424,-b*d*.068,.137*w,1.432,.141*d,COCOA,"stair")
        local(-a*w*.072,c+1.84,-b*d*.068,.152*w,.141,.15*d,STONE,"cap")
        # Lift the outer lobes independently, retaining the recessed slot.
        for sign in (-1,1):
            local(sign*w*.141,c-.177,b*d*.151,.356,1.362,.561,PALE,"fin")

    def tower(f):
        f(0,0,0,.517*w,h-.337,.586*d,COCOA,"core")
        if stage>=4:
            f(0,h-.41,0,.236*w,1.457,.256*d,PALE,"lift")
            f(0,h+1.008,0,.248*w,.127,.271*d,"#766d6c","cap")
            for k in range(6):
                f(0,h+1.123,d*.039*(k-2.5),w*.222,.186,.39,STONE,"rib")
        for a in (-1,1):
            for b in (-1,1):
                x,z=a*.243*w,b*.251*d
                c=h+(.879 if a==b else -.784)
                f(x,0,z,.326*w,c,.338*d,wall)
                f(x,c,z,.327*w,.18,.342*d,DARK,"roof")
                if stage>=4:crown(f,x,z,c,a,b)
                for j,u,v,length in ((0 if b>0 else 2,x,.42*d*b,w*.326),
                                     (1 if a>0 else 3,.406*w*a,z,d*.338)):
                    side=basis(u,v,j*math.pi/2)
                    sign=(a*b if j%2==0 else -a*b)
                    side(-sign*(length/2-.264),0,.193,.527,c,.436,PALE,"pier")
                    if stage>=3:lobby(side,length)
                    if stage>=5:
                        for k in (-.44,.011,.445):
                            side(sign*k*length,0,.156,.064*length,c,.345,wall,"pier")
                        side(0,2.177,.319,length-.23,.139,.144,DARK,"transom")
                        if not j%2:
                            side(sign*.215*length,c-.144,.944,.415*length,.192,2.03,wall,"canopy")
                    for i in range(2 if stage>=3 else 0,n):
                        y=base+i*pitch
                        if y>c-2:continue
                        for q in (-.18,.215):
                            if stage>=5:
                                X=q*length*sign
                                key=11*a+31*b+i*3+j
                                if q>0 and not j%2 and (i-2 in (0,2) or i==n-4):
                                    side(X,y-.117,.727,length*.405,.166,1.527,wall,"slab")
                                    side(X,y,1.402,length*.408,.893,.126,wall,"guard")
                                    for edge in (-1,1):
                                        side(X+edge*(length*.204-.061),y,.693,.126,.899,1.427,wall,"return")
                                    pane(side,X,y+.136,length*.316,2.173)
                                    if key%7<changes:
                                        pane(side,X,y+.893,length*.377,1.768,1.336,PALE)
                                    continue
                                if q<0 or j%2:
                                    wing=length*(.333 if q<0 else .312)
                                    side(X,y-.021,.186,wing,pitch,.396,STONE,"bay")
                                    side(X,y-.067,.236,wing+.071,.164,.516,wall,"sill")
                                    side(X,y+.199,.398,wing-.111,.577,.112,PALE,"panel")
                                    pane(side,X,y+.879,wing-.182,1.466,.396,PALE)
                                    side(X,y+1.971,.539,wing-.097,.071,.089,PALE,"transom")
                                    resident(side,X,y+.211,.439,key)
                                    continue
                            if stage>=3 and q>0 and not j%2:
                                curved(side,q*length*sign,y,length*.193,wall)
                            else:pane(side,q*length*sign,y+.827,min(1.922,length*.271))
        for j in range(4):
            side=basis(*[(0,d*.293),(w*.2585,0),(0,-d*.293),(-w*.2585,0)][j],j*math.pi/2)
            if stage>=5:
                for i in range(2,n):
                    for e in (-1,1):pane(side,e*.061*w,base+i*pitch+.514,.62,1.837,0,DARK)
                side(0,0,.6,.112*w,h-.531,1.252,"#7e5140","shaft")
            else:side(0,0,.118,2.712,h-.531,.266,"#7e5140","shaft")
            if j==2 and stage>=3:
                side(0,0,d*.061,.16*w,base+2*pitch,d*.124,DARK,"portal")
                entrance(side.offset(0,d*.123),0,.157*w,PALE)
                pane(side,0,3.321,.14*w,2.665,d*.124,DARK)

    def arcade(f):
        # Actual through routes, open return under the east end.
        H=base+pitch
        for l,r in ((-.5,-.285),(-.203,.218),(.308,.373)):
            f(w*(l+r)/2,0,0,w*(r-l),H,d,"#ac8874","podium")
            for s in (-1,1):
                face=f.offset((l+r)*w/2,s*d/2,0 if s==1 else math.pi)
                bays=max(1,round(w*(r-l)/3.43))
                step=w*(r-l)/bays
                for a in range(bays):
                    if stage>=3 and a in (0,bays-1):
                        entrance(face,(a+.5-bays/2)*step,step,COCOA)
                    else:pane(face,(a+.5-bays/2)*step,.995,min(1.877,.71*step))
        for x in (.384,.481):
            f(x*w,H-.307,0,.674,.343,d,"#c6a794","beam")
            for z in (-.444,-.152,.152,.444):
                if stage>=5:
                    f(x*w,0,z*d,.616,.492,.628,COCOA,"plinth")
                    f(x*w,H-.577,z*d,.741,.302,.824,PALE,"capital")
                f(x*w,0,z*d,.579,H,.594,"#b58f79","pier")

        if stage>=5:
            for x in (-.244,.263,.434):
                for z in (-.357,.357):
                    f(w*x,H-.099,d*z,.946,.127,.267,CREAM,"light")

    def ribbon(f,j,length):
        end=j%2
        twin=number in (S6,S10)
        bays=max(3,round(length/3.03))
        if twin and not end:bays=max(11,2*round((length/3.13-1)/2)+1)
        step=length/bays
        for a in range(bays):
            u=(a+.5-bays/2)*step
            q=u/length
            m=abs(q)
            k=min(a,bays-1-a)
            tint=wall
            depth=.097
            if number==F14:
                depth=.277 if a%3 else .064
                if a%5==1:tint=DARK
            if number==F2:
                depth=.42 if k%4 else .217
                tint="#847463" if a%3==1 else PALE
            if number==S5:
                depth=.281 if k%3==0 else .073
                tint="#a48774" if k==1 else wall
            if twin:
                if end:
                    tint=SAND if number==S6 else BRICK
                elif number==S10:
                    tint=BRICK if m<.096 or .253<m<.339 else SAND
                else:
                    tint=BRICK if m<.194 or .29<m<.413 else SAND
                depth=.524 if tint==BRICK else .317
                if j==0 and a==bays//2:
                    f(u,0,.218,step,h,.471,BLUE,"shaft")
                    if stage>=3:entrance(f.offset(0,.468),u,step,BRICK)
                    for i in range(1 if stage>=3 else 0,n):
                        y=base+i*pitch
                        f(u,y,.499,step-.16,pitch-.187,.119,"#446c7b","pane","clear")
                        f(u,y,.578,.073,pitch,.053,CREAM,"mullion")
                        f(u,y+pitch*.43,.573,step,.082,.062,CREAM,"transom")
                    continue
            start=2 if number==F2 else 1
            if stage>=5 and number==F2:
                for k0 in (0,1):
                    for h0 in (.358,.716,2.713,2.889):
                        f(u,k0*pitch+h0,.014,step,.036,.05,"#705a43","joint")
                if (a+2*j)%5<changes:f(u,base+pitch+1.669,.158,.644*step,.728,.119,CREAM,"blind")
            if stage>=3:
                if number!=S5:lower(f,u,step,j,a,bays)
                if number==F2:pane(f,u,base+pitch+.816,step*.618)
                if number==F14:active=(a%4 in (0,2) if not end else a==bays//2)
                if number==F2:active=(not end and (a%4==2 or j==0 and a==0) or j==3 and a in (1,bays-1))
                if number==S5:active=(not end and k%5 in (1,3))
                if twin:
                    center=abs(a-bays//2)
                    active=(j==0 and center in ((2,3) if number==S10 else (1,)) or
                            j==2 and center==2 or number==S10 and end and k==0 or
                            number==S6 and end and center==0)
                if active:
                    for i in range(start,n):terrace(f,u,base+i*pitch,step,tint,j,a)
                    continue
            f(u,base+start*pitch,depth/2-.007,step-.009,h-base-start*pitch,depth+.014,tint,"field")
            for i in range(start if stage>=3 else 0,n):
                y=base+i*pitch
                if number==S5 and not i:continue
                t=depth if i>=start else 0
                if number==F14 and i==1:
                    f(u,y,t+.034,step,pitch,.091,STONE,"panel")
                    t+=.081
                if stage>=5:
                    key=7*i+11*a+j*13
                    resident(f,u,y+.226,t,key)
                    if key%19<changes:
                        f(u,y+1.811,t+.155,min(step*.613,1.87),.634,.092,PALE,"blind")
                    if number in (S6,S10) and tint==BRICK and not end:
                        f(u,y+.668,t+.161,step*.703,.096,.362,tint,"sill")
                        f(u,y+1.094,t+.277,step*.699,.06,.053,DARK,"rail")
                        for ti in range(5):
                            f(u+(ti-2)*step*.149,y+.742,t+.277,.045,.367,.049,DARK,"post")
                pane(f,u,y+.868,min(step*.577,1.797),1.497,t,DARK if number==F14 else CREAM)

    def structure(f):
        if number==T14:
            tower(f)
            return
        start=2 if number==F2 else 1
        H=base+pitch*start
        if number==S5:arcade(f)
        else:f(0,0,0,w,H,d,"#987e65" if number==F2 else "#a59586","podium")
        f(0,H,0,w,h-H,d,wall)
        f(0,h,0,w,.156,d,DARK,"roof")
        if stage>=4:skyline(f)
        for j in range(4):
            if j==1 and number==F2:continue
            span=d if j%2 else w
            side=f.offset(*[(0,d/2),(w/2,0),(0,-d/2),(-w/2,0)][j],j*math.pi/2)
            ribbon(side,j,span)

    f=basis(0,0)
    if stage>=2:structure(f)
    else:
        f(0,0,0,w,h,d,wall)
        f(0,h,0,w,.156,d,DARK,"roof")
        for j in range(4):
            if j==1 and number==F2:continue
            span=d if j%2 else w
            side=f.offset(*[(0,d/2),(w/2,0),(0,-d/2),(-w/2,0)][j],j*math.pi/2)
            bays=max(1,round(span/3.11))
            for a in range(bays):
                u=span*((a+.5)/bays-.5)
                for i in range(n):
                    pane(side,u,base+.871+i*pitch,1.52)
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,PALE,"roofMesh",0,0,0,mesh])
    return rows
def closeups(number,w,d,n):
    x,sign={F14:(.211*w,1),F2:(-.197*w,-1),S5:(.27*w,1),
            S10:(0,1),S6:(0,1),T14:(0,-1)}[number]
    h=n*P
    yaw=0 if sign==1 else 180
    z=sign*d/2
    return [[x,2.185,z+sign*13,yaw,2.8,38],
            [-x+sign*4,h*.542,-z-sign*14,(180-yaw)+15,1,39],
            [w*.19,h+16,d*.5+16,-26,-38,57],
            [-w*.32,h+13,-d*.5-13,151,-33,58]]
