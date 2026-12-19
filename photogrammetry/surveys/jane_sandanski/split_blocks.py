"""Jane Sandanski parallel wings. +Z points towards the parking lane."""
from .frame_blocks import ridge

PLANS={15:("osm_38003194",38.4,22,8,36.8),
       17:("osm_38003195",41.1,22.4,8,35.6),
       19:("osm_38003197",45,23,8,35.9)}
# Front and rear roof finishes, ordered from west to east.
PALETTE={15:("ttgg","tttt"),17:("tttt","ttss"),19:("ttrs","ttrr")}
COLORS=dict(t="#a79e92",g="#588272",r="#975859",s="#576676")

def build(number,width=None,depth=None,levels=None,changes=2,stage=2):
    _,W,D,N,_=PLANS[number]
    w,d,n=width or W,depth or D,levels or N
    if not (34<=w<=80 and 19<=d<=34 and 5<=n<=18 and 0<=changes<=4 and stage in (0,1,2)):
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
        if stage==2:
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
    if stage==2:
        # Keep the parking-lane gables narrow even on wider blocks.
        half=w/2
        wing=min(9.25,w*.22)
        middle=half-wing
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
            else:ridge(mesh,box,l,r,a,b,H,rise,paint,col)
        def bay(f,u,width,seed,bal=False,entry=False):
            bw=min(3.28,width-.24)
            for i in range(n):
                y=.38+i*pitch
                code=(seed*13+i*7+number)%17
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
                        f(u,y+2.38-.29*(1+code%4),.21,a+.08,.29*(1+code%4),.08,"#d4d4cb","blind")
                    if changes and code in (8,13):
                        f(u+.19,y+.39,.26,.81,.41,.49,white,"condenser")
                        for k in range(4):f(u+.26,y+.45+.08*k,.51,.5,.035,.04,"#747b75","grille")
        gap=2.18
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
            f=face(gx,d/2,0,1)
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
                    bay(end,-sign*mid,length,2+k+j,k==0 and j==1)
            for k in (-1,1):bay(face(X,back,0,-1),k*wing/4,wing/2,3+k,k==sign)
            end(0,0,.12,.17,h,.26,trim,"drain")
        # Short service links bound the dark central slot in the roof tile.
        for sign in (-1,1):
            fraction={15:(.28,.07),17:(.30,.16),19:(.30,.21)}[number][int(sign>0)]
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
                a,b=sorted((sign*gap/2,sign*edge))
                H=h-(.46 if col in (1,2) else 0)
                volume(l,l+cell,a,b,H,white if col%2==0 else "#dce3d3","bar",color,.56+.16*(col%2))
                f=face(l+cell/2,sign*edge,0,sign)
                count=max(1,round(cell/3.2))
                for k in range(count):
                    u=cell*((k+.5)/count-.5)
                    bay(f,u,cell/count,j+k+sign,k==0 and j%2==1,j==cells//2 and k==0)
                if j%2==0:
                    box(l+cell*.4,H+.37,(a+b)/2,.56,1.06,.54,"#938b7c","vent")
                    box(l+cell*.4,H+1.43,(a+b)/2,.78,.12,.73,trim,"vent cap")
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
