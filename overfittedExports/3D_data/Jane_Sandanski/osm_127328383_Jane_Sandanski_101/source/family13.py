"""Paired stair towers, Jane Sandanski 101 and 103. Local positive Z faces northeast."""
import math

PLANS={101:("osm_127328383",24.52,18.98,9,36.2+180),
       103:("osm_127328385",23.77,19.77,9,35.0+180)}
VIEWS={101:[4,6,0],103:[0,4,6]}
FRAME, GLASS, RAIL, DARK = "#f4eddc", "#64717b", "#82827c", "#494848"
PITCH=2.86


def camera(number,v):
    # Map camera headings into local coordinates. The two southwest views
    # at 103 have a small panorama bearing bias against the rooftop.
    _,_,_,_,deg=PLANS[number]
    lat,lon=((41.98560583320688,21.47172299359893) if number==101
             else (41.98504445,21.471510799999997))
    e,n=(v[2]-lon)*82727,(v[1]-lat)*111319
    t=math.radians(deg)
    yaw=float(v[4])
    if number==103 and yaw>325:yaw-=11.4 if yaw<329 else 20
    return [math.cos(t)*e-math.sin(t)*n,2.4,-math.sin(t)*e-math.cos(t)*n,
            yaw-deg,float(v[5]),float(v[6])]


def build(number,width=None,depth=None,levels=None,changes=2,stage=4):
    _,w,d,n,_=PLANS[number]
    w,d,n=w if width is None else width,d if depth is None else depth,n if levels is None else levels
    if not (16<=w<=70 and 14<=d<=45 and 4<=n<=30 and 0<=changes<=4 and stage in range(6)):
        raise ValueError("outside stair tower limits")
    a=number==101
    cream="#e2ccb3" if a else "#ece5d5"
    clay="#a6745f" if a else "#b39780"
    tile="#844540" if a else "#b5b2a1"
    rows=[]
    mesh=dict(xyz=[],colors=[])
    def box(x,y,z,a,b,c,color,tag="wall",finish=None,roll=0,yaw=0):
        assert min(a,b,c)>0,(a,b,c,tag)
        row=[round(v,5) for v in (x,y+b/2,z,a,b,c)]+[color,tag,0,roll,yaw]
        if finish:row.append({"finish":finish})
        rows.append(row)
    def face(x,z,nx,nz):
        def f(u,y,t,a,b,c,col,tag="wall",finish=None):
            box(x+u*nz+t*nx,y,z-u*nx+t*nz,a if nz else c,b,c if nz else a,col,tag,finish)
        return f

    def window(f,u,y,w,h,t=0):
        f(u,y-.04,t+.03,w+.1,h+.08,.11,FRAME,"frame")
        col=GLASS
        if stage==5:
            col=("#526571","#65727b","#818789","#5b6d74")[(round(u*3)+int(y/PITCH)+number)%4]
            f(u,y-.102,t+.11,w+.15,.062,.243,FRAME,"sill")
        f(u,y,t+.107,w,h,.058,col,"pane","clear")
        f(u,y,t+.15,.055,h,.06,FRAME,"mullion")
    # Nine full rows sit over a low partly hidden podium in the survey.
    if stage>=2:n+=1
    count=max(1,round(w/24))
    span=w/count
    # Lower laundries flank each stair unit. Upper floors step in.
    for group in range(count):
        x=span*(group+.5-count/2)
        wing=span*.393
        g=wing*.125
        h=PITCH*n+.24
        z0=d/2-.65
        box(x,0,0,g*2,h,2*(z0-.94),cream,"stair")
        box(x,h,0,g*2+.06,.22,2*(z0-.9),tile,"stair roof")
        if stage>=3:
            box(x,h+.22,-.28,g*1.98,.59,d*.56,cream,"lift room")
            box(x,h+.81,-.28,g*2.08,.12,d*.57,"#96524a" if a else "#918b7f","lift roof")
            if stage>=4:
                for k in (-1,1):
                    box(x+k*g,h+.9,-.28,.13,.105,d*.575,tile,"lift edge")
                    box(x,h+.9,-.28+k*d*.282,g*2,.105,.083,tile,"lift edge")
                for q in range(-2,3):
                    box(x,h+.92,-.28+q*d*.1,g*1.98,.034,.045,tile,"joint")
            for k in (-1,1):
                for i in range(3):
                    box(x,h+.36+.1*i,-.28+k*(d*.28+.034),g,.05,.08,DARK,"vent")
        for s in (-1,1):
            f=face(x,s*(z0-.94),0,s)
            for i in range(n):
                y=PITCH*i+.24
                if not i and stage>=3:
                    width0=min(1.7,2*g-.62) if stage>=4 else min(1.7,g*1.55)
                    window(f,0,y,width0,2.38)
                    for k in (-1,1):
                        f(k*.09,y+.74,.23,.041,.46,.092,FRAME,"handle")
                        if stage>=4:
                            for level in (.77,1.17):
                                f(k*.09,y+level,.171,.039,.037,.108,FRAME,"handle base")
                    f(0,0,.7,g*1.64,.24,1.58,cream,"threshold")
                    f(0,0,1.65,g*1.67,.12,.34,cream,"step")
                    if stage<4:
                        f(0,2.72,.92,g*1.8,.14,1.94,tile,"porch")
                    else:
                        f(0,2.24,.2,width0,.068,.07,FRAME,"fanlight")
                        f(0,2.73,1.11,g*1.93,.14,2.31,tile,"porch")
                        f(0,2.62,2.23,g*1.98,.185,.12,DARK,"rain channel")
                        f(0,2.66,.58,.55,.073,.25,"#fff5ce","light")
                        for k in (-1,1):
                            f(k*(g-.12),0,1.49,.072,2.75,.072,DARK,"frame")
                            f(k*(g-.12),1.16,1.27,.064,.06,.65,DARK,"rail")
                            f(k*(g-.12),1.22,1.18,.15,.41,.13,"#968761","entry phone")
                    continue
                f(0,y,.033,g*1.98,1.02,.08,clay,"spandrel")
                if stage<2:
                    window(f,0,y+1.12,g*.89,1.6)
                else:
                    f(0,y+1.02,.04,g*1.94,1.84,.095,DARK,"stair infill")
                    w0=min(1.,g*.91)
                    f(0,y+1.08,.12,w0,1.76,.08,"#495461","pane","clear")
                    for k in (-1,1):
                        f(k*w0*.49,y+1.04,.17,.086,1.82,.12,FRAME,"jamb")
                    for t in (1.42,2.47):
                        f(0,y+t,.17,w0,.075,.12,FRAME,"transom")
            # Two matching vertical piers around the stair glazing.
            for k in (-1,1):
                f(k*(g-.12),0,.55,.25,h,1.24,cream,"spine")
        for side in (-1,1):
            xx=lambda v:x+side*v
            # Inner room, loggia and lower outer bedroom.
            edges=(g,.451*wing,.709*wing,wing)
            for j,(left,right) in enumerate(zip(edges,edges[1:])):
                b=right-left
                center=xx((left+right)*.5)
                height=h-(PITCH if j==2 and stage else 0)
                recess=1.3 if j==1 and stage else (.48 if j==2 else 0)
                z=z0-recess
                box(center,0,0,b,height,2*z,cream,"wing")
                if stage<3:
                    box(center,height,0,b,.2,2*z0+.76,tile,"cap")
                elif j!=1:
                    cap_right=edges[2] if j==0 else wing+.21
                    for k in (-1,1):
                        split=(.05 if a else .14)*d*side
                        stop=k*(z0+(.67 if j==0 else .12))
                        c=tile if a else ("#ded9c8" if k<0 else "#938b7c")
                        cap(mesh,box,xx(left),xx(cap_right),split,stop,height,
                            .38 if k==1 else .27,c,
                            "#713a33" if a else "#4f6359",j==0)
                        if stage>=4:
                            # Four main fields have different ridge stations. Join at
                            # the raised circulation bar rather than across its head.
                            width1=cap_right-left
                            trim="#733a32" if a else "#4b615b"
                            if k>0:
                                box(xx((left+cap_right)/2),height+.41,split,width1,.19,.19,trim,"ridge")
                            box(xx((left+cap_right)/2),height-.14,stop,width1,.104,.18,trim,"drain")
                            for q in (left+.08,cap_right-.08):
                                box(xx(q),height-.145,stop-k*.31,.11,.14,.67,trim,"eave return")
                            if j==2 and not a and side<0 and k<0:
                                box(xx(cap_right-.045),height-.56,stop*.66,.14,.57,abs(stop)*.66,trim,"green apron")
                                for j0 in range(4):
                                    box(xx(cap_right+.031),height-.56,stop*(.38+j0*.19),.079,.6,.06,FRAME,"apron seam")
                        if j==0:
                            px=xx((left+cap_right)/2)
                            pz=(split+stop)/2
                            if stage>=4:
                                pz=k*d*(.215 if a else .197)
                                box(px,height+.24,pz,1.01,.31,1.02,"#94685a" if a else "#847e74","stack boot")
                            box(px,height+.09,pz,.74,1.12,.8,cream,"stack")
                            box(px,height+1.21,pz,.78,.13,.84,DARK,"louvre")
                            box(px,height+1.34,pz,.9,.085,.96,c,"chimney cap")
                if stage==5 and j==0:
                    # Independent continuous reveal between inner windows and balconies.
                    for k in (-1,1):
                        box(xx(right-.065),.24,k*(z+.206),.141,h-.31,.46,"#eadac0" if a else FRAME,"blade")
                        box(xx(left+.084),.24,k*(z+.092),.14,h-.34,.239,cream,"jamb")
                        box(xx(right-.241),.36,k*(z+.088),.089,h-.49,.18,RAIL,"pipe")
                if stage==5 and j==2:
                    for k in (-1,1):
                        box(xx(wing-.13),0,k*z,.205,height,.399,cream,"edge rib")
                        if not a:
                            box(center,height-.55,k*(z+.145),b,.59,.35,"#4f695c","fascia")
                            for q in range(-2,3):
                                box(center+q*b*.195,height-.57,k*(z+.32),.041,.61,.082,FRAME,"seam")
                    if not a:
                        box(xx(wing+.05),height-.53,0,.147,.55,2*z,"#566e62","apron")
                for s in (-1,1):
                    f=face(center,s*z,0,s)
                    for i in range(n-int(height<h)):
                        y=i*PITCH+.24
                        if stage and j==1:
                            if stage>=3 and i==0:
                                if stage>=4 and side>0:
                                    window(f,0,y,b*.78,2.35)
                                    f(0,0,.81,b-.08,.24,1.7,cream,"landing")
                                    f(0,0,1.82,b-.08,.125,.32,cream,"step")
                                    for k in (-1,1):
                                        f(k*.098,y+.83,.216,.038,.52,.057,DARK,"handle")
                                        for level in (.85,1.3):
                                            f(k*.098,y+level,.168,.034,.037,.104,DARK,"handle base")
                                else:
                                    window(f,0,y+.61,b*.79,1.67)
                                f(0,y+2.49,.97,b,.15,2.1,tile if stage<4 or side<0 else "#bbb39e","ground canopy")
                                if stage>=4:
                                    f(0,y+2.37,2.,b,.16,.098,DARK,"drip")
                                    for q in range(-2,3):
                                        f(q*b*.19,y+2.62,1.,.04,.067,2.06,RAIL,"seam")
                                for k in (-1,1):
                                    f(k*(b/2-.14),0,1.83,.098,y+2.49,.098,"#885845","support")
                                continue
                            if stage>=2:
                                f(side*s*(b*.5-.07),y,.7,.14,PITCH,1.53,cream,"loggia return")
                                if stage>=3:
                                    f(0,y+.15,.04,b-.16,PITCH-.15,.09,"#8b7b68","loggia lining")
                                f(0,y,.7,b,.15,1.47,cream,"slab")
                                enclosed=i==n-1 or (i>0 and changes and
                                    ((i in (2,6) if side<0 else i==5)
                                     if a and s==1 else (i*3+s+side+group)%11<changes))
                                if stage>=4 and a and s==1 and i<n-1:
                                    enclosed=changes and (i in (2,6) if side<0 else i==6)
                                if enclosed:
                                    f(0,y+.15,.67,b,PITCH-.15,1.34,cream,"bay")
                                    if stage==5:
                                        f(0,y+.26,1.359,b-.15,.72,.093,"#c9b9a6" if a else "#d2cabc","infill")
                                        if i==n-1:
                                            f(0,y+1.965,1.48,b*.755,.062,.076,FRAME,"transom")
                                    if stage>=4 and a and s>0 and side<0 and i==6:
                                        window(f,0,y+1.34,b*.48,.86,1.34)
                                    else:
                                        window(f,0,y+1.16,b*.76,1.37,1.34)
                                        if stage>=4 and changes and i<n-1:
                                            if a and side<0 and s==1 and i==2:
                                                f(0,y+1.16,1.54,b*.75,1.37,.07,"#435952","shade")
                                            else:
                                                for q in range(-4,5):
                                                    f(q*b*.082,y+1.16,1.54,b*.051,1.37,.061,"#b6ad98","curtain")
                                elif stage>=4:
                                    balcony(f,window,b,y,i,side,s,a,changes,cream)
                                    if stage==5:
                                        for q in (-1,1):
                                            f(q*b*.344,y+.24,.129,.072,2.31,.134,FRAME,"jamb")
                                        if a and side==1 and s>0 and i in (3,7):
                                            f(0,y+.32,1.4,b-.24,.606,.065,"#97968b","panel")
                                        if changes and (i+side+s+number)%6==1:
                                            f(0,y+.952,1.421,b*.57,.203,.262,"#9d7058","planter")
                                else:
                                    window(f,0,y+.18,b*.72,2.23)
                                    f(0,y+.17,1.34,b-.12,.78,.067,cream if i%3==1 else "#bdc0b9","guard")
                                    for k in (-1,0,1):
                                        f(k*(b/2-.13),y+.14,1.41,.044,1.04,.05,DARK,"post")
                                    f(0,y+1.14,1.41,b,.054,.072,DARK,"handrail")
                                continue
                            window(f,0,y+.19,b*.76,2.22)
                            f(0,y,.68,b,.15,1.4,cream,"slab")
                            f(0,y+.15,1.31,b,.92,.11,FRAME,"parapet")
                        else:
                            f(0,y,.03,b*.59,1.29,.08,clay,"infill")
                            window(f,0,y+1.36,b*.54,1.38)
                            if stage>=2:
                                f(0,y+2.67,.17,b*.59,.15,.13,FRAME,"roller box")
                                if changes and (i*7+s+j+side+group)%13<changes:
                                    f(0,y+1.72,.17,b*.55,.98,.12,"#cfc9bb","blind")
                                add_ac=(i*3+side+s+group)%10<changes*2
                                if stage>=4 and a and s==1 and changes==2:
                                    add_ac=i in ((1,3,4,5,7,8) if side<0 else (3,6))
                                if j==0 and changes and add_ac:
                                    u=side*s*(b*.5-.42)
                                    if stage>=4:
                                        for q in (-1,1):
                                            f(u+q*.244,y+.385,.24,.064,.082,.46,DARK,"bracket")
                                        f(u,y+.49,.02,.72,.4,.04,FRAME,"mount")
                                    f(u,y+.45,.24,.71,.51,.47,FRAME,"condenser")
                                    for k in range(5):
                                        f(u,y+.52+.075*k,.48,.56,.035,.02,RAIL,"grille")
                                if j==0:
                                    f(side*s*(b*.5-.1),y,.17,.11,PITCH,.27,FRAME,"rib")
            # Side wall and single-storey extension.
            f=face(xx(wing),0,side,0)
            if stage>=2:
                side_count=max(1,round(d/19))
                for q in range(side_count):
                    u=(q+.5-side_count*.5)*d/side_count
                    for i in range(1,n-1):
                        y=i*PITCH+.24
                        f(u,y,.57,2.98,.17,1.18,cream,"service slab")
                        window(f,u,y+.21,1.64,2.2)
                        for k in (-1,1):
                            f(u+k*1.42,y,.57,.17,PITCH,1.16,cream,"service return")
                        if stage>=4 and not a and i>=n-3:
                            for q in range(4):
                                f(u,y+.3+q*.195,1.14,2.7,.079,.09,FRAME,"service rail")
                            for q in range(-2,3):
                                f(u+q*.55,y+.166,1.13,.052,.86,.06,RAIL,"stanchion")
                            if changes and side<0 and i==n-2:
                                for t in (-.98,-.28):
                                    f(u+t,y+.16,1.21,.06,2.7,.073,DARK,"shade guide")
                                for q in range(6):
                                    f(u-.63,y+.32+q*.317,1.206,.98,.088,.076,"#b89868","slatted shade")
                        else:
                            f(u,y+.18,1.1,2.67,.81,.1,cream,"guard")
                        f(u,y+1.,1.1,2.68,.068,.12,DARK,"handrail")
                    f(u,h-PITCH,.7,3.2,.2,1.52,tile,"service roof")
            for u in ((-d*.33,0,d*.33) if stage>=2 and side_count>1 else (-d*.22,d*.22)):
                for i in range(1,n-1):
                    window(f,u,i*PITCH+1.32,.82,1.45)
                    if stage>=2:
                        f(u,i*PITCH+.24,.04,.89,1.05,.115,clay,"infill")
            l=span*.5-wing
            box(xx(wing+l*.5),0,0,l,3.04,d*.85,cream,"annex")
            box(xx(wing+l*.5),3.04,0,l,.24,d*.87,"#994f40","annex roof")
            if stage>=3:
                if (group==0 and side==-1) or (group==count-1 and side==1):
                    end=face(xx(span*.5),0,side,0)
                    bays=max(2,round(d/4))
                    for i in range(bays):
                        window(end,(i+.5-bays/2)*d*.82/bays,1.12,1.65,1.34)
                if stage==5:
                    box(xx(wing+l-.08),3.265,0,.128,.116,d*.87,DARK,"coping")
                    for k in (-1,1):
                        box(xx(wing+l*.5),3.26,k*d*.431,l,.12,.128,DARK,"coping")
                        box(xx(wing+l-.105),.07,k*d*.427,.087,2.73,.124,RAIL,"downpipe")
                for k in (-1,1):
                    box(xx(wing+l*.5),2.74,k*d*.439,l,.31,.52,"#994f40","eaves")
            for s in (-1,1):
                window(face(xx(wing+l*.5),s*d*.425,0,s),0,.98,l*.67,1.58)
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,FRAME,"roofMesh",0,0,0,mesh])
    return rows


def cap(mesh,box,x0,x1,z0,z1,h,rise,color,trim,upper):
    lo,hi=sorted((x0,x1))
    w=hi-lo
    e=h+.17
    top=e+rise
    def quad(A,B,C,D,tint):
        for p in (A,B,C,A,C,D):mesh["xyz"].extend(p)
        mesh["colors"].extend([tint,tint])
    a,b=sorted((z0,z1))
    y0,y1=(top,e) if z1>z0 else (e,top)
    A,B,C,D=(lo,y0,a),(lo,y1,b),(hi,y1,b),(hi,y0,a)
    E,F,G,H=(lo,h,a),(lo,h,b),(hi,h,b),(hi,h,a)
    quad(A,B,C,D,color)
    quad(E,H,G,F,trim)
    quad(E,F,B,A,trim)
    quad(H,D,C,G,trim)
    quad(F,G,C,B,trim)
    quad(E,A,D,H,trim)
    box((lo+hi)/2,h-.056,z1,w,.24,.135,trim,"fascia")
    if upper:
        for i in range(1,6):
            x=lo+w*i/6
            quad((x,y0+.018,a),(x,y1+.018,b),(x+.032,y1+.018,b),(x+.032,y0+.018,a),trim)


def balcony(f,window,b,y,i,side,s,a,changes,cream):
    # Recessed doors, sheet panels and fine tubes, all inside the loggia.
    window(f,0,y+.18,b*.72,2.23)
    solid=a and side<0 and s>0 and i==1
    rail="#696967" if a else "#737e78"
    if solid:
        f(0,y+.15,1.34,b-.12,1.,.14,cream,"solid guard")
    else:
        f(0,y+.31,1.34,b-.17,.59,.071,"#bab5a7" if (i+s)%3 else "#dad9cb","screen")
        for q in (-1,0,1):
            f(q*(b/2-.13),y+.14,1.415,.047,1.05,.05,FRAME,"post")
        for dy in (.21,.93,1.14):
            f(0,y+dy,1.41,b,.046,.078,rail,"guard tube")
    if changes and (i+side+2*s)%7<changes:
        f(0,y+2.48,.21,b-.22,.19,.42,FRAME,"roller")
        f(0,y+2.05,.36,b-.24,.44,.06,"#bcb195","blind")
    if changes>=2 and (i+side)%5==0:
        f(0,y+.15,1.,b*.44,.3,.28,"#ab805b","trough")
