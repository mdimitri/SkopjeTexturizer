"""ASNOM 104–114. Geometry is in local metres. Positive Z faces the review cameras."""
import math

PLANS={
    104:("osm_38004411",116,36,8,307.49),
    106:("osm_40012372",112.8,27,6,214.93),
    108:("osm_136175228",18.1,23.4,11,218.93),
    114:("osm_136175234",22.2,13.4,5,215.24),
}
VIEWS={104:[4,15,24],106:[3,18,14],108:[3,6,1],114:[2,4,0]}
WALL,WHITE,GLASS,BASE="#deddd5","#f2efe6","#697b88","#a7a399"
SLATE,RAIL,METAL="#898e8b","#aa695c","#605958"
P=2.88

def build(number,width=None,depth=None,levels=None,changes=2,stage=6):
    _,W,D,N,_=PLANS[number]
    w=W if width is None else width
    d=D if depth is None else depth
    n=N if levels is None else levels
    long=number in (104,106)
    if not ((60<=w<=180 and 20<=d<=48 if long else 14<=w<=48 and 12<=d<=40)
            and 4<=n<=18 and int(n)==n and 0<=changes<=4 and stage in range(1,7)):
        raise ValueError("outside family 22 limits")
    rows=[]
    mesh=dict(xyz=[],colors=[])
    n=int(n)
    h=.36+n*P
    def box(x,y,z,a,b,c,col,tag="wall",finish=None,roll=0):
        assert min(a,b,c)>0,(a,b,c,tag)
        r=[round(v,5) for v in (x,y+b/2,z,a,b,c)]+[col,tag,0,roll,0]
        if finish:r.append({"finish":finish})
        rows.append(r)
    def face(x,z,nx,nz):
        def f(u,y,t,a,b,c,col,tag="wall",finish=None):
            box(x+u*nz+t*nx,y,z-u*nx+t*nz,a if nz else c,b,c if nz else a,col,tag,finish)
        return f
    def window(f,u,y,a,b=1.5,t=0):
        f(u,y-.065,t+.045,a+.132,b+.13,.116,WHITE,"frame")
        f(u,y,t+.112,a,b,.058,GLASS,"pane","clear")
        f(u,y,t+.157,.064,b,.054,WHITE,"mullion")
    def balcony(f,u,y,a,i,seed):
        reach={104:1.28,106:1.57,108:1.53,114:1.22}[number]
        f(u,y,reach/2,a,.185,reach+.06,WHITE,"slab")
        window(f,u,y+.232,a*.72,2.18)
        color=RAIL if number in (106,108) else "#a09989"
        if stage>=6 and number==114:
            # Add independent fixed and opening panes to the wide gallery.
            for k in (-1,1):
                f(u+k*a*.204,y+.237,.144,.069,2.148,.111,WHITE,"stile")
        if stage>=5:
            closed=changes>0 and (i+seed+number)%9<changes
            if number==106 and seed==-2:closed=False
            if number==108 and seed in (2,3) and changes==2:closed=i in (2,3,6)
            if closed:
                f(u,y+.176,reach-.076,a,.708,.154,BASE if number!=108 else RAIL,"apron")
                window(f,u,y+.949,a-.165,1.774,reach-.119)
                for k in (-1,1):
                    face_u=u+k*(a/2-.052)
                    f(face_u,y+.18,reach/2,.095,.716,reach,WHITE,"cheek")
                    f(face_u,y+.89,reach/2,.084,1.87,reach,GLASS,"pane","clear")
                    f(u+k*a*.265,y+.929,reach+.026,.064,1.811,.069,WHITE,"stile")
                f(u,y+P-.139,reach/2,a,.158,reach+.094,WHITE,"head")
                return
            if number==108:
                color="#7c4c47"
                f(u,y+.09,reach+.015,a,.119,.118,color,"edging")
            if changes and ((number==106 and seed==-2 and i in (2,5)) or (i+seed)%7<changes):
                f(u,y+.185,reach-.289,a*.58,.284,.302,"#805947","planter")
                f(u,y+.459,reach-.289,a*.55,.18,.29,"#6e784d","foliage")
        f(u,y+.182,reach-.069,a,.092,.146,color,"foot rail")
        f(u,y+1.116,reach-.065,a,.069,.132,METAL,"rail")
        count=max(5,round(a/.23))
        for p in range(count):
            f(u+a*((p+.5)/count-.5),y+.251,reach-.063,.039,.885,.046,METAL,"picket")
        for k in (-1,1):
            v=u+k*(a/2-.053)
            f(v,y+.18,reach/2,.095,.977,reach,WHITE,"cheek")
        if number in (106,104):
            f(u+a*.092,y+.47,reach+.05,.68*a,.526,.21,color,"parapet")
            for k in (-1,1):
                f(u+a*(.092+.248*k),y+.085,reach+.103,.136,.97,.211,WHITE,"strap")
        if stage>=6 and number==108 and changes and i in (4,7,n-1):
            f(u,y+P-.235,reach*.52,a-.146,.097,reach*1.14,"#d4d0b8","awning")
            f(u,y+P-.374,reach*1.053,a-.125,.157,.082,"#c0beaa","valance")
        if stage>=6 and number==106 and seed==-2 and changes and i in (1,3,n-1):
            f(u+a*.092,y+.992,reach+.044,a*.575,.211,.292,"#ad6855","trough")
            f(u+a*.092,y+1.195,reach+.044,a*.51,.145,.257,"#6f794f","foliage")
        if stage>=6 and number==104:
            f(u,y+.076,reach+.048,a+.051,.119,.078,"#bab5a9","slab edge")
        if i==n-1:f(u,y+P-.19,reach/2,a+.114,.19,reach+.227,WHITE,"hood")

    # Resolve each roof boundary only once. At the intersection of two
    # unequal profiles their exposed side switches, even inside one pitch.
    joins={}
    def junctions():
        def emit(a,b,c,paint):
            if a==b or b==c or c==a:return
            for point in (a,b,c):mesh["xyz"].extend(point)
            mesh["colors"].append(paint)
        def height(field,z):
            base,start,ridge,end,peak=field
            fraction=(z-start)/(ridge-start) if z<ridge else (end-z)/(end-ridge)
            return base+.23+fraction*(peak-base-.23)
        for x,pair in joins.items():
            points=sorted(set(z for field in pair.values() for z in field[1:4]))
            for a,b in zip(points,points[1:]):
                if b-a<1e-6:continue
                active={side:r for side,r in pair.items() if r[1]<(a+b)/2<r[3]}
                cuts=[a,b]
                if len(active)==2:
                    east,west=active[1],active[-1]
                    for lhs,rhs,level in ((east,west,None),(east,None,west[0]),(west,None,east[0])):
                        def delta(z):
                            return height(lhs,z)-(level if rhs is None else height(rhs,z))
                        da,db=delta(a),delta(b)
                        if da*db<0:cuts.append(a+(b-a)*da/(da-db))
                cuts.sort()
                for u,v in zip(cuts,cuts[1:]):
                    if v-u<1e-6:continue
                    for side,r in active.items():
                        other=active.get(-side)
                        def lower(z):
                            return r[0] if not other else max(r[0],height(other,z))
                        if height(r,(u+v)/2)-lower((u+v)/2)<1e-6:continue
                        U,V=(x,height(r,u),u),(x,height(r,v),v)
                        A,B=(x,lower(u),u),(x,lower(v),v)
                        if abs(U[1]-A[1])<1e-7:A=U
                        if abs(V[1]-B[1])<1e-7:B=V
                        if side<0:U,V,A,B=V,U,B,A
                        emit(A,U,V,WHITE)
                        emit(A,V,B,WHITE)
                        # Rake folded back over the high roof field.
                        lip=x-side*.106
                        P,Q=(x,U[1]+.016,U[2]),(x,V[1]+.016,V[2])
                        R,S=(lip,Q[1],Q[2]),(lip,P[1],P[2])
                        emit(U,P,Q,SLATE)
                        emit(U,Q,V,SLATE)
                        emit(P,R,Q,SLATE)
                        emit(P,S,R,SLATE)

    def cap(x,span,z0,z1,top,index,j):
        # Individual gable fields with rakes along the local ends.
        left,right=x-span/2,x+span/2
        run=z1-z0
        high=top+{104:1.04,106:1.73,108:.91,114:1.15}[number]
        line=0 if number==114 else z0+run*(.56 if number==106 else .47)
        tone="#a45b52" if number==106 and (index,j) in ((0,1),(3,0),(4,1)) else ("#aea99c","#c5c0b5","#bbb7af")[(j+index)%3]
        if number==114:tone="#aca59a"
        if stage>=5 and number==106:
            # Roof patches remain tied to site coordinates when links split.
            tone="#bdb5a8"
            if (-.35<x/w<-.309 or .076<x/w<.143 or .361<x/w<.414):tone="#a5685e"
        if stage>=6:
            if number==106:
                if index==0 and j==0:
                    high+=.73
                    line=z0+.604*run
                # Retain the red return on the narrower strip only.
                if .076<x/w<.143 and span>7:tone="#ac7e6f"
            elif number==104:
                line=z0+run*(.38 if j==1 else .536)
                if j==1:high+=.345
            elif number==114:
                # The low block has one ridge above the two vent stacks.
                high=top+1.246
            for side,boundary in ((-1,left),(1,right)):
                joins.setdefault(round(boundary,7),{})[side]=(top,z0-.31,line,z1+.31,high)
        def quad(a,b,c,d,col):
            for point in (a,b,c,a,c,d):mesh["xyz"].extend(point)
            mesh["colors"].extend((col,col))
        for sign,end in ((-1,z0-.31),(1,z1+.31)):
            lo=top+.23
            az,bz=sorted((line,end))
            ay,by=(lo,high) if sign<0 else (high,lo)
            A,B,C,D=(left,ay,az),(left,by,bz),(right,by,bz),(right,ay,az)
            if stage<6:
                quad(A,B,C,D,tone)
                quad((left,top,az),(left,top,bz),B,A,WHITE)
                quad((right,top,bz),(right,top,az),D,C,WHITE)
            else:
                def field(l,r,za,zb):
                    if r-l<1e-6 or zb-za<1e-6:return
                    ya=ay+(by-ay)*(za-az)/(bz-az)
                    yb=ay+(by-ay)*(zb-az)/(bz-az)
                    quad((l,ya,za),(l,yb,zb),(r,yb,zb),(r,ya,za),tone)
                if number==108:
                    # Clip both pitches to the service-room footprint.
                    notch=span*.21 if j==0 else span*.21*.51/.49
                    n0,n1=max(az,-d*.1035),min(bz,d*.1035)
                    field(left,right,az,n0)
                    field(left,right,n1,bz)
                    field(left+(notch if j else 0),right-(0 if j else notch),n0,n1)
                else:field(left,right,az,bz)
                if number in (104,106,114):
                    for k in range(1,max(2,round(span/1.12))):
                        pos=left+span*k/max(2,round(span/1.12))
                        quad((pos,ay+.011,az),(pos,by+.011,bz),(pos+.027,by+.011,bz),
                             (pos+.027,ay+.011,az),"#986e62" if tone in ("#a5685e","#ac7e6f") else "#a29e94")
            box(x,top-.041,end-sign*.151,span,.271,.348,WHITE,"eave")
            box(x,top+.125,end+sign*.032,span,.138,.101,SLATE,"gutter")
        if stage>=6 and number==108:
            cut=span*.21 if j==0 else span*.21*.51/.49
            box(x+(.5 if j else -.5)*cut,high-.061,line,span-cut,.149,.174,SLATE,"ridge")
        else:box(x,high-.061,line,span,.149,.174,SLATE,"ridge")
        if number==106 and (index==j==0):
            box(left-.082,top-.12,line,.192,high-top+.675,.251,WHITE,"gable fin")
            for sign in (-1,1):
                e=z1+.31 if sign>0 else z0-.31
                mid=(line+e)/2
                box(left-.084,top+.077,mid,.188,.243,abs(line-e),WHITE,"gable band")
        if number==108:
            for bay in (-1,1):
                z=(line+(z0 if bay<0 else z1))*.5
                dx=.075*span*bay
                box(x+dx,top+.47,z,.72,.69,.66,BASE,"flue")
                box(x+dx,top+1.16,z,.85,.132,.779,SLATE,"hood")
        elif (number==114 and (stage<6 or j!=1)) or (number!=114 and (j!=1 if number==104 else index%2==0)):
            box(x,high-.12,line,.618,.453,.569,BASE,"stack")
            box(x,high+.32,line,.711,.112,.699,METAL,"cowl")
        if stage>=5 and number==108:
            box(x,top+.192,z1+.176,span,.17,.611,WHITE,"eave cap")
        return line

    def door(f,u,w):
        w=min(w,2.52)
        f(u,0,.454,w,.26,1.06,BASE,"landing")
        f(u,0,1.111,w,.127,.308,BASE,"step")
        f(u,.254,.123,w,2.454,.268,METAL,"portal")
        for k in (-1,1):
            f(u+k*.229*w,.337,.268,w*.417,1.94,.07,"#415565","pane","clear")
            f(u+k*.078,1.053,.327,.047,.551,.096,WHITE,"handle")
            f(u+k*(w/2-.086),.233,.367,.175,2.545,.765,WHITE,"reveal")
        f(u,2.371,.265,w*.81,.254,.078,GLASS,"pane","clear")
        f(u,2.736,.852,w+.195,.183,1.827,RAIL if number==106 else SLATE,"canopy")
        f(u,2.644,.75,.516,.105,.165,"#f6dfb4","light")
        f(u+w/2-.081,1.15,.751,.131,.303,.094,METAL,"intercom")
        if stage>=6:
            fascia={104:"#9b8973",106:"#ac6355",108:"#778589",114:"#897866"}[number]
            f(u,2.695,1.761,w+.23,.224,.111,fascia,"fascia")
            for sign in (-1,1):
                f(u+sign*(w*.5-.115),2.594,.889,.126,.166,1.442,SLATE,"bracket")
            f(u,.269,.273,w-.28,.128,.091,SLATE,"kick plate")

    def mass(x,width,back,front,index,left,right):
        # Alternating projecting and receding parts, derived in local roof coordinates.
        if number==104:
            portions=[(.33,.04,.17),(.34,.24,.055),(.33,.02,.17)]
        elif number==106:
            portions=[(.54,.048,.22),(.46,.19,.015)]
        elif number==108:
            portions=[(.51,.28,0),(.49,.04,.172)]
        else:
            portions=[(.36,0,.033),(.28,.11,0),(.36,0,.033)]
        if stage>=5:
            if number==104:
                portions=[(.33,.04,.05),(.34,.21,.21),(.33,.04,.05)]
            elif number==106:
                portions=[(.54,.014,.096),(.46,.129,.012)] if width>8 else [(1,0,0)]
            elif number==108:
                portions=[(.51,.126,.024),(.49,.238,.172)]
        p=x-width/2
        for j,(share,heel,toe) in enumerate(portions):
            span=share*width
            center=p+span/2
            p+=span
            z0=back+heel*(front-back)
            z1=front-toe*(front-back)
            top=h+(.36 if number==108 and not j else 0)
            if stage>=4 and number==104 and j==1:top+=.536
            if stage>=4 and number==106 and j==1:top+=.786
            run=z1-z0
            mid=(z1+z0)/2
            box(center,0,mid,span,top,run,WHITE if number==106 else WALL)
            box(center,0,mid,span,.36,run+.026,BASE,"foot")
            if stage>=4:
                cap(center,span,z0,z1,top,index,j)
                if number==108:
                    # Raised service stair and transverse return linking both wings.
                    if j==0:
                        box(p,h,0,span*.42,2.035,d*.207,WALL,"head")
                        box(p,h+2.033,0,span*.42+.181,.15,d*.207+.194,BASE,"cap")
                    if stage>=6 and j==0:
                        for sign in (-1,1):
                            box(p,h+2.151,sign*d*.1035,span*.42+.181,.126,.118,SLATE,"coping")
                            box(p+sign*span*.21,h+2.151,0,.117,.126,d*.206,SLATE,"coping")
                            box(p,h+1.31,sign*(d*.1035+.029),span*.272,.473,.086,METAL,"vent")
                            for q in range(4):
                                box(p,h+1.34+.111*q,sign*(d*.1035+.089),span*.285,.044,.091,BASE,"louvre")
                    for side in (() if stage>=6 else (-1,1)):
                        tx=center+side*.26*span
                        box(tx,top+.149,mid,span*.471,.73,d*.122,WHITE,"return")
                        box(tx,top+.87,mid,span*.471+.06,.167,d*.122+.06,SLATE,"return cap")
            else:box(center,top,mid,span,.29,run+.28,"#a19e94" if j else "#b1ac9c","roof")
            if stage>=5 and number==106 and index==1 and j==0:
                # The narrow link turns the left corner beyond the first gable.
                # Only expose the part projecting in front of the adjacent mass.
                exposed=z1-d*.083
                end=face(center-span/2,z1-exposed/2,-1,0)
                for i in range(n):
                    y=.36+i*P
                    window(end,-.278*exposed,y+.83,1.26)
                    if i:balcony(end,.171*exposed,y,min(exposed*.37,2.99),i,-2)
                    else:window(end,.171*exposed,y+.854,1.91)
                end(0,h-.151,.151,exposed,.165,.321,WHITE,"return cornice")
            for s in (-1,1):
                f=face(center,z1 if s>0 else z0,0,s)
                count=max(1,round(span/3.3))
                if number==108:count=2 if j==0 else 3
                if stage>=5 and number==114 and j==1:count=1
                if stage>=5 and number==106 and span<2.8 and index in (1,3):continue
                if stage>=5 and number==106 and j==0 and span>4:
                    f(0,.35,.027,span*.82,h-.35,.065,"#c9cecb","wall panel")
                if stage>=3 and number==114 and j!=1 and s>0:
                    count=max(1,round(span/5.6))
                for m in range(count):
                    u=span*((m+.5)/count-.5)
                    a=min(1.71,span/count*.59)
                    if number==108 and j==0:
                        u=span*(.155+.189*m)*s
                        a=min(a,span*.133)
                    entry=stage>=5 and s>0 and span>=2.4 and m==count//2 and j==(0 if number==106 else 1)
                    if stage>=3:
                        terrace=(number==108 and j==1 and m==1 or
                                 number==114 and j!=1 and s>0 or
                                 number==104 and j!=1 and m==(0 if j==2 else count-1) or
                                 number==106 and j==1 and m==count-1 and not (left and s>0))
                        if terrace:
                            bw=min(6.7 if number==114 else 3.34,.895*span/count)
                            for i in range(n):
                                if i:balcony(f,u,.36+i*P,bw,i,index+j+m+s)
                                elif entry:door(f,u,bw*.948)
                                else:window(f,u,1.14,bw*.728)
                            continue
                    if number==104 or number==108:f(u,.36,.038,a+.125,h-.36,.091,"#8d9ba4","spandrel")
                    for i in range(n):
                        y=.36+i*P
                        if entry and not i:
                            door(f,u,.833*span/count)
                            continue
                        if stage>=5:
                            f(u,y+.787,.122,a+.189,.094,.324,WHITE,"sill")
                            if changes and (i+index+m+j+s)%8<changes:
                                f(u,y+1.692,.237,a+.058,.768,.149,"#c2bbab","blind")
                            if changes and i and ((number==108 and j and m==0 and s>0 and i in (1,2,3,5,7,9)) or (index+j+i+3*m+s)%15<changes):
                                f(u,y+.174,.167,.724,.421,.38,WHITE,"compressor")
                                for q in range(3):f(u,y+.24+q*.102,.368,.486,.045,.059,SLATE,"grille")
                        window(f,u,y+.895,a,1.56,.075 if number in (104,108) else 0)
                if (left and j==0 and s<0) or (right and j==len(portions)-1 and s>0):
                    end=face(center+s*span/2,mid,s,0)
                    if stage>=5 and number==106 and left:
                        for k in (-1,1):
                            end(run*.102+min(run*.235,1.937)*k,0,.135,.173,h,.294,WHITE,"pilaster")
                    if stage>=4 and number==104:
                        end(-.39*run,0,.54,run*.22,h,1.08,WALL,"end wing")
                        end(-.39*run,h,.55,run*.228,.31,1.189,SLATE,"wing cap")
                    for i in range(n):
                        y=.36+i*P
                        if stage>=3 and number in (104,106,108):
                            pos=(.228 if number!=104 else -.114)*run
                            if stage>=4:
                                if number==104:pos=-.038*run
                                if number==106:pos=.102*run
                            if i:balcony(end,pos,y,min(run*.43,3.54),i,2*s)
                            else:window(end,pos,y+.93,min(1.8,run*.28))
                            if number==108:
                                window(end,-.187*run,y+.92,min(1.34,.198*run))
                            if number==106:
                                slit=(.412 if stage>=4 else -.39)*run
                                end(slit,y,.035,.94,P,.085,"#807b72","slot")
                                window(end,slit,y+.28,.62,2.21,.067)
                        elif number!=114:window(end,.268*run,y+.95,min(1.39,.24*run))
                        else:window(end,0,y+.97,.62,.94)
    def slab(x,width,back,front,index,left,right):
        if stage>=2:return mass(x,width,back,front,index,left,right)
        height=h
        run=front-back
        mid=(front+back)/2
        box(x,0,mid,width,height,run,WALL)
        box(x,0,mid,width+.04,.35,run+.04,BASE,"base")
        box(x,height,mid,width+.14,.26,run+.22,"#bdb9ac","roof")
        for s in (-1,1):
            f=face(x,front if s>0 else back,0,s)
            count=max(3,round(width/3.5))
            a=width/count
            for j in range(count):
                u=(j+.5-count/2)*a
                for i in range(n):
                    y=.36+i*P
                    window(f,u,y+.85,min(1.72,a*.68))
            if left if s<0 else right:
                end=face(x+s*width/2,mid,s,0)
                for i in range(n):
                    window(end,0,.36+i*P+.96,1.48)
    if long:
        bars=[(-.484,.149,-.211,.46),(.149,.515,-.54,.047)] if number==104 else [(-.528,-.36,-.45,.14),(-.36,.472,-.45,.49)]
    else:bars=[(-.5,.5,-.5,.5)]
    if stage>=2 and number==104:bars=[(-.454,.149,-.211,.437),(.149,.51,-.482,.041)]
    if stage>=2 and number==106:
        bars=[(-.463,-.329,-.377,.08),(-.329,-.139,-.289,.492),(-.139,.11,-.385,.306),(.11,.33,-.399,.172),(.33,.47,-.393,.38)]
    if stage>=5 and number==106:
        # x and z interval breaks follow the left courtyard's narrow links.
        bars=[(-.459,-.347,-.334,.083),(-.347,-.311,-.336,.509),(-.311,-.171,.093,.51),
              (-.171,-.122,-.253,.392),(-.122,.087,-.286,.353),(.087,.268,-.429,.204),
              (.268,.401,-.404,.254),(.401,.479,-.332,.399)]
    index=0
    for l,r,back,front in bars:
        count=max(1,round((r-l)*w/(20.7 if long else 22)))
        width=(r-l)*w/count
        for j in range(count):
            x=l*w+(j+.5)*width
            slab(x,width,back*d,front*d,index,index==0,j==count-1 and r==bars[-1][1])
            index+=1
    if stage>=6:junctions()
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,WALL,"roofMesh",0,0,0,mesh])
    return rows
