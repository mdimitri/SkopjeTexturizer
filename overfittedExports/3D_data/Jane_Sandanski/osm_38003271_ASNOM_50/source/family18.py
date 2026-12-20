"""ASNOM brick towers. Metres, street towards positive Z."""
import math

STREET="ASNOM"
PLANS={62:("osm_38003245",20.42,21.04,11,217.8),
       58:("osm_38003259",21.57,21.09,11,215.8),
       50:("osm_38003271",19.75,18.19,11,218.1),
       54:("osm_38003266",23.02,19.71,11,214.8)}
EXTRA_VIEWS={54:[("osm_38003256",0),("osm_38003256",11),("osm_38003256",6)],
             58:[("osm_38003256",6)],50:[("osm_38003266",7)]}
VIEWS={62:[1,3,0],58:[8,4,13],50:[2,11,1],54:[13,14,5]}
# Roof colour sequence read from rear towards street.
TONES={62:("#a59a8b","#ac5449","#954848"),58:("#ac594c","#d5cebc","#8b8178"),
       50:("#c5bfb1","#ddd8c9","#958e84"),54:("#afa79d","#a15d50","#905348")}


def build(number,width=None,depth=None,levels=None,changes=2,stage=4):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not (14<=w<=48 and 14<=d<=40 and 4<=n<=25 and 0<=changes<=4 and stage in range(6)):
        raise ValueError("outside family 18 limits")
    # At 62 the balcony facade runs along the perpendicular side.
    turn=number==62
    if turn:w,d=d,w
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    warm,stone,trim,cream="#e2dfd3","#aca79f","#5d5b54","#ede9db"
    pitch=2.86
    h=n*pitch+.38
    brick={62:"#a76e5a",58:"#9e5945",50:"#a46150",54:"#a05b48"}[number]
    def box(x,y,z,a,b,c,color,tag="wall",finish=None,roll=0):
        assert min(a,b,c)>0,(a,b,c,tag)
        if turn:x,z,a,c=z,-x,c,a
        row=[round(v,5) for v in (x,y+b/2,z,a,b,c)]+[color,tag,0,roll,0]
        if finish:row.append({"finish":finish})
        rows.append(row)
    def quad(A,B,C,D,color):
        for v in (A,B,C,A,C,D):mesh['xyz'].extend((v[2],v[1],-v[0]) if turn else v)
        mesh['colors'].extend([color,color])
    def face(x,z,nx,nz):
        def f(u,y,t,a,b,c,color,tag="wall",finish=None):
            box(x+nz*u+nx*t,y,z-nx*u+nz*t,a if nz else c,b,c if nz else a,color,tag,finish)
        return f
    def pane(f,u,y,a,b=1.5,t=0):
        if stage>=3 and 0<t<=.12:
            f(u,y-.076,t*.5,a+.16,b+.144,t+.02,stone,"reveal")
        f(u,y-.052,t+.055,a+.11,b+.105,.121,cream,"frame")
        tone="#64727c"
        if stage>=4:
            tone=("#5f707e","#7c8a93","#52636b","#8a9395","#667885")[(number+int(y/pitch)*7+round(u*3))%5]
        f(u,y,t+.132,a,b,.056,tone,"pane","clear")
        if stage>=2:
            f(u,y,t+.173,.061,b,.043,cream,"mullion")
            f(u,y-.124,t+.133,a+.23,.079,.31,stone,"sill")

    cols=max(1,round(w/20))
    span=w/cols
    depth=d-2.36
    S=w/2-.63
    box(0,0,0,S*2,h,depth,brick)
    def entrance(f,u,projection,span_limit):
        # Compact residential portal with independent side returns.
        width=min(span_limit,2.44)
        f(u,.0,projection+.09,width,2.86,.22,trim,"portal")
        pane(f,u,.17,width-.35,2.34,projection+.205)
        for k in (-1,1):
            f(u+k*(width/2-.078),.14,projection+.68,.155,2.67,1.51,cream,"jamb")
            f(u+k*.117,1.07,projection+.416,.056,.61,.144,trim,"handle")
            f(u+k*(width/2-.078),1.27,projection+1.463,.133,.361,.081,trim,"switch")
        f(u,.0,projection+.88,width+.23,.153,1.78,stone,"step")
        f(u,2.8,projection+.79,width+.33,.182,1.78,stone,"canopy")
        f(u,2.975,projection+.79,width+.43,.081,1.89,trim,"coping")
        f(u,2.71,projection+1.11,.58,.1,.18,"#ffe7ba","light")

    def fitout(f,u,y,t,size,code):
        if changes and code%13<3*changes:
            drop=(.45,.75,1.33,1.48)[code%4]
            f(u,y+1.44,t+.176,size+.16,.174,.21,cream,"cassette")
            f(u,y+1.51-drop,t+.229,size+.087,drop,.085,"#dbd8cb","blind")
        if changes and (code*3)%11<=changes:
            f(u-.14,y-.58,t+.17,.78,.437,.39,stone,"condenser")
            for k in (-1,1):
                f(u-.14+k*.281,y-.65,t+.153,.053,.08,.445,trim,"mount")
            for k in range(4):
                f(u-.14,y-.539+.09*k,t+.382,.556,.037,.04,trim,"grille")
    def balcony(f,u,y,size,index,j,sign,section):
        outer=index in (0,5)
        code=(index*11+number*7+sign*3+j*5+section)%17
        reach=(1.34 if outer else .86)+(.075 if number==54 else 0)
        closed=changes>0 and code<changes*(3 if number==62 else 2)
        if number==54 and sign==1 and index in (2,3) and changes<3:
            closed=(j+index)%3==0
        if stage>=3:
            if j==n-1:
                closed=(not outer or number in (50,62))
            elif number==54 and outer and sign==1 and changes:
                closed=(index==5 and j in (4,7)) or (index==0 and j==6)
            if not j:raise ValueError("balcony requires raised storey")
            if outer:
                reach+=.09 if number in (58,54) else -.11
        if stage>=4 and j<n-1 and changes:
            if number==62 and sign==1 and outer:
                closed=(j+index//5)%10 not in (2,6)
            elif number==58 and outer and sign==1:
                closed=(j+index)%9 in (0,1,6)
            elif number==50 and sign==-1:
                closed=(j+index)%6<changes
        if stage==5:
            if number==54 and sign==1 and index in (2,3) and j<n-1:
                reach=.61 if index==2 else .72
            if number==58 and sign==1 and outer:
                reach+=.11 if index==0 else -.074
            if number==62 and sign==1 and outer and changes:
                reach+=.14 if j in (2,3,7,8) else -.08
            if outer and number in (54,58) and sign==1 and 2<=j<n-1:
                # Shallow alternate sill rows between groups of projecting loggias.
                if (index==5 and j in ((3,6) if number==54 else (4,))) or (index==0 and j==4 and number==54):
                    f(u,y,.19,size,pitch,.39,brick,"interruption")
                    f(u,y+pitch-.19,.41,size,.225,.129,warm,"beam")
                    pane(f,u,y+.76,min(1.86,size-.34),1.48,.39)
                    f(u,y+pitch-.13,.67,size,.13,1.35,stone,"return support")
                    return
            if j==n-1 and sign==1 and not outer and number in (54,58):
                reach=1.46 if number==58 else 1.24
        if not outer and not closed and (j+index+number)%5==1:
            f(u,y,.19,size,pitch,.42,brick,"inset")
            pane(f,u,y+.77,min(size-.31,1.56),1.48,.41)
            return
        f(u,y,reach/2,size,.19,reach+.04,warm,"slab")
        pane(f,u,y+.24,min(1.71,size-.37),2.15,.029)
        if closed:
            f(u,y+.19,reach-.081,size,.77,.166,stone,"guard")
            pane(f,u,y+1.02,size-.19,1.73,reach-.15)
        else:
            f(u,y+1.095,reach-.05,size,.071,.074,trim,"rail")
            if outer and code%3==0:
                f(u,y+.19,reach-.09,size,.92,.16,stone,"panel")
            else:
                for k in range(10):
                    f(u+size*(k-4.5)/10,y+.19,reach-.04,.042,.918,.046,cream,"guard")
        for k in (-1,1):
            v=u+k*(size/2-.055)
            if stage>=4 and closed and (number==62 or code%3==1):
                f(v,y+.19,reach/2,.11,.82,reach,stone,"cheek")
                f(v,y+1.01,reach/2,.085,1.75,reach,"#84949d","pane","clear")
                f(v,y+2.76,reach/2,.11,.1,reach,cream,"head")
                f(v,y+1.01,reach*.48,.111,1.75,.058,cream,"mullion")
            elif closed or (outer and k==(-1 if index==0 else 1)):
                f(v,y+.19,reach/2,.11,2.67,reach,stone,"cheek")
            else:
                f(v,y+.19,reach/2,.096,.93,reach,cream,"return")
        if stage>=3:
            for k in (-1,1):
                f(u+k*(size/2-.224),y-.113,.39,.105,.127,.80,stone,"bracket")
            if closed:
                for k in (-1,1):
                    f(u+k*(size/2-.063),y+.96,reach-.028,.112,1.9,.13,cream,"jamb")
                f(u,y+2.76,reach-.04,size,.108,.147,warm,"lintel")
                if stage>=4:
                    if code%3!=2:
                        for k in (-1,1):
                            f(u+k*size*.234,y+1.02,reach+.033,.053,1.73,.062,cream,"mullion")
                    if code%2:
                        f(u,y+2.34,reach+.038,size-.084,.056,.069,cream,"transom")
                    guard=("#cbc7b9","#e1dfd3","#bfbbb3","#919495")[code%4]
                    f(u,y+.21,reach+.027,size-.05,.738,.064,guard,"infill")
                    if number==62 and outer and j>=n-3 and changes:
                        f(u,y+2.72,reach+.31,size+.086,.097,.72,trim,"sunshade")
                        for k in (-1,1):
                            f(u+k*(size*.5-.16),y+2.58,reach+.128,.063,.17,.35,trim,"support")
                if changes and code%3==0:
                    f(u,y+2.04,reach+.085,size-.091,.71,.12,"#d4cfc5","blind")
                    f(u,y+2.686,reach+.072,size-.043,.106,.206,stone,"cassette")
            elif changes and code%4==1:
                f(u,y+.91,reach+.061,size*.62,.226,.237,"#92563e","planter")
            if j==n-1:
                roof=TONES[number][2 if sign==1 else 0]
                lift=.68 if not outer else .38
                f(u,h+.11,reach/2,size,lift,reach+.05,stone,"brow")
                f(u,h+.11+lift,reach/2,size+.18,.121,reach+.31,roof,"balcony roof")
        if stage==5 and sign==1:
            if number in (54,58) and j==n-1 and not outer:
                f(u,y-.13,reach/2,size,.17,reach+.04,warm,"soffit")
                f(u,y+.19,reach+.044,size,.136,.092,cream,"sill course")
            if number==62 and outer and closed:
                f(u,y+1.009,reach+.134,size,.099,.30,stone,"sill course")
                for k in (-1,1):
                    f(u+k*(size*.5-.09),y+.22,reach+.068,.09,.826,.113,trim,"joint")
            if number==54 and outer and index==5 and j in (2,5,8):
                f(u,y+.19,reach+.045,size,.911,.174,warm,"solid return")
        if j==n-1:f(u,h-.09,reach/2,size+.13,.22,reach+.25,stone,"hood")
    for sign in (-1,1):
        for section in range(cols):
            cx=(section+.5-cols/2)*span
            f=face(cx,sign*depth/2,0,sign)
            f(0,0,.03,span-.94,3.2,.117,warm,"base")
            cell=(span-1.42)/6
            for j in range(n):
                y=.38+j*pitch
                f(0,y+pitch-.19,.071,6*cell,.22,.16,warm,"beam")
                for i in range(6):
                    u=(i-2.5)*cell
                    size=min(cell-.14,3.28)
                    if stage:
                        f(u-.5*cell,y,.046,.183,pitch,.17,cream,"pier")
                    if stage>=2 and j and i in (0,2,3,5):
                        balcony(f,u,y,size,i,j,sign,section)
                    elif stage and j and i in (0,2,3,5):
                        reach=1.27 if i in (0,5) else .79
                        f(u,y,reach/2,size,.17,reach,warm,"slab")
                        pane(f,u,y+.24,min(1.69,size-.29),2.13,.029)
                        f(u,y+.17,reach-.06,size,.88,.13,stone,"guard")
                        if i in (0,5):
                            f(u+(-1 if i==0 else 1)*(size/2-.067),y,reach/2,.132,pitch,reach,stone,"cheek")
                    else:
                        if stage>=3 and not j and i==2 and not turn:
                            entrance(f,u,.12,min(2.42,cell-.1))
                        else:
                            pane(f,u,y+.77,min(1.54,cell-.51),1.51,.05)
                            if stage>=3 and j:fitout(f,u,y+.77,.05,min(1.54,cell-.51),i+section+sign+j*3)
            if stage>=3:
                f(-cell*.98,0,.159,.094,h,.171,stone,"drain")
                for k in (-1,1):
                    f(k*2*cell,.0,.093,cell*.91,.72,.159,stone,"base")
                    f(k*2*cell,h-.27,.27,cell,.312,.587,cream,"cornice")
            if stage:f(3*cell,.38,.064,.183,h-.38,.17,cream,"pier")
        g=face(S*sign,0,sign,0)
        edge=min(depth*.192,3.6)
        inner=depth-2*edge
        if stage:
            for k in (-1,1):
                g(k*(depth-edge)/2,0,.32,edge,h,.68,"#efeee5" if stage>=4 else warm,"shield")
                if stage>=4:
                    g(k*(depth-edge)/2,.0,.68,edge,.54,.106,stone,"plinth")
                    g(k*(depth-edge)/2,h-1.11,.69,edge,1.03,.15,"#d4d0c4","header")
                    g(k*(inner/2+.088),.38,.67,.096,h-.38,.123,cream,"trim")
        bays=max(3,round(inner/3.14))
        if stage>=2:bays+=1-bays%2
        cell=inner/bays
        for j in range(n):
            y=.38+j*pitch
            g(0,y+pitch-.19,.06,inner,.22,.148,cream,"beam")
            for i in range(bays):
                u=(i+.5-bays/2)*cell
                if stage>=2 and i==bays//2:continue
                if stage>=2:
                    g(u,y,.236,cell-.02,pitch,.48,brick,"flank")
                    g(u,y+pitch-.19,.49,cell,.23,.17,warm,"beam")
                    if stage>=3:
                        if i==0 or i==bays-1:
                            fitout(g,u,y+.76,.48,min(cell-.43,2.04),(j*7+number+sign+i)%13)
                        if i in (bays//2-1,bays//2+1) and bays>=5:
                            g(u,y,.51,cell-.02,pitch,.095,warm,"stair panel")
                            pane(g,u,y+.58,min(cell-.36,1.3),1.88,.56)
                            continue
                    pane(g,u,y+.76,min(cell-.39,2.04),1.5,.48)
                    continue
                pane(g,u,y+.76,min(cell-.52,1.96),1.5,.04)
        if stage==5:
            g(0,0,.256,inner,.384,.531,stone,"plinth")
            for k in (-1,1):
                g(k*(inner/2-.078),.17,.493,.16,h-.21,.185,cream,"pier")
            if number==50:
                cap=min(3.21,cell)
                g(0,h-.23,.48,cap,2.01,1.01,cream,"stair head")
                g(0,h+1.78,.53,cap+.25,.173,1.24,stone,"cope")
                pane(g,0,h+.197,cap-.33,1.15,1.)
                for k in (-1,1):
                    g(k*cap*.24,h+.197,1.176,.068,1.15,.049,cream,"sash")
            if number==62:
                for k in (-1,1):
                    g(k*inner*.34,h-.34,.419,inner*.299,1.047,.91,warm,"header")
                    g(k*inner*.34,h+.697,.409,inner*.32,.12,1.,trim,"verge")
        if stage:
            t=.23 if stage>=2 else .85
            g(0,.38,t/2 if stage>=2 else .41,cell*.96,h-.38,t+.02,cream,"core")
            for j in range(n):
                if stage>=3 and not j and turn:
                    entrance(g,0,t,cell-.04)
                else:pane(g,0,.88+j*pitch,1.32,1.99,t)
            if stage>=3:
                for k in (-1,1):
                    g(k*(depth-edge)/2,.0,.68,edge,3.14,.12,cream,"base")
                    g(k*(depth-edge)/2,h-.37,.68,edge+.14,.51,.22,stone,"cornice")
                    g(k*(inner+edge)/2,h+.14,.68,edge+.26,.12,.32,trim,"coping")
                    g(k*(inner/2+.18),.1,.69,.095,h-.51,.14,stone,"pipe")
    if stage<2:
        box(0,h,0,w,.28,d,TONES[number][1],"roof")
    else:
        rear,centre,street=TONES[number]
        def shed(l,r,a,b,L,R,tone):
            # Variable rise along Z. Local +Z points right on the aerial for 62.
            P,Q=(l,h+L,a),(r,h+L,a)
            U,V=(r,h+R,b),(l,h+R,b)
            quad(P,V,U,Q,tone)
            for A,B in ((P,Q),(Q,U),(U,V),(V,P)):
                quad(A,B,(B[0],h,B[2]),(A[0],h,A[2]),stone)
        back=-depth/2
        front=depth/2
        mid=-depth*.021
        if number==62:
            shed(-S,.09*w,back,mid,1.07,1.86,rear)
            shed(.09*w,S,back,mid,.62,1.64,centre)
            shed(-S,S,mid,front,1.6,.6,street)
        else:
            shed(-S,S,back,mid,.67,1.54,rear)
            shed(-S,.297*w,mid,front,1.42,.51,street)
            shed(.297*w,S,mid,front,1.45,.67,rear if number==58 else street)
        for k in (-1,1):
            box(k*(S+.15),h,0,.98,.44,depth,stone,"flank cap")
            box(k*(S+.11),h,-depth*.14,.83,.26,depth*.48,rear,"eaves")
        cx=(-.088 if number in (54,58) else .0)*w
        z=.126*d
        width=w*(.58 if number!=50 else .38)
        box(cx,h,z,width,2.21,d*.182,warm,"lift room")
        box(cx,h+2.21,z,width+.26,.17,d*.182+.29,centre,"lift roof")
        if stage>=3:
            # Roof returns form separate covers over the upper loggias.
            for k in (-1,1):
                box(cx+k*(width/2-.04),h+2.38,z,.126,.118,d*.182+.29,trim,"curb")
                box(cx,h+2.38,z+k*(d*.091+.065),width,.131,.149,stone,"coping")
                zt=back+.128*depth
                box(k*w*.24,h+.38,zt,.57,1.87,.59,brick,"flue")
                box(k*w*.24,h+2.25,zt,.79,.147,.81,stone,"cowl")
                for section in range(cols):
                    xx=(section+.5-cols/2)*span
                    box(xx,h+.02,k*depth/2,span-.9,.53,.44,warm,"eaves")
                    box(xx,h+.55,k*depth/2,span-.7,.122,.53,rear if k<0 else street,"flashing")
                for m in range(3):
                    box(cx,h+1.57+m*.16,z+k*(d*.091+.036),width*.58,.078,.115,trim,"vent")
            if number==50:
                box(-w*.286,h+.54,z,w*.184,1.36,d*.167,warm,"stair extension")
                box(-w*.286,h+1.90,z,w*.19,.12,d*.182,centre,"cap")
            if number==62:
                box(w*.245,h+.77,-depth*.14,w*.425,1.19,depth*.34,warm,"upper return")
                box(w*.245,h+1.96,-depth*.14,w*.433,.12,depth*.35,centre,"return roof")
            if number in (58,54):
                box(w*.336,h+.59,z,w*.18,.94,d*.19,stone,"tower return")
                box(w*.336,h+1.53,z,w*.187,.129,d*.204,street,"cap")
        if stage>=4:
            # Fold a shallow ridge cap over the main change in roof slope.
            rise=1.86 if turn else 1.54
            box(0,h+rise-(.31 if turn else .158),mid,S*2+.1,.38 if turn else .22,.21,trim,"transition")
            box(0,h+rise+.045,mid,S*2+.19,.11,.39,stone,"ridge")
            for k in (-1,1):
                box(k*w*.24,h+.92,back+.128*depth,.83,.24,.84,trim,"apron")
                box(k*w*.24,h+2.1,back+.128*depth,.69,.15,.68,stone,"collar")
                box(cx,h+1.72,z+k*(d*.091+.031),width+.23,.18,.24,stone,"flashing")
            for side in (-1,1):
                f=face(0,side*depth/2,0,side)
                for k in (-1,1):
                    f(k*(S-.15),h-.059,.07,.35,.77,.44,stone,"return")
                if number in (54,58):
                    f(0,h+.5,.39,span*.308,.225,.83,TONES[number][2 if side==1 else 0],"parapet")
            if number==50:
                box(-w*.19,h+1.917,z,.22,.38,d*.192,trim,"joint")
            elif number==62:
                box(.071*w,h+1.894,-depth*.14,.16,.28,depth*.361,trim,"joint")
            else:
                box(w*.224,h+1.49,z,.05*w,.31,d*.212,trim,"joint")
        if stage==5:
            # Individual covers follow each tower's rear satellite footprint.
            for k in (-1,1):
                t=rear if number!=62 or k<0 else centre
                box(k*.31*w,h+.42,back+.44,w*.225,.595,1.41,stone,"roof upstand")
                box(k*.31*w,h+1.015,back+.44,w*.232,.108,1.54,t,"upstand cover")
            if number in (58,54):
                box(0,h+.65,front+.71,span*.312,.27,1.68,warm,"central head")
                box(0,h+.92,front+.71,span*.323,.12,1.82,street,"central cap")
        rows.append([0,0,0,1,1,1,cream,'roofMesh',0,0,0,mesh])
    return rows
