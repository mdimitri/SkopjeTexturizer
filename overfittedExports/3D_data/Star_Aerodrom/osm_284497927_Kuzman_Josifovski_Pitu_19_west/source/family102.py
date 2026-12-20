"""Star Aerodrom residential streets, local +Z faces the entrance side."""
import math

P28,P30,E19,W19,V14=236542248,174471987,250274955,284497927,38002603
PLANS={P28:("osm_236542248",113.4,15.4,9,37.5),
       P30:("osm_174471987",58,35,7,36),
       E19:("osm_250274955",118.9,40.2,10,221),
       W19:("osm_284497927",77.1,32.4,10,221),
       V14:("osm_38002603",85.8,13.4,6,219)}
LABELS={P28:"Kuzman Josifovski Pitu 28",P30:"Kuzman Josifovski Pitu 30",
        W19:"Kuzman Josifovski Pitu 19 west",E19:"Kuzman Josifovski Pitu 19 east",
        V14:"Vladimir Komarov 14"}
LIMITS={P28:((60,148),(13,30),(5,16)),P30:((42,88),(25,48),(4,16)),
        E19:((76,145),(32,55),(5,16)),W19:((48,122),(22,49),(5,16)),
        V14:((22,114),(11,24),(3,12))}
VIEWS={P28:[2,3,14],P30:[5,17,18],E19:[24,9,2],W19:[5,7,14],V14:[16,15,8]}
P=2.96
WHITE,IRON,GLASS,STONE="#eeeae0","#41494d","#596673","#a39d92"


def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if int(n)!=n or not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number])) and 0<=changes<=4 and (stage in range(6) or stage==9 and number in (W19,E19))):
        raise ValueError("outside family 102 limits")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    def box(x,y,z,a,b,c,color,tag="wall",finish=None,roll=0,yaw=0):
        assert min(a,b,c)>0,(a,b,c,tag)
        row=[round(v,5) for v in (x,y+b/2,z,a,b,c)]+[color,tag,0,roll,yaw]
        if finish:row.append({"finish":finish})
        rows.append(row)
    def face(x,z,nx,nz):
        def f(u,y,t,a,b,c,color,tag="wall",finish=None,roll=0):
            box(x+nz*u+nx*t,y,z-nx*u+nz*t,a if nz else c,b,c if nz else a,color,tag,finish,roll*nz)
        f.point=lambda u,y,t:(x+nz*u+nx*t,y,z-nx*u+nz*t)
        return f
    def pane(f,u,y,a,b=1.48,t=0):
        f(u,y-.047,t+.043,a+.13,b+.094,.102,WHITE,"frame")
        f(u,y,t+.109,a,b,.056,"#627078","pane","clear")


    def glazing(f,u,y,a,b,frame=IRON,glass="#667378",entry=False,bars=0,split=.64):
        f(u,y,.037,a,b,.09,frame,"frame")
        f(u,y+.062,.091,a-.12,b-.124,.058,glass,"pane","clear")
        for j in range(bars):
            f(u+a*((j+1)/(bars+1)-.5),y,.128,.057,b,.041,frame,"mullion")
        if split:f(u,y+b*split,.128,a,.066,.038,frame,"transom")
        if entry:
            f(u,y,.15,a,.12,.3,STONE,"threshold")
            for sign in (-1,1):
                f(u+sign*.109,y+.91,.145,.036,.375,.08,"#d4c9a5","pull")
    def quad(A,B,C,D,tint):
        for p in (A,B,C,A,C,D):mesh["xyz"].extend(p)
        mesh["colors"].extend([tint,tint])
    def fold(x,z,a,h,b,tint,rise,along_z=False,jump=0):
        # Paired sealed roof halves. A higher lip on the second half
        # forms the short vertical flashing visible over the end wall.
        trim=WHITE if number in (P28,P30) else tint
        if along_z:a,b=b,a
        for sign in (-1,1):
            H=h+rise+(jump if sign>0 else 0)
            lo=-a*.5*sign
            hi=-lo
            v=sign*b*.5
            def p(u,y,v):
                return (x+v,y,z-u) if along_z else (x+u,y,z+v)
            A,B,C,D=p(lo,H,0),p(lo,h+.19,v),p(hi,h+.19,v),p(hi,H,0)
            E,F,G,J=p(lo,h-.11,0),p(lo,h-.11,v),p(hi,h-.11,v),p(hi,h-.11,0)
            quad(A,B,C,D,tint)
            quad(E,J,G,F,trim)
            quad(E,F,B,A,trim)
            quad(F,G,C,B,trim)
            quad(G,J,D,C,trim)
            quad(J,E,A,D,trim)
        box(x,h+rise+jump-.064,z,.121 if along_z else a,.111,a if along_z else .121,STONE,"ridge")
    def finalize():
        if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
        return rows
    def hip(x,z,a,h,b,rise,tint):
        # Four joined slopes spanning a low, horizontal ridge.
        def tri(A,B,C):
            for point in (A,B,C):mesh["xyz"].extend(point)
            mesh["colors"].append(tint)
        run=max(a*.164,a*.5-b*.438)
        y=h+.144
        L,R=x-a/2,x+a/2
        B,F=z-b/2,z+b/2
        p,q=(x-run,h+rise,z),(x+run,h+rise,z)
        quad(p,(L,y,F),(R,y,F),q,tint)
        quad(q,(R,y,B),(L,y,B),p,tint)
        tri((L,y,F),p,(L,y,B))
        tri((R,y,B),q,(R,y,F))
        box(x,h-.087,z,a,.232,b,"#887464","fascia")
        box(x,h+rise-.063,z,2*run,.137,.139,tint,"ridge")

    def shaft(f,u,a,H):
        # Paired narrow stair glazing and an arch sitting on the two outer jambs.
        base=.67
        r=min(1.386,a*.122)
        t=.98 if stage<5 else 1.073
        f(u,0,.427,r*3.13,H+.101,.95 if stage<5 else 1.157,WHITE,"stair")
        for side in (-1,1):
            v=u+side*r*.637
            f(v,base,t,.713*r,H-base,.161,"#383d51","pane","clear")
            for j in range(1,round(H/P)):
                f(v,j*P,t+.087,.713*r,.51,.061,"#96584d","spandrel")
        for j in range(14):
            angle=(j+.5)*math.pi/14
            f(u+math.cos(angle)*r*.642,H+math.sin(angle)*r*.642,t,
              r*.219,.713*r,.162,"#383d51","arch",roll=angle+math.pi*.5)
        f(u,H-.025,.427,r*3.13,r+.065,.95 if stage<5 else 1.157,WHITE,"head")
        if stage>=4:
            for side in (-1,1):
                f(u+side*r*.637,H-.49,t,.713*r,.531 if stage<5 else .838,.161,"#383d51","upright")
    def radius_front(f,u,y,a,deep,closed,tint):
        # Front roundovers are polygon strips with constant rail thickness.
        rad=min(.604,.312*a,.69*deep)
        last=deep-rad
        f(u,y,last/2-.022,a,.171,last+.044,WHITE,"slab")
        for side in (-1,1):
            f(u+side*(a-.09)/2,y+.151,last/2,.09,.948,last,tint,"parapet")
            if closed:
                f(u+side*(a-.119)/2,y+1.092,last/2,.119,1.88,last,WHITE,"return")
        pts=[]
        for side in (-1,1):
            for j in range(5):
                theta=math.pi*(j if side<0 else 4-j)/8
                cos=side*math.cos(theta)
                sin=math.sin(theta)
                pts.append((side*(a*.5-rad)+rad*cos,last+rad*sin,cos,sin))
        for p,q in zip(pts,pts[1:]):
            def pt(v,h,t=0):
                return f.point(u+v[0]-t*v[2],y+h,v[1]-t*v[3])
            # Fan interior at centre of the chord.
            for height,reverse in [(0,True),(.17,False)]:
                A=f.point(u,y+height,last)
                B,C=pt(p,height),pt(q,height)
                for v in ((A,C,B) if reverse else (A,B,C)):mesh["xyz"].extend(v)
                mesh["colors"].append(WHITE)
            for bottom,top,cl in [(0,.18,STONE),(.18,1.02,tint),(1.02,1.095,IRON)]:
                quad(pt(p,bottom),pt(q,bottom),pt(q,top),pt(p,top),cl)
                quad(pt(q,bottom,.086),pt(p,bottom,.086),pt(p,top,.086),pt(q,top,.086),cl)
            quad(pt(p,1.095),pt(q,1.095),pt(q,1.095,.086),pt(p,1.095,.086),IRON)
            if closed:
                quad(pt(p,1.095),pt(q,1.095),pt(q,P),pt(p,P),WHITE)
        if closed:
            pane(f,u,y+1.188,a-2*rad-.081,1.579,deep-.084)
            f(u,y+1.15,deep+.033,.065,1.714,.053,WHITE,"mullion")
    def condenser(f,u,y,size=.91):
        f(u,y,.157,size,.536,.375,"#dbd9cc","condenser")
        f(u-size*.112,y+.051,.35,size*.618,.437,.046,IRON,"grille")
        for j in range(7):
            f(u-size*.112,y+.082+j*.057,.383,size*.618,.017,.025,STONE,"grille")
        for s in (-1,1):
            f(u+s*size*.34,y-.051,.163,.067,.068,.37,IRON,"bracket")
    def terrace(f,u,y,a,deep,rounded,closed,tint):
        a=min(3.76,a)
        if rounded and stage>=5:
            radius_front(f,u,y,a,deep,closed,tint)
            return
        f(u,y,.5*deep-.043,a,.186,deep+.086,WHITE,"slab")
        f(u,y+.169,deep-.058,a,.92,.116,tint,"parapet")
        for s in (-1,1):
            f(u+s*(a-.106)*.5,y+.163,deep*.5,.106,.93,deep,tint,"parapet")
        if closed:
            f(u,y+1.062,deep*.5,a,1.881,deep,WHITE,"enclosure")
            pane(f,u,y+1.16,a-.225,1.613,deep-.062)
            if stage>=5:f(u,y+1.103,deep+.08,.086,1.789,.049,WHITE,"mullion")
        else:
            f(u,y+1.082,deep-.055,a,.077,.139,IRON,"rail")
    def face_local(f,t):
        return lambda u,y,z,*args:f(u,y,z+t,*args)
    def facade(f,a,L,sign,i,link,low=0):
        art=number in (P28,P30)
        grid=number in (E19,W19)
        slab=number==V14
        units=max(1,round(a/(23.4 if art else 24.9)))
        step=a/units
        for g in range(units):
            center=(g+.5-units*.5)*step
            has_core=art and not link and sign>0 and step>11
            if has_core:shaft(f,center,step,L*P)
            # Specialised pier layout per address. The centre at 28/30 remains
            # clear for the glazed stair shaft from plinth to roof.
            if stage>=5 and link:
                f(center,0,.033,step,L*P,.132,"#9d9993","portal")
                width=min(8.42,step*.637)
                frame=face_local(f,.103)
                glazing(frame,center,0,width*.638,2.611,IRON,GLASS,True,3,.773)
                glazing(frame,center,2.898,width,2.827,IRON,GLASS,bars=5,split=.474)
                for k in range(13):
                    v=(k-6)/6.5
                    f(center+v*width/2,5.699,.453,width/13-.028,1.669*(1-v*v)**.5,.327,GLASS,"pane","clear")
                continue
            if stage>=5 and slab:
                f(center,0,.05,step,1.191,.146,"#8a9483","plinth")
                f(center,0,.129,step*.142,L*P,.303,"#e2e8de","stair")
                entry=face_local(f,.286)
                glazing(entry,center,0,min(2.26,step*.126),2.544,WHITE,IRON,True,1,.777)
                f(center,2.58,.623,min(3.312,step*.155),.138,1.327,WHITE,"canopy")
                for j in range(1,L):
                    glazing(entry,center,j*P+.04,step*.128,2.422,WHITE,GLASS,bars=2)
            if stage>=5 and grid:
                f(center,P-.069,.212,step,P+.118,.514,"#b7b6ac" if number==E19 else "#c9c9c2","podium")
                columns=max(1,round(step/4.86))
                for jj in range(columns):
                    v=center+step*((jj+.5)/columns-.5)
                    glazing(f,v,.025,step/columns*.803,2.806,IRON,"#40474b",jj==columns//2,3,.742)
                    glazing(face_local(f,.462),v,P+1.045,step/columns*.908,1.657,IRON,GLASS,bars=2,split=0)
                    f(v-step/columns*.44,0,.266,.365,P,.641,STONE,"column")
                if step>11:
                    for side in (-1,1):
                        f(center+side*.119*step,2*P,.263,min(.398,.016*step),(L-3)*P,.659,color,"pier")
                        f(center+side*.277*step,2*P,.095,.267,(L-3)*P,.246,WHITE,"reveal")
            if link:
                count=max(3,round(step/3.2))
                rhythm=[((k+.5)/count-.5,.82/count,0) for k in range(count)]
            elif has_core:
                rhythm=[(s*pos,size,bal) for s in (-1,1) for pos,size,bal in
                        ((.189,.127,1),(.291,.055,0),(.396,.094,0))]
            elif slab:
                rhythm=[(0,.134,0)]+[(s*pos,size,bal) for s in (-1,1) for pos,size,bal in
                        ((.144,.109,0),(.295,.135,1),(.427,.101,0))]
            elif grid and step>14:
                rhythm=[(s*pos,size,bal) for s in (-1,1) for pos,size,bal in
                        ((.059,.064,0),(.193,.129,0),(.359,.126,1))]
            else:
                count=max(1,round(step/3.08))
                rhythm=[((k+.5)/count-.5,.662/count,k%4==1) for k in range(count)]
            plane=f
            for k,(ratio,q,bal) in enumerate(rhythm):
                u=center+ratio*step
                size=q*step
                for j in range(low,L):
                    f=plane
                    y=j*P
                    if stage==9 and grid and 2<=j<L-(2 if sign<0 else 1):
                        # Step entire bays, including glazing, shades and fittings.
                        # The outer stacks carry the projecting attic apartments.
                        east=number==E19
                        bay=(i*3+g+k+(2 if east else 0))%5
                        upper=j>=L-3
                        offset=(.08,.44,.77,.24,.53)[bay]
                        if upper:offset+=(.38,-.16,.22,.52,-.21)[bay]
                        if bal:offset*=.35
                        offset=max(.045,offset)
                        length=min(size+.27,size*1.14)
                        plane(u,y,offset/2-.022,length,P,offset+.056,
                              ("#c1aa89","#ddceae","#b9a489","#d5c3a9","#e1cfb4")[bay],"oriel")
                        f=face_local(plane,offset)
                        if upper or j==2:
                            plane(u,y-.065,offset/2,length+.11,.188,offset+.31,WHITE,"oriel sill")
                        if upper and not bal:
                            f(u,y+P-.25,.185,length+.12,.188,.49,cap,"upper brow")
                            for side in (-1,1):
                                f(u+side*(length-.088)/2,y,.098,.09,P,.234,WHITE,"upper jamb")
                    if stage>=5:
                        if grid and j<2:continue
                        if slab:
                            if not ratio:continue
                            if j==L-1 and bal:
                                y+=1.217
                                glazing(f,u,y+.13,min(size,2.38),1.127,WHITE,GLASS,bars=1,split=0)
                                continue
                            if j==0:
                                pane(f,u,.221,size*.784,.542,.114)
                            y+=1.143 if j<L-1 else .166
                        if art and j<2:
                            door=j==0 and k==1
                            if door and sign>0 and number==P30:
                                f(u,2.724,.591,size+.496,.186,1.277,"#3d5148","awning")
                            glazing(f,u,y+(.014 if door else .251),size,2.702 if door else 2.441,IRON,"#454d53",door,int(size>1.4),.68)
                            continue
                        if changes and not bal and j>=2 and j<L-1 and (k*5+j*7+g+i)%17<changes:
                            condenser(f,u,y+.118,min(.8,size*.811))
                    if stage>=4 and grid and (j==L-1 or (j==L-2 and sign<0)):
                        if j==L-2:pane(f,u,y+.77,size,1.398)
                        continue
                    terrace_here=bal and j>=(0 if slab else 2) and (j<L-1 or number==P30)
                    enclosed=changes>0 and (i*3+j*5+g*7+k*9+sign+number)%13<2*changes
                    if terrace_here:
                        run=(1.03+.19*((i+g+k)%3)+(.16 if j>=L-3 else 0)) if stage==9 and grid else 1.26 if art else 1.029
                        terrace(f,u,y,size+min(.24,size*.087),run,art,enclosed,
                                "#9dae88" if slab else WHITE)
                        if not enclosed:pane(f,u,y+.263,min(3.2,size*.827),2.235)
                    elif j<2 and not slab:
                        pane(f,u,y+.264,size,2.38)
                    elif stage>=5 and (grid or slab):
                        limit=min(3.273,size)
                        glazing(f,u,y+.675,limit,1.484,WHITE,"#7e888c",bars=2 if size>2 else 1,split=0)
                        if changes and (j*7+k*2+i)%11<changes:
                            f(u,y+1.323,.156,limit,.828,.087,"#ddd9c9","shutter")
                    elif size>1.8 and art and not link:
                        for v in (-1,1):pane(f,u+v*size*.265,y+.819,.378*size,1.43)
                    else:
                        pane(f,u,y+.78,min(3.2,size),1.494)
            f=plane
    h=n*P
    color={P28:"#c4a982",P30:"#bf9d72",E19:"#cfbfa7",W19:"#d3c4a9",V14:"#b0c499"}[number]
    cap={P28:"#833f32",P30:"#82675a",E19:"#714a43",W19:"#877466",V14:"#636365"}[number]
    if stage>=2:
        # x interval and rear/front planes in the native survey frame.
        # Each span has its own exterior face intervals. Interior joints stay blind.
        if number==P28:
            spans=[(-56,-9,-7.8,7.6),(-9,10,-7.8,7.6),(10,57.4,-7.8,7.6)]
        elif number==P30:
            spans=[(-25.9,-10.9,-18.2,6.2),(-10.9,11,1.1,16.8),(11,32.1,-6.8,9.9)]
        elif number==E19:
            spans=[(-63.5,-51.5,6.3,22.4),(-51.5,-44,-11,22.4),(-44,-32.6,-11,12.7),
                   (-32.6,-25.7,-11,7.1),(-25.7,-14.6,-17.8,7.1),(-14.6,-4,-17.8,17.2),(-4,8,-17.8,17.2),(8,36.5,-17.8,17.2),(36.5,55.4,-17.8,8.7)]
        elif number==W19:
            spans=[(-37.5,-27.5,-15,8.4),(-27.5,-14.5,-15,17.3),(-14.5,11,-15,17.3),(11,24.6,-15,17.3),(24.6,34.1,-15,7.8),(34.1,39.6,-15,2.3)]
        else:
            C=max(1,round(w/21.45))
            spans=[((k/C-.5)*W,((k+1)/C-.5)*W,-6.7,6.4 if k%2 else 6.7) for k in range(C)]
        sx,sz=w/W,d/D
        for i,(l,r,B,F) in enumerate(spans):
            a,x,z,b=(r-l)*sx,(r+l)*sx/2,(F+B)*sz/2,(F-B)*sz
            link=number==P28 and i==1
            L=2 if link else n
            H=L*P
            court=(number==E19 and i in (6,7)) or (number==W19 and i==2)
            wall=STONE if link else "#d7dfcd" if number==V14 and i%2 else color
            if court:
                box(x,0,z,a,P*2,b,STONE)
                back=(-7.4 if number==E19 and i==6 else .7)*sz
                box(x,2*P,(F*sz+back)/2,a,H-2*P,F*sz-back,wall)
                box(x,2*P,(B*sz+back)/2,a,.15,back-B*sz,STONE,"roof")
                z=(F*sz+back)/2
                b=F*sz-back
            else:
                box(x,0,z,a,H,b,wall)
            if stage<4:
                box(x,H,z,a,.183,b+.361,cap,"roof")
            elif link:
                fold(x,z,a,H,b+.72,cap,min(3.66,a*.217),True)
            elif number in (P28,P30):
                units=max(1,round(a/23.4))
                step=a/units
                for unit in range(units):
                    X=x+(unit+.5-units*.5)*step
                    slope=min(step,b)*.156
                    hip(X,z,step,H,b+.613,slope,"#6f6865" if number==P30 else "#916e63")
                    if step>11:
                        r=min(1.386,step*.122)
                        fold(X,z+.379*b+.42,3.55*r,H+r,b*.339+.97,cap,1.31,True)
                        box(X,H,z+.379*b+.42 if stage<5 else z+.25*b+.27,3.12*r,r,b*.339+.915 if stage<5 else b*.5+.533,WHITE,"stair head")
                    if number==P28:
                        fold(X,z-b*.365,step*.202,H,b*.423,cap,1.707,True)
                if number==P30 and not i:
                    fold(x-a*.394,z,a*.394,H+1.388,4.87,cap,1.34)
                    box(x-a*.394 if stage<5 else x-a*.265,H,z,a*.387,1.404,4.35,WHITE,"stair head")
            elif number==V14:
                roof=("#969089","#c4c0af","#995f51","#87857c")[i%4]
                fold(x,z,a,H,b+.458,roof,.925)
                box(x,H,z,a*.157,1.211,b*.157,"#c7c5b8","vent")
                box(x,H+1.205,z,a*.157+.121,.118,b*.157+.121,IRON,"flashing")
            else:
                # Shallow rear slopes break into a standing front roof band.
                if stage==9 and i%3!=1:
                    pitch=.51+min(1.26,b*(.047 if number==W19 else .053))
                    hip(x,z,a,H+.11,b+.446,pitch,"#a09785" if number==W19 else "#835d52")
                    box(x,H+.018,z,a,.248,b+.446,cap,"attic plate")
                    # Exhaust clusters at paired service risers, anchored below the pitch.
                    for side in (-1,1):
                        X=x+side*a*.267
                        Z=z+(.142 if i%2 else -.175)*b
                        box(X,H-.08,Z,1.04,pitch+.23,.68,STONE,"chimney base")
                        for k in (-1,1):
                            ht=.54 if k==side else .31
                            box(X+k*.247,H+pitch+.12,Z,.32,ht,.38,IRON,"flue")
                            box(X+k*.247,H+pitch+.09+ht,Z,.427,.094,.502,WHITE,"vent cover")
                else:
                    fold(x,z,a,H,b+.446,cap,.263+min(1.432,b*.042))
                qty=max(1,round(a/8))
                for k in range(qty):
                    X=x+(k+.5-qty*.5)*a/qty
                    if k%2==0:
                        box(X,H-.14,z+.38*b,a/qty,.639,b*.272,cap,"step")
                    if (k+i)%2==0:
                        box(X,H,z,.673,2.053,.791,STONE,"vent")
                        box(X,H+2.031,z,.766,.153,.906,IRON,"cap")
                for sign in (-1,1):
                    f=face(x,z+sign*b/2,0,sign)
                    for k in range(qty):
                        u=(k+.5-qty*.5)*a/qty
                        t=.95 if k%2==0 else .233
                        bottom=H-2.684 if k%2==0 else H-1.742
                        f(u,bottom,t/2-.022,a/qty,H-bottom+.217,t+.062,cap,"mansard")
                        if sign<0 and k%2==0:
                            f(u,H-5.725,.313,a/qty,3.112,.711,cap,"step")
                            for side in (-1,1):
                                pane(f,u+side*a/qty*.213,H-5.001,a/qty*.31,1.494,.608)
                        glazing(face(x,z+sign*(b/2+t),0,sign),u,H-1.488,min(3.12,a/qty*.514),1.01,IRON,GLASS,bars=2,split=0)

            for sign in (-1,1):
                f=face(x,z+sign*b/2,0,sign)
                if a<1.6:continue
                if stage>=5 and sign>0 and number in (E19,W19):
                    first=5 if number==E19 else 1
                    if i in (first,first+1,first+2):
                        if i!=first:continue
                        start=spans[first][0]*sx
                        end=spans[first+2][1]*sx
                        center=(start+end)/2
                        length=end-start
                        units=max(2,round(length/25.8))
                        step=length/units
                        recess=min(3.41,step*.137)
                        for k in range(units):
                            X=center+(k+.5-units*.5)*step
                            reach=2.073 if number==E19 else 1.693
                            Z=F*sz
                            box(X,P,Z+reach/2-.022,step-recess,H-P,reach+.067,wall)
                            box(X,0,Z+reach*.197,step-recess,P,reach*.423,STONE)
                            box(X,H-P,Z+reach/2,step-recess,P+.158,reach+.422,cap,"crown")
                            box(X,H,Z+reach/2,step-recess,.198,reach+.424,cap,"eave")
                            for side in (-1,1):
                                u=side*step*.217
                                pane(face(X,Z+reach+.206,0,1),u,H-1.566,step*.172,1.224)
                            facade(face(X,Z+reach,0,1),step-recess,L,sign,i+k,link)
                            # Recessed entrance glass continues to the outboard columns.
                            box(X,0,Z+reach*.677,step-recess,P,reach*.644,"#494e4e","lobby")
                            if k:
                                g=face(X-step/2,Z,0,1)
                                for j in range(L):
                                    glazing(g,0,j*P+.052,recess*.79,2.507,IRON,GLASS,not j,1)
                        continue
                if stage>=3:
                    facade(f,a,L,sign,i,link,2 if court and sign<0 else 0)
                    continue
                count=max(1,round(a/3.03))
                for j in range(L):
                    if court and sign<0 and j<2:continue
                    for k in range(count):
                        u=(k+.5-count/2)*a/count
                        pane(f,u,j*P+.72,a/count*.652,1.66)
            for sign in (-1,1):
                if sign<0 and i or sign>0 and i<len(spans)-1:
                    if stage>=5 and number in (W19,E19,P30):
                        neighbor=spans[i+sign]
                        # Exposed shoulders are kept clear near the adjacent wing.
                        near=neighbor[3]*sz
                        exposed=F*sz-near
                        if exposed>5.35:
                            X=x+sign*a/2
                            mid=near+exposed*.558
                            u=face(X,mid,sign,0)
                            cnt=max(1,int((exposed-2.42)/3.41))
                            pitch=(exposed-2.42)/cnt
                            for q in range(cnt):
                                loc=(q+.5-cnt*.5)*pitch
                                if number in (W19,E19):
                                    glazing(u,loc,.023,pitch*.802,2.786,IRON,GLASS,False,2,.743)
                                    u(loc,P,.092,pitch,P,.236,"#c9c8c0","podium")
                                    glazing(face(X+sign*.2,mid,sign,0),loc,P+.834,pitch*.792,1.66,IRON,GLASS,bars=2)
                                for floor in range(2,L-1):
                                    pane(u,loc,floor*P+.964,min(1.184,pitch*.422),1.376)
                            u(0,H-2.181,.097,exposed*.901,2.247,.257,cap,"return")
                    continue
                f=face(x+sign*a/2,z,sign,0)
                if stage>=3 and number==V14:
                    for j in range(L):
                        pane(f,b*.18,j*P+.78,1.8,1.524)
                        pane(f,-b*.051,j*P+1.558,.368,.412)
                    continue
                if stage>=3 and number==P30:
                    if sign<0:
                        facade(f,b,L,1,i,False)
                    else:
                        f(0,0,.224,b*.28,H,.516,WHITE,"stair")
                        for j in range(L):pane(f,0,j*P+.794,1.039,1.257,.458)
                    continue
                count=max(1,round(b/3.25))
                for j in range(L):
                    for k in range(count):
                        u=(k+.5-count/2)*b/count
                        pane(f,u,j*P+.76,b/count*.57,1.58)
        return finalize()
    box(0,0,0,w,h,d,color)
    box(0,h,0,w+.25,.22,d+.25,cap,"roof")
    for nx,nz,size in [(0,1,w),(0,-1,w),(1,0,d),(-1,0,d)]:
        f=face(nx*w/2,nz*d/2,nx,nz)
        count=max(2,round(size/3))
        for i in range(count):
            u=(i+.5-count/2)*size/count
            for j in range(n):
                y=P*j
                pane(f,u,y+.75,size/count*.71,1.66)
    return rows
