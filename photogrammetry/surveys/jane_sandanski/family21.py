"""Jane Sandanski stepped housing and adjoining curved commercial frontage. Metres."""
import math

STREET="Jane Sandanski"
PLANS={83:("osm_127328386",76.95,30.,9,36.4),
       81:("osm_127328384",49.96,21.26,6,-50.3),
       79:("osm_127328378",56.24,22.72,6,-53.22),
       790:("osm_38004665",66.03,18.34,5,36.12)}
VIEWS={83:[4,11,9],81:[1,0,6],79:[2,0,11],790:[7,11,0]}
P=2.9
IVORY,WHITE,STONE,IRON="#ebe7db","#f4f1e8","#b2aa9e","#4b514c"
PEACH,RED,GREEN="#db926b","#925252","#566854"


def closeups(num,w,d,n):
    front=num==790
    x={83:w*.04,81:-w*.25,79:w*.25,790:0}[num]
    z=(d/2 if num!=83 else d*.06)+15
    return [[x,2.1,z if front else -z,0 if front else 180,3,44],
            [x-5,n*P*.63,-z,180,0,42],[w*.31,n*P+w*.61,w*.37,-32,-53,51],
            [-w*.31,n*P+w*.4,-w*.44,146,-40,48]]


def build(number,width=None,depth=None,levels=None,changes=2,stage=6):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not (32<=w<=132 and 15<=d<=44 and 4<=n<=24 and 0<=changes<=4 and (stage in range(7) or stage==7 and number in (79,81))):
        raise ValueError("outside family 21 limits")
    traced=stage==7
    if traced:stage=6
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
        glass="#627078"
        if stage>=5:
            glass=("#4f6673","#627078","#697f86","#596771")[(round(u*2)+number+round(1.43*y))%4]
            if number==790 and y<1:glass=("#394749","#415658","#463e37")[round(u*3)%3]
        f(u,y,t+.109,a,b,.056,glass,"pane","clear")
        if stage>=4 and a>1.12:
            f(u,y,t+.146,.056,b,.068,WHITE,"frame")
            f(u,y-.106,t+.126,a+.16,.065,.262,WHITE,"sill")
            if y>3 and 1<b<1.6 and changes:
                key=round(u*11+y*3+number)
                if key%6<changes:
                    drop=b*(.13+.156*(key%6))
                    f(u,y+b-drop,t+.206,a+.035,drop,.074,"#dbd6ca","shutter")
                if key%9<changes and a>1.31:
                    v=u+a*.23
                    f(v,y-.51,t+.178,.64,.376,.36,IVORY,"ac")
                    f(v-.087,y-.48,t+.37,.32,.30,.03,IRON,"grille")

    def quad(a,b,c,e,tint):
        for p in (a,b,c,a,c,e):mesh["xyz"].extend(p)
        mesh["colors"].extend([tint,tint])
    def roof(x,z,a,h,b,tint,rise,eave=.36):
        trim="#664c42" if number!=790 else "#a29e94"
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
        shade="#52534e" if retail or number==83 else "#4b5c53"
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
    def bow(x,y,z,sign,half,reach,height,depth,color,tag,finish=None,pieces=12):
        # Equal chord tapered turns. Follow a circular arc through both ends and apex.
        r=(half**2+reach**2)/(2*reach)
        angle=2*math.atan(reach/half)
        delta=2*angle/pieces
        for k in range(pieces):
            phi=(k+.5-pieces/2)*delta
            R=r*math.cos(delta*.5)
            box(x+R*math.sin(phi),y,z+sign*(reach-r+R*math.cos(phi)),
                2*r*math.sin(delta/2)+depth*math.tan(delta/2),height,depth,
                color,tag,finish,yaw=sign*phi)
    def deck(x,y,z,sign,half,reach):
        # Chord strips stop just inside the curved apron.
        r=(half**2+reach**2)/(2*reach)
        for k in range(24):
            u=(k-11.5)*half/12
            deep=reach-r+math.sqrt(max(0,r*r-u*u))
            box(x+u,y,z+sign*(deep*.5-.026),half/12,.15,deep+.08,IVORY,"slab")
    def balcony(f,u,y,a,reach,seed):
        f(u,y,reach*.5-.035,a,.155,reach+.075,WHITE,"slab")
        closed=changes and (seed*7+3)%13<2*changes
        if closed:
            f(u,y+.15,reach-.07,a,.83,.15,IVORY,"panel")
            pane(f,u,y+.98,a-.16,1.67,reach-.14)
            f(u,y+.945,reach+.01,.06,1.8,.075,WHITE,"frame")
            if stage>=5:
                f(u,y+2.67,reach-.06,a,.23,.14,IVORY,"lintel")
        else:
            if stage>=5:
                spacing=.145 if number==83 else .52
                bars=max(3,round(a/spacing))
                for i in range(1,bars):
                    f(u+a*(i/bars-.5),y+.15,reach-.05,.035,.97,.043,IRON,"picket")
                f(u,y+.18,reach-.06,a,.05,.052,IRON,"rail")
            if stage<5 or number!=83:
                f(u,y+.28,reach-.07,a,.58,.09,"#bca989" if number!=83 else "#b1b8b2","guard")
            f(u,y+1.09,reach-.065,a,.045,.055,IRON,"rail")
        for k in (-1,1):
            v=u+k*(a/2-.04)
            f(v,y+.14,reach/2,.08,2.61 if closed else .94,reach,IVORY,"guard")
            f(v,y+.14,reach-.07,.05,1.,.05,IRON,"rail")

    if number==790:
        ht=P*(n-1)+3.42
        z=d/2-1.42
        box(0,0,0,w,ht,2*z,IVORY)
        if stage>=3:
            roof(0,0,w+.11,ht,2*z,"#e1ddcc",.87,.29)
            for k in (-1,1):
                X=w*k*.22
                box(X,ht+.62,z*.24,4.36,.34,2.38,STONE,"skylight")
                for q in range(5):
                    box(X+(q-2)*.84,ht+.95,z*.24,.78,.08,2.22,"#616766","skylight","clear")
            if stage>=5:
                for k in (-1,1):
                    for j in range(3):
                        X=k*(.87+1.18*j)
                        Z=z*.43
                        box(X,ht+.35,Z,.97,.83,1.18,STONE,"duct")
                        box(X,ht+1.17,Z,.79,.055,.83,IRON,"fan")
                        for q in range(5):
                            box(X+.16*(q-2),ht+1.22,Z,.066,.044,.85,WHITE,"louvre")
                    box(0,ht+.26,z*k*.57,w*.216,.27,.25,STONE,"duct")
            cols=round(w/4.42)
            for j in range(cols):
                X=(j+.5-cols/2)*w/cols*.83
                box(X,ht+.42,-z*.24,.37,1.08,.42,STONE,"flue")
                box(X,ht+1.48,-z*.24,.48,.12,.52,WHITE,"cap")
        else:
            box(0,ht,0,w+.12,.25,2*z+.46,STONE,"roof")
        front=face(0,z,0,1)
        rear=face(0,-z,0,-1)
        rad=min(4,w*.08)
        inset=min(1.94,w*.038) if stage>=5 else .85
        L=w*.414-rad-inset+.85
        for sign in (-1,1):
            u=sign*(rad+inset+L/2)
            if stage>=5:
                # The narrow punched strips either side of the glass drum stay
                # independent of the two glazed wings.
                endw=w/2-(rad+inset+L)
                endx=sign*(w/2-endw*.5)
                for j in range(1,n):
                    y=3.42+(j-1)*P
                    pane(front,sign*(rad+inset*.55),y+.87,inset*.43,1.34)
                    if stage==6 and changes and (j+sign)%5<changes+1:
                        x=sign*(rad+inset*.61)
                        front(x,y+.21,.174,.67,.413,.363,WHITE,"ac")
                        front(x-.08,y+.24,.361,.34,.34,.04,IRON,"grille")
                        for k in (-1,1):
                            front(x+k*.235,y+.143,.17,.055,.08,.381,STONE,"bracket")
                    pane(front,endx,y+.77,min(1.81,endw*.66))
                flank=face(sign*w/2,0,sign,0)
                for j in range(n):
                    for v in (-.69,.69):
                        pane(flank,v*z,.78+j*P+(0 if not j else .52),1.23)
                front(endx,0,.135,endw,.37,.31,STONE,"plinth")
            if stage>=3:
                panels=max(6,round(L/1.49))
                # Dark casements alternate with opaque blue spandrels.
                for j in range(2*(n-2)):
                    y=3.38+j*P*.5
                    for p in range(panels):
                        v=u+(p+.5-panels/2)*L/panels
                        color=("#225979","#285b77","#2c6385")[(p+3*sign+j)%3]
                        front(v,y,.57,L/panels,P*.5,1.15,color if j%2 else "#43819b","pane" if j%2 else "panel","clear")
                        front(v-L/panels/2,y,1.16,.043,P*.5,.07,IRON,"mullion")
                    front(u,y,1.16,L,.064,.1,STONE,"frame")
                front(u,ht-2.95,.584,L+.27,.15,1.26,STONE,"cap")
                count=max(3,round(L/3.06))
                for p in range(count):
                    pane(front,u+(p+.5-count/2)*L/count,ht-2.27,min(L/count*.66,1.76))
            else:
                front(u,3.38,.565,L,ht-6.1,1.15,"#34617b","pane","clear")
                pane(front,u,ht-2.27,L*.88)
        if stage>=2:
            reach=rad*(.92 if stage>=5 else .81)
            pitch=P*.5+(.57/(2*(n-1)) if stage>=5 else 0)
            for j in range(2*(n-1)):
                y=3.36+j*pitch
                bow(0,y,z,1,rad,reach,pitch,.135,"#285477" if j%2 else "#46738a","pane","clear")
                bow(0,y,z,1,rad,reach,.067,.2,"#bebfb7","frame")
            extra=.57 if stage>=5 else 0
            bow(0,ht-.06+extra,z,1,rad,reach,1.18,.23,IVORY,"crown")
            if stage>=5:
                front(0,ht-.13,0,rad*2,1.26+extra,.19,IVORY,"crown")
            if stage>=4:
                r=(rad*rad+reach*reach)/(2*reach)
                for k in range(-6,7):
                    phi=k*math.atan(reach/rad)/3
                    if stage==6:
                        R=r+.086
                        box(R*math.sin(phi),3.36,z+reach-r+R*math.cos(phi),
                            .069,ht-3.42+extra,.132,"#263e44","mullion",yaw=phi)
                    else:
                        front(r*math.sin(phi),3.36,reach-r+r*math.cos(phi),.048,ht-3.42+extra,.09,IRON,"mullion")
            deck(0,ht+.95+extra,z,1,rad,reach)
            deck(0,3.32,z,1,rad,reach)
            if stage==6:
                bow(0,3.24,z,1,rad,reach,.18,.18,IVORY,"fascia")
                bow(0,ht+extra+1.018,z,1,rad,reach,.16,.28,STONE,"coping")
                for k in (-1,1):
                    front(k*(rad+inset*.94),0,.1,.129,ht+.35,.224,WHITE,"drainpipe")
        else:
            front(0,3.36,.98,rad*2,ht-2.6,2.02,"#295775","pane","clear")
        for f in (front,rear):
            if stage>=4:
                lobby(f,rad*.91,rad*.74,True)
                for k in (-1,1):
                    if f is front:
                        front(k*rad*.55,0,rad*.54,.47,3.37,.47,"#bf8e67","column")
                        if stage==6:
                            front(k*rad*.55,0,rad*.54,.59,.19,.59,"#815846","plinth")
                            front(k*rad*.55,2.86,rad*.54,.55,.13,.55,"#a16a49","capital")
                            v=k*(rad*.55-.49)
                            front(v,.33,rad*.348,.17,2.57,rad*.68,IVORY,"return")
                        front(k*rad*.55,2.96,rad*.54,.61,.41,.61,"#ad835d","capital")
                    bays=max(3,round((w/2-rad)/3.45))
                    span=(w/2-rad*.56)/bays
                    for j in range(bays):
                        u=k*(rad*.56+span*(j+.5))
                        if stage==6:
                            # Independent doors, stepped display plinths and
                            # transom lighting. The fascia stays unlettered.
                            is_door=(j%3==0)
                            if is_door:
                                v=u+k*span*.285
                                f(v,.069,.153,span*.392,2.13,.124,IRON,"portal")
                                f(v,.197,.238,span*.33,1.926,.088,"#39494c","pane","clear")
                                f(v-k*span*.122,.941,.301,.048,.52,.074,STONE,"handle")
                                pane(f,u-k*span*.204,.262,span*.521,1.896)
                                pane(f,u,2.316,span-.145,.315)
                            else:
                                pane(f,u,.315,span-.15,2.34)
                                f(u,.024,.134,span-.03,.255,.28,"#827b6e","plinth")
                            f(u,2.68,.37,span-.06,.063,.831,IRON,"lintel")
                            f(u,2.601,.656,span*.71,.081,.099,IVORY,"light")
                            f(u-k*(span*.5-.062),0,.178,.139,3.27,.356,WHITE,"pier")
                        else:
                            pane(f,u,.17,span-.15,2.48)
                        f(u,2.22,.144,span,.082,.08,WHITE,"transom")
                        if stage<6:f(u,.17,.148,.085,2.49,.088,WHITE,"mullion")
                        f(u,2.73,.14,span-.035,.5,.31,["#776962","#a2957a","#995e56"][(j+k)%3],"fascia")
                        f(u,3.21,.46,span,.13,.95,IVORY,"canopy")
                continue
            bays=max(8,round(w/3.3))
            for i in range(bays):
                u=(i+.5-bays/2)*w/bays
                pane(f,u,.27,w/bays-.14,2.72)
        cols=max(3,round(w/13))
        span=w/cols
        for i in range(cols):
            u=(i+.5-cols/2)*span
            for j in range(1,n):
                y=3.42+(j-1)*P
                for k in (-1,1):
                    pane(rear,u+k*span*.355,y+.84,1.58)
                pane(rear,u,y+.21,span*.34 if stage>=5 else span*.37,2.23)
                if stage>=2:
                    half=span*(.218 if abs(u)<.01 else .188)
                    reach=min(2.07,half*.74)
                    deck(-u,y,-z,-1,half,reach)
                    apron=.71 if stage>=5 else .99
                    bow(-u,y,-z,-1,half,reach,apron,.22,PEACH,"guard")
                    if stage>=5:
                        if j==n-1:
                            deck(-u,y+2.71,-z,-1,half,reach)
                            bow(-u,y+2.67,-z,-1,half,reach,.15,.18,IVORY,"canopy")
                        if changes and (j+2*i)%7<changes:
                            bow(-u,y+1.16,-z,-1,half,reach,1.57,.087,"#76888b","pane","clear")
                        rad2=(half*half+reach*reach)/(2*reach)
                        for q in range(-4,5):
                            phi=q*.5*math.atan(reach/half)
                            rear(u+rad2*math.sin(phi),y+.68,reach-rad2+rad2*math.cos(phi),.045,
                                 2.08 if changes and (j+2*i)%7<changes else .56,.061,IRON,"picket")
                    for r in range(4 if stage>=5 else 3):
                        bow(-u,y+(.775+r*.13 if stage>=5 else .99+r*.085),-z,-1,half,reach,.036,.055,IRON,"rail")
                    continue
                rear(u,y,.78,span*.47,.18,1.62,IVORY,"slab")
                rear(u,y+.18,1.51,span*.47,.92,.19,PEACH,"guard")
        return finalize()

    tall=number==83
    count=max(1,round(w/26))
    ratios=(.374,.318,.308) if tall and count==3 else (1/count,)*count
    edge=-w*.5
    for i,ratio in enumerate(ratios):
        span=w*ratio
        x=edge+span/2
        edge+=span
        z=((.235 if i%2 else -.132)*d if tall else 0)
        thick=d*(.62 if tall else .84)
        h=P*n+.34
        color="#dfd5cb" if tall else "#ede8de" if number==81 else "#e1dbd3"
        accent=("#9a5756" if tall else "#d7c3ae" if number==81 else "#80505a")
        if stage>=2:
            # One deeper shoulder either side of the recessed stair, with
            # shorter end flats. Leave the slot between the connectors open.
            core=min(3.21,span*.15)
            wing=(span-core)/2
            spine=wing*(.51 if tall else .54)
            tip=wing-spine
            link=min(2.42,tip*.52)
            gap=min(thick*.16,2.1)
            lo=h-P
            def mass(X,Z,A,H,D,C):
                box(X,0,Z,A,H,D,C)
                if stage>=3:
                    tint="#ac776b" if tall and i%2 and X>x else ("#aea194" if number==79 else "#a0998c")
                    rise=min(1.11,D*.113)
                    roof(X,Z,A,H,D,tint,rise,.36 if D>7 else .11)
                    if H==h:
                        for sign in (-1,1):
                            v=Z+sign*D*.172
                            box(X,H,v,.59,rise+.75,.6,STONE,"flue")
                            box(X,H+rise+.68,v,.74,.15,.78,IRON,"cap")
                else:
                    box(X,H,Z,A,.18,D+.15,STONE,"roof")
            mass(x,z,core,h-(.12 if stage>=3 else .62),thick-1.6,accent if tall else color)
            for s in (-1,1):
                f=face(x,z+s*(thick/2-.8),0,s)
                if stage==6 and tall:
                    # Raised reveals frame the red recessed stair. A folded
                    # head covers the top landing independently of the eaves.
                    for k in (-1,1):
                        f(k*(core/2-.087),0,.28,.183,h-.36,.61,"#975b54","pier")
                    f(0,h-.5,.44,core,.16,.96,"#98574c","lintel")
                    for q in range(3):
                        f(0,h-.52-q*.124,.17,core-.45,.079,.17,IRON,"louvre")
                for j in range(n):
                    y=.34+P*j
                    if stage>=5 and tall and j:
                        f(0,y+2.25,.148,core,.117,.34,"#7e4541","belt")
                    if stage>=4 and j==0 and s<0:
                        lobby(f,core*.83,2.45)
                    else:
                        pane(f,0,y+.34,core*.67,1.77 if tall else 2.19)
                        if stage>=4:
                            for q in (-1,1):
                                f(q*core*.12,y+.34,.15,.036,1.77 if tall else 2.19,.051,IRON,"mullion")
            for k in (-1,1):
                end=(k<0 and i==0) or (k>0 and i==count-1)
                slot=not (tall or end)
                a=x+k*(core+spine)/2
                b=x+k*(span-tip)/2
                off=0 if tall else (1 if end else -1)*(-.82 if number==79 else -.96)
                run=thick+.64
                shift=0.
                if traced:
                    # In plan, the near and far shoulders stop at different stations.
                    near,far=({81:((.01,.018),(.076,-.023),(.046,.036),(-.009,.061)),
                               79:((.025,.012),(.073,.021),(.046,-.016),(-.018,.067))}
                              [number][int(k>0)+2*int(end)])
                    shift=(near-far)*thick/2
                    run+=(near+far)*thick
                    gap=min(thick*.16,2.1)
                    link=min(2.42,tip*.52)
                mass(a,z+off+shift,spine,h,run,color)
                if stage==6 and slot:
                    # Paired half-courts meet on the party line. No cover
                    # across the opening, including in the narrow variants.
                    gap=min(.198*thick,2.52 if number==79 else 2.26)
                    link=min(tip*.61,2.83 if number==79 else 2.43)
                    if traced:
                        link=min(tip*(.63 if k>0 else .498),3.01 if number==79 else 2.83)
                        gap*=.89 if number==79 else .96
                        off+=thick*(.028 if number==79 else .037)
                base=tip-link if end or slot else tip
                mass(b-k*(tip-base)/2,z+off,base,lo,thick-.62,color)
                if end or slot:
                    for side in (-1,1):
                        l=thick/2-.31-gap
                        height=lo
                        if traced and slot:
                            height+=(.48 if k<0 else .17) if side>0 else (.21 if k<0 else .57)
                        mass(b+k*base/2,z+off+side*(l/2+gap),link,height,l,color)
                if stage==6 and slot:
                    X=b+k*base/2
                    Z=z+off
                    box(X,0,Z,link,.135,2*gap,"#54534b","paving")
                    box(X+k*(link/2-.14),.13,Z,.24,.02,2*gap-.05,"#393a37","drain")
                    sidewall=face(X-k*link/2,Z,k,0)
                    sidewall(0,.12,.021,2*gap,lo-.12,.06,"#afa89b","lining")
                    sidewall(0,lo-.055,0,2*gap+.2,.32,.16,"#807b72","coping")
                    for s in (-1,1):
                        inner=face(X,Z+s*gap,0,-s)
                        inner(0,.12,.019,link,lo-.12,.057,"#a5988b","lining")
                        inner(0,lo-.055,.015,link,.32,.16,"#807b72","coping")
                        # High-level opaque vents, no face-to-face living bays.
                        for j in range(n-1):
                            v=k*.21*link
                            inner(v,j*P+1.79,.084,.61,.52,.11,IRON,"vent")
                            for q in range(3):
                                inner(v,j*P+1.86+q*.134,.149,.64,.04,.05,STONE,"louvre")
                        sidewall(s*(gap-.25),.11,.121,.11,lo-.08,.15,IRON,"drainpipe")
                    if k>0:
                        sidewall(0,.12,.085,1.04,2.24,.12,"#555249","service door")
                if stage>=5 and tall and not end:
                    # Only the part beyond the next stair module is exposed.
                    facelet=face(b+k*tip/2,z,k,0)
                    for j in range(n-1):
                        for t in (.11,.215):
                            pane(facelet,k*d*t*(-1 if i%2 else 1),1.21+j*P,1.13)
                if stage>=3 and end:
                    box(b+k*base/2,lo-.11,z+off,link,.19,2*gap+.04,STONE,"roof")
                if end:
                    g=face(b+k*(tip/2-link),z+off,k,0)
                    if stage==6 and tall:
                        # Keep the laundry gallery visibly recessed and reveal
                        # its lower service entrance on the flank.
                        g(0,0,.052,.23,lo,.156,"#b09483","pier")
                        g(0,.06,.105,2*gap-.24,2.36,.1,"#48504f","portal")
                        for sign in (-1,1):
                            pane(g,sign*gap*.44,.39,gap*.705,1.85,.154)
                        g(0,2.55,.59,2*gap-.07,.109,1.24,"#735755","canopy")
                    if stage>=5 and number==81:
                        shed=thick*.28
                        v=-k*thick*.29
                        g(v,0,link+.92,shed,2.77,1.85,"#e3cfaf","annex")
                        g(v,2.75,link+.93,shed+.09,.15,2.09,"#8e775e","roof")
                        pane(g,v,1.19,min(shed*.57,1.82),1.11,link+1.85)
                    for j in range(n-1):
                        y=.34+j*P
                        for q in (-1,1):
                            v=q*gap/2
                            if stage<6 or not tall or j:pane(g,v,y+.19,gap*.74,2.18)
                            if j:
                                reach=link-.05
                                if stage==6 and tall:reach=min(1.51,link-.25)
                                balcony(g,v,y,gap-.04,reach,j+q+number)
                            if not(stage>=5 and number==81 and j==0 and q==-k):
                                pane(g,q*thick*.3,y+.94,.85,1.35,link)
                for s in (-1,1):
                    offset=z+off+shift+s*run/2
                    if traced and slot:offset-=thick*(.028 if number==79 else .037)
                    f=face(a,offset,0,s)
                    g=face(b,z+off+s*(thick/2-.31),0,s)
                    if stage>=4 and s<0 and not tall:
                        deep=2.24 if number==79 else 1.77
                        if traced and number==79:
                            deep=3.12 if end else 2.74
                            f(0,2.58,deep-.17,spine,.23,.22,"#436151","beam")
                            for q in (-1,1):
                                f(q*(spine*.5-.16),2.6,.5*deep,.19,.207,deep,IRON,"joist")
                        roof(a,offset-deep*.5,spine,2.78,deep,GREEN if number==79 else "#ac805d",.17,.08)
                        for q in (-1,1):
                            v=q*(spine*.5-.16)
                            f(v,0,deep-.15,.2,2.81,.21,"#dec19f","entry post")
                        f(0,0,deep/2,spine,.16,deep,"#aa977e","step")
                    if stage==6 and s<0 and number==79:
                        for q in (-1,1):
                            f(q*spine*.46,0,.072,.155,h,.164,IVORY,"pilaster")
                        if traced:
                            f(0,2.785,deep+.063,spine+.173,.19,.135,"#394a40","canopy lip")
                        else:
                            f(0,2.89,1.14,spine,.16,2.39,"#466354","canopy")
                            f(0,2.81,2.292,spine,.16,.13,"#394a40","canopy lip")
                    if stage>=4 and s<0 and number==79 and not end:
                        g(0,0,.033,(tip*.61 if stage>=5 else tip-.03),lo,.089,
                          "#8b666b" if stage>=5 else accent,"panel")
                    for j in range(n):
                        y=.34+P*j
                        pane(f,-s*k*spine*.235,y+.78,min(1.43,spine*.37))
                        u=s*k*spine*.228
                        if j and (s<0 or tall):
                            pane(f,u,y+.21,spine*.353,2.13)
                            if stage==6 and number==81 and j>1:
                                # Small bronzed apron backed by a shuttered bay
                                # in the camera 06 stack.
                                f(u,y+P-.23,.16,spine*.49,.14,.35,"#a8977f","visor")
                                if changes and j%2==0:
                                    f(u,y+1.57,.23,spine*.37,.75,.084,IVORY,"shutter")
                            if stage>=5 and j==1 and not tall and end:
                                balcony(f,0,y,spine-.08,1.57,number+k)
                            else:
                                balcony(f,u,y,spine*.507,1.22,number+i+3*k+5*j+s)
                            if stage>=3 and j==n-1:
                                f(u,h-.11,.63,spine*.52,.14,1.38,"#805947","canopy")
                        else:
                            pane(f,u,y+.79,spine*.37)
                        if j<n-1:
                            pane(g,0,y+.78,min(2.09,tip*.56),1.48,.082 if stage>=4 and s<0 and number==79 and not end else 0)
            continue
        box(x,0,z,span,h,thick,color)
        box(x,h,z,span,.22,thick+.26,STONE,"roof")
        core=min(3.21,span*.15)
        side=(span-core)/2
        for sign in (-1,1):
            f=face(x,z+sign*thick/2,0,sign)
            f(0,0,.24,core,h,.51,accent,"stair")
            for j in range(n):
                y=.34+P*j
                pane(f,0,y+.54,core*.59,1.89,.5)
                for k in (-1,1):
                    for q in range(3):
                        u=k*(core/2+(q+.5)*side/3)
                        pane(f,u,y+.76,min(1.59,side*.228))
        for sign in (-1,1):
            if (sign==-1 and i) or (sign==1 and i!=count-1):continue
            g=face(x+sign*span/2,z,sign,0)
            for j in range(n):
                y=.34+j*P
                for k in (-1,1):
                    pane(g,k*thick*.3,y+.94,.85)
    return finalize()
