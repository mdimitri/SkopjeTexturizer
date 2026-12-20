"""ASNOM low-rise apartment wings. Local positive Z faces the surveyed approach."""

PLANS={
    38:("osm_79989373",20,14,4,306.95),
    40:("osm_79989349",65.1,20.6,4,309.47),
    42:("osm_79989359",49.2,18.4,4,38.34),
    48:("osm_79989368",43.6,24.8,5,306.71),
    52:("osm_38003270",17,12.6,5,216.62),
    56:("osm_38003263",20.2,15,5,213.47),
}
VIEWS={38:[1,0,4],40:[2,4,8],42:[9,0,2],48:[2,4,8],52:[0,6,3],56:[2,6,0]}
IVORY,PLASTER,STONE,STEEL,GLASS="#efece2","#dcdad2","#aaa498","#655e57","#667983"
P=2.91

# x break, rear eave, pitch break, front eave and two slope colours.
# Reference points use 9 display px/m at the original OSM dimensions.
SECTIONS={
    38:(312,416,181,[(409,112,171,234,"GL"),(431,131,177,223,"SS"),(516,129,191,249,"GL")]),
    40:(140,424,184,[(237,134,182,242,"RR"),(261,149,198,257,"SS"),(343,141,198,261,"LL"),
                     (419,136,194,258,"LL"),(447,141,191,256,"SS"),(522,131,193,253,"GL"),
                     (607,130,191,249,"GL"),(632,118,167,248,"SS"),(710,106,164,221,"LL")]),
    42:(187,398,155,[(264,101,156,225,"GL"),(293,96,159,230,"GL"),(378,100,158,228,"GL"),
                     (463,100,155,222,"RR"),(488,94,152,218,"RR"),(561,98,156,218,"RR"),(607,101,154,193,"SS")]),
    48:(231,404,192,[(333,154,220,294,"SS"),(355,102,212,267,"SL"),(412,88,168,271,"GL"),
                     (461,101,168,235,"GL"),(519,87,168,254,"GL"),(536,97,192,233,"RS"),
                     (592,87,168,252,"GL"),(625,103,166,239,"GL")]),
    52:(301,402,213,[(344,156,213,250,"RR"),(385,150,214,278,"RR"),(416,147,214,249,"RR"),
                     (463,157,215,277,"RR"),(498,151,213,266,"RR")]),
    56:(302,401,205,[(345,148,201,243,"SS"),(390,146,200,270,"SS"),(415,138,201,231,"SS"),
                     (461,144,209,276,"SG"),(500,152,211,265,"SS")]),
}
ROOF={"S":"#afa18f","L":"#c7bfad","G":"#89888b","R":"#a15e57"}
BRICK={38:"#ac624d",40:"#a1614c",42:"#9e5745",48:"#ad5945",52:"#a25b48",56:"#a86750"}

def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w=W if width is None else width
    d=D if depth is None else depth
    n=N if levels is None else levels
    long=number in (40,42,48)
    if not ((32<=w<=118 and 14<=d<=42 if long else 14<=w<=48 and 12<=d<=36)
            and 3<=n<=15 and n==int(n) and 0<=changes<=4 and stage in range(1,6)):
        raise ValueError("outside family 28 limits")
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
    # Clip each shared gable above the adjacent slope.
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
                        emit(A,U,V,IVORY)
                        emit(A,V,B,IVORY)
                        # Rake folded back over the high roof field.
                        lip=x-side*.106
                        P,Q=(x,U[1]+.016,U[2]),(x,V[1]+.016,V[2])
                        R,S=(lip,Q[1],Q[2]),(lip,P[1],P[2])
                        emit(U,P,Q,STEEL)
                        emit(U,Q,V,STEEL)
                        emit(P,R,Q,STEEL)
                        emit(P,S,R,STEEL)


    def roof(left,right,z0,z1,h,idx):
        span=right-left
        center=(left+right)/2
        _,back,pivot,front,(a,b)=SECTIONS[number][3][idx]
        z0-=.215
        z1+=.215
        line=z0+(z1-z0)*(pivot-back)/(front-back)
        pitch={38:.128,40:.132,42:.157,48:.143,52:.169,56:.152}[number]
        peak=h+.23+min(2.11,pitch*min(line-z0,z1-line))
        def quad(a,b,c,d,paint):
            for point in (a,b,c,a,c,d):mesh["xyz"].extend(point)
            mesh["colors"].extend([paint,paint])
        for side,edge in ((-1,left),(1,right)):
            joins.setdefault(round(edge,7),{})[side]=(h,z0,line,z1,peak)
        for side,end,tone in ((-1,z0,a),(1,z1,b)):
            near,far=sorted([end,line])
            low,high=(h+.23,peak) if side<0 else (peak,h+.23)
            quad((left,low,near),(left,high,far),(right,high,far),(right,low,near),ROOF[tone])
            if stage>=5:
                folds=max(2,round(span/(.95 if tone=="G" else 1.21)))
                for k in range(1,folds):
                    pos=left+span*k/folds
                    strip="#906055" if tone in ("R","B") else "#a19c92" if tone!="G" else "#797878"
                    quad((pos,low+.012,near),(pos,high+.012,far),
                         (pos+.036,high+.012,far),(pos+.036,low+.012,near),strip)
            box(center,h-.047,end-side*.11,span,.277,.261,IVORY,"eave")
            box(center,h+.06,end+side*.037,span,.136,.111,STEEL,"gutter")
        box(center,peak-.052,line,span,.123,.163,STEEL,"ridge")
        banks={38:{0:1,2:2},40:{0:1,2:2,3:1,5:1,6:2,8:1},
               42:{0:1,2:1,3:2,5:1},48:{0:2,1:1,2:2,3:3,4:2,6:2,7:1},
               52:{1:1,3:2},56:{1:1,3:2}}[number]
        count=min(banks.get(idx,0),max(1,int(span/1.26)))
        for k in range(count):
            u=center+min(1.43,span/count)*(k-(count-1)/2)
            offset=min(1.5,(z1-z0)*.087)*(-1 if k==0 else 1)
            y=peak-(peak-h-.23)*abs(offset)/(line-z0 if k==0 else z1-line)
            box(u,y-.239,line+offset,.537,.858,.529,STONE,"chimney")
            box(u,y+.61,line+offset,.659,.125,.656,STEEL,"pot")
            for side in (-1,1):
                box(u,y+.357,line+offset+side*.272,.394,.156,.054,STEEL,"vent")
        if number in (42,48) and idx in (1,4):
            box(center,peak-.173,line,span*.274,.396,run_width:=min(2.23,(z1-z0)*.29),STONE,"curb")
            box(center,peak+.221,line,span*.274+.15,.099,run_width+.145,IVORY,"hatch")

    entries={38:(1,),40:(1,4,7),42:(1,4),48:(1,3,5),52:(2,),56:(2,)}[number]
    shade={38:"#88715c",40:"#a48063",42:"#846650",48:"#79816e",52:"#9c6256",56:"#7c7265"}[number]
    def balcony(f,u,y,a,index,i,s):
        reach={38:1.26,40:1.33,42:1.52,48:1.55,52:1.19,56:1.25}[number]
        f(u,y,reach/2,a,.191,reach+.052,IVORY,"slab")
        window(f,u,y+.211,a*.736,2.25)
        if stage>=5 and changes:
            code=(i*5+index*3+s+number)%11
            if code<changes or (number==56 and i==n-1 and s>0):
                f(u,y+.18,reach-.073,a,.689,.143,shade if number==40 else IVORY,"infill")
                window(f,u,y+.917,a-.193,1.764,reach-.105)
                f(u,y+P-.177,reach/2,a+.071,.178,reach+.127,IVORY,"hood")
                for k in (-1,1):
                    edge=u+k*(a/2-.064)
                    f(edge,y+.173,reach/2,.112,.699,reach,IVORY,"cheek")
                    f(edge,y+.866,reach/2,.081,1.902,reach,GLASS,"pane","clear")
                    f(u+k*.247*a,y+.9,reach+.066,.067,1.824,.103,IVORY,"sash")
                f(u,y+1.723,reach+.093,a-.081,.057,.091,IVORY,"transom")
                if code==0:f(u,y+2.139,reach+.123,a-.146,.622,.079,"#d4c8b3","blind")
                return
            if code==7 or (number==48 and s>0 and i==n-1):
                f(u,y+2.661,reach*.543,a-.103,.107,reach*1.126,"#b6ae96","awning")
                f(u,y+2.483,reach*1.064,a-.11,.201,.081,"#96846b","valance")
            if code in (8,9):
                f(u,y+.188,reach-.31,a*.589,.275,.293,"#9d6753","planter")
                f(u,y+.451,reach-.31,a*.541,.118,.254,"#66764c","foliage")
        f(u,y+.187,reach-.062,a,.143,.122,STONE,"toe")
        f(u,y+1.079,reach-.047,a,.082,.141,STEEL,"rail")
        count=max(5,round(a/.206))
        for j in range(count):
            f(u+a*((j+.5)/count-.5),y+.311,reach-.041,.039,.792,.064,STEEL,"picket")
        for sign in (-1,1):
            edge=u+sign*(a/2-.063)
            f(edge,y+.173,reach*.48,.12,.645,reach*.978,IVORY,"return")
            f(edge,y+.81,reach*.522,.084,.331,reach*.931,STEEL,"side guard")
        if number in (38,40,52,56):
            f(u,y+.309,reach+.025,a*.826,.481,.106,shade,"screen")
        if i==n-1:
            f(u,y+P-.171,reach/2,a+.101,.165,reach+.157,STONE,"hood")
    def portal(f,u,a):
        f(u,0,.524,a,.318,1.08,STONE,"threshold")
        f(u,0,1.206,a,.164,.307,STONE,"step")
        f(u,.306,.098,a,2.389,.232,STEEL,"portal")
        for side in (-1,1):
            f(u+side*a*.217,.411,.212,a*.398,1.883,.082,"#47565c","pane","clear")
            f(u+side*.084,1.079,.283,.046,.592,.109,IVORY,"handle")
            f(u+side*(a/2-.069),.288,.362,.151,2.49,.762,IVORY,"reveal")
        f(u,2.387,.219,a-.324,.219,.078,GLASS,"pane","clear")
        f(u,2.772,.922,a+.159,.164,1.978,shade,"canopy")
        f(u,2.674,.84,.414,.114,.187,"#ffe7c0","light")
        if stage>=5:
            f(u,2.729,1.893,a+.219,.227,.094,IVORY,"canopy edge")
            f(u+a/2-.071,1.21,.764,.127,.326,.087,STEEL,"intercom")
            f(u,.319,.221,a-.244,.164,.118,STONE,"kick plate")
            for k in (-1,1):
                f(u+k*(a/2-.088),2.588,.813,.118,.202,1.652,STEEL,"bracket")
            if number in (42,48):
                for i in range(3):f(u,.309,.397+i*.278,a-.063,.023,.052,STEEL,"tread strip")
    def bays(f,span,count,index,s,h):
        core=index in entries
        if core:count=max(1,round(span/4.83))
        bay=span/count
        for j in range(count):
            pos=(j+.5-count/2)*bay
            stair=core and j==count//2
            deck=(not core and bay>=2.38 and j==((index+s)%count))
            if stage>=5:
                if number in (52,56):
                    deck=deck and (index in (0,3) if s>0 else index in (1,4))
                if number==48 and index==0:
                    deck=j==0 if s>0 else j==count-1
                if not deck and not stair:
                    f(pos,.404,.051,bay*.743,h-.42,.126,PLASTER if number in (52,56) else BRICK[number],"inset")
            for i in range(n):
                y=.421+i*P
                if stair:
                    if not i and s>0:
                        portal(f,pos,min(2.411,bay*.863))
                    else:
                        a=min(1.47,bay*.69)
                        f(pos,y,.058,bay*.83,P-.144,.128,STONE,"stair panel")
                        window(f,pos,y+.297,a,2.169,.107)
                        f(pos,y+1.278,.273,a+.033,.076,.133,IVORY,"landing")
                elif deck and i:
                    balcony(f,pos,y,min(3.55,bay*.856),index,i,s)
                elif deck and number==42 and s>0:
                    window(f,pos,y+.177,bay*.74,2.237)
                    f(pos,y+1.982,.177,bay*.793,.083,.086,IVORY,"transom")
                else:
                    a=min(1.794,bay*.581)
                    f(pos,y+.724,.146,a+.165,.133,.336,STONE,"sill")
                    if stage<5:window(f,pos,y+.869,a)
                    else:
                        window(f,pos,y+.869,a,1.56,.087)
                        if changes and (j+index*3+i*5+number+s)%8<changes:
                            f(pos,y+2.386,.191,a+.17,.171,.29,IVORY,"blind cassette")
                            drop=.53+.247*((j+i+index)%4)
                            f(pos,y+2.48-drop,.288,a+.083,drop,.091,"#cbc8bd","blind")
                        if changes and i and a>.849 and (i+number+index*2+s+j)%9<changes:
                            f(pos,y+.217,.246,.748,.416,.358,IVORY,"compressor")
                            for q in range(4):f(pos,y+.258+.087*q,.44,.49,.038,.051,STEEL,"grille")
                        if number==48:
                            for q in range(5):f(pos,y+.271+.088*q,.121,bay*.732,.012,.021,"#c18671","mortar")
                if stage>=5 and number==42 and deck and not i and s>0 and changes:
                    f(pos,y+.429,.176,bay*.72,1.182,.135,"#b8b2a1","screen")
                    for q in range(5):f(pos,y+.518+q*.196,.249,bay*.705,.032,.069,"#9d9380","slat")
    def unit(left,right,back,front,index,first,last):
        m=(left+right)/2
        z=(back+front)/2
        span=right-left
        run=front-back
        h=height
        if stage>=2:
            h+=.24*(index%2)
            if number in (52,56) and index==2:h-=.268 if stage>=3 else .67
        box(m,0,z,span,h,run,BRICK[number] if stage>=2 else PLASTER)
        box(m,0,z,span,.437,run+.041,STONE,"base")
        if stage>=3:roof(left,right,back,front,h,index)
        else:box(m,h,z,span,.241,run+.26,ROOF[SECTIONS[number][3][index][4][0]] if stage>=2 else "#bdb5a8","roof")
        for s in (-1,1):
            f=face(m,front if s>0 else back,0,s)
            count=max(1,round(span/3.3))
            if stage>=4 and index in entries:count=max(1,round(span/4.83))
            if stage>=2:
                for q in range(count+1):
                    f((q/count-.5)*(span-.154),.414,.052,.154,h-.414,.166,IVORY,"pier")
                for i in range(n):
                    f(0,.381+i*P,.061,span,.228,.186,IVORY,"beam")
            if stage>=4:bays(f,span,count,index,s,h)
            for j in range(count if stage<4 else 0):
                pos=((j+.5)/count-.5)*span
                for i in range(n):
                    window(f,pos,1.329+i*P,min(1.71,span*.59/count))
            if first and s<0 or last and s>0:
                g=face(m+s*span/2,z,s,0)
                if stage>=5:
                    for side in (-1,1):
                        g(side*(run*.5-.147),0,.085,.293,h,.19,IVORY,"corner pier")
                        g(side*run*.307,0,.053,.138,h,.116,STONE,"joint strip")
                    if number in (40,42,48):
                        g(0,0,.063,2.027,h,.157,PLASTER,"end strip")
                    else:
                        g(run*.271,.052,.09,.118,h-.069,.187,STEEL,"drain")
                quiet=stage>=4 and ((s>0 and number in (38,52,56)) or (s<0 and number==56))
                for i in range(n):
                    if stage>=4:g(0,.387+P*i,.069,run,.231,.159,IVORY,"end beam")
                    if not quiet:
                        window(g,0,1.327+i*P,1.294,1.56,.132 if stage>=5 and number in (40,42,48) else 0)
                        if stage>=5 and number in (40,42,48):
                            g(0,1.222+i*P,.189,1.565,.104,.424,IVORY,"sill")
                            if run>10:
                                window(g,run*.219,1.557+i*P,.692,.992)
                                g(run*.219,1.423+i*P,.131,.866,.106,.298,IVORY,"sill")
                    else:
                        g(0,1.72+i*P,.044,.52,.217,.138,STEEL,"vent")
                        for k in range(3):g(0,1.742+i*P+k*.068,.119,.539,.026,.067,STONE,"louvre")
    runs=[(-.5,.5,-.5,.5)]
    if number==40:runs=[(-.5,.328,-.39,.447),(.328,.50,-.553,.262)]
    if number==48:runs=[(-.49,-.277,-.185,.569),(-.277,-.205,-.431,.569),(-.205,.509,-.431,.294)]
    if stage>=2:
        x0,cx,cz,fields=SECTIONS[number]
        runs=[]
        for x1,z0,ridge,z1,tone in fields:
            # Keep short end walls clear of 36, 54 and 58. Roof length is not
            # ground length when the view is oblique and eaves project.
            scale,shift=({38:(.88,-1.23),52:(.79,-1.11),56:(.876,-.392)}.get(number,(1,0))
                          if stage>=4 else (1,0))
            runs.append((((x0-cx)*scale+9*shift)/(9*W),((x1-cx)*scale+9*shift)/(9*W),
                         (z0-cz)/(9*D),(z1-cz)/(9*D)))
            x0=x1
    for idx,(left,right,z0,z1) in enumerate(runs):
        unit(w*left,w*right,d*z0,d*z1,idx,idx==0,idx==len(runs)-1)
    if stage>=3:junctions()
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,PLASTER,"roofMesh",0,0,0,mesh])
    return rows

def closeups(num,w,d,n):
    _,W,D,_,_=PLANS[num]
    _,cx,cz,fields=SECTIONS[num]
    idx={38:1,40:4,42:4,48:3,52:2,56:2}[num]
    x=((fields[idx-1][0]+fields[idx][0])/2-cx)*w/(9*W)
    z=(fields[idx][3]-cz)*d/(9*D)
    return [[x,1.76,z+12,0,2,36],[x+10,1.97*n,z+19,-11,0,43],
            [x+14,2.9*n+24,21,-33,-44,55],[x-11,2.9*n+21,-18,153,-46,53]]
