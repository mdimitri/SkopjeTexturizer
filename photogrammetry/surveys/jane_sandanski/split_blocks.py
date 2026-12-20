"""Jane Sandanski parallel wings. +Z points towards the parking lane."""
from .frame_blocks import ridge

PLANS={15:("osm_38003194",38.4,22,8,36.8),
       17:("osm_38003195",41.1,22.4,8,35.6),
       19:("osm_38003197",45,23,8,35.9)}
# Front and rear roof finishes, ordered from west to east.
PALETTE={15:("ttgg","tttt"),17:("tttt","ttss"),19:("ttrs","ttrr")}
COLORS=dict(t="#a79e92",g="#588272",r="#975859",s="#576676")

def build(number,width=None,depth=None,levels=None,changes=2,stage=3):
    _,W,D,N,_=PLANS[number]
    w,d,n=width or W,depth or D,levels or N
    if not (34<=w<=80 and 19<=d<=34 and 5<=n<=18 and 0<=changes<=4 and stage in (0,1,2,3,4)):
        raise ValueError("outside split block limits")
    rows=[]
    mesh=dict(xyz=[],colors=[])
    pitch=2.86
    h=pitch*n+.38
    white,leaf,light,trim="#e6e7dc","#829e6c","#c5d7af","#506153"
    def box(x,y,z,a,b,c,color,tag="wall",roll=0,yaw=0,finish=None):
        assert min(a,b,c)>0,(a,b,c,tag)
        row=[round(v,5) for v in (x,y+b/2,z,a,b,c)]+[color,tag,0,roll,yaw]
        if finish:row.append({"finish":finish})
        rows.append(row)
    def face(x,z,nx,nz):
        def f(u,y,t,a,b,c,color,tag="wall",finish=None):
            box(x+nz*u+nx*t,y,z-nx*u+nz*t,a if nz else c,b,c if nz else a,color,tag,finish=finish)
        return f
    def window(f,u,y,a,b=1.42,t=0):
        f(u,y-.055,t+.045,a+.12,b+.12,.105,white,"frame")
        f(u,y,t+.12,a,b,.06,"#657782","pane","clear")
        if stage>=2:
            f(u,y-.13,t+.14,a+.22,.08,.32,"#b8bcb5","sill")
            f(u,y,t+.16,.065,b,.056,white,"mullion")
    def field(f,length,seed):
        count=max(1,round(length/3.45))
        cell=length/count
        for j in range(count):
            u=(j+.5-count/2)*cell
            for i in range(n):
                y=i*pitch+.38
                if stage and (j+seed)%3==1 and i:
                    f(u,y,.59,cell-.1,.17,1.22,white,"slab")
                    window(f,u,y+.21,cell-.6,2.2)
                    f(u,y+.17,1.13,cell-.1,.94,.13,light,"parapet")
                else:window(f,u,y+.9,1.41)
    if stage==0:
        box(0,0,0,w,h,d*.8,light)
        for s in (-1,1):
            field(face(0,s*d*.4,0,s),w,0)
            field(face(s*w/2,0,s,0),d*.8,0)
        return rows
    if stage>=2:
        # Keep the parking-lane gables narrow even on wider blocks.
        half=w/2
        wing=min(9.25,w*.22)
        middle=half-wing
        roofs=[]
        def volume(l,r,a,b,H,col,tag,paint,rise,transverse=False):
            x,z=(l+r)/2,(a+b)/2
            box(x,0,z,r-l,H,b-a,col,tag)
            box(x,0,z,r-l+.09,.48,b-a+.09,"#aaa99d","base")
            # Rotate the ridge and its rake boards as one unit.
            if transverse:
                start=len(mesh["xyz"])
                def rotated(u,y,v,A,B,C,color,kind,roll=0,yaw=0):
                    box(-v,y,u,A,B,C,color,kind,roll,yaw-1.57079632679)
                ridge(mesh,rotated,a,b,-r,-l,H,rise,paint,col)
                xyz=mesh["xyz"]
                for j in range(start,len(xyz),3):
                    xyz[j],xyz[j+2]=-xyz[j+2],xyz[j]
            else:
                if stage>=3:roofs.append((l,r,a,b,H,rise))
                ridge(mesh,box,l,r,a,b,H,rise,paint,col)
        def bay(f,u,width,seed,bal=False,entry=False):
            bw=min(3.28,width-.24)
            for i in range(n):
                y=.38+i*pitch
                code=(seed*13+i*7+number)%17
                if stage>=3 and bal and i:
                    loggia(f,window,u,width,i,n,y,seed,changes,number,white,trim,1.12)
                    continue
                if i==0 and entry:
                    f(u,.22,.07,2.38,2.54,.18,trim,"portal")
                    f(u,.26,.18,2.11,2.31,.09,"#3d5154","pane","clear")
                    for sign in (-1,0,1):
                        f(u+sign*.71,.26,.25,.06,2.33,.08,white,"jamb")
                    f(u,2.79,.84,2.91,.16,1.79,trim,"canopy")
                    for k in range(2):f(u,0,.54+.23*k,2.7,.26-.13*k,1.15+.46*k,"#b2b1aa","step")
                elif bal and i:
                    t=1.04+.12*(seed%3)
                    f(u,y,t/2,bw,.17,t,white,"slab")
                    window(f,u-.32,y+.23,.86,2.19)
                    window(f,u+.68,y+.98,.89,1.44)
                    f(u,y+.17,t-.06,bw,.71,.12,light if code%3 else white,"parapet")
                    f(u,y+1.12,t-.05,bw,.07,.09,trim,"handrail","alloy")
                    for side in (-1,1):
                        f(u+side*(bw/2-.055),y+.17,t/2,.11,1,t,white,"return")
                    for m in (-.43,0,.43):f(u+m*bw,y+.88,t-.05,.05,.25,.05,trim,"post")
                    if code<changes*2:window(f,u,y+1.18,bw-.27,1.48,t-.16)
                    elif i==n-1:f(u,y+2.51,t/2,bw,.1,t+.19,trim,"hood")
                else:
                    a=min(width-.61,1.31 if seed%3 else 1.68)
                    window(f,u,y+.96,a)
                    if code<changes*3 or (changes and seed==1 and number==17 and i in (3,5,6)):
                        f(u,y+2.38-.29*(1+code%4),.179 if stage==4 else .21,a+.08,.29*(1+code%4),.08,"#d4d4cb","blind")
                    if changes and code in (8,13):
                        f(u+.19,y+.39,.26,.81,.41,.53 if stage==4 else .49,white,"condenser")
                        for k in range(4):f(u+.26,y+.45+.08*k,.51,.5,.035,.04,"#747b75","grille")
        gap=2.18 if stage<4 else min(3.55,d*{15:.133,17:.155,19:.12}[number])
        for sign in (-1,1):
            X=sign*(half-wing/2)
            l,r=X-wing/2,X+wing/2
            paint=COLORS['r' if number==19 and sign==1 else 't']
            # Offsets on the two ends are independent of the central bars.
            back=-d*(.37 if sign<0 else .40)
            seam=-d*.037
            front=d*(.271 if sign<0 else .283)
            volume(l,r,back,seam,h-.16,white,"rear wing",paint,.71)
            volume(l,r,seam,front,h,light,"side wing",paint,.63)
            gw=wing*(.684 if sign<0 else .641)
            gx=X-sign*wing*.035
            col=(leaf if sign<0 else light) if number==19 else (white if sign<0 else light) if number==17 else leaf
            volume(gx-gw/2,gx+gw/2,front,d/2,h+.48,col,"gable",paint,.86,True)
            if stage>=3:
                box(gx,h+.29,front,gw+.12,.29,.26,trim,"gable apron",finish="alloy")
                box(X,h+.12,seam,wing,.14,.38,"#83847c","valley",finish="alloy")
            f=face(gx,d/2,0,1)
            if stage==4:
                # The white projecting end at 17 and narrow green one at 19
                # show individual staggered shutters and raised sills.
                f(0,h+.34,.055,gw,.16,.17,trim,"end drip")
                f(-sign*(gw/2-.14),0,.058,.098,h+.43,.147,trim,"end drain")
                if sign<0:
                    for floor in range(n):
                        y=.38+pitch*floor
                        f(0,y+.87,.134,1.52,.095,.33,white,"end sill")
                        if changes and number in (17,19) and floor in ({17:(2,4,6),19:(1,4,5)}[number]):
                            f(0,y+1.79,.181,1.38,.57,.101,"#cccbbf","blind")
            if sign<0:bay(f,0,gw,1)
            for i in range(2,n,3):f(0,.38+pitch*i,.034,gw,.092,.084,"#b5beaa","joint")
            side=face(gx+sign*gw/2,(front+d/2)/2,sign,0)
            bay(side,0,d/2-front,4)
            end=face(sign*half,0,sign,0)
            for j,(a,b) in enumerate([(back,seam),(seam,front)]):
                count=max(2,round((b-a)/3.45))
                for k in range(count):
                    length=(b-a)/count
                    mid=a+(k+.5)*length
                    if stage>=3 and sign<0 and j==0 and number==19:
                        for floor in range(n):
                            for delta in (-.43,.43):
                                window(end,mid+delta,1.38+floor*pitch,.57,.97)
                    else:bay(end,-sign*mid,length,2+k+j,k==0 and j==1)
            for k in (-1,1):bay(face(X,back,0,-1),k*wing/4,wing/2,3+k,k==sign)
            end(0,0,.12,.17,h,.26,trim,"drain")
        # Short service links bound the dark central slot in the roof tile.
        for sign in (-1,1):
            fraction={15:(.28,.07),17:(.30,.16),19:(.30,.21)}[number][int(sign>0)]
            if stage==4:
                fraction={15:(.35,.055),17:(.23,.14),19:(.31,.16)}[number][int(sign>0)]
            length=min(7.5,2*middle*fraction)
            x=sign*(middle-length/2)
            box(x,0,0,length,h-.48,gap,"#bab5a7","link")
            box(x,h-.48,0,length,.18,gap,COLORS['r' if number==19 and sign>0 else 't'],"link cap")
        # No glazing onto the narrow slot.
        for sign in (1,-1):
            cells=max(4,round(2*middle/5.9))
            cell=2*middle/cells
            for j in range(cells):
                col=min(3,j*4//cells)
                color=COLORS[PALETTE[number][int(sign<0)][col]]
                street={15:(.30,.244,.285,.28),17:(.305,.24,.221,.28),19:(.29,.225,.225,.31)}
                edge=d*(street[number] if sign>0 else (.50,.451,.455,.484))[col]
                l=-middle+cell*j
                if stage>=3:
                    weights,offsets=SECTIONS[number]
                    if cells==4:
                        l=-middle+2*middle*sum(weights[:j])
                        cell=2*middle*weights[j]
                    if sign>0:edge=d*offsets[col]
                a,b=sorted((sign*gap/2,sign*edge))
                H=h-(.46 if col in (1,2) else 0)
                if stage>=3:
                    H=h+(.39 if color==COLORS["g"] else .18 if color==COLORS["s"] else -.09 if col in (1,2) else 0)
                volume(l,l+cell,a,b,H,white if col%2==0 else "#dce3d3","bar",color,.56+.16*(col%2))
                f=face(l+cell/2,sign*edge,0,sign)
                if stage==4:
                    # Reveal the slot between the pitched central sections.
                    box(l+cell/2,H+.084,sign*gap/2,cell,.21,.23,trim,"inner gutter")
                    if col=={15:1,17:0,19:2}[number] and sign==(-1 if number==17 else 1):
                        z=(a+b)/2
                        box(l+.32*cell,H,z,.68,1.47,.72,"#989186","shaft")
                        box(l+.32*cell,H+1.47,z,.83,.14,.86,trim,"vent lid")
                if stage>=3:
                    order=(ELEVATIONS if sign>0 else REAR)[number]
                    roles=order[col]
                    if cells>4:
                        if "s" in roles:roles=roles.replace("s","k")
                        if j==cells//2:roles="sw"
                    frontage(f,window,number,roles,cell,j+(4 if sign<0 else 0),n,pitch,H,changes,white,trim,stage)
                    count=0
                else:count=max(1,round(cell/3.2))
                for k in range(count):
                    u=cell*((k+.5)/count-.5)
                    bay(f,u,cell/count,j+k+sign,k==0 and j%2==1,j==cells//2 and k==0)
                if j%2==0:
                    box(l+cell*.4,H+.37,(a+b)/2,.56,1.06,.54,"#938b7c","vent")
                    box(l+cell*.4,H+1.43,(a+b)/2,.78,.12,.73,trim,"vent cap")
        if stage>=3:junctions(box,roofs)
        rows.append([0,0,0,1,1,1,white,"roofMesh",0,0,0,mesh])
        return rows
    wing=min(9.1,w*.217)
    span=w-2*wing
    for s in (-1,1):
        x=s*(w-wing)/2
        a,b=-d*.38,d*.5
        box(x,0,(a+b)/2,wing,h,b-a,leaf,"wing")
        field(face(s*w/2,(a+b)/2,s,0),b-a,1)
        field(face(x,a,0,-1),wing,0)
        box(x,h,(a+b)/2,wing+.4,.24,b-a+.4,COLORS['t'],"cap")
    gap=2.3
    for s in (-1,1):
        edge=d*(.26 if s==1 else .5)
        box(0,0,s*(edge+gap/2)/2,span,h,edge-gap/2,white,"bar")
        field(face(0,s*edge,0,s),span,int(s<0))
        box(0,h,s*(edge+gap/2)/2,span,.22,edge-gap/2,COLORS['t'],"cap")
    return rows

# Left-to-right parking elevation. The rear is ordered as seen from outside.
# b loggia, s landing and door, p paired lights, w living room, k kitchen.
ELEVATIONS={
    15:("wb","ps","kw","bw"),
    17:("pb","wk","sw","bk"),
    19:("kb","wp","ks","bw")}
REAR={15:("pk","bw","sk","wb"),17:("wb","sw","bp","kw"),19:("bk","pw","bs","kp")}
# Relative widths of the four sections and offsets from the original front.
SECTIONS={15:((.26,.19,.28,.27),(.29,.215,.282,.294)),
          17:((.285,.176,.241,.298),(.303,.222,.236,.296)),
          19:((.271,.22,.22,.289),(.303,.22,.226,.312))}


def vestibule(f,u,width,num,white,trim):
    span=min(3.35,width-.06)
    deep={15:1.55,17:1.88,19:1.69}[num]
    stone="#bcbcaf"
    edge={15:"#4c6a50",17:"#667361",19:"#415344"}[num]
    f(u,.30,.055,span,2.52,.14,"#454840","portal")
    for s in (-1,1):
        f(u+s*(span/2-.095),.29,.34,.19,2.54,.7,stone,"portal cheek")
        f(u+s*.35,.32,.16,.66,2.07,.095,"#34464b","pane","clear")
        f(u+s*.09,1,.25,.034,.54,.07,white,"pull","alloy")
        side=(span-1.96)/2
        if side>.16:
            f(u+s*(.8+side/2),.56,.16,side,1.83,.08,"#596e70","pane","clear")
        f(u+s*(span/2-.12),.315,.935,.052,.89,.052,edge,"rail foot")
        f(u+s*(span/2-.12),1.16,.83,.052,.054,.986,edge,"landing rail","alloy")
    f(u,2.47,.16,span-.54,.27,.09,"#627577","pane","clear")
    f(u,2.82,deep/2,span+.11,.15,deep,stone,"canopy")
    f(u,2.92,deep-.04,span+.15,.129,.135,edge,"fascia","alloy")
    f(u,2.765,.84,.68,.06,.24,"#ffebc5","light")
    f(u+span/2-.095,1.39,.707,.14,.26,.04,trim,"intercom")
    for k in range(3):
        length=1.38+.29*k
        f(u,0,length/2,span,.315-.105*k,length,stone,"step")


def loggia(f,window,u,width,i,n,y,seed,changes,num,white,trim,reach):
    bw=min(3.28,width-.10)
    edge=reach
    code=(seed*11+i*5+num)%19
    closed=changes>0 and (code<changes*2 or (num==17 and seed==0 and i==5))
    if num==17 and seed==3 and i==n-2:closed=False
    # Slab and fixed cheeks stay put when the resident infill changes.
    f(u,y,edge/2,bw,.16,edge,white,"slab")
    leaf=min(.84,bw*.36)
    window(f,u-leaf*.56,y+.235,leaf,2.15)
    window(f,u+leaf*.58,y+.965,leaf,1.42)
    paint=("#d5d9c9","#b6cba8","#f2f1e8")[(seed+i//3)%3]
    for s in (-1,1):
        f(u+s*(bw/2-.055),y+.16,edge/2,.11,.93,edge,paint,"return")
    if closed:
        f(u,y+.16,edge-.09,bw,.81,.16,paint,"infill")
        window(f,u,y+1.01,bw-.24,1.65,edge-.145)
        for s in (-1,1):
            f(u+s*(bw/2-.045),y+1,edge/2,.08,1.83,edge,"#71828a","pane","clear")
            f(u+s*bw*.24,y+1,edge+.04,.05,1.67,.04,white,"mullion")
    else:
        solid=(seed+i//2)%3==0
        if solid:f(u,y+.16,edge-.055,bw,.66,.11,paint,"parapet")
        bottom=.82 if solid else .16
        for k in range(13):
            f(u+bw*(k-6)/13,y+bottom,edge-.05,.033,1.16-bottom,.042,trim,"picket","alloy")
        f(u,y+1.16,edge-.05,bw,.062,.083,trim,"handrail","alloy")
        if changes and (code in (8,11) or num==17 and i==n-2 and seed==3):
            for k in range(6):
                for band in range(7):
                    f(u+(band-3)*(bw-.09)/7,y+2.55-k*.068,edge-.41+k*.15,(bw-.09)/7,.079,.17,
                      "#577765" if band%2==0 else "#93aa94","awning")
            for s in (-1,1):
                f(u+s*(bw/2-.08),y+2.54,(edge-.41)/2,.048,.075,edge-.41,trim,"awning arm")
        elif changes and code%3==0:
            f(u,y+.98,edge+.05,bw*.64,.21,.23,"#93664b","planter")
    if i==n-1:
        f(u,y+2.74,edge/2,bw+.04,.13,edge+.16,trim,"hood")


def frontage(f,window,num,roles,span,seed,n,pitch,H,changes,white,trim,stage):
    frac=.56 if roles[0] in "bs" else .44 if roles[1] in "bs" else .5
    split=span*(frac-.5)
    for k,role in enumerate(roles):
        lo,hi=(-span/2,split) if k==0 else (split,span/2)
        u,width=(lo+hi)/2,hi-lo
        depth=.28 if role=="w" else .16 if role=="p" else .045
        if stage==4 and role=="b":depth=0
        if role=="s":
            f(u,2.95,.11,width,H-2.95,.23,"#ccd2c3","stair core")
            f(u,2.95,.239,width*.64,H-3.01,.075,"#869688","stair panel")
            vestibule(f,u,width,num,white,trim)
        elif role!="b":
            col={"w":"#e7e8e0","k":"#d6dfca","p":"#c3d1b3"}[role]
            f(u,.43,depth/2,width,H-.43,depth,col,"bay")
            f(u,H-.16,depth/2,width,.21,depth+.26,trim,"eave")
        for i in range(n):
            y=.38+pitch*i
            if role=="s":
                if i:
                    window(f,u,y+.03,width*.51,1.83,.28)
                    f(u,y+1.96,.29,width*.64,.11,.19,white,"landing band")
            elif role=="b" and i:
                loggia(f,window,u,width,i,n,y,seed,changes,num,white,trim,
                       (1.19,1.38,1.53)[(num+seed)%3])
            elif role=="p":
                for s in (-1,1):window(f,u+s*width*.20,y+1.05,width*.247,1.14,depth)
            else:
                a=min(width-.53,1.83 if role=="w" else 1.24)
                window(f,u,y+.93,a,1.45,depth)
                if changes and (i+num+seed*3)%7<changes:
                    drop=.29+.18*((i+seed)%5)
                    f(u,y+2.38-drop,depth+(.18 if stage==4 else .205),a+.07,drop,.074,"#d1d1cb","blind")
                if changes and (i+seed+num)%5==0:
                    if stage==4:
                        for k in (-1,1):f(u+k*.26,y+.27,depth+.19,.065,.09,.46,trim,"bracket")
                    f(u,y+.33,depth+.21,.76,.44,.44,white,"condenser")
                    for j in range(4):f(u,y+.39+.08*j,depth+.445,.46,.029,.03,"#737976","grille")
        if role=="b":
            # A single shared wall on the sheltered side of the recess.
            f(hi-.045 if k==0 else lo+.045,.4,.5,.09,H-.4,1,white,"reveal")

def junctions(box,roofs):
    # Fit stepped metal upstands along shared roof edges, following each
    # adjoining slope. Split the strip at each ridge and profile crossing.
    import math
    for l,r,a,b,h,rise in roofs:
        for L,R,A,B,H,Rise in roofs:
            if abs(r-L)>1e-5:continue
            low,high=max(a,A),min(b,B)
            if high-low<.1:continue
            def heights(z):
                return (h+rise-(rise-.16)*abs(2*z-a-b)/(b-a),
                        H+Rise-(Rise-.16)*abs(2*z-A-B)/(B-A))
            breaks=sorted({low,high}|{z for z in ((a+b)/2,(A+B)/2) if low<z<high})
            for start,end in zip(breaks,breaks[1:]):
                x,y=heights(start)
                u,v=heights(end)
                if (x-y)*(u-v)<0:
                    breaks.append(start+(end-start)*(x-y)/(x-y-u+v))
            breaks.sort()
            for start,end in zip(breaks,breaks[1:]):
                if end-start<.01:continue
                y0,y1=max(heights(start)),max(heights(end))
                box(r,(y0+y1)/2+.025,(start+end)/2,math.hypot(end-start,y1-y0),
                    .114,.21,"#818479","flashing",math.atan2(y1-y0,end-start),-math.pi/2,finish="alloy")
