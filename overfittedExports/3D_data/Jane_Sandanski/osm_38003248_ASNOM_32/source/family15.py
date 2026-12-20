"""ASNOM brick slabs. +Z faces gardens, -Z faces neighbouring taller buildings."""
import math

STREET="ASNOM"
PLANS={32:("osm_38003248",63.79,16.66,4,-52.43),
       34:("osm_38003250",64.12,16.48,4,34.74),
       36:("osm_38003256",85.27,15.34,4,34.26)}
VIEWS={32:[1,13,10],34:[1,5,11],36:[6,11,0]}
ROOFS={32:"aaaaaa",34:"rbccca",36:"rccarbaa"}


def build(number,width=None,depth=None,levels=None,changes=2,stage=4):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not (19<=w<=130 and 13<=d<=36 and 3<=n<=20 and 0<=changes<=4 and stage in range(6)):
        raise ValueError("outside family 15 recipe limits")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    warm,stone,trim,cream="#e2dfd3","#aca79f","#5d5b54","#ede9db"
    pitch=2.86
    h=n*pitch+.44
    brick={32:"#a76552",34:"#aa6651",36:"#a25845"}[number]
    def box(x,y,z,a,b,c,color,tag="wall",finish=None,roll=0):
        assert min(a,b,c)>0,(a,b,c,tag)
        row=[round(v,5) for v in (x,y+b/2,z,a,b,c)]+[color,tag,0,roll,0]
        if finish:row.append({"finish":finish})
        rows.append(row)
    def quad(A,B,C,D,color):
        for v in (A,B,C,A,C,D):mesh['xyz'].extend(v)
        mesh['colors'].extend([color,color])
    def face(x,z,nx,nz):
        def f(u,y,t,a,b,c,color,tag="wall",finish=None):
            box(x+nz*u+nx*t,y,z-nx*u+nz*t,a if nz else c,b,c if nz else a,color,tag,finish)
        return f
    def pane(f,u,y,a,b=1.5,t=0):
        f(u,y-.052,t+.055,a+.11,b+.105,.121,cream,"frame")
        f(u,y,t+.132,a,b,.056,"#64727c","pane","clear")
        if stage>=2:
            f(u,y,t+.173,.061,b,.043,cream,"mullion")
            f(u,y-.124,t+.133,a+.23,.079,.31,stone,"sill")

    blocks=2*max(1,round(w/42.5*2))
    span=w/blocks
    inset=min(2.2,d*.135)
    dz=d-inset
    def offset(i):
        if not stage:return 0
        if number==32:return inset*(.5 if i in (0,blocks-1) else -.5)
        if number==34:return inset*(.45 if i in (0,blocks-2) else -.24)
        return inset*(.5,.04,-.5,.04)[i%4]

    def roof(x,z,index):
        tone={"a":"#d4d0c3","b":"#b9afa1","c":"#aa9684","r":"#a55045"}[ROOFS[number][round(index*(len(ROOFS[number])-1)/(blocks-1))]]
        l,r=x-span/2,x+span/2
        rise=min(2.33,d*.105)
        for side in (-1,1):
            t=z+side*dz/2
            A,B,C,D=(l,h+rise,z),(r,h+rise,z),(r,h,t),(l,h,t)
            if stage>=2 and side==1:quad(D,C,B,A,tone)
            else:quad(A,B,C,D,tone)
            box(x,h-.13,t+side*.18,span,.21,.46,cream,"eaves")
            for end in (-1,1):
                X=x+end*span/2
                if stage>=2 and end==side:mesh['xyz'].extend((X,h,t,X,h,z,X,h+rise,z))
                else:mesh['xyz'].extend((X,h,z,X,h,t,X,h+rise,z))
                mesh['colors'].append(brick)
        if stage>=2:
            box(x,h+rise-.06,z,span,.13,.22,tone,"ridge")
            for end in (-1,1):
                for side in (-1,1):
                    X=x+end*(span/2+.033)
                    A,B=(X,h+rise+.06,z),(X,h+.06,z+side*dz/2)
                    C,D=(X,h-.18,z+side*dz/2),(X,h+rise-.18,z)
                    if end==side:quad(A,B,C,D,cream)
                    else:quad(D,C,B,A,cream)
        if stage>=3:
            # Small stacks near each ridge and individual cover strips over the joins.
            for k in range(1+int(number==36 and index==blocks-1)):
                sx=x+(-1 if index%2 else 1)*span*(.26-k*.25)
                sz=z+dz*.089
                box(sx,h+rise*.6,sz,.54,rise*.46+.61,.59,brick,"flue")
                box(sx,h+rise*1.06+.61,sz,.71,.13,.74,stone,"cowl")
            for side in (-1,1):
                for pos in (-1,1):
                    X=x+pos*(span*.5-.073)
                    A,B,C,D=(X-.071,h+rise+.034,z),(X+.071,h+rise+.034,z),(X+.071,h+.034,z+side*dz/2),(X-.071,h+.034,z+side*dz/2)
                    if side==1:quad(D,C,B,A,stone)
                    else:quad(A,B,C,D,stone)
                box(x,h-.16,z+side*(dz/2+.38),span,.144,.146,trim,"gutter")
        if stage>=4:
            # Fold narrow counter-flashing over the exposed shoulder where adjacent ridges step.
            if index:
                previous=offset(index-1)
                low,high=sorted((previous,z))
                if high-low>.04:
                    def channel(Z,Y,half):
                        return (l+half,h+Y,Z)
                    points=[(low-dz/2,0),(low,rise),((low+high)/2,rise*(1-(high-low)/dz)),
                            (high,rise),(high+dz/2,0)]
                    for (za,ya),(zb,yb) in zip(points,points[1:]):
                        quad(channel(za,ya+.075,-.15),channel(zb,yb+.075,-.15),
                             channel(zb,yb+.075,.15),channel(za,ya+.075,.15),"#8c867e")
                        for edge in (-1,1):
                            v=edge*.15
                            strip=[channel(za,ya+.075,v),channel(zb,yb+.075,v),
                                   channel(zb,yb-.136,v),channel(za,ya-.136,v)]
                            quad(*(strip if edge>0 else strip[::-1]),stone)
            if stage==5:
                # A shallow setback dormer-free tiled plane. Tie the gutter into the return.
                for side in (-1,1):
                    box(x,h-.16,z+side*(dz/2+.24),span,.081,.315,stone,"soffit")
                    for k in range(1,6):
                        Z=z+side*dz*k/12
                        Y=h+rise*(1-k/6)
                        box(x,Y-.028,Z,span,.06,.073,"#bcbbb1" if number==32 else tone,"course")
                    if number==34 and index in (2,3,4):
                        # Separate ridge closures on the darker central sections.
                        box(x,h+rise+.025,z+side*.124,span,.062,.16,"#917767","saddle")
            # Tight caps around penetrations at the local pitch.
            for k in range(1+int(number==36 and index==blocks-1)):
                sx=x+(-1 if index%2 else 1)*span*(.26-k*.25)
                box(sx,h+rise*.822-.093,z+dz*.089,.75,.22,.85,"#8a867c","apron")
                box(sx,h+rise*1.06+.51,z+dz*.089,.65,.1,.69,cream,"neck")
    def loggia(f,u,y,size,index,j,sign):
        code=(index*13+number+sign*7+j*5)%11
        deep=1.25 if sign==1 else 1.03
        closed=changes and code<changes*2
        if stage>=4:
            deep+=(.13,-.09,.04,-.04)[(index+number+sign)%4]
            if number==32 and sign==-1 and index==0 and changes:
                closed=j in (1,n-2)
            if number==36 and sign==-1 and index in (blocks//2-1,blocks//2) and j>=n-2:
                closed=False
        f(u,y,deep/2,size,.18,deep,cream,"slab")
        pane(f,u-size*.19,y+.22,size*.31,2.18,.03)
        pane(f,u+size*.19,y+.82,size*.35,1.58,.03)
        for k in (-1,1):
            f(u+k*(size/2-.057),y+.18,deep*.5,.114,.83,deep,cream,"return")
        if closed:
            f(u,y+.18,deep-.065,size,.8,.13,warm,"infill")
            pane(f,u,y+1.04,size-.17,1.69,deep-.125)
            for k in (-1,1):
                f(u+k*(size/2-.057),y+1.01,deep*.5,.102,1.85,deep,"#748089","pane","clear")
        else:
            f(u,y+1.02,deep-.05,size,.077,.09,trim,"rail")
            for k in range(12):
                f(u+(k/11-.5)*(size-.1),y+.18,deep-.05,.037,.84,.061,trim,"picket")
        if stage>=3:
            if changes and ((number==32 and index==0 and sign<0 and j==n-1) or code==7):
                # Maroon canvas above the exposed upper loggia at number 32.
                for step in range(4):
                    f(u,y+2.51-.117*step,deep+.08+step*.139,size,.135,.18,"#813e43","shade")
                f(u,y+1.97,deep+.495,size,.204,.082,"#6b3135","valance")
                for k in (-1,1):
                    f(u+k*(size/2-.063),y+2.545,deep/2,size*.027,.082,deep+.16,trim,"stay")
            if not closed and code%3==0:
                f(u,y+.19,deep-.108,size-.15,.72,.125,stone,"panel")
            elif closed and changes and code%2==1:
                f(u,y+1.85,deep+.124,size-.07,.82,.138,"#d7cabe","blind")
            for k in (-1,1):
                f(u+k*(size/2-.21),y-.112,.31,.095,.113,.64,stone,"bracket")
        if stage>=4:
            if closed:
                f(u,y+2.75,deep-.042,size,.11,.14,cream,"lintel")
                for k in (-1,1):
                    f(u+k*(size/2-.055),y+1,deep-.039,.108,1.81,.1,warm,"jamb")
                    f(u+k*size*.244,y+1.04,deep+.044,.047,1.69,.06,cream,"mullion")
                if changes and code%3==2:
                    f(u,y+1.29,deep+.1,size-.22,.41,.13,"#afafa5","privacy band")
            else:
                if number==32 and index==0 and sign<0 and j==n-1:
                    f(u,y+.18,deep-.13,size-.08,.91,.22,cream,"solid guard")
                if changes and code in (4,8):
                    f(u,y+.87,deep+.063,size*.65,.22,.24,"#975b47","window box")
                    for k in (-1,1):
                        f(u+k*size*.248,y+.815,deep+.047,.058,.067,.32,trim,"hook")
            # Ground-floor loggia tile edge and a kick plate, without adding retail uses.
            if not j:
                f(u,.055,deep/2,size,.39,deep-.02,stone,"plinth")
                f(u,y+.18,deep-.086,size,.175,.11,stone,"kick")
        if stage==5:
            if not closed:
                for k in (-1,1):
                    f(u+k*(size/2-.06),y+1.009,deep/2,.081,.091,deep,trim,"side rail")
                if number==36 and index in (blocks//2-1,blocks//2):
                    for k in (-1,1):
                        f(u+k*size*.234,y+.336,deep-.11,size*.435,.604,.097,"#9c8c7c","guard panel")
            elif number==34:
                for k in range(4):
                    f(u+(k-1.5)*size*.24,y+.219,deep+.003,size*.223,.682,.047,"#ccb49e","infill")
            if number==32 and index==0 and sign<0:
                for k in (-1,1):
                    f(u+k*(size/2-.062),y+.052,deep/2,.14,.085,deep+.068,cream,"trim")
                f(u,y+.026,deep+.036,size,.131,.086,cream,"trim")
        if j==n-1:f(u,y+2.69,deep/2,size+.17,.17,deep+.16,cream,"canopy")
    for i in range(blocks):
        x=(i+.5-blocks/2)*span
        z=offset(i)
        box(x,0,z,span,h,dz,brick)
        if stage:roof(x,z,i)
        else:box(x,h,z,span,.22,dz,stone,"roof")
        for sign in (-1,1):
            f=face(x,z+sign*dz/2,0,sign)
            f(0,0,.056,span,.45,.123,stone,"base")
            for j in range(n):
                y=.44+j*pitch
                f(0,y+pitch-.19,.063,span,.25,.159,warm,"beam")
                for k in (-1,0,1):
                    u=k*span*.32
                    if stage<2:
                        pane(f,u,y+.76,min(1.71,span*.21),1.41,.03)
                    elif k==0:
                        loggia(f,u,y,min(span*.305,3.55),i,j,sign)
                    elif k==sign*(1 if i%2==0 else -1):
                        f(u,y,.32,span*.31,pitch,.65,warm,"stair")
                        if stage>=4 and not j:
                            f(u,0,.32,span*.31,.44,.65,stone,"stair plinth")
                        if j==0 and sign==-1:
                            f(u,0,.68,2.08,2.76,.18,trim,"entry")
                            pane(f,u,.17,1.72,2.35,.76)
                            f(u,2.79,1.18,2.47,.16,1.44,cream,"canopy")
                            f(u,0,1.18,2.39,.14,1.38,stone,"step")
                        else:pane(f,u,y+.54,1.17,1.63,.65)
                    else:
                        pane(f,u,y+.81,min(1.86,span*.222),1.42,.03)
                    if stage:
                        f(u-span*.16,y,.068,.28,pitch,.15,cream,"pier")
            if stage>=3:
                f(.475*span,0,.2,.102,h,.132,trim,"pipe")
                if stage>=4:
                    f(.475*span,h-.32,.28,.112,.12,.33,trim,"outlet")
                    for j in range(n):
                        f(.475*span,.8+j*pitch,.147,.165,.062,.28,stone,"clamp")
                for j in range(n):
                    y=.44+j*pitch
                    u=-sign*(1 if i%2==0 else -1)*.32*span
                    code=(j*31+i*11+sign+number)%13
                    if changes and code<changes*2:
                        f(u,y+2.16,.22,min(2,span*.245),.18,.21,cream,"blind box")
                        drop=.37+(code%4)*.26
                        f(u,y+2.21-drop,.264,min(1.9,span*.227),drop,.083,"#c4bcb0","blind")
                    if changes and code in (2,7):
                        f(u+.37,y+.285,.228,.77,.41,.38,stone,"condenser")
                        if stage>=4:
                            for k in (-1,1):
                                f(u+.37+k*.26,y+.214,.207,.061,.084,.438,trim,"mount")
                                f(u+.37+k*.26,y+.18,.042,.063,.382,.106,trim,"anchor")
                        for row in range(4):
                            f(u+.36,y+.33+row*.079,.43,.48,.035,.04,trim,"grille")
                if sign==-1:
                    u=sign*(1 if i%2==0 else -1)*.32*span
                    for k in (-1,1):
                        f(u+k*.94,.14,.921,.146,2.65,.53,stone,"jamb")
                        f(u+k*.12,1.04,.962,.047,.55,.125,trim,"handle")
                        if stage>=4:
                            f(u+k*1.084,1.03,1.807,.123,.47,.103,trim,"intercom")
                            for q in range(3):
                                f(u+k*1.084,1.09+q*.087,1.861,.074,.035,.02,stone,"button")
                        else:f(u+k*1.03,1.03,1.17,.144,.47,.12,trim,"intercom")
                    f(u,2.13,.97,1.77,.075,.088,trim,"transom")
                    f(u,2.72,1.29,.62,.08,.2,"#ffe6b8","light")
                    f(u,.0,1.966,2.47,.07,.33,stone,"step")
                    if stage>=4:
                        # Recessed residential portal. Side screens, mail slots and lit soffit.
                        for k in (-1,1):
                            f(u+k*1.084,.143,1.251,.13,2.65,1.04,cream,"return")
                            f(u+k*1.084,.64,1.342,.15,1.79,.72,"#738281","pane","clear")
                            f(u+k*1.084,1.615,1.342,.16,.069,.72,trim,"rail")
                            for q in range(3):
                                f(u+k*.534,.395+.096*q,.978,.48,.034,.165,trim,"letterbox")
                        f(u,2.705,1.524,2.31,.088,.63,"#9f7457","soffit")
                        f(u,2.938,1.18,2.46,.079,1.46,trim,"coping")
                        f(u,.016,2.477,2.32,.05,.79,stone,"paving")
                        if number==34:
                            f(u,2.44,1.764,2.32,.31,.114,"#9c6654","transom")
                    if number==36 and i in (blocks//2,blocks//2-1):
                        f(u,h-.54,.81,.315*span,.62,1.66,cream,"brow")
                        f(u,h+.025,.85,.327*span,.12,1.74,trim,"brow cap")
                        if stage>=4:
                            f(u,h-.54,.81,.315*span,.155,1.73,"#c4c1b2","fascia")
                            for floor in range(1,n):
                                f(u,.44+floor*pitch,.724,min(2.16,span*.24),.4,.15,stone,"spandrel")
            f(.48*span,.44,.068,.28,h-.44,.15,cream,"pier")
        if i in (0,blocks-1):
            sign=-1 if not i else 1
            g=face(x+sign*span/2,z,sign,0)
            for j in range(n):
                y=.44+j*pitch
                g(0,y+pitch-.17,.04,dz,.24,.14,cream,"beam")
                pane(g,-sign*dz*.067,y+1.49,.62,.74,.05)
            if stage:
                for k in (-.48,-.17,.145,.48):
                    g(-sign*k*dz,.24,.068,.32,h-.22,.15,cream,"pier")
                g(-sign*.32*dz,pitch+.44,.47,.35*dz,h-pitch+.36,1.05,warm,"shield")
                if stage>=4:
                    g(0,0,.036,dz,.437,.125,stone,"base")
                    g(-sign*.32*dz,pitch+.3,.47,.35*dz+.05,.14,1.06,"#cfbd9d","soffit")
                    for j in range(n):
                        g(-sign*.067*dz,.44+j*pitch+2.27,.125,.86,.072,.237,stone,"lintel")
                if stage>=2:
                    g(sign*.17*dz,h,.069,.32,min(2.33,d*.105)*.66,.15,cream,"pier")
                if stage>=3:
                    if stage==5:
                        # Carry the end screen to its previously suspended coping.
                        u=-sign*.32*dz
                        g(u,h+.353,.47,.35*dz,.453,1.05,warm,"upstand")
                        for k in (-1,1):
                            v=u+.159*k*dz
                            g(v,pitch-.23,.444,.168,.546,.951,stone,"corbel")
                            g(v,pitch+.44,.999,.062,h-pitch+.36,.041,cream,"trim")
                        for k in range(1,n-1):
                            g(u,.44+(k+1)*pitch,.997,.35*dz,.042,.034,"#c9c4b8","joint")
                    g(-sign*.32*dz,h+.80,.47,.35*dz+.14,.12,1.17,trim,"coping")
                    for j in range(n):
                        g(-sign*.067*dz,.44+j*pitch+1.4,.155,.86,.072,.28,stone,"sill")
    if mesh['xyz']:rows.append([0,0,0,1,1,1,cream,'roofMesh',0,0,0,mesh])
    return rows
