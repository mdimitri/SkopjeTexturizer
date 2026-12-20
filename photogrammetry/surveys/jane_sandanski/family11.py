"""Sandanski 107 and 77. Two towers per footprint, +Z boulevard, metres."""
PLANS={107:("osm_1545139495",73.35,22.35,11,35.8),
       77:("osm_1545139494",76.95,23.85,11,37.45)}
VIEWS={107:[2,18,17],77:[1,13,9]}

IVORY="#e7e5d8"
BRICK="#955544"
TRIM="#f3f0e2"
STEEL="#514c47"
GLASS="#637585"


def build(number,width=None,depth=None,levels=None,changes=2,stage=4):
    _,W,D,N,_=PLANS[number]
    w=W if width is None else width
    d=D if depth is None else depth
    n=N if levels is None else levels
    if not (48<=w<=140 and 16<=d<=36 and 5<=n<=25 and 0<=changes<=4 and stage in range(6)):
        raise ValueError("outside twin tower recipe")
    rows=[]
    mesh=dict(xyz=[],colors=[])
    pitch=2.86
    h=pitch*n+.34
    m=max(3,round(n*.55))
    low=pitch*m+.34
    tw=min(27,w*.335)
    gap=w-2*tw
    a=tw/2
    b=d/2

    def box(x,y,z,l,h,t,col=IVORY,role="wall",finish=None):
        assert min(l,h,t)>0,(l,h,t)
        r=[round(p,5) for p in (x,y+h/2,z,l,h,t)]+[col,role,0,0,0]
        if finish:r.append({"finish":finish})
        rows.append(r)

    def facing(x,z,nx,nz):
        def f(u,y,v,l,h,t,col=IVORY,role="wall",finish=None):
            box(x+u*nz+v*nx,y,z-u*nx+v*nz,l if nz else t,h,t if nz else l,col,role,finish)
        return f

    def glass(f,u,y,l=1.6,r=1.43,v=0):
        f(u,y-.065,v+.04,l+.13,r+.13,.105,TRIM,"frame")
        col=GLASS
        if stage==5:
            col=("#526068","#728491","#596873","#758186")[(int(y/pitch)*7+number+round(l*5))%4]
            f(u,y-.112,v+.108,l+.22,.066,.23,TRIM,"sill")
        f(u,y,v+.11,l,r,.06,col,"pane","clear")
        f(u,y,v+.15,.069,r,.065,TRIM,"frame")

    def lobby(f,l,tower=False):
        glass(f,0,.37,l,2.38)
        for s in (-1,1):
            f(s*l*.48,.32,.17,.12,2.50,.38,STEEL,"jamb")
            f(s*.11,1.08,.208,.036,.68,.122,STEEL,"pull")
        if stage>=4:
            depth=2.2 if tower and number==107 else 1.65
            canopy="#566e60" if number==107 else "#993f31"
            f(0,2.86,depth/2,l+.47,.12,depth,canopy,"canopy")
            f(0,2.72,depth,l+.47,.25,.082,canopy,"valance")
            f(0,2.38,.166,l,.09,.102,STEEL,"transom")
            for s in (-1,1):
                f(s*l*.308,.35,.175,.064,2.1,.07,STEEL,"sidelight")
                f(s*l*.444,2.75,depth/2,.095,.154,depth,STEEL,"cantilever")
                if tower:
                    f(s*(l/2+.11),.33,.68,.069,.94,.068,STEEL,"rail")
                    f(s*(l/2+.11),1.25,.41,.068,.071,.86,STEEL,"rail")
            f(l*.48,1.15,.39,.121,.29,.12,"#908d7e","intercom")
        else:
            f(0,2.84,.85,l+.58,.18,2.03,"#823f31","awning")
        f(0,2.77,.72,.54,.08,.23,"#f8eaca","light")
        for i in range(3):
            f(0,.11*i,.68-i*.17,l+.55,.11,1.52-i*.34,"#a39888","step")

    def shutter(f,y,l,key):
        f(0,y+1.44,.113,l+.26,.14,.25,"#bdb7aa","valance")
        if changes and key%9<2*changes:
            length=.32+(key%5)*.264
            f(0,y+1.45-length,.195,l+.08,length,.06,"#cec6b6","blind")
            f(0,y+1.45-length,.21,l+.08,.042,.08,STEEL,"shutter lip")
        if changes and key%19<changes:
            f(.21,y-.62,.20,.82,.46,.41,TRIM,"condenser")
            for j in range(4):f(.32,y-.54+.082*j,.41,.42,.032,.03,STEEL,"vent")

    def terrace(f,y,l,v,key):
        if stage>=4:
            # Door leaf and window share the wall, never the outer guard plane.
            hand=-1 if key%2 else 1
            glass(f,hand*l*.225,y+.24,l*.368,2.14)
            glass(f,-hand*l*.216,y+.91,l*.411,1.47)
            f(0,y+.028,v,l,.095,.089,STEEL,"edge")
            enclosed=changes and key%13<changes+1
            for sign in (-1,1):
                u=sign*(l/2-.06)
                f(u,y+1.23,v*.5,.056,.06,v,STEEL,"top rail")
                f(u,y+.17,v*.55,.079,1.06,.76*v,IVORY,"return")
                if enclosed:
                    f(u,y+1.26,v*.5,.06,1.42,v-.15,GLASS,"pane","clear")
                    f(sign*l*.246,y+1.06,v-.048,.063,1.69,.06,TRIM,"mullion")
            if enclosed:
                f(0,y+2.67,v-.11,l,.16,.18,IVORY,"lintel")
            elif changes and key%7<changes:
                f(0,y+2.52,v-.19,l-.16,.22,.085,"#bdb3a2","sun screen")
                f(0,y+2.71,v-.19,l-.09,.17,.22,STEEL,"roller")
                for s in (-1,1):f(s*(l/2-.11),y+2.72,(v-.16)/2,.072,.062,v-.1,STEEL,"bracket")
            if stage==5 and not enclosed and changes:
                if key%6 in (0,1):
                    f(0,y+.42,v-.045,l-.11,.63,.094,"#c4a26b" if number==107 else "#b8a483","infill")
                if key%9==3:
                    f(0,y+1.01,v+.019,l*.46,.21,.23,"#8f5a46","trough")
            if not enclosed and key%3:
                for k in range(-4,5):
                    f(k*l/10,y+.17,v-.093,.031,1.06,.045,STEEL,"picket")
        else:
            glass(f,0,y+.19,l*.78,2.21)
        f(0,y,v/2,l,.17,v+.04,IVORY,"slab")
        panel="#bca077" if stage<3 else ("#aa957b","#d5d0c4","#7b827a","#aa7954")[key%4 if changes else 0]
        if stage>=3:
            f(0,y+.93,v-.09,l,.046,.078,STEEL,"rail")
            if changes and key%13<changes+1:
                glass(f,0,y+1.13,l-.19,1.52,v-.23)
                for s in (-1,1):f(s*(l/2-.06),y+.17,v-.12,.095,2.67,.17,TRIM,"jamb")
            elif changes and key%11<changes:
                f(0,y+1.04,v+.044,l*.59,.25,.26,"#925335","planter")
            elif changes and key%7<changes:
                f(0,y+2.32,v-.19,l-.1,.22,.35,panel,"shade")
        if stage<4 or enclosed or key%3==0:
            f(0,y+.44,v-.08,l,.64,.06,panel,"rail")
        else:
            f(0,y+.46,v-.08,l,.33,.06,panel,"rail")
        for u in (-l*.47,0,l*.47):
            f(u,y+.17,v-.09,.05,1.08,.05,STEEL,"rail")
        f(0,y+1.23,v-.09,l,.05,.06,STEEL,"rail")

    def block(x,l,z0,z1,H,col=IVORY):
        box(x,0,(z1+z0)/2,l,H,z1-z0,col)
        box(x,H,(z1+z0)/2,l+.08,.18,z1-z0+.48,"#745851","roof")

    def cap(x,L,z0,z1,H,rise,col):
        # Solid mono-pitch strip with closed gables, exposed fascia and two gutters.
        p,q=x-L/2,x+L/2
        y=H+.16
        left,right=y+max(0,-rise),y+max(0,rise)
        A,B,C,D=(p,left,z0),(p,left,z1),(q,right,z1),(q,right,z0)
        E,F,G,J=[(X,H-.02,Z) for X,_,Z in (A,B,C,D)]
        for a1,b1,c1,d1,color in [(A,B,C,D,col),(B,F,G,C,STEEL),(A,D,J,E,STEEL),
                                   (A,E,F,B,col),(D,C,G,J,col),(E,J,G,F,STEEL)]:
            for pt in (a1,b1,c1,a1,c1,d1):mesh["xyz"].extend(pt)
            mesh["colors"].extend([color,color])
        for z in (z0,z1):
            box(x,H-.1,z,L,.17,.19,STEEL,"gutter")

    def tower(x,side):
        # Four stepped shoulders, two brick risers, inset stair.
        core=tw*.078
        rib=tw*.166
        loggia=min(3.0,tw*.12)
        flank=a-core-rib-loggia
        front=b-2.25
        rear=-b+1.65
        if stage>=3:
            box(x,0,-.465,core*2,h+.49,2*b-.93)
            cap(x,2*core,-b-.22,b-.73,h+.49,.18,"#b6aea2")
            box(x,h+.48,b-2.85,core*2,1.02,3.83)
            box(x,h+1.5,b-2.85,core*2+.23,.15,4.12,STEEL,"coping")
            for i in range(6):
                box(x-.46*core,h+.78+i*.11,b-.897,.7*core,.076,.12,STEEL,"vent")
        else:
            block(x,core*2,-b,b-.93,h+.49)
        stair=facing(x,b-.93,0,1)
        if stage==5:
            band="#405955" if number==77 else "#596569"
            stair(-core*.42,1.52,.012,core*.94,(n-1)*pitch-.04,.034,band,"reveal")
            for k in range(n-1):
                stair(-core*.42,k*pitch+1.79,.154,core*.9,2.2,.06,band,"pane","clear")
                stair(-core*.42,k*pitch+3.99,.18,core*.96,.116,.107,TRIM,"landing bar")
        for k in range(n-1):
            if stage==5:
                for e in (-1,1):
                    stair(-core*.42+e*core*.44,k*pitch+1.69,.13,.071,2.44,.14,TRIM,"jamb")
                continue
            glass(stair,-core*.42,k*pitch+1.72,core*.86,2.37)
        for s in (-1,1):
            u=x+s*(core+rib/2)
            v=x+s*(core+rib+loggia/2)
            j=x+s*(a-flank/2)
            if stage<2:
                block(u,rib,-b+.25,b,h,BRICK)
                block(v,loggia,rear,front,h)
                block(j,flank,rear,b-.89,h-pitch)
            else:
                tile="#ac594c" if (number==77 and s<0 or number==107 and s>0 and side<0) else "#a29b90"
                box(u,0,.125,rib,h,2*b-.25,IVORY)
                box(u,0,b-.08,rib,h,.19,"#813e33" if stage==5 and number==77 else BRICK)
                box(v,0,(rear+front)/2,loggia,h,front-rear)
                if stage>=4:
                    # Repaired strips switch colour at the roof transverse break.
                    seam=b*(.13 if number==107 else -.22)
                    west="#b56e60" if number==77 and s<0 else "#a29c90"
                    back="#b2695e" if number==107 and s>0 and side<0 else west
                    face="#b67160" if number==107 and s>0 else "#958f84"
                    cap(u,rib,-b-.22,seam,h,-s*.59,back)
                    cap(u,rib,seam,b+1.05,h,-s*.59,tile if s<0 else "#ada498")
                    cap(v,loggia,rear-1.47,seam,h,-s*.29,back)
                    cap(v,loggia,seam,b+1.05,h,-s*.29,face)
                    for pos,L,rise in ((u,rib,.59),(v,loggia,.29)):
                        start=-b-.22 if pos==u else rear-1.47
                        end=b+1.05
                        for k in range(1,5):
                            frac=k/5
                            box(pos+s*(frac-.5)*L,h+.155+(1-frac)*rise,(start+end)/2,
                                .041,.04,end-start,"#807b72","roof seam")
                        box(pos-s*(L/2-.04),h+.15+rise,(start+end)/2,.12,.083,end-start,"#978a7f","flashing")
                else:
                    cap(u,rib,-b-.22,b+.96,h,-s*.59,tile)
                    cap(v,loggia,rear-.53,b+.96,h,-s*.29,tile)
                box(u+s*(rib/2-.12),0,b+.11,.22,h,.26,"#b48761","brick edge")
                box(u-s*(rib/2-.12),0,b+.11,.21,h,.28,BRICK,"pier")
                # Side facade has a full-height slot and a blade at its forward reveal.
                cut=min(1.59,flank*.43)
                half=min(1.98,b*.21)
                length=b-.89-rear
                box(j-s*cut/2,0,rear+length/2,flank-cut,h-pitch,length)
                for z0,z1 in ((rear,-half),(half,b-.89)):
                    box(j+s*(flank-cut)/2,0,(z0+z1)/2,cut,h-pitch,z1-z0)
                box(x+s*(a-cut/2+.24),0,half-.1,cut+.48,h-.21,.22)
                if stage>=4:
                    # Clear the upper end balcony instead of passing the eave through it.
                    cap(j,flank,rear-.43,-half,h-pitch,-s*.41,"#a7a194")
                    cap(j,flank,half,b+.12,h-pitch,-s*.53,"#9d9688")
                    cap(j-s*cut/2,flank-cut,-half,half,h-pitch,-s*.28,"#837d76")
                    for z in (-half,half):
                        box(j-s*cut/2,h-pitch+.11,z,flank-cut,.64,.112,"#8c877f","flashing")
                else:
                    cap(j,flank,rear-.43,b+.12,h-pitch,-s*.66,"#958f84")
                cap(x+s*(a-cut/2+.24),cut+.56,-half,half,h-.2,0,"#b4ad9e")
                if stage>=3:
                    box(x+s*(a-cut-.13),h-pitch,0,.29,pitch-.13,half*2)
                    box(x+s*(a-cut/2+.24),0,-half+.08,cut+.48,h-.21,.19)
                    box(x+s*(a-cut/2),h-pitch,.0,cut,.19,half*2)
                    if stage>=4:
                        terrace(facing(x+s*(a-cut),0,s,0),h-pitch,2*half-.23,cut+.08,n+s+number)
                    else:
                        glass(facing(x+s*(a-cut),0,s,0),0,h-pitch+.36,1.64,1.96)
                first=0 if s==side else (2 if stage>=3 and side==1 else m)
                for k in range(first,n-1):
                    terrace(facing(x+s*(a-cut),0,s,0),k*pitch+.34,2*half-.23,cut+.08,k+s)
                box(j+s*(flank/2-.16),0,b-.8,.13,h-pitch,.17,"#818989","drain")
                box(u,h-.05,-b*.52,.69,1.36,.71,STEEL,"stack")
                box(u,h+1.31,-b*.52,.86,.12,.87,"#696663","flue cap")
            if stage==5:
                # The upper glazed room in camera 02 sits over the right shoulder.
                if number==107 and s>0:
                    nose=b-.91
                    size=flank-.26
                    box(j,h-pitch+.64,nose-1.42,size,1.67,2.74,"#6e7465","upper room")
                    glass(facing(j,nose-.05,0,1),0,h-pitch+.84,size-.24,1.21)
                    box(j,h-pitch+2.31,nose-1.43,size+.21,.16,3.09,STEEL,"pent roof")
                    for k in (-1,1):
                        box(j+k*(size*.46),h-pitch+.21,nose-1.45,.113,.52,2.69,STEEL,"sleeper")
                # Slight projecting side blades beside the inset balcony stack.
                box(j+s*(flank*.5-.07),.19,b-.81,.21,h-pitch-.18,.31,"#c9c6ba","blade")
                box(u,h+1.21,-b*.52,.81,.094,.81,"#8a8172","flue collar")
                box(v,h-.19,b+.975,loggia,.17,.22,"#75554b","soffit")
            balcony=facing(v,front,0,1)
            riser=facing(u,b,0,1)
            edge=facing(j,b-.89,0,1)
            for k in range(n):
                y=k*pitch+.34
                code=number+s*2+side*7+k*5
                if stage>=3 and k==0 and s==-1:
                    lobby(riser,min(rib-.43,2.97),True)
                else:
                    glass(riser,0,y+.82,min(1.63,rib*.65))
                    if stage>=3:shutter(riser,y+.82,min(1.63,rib*.65),code)
                if k<n-1:
                    glass(edge,0,y+.82,min(1.83,flank*.62))
                    if stage>=3:shutter(edge,y+.82,min(1.83,flank*.62),code+3)
                if stage:
                    if stage==5 and k==n-1:
                        depth0=1.69
                        balcony(0,y,depth0/2,loggia,pitch,depth0,"#a39888","enclosure")
                        glass(balcony,0,y+.89,loggia-.22,1.59,depth0)
                        for q in (-1,1):
                            balcony(q*loggia*.225,y+.89,depth0+.15,.057,1.59,.07,TRIM,"sash")
                    else:
                        terrace(balcony,y,loggia,1.73,k*5+side*2+s+number)
                else:
                    glass(balcony,0,y+.82)
                for pos,z,L in ((u,-b+.25,rib),(v,rear,loggia),(j,rear,flank)):
                    if stage>=3 and pos==v:
                        terrace(facing(v,rear,0,-1),y,loggia,1.32,code+11)
                        if k==n-1 and stage<4:
                            box(v,h,rear-.69,loggia,.17,1.38,"#9f9889","hood")
                    elif pos!=j or k<n-1:
                        glass(facing(pos,z,0,-1),0,y+.82,min(1.79,L*.62))
                if k<n-1 and (stage>=3 or s==side or k>=m):
                    end=facing(x+s*a,0,s,0)
                    for sign in (-1,1):
                        if stage>=3 and side!=s and k<m and sign*s>0 and side==-1:
                            continue  # shared wall with infill
                        if stage>=3 and side!=s and side==1 and k==0:
                            continue
                        for z in ([.41,.7] if stage>=3 and d>27 else [.49]):
                            glass(end,sign*b*z,y+.85,.91)


    # Short, recessed infill and a one-storey link to the eastern tower.
    split=gap*.18
    if stage<3:
        block((split-gap/2)/2,gap/2+split,-b+1,b*.35,low)
    block((split+gap/2)/2,gap/2-split,-b*.15,b*.36,3.2)
    bays=max(3,round((gap/2+split)/3.45))
    span=(gap/2+split)/bays
    if stage>=3:
        link=gap/2-split
        f=facing((split+gap/2)/2,b*.36,0,1)
        lobby(f,2.79)
        count=int((link-3.5)/4.2)
        for k in range(count):
            bay=(link-3.5)/(2*count)
            for s in (-1,1):
                glass(f,s*(1.75+bay*(k+.5)),.63,bay-.34,1.96)
    for i in range(bays):
        x=-gap/2+span*(i+.5)
        entrance=i==bays//2 and stage>=3
        z1=b*.35 if stage<3 else b*.35+(.92 if entrance else -.8 if i>=bays-2 else 0)
        if stage>=3:
            H=low+(.73 if entrance else -.53 if i==bays-1 else 0)
            box(x,0,(z1-b+1)/2,span,H,z1+b-1)
            cap(x,span,-b+.61,z1+.62,H,.42 if i<bays//2 else -.42,"#a9a092")
            if stage>=4 and entrance:
                box(x,H+.08,-b*.39,span*.7,1.06,2.14,"#d4cfc5","lift")
                box(x,H+1.14,-b*.39,span*.7+.25,.13,2.39,STEEL,"coping")
            if entrance:box(x,0,z1+.09,span,H,.2,"#afa894")
        for k in range(m):
            for s,z in ((1,z1),(-1,-b+1)):
                f=facing(x,z+.20 if s>0 and entrance else z,0,s)
                if s>0 and entrance and k==0:
                    lobby(f,span-.52)
                elif stage>=3 and s>0 and i==1:
                    terrace(f,k*pitch+.34,span-.21,1.17,k+number)
                else:
                    glass(f,0,k*pitch+1.12,min(span*.60,1.8))
                    if stage>=3:shutter(f,k*pitch+1.12,min(span*.60,1.8),i+k*7)
    for side in (-1,1):
        tower(side*(gap/2+a),side)
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,IVORY,"roofMesh",0,0,0,mesh])
    return rows


def camera(number,v):
    # Local inspection only. Keep the model placement on its surveyed centroid.
    from math import radians,cos,sin
    lat,lon={107:(41.98435064,21.47043363),77:(41.985645,21.46813074)}[number]
    e,n=(v[2]-lon)*82727,(v[1]-lat)*111319
    deg=PLANS[number][4]
    t=radians(deg)
    x,z=cos(t)*e-sin(t)*n,-sin(t)*e-cos(t)*n
    yaw,pitch,fov=float(v[4])-deg,float(v[5]),float(v[6])
    if z>10:
        z+=3.8 if number==107 else 1.8
        pitch+=1.3
        if number==77:x+=1.2 if z<50 else -2.0
    elif number==77 and x<0:
        yaw+=3
        pitch+=1
        x-=7
    return [x,2.4,z,yaw,pitch,fov]
