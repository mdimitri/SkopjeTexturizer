"""Star Aerodrom, mixed-height sites. Inventory centres in metres."""
import math

STREET="Star Aerodrom"
A,B,C,D,E,F,G=1115010641,1115010650,477572506,1115010640,1115010646,284663567,1115010658
LABELS={A:"Loading hall 1115010641",B:"Street hall 1115010650",C:"West workshop 477572506",
        D:"East hall 1115010640",E:"Annex 1115010646",F:"Venijamin Macukovski 3",G:"Link workshop 1115010658"}
PLANS={A:("osm_1115010641",24.3,11.28,1,32.5),
       B:("osm_1115010650",26.5,11.6,1,32.5),
       C:("osm_477572506",13.18,29.52,1,32.5),
       D:("osm_1115010640",13.56,16.68,1,32.5),
       E:("osm_1115010646",9.,13.18,1,32.5),
       F:("osm_284663567",66.84,17.4,7,-58.75),
       G:("osm_1115010658",20.69,29.25,1,32.5)}
LIMITS={A:((14,49),(8,19),(1,3)),B:((15,53),(8,19),(1,3)),
        C:((9,25),(17,49),(1,3)),D:((10,26),(12,34),(1,3)),
        E:((7,21),(9,24),(1,3)),F:((22,114),(12,34),(4,18)),
        G:((15,43),(19,46),(1,3))}
VIEWS={A:[1,6,4],B:[8,6,4],C:[5,6,3],D:[0,6,3],E:[0,3,7],F:[0,1,7],G:[3,1,8]}
WHITE="#e9e9df"
MINT="#b1c2a8"
CREAM="#dfdfd1"
STONE="#a9a9a0"
PINE="#647268"
DARK="#4b514a"
GLASS="#637781"


def closeups(num,w,d,n):
    x,z,yaw={A:(-4,17,0),B:(-8,-17,180),C:(0,-26,180),D:(0,-19,180),
             E:(2,16,0),F:(16,24,0),G:(4,24,0)}[num]
    h=n*2.96
    return [[x,2.1,z,yaw,4,36],[x+5,h*.59,z,yaw-13 if yaw==0 else yaw+13,0,45],
            [-9,h+15,19,23,-34,57],[9,h+11,-18,-157,-26,45]]

def build(number,width=None,depth=None,levels=None,changes=2,stage=6):
    _,W,T0,N,_=PLANS[number]
    w=W if width is None else width
    d=T0 if depth is None else depth
    n=N if levels is None else levels
    if not (all(lo<=value<=hi for (lo,hi),value in zip(LIMITS[number],(w,d,n))) and
            int(n)==n and 0<=changes<=4 and stage in (1,2,3,4,5,6)):
        raise ValueError("outside family 119 bounds")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    p=2.96
    h=p*n+.82

    def box(x,y,z,L,H,T,col=WHITE,tag="wall",finish=None):
        assert min(L,H,T)>0,(L,H,T,tag)
        row=[round(q,5) for q in (x,y+H/2,z,L,H,T)]+[col,tag,0,0,0]
        if finish:row.append({"finish":finish})
        rows.append(row)

    def facing(x,z,s,end=False):
        def f(u,y,v,L,H,T,col=WHITE,tag="wall",finish=None):
            if end:box(x+s*v,y,z+u,T,H,L,col,tag,finish)
            else:box(x+u,y,z+s*v,L,H,T,col,tag,finish)
        return f

    def pane(f,u,y,L,H=1.48,v=0):
        f(u,y-.065,v+.052,L+.12,H+.126,.117,WHITE,"frame")
        f(u,y,v+.136,L,H,.063,GLASS,"pane","clear")
        f(u,y,v+.18,.052,H,.057,WHITE,"mullion")

    def block(x,z,L,T,j,total):
        box(x,0,z,L,h,T,CREAM)
        box(x,h,z,L,.22,T,STONE,"cap")
        for t in (-1,1):
            f=facing(x,z+t*T/2,t)
            bays=max(2,round(L/3.2))
            for i in range(bays):
                u=(i+.5-bays/2)*L/bays
                for k in range(n):pane(f,u,1.31+k*p,1.62)
            if j==(0 if t<0 else total-1):
                e=facing(x+t*L/2,z,t,True)
                for k in range(n):pane(e,0,1.4+k*p,.94)
    def quad(A,B,C,D,color):
        for pt in (A,B,C,A,C,D):mesh['xyz'].extend(pt)
        mesh['colors'].extend((color,color))


    wall={A:"#bc3739",B:"#c53236",C:"#c8b49f",D:"#e2c59a",E:"#d2b279",F:"#e4dfdc",G:"#cdb699"}[number]
    trim={A:"#8e3431",B:"#84262b",C:"#78818a",D:"#893731",E:"#67443b",F:"#55535d",G:"#806757"}[number]
    sheet={A:"#a94a49",B:"#a94a49",C:"#989b9b",D:"#858590",E:"#a8614e",F:"#c3c0ba",G:"#925a51"}[number]
    H={A:3.58,B:3.58,C:4.09,D:3.32,E:3.18,F:3.78,G:3.87}[number]+(n-1)*p
    rise={A:1.75,B:1.75,C:1.54,D:1.48,E:1.18,F:.68,G:1.32}[number]

    def pitch(left,right,peak,foot,high,H0,col,turn=False):
        def pt(x,y,z):return (z,y,x) if turn else (x,y,z)
        low=sorted((peak,foot))
        run=[(left,low[0]),(left,low[1]),(right,low[1]),(right,low[0])]
        top=[pt(x,H0+.155+(high if z==peak else 0),z) for x,z in run]
        base=[pt(x,H0,z) for x,z in run]
        if turn:top.reverse();base.reverse()
        quad(*top,col)
        quad(*reversed(base),STONE)
        for k in range(4):quad(base[k-1],base[k],top[k],top[k-1],trim)


    def deck(f,u,y,L,offset,key):
        guard={B:CREAM,C:"#65788e",D:CREAM,F:"#eee9e1"}[number]
        dep={B:1.04,C:1.17,D:.97,F:1.21}[number]
        pane(f,u,y+.21,L*.71,2.24,offset)
        f(u,y,offset+dep*.5-.005,L,.184,dep+.044,STONE,"slab")
        if stage>=5:
            f(u,y+.174,offset+dep-.035,L,.883,.089,"#738693","guard glass","clear")
            for t in (-1,1):
                f(u+t*L*.226,y+.174,offset+dep-.035,.039,.885,.11,WHITE,"post")
        else:f(u,y+.174,offset+dep-.035,L,.883,.089,guard,"solid guard")
        f(u,y+1.056,offset+dep-.035,L,.068,.086,DARK,"rail")
        for t in (-1,1):
            f(u+t*(L/2-.048),y+.174,offset+dep*.5,.087,.883,dep-.044,guard,"side guard")
            f(u+t*(L/2-.048),y+1.056,offset+dep*.5,.08,.068,dep,DARK,"return rail")


    def shelter():
        x=.237*w
        length=.526*w
        back=.334*d
        front=d*.5
        for sign in (-1,1):
            a,b=sorted((x,x+sign*length*.495))
            y0,y1=(3.61,2.822) if a==x else (2.822,3.61)
            top=[(a,y0,back-.032),(a,y0,front+.23),(b,y1,front+.23),(b,y1,back-.032)]
            low=[(l,y-.115,r) for l,y,r in top]
            quad(*top,STONE)
            quad(*reversed(low),DARK)
            for i in range(4):quad(top[i-1],low[i-1],low[i],top[i],trim)
            leg=x+sign*length*.469
            for z in (back+.18,front-.205):box(leg,0,z,.122,2.864,.122,DARK,"post")
            box(leg,2.634,(front+back)*.5,.131,.189,front-back+.21,DARK,"beam")
    def entrance(f,u,L):
        size=min(1.69,L*.72)
        f(u,.02,.095,L-.041,3.54,.249,trim,"entrance")
        pane(f,u,.17,size,2.38,.207)
        f(u,2.19,.406,size,.063,.078,WHITE,"transom")
        for t in (-1,1):
            f(u+t*.116,.89,.417,.045,.67,.085,DARK,"pull")
            f(u+t*(size*.5+.09),.126,.336,.14,2.62,.341,wall,"jamb")
        f(u,2.71,.766,L-.037,.166,1.614,trim,"canopy")
        f(u,.016,.765,L,.12,1.569,STONE,"threshold")

    def housing(f,R,end,s):
        qty=max(5,round(R/3.05))
        if end:qty=5
        else:qty=max(1,round(R/33.42))*10
        L=R/qty
        if end:f(0,0,.043,R*.692,H,.106,trim,"end cladding")
        if not end:f(0,0,.058,R,3.8,.124,"#c6bab1","base")
        for i in range(qty):
            u=(i+.5-qty/2)*L
            a=min(i,qty-i-1)
            for k in range(n):
                if stage>=4 and not end:
                    if k==0 and i%10==5:
                        entrance(f,u,L)
                        continue
                    if k>0 and a==1:
                        f(u,.82+k*p,.56,L,p,1.139,"#ae795d","infill")
                        f(u,.82+k*p,1.078,L,.173,.147,trim,"band")
                        continue
                    if k>0 and a%10 in (2,4,6):
                        f(u-L*.419,.82+k*p,.562,.224,p,1.179,WHITE,"fin")
                y=.82+k*p
                if end and a==0:continue
                if k and not end and a%10 in (0,1,3,7):
                    deck(f,u,y,L-.042,0,i*17+k)
                    continue
                v=.095 if end else .12 if not k else 0
                pane(f,u,y+.752,min(L*.64,1.56),1.558,v)
                if stage>=5 and not v:alterations(f,u,y,min(L*.64,1.56),17*i+k*7+s)
                if stage>=5 and end and a==1:
                    f(u,y+.297,.206,L*.73,.324,.26,STONE,"guard")
                    f(u,y+.571,.208,L*.752,.099,.311,DARK,"rail")

    def works(f,R,end,s):
        if number==A and end:return
        if number in (A,B):
            u=R*(-.31 if number==B else -.32)
            door=1.38 if number==B else 3.18
            f(u,0,.029,door,2.795,.104,"#762b23" if number==B else "#c13a39","gate")
            pane(f,u,2.814,door-.11,.453)
            if stage>=4:
                f(u,3.319,.442,door+.72,.13,.932,CREAM,"canopy")
                for t in (-1,1):
                    f(u+t*(door*.5+.047),0,.087,.108,3.39,.19,trim,"jamb")
                    f(u+t*.106,.74,.116,.047,.568,.11,STONE,"pull")
                if number==A:
                    for m in range(16):f(u+(m-7.5)*door/16,.054,.084,.051,2.66,.052,trim,"rib")
                else:
                    f(u,0,.091,.052,2.79,.061,trim,"split")
                    lamps=round(R/3)
                    for i in range(lamps):
                        f(R*((i+.5)/lamps-.5),H-.111,.245,1.425,.111,.544,CREAM,"lamp")
        else:
            count=max(1,round(R/2))
            L=R/count
            for i in range(count):
                u=(i+.5-count/2)*L
                if stage>=6 and number==C and not end and s<0:
                    i=count-i-1
                if stage>=4:
                    if (number==D and s==1 and i==count//2 or
                        number==E and not end and s>0 and i==0):
                        def inner(x,y,z,W,Y,*args):f(x,y*.88,z,W,Y*.88,*args)
                        entrance(inner,u,L)
                        continue
                    if number==D:
                        f(u,1.88,.113,L,.109,.274,STONE,"sill")
                        f(u,2.449,.179,L-.2,.052,.061,CREAM,"transom")
                    if number==E:
                        f(u,2.354,.452,L,.143,.958,CREAM,"eyebrow")
                        f(u,1.126,.133,L,.104,.304,trim,"sill")
                    if number==C:
                        f(u-L*.477,0,.044,.116,H,.138,STONE,"pier")
                        f(u,3.83,.083,L,.128,.201,trim,"guide")
                        if not end and s<0 and i in (0,1):
                            f(u,0,.029,L,3.81,.084,"#34302b","door recess")
                            continue
                        if not (not end and s<0 and i==2):
                            for q in range(4):f(u+(q-1.5)*L*.198,2.614,.174,.046,.986,.074,trim,"bar")
                if number==C and not end and s<0 and i in (0,1,2):
                    f(u,.045,.045,L,3.78,.108,STONE,"sliding door")
                    continue
                if number==G and s<0:continue
                y={C:2.626,D:1.961,E:1.216,G:1.25}[number]
                size={C:.928,D:.864,E:1.048,G:1.58}[number]
                pane(f,u,y,L-.221,size)
        for k in range(1,n):
            qty=max(2,round(R/2.75))
            for i in range(qty):pane(f,R*((i+.5)/qty-.5),4.238+(k-1)*p,min(1.71,R/qty*.73))

    def finishes():
        if number in (A,B):
            sign=1 if number==A else -1
            q=max(8,round(w/.275))
            def main_roof(left,right,lift,col):
                if stage>=6:pitch(left,right,-sign*d/2,sign*(d/2-1.11),rise-1.08,H+1.08+lift,col)
                else:pitch(left,right,-sign*d/2,sign*(d/2+.299),rise,H+lift,col)
            for i in range(q):
                x=w*((i+.5)/q-.5)
                main_roof(x-.022,x+.022,.042,
                      "#934641" if number==B or i>q*.293 else "#988485")
            if number==A:
                if stage>=6:main_roof(-w/2,-.207*w,.032,"#938884")
                else:pitch(-w/2,-.207*w,-d/2,d/2+.291,rise,H+.032,"#938884")
            else:
                box(0,H+rise+.12,d/2,w,.108,.219,trim,"ridge")
                # Cover the narrow joint where the survey edge angles away.
                box(w/2,0,0,.079,H+.036,d,trim,"joint")
            box(0,H+.019,sign*(d/2+.304),w,.163,.137,trim,"gutter")
        if number in (C,G):
            if number==G:
                for s in (-1,1):
                    end=-d/2 if s<0 else .334*d
                    for i in range(4):
                        x=w*((i+.5)/4-.5)
                        col=("#beb5a8","#905957","#94554e","#ccc3b3")[(i+(s>0))%4]
                        pitch(x-w/8,x+w/8,-.097*d,end,rise,H+.033,col)
                f=facing(0,-d/2,-1)
                for i in range(7):
                    f(w*(i-3)/8,H-.414,.048,.29,.202,.106,DARK,"vent")
            else:
                for s in (-1,1):
                    f=facing(0,s*d/2,s)
                    q=max(6,round(w/.293))
                    for i in range(q):
                        u=w*((i+.5)/q-.5)
                        f(u,H-.36,.055,.052,.489,.143,trim,"rib")
                    box(0,H+.02,s*(d/2+.202),w,.175,.157,trim,"gutter")
        if number in (D,E):
            for s in (-1,1):
                f=facing(0,s*d/2,s)
                q=max(6,round(w/.197))
                for i in range(q):
                    u=w*((i+.5)/q-.5)
                    f(u,H-.06,.211,.041,.199+rise*(1-2*abs(u)/w),.069,trim,"rib")
                if number==E:
                    f(0,0,.062,w,.359,.137,"#b09a78","plinth")
                    f(0,3.126,.05,w,.116,.113,"#9b7955","panel")
            box(0,H+rise+.109,0,.161,.11,d+.45,trim,"ridge")
        if number==F:
            cores=max(1,round(w/33.42))
            for i in range(cores):
                x=w*((i+.5)/cores-.5)
                box(x,H,0,6.42,rise+1.36,5.21,wall,"shaft")
                box(x,H+rise+1.28,0,6.79,.179,5.63,sheet,"cap")
            q=max(2,round(w/5.5))
            for i in range(q):
                x=w*((i+.5)/q-.5)
                box(x,H-.03,(-1)**i*d*.083,.52,rise+.497,.511,STONE,"vent")
            for s in (-1,1):
                f=facing(0,s*d/2,s)
                for side in (-1,1):
                    L=min(w*.159,6.38)
                    u=side*(w-L)/2
                    f(u,H+.31,1.215,L,.139,.104,trim,"pergola")
                    for i in range(6):
                        f(u+L*(i-2.5)*.181,H+.31,.348,.093,.139,1.836,trim,"joist")
                        f(u+L*(i-2.5)*.181,H-.118,.021,.093,.464,.116,trim,"bracket")
    def alterations(f,u,y,size,key):
        if not changes:return
        if key%11<changes*2:
            drop=.152+.198*(key%7)
            f(u,y+2.35-drop,.181,size+.068,drop,.071,CREAM,"blind")
            f(u,y+2.331-drop,.208,size+.084,.038,.057,STONE,"hem")
        if key%17<changes:
            f(u,y+.169,.182,.765,.437,.384,WHITE,"condenser")
            for t in (-1,1):f(u+t*.254,y+.11,.177,.065,.09,.423,DARK,"bracket")
            for i in range(4):f(u,y+.212+i*.102,.371,.523,.036,.055,STONE,"grille")

    def edge_details():
        if number in (A,B):
            s=1 if number==A else -1
            q=max(14,round(w/.178))
            # The shallow roof changes to a steep corrugated skirt above the street.
            peak=s*(d/2-1.11)
            foot=s*(d/2+.496)
            pitch(-w/2,w/2,peak,foot,1.123,H-.043,sheet)
            for i in range(q):
                u=w*((i+.5)/q-.5)
                pitch(u-.016,u+.016,peak,foot,1.123,H-.01,trim)
            box(0,H+1.153,peak,w,.129,.135,trim,"roll")
            if number==A:
                f=facing(0,s*d/2,s)
                f(-w*.069,.013,.047,1.783,2.411,.118,"#a13231","service door")
                f(-w*.069,2.424,.232,1.917,.115,.484,CREAM,"canopy")
                for t in (-1,1):f(-w*.069+t*.086,.818,.127,.054,.525,.072,DARK,"pull")
        elif number==C:
            f=facing(0,-d/2,-1)
            f(.5*w-2.27,3.951,.252,4.889,.177,.537,trim,"guide")
            for t in (-1,1):f(.5*w-2.27+t*2.35,.03,.127,.152,3.925,.271,trim,"jamb")
        elif number==G:
            f=facing(0,d*.334,1)
            for i in range(3):
                f(w*(.085+.152*i),0,.125,.102,2.988,.269,DARK,"grille")
            for q in range(4):
                z=d*(.346+.048*q)
                for side in (-1,1):
                    start=.237*w
                    for k in range(9):
                        u=start+side*w*.259*(k+.5)/9
                        box(u,3.317-.788*(k+.5)/9,z,w*.259/9+.028,.211,.097,DARK,"purlin")
        elif number==D:
            f=facing(0,-d/2,-1)
            for i in range(max(4,round(w/1.94))):
                u=w*((i+.5)/max(4,round(w/1.94))-.5)
                f(u,1.948,.123,.082,.951,.252,STONE,"jamb")
            for t in (-1,1):
                f(t*w*.478,0,.112,.166,3.41,.228,trim,"pipe")
        elif number==E:
            f=facing(w/2,0,1,True)
            f(0,2.576,.293,d,.077,.614,CREAM,"awning")
            for t in (-1,1):
                f(t*d*.453,.041,.521,.098,2.55,.098,trim,"post")
        elif number==F:
            for t in (-1,1):
                f=facing(0,t*d/2,t)
                q=max(2,round(w/5.36))
                for i in range(q):
                    u=w*((i+.5)/q-.5)
                    f(u,.237,.124,.932,.322,.082,DARK,"basement vent")
                    for k in range(3):f(u,.284+.096*k,.177,.96,.027,.055,STONE,"grille")
                L=w/(max(1,round(w/33.42))*10)
                for side in (-1,1):
                    for k in range(1,n):
                        for m in range(12):
                            f(side*(w*.5-1.5*L),.923+p*k+m*.235,1.134,L,.017,.041,"#88634c","infill joint")

    def form():
        xedge,zedge=w/2,d/2
        if stage>=5:finishes()
        if stage>=6:edge_details()
        if number==G:
            if stage>=4:shelter()
            # +Z notch leaves the existing open loading shelter outside the block.
            box(0,0,-.083*d,w,H,.834*d,wall)
            box(-.263*w,0,.417*d,.474*w,H,.166*d,wall)
            pitch(-xedge,xedge,-.097*d,-zedge,rise,H,sheet)
            pitch(-xedge,xedge,-.097*d,.334*d,rise,H,sheet)
            pitch(-xedge,-.026*w,.334*d,zedge,.22,H,STONE)
        else:
            box(0,0,0,w,H,d,wall)
            if number in (A,B):
                sign=1 if number==A else -1
                if stage>=6:
                    pitch(-xedge,xedge,-sign*zedge,sign*(zedge-1.11),rise-1.08,H+1.08,sheet)
                    box(0,H,0,w,1.083,d-2.22,trim,"attic")
                    box(0,H,-sign*(zedge-.555),w,1.083,1.11,trim,"attic")
                else:pitch(-xedge,xedge,-sign*zedge,sign*(zedge+.29),rise,H,sheet)
            elif number in (D,E):
                for t in (-1,1):pitch(-zedge-.2,zedge+.2,0,t*xedge,rise,H,sheet,True)
            else:
                for t in (-1,1):pitch(-xedge,xedge,0,t*(zedge+.198),rise,H,sheet)
        # Exposed runs only. Exclude native party walls including the workshop link.
        sides={A:[(False,1),(True,1)],B:[(False,-1)],
               C:[(False,1),(False,-1),(True,-1)],D:[(False,-1),(False,1)],
               E:[(False,1),(False,-1),(True,1)],
               F:[(end,s) for end in (False,True) for s in (-1,1)],
               G:[(False,-1),(False,1)]}[number]
        for end,s in sides:
            R=d if end else w
            x,z=(s*xedge,0) if end else (0,s*zedge)
            if number==G and s==1:
                x=.237*w
                z=.334*d
                R=.526*w
            f=facing(x,z,s,end)
            if stage>=3:
                if number==F:housing(f,R,end,s)
                else:works(f,R,end,s)
                continue
            qty=max(1,round(R/3.2))
            if number==F and end:f(0,0,.043,R*.692,H,.106,trim,"end cladding")
            for i in range(qty):
                u=(i+.5-qty/2)*R/qty
                for k in range(n):pane(f,u,1.31+p*k,min(1.63,R/qty*.68),v=.095 if number==F and end else 0)

    if stage==1:
        count=max(1,round(w/20))
        for j in range(count):
            block((j+.5-count/2)*w/count,0,w/count,d,j,count)
    else:form()
    if stage>=5 and number==G:
        # The link is L-shaped. Its bounding-box origin differs from the inventory centroid.
        dx,dz=.563*w/W,1.044*d/T0
        for row in rows:
            row[0]+=dx
            row[2]+=dz
        for i in range(0,len(mesh["xyz"]),3):
            mesh["xyz"][i]+=dx
            mesh["xyz"][i+2]+=dz
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
    return rows
