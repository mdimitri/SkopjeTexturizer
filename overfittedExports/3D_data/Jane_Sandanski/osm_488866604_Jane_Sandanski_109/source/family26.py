"""Jane Sandanski 69, 95, 105 and 109. Positive Z faces the review street."""
import math

STREET="Jane Sandanski"
PLANS={69:("osm_79989347",20.45,22.0,7,-53.5),
       95:("osm_127328369",22.94,19.21,9,36.38),
       105:("osm_127328377",51.81,20.91,8,-53.27),
       109:("osm_488866604",118.14,18.78,10,36.81)}
VIEWS={69:[1,0,9],95:[1,6,3],105:[4,8,2],109:[15,10,2]}
WHITE="#e9e9df"
MINT="#b1c2a8"
CREAM="#dfdfd1"
STONE="#a9a9a0"
PINE="#647268"
DARK="#4b514a"
GLASS="#637781"


def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w=W if width is None else width
    d=D if depth is None else depth
    n=N if levels is None else levels
    if not (14<=w<=144 and 14<=d<=36 and 4<=n<=20 and int(n)==n and 0<=changes<=4 and stage in (1,2,3,4,5)):
        raise ValueError("outside family 26 bounds")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    p=2.86
    h=p*n+.48

    def box(x,y,z,L,H,T,col=WHITE,tag="wall",finish=None):
        assert min(L,H,T)>0,(L,H,T,tag)
        row=[round(q,5) for q in (x,y+H/2,z,L,H,T)]+[col,tag,0,0,0]
        if finish:row.append({"finish":finish})
        rows.append(row)

    def facing(x,z,s,end=False):
        def f(u,y,v,L,H,T,col=WHITE,tag="wall",finish=None):
            if end:box(x+s*v,y,z+u,T,H,L,col,tag,finish)
            else:box(x+u,y,z+s*v,L,H,T,col,tag,finish)
        return f

    def pane(f,u,y,L,H=1.48,v=0):
        f(u,y-.065,v+.052,L+.12,H+.126,.117,WHITE,"frame")
        f(u,y,v+.136,L,H,.063,GLASS,"pane","clear")
        f(u,y,v+.18,.052,H,.057,WHITE,"mullion")

    def block(x,z,L,T,j,total):
        box(x,0,z,L,h,T,("#aa624e" if number==69 else "#c3ae99" if number==109 else CREAM))
        box(x,h,z,L,.22,T,STONE,"cap")
        for t in (-1,1):
            f=facing(x,z+t*T/2,t)
            bays=max(2,round(L/3.2))
            for i in range(bays):
                u=(i+.5-bays/2)*L/bays
                for k in range(n):pane(f,u,1.31+k*p,1.62)
            if j==(0 if t<0 else total-1):
                e=facing(x+t*L/2,z,t,True)
                for k in range(n):pane(e,0,1.4+k*p,.94)
    brick="#b36b56"
    sand="#c2a88f"
    green="#8f9d8e"
    slate="#605953"
    # Width shares, wall setbacks, treatment. The outer wall is at setback zero.
    def profiles():
        if number==69:
            return [(22,.69,"edge",brick),(14,0,"room",brick),(13,1.34,"deck",brick),
                    (15,.33,"room",brick),(13,.18,"room",brick),(13,1.31,"deck",brick),(10,.62,"edge",brick)]
        if number==95:
            return [(14,1.23,"room",CREAM),(13,1.42,"deck",STONE),(15,.17,"room",sand),
                    (16,1.37,"stair",CREAM),(15,.17,"room",sand),(13,1.42,"deck",STONE),(14,1.23,"room",CREAM)]
        if number==105:
            return [(19,1.06,"room",WHITE),(12,1.38,"deck",CREAM),(13,.08,"room",WHITE),
                    (12,1.21,"stair",STONE),(13,.19,"room",WHITE),(12,1.39,"deck",CREAM),(19,.86,"room",WHITE)]
        return [(13,1.08,"room",CREAM),(11,1.52,"deck",sand),(18,.19,"room",sand),
                (16,.92,"stair",STONE),(18,.19,"room",sand),(11,1.52,"deck",sand),(13,1.08,"room",CREAM)]


    def portal(f,L):
        wdoor=min(2.04,L*.673)
        pane(f,0,.225,wdoor,2.426)
        f(0,2.258,.176,wdoor,.081,.081,slate,"transom")
        for t in (-1,1):
            u=t*(wdoor/2+.109)
            f(u,.12,.123,.14,2.61,.269,STONE,"jamb")
            f(t*.11,1.08,.211,.051,.568,.164,WHITE,"pull")
            f(u,2.638,.846,.085,.097,1.742,DARK,"strut")
        f(wdoor/2+.109,1.034,.261,.118,.296,.091,DARK,"intercom")
        f(0,2.722,.904,L-.049,.177,1.906,slate,"canopy")
        f(0,.01,.727,L,.115,1.509,STONE,"step")
        f(0,.115,.427,L-.044,.103,.921,CREAM,"step")
        f(0,2.642,1.148,.523,.104,.243,"#fae4b7","light")

    def resident(f,u,y,size,key):
        f(u,y+.759,.098,size+.174,.103,.313,WHITE,"sill")
        f(u,y+2.436,.115,size+.189,.131,.255,CREAM,"roller")
        if changes and key%9<changes*(3 if number==69 else 2):
            drop=.241+(key%5)*.291
            f(u,y+2.463-drop,.217,size+.083,drop,.074,"#d1d1c7","blind")
            f(u,y+2.441-drop,.234,size+.094,.048,.077,STONE,"hem")
        if changes and key%13<changes*(2 if number==105 else 1):
            f(u,y+.188,.173,.759,.459,.418,WHITE,"condenser")
            for sign in (-1,1):
                f(u+.257*sign,y+.124,.166,.064,.079,.436,DARK,"bracket")
            for q in range(5):f(u,y+.249+.077*q,.383,.548,.032,.046,DARK,"grille")

    def face(f,L,N,kind,col,key):
        for k in range(N):
            y=.48+p*k
            if stage>=3 and number==69 and k<2:
                qty=max(1,round(L/1.94))
                for i in range(qty):
                    if stage>=4 and not k and L>2.91 and i==0:
                        portal(f,L)
                        break
                    pane(f,(i+.5-qty/2)*L/qty,y+.073,L/qty-.205,2.216)
                f(0,y+2.457,.197,L,.401,.419,WHITE,"fascia")
                if not k:f(0,y+2.349,.312,L,.194,.648,"#72a461","awning")
            elif kind=="deck":
                pane(f,0,y+.209,L*.707,2.218)
                f(0,y,.622,L,.167,1.26,WHITE,"slab")
                if stage>=3:
                    closed=changes and (key+k*3)%11<changes*(3 if number==69 else 1)
                    f(0,y+.159,1.194,L,.82 if closed or number==69 else .455,.127,WHITE if number==69 else STONE,"guard")
                    for sign in (-1,1):
                        f(sign*(L/2-.064),y+.164,.629,.114,.86,1.258,WHITE,"return")
                    if stage==5:
                        for sign in (-1,1):
                            v=sign*(L/2-.064)
                            f(v,y+1.118,.612,.059,.074,1.235,DARK,"rail")
                            f(v,y+.973,.432,.058,.176,.059,DARK,"post")
                            f(v,y-.094,.301,.109,.115,.642,STONE,"bracket")
                        if changes and not closed and (key+3*k)%5<changes:
                            f(0,y+.942,1.244,L*.62,.202,.263,"#96705a","planter")
                            for sign in (-1,1):
                                f(sign*L*.235,y+.891,1.165,.064,.209,.262,DARK,"hook")
                        if changes and (key+3*k)%7<changes:
                            depth=1.392 if closed else 1.164
                            f(0,y+2.641,depth,L-.115,.142,.206,CREAM,"roller")
                            f(0,y+1.945,depth+.045,L-.168,.719,.068,
                              "#d2d3cb" if number==69 else "#b8a383","shade")
                            for sign in (-1,1):
                                f(sign*L*.41,y+2.683,depth/2,.055,.063,depth+.09,DARK,"stay")
                    if closed:
                        pane(f,0,y+1.069,L-.172,1.658,1.085)
                        for sign in (-1,1):
                            f(sign*(L/2-.054),y+1.014,.622,.079,1.763,1.241,GLASS,"pane","clear")
                        f(0,y+2.781,.637,L,.085,1.295,WHITE,"head")
                    else:
                        f(0,y+1.136,1.184,L,.057,.089,DARK,"rail")
                        qty=max(4,round(L/.17))
                        for i in range(qty):
                            f((i/(qty-1)-.5)*(L-.12),y+.605,1.186,.038,.56,.056,DARK,"picket")
                else:f(0,y+.151,1.173,L,.864,.139,WHITE,"guard")
            elif kind=="stair":
                if stage>=4 and not k:
                    portal(f,L)
                    if stage==5:
                        for side in (-1,1):
                            u=side*(L*.5-.093)
                            f(u,.119,1.109,.061,.936,.076,DARK,"post")
                            f(u,1.023,.564,.071,.061,1.173,DARK,"rail")
                        f(0,.01,1.74,L,.069,.568,STONE,"paving")
                elif stage==5 and number==105:
                    f(0,y-.48,.126,L,p,.274,WHITE,"landing wall")
                    pane(f,0,y+.879,L*.475,1.386,.269)
                    f(0,y+.782,.37,L*.512,.074,.316,CREAM,"sill")
                elif stage>=4 and number==109:
                    f(.197*L,y-.48,.229,.559*L,p,.476,"#b8b2a1","core")
                    pane(f,-.264*L,y-.224,.337*L,2.411)
                    f(-.264*L,y+.918,.192,.362*L,.071,.091,slate,"transom")
                elif k:pane(f,0,y+.416,L*.589,2.128)
                else:pane(f,0,.235,min(1.97,L*.768),2.382)
            elif kind!="edge":
                qty=max(1,round(L/3.16))
                for i in range(qty):
                    u=(i+.5-qty/2)*L/qty
                    size=min(1.592,L/qty*.495)
                    pane(f,u,y+.882,size)
                    if stage==5:resident(f,u,y,size,key+k*5+i*3)
            if number==69:
                f(0,y-.093,.031,L,.231,.107,WHITE,"beam")
                f(-L/2+.088,y-.37,.057,.154,p,.155,WHITE,"pier")
            if stage>=4 and kind=="room":
                if number==109:
                    for side in (-1,1):
                        f(side*(L*.5-.088),y-.48,.161,.183,p,.335,col,"fin")
                if stage==5 and number==105:
                    f(-L*.448,y-.48,.067,.089,p,.143,PINE,"drain")
                    f(-L*.448,y+.128,.063,.151,.072,.191,STONE,"clamp")
                if number==105:
                    f(0,y+.041,.054,L,.067,.137,CREAM,"joint")

    def quad(A,B,C,D,color):
        for pt in (A,B,C,A,C,D):mesh['xyz'].extend(pt)
        mesh['colors'].extend((color,color))

    def plane(x,L,z1,z2,H,rise,col):
        a,b=x-L/2,x+L/2
        l,r=sorted((z1,z2))
        A,B,C,D=(a,H,l),(b,H,l),(b,H,r),(a,H,r)
        y0,y1=H+.16+(rise if z1==l else 0),H+.16+(rise if z1==r else 0)
        E,F,G,J=(a,y0,l),(b,y0,l),(b,y1,r),(a,y1,r)
        for points,tint in [((E,J,G,F),col),((A,B,C,D),STONE),
                            ((A,E,F,B),WHITE),((D,C,G,J),WHITE),
                            ((A,D,J,E),CREAM),((B,F,G,C),CREAM)]:
            quad(*points,tint)
        box(x,H+.021,z2,L,.168,.135,DARK,"fascia")


    def cover(x,L,T,H,i,kind,j,count):
        well=(number==105 and ((i==0 and j) or (i==6 and j<count-1)))
        split=min(1.71,T*.14) if well else 0
        rise=min(1.502,T*(.079 if number==69 else .039))
        for t in (-1,1):
            col={69:"#995652",95:"#b7ae9f",105:"#a39e92",109:"#9d9587"}[number]
            if number==95 and i>=4:col="#a46458" if t<0 or i==6 else "#cec6b6"
            if number==105 and i in (0,6):col="#c2b9ae"
            if number==109 and i==1:col="#96625a"
            if stage>=4 and number==95 and i in (0,5,6):
                col="#ad6b5d" if i==5 else "#cdc6b6"
            edge=t*(T/2+.297)
            if stage>=4 and (i in (0,6) or number==69 and i in (1,2,3)):
                run=abs(edge)-split
                apron=min(1.38,run*.336)
                cut=edge-t*apron
                rem=rise*apron/run
                plane(x,L,t*split,cut,H+rem,rise-rem,col)
                box(x,H,(t*split+cut)*.5,L,rem,run-apron,CREAM,"closure")
                plane(x,L,cut,edge,H,rem*.814,col)
            else:plane(x,L,t*split,edge,H,rise,col)
            if stage>=4:
                box(x,H-.186,edge,L,.248,.18,WHITE if number==69 else slate,"eave")
                box(x,H-.149,edge-t*.176,L,.159,.325,CREAM,"soffit")
                if i in (0,4,6) or number==69 and i in (1,3):
                    q=t*split+(edge-t*split)*.336
                    b=H+.16+rise*.664
                    box(x,b-.163,q,.417,.91,.456,"#82796b","flue")
                    box(x,b+.732,q,.594,.091,.613,slate,"cap")
                    box(x,b-.088,q,.647,.175,.651,DARK,"collar")
        if stage==5:
            if not split:
                box(x,H+rise+.124,0,L,.132,.206,slate,"ridge")
            for t in (-1,1):
                reach=t*(T/2+.297)
                if number==69:
                    r=.574 if i==0 else .881
                    box(x,H-.165,reach+t*.146,L,.192,r,WHITE,"cornice")
                    if kind=="deck":
                        box(x,H-.178,reach+t*.738,L,.194,1.735,WHITE,"cornice")
                elif number in (109,105):
                    box(x,H-.204,reach+t*.268,L,.178,.831,"#714c42","brow")
                    for q in range(max(2,round(L/.414))):
                        pos=x+L*((q+.5)/max(2,round(L/.414))-.5)
                        box(pos,H-.252,reach+t*.231,.048,.062,.885,slate,"rafter")
                elif number==95:
                    box(x,H-.193,reach+t*.106,L,.194,.557,green,"coping")
                    if i in (0,6):
                        box(x,H-.144,reach+t*.533,L,.173,1.205,CREAM,"hood")
                if split:
                    box(x,H+rise+.128,t*split,L,.116,.147,slate,"ridge")
        if split:
            for t in (-1,1):
                box(x,0,t*(T*.25+split*.5),L,H,T*.5-split,WHITE)
            box(x,0,0,L,H-2*p,split*2,WHITE)
            box(x,H-2*p,0,L,.126,split*2,slate,"lower roof")
        if kind=="stair":
            s=-1 if number==95 else 1
            q=s*(T/2-1.44)
            box(x,H,q,L,1.52,2.88,CREAM,"stair head")
            box(x,H+1.505,q,L+.119,.156,3.068,slate,"coping")
            for k in range(3):box(x,H+.731+k*.163,q+s*1.471,L*.421,.094,.127,DARK,"vent")
        return well

    def main(x,L,j,count):
        if stage==5 and number==109 and j==count-1:
            # Roof antenna at the eastern head, limited to a small mast and sector panels.
            z=d/2-.92-1.44
            Y=h+p+1.661
            box(x,Y-.03,z,1.228,.158,1.032,slate,"foot")
            box(x,Y+.102,z,.122,3.8,.136,slate,"mast")
            for sign in (-1,1):
                box(x+sign*.397,Y+2.308,z,.145,1.417,.207,STONE,"aerial panel")
                for q in (2.43,3.584):
                    box(x+sign*.19,Y+q,z,.51,.061,.084,DARK,"strut")
        left=x-L*.5
        for i,(frac,back,kind,col) in enumerate(profiles()):
            lane=L*frac*.01
            u=left+lane/2
            left+=lane
            T=d-2*back
            floors=n
            if stage>=3:
                if number==109 and i not in (0,6):floors+=1
                if number==69 and i==0:floors-=1
                if stage==5 and number==95 and i in (0,6):floors-=1
                H=.48+floors*p
                if not cover(u,lane,T,H,i,kind,j,count):box(u,0,0,lane,H,T,col)
            else:
                box(u,0,0,lane,h,T,col)
                box(u,h,0,lane,.218,T+.263,slate,"cap")
            for t in (-1,1):
                f=facing(u,t*T/2,t)
                face(f,lane,floors,kind,col,number+j*11+i+3*t)
            if stage==5 and number==95 and i in (0,6):
                for t in (-1,1):
                    box(u,H+.109,t*(T/2-.067),lane,.814,.123,CREAM,"screen")
                    box(u,H+.903,t*(T/2-.067),lane,.073,.193,PINE,"rail")
            if stage>=4 and i not in (0,6):
                if kind=="deck":
                    for t in (-1,1):
                        box(u,H-.16,t*(T/2+.674),lane,.152,1.383,CREAM,"hood")
                if number==69 and kind=="room":
                    for t in (-1,1):
                        box(u,H-.179,t*(T/2+.539),lane,.204,1.18,WHITE,"hood")
            if i in (0,6):
                side=1 if i else -1
                if j!=(0 if side<0 else count-1):
                    if stage>=4 and number==109:
                        e=facing(x+side*L/2,0,side,True)
                        for k in range(floors):
                            pane(e,-T*.204,k*p+1.39,.916)
                            if k>=round(n*.6):pane(e,T*.199,k*p+1.39,.916)
                    continue
                e=facing(x+side*L/2,0,side,True)
                for k in range(floors):
                    for q in (() if stage==5 and number==69 and k<2 else (-1,1)):
                        pane(e,q*T*.245,.48+k*p+.883,1.049)
                    if number==69:e(0,.388+k*p,.068,T,.221,.162,WHITE,"beam")
                    if stage==5 and number==69 and k<2:
                        for q in (-.33,.33):
                            pane(e,q*T,k*p+.567,min(2.28,T*.116),2.152)
                    if stage>=4:
                        if number==69:
                            for q in (-.431,-.118,.205,.44):e(q*T,k*p+.31,.083,.194,p,.182,WHITE,"pier")
                        else:
                            pane(e,0,.48+k*p+.942,.845,1.249)
                            if number in (109,95):
                                e(0,.48+k*p+.819,.127,1.054,.111,.296,WHITE,"sill")

    def link(x,L,j):
        N=max(3,round(n*.6))
        H=.48+N*p
        z=d*.202
        T=d*.516
        box(x,0,z,L,H,T,CREAM)
        if stage>=3:
            for t in (-1,1):
                plane(x,L,z,z+t*(T/2+.264),H,.573,"#b6ad9e")
        else:box(x,H,z,L,.216,T+.376,slate,"cap")
        if stage==5:
            box(x,H+.704,z,L,.149,.201,slate,"ridge")
            for t in (-1,1):
                box(x,H-.165,z+t*(T*.5+.336),L,.204,.38,"#704b41","cornice")
                for q in (-1,1):
                    box(x+q*.378*L,H+.381,z+t*.135*T,.474,.852,.442,STONE,"flue")
                    box(x+q*.378*L,H+1.215,z+t*.135*T,.608,.096,.568,DARK,"cap")
        slots=max(3,round(L/3.58))
        lane=L/slots
        for i in range(slots):
            u=x+(i+.5-slots/2)*lane
            kind="stair" if i==slots//2 else "deck" if i in (1,slots-2) else "room"
            for t in (-1,1):
                f=facing(u,z+t*T/2,t)
                if stage>=4 and kind=="stair":
                    f(0,0,.162,lane,H,.341,"#a76653","link stair")
                    f=facing(u,z+t*(T/2+.326),t)
                face(f,lane,N,kind,CREAM,number+j*17+i+t)
    if stage==1:
        count=max(1,round(w/20))
        for j in range(count):
            block((j+.5-count/2)*w/count,0,w/count,d,j,count)
    else:
        count=max(1,round(w/{69:21,95:23,105:25.9,109:39.38}[number]))
        L=w/count
        gap=0
        if number==109 and count>1:
            L=min(23.41,w/(count+.678*(count-1)))
            gap=(w-count*L)/(count-1)
        for j in range(count):
            x=-w/2+L/2+j*(L+gap)
            main(x,L,j,count)
            if gap and j<count-1:link(x+(L+gap)/2,gap,j)
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
    return rows
