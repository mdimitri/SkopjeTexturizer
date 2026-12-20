"""Star Aerodrom 150. Distances in metres and bearings in degrees."""
import math

A,COTTAGE,C,D4,P18,P13,P14,PLOT=475231123,475231125,475231126,475231128,476196277,958633146,958633148,1115010638
PLANS={A:("osm_475231123",17.7,14,2,32.7),
       COTTAGE:("osm_475231125",14.4,13.3,2,30),
       C:("osm_475231126",20.2,12.1,2,32.4),
       D4:("osm_475231128",10.8,11.5,2,30.2),
       P18:("osm_476196277",14.2,14.8,3,30.6),
       P13:("osm_958633146",11.7,11.5,3,28.2),
       P14:("osm_958633148",11.1,17.4,2,32),
       PLOT:("osm_1115010638",14.6,11,1,31.7)}
LABELS={k:"Anastas Mitrev area "+str(k) for k in PLANS}
LABELS.update({C:"Anastas Mitrev 21",P18:"Petar Acev 18",P13:"Petar Acev 13",P14:"Petar Acev 14",PLOT:"Interior plot 1115010638"})
LIMITS={A:((14,23),(11,19),(2,4)),COTTAGE:((12,20),(11,19),(2,4)),C:((17,25),(11,17),(2,4)),
        D4:((10,15),(10,15),(2,3)),P18:((12,19),(13,20),(3,5)),P13:((10,17),(10,16),(3,5)),
        P14:((10,17),(14,21),(2,4)),PLOT:((11,19),(10,15),(1,3))}
VIEWS={A:[1,7,2],COTTAGE:[1,2,0],C:[6,0,4],D4:[1,4,0],
       P18:[1,0,3],P13:[6,1,2],P14:[1,2,5],PLOT:[3,1,5]}


def closeups(num,w,d,n):
    if num in (A,P18):
        t=-1 if num==A else 1
        return [[t*(w/2+11),2,2,-90*t,1,41],[t*(w/2+13),1.9*n,3,-90*t+12,1,45],
                [w/2+13,3*n+17,10,-61,-38,55],[0,3*n+19,-21,180,-41,53]]
    s=-1 if num in (D4,P14) else 1
    x={C:-.272,P13:.29,PLOT:.21}.get(num,0)*w
    return [[x,2.1,s*(d/2+10),0 if s==1 else 180,2,41],[x+5*s,max(3,1.81*n),s*(d/2+13),-14 if s==1 else 166,0,44],
            [x+9,3*n+15,13,-29,-50,55],[x-10,3*n+12,-18,149,-32,45]]

P=2.95
WHITE,IRON,GLASS,STONE="#eeeae0","#41494d","#596673","#a39d92"


def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number])) and 0<=changes<=4 and stage in range(6)):
        raise ValueError("outside family 150 limits")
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
        f(u,y,t+.109,a,b,.056,"#627078","pane","clear")



        if stage>=5:
            count=max(1,round(a/1.065))
            for i in range(1,count):
                f(u+a*(i/count-.5),y,t+.142,.048,b,.047,WHITE,"mullion")
            state=round(u*13+y*7+a*3+number)%17
            if changes and state<changes*2:
                drop=b*(.226+.082*state)
                f(u,y+b-drop,t+.171,a+.071,drop,.039,"#d4cfbe","screen")
                f(u,y+b-.021,t+.132,a+.095,.104,.123,WHITE,"roller")
            f(u,y-.081,t+.087,a+.143,.059,.209,STONE,"sill")

    def glazing(f,u,y,a,b,frame=IRON,glass="#667378",entry=False,bars=0,split=.64):
        f(u,y,.037,a,b,.09,frame,"frame")
        f(u,y+.062,.091,a-.12,b-.124,.058,glass,"pane","clear")
        for j in range(bars):
            f(u+a*((j+1)/(bars+1)-.5),y,.128,.057,b,.041,frame,"mullion")
        if split:f(u,y+b*split,.128,a,.066,.038,frame,"transom")
        if entry:
            f(u,y,.15,a,.12,.3,STONE,"threshold")
            for sign in (-1,1):
                f(u+sign*.109,y+.91,.145,.036,.375,.08,"#d4c9a5","pull")

    def terrace(f,u,y,size,depth,tint,closed,open_rail=False):
        f(u,y,depth*.5-.036,size,.171,depth+.079,WHITE,"slab")
        if open_rail:
            if stage>=3:
                for k in range(1,9):f(u+size*(k/9-.5),y+.149,depth-.046,.029,.837,.049,tint,"picket")
            for k in range(5):f(u,y+.24+.198*k,depth-.057,size,.044,.055,tint,"rail")
            for s in (-1,1):
                f(u+s*(size-.079)*.5,y+.141,depth-.052,.064,.967,.073,tint,"post")
                f(u+s*(size-.079)*.5,y+1.062,depth*.5,.062,.054,depth,tint,"return rail")
        else:
            f(u,y+.161,depth-.046,size,.816,.112,tint,"parapet")
            for s in (-1,1):
                f(u+s*(size-.101)*.5,y+.161,depth*.5,.101,.836,depth,tint,"parapet")
        f(u,y+.949,depth-.043,size,.079,.124,IRON,"rail")
        if closed:
            f(u,y+.995,.5*depth,size,pitch-.995,depth,tint,"enclosure")
            pane(f,u,y+1.162,size-.213,1.529,depth-.043)
        else:
            pane(f,u,y+.241,min(4.09,size*.792),2.127)

    def condenser(f,u,y,size=.91):
        f(u,y,.157,size,.536,.375,"#dbd9cc","condenser")
        f(u-size*.112,y+.051,.35,size*.618,.437,.046,IRON,"grille")
        for j in range(7):
            f(u-size*.112,y+.082+j*.057,.383,size*.618,.017,.025,STONE,"grille")
        for s in (-1,1):
            f(u+s*size*.34,y-.051,.163,.067,.068,.37,IRON,"bracket")
    def entry(f,u,width,height,deep,shade):
        # Stair starts at grade and ends at the raised sill.
        steps=max(3,round(height/.155))
        tread=.293
        extent=steps*tread+.49
        for k in range(steps):
            run=extent-tread*k
            f(u,k*height/steps,run/2-.022,width+.407,height/steps,run+.055,"#aaa39a","step")
        glazing(f,u,height,width*.728,2.489,IRON,"#454b50",True,3,.763)
        f(u,height+2.538,deep*.5-.041,width+.528,.208,deep+.086,shade,"canopy")
        for s in (-1,1):
            v=u+s*(width*.5+.108)
            for k in range(steps):
                f(v,(k+1)*height/steps-.021,extent-tread*(k+.5),.05,.941,.051,IRON,"post")
                f(v,(k+1)*height/steps+.88,extent-tread*(k+.5),.066,.064,tread+.021,IRON,"rail")
                if k:
                    f(v,k*height/steps+.886,extent-tread*k,.061,height/steps+.043,.061,IRON,"rail")
    def facade(f,a,mid,nx,nz):
        for j in range(levels):
            y=bottom(j)
            state=(number+k*11+j*7+nx*3+nz*5)%17
            closed=changes>0 and state<changes*2
            def win(u=.0,size=.27,h=1.382,sill=.828,t=0):
                pane(f,u*a,y+sill,min(2.745,size*a),h,t)
            if a<1.799:continue
            if stage>=5:
                if number==A:
                    if nx<0 and a>.6*d and not j:
                        entry(f,-.118*a,1.816,base,1.456,"#4c4039")
                    if nz>0 and role=="loggia":
                        s=-1 if mid<0 else 1
                        if changes and (mid<0 or j):
                            g=face(l if s==1 else r,d*.392,s,0)
                            condenser(g,-s*.008*d,y+2.142,.838)
                        if changes>1 and mid<0 and j:
                            f(0,y+2.463,.828,a-.126,.119,1.741,"#77737a","awning")
                            f(0,y+2.261,1.664,a-.132,.225,.067,"#555463","valance")
                        f(s*(a*.5-.028),y,.048,.118,pitch,.213,IRON,"downpipe")
                elif number==COTTAGE:
                    if nz>0 and role=="hall" and not j:
                        entry(f,0,1.749,base,1.585,"#685646")
                    if nx>0 and a>d*.51 and j and changes:
                        condenser(f,0,y+.368)
                elif number==C:
                    if nz>0 and role=="door" and not j:
                        entry(f,a*.226,1.489,base,1.894,"#614c3a")
                        width=min(2.94,a*.467)
                        f(-.204*a,0,.052,width,2.142,.125,"#b7b2a7","garage")
                        for row in range(19):f(-.204*a,.099+row*.109,.121,width,.021,.029,STONE,"lath")
                    if nz>0 and not j:
                        if role=="loggia":
                            f(0,y+2.517,2.176,a-.072,.097,.941,"#ad7758","hood")
                            f(0,y+2.545,1.026,a-.084,.063,2.153,"#946146","awning")
                        if role in ("door","stair","end"):
                            u=(-.18 if role=="door" else -.082)*a
                            m=min(2.745,a*(.317 if role=="door" else .534))
                            rail=round(m/.109)
                            for line in range(rail):
                                f(u+m*((line+.5)/rail-.5),y+.764,.202,.019,1.504,.078,IRON,"bar")
                            for h0 in (.798,2.184):f(u,y+h0,.181,m+.123,.048,.12,IRON,"bar")
                            if changes and role=="end":
                                condenser(f,.365*a,y+1.767,.694)
                elif number==D4:
                    if nz>0 and role=="service" and not j:
                        entry(f,0,1.414,base,1.805,"#765f4b")
                    if nx>0 and a>.5*d and j and changes:condenser(f,.337*a,y+.169)
                    if nz<0 and role=="east":
                        f(-a*.487,y,.026,.148,pitch,.147,"#73695b","drain")
                elif number==P18:
                    if nx>0 and a>.55*d and not j:
                        entry(f,0,2.182,base,2.097,"#704336")
                    if nz<0 and role=="house" and j==levels-1:
                        g=face(0,-d*.4455,0,-1)
                        glazing(g,-w*.057,y+.796,1.04,1.234,"#625046",split=0)
                        glazing(g,-w*.057+1.388,y+1.101,.713,.902,"#625046",split=0)
                        continue
                    if nz>0 and role=="house" and j==levels-1:
                        g=face(0,d*.4455,0,1)
                        glazing(g,w*.057,y+.796,1.04,1.234,"#625046",split=0)
                        glazing(g,w*.057-1.388,y+1.101,.713,.902,"#625046",split=0)
                        continue
                    if nx>0 and a>.55*d and j and j<levels-1:
                        f(0,y+2.774,.874,a-.053,.138,1.827,color,"soffit")
                        for i in range(-4,5):f(a*.104*i,y+2.668,.815,.117,.123,1.744,"#714739","joist")
                elif number==P13:
                    if nx>0 and a>d*.5 and not j:
                        entry(f,.276*a,1.659,base,1.597,"#877464")
                    if nz>0 and role=="porch":
                        if not j:
                            f(.369*a,y+.154,.043,a*.186,1.564,.114,"#bbb4a7","cabinet")
                            for sign in (-1,1):
                                f(.369*a+sign*.168,y+1.266,.106,.086,.173,.066,IRON,"meter")
                        if changes:condenser(f,.387*a,y+2.391,.708)
                        f(.491*a,y,.062,.105,pitch,.142,"#898982","pipe")
                    if nx>0 and a>d*.5 and changes>1 and j==1:
                        for i in range(3):
                            f(-a*.217+i*.709,y+1.017,1.388,.552,.193,.288,"#99523b","planter")
                            f(-a*.217+i*.709,y+1.192,1.388,.505,.101,.239,"#65743f","foliage")
                elif number==P14:
                    if nx>0 and not j:
                        entry(f,0,1.695,base,1.522,"#7c6556")
                        hip(r+w*.142,z,w*.301,3.647,d*.377,.736,"#8c8173")
                        for sign in (-1,1):f(d*.163*sign,0,w*.268,.12,3.661,.129,IRON,"post")
                    if nz<0 and not j:
                        f(.166*a,y+.814,.163,a*.206,1.427,.118,"#b0a698","shade")
                elif role=="shed" and nz>0:
                    for side in (-1,1):
                        for i in range(14):f(side*.248*a,y+.146+i*.143,.088,.449*a,.021,.035,"#6e746e","lath")
                        f(side*.248*a,y+.413,.119,.586,.09,.115,IRON,"latch")
                    f(0,0,.082,.182,2.647,.189,STONE,"jamb")
                elif role=="core" and nx>0 and not j:
                    entry(f,.227*a,1.45,base,1.191,"#877867")
            if number==A:
                if nz>0:
                    if role=="loggia":
                        terrace(f,0,y,a-.101,min(.15*d,2.079),IRON,False,True)
                    else:
                        for side in (-1,1):
                            v=side*.311*a
                            f(v,y,.016,a*.255,.871,.052,"#b3978e","panel")
                            win(side*.311,.243,1.441,.874,.022)
                elif nx:
                    if a<d*.65:continue
                    if j:
                        f(0,y-.012,.468,a-.269,pitch,1.013,color,"oriel")
                        if nx>0:win(.028,.171,1.26,.842,.963)
                    elif nx>0:win(0,.172)
                    else:win(.196,.104,.68,1.529)
                elif role=="center":
                    for i in (-1,1):win(i*.257,.288)
                else:win(0,.419)
            elif number==COTTAGE:
                if nx:
                    if a<d*.51:continue
                    if nx<0:
                        if j:terrace(f,0,y,min(4.398,a*.461),1.314,"#9c7d67",False,False)
                        for i in (-1,1):win(i*.369,.148)
                    else:
                        for i in (-1,1):win(i*.245,.153)
                elif role=="hall":
                    if nz<0 or j:win(0,.28,1.692,.626)
                else:win(.022,.476)
            elif number==C:
                if nz>0:
                    if role=="north":continue
                    if role=="loggia":
                        terrace(f,0,y,a-.076,min(.166*d,2.156),color,False,j==0)
                        if not j:
                            f(.427*a,y,.152*d,.311,pitch,.362,"#897158","pier")
                    elif role=="door":win(-.18,.317)
                    else:win(-.082,.534)
                elif nx:
                    if a<d*.579:continue
                    win(-.206,.128,1.096,1.021)
                    if nx>0:win(.267,.203)
                elif a>2.42:win(0,.399)
            elif number==D4:
                if nz<0:
                    if role=="service":
                        if j:win(.143,.301,.987,1.126)
                        else:
                            f(0,y,.038,a-.047,pitch,.128,"#a7a293","panel")
                            win(-.1,.238,.884,.937,.1)
                    elif j:win(.042,.514,1.202,.932)
                    else:f(0,y+.757,.031,a*.618,1.486,.122,"#a39c8b","infill")
                elif nx:
                    if a<d*.57:continue
                    for i in (-1,1):win(.336*i,.151,1.263,.911)
                elif role!="service" or j:win(0,.422)
            elif number==P18:
                if role=="return":continue
                if nz:
                    u=.057*nz*w-mid*nz
                    glazing(f,u,y+.796,1.04,1.234,"#625046",bars=0,split=0)
                    glazing(f,u-1.388*nz,y+1.101,.713,.902,"#625046",bars=0,split=0)
                    if nz>0:win(.311,.132,1.057,.94)
                elif nx>0:
                    if a<.55*d:continue
                    if j and j<levels-1:
                        terrace(f,0,y,a-.148,min(d*.122,1.884),"#805744",False,True)
                        for i in (-1,1):win(.361*i,.157,1.74,.511)
                    elif not j:
                        for i in (-1,1):win(.339*i,.136)
                elif j<levels-1:
                    for i in (-1,0,1):win(.333*i,.145)
            elif number==P13:
                if nz>0:
                    if role=="end":
                        if not j:win(.054,.288,.964,.943)
                    elif j:terrace(f,0,y,a-.078,min(d*.155,1.874),"#574d40",False,True)
                    else:win(-.095,.591,1.051,1.129)
                elif nx>0:
                    if a<d*.452:continue
                    terrace(f,-.217*a,y,a*.497,1.453,"#d1c7b9",False,False)
                    if j:win(.316,.139)
                elif nx:
                    if a>d*.562:
                        for i in (-1,1):win(.221*i,.157)
                else:win(0,.414)
            elif number==P14:
                if role=="west":
                    if nx:win(0,.351,1.117,.931)
                elif nz<0:
                    if not j:win(.166,.175)
                elif nx>0:
                    for i in (-1,1):win(.328*i,.113)
                elif nx<0:
                    if a>3:win(0,.303,1.214,.908)
                else:
                    for i in (-1,1):win(.221*i,.222)
            elif role=="core":
                if nz<0:
                    for i in (-1,1):win(.237*i,.259,1.263,.917)
                elif nx and a>3:win(-.195,.168,.961,1.128)
            elif role=="shed":
                if nz>0:
                    for i in (-1,1):
                        f(.248*i*a,y,.027,.449*a,2.217,.092,"#9a9c92","shutter")
                elif nx:win(0,.558,.464,1.632)
    def quad(A,B,C,D,tint):
        for p in (A,B,C,A,C,D):mesh["xyz"].extend(p)
        mesh["colors"].extend([tint,tint])
    def gable(x,z,width,depth,rise,tint,across=False,over=.693,lip=.0):
        # Solid gables inside the facade plane, sheet metal eaves beyond.
        if not across:width,depth=depth,width
        for sign in (-1,1):
            run=width*.5
            hh=top+.282+rise+(lip if sign>0 else 0)
            def q(a,v,y):
                return (x+sign*a,y,z+sign*v) if across else (x-sign*v,y,z+sign*a)
            def slope(a,v):return q(a,v,hh-(hh-top-.289)*a/run)
            for outside in (False,True):
                extent=run+over if outside else run
                half=depth*.5+over*.83 if outside else depth*.5
                t=tint if outside else color
                A,B,C,D=[slope(a,v) for a,v in [(0,-half),(0,half),(extent,half),(extent,-half)]]
                if stage>=5 and not outside:
                    A,B,C,D=[(a,b-.102,c) for a,b,c in (A,B,C,D)]
                E,F,G,H=[q(a,v,point[1]-.172 if outside else top+.063) for (a,v),point in zip([(0,-half),(0,half),(extent,half),(extent,-half)],(A,B,C,D))]
                quad(A,B,C,D,t)
                quad(E,H,G,F,t)
                for edge in ((A,E,F,B),(B,F,G,C),(C,G,H,D),(D,H,E,A)):
                    quad(*edge,"#554339" if outside else t)
        box(x,top+.251+rise+lip,z,.163 if across else depth+over*1.67,.091,depth+over*1.67 if across else .163,cap,"ridge")
    def finalize():
        if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
        return rows
    def hip(x,z,a,h,b,rise,tint,axis=False):
        if axis:a,b=b,a
        # Four joined slopes spanning a low, horizontal ridge.
        def tri(A,B,C):
            for point in (A,B,C):mesh["xyz"].extend(point)
            mesh["colors"].append(tint)
        run=max(a*.046,a*.5-b*.438)
        start=len(mesh["xyz"])
        y=h+.144
        L,R=x-a/2,x+a/2
        B,F=z-b/2,z+b/2
        p,q=(x-run,h+rise,z),(x+run,h+rise,z)
        quad(p,(L,y,F),(R,y,F),q,tint)
        quad(q,(R,y,B),(L,y,B),p,tint)
        tri((L,y,F),p,(L,y,B))
        tri((R,y,B),q,(R,y,F))
        if axis:
            for m in range(start,len(mesh["xyz"]),3):
                u,v=mesh["xyz"][m]-x,mesh["xyz"][m+2]-z
                mesh["xyz"][m],mesh["xyz"][m+2]=x+v,z-u
        box(x,h-.087,z,b if axis else a,.228,a if axis else b,"#685448","fascia")
        box(x,h+rise-.063,z,.139 if axis else 2*run,.137,2*run if axis else .139,tint,"ridge")


    def crown():
        def flue(u,v,rise,size=.452):
            box(u,top+.142,v,size,rise,size,"#93897e","flue")
            box(u,top+.117+rise,v,size+.142,.112,size+.159,IRON,"cap")
        if number==PLOT:
            if role=="core":
                hip(x,z,b+.466,top,e+.639,1.31,"#ae7055")
                flue(x-.816,z-.338,1.908)
            else:
                tone="#9c9993" if role=="lean" else "#b8b8b4"
                box(x,top+.121,z,b+.214,.175,e+.374,tone,"roof")
                count=round(b/.658)
                for i in range(count):
                    box(x+b*((i+.5)/count-.5),top+.284,z,.056,.058,e+.385,STONE,"seam")
        elif k==0:
            if number==A:
                gable(0,.026*d,.986*w,.914*d,2.218,"#926254",False,.617,.171)
                for i in (-1,1):
                    flue(w*i*.146,d*.078,2.793)
                    flue(w*i*.37,-.148*d,2.191,.349)
                    f=face(.493*w*i,.026*d,i,0)
                    if stage>=5:f(0,top-.037,-.139,1.431,1.429,.269,color,"attic jamb")
                    pane(f,0,top+.212,1.208,1.038)
            elif number==COTTAGE:
                gable(0,0,.898*w,.931*d,2.421,"#a76d52",True,.661)
                for side in (-1,1):
                    flue(-.235*w,side*d*.269,2.119)
                box(-w*.261,top+.099,-.145*d,.317*w,2.031,2.413,"#d4c3a9","dormer")
                box(-w*.261,top+2.118,-.145*d,.319*w+.36,.161,2.675,"#735450","roof")
                pane(face(-w*.4195,-.145*d,-1,0),0,top+.716,1.626,1.209)
            elif number==C:
                hip(-w*.018,-.003*d,w*1.019,top,d*.995,2.082,"#b4795c")
                hip(.319*w,-.227*d,.343*w,top+.036,.731*d,1.831,"#a96a4c",True)
                flue(-w*.318,-d*.219,1.778)
            elif number==D4:
                hip(0,-.013*d,1.013*w,top,d*1.044,1.714,"#a66e52")
                for i in (-1,1):flue(i*w*.078,d*(i*.136-.071),2.066,.481)
            elif number==P18:
                rise=w*.256 if stage<5 else 2.973
                if stage>=5:
                    box(w*.382,top-.109,d*.063,w*.121,.198,d*.759,color,"soffit")
                gable(0,0,.912*w,.891*d,rise,"#a46441",True,.818)
                for i in (-1,1):
                    box(i*w*.289,top+.088,-.134*d,.335*w,2.445,2.817,"#a89175","dormer")
                    box(i*w*.289,top+2.482,-.134*d,.335*w+.309,.173,3.151,"#714837","roof")
                    pane(face(i*w*.4565,-.134*d,i,0),0,top+.621,2.132,1.516)
                flue(-.153*w,d*.113,rise+.261)
            elif number==P13:
                gable(.017*w,0,w*.914,d*.957,1.764,"#946251",False,.561)
                flue(-.298*w,-.226*d,1.659)
                flue(.307*w,.154*d,1.634)
            elif number==P14:
                hip(0,0,.969*w,top,d*.967,2.163,"#ac7056",True)
                for i in (-1,1):
                    flue(-.101*w,i*d*.192,2.393)
                    hip(-w*.417,i*d*.212,.318*w,top+.041,d*.166,.578,"#874e3c")
    h=n*P
    color={A:"#cfcaca",COTTAGE:"#c6ac8a",C:"#d59b7a",D4:"#c1af8f",P18:"#ece5d2",P13:"#f0e9de",P14:"#cdc2b0",PLOT:"#d6c6b5"}[number]
    cap={A:"#64524d",COTTAGE:"#995845",C:"#815541",D4:"#8c553c",P18:"#95573c",P13:"#776051",P14:"#885343",PLOT:"#9c725e"}[number]
    if stage>=2:
        base={A:1.381,COTTAGE:.716,C:1.511,D4:.626,P18:.969,P13:.796,P14:.854,PLOT:.201}[number]
        pitch={A:3.041,COTTAGE:2.783,C:3.043,D4:2.934,P18:2.786,P13:3.036,P14:2.915,PLOT:2.797}[number]
        ground=pitch
        def bottom(j):
            return base if j==0 else base+ground+pitch*(j-1)
        total=bottom(n)
        pieces=[]
        def part(l,r,back,front,tint,role):
            assert l<r and back<front
            pieces.append((l*w,r*w,back*d,front*d,tint,role))
        if number==A:
            part(-.431,-.201,-.417,.329,"#b6ada2","loggia")
            part(-.201,.202,-.421,.472,color,"center")
            part(.202,.434,-.417,.329,"#c0b9ad","loggia")
        elif number==COTTAGE:
            part(-.438,-.234,-.432,.338,"#b59a83","end")
            part(-.234,.076,-.424,.456,color,"hall")
            part(.076,.431,-.432,.442,"#d4ad8c","end")
        elif number==C:
            part(-.513,-.203,-.419,.305,color,"door")
            part(-.203,.048,-.346,.451,color,"stair")
            part(.048,.273,-.346,.299,"#c68b67","loggia")
            part(.273,.477,-.538,.458,color,"end")
            part(.091,.273,-.538,-.346,color,"north")
        elif number==D4:
            part(-.457,-.101,-.446,.429,color,"west")
            part(-.101,.132,-.489,.364,"#b9ad94","service")
            part(.132,.454,-.446,.429,color,"east")
        elif number==P18:
            part(-.449,.324,-.442,.441,color,"house")
            part(.324,.434,-.439,-.294,color,"return")
        elif number==P13:
            part(-.424,.013,-.471,.309,"#e3dbca","porch")
            part(.013,.359,-.471,.464,color,"end")
        elif number==P14:
            part(-.437,.431,-.461,.463,color,"house")
            for x in (-.287,.142):
                part(-.541,-.437,x,x+.148,"#c7b9a2","west")
        else:
            part(-.466,-.218,-.491,.104,"#bdb3a6","lean")
            part(-.218,.198,-.491,.104,color,"core")
            part(-.117,.531,.104,.496,"#c4c0af","shed")
        def exposed(i,nx,nz):
            l,r,B,F,_,_=pieces[i]
            side=nx or nz
            lo,hi,border=(B,F,r if nx>0 else l) if nx else (l,r,F if nz>0 else B)
            spans=[(lo,hi)]
            for j,(L,R,Y,Z,_,_) in enumerate(pieces):
                if i==j:continue
                a,c,edge=(Y,Z,L if nx>0 else R) if nx else (L,R,Y if nz>0 else Z)
                if abs(border-edge)>.0001:continue
                spans=[(v,t) for u,q in spans for v,t in ((u,min(a,q)),(max(u,c),q)) if v+.001<t]
            for l,r in spans:
                mid=(l+r)/2
                f=face(border,mid,nx,0) if nx else face(mid,border,0,nz)
                yield f,r-l,mid
        for k,(l,r,B,F,tint,role) in enumerate(pieces):
            x=(l+r)/2
            z=(B+F)/2
            b,e=r-l,F-B
            levels=1 if role in ("lean","shed") else n
            top=bottom(levels)- (1.581 if number==P18 and stage>=5 else .374 if role=="lean" else .19 if role=="shed" else .584 if number==P18 else 0)
            box(x,0,z,b,base,e,STONE,"plinth")
            box(x,base,z,b,top-base,e,tint)
            box(x,top,z,b,.163,e,cap,"roof")
            if stage>=4:crown()
            for nx,nz in ((0,1),(0,-1),(-1,0),(1,0)):
                for f,span,mid in exposed(k,nx,nz):
                    if span<1.6:continue
                    if stage>=3:
                        facade(f,span,mid,nx,nz)
                        continue
                    cells=max(1,round(span/3.233))
                    unit=span/cells
                    for j in range(levels):
                        for i in range(cells):pane(f,(i+.5-cells/2)*unit,bottom(j)+.597,min(1.698,unit*.544))
        return finalize() if stage>=4 else rows
    box(0,0,0,w,h,d,color)
    box(0,h,0,w+.25,.22,d+.25,cap,"roof")
    for nx,nz,size in [(0,1,w),(0,-1,w),(1,0,d),(-1,0,d)]:
        f=face(nx*w/2,nz*d/2,nx,nz)
        count=max(2,round(size/3))
        for i in range(count):
            u=(i+.5-count/2)*size/count
            for j in range(n):
                y=P*j
                pane(f,u,y+.75,size/count*.71,1.66)
    return rows
