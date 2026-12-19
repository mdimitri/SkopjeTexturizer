"""ASNOM 116, 112 and the intervening low rise 110. Positive Z toward the street."""
import math

PLANS={
    116:("osm_40012373",19.8,20.8,11,217.3),
    112:("osm_136175226",19.5,19.5,11,217.6),
    110:("osm_136175227",21.6,15.55,5,213.0),
}
EXTRA_VIEWS={112:[("osm_136175234",5)],110:[("osm_136175228",6),("osm_136175226",7)]}
VIEWS={116:[5,1,7],112:[0,9,7],110:[7,8,2]}
WHITE,GRAY,BLUE,GLASS="#e6e5dc","#afaca0","#8e9da5","#64737d"
FRAME,DARK,ROSE="#efece2","#574b49","#a76264"
P=2.86


def build(number,width=None,depth=None,levels=None,changes=2,stage=3):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not (14<=w<=48 and 14<=d<=40 and 4<=n<=25 and 0<=changes<=4 and stage in range(4)):
        raise ValueError("outside family 16 limits")
    rows=[]
    mesh=dict(xyz=[],colors=[])
    n=int(n)
    h=.48+n*P
    low=number==110
    pink=number==112
    steel="#6b3b40" if pink else "#81867f"
    rail=ROSE if pink else WHITE
    roof="#a75e51" if number==116 else "#b1a99e"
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

    def shed(x1,x2,z1,z2,H,rise,col,trim):
        # Paired fields share the high edge at z1. Perimeter fascias follow
        # the same rake, including the small stepped rear returns.
        def quad(a,b,c,d,paint):
            for v in (a,b,c,a,c,d):mesh["xyz"].extend(v)
            mesh["colors"].extend([paint,paint])
        z0,z3=sorted((z1,z2))
        A,B,C,D=(x1,H,z0),(x1,H,z3),(x2,H,z3),(x2,H,z0)
        left=H+.21+(rise if z0==z1 else 0)
        right=H+.21+(rise if z3==z1 else 0)
        E,F,G,J=(x1,left,z0),(x1,right,z3),(x2,right,z3),(x2,left,z0)
        quad(E,F,G,J,col)
        quad(A,D,C,B,WHITE)
        for pts in ((A,B,F,E),(B,C,G,F),(C,D,J,G),(D,A,E,J)):
            quad(*pts,WHITE)
        box((x1+x2)/2,H-.04,z2,x2-x1,.24,.14,trim,"fascia")
        count=max(3,round((x2-x1)/1.31))
        for q in range(1,count):
            x=x1+(x2-x1)*q/count
            quad((x,left+.01,z0),(x,right+.01,z3),(x+.032,right+.01,z3),(x+.032,left+.01,z0),trim)

    def portal(f,u,width,t=0):
        width=min(1.86,width)
        window(f,u,.4,width,2.24,t)
        for k in (-1,1):
            f(u+k*.091,1.08,t+.164,.04,.48,.087,DARK,"handle")
            f(u+k*(width*.5+.08),.39,t+.098,.08,2.36,.21,GRAY,"jamb")
        f(u,2.33,t+.156,width,.057,.091,FRAME,"fanlight")
        f(u,2.75,t+.71,width+.41,.129,1.53,GRAY,"porch")
        f(u,2.67,t+.49,.36,.086,.2,"#f8e9be","light")
        for q in range(3):
            f(u,0,t+.49+.14*q,width+.21,.4-.13*q,1.02+.28*q,GRAY,"step")

    def resident(f,u,y,size,i,side,t):
        if not changes or not i:return
        if (i*3+number+side)%8<changes:
            drop=.48+.31*((i+side)%3)
            f(u,y+2.55-drop,t+.2,size+.04,drop,.121,"#d4d2c9","blind")
        if (side<0 and pink and i<=6) or (i*5+number+side)%11<changes:
            f(u,y+.29,t+.194,.65,.41,.42,"#c4c0b7","condenser")
            for j in range(4):f(u,y+.37+.071*j,t+.401,.49,.033,.031,DARK,"grille")
            for k in (-1,1):f(u+.21*k,y+.23,t+.185,.052,.079,.41,DARK,"bracket")

    def terrace(f,y,size,out,i,seed):
        # Nested door and window groups behind narrow cantilevers or long loggias.
        edge=out-.078
        bar="#6c4740" if low else "#543b3b" if pink else "#ede8db"
        body="#e0cfb7" if low else rail
        f(0,y,out/2,size,.184,out,body,"slab")
        closed=changes and not low and (i+seed*3)%10<changes
        if stage>=3 and i:
            if low:closed=False
            elif changes==2 and seed==1:closed=i in ((3,8) if pink else (2,4,10))
        if not i or closed:
            f(0,y+.184,out*.49,size,P-.184,out*.98,body,"infill")
            window(f,0,y+.98,size*.86,1.56,out*.98)
            if stage==3 and i and not low:
                f(0,y+1.79,out*.98+.146,size*.879,.043,.071,FRAME,"cross rail")
            if low:
                for k in (-1,1):
                    f(k*size*.218,y+.98,out*.98+.15,.061,1.56,.061,FRAME,"mullion")
            return
        f(0,y+.184,.022,size*.98,P-.184,.076,"#887d70","lining")
        if low:
            window(f,-size*.226,y+.2,size*.364,2.25,.071)
            window(f,size*.198,y+.84,size*.376,1.54,.071)
        else:
            window(f,0,y+.21,size*.81,2.21,.071)
        f(0,y+.184,edge,size,.216,.139,body,"toe")
        for t in (.43,1.035,1.21):
            f(0,y+t,edge,size,.057,.058,bar,"rail")
        cnt=max(4,round(size/.18))
        for q in range(cnt+1):
            f((q/cnt-.5)*(size-.09),y+.38,edge,.035,.856,.041,bar,"picket")
        for k in (-1,1):
            u=k*(size*.5-.057)
            if low:
                f(u,y+.19,out/2,.112,P-.19,out,WHITE,"balcony end")
            else:
                f(u,y+.18,out/2,.114,.34,out,body,"side guard")
                f(u,y+1.21,out/2,.072,.054,out,bar,"return rail")
                for q in range(6):
                    f(u,y+.46,(q+.5)*out/6,.036,.77,.038,bar,"picket")
        if stage>=3 and changes and (low and i==n-1 or (i+number+seed)%7<changes):
            f(0,y+P-.21,out*.76,size-.21,.22,.21,"#a4a493","awning roller")
            f(0,y+P-1.,out*.76,size-.31,.84,.075,"#858c84" if low else "#d2ccc1","shade")
        if i==n-1:
            f(0,h-.107,out*.55,size+.12,.114,out+.21,DARK,"awning")

    def flight(f,y,size,out):
        window(f,0,y+.24,size-.38,2.13)
        f(0,y,out/2,size,.17,out,rail,"slab")
        f(0,y+.17,out-.06,size,.88,.12,rail,"parapet")
        for s in (-1,1):
            f(s*(size/2-.055),y+.17,out/2,.11,.88,out,rail,"return")

    def street(f,size,is_stair=False,seed=1):
        if is_stair:
            for k in (.205,.392):
                u=size*k
                f(u,0,.03,.146*size,h,.105,"#b7bfc0","strip")
                if stage>=2:
                    for side in (-1,1):
                        f(u+side*size*.078,.31,.095,.123,h-.31,.23,WHITE,"rib")
                for i in range(n):
                    window(f,u,.48+i*P+1.02,min(1.02,size*.108),1.36,.09)
                    if stage==3 and changes and (i+seed+int(k*10))%6<changes:
                        f(u,.48+i*P+1.82,.278,min(1.02,size*.108),.57,.14,"#d0cdc3","blind")
            if stage==3:
                portal(f,-size*.2,size*.31)
                for i in range(1,n):
                    f(-size*.048,.48+i*P+1.51,.059,.19,.19,.141,DARK,"vent")
        else:
            width=min(2.64,size*.294)
            for s in (-1,1):
                u=size*s*.288
                f(u,0,.03,size*.238,h,.12,BLUE,"spandrel")
                for i in range(n):
                    y=.48+i*P
                    window(f,u,y+1.09,size*.206,1.48,.1)
                    if stage==3:
                        f(u,y+1.012,.21,size*.23,.08,.28,FRAME,"sill")
                        f(u,y+2.609,.19,size*.234,.153,.183,GRAY,"hood")
                        resident(f,u,y,size*.206,i,s,.1)
            for i in range(n):
                if stage>=2:terrace(f,.48+i*P,width,1.42 if pink else 1.31,i,seed)
                else:flight(f,.48+i*P,width,1.34)

    count=max(1,round(w/20))
    for group in range(count):
        span=w/count
        x=span*(group+.5-count/2)
        if low:
            z=d/2-1.6
            box(x,0,0,span,h,2*z,WHITE,"slab block")
            if stage==3:
                ridge=d*.053
                for s in (-1,1):
                    shed(x-span/2,x+span/2,ridge,s*(d/2+.24),h,1.17,
                         "#aca99d" if s>0 else "#c6c2b9","#7b7a70")
                    xvent=x+s*span*.254
                    box(xvent,h+.93,ridge+.74,.46,.74,.46,GRAY,"flue")
                    box(xvent,h+1.67,ridge+.74,.59,.092,.59,DARK,"cap")
                    if group==(0 if s<0 else count-1):
                        end=face(x+s*span/2,0,s,0)
                        qty=max(1,round(d/10))
                        for q in range(qty):
                            u=(q+.5-qty/2)*d*.69/qty
                            for i in range(n):window(end,u,1.68+i*P,.73,1.19)
                box(x,h+1.332,ridge,span,.13,.19,"#716e64","ridge")
            else:box(x,h,0,span+.18,.23,d,GRAY,"eave")
            for s in (-1,1):
                f=face(x,s*z,0,s)
                if stage==3:
                    portal(f,0,span*.116)
                for k in (-1,1):
                    if stage>=2:
                        f(k*span*.133,0,.67,span*.101,h,1.34,"#c3c4bd","projected bay")
                        f(k*span*.081,0,.8,.126,h,1.61,"#e6c6b8","return")
                    for i in range(n):
                        y=.48+i*P
                        if stage>=2:
                            window(f,k*span*.132,y+1.11,span*.078,1.43,1.34)
                            if stage==3:
                                resident(f,k*span*.132,y,span*.078,i,k,1.34)
                                f(k*span*.132,y+.96,1.453,span*.102,.148,.34,FRAME,"sill")
                                if not i:
                                    ff=face(x+s*k*span*.335,s*z,0,s)
                                    terrace(ff,y,span*.303,1.61,i,s*k)
                                    continue
                            window(f,k*span*.047,y+.34,span*.038,2.1)
                            f(k*span*.047,y,.245,span*.055,.19,.53,GRAY,"landing")
                            f(k*span*.047,y+1.14,.47,span*.055,.063,.071,DARK,"rail")
                            for q in range(-2,3):
                                f(k*span*.047+q*span*.01,y+.18,.47,.046,.99,.043,DARK,"picket")
                            ff=face(x+s*k*span*.335,s*z,0,s)
                            terrace(ff,y,span*.303,1.61,i,s*k)
                            continue
                        window(f,k*span*.132,y+1.11,span*.094,1.43)
                        window(f,k*span*.047,y+.82,span*.037,1.74)
                        ff=face(x+s*k*span*.335,s*z,0,s)
                        flight(ff,y,span*.306,1.56)
            continue
        # The two diagonal high shoulders are independent of the lower returns.
        for s in (-1,1):
            for k in (-1,1):
                deep=k<0 and stage>0
                half=span*(.426 if deep else .5)
                z=d*(.47 if deep else .321)
                center=x+s*k*half*.5
                box(center,0,s*z/2,half,h,z,WHITE,"tower")
                if stage<3:box(center,h,s*z/2,half,.28,z,roof,"cap")
                else:
                    # High diagonal pair and a contrasting transverse return.
                    light=("#c3b9ab" if pink else "#9d5a50")
                    # In local axes 112 has a red return at +X, negative Z.
                    col=light if deep or s<0 else "#8b887c"
                    if s<0 and deep:col="#aa6056"
                    bottom=h+(1.08 if deep else .19)
                    box(center,h,s*z/2,half,bottom-h,z,WHITE,"roof shoulder")
                    line=s*z*(.44 if deep else .58)
                    for tip in (0,s*(z+.29)):
                        finish="#dbd6bc" if s<0 and deep and tip!=0 else col
                        shed(center-half/2,center+half/2,line,tip,bottom,.45,finish,
                             "#82766e" if pink and deep else "#764d45")
                    box(center,bottom+.61,line,half,.116,.177,GRAY,"ridge")
                    if deep:
                        box(center,bottom+.43,line-s*.74,.82,.59,.75,GRAY,"vent stack")
                        box(center,bottom+1.02,line-s*.74,.92,.097,.87,DARK,"hood")
                street(face(center,s*z,0,s),half,deep,s)
                if (group==0 and s*k<0) or (group==count-1 and s*k>0):
                    street(face(x+s*k*half,s*z/2,s*k,0),z,not deep,s*2)
                    if stage>=2 and not deep:
                        f=face(x+s*k*half,s*z/2,s*k,0)
                        for i in range(n):
                            f(-z*.026,.48+i*P+1.61,.044,.23,.16,.09,DARK,"vent")
        if stage==3:
            core=min(span*.198,4.1)
            box(x,h,0,core,1.95,d*.216,"#cfccc1","service room")
            box(x,h+1.95,0,core+.14,.147,d*.216+.15,"#a39281","core roof")
            for s in (-1,1):
                for i in range(3):
                    box(x,h+1.55+i*.118,s*(d*.108+.046),core*.71,.066,.116,DARK,"louvre")
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
    return rows
