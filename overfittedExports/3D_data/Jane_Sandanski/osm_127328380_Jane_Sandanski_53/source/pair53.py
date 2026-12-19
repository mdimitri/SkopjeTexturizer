"""Jane Sandanski 53, four roof plates and a recessed gallery. +Z boulevard."""
import math

WHITE, BONE, MINT, FERN = "#ecebdc", "#e0e0cb", "#aec487", "#557361"
METAL, FRAME, GLASS = "#596560", "#f7f6eb", "#78878d"
PITCH = 2.86


def build(width=None,depth=None,levels=None,changes=2,stage=5):
    w,d,n=width or 20.8,depth or 23.1,levels or 11
    if not (16<=w<=48 and 18<=d<=40 and 5<=n<=25 and 0<=changes<=4 and stage in (2,3,4,5)):
        raise ValueError("outside paired tower limits")
    rows=[]
    mesh=dict(xyz=[],colors=[])
    h=n*PITCH+.45
    def box(x,y,z,a,b,c,color,tag="wall",finish=None,roll=0,yaw=0):
        assert min(a,b,c)>0,(a,b,c,tag)
        row=[round(v,5) for v in (x,y+b/2,z,a,b,c)]+[color,tag,0,roll,yaw]
        if finish:row.append({"finish":finish})
        rows.append(row)
    def face(x,z,nx,nz):
        def f(u,y,t,a,b,c,col,tag="wall",finish=None):
            box(x+u*nz+t*nx,y,z-u*nx+t*nz,a if nz else c,b,c if nz else a,col,tag,finish)
        return f
    def window(f,u,y,a,b=1.44,t=0):
        f(u,y-.055,t+.05,a+.12,b+.12,.12,FRAME,"frame")
        f(u,y,t+.13,a,b,.065,GLASS,"pane","clear")
        f(u,y-.11,t+.12,a+.21,.068,.28,FRAME,"sill")
        f(u,y,t+.18,.056,b,.05,FRAME,"divider")
    # Repeat complete pairs with blind party walls when the requested width grows.
    count=max(1,int(w/16))
    span=w/count
    for m in range(count):
        x=span*(m+.5-count/2)
        gap=min(2.64,span*.114)
        wing=(span-gap)/2
        core=d*(.361 if stage>=3 else .282)
        box(x,0,0,gap,h-.25,core*2,MINT,"core")
        for s in (-1,1):
            f=face(x,core*s,0,s)
            for i in range(n):
                y=.45+i*PITCH
                if stage>=4 and not i:
                    if s==1:gateway(box,face,x,gap,core,d*.5,stage)
                    else:window(f,0,.57,gap-.31,2.3)
                    continue
                window(f,0,y+.19,gap-.37,2.1)
                f(0,y,.55,gap,.18,1.14,FERN,"gallery")
                if stage==2:f(0,y+.18,1.03,gap,.84,.105,FERN,"parapet")
                else:
                    f(0,y+.18,1.03,gap,.52,.11,FERN,"parapet")
                    f(0,y+1.17,1.03,gap,.084,.085,METAL,"rail","alloy")
                    for j in range(-4,5):f(j*gap/9,y+.7,1.03,.04,.47,.045,METAL,"bar","alloy")
                    if i and changes and (i+2*s)%5<changes:
                        window(f,0,y+1.24,gap-.16,1.38,.89)
                        if stage==5:
                            f(0,y+2.64,.96,gap,.22,.21,"#a9b5a2","gallery head")
                            f(0,y+1.98,1.09,gap-.14,.055,.052,METAL,"crossrail")
                            for q in (-1,1):
                                f(q*gap*.44,y+1.22,1.05,.08,1.42,.09,METAL,"gallery stile")
                    elif stage==5 and i:
                        f(0,y+.19,.12,gap-.22,2.1,.07,"#4f5c59","deep reveal")
                        if changes and i%3==2:
                            f(0,y+.7,.86,gap*.59,.26,.23,"#936958","balcony trough")
                            for q in (-1,1):
                                f(q*gap*.21,y+.65,.91,.04,.11,.21,METAL,"trough base")
                    if i==n-1:f(0,h-.3,.64,gap,.27,1.38,MINT,"gallery crown")
        for k in (-1,1):
            cx=x+k*(gap+wing)/2
            front=d*.5-(.42 if k>0 else 0)
            back=-d*.48+(.34 if k<0 else 0)
            split=-.87 if k<0 else .96
            for s,z in ((1,front),(-1,back)):
                length=abs(z-split)
                box(cx,0,(z+split)/2,wing,h,length,WHITE,"wing")
                rise=min(1.95,.204*wing) if stage>=4 and s>0 and k<0 else .155*wing if s>0 and k<0 else .16
                roof(mesh,box,cx,wing,split,z,h,rise,k,s)
                if stage>=4:
                    zmid=(split+z)/2
                    left=cx-wing/2-.16
                    slope=rise/(wing+.32)
                    theta=math.atan(slope)
                    for i in range(1,4):
                        u=left+(wing+.32)*i/4
                        y=h+.24+slope*(u-left)
                        box(u,y-.016,zmid,.045,.053,length,"#847f73" if s>0 or k>0 else "#416757","seam")
                    if stage==5:
                        # Keep the split joint and its standing seam outside the square head.
                        half=min(6.76,span*.332)*.5
                        start=x+k*half
                        length_joint=span*.5-half
                        if s<0 and k<0:
                            box(start-length_joint*.5,h+.35,split,length_joint,.105,.17,FERN,"back curb")
                            for q in range(3):
                                u=left+wing*(.18+.267*q)
                                box(u,h+.21+slope*(u-left),z+.57,.84,.35,1.05,MINT,"roof duct")
                                box(u,h+.56+slope*(u-left),z+.57,.93,.05,1.13,FERN,"duct hood")
                        if s>0:
                            for q in (-1,1):
                                u=cx+q*wing*.242
                                box(u,h-.065,z+.29,wing*.46,.064,.58,WHITE,"eave lining")
                    for i in range(2 if s==-k else 1):
                        vx=cx+wing*(-.112 if k>0 else -.205)
                        vz=zmid+s*length*(i*.32-.18)
                        if stage==5:
                            vx=cx+k*wing*.095
                            if k==1 and s<0:vz=zmid+s*length*(i*.31-.12)
                        vent(box,vx,h+.24+slope*(vx-left)-.11,vz,1.27+.23*i)
                    if s>0:
                        box(cx,h+.17+rise*.5,z+.548,math.hypot(wing+.32,rise),.149,.197,
                            "#74856e","drip",roll=theta)
                f=face(cx,z,0,s)
                # Full height ribbons are set into the lighter projecting inner bay.
                columns=max(2,round(wing/4.42))
                for j in range(columns):
                    pos=wing*(.145-.322*j/(columns-1))*(-k*s)
                    t=.37 if j==0 else .04
                    bw=min(1.47,wing/columns*.39)
                    if stage>=3 and j==0:
                        t=.52
                        f(-k*s*wing*.238,0,t/2,wing*.476,h,t,"#d4ddc3","inner pier")
                    else:f(pos,0,t/2,bw+.42,h,t,BONE,"window strip")
                    for i in range(n):
                        y=.45+i*PITCH
                        if stage>=4 and i==0 and s==1 and k==-1:
                            if j==1:
                                f(pos,.27,.112,bw+.3,2.55,.18,METAL,"shop entrance")
                                f(pos,.38,.245,bw-.18,2.26,.11,"#414a50","pane","clear")
                                f(pos-.48,1.12,.33,.06,.57,.084,FRAME,"pull","alloy")
                                f(pos,2.9,.76,bw+.46,.138,1.56,FERN,"hood")
                                f(pos,0,.54,bw+.27,.25,1.1,BONE,"step")
                            else:window(f,pos,.7,bw+.24,1.96,t)
                            continue
                        window(f,pos,y+.79,bw,1.65,t)
                        if stage>=3:
                            if s>0:
                                profile=BLINDS[k,min(j,1)]
                                threshold=profile[i if i<11 else i%10]
                                if changes<2:threshold=min(2*changes,threshold)
                                shutters(f,pos,y,t,bw,threshold)
                                if changes and ((k,j,i) in [(-1,0,3),(-1,1,2),(-1,1,10),(1,1,4),(1,1,10)]
                                                or ((i+2*j+k)%9<changes-2)):
                                    ac(f,pos,y,t)
                            elif changes:
                                shutters(f,pos,y,t,bw,(i+j+k)%5 if (i+j)%3<changes else 0)
                if stage>=3:
                    f(.002,0,.57,.10,h,.125,METAL,"rainpipe","alloy")
            if (k<0 and m==0) or (k>0 and m==count-1):
                f=face(x+k*span/2,0,k,0)
                side(f,window,k,front,back,n,h,changes,stage)
        box(x,h-.25,0,gap+.08,.28,core*2,FERN,"core deck")
        if stage>=4:
            crown(box,x,span,h,d,m==count-1,stage,wing)
            continue
        box(x,h+.03,0,gap,.66,core*.78,BONE,"lift")
        box(x,h+.69,0,gap+.18,.16,core*.78+.18,METAL,"lift cap")
    rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
    return rows


def roof(mesh,box,x,w,split,z,h,rise,k,s):
    a,b=sorted((split,z))
    a-=.48 if s<0 else 0
    b+=.61 if s>0 else 0
    l=x-w/2-.16
    r=x+w/2+.16
    lo=h+.24
    hi=lo+rise
    def quad(A,B,C,D,color):
        for p in (A,B,C,A,C,D):mesh["xyz"].extend(p)
        mesh["colors"].extend([color,color])
    A,B,C,D=(l,lo,a),(l,lo,b),(r,hi,b),(r,hi,a)
    E,F,G,H=(l,h,a),(l,h,b),(r,h,b),(r,h,a)
    col="#598275" if k<0 and s<0 else "#a5a098" if k<0 else "#b4ada1"
    quad(A,B,C,D,col)
    quad(E,H,G,F,BONE)
    quad(E,F,B,A,BONE)
    quad(H,D,C,G,BONE)
    quad(F,G,C,B,BONE)
    quad(E,A,D,H,BONE)
    box(x,(lo+hi)/2-.11,z+s*(.64 if s>0 else .51),math.hypot(w+.32,rise),.18,.19,FERN,"rake",roll=math.atan2(rise,w+.32))
    for u,v in [(l,lo),(r,hi)]:
        box(u,v-.07,(a+b)/2,.12,.17,b-a,FERN,"fascia")


def side(f,window,k,front,back,n,h,changes,stage):
    if stage>=3:return paired_side(f,window,k,front,back,n,h,changes,stage)
    span=front-back
    f(0,0,.13,span*.28,h,.27,MINT,"side field")
    count=max(6,round(span/3.7))
    for j in range(count):
        u=(front+back)*(-k*.5)+span*((j+.5)/count-.5)
        for i in range(n):
            y=.45+i*PITCH
            if j in (1,count-2) and i:
                width=min(3.12,span/count-.24)
                f(u,y,.74,width,.16,1.52,WHITE,"slab")
                window(f,u,y+.21,width-.31,2.25,.04)
                f(u,y+.16,1.42,width,.9,.13,FERN,"rail")
            else:window(f,u,y+.89,1.45,t=.27 if abs(u)<span*.16 else 0)

# Story order starts at ground, inner to outer per wing. 0179 has several partly
# lowered shutters. Preserve the observed upper levels when reducing floors.
BLINDS = {
    (-1,0): (2,4,0,4,4,1,1,4,0,1,4),
    (-1,1): (0,4,0,4,3,3,3,3,0,3,3),
    (1,0): (0,4,2,0,4,3,4,0,4,4,0),
    (1,1): (0,3,0,0,3,0,3,3,1,2,4),
}


def shutters(f,pos,y,t,width,amount):
    f(pos,y+2.42,t+.2,width+.24,.155,.24,FRAME,"shutter head")
    if amount:
        drop=amount*.399
        f(pos,y+2.43-drop,t+.2,width+.04,drop,.045,"#d1d1cb","blind")
        f(pos,y+2.39-drop,t+.21,width+.065,.044,.061,"#b7b9b1","shutter lip")


def ac(f,u,y,t):
    f(u,y+.19,t+.24,.76,.44,.47,"#cecbc0","compressor")
    for j in range(5):f(u-.07,y+.25+j*.065,t+.481,.51,.025,.032,METAL,"grille")
    for sign in (-1,1):f(u+sign*.24,y+.129,t+.23,.07,.07,.48,METAL,"support")


def paired_side(f,window,k,front,back,n,h,changes,stage):
    span=front-back
    center=-(front+back)*k/2
    # Local u increases toward the rear on +X. Keep the principal street-side
    # stack ahead of the narrower green bay when the return is mirrored.
    middle=center+.059*k*span
    green=min(5.65,span*.266)
    f(middle,0,.23,green,h,.46,MINT,"green bay")
    for j in range(n):
        y=.45+PITCH*j
        for sign in (-1,1):
            f(middle-k*(green/2-.22),y+1.42+sign*.69,.47,.125,.11,.041,METAL,"vent")
    main=center-k*span*.241
    primary=min(3.14,span*.148)
    secondary=min(2.32,green*.445)
    small=middle+k*green*.181
    # On a deepened building, insert windows in the rear run instead of scaling a terrace.
    end=middle+k*green/2
    residual=abs(center+k*span*.5-end)
    count=max(1,round(residual/3.2))
    windows=[(main-k*(primary/2+.92),1.0,0),(main+k*(primary/2+.87),.94,0),
             (middle-k*green*.203,min(1.02,green*.2),.46)]
    windows.extend((end+k*residual*(j+.5)/count,1.48,0) for j in range(count))
    if span>31:windows.append((center-k*span*.439,1.46,0))
    for j,(u,bw,t) in enumerate(windows):
        for i in range(n):
            y=.45+i*PITCH
            window(f,u,y+.97,bw,1.47,t)
            if changes and (i+j*3+k)%7<changes:
                f(u,y+1.71,t+.207,bw+.05,.72,.073,FRAME,"blind")
    for bay,(u,bw,t,reach) in enumerate(((main,primary,0,1.49),(small,secondary,.46,.95))):
        for i in range(1,n):
            y=.45+i*PITCH
            edge=t+reach
            key=(i*5+bay*2+k)%13
            closed=changes and (key<changes or k==1 and i in ((2,7) if bay==0 else (6,9)))
            f(u,y,t+reach/2,bw,.17,reach,WHITE,"slab")
            window(f,u,y+.25,bw-.39,2.14,t)
            metal="#586956" if (i+bay)%3 else "#929799"
            if closed:
                f(u,y+.17,edge-.065,bw,.74,.12,BONE,"parapet")
                window(f,u,y+.99,bw-.19,1.6,edge-.16)
                for side in (-1,1):
                    f(u+side*(bw/2-.055),y+.17,t+reach/2,.11,.74,reach,BONE,"cheek")
                    f(u+side*(bw/2-.046),y+.91,t+reach/2,.092,1.81,reach,GLASS,"pane","clear")
            else:
                for offset in (-.48,0,.48):
                    f(u+offset*bw,y+.08,edge-.039,.061,1.15,.063,metal,"post","alloy")
                for level in (.25,1.01,1.2):
                    f(u,y+level,edge-.044,bw,.048,.077,metal,"rail","alloy")
                for sign in (-1,1):
                    f(u+sign*(bw/2-.04),y+1.19,t+reach/2,.074,.061,reach,metal,"return rail","alloy")
                    f(u+sign*(bw/2-.04),y+.22,t+reach/2,.071,.73,reach,"#849485","side screen")
                    f(u+sign*bw*.24,y+.28,edge-.053,bw*.452,.69,.052,"#9ca99d","privacy")
            if i==n-1:
                f(u,h-.14,t+reach/2,bw+.19,.14,reach+.34,METAL,"balcony canopy")
            if stage==5:
                if closed:
                    f(u,y+2.59,edge-.09,bw,.26,.17,BONE,"enclosure head")
                    f(u,y+1.87,edge+.028,bw-.18,.038,.045,FRAME,"sash")
                    if changes and i%3:
                        f(u,y+2.25,edge+.09,bw-.11,.4,.053,"#aeb2aa","shade")
                        f(u,y+2.62,edge+.021,bw-.07,.122,.21,FRAME,"shade hood")
                elif k>0 and bay==0 and i in (3,6,8) and changes:
                    ac(f,u-.42,y-.66,edge-.67)
                    f(u-.42,y-.07,edge-.43,.91,.08,.51,METAL,"tray")
                    for q in (-1,1):
                        f(u-.42+q*.34,y-.54,edge-.42,.055,.56,.05,METAL,"hanger")
                if i==n-1:
                    for q in range(8):
                        f(u+bw*(q-3.5)/8,h-.24,t+reach*.56,.075,.105,reach+.18,FERN,"canopy rib")
        if stage>=4 and bay==1:
            f(u,.32,t+.05,bw+.18,2.56,.116,METAL,"side entrance")
            for sign in (-1,1):
                f(u+sign*bw*.245,.39,t+.15,bw*.452,2.26,.08,"#42545a","pane","clear")
                f(u+sign*.075,1.1,t+.22,.044,.56,.056,FRAME,"pull","alloy")
            if stage==5:
                f(u,2.68,t+.16,bw,.19,.085,GLASS,"pane","clear")
                for q in (-1,1):
                    f(u+q*(bw*.5+.056),.32,t+.6,.084,2.64,1.18,FERN,"entry cheek")
                    f(u+q*(bw*.5+.056),.32,t+1.22,.096,2.64,.1,BONE,"pilaster")
                f(u,2.86,t+1.31,bw+.27,.11,.08,FERN,"entry trim")
            f(u,2.95,t+.64,bw+.46,.13,1.38,WHITE,"hood")
            for q in range(2):f(u,0,t+.65+.16*q,bw+.35,.32-.16*q,1.31+.32*q,BONE,"step")
        else:window(f,u,.75,bw-.35,2.03,t)

def crown(box,center,w,h,d,last,stage,wing):
    # The roof tile shows a square head over the junction and a green transverse
    # strip on its east shoulder. The higher end of the left rake laps the head.
    size=min(6.76,w*.332)
    half=size*.5
    lift=h+(1.92 if stage<5 else max(1.92,min(1.95,.204*wing)+.47))
    box(center,h+.03,0,size,lift-h-.03,size,BONE,"lift")
    box(center,lift,0,size+.18,.18,size+.18,"#aba599","lift cap")
    for s in (-1,1):
        box(center+s*half,lift+.18,0,.115,.16,size+.12,"#e1ddc9","head flashing")
        box(center,lift+.18,s*half,size-.11,.16,.12,"#e1ddc9","head flashing")
        for i in range(4):
            box(center+s*(half+.034),lift-.67+i*.13,.5,.08,.063,1.31,METAL,"louvre")
    box(center,lift+.18,0,.13,.09,size-.11,"#877f77","seam")
    vent(box,center-.22*size,lift+.18,.14*size,1.23)
    # Terrace with enclosed canopy, visible as the green upper bay in 0177.
    a=center+half
    b=center+w*.5
    z=.94
    depth=min(3.14,d*.142)
    box((a+b)/2,h+.39,z,b-a,1.18,depth,"#98a796","upper return")
    box((a+b)/2,h+1.57,z,b-a,.16,depth+.19,"#698d76","cross cap")
    if stage==5:
        for s in (-1,1):
            box((a+b)/2,h+1.39,z+s*depth*.5,b-a,.16,.12,FERN,"apron")
            box(center,lift-.38,s*(half+.052),size*.49,.32,.11,METAL,"core vent")
            for j in range(3):
                box(center,lift-.34+j*.098,s*(half+.123),size*.51,.035,.094,BONE,"vent blade")
        for j in range(1,6):
            box(a+(b-a)*j/6,h+1.725,z,.037,.045,depth+.19,FERN,"cap joint")
    if not last:return
    box(b+.61,h+.45,z,1.22,.18,depth,WHITE,"roof terrace")
    box(b+.6,h+1.57,z,1.27,.16,depth+.19,"#698d76","cross cap")
    for s in (-1,1):
        box(b+1.17,h+.63,z+s*(depth/2-.06),.078,.94,.085,METAL,"hood bracket")
    box(b+1.16,h+.89,z,.08,.62,depth-.16,"#72a38a","screen")
    for i in range(7):
        box(b+1.16,h+.63,z+(i-3)*depth/7,.07,.29,.04,BONE,"grille")


def vent(box,x,h,z,tall):
    box(x,h,z,.78,tall,.76,"#91887f","vent")
    box(x,h+tall-.14,z,.83,.14,.8,"#575347","vent neck")
    box(x,h+tall,z,1.03,.095,.99,"#d4cdbc","vent cap")


def gateway(box,face,x,gap,core,front,stage):
    # Recessed gallery door, covered approach and three shallow steps.
    f=face(x,core,0,1)
    span=gap-.09
    deep=front-core+2.55
    f(0,.39,.07,span,2.51,.151,METAL,"portal")
    for s in (-1,1):
        f(s*span*.232,.46,.165,span*.42,2.01,.087,"#42545a","pane","clear")
        f(s*.085,1.14,.229,.036,.52,.057,FRAME,"pull","alloy")
    f(0,2.56,.165,span-.16,.24,.085,"#667879","pane","clear")
    f(0,0,deep/2,span,.39,deep,"#afa89b","landing")
    for j in (1,2):f(0,0,deep+.16+(j-1)*.32,span,.39-j*.13,.32,"#b8b2a7","step")
    radius=span*.49
    for s in (-1,1):
        for along in (.53,deep*.57,deep-.15):
            f(s*(radius-.04),.39,along,.059,2.15,.059,METAL,"canopy support","alloy")
        f(s*(radius-.04),1.36,deep/2,.058,.056,deep,METAL,"rail","alloy")
    for j in range(12):
        angle=math.pi*(j+.5)/12
        box(x+math.cos(angle)*radius,2.51+math.sin(angle)*radius*.56,core+deep/2,
            radius*math.pi/12+.024,.07,deep+.17,"#d4c39f","arc panel",
            roll=math.atan2(.56*math.cos(angle),-math.sin(angle)))
        if stage==5:
            for t in (.53,deep*.57,deep+.08):
                box(x+math.cos(angle)*radius,2.507+math.sin(angle)*radius*.56,core+t,
                    radius*math.pi/12+.027,.104,.075,"#8d805e","arc rib",
                    roll=math.atan2(.56*math.cos(angle),-math.sin(angle)))
    if stage==5:
        for s in (-1,1):
            f(s*(radius-.04),2.5,deep/2,.095,.092,deep+.14,METAL,"gutter")
            f(s*span*.458,1.2,.19,.093,.37,.11,"#bcc3af","doorbell")
    f(0,2.45+radius*.56,.69,.52,.064,.23,"#ffefcc","light")
