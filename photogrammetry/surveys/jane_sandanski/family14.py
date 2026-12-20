"""Jane Sandanski 113A and its western neighbours. Metres, +Z boulevard."""
import math

EAST,FRONT,REAR,WEST=113,763789586,763789585,763789584
PLANS={EAST:("osm_38004669",25.36,26.44,6,36.3),
       FRONT:("osm_763789586",23.012,12.952,5,36.3),
       REAR:("osm_763789585",23.012,13.416,6,36.3),
       WEST:("osm_763789584",16.738,26.32,6,36.3)}
VIEWS={EAST:[3,7,0],FRONT:[1,0,2],REAR:[3,4,6],WEST:[3,1,10]}
STONE="#d2cfc0"
CREAM="#eeeadd"
PEACH="#d7bb9c"
TRIM="#474944"
BLUE="#354454"
COPPER="#9a6448"
PANE="#657680"


def build(number,width=None,depth=None,levels=None,changes=2,stage=4):
    _,W,D,N,_=PLANS[number]
    w=W if width is None else width
    d=D if depth is None else depth
    n=N if levels is None else levels
    if not (14<=w<=54 and 10<=d<=38 and int(n)==n and 3<=n<=20 and 0<=changes<=4 and stage in (1,2,3,4,5)):
        raise ValueError("outside family 14 recipe limits")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    g,p=3.96,2.95
    h=g+(n-1)*p
    a,b=w/2,d/2

    def box(x,y,z,l,H,t,col=STONE,tag="wall",finish=None):
        assert min(l,H,t)>0,(l,H,t,tag)
        row=[round(q,5) for q in (x,y+H/2,z,l,H,t)]+[col,tag,0,0,0]
        if finish:row.append({"finish":finish})
        rows.append(row)

    def quad(A,B,C,D,color):
        for v in (A,B,C,A,C,D):mesh["xyz"].extend(v)
        mesh["colors"].extend([color,color])

    def pitch(x0,x1,z0,z1,Y,H0,H1,col):
        A,B,C,D=(x0,Y,z0),(x1,Y,z0),(x1,Y,z1),(x0,Y,z1)
        E,F,G,J=(x0,H0,z0),(x1,H0,z0),(x1,H1,z1),(x0,H1,z1)
        quad(E,J,G,F,col)
        quad(A,B,C,D,STONE)
        for pts in ((A,E,F,B),(D,C,G,J),(A,D,J,E),(B,F,G,C)):quad(*pts,CREAM)

    def west_hip(center,span):
        # Four sloped faces and a north/south ridge under the service room.
        radius=span*.5
        end=b+.26
        ridge=end-min(radius,end*.57)
        eave=h+.19
        top=eave+1.23
        x0,x1=center-radius,center+radius
        A,B,C,D=(x0,eave,-end),(x1,eave,-end),(x1,eave,end),(x0,eave,end)
        E,F=(center,top,-ridge),(center,top,ridge)
        quad(A,D,F,E,"#9f9b92")
        quad(B,E,F,C,"#8c8984")
        for tri,col in (((A,E,B),"#8c877f"),((D,C,F),"#a19c90")):
            for v in tri:mesh["xyz"].extend(v)
            mesh["colors"].append(col)
        box(center,h,0,span,.19,end*2,"#69655f","fascia")
        # Fold narrow raised caps across the four hips and the ridge.
        for start,endpt in ((A,E),(B,E),(C,F),(D,F),(E,F)):
            sx,sy,sz=start
            ex,ey,ez=endpt
            dx,dz=ex-sx,ez-sz
            scale=.094/math.hypot(dx,dz)
            def offset(pt,k):
                x,y,z=pt
                return (x+dz*k*scale,y+(.095 if k==0 else -.022),z-dx*k*scale)
            for k in (-1,0):
                quad(offset(start,k),offset(endpt,k),offset(endpt,k+1),offset(start,k+1),"#797873")
        for sign in (-1,1):
            box(center,h-.09,sign*(b+.18),span,.14,.19,TRIM,"gutter")
            box(center+sign*(radius-.07),h+.12,0,.142,.14,b*2,TRIM,"verge")

    def hip_link(join,split,front,back):
        # Seat flat returns between the taller hip and two different height sheds.
        for lo,hi,Y,u,v in ((back-1.85,split,h,.15,.92),(split,front+1.85,h-p,.92,.15)):
            if hi<=lo:continue
            def line(k,x,off):
                return x,Y+u+(v-u)*k+off,lo+k*(hi-lo)
            # Turn down the apron in the exposed joint and up on the wall.
            for x0,x1 in ((join,join+.18),(a-.16,a)):
                quad(line(0,x0,.036),line(1,x0,.036),line(1,x1,.036),line(0,x1,.036),"#6b6964")
            quad(line(0,join,.04),line(0,join,.22),line(1,join,.22),line(1,join,.04),"#827a70")
        box((join+a)/2,h+.85,split-.072,a-join,.16,.144,TRIM,"flashing")

    def stack(x,y,z):
        box(x,y-.24,z,.49,1.05,.47,TRIM,"flue")
        box(x,y-.19,z,.75,.32,.76,"#827b71","collar")
        box(x,y+.81,z,.68,.102,.67,"#5e5e58","cap")

    def hall_roof(s):
        # The dark points in the tile follow the party line, not the eave.
        units=max(1,round(w/7.56))
        for i in range(units):
            u=(i+.5-units/2)*w/units
            for sign in (-1,1):
                stack(u+sign*.94,h+.82,s*(-b+.9+(.8 if i%2 else 0)))
        box(0,h+.84,-s*(b-.075),w,.16,.15,TRIM,"flashing")
        if stage==5:
            for i in range(1,units*3):
                x=-a+i*w/(units*3)
                z0,z1=-s*b,edge+s*1.85
                quad((x-.024,h+.934,z0),(x-.024,h+.164,z1),
                     (x+.024,h+.164,z1),(x+.024,h+.934,z0),"#79786f")
            if s<0:
                for i in range(units):
                    x=(i+.5-units/2)*w/units
                    box(x,h-p+1.03,b+.013,.163,p-.121,.091,"#8a887f","joint")

    def vault(radius):
        # Approximate roof rib levels in the same piecewise parabolic coordinates.
        for i in range(13):
            q=i/6-1
            y=h+.19+1.36*(1-q*q)
            box(.18,y-.03,radius*q,w+.36,.066,.059,"#90615a" if q<-.15 else "#bab3a9","seam")
        for u,v in ((-.62,-.54),(-.49,-.41),(-.14,-.38),(.08,-.42),(.18,-.46),(.61,-.58),
                    (-.34,.27),(.16,.18),(.4,.36)):
            stack(a*u,h+.19+1.36*(1-v*v),v*radius)
        u=-.34*a
        L=min(6.41,w*.265)
        T=min(6.15,d*.23)
        box(u,h+1.26,-b*.1,L,1.39,T,STONE,"service room")
        box(u,h+2.65,-b*.1,L+.26,.16,T+.32,"#90897f","service cap")
        for i in range(7):
            box(u+L*(i/7-.43),h+2.8,-b*.1,.059,.067,T+.32,TRIM,"seam")
        for j in range(4):
            box(u,h+1.88+j*.148,T/2-b*.1,L*.51,.081,.185,TRIM,"louver")

    def resident(f,u,y,L,H,v,key):
        f(u,y+H+.066,v+.09,L+.186,.134,.206,CREAM,"roller")
        if changes and key%8<changes:
            drop=min(H, .29+(key%5)*.352)
            f(u,y+H+.071-drop,v+.194,L+.065,drop,.055,"#d4d3c8","blind")
            f(u,y+H+.066-drop,v+.199,L+.088,.044,.067,TRIM,"hem")
        if changes and key%11<changes and H<1.6:
            f(u,y-.62,v+.18,.78,.453,.418,CREAM,"condenser")
            if stage>=4:
                for s in (-1,1):
                    f(u+s*.29,y-.67,v+.21,.06,.085,.489,TRIM,"bracket")
                    f(u+s*.29,y-.67,v+.047,.06,.282,.112,TRIM,"bracket")
            for j in range(5):f(u,y-.55+.074*j,v+.401,.57,.031,.039,TRIM,"grille")
        if H>1.6:
            f(u,y+.54,v+.244,L+.122,.054,.084,TRIM,"rail")
            for side in (-1,1):
                f(u+side*L*.48,y+.54,v+.124,.044,.061,.266,TRIM,"bracket")

    def facing(x,z,s,end=False):
        def f(u,y,v,l,H,t,col=STONE,tag="wall",finish=None):
            if end:box(x+s*v,y,z+u,t,H,l,col,tag,finish)
            else:box(x+u,y,z+s*v,l,H,t,col,tag,finish)
        return f

    def glass(f,u,y,l,H=1.88,v=0,light=False):
        frame=CREAM if light else TRIM
        f(u,y-.062,v+.034,l+.13,H+.125,.095,frame,"frame")
        f(u,y,v+.102,l,H,.061,PANE,"pane","clear")
        f(u,y,v+.138,.062,H,.055,frame,"mullion")

    def terrace(f,y,L,T,code,old=False):
        if stage>=2:
            glass(f,-L*.214,y+.24,L*.31,2.27,light=old)
            glass(f,L*.18,y+.8,L*.39,1.71,light=old)
            for s in (-1,1):
                f(s*(L/2-.063),y+.19,T/2,.116,1.08,T,CREAM if old else BLUE,"return")
            if not old:
                side=1 if code%2==0 else -1
                if stage==5:
                    if number==REAR:side=-side
                    if number==FRONT and code%2:side=1
                u=side*L*.377
                f(u,y+.19,T-.17,L*.246,p-.19,.124,COPPER,"screen")
                for i in range(-2,3):
                    f(u+i*L*.044,y+.2,T-.094,.029,p-.22,.038,"#744c37","screen joint")
            elif code%5<changes:
                glass(f,0,y+1.02,L-.23,1.76,T-.19,True)
                for s in (-1,1):
                    f(s*(L/2-.062),y+1.04,T/2,.095,1.83,T,PANE,"pane","clear")
                    f(s*L*.23,y+1.01,T-.012,.067,1.83,.061,CREAM,"frame")
        else:
            glass(f,0,y+.22,L*.78,2.34,light=old)
        f(0,y,T/2,L,.2,T,STONE,"slab")
        f(0,y+.18,T-.065,L,.82,.127,CREAM if old else BLUE,"apron")
        for u in (-L*.46,0,L*.46):f(u,y+.99,T-.065,.043,.31,.043,TRIM,"post")
        f(0,y+1.26,T-.065,L,.064,.061,TRIM,"rail")

        if stage>=4:
            # Residents can screen a bay. Keep the exposed slab and both returns.
            level=round((y-g)/p)
            selector=(number+code*7+level*3)%17
            enclosed=old and code%5<changes
            for sign in (-1,1):
                u=sign*(L*.5-.063)
                f(u,y+1.25,T*.5,.087,.067,T,TRIM,"return rail")
                f(u,y-.04,.42,.13,.115,.85,STONE,"bracket")
            if enclosed:
                f(0,y+2.81,T-.09,L,.153,.202,CREAM,"head")
                for sign in (-1,1):
                    f(sign*(L/2-.063),y+1.02,T*.56,.076,1.81,.079,CREAM,"return mullion")
            elif changes and selector<changes*2:
                width=L*.53
                u=0 if old else -.123*L*side
                f(u,y+1.09,T+.028,width,.243,.277,"#8f5a3f","planter")
                for sign in (-1,1):
                    f(u+sign*.37*width,y+1.027,T-.056,.063,.2,.3,TRIM,"bracket")
            if not old:
                # The narrow rust panel repeats, with some neighbouring shutters closed.
                if changes and selector>=17-2*changes:
                    u=-side*L*.12
                    f(u,y+1.02,T-.203,L*.72,1.87,.072,"#535963","blind")
                    f(u,y+2.8,T-.199,L*.73,.158,.18,TRIM,"roller")
                    for sign in (-1,1):
                        f(u+sign*.354*L,y+.986,T-.18,.064,1.93,.107,TRIM,"guide")
                f(0,y+.97,T-.065,L,.076,.124,TRIM,"rail")
                if stage==5:
                    # Pale slab bands and individually framed blue-grey balcony panels.
                    f(0,y+.061,T+.011,L,.112,.076,CREAM,"slab edge")
                    for i in range(-1,2):
                        f(L*i*.318,y+.27,T+.008,L*.306,.611,.041,
                          "#465461" if number==FRONT else "#586368","panel")
                    if number==REAR:
                        for i in range(1,7):
                            f((i/7-.5)*L,y+1.031,T-.059,.026,.26,.04,TRIM,"picket")
            else:
                f(0,y+.15,T-.07,L,.084,.162,"#b79e80","trim")
                if not enclosed:
                    for j in range(1,9):
                        f((j/9-.5)*L,y+.986,T-.062,.031,.315,.041,TRIM,"picket")

    def shops(x,L,z,s):
        f=facing(x,z,s)
        count=max(1,round(L/3.3))
        size=L/count
        if stage>=3:
            # One accessible door and transom per shop, plus solid street-edge piers.
            first=0 if number==EAST else count//2
            for i in range(count):
                u=(i+.5-count/2)*size
                door=i==first or (count>=5 and i==count-2)
                if number==EAST and not door and i%3==1:
                    f(u,.12,.064,size-.21,2.95,.16,"#b5b4aa","shutter")
                    for j in range(13):
                        f(u,.25+.205*j,.147,size-.31,.031,.047,TRIM,"slat")
                else:
                    glass(f,u,.17,size-.34,2.87)
                    f(u,2.49,.161,size-.21,.099,.071,TRIM,"transom")
                if door:
                    for side in (-1,1):
                        f(u+side*.093,1.05,.21,.041,.72,.16,TRIM,"pull")
                        f(u+side*(size/2-.121),.12,.24,.14,3.12,.51,STONE,"jamb")
                    if stage<4:f(u,3.04,.74,size,.16,1.58,TRIM,"awning")
                    f(u,2.95,.71,.64,.097,.25,"#f7efca","light")
                    if stage<4:f(u,.016,.42,size,.135,.91,"#afa79b","threshold")
                if stage>=4:
                    fascia=PEACH if number==EAST else "#a5a49b"
                    f(u,3.35,1.816,size-.047,.393,.11,fascia,"panel")
                    if door:
                        # Two inset lights around a glazed vestibule and a supported outer canopy.
                        depth=2.12 if s<0 else 1.96
                        f(u,2.978,depth*.5,size,.145,depth,TRIM,"canopy")
                        f(u,2.816,depth-.08,size,.214,.16,fascia,"canopy lip")
                        for sign in (-1,1):
                            v=u+sign*size*.413
                            f(v,2.844,depth*.5,.087,.138,depth-.1,TRIM,"bracket")
                            f(u+sign*.262*size,.154,.167,.068,2.392,.083,TRIM,"sidelight")
                            f(u+sign*.315*size,2.902,depth*.696,.257,.081,.224,"#f7efca","light")
                        f(u+.5*size-.132,1.173,.507,.141,.32,.115,TRIM,"intercom")
                        f(u,.019,.813,size-.14,.13,1.64,"#b5b4ab","landing")
                        f(u,.15,1.091,size*.58,.017,.84,"#766d60","mat")
                    elif not (number==EAST and i%3==1):
                        f(u,.062,.17,size,.25,.39,TRIM,"kick plate")
                        f(u,1.067,.151,size-.195,.05,.077,TRIM,"glazing bar")
                        f(u,3.013,.44,size-.02,.13,.92,"#cac6bb","soffit")
                if i%2==0:
                    f(u-size/2+.116,0,.369,.232,3.21,.78,STONE,"pier")
            f(0,3.21,.87,L,.63,1.81,PEACH if number==EAST else "#968f83","fascia")
            f(0,3.84,.85,L,.12,1.86,TRIM,"trim")
            return
        for i in range(count):
            u=(i+.5-count/2)*size
            glass(f,u,.17,size-.34,2.87)
        f(0,3.21,.34,L,.63,.79,STONE,"fascia")

    def mass(x,L,z0,z1,roof,col):
        box(x,0,(z1+z0)/2,L,g,z1-z0,STONE)
        box(x,g,(z1+z0)/2,L,roof-g,z1-z0,col)
        if stage==1:box(x,roof,(z1+z0)/2,L,.18,z1-z0,"#958f84","roof")

    def modern(x,L,z,s,count,layout):
        # The westernmost half of the first paired bay is on the adjoining parcel.
        unit=L/count
        for i in range(count):
            mid=x+(i+.5-count/2)*unit
            hand=1 if (i+layout)%2==0 else -1
            q=unit*.425
            room=mid-hand*(unit-q)/2
            bay=mid+hand*q/2
            f=facing(room,z,s)
            f(0,g,.79,q,p*count_storeys,1.58,STONE)
            for k in range(count_storeys):
                y=g+k*p
                glass(f,0,y+.38,min(q*.59,1.55),2.06,1.58)
                if stage>=3:
                    resident(f,0,y+.38,min(q*.59,1.55),2.06,1.58,k*3+i*5+number)
                    f(0,y+.087,1.594,q,.074,.071,"#b7b3a5","belt")
                terrace(facing(bay,z,s),y,unit-q,1.58,k*3+i if stage==1 else layout+i)
        shops(x,L,z,s)

    if number in (FRONT,REAR):
        s=1 if number==FRONT else -1
        inset=min(5.5,d*.42) if s==1 else 1.48
        edge=s*(b-inset-1.58)
        mass(0,w,-b if s>0 else edge,edge if s>0 else b,h,STONE)
        count_storeys=n-1
        modern(0,w,edge,s,max(2,round(w/7.56)),1)
        if stage>=3:hall_roof(s)
        if stage>=2:
            z0,z1=(-b,edge+1.85) if s==1 else (edge-1.85,b)
            low,high=h+.15,h+.92
            pitch(-a,a,z0,z1,h,high if s>0 else low,low if s>0 else high,"#97958e")
            box(0,h,edge+s*1.77,w,.24,.21,TRIM,"fascia")
            if stage>=4:
                # Match the adjoining roof ends and flash the riser between the two heights.
                if s<0:
                    box(0,h-p+.91,b+.01,w,.257,.117,TRIM,"counterflashing")
                for side in (-1,1):
                    x=side*(a-.11)
                    wall=high if s>0 else low
                    eave=low if s>0 else high
                    quad((x-.093,wall+.02,z0),(x-.093,eave+.02,z1),
                         (x+.093,eave+.02,z1),(x+.093,wall+.02,z0),"#625f55")
                for u in (-a+.13,a-.13):
                    box(u,g,edge+s*1.632,.091,h-g,.13,TRIM,"drain")
                    box(u,g-.11,edge+s*1.621,.173,.193,.22,TRIM,"shoe")
    elif number==WEST:
        part=min(w*.41,7.16)
        if stage>=3:part=max(part,w-11.65)  # grow the loggia run, keep a compact end
        main=w-part
        left=-a+main/2
        right=a-part/2
        mass(left,main,-b if stage==1 else -b+1.65,b,h,STONE)
        front=b-min(5.5,d*.42)-1.58
        back=-b+1.48+1.58
        mass(right,part,back,front,h-p,STONE)
        split=0 if stage==1 else min(.24,front)
        box(right,h-p,(back+split)/2,part,p,split-back,STONE)
        modern_count=max(1,round(part/7.56)) if stage>=3 else 1
        count_storeys=n-2
        modern(right,part,front,1,modern_count,0)
        count_storeys=n-1
        modern(right,part,back,-1,modern_count,0)
        f=facing(left,b,1)
        f(0,g,.075,main,h-g,.16,"#534e45")
        for k in range(n-1):
            for frac in (-.175,.12,.366):
                glass(f,frac*main,g+k*p+.46,1.68 if frac<0 else 1.01,1.92,.17,frac<0)
            glass(facing(left,-b,-1),.08*main,g+k*p+.73,1.15,1.88,.01 if stage>=2 else 0)
        shops(left,main,b,1)
        if stage>=3:
            for k in range(n-1):
                y=g+k*p+.46
                for j,u in enumerate((-.175,.12,.366)):
                    resident(f,u*main,y,1.68 if u<0 else 1.01,1.92,.17,k+j*3)
            # Exposed side, quiet service windows between panel joints.
            west=facing(-a,0,-1,True)
            west(.825,g,.062,d-1.65,h-g,.13,"#b3b0a1")
            for k in range(n-1):
                y=g+k*p
                for j in range(max(1,round(d/10))):
                    stay=(d-1.65)/max(1,round(d/10))
                    u=-b+1.65+stay*(j+.5)
                    glass(west,u,y+.94,min(1.09,stay*.25),1.33,.13)
                west(.825,y,.138,d-1.65,.054,.04,TRIM,"joint")
            for z in (-.55*b,.48*b):stack(left-.27*main,h+(.72 if stage>=4 else .79),z)
            box(left,h+.87,0,main*.45,1.71,d*.235,STONE,"service room")
            box(left,h+2.58,0,main*.45+.29,.17,d*.235+.29,TRIM,"coping")
            stack(left,h+2.75,.41)
            if stage==5:
                # The dark central patch has a lighter rim toward the hip.
                for side in (-1,1):
                    box(left+side*.221*main,h+2.74,0,.138,.18,d*.235,STONE,"curb")
                    box(left,h+2.74,side*.116*d,main*.45,.17,.126,STONE,"curb")
                    for q in range(5):
                        box(left,h+1.68+.134*q,side*d*.1175,main*.32,.067,.148,TRIM,"louver")
                for k in range(n-1):
                    f(0,g+k*p+.351,.207,main,.108,.188,TRIM,"belt")
                    for u in (-.175,.12,.366):
                        f(u*main,g+k*p+1.21,.318,1.68 if u<0 else 1.01,.058,.075,CREAM,"transom")
            # Short return into the front recess.
            length=b-front-1.58
            panel=facing(-a+main,b-length/2,1,True)
            panel(0,g,.034,length,h-g,.081,"#625f55")
            for k in range(n-1):
                panel(0,g+p*k,.078,length,.057,.032,TRIM,"joint")
                glass(panel,-length*.26,g+k*p+.91,.71,1.33,.085)
        if stage==1:
            shops(left,main,-b,-1)
        else:
            shops(left,main,-b+1.65,-1)
            f=facing(left,-b+1.65,-1)
            f(-main*.185,g,.83,main*.63,h-g,1.66,STONE)
            for k in range(n-1):
                y=g+k*p
                terrace(facing(left+main*.315,-b+1.65,-1),y,main*.37,1.65,1)
                for q in range(3):
                    f(-main*.19,y+.61+q*.69,1.68,main*.62,.034,.039,"#88857d","joint")
                for q in (-.394,-.039,.241):
                    box(left+main*q,y,b+.17,.03,p,.03,TRIM,"panel joint")
                box(left,y,b+.17,main,.045,.039,TRIM,"panel joint")
            if stage>=4:
                west_hip(left,main)
                hip_link(-a+main,split,front,back)
            else:
                pitch(-a,-a+main,-b-.26,0,h,h+.15,h+1.39,"#938f87")
                pitch(-a,-a+main,0,b+.25,h,h+1.39,h+.15,"#a5a096")
            pitch(-a+main,a,back-1.85,split,h,h+.15,h+.92,"#97958e")
            if front>split or stage>=4:
                pitch(-a+main,a,split,front+1.85,h-p,h-p+.92,h-p+.15,"#97958e")
    else:
        z=b-1.86
        mass(0,w,-z,z,h-p,CREAM)
        box(0,h-p,0,w,p,2*z-.91,PEACH)
        if stage==1:
            box(0,h,0,w,.21,2*z-.68,"#9a6957","roof")
        else:
            # Segment the barrel in transverse section, matching the light and repaired halves.
            radius=b-.09
            for i in range(12):
                u=i/6-1
                v=u+1/6
                def top(q):return h+.19+1.36*(1-q*q)
                pitch(-a,a+.36,radius*u,radius*v,h,top(u),top(v),"#a05a52" if i<5 else "#e1dbcf")
            for s in (-1,1):
                box(0,h-p,z*s,w,.22,4.0,PEACH,"penthouse deck")
                box(0,h-p+.21,s*(b-.12),w,1.01,.22,PEACH,"parapet")
                box(0,h-p-.37,z*s,w,.39,3.98,"#b89873","ledge")
                box(0,h-.065,s*(b-.12),w,.16,.22,"#65463e","gutter")
            units=max(1,round(z/(5.68 if stage>=3 else 10)))
            units_end,spacing_end=units,2*z/units
            for i in range(units):
                spacing=2*z/units
                mid=(i+.5-units/2)*spacing
                f=facing(a,mid,1,True)
                for k in range(n-2):
                    y=g+k*p
                    terrace(facing(a,mid+.197*spacing,1,True),y,spacing*.52,1.45,i+k,True)
                    for q in (-.31,-.17):glass(f,q*spacing,y+.81,.88,1.44,light=True)
                f(.197*spacing,h-p,.76,spacing*.52,.16,1.65,PEACH,"deck")
                f(.197*spacing,h-p+.14,1.47,spacing*.52,1.06,.16,PEACH,"parapet")

        for s in (-1,1):
            shops(0,w,s*z,s)
            units=max(1,round(w/(22 if stage>=3 else 25)))
            size=w/units
            for i in range(units):
                left=-a+size*i
                for frac,L,loggia in ((.095,.19,True),(.30,.22,False),(.52,.22,True),(.72,.18,False),(.905,.19,False)):
                    f=facing(left+size*frac,z*s,s)
                    length=L*size
                    if not loggia:
                        f(0,g,.93,length,h-p-g,1.86,PEACH if frac>.65 else CREAM)
                    for k in range(n-2):
                        y=g+k*p
                        if loggia:
                            terrace(f,y,length,1.86,k+i,True)
                        else:
                            for q in (-1,1):glass(f,q*length*.17,y+.83,min(.94,length*.247),1.52,1.86,True)
                        if stage>=3 and not loggia:
                            for q in (-1,1):
                                resident(f,q*length*.17,y+.83,min(.94,length*.247),1.52,1.86,k+q+i+int(frac*10))
                        if stage>=3 and loggia and changes and (k==1 or k==n-3) and frac<.3:
                            f(0,y+2.15,1.75,length-.11,.63,.16,"#c49b4c" if k==1 else "#aaa7a1","shade")
                            f(0,y+2.73,1.75,length-.09,.25,.21,TRIM,"roller")
                    glass(f,0,h-p+.42,length*.71,2.03,-.455,True)
                    if stage==5:
                        if not loggia:
                            for q in (-1,1):
                                for k in range(n-2):
                                    f(q*length*.17,g+k*p+.701,1.947,min(.94,length*.247)+.197,.102,.259,CREAM,"sill")
                        if changes and loggia and frac>.3 and s>0:
                            f(0,h-p-.142,1.778,length-.12,.136,.181,CREAM,"roller")
                            f(0,h-p-.592,1.822,length-.174,.484,.086,"#949381","blind")
                        f(0,h-p+2.54,-.281,length*.81,.162,.384,"#b69875","hood")
        if stage>=3:
            vault(b-.09)
            # Windowed upper returns and side shops tucked under the first slab.
            e=facing(a,0,1,True)
            count=max(2,round(z/2.1))
            for i in range(count):
                pos=(i+.5-count/2)*(2*z-.91)/count
                glass(e,pos,h-p+.42,(2*z-.91)/count*.7,2.1,light=True)
                glass(e,pos,.32,(2*z-.91)/count*.76,2.62)
            e(0,3.22,.72,2*z,.63,1.56,PEACH,"fascia")
            for s in (-1,1):
                # Bridge guard returns at the ends. Deck stays open to the recessed glazing.
                for side in (-1,1):
                    box(side*(a-.083),h-p+.21,s*(b-1.22),.163,1.01,2.42,PEACH,"return")
                for i in range(max(1,round(w/5))):
                    u=-a+(i+.5)*w/round(w/5)
                    box(u,h-p+1.22,s*(b-.19),.061,p-1.22,.088,"#93816f","penthouse frame")
                box(0,h-p+1.22,s*(b-.14),w,.08,.23,TRIM,"coping")
            box(a*.69,h-.075,-b-.56,w*.31,.13,1.41,"#a48468","hood")
            for j in range(10):
                box(a*.69+w*.031*(j-4.5),h-.128,-b-.56,.038,.057,1.41,TRIM,"rafters")
            if stage>=4:
                # The shallow roof edge turns down over the open end terraces.
                for s in (-1,1):
                    box(0,h-.19,s*(b-.098),w,.22,.174,"#754b38","fold")
                    for sign in (-1,1):
                        x=sign*(a-.089)
                        # Return beneath the cantilever before descending to the pavement.
                        box(x,g-.16,s*(b+.038),.104,h-g+.14,.126,"#797a73","drain")
                        box(x,3.126,s*(z+.973),.104,.126,1.96,"#797a73","offset")
                        box(x,3.126,s*(b+.038),.104,g-3.18,.126,"#797a73","drain")
                        box(x,.09,s*(z+.056),.104,3.13,.126,"#797a73","drain")
                for i in range(units_end):
                    center=(i+.5-units_end/2)*spacing_end
                    for sign in (-1,1):
                        e(center+.197*spacing_end+sign*(.26*spacing_end-.063),
                          h-p+.15,.745,.126,1.02,1.49,PEACH,"parapet return")
                for k in range(n-2):
                    y=g+k*p
                    for i in range(units_end):
                        center=(i+.5-units_end/2)*spacing_end
                        if changes and (k==n-3 or k%4==1):
                            u=center+.197*spacing_end
                            e(u,y+2.42,1.49,.52*spacing_end,.397,.106,"#697b93","shade")
                            e(u,y+2.798,1.414,.52*spacing_end,.166,.237,TRIM,"roller")
                # Frame the side entrance under the return opening.
                u=-(2*z-.91)*(count%2==0)/(2*count)
                for sign in (-1,1):
                    e(u+sign*.731,.165,.109,.11,3.069,.263,TRIM,"jamb")
                    e(u+sign*.086,1.16,.192,.042,.624,.154,TRIM,"pull")
                e(u,.024,.57,1.824,.266,1.19,STONE,"threshold")
                e(u,.013,1.31,1.928,.138,.326,STONE,"step")
                e(u,2.942,.82,2.07,.288,1.82,"#786755","canopy")
                e(u,2.848,.94,.39,.11,.289,"#f7efca","light")
    if stage>=3 and w==W and d==D:
        # Projected OSM centres disagree by up to 14 mm. Snap only at native size.
        dx,dz={EAST:(0,0),WEST:(.00472,0),FRONT:(-.00297,0),REAR:(.01092,-.00005)}[number]
        for row in rows:
            row[0]=round(row[0]+dx,5)
            row[2]=round(row[2]+dz,5)
        mesh["xyz"]=[v+(dx,0,dz)[j%3] for j,v in enumerate(mesh["xyz"])]
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,STONE,"roofMesh",0,0,0,mesh])
    return rows
