"""Jane Sandanski parallel shop and residential bars. Local +X is NE."""
import math
from .frame_blocks import ridge

PLANS={67:("osm_79989330",57.3,19.1,7,-53.1),59:("osm_79989333",56.7,19.4,7,-52.5)}

def build(number,width=None,depth=None,levels=None,changes=2,stage=2):
    _,W,D,N,_=PLANS[number]
    w,d,n=width or W,depth or D,levels or N
    if not (32<=w<=110 and 16<=d<=36 and 5<=n<=18 and stage in (0,1,2) and 0<=changes<=4):
        raise ValueError("outside gallery block range")
    if stage==2:n-=1  # top level is within the roof
    rows=[]
    cream,brick,metal,glass,roof="#f3efe3","#b96249","#534d49","#62717a","#ac6450"
    front=1 if number==67 else -1
    pitch=2.94
    podium=7.65
    h=podium+(n-2)*pitch
    def box(x,y,z,a,height,b,color,tag="wall",roll=0,yaw=0):
        assert min(a,height,b)>0,(a,height,b,tag)
        rows.append([round(v,5) for v in (x,y+height/2,z,a,height,b)]+[color,tag,0,roll,yaw])
    def face(x,z,nx,nz):
        def f(u,y,t,a,height,b,color,tag="wall"):
            box(x+nz*u+nx*t,y,z-nx*u+nz*t,a if nz else b,height,b if nz else a,color,tag)
        return f
    def pane(f,u,y,a,b,t=0,color=glass):
        f(u,y-.065,t+.055,a+.13,b+.13,.14,cream,"frame")
        f(u,y,t+.15,a,b,.08,color,"pane")
        if stage==2:
            for k in range(1,math.ceil(a/1.26)):
                f(u+a*(k/math.ceil(a/1.26)-.5),y,t+.21,.06,b,.06,cream,"mullion")
            f(u,y-.1,t+.14,a+.17,.075,.29,cream,"sill")
    if not stage:
        box(0,0,0,w,h,d,brick)
        for side in (-1,1):
            f=face(0,side*d/2,0,side)
            count=round(w/3.5)
            for i in range(count):
                for j in range(n):pane(f,w*((i+.5)/count-.5),j*h/n+.7,1.9,1.58)
        return rows
    mesh=dict(xyz=[],colors=[])
    modules=max(1,round(w/28.5))
    span=w/modules
    gap=max(4.5,d*.28)
    bar=(d-gap)/2
    box(0,0,0,w,podium,d,brick,"commercial base")
    if stage==2:
        box(0,podium-.01,0,w,.08,gap,"#817c73","court deck")
    for m in range(modules):
        x=(m+.5-modules/2)*span
        link=span*.60
        box(x,podium,0,link,h-podium,gap,brick,"cross wing")
        if stage==1:box(x,h,0,link,.15,gap,roof,"link roof")
        else:
            for k in (-1,1):
                # Twin roof returns separated by a raised service head.
                r=x+k*link/4
                ridge(mesh,box,r-link/4,r+link/4,-gap/2,gap/2,h,1.3,
                      "#ac6356" if m==0 else "#bd7763",brick)
                for j in range(n-2):
                    end=face(x+k*link/2,0,k,0)
                    pane(end,0,podium+j*pitch+.88,1.58,1.35)
                    end(0,podium+j*pitch,.06,gap,.29,.15,cream,"court beam")
            box(x,h,-front*gap*.22,3.04,2.4,2.94,cream,"lift room")
            box(x,h+2.4,-front*gap*.22,3.33,.16,3.17,roof,"lift cap")


        for side in (-1,1):
            z=side*d/2
            street=side==front
            f=face(x,z,0,side)
            box(x,podium,z-side*bar/2,span,h-podium,bar,brick,"gallery wing")
            if stage==2:
                low,high=sorted((z,z-side*bar))
                rise=1.77 if street and number==67 else 1.24
                ridge(mesh,box,x-span/2,x+span/2,low,high,h,rise,
                      "#b16b56" if street else "#985950",brick,side*.1*bar)
                for k in (-1,1):
                    box(x+k*span*.22,h,z-side*bar*.45,.54,rise+.59,.67,brick,"flue")
                    box(x+k*span*.22,h+rise+.59,z-side*bar*.45,.71,.12,.87,metal,"pot")
                facade(f,pane,number,m,street,span,n,h,podium,pitch,changes,cream,brick,metal)
                continue
            box(x,h,z-side*bar/2,span+.08,.22,bar+.5,roof,"roof")
            for j in range(6):
                a=span/6
                u=(j-2.5)*a
                pane(f,u,.28,a-.31,2.88)
                pane(f,u,4.35,a-.32,2.68)
                f(u,3.37,.13,a,.77,.37,cream,"shop sign")
            for j in range(n-2):
                y=podium+j*pitch
                f(0,y-.1,.08,span,.36,.19,cream,"beam")
                for k in range(8):
                    a=span/8
                    u=(k-3.5)*a
                    if k in (1,6):
                        f(u,y,.62,2.88,.18,1.45,cream,"balcony slab")
                        f(u,y+.18,1.28,2.88,.92,.16,cream,"parapet")
                        pane(f,u,y+.21,2.26,2.19)
                    else:pane(f,u,y+.91,1.81,1.4)
            for k in range(5):f((k-2)*span/4,podium,.1,.4,h-podium,.23,cream,"pier")
            f(0,h-.19,.34,span,.3,.84,cream,"cornice")
    for s in (-1,1):
        f=face(s*w/2,0,s,0)
        for k in (-1,1):
            u=k*(gap+bar)/2
            pane(f,u,.38,bar-.46,2.72)
            pane(f,u,4.35,bar-.46,2.68)
            for j in range(n-2):
                y=podium+j*pitch
                f(u,y,.09,bar,.28,.21,cream,"end beam")
                pane(f,u+k*.82,y+.87,1.47,1.5)
                if stage==2:
                    f(u-k*(bar/2-.14),y,.08,.28,pitch,.22,cream,"edge")
                    f(u+k*(bar/2-.14),y,.08,.28,pitch,.22,cream,"edge")
                    if s==1:
                        f(u-k*bar*.24,y,.51,bar*.38,.17,1.11,cream,"end balcony")
                        f(u-k*bar*.24,y+.17,1,bar*.38,.85,.17,cream,"return")
                        pane(f,u-k*bar*.24,y+.23,bar*.29,2.04)
            if stage==2:f(u,h-.2,.35,bar,.28,.84,cream,"end cornice")
    if mesh['xyz']:rows.append([0,0,0,1,1,1,cream,"roofMesh",0,0,0,mesh])
    return rows


def facade(f,pane,num,m,street,span,n,h,base,pitch,changes,white,brick,iron):
    # Recessed stair with two projecting balcony stacks and broad brick fields.
    core=min(2.85,span*.13)
    wing=(span-core)/2
    f(0,0,.08,core,base,.2,iron,"portal")
    pane(f,0,.26,core-.45,2.64,.18,"#344146")
    for k in (-1,1):
        f(k*.13,1.08,.46,.05,.6,.11,white,"handle")
    f(0,3.2,.83,core+.3,.17,1.75,white,"door hood")
    f(0,0,.52,core,.22,1.18,white,"step")
    f(0,.0,1.3,core,.11,.44,white,"step")
    for j in range(n-1):
        y=base+(j-1)*pitch
        pane(f,0,y+.34,core-.16,1.43,.04,"#414e56")
        f(0,y-.06,.16,core,.28,.37,white,"landing")
    for k in (-1,1):
        x=k*(core/2+wing/2)
        depth=.85 if street else .48
        f(x,base,depth/2,wing,h-base,depth,brick,"raised field")
        f(k*(core/2+.12),0,depth/2,.27,h,depth+.28,white,"shaft reveal")
        if street:
            # Relief at the heads of the two narrow stair returns.
            f(k*(core/2+.24),base,depth+.11,.47,h-base+.38,.34,white,"stair cheek")
        f(x,h-.16,depth+.35,wing,.26,.88,white,"eave")
        shops=max(2,round(wing/4.5))
        a=wing/shops
        for i in range(shops):
            u=x+(i+.5-shops/2)*a
            f(u-a/2,0,.19,.28,base,.43,white,"shop pier")
            solid=(num==59 and (i+m+(k>0))%3==0) or (not street and i%2==0)
            if solid:
                f(u,0,.12,a-.18,base,.26,"#d1caba","rendered base")
                pane(f,u,1.26,a*.59,1.47,.26)
                pane(f,u,4.87,a*.65,1.58,.26)
                f(u,.14,.27,a-.22,.66,.23,"#8d8a82","base trim")
                continue
            pane(f,u,.22,a-.32,2.84,.06,"#465860")
            pane(f,u,4.52,a-.32,2.45,.07,"#73838a")
            f(u,3.24,.32,a-.1,.94,.46,white,"fascia")
            color=["#45545a","#688f90","#be9e59","#8a5148"][(i+m+(k>0))%4]
            if street:
                f(u,3.43,.58,a-.35,.65,.1,color,"sign")

            f(u,6.99,.23,a,.55,.49,"#e8dfc7","lintel")
            f(u,5.63,.32,a-.22,.056,.09,iron,"transom")
            f(u,3.12,.73,a,.12,1.55,iron,"awning")
            if num==67 and street and k<0:
                for q in range(6):
                    f(u,3.12-q*.075,.91+q*.281,a,.085,.31,white,"awning fold")
            f(u+.21*a,.12,.32,1.16,2.6,.09,iron,"shop door")
            pane(f,u+.21*a,.26,.94,2.24,.35)
        bw=min(2.94,wing*.245)
        bx=k*(core/2+wing*(.39 if street else .52))
        openings=max(2,round((wing-bw)/3.35))
        inside=abs(bx)-core/2-bw/2
        outer=wing-bw-inside
        f(k*(span/2-.15),base,depth,.36,h-base,.29,white,"corner")
        f(bx,base,depth+.06,bw,h-base,.22,white,"stack")
        for j in range(n-2):
            y=base+j*pitch
            seed=(num+7*j+3*m+5*k+int(street))%11
            f(x,y-.19,depth+.05,wing,.55,.24,white,"beam")
            for idx in range(openings):
                space=inside if idx==0 else outer/(openings-1)
                u=k*(core/2+inside/2) if idx==0 else bx+k*(bw/2+space*(idx-.5))
                a=min(1.74,space-.43)
                if num==67 and street and ((k<0 and m==0) or (k>0 and m==1)):
                    if idx==openings-1:continue
                    if idx==openings-2 and idx>0:u-=k*.24
                if idx>0 and (m==0)==(k<0):u-=k*max(0,(space-a)*.25)
                pane(f,u,y+1.01,a,1.46,depth)
                if (seed+idx)%6<changes:
                    f(u,y+1.45,depth+.25,a+.09,1.06,.08,"#ddd9cb","shutter")
                if (seed+idx)%8<changes:
                    f(u,y+.22,depth+.31,.76,.56,.52,"#b8b8b0","AC")
                    f(u,y+.34,depth+.59,.44,.34,.06,iron,"grille")
            if street and k>0 and m==0 and num==67:
                f(bx+bw/2+outer/2,y,depth+.05,.29,pitch,.21,white,"panel joint")
            f(bx,y,depth+.76,bw,.22,1.65,white,"slab")
            f(bx,y+.22,depth+1.48,bw,.92,.19,white,"balcony")
            pane(f,bx,y+.23,bw-.37,2.28,depth+.18)
            closed=seed<(2 if num==67 else 6)+changes-2
            if street and num==67 and not m and changes==2:closed=(k<0 and j==3)
            for sign in (-1,1):
                f(bx+sign*(bw/2-.085),y+.22,depth+.81,.17,
                  pitch-.22 if closed else .92,1.46,white,"cheek")
            if closed:pane(f,bx,y+1.22,bw-.21,1.52,depth+1.41)
            else:f(bx,y+1.15,depth+1.47,bw,.073,.12,iron,"rail")
        # Narrow rooftop terraces alternate with enclosed dormers.
        f(bx,h-.13,depth+.82,bw+.23,.19,1.82,white,"top slab")
        if street and (num==67 or k==1):
            f(bx,h,.04,bw,2.15,2.42,brick,"dormer")
            pane(f,bx,h+.29,bw-.28,1.66,1.26)
            f(bx,h+.05,depth+1.49,bw,.71,.18,white,"attic parapet")
            f(bx,h+2.15,.62,bw+.37,.19,3.92,roof_color(num),"attic roof")
            f(bx,h+2.11,2.59,bw+.37,.19,.14,white,"cap trim")
            for sign in (-1,1):
                f(bx+sign*(bw/2-.085),h+.04,1.77,.17,.72,1.12,white,"terrace side")
        if street and num==67 and k==1 and m==0:
            length=outer-.14
            u=bx+(bw+length)/2
            f(u,h,-.38,length,1.93,2.89,"#a55d4b","attic")
            for i in range(3):
                center=u+length*(i-1)/3
                pane(f,center,h+.46,length*.23,1.09,1.11)
                f(center,h+1.6,1.31,length*.28,.14,.28,white,"hood")
            f(u,h+1.93,-.33,length+.24,.17,3.22,iron,"attic cap")

def roof_color(num):
    return "#8a473b" if num==67 else "#827970"
