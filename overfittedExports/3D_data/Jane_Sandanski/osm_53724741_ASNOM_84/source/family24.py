"""ASNOM paired wings and offset apartments. Local positive Z faces review cameras."""
import math

STREET="ASNOM"
PLANS={78:("osm_53724725",45.65,22.26,6,130.3),
       80:("osm_53724734",45.93,23.01,6,127.75),
       82:("osm_53724739",47.24,30.77,8,34.26),
       84:("osm_53724741",59.31,31.28,8,36.16)}
VIEWS={78:[2,6,1],80:[9,5,6],82:[3,7,12],84:[12,10,0]}
P=2.9
IVORY,WHITE,STONE,IRON="#ebe7db","#f4f1e8","#b2aa9e","#4b514c"
PEACH,RED,GREEN="#db926b","#925252","#566854"


def closeups(num,w,d,n):
    count=max(1,round(w/(20 if num==84 else 23)))
    i=min(1,count-1)
    x=w*((i+.5)/count-.5)
    z={78:.42,80:.42,82:.411,84:-.022}[num]*d
    return [[x,2.1,z+14,0,3,41],[x-3.1,n*P*.54,z+14,0,0,43],
            [w*.29,n*P+w*.49,w*.33,-32,-53,51],[-w*.31,n*P+w*.4,-w*.44,146,-40,48]]


def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not (32<=w<=132 and 15<=d<=44 and 4<=n<=24 and 0<=changes<=4 and stage in range(6)):
        raise ValueError("outside family 24 limits")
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
        glass="#627078" if stage<5 else ("#748589","#6b7680","#57646a","#536573")[(round((u+2*y)*3)+number)%4]
        f(u,y,t+.109,a,b,.056,glass,"pane","clear")
        if stage>=4:
            f(u,y-.116,t+.098,a+.16,.078,.243,WHITE,"sill")
            if a>1.17:f(u,y,t+.141,.05,b,.067,WHITE,"frame")
            code=round(y*1.72+u*5)+number
            if stage==5 and a>1.3 and b>1.94:
                f(u,y+1.776,t+.14,a,.051,.056,WHITE,"transom")
            if changes and b<1.78 and y>2.9:
                if code%8<changes+1 or (stage==5 and number==78 and a>1.6 and code%4):
                    drop=b*(.13+.14*((code//8)%6))
                    if stage==5 and number==78:drop=min(.95*b,drop+.33*b)
                    if stage==5:
                        f(u,y+b-.03,t+.109,a+.139,.118,.24,WHITE,"roller")
                    f(u,y+b-drop,t+.211,a+.035,drop,.074,"#d1cdbe","shutter")
                if code%10<changes*2 and a>1.16:
                    v=u+a*.25
                    f(v,y-.568,t+.16,.634,.372,.344,IVORY,"ac")
                    f(v-.1,y-.534,t+.344,.285,.285,.039,IRON,"grille")
                    for k in (-1,1):
                        f(v+k*.21,y-.62,t+.17,.061,.084,.359,STONE,"bracket")



    def quad(a,b,c,e,tint):
        for p in (a,b,c,a,c,e):mesh["xyz"].extend(p)
        mesh["colors"].extend([tint,tint])
    def roof(x,z,a,h,b,tint,rise,eave=.36):
        trim="#8a5d50" if tint=="#ab6857" else "#8c8881"
        lo=x-a/2
        hi=x+a/2
        mid=h+rise+.12
        for sign in (-1,1):
            outer=z+sign*(b/2+eave)
            if sign>0:left,right=lo,hi
            else:left,right=hi,lo
            for side in (left,right):
                base=(side,h,z)
                top=(side,mid,z)
                edge=(side,h+.12,outer)
                foot=(side,h,outer)
                if side==right:quad(base,top,edge,foot,IVORY)
                else:quad(foot,edge,top,base,IVORY)
            quad((left,mid,z),(left,h+.12,outer),(right,h+.12,outer),(right,mid,z),tint)
            box(x,h-.13,outer,a,.27,.11,trim,"fascia")
        box(x,h-.09,z,a,.095,b+2*eave,trim,"soffit")
        box(x,mid-.073,z,a,.14,.15,trim,"ridge")
    def finalize():
        if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
        return rows
    def lobby(f,a,landing,retail=False):
        shade="#52534e" if number in (78,82) else "#755447"
        for j in range(3):
            run=landing-j*.33
            f(0,j*.12,run*.5-.028,a+.18,.122,run+.055,"#9d9688","step")
        f(0,.35,.08,a,2.4,.2,shade,"portal")
        for k in (-1,1):
            v=k*.215*a
            f(v,.43,.207,.396*a,1.98,.081,"#35474b","pane","clear")
            f(k*.062*a,1.09,.255,.049,.52,.082,STONE,"handle")
            f(k*(a/2-.053),.35,.265,.14,2.34,.53,PEACH if retail else IVORY,"reveal")
        f(0,2.53,.21,a-.28,.16,.045,"#708181","pane","clear")
        f(0,2.77,(landing-.11)*.5,a+.29,.115,landing+.08,shade,"canopy")
        f(0,2.86,.13,a+.28,.08,.32,STONE,"flashing")
        f(0,2.72,landing-.047,a+.32,.114,.104,IRON,"canopy lip")
        if stage==5:
            f(0,2.665,.662,a*.68,.122,.153,WHITE,"light")
            for k in (-1,1):
                f(k*(a/2+.033),.34,.436,.116,2.441,.883,IVORY,"reveal")
                f(k*(a/2+.033),.27,.93,.144,.21,1.14,STONE,"curb")
            f(-a*.5,1.24,.906,.153,.332,.092,IRON,"intercom")
            for j in range(3):
                f(-a*.5,1.27+.11*j,.96,.073,.043,.039,WHITE,"button")
            if number==84:
                f(0,0,2.037,a+.64,.092,2.093,STONE,"paving")
                for k in (-1,1):
                    f(k*(a/2+.16),.08,1.897,.159,.64,1.23,"#a08567","planter")
                    f(k*(a/2+.16),.694,1.897,.122,.19,1.19,"#617454","foliage")
    def gallery(f,u,y,a,seed):
        reach=1.36 if number==82 else 1.15
        f(u,y,reach/2,a,.165,reach+.04,IVORY,"slab")
        pane(f,u,y+.204,a*.734,2.14)
        tint={78:"#bb8d7f",80:"#baa6a1",82:"#b2a898",84:"#c08d76"}[number]
        if stage>=4:
            closed=changes and (seed+round(y*3))%9<changes
            if stage==5:
                closed=changes and ((seed*5+round(y*1.72))%13 < changes*(2 if number==80 else 1))
                if number==84 and seed%3==0:tint="#a99479"
                if number==78:
                    f(u,y+.17,reach-.025,a,.064,.11,"#875a50","apron lip")
                if not closed and changes and seed%6<changes:
                    v=u+a*.168
                    f(v,y+.837,reach+.053,a*.38,.189,.191,"#98725c","planter")
                    f(v,y+1.019,reach+.053,a*.34,.13,.162,"#657550","foliage")
            if closed:
                f(u,y+.162,reach-.075,a,.764,.155,tint,"guard")
                pane(f,u,y+.97,a-.17,1.73,reach-.132)
                f(u,y+2.737,reach/2,a,.17,reach+.04,IVORY,"head")
                for k in (-1,1):
                    f(u+k*(a/2-.052),y+.16,reach/2,.095,2.589,reach,IVORY,"cheek")
                return
            f(u,y+.807,reach-.07,a,.083,.176,WHITE,"return rail")
            for v in (-.26,0,.26):
                f(u+v*a,y+.84,reach-.075,.037,.24,.048,IRON,"picket")
        f(u,y+.175,reach-.075,a,.705,.155,tint,"guard")
        f(u,y+1.062,reach-.075,a,.06,.073,IRON,"rail")
        for k in (-1,1):
            v=u+k*(a/2-.048)
            f(v,y+.161,reach/2,.095,.743,reach,IVORY,"guard")
            f(v,y+.864,reach-.073,.047,.21,.045,IRON,"rail")

    stepped=number in (82,84)
    count=max(1,round(w/(20 if number==84 else 23)))
    span=w/count
    h=n*P+.3
    for i in range(count):
        x=(i+.5-count/2)*span
        z=0.0
        thick=d*.84
        if number==82:
            z=d*(.097 if i%2 else -.171)
            thick=d*.60
        if number==84:
            z=d*(-.186 if i%2 else -.039)
            thick=d*.478
        if stage>=2:
            # One stack is two banks of rooms. Shorter side bays stop
            # before the opposite bank, leaving an air shaft at the join.
            if number==84:
                z=d*(-.207 if i%2 else -.039)
                thick=d*(.37 if i%2 else .476)
                if i==count-1 and i%2==0:
                    thick=d*.576
                    z=-d*.087
            if number==82:
                z=d*(.137 if i%2 else -.172)
                thick=d*.548
            if stage==5 and number==84:
                if i%2:
                    z,thick=-d*.237,d*.331
                elif i==0:
                    z,thick=-d*.012,d*.42
            split=span*(.243 if not stepped else .211)
            if stage==5 and number==82:split=span*.249
            main=span-2*split
            gap=min(1.37,d*.085)
            def mass(X,Z,A,D,H,tint=IVORY):
                box(X,0,Z,A,H,D,tint)
                if stage<3:
                    box(X,H,Z,A+.024,.183,D+.15,STONE,"roof")
                    return
                red=number==78 and i==0 or number in (82,84) and i==count-1
                tint="#ab6857" if red else "#807e80" if (number==80 and i==0 or number==82) else "#dad2bd"
                if X==x:
                    if stage==5 and number==84 and i%2:
                        # Rear roof head, independent of the two lower cheeks.
                        box(X,H-.08,Z-D*.21,A*.382,1.573,D*.471,IVORY,"roof head")
                        roof(X,Z-D*.21,A*.395,H+1.48,D*.493,tint,.48,.204)
                    # Main gable and an eave beyond the top balcony slab.
                    rise=min(D*.094,1.34)
                    roof(X,Z,A,H,D,tint,rise,1.53 if number==82 else 1.31)
                    for q in (-1,1):
                        tx=X+q*A*.223
                        tz=Z+D*(.139 if number in (78,80) else -.101)
                        box(tx,H,tz,.44,rise+.81,.52,STONE,"flue")
                        box(tx,H+rise+.76,tz,.56,.14,.67,IRON,"cap")
                    for k1 in (-1,1):
                        X1=X+k1*(A/2-.078)
                        box(X1,H,Z,.157,rise+.31,D+.71,IVORY,"parapet")
                        box(X1,H+rise+.29,Z,.182,.056,D+.78,STONE,"coping")
                else:
                    # Distinct lower shoulder roofs on either side of the void.
                    rise=min(D*.102,.96)
                    roof(X,Z,A,H,D,tint,rise,.34)
                    if number==82 and i%2==1 and k==-1 and sign==1:
                        box(X-A*.5+.089,H,Z,.18,rise+1.23,D+.38,IVORY,"parapet")
                        box(X-A*.5+.089,H+rise+1.2,Z,.204,.077,D+.43,IRON,"coping")
            mass(x,z,main,thick,h)
            if stage==5 and number==82:
                # The upper concrete shield steps twice over the raised end.
                sx=x-main/2
                for j in range(2):
                    box(sx,h+min(thick*.094,1.34)+.18,z+thick*(.05+j*.195),.184,.312+.38*j,thick*.203,IVORY,"screen wall")
                    box(sx,h+min(thick*.094,1.34)+.478+.38*j,z+thick*(.05+j*.195),.22,.079,thick*.205,STONE,"coping")

            for k in (-1,1):
                X=x+k*(span-split)*.5
                outer=k<0 and i==0 or k>0 and i==count-1
                for sign in (-1,1):
                    reach=(.86 if sign*k==1 else .35) if not stepped else (.91 if sign*k==1 else -.71)
                    if number==84 and i%2:reach=-.28
                    if stage==5 and number==84 and i%2:
                        if k<0 and sign>0:reach=min(4.32,d*.158)
                        elif k>0 and sign<0:reach=.71
                    if stage==5 and number==82 and i%2 and k==-1 and sign==1:reach=1.48
                    A=thick*.5+reach-gap
                    Z=z+sign*(gap+A*.5)
                    H=h+(.37 if sign*k==1 else -.25)
                    mass(X,Z,split,A,H)
                    if stage==5 and outer:
                        # Mostly blind end walls in 80/09 and 82/03, kept
                        # unpunctured except for the deep stair opening.
                        side=face(X+k*split/2,Z,k,0)
                        side(0,0,.052,A,.5,.136,STONE,"base")
                        side(0,H-.34,.041,A,.157,.102,WHITE,"band")
                        for j in range(2,n,3):
                            side(0,P*j+.19,.027,A,.08,.08,"#d1cbc1","joint")
                    f=face(X,z+sign*(thick*.5+reach),0,sign)
                    u=k*sign*split*.19
                    f(u,.2,.04,split*.4,H-.22,.13,"#b8b9b6","panel")
                    for j in range(n):
                        pane(f,u,j*P+1.11,min(split*.275,1.52),1.4,.11)
                if stage>=3 and not outer and not stepped:
                    box(X,0,z,split,.128,gap*2,"#494a47","paving")
                    box(X,h-.3,z-gap,split,.35,.135,STONE,"coping")
                    box(X,h-.3,z+gap,split,.35,.135,STONE,"coping")
                if outer:
                    g=face(x+k*main*.5,z,k,0)
                    if stage==5 and number==80:
                        # Bring the red recess toward the visible end so
                        # there is a shallow return rather than a deep slot.
                        box(x+k*(main/2+split*.31),0,z,split*.62,h,gap*2,"#ac624d","stair")
                        box(x+k*(main/2+split*.31),h,z,split*.62,.18,gap*2,STONE,"roof")
                        g=face(x+k*(main/2+split*.62),z,k,0)
                    g(0,0,.068,gap*2,h-.045,.16,"#ad634e" if number==80 else STONE,"stair")
                    for j in range(n):pane(g,0,.98+j*P,.89,1.37,.14)
            for sign in (-1,1):
                f=face(x,z+sign*thick/2,0,sign)
                if stage>=4:
                    if sign==1:lobby(f,min(main*.354,3.01),2.13)
                    f(0,3.09 if sign==1 else 0,.22,.21,h-(3.09 if sign==1 else 0),.48,WHITE,"blade")
                    for q in (-1,1):
                        f(q*main*.23,0,.161,.151,h,.34,WHITE,"pier")
                for k in (-1,1):
                    f(k*main*.114,.18,.045,main*.202,h-.2,.125,"#abb2b2","panel")
                    for j in range(n):
                        y=.3+P*j
                        if stage<4 or j or sign==-1:
                            pane(f,k*main*.114,y+.72,main*.158,1.58,.11)
                        u=k*main*.359
                        if j:
                            a=main*.22
                            if stage==5 and number==82:
                                a=main*.254
                                f(u+k*a*.474,y,.34,.11,P,.706,IVORY,"cheek")
                            gallery(f,u,y,a,i+3*j+k+number+sign)
                        else:
                            pane(f,u,y+.81,main*.142)
            continue
        box(x,0,z,span,h,thick,IVORY)
        box(x,h,z,span,.22,thick+.15,STONE,"roof")
        for sign in (-1,1):
            f=face(x,z+sign*thick/2,0,sign)
            for k in (-1,1):
                f(k*span*.102,.2,.04,span*.182,h-.22,.13,"#a4a8aa","panel")
            for j in range(n):
                y=P*j+.3
                for k in (-1,1):
                    pane(f,k*span*.102,y+.78,span*.107,1.52,.11)
                    pane(f,k*span*.321,y+.78,1.34)
            if (sign==-1 and i==0) or (sign==1 and i==count-1):
                g=face(x+sign*span/2,z,sign,0)
                for j in range(n):
                    pane(g,0,j*P+.95,1.07)
    return finalize()
