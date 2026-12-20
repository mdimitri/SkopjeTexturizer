"""ASNOM 102/100/98. Positive Z faces the row of survey cameras."""
import math

PLANS={
    102:("osm_38004416",20.9,22.0,8,217.34),
    100:("osm_38004414",20.6,22.4,8,215.16),
    98:("osm_38004413",20.3,22.6,8,215.36),
}
VIEWS={102:[4,2,3],100:[1,6,0],98:[5,0,2]}
EXTRA_VIEWS={102:[("osm_38004414",1)],100:[("osm_38004416",2),("osm_38004416",4)],
             98:[("osm_38004414",0)]}
FRAME,GLASS,DARK="#f0eee3","#66737e","#514d46"
WALL,CONCRETE="#e3e1d7","#c1beb4"
P=2.89


def build(number,width=None,depth=None,levels=None,changes=2,stage=4):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not (16<=w<=52 and 16<=d<=42 and 4<=n<=24 and 0<=changes<=4 and stage in range(6)):
        raise ValueError("outside family 19 limits")
    rows=[]
    mesh=dict(xyz=[],colors=[])
    n=int(n)
    h=.56+n*P
    brick={102:"#aa6351",100:"#b36b52",98:"#ad664d"}[number]
    roof="#a05c52" if number==98 else "#b2aa9c"
    def box(x,y,z,a,b,c,color,tag="wall",finish=None,roll=0,yaw=0):
        assert min(a,b,c)>0,(a,b,c,tag)
        row=[round(v,5) for v in (x,y+b/2,z,a,b,c)]+[color,tag,0,roll,yaw]
        if finish:row.append({"finish":finish})
        rows.append(row)
    def face(x,z,nx,nz):
        def f(u,y,t,a,b,c,col,tag="wall",finish=None):
            box(x+u*nz+t*nx,y,z-u*nx+t*nz,a if nz else c,b,c if nz else a,col,tag,finish)
        return f

    def window(f,u,y,w,h,t=0):
        f(u,y-.04,t+.03,w+.1,h+.08,.11,FRAME,"frame")
        f(u,y,t+.107,w,h,.058,GLASS,"pane","clear")
        f(u,y,t+.15,.055,h,.06,FRAME,"mullion")


    def cap(x,span,z,back,k):
        # The tile has four short roof runs, one of them cut diagonally at the street.
        depth=z-back
        trim="#75615a" if number!=100 else "#756e66"
        bands=(0,.212,.48,.718,1) if k<0 else (0,.231,.507,.785,1)
        tops=(.25,.78,.34,.15) if k<0 else (.22,.61,.38,.09)
        a,b=x-span*.5,x+span*.5
        def quad(A,B,C,D,color):
            for point in ((A,B,C) if C==D else (A,B,C,A,C,D)):mesh["xyz"].extend(point)
            mesh["colors"].extend([color]*(1 if C==D else 2))
        for i,step in enumerate(tops):
            lo=back+bands[i]*depth
            hi=back+bands[i+1]*depth
            color=("#a26159" if number==102 and i>=2 and k<0 else
                   "#87837b" if i==3 and k>0 and number!=98 else roof)
            box(x,h,(lo+hi)/2,span,step,hi-lo,WALL,"roof upstand")
            y=h+step
            if i==0:lo-=.25
            if i==3:hi+=.37
            rise=(.84 if i%2 else .63)+(.14 if number==98 else 0)
            e=y+.162
            high=e+rise
            l,r=a-(.28 if k<0 else 0),b+(.28 if k>0 else 0)
            if stage>=4 and i==0:
                # The pale rear bands stop short of the main ridge. Their
                # exposed portions are split independently on each wing.
                cut=lo+(hi-lo)*(.31 if k<0 else .42)
                break_x=l+(r-l)*(.63 if number==102 else .48)
                for j,(u,v) in enumerate(((l,break_x),(break_x,r))):
                    step_y=.21 if j==0 else .36
                    mid=(u+v)/2
                    box(mid,y,(cut+lo)/2,v-u,step_y,cut-lo,"#e0dbca","roof kerb")
                    box(mid,y+step_y,(cut+lo)/2,v-u,.109,cut-lo,
                        "#dfdac8" if j==(k<0) else "#c5bdaf","rear deck")
                    box(mid,y+step_y+.072,lo,v-u,.15,.13,FRAME,"rear edge")
                    box(mid,y+step_y+.072,cut,v-u,.14,.12,trim,"deck joint")
                lo=cut
            if stage>=4 and i>0:
                box(x,e-.114,lo,span,.138,.139,trim,"valley")
                if i==1:
                    box(x,e+rise-.115,hi-.07,span,.095,.135,FRAME,"ridge lip")
            # End ridge and front hip meeting the chimney side of the main shaft.
            L,R=(l,e,lo),(r,e,lo)
            U,V=(l,e,hi),(r,e,hi)
            A,B,C,D=(l,y,lo),(r,y,lo),(l,y,hi),(r,y,hi)
            if i==3 and k<0:
                J=(r,high,lo)
                quad(L,U,J,J,color)
                quad(J,U,V,V,"#934b41" if number!=100 else "#ae796b")
                quad(L,J,R,R,WALL)
                quad(J,V,R,R,WALL)
            else:
                M=(l,high,hi)
                N=(r,high,hi)
                quad(L,M,N,R,color)
                quad(U,V,N,M,WALL)
                quad(L,U,M,M,WALL)
                quad(R,N,V,V,WALL)
                box(x,high-.12,hi,span,.177,.146,trim,"ridge")
                for q in range(1,6):
                    u=l+(r-l)*q/6
                    quad((u,e+.015,lo),(u,high+.015,hi),
                         (u+.024,high+.015,hi),(u+.024,e+.015,lo),trim)
            quad(A,B,D,C,CONCRETE)
            for Q in ((A,L,R,B),(C,D,V,U),(A,C,U,L),(B,R,V,D)):
                quad(*Q,WALL)
            box(x,y+.028,lo,span,.124,.135,trim,"flashing")
            if i in (1,2):
                u=x-k*span*.184
                mid=(lo+hi)*.5
                box(u,e+rise*.25,mid,.39,.99,.42,CONCRETE,"flue")
                box(u,e+rise*.25+.93,mid,.56,.11,.58,DARK,"vent")
    def entry(f,gap,deep):
        width=min(1.81,gap*.46)
        f(0,0,deep/2,gap*.84,.51,deep,CONCRETE,"porch")
        for q in range(3):
            f(0,0,deep+.16+q*.32,gap*.84,.384-q*.128,.32,CONCRETE,"step")
        window(f,0,.51,width,2.52)
        f(0,2.636,.164,width,.071,.061,FRAME,"fanlight")
        for k in (-1,1):
            f(k*.093,1.21,.171,.038,.49,.089,DARK,"handle")
            f(k*(width*.5+.116),.51,.118,.145,2.62,.24,WALL,"jamb")
            f(k*gap*.395,.51,deep-.24,.08,2.42,.08,DARK,"support")
            f(k*gap*.395,1.29,deep*.5,.073,.064,deep,DARK,"rail")
        f(0,2.92,deep*.5,gap*.89,.167,deep+.19,"#587563" if number==98 else CONCRETE,"porch canopy")
        f(0,2.857,.66,.42,.074,.21,"#fff8dd","light")
        if stage>=4:
            f(0,2.819,deep+.058,gap*.92,.17,.12,"#536956" if number==98 else DARK,"porch edge")
            for k in (-1,1):
                f(k*gap*.395,0,deep-.24,.15,.62,.152,CONCRETE,"base")
                for q in range(3):
                    f(k*gap*.395,.51,deep*(.24+.19*q),.037,.82,.039,DARK,"rail post")
                f(k*(width*.5+.116),1.24,.265,.133,.46,.119,DARK,"intercom")
                f(k*gap*.395,2.8,deep/2,.083,.15,deep,FRAME,"return trim")
            for q in range(4):
                f(0,2.87,deep*(q+.5)/4,gap*.86,.062,.047,FRAME,"soffit")

    def accessories(f,u,y,b,i,k):
        if not changes or not i:return
        if (number+i*5+k)%11<changes:
            f(u,y+.32,.317,.65,.42,.46,"#d1cebe","condenser")
            for j in range(5):f(u,y+.378+.069*j,.55,.49,.028,.03,DARK,"grille")
            for r in (-1,1):f(u+r*.21,y+.27,.31,.06,.073,.448,DARK,"bracket")

    def apartment(f,run,k):
        # The 100 flank has pale transverse bands, brick piers and corner
        # terraces. Hold their depths while adding whole bays in long returns.
        terrace=min(3.76,run*.195)
        end=run/2-terrace/2-.05
        field=run-2*terrace-.1
        qty=max(2,round(field/3.27))
        bw=field/qty
        for j in range(qty):
            u=bw*(j+.5-qty/2)
            offset=.58 if j in (0,qty-1) else .23
            f(u,0,offset/2,bw,h,offset,brick if j in (0,qty-1) else WALL,"projected room")
            if stage>=4 and j in (0,qty-1):
                for s in (-1,1):
                    f(u+s*bw*.445,0,offset+.071,bw*.086,h,.17,brick,"brick pier")
                for q in range(n):
                    f(u,.56+(q+.92)*P,offset+.082,bw,.066,.19,CONCRETE,"lintel")
            for i in range(n):
                y=.56+i*P
                f(u,y+.02,offset+.046,bw,.18,.13,FRAME,"band")
                f(u,y+.21,offset+.044,bw*.74,.72,.125,CONCRETE,"sill panel")
                window(f,u,y+.97,bw*.722,1.56,offset)
                if stage>=3:
                    f(u,y+2.55,offset+.119,bw*.764,.158,.22,WALL,"roller")
                    if changes and (i+number+3*j+k)%7<changes:
                        f(u,y+1.67,offset+.169,bw*.73,.92,.106,"#c0c3b9","blind")
        for q in (-1,1):
            u=end*q
            depth=1.36 if number==100 else 1.24
            if stage>=4:depth+=(.158 if q*k<0 else -.092)
            for i in range(n):
                y=.56+i*P
                closed=not i or (changes and (i+number+3*q+k)%8<changes)
                f(u,y,depth*.5,terrace,.198,depth,FRAME,"slab")
                if stage>=3 and i==n-1 and q*k<0:closed=False
                if stage>=4 and number==100 and i>=n-2:closed=False
                if closed:
                    f(u,y+.198,depth*.5,terrace,P-.198,depth,brick,"enclosure")
                    window(f,u,y+.98,terrace*.84,1.52,depth)
                    if stage>=4:
                        for sign in (-1,1):
                            f(u+sign*terrace*.232,y+.98,depth+.147,.064,1.5,.063,FRAME,"divider")
                        f(u,y+.89,depth+.105,terrace*.91,.091,.32,FRAME,"sill")
                    if stage>=3:
                        f(u,y+2.45,depth+.167,terrace*.91,.15,.19,WALL,"header")
                        f(u,y+1.77,depth+.164,terrace*.88,.04,.06,FRAME,"sash")
                        if changes and i:
                            f(u,y+1.72,depth+.22,terrace*.862,.69,.096,"#d4d2c8","blind")
                else:
                    window(f,u,y+.25,terrace*.785,2.14)
                    if stage>=3 and changes and (i+k+q)%6<changes:
                        if stage>=5:
                            for bracket in (-1,1):
                                f(u+bracket*terrace*.376,y+P-.21,depth*.38,.116,.107,depth*.78,CONCRETE,"blind stay")
                        f(u,y+P-.23,depth*.76,terrace-.19,.236,.21,FRAME,"roller")
                        f(u,y+P-.94,depth*.76,terrace-.28,.79,.07,"#b5b4a1","shade")
                    f(u,y+.192,depth-.072,terrace,.71,.143,brick,"brick apron")
                    if stage>=4:
                        f(u,y+.864,depth-.06,terrace+.033,.067,.206,CONCRETE,"coping")
                        if stage>=5:
                            for row in range(6):
                                for cell in range(3+(row%2)):
                                    f(u+(cell-(2+row%2)/2)*terrace*.25,y+.196+row*.116,depth,.016,.111,.014,"#be846b","head joint")
                            if changes and number==100 and i==n-2 and q<0:
                                f(u,y+.93,depth-.077,terrace*.82,.181,.274,"#795345","trough")
                                f(u,y+1.106,depth-.077,terrace*.78,.091,.215,"#60694e","foliage")
                        for row in range(1,6):
                            f(u,y+.194+row*.116,depth,terrace-.022,.011,.014,"#c18a75","mortar")
                        if changes and (i+number+k)%6<changes:
                            f(u,y+.199,depth-.327,terrace*.59,.31,.272,"#96684d","planter")
                        for j in range(6):
                            f(u+(j-2.5)*terrace*.158,y+.913,depth-.078,.037,.27,.043,DARK,"picket")
                    for side in (-1,1):
                        edge=u+side*(terrace/2-.064)
                        f(edge,y+.192,depth/2,.129,.71,depth,brick,"return")
                        f(edge,y+1.175,depth/2,.069,.061,depth,DARK,"rail")
                    for j in range(7):
                        f(u+(j-3)*terrace*.158,y+.87,depth-.078,.045,.36,.058,DARK,"post")
                    f(u,y+1.175,depth-.078,terrace,.061,.084,DARK,"rail")
            f(u,h-.165,depth*.53,terrace+.06,.164,depth+.26,FRAME,"eaves")

    def tower(x,span,group):
        # The central head extends beyond the stair shaft to carry three vents.
        core=min(3.84,span*.182)
        gap=core+.14
        edge=(span-gap)/2
        front=d*.46
        rear=-d*.43
        link=front-(1.4 if stage else 0)
        box(x,0,(link+rear)/2,gap,h,link-rear,CONCRETE,"link")
        if stage>=2:
            box(x,0,front-1.11,core*.53,h,2.67,WALL,"shaft")
            box(x,.31,link+.041,gap,h-.31,.115,"#595952","stair recess")
            for k in (-1,1):
                box(x+k*(core*.5-.076),h-.05,front-1.6,.15,3.54,4.12,WALL,"lift wall")
                box(x+k*(core*.5-.076),h+3.46,front-1.6,.18,.085,4.21,DARK,"coping")
        else:box(x,0,front-.9,core*.53,h,2.38,WALL,"shaft")
        box(x,h,front-1.6,core,3.18,4.0,CONCRETE,"lift head")
        box(x,h+3.18,front-1.6,core+.12,.15,4.14,DARK,"cap")
        for k in (-1,0,1):
            box(x+k*core*.264,h+.42,front+.435,core*.129,.73,.11,DARK,"vent")
        if stage>=3:
            box(x,h+.014,-.88,gap,.186,d*.53,CONCRETE,"valley deck")
            if stage>=4:
                for k in (-1,1):
                    box(x+k*core*.32,h+3.332,front-1.6,.083,.121,4.14,CONCRETE,"cap return")
                    box(x+k*gap*.41,h+.197,-.143*d,.099,.085,.204*d,CONCRETE,"channel")
                for q in (-1,0,1):
                    for j in range(3):
                        box(x+q*core*.264,h+.481+j*.24,front+.51,core*.134,.049,.119,CONCRETE,"vent bar")
            box(x,h+.195,.098*d,gap,.57,d*.17,CONCRETE,"link riser")
            box(x,h+.754,.098*d,gap+.08,.121,d*.175,"#a76757" if number!=100 else "#958777","cross roof")
            for k in (-1,1):
                box(x+k*(gap*.5-.085),h+.19,-.88,.125,.23,d*.53,DARK,"flashing")
            entry(face(x,front+.225,0,1),gap,1.52)
        for s in (-1,1):
            ff=face(x,s*0+(link if s>0 else rear),0,s)
            for i in range(n):
                y=.56+i*P
                if stage>=3 and not i:
                    if s<0:entry(ff,gap,1.18)
                    continue
                if s<0:window(ff,0,y+.89,gap*.63,1.52)
                else:
                    for side in (-1,1):window(ff,side*gap*.39,y+.46,gap*.135,1.95,.096 if stage>=2 else 0)
        for k in (-1,1):
            cx=x+k*(gap+edge)*.5
            z=front-(.59 if k>0 and stage else 0)
            back=rear+(.42 if k<0 and stage else 0)
            run=z-back
            box(cx,0,(z+back)/2,edge,h,run,WALL,"wing")
            if stage>=3:cap(cx,edge,z,back,k)
            else:box(cx,h,(z+back)/2,edge+.18,.29,run+.56,roof,"wing cap")
            f=face(cx,z,0,1)
            u=-k*edge*.315
            f(u,0,.033,edge*.183,h,.095,brick,"infill")
            for i in range(n):
                y=.56+i*P
                window(f,u,y+1.08,min(1.27,edge*.147),1.53,.1)
                if stage>=3:
                    accessories(f,u,y,edge*.147,i,k)
                    if stage>=4:
                        for q in (1,3,5,7):
                            f(u,y+q*.116,.089,edge*.173,.012,.024,"#bc806b","mortar")
                        if i==n-1:f(k*.091*edge,h-.086,.196,edge*.76,.147,.45,FRAME,"cornice")
                    f(k*edge*.108,y,.013,edge*.572,.036,.045,"#b0aea5","concrete joint")
                if stage>=2:
                    f(u,y+.986,.155,edge*.192,.084,.338,FRAME,"sill")
                    f(u,y+2.663,.151,edge*.2,.122,.254,WALL,"roller")
                    if changes and (i+number+k)%6<changes:
                        f(u,y+1.59,.257,edge*.169,1.084,.129,"#c7c7bb","blind")
            if stage>=2:
                for q in (-1,1):f(u+q*edge*.101,0,.079,.12,h,.168,FRAME,"return")
            b=face(cx,back,0,-1)
            for q in (-1,1):
                if stage>=3:
                    b(q*edge*.235,0,.048,edge*.302,h,.117,brick if q==k else CONCRETE,"rear panel")
                    if stage>=4:
                        b(q*edge*.235,0,.24,edge*.302,h,.429,brick if q==k else CONCRETE,"rear bay")
                for i in range(n):
                    t=.454 if stage>=4 else .113 if stage>=3 else 0
                    if stage>=5 and q==k and number in (98,102):
                        pos=q*edge*.235
                        y=.56+i*P
                        width=edge*(.24 if number==102 else .19)
                        window(b,pos,y+1.02,width,1.49,t)
                        if number==102:
                            b(pos+width*.173,y+1.02,.593,.075,1.49,.129,FRAME,"rear sash")
                            b(pos,y+2.538,.557,width+.125,.117,.386,CONCRETE,"rear hood")
                        else:
                            b(pos,y+2.015,.605,width+.035,.079,.119,FRAME,"rear transom")
                            for edge_sign in (-1,1):
                                b(pos+edge_sign*width*.53,y+.993,.524,.096,1.594,.219,FRAME,"rear reveal")
                    else:window(b,q*edge*.235,.56+i*P+1.02,edge*.215,1.49,t)
                    if stage>=3:
                        b(q*edge*.235,.56+i*P+.91,.51 if stage>=4 else .169,edge*.242,.089,.37,FRAME,"ledge")
                        if stage>=4:
                            if changes and (i+number+k*q)%8<changes:
                                b(q*edge*.235,.56+i*P+1.91,.612,edge*.221,.66,.099,FRAME,"blind")
                        else:accessories(b,q*edge*.235,.56+i*P,edge*.215,i,k*q)
            side=face(x+k*span*.5,(z+back)/2,k,0)
            if stage>=2:
                if group==(0 if k<0 else count-1):apartment(side,run,k)
                continue
            size=run*.244
            for sign in (-1,1):
                slot=sign*run*.244
                side(slot,0,.054,size*.44,h,.123,brick,"brick bay")
                for i in range(n):
                    y=.56+i*P
                    window(side,slot,y+1.04,size*.39,1.51,.122)
                    u=sign*run*.405
                    window(side,u,y+.21,size*.49,2.25)
                    if stage:
                        side(u,y,.61,size*.68,.18,1.27,FRAME,"slab")
                        side(u,y+.18,1.21,size*.68,.89,.118,brick,"guard")
                        for sign2 in (-1,1):
                            side(u+sign2*size*.326,y+.18,.61,.087,.89,1.27,brick,"guard")
    count=max(1,round(w/22)) if stage>=2 else max(1,int(w/18))
    span=w/count
    for j in range(count):
        tower((j+.5-count*.5)*span,span,j)
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,WALL,"roofMesh",0,0,0,mesh])
    return rows
