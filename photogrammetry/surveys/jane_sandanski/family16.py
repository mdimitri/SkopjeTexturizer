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


def build(number,width=None,depth=None,levels=None,changes=2,stage=4):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not (14<=w<=48 and 14<=d<=40 and 4<=n<=25 and 0<=changes<=4 and (stage in range(6) or stage==7 and number==116)):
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

    def returns116(center,half,s,z,deep):
        # Separate the narrow paired returns from the service-room connector.
        left=center-half/2
        pale="#d0c6b5"
        red="#a85851"
        def run(a,b,u,v,level,rise,tone,fraction=.5):
            lo,hi=left+a*half,left+b*half
            back,front=u*z*s,v*z*s
            ridge=back+(front-back)*fraction
            x0=(lo+hi)*.5
            box(x0,h,(front+back)*.5,hi-lo,level,abs(front-back),WHITE,"roof shoulder")
            for end in (back,front):
                eave=end+(.172*s if end==front and v==1 else 0)
                shed(lo,hi,ridge,eave,h+level,rise,tone,"#79665e")
            box(x0,h+level+rise+.157,ridge,hi-lo,.102,.136,tone,"ridge")
            if v==1:box(x0,h+level-.103,front+.18*s,hi-lo,.141,.174,steel,"eavestrough")
        if s>0 and deep:
            run(0,1,.277,1,1.077,.645,red,.41)
            run(0,.438,0,.277,.407,.124,"#dad2c0")
            run(.438,1,0,.277,.624,.211,"#aa9986")
            q=center+half*.281
            box(q,h+1.273,z*.377,.579,.888,.512,GRAY,"flue")
            box(q,h+2.106,z*.377,.724,.129,.711,DARK,"vent slot")
            f=face(center,z,0,1)
            for k in (-1,1):
                f(k*half*.153,h+.31,.024,half*.181,.39,.116,GRAY,"attic louvre")
        elif s<0 and deep:
            run(0,1,.711,1,.492,.229,pale)
            run(0,.842,.318,.711,.904,.347,"#bd7468")
            run(0,.842,0,.318,.722,.345,"#984942")
            run(.842,1,0,.711,.288,.089,"#86776e")
            box(left+half*.83,h+.27,-.344*z,.159,1.12,z*.708,GRAY,"verge")
        elif s<0:
            run(0,.371,0,.334,.296,.113,pale)
            run(0,.371,.334,1,.537,.123,"#b2a695")
            run(.371,1,0,1,1.102,.473,"#a45a52",.429)
            box(left+half*.683,h+1.169,-.536*z,.81,.843,1.071,"#95615a","curb")
            box(left+half*.683,h+1.949,-.536*z,1.017,.108,1.222,"#8e4a46","cap")
        else:
            run(0,.499,0,.692,.649,.197,pale)
            run(0,.499,.692,1,.279,.107,"#998574")
            run(.499,1,0,.309,.37,.189,"#8e554b")
            run(.499,1,.309,1,.203,.095,"#8c877f")
            box(center,h+.432,z*.416,.131,.32,z*.55,GRAY,"flashing")

    def tiered_cap(center,half,s,z,deep):
        if stage==7:return returns116(center,half,s,z,deep)
        """Independent stepped fields with a continuous curb under every sheet."""
        edge=half*.5
        trim="#75625a"
        if deep and s==1:
            # High stair blade on the boulevard. Smaller rear step at its heel.
            cut=.23*z
            fields=[(0,cut,.49,.21,"#a19685"),(cut,z,1.05,.72,"#c2bbab" if pink else "#9d594f")]
        elif deep:
            # The red return runs across the back, ending at a light roof edge.
            cut=.688*z
            fields=[(0,cut,.71,.64,"#a46259"),(cut,z,.36,.19,"#d1c9b9")]
        elif s<0:
            fields=[(0,z,.97,.56,"#c0b9a9" if pink else "#a56758")]
        else:
            cut=.43*z
            fields=[(0,cut,.59,.22,"#a79884"),(cut,z,.18,.27,"#89867c")]
        for j,(start,end,step,rise,col) in enumerate(fields):
            a=s*start
            b=s*end
            run=end-start
            box(center,h,(a+b)*.5,half,step,run,WHITE,"roof shoulder")
            ridge=a+s*run*(.43 if s<0 else .52)
            eave=b+(.28*s if end==z else 0)
            for tip in (a,eave):
                shed(center-edge,center+edge,ridge,tip,h+step,rise,col,trim)
            box(center,h+step+rise+.155,ridge,half,.123,.155,trim,"ridge")
            if j:
                box(center,h+min(step,fields[0][2])+.178,a,half,.135,.21,trim,"step flashing")
            if run>3.1 and step>.6:
                q=center+(edge*.24 if deep else -edge*.36)
                box(q,h+step+.17,ridge,.66,rise+.58,.83,GRAY,"flue")
                box(q,h+step+rise+.72,ridge,.73,.11,.88,DARK,"vent slot")
                box(q,h+step+rise+.83,ridge,.82,.086,.95,WHITE,"vent cap")
            if stage>=5:
                # Capped outside edges, following each field's rake.
                for side in (-1,1):
                    X=center+side*(edge-.055)
                    for tip in (a,eave):
                        for q in range(6):
                            t=(q+.5)/6
                            box(X,h+step+.174+rise*(1-t),ridge+t*(tip-ridge),.124,.113,abs(tip-ridge)/6,steel,"verge")
            if end==z:
                box(center,h+step-.112,eave,half,.118,.165,steel,"eavestrough")
        if deep and s>0:
            f=face(center,z,0,1)
            for k in (-1,1):
                f(k*half*.153,h+.31,.024,half*.181,.39,.116,GRAY,"attic louvre")
                for q in range(3):
                    f(k*half*.153,h+.343+q*.134,.104,half*.19,.052,.086,FRAME,"slat")

    def enclosed(f,y,size,out,i):
        # A continuous opaque base carries an independent front sash and glazed sides.
        bw=size-.21
        depth=out-.087
        toe=.82 if i else .67
        f(0,y+.184,depth/2,size,toe-.184,depth,rail,"balcony base")
        f(0,y+P-.23,depth/2,size,.23,depth,rail,"box head")
        window(f,0,y+.26,bw,2.1)
        window(f,0,y+toe+.02,bw,P-toe-.30,depth-.086)
        f(0,y+1.93,depth+.07,bw,.054,.072,FRAME,"cross rail")
        for k in (-1,1):
            t=k*(size*.5-.062)
            f(t,y+toe,depth*.5,.087,P-toe-.21,depth,GLASS,"pane","clear")
            f(t,y+1.93,depth*.5,.123,.058,depth,FRAME,"return sash")
            f(t,y+toe,depth-.05,.14,P-toe-.22,.14,FRAME,"corner")
        if not i:
            f(0,y+P-.22,out-.11,size+.11,.12,.65,FRAME,"entry shade")
        elif changes and (pink or i%2==0):
            f(0,y+P-.36,depth+.09,bw+.06,.167,.224,WHITE,"shutter box")
            f(0,y+1.61,depth+.115,bw-.012,.956,.118,"#cfcfc3","blind")

    def lower_bay(f,y,size,out):
        f(0,y+.184,out*.49,size,P-.184,out*.98,"#b2aea1","base panel")
        segments=max(2,round(size/1.94))
        pitch=size*.94/segments
        for q in range(segments):
            u=(q+.5-segments*.5)*pitch
            window(f,u,y+1.42,pitch-.17,.79,out*.98)
            f(u,y+1.31,out*.98+.112,pitch,.093,.31,WHITE,"ledge")
        f(0,y+2.42,out*.98+.169,size,.098,.42,GRAY,"visor")

    def portal(f,u,width,t=0):
        width=min(1.86,width)
        window(f,u,.4,width,2.24,t)
        for k in (-1,1):
            f(u+k*.091,1.08,t+.164,.04,.48,.087,DARK,"handle")
            f(u+k*(width*.5+.08),.39,t+.098,.08,2.36,.21,GRAY,"jamb")
        f(u,2.33,t+.156,width,.057,.091,FRAME,"fanlight")
        f(u,2.75,t+.71,width+.41,.129,1.53,GRAY,"porch")
        f(u,2.67,t+.49,.36,.086,.2,"#f8e9be","light")
        if stage>=4:
            f(u,2.638,t+1.42,width+.43,.138,.152,steel,"canopy edge")
            for k in (-1,1):
                f(u+k*(width*.5+.105),.32,t+.68,.071,2.47,.077,steel,"entry post")
                f(u+k*(width*.5+.105),1.26,t+.58,.056,.064,1.12,steel,"rail")
                f(u+k*(width*.5+.105),0,t+.68,.145,.45,.16,GRAY,"plinth")
            f(u+width*.5+.084,1.22,t+.212,.088,.32,.067,DARK,"intercom")
        for q in range(3):
            f(u,0,t+.49+.14*q,width+.21,.4-.13*q,1.02+.28*q,GRAY,"step")

    def resident(f,u,y,size,i,side,t):
        if not changes or not i:return
        if (i*3+number+side)%8<changes:
            drop=.48+.31*((i+side)%3)
            f(u,y+2.55-drop,t+.2,size+.04,drop,.121,"#d4d2c9","blind")
        attach=(side<0 and pink and i<=6) or (i*5+number+side)%11<changes
        if stage>=4:
            if changes==2 and number==116:
                attach=(i in (2,4,7,8,9) if side<0 else i==6)
            if low:attach=side<0 and (i+1)%5<changes
            if (i*3+number+side)%8<changes:
                f(u,y+2.55,t+.185,size+.09,.15,.227,FRAME,"head")
                f(u,y+2.54-drop,t+.229,size+.06,.059,.093,GRAY,"lip")
            if attach:
                f(u+.315,y+.5,t+.061,.059,.46,.126,FRAME,"conduit")
        if attach:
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
        if stage>=4:
            if changes==2 and not low:
                if pink and seed==1:closed=i in (3,7)
                if number==116 and seed==2:closed=i in (5,6)
            if low and not i:
                lower_bay(f,y,size,out)
                return
            if (not i or closed) and not low:
                enclosed(f,y,size,out,i)
                return
        if not i or closed:
            f(0,y+.184,out*.49,size,P-.184,out*.98,body,"infill")
            window(f,0,y+.98,size*.86,1.56,out*.98)
            if stage>=3 and i and not low:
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
        if stage>=5:
            if low:
                # The long balcony is divided behind its dark rail by the door screen.
                f(-size*.025,y+.185,.188,.107,P-.185,.36,FRAME,"rib")
                for k in (-1,1):
                    f(k*size*.234,y+.29,edge+.038,.44*size,.081,.082,"#8b6857","trim")
            elif pink:
                for k in (-1,1):
                    f(k*(size/2-.056),y+.173,edge,.084,1.08,.089,"#793e41","rail end")
                if changes and i in (2,4,6):
                    f(0,y+.48,edge-.024,size-.16,.441,.055,"#a36b65","screen")
            else:
                f(0,y+.026,out-.013,size,.106,.086,"#a3abb0","drip")
                for k in (-1,1):
                    f(k*(size*.5-.057),y+.254,out*.5,.135,.146,out,GRAY,"side band")
        if stage>=4 and changes:
            if i==n-1 and low:
                for k,reach in [(-1,.43),(1,1.11)]:
                    u=k*size*.234
                    f(u,y+P-.2,out*.87,size*.465,.202,.24,GRAY,"roller")
                    f(u,y+P-.19-reach,out*.87,size*.449,reach,.076,"#848b84","shade")
                    f(u,y+P-.226-reach,out*.87,size*.451,.056,.116,FRAME,"bar")
            elif (i+seed+number)%7<changes:
                f(0,y+P-.19,out*.76,size-.21,.202,.21,GRAY,"awning roller")
                f(0,y+P-1.08,out*.76,size-.31,.91,.088,"#d4cdbf","shade")
            if (i*3+seed)%7<changes:
                f(0,y+.19,edge-.28,size*.56,.39,.33,"#9f7457","trough")
                f(0,y+.55,edge-.28,size*.57,.07,.37,"#ae8b68","rim")
            if pink and i in (1,2,4,6):
                f(0,y+.43,edge-.07,size-.16,.52,.079,"#95938c","privacy")
        if stage==3 and changes and (low and i==n-1 or (i+number+seed)%7<changes):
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
                    if stage>=3 and changes and (i+seed+int(k*10))%6<changes:
                        f(u,.48+i*P+1.82,.278,min(1.02,size*.108),.57,.14,"#d0cdc3","blind")
            if stage>=3:
                if stage==3 or abs(seed)==1:
                    portal(f,-size*.2,size*.31)
                else:
                    window(f,-size*.23,1.31,size*.265,1.19)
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
                    if stage>=4:
                        f(u,y+.08,.111,size*.228,.81,.068,"#849aa7" if pink else "#9ea9ad","panel")
                        f(u,y+.015,.131,size*.24,.048,.077,steel,"joint")
                    if stage>=3:
                        f(u,y+1.012,.21,size*.23,.08,.28,FRAME,"sill")
                        f(u,y+2.609,.19,size*.234,.153,.183,GRAY,"hood")
                        resident(f,u,y,size*.206,i,s,.1)
            for i in range(n):
                if stage>=4:
                    reach=1.46 if pink else 1.31
                    if abs(seed)==2:reach-=.19
                    terrace(f,.48+i*P,width,reach,i,seed)
                elif stage>=2:terrace(f,.48+i*P,width,1.42 if pink else 1.31,i,seed)
                else:flight(f,.48+i*P,width,1.34)

    count=max(1,round(w/20))
    for group in range(count):
        span=w/count
        x=span*(group+.5-count/2)
        if low:
            z=d/2-1.6
            box(x,0,0,span,h,2*z,WHITE,"slab block")
            if stage>=3:
                ridge=d*.053
                for s in (-1,1):
                    shed(x-span/2,x+span/2,ridge,s*(d/2+.24),h,1.17,
                         "#aca99d" if s>0 else "#c6c2b9","#7b7a70")
                    xvent=x+s*span*.254
                    if stage>=4:
                        box(xvent,h+1.04,ridge+.74,.72,.344,.75,"#797a73","flashing")
                        box(x,h-.16,s*(d/2+.24),span,.153,.21,"#646562","gutter")
                        for k in (-1,1):
                            u=x+k*(span*.5-.087)
                            box(u,0,s*(d/2+.08),.103,h-.055,.125,GRAY,"leader")
                            box(u,h-.17,s*(d/2+.13),.125,.149,.27,GRAY,"elbow")
                            for i in range(n):
                                box(u,.62+i*P,s*(d/2-.021),.15,.082,.296,"#87837c","clamp")
                    box(xvent,h+.93,ridge+.74,.46,.74,.46,GRAY,"flue")
                    box(xvent,h+1.67,ridge+.74,.59,.092,.59,DARK,"cap")
                    if group==(0 if s<0 else count-1):
                        end=face(x+s*span/2,0,s,0)
                        qty=max(1,round(d/10))
                        for q in range(qty):
                            u=(q+.5-qty/2)*d*.69/qty
                            for i in range(n):
                                window(end,u,1.68+i*P,.73,1.19)
                                if stage>=5:
                                    end(u,1.535+i*P,.101,.941,.098,.26,GRAY,"sill")
                                    if q==0:end(0,.48+i*P,.03,z*2,.05,.077,"#cbc8bc","joint")
                if stage>=5:
                    box(x,h+1.318,ridge,span,.103,.38,"#918b82","saddle")
                    for sign in (-1,1):
                        box(x,h-.16,sign*(d/2+.24),span,.216,.12,GRAY,"apron")
                box(x,h+1.332,ridge,span,.13,.19,"#716e64","ridge")
            else:box(x,h,0,span+.18,.23,d,GRAY,"eave")
            for s in (-1,1):
                f=face(x,s*z,0,s)
                if stage>=3:
                    portal(f,0,span*.116)
                for k in (-1,1):
                    if stage>=2:
                        f(k*span*.133,0,.67,span*.101,h,1.34,"#c3c4bd","projected bay")
                        f(k*span*.081,0,.8,.126,h,1.61,"#e6c6b8","return")
                    for i in range(n):
                        y=.48+i*P
                        if stage>=2:
                            window(f,k*span*.132,y+1.11,span*.078,1.43,1.34)
                            if stage>=3:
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
                elif stage>=4:tiered_cap(center,half,s,z,deep)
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
                if stage>=5 and deep:
                    # Exposed strip between stair and set-back balcony wing.
                    reach=d*(.47-.321)
                    end=face(x,s*(z-reach/2),s,0)
                    for i in range(n):
                        y=.48+i*P
                        end(0,y,.024,reach,.076,.061,"#b7bcbc","joint")
                        end(-reach*.288,y+1.62,.038,.46,.254,.082,steel,"vent")
                        for slat in range(3):
                            end(-reach*.288,y+1.65+.079*slat,.091,.475,.031,.055,GRAY,"louvre")
                    if not pink:
                        box(x-s*half*.91,0,s*(z+.05),.109,h+1.062,.129,GRAY,"drain")
                        box(x-s*half*.91,h+.964,s*(z+.169),.109,.121,.336,GRAY,"elbow")
                        for i in range(n):
                            box(x-s*half*.91,.72+i*P,s*(z+.042),.148,.067,.169,steel,"clamp")
                street(face(center,s*z,0,s),half,deep,s)
                if (group==0 and s*k<0) or (group==count-1 and s*k>0):
                    street(face(x+s*k*half,s*z/2,s*k,0),z,not deep,s*2)
                    if stage>=2 and not deep:
                        f=face(x+s*k*half,s*z/2,s*k,0)
                        for i in range(n):
                            f(-z*.026,.48+i*P+1.61,.044,.23,.16,.09,DARK,"vent")
        if stage>=3:
            core=min(span*.198,4.1)
            box(x,h,0,core,1.95,d*.216,"#cfccc1","service room")
            box(x,h+1.95,0,core+.14,.147,d*.216+.15,"#a39281","core roof")
            if stage>=4:
                for s in (-1,1):
                    box(x+s*core*.49,h+2.078,0,.129,.112,d*.216+.15,GRAY,"flashing")
                    box(x,h+2.078,s*d*.106,core,.112,.12,GRAY,"flashing")
                box(x,h+2.09,0,core,.06,.062,GRAY,"joint")
            for s in (-1,1):
                for i in range(3):
                    box(x,h+1.55+i*.118,s*(d*.108+.046),core*.71,.066,.116,DARK,"louvre")
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
    return rows
