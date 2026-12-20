"""Jane Sandanski parallel shop and residential bars. Local +X is NE."""
import math
from .frame_blocks import ridge

PLANS={67:("osm_79989330",57.3,19.1,7,-53.1),59:("osm_79989333",56.7,19.4,7,-52.5)}

def build(number,width=None,depth=None,levels=None,changes=2,stage=3):
    _,W,D,N,_=PLANS[number]
    w,d,n=width or W,depth or D,levels or N
    if not (32<=w<=110 and 16<=d<=36 and 5<=n<=18 and stage in (0,1,2,3,4) and 0<=changes<=4):
        raise ValueError("outside gallery block range")
    if stage>=2:n-=1  # top level is within the roof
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
        def f(u,y,t,a,height,b,color,tag="wall",roll=0):
            box(x+nz*u+nx*t,y,z-nx*u+nz*t,a if nz else b,height,b if nz else a,color,tag,nz*roll)
        return f
    def pane(f,u,y,a,b,t=0,color=glass):
        f(u,y-.065,t+.055,a+.13,b+.13,.14,cream,"frame")
        f(u,y,t+.15,a,b,.08,color,"pane")
        if stage>=2:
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
    if stage>=3:gap=max(5.2,d*(.31 if number==67 else .29))
    bar=(d-gap)/2
    box(0,0,0,w,podium,d,brick,"commercial base")
    if stage>=2:
        box(0,podium-.01,0,w,.08,gap,"#817c73","court deck")
    for m in range(modules):
        x=(m+.5-modules/2)*span
        link=span*.60
        if stage>=3:
            court(box,mesh,face,pane,x,span,gap,h,podium,pitch,n,number,m,front,brick,cream)
        else:box(x,podium,0,link,h-podium,gap,brick,"cross wing")
        if stage==1:box(x,h,0,link,.15,gap,roof,"link roof")
        elif stage==2:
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
            setback=1.38 if stage>=3 and number==67 and not street else 0
            box(x,podium,z-side*(bar-setback)/2,span,h-podium,bar-setback,brick,"gallery wing")
            if stage>=2:
                low,high=sorted((z,z-side*(bar-setback)))
                rise=1.77 if street and number==67 else 1.24
                if stage>=3:
                    roof_runs(mesh,box,x,span,low,high,h,number,street,m,side,brick)
                else:
                    ridge(mesh,box,x-span/2,x+span/2,low,high,h,rise,
                          "#b16b56" if street else "#985950",brick,side*.1*bar)
                for k in (-1,1):
                    box(x+k*span*.22,h,z-side*bar*.45,.54,rise+.59,.67,brick,"flue")
                    box(x+k*span*.22,h+rise+.59,z-side*bar*.45,.71,.12,.87,metal,"pot")
                facade(f,pane,number,m,street,span,n,h,podium,pitch,changes,cream,brick,metal,stage)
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
            inset=1.38 if stage>=3 and number==67 and k*s==1 else 0
            u=k*(gap+bar+inset)/2
            pane(f,u,.38,bar-inset-.46,2.72)
            pane(f,u,4.35,bar-inset-.46,2.68)
            for j in range(n-2):
                y=podium+j*pitch
                f(u,y,.09,(bar-inset),.28,.21,cream,"end beam")
                pane(f,u+k*.82,y+.87,1.47,1.5)
                if stage>=2:
                    f(u-k*((bar-inset)/2-.14),y,.08,.28,pitch,.22,cream,"edge")
                    f(u+k*((bar-inset)/2-.14),y,.08,.28,pitch,.22,cream,"edge")
                    if s==1:
                        f(u-k*(bar-inset)*.24,y,.51,(bar-inset)*.38,.17,1.11,cream,"end balcony")
                        f(u-k*(bar-inset)*.24,y+.17,1,(bar-inset)*.38,.85,.17,cream,"return")
                        pane(f,u-k*(bar-inset)*.24,y+.23,(bar-inset)*.29,2.04)
            if stage>=2:f(u,h-.2,.35,(bar-inset),.28,.84,cream,"end cornice")
    if mesh['xyz']:rows.append([0,0,0,1,1,1,cream,"roofMesh",0,0,0,mesh])
    return rows


def facade(f,pane,num,m,street,span,n,h,base,pitch,changes,white,brick,iron,stage):
    # Recessed stair with two projecting balcony stacks and broad brick fields.
    core=min(2.85,span*.13)
    wing=(span-core)/2
    f(0,0,.08,core,base,.2,brick if stage>=3 else iron,"portal")
    if stage>=3 and street:
        f(0,3.54,.56,core,.63,.24,white,"entry fascia")
        for sign in (-1,1):
            f(sign*(core/2-.14),.12,.56,.14,3.15,.85,white,"door reveal")
            f(sign*(core/2-.14),1.32,1,.13,.35,.08,iron,"buzzer")
        if num==59:
            f(0,0,1.93,core,.07,.87,"#aaa598","approach")
            for sign in (-1,1):
                f(sign*(core/2+.24),0,1.44,.44,.55,2.1,"#a2917b","bed edge")
                f(sign*(core/2+.24),.55,1.44,.39,.11,2.05,"#676449","plant bed")
    pane(f,0,.26,core-.45,2.64,.18,"#344146")
    for k in (-1,1):
        f(k*.13,1.08,.46,.05,.6,.11,white,"handle")
        if stage>=4:
            for y in (1.112,1.593):
                f(k*.13,y,.385,.061,.061,.143,white,"pull fixing")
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
            if stage>=3:
                shop(f,pane,u,a,num,m,k,i,street,white,iron,stage)
                continue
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
                    if idx==openings-2 and idx>0:u-=k*(.06 if stage>=3 else .24)
                if idx>0 and (m==0)==(k<0):u-=k*max(0,(space-a)*(.10 if stage>=3 else .25))
                pane(f,u,y+1.01,a,1.46,depth)
                if (seed+idx)%6<changes:
                    f(u,y+1.45,depth+.25,a+.09,1.06,.08,"#ddd9cb","shutter")
                if (seed+idx)%8<changes:
                    f(u,y+.22,depth+.31,.76,.56,.52,"#b8b8b0","AC")
                    f(u,y+.34,depth+.59,.44,.34,.06,iron,"grille")
            if street and k>0 and m==0 and num==67:
                f(bx+bw/2+outer/2,y,depth+.05,.29,pitch,.21,white,"panel joint")
            if stage>=3:
                balcony(f,pane,bx,y,depth,bw,pitch,num,m,street,k,j,seed,changes,white,iron,stage)
                continue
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
            if stage>=3:
                f(bx,h+.77,depth+1.49,bw,.07,.13,iron,"attic rail")
            if stage>=3 and street:
                length=inside-.08
                center=k*(core/2+inside/2)
                f(center,h,.12,length,1.92,1.78,brick,"roof return")
                pane(f,center,h+.36,length-.33,1.29,1.04)
                f(center,h+1.93,.11,length+.08,.16,2.14,iron,"return coping")
                if num==67 and k<0:
                    f(center,h+.06,1.33,length,.18,.77,white,"roof ledge")
                    f(center,h+.23,1.57,length,.49,.21,white,"parapet")
                    f(center,h+.72,1.57,length,.14,.23,"#70784d","roof trough")
            if stage>=3 and num==67:
                gabled(f,bx,h+2.15,.62,bw+.42,3.94,.39,roof_color(num),white)
            else:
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
                if stage>=3:
                    gabled(f,center,h+1.64,1.25,length*.29,.61,.27,"#78453d",white)
                else:f(center,h+1.6,1.31,length*.28,.14,.28,white,"hood")
            f(u,h+1.93,-.33,length+.24,.17,3.22,iron,"attic cap")

def roof_color(num):
    return "#8a473b" if num==67 else "#827970"


def gabled(f,u,y,t,w,d,rise,paint,trim):
    half=w/2
    for s in (-1,1):
        angle=-s*math.atan2(rise,half)
        run=math.hypot(half,rise)+.025
        f(u+s*w/4,y+rise/2,t,run,.13,d,paint,"folded cap",angle)
        f(u+s*w/4,y+rise/2-.092,t,run,.07,d-.04,trim,"soffit",angle)
        f(u+s*w/4,y+rise/2-.055,t+d/2,run,.15,.09,trim,"gable trim",angle)


def roof_runs(mesh,box,x,span,a,b,h,num,street,m,side,brick):
    # The street elevation at 67 steps up over the extended attic.
    if num==67 and street:
        sections=[(.21,1.05),(.48,1.49),(1,2.01)] if m==0 else [(.78,1.56),(1,1.08)]
    elif num==67:
        sections=[(.25,1.13),(.67,.69),(1,.81)] if not m else [(.55,.73),(.81,.88),(1,1.15)]
    elif street:
        sections=[(.25,1.08),(.52,1.48),(1,1.32)] if not m else [(.62,1.19),(.87,1.45),(1,.95)]
    else:
        sections=[(.54,1.03),(1,1.28)]
    start=x-span/2
    for j,(end,rise) in enumerate(sections):
        stop=x+span*(end-.5)
        color=("#ae6652","#a96050","#bd7866")[(j+m+int(street))%3]
        ridge(mesh,box,start,stop,a,b,h,rise,color,brick,(b-a)*side*(.04 if j else -.03))
        start=stop


def court(box,mesh,face,pane,x,span,gap,h,base,pitch,n,num,m,s,brick,white):
    # Cut the cross link into unequal returns. The open slots extend down
    # to the deck above the shops. The rear wing of 67 steps away from them.
    rear=-gap/2-(1.38 if num==67 else 0)
    front=gap/2
    width=span*(.65 if m==0 else .60)
    half=width/2
    shaft=min(3.35,width*.23)
    offset=(-.035 if m==0 else .028)*span
    cx=x+offset
    left,right=cx-half,cx+half
    start=rear+(1.84 if num==67 else 1.65)
    stop=front if num==67 else front-.18
    box(cx,base,s*(start+stop)/2,width,h-base,stop-start,brick,"cross wing")
    if stop<front:
        box(cx,base,s*(front+stop)/2,width,h-base,front-stop,brick,"link sill")
    core=cx+(.51 if m else -.42)
    box(core,base,s*(rear+start)/2,shaft,h-base,start-rear,white,"link neck")
    box(core,h,s*(rear+start+.86)/2,shaft,2.37,3.37,white,"lift room")
    box(core,h+2.37,s*(rear+start+.86)/2,shaft+.26,.16,3.68,"#9c6054","lift cap")
    for k in (-1,1):
        a,b=(left,core) if k<0 else (core,right)
        lo,hi=sorted((s*start,s*front))
        ridge(mesh,box,a,b,lo,hi,h,1.03 if k<0 else 1.49,
              "#a86454" if k<0 else "#bd7969",brick,-.27*s)
        edge=left if k<0 else right
        f=face(edge,0,k,0)
        u=-k*s*(start+front)/2
        for j in range(n-2):
            y=base+j*pitch
            f(u,y,.06,front-start,.25,.17,white,"court beam")
            pane(f,u,y+.97,min(1.76,(front-start)*.48),1.31)
        # One side receives glazed galleries, the other high service lights.
        bound=x+k*span/2
        length=abs(bound-edge)
        mid=(bound+edge)/2
        for z,normal in [(front,-s),(rear,s)]:
            inside=face(mid,z*s,0,normal)
            for j in range(n-2):
                y=base+j*pitch
                inside(0,y,.09,length,.22,.21,white,"gallery band")
                if z==rear:
                    pane(inside,0,y+.61,length-.92,1.68,0,"#727f83")
                    inside(0,y+.27,.14,length-.81,.39,.33,white,"gallery sill")
                else:
                    pane(inside,0,y+1.62,min(1.88,length-.55),.66)
            inside(0,base,.26,length,.27,.54,"#b5aea2","curb")
        for i in range(1,math.ceil(length/1.26)):
            box(mid+length*(i/math.ceil(length/1.26)-.5),base+.065,s*(rear+front)/2,.023,.019,front-rear,"#53514e","deck joint")
        box(mid,base+.075,s*(front-.76),length,.04,.16,"#554f49","deck drain")
        if num==59:
            box((a+b)/2,h,s*(start+.61),.65,1.95,.71,"#834f40","vent")
            box((a+b)/2,h+1.95,s*(start+.61),.79,.15,.87,"#564b43","vent cap")


def balcony(f,pane,x,y,t,w,pitch,num,m,street,k,j,seed,changes,white,iron,stage=3):
    # Observed closures on lower residential levels. Additional storeys use
    # the family prior. Positions are local to the individual stair.
    closed=seed<(2 if num==67 else 6)+changes-2
    if street and changes==2 and j<4:
        closed=j in {
            67:{(0,-1):{3},(0,1):set(),(1,-1):{1,2},(1,1):{1}},
            59:{(0,-1):{1,2},(0,1):{0,1,2},(1,-1):{0,1,3},(1,1):{1,2,3}}
        }[num][m%2,k]
    reach=(1.64 if k>0 else 1.52) if street else 1.31
    if num==59:reach-=.13
    w-=.14 if num==59 and k<0 else .03
    f(x,y,t+reach/2,w,.19,reach+.05,white,"slab")
    f(x,y+.19,t+reach-.08,w,.87,.17,white,"balcony")
    f(x,y+1.06,t+reach-.08,w,.059,.19,iron,"coping")
    pane(f,x,y+.24,w-.38,2.24,t+.17)
    for sign in (-1,1):
        p=x+sign*(w/2-.078)
        f(p,y+.19,t+reach/2,.156,.89,reach-.08,white,"cheek")
        if closed:
            f(p,y+1.08,t+reach/2,.088,1.73,reach-.16,"#778990","pane")
            for end in (.21,reach-.11):
                f(p,y+1.08,t+end,.15,1.78,.11,white,"glazing stile")
        else:
            f(p,y+1.08,t+reach/2,.098,.047,reach-.12,iron,"side rail")
    if stage>=4 and street:
        if num==59 and closed:
            for kx in (-1,1):
                f(x+kx*w*.225,y+1.079,t+reach-.035,.076,1.746,.164,white,"sliding stile")
            if changes and seed%2:
                f(x,y+2.35,t+reach+.079,w-.19,.43,.09,"#c6c2b5","blind")
        if num==67 and not closed:
            f(x,y+.208,t+reach+.015,w-.04,.104,.052,"#c3baaa","drip")
            if changes and k==1 and not m and j==1:
                for sign in (-1,1):f(x+sign*(w/2-.121),y+2.628,t+reach/2,.098,.126,reach+.04,iron,"shade stay")
    if closed:
        pane(f,x,y+1.18,w-.22,1.52,t+reach-.19,"#8897a3")
        f(x,y+2.79,t+reach/2,w,.15,reach,white,"window head")
        f(x,y+1.7,t+reach+.04,w-.12,.06,.084,white,"glazing bar")
    elif street and changes and num==67 and k==1 and not m and j in (1,2):
        f(x,y+1.11,t+reach-.12,w-.32,.18,.28,"#775443","trough")
        f(x,y+1.29,t+reach-.12,w-.41,.12,.24,"#65714a","planting")
        if j==1:
            f(x,y+2.62,t+reach,w,.17,.48,"#d1c6a9","sun blind")
    elif street and changes and seed%4==0:
        f(x,y+.192,t+.61,w*.59,.34,.48,"#9d9685","balcony box")


def shop(f,pane,u,w,num,m,k,i,street,white,iron,stage=3):
    # Each frontage reserves its own entry opening beside the display.
    code=(i+3*m+int(k>0))%4
    solid=(num==59 and code==0) or (not street and code in (1,3))
    f(u,0,.14,w-.21,7.61,.32,"#e3dac6" if solid else "#c5b99d","shop surround")
    if solid:
        pane(f,u,1.33,w*.59,1.29,.31)
        pane(f,u,4.76,w*.56,1.56,.31)
        f(u,.1,.36,w-.19,.7,.21,"#938776","skirt")
        return
    split=1 if (code%2) else -1
    door=min(1.34,w*.33)
    display=w-door-.54
    entry=u+split*(w/2-.19-door/2)
    mid=u-split*(door+.14)/2
    f(entry,0,.35,door,2.93,.11,iron,"shop door")
    pane(f,entry,.22,door-.22,2.31,.41,"#49555a")
    f(entry-split*door*.29,.94,.71,.041,.72,.11,white,"pull")
    if stage>=4:
        for y in (.976,1.57):f(entry-split*door*.29,y,.55,.047,.061,.34,white,"pull fixing")
        if street:
            if num==67:
                f(mid,.131,.513,display+.129,.181,.49,"#987764","display base")
                f(mid,.299,.56,display+.162,.083,.543,white,"display ledge")
            else:
                for sign in (-1,1):
                    f(u+sign*(w/2-.177),4.327,.53,.115,2.832,.514,white,"office reveal")
                f(u,4.346,.53,w-.235,.143,.615,white,"office sill")
    f(entry,.0,.58,door+.1,.12,.72,"#999284","threshold")
    pane(f,mid,.39,display,2.45,.36,"#4c6469" if code else "#717b7f")
    f(u,2.98,.5,w-.21,.17,.47,iron,"transom")
    pane(f,u,4.53,w-.39,2.45,.33,"#829093")
    f(u,6.32,.56,w-.25,.07,.092,iron,"office bar")
    f(u,7.15,.42,w-.1,.46,.91,white,"head beam")
    if not street:return
    colors=["#414450","#51929b","#ceaf62","#ae6e53"] if num==67 else ["#a09878","#dbbb59","#5d7387","#697573"]
    sign_color=colors[code]
    if num==67 and m==0:
        if k<0 and i==0:return
        sign_color=("#f2e6c6","#343e45","#303245")[min(i,2)] if k<0 else ("#55969b","#cdad5b","#686562")[min(i,2)]
    sign_w=w*(.73 if code==1 else .90)
    f(u,3.54,.59,sign_w,.77,.21,sign_color,"sign")
    f(u,3.39,.76,w-.18,.12,1,iron,"awning rail")
    if num==67 and k<0:
        for j in range(8):
            f(u,3.38-j*.071,.87+j*.205,w-.12,.093,.23,
              "#d3d0c3" if code==0 else "#e2d9bf","awning fold")
        f(u,2.66,2.31,w-.14,.22,.07,"#b8b2a1","valance")
    else:
        f(u,3.25,.99,w-.16,.11,1.38,"#718083","shop canopy")
        for sign in (-1,1):
            f(u+sign*(w/2-.26),3.12,.99,.065,.14,1.44,iron,"canopy arm")
    if num==67 and m==0 and k>0 and i==1:
        f(u,.12,.64,w-.24,2.95,.11,"#777c7d","roller shutter")
        for j in range(14):f(u,.24+j*.199,.71,w-.27,.026,.046,"#646869","slat")
