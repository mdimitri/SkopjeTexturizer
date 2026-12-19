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
        def f(u,y,t,a,h,b,c,tag="wall"):
            box(x+u*nz+t*nx,y,z-u*nx+t*nz,a if nz else b,h,b if nz else a,c,tag)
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
