"""Star Aerodrom 115. Local exterior studies in metres."""
import math

HALL,K20,K18,V11,P24,P26=39301484,35819761,35819781,35821916,647499879,647499880
PLANS={HALL:("osm_39301484",32.45,13.77,2,31.84),K20:("osm_35819761",80.82,11.17,8,31.34),
       K18:("osm_35819781",81.33,11.77,8,31.41),V11:("osm_35821916",65.43,13.4,6,-57.91),
       P24:("osm_647499879",42.61,17.22,8,-10.91),P26:("osm_647499880",42.6,17.22,9,-10.91)}
LABELS={HALL:"Two-level mixed use hall",K20:"Kosta Novakovic 20",K18:"Kosta Novakovic 18",
        V11:"Vasko Karangeleski 11",P24:"Pandil Siskov 24",P26:"Pandil Siskov 26"}
LIMITS={HALL:((21,49),(9,20),(1,4)),K20:((46,128),(10,22),(4,15)),K18:((46,128),(10,22),(4,15)),
        V11:((42,96),(11,24),(4,12)),P24:((31,68),(13,28),(4,14)),P26:((31,68),(13,28),(4,15))}
VIEWS={HALL:[9,3,0],K20:[3,5,10],K18:[5,8,10],V11:[8,3,7],P24:[0,1,3],P26:[1,0,2]}
CREAM,PALE,BLUE,DARK,GLASS="#ede9df","#d7cabb","#64818a","#434044","#64737d"
SAND,COCOA,STONE,BRICK,GOLD="#d6b89a","#745141","#ada195","#a95449","#d09634"
P=2.903

def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w=W if width is None else width
    d=D if depth is None else depth
    n=N if levels is None else levels
    if not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number]))
            and n==int(n) and changes in range(5) and stage in range(1,7)):
        raise ValueError("outside family 115 limits")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    pitch=P
    base=1.285 if number in (K18,K20) else .536
    wall={HALL:CREAM,K20:"#b26a4e",K18:"#ae6958",V11:"#ae9271",P24:"#e1ddcd",P26:CREAM}[number]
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
        f(0,y+rise-.044,0,L-2*tip+0,.118,.181,paint,"ridge")


    def entrance(f,u,span,paint):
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
        for s in (-1,1):
            f(u+s*(b/2-.097),0,.315,.161,2.794,.62,paint,"jamb")
            f(u+s*.161,.993,.377,.048,.522,.129,CREAM,"pull")

    def faces(f,L,D):
        for j,(x,z) in enumerate(((0,D/2),(L/2,0),(0,-D/2),(-L/2,0))):
            yield f.offset(x,z,j*math.pi/2),j,(D if j%2 else L)

    def condenser(f,u,y,t):
        f(u,y,t+.127,.719,.476,.281,CREAM,"ac")
        for line in range(4):
            f(u,y+.076+line*.098,t+.263,.472,.033,.049,STONE,"grille")

    def inhabit(f,u,y,t,L,key):
        if key%11<changes:
            condenser(f,u+L*.121,y+.167,t)
        if key%13<changes:
            drop=.681 if key%3 else 1.218
            f(u,y+2.331-drop,t+.171,min(1.746,L*.596),drop,.102,PALE,"blind")
        if number in (K20,K18,V11):
            f(u,y+.451,t+.047,L*.658,.269,.144,
              "#888f81" if number==K20 else STONE,"spandrel")
            f(u,y+.719,t+.122,L*.681,.081,.271,PALE,"sill")
            if number==V11:
                for s in (-1,1):
                    f(u+s*L*.399,y,t+.141,.168,pitch,.351,"#907858","rib")
                f(u,y+2.396,t+.211,L*.765,.158,.527,STONE,"hood")

    def adapt(f,u,y,size,lip,key,narrow):
        if narrow:return
        if key%12<changes or number==V11 and key%8<changes:
            f(u,y+1.106,lip-.083,size-.199,pitch-1.26,.092,GLASS,"pane","clear")
            for k in (-1,0,1):
                f(u+k*(size-.239)/3,y+1.036,lip-.032,.058,pitch-1.15,.087,CREAM,"mullion")
            f(u,y+2.356,lip-.029,size-.143,.073,.071,CREAM,"transom")
        elif key%9<changes:
            awn="#96434b" if number==P24 else STONE
            f(u,y+2.649,lip*.492,size-.144,.158,lip+.095,awn,"awning")
            f(u,y+2.433,lip-.052,size-.126,.246,.139,awn,"blind")
            if number==P24:
                for k in range(6):
                    f(u+(k-2.5)*(size-.174)/6,y+2.439,lip+.019,(size-.172)/12,.24,.016,CREAM,"stripe")
        if number==P24 and key%8<changes:
            f(u,y+.621,lip-.029,size*.662,.128,.346,COCOA,"box")
            f(u,y+.744,lip-.039,size*.625,.133,.237,"#526540","plant")
        for k in range(5):f(u+(k-2)*size*.155,y+.619,lip-.071,.036,.437,.058,PALE,"post")
        f(u,y+.912,lip-.067,size-.075,.039,.061,PALE,"rail")

    def balcony(f,u,y,size,tone,j,i,a,narrow=False):
        lip=.648 if narrow else {P24:1.074,P26:1.211,K18:1.381,K20:1.207,V11:.946}[number]
        paint=STONE if narrow else {P24:"#daae8b",P26:"#704341",K18:"#a68d85",K20:"#999989",V11:"#907e67"}[number]
        low=.125 if narrow else .823 if number==P26 else .643
        f(u,y-.163,lip*.49,size-.012,.187,lip+.103,paint,"slab")
        f(u,y,.061,size*.802,2.411,.145,DARK,"frame")
        f(u,y+.081,.155,size*.719,2.222,.116,GLASS,"pane","clear")
        f(u,y+.047,.206,.063,2.323,.071,PALE,"mullion")
        f(u,y+pitch-.161,lip*.49,size-.014,.162,lip+.105,paint,"soffit")
        f(u,y,lip-.061,size-.022,low,.117,paint,"guard")
        metal=DARK if number in (P26,V11) else CREAM
        f(u,y+1.031,lip-.069,size-.02,.081,.093,metal,"rail")
        for sign in (-1,1):
            x=u+sign*(size*.5-.068)
            f(x,y+low-.034,lip-.065,.062,1.103-low,.093,metal,"post")
            if narrow or number==V11:
                f(x,y,lip*.467,.114,pitch-.139,lip,wall if number==V11 else STONE,"reveal")
            else:
                f(x,y,lip*.481,.112,low,lip*.959,paint,"side guard")
                f(x,y+1.03,lip*.48,.086,.084,lip*.976,metal,"return rail")
        if stage>=5:adapt(f,u,y,size,lip,17*i+7*a+11*j,narrow)
        if narrow:
            for i0 in range(9):f(u+(i0-4)*size*.089,y+.092,lip-.061,.036,.968,.051,PALE,"picket")

    def street(f,j,L,a,count,bay,u):
        mid=min(a,count-1-a)
        if number==P26 and j==1:
            if a==count//2-1:
                if stage>=5:
                    for m in range(3):f(u,0,1.56+.302*m,bay+.227,.115*(3-m),.326,STONE,"step")
                    f(u,0,.779,bay+.211,.341,1.522,STONE,"landing")
                    local=f.offset(0,.146)
                    entrance(lambda x,y,*args:local(x,y+.34,*args),u,bay,DARK)
                else:entrance(f.offset(0,.146),u,bay,DARK)
            elif u<0:pane(f,u,.221,bay-.173,2.538,.163,DARK)
            return
        if j==(0 if number==P24 else 2) and (a<=1 if j==0 else a>=count-2):
            f(u,0,.139,bay-.026,2.678,.311,DARK,"garage")
            return
        if stage>=5 and number==P26 and j==2 and a<count*.275:
            pane(f,u,.257,bay*.669,2.184,.153,DARK)
            f(u,2.054,.302,bay*.682,.099,.098,DARK,"transom")
            return
        if not j%2 and mid==round(count*.299):
            entrance(f,u,bay,STONE)
            return
        if j==1 or j==2:
            f(u,0,.122,bay-.095,3.151,.259,DARK,"shop")
            pane(f,u,.163,bay-.277,2.463,.245,DARK)
            if stage>=5:
                f(u,2.042,.389,bay-.208,.084,.085,DARK,"transom")
                if number==P24 and j==1:
                    f(u,2.867,.866,bay,.159,1.779,"#58574b","awning")
            f(u,2.789,.241,bay-.081,.366,.593,STONE,"fascia")
        else:pane(f,u,1.186,bay*.573,1.281,.16 if number==P26 and u>L*.218 else 0)

    def stack(f,x,z,y,H):
        f(x,y-.07,z,.379,H+.089,.476,STONE,"vent")
        f(x,y+H,z,.467,.112,.587,PALE,"cap")
        f(x,y+H+.102,z,.326,.047,.388,DARK,"outlet")

    def hallroof(f):
        y=h+.138
        rise=min(2.162,d*.142)
        roof_field(f,w+.428,d+1.116,y,rise,"#817065",0)
        for sign in (-1,1):
            face=f.offset(sign*w/2,0,sign*math.pi/2)
            count=round(d/.243)
            for i in range(count):
                u=(i+.5-count/2)*d/count
                face(u,y-.182,.241,d/count-.014,rise*(1-2*abs(u)/(d+1.116))+.161,
                     .088,COCOA if i%3 else "#543f35","board")
            f(0,h-.097,sign*(d/2+.319),w+.403,.252,.553,"#54433d","fascia")
        stack(f,w*.278,d*.133,y,rise*.813+.352)

    def brickroof(f,cores,module):
        y=h+.139
        rise=min(1.812,d*(.093 if number==K20 else .113))
        if number==K18:
            for sign in (-1,1):
                roof_field(f.offset(sign*(w/4+.162),0),w*.5-.321,d+.636,y,rise,"#a55b51",0)
            f(0,y-.026,0,.643,.23,d,"#6b524e","joint")
        else:
            parts=((-0.5,-.35,"#8d8279"),(-.35,-.001,"#9a928b"),(-.001,.151,"#cfcbc2"),
                   (.151,.374,"#ad6156"),(.374,.5,"#9d968a"))
            for left,right,metal in parts:
                roof_field(f.offset((left+right)*w/2,0),w*(right-left),d+.695,y,rise,metal,0)
        for index in range(cores):
            u=(index+.5-cores/2)*module
            deep=number==K20 or index!=cores-2
            height=rise+(.81 if deep else .32)
            extra=(1.966 if number==K20 else 2.273) if deep else .973
            z=d*(.196 if deep else .283)+extra/2
            length=d*(.608 if deep else .434)+extra
            f(u,y-.078,z,module*.15,height+.081,length,STONE,"headhouse")
            f(u,y+height-.018,z,module*.166,.173,length+.331,PALE if number==K20 else "#b0766c","cap")
            for sign in (-1,1):
                stack(f,u+sign*module*.233,-.206*d,y,rise*.616+.511)
                x=u+sign*module*.272
                f(x,h-.194,d/2+.537,module*.161,.357,1.839,PALE,"visor")
            if number==K18 and not deep:
                f(u,y+height+.134,z,module*.089,.437,length*.533,STONE,"vent")
                f(u,y+height+.551,z,module*.106,.107,length*.595,DARK,"cap")

    def terraces(f,u,roof,lo,hi,bay,a,seam):
        # Each volume retains its own roof limits.
        mid=(lo+hi)/2
        f(u,roof+.139,mid,bay,.159,hi-lo+.057,"#a79986","deck")
        for t in (lo,hi):
            f(u,roof+.109,t,bay+.004,.436,.244,"#706251","coping")
            f(u,roof+.537,t,bay,.099,.311,STONE,"cap")
        if stage==6:
            for side in (-1,1):
                f(u+side*(bay*.5-.041),roof+.205,mid,.076,.176,hi-lo+.11,"#796955","upstand")
            for z0 in (lo,hi):
                if a%4 in (0,2):
                    f(u,roof-.128,z0,bay,.398,1.981,"#7f735c","hood")
                    f(u,roof+.26,z0,bay,.067,2.052,STONE,"coping")
            if seam:return
        if seam:
            for t,sign in ((lo,-1),(hi,1)):
                for s in (-1,1):
                    f(u+s*(bay/2-.117),base+pitch-.109,t+sign*.609,.166,roof-pitch-base+2.023,1.392,wall,"blade")
                f(u,roof+1.251,t+sign*.163,bay,.211,1.131,STONE,"cap")
        elif a%3==1:
            f(u,roof+.19,mid,bay*.787,.612,1.651,STONE,"headhouse")
            f(u,roof+.778,mid,bay*.891,.102,1.736,PALE,"cap")
        else:stack(f,u,mid,roof+.216,.646)

    def ramp(f,L):
        # Sloped canopy over the two-bay garage mouth.
        bay=L/max(4,2*round(L/5.591))
        x=(L/2-bay)*(1 if number==P26 else -1)
        half=bay+.137
        reach=4.418 if number==P26 else 5.146
        front=2.421
        for sign in (-1,1):
            u=x+sign*(half-.124)
            f(u,0,reach-.211,.138,front+.066,.139,DARK,"post")
            f(u,0,reach/2,.161,.31,reach+.069,STONE,"curb")
        f(x,front-.116,reach-.211,half*2,.141,.174,DARK,"beam")
        f(x,2.911,.114,half*2,.177,.339,DARK,"beam")
        def p(u,v):return f.point(x+u,3.073-.653*v,v*reach)
        quad(p(-half,0),p(-half,1),p(half,1),p(half,0),STONE)
        quad(p(-half,0),p(half,0),p(half,1),p(-half,1),STONE)
        if stage>=5:
            ribs=max(5,round(half/.172))
            for i in range(1,ribs):
                u=half*(2*i/ribs-1)
                def rib(t,dy):return f.point(x+u,3.073-.653*t+dy,t*reach)
                quad(rib(0,-.013),rib(1,-.013),rib(1,.057),rib(0,.057),DARK)
            f(x,2.385,reach,half*2,.104,.11,PALE,"fascia")
            for i in range(8):
                f(x,.223+i*.303,.297,2*bay-.268,.048,.077,STONE,"joint")

    def pandilroof(f):
        y=h+.139
        rise=min(d*.121,2.887)
        if number==P26:
            for sign in (-1,1):
                color="#7c7674" if sign==1 else "#b7afa2"
                roof_field(f.offset(sign*w/4,0),w/2,d+.886,y,rise,color,0)
                for end in (-1,1):
                    face=f.offset(sign*w/4,end*d/2,0 if end==1 else math.pi)
                    face(0,y-.179,.14,w*.229,.252,1.974,COCOA,"pediment")
                    if stage>=5:
                        roof_field(face.offset(0,-d*.121,math.pi/2),d*.341,w*.229,y,.957,color,0)
                    else:roof_field(face.offset(0,-d*.074),w*.231,d*.342,y,.871,COCOA,0)
                for z in (-1,1):stack(f,sign*w*.375,z*.13*d,y,rise*.783+.471)
        else:
            roof_field(f,w+.446,d+.684,y,rise,"#aca8a0",0)
            for sign in (-1,1):
                f(w*.19*sign,y,-.066*d,w*.111,rise+.445,.276*d,STONE,"headhouse")
                f(w*.19*sign,y+rise+.423,-.066*d,w*.12,.147,.289*d,PALE,"cap")
                f(w*.19*sign,y+rise+.561,-.118*d,w*.11,.066,.132*d,"#545662","panel")
                for t in (-1,1):stack(f,w*.395*sign,t*d*.072,y,rise*.957+.514)
            f(0,y,0,.235*w,rise+.222,1.249,PALE,"headhouse")
            f(0,y+rise+.203,0,.24*w,.201,1.426,STONE,"cap")
            count=max(4,round(w/6.414))
            for sign in (-1,1):
                for i in range(count):
                    x=(i+.5-count/2)*w/count
                    face=f.offset(x,sign*d/2,0 if sign==1 else math.pi)
                    local=face.offset(0,-d*.106,math.pi/2)
                    roof_field(local,.262*d,.873*w/count,y+.012,.884,PALE,0)

    def hall(f):
        H=base+pitch
        f(0,0,0,w,H,d,"#dfb54d","podium")
        if n>1:f(0,H,0,w,h-H,d,wall)
        f(0,h,0,w,.144,d,DARK,"roof")
        if stage>=4:hallroof(f)
        for face,j,L in faces(f,w,d):
            face(0,0,.039,L,1.128,.126,"#b3392c","base")
            face(0,1.261,.008,L,.161,.046,"#b3392c","belt")
            face(0,H-.166,.116,L,.168,.325,PALE,"belt")
            if stage>=5:
                for e in (-1,1):
                    face(e*(L/2-.257),.165,.119,.084,h-.165,.15,STONE,"downpipe")
                if j==3:
                    for e in (-1,1):face(.961+e*.496,0,.124,.827,.854,.164,COCOA,"hatch")
                if j==1:
                    for m in range(9):face(-.168*L, .204+m*.261,.372,L*.296,.033,.059,COCOA,"joint")
            if j==0:face(0,0,.031,L,H-.181,.164,PALE,"finish")
            if stage>=3:
                if j==2:entrance(face.offset(0,.101),L/2-2.283,3.809,DARK)
                if j==0:entrance(face.offset(0,.122),L*.218,3.029,COCOA)
                if j==1:
                    face(-.168*L,0,.182,L*.311,2.639,.377,"#862e29","loading")
                    face(-.168*L,2.601,.475,L*.355,.137,1.124,DARK,"canopy")
            count=1 if j%2 else max(3,round(L/4.64))
            for i in range(1,n):
                for a in range(count):
                    u=(a+.5-count/2)*L/count
                    if j==1:continue
                    paint="#e0cba9" if j==3 else "#edeae0"
                    face(u,H+(i-1)*pitch,.031,2.733 if j%2 else L/count-.081,pitch,.121,paint,"field")
                    if stage>=5:
                        if j==3 or (i+a)%5<changes:condenser(face,u+.766,base+i*pitch+.161,.088)
                        if j!=3:
                            for q in (-1,1):
                                face(u+.523*q,base+i*pitch+.726,.221,.069,1.386,.088,CREAM,"mullion")
                    pane(face,u,base+i*pitch+.721,1.24 if j%2 else 1.836,1.41,.089)

    def brickwall(f):
        f(0,0,0,w,base,d,"#8c8173","base")
        f(0,base,0,w,h-base,d,wall)
        f(0,h,0,w,.144,d,DARK,"roof")
        cores=max(2,round(w/20))
        module=w/cores
        if stage>=4:brickroof(f,cores,module)
        for face,j,L in faces(f,w,d):
            face(0,base-.077,.121,L,.133,.365,PALE,"belt")
            if stage>=5:
                ribs=max(5,round(L/.554))
                for k0 in range(ribs):
                    face((k0+.5-ribs/2)*L/ribs,0,.032,.046,base,.09,"#746355","joint")
            if j%2:
                for i in range(n):
                    y=base+i*pitch
                    face(0,y,.031,L,.096,.073,STONE,"belt")
                    if stage>=5:
                        for k in range(1,13):
                            face(0,y+k*pitch/13,.009,L,.021,.033,"#c58266","course")
                        if i==1 and number==K20:condenser(face,-L*.302,y+1.44,.024)
                    for u in (-.045*L,.057*L):
                        face(u,y,.105,.101*L,pitch,.228,PALE,"pier")
                        if stage>=5:
                            for e in (-1,1):
                                face(u+.432*e,y,.375,.104,pitch,.406,STONE,"fin")
                            face(u,y+2.351,.404,.946,.12,.535,PALE,"hood")
                        pane(face,u,y+.588,.656,1.633,.214)
                    if stage>=3:balcony(face,-L*.184,y,min(2.121,L*.149),wall,j,i,0,True)
                    else:pane(face,-L*.184,y+.318,L*.121,1.868)
                continue
            for index in range(cores):
                center=(index+.5-cores/2)*module
                bay=module/7
                for a in range(7):
                    u=center+(a-3)*bay
                    if a==3 and j==0:
                        t=1.966 if number==K20 else 2.273
                        if number==K18 and index==cores-2:t=.973
                        face(u,0,t/2-.022,bay,h+1.309,t+.044,STONE,"shaft")
                        face(u,0,t+.061,.689*bay,h+1.228,.161,"#b9b1a3","spine")
                        if stage>=5:
                            for sign in (-1,1):
                                face(u+sign*bay*.429,0,t+.176,.137,h+1.411,.466,PALE,"blade")
                                face(u+sign*bay*.337,3.027,t+.129,.163,h-1.826,.14,DARK,"shadow")
                        if stage>=3:entrance(face.offset(0,t+.132),u,bay,STONE)
                        continue
                    if stage>=3 and (j==0 and a in (1,5) or j==2 and a in ((1,4) if number==K20 else (2,5))):
                        for i in range(n):balcony(face,u,base+i*pitch,bay,wall,j,i,a)
                        continue
                    paint=wall if a%2==0 else "#808678" if number==K20 else "#9c9189"
                    t=.332 if a%2==0 else .139
                    face(u,base,t/2-.012,bay-.033,h-base,t+.024,paint,"field")
                    for i in range(n):
                        y=base+i*pitch
                        if stage>=5:inhabit(face,u,y,t,bay,a*13+index*17+i*7+j)
                        pane(face,u,y+.781,min(bay*.58,1.645),1.481,t)

    def v11(f):
        H=base+pitch
        f(0,0,0,w-2.85,H,.675*d,"#866f56","base")
        count=max(14,2*round(w/5.611))
        bay=w/count
        for sign in (-1,1):
            for i in range(count):
                x=(i+.5-count/2)*bay
                if stage==6 and abs(x)<.052*w:
                    if x>0:continue
                    f(x-bay*.44,0,sign*.4*d,.305,H,.365,STONE,"pier")
                else:f(x,0,sign*.40*d,.303,H,.365,STONE,"pier")
        f(0,H-.154,0,w,.179,.87*d,STONE,'slab')
        for a in range(count):
            u=(a+.5-count/2)*bay
            q=u/w
            k=min(a,count-1-a)
            levels=n-(2 if abs(q)>.336 else 1 if -.247<q<-.153 else 0)
            roof=base+levels*pitch
            seam=abs(q)<.052
            notch=.311<q<.393 or -.457<q<-.411
            lo=-d*(.133 if seam else .255 if notch else .39 if a%3==1 else .466)
            hi=d*(.271 if seam else .451 if a%3 else .369)
            f(u,H,(lo+hi)/2,bay,roof-H,hi-lo,wall)
            f(u,roof,(lo+hi)/2,bay+.006,.155,hi-lo+.094,DARK,"roof")
            if stage>=4:terraces(f,u,roof,lo,hi,bay,a,seam)
            if stage>=3 and k==0:
                sign=1 if u>0 else -1
                end=f.offset(sign*w/2,(lo+hi)/2,sign*math.pi/2)
                for i in range(1,levels):balcony(end,0,base+i*pitch,min(2.12,d*.153),wall,1,i,0,True)
                for e in (-1,1):
                    end(e*((hi-lo)/4+.611),H,.244,(hi-lo)/2-1.159,roof-H,.567,wall,"flank")
                entrance(end.offset(0,-1.425),0,3.422,STONE)
            if stage>=5:
                for sign in (-1,1):
                    side=f.offset(u,sign*.3375*d,0 if sign==1 else math.pi)
                    if seam and q>0:
                        if stage==6:
                            if a==count//2:
                                entrance(side,-sign*bay/2,1.411*bay,COCOA)
                                side(-sign*bay/2,2.822,.817,bay*1.837,.166,1.672,STONE,"visor")
                        else:entrance(side,0,bay,COCOA)
                    elif k>0 and k%3!=1 and not(stage==6 and seam):pane(side,0,1.727,bay*.557,.957,0,DARK)
                if k==0:
                    for side in (-1,1):
                        flank=end.offset(side*((hi-lo)/4+.611),.516)
                        for i in range(1,levels):
                            flank(0,base+i*pitch,.023,(hi-lo)/2-1.172,.191,.113,STONE,"belt")
                        flank(0,roof-.209,.016,(hi-lo)/2-1.116,.494,.217,"#86755e","coping")
            for sign,t in ((1,hi),(-1,lo)):
                face=f.offset(u,t,0 if sign==1 else math.pi)
                if seam and stage==6:
                    ext=d*(.196 if sign==1 else .331)
                    face(0,H,ext/2-.014,bay-.056,roof-H+1.293,ext+.039,"#685344","shaft")
                    for i in range(1,levels):
                        pane(face,0,base+i*pitch+.182,bay*.696,2.371,ext,DARK)
                        face(0,base+i*pitch+.087,ext+.312,bay-.04,.101,.647,STONE,"landing")
                    for edge in (-1,1):
                        face(edge*(bay*.5-.099),H-.16,ext*.5+.317,.182,roof-H+2.993,ext+.963,wall,"blade")
                    face(0,roof+1.185,ext/2,bay,.166,ext+.171,"#706251","cap")
                    for edge in (-1,1):
                        face(edge*bay*.39,roof+1.311,.092,.171,.29,ext*.462,STONE,"trim")
                elif seam:
                    face(0,0,.273,bay-.061,roof+1.285,.591,"#746355","shaft")
                    for i in range(1,levels):
                        pane(face,0,base+i*pitch+.189,bay*.696,2.369,.565,DARK)
                else:
                    for i in range(1,levels):
                        if stage>=3 and (k==0 or k%4==2):balcony(face,0,base+i*pitch,bay,wall,0 if sign==1 else 2,i,a)
                        else:
                            pane(face,0,base+i*pitch+.721,bay*.581,1.552)
                            if stage>=5:inhabit(face,0,base+i*pitch,0,bay,a*31+i*7+sign)

    def pandil(f):
        H=base+pitch
        bright="#ae4345"
        f(0,0,0,w,H,d,"#706562" if number==P24 else "#b1a69a","base")
        f(0,H,0,w,h-H,d,wall)
        f(0,h,0,w,.146,d,DARK,"roof")
        for face,j,L in faces(f,w,d):
            end=j%2
            if stage>=4:
                if j==0:pandilroof(f)
                if j==(0 if number==P24 else 2):ramp(face,L)
            count=max(4,2*round(L/5.591))
            bay=L/count
            for a in range(count):
                u=(a+.5-count/2)*bay
                k=min(a,count-a-1)
                c=abs(u/bay)
                if number==P26:
                    red=(end and u>0 or not end and k==0)
                    paint=bright if red else CREAM
                    if j==1 or j==2 and a<count*.275 or j==0 and a>=count*.725:
                        face(u,0,.07,bay,H,.157,"#bb2c33","podium")
                    if not end and a==count//2:face(0,H,.468,.249,h-H,.972,bright,"fin")
                    t=.623 if k%4 else .246
                else:
                    t=.312 if k%4 else .109
                    paint=wall if k%5 else "#c0bbae"
                if stage>=3:
                    street(face,j,L,a,count,bay,u)
                    if number==P24:active=(not end and k%5 in (1,4) or end and (c<1 or a==0))
                    else:active=(not end and (k%5 in (0,3) or c<1) or end and a in (0,count//2-1))
                    if stage>=4 and number==P26 and not end:active=(k==0 or k%6==3 or c<1)
                    if stage>=5 and number==P26:
                        if not end:
                            for i in range(1,n):
                                if (i==1 and k<=2 or k==1 and i%3==1) and not active and not(stage==6 and k==1):
                                    face(u,base+i*pitch-.114,t+.043,bay,.854,.123,"#71423a","apron")
                        if active and not end and k==0:
                            face(u,H,.029,bay,h-H,.084,bright,"backing")
                    if stage==6 and number==P26:
                        if j==1 and a==count//2-1:
                            for i in range(1,n):
                                extra=L*.368 if i==1 else L*.189 if i%3==1 else 0
                                if extra:
                                    face(extra/2,base+i*pitch-.15,.599,extra,.166,1.332,"#694441","slab")
                                    face(extra/2,base+i*pitch,1.159,extra,.822,.111,"#694441","guard")
                                    face(extra-.064,base+i*pitch,.591,.128,.825,1.17,"#694441","return")
                        if not end and k==1:
                            for i in range(1,n):
                                if i==1 or i%3==1:
                                    face(u,base+i*pitch-.15,.581,bay,.19,1.247,"#694441","slab")
                                    face(u,base+i*pitch,1.159,bay,.821,.112,"#694441","guard")
                        if not end and c<1 and a==count//2:
                            face(0,H,.692,.181,h-H,1.397,bright,"fin")
                            for i in range(1,n):
                                if i%5<changes:
                                    for e in (-1,1):condenser(face,e*.471,base+i*pitch+.183,1.198)
                    if active:
                        for i in range(1,n):balcony(face,u,base+i*pitch,bay,paint,j,i,a)
                        continue
                face(u,H,t/2-.023,bay-.031,h-H,t+.046,paint,"field")
                for i in range(1 if stage>=3 else 0,n):
                    if stage>=5:inhabit(face,u,base+i*pitch,t,bay,17*a+13*j+7*i)
                    pane(face,u,base+i*pitch+.834,bay*(.423 if k%3==1 else .591),1.5,t if i else .157 if number==P26 and (j==1 or j==2 and a<count*.275 or j==0 and a>=count*.725) else 0)

    f=basis(0,0)
    if stage>=2:
        if number==HALL:hall(f)
        elif number in (K18,K20):brickwall(f)
        elif number==V11:v11(f)
        else:pandil(f)
    else:
        f(0,0,0,w,h,d,wall)
        f(0,h,0,w,.156,d,DARK,"roof")
        for j in range(4):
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
    x,sign={HALL:(-.38*w,-1),K20:(-.135*w,1),K18:(.135*w,1),
            V11:(0,-1),P24:(-.313*w,1),P26:(-.316*w,-1)}[number]
    h=n*P
    yaw=0 if sign==1 else 180
    z=sign*d/2
    return [[x,2.185,z+sign*13,yaw,2.8,38],
            [-x+sign*4,h*.542,-z-sign*14,(180-yaw)+15,1,39],
            [w*.19,h+16,d*.5+16,-26,-38,57],
            [-w*.32,h+13,-d*.5-13,151,-33,58]]
