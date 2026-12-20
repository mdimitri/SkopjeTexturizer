"""Capitol 71A. Local X runs southeast, positive Z toward the boulevard."""
import math

def build(width=74,depth=56,levels=8,stage=3,changes=1):
    if not (54<=width<=128 and 44<=depth<=88 and 6<=levels<=15 and stage in (0,1,2,3,4)):
        raise ValueError("Outside reviewed retail envelope")
    rows=[]
    def box(x,y,z,w,h,d,c,tag="panel"):
        assert min(w,h,d)>0,(w,h,d)
        rows.append([round(n,5) for n in (x,y+h/2,z,w,h,d)]+[c,tag,0])
    white,grey,dark,glass,metal="#ecebe4","#b5b9c0","#30353c","#537090","#687983"
    stone=["#dadbdd","#f2f1ef","#b4b8bf","#757a83","#282e38"]
    W,D=width/2,depth/2
    wing=round(width*.255/3.15)*3.15
    inner=W-wing
    front=D-(6.3 if stage else 0)
    rear=-D+(9 if stage else 0)
    high=18.6+3.18*(levels-5)
    def face(x,z,nx,nz):
        def place(u,y,t,w,h,d,c,tag="panel"):
            box(x+u*nz+t*nx,y,z-u*nx+t*nz,w if nz else d,h,d if nz else w,c,tag)
        return place
    def grid(f,width,y,h,n,offset=0,base=.1,balcony=False):
        step=width/n
        for i in range(n):
            x=offset-width/2+(i+.5)*step
            outer=balcony and (i==0 or i==n-1)
            f(x,y,base,step-.07,h,.085,("#7496b6" if stage>=2 and i%3 else glass) if not outer else "#354452","pane")
            f(x-step/2+.03,y,base+.05,.095,h,.16,metal,"mullion")
            f(x,y+h*.68,base+.06,step,.075,.105,dark,"transom")
            if outer:
                f(x,y-.15,.72,step,.17,1.52,white,"slab")
                for j in range(9):
                    f(x+step*(j-4)/9,y,1.4,.035,1,.04,metal,"baluster")
                f(x,y+1,1.4,step,.055,.06,dark,"rail")
    def lower(f,span,offset=0):
        n=max(3,round(span/2.95))
        grid(f,span,0,3.8,n,offset)
        if stage:
            for j in range(12):
                for i in range(n):
                    k=(4 if (i+j//2*2)%4==0 else (i*3+j)%3) if j%2==1 else (i+j)%2
                    f(offset-span/2+(i+.5)*span/n,4+j*.79,.42,span/n-.026,.763,.24,stone[k])
        else:f(offset,4,.2,span,9.5,.2,grey)
        f(offset,13.43,.34,span,.53,.42,dark,"belt")
        grid(f,span,14,4,max(4,round(span/1.82)),offset,.33)
        f(offset,18,.38,span,.6,.54,dark,"belt")
    def upper(f,span,terraces=False):
        n=max(4,round(span/3.06))
        for k in range(levels-5):
            y=18.6+k*3.18
            grid(f,span,y,2.38,n,balcony=terraces and stage)
            f(0,y+2.38,.55,span,.8,1.15,white,"lintel")
            for i in range(1,n):
                f(-span/2+i*span/n,y,.28,.37,2.38,.55,grey if i%3==0 else white,"pier")
        f(0,high,.45,span,.29,1.7,dark,"cap")
    # Stepped lower service run and central gallery.
    if stage:box(0,0,(rear-D)/2,width,8.2,rear+D,grey,"service")
    box(0,0,(front+rear)/2,2*inner,18.55,front-rear,metal,"gallery")
    for sign in (-1,1):
        cx=sign*(W-wing/2)
        inset=1.5 if stage>=3 else 0
        if inset:
            z=(front+rear)/2
            box(cx-sign*inset/2,0,z,wing-inset,high,front-rear,dark,"wing")
            for end in (-1,1):
                box(sign*(W-inset/2),0,z+end*((front-rear)+6.6)/4,inset,high,((front-rear)-6.6)/2,dark,"return")
            box(sign*(W-inset/2),18.6,z,inset,high-18.6,6.6,dark,"header")
        else:
            box(cx,0,(front+rear)/2,wing,high,front-rear,dark,"wing")
        for side,z in [(1,front),(-1,rear)]:
            f=face(cx,z,0,side)
            if side==1:lower(f,wing)
            else:grid(f,wing,8.2,9.9,round(wing/2))
            upper(f,wing,True)
            for s in (-1,1):f(s*(wing/2-.35),0 if side==1 else 8.2,.72,.72,high-(0 if side==1 else 8.2),1.55,white,"frame")
        side=face(sign*W,(front+rear)/2,sign,0)
        length=front-rear
        upper(side,length)
        opening=6.6 if stage else 0
        for s in (-1,1):
            lower(side,(length-opening)/2,s*(length+opening)/4)
            side(s*(length/2-.55),0,.57,.67,high,1.16,white,"frame")
        if opening:
            grid(side,opening,0,18.25,4,base=.1-inset)
            for s in (-1,1):side(s*opening/2,0,.7,.5,18.5,1.48,grey,"return")
            side(0,3.6,1.45-inset/2,opening,.24,3+inset,metal,"canopy")
        upper(face(sign*inner,(front+rear)/2,-sign,0),length)
        box(cx,high,(front+rear)/2,wing+.54,.25,length+.65,grey,"flat roof")
    f=face(0,front,0,1)
    grid(f,2*inner,0,18.43,round(inner*1.1))
    f(0,3.93,1.6,inner*2,.27,3.4,metal,"canopy")
    for s in (-1,1):
        f(s*5,0,.55,.72,18.65,1.2,white,"pier")
        if 0<stage<4:
            x=s*(inner+5.4)/2
            f(x,4.4,.34,inner-6,11.44,.28,"#282834","sign")
            for j,col in enumerate(["#515452","#a52f36","#55535d","#852538","#375095"]):
                f(x,5+j*2,.55,inner-6.55,1.39,.16,col,"sign")
    grid(face(0,rear,0,-1),2*inner,8.2,10,round(inner))
    if stage>=2:
        refine(box,face,grid,changes,inset,W,D,wing,inner,front,rear,high,white,grey,dark,glass,metal)
    if stage==4:
        # Unlettered, segmented glazing in the two deep display wells.
        for sign in (-1,1):
            center=sign*(inner+5.4)/2
            span=inner-6
            count=max(3,round(span/1.65))
            for j in range(3):
                for i in range(count):
                    u=center+span*((i+.5)/count-.5)
                    f(u,4.52+j*3.86,.49,span/count-.054,3.69,.67,
                      ("#464d59","#534c53","#595d62")[(i+j)%3],"display backing")
                    f(u,4.58+j*3.86,.855,span/count-.12,3.54,.08,
                      ("#526981","#435569","#53687a")[(j*2+i)%3],"pane")
                f(center,4.46+j*3.86,.79,span,.17,.42,metal,"display sill")
            f(sign*4.68,4.12,.65,.24,14.4,1.08,"#b65235","portal reveal")
            # Visible edge rails and the structural support for the roof screen.
            box(sign*(W-wing/2),high+.25,front+.23,wing,.13,1.08,metal,"rail foot")
            for j in range(4):
                z=front-2.2-j*1.35
                box(sign*(W-wing*.46),high+.25,z,wing*.61,.12,.17,metal,"roof seam")
        for i in range(8):
            f((i-3.5)*1.06,1.05,.51,.06,.74,.28,white,"door pull")
        for j in range(1,5):
            box(0,18.8,front*j/5,inner*2,.085,.12,"#93979b","deck joint")
    return rows

def refine(box,face,grid,changes,inset,W,D,wing,inner,front,rear,high,white,grey,dark,glass,metal):
    # Commercial plinth, transparent doors, sun screens and framed sign panels.
    f=face(0,front,0,1)
    if inset:
        for i in range(-2,3):
            f(i*1.7,0,1.4,.09,3.76,.13,dark,"entrance")
        for s in [-1,1]:
            for i in range(3):
                x=s*(5.6+(inner-6)*(i+.5)/3)
                f(x,0,1.1,.17,3.85,.26,metal,"post")
            f(s*(W-wing/2),0,.41,wing,.24,.86,metal,"skirt")
        f(0,3.55,1.52,9,.21,3.05,grey,"entry canopy")
        f(0,18.62,1.03,9,.94,.18,"#787564","header")
    for i in range(-4,5):
        f(i*1.06,0,.4,.094,3.8,.15,white,"door frame")
        if i<4:f(i*1.06+.53,0,.36,.95,3.5,.07,"#304d57","pane")
    for j in range(4):
        f(0,4.4+j*3.48,.29,9.3,.12,.17,grey,"transom")
    f(0,18.55,.1,2*inner,1.08,.27,"#689696","screen")
    for i in range(-4,5): f(1.05*i,4,.34,.075,14.55,.18,white,"mullion")
    for s in (-1,1):
        cx=s*(W-wing/2)
        f(s*5,4,.96,.32,13.7,.1,"#b9412a","fin")
        for j in range(3):
            f(s*(inner+5.4)/2,4.6+j*5.8,.7,inner-5.8,.1,.15,grey,"sign rail")
        for j in range(4):
            f(cx-wing/2+(j+.5)*wing/4,0,.58,.34,4.1,.44,dark,"column")
        f(cx,3.48,.72,wing,.52,.23,dark,"fascia")
        side=face(s*W,(front+rear)/2,s,0)
        side(0,17.92,1.05-inset/2,7.44,.67,2.1+inset,dark,"portal")
        for i in range(-2,3):side(i*1.24,3.83,.24-inset,.1,14.1,.22,white,"mullion")
        for j in range(4):side(0,4.2+j*3.42,.24-inset,6.6,.15,.19,grey,"transom")
        for i in (-1,1):
            side(i*3.1,0,1.25-inset/2,.27,18.56,2.72+inset,"#978878","portal cheek")
            side(i*2.7,0,2.66,.15,3.62,.17,dark,"post")
        # Narrow metal cap, top guard and equipment grouped along each wing.
        z=(front+rear)/2
        for sign in (-1,1):
            box(cx+sign*(wing/2-.17),high+.25,z,.34,.46,front-rear,metal,"coping")
            box(cx,high+.25,z+sign*((front-rear)/2-.18),wing,.46,.36,metal,"coping")
        for i in range(13):
            box(cx+(i-6)*wing/12,high+.25,front+.68,.07,.87,.07,metal,"screen post")
        box(cx,high+1.07,front+.68,wing,.075,.09,metal,"rail")
        for j in range(4):
            for i in range(2+(j%2)):
                x=cx-s*(wing*.26-i*2.44)
                p=rear+5+j*3.6
                h=1.07+.33*((j+i)%3)
                box(x,high+.25,p,1.85,h,2.45,"#afa99c","air handler")
                box(x,high+.25+h,p,1.66,.1,2.2,white,"cover")
                for k in (-1,1):box(x,high+.35+h,p+k*.52,.8,.05,.79,dark,"vent")
        box(cx+s*(wing*.28),high+.25,z,1.64,.36,front-rear-6,metal,"duct")
        box(cx,high+.25,z,wing*.62,.34,1.25,grey,"duct")
        if changes:
            for j in range(min(4,changes+1)):
                box(cx+s*(wing*.5+.7),high-2.56,rear+2+j*1.6,.55,.68,1.1,grey,"wall unit")
                for k in (-1,1):
                    box(cx+s*(wing*.5+.45),high-2.67,rear+2+j*1.6+k*.41,1.08,.12,.12,dark,"bracket")
    # Roof ridge glazing and return terrace, keeping access paths beside plant.
    box(0,18.55,(front+rear)/2,2*inner,.25,front-rear,grey,"deck")
    for i in range(3):
        box(0,18.8,-7+2*i,inner*2,.48 if i==1 else .27,1.92,"#506975","skylight")
    n=round(inner*1.34)
    for i in range(n+1):
        box((i/n*2-1)*inner,18.8,-5,.083,.54,6.1,metal,"rib")
    for z in [4,front*.65]:
        box(0,18.8,z,inner*2,.31,.25,metal,"flashing")
    # Service court. The photo shows two rows of panels, a plant terrace
    # and a central loading entrance. Door counts remain an interpretation.
    for f,span in [(face(0,-D,0,-1),W*2)]+[(face(s*W,(rear-D)/2,s,0),D+rear) for s in [-1,1]]:
        n=max(2,round(span/3.3))
        for i in range(n):
            for j in range(4):
                f((i+.5-n/2)*span/n,j*2.04,.12,span/n-.04,2,.22,[white,grey,"#858890"][(i+j*2)%3])
        f(0,8.16,.22,span,.53,.61,dark,"fascia")
        f(0,8.69,.13,span,.96,.17,"#608985","guard")
    back=face(0,-D,0,-1)
    for i in (-1,0,1):
        back(i*11,0,.31,7,4.85,.34,dark,"loading door")
        for j in range(9):back(i*11,.38+j*.5,.53,6.8,.06,.11,metal,"shutter")
        back(i*11,5,1.2,7.7,.33,2.4,white,"canopy")
    for i in range(-2,3):
        box(i*inner*.44,8.2,-D+2,.28,4.9,.28,white,"terrace post")
    box(0,13.1,(rear-D)/2,inner*2,.32,rear+D-1,grey,"terrace canopy")
