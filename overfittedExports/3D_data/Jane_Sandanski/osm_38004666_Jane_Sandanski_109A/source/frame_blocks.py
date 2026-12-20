"""Long stepped brick and concrete blocks on ASNOM. All distances in metres."""
import math

# way, width, cross section, tagged level count, camera bearing correction
PLANS={60:("osm_38003253",70.2,29.2,8,38.45),
       24:("osm_136167846",84.8,26.6,9,128.45)}
# (left, right, back, front, levels relative to nominal, roof finish)
# Runs retain the footprint jogs. A shift in the overhead source is not a site shift.
RUNS={
    24:[(-42.4,-31.6,-5.7,14.6,-1,0),(-31.6,-16,-11.8,7.8,0,0),
        (-16,0,-11.8,7.8,-1,1),(0,15,-11.7,7.8,-1,2),
        (15,30,-11.7,7.8,-1,3),(30,42.4,-3.3,14.6,-1,0)],
    60:[(-36,-21,-5,13.4,0,0),(-21,-13.4,-5,13.4,0,1),
        (-13.4,2,-6.8,6.1,0,1),(2,16.5,-6.8,6.1,0,2),
        (16.5,34.2,-15.8,6,0,3)]}
ROOF=["#9c5847","#ac6f61","#867d74","#c6b7a0"]

def build(number,width=None,depth=None,levels=None,changes=2,stage=3):
    _,W,D,N,_=PLANS[number]
    w,d,n=width or W,depth or D,levels or N
    if not (45<=w<=135 and 19<=d<=42 and 5<=n<=19 and 0<=changes<=4 and stage in (0,1,2,3,4)):
        raise ValueError("outside frame block limits")
    rows=[]
    ivory,concrete,grey,metal,glass="#ece9df","#cbc7b9","#99968c","#524b49","#596473"
    brick="#a75843" if number==24 else "#b0745d"
    def box(x,y,z,a,h,b,c,tag="wall",roll=0,yaw=0):
        assert min(a,h,b)>0,(a,h,b,tag)
        rows.append([round(v,5) for v in (x,y+h/2,z,a,h,b)]+[c,tag,0,roll,yaw])
    def face(x,z,nx,nz):
        def f(u,y,t,a,h,b,c,tag="wall",roll=0):
            box(x+u*nz+t*nx,y,z-u*nx+t*nz,a if nz else b,h,b if nz else a,c,tag,roll*nz)
        return f
    def window(f,u,y,a,h=1.44,t=.04,color=glass):
        f(u,y-.065,t+.055,a+.13,h+.13,.126,ivory,"frame")
        f(u,y,t+.14,a,h,.068,color,"pane")
        if stage>=2:
            f(u,y-.12,t+.14,a+.22,.083,.32,concrete,"sill")
            count=max(1,round(a/.83))
            for j in range(1,count):f(u+a*(j/count-.5),y,t+.19,.058,h,.053,ivory,"mullion")
    pitch=2.89
    if not stage:
        box(0,0,0,w,n*pitch,d*.72,brick)
        for k in (-1,1):
            for f,length in [(face(0,k*d*.36,0,k),w),(face(k*w/2,0,k,0),d*.72)]:
                count=round(length/3.3)
                for i in range(n):
                    for j in range(count):window(f,length*((j+.5)/count-.5),i*pitch+.83,1.56)
        return rows
    runs=[(l*w/W,r*w/W,a*d/D,b*d/D,n+dn-int(stage>=3 and number==24 and r==42.4),c) for l,r,a,b,dn,c in RUNS[number]]
    mesh=dict(xyz=[],colors=[])
    for i,(l,r,a,b,floors,c) in enumerate(runs):
        span=r-l
        x=(l+r)/2
        h=3.78+pitch*(floors-1)
        box(x,0,(a+b)/2,span,h,b-a,brick,"wing")
        if stage>=2:
            roof(mesh,box,l,r,a,b,h,c,i,number,stage)
        else:box(x,h,(a+b)/2,span,.26,b-a,ROOF[c],"roof")
        for s,z in [(1,b),(-1,a)]:
            f=face(x,z,0,s)
            if stage>=2:
                # The two western runs at 60 have a continuous street elevation.
                if stage>=3 and number==60 and i==1:continue
                right=runs[1][1] if stage>=3 and number==60 and i==0 else r
                elevation(face((l+right)/2,z,0,s),window,number,right-l,floors,h,pitch,i,s,
                          changes,ivory,concrete,grey,metal,stage)
                continue
            cells=max(3,round(span/3.05))
            bay=span/cells
            for j in range(cells+1):
                f(-span/2+bay*j,0,.068,.23,h,.19,ivory,"pier")
            for floor in range(floors):
                y=0 if floor==0 else 3.78+(floor-1)*pitch
                f(0,y,.051,span,.245,.15,ivory,"beam")
                for j in range(cells):
                    u=bay*(j+.5-cells/2)
                    if not floor:
                        window(f,u,.68,bay-.44,2.4)
                        continue
                    if j in (1,cells-2):
                        window(f,u,y+.21,bay*.71,2.14)
                        f(u,y,.62,bay-.15,.19,1.48,ivory,"slab")
                        f(u,y+.19,1.24,bay-.15,.95,.16,concrete,"balcony")
                        for sign in (-1,1):
                            f(u+sign*(bay/2-.14),y+.19,.68,.13,.95,1.27,concrete,"return")
                    else:
                        window(f,u,y+.92,min(1.54,bay-.66))
            f(0,h-.19,.21,span,.28,.59,ivory,"eave")
        for sign in (-1,1):
            end=face(l if sign<0 else r,0,sign,0)
            adjacent=i+sign
            if 0<=adjacent<len(runs):
                _,_,p,q,_,_=runs[adjacent]
                for left,right in [(a,min(b,p)),(max(q,a),b)]:
                    if right-left<.22:continue
                    u=-sign*(left+right)/2
                    for floor in range(floors):
                        end(u,3.54+floor*pitch,.061,right-left,.23,.17,ivory,"return band")
                continue
            u=-sign*(a+b)/2
            span_z=b-a
            if stage>=2:
                gable(end,window,mesh,box,number,sign,l,r,a,b,h,floors,pitch,ivory,concrete,brick,metal,stage)
                continue
            for j in range(5):end(u+span_z*(j/4-.5),0,.09,.26,h,.2,ivory,"end pier")
            for floor in range(1,floors):
                y=3.78+(floor-1)*pitch
                end(u,y,.105,span_z,.26,.23,ivory,"end beam")
                for k in [-1,1]:window(end,u+k*span_z*.125,y+.91,1.61)
            window(end,u,.52,3.26,2.49)
    if stage>=2:rows.append([0,0,0,1,1,1,grey,"roofMesh",0,0,0,mesh])
    return rows

def quad(mesh,a,b,c,d,paint):
    for pt in (a,b,c,a,c,d):mesh["xyz"].extend(pt)
    mesh["colors"].extend([paint,paint])

def ridge(mesh,box,l,r,a,b,h,rise,paint,wall,offset=0):
    center=(a+b)/2+offset
    for s,z in [(-1,a),(1,b)]:
        near,far=sorted([center,z])
        y0,y1=(h+rise,h+.16) if s==1 else (h+.16,h+rise)
        A,B,C,D=(l,y0,near),(r,y0,near),(r,y1,far),(l,y1,far)
        E,F,G,H=(l,h,near),(r,h,near),(r,h,far),(l,h,far)
        quad(mesh,A,D,C,B,paint)
        quad(mesh,E,F,G,H,wall)
        quad(mesh,E,A,B,F,wall)
        quad(mesh,H,G,C,D,wall)
        quad(mesh,E,H,D,A,wall)
        quad(mesh,F,B,C,G,wall)
        for x in [l+.035,r-.035]:
            box(x,(y0+y1)/2-.052,(near+far)/2,math.hypot(far-near,y1-y0)+.16,.145,.16,
                "#e1dac9","rake",math.atan2(y1-y0,far-near),-math.pi/2)
        box((l+r)/2,h+.03,z,r-l,.19,.3,"#716862","gutter")
    box((l+r)/2,h+rise-.055,center,r-l,.16,.29,"#79594c","ridge")

def roof(mesh,box,l,r,a,b,h,c,i,num,stage):
    w=r-l
    rise=min(2.1,(b-a)*(.115 if num==24 else .085))
    if stage>=3:
        # Unequal pitches across the offset wings, with a folded party-wall cap.
        factor,shift={
            24:[(1.05,.02),(1,-.04),(.89,-.04),(.96,.01),(.83,.01),(1.08,0)],
            60:[(.93,0),(.93,0),(1.14,.055),(.95,.055),(1.09,-.02)]
        }[num][i]
        rise*=factor
        seam=(a+b)/2+shift*(b-a)
        ridge(mesh,box,l,r,a,b,h,rise,ROOF[c],"#be8d78",seam-(a+b)/2)
        if i and not (num==60 and i==1):
            for edge in (a,b):
                box(l+.085,h+(rise+.16)/2+.05,(edge+seam)/2,
                    math.hypot(edge-seam,rise-.16),.15,.22,"#756863","flashing",
                    math.atan((rise-.16)/(seam-edge)),-math.pi/2)
    else:
        ridge(mesh,box,l,r,a,b,h,rise,ROOF[c],"#a9614e")
    # Short returns over the stair stacks follow the edge supporting each stair.
    cells=max(3,round(w/3.0))
    if stage==2 and ((num==24 and i in (1,3,5)) or (num==60 and i in (0,2,4))):
        index=cells//2 if num==24 else int(i==0)
        for s,z in [(-1,a),(1,b)]:
            x=(l+r)/2+s*w*((index+.5)/cells-.5)
            box(x,h,z-s*.83,w/cells,1.21,1.71,"#ccc6b8","stair room")
            box(x,h+1.21,z-s*.83,w/cells+.33,.26,1.77,"#b5ada4","stair cap")
    for j in range(2 if w>=13 else 1):
        x=l+w*(.26+.48*j)
        for sign in (-1,1):
            if (i+j+sign)%3==0:continue
            for dx in [-.43,.43]:
                z=(a+b)/2+sign*(b-a)*.105
                box(x+dx,h,z,.48,rise+.57,.56,"#995448","flue")
                box(x+dx,h+rise+.57,z,.65,.1,.76,"#4f4b47","flue cap")

def elevation(f,window,num,span,n,h,pitch,idx,s,changes,white,stone,grey,iron,stage):
    count=max(3,round(span/3.0))
    bay=span/count
    # Group full stair shafts with stacked loggias. Let one core serve shorter runs.
    core=(0 if (idx+s)%2 else count-1) if span>=9 else -1
    if num==60:
        core=(1 if idx==0 else 0) if idx in [0,2,4] else -1
    else:
        core=count//2 if idx in [1,3,5] else -1
    if stage>=3:
        layout=list(partition(num,idx,s,span))
    else:
        layout=[((j+.5-count/2)*bay,bay,"S" if j==core else
                 "B" if j in (1,count-2) or (count>5 and j==count//2) else "W")
                for j in range(count)]
    for edge in [u-size/2 for u,size,_ in layout]+[span/2]:
        f(edge,0,.065,.225,h,.2,white,"pier")
    for floor in range(1,n):
        f(0,3.78+(floor-1)*pitch-.085,.081,span,.25,.19,white,"beam")
    f(0,h-.23,.22,span,.34,.72,white,"eave")
    for j,(u,bay,kind) in enumerate(layout):
        if stage>=3 and kind in "SN":
            stair(f,window,u,bay,n,h,pitch,num,idx,s,kind,white,stone,iron)
            if stage>=4 and kind=="S":
                f(u,3.126,1.08,.88,.092,.251,"#ffe5bf","porch light")
                if num==60:
                    for m in (-1,1):
                        f(u+m*(bay/2-.224),.449,.53,.106,2.77,1.064,"#91887d","lining")
                        f(u+m*(bay/2-.17),3.399,1.51,.115,.151,3.1,"#965842","verge")
                    f(u,3.343,3.038,bay+.49,.189,.139,"#865142","fascia")
                else:
                    f(u,3.76,1.51,.148,.154,3.24,"#a96350","ridge cap")
            continue
        shaft=kind=="S"
        balcony=kind=="B"
        if shaft:
            f(u,3.6,.45,bay-.04,h-2.37,1.04,stone,"stair tower")
            f(u,h+1.23,.56,bay+.4,.23,1.72,white,"stair hood")
            f(u,h+.68,1,bay*.71,.32,.11,iron,"stair louvre")
            f(u,0,.76,bay-.22,.48,1.61,grey,"entry platform")
            for k in range(3):f(u,0,1.7+k*.315,bay-.27,.48-.16*k,.33,grey,"tread")
            window(f,u,.6,bay*.72,2.31,.06,"#483b34")
            for k in (-1,1):
                f(u+k*.14,1.19,.33,.06,.47,.12,white,"handle")
                f(u+k*(bay/2-.16),0,.55,.21,3.75,1.17,stone,"jamb")
            f(u,3.14,.91,bay+.13,.19,1.96,"#985443","entrance canopy")
        elif stage>=3 and s==(1 if num==60 else -1):
            f(u,0,.07,bay,1.36,.18,grey,"basement")
            window(f,u,1.55,bay*.65,1.16)
            f(u,.49,.21,bay*.54,.45,.13,iron,"basement vent")
            for k in range(3):f(u,.54+k*.14,.29,bay*.53,.04,.05,stone,"slat")
        else:
            f(u,0,.13,bay,.96,.29,grey,"skirt")
            window(f,u,1,bay-.42,1.88)
            f(u,2.52,.25,bay-.34,.075,.09,white,"transom")
        for floor in range(1,n):
            y=3.78+(floor-1)*pitch
            seed=(floor*11+j*7+idx*3+num+s)%23
            if shaft:
                for k in [-1,1]:
                    window(f,u+k*bay*.235,y+.61,bay*.32,1.69,1,"#495356" if k<0 else "#838a89")
                f(u,y,1.09,.22,pitch,.26,white,"spine")
                continue
            if balcony:
                w=bay-.26
                f(u,y-.13,.68,w,.26,1.56,stone,"slab")
                window(f,u,y+.21,w*.8,2.19)
                if seed<3*changes:
                    f(u,y+.12,1.3,w,.83,.17,stone,"infill")
                    window(f,u,y+1.02,w-.14,1.54,1.25)
                    f(u,y+2.63,.67,w,.13,1.5,grey,"head")
                    for k in [-1,1]:f(u+k*(w/2-.06),y+.08,.69,.12,2.61,1.44,white,"cheek")
                else:
                    f(u,y+.13,1.37,w,.29,.15,stone,"apron")
                    f(u,y+1.03,1.37,w,.069,.096,white,"rail")
                    for k in [-1,1]:
                        f(u+k*(w/2-.065),y+.13,.72,.125,.94,1.38,stone,"return")
                    for k in range(11):f(u+w*(k-5)/11,y+.41,1.37,.043,.65,.052,white,"baluster")
                    if seed%4<changes:f(u,y+1.06,1.23,w*.68,.23,.27,"#62714c","planter")
                if floor==n-1:
                    f(u,h-.14,.75,w+.2,.14,1.65,"#77685f","shade")
            else:
                edge=1 if j<len(layout)/2 else -1
                px=u+edge*bay*.105
                f(px,y+.18,.073,bay*.65,pitch-.27,.16,stone if (j+idx)%3 else "#d2c7af","spandrel")
                if stage>=4:
                    f(px,y+.883,.184,bay*.61+.154,1.545,.112,white,"window liner")
                    if seed%5<changes:
                        f(px,y+2.32,.337,bay*.63+.097,.137,.214,white,"blind cassette")
                window(f,px,y+.96,bay*.61,1.39,.2)
                if seed%5<changes:f(px,y+1.53,.405,bay*.63,.83,.055,"#ccc9bb","blind")
                if seed%6<changes:
                    f(px,y+.23,.42,.71,.55,.49,grey,"condenser")
                    f(px,y+.32,.681,.45,.37,.065,iron,"grill")
                    for k in [-1,1]:f(px+.26*k,y+.124,.43,.075,.12,.5,iron,"bracket")

def gable(f,window,mesh,box,num,s,l,r,a,b,h,n,pitch,white,stone,brick,iron,stage):
    z=(a+b)/2
    u=-s*z
    length=b-a
    w=min(length*.47,7.86)
    deep=1.43 if num==24 else .85
    raised=stage>=3 and num==24
    height=h+(pitch if raised else 1.75 if num==24 else 1.14)
    f(u,3.57,deep/2,w,height-3.57,deep,brick,"projecting end")
    for k in (-1,1):
        p=u+k*(length+w)/4
        f(u+k*(length/2-.12),0,.068,.25,h,.21,white,"corner")
        f(u+k*w/2,0,deep/2,.27,height,deep+.22,white,"return pier")
        window(f,p,.6,(length-w)/2-.39,2.52)
        f(p,2.48,.24,(length-w)/2-.27,.1,.11,white,"transom")
        f(p,3.32,.42,(length-w)/2,.23,.96,"#92887c","fascia")
        if num==24 and s==1 and k==1:
            f(p,.51,.29,(length-w)/2-.36,2.38,.13,"#aa9572","shutter")
    f(u,3.72,deep+.055,.27,height-3.72,.17,white,"pier")
    f(u,0,.25,length,.44,.58,stone,"plinth")
    f(u,.44,.071,w-.33,2.99,.18,"#703d32","ground infill")
    for i in range(10):
        f(u+w*(i-4.5)/10,.44,.17,.041,2.93,.074,"#583730","groove")
    f(u,3.43,deep/2,w,.28,deep+.25,white,"soffit")
    for j in range(1,n):
        y=3.78+(j-1)*pitch
        f(u,y-.13,deep+.07,w,.29,.18,white,"beam")
        for k in (-1,1):
            f(u+k*(length+w)/4,y-.13,.081,(length-w)/2,.29,.2,white,"band")
            px=u+k*w*.25
            span=min(1.69,w*.31)
            window(f,px,y+.85,span,1.42,deep)
            blind=(j*7+k*3+num)%5<3
            if num==24 and s==1:
                blind=j in (((2,3,6) if k<0 else (1,2,3,4,5)) if raised else ((3,4,5,7) if k<0 else (2,3,4,6)))
            if stage>=4 and num==24 and s==1:
                if k<0 and j==min(3,n-1):
                    f(u-.44,y+1.79,deep+.33,.09,.16,.67,iron,"receiver arm")
                    for row in range(-5,6):
                        f(u-.44,y+1.81+row*.079,deep+.665,.081*math.sqrt(121-4*row*row),.083,.095,"#d4d4cb","dish")
                if k>0 and j in (2,4):
                    f(px,y+.22,deep+.185,.814,.48,.393,white,"compressor")
                    for q in range(5):f(px,y+.245+.09*q,deep+.386,.586,.047,.046,iron,"grille")
            if blind:
                drop=1.28 if raised and s==1 else .42+.17*((j+num+int(k))%6)
                f(px,y+2.35-drop,deep+.222,span+.11,drop,.059,"#c0bdb3","blind")
    # Recessed ground panel behind the projecting brick bay.
    f(u,3.16,deep*.5,w,.22,deep+.12,iron,"lintel")
    f(u+w*.29,1.36,.205,.76,1.04,.1,"#b19b7c","notice")
    f(u,height-.2,deep+.095,w+.28,.24,.47,white,"cornice")
    # The street bay rises past the eaves and has a separate shallow ridge.
    x=r if s>0 else l
    back=x
    if raised:
        run=min((r-l)*.46,4.35)
        back=x-s*run
        box((x+back)/2,h,z,run,pitch,w,brick,"attic return")
        f(u,h-.14,deep+.08,w,.27,.19,white,"beam")
        for k in (-1,1):
            window(f,u+k*w*.25,h+.74,min(1.7,w*.31),1.41,deep)
            box((x+back)/2,height-.16,z+k*w/2,run,.18,.21,white,"attic trim")
        if s==1:
            f(u-w*.25,h+.74,deep+.22,1.79,1.45,.06,"#c0bdb3","blind")
            f(u-w*.41,.45,.21,1.06,2.52,.11,"#503731","service door")
            f(u-w*.41,1.93,.29,.88,.94,.085,"#687476","pane")
            f(u+w*.32,.45,.21,1.12,2.52,.11,"#503731","service door")
            f(u+w*.32,2.62,.29,1.02,.24,.085,"#887868","vent")
            f(u+w*.27,1.5,.32,.06,.36,.09,white,"handle")
    ridge(mesh,box,min(back,x+s*deep),max(back,x+s*deep),z-w/2,z+w/2,height,.74,"#96584d",brick)


# Ordered in observer coordinates. Opposing facades have different circulation
# and balcony stacks. N is a narrow light well, S the main stair and entrance.
BAYS={
    60:{-1:{0:"BSBWWBNBW",2:"WBWBW",3:"WBSBW",4:"BWWBWN"},
        1:{0:"WWBBWWB",2:"BSWWW",3:"WBWWB",4:"WWBSBW"}},
    24:{1:{0:"WBW",1:"WSBWW",2:"BWWBW",3:"WWBSW",4:"WBWWB",5:"BSWW"},
        -1:{0:"BWW",1:"WBWWB",2:"WSBWW",3:"BWWBW",4:"WWBSW",5:"WWBW"}}
}

def partition(num,idx,side,span):
    pattern=list(BAYS[num][side][idx])
    weights=dict(W=3.12,B=2.74,S=4.16,N=1.86)
    total=lambda:sum(weights[c] for c in pattern)
    while total()>span*1.25 and len(pattern)>2:
        for c in "WBN":
            if c in pattern:
                pattern.pop(pattern.index(c))
                break
    j=0
    while total()<span*.83:
        pattern.insert(0 if j%2 else len(pattern),"WWB"[j%3])
        j+=1
    scale=span/total()
    x=-span/2
    for c in pattern:
        size=weights[c]*scale
        yield x+size/2,size,c
        x+=size

def stair(f,window,u,w,n,h,pitch,num,idx,side,kind,white,stone,iron):
    main=kind=="S"
    t=(1.34 if num==60 else 1.12) if main else .65
    rise=(1.94 if idx==0 else 1.68) if main else 1.03
    f(u,3.54,t/2,w-.05,h+rise-3.54,t,stone,"stair tower")
    f(u,h,-1.23,w-.05,rise,2.52,stone,"stair room")
    f(u,h+rise,(t-2.46)/2,w+.35,.2,t+3.26,white,"stair hood")
    f(u,h+rise+.2,(t-2.46)/2,w+.39,.08,t+3.3,"#79645b","stair cap")
    for k in (-1,1):
        f(u+k*w*.35,h+rise-.43,t+.045,w*.2,.25,.11,iron,"stair louvre")
        f(u+k*(w/2-.11),0,t/2,.22,h+rise,t+.13,white,"jamb")
    if not main:
        f(u,0,t/2,w-.1,3.55,t,stone,"service base")
        for floor in range(1,n):
            window(f,u-w*.17,3.78+(floor-1)*pitch+.17,w*.34,pitch-.33,t+.06,"#414344")
        return
    f(u,3.55,t+.08,w*.245,h-3.46,.21,white,"spine")
    for floor in range(1,n):
        y=3.78+(floor-1)*pitch
        for k in (-1,1):
            p=u+k*w*.278
            base=y+(.17 if k>0 else .58)
            window(f,p,base,w*.284,1.31 if k>0 else 1.17,t,
                   "#424749" if k>0 and floor<n-2 else "#83909b")
            f(p,base+1.48,t+.08,w*.325,.115,.22,white,"landing")
    # Recessed vestibule, split doors and fixed side lights.
    f(u,0,.93,w-.33,.45,1.9,stone,"entry platform")
    for j in range(3):f(u,0,2.04+j*.32,w-.34,.45-j*.15,.34,stone,"tread")
    f(u,.45,.085,w-.4,2.79,.19,iron,"vestibule")
    door=min(.94,(w-.73)/2)
    for k in (-1,1):
        p=u+k*door/2
        f(p,.48,.21,door-.04,2.17,.09,"#715344","door")
        f(p,.76,.275,door-.17,1.76,.055,"#3d5158","pane")
        f(u+k*.12,1.14,.36,.046,.64,.14,white,"handle")
        gap=(w-.46)/2-door
        if gap>.19:f(u+k*(door+gap/2),.62,.21,gap-.08,1.96,.07,"#52646b","pane")
    f(u,2.73,.21,w-.65,.39,.09,"#697576","pane")
    f(u+w/2-.11,1.26,t+.1,.17,.42,.09,iron,"intercom")
    f(u,3.21,1.47,w+.26,.16,3.04,white,"canopy")
    for k in (-1,1):
        f(u+k*(w/2-.18),2.98,1.67,.11,.24,2.33,iron,"canopy bracket")
    if num==24:
        half=(w+.51)/2
        for k in (-1,1):
            f(u+k*half/2,3.55,1.51,math.hypot(half,.45)+.03,.13,3.19,
              "#733e35","porch roof",-k*math.atan2(.45,half))
            f(u+k*(half-.48),0,2.88,.125,3.23,.125,iron,"porch post")
    else:
        f(u,3.37,1.5,w+.44,.095,3.14,"#7e5141","porch roof")
