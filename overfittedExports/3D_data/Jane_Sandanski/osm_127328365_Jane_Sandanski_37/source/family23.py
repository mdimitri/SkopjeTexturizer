"""Jane Sandanski park housing. Metres."""
import math
STREET="Jane Sandanski"
PLANS={37:("osm_127328365",53.57,21.48,6,-54.19),
       39:("osm_38003211",58.87,28.59,6,-51.67),
       41:("osm_127328364",56.86,19.96,4,-54.40),
       43:("osm_284497930",29.47,16.28,4,35.11)}
VIEWS={37:[0,11,6],39:[7,5,0],41:[1,3,7],43:[1,0,3]}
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
    if not (20<=w<=130 and 14<=d<=36 and 3<=n<=20 and int(n)==n and 0<=changes<=4 and (stage in (1,2,3,4,5) or stage==7 and number in (37,41))):
        raise ValueError("outside family 23 bounds")
    traced=stage==7
    if traced:stage=5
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
        box(x,0,z,L,h,T,MINT if j%2 else CREAM)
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
    def covering(u,z,wing,T,j,total,side):
        # Tones of the roof fields, relative to each local tile.
        keys={37:("bswsgsss","sssbgcss"),39:("ssgbbscs","sswcwcws"),
              41:("ssssssww","ssccwbww"),43:("ssss","bsss")}[number]
        palette={"s":"#ab9f91","g":"#819088","c":"#b9b2a1","b":"#6c777e","w":"#d7cfc0"}
        r=z+T*(.073 if number==41 else -.044 if number==43 else 0)
        rise=min(1.16,T*.051)
        bridge=traced and number==41 and total>=4 and j==total-2 and side>0
        if bridge:
            r=z-.094*T
            rise=min(.63,T*.039)
        elif traced and number==41 and j==0:
            r=z-.116*T
        elif traced and number==37 and j in (0,total-1):
            r=z+side*T*(.093 if j==0 else .058)
        for t in (-1,1):
            order=keys[int(t>0)]
            idx=round((j*2+int(side>0))*(len(order)-1)/(2*total-1))
            col=palette[order[idx]]
            if bridge:col="#6f7882" if t<0 else "#83898c"
            if traced and number==41 and j==total-1 and t<0:col="#9a9896"
            reach=z+t*(T*.5+.246)
            if stage>=4 and number in (41,43) and t>0:
                cut=reach-min(1.521,T*.109)
                rem=rise*(reach-cut)/(reach-r)
                plane(u,wing,r,cut,h+rem,rise-rem,col)
                plane(u,wing,cut,reach,h,rem,"#e1d9cb" if number==41 and j in (1,2) and not bridge else col)
                box(u,h,(r+cut)/2,wing,rem,cut-r,WHITE,"closure")
            else:plane(u,wing,r,reach,h,rise,col)
            box(u,h-.189,reach,wing,.267,.153,PINE,"eave")
            if stage==5:
                box(u,h-.131,reach-t*.126,wing,.152,.269,CREAM,"soffit")
                for q in (-1,1):
                    xp=u+q*(wing*.5-.081)
                    A=(xp-.063,h+rise+.181,r)
                    B=(xp+.063,h+rise+.181,r)
                    C=(xp+.063,h+.181,reach)
                    D=(xp-.063,h+.181,reach)
                    quad(*((A,D,C,B) if t>0 else (A,B,C,D)),"#8c877d")
                if number==39 and j==0 and t>0:
                    box(u,h-.29,reach+.224,wing,.28,.533,"#62806c","hood")
                if number==37 and j in (1,2) and t<0:
                    box(u,h-.312,reach-.152,wing,.214,.44,PINE,"return")
        box(u,h+rise+.12,r,wing,.126,.213,PINE,"ridge")
        q=u-side*wing*.202
        box(q,h+rise-.163,r,.562,.892,.549,STONE,"flue")
        box(q,h+rise+.72,r,.697,.103,.697,DARK,"cap")
        if stage==5:
            box(q,h+rise+.029,r,.83,.198,.84,"#777269","flashing")
            if number==43 or number==41 and j==1:
                q+=side*.849
                box(q,h+rise-.09,r,.319,.832,.364,STONE,"flue")
                box(q,h+rise+.727,r,.464,.067,.496,DARK,"cap")
    def portal(f,L):
        wdoor=min(1.884,L*.648)
        pane(f,0,.219,wdoor,2.38)
        f(0,2.238,.189,wdoor,.061,.092,PINE,"transom")
        for sign in (-1,1):
            u=sign*(wdoor/2+.083)
            f(u,.111,.117,.137,2.57,.261,CREAM,"jamb")
            f(sign*.128,.954,.197,.045,.597,.153,DARK,"pull")
            f(u,2.548,.772,.103,.155,1.591,DARK,"bracket")
        f(wdoor/2+.083,1.17,.264,.126,.284,.126,PINE,"intercom")
        f(0,2.69,.872,L-.034,.163,1.82,PINE,"canopy")
        f(0,2.609,.924,.44,.103,.261,"#f9e3bc","light")
        f(0,.01,.711,L,.116,1.46,STONE,"step")
        f(0,.123,.493,L-.063,.091,1.04,CREAM,"threshold")
        if number in (37,39):
            f(0,2.683,1.724,L,.381,.142,"#698071","fascia")
        if stage==5:
            for sign in (-1,1):
                u=sign*(L/2-.117)
                f(u,.107,1.05,.062,.994,.072,DARK,"post")
                f(u,1.069,.542,.065,.067,1.14,DARK,"rail")
                f(sign*wdoor*.267,.283,.169,wdoor*.397,.173,.086,PINE,"kick")
            f(0,.01,1.707,L,.071,.491,STONE,"paving")
        if number==43:f(0,2.824,.917,L,.082,1.76,"#8e7570","hood")
    def fittings(f,u,y,L,seed):
        f(u,y+.798,.124,L+.182,.103,.313,WHITE,"sill")
        f(u,y+2.462,.103,L+.164,.131,.239,CREAM,"roller")
        if changes and seed%11<changes*2:
            reach=.219+(seed%5)*.291
            f(u,y+2.49-reach,.209,L+.06,reach,.064,"#c9cac4","blind")
            f(u,y+2.468-reach,.227,L+.071,.051,.081,DARK,"hem")
        if changes and seed%15<changes and L>.773:
            f(u,y+.178,.171,.734,.422,.406,WHITE,"condenser")
            for sign in (-1,1):
                f(u+sign*.252,y+.11,.167,.063,.078,.426,DARK,"bracket")
            for i in range(5):f(u,y+.236+i*.073,.372,.526,.035,.041,PINE,"grille")
    def bounds(z,T,j,total,side):
        if not traced or total<3:return z,T
        if number==37:
            a,b={(0,-1):(.151,-.015),(0,1):(-.026,-.114),
                 (total-1,-1):(-.041,-.044),(total-1,1):(.192,.024)}.get((j,side),(0.,0.))
        else:
            a,b={(0,-1):(.044,-.035),(0,1):(-.012,-.015),
                 (total-2,1):(-.015,-.022),(total-1,-1):(.074,-.005),
                 (total-1,1):(.029,-.039)}.get((j,side),(0.,0.))
        return z+(a+b)*T/2,T*(1+b-a)
    def section(x,z,L,T,j,total):
        core=min(2.94,L*.226)
        wing=(L-core)/2
        step=min(1.412,T*.12)
        box(x,0,z,core,h,T-2*step,MINT)
        box(x,h,z,core,.164,T-2*step+.311,STONE,"core roof")
        if stage>=3:
            if number in (37,39):
                side=1 if (number==39 or j%2==0) else -1
                rz=z+side*(T*.5-step-1.42)
                box(x,h+.16,rz,core,1.337,2.84,WHITE,"stair head")
                box(x,h+1.489,rz,core+.116,.203,3.051,PINE,"hood")
                for i in range(3):box(x,h+.694+i*.172,rz+side*1.436,core*.531,.094,.1,DARK,"vent")
            else:
                for t in (-1,1):
                    plane(x,core,z,z+t*(T*.5-step+.211),h+.148,.358,"#8c857c")
        for t in (-1,1):
            f=facing(x,z+t*(T*.5-step),t)
            if stage>=4:portal(f,core)
            else:pane(f,0,.24,core*.632,2.38)
            for k in range(1,n):pane(f,0,p*k+.71,core*.56,2.02)
        station=z,T
        for side in (-1,1):
            z,T=bounds(*station,j,total,side)
            u=x+side*(wing+core)/2
            box(u,0,z,wing,h,T,CREAM if number!=43 else WHITE)
            if stage<3:box(u,h,z,wing,.21,T+.096,STONE,"roof")
            else:covering(u,z,wing,T,j,total,side)
            for t in (-1,1):
                f=facing(u,z+t*T/2,t)
                for k in range(n):
                    y=.48+p*k
                    deep_return=stage==5 and number==39 and 38<=w<69 and j==0 and t<0 and side<0
                    if stage==5 and not deep_return:
                        seed=number+side*7+j*3+t+k*4
                        if wing>6.49:
                            for q in (-1,1):fittings(f,side*wing*.241+q*wing*.095,y,wing*.15,seed+q)
                        else:fittings(f,side*wing*.241,y,wing*.272,seed)
                        q=side*(wing*.5-.109)
                        f(q,y-.48,.069,.094,p,.149,PINE,"downpipe")
                        f(q,y+.125,.076,.157,.068,.207,STONE,"clamp")
                        if k==n-1:
                            f(q,h-.156,.166,.126,.118,.296,PINE,"outlet")
                        if number==41:
                            f(side*wing*.23,y+.054,.041,wing*.54,.117,.091,"#c6c1b2","band")
                    if deep_return:pass
                    elif stage>=4 and wing>6.49:
                        for q in (-1,1):pane(f,side*wing*.241+q*wing*.095,y+.91,wing*.15)
                    else:pane(f,side*wing*.241,y+.91,wing*.272)
                    if traced and number==37 and j==0 and side>0 and t>0 and k==n-1:
                        # Only the small fragment to the right of the high stair slot is legible.
                        continue
                    pane(f,-side*wing*.223,y+.231,wing*.324,2.092)
                    if stage<3:
                        f(-side*wing*.223,y,.512,wing*.512,.154,1.043,WHITE,"slab")
                        f(-side*wing*.223,y+.151,.987,wing*.512,.911,.123,WHITE,"parapet")
                    else:
                        v=-side*wing*.223
                        length=min(3.42,wing*.512)
                        depth=1.42 if number in (37,39) else 1.18
                        f(v,y,depth*.5,length,.164,depth,WHITE,"slab")
                        if stage>=4:
                            code=(number+5*k+2*side+j*7+t)%17
                            closed=changes and (code<changes*2 or (number==39 and k==n-2 and t>0 and side<0))
                            if closed:
                                f(v,y+.162,depth-.077,length,.877,.132,WHITE,"apron")
                                pane(f,v,y+1.126,length-.231,1.55,depth-.179)
                                for sign in (-1,1):
                                    q=v+sign*(length/2-.055)
                                    f(q,y+.16,depth/2,.107,.89,depth,CREAM,"return")
                                    f(q,y+1.05,depth/2,.068,1.713,depth,GLASS,"pane","clear")
                                    f(q,y+1.035,depth-.059,.104,1.745,.132,WHITE,"jamb")
                                f(v,y+2.724,depth/2,length,.132,depth+.045,WHITE,"head")
                                if k==n-1:f(v,h-.042,depth*.51,length+.091,.094,depth+.126,PINE,"coping")
                                if stage==5:
                                    for q in (-1,1):
                                        f(v+q*length*.228,y+1.112,depth+.003,.063,1.581,.067,WHITE,"mullion")
                                continue
                        if stage==5:
                            if changes and code%6<changes:
                                f(v,y+.919,depth-.019,length*.564,.213,.254,"#926756","planter")
                                for q in (-1,1):
                                    f(v+q*.196*length,y+.776,depth-.071,.062,.197,.235,PINE,"hook")
                            if changes and code%7<changes:
                                for q in (-1,1):f(v+q*.418*length,y+2.711,depth*.5,.062,.076,depth,PINE,"bracket")
                                f(v,y+2.603,depth-.089,length-.129,.141,.174,STONE,"roller")
                                f(v,y+2.041,depth-.097,length-.164,.591,.071,
                                  "#799380" if number in (37,39) else "#b1a68d","shade")
                            if number==39 and j==0:
                                f(v,y+.049,depth+.008,length,.091,.059,"#9d9681","trim")
                        for sign in (-1,1):
                            q=v+sign*(length/2-.056)
                            f(q,y+.16,depth*.5,.111,.89,depth,WHITE,"return")
                            f(q,y+1.125,depth*.5,.062,.059,depth,DARK,"rail")
                            f(q,y+.976,depth*.614,.065,.187,.062,DARK,"post")
                        f(v,y+.156,depth-.068,length,.641,.131,CREAM,"apron")
                        f(v,y+1.125,depth-.062,length,.057,.061,DARK,"rail")
                        qty=max(5,round(length/.212))
                        for q in range(qty):
                            f(v+(q/(qty-1)-.5)*(length-.12),y+.741,depth-.066,.037,.396,.043,DARK,"picket")
                        if k==n-1:
                            f(v,h-.134,depth*.52,length+.164,.131,depth+.154,PINE,"hood")
            if j==(0 if side<0 else total-1):
                f=facing(x+side*L/2,z,side,True)
                for k in range(n):
                    pane(f,0,k*p+1.31,1.018)
                    if stage>=4:
                        for t in (-1,1):
                            u=t*T*.291
                            if number==39 and t<0:continue
                            pane(f,u,k*p+1.39,.826,1.32)
                            f(u,k*p+1.269,.115,1.026,.103,.268,STONE,"sill")
                        if number==41:
                            f(0,k*p+.29,.054,T,.119,.122,WHITE,"belt")
    if stage==1:
        count=max(1,round(w/20))
        for j in range(count):
            block((j+.5-count/2)*w/count,0,w/count,d,j,count)
    else:
        # Contiguous X intervals, each with a separate rear and park edge.
        plan={37:((.27,-.281,.535),(.48,-.424,.186),(.25,-.46,.354)),
              39:((.228,-.428,.573),(.124,-.272,.573),(.352,-.272,.171),(.296,-.443,.171)),
              41:((.267,-.513,.213),(.468,-.248,.433),(.265,-.492,.264)),
              43:((1,-.493,.49),)}[number]
        left=w*(-.437 if number==39 else -.5)
        parts=[]
        if stage>=3 and number==39 and w<69:
            plan=((.352,-.382,.573),(.352,-.272,.171),(.296,-.443,.171))
        if w<38 and number!=43:
            plan=((.5,-.415,.423),(.5,-.391,.376))
        for frac,z0,z1 in plan:
            num=max(1,round(w*frac/14.42))
            L=w*frac/num
            for i in range(num):
                parts.append((left+L/2,d*(z0+z1)/2,L,d*(z1-z0)))
                left+=L
        for j,args in enumerate(parts):
            section(*args,j,len(parts))
            if stage==5 and number==39 and 38<=w<69 and j==0:
                # Restore the outside shoulder of the western return without shrinking a staircase.
                x,z,L,T=args
                rear=z-T/2
                extra=.046*d
                # A shallow stair extension belongs only over the solid left room.
                sidewidth=(L-min(2.94,L*.226))/2
                length=.44*sidewidth
                ext=x-L/2+sidewidth*.262
                box(ext,0,rear-extra/2,length,h,extra,CREAM)
                box(ext,h,rear-extra/2,length,.181,extra+.041,PINE,"canopy")
                ff=facing(ext,rear-extra,-1)
                for k in range(n):
                    pane(ff,0,k*p+1.39,min(length*.54,1.22),1.48)
                    fittings(ff,0,k*p+.48,min(length*.54,1.22),k+3)
            if stage>=4:
                x,z,L,T=args
                # Openings only in exposed extensions, set back from the re-entrant corner.
                for side in (-1,1):
                    adj=j+side
                    if not 0<=adj<len(parts):continue
                    _,other,_,dep=parts[adj]
                    z,T=bounds(args[1],args[3],j,len(parts),side)
                    other,dep=bounds(other,dep,adj,len(parts),-side)
                    for sign in (-1,1):
                        clear=(z-other)*sign+(T-dep)/2
                        if clear<4.2:continue
                        end=facing(x+side*L/2,z+sign*(T/2-clear*.291),side,True)
                        for k in range(n):
                            pane(end,0,k*p+1.395,.843,1.241)
                            end(0,k*p+1.281,.104,1.01,.094,.244,STONE,"sill")
                            if number==39 and clear>8:
                                pane(end,-sign*clear*.267,k*p+1.198,.843,1.533)
                                end(-sign*clear*.267,k*p+1.078,.104,1.01,.094,.244,STONE,"sill")
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
    return rows
