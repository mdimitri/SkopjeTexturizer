"""Independent street studies for five Star Aerodrom sites. Units are metres."""
import math

CLINIC,BEND,K15,V19,V1=34159646,1316985097,958633149,660789864,660789863
PLANS={CLINIC:("osm_34159646",73.9,60,3,-58.5),
       BEND:("osm_1316985097",84.5,27.1,10,81),
       K15:("osm_958633149",64.4,28.2,10,-60),
       V19:("osm_660789864",45.2,16.9,8,-58.5),
       V1:("osm_660789863",35,16.2,9,-58.5)}
LABELS={CLINIC:"Polyclinic / Kosta Novakovic",BEND:"Angled apartment block / 1316985097",
        K15:"Kosta Novakovic 15",V19:"Vasko Karangeleski 19",V1:"Vasko Karangeleski 1"}
LIMITS={CLINIC:((50,108),(44,84),(2,6)),BEND:((62,122),(22,38),(4,16)),
        K15:((44,99),(20,40),(4,18)),V19:((32,72),(14,30),(4,15)),V1:((26,57),(13,28),(4,15))}
VIEWS={CLINIC:[25,6,21],BEND:[5,11,16],K15:[9,5,12],V19:[0,5,8],V1:[0,4,1]}
STONE='#b9b4a5'
CREAM,PALE,BLUE,DARK,GLASS="#eceae0","#d9d4c6","#435f81","#494748","#687680"
SLATE,ORANGE,PUTTY,BROWN="#475164","#bd6945","#ab9e92","#855549"
P=2.92


def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w=W if width is None else width
    d=D if depth is None else depth
    n=N if levels is None else levels
    if not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number]))
            and n==int(n) and changes in range(5) and stage in range(1,6)):
        raise ValueError("outside family 103 limits")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    pitch=3.36 if number==CLINIC else P
    base=.83 if number in (CLINIC,BEND) else .428
    wall={CLINIC:CREAM,BEND:CREAM,K15:"#dfddd2",V19:"#c7b5a7",V1:BROWN}[number]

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

    def loggia(f,u,y,t,span,paint,key):
        lip={K15:1.027,V19:1.39,V1:.903,BEND:1.211}[number]
        if stage==5 and number==V1:lip=.479
        width=min(span-.03,4.34)
        f(u,y-.164,t+lip/2,width,.184,lip+.064,CREAM,"slab")
        f(u,y,t+.062,width*.744,2.411,.158,DARK,"frame")
        f(u,y+.08,t+.142,width*.671,2.247,.056,GLASS,"pane","clear")
        f(u,y,t+.183,.067,2.34,.079,CREAM,"mullion")
        f(u,y,t+lip,width,.588,.123,paint,"solid guard")
        f(u,y+1.031,t+lip,width,.074,.073,DARK,"rail")
        for s in (-1,1):
            f(u+s*(width/2-.063),y,t+lip*.5,.112,.589,lip,paint,"side guard")
            f(u+s*(width/2-.061),y+1.033,t+lip*.5,.066,.071,lip,DARK,"return rail")
            f(u+s*(width/2-.061),y+.572,t+lip,.064,.504,.069,DARK,"post")
        if number==K15:
            if stage<5:f(u+width*.29,y+.041,t+lip+.138,width*.425,1.39,.24,SLATE,"screen")
            else:
                x=u+width*.273
                size=width*.423
                for m in (-1,1):
                    f(x+m*size/2,y-.076,t+lip+.155,.086,1.468,.318,SLATE,"mount")
                for m in range(8):
                    f(x+size*(m/7-.5),y-.051,t+lip+.302,.055,1.421,.069,SLATE,"slat")
                for m in range(7):
                    f(x,y-.033+m*.225,t+lip+.296,size,.071,.104,SLATE,"slat")
        if stage==5:
            for i in range(1,7):
                f(u+width*(i/7-.5),y+.564,t+lip,.043,.483,.064,DARK,"picket")
            if number==V19 and (key+int(y/pitch)*3)%9<changes:
                f(u,y+1.062,t+lip-.073,width-.101,1.714,.093,GLASS,"pane","clear")
                for m in (-1,0,1):
                    f(u+m*(width/2-.078),y+1.056,t+lip,.063,1.731,.076,CREAM,"screen joint")
                f(u,y+2.768,t+lip/2,width,.107,lip+.075,CREAM,"visor")
        if number==BEND:
            f(u,y+pitch-.163,t+lip/2,width,.163,lip+.064,CREAM,"lintel")

    def entrance(f,u,span,paint):
        y=.116
        b=min(3.92,span-.082)
        f(u,0,.131,b,2.89,.291,DARK,"portal")
        f(u,y,.278,b-.266,2.489,.083,GLASS,"pane","clear")
        f(u,y,.328,.078,2.491,.115,CREAM,"mullion")
        f(u,2.694,.711,b+.116,.203,1.553,paint,"canopy")
        f(u,0,.616,b+.144,y,1.296,PUTTY,"step")
        for s in (-1,1):
            f(u+s*(b/2-.097),0,.315,.161,2.794,.62,paint,"jamb")
            f(u+s*.161,.993,.377,.048,.522,.129,CREAM,"pull")

    def handrails(f,span):
        # Continuous pitched rails over level posts along the incline.
        p=f.point
        for sign in (-1,1):
            u=sign*span*.221
            for i in range(7):
                f(u,.811-.807*i/6,2.19+i*1.28,.071,1.049,.071,BLUE,"rail support")
            for h in (.551,.988):
                path=[p(u+i,.819+h-.807*j,k) for j,k in ((0,2.19),(1,9.87))
                      for i in (-.039,.039)]
                a,b,c,e=path
                def lift(q):return (q[0],q[1]+.063,q[2])
                quad(a,c,e,b,BLUE)
                quad(lift(a),lift(c),lift(e),lift(b),BLUE)
                for x,y in ((a,c),(c,e),(e,b),(b,a)):quad(x,y,lift(y),lift(x),BLUE)

    def clinical_entry(f,span):
        f(0,0,.142,span,base+pitch,.314,BLUE,"hall")
        for s in (-1,1):
            if stage==5:
                x=s*.347*span
                f(x,.79,.43,span*.226,2.834,.284,DARK,"portal")
                pane(f,x,1.012,span*.226-.277,2.411,.573,BLUE)
                for i in range(5):
                    f(x,0,1.749+i*.397,span*.226,.833-.159*i,2.384-.376*i,PUTTY,"step")
            else:entrance(f.offset(0,.29),s*span*.319,span*.274,PALE)
            for x in (.47,.234):
                f(s*x*span,.011,1.861,.307,3.988,.377,PALE,"pier")
            for i in range(5 if stage<5 else 0):
                f(s*.347*span,0,2.1+i*.315,span*.24,.833-.159*i,3.211-i*.63,PUTTY,"step")
        f(0,3.892,1.104,span+.11,.303,2.168,PALE,"canopy")
        f(0,0,1.093,span*.45,.822,2.198,PALE,"landing")
        p=f.point
        if stage==5:
            handrails(f,span)
            pane(f,0,1.236,span*.394,1.955,.321,BLUE)
        l,r=-span*.225,span*.225
        quad(p(l,.821,2.19),p(l,.014,9.87),p(r,.014,9.87),p(r,.821,2.19),PUTTY)
        for x in (l,r):
            tri(p(x,.821,2.19),p(x,.014,2.19),p(x,.014,9.87),PUTTY)

    def particular(f,u,t,y,step,j,k,key,i,a,bays,tone,mid):
        side=j%2
        if number==CLINIC:return False
        if stage==5 and number==BEND and i==0 and j==0 and a==bays//2:
            entrance(f,u,step,SLATE)
            return True
        if not i:
            if number==BEND or (number==V19 and (side or mid>.333)):
                f(u,0,.097,step-.013,pitch+base,.215,DARK,"grid")
                pane(f,u,.192,step-.215,pitch-.182,.208,STONE)
                return True
            isdoor=((number==V19 and .232<=mid<.302) or
                    (number==V1 and mid<.037) or
                    (number==K15 and a%6==2))
            if number==V19:isdoor=a in (round(bays*.239-.5),bays-1-round(bays*.239-.5))
            if j==2 and isdoor:
                entrance(f,u,step,DARK)
                return True
            return False
        if number==V1:
            if stage==5 and j==2 and mid<.04:
                f(u,y,t+.053,step,pitch,.112,PUTTY,"recess")
                pane(f,u,y+1.182,min(step*.819,2.122),1.122,t+.118)
                return True
            if (side and mid<.131) or (not side and (a in (bays//2-1,bays//2+1) if j==0 else mid<.04)):
                loggia(f,u,y,t,step,CREAM if side else BROWN,key)
                return True
            if (side and a in (1,bays-2)) or (not side and abs(a-bays//2)==(2 if j==0 else 1)):
                pane(f,u,y+.211,1.264,2.162,t)
                f(u,y+.076,t+.239,1.636,.124,.508,DARK,"slab")
                if stage==5:
                    for m in range(10):
                        f(u-.731+m*.162,y+.188,t+.46,.071,.89,.091,"#624a43","slat")
                    for h in (.219,1.024):
                        f(u,y+h,t+.455,1.634,.063,.133,DARK,"cross rail")
                else:f(u,y+.186,t+.464,1.636,.863,.096,"#624a43","screen")
                return True
        if number==K15 and stage==5 and not side and a%4==0:
            f(u,y+.622,t+.049,step-.138,1.914,.146,"#948d84","spandrel")
            for m in (-1,0,1):
                pane(f,u+m*step*.291,y+.852,step*.207,1.359,t+.129)
            return True
        if number==K15 and not side and a%4 in (1,):
            loggia(f,u,y,t,step,PALE,key)
            return True
        if number==V19:
            if (side and a in (0,bays-1)) or (not side and a in (bays//2-1,bays//2)):
                loggia(f,u,y,t,step,PALE,key)
                return True
            if stage==5 and not side and .085<mid<.173:
                pane(f,u,y+.279,1.307,2.15,t)
                for j0 in range(4):
                    f(u,y+.363+j0*.233,t+.163,1.483,.052,.098,PALE,"rail")
                return True
            if not side and .198<mid<.258:
                pane(f,u,y+.872,1.807,.832,t)
                return True
        if number==BEND:
            active=(j==1 and tone!=CREAM or j==3 and mid<.194 or
                    not side and ((k==1 and (a in (0,bays-1) or mid<.131)) or
                                  (k==0 and a%8 in (2,6) and mid<.441)))
            if active:
                loggia(f,u,y,t,step,tone if tone in (ORANGE,SLATE) else SLATE,key)
                return True
        return False

    def modules(f,length,depth,y,rise):
        # A solar strip on the positive slope of a pitched roof.
        cells=max(3,round(length*.863/1.35))
        tracks=max(2,round(depth*.31/1.22))
        dx=length*.863/cells
        dz=depth*.31/tracks
        def p(x,z,h):return f.point(x,y+rise*(1-z/(depth/2))+h,z)
        for i in range(cells):
            for j in range(tracks):
                a=(i-cells/2)*dx
                b=a+dx-.063
                u=depth*.093+dz*j
                v=u+dz-.078
                patch=[(a,u),(a,v),(b,v),(b,u)]
                quad(*(p(x,z,.112) for x,z in patch),"#454b5c")
                for A,B in zip(patch,patch[1:]+patch[:1]):
                    quad(p(*A,.112),p(*A,0),p(*B,0),p(*B,.112),"#939593")

    def dormer(f,y,span,wide):
        reach=2.428 if wide else 1.927
        top=2.32 if wide else 1.975
        f(0,y,-reach/2,span,top,reach,wall,"dormer")
        pane(f,0,y+.391,span-.418,top-.696)
        canopy=f.offset(0,-reach/2,-math.pi/2)
        f(0,y+top,-reach/2,span+.219,.155,reach+.224,PALE,"eave")
        roof_field(canopy,reach+.235,span+.223,y+top+.152,.482,DARK,0)

    def cap(k,f,L,D,h):
        metal="#a6a4a0"
        if stage==5 and number!=CLINIC:
            for a in range(max(2,round(L/8))):
                x=L*((a+.5)/max(2,round(L/8))-.5)
                z=D*(.203 if a%2 else -.207)
                peak={BEND:1.182,V19:2.923,K15:2.54,V1:2.318}[number]
                f(x,h-.138,z,.323,peak+.138,.386,PUTTY,"vent")
                f(x,h+peak-.028,z,.451,.114,.497,DARK,"cap")
        if number==BEND:
            # Faceted low roofs meet on a common diagonal, no duplicate
            # overlapping eave plates at the elbow.
            theta=-math.atan2(.536*d,.208*w)
            delta=.296*d*math.tan(-theta/2)
            half=D/2
            left=-L/2
            right=L/2
            p=f.point
            def limit(s):
                return (left if k else left-s*delta,right+s*delta if k else right)
            A,B=limit(-1)
            E,C=limit(1)
            u,v=p(left,h+.892,0),p(right,h+.892,0)
            for s,(l,r) in ((1,(E,C)),(-1,(A,B))):
                a,b=p(l,h+.143,s*half),p(r,h+.143,s*half)
                quad(a,b,v,u,metal) if s==1 else quad(b,a,u,v,metal)
                f((l+r)/2,h-.036,s*half,r-l,.205,.152,CREAM,"eave")
            x=left if k else right
            tri(p(x,h,half),p(x,h,-half),u if k else v,CREAM)
            f(0,h+.837,0,L,.126,.159,metal,"ridge")
            for x in ([0] if k else [-L*.284,L*.174]):
                f(x,h-.056,.213,4.089,1.906,4.411,PALE,"lift")
                f(x,h+1.828,.213,4.274,.183,4.643,metal,"roof")
            return
        f(0,h,0,L+.244,.207,D+.353,PALE if number!=V1 else DARK,"eave")
        y=h+.203
        if number==CLINIC:
            if k==4:
                f=f.offset(0,0,-math.pi/2)
                L,D=D,L
            rise=min(2.128,D*.106)
            roof_field(f,L+.244,D+.353,y,rise,metal,0)
            if k in (0,2,4):modules(f,L,D+.353,y,rise)
        elif number==V19:
            # Broken attic over both street elevations.
            roof_field(f,L+.241,D+.35,y,3.349,"#8a8886",0)
            count=max(7,2*round(L/7.9)+1)
            step=L/count
            for j in (0,1):
                side=f.offset(0,(1 if not j else -1)*D/2,math.pi*j)
                for i in range(count):
                    u=(i+.5-count/2)*step
                    if stage==5 and (j==0 and i%3==1 or j==1 and abs(i-count//2)==1):continue
                    if abs(i-count//2)==round(count*.223):
                        side(u,y,-D*.179,step*.785,3.481,D*.382,PUTTY,"stair")
                        pane(side,u,y+1.046,step*.545,.927,D*.012)
                        side(u,y+3.46,-D*.179,step*.824,.193,D*.391,DARK,"cap")
                    else:
                        wide=i==count//2
                        if stage==5 and wide and j==1:
                            dormer(side.offset(u,-.588),y,step*1.782,True)
                        else:dormer(side.offset(u,-.162),y,step*(.843 if wide else .57),wide)
        else:
            rise=2.281 if number==K15 else 2.013
            roof_field(f,L+.245,D+.354,y,rise,metal if number==K15 else "#55555c",D*.464)
            for x in ([-L*.175,L*.175] if number==K15 else [0]):
                length=5.152 if number==K15 else min(5.486,L*.19)
                f(x,y-.025,0,length,rise+1.411,4.07,PUTTY,"lift")
                f(x,y+rise+1.36,0,length+.215,.194,4.216,metal,"cap")
            if number==V1:
                for s in (-1,1):
                    f(s*L*.374,y,0,L*.248,.931,.166,DARK,"flashing")

    def block(k,f,L,D,count,visible):
        h=pitch*count+base
        f(0,0,0,L,h,D,wall)
        if stage==5 and number!=BEND:
            f(0,0,0,L+.105,.424,D+.113,PUTTY,"plinth")
        if stage>=4:cap(k,f,L,D,h)
        else:f(0,h,0,L+.164,.236,D+.176,DARK,"roof")
        for j in visible:
            span=D if j%2 else L
            side=f.offset(*[(0,D/2),(L/2,0),(0,-D/2),(-L/2,0)][j],j*math.pi/2)
            if stage>=2:
                band(side,span,count,k,j)
                continue
            bays=max(1,round(span/3.2))
            for a in range(bays):
                u=span*((a+.5)/bays-.5)
                for i in range(count):
                    pane(side,u,base+.871+i*pitch,1.52)

    def band(f,span,count,k,j):
        side=j%2
        if number==CLINIC:
            if stage==5 and side and k in (0,2,3):
                x=-span*.323
                f(x,0,.129,span*.222,pitch*count+base,.271,BLUE,"shaft")
                for i in range(count):
                    pane(f,x,.431+i*pitch,span*.212,2.876,.279,BLUE)
                y=base+(count-.46)*pitch
                p=f.point
                def disk(radius,m):
                    a=m*math.pi/16
                    return p(span*.217+radius*math.cos(a),y+radius*math.sin(a),.04)
                for m in range(32):
                    quad(disk(.469,m),disk(.622,m),disk(.622,m+1),disk(.469,m+1),PALE)
                    tri(p(span*.217,y,.041),disk(.469,m),disk(.469,m+1),DARK)
                return
            if k==1 and j==0:
                f(0,0,.104,span,base+count*pitch,.233,BLUE,"hall")
                if stage>=3:clinical_entry(f,span)
                for i in range(1 if stage>=3 else 0,count):
                    bays=max(2,round(span/2.5))
                    for a in range(bays):
                        pane(f,(a+.5-bays/2)*span/bays,base+i*pitch+.37,span/bays-.312,2.25,.236,BLUE)
                return
            bays=max(2,round(span/2.82))
        elif number==V19:
            bays=max(5,2*round(span/7)+int(side))
        elif number==V1:
            bays=max(3,2*round((span/3.5-1)/2)+1)
        elif number==BEND:
            bays=max(5,round(span/3.06))
        else:
            bays=max(3,round(span/3.06))
        step=span/bays
        for a in range(bays):
            u=(a+.5-bays/2)*step
            pos=u/span
            mid=abs(pos)
            key=37*k+13*j+a
            tone=wall
            depth=.051
            if number==BEND:
                if k==1 or (not side and (pos if j else -pos)>.322):
                    tone=SLATE
                if j==1:
                    tone=ORANGE if a in (0,bays-1) else SLATE if a==bays//2 else CREAM
                if not side and tone!=SLATE and a%8 in (2,6):
                    tone=ORANGE if a%8==2 else SLATE
                depth=.35 if a%4 else .18
            if number==K15:
                tone="#aca99f" if a%4 in (0,3) or side else CREAM
                depth=.615 if a%4 in (0,3) else .19
            if number==V19:
                tone="#beac9d" if not side and .19<mid<.33 else wall
                depth=.44 if .14<mid<.26 or mid<.147 else .089
            if number==V1:
                tone=CREAM if (side and mid<.14 or not side and .142<mid<.343) else BROWN
                depth=.266 if tone==BROWN else .077
            if stage>=3 and number==BEND and k==1 and j==2 and a==0:
                depth=.033
            if number!=CLINIC:
                f(u,pitch+base,depth/2-.003,step-.008,(count-1)*pitch,depth+.006,tone,"bay")
            if stage==5 and number==CLINIC and k==0 and j==0 and a==round(bays*.661-.5):
                high=(count-1)*pitch
                y=base+pitch
                f(u,y,.231,step,high,.478,PALE,"tower")
                for s in (-1,1):
                    f(u+s*step*.439,y,.574,.206,high,.386,PUTTY,"fin")
                for i in range(1,count):
                    pane(f,u,base+i*pitch+.204,step*.685,pitch-.477,.479,BLUE)
                    f(u,base+i*pitch+.053,.535,step*.74,.267,.321,BLUE,"spandrel")
                pane(f,u,base+.892,step*.692,1.533,0,BLUE)
                continue
            for i in range(count):
                y=base+i*pitch
                t=depth if i and number!=CLINIC else 0
                if stage>=3 and particular(f,u,t,y,step,j,k,key,i,a,bays,tone,mid):continue
                paint=BLUE if number==CLINIC else CREAM
                width=min(1.71,step*.641)
                if number==CLINIC:
                    width=min(2.139,step*.79) if i==0 else .914
                    if i:
                        for s in (-1,1):
                            pane(f,u+s*step*.236,y+.853,min(.83,step*.31),1.622,t,BLUE)
                        continue
                if number==V1 and i in (count//2+(1 if pos>0 else -1),) and mid>.168:
                    f(u,y-.43,t+.029,step,1.314,.061,CREAM if tone==BROWN else BROWN,"stripe")
                    t+=.063
                if number==BEND and i and tone==SLATE and a%3==1 and i%4 in (1,2):
                    f(u,y,t+.039,step-.022,pitch,.092,ORANGE,"panel")
                    t+=.091
                pane(f,u,y+.852,width,1.55,t,paint)
                if stage==5:
                    f(u,y+.773,t+.088,width+.239,.077,.222,PALE,"sill")
                    if number in (V1,V19,K15) and (key*3+i*7)%8<changes:
                        f(u,y+2.368,t+.083,width+.146,.169,.241,PALE,"roller")
                        f(u,y+1.656,t+.159,width,.741,.066,PALE,"blind")
                    if number==V19 and mid<.222 and (key+i*3)%6<changes:
                        f(u,y+.213,t+.163,.739,.461,.393,CREAM,"ac")
                        for u0 in range(5):
                            f(u,y+.251+.078*u0,t+.368,.631,.022,.03,PUTTY,"grille")

    def structure():
        if number==CLINIC:
            for k,(a,b,fl) in enumerate(((-.453,.046,n),(.046,.192,n-1),(.192,.535,n-1))):
                block(k,basis(w*(a+b)/2,d*(.365 if k==1 else .392)),w*(b-a),d*(.171 if k==1 else .222),
                      fl,[(0,3),(0,2),(0,1,2)][k])
            block(3,basis(.054*w,-.381*d),.993*w,.232*d,n-1,[2,1,3])
            block(4,basis(-.205*w,.006*d),.208*w,.552*d,n,[3])
            block(5,basis(.009*w,-.003*d),.222*w,.248*d,n-1,[1,0,2])
            if stage==5:
                # The transverse connector masks only part of each wing.
                # Omit glazing exactly where its walls meet the two arms.
                def internal(x0,x1,z,normal,count):
                    f=basis(w*(x0+x1)/2,d*z,0 if normal>0 else math.pi)
                    band(f,(x1-x0)*w,count,6,0)
                for x0,x1 in ((-.453,-.309),(-.101,.046)):
                    internal(x0,x1,.281,-1,n)
                for x0,x1 in ((-.4425,-.309),(-.101,.5505)):
                    internal(x0,x1,-.265,1,n-1)
                for a,b in ((-.265,-.127),(.121,.281)):
                    f=basis(-.101*w,d*(a+b)/2,math.pi/2)
                    band(f,(b-a)*d,n,6,1)
        elif number==BEND:
            theta=-math.atan2(.536*d,.208*w)
            half=.296*d
            # Intersect the two centre lines, then trim each facade
            # to the matching outer or inner mitre around the corner.
            seam=-.255*w
            end=.465*w
            z=.054*d
            a=math.hypot(.188*w,.479*d)
            root=basis(seam,z,theta)
            block(0,basis((seam+end)/2,z),end-seam,half*2,n,[1])
            block(1,root.offset(-a/2,0),a,half*2,n,[3])
            extent=half*math.tan(-theta/2)
            for s,j in ((1,0),(-1,2)):
                length=end-seam+s*extent
                band(basis(end-length/2,z+s*half,j*math.pi/2),length,n,0,j)
                length=a+s*extent
                band(root.offset(-a+length/2,s*half,j*math.pi/2),length,n,1,j)
            for f,s in ((basis(seam,z),-1),(root,1)):
                f(s*extent/2,0,half/2,extent,pitch*n+base,half,SLATE)
        elif number==K15:
            block(0,basis(0,0),w*.858,d*.608,n,[0,1,2,3])
        else:
            block(0,basis(0,0),w,d,(n-1 if number==V19 else n),[0,1,2,3])

    if stage>=2:structure()
    elif number==CLINIC:
        block(0,basis(.041*w,.392*d),.988*w,.222*d,n,[0,1,3])
        block(1,basis(.054*w,-.381*d),.993*w,.232*d,n,[2,1,3])
        block(2,basis(-.205*w,.006*d),.223*w,.553*d,n,[3])
        block(3,basis(.009*w,-.003*d),.209*w,.248*d,n,[1])
    elif number==BEND:
        block(0,basis(.098*w,.054*d),.753*w,.592*d,n,[0,1,2])
        block(1,basis(-.346*w,-.134*d,-math.atan2(.536*d,.208*w)),.269*w,.591*d,n,[0,2,3])
    else:
        block(0,basis(0,0),w,d,n,[0,1,2,3])
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,PALE,"roofMesh",0,0,0,mesh])
    return rows


def closeups(number,w,d,n):
    x,z,yaw={CLINIC:(.119*w,.451*d,0),BEND:(.12*w,.35*d,0),
             K15:(-.17*w,-.304*d,180),V19:(.294*w,-.5*d,180),V1:(0,-.5*d,180)}[number]
    sign=1 if yaw==0 else -1
    h=n*(3.36 if number==CLINIC else P)
    return [[x,2.1,z+sign*(18 if number==CLINIC else 12),yaw,3,39],
            [sign*4+x*.32,h*.61,z+sign*16,yaw-13,1,39],
            [x+12,h+18,z+18,-36,-42,54],
            [-w*.31,h+14,-.5*d-12,156,-34,53]]
