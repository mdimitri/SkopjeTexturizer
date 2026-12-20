"""ASNOM brick family. Dimensions in metres, balcony faces on ±Z."""

plans={68:(23,23.2,15,"#a65d4b"),70:(24.8,24,18,"#ab5947"),72:(22,23.6,12,"#ae624e")}
def build(number,width=None,depth=None,levels=None,changes=2,stage=2):
    w,d,n,brick=plans[number]
    w,d,n=width or w,depth or d,levels or n
    if not (16<=w<=52 and 17<=d<=44 and 6<=n<=30 and 0<=changes<=4):
        raise ValueError("outside tower recipe range")
    rows=[]
    white,grey,glass,iron,shade="#eeeae1","#bbb6aa","#627686","#513937","#60564d"
    def box(x,y,z,a,h,b,c,tag="wall",tilt=0):
        assert min(a,h,b)>0
        rows.append([round(v,5) for v in (x,y+h/2,z,a,h,b)]+[c,tag,0,tilt])
    def face(x,z,nx,nz):
        def f(u,y,t,a,h,b,c,tag="wall",tilt=0):
            box(x+u*nz+t*nx,y,z-u*nx+t*nz,a if nz else b,h,b if nz else a,c,tag,tilt)
        return f
    def window(f,u,y,a,h=1.54,t=0,c=glass):
        f(u,y-.085,t+.057,a+.16,h+.17,.13,white,"frame")
        f(u,y,t+.148,a,h,.068,c,"pane")
        if stage:
            f(u,y-.12,t+.14,a+.24,.095,.35,grey,"sill")
            for j in range(1,round(a/.83)):
                f(u-a/2+j*a/round(a/.83),y,t+.19,.055,h,.052,white,"mullion")
    X,Z=w/2,d/2-1.42
    pitch=2.86
    top=3.85+(n-1)*pitch
    # Extra paired bays for wider plans. Preserve the central lightwell.
    stacks=max(1,round((X-1.25)/10.7))
    span=(X-1.25)/stacks
    bw=min(5.45,span*.53)
    if stage in (3,4,5):
        refined(number,n,changes,rows,box,face,window,X,Z,top,pitch,stacks,span,bw,brick,white,grey,glass,iron,stage)
        return rows
    box(0,0,0,w,top,2*Z-3.1,brick)
    for s in (-1,1):
        f=face(0,Z*s,0,s)
        f(0,0,-1.37,2.5,top,.4,shade)
        for k in (-1,1):
            f(k*(X+1.25)/2,0,-.8,X-1.25,top,1.6,white)
        f(0,0,-.72,.66,top,1.25,grey,"spine")
        f(0,top-.24,-.05,3.3,.27,3,grey,"hood")
        for floor in range(1,n):
            y=3.85+(floor-1)*pitch
            window(f,0,y+.61,2.22,1.78,-1.17,"#454745")
            for k in (-1,1):
                for j in range(stacks):
                    edge=X-j*span
                    u=k*(edge-bw/2)
                    mid=span-bw
                    center=k*(edge-bw-mid/2)
                    f(center,y,.061,mid*.24,pitch-.1,.126,brick)
                    for sign in (-1,1):
                        window(f,center+sign*mid*.30,y+.77,mid*.272)
                    window(f,u,y+.54,bw*.76,1.88)
                    seed=(floor*17+number*3+j*5+k*11+s*3)%29
                    if number==72 and s==1 and k==1:
                        seed={3:11,4:11,8:1}.get(floor,19)
                    if number==72 and floor==1:continue
                    f(u,y-.14,.78,bw,.23,1.77,white,"balcony slab")
                    f(u,y-.11,1.61,bw,.45,.16,white,"apron")
                    if stage and seed<changes*2:
                        f(u,y+.32,1.48,bw,.66,.17,grey,"infill")
                        window(f,u,y+1,bw-.18,1.61,1.46)
                        for sign in [-1,1]:
                            f(u+sign*(bw/2-.06),y+.08,.8,.12,2.58,1.56,grey,"return")
                    else:
                        f(u,y+.32,1.55,bw,.76,.072,iron,"screen")
                        f(u,y+1.08,1.55,bw,.06,.105,iron,"rail")
                        for sign in [-1,1]:
                            f(u+sign*(bw/2-.05),y+.09,.82,.08,1,1.54,iron,"rail")
                        if stage:
                            for l in range(16):
                                f(u+(l-7.5)*bw/16,y+.33,1.60,.043,.74,.046,"#936552","rib")
                            if changes and 10<=seed<10+changes:
                                f(u,y+1.1,1.39,bw*.77,.32,.38,"#596333","planter")
                    if stage and seed>=29-changes*2:
                        p=center+k*mid*.29
                        f(p,y+.19,.25,.72,.48,.51,grey,"condenser")
                        for b in (-.24,.24):f(p+b,y+.09,.23,.07,.11,.56,iron,"bracket")
        if stage>=2 and (s==-1 or number!=72):
            for k in (-1,1):
                f(k*(X+1.25)/2,0,.11,X-1.25,1.07,.24,brick,"base")
        for k in (-1,1):
            for j in range(max(2,round(X/2.6))):
                a=(X-1.25)/max(2,round(X/2.6))
                t=k*(1.25+(j+.5)*a)
                sill=.37 if stage<2 or (s==1 and number==72) else 1.07
                window(f,t,sill,a-.23,2.97-sill,c="#48565a")
                f(t,3.16,.19,a,.58,.41,iron if number==68 else grey,"fascia")
        window(f,0,.24,2.15,2.56,-1.16)
        f(0,2.96,.14,3.42,.25,2.96,"#914630","canopy")
        for j in range(3):f(0,0,.5+j*.33,3,.36-j*.12,3,grey,"step")
        side=face(X*s,0,s,0)
        band=min(11,Z*1.04)
        side(0,0,.055,band,top,.13,white)
        for floor in range(n):
            y=0 if not floor else 3.85+(floor-1)*pitch
            side(0,y,.031,2*Z,.115,.08,white,"floor band")
            for k in [-1,1]:
                side(k*band*.35,y,.14,.7,pitch-.1,.09,brick)
                window(side,k*band*.22,y+.85,1.19,t=.12)
                window(side,k*band*.43,y+.89,.79,1.14,.12)
            window(side,0,y+.64,1.66,1.74,.12)
            if stage:
                side(0,y+.1,.44,2.04,.24,.89,white,"ledge")
                side(0,y+.34,.81,1.94,.53,.105,grey,"guard")
                for k in (-1,1):side(k*.92,y+.34,.44,.09,.53,.79,grey,"return")
    if not stage:
        box(0,top,0,w,.26,2*Z,grey,"roof")
        return rows
    # Side gables follow the individual roof steps. Raised stair head.
    lift={68:2.55,70:2.95,72:2.28}[number]
    for k in (-1,1):
        for j in range(3):
            run=Z/3
            h=.56+lift*(j+.5)/3
            z=k*(Z-(j+.5)*run)
            box(0,top,z,w,h,run,brick,"gable")
            box(0,top+h,z,w+.28,.19,run+.27,grey,"roof")
            for sign in (-1,1):
                box(sign*(X-.11),top+h+.19,z,.23,.28,run,brick,"parapet")
    box(0,top+lift,0,w*.42,1.86,5,grey,"stair head")
    box(0,top+lift+1.86,0,w*.42+.35,.19,5.32,"#88837b","coping")
    if stage>=2:details(box,face,number,X,Z,top,lift,brick,white,grey)
    return rows

def details(box,face,number,X,Z,top,lift,brick,white,grey):
    # Move the roof access, exhaust stacks and concrete returns with the tier.
    for sign in (-1,1):
        f=face(0,sign*Z,0,sign)
        f(0,top+.02,.05,2.6,.47,.71,grey,"hood")
        for j in (-1,1):
            f(j*(X-.21),0,.085,.38,top,.18,brick,"pier")
            f(j*1.27,0,.11,.14,top,.24,white,"reveal")
        for k in range(3):
            y=top+.75+lift*(k+.5)/3
            z=sign*Z*(5-2*k)/6
            for j in (-1,1):
                x=j*(X*.71)
                finish="#895055" if number==68 and j==1 and sign==-1 else "#aaa49a"
                box(x,y,z,X*.52,.14,Z/3-.16,finish,"roof bay")
                box(x,y+.14,z+sign*(Z/6-.18),X*.52,.22,.21,grey,"upstand")
                if (k+j+number+sign)%3:
                    box(x,y+.14,z,.59,.79,.69,grey,"flue")
                    box(x,y+.93,z,.76,.1,.86,"#555454","cap")
            if k!=2:
                box(0,y,z,X*.78,.15,Z/3-.12,"#c0b9ab","deck")
        # Narrow vertical ribs on the end wall, carrying the floor bands.
        end=face(sign*X,0,sign,0)
        end(0,top+.15,.04,2.6,1.01,.22,brick,"attic")
        for i in [-1,1]:
            end(i*min(5.5,Z*.52),0,.14,.12,top,.29,white,"seam")
        if number==72 and sign==-1:
            for i in [-1,1]:
                end(i*2.88,0,.31,.32,top,.67,brick,"rib")
    for j in range(-2,3):
        box(j*1.29,top+lift+2.05,.48,.78,.74,.85,"#9b948b","vent")
        box(j*1.29,top+lift+2.79,.48,.92,.11,1,"#484442","cover")

def refined(number,n,changes,rows,box,face,window,X,Z,top,pitch,stacks,span,bw,brick,white,grey,glass,iron,stage):
    # The outer quarters recede independently of the continuous stair core.
    count={68:2,70:2,72:1}[number]
    start=n-count
    line=top-count*pitch
    cut={68:1.32,70:1.05,72:.54}[number]
    edge=X-bw
    box(0,0,0,X*2,top,2*Z-3.1,brick)
    for s in (-1,1):
        f=face(0,Z*s,0,s)
        f(0,0,-1.37,2.5,top,.4,"#5c544d")
        f(0,3.54,-.58,.65,top-3.54,1.27,grey,"spine")
        f(0,top-.24,-.05,3.3,.27,3,grey,"hood")
        for k in (-1,1):
            f(k*(edge+1.25)/2,0,-.8,edge-1.25,top,1.6,white)
            x=k*(X-bw/2)
            f(x,0,-.8,bw,line,1.6,brick)
            f(x,line,-.8-cut/2,bw,top-line,1.6-cut,brick)
            f(k*1.28,3.55,.09,.13,top-3.55,.21,brick,"reveal")
        for floor in range(1,n):
            y=3.85+(floor-1)*pitch
            window(f,0,y+.61,2.22,1.78,-1.17,"#454745")
            f(0,y,-.55,2.5,.16,1.32,grey,"landing")
            for k in [-1,1]:
                f(k*.8,y+.98,-.02,.92,.06,.08,iron,"rail")
                for i in range(6):f(k*(.39+i*.16),y+.15,-.02,.035,.84,.04,iron,"baluster")
                for j in range(stacks):
                    u=k*(X-j*span-bw/2)
                    mid=span-bw
                    center=k*(X-j*span-bw-mid/2)
                    setback=cut if floor>=start and not j else 0
                    seed=(floor*17+number*3+j*5+k*11+s*3)%29
                    f(center,y,.061,mid*.24,pitch-.1,.126,brick)
                    terrace=floor==n-1 and number!=72
                    for sign in (-1,1):
                        px=center+sign*mid*.30
                        window(f,px,y+(.16 if terrace else .77),mid*.272,2.18 if terrace else 1.54,c=("#596779" if (seed+sign)%3 else "#86969e"))
                        if changes and (seed+sign*3)%9<changes:
                            f(px,y+1.64,.225,mid*.272,.68,.064,"#cec9bd","blind")
                    if not terrace and seed>=29-changes*2:
                        p=center+k*mid*.29
                        f(p,y+.19,.25,.72,.48,.51,grey,"condenser")
                        for b in (-.24,.24):f(p+b,y+.09,.23,.07,.11,.56,iron,"bracket")
                    window(f,u,y+.54,bw*.76,1.88,-setback)
                    if number==72 and floor==1:continue
                    # Select local closures and planted parapets from the exposed stack.
                    kind="closed" if seed<changes*2 else "green" if 10<=seed<10+changes else "open"
                    if number==72 and s==1 and k==1 and changes:
                        kind={4:"green",5:"green",8:"closed",10:"green"}.get(floor,"open")
                    if number==68 and s==-1 and k==-1 and changes:
                        kind={2:"closed",3:"green",5:"closed",6:"green",8:"closed",12:"closed"}.get(floor,"open")
                    if floor==start:kind="open"
                    lip=1.62-setback if floor!=start else 1.62
                    if floor==start:lip=min(lip,2.25-setback)
                    if floor>=start and number!=72 and not j:
                        u-=k*.27
                    a=bw-(.54 if floor>=start and number!=72 and not j else 0)
                    balcony(f,u,y,a,-setback,lip,kind,seed,white,grey,iron,window)
                    if stage>=4:
                        if kind=="closed":
                            f(u,y+2.55,lip+.071,a-.11,.168,.218,white,"shutter box")
                            f(u,y+1.86,lip+.063,a-.14,.052,.082,white,"transom")
                            if changes and ((floor+s+k)%4 or number==68):
                                drop=.41+.28*((seed+floor)%4)
                                f(u,y+2.58-drop,lip+.09,a-.21,drop,.099,"#cbc9c0","blind")
                        elif number==72 and s>0:
                            f(u,y+.29,lip+.045,a,.125,.11,white,"coping")
                            f(u,y+.76,lip+.037,a,.05,.077,iron,"rail")
                        elif number==70:
                            for q in (-1,1):
                                f(u+q*.272*a,y+.4,lip+.036,.074,.635,.076,grey,"screen divider")
                    if floor==start and not j and a<bw:
                        f(k*(X-.27),y-.14,-cut/2,.54,.24,cut+.1,white,"return")
                        f(k*(X-.27),y+.1,-cut/2,.53,.94,cut,brick,"terrace cheek")
                    if floor==n-1:
                        f(u,top-.13,(lip-setback)/2,a,.16,lip+setback+.14,grey,"top slab")
                        if number!=72:
                            f(center,y-.13,.56,mid,.21,1.24,white,"upper terrace")
                            f(center,y+.08,1.10,mid,.98,.11,iron,"upper guard")
                            for end in (-1,1):
                                f(center+end*(mid/2-.06),y+.08,.55,.11,.98,1.10,iron,"upper return")
                            f(center,top-.12,.53,mid,.17,1.16,grey,"terrace roof")
        entrance(f,number,s,X,window,white,grey,iron,brick,box,rows)
        if stage>=4:
            raised=.85 if number==72 and s>0 else .51 if number==68 else .34
            for sign in (-1,1):
                f(sign*1.12,raised,-.018,.132,3.12-raised,.134,iron,"jamb")
                f(sign*.13,raised+.93,-.957,.056,.069,.174,iron,"pull mount")
                f(sign*1.12,raised+1.,.049,.101,.307,.077,grey,"intercom")
            f(0,raised+2.02,-.962,2.25,.075,.09,grey,"transom")
            f(0,3.029,.56,.513,.1,.315,"#f5e6bf","light")
            f(0,3.014,1.695,3.43,.21,.122,brick,"canopy edge")
            if number==72 and s>0:
                for sign in ((-1,) if stage>=5 else (-1,1)):
                    cell=(X-1.25)/max(3,round((X-1.25)/2.31))
                    u=sign*(X-cell/2)
                    f(u,.27,.39,cell-.2,2.146,.089,white,"shop door frame")
                    window(f,u,.32,cell-.38,2.02,.405,"#49595c")
                    for side in (-1,1):f(u+side*.096,1.1,.635,.053,.51,.128,iron,"handle")
                    f(u,0,.51,cell-.12,.269,.71,grey,"threshold")
                    f(u,0,.993,cell-.12,.131,.28,grey,"step")
            elif number==68:
                f(0,2.93,1.546,2.53,.125,.165,grey,"visor")
        end=face(s*X,0,s,0)
        band=min(11,Z*1.04)
        end(0,0,.055,band,top,.13,white)
        for floor in range(n):
            y=0 if not floor else 3.85+(floor-1)*pitch
            length=Z-(cut if floor>=start else 0)
            for k in [-1,1]:
                end(k*(length+band/2)/2,y,.031,length-band/2,.11,.08,white,"floor band")
                end(k*band*.35,y,.14,.7,pitch-.1,.09,brick)
                window(end,k*band*.22,y+.85,1.19,t=.12)
                window(end,k*band*.43,y+.89,.79,1.14,.12)
            window(end,0,y+.64,1.66,1.74,.12)
            if number!=72 or s==1:
                end(0,y+.1,.44,2.04,.24,.89,white,"ledge")
                end(0,y+.34,.81,1.94,.53,.105,grey,"guard")
                for k in (-1,1):end(k*.92,y+.34,.44,.09,.53,.79,grey,"return")
        if number==72 and s==-1:
            for i in [-1,1]:end(i*2.88,0,.31,.32,top,.67,brick,"rib")
    crown(number,rows,box,face,window,X,Z,edge,cut,top,brick,grey,stage)

def balcony(f,u,y,a,back,lip,kind,seed,white,grey,iron,window):
    mid=(lip+back)/2
    length=lip-back
    f(u,y-.14,mid,a,.23,length+.14,white,"balcony slab")
    f(u,y-.11,lip,a,.45,.16,white,"apron")
    if kind=="closed":
        f(u,y+.32,lip-.075,a,.66,.17,grey,"infill")
        window(f,u,y+1,a-.18,1.61,lip-.16,"#72818e")
        for sign in [-1,1]:
            f(u+sign*(a/2-.06),y+.08,mid,.12,2.58,length,grey,"return")
        f(u,y+2.64,mid,a,.09,length,grey,"soffit")
        return
    paint=[iron,"#70544a","#72544b","#583e34","#483333"][seed%5]
    f(u,y+.32,lip-.065,a,.73,.083,paint,"screen")
    f(u,y+1.05,lip-.065,a,.06,.105,iron,"rail")
    for sign in [-1,1]:
        f(u+sign*(a/2-.05),y+.09,mid,.08,1,length,paint,"rail")
        f(u+sign*(a/2-.06),y-.1,mid,.12,.43,length,white,"slab return")
    for l in range(16):
        f(u+(l-7.5)*a/16,y+.33,lip-.01,.047,.73,.046,"#936552","rib")
    if kind=="green":
        f(u,y+.97,lip-.24,a*.78,.24,.35,"#886755","planter")
        for i in range(7):
            f(u+a*(i-3)/9,y+1.21,lip-.21,a*.115,.15+.09*((i+seed)%4),.37,["#57673a","#637a40","#788749"][i%3],"leaves")


def entrance(f,number,s,X,window,white,grey,iron,brick,box,rows):
    shops=number==72 and s==1
    height=.85 if shops else .51 if number==68 else .34
    n=round(height/.17)
    f(0,0,-.17,2.54,height,2.26,grey,"landing")
    window(f,0,height+.09,2.21,2.01,-1.16,"#354142")
    for k in (-1,1):
        f(k*.55,height,-.89,.09,2.12,.15,iron,"door stile")
        f(k*.13,height+.81,-.83,.045,.41,.13,white,"handle")
        f(k*1.22,height,-.55,.09,2.38,1.19,brick,"door reveal")
        cells=max(3,round((X-1.25)/2.31))
        a=(X-1.25)/cells
        for j in range(cells):
            x=k*(1.25+(j+.5)*a)
            sill=.27 if shops else (.26 if number==68 and j==0 else .96)
            f(x,0,.075,a,sill,.16,grey if shops else brick,"base")
            window(f,x,sill,a-.22,2.91-sill,.09,("#637678" if shops else "#465052"))
            f(x,2.44,.32,a-.17,.078,.086,white,"transom")
            f(x,3.05,.17,a,.62,.35,("#52735b" if k<0 else "#79433f") if shops else "#686767","fascia")
            f(x,2.96,.49,a,.1,.99,grey,"awning")
    f(0,3.12,.26,3.35,.17,2.95,"#994333" if shops else "#817769","canopy")
    for j in range(14):f((j-6.5)*.24,3.28,.27,.046,.054,2.95,iron,"canopy seam")
    for j in range(n):
        f(-.28,0,1.11+j*.32,1.98,height-j*.17,.32,grey,"step")
    for side in (-1,1):
        for j in range(n+1):
            t=.97+j*.32
            h=height-.17*j
            f(-.28+side*.96,h,t,.055,.86,.06,iron,"post")
        from math import atan,hypot,pi
        box(s*(-.28+side*.96),height/2+.817,s*(.97+n*.16),hypot(.32*n,height),.066,.065,iron,"handrail",-atan(.17/.32))
        rows[-1].append(-s*pi/2)
    if shops:
        # Side ramp along the shopfront. Use one continuous inclined slab and rail.
        f(2.26,0,1.08,2.12,height,1.60,grey,"landing")
        f(1.02,0,1.39,.42,height,.96,grey,"landing")
        length=min(7.5,X-3.32)
        for j in range(7):
            f(3.32+j*length/6,0,1.83,.055,height*(1-j/6)+.91,.055,iron,"post")
        from math import atan,hypot
        # This entrance faces local +Z.
        for y,z,h,d,tag in [(height/2-.063,1.08,.14,1.60,"ramp"),(height/2+.89,1.83,.06,.065,"handrail")]:
            f(3.32+length/2,y-h/2,z,hypot(length,height),h,d,grey if tag=="ramp" else iron,tag,-atan(height/length))

def crown(number,rows,box,face,window,X,Z,edge,cut,top,brick,grey,stage):
    # Closed wedges along Z with an abrupt change of level above the stair bays.
    rise={68:2.6,70:3.05,72:2.32}[number]
    seam=Z*{68:.46,70:.52,72:.54}[number]
    mesh=dict(xyz=[],colors=[])
    def quad(a,b,c,d,paint):
        for pt in (a,b,c,a,c,d):mesh["xyz"].extend(pt)
        mesh["colors"].extend([paint,paint])
    def wedge(l,r,z0,z1,h0,h1,paint):
        a,b,c,d=(l,top,z0),(r,top,z0),(r,top,z1),(l,top,z1)
        A,B,C,D=(l,h0,z0),(r,h0,z0),(r,h1,z1),(l,h1,z1)
        quad(A,D,C,B,paint)
        quad(a,b,c,d,brick)
        quad(a,A,B,b,brick)
        quad(d,c,C,D,brick)
        quad(a,d,D,A,brick)
        quad(b,B,C,c,brick)
    for k in (-1,1):
        # On 68 two red roof panels are visible on the northern half.
        for i,(l,r) in enumerate([(-X,-edge),(-edge,0),(0,edge),(edge,X)]):
            end=Z-(cut if i in (0,3) else 0)
            for part,(start,stop,y0,y1) in enumerate([(0,seam,rise,rise*.67),(seam,end,rise*.46,.45)]):
                red=number==68 and k<0 and (i,part) in [(2,1),(3,0)]
                paint="#93585c" if red else ["#bcb8ae","#c5c1b6","#c0bab0","#b1ada6"][(number+i+part)%4]
                if k>0:wedge(l,r,start,stop,top+y0,top+y1,paint)
                else:wedge(l,r,-stop,-start,top+y1,top+y0,paint)
                for pos in [l+.075,r-.075]:
                    # Flashing follows the pitch, seated into the roof at both ends.
                    import math
                    box(pos,top+(y0+y1)/2-.025,k*(start+stop)/2,
                        math.hypot(stop-start,y1-y0),.15,.115,"#776e68","flashing",math.atan2(y1-y0,stop-start))
                    rows[-1].append(-k*math.pi/2)
                box((l+r)/2,top+y1-.055,k*(stop-.05),r-l,.17,.13,"#817971","drip")
                if stage>=5:
                    if part==0:
                        if k>0:box((l+r)/2,top+y0-.12,0,r-l,.205,.28,"#969084","ridge")
                        box((l+r)/2,top+y1-.34,k*(stop+.028),r-l,.331,.089,"#726f65","step flashing")
                    if red or (number==70 and i in (0,3)) or (number==72 and i in (1,2) and part):
                        count=max(3,round((r-l)/.91))
                        for m in range(1,count):
                            box(l+(r-l)*m/count,top+(y0+y1)/2-.027,k*(start+stop)/2,
                                math.hypot(stop-start,y1-y0),.074,.052,"#814b47" if red else "#999388","fold",math.atan2(y1-y0,stop-start))
                            rows[-1].append(-k*math.pi/2)
                banks={68:{(-1,3,1),(1,3,1),(-1,1,0)},70:{(-1,3,1),(1,3,1),(-1,1,0),(1,1,0)},72:{(-1,1,1),(1,2,0),(-1,3,0)}}
                if (k,i,part) in banks[number]:
                    for t in [.32,.71]:
                        z=k*(start+stop)/2
                        h=top+(y0+y1)/2
                        box(l+t*(r-l),h-.29,z,.59,.9,.57,grey,"flue")
                        box(l+t*(r-l),h+.61,z,.78,.095,.78,"#565454","cap")
        # Stagger the short separation walls and return them at the eaves.
        for j in [-1,1]:
            pos=j*(X+edge)/2
            box(pos,top+.43,k*(Z-cut-.13),X-edge,.22,.21,"#a9a399","eave")
        f=face(k*X,0,k,0)
        window(f,0,top+.23,1.55,1.02,0,"#465664")
        f(0,top+1.4,.34,2.1,.14,.82,grey,"hood")
    rows.append([0,0,0,1,1,1,brick,"roofMesh",0,0,0,mesh])
    length=X*{68:.79,70:.87,72:.72}[number]
    x={68:-.54,70:.24,72:1.04}[number]
    box(x,top+rise-.68,0,length,1.52,2.65,grey,"lift room")
    box(x,top+rise+.84,0,length+.28,.17,2.91,"#8d877c","coping")
    for i in [-1,0,1]:
        box(x+i*length*.31,top+rise+.12,1.36,1.13,.46,.13,"#494a48","louvre")
        for j in range(3):
            box(x+i*length*.31,top+rise+.18+j*.14,1.45,1.13,.036,.13,grey,"slat")
    if stage>=5:
        for sign in (-1,1):
            box(x,top+rise+.97,sign*1.377,length+.28,.166,.14,grey,"cap return")
            box(x+sign*(length/2+.065),top+rise+.97,0,.151,.166,2.64,grey,"cap end")
        shaft=x+{68:-.24,70:.24,72:0}[number]*length
        box(shaft,top+rise+.965,0,1.97,.252,1.71,"#6b6861","roof hatch")
        box(shaft,top+rise+1.213,0,2.09,.121,1.82,"#c0b9a7","hatch lid")
