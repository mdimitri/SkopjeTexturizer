"""ASNOM brick infill. Local geometry in metres around the survey centre."""
import math

STREET="ASNOM"
PLANS={26:("osm_38084127",18.74,18.83,8,217.4),
       28:("osm_38084128",19.28,20.56,8,219.65),
       44:("osm_79989357",65.07,18.16,8,37.5),
       46:("osm_79989375",63.04,25.32,5,308.26)}
VIEWS={26:[5,0,3],28:[0,1,3],44:[3,14,17],46:[1,6,0]}
BRICK="#aa6454"
P=2.9
IVORY,WHITE,STONE,IRON="#ebe7db","#f4f1e8","#b2aa9e","#4b514c"
PEACH,RED,GREEN="#db926b","#925252","#566854"


def closeups(num,w,d,n):
    x={26:0,28:0,44:w*.338,46:w*.16}[num]
    side=-1 if num==44 else 1
    yaw=180 if side<0 else 0
    dist=.51*d+13
    return [[x,1.98,side*dist,yaw,2.4,37],[x+2.7,n*P*.61,side*dist,yaw,0,42],
            [w*.35,n*P+max(14,w*.45),w*.36,-35,-50,52],[-w*.23,n*P+max(14,w*.4),-w*.45,145,-43,52]]


def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not ((14<=w<=54 if number<30 else 32<=w<=132) and 14<=d<=44 and 4<=n<=24 and 0<=changes<=4 and stage in range(6)):
        raise ValueError("outside family 27 limits")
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
        glass="#627078" if stage<5 else ("#526774","#6d7980","#72838c","#596a71")[(number+round(2*u+1.12*y))%4]
        f(u,y,t+.109,a,b,.056,glass,"pane","clear")
        if stage==5 and a>1.45:
            f(u,y+b*.718,t+.151,a,.056,.053,IVORY,"transom")
        if stage>=4:
            f(u,y-.104,t+.127,a+.18,.064,.272,IVORY,"sill")
            if a>1.16:f(u,y,t+.148,.068,b,.07,WHITE,"frame")
            code=round((u+y)*4.72)+number
            if changes and y>3 and 1.24<b<1.78:
                if code%8<changes+1:
                    drop=b*(.13+.14*((code//8)%6))
                    f(u,y+b-.03,t+.109,a+.139,.118,.24,WHITE,"roller")
                    f(u,y+b-drop,t+.211,a+.035,drop,.074,"#d1cdbe","shutter")
                if code%11<changes and a>1.16:
                    v=u+a*.25
                    f(v,y-.568,t+.16,.634,.372,.344,IVORY,"ac")
                    f(v-.1,y-.534,t+.344,.285,.285,.039,IRON,"grille")
                    for k in (-1,1):
                        f(v+k*.21,y-.62,t+.17,.061,.084,.359,STONE,"bracket")


    def quad(a,b,c,e,tint):
        for p in (a,b,c,a,c,e):mesh["xyz"].extend(p)
        mesh["colors"].extend([tint,tint])
    def fold(x,z,a,h,b,tint,rise,along_z=False,jump=0):
        # Paired sealed roof halves. A higher lip on the second half
        # forms the short vertical flashing visible over the end wall.
        trim="#ddd5c5"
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
    def lobby(f,a,landing,retail=False):
        shade="#52534e" if number in (26,44) else "#755447"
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
            f(0,2.675,.518,a*.57,.087,.174,WHITE,"light")
            f(-a*.5,1.12,.553,.156,.357,.101,IRON,"intercom")
            for j in range(3):f(-a*.5,1.18+.094*j,.617,.074,.032,.032,WHITE,"button")
            for k in (-1,1):
                f(k*(a/2+.011),.08,.973,.128,.26,1.91,STONE,"curb")
                f(k*(a/2+.011),2.22,.19,.107,.63,.397,IRON,"bracket")
            if number==46:
                f(0,0,1.92,a+.74,.083,2.05,STONE,"paving")
                for k in (-1,1):
                    f(k*(a/2+.244),.075,1.93,.222,.513,1.41,"#a78370","planter")
                    f(k*(a/2+.244),.563,1.93,.193,.195,1.39,"#657555","foliage")
    def terrace(f,u,y,a,side=False):
        reach=1.48 if number==46 else 1.08 if side else 1.23
        f(u,y,reach/2,a,.158,reach+.04,IVORY,"slab")
        pane(f,u,y+.21,a*.74,2.08)
        if stage>=4:
            # The end stack at 44 is a service bay with lightweight infill.
            # Keep the outer support line open for unenclosed units.
            level=round((y-.38)/P)
            variant=(i*17+level*5+round(u*2)+number+(3 if side else 0))
            closed=changes and (variant%13<2*changes)
            if number==44 and side and changes:
                closed=level%7 not in (4,0)
            if closed:
                f(u,y+.151,reach-.075,a,.783,.163,"#e0dbd0","guard")
                pane(f,u,y+.974,a-.164,1.744,reach-.126)
                f(u,y+2.748,reach*.5,a,.154,reach+.036,IVORY,"head")
                for q in (-1,1):
                    v=u+q*(a/2-.043)
                    f(v,y+.14,reach/2,.08,2.623,reach,IVORY,"cheek")
                return
            if stage==5 and number==46 and changes and variant%5<changes:
                for q in (-1,1):
                    f(q*a*.24+u,y+.956,reach-.019,a*.321,.198,.238,"#945d4f","planter")
                    f(q*a*.24+u,y+1.129,reach-.019,a*.315,.112,.206,"#597446","foliage")
            for q in range(max(2,round(a/.181))+1):
                v=u-a*.5+.053+(a-.106)*q/max(2,round(a/.181))
                f(v,y+.156,reach-.048,.033,.916,.037,IRON,"picket")
            f(u,y+.177,reach-.048,a,.069,.081,IRON,"rail")
        if stage<4 or number!=46:
            f(u,y+.19,reach-.07,a,.664,.146,IVORY,"guard")
        f(u,y+1.052,reach-.063,a,.06,.062,IRON,"rail")
        for k in (-1,1):
            v=u+k*(a/2-.06)
            f(v,y+.14,reach/2,.095,.722,reach,IVORY,"guard")
            f(v,y+.77,reach-.06,.045,.32,.052,IRON,"rail")

    tower=number<30
    color={26:"#a66554",28:"#a35a51",44:"#ad5f4b",46:"#ae604d"}[number]
    h=n*P+.38
    count=max(1,round(w/(19 if tower else 21)))
    span=w/count
    if stage>=2 and number==46:count=max(2,round(w/16))
    left=-w/2
    for i in range(count):
        x=(i+.5-count/2)*span
        z=0
        depth=d*(.87 if tower else .82 if number==44 else .68)
        if stage>=2:
            standalone=number==44 and count>=3
            if standalone:
                # The unroofed cross path splits the western block from
                # the longer slab inside the single outline.
                gap=min(w*.136,9.0)
                first=min(w*.212,14.4)
                span=first if i==0 else (w-first-gap)/(count-1)
                if i==1:left+=gap
            if number==46:
                end=min(w*.191,12.34)
                span=(w*.5 if count==2 else end if i in (0,count-1) else (w-end*2)/(count-2))
                z=d*(.117 if i in (0,count-1) else -.127)
                depth=d*.554
            if number==44:
                z=0 if i<count-1 else -d*.079
                depth=d*(.854 if i<count-1 else .741)
            x=left+span/2
            left+=span
            if tower:span=w/count*(.878 if count==1 else 1.)
            core=span*(.198 if number!=46 else .188)
            wing=(span-core)/2
            def mass(X,Z,A,D,H,tint):
                box(X,0,Z,A,H,D,tint)
                if stage==2:
                    box(X,H,Z,A+.11,.22,D+.55,IVORY,"roof")
                    return
                stair=X==x
                if stair:
                    roof_color="#888078" if tower else "#aa6454" if number==46 and i<count-1 else "#b1a697"
                    fold(X,Z,A,H,D+1.23,roof_color,.42,True)
                    if stage==5 and tower:
                        # Offset service lantern by its position in the
                        # altered roof rather than by a fixed world offset.
                        C=Z+(.12 if number==26 else -.209)*D
                        box(X,H,C,A*.874,.975,D*.232,IVORY,"lift")
                        fold(X,C,A+.11,H+.922,D*.26,"#82796c",.35,True)
                    if number==44:
                        # The white lift head stands above the tiled eaves.
                        box(X,H-.37,Z+front*D*.352,A,1.526,D*.337,WHITE,"lift")
                        fold(X,Z+front*D*.352,A+.49,H+1.143,D*.405,"#afa79a",.46)
                    return
                red=number==46 and i<count-1 and not (i==count-2 and X>x)
                roof_color="#a85f54" if red else "#dad1bc" if number==44 and i==count-1 else "#a39a91"
                exposed=i==0 and X<x or i==count-1 and X>x or standalone and (i==0 or i==1 and X<x)
                margin=.74 if exposed else 0
                direction=-1 if X<x else 1
                tx=X+direction*margin/2
                if tower:
                    # Follow the separate repairs on the two tower roofs.
                    cut=D*(.49 if number==28 and X<x else .26)
                    rear="#a86151" if (number==28 and X<x) or (number==26 and X>x) else roof_color
                    fold(tx,Z-(D-cut)*.5-.674,A+margin,H,cut+1.348,rear,.89,True)
                    fold(tx,Z+cut*.5+.674,A+margin,H,D-cut+1.348,"#c6bda8" if X<x else "#8d867f",.89,True)
                else:
                    fold(tx,Z,A+margin,H,D+(3.14 if number==46 else 2.71),
                         roof_color,min(D*.089,1.23),False,.32 if number==44 else .18)
                for q in (-1,1):
                    px=X+q*A*.211
                    pz=Z+q*D*.122
                    box(px,H,pz,.411,1.89,.434,"#aa9385","stack")
                    box(px,H+1.86,pz,.538,.117,.591,IRON,"cap")
            front=1 if number!=44 else -1
            mass(x,z+front*.37,core,depth+.72,h+(.89 if number==44 else .31),WHITE)
            for sign in (-1,1):
                f=face(x,z+front*.37+sign*(depth+.72)/2,0,sign)
                if stage==5:
                    for side in (-1,1):
                        f(side*(core/2-.09),0,.055,.18,h,.15,IVORY,"pier")
                    if number==44 and sign==front:
                        for p in range(3):
                            f(0,h+.785+p*.177,.0205*(depth+.72)+.084,core*.692,.104,.213,"#827761","louvre")
                for j in range(n):
                    y=.38+j*P
                    if stage>=4 and sign==front and j==0:
                        lobby(f,min(2.91,core*.852),1.85)
                    else:
                        for k in (-1,1):
                            pane(f,k*core*.23,y+.87,core*.278,1.22)
            for k in (-1,1):
                X=x+k*(core+wing)/2
                off=k*(.48 if tower else .24)
                D=depth-(.8 if k>0 and tower else 0)
                tint=color
                if stage==5 and number==46 and i==count-2:tint="#cdbdac"
                mass(X,z+off,wing,D,h,tint)
                if stage==5 and number==46 and count>=3 and (i==0 and k==1 or i==count-1 and k==-1):
                    # Only the exposed dogleg face gets a returning grid.
                    r=face(X+k*wing/2,z+off,k,0)
                    lip=min(d*.202,D*.378)
                    v=-k*(D/2-lip/2)
                    r(v,0,.027,lip,.414,.178,STONE,"base")
                    for j in range(n):
                        r(v,j*P+.38,.056,lip,.209,.154,IVORY,"beam")
                    r(-k*(D/2-.16),0,.072,.296,h,.169,IVORY,"pier")
                end=(i==0 and k==-1) or (i==count-1 and k==1) or standalone and (i==0 and k>0 or i==1 and k<0)
                if end:
                    g=face(X+k*wing/2,z+off,k,0)
                    if stage==5 and tower:
                        # Two shallow bays widen the tower's silhouette at
                        # the service stack. Only the outer ends receive them.
                        for q in (-1,1):
                            v=q*D*.319
                            projection=.44 if number==26 and q<0 else .7
                            g(v,0,projection*.5,D*.274,h-.385,projection+.01,color if q<0 else IVORY,"oriel")
                            fold(X+k*(wing*.5+projection*.52),z+off-k*v,
                                 projection+.45,h-.405,D*.291,STONE,.24)
                            for j in range(n):
                                g(v,.38+j*P,projection+.028,D*.274,.191,.11,IVORY,"beam")
                                pane(g,v,j*P+1.29,min(1.86,D*.143),1.48,projection)
                        g(D*.038,h-.08,.7,min(2.61,D*.197),.17,1.43,WHITE,"canopy")
                    if stage==5 and number==44:
                        # Cover the end stack beyond the eave and frame
                        # the narrow kitchen openings on the companion side.
                        g(D*.038,h-.175,.59,min(2.63,D*.196),.19,1.266,IVORY,"canopy")
                        g(-D*.211,0,.129,.421,h,.13,WHITE,"pier")
                        g(0,0,.035,D,.503,.133,STONE,"base")
                    for q in (-1,1):
                        g(q*D*.211,0,.043,.245,h,.139,IVORY,"pier")
                    for j in range(n):
                        y=.38+P*j
                        g(0,y,.045,D,.18,.142,IVORY,"beam")
                        if stage==5 and tower:pass
                        elif stage>=4 and tower:
                            for q in (-1,1):
                                pane(g,q*D*.319,y+.91,min(1.86,D*.143))
                        else:
                            pane(g,-D*.132,y+1.44,.78,.821)
                        if j:terrace(g,D*.038,y,min(2.42,D*.18),True)
                for sign in (-1,1):
                    f=face(X,z+off+sign*D/2,0,sign)
                    side=sign*k
                    f(-side*wing*.276,0,.04,wing*.435,h,.118,IVORY,"panel")
                    if stage==5:
                        f(0,0,.045,wing,.402,.113,STONE,"base")
                        if number!=46:f(-side*wing*.045,0,.063,.17,h,.148,IVORY,"pier")
                        if tower:
                            # Pale return beside the brick window strip.
                            f(side*wing*.383,0,.043,wing*.192,h,.108,IVORY,"panel")
                        if number==44:
                            f(side*wing*.365,0,.036,.298,h,.121,IVORY,"pier")
                    for q in (-1,1):
                        f(q*(wing/2-.104),0,.05,.208,h,.154,IVORY,"pier")
                    for j in range(n):
                        y=.38+P*j
                        f(0,y,.044,wing,.179,.159,IVORY,"beam")
                        if stage>=4 and number==46 and j:
                            pane(f,side*wing*.335,y+.858,wing*.209,1.47)
                        else:
                            pane(f,side*wing*.147,y+.858,wing*.312,1.47)
                        u=-side*wing*.272
                        if j:
                            if stage>=4 and number==46:
                                terrace(f,-side*wing*.136,y,wing*.653)
                            else:
                                terrace(f,u,y,wing*.388)
                        else:pane(f,u,y+.92,wing*.285,1.36,.1)
            continue
        box(x,0,z,span,h,depth,color)
        box(x,h,z,span,.22,depth+.34,IVORY,"roof")
        for sign in (-1,1):
            f=face(x,z+sign*depth/2,0,sign)
            for k in (-1,1):
                f(k*span*.414,0,.03,.256,h,.1,IVORY,"pier")
            for j in range(n):
                y=P*j+.38
                f(0,y,.035,span,.179,.136,IVORY,"beam")
                for q in range(5):pane(f,(q-2)*span*.176,y+.89,min(1.71,span*.133))
            if sign<0 and i==0 or sign>0 and i==count-1:
                g=face(x+sign*span/2,z,sign,0)
                for j in range(n):
                    y=P*j+.38
                    g(0,y,.035,depth,.179,.136,IVORY,"beam")
                    pane(g,0,y+.87,1.22)
    return finalize()
