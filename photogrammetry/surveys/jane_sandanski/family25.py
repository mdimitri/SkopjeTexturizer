"""ASNOM inner low blocks. Contextual candidates with satellite-derived volume ordering."""
import math

PLANS={
    86:("osm_136175233",35.6,18.6,4,127.99),
    88:("osm_136175229",40.0,20.4,4,127.83),
    90:("osm_136175230",63.4,16.0,4,212.92),
    92:("osm_136175231",57.6,18.6,4,215.78),
    94:("osm_136175232",73.7,19.1,4,123.73),
}
# Target 88 has no planned frames. Borrow camera poses, never a neighbour's identity.
EXTRA_VIEWS={88:[("osm_40012373",7),("osm_53724725",4),("osm_136175234",5)],
             86:[("osm_53724741",10),("osm_53724739",4)],
             90:[("osm_136175227",2),("osm_53724725",4)]}
VIEWS={86:[1,5,6],88:[0,1,2],90:[0,5,6],92:[4,7,9],94:[1,5,14]}
IVORY,PLASTER,STONE,STEEL,GLASS="#eeeae0","#dcdad2","#aba699","#645e55","#6b7880"
P=2.91

# Coordinates in doubled local tile crops. Each interval ends at x1.
# (x1, back, front, split ridge neighbourhood, rear finish, front finish)
# This preserves the order of the sections when the footprint is resized.
FIELDS={
 86:(182,[(237,137,251,191,"L","L"),(300,94,251,159,"R","L"),
          (348,94,166,126,"R","R"),(378,94,193,157,"R","B"),
          (449,49,203,129,"R","B"),(488,49,284,132,"R","B"),
          (555,122,268,203,"R","R"),(602,122,251,191,"R","B")]),
 88:(183,[(226,152,260,209,"S","G"),(292,143,283,224,"S","G"),
          (342,61,301,145,"L","G"),(402,61,219,145,"L","G"),
          (438,111,203,163,"S","S"),(488,109,211,172,"L","G"),
          (548,109,260,172,"S","B"),(610,147,254,196,"L","S")]),
 90:(137,[(185,178,312,236,"S","G"),(251,179,339,272,"S","G"),
          (287,116,354,201,"L","S"),(360,125,280,201,"L","G"),
          (386,187,269,223,"G","G"),(422,169,284,218,"L","L"),
          (493,174,327,244,"L","L"),(530,106,340,185,"L","L"),
          (603,119,272,188,"L","B"),(636,149,265,186,"S","B")]),
 92:(96,[(145,201,323,259,"R","R"),(211,199,352,283,"S","G"),
          (250,138,363,214,"L","G"),(316,139,287,213,"S","L"),
          (405,174,288,232,"L","L"),(456,146,290,207,"S","L"),
          (535,135,237,196,"S","G"),(604,136,283,219,"L","S"),
          (657,65,303,145,"L","G"),(724,86,230,151,"L","G"),(760,110,224,160,"G","G")]),
 94:(91,[(154,175,280,226,"S","S"),(206,136,284,226,"S","G"),
          (263,136,225,199,"L","G"),(324,145,255,190,"B","G"),
          (379,108,257,194,"R","G"),(459,108,222,172,"R","B"),
          (492,86,224,149,"L","G"),(531,89,226,154,"L","L"),
          (590,68,307,154,"L","G"),(645,148,291,233,"L","G"),(691,151,280,228,"L","S")])
}
COLORS={"L":"#c7c1af","S":"#b3a897","G":"#898988","B":"#886058","R":"#a76353"}

def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w=W if width is None else width
    d=D if depth is None else depth
    n=N if levels is None else levels
    if not (25<=w<=120 and 14<=d<=42 and 3<=n<=15 and n==int(n)
            and 0<=changes<=4 and stage in range(1,6)):
        raise ValueError("outside family 25 limits")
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
        _,back,front,pivot,a,b=FIELDS[number][1][idx]
        z0-=.215
        z1+=.215
        line=z0+(z1-z0)*(pivot-back)/(front-back)
        pitch={86:.157,88:.115,90:.134,92:.122,94:.141}[number]
        peak=h+.23+min(2.11,pitch*min(line-z0,z1-line))
        def quad(a,b,c,d,paint):
            for point in (a,b,c,a,c,d):mesh["xyz"].extend(point)
            mesh["colors"].extend([paint,paint])
        for side,edge in ((-1,left),(1,right)):
            joins.setdefault(round(edge,7),{})[side]=(h,z0,line,z1,peak)
        for side,end,tone in ((-1,z0,a),(1,z1,b)):
            near,far=sorted([end,line])
            low,high=(h+.23,peak) if side<0 else (peak,h+.23)
            quad((left,low,near),(left,high,far),(right,high,far),(right,low,near),COLORS[tone])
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
        if idx in {86:(0,3,4,6),88:(1,3,5,6),90:(1,3,5,6,8),92:(1,3,5,7,9),94:(0,2,4,5,8,9)}[number]:
            for m in ((-.18,.18) if span>=5.2 else (0,)):
                box(center+span*m,peak-.18,line,.51,.627,.526,STONE,"flue")
                box(center+span*m,peak+.44,line,.673,.107,.687,STEEL,"vent cap")

    # Recessed stair bays face the approach. Balconies move to broad outer fields.
    stairs={86:{3,6},88:{1,4,6},90:{1,5,8},92:{1,4,7,9},94:{1,5,8}}[number]
    decks={86:{0,1,4,5,7},88:{0,2,3,5,7},90:{0,2,3,6,7,9},
           92:{0,2,3,5,8,10},94:{0,3,4,6,9,10}}[number]
    rail={86:"#ac6657",88:"#8f8676",90:"#9d9182",92:"#a5675b",94:"#8b7871"}[number]
    field={86:"#9da9a9",88:"#969f9e",90:"#aaaba0",92:"#9ba6ac",94:"#adb2ad"}[number]

    def terrace(f,u,y,a,idx,i,s):
        reach={86:1.41,88:1.22,90:1.33,92:1.478,94:1.39}[number]
        f(u,y,reach/2,a,.179,reach+.026,IVORY,"slab")
        window(f,u,y+.21,a*.713,2.184)
        seed=(idx*5+i*3+number+s*2)%11
        if stage>=5 and changes and seed<changes+(number in (88,94)):
            f(u,y+.17,reach-.075,a,.729,.16,rail if number!=88 else STONE,"apron")
            window(f,u,y+.948,a-.189,1.732,reach-.119)
            for k in (-1,1):
                f(u+k*(a/2-.053),y+.17,reach/2,.095,.749,reach,IVORY,"cheek")
                f(u+k*(a/2-.053),y+.895,reach/2,.091,1.898,reach,GLASS,"pane","clear")
                f(u+k*a*.25,y+.909,reach+.021,.055,1.818,.096,IVORY,"vertical")
            f(u,y+P-.183,reach/2,a+.035,.188,reach+.13,IVORY,"head")
            f(u,y+1.689,reach+.066,a,.068,.071,IVORY,"sash")
            if seed==0:f(u,y+2.013,reach+.07,a-.147,.743,.103,"#cdc6b6","blind")
            return
        if stage>=5 and changes:
            if seed in (6,7):
                f(u,y+.174,reach-.329,a*.531,.277,.31,"#936853","planter")
                f(u,y+.447,reach-.329,a*.479,.159,.299,"#68734b","foliage")
            if seed==8 or (number==90 and idx==6 and i==2):
                f(u,y+2.638,reach*.551,a-.105,.111,reach*1.133,"#dbd0b1","awning")
                f(u,y+2.491,reach*1.078,a-.09,.163,.092,"#ad9772","valance")
        for k in (-1,1):
            f(u+k*(a/2-.063),y+.173,reach/2,.12,.965,reach,IVORY,"cheek")
        f(u,y+.17,reach-.049,a,.175,.11,rail,"toe")
        f(u,y+1.116,reach-.042,a,.071,.089,STEEL,"rail")
        count=round(a/.234)
        for j in range(count):
            f(u+a*((j+.5)/count-.5),y+.324,reach-.042,.039,.819,.046,STEEL,"picket")
        if number in (86,92) or idx%2:
            f(u,y+.475,reach+.025,a*.74,.52,.112,rail,"apron")
            for k in (-1,1):
                f(u+k*a*.285,y+.067,reach+.064,.134,.946,.126,IVORY,"strap")
        if i==n-1:
            f(u,y+P-.161,reach/2,a+.132,.158,reach+.13,IVORY,"terrace cover")

    def vestibule(f,u,a):
        f(u,0,.588,a,.287,1.215,STONE,"platform")
        f(u,0,1.337,a,.14,.319,STONE,"step")
        f(u,.276,.074,a,2.497,.162,STEEL,"portal")
        for k in (-1,1):
            f(u+k*a*.211,.36,.176,a*.389,1.977,.067,"#465860","pane","clear")
            f(u+k*(a/2-.08),.278,.392,.161,2.509,.81,IVORY,"entry reveal")
            f(u+k*.08,.977,.233,.051,.568,.091,IVORY,"handle")
        f(u,2.41,.181,a*.802,.284,.064,GLASS,"pane","clear")
        f(u,2.769,.877,a+.169,.182,1.85,rail,"canopy")
        f(u,2.673,.741,.467,.112,.187,"#ffebc1","light")
        if stage>=5:
            f(u,2.733,1.751,a+.236,.237,.147,IVORY,"visor")
            for k in (-1,1):
                f(u+k*(a/2-.153),2.602,.79,.144,.174,1.498,STEEL,"bracket")
            if number in (86,92):
                f(u,2.966,.793,a+.1,.112,1.602,rail,"porch coping")
                f(u,2.927,.793,a+.127,.079,1.654,STONE,"bed")
            elif number==94:
                f(u,2.379,.235,a*.77,.068,.089,IVORY,"transom")
                f(u,.294,.209,a-.26,.18,.091,STONE,"kick plate")
        f(u+a/2-.081,1.14,.795,.13,.334,.086,STEEL,"intercom")

    def elevation(f,span,idx,s,h):
        stair=idx in stairs and s>0 and span>1.91
        deck=idx in decks if s>0 else idx in stairs or idx%3==2
        count=max(1,round(span/(4.52 if deck else 3.27)))
        bay=span/count
        for j in range(count):
            u=(j+.5-count/2)*bay
            entry=stair and j==count//2
            openbay=deck and bay>=2.31 and (count<3 or j%3!=1)
            a=min(1.462 if entry else 1.77,bay*.584)
            if entry:
                vestibule(f,u,min(2.526,bay*.83))
                f(u,3.028,.052,a+.35,h-3.028,.125,field,"core")
            elif not openbay:
                f(u,.413,.041,a+.235,h-.413,.094,field if j%2==0 else IVORY,"spandrel")
            for i in range(n):
                y=.421+i*P
                if entry:
                    if i:
                        window(f,u,y+.276,a,2.18,.107)
                        f(u,y+1.39,.264,a+.05,.088,.09,IVORY,"transom")
                elif openbay and i:
                    terrace(f,u,y,min(bay*.874,4.52),idx,i,s)
                else:
                    t=.069 if not openbay else 0
                    window(f,u,y+.896,a,1.56,t)
                    if stage>=5 and changes and not openbay:
                        seed=(i*3+j+idx*7+s+number)%13
                        if seed<changes:
                            f(u,y+2.389,t+.109,a+.139,.143,.254,IVORY,"roller")
                            drop=.52+.274*(seed%4)
                            f(u,y+2.417-drop,t+.211,a+.054,drop,.074,"#c4c0af","blind")
                        if seed in (7,11) and i and a>.76:
                            f(u,y+.177,.171,.735,.439,.395,IVORY,"compressor")
                            for q in range(4):f(u,y+.229+.091*q,.384,.517,.038,.071,STEEL,"grille")
                    f(u,y+.794,t+.122,a+.213,.098,.356,IVORY,"sill")
    def unit(l,r,z0,z1,idx,left,right):
        x=(l+r)/2
        span=r-l
        mid=(z0+z1)/2
        h=height
        if stage>=3:h+=(.0,.326,.0,.593)[(idx+number//2)%4]
        box(x,0,mid,span,h,z1-z0,PLASTER)
        box(x,0,mid,span,.424,z1-z0+.066,STONE,"plinth")
        if stage>=3:roof(l,r,z0,z1,h,idx)
        else:box(x,h,mid,span,.237,z1-z0+.318,COLORS[FIELDS[number][1][idx][4]] if stage>=2 else "#b6ad98","roof")
        for s in (-1,1):
            f=face(x,z1 if s>0 else z0,0,s)
            count=max(1,round(span/3.41))
            if stage>=4:elevation(f,span,idx,s,h)
            for j in range(count if stage<4 else 0):
                u=span*((j+.5)/count-.5)
                for i in range(n):
                    y=.421+i*P
                    window(f,u,y+.884,min(1.71,.603*span/count))
            if left and s<0 or right and s>0:
                g=face(x+s*span*.5,mid,s,0)
                for i in range(n):
                    if stage<5:window(g,0,1.321+i*P,1.253)
                    else:
                        run=z1-z0
                        y=.421+i*P
                        g(0,y,.031,run,.068,.08,STONE,"joint")
                        g(0,y+.066,.046,1.683,P-.071,.107,field,"panel")
                        window(g,0,y+.91,1.253,1.464,.093)
                        g(0,y+.824,.177,1.44,.102,.382,IVORY,"sill")
                        if run>=10 and number in (86,90,94):
                            u=run*(.291 if number!=90 else -.284)
                            window(g,u,y+1.215,.707,1.032)
                            g(u,y+1.115,.137,.945,.099,.302,IVORY,"sill")
                        elif number in (88,92):
                            g(-run*.327,y+1.735,.044,.393,.217,.108,STEEL,"vent")
                            for q in range(3):g(-run*.327,y+1.756+q*.067,.112,.433,.026,.072,STONE,"louvre")
    runs=[(-.552,-.278,-.061,.451),(-.278,.448,-.541,.451)] if number==94 else [(-.5,.5,-.5,.5)]
    if stage>=2:
        x0,fields=FIELDS[number]
        runs=[]
        for x1,y0,y1,split,back,front in fields:
            runs.append(((x0-400)/(9*W),(x1-400)/(9*W),(y0-190)/(9*D),(y1-190)/(9*D)))
            x0=x1
    for idx,(left,right,z0,z1) in enumerate(runs):
        unit(w*left,w*right,d*z0,d*z1,idx,idx==0,idx==len(runs)-1)
    if stage>=3:junctions()
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,PLASTER,"roofMesh",0,0,0,mesh])
    return rows

def closeups(num,w,d,n):
    idx={86:3,88:4,90:5,92:4,94:5}[num]
    _,W,D,_,_=PLANS[num]
    fields=FIELDS[num][1]
    x=((fields[idx-1][0]+fields[idx][0])/2-400)*w/(9*W)
    z=(fields[idx][2]-190)*d/(9*D)
    return [[x,1.81,z+13,0,3,37],[x+10,2.1*n,z+23,-9,0,42],
            [x+12,2.9*n+24,24,-29,-42,54],[x-11,2.9*n+23,-24,154,-44,55]]
