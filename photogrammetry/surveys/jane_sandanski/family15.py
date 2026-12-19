"""ASNOM brick slabs. +Z faces gardens, -Z faces neighbouring taller buildings."""
import math

STREET="ASNOM"
PLANS={32:("osm_38003248",63.79,16.66,4,-52.43),
       34:("osm_38003250",64.12,16.48,4,34.74),
       36:("osm_38003256",85.27,15.34,4,34.26)}
VIEWS={32:[1,13,10],34:[1,5,11],36:[6,11,0]}
ROOFS={32:"aaaaaa",34:"rbccca",36:"rccarbaa"}


def build(number,width=None,depth=None,levels=None,changes=2,stage=3):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not (19<=w<=130 and 13<=d<=36 and 3<=n<=20 and 0<=changes<=4 and stage in range(4)):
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
        if stage==3:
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
    def loggia(f,u,y,size,index,j,sign):
        code=(index*13+number+sign*7+j*5)%11
        deep=1.25 if sign==1 else 1.03
        closed=changes and code<changes*2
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
        if stage==3:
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
        if j==n-1:f(u,y+2.69,deep/2,size+.17,.17,deep+.16,cream,"canopy")
    for i in range(blocks):
        x=(i+.5-blocks/2)*span
        z=0
        if stage:
            if number==32:z=inset*(.5 if i in (0,blocks-1) else -.5)
            if number==34:z=inset*(.45 if i in (0,blocks-2) else -.24)
            if number==36:z=inset*(.5,.04,-.5,.04)[i%4]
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
            if stage==3:
                f(.475*span,0,.2,.102,h,.132,trim,"pipe")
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
                        for row in range(4):
                            f(u+.36,y+.33+row*.079,.43,.48,.035,.04,trim,"grille")
                if sign==-1:
                    u=sign*(1 if i%2==0 else -1)*.32*span
                    for k in (-1,1):
                        f(u+k*.94,.14,.921,.146,2.65,.53,stone,"jamb")
                        f(u+k*.12,1.04,.962,.047,.55,.125,trim,"handle")
                        f(u+k*1.03,1.03,1.17,.144,.47,.12,trim,"intercom")
                    f(u,2.13,.97,1.77,.075,.088,trim,"transom")
                    f(u,2.72,1.29,.62,.08,.2,"#ffe6b8","light")
                    f(u,.0,1.966,2.47,.07,.33,stone,"step")
                    if number==36 and i in (blocks//2,blocks//2-1):
                        f(u,h-.54,.81,.315*span,.62,1.66,cream,"brow")
                        f(u,h+.025,.85,.327*span,.12,1.74,trim,"brow cap")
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
                if stage>=2:
                    g(sign*.17*dz,h,.069,.32,min(2.33,d*.105)*.66,.15,cream,"pier")
                if stage==3:
                    g(-sign*.32*dz,h+.80,.47,.35*dz+.14,.12,1.17,trim,"coping")
                    for j in range(n):
                        g(-sign*.067*dz,.44+j*pitch+1.4,.155,.86,.072,.28,stone,"sill")
    if mesh['xyz']:rows.append([0,0,0,1,1,1,cream,'roofMesh',0,0,0,mesh])
    return rows
