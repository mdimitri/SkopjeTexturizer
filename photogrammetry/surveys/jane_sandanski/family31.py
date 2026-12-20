"""Two independent Jane neighbourhood studies. Positive Z faces west on the church."""
import math

CHURCH,COURT=488874782,127328367
PLANS={CHURCH:("osm_488874782",8.44,11.86,4,91.03),
       COURT:("osm_127328367",31.6,30.4,4,217.69)}
LABELS={CHURCH:"Saint Nicholas Church",COURT:"Jane Sandanski 43 / osm_127328367 / inferred"}
VIEWS={CHURCH:[0,1,3],COURT:[0,1,2]}
EXTRA_VIEWS={COURT:[("osm_38003211",18),("osm_127328366",2),("osm_38003211",1)]}
IVORY,PLASTER,STONE,STEEL,GLASS="#f0ebdc","#e6e2d9","#b7aa92","#594842","#667782"
TILE,RUST,BAND="#af5f49","#934f40","#783e34"
P=2.9

def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w=W if width is None else width
    d=D if depth is None else depth
    n=N if levels is None else levels
    church=number==CHURCH
    if not ((7<=w<=17 and 10<=d<=26 and 3<=n<=7 if church else
             22<=w<=68 and 20<=d<=65 and 3<=n<=15) and int(n)==n
            and 0<=changes<=4 and stage in range(1,6)):
        raise ValueError("outside family 31 limits")
    rows=[]
    mesh=dict(xyz=[],colors=[])
    n=int(n)
    height=.421+P*n
    def box(x,y,z,a,b,c,col,tag="wall",finish=None):
        assert min(a,b,c)>0,(a,b,c,tag)
        row=[round(v,5) for v in (x,y+b/2,z,a,b,c)]+[col,tag,0,0,0]
        if finish:row.append({"finish":finish})
        rows.append(row)
    def face(x,z,nx,nz):
        def f(u,y,t,a,b,c,col,tag="wall",finish=None):
            box(x+u*nz+t*nx,y,z-u*nx+t*nz,a if nz else c,b,c if nz else a,col,tag,finish)
        return f
    def window(f,u,y,a,b=1.56,t=0):
        f(u,y-.04,t+.053,a+.148,b+.106,.13,IVORY,"frame")
        f(u,y,t+.122,a,b,.059,GLASS,"pane","clear")
        f(u,y,t+.157,.052,b,.066,IVORY,"mullion")
    def tri(a,b,c,paint):
        for p in (a,b,c):mesh["xyz"].extend(p)
        mesh["colors"].append(paint)

    def quad(a,b,c,d,paint):
        tri(a,b,c,paint)
        tri(a,c,d,paint)

    def gable(x,z0,z1,span,y,rise,paint,wall):
        # Long ridge along Z. Gable end at z1 faces west.
        a,b=x-span/2,x+span/2
        for lo,hi,p,q in ((a,x,y,y+rise),(x,b,y+rise,y)):
            quad((lo,p,z0),(lo,p,z1),(hi,q,z1),(hi,q,z0),paint)
        tri((a,y,z1),(b,y,z1),(x,y+rise,z1),wall)
        tri((b,y,z0),(a,y,z0),(x,y+rise,z0),wall)
        box(x,y-.127,(z0+z1)/2,span,.132,z1-z0,IVORY,"eave")
        box(x,y+rise-.062,(z0+z1)/2,.14,.123,z1-z0+.12,paint,"ridge")

    def drum(x,z,y,bottom,top,rise,paint,count=8):
        # Radii are to the middle of the flat faces.
        def point(i,r,h):
            angle=(2*i-1)*math.pi/count
            radius=r/math.cos(math.pi/count)
            return (x+radius*math.sin(angle),h,z+radius*math.cos(angle))
        for i in range(count):
            a,b=point(i,bottom,y),point(i+1,bottom,y)
            c,e=point(i+1,top,y+rise),point(i,top,y+rise)
            quad(a,b,c,e,paint)
            tri((x,y+rise,z),e,c,paint)
            tri((x,y,z),b,a,paint)


    def arch(x,z,y,r,t,depth,paint,angle=0,top=None,spandrel=IVORY):
        # Local U runs across opening, T is positive outward.
        co,si=math.cos(angle),math.sin(angle)
        def p(u,v,d):return (x+u*co+d*si,v,z-u*si+d*co)
        def point(i,r,h):
            a=math.pi*i/16
            return p(r*math.cos(a),y+r*math.sin(a),h)
        for i in range(16):
            j=i+1
            a,b,c,e=(point(k,s,0) for k,s in [(i,r),(i,r+t),(j,r+t),(j,r)])
            A,B,C,E=(point(k,s,-depth) for k,s in [(i,r),(i,r+t),(j,r+t),(j,r)])
            quad(a,b,c,e,paint)
            quad(E,C,B,A,paint)
            quad(a,e,E,A,paint)
            quad(b,B,C,c,paint)
            if top:
                L,R=(p((r+t)*math.cos(math.pi*k/16),top,0) for k in (i,j))
                quad(b,L,R,c,spandrel)
                L,R=(p((r+t)*math.cos(math.pi*k/16),top,-depth) for k in (i,j))
                quad(C,R,L,B,spandrel)
        for i,j in ((0,1),(16,-1)):
            a,b=point(i,r,0),point(i,r+t,0)
            A,B=point(i,r,-depth),point(i,r+t,-depth)
            if j<0:a,b,A,B=b,a,B,A
            quad(a,A,B,b,paint)

    def arcade(h,bc,br,cen):
        crown="#524532"
        step=.896*w/3
        r=min(step*.41,.257*h)
        for k in (-1,0,1):
            top=.85*h
            arch(step*k,.46*d+.2651,top-r-.154,r,.133,.53,RUST if k else STONE,top=top)
        for a in (-1,-1/3,1/3,1):
            x=a*.448*w
            thickness=max(.46,step-2*r+.014)
            box(x,.159,.46*d,thickness,.85*h-.159,.531,IVORY if abs(a)==1 else STONE,"pier")
            box(x,.85*h-r-.254,.46*d,thickness+.117,.134,.645,IVORY,"impost")
        box(0,h,bc,2*br,h*.34,2*br,STONE,"tower")
        box(0,h*1.319,bc,2*br+.281,.047*h,2*br+.281,RUST,"cornice")
        r=min(.685*br,.273*h)
        for side in (-1,1):
            for end in (-1,1):
                box(side*(br+r)/2,h*1.34,bc+end*(br+r)/2,br-r,.494*h,br-r,STONE,"pier")
        for i in range(4):
            angle=i*math.pi/2
            arch(math.sin(angle)*br,bc+math.cos(angle)*br,h*1.83-.143-r,
                 r,.111,br-r,STONE,angle,h*1.83,STONE)
        box(0,h*1.785,bc,.137,h*.05,br*2,STEEL,"beam")
        drum(0,bc,h*1.48,r*.57,r*.31,h*.132,crown,24)
        drum(0,bc,h*1.612,r*.31,.065,.185*h,crown,24)
        drum(0,bc,h*1.461,r*.631,r*.57,.019*h,crown,24)
        for center,tip in ((bc,1.939*h),(cen,1.874*h)):
            box(0,tip-.075,center,.069,.94,.069,crown,"finial")
            box(0,tip+.549,center,.65,.071,.071,crown,"finial")
            box(0,tip+.55,center,.071,.069,.65,crown,"finial")

    def hip(l,r,a,b,k,g):
        x,z=(l+r)/2,(a+b)/2
        roof=(("#d9d4c3","#ad6357","#998e81","#a39a91","#85918a"),
              ("#bb8d71","#ccc4b6","#888b90"))[g][k]
        y=height+.183
        ridge=a+(b-a)*(.47 if k%2 else .535)
        peak=y+min(2.48,(b-a)*(.078 if g else .107))
        bevel=min((r-l)*.29,1.92)
        A,B,C,D=(l,y,a),(l,y,b),(r,y,b),(r,y,a)
        L,R=(l+bevel,peak,ridge),(r-bevel,peak,ridge)
        tri(A,B,L,roof)
        tri(C,D,R,roof)
        quad(B,C,R,L,roof)
        if stage>=5 and (g,k) in ((0,1),(0,4),(1,1)):
            def halfway(a,b):return tuple((u+v)*.5 for u,v in zip(a,b))
            left,right=halfway(A,L),halfway(D,R)
            quad(D,A,left,right,("#cec5b4" if k==1 else "#79928e"))
            quad(right,left,L,R,("#9b887b" if g else "#a67f70" if k==4 else roof))
        else:quad(D,A,L,R,roof)
        box(x,height,z,r-l,.183,b-a,STEEL,"eave")
        box(x,peak-.039,ridge,r-l-2*bevel+.135,.094,.115,roof,"ridge")
        if (g,k) not in ((0,0),(1,2)):
            u=x+(-1 if k%2 else 1)*.067*(r-l)
            box(u,y,ridge+.767,.46,peak-y+.69,.55,STONE,"vent")
            box(u,peak+.657,ridge+.767,.563,.132,.649,STEEL,"vent_cap")

    def lights(h,cen,radius,apse):
        # The white drum has eight facets, each with a terracotta hood
        # and a stack of three round lights in the white infill.
        def stack(z,r,ang,bottom,top):
            co,si=math.cos(ang),math.sin(ang)
            width=min(.26*r,.178*(top-bottom))
            arch(si*(r+.069),z+co*(r+.069),top-width,width,.104,.082,RUST,ang)
            def p(u,y,t):return ((r+t)*si+u*co,y,z+(r+t)*co-u*si)
            for s in (-1,1):
                u=width*s
                v=u+.103*s
                b=top-width
                quad(p(u,bottom,.068),p(v,bottom,.068),p(v,b,.068),p(u,b,.068),RUST)
                for t in (u,v):
                    quad(p(t,bottom,0),p(t,bottom,.068),p(t,b,.068),p(t,b,0),RUST)
            size=min(width*.52,(top-bottom)*.104)
            for k in range(3):
                y=top-width-k*min((top-bottom)*.281,width*1.72)
                def lens(i,rad):
                    a=i*math.pi/12
                    return p(rad*math.cos(a),y+rad*math.sin(a),.018)
                for j in range(24):
                    a,b=lens(j,size),lens(j+1,size)
                    tri(p(0,y,.018),a,b,"#39464e")
                    quad(a,lens(j,size+.039),lens(j+1,size+.039),b,STEEL)
        for k in range(8):
            stack(cen,radius,k*math.pi/4,1.255*h,1.664*h)
        stack(-.342*d,apse,math.pi,.156,.68*h)
        for s in (-1,1):
            side=face(s*w*.3745,0,s,0)
            for k in (-1,0,1):
                u=(k*.172+.066)*d*s
                window(side,u,.857,.564,h*.439)
                top=.857+h*.439
                arch(s*(w*.3745+.132),-s*u,top,.353,.128,.145,RUST,s*math.pi/2)
                for j in (-1,1):
                    side(u+j*.417,.167,.063,.13,top-.167,.13,RUST,"reveal")

    def mouldings(h,bc,br,cen,radius,apse):
        # Eaves on three distinct plans, with stepped drip courses.
        for center,r,tip,count in ((cen,radius,1.707,8),(bc,br,1.83,4),(-.342*d,apse,.801,8)):
            drum(0,center,h*tip-.138,r+.055,r+.151,.136,BAND,count)
            drum(0,center,h*tip-.21,r+.032,r+.053,.076,STONE,count)
        drum(0,cen,1.206*h,radius+.081,radius+.081,.112,RUST)
        drum(0,-.342*d,0,apse+.033,apse+.033,.167,STONE)
        box(0,0,-.066*d,w*.749+.099,.17,d*.562+.099,STONE,"plinth")
        for i in range(1,7):
            box(0,h*(1.105+i*.03),bc,2*br+.024,.022,2*br+.024,"#d1c2a8","course")
        for s in (-1,1):
            # Centre portal in stone. Side portals retain white legs.
            x=s*.448*w/3
            thick=max(.46,.896*w/3-2*min(.896*w/3*.41,.257*h)+.014)
            for i in range(1,10):
                box(x,.183+h*.057*i,.46*d,thick+.019,.022,.554,"#d6c6ab","course")
            box(x,.17,.46*d,thick+.11,.183,.627,STONE,"base")
            side=face(s*.3745*w,0,s,0)
            side(.066*d,h-.256,.072,d*.58,.141,.184,RUST,"frieze")
        f=face(0,.215*d,0,1)
        for s in (-1,1):
            f(s*.384,.209,.151,.748,2.218,.085,"#815337","leaf")
            for y in (.318,1.434):
                f(s*.384,y,.201,.589,.877,.052,"#66432e","panel")
            f(s*.093,1.068,.252,.051,.365,.13,"#bca373","pull")
            f(s*.869,.164,.134,.159,2.409,.281,STONE,"jamb")
        arch(0,.215*d+.27,2.541,.794,.151,.273,STONE)
        f(0,2.498,.136,1.593,.142,.275,RUST,"lintel")

    def sanctuary():
        h=4.75*(n/4)
        cen=-.083*d
        radius=min(.199*w,.156*d)
        apse=min(w*.193,d*.148)
        box(0,0,-.066*d,w*.749,h,.562*d,IVORY)
        gable(0,-.358*d,.244*d,.79*w,h, .275*h,TILE,IVORY)
        drum(0,-.342*d,0,apse,apse,h*.801,IVORY)
        drum(0,-.342*d,h*.801,apse+.14,.042,h*.132,TILE)
        drum(0,cen,1.04*h,radius,radius,.677*h,IVORY)
        drum(0,cen,1.707*h,radius+.18,.038,.157*h,TILE)
        # Porch deck, outer piers and bell stage.
        box(0,0,.358*d,w,.185,.284*d,STONE,"deck")
        for a in ((-1,-1/3,1/3,1) if stage<3 else ()):
            box(a*w*.448,.154,d*.46,.46,.704*h,.53,STONE if abs(a)<1 else IVORY,"pier")
        gable(0,.204*d,.51*d,w,.85*h,.28*h,TILE,IVORY)
        bc=.353*d
        br=min(.129*w,.105*d)
        if stage>=3:arcade(h,bc,br,cen)
        else:box(0,h,bc,2*br,h*.83,2*br,STONE,"tower")
        drum(0,bc,h*1.83,br+.16,.035,.109*h,TILE,4)
        f=face(0,.215*d,0,1)
        f(0,.159,.05,1.58,2.38,.175,STEEL,"door")
        if stage>=5:mouldings(h,bc,br,cen,radius,apse)
        if stage>=4:return lights(h,cen,radius,apse)
        for s in (-1,1):
            side=face(s*w*.3745,0,s,0)
            for k in (-1,0,1):window(side,(k*.172+.066)*d*s,.856,.77,h*.474)

    def porch(f,u,span):
        wide=min(2.34,span-.233)
        f(u,.026,.097,wide,2.695,.219,STEEL,"portal")
        f(u,.132,.209,wide-.262,2.268,.079,GLASS,"pane","clear")
        f(u,.103,.25,.085,2.322,.081,IVORY,"mullion")
        f(u,2.579,.638,wide+.21,.159,1.303,STONE,"canopy")
        f(u,0,.659,wide+.186,.131,1.358,STONE,"step")

        if stage>=5:
            f(u,2.675,.648,wide+.221,.091,1.343,STEEL,"canopy edge")
            for s in (-1,1):
                f(u+s*.141,1.041,.296,.046,.446,.113,STEEL,"pull")
                f(u+s*(wide/2-.078),.121,.131,.148,2.47,.289,STONE,"jamb")
            f(u,2.213,.257,wide-.159,.07,.092,IVORY,"transom")

    def balcony(f,u,y,span,key):
        f(u,y+.297,.503,span,.161,1.146,IVORY,"slab")
        f(u,y+.45,.133,span*.701,2.231,.299,STEEL,"frame")
        f(u,y+.526,.278,span*.635,2.041,.079,GLASS,"pane","clear")
        f(u,y+.48,.326,.065,2.208,.067,IVORY,"mullion")
        f(u,y+.454,1.015,span,.61,.112,"#ad876c","solid guard")
        f(u,y+1.414,1.015,span,.076,.087,STEEL,"rail")
        for s in (-1,1):
            f(u+s*(span/2-.056),y+.45,.511,.11,1.013,1.044,IVORY,"side guard")

        if stage>=5:
            for j in range(1,6):
                f(u+span*(j/6-.5),y+1.052,1.015,.034,.392,.05,STEEL,"picket")
            if key%11<changes:
                f(u,y+1.48,.962,span,1.629,.093,"#839498","pane","clear")
                for i in (-1.5,-.5,.5,1.5):
                    f(u+i*(span-.067)/3,y+1.458,1.017,.047,1.65,.083,IVORY,"screen joint")
                f(u,y+3.066,.514,span,.132,1.085,IVORY,"visor")
                for s in (-1,1):
                    f(u+s*(span/2-.05),y+1.445,.488,.083,1.657,.976,GLASS,"screen")
            elif key%7<changes:
                f(u,y+2.486,.424,span*.811,.244,.858,"#ad8360","awning")
                f(u,y+2.397,.825,span*.811,.182,.097,"#eadfc3","valance")

    def wings():
        # Local plan in fractions of the envelope. Split at the elbow.
        cut=.097*d
        back=[(-.415,-.242,-.356,cut),(-.242,.041,-.408,cut),
              (.041,.298,-.397,cut),(.298,.411,-.397,.084*d),(.411,.585,-.344,.067*d)]
        front=[(-.415,-.236,cut,.328),(-.236,-.106,cut,.56),(-.106,.041,cut,.592)]
        groups=[[(l*w,r*w,a*d,b) for l,r,a,b in back],[(l*w,r*w,a,b*d) for l,r,a,b in front]]
        def elevation(f,span,k):
            bays=max(1,round(span/3.08))
            for j in range(bays):
                u=span*((j+.5)/bays-.5)
                bay=span/bays
                stair=stage>=4 and k in (1,6,8) and j==bays//2
                terrace=stage>=4 and k in (0,2,4,5,7,9,17,29) and j%2==int(k==7) and bay>2.31
                for i in range(n):
                    if stair:
                        if i==0:porch(f,u,bay)
                        else:
                            f(u,i*P,.06,bay-.098,P,.142,STONE,"shaft")
                            window(f,u,i*P+.361,min(1.206,bay*.584),1.96,.14)
                        continue
                    if terrace and i:
                        balcony(f,u,i*P,min(3.21,bay-.162),k*13+j*3+i*5)
                        continue
                    width=min(1.81,span/bays*.67)
                    window(f,u,1.287+i*P,width)
                    if stage>=5:
                        f(u,1.183+i*P,.104,width+.225,.101,.251,IVORY,"sill")
                        if (i*3+j*2+k)%9<changes:
                            f(u,2.815+i*P,.141,width+.143,.14,.302,STONE,"roller")
                            f(u,2.443+i*P,.217,width,.402,.067,"#b8b2a1","blind")
        for g,group in enumerate(groups):
            for k,(l,r,a,b) in enumerate(group):
                x=(l+r)/2
                z=(a+b)/2
                box(x,0,z,r-l,height,b-a,PLASTER)
                if stage>=5:
                    box(x,.002,z,r-l+.051,.538,b-a+.047,"#aa9d89","plinth")
                if stage>=3:hip(l,r,a,b,k,g)
                else:box(x,height,z,r-l,.196,b-a,"#ada79b","roof")
                if not g:elevation(face(x,a,0,-1),r-l,k)
                if g or k>=2:elevation(face(x,b,0,1),r-l,k+5)
                for s,t in ((-1,l),(1,r)):
                    j=k+s
                    start=group[j][3] if 0<=j<len(group) else a
                    if b-start>2.66:
                        elevation(face(t,(b+start)/2,s,0),b-start,10+g*20+2*k+s)

    def chapel():
        h=4.75*(n/4)
        box(0,0,0,w,h,d,IVORY)
        box(0,h,0,w+.18,.36,d+.177,TILE,"eave")
        box(0,h+.34,0,w*.51,h*.68,d*.36,PLASTER,"drum")
        box(0,h*1.68+.34,0,w*.54,.259,d*.38,TILE,"cap")
        f=face(0,d/2,0,1)
        f(0,0,.07,1.58,2.38,.175,STEEL,"door")
        for s in (-1,1):
            side=face(s*w/2,0,s,0)
            for k in (-1,0,1):window(side,k*d*.27,.856,.77,h*.474)

    def apartments():
        for l,r,z0,z1 in ((-.415,.041,-.408,.592),(.041,.585,-.408,.097)):
            x=w*(l+r)/2
            span=w*(r-l)
            box(x,0,d*(z0+z1)/2,span,height,d*(z1-z0),PLASTER)
            box(x,height,d*(z0+z1)/2,span,.233,d*(z1-z0)+.318,"#aca69a","roof")
            count=max(1,round(span/3.46))
            for s in (-1,1):
                f=face(x,d*(z1 if s>0 else z0),0,s)
                for j in range(count):
                    u=span*((j+.5)/count-.5)
                    for i in range(n):window(f,u,1.293+i*P,1.68)
    if stage>=2:
        if church:sanctuary()
        else:wings()
    elif church:chapel()
    else:apartments()
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,PLASTER,"roofMesh",0,0,0,mesh])
    return rows

def closeups(number,w,d,n):
    if number==CHURCH:
        return [[0,2.1,d*.5+8,0,4,38],[7.8,7.36,9.3,-41,3,44],
                [9,16,12,-36,-33,45],[-7,12,-11,147,-21,49]]
    return [[-.195*w,2.11,d*.575+10,0,2,41],[.36*w,7.73,.54*d,-8,0,41],
            [18,31,16,-42,-37,49],[-12,26,-18,155,-35,53]]
