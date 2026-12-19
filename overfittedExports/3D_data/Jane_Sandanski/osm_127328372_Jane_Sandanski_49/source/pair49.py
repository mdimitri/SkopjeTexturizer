"""Jane Sandanski 49. Local +Z boulevard. Metres."""
import math


def build(width=None,depth=None,levels=None,changes=2,stage=5):
    w,d,n=width or 18.1,depth or 24.3,levels or 11
    if not (16<=w<=48 and 18<=d<=40 and 5<=n<=25 and 0<=changes<=4 and stage in (2,3,4,5)):
        raise ValueError("outside Jane Sandanski 49 recipe limits")
    rows=[]
    mesh=dict(xyz=[],colors=[])
    warm,stone,green,trim,cream="#e9e5d7","#c1beb2","#a4b689","#52675b","#f1eee0"
    pitch=2.86
    h=3.28+(n-1)*pitch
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
        if stage>=3:
            f(u,y,t+.173,.061,b,.043,cream,"mullion")
            f(u,y-.124,t+.133,a+.23,.079,.31,stone,"sill")
    def shed(l,r,a,b,H,left,right,paint):
        A,B,C,D=(l,H,a),(r,H,a),(r,H,b),(l,H,b)
        E,F,G,J=(l,H+left,a),(r,H+right,a),(r,H+right,b),(l,H+left,b)
        quad(E,J,G,F,paint)
        quad(A,B,C,D,stone)
        for pts in ((A,E,F,B),(D,C,G,J),(A,D,J,E),(B,F,G,C)):
            quad(*pts,warm)
        for z in (a,b):
            box((l+r)/2,H+(left+right)/2-.185,z,math.hypot(r-l,right-left)+.1,.23,.17,
                trim,"verge","alloy",math.atan2(right-left,r-l))
    count=max(1,round(w/20))
    span=w/count
    gap=min(2.4,span*.123)
    wing=(span-gap)/2
    for m in range(count):
        cx=span*(m+.5-count/2)
        box(cx,0,0,gap,h,d*.55,trim,"link")
        for sign in (-1,1):
            f=face(cx,sign*d*.275,0,sign)
            for i in range(n):
                y=i*pitch+.38
                pane(f,0,y+.32,gap-.27,2.1)
                f(0,y,.7,gap,.16,1.42,stone,"landing")
                f(0,y+1.14,1.36,gap,.076,.085,trim,"rail")
                if stage==5:
                    for p in range(-5,6):
                        f(p*gap/11,y+.16,1.36,.042,.98,.05,trim,"guard")
            x=cx+sign*(wing+gap)/2
            front=d*(.49 if sign<0 else .474)
            back=-d*(.425 if sign<0 else .50)
            split=d*(.021 if sign<0 else .074)
            for s,z,H in ((1,front,h),(-1,back,h-.29)):
                a,b=sorted((split,z))
                box(x,0,(a+b)/2,wing,H,b-a,warm,"wing")
                l,r=x-wing/2,x+wing/2
                if s==1 and sign<0:
                    shed(l-.25,r+.11,a,b+.44,H,.22,1.77,"#93897e")
                elif s==1:
                    if stage==5:
                        # Fold back the roof behind the projecting pair of dormers.
                        lo,hi=a,b+.53
                        ridge=a+.37*(b-a)
                        for z0,z1,t0,t1 in ((lo,ridge,.65,1.57),(ridge,hi,1.57,.82)):
                            L,R=l-.23,r+.26
                            A,B=(L,H+t0,z0),(R,H+t0,z0)
                            C,D=(R,H+t1,z1),(L,H+t1,z1)
                            quad(A,D,C,B,"#547962")
                            for P,Q in ((A,B),(B,C),(C,D),(D,A)):
                                if P[2]==Q[2]==ridge:continue
                                quad(P,Q,(Q[0],H,Q[2]),(P[0],H,P[2]),"#627e67")
                            for j in range(1,16):
                                X=L+(R-L)*j/16
                                quad((X,H+t0+.01,z0),(X,H+t1+.01,z1),
                                     (X+.039,H+t1+.01,z1),(X+.039,H+t0+.01,z0),"#88a08a")
                        box(x,H+1.55,ridge,wing+.54,.11,.21,trim,"ridge")
                        box(x,H+.72,hi,wing+.56,.15,.21,trim,"gutter")
                    else:
                        shed(l-.23,r+.26,a,b+.53,H,1.34,1.34,"#567f69")
                    for k in (-1,1):
                        bx=x+k*wing*.211
                        ww=min(1.95,wing*.272)
                        if stage==5:
                            start=a+(b-a)*.82
                            box(bx,H+.16,(start+b+.975)/2,ww,1.28,b+.975-start,trim,"dormer")
                        else:
                            box(bx,H+.16,b+.19,ww,1.28,1.57,trim,"dormer")
                        pane(face(bx,b+.975,0,1),0,H+.39,ww-.28,.87)
                        shed(bx-ww/2-.16,bx,a+(b-a)*.82,b+1.17,H+1.44,.125,.51,trim)
                        shed(bx,bx+ww/2+.16,a+(b-a)*.82,b+1.17,H+1.44,.51,.125,trim)
                else:
                    shed(l-.18,r+.16,a-.26,b,H,.33 if sign<0 else .74,.97 if sign<0 else .29,
                         "#9c9b99" if sign<0 else "#bbb0a0")
                if stage>=4:
                    if stage==5:
                        if s==-1:
                            box(x,H+.31,b-.07,wing+.23,.53,.2,"#918c80","flashing")
                        if sign<0 and s==1:
                            box(l-.19,H+.13,(a+b)/2,.18,.18,b-a+.86,trim,"gutter")
                            box(r+.06,H+1.68,(a+b)/2,.14,.18,b-a+.85,trim,"ridge")
                    if stage==4 and sign>0 and s==1:
                        for q in (-1,1):
                            box(x+q*(wing/2+.24),H+.25,(a+b)/2,.115,1.14,b-a+.86,"#627e67","green fascia")
                        for j in range(13):
                            box(x-wing*.49+j*wing*.98/12,H+1.34,(a+b)/2,.039,.046,b-a,"#759578","roof seam","alloy")
                    for j in range(1+int(s!=sign)):
                        X=x+(.14-j*.23)*wing
                        Z=(a+b)/2+(.18-j*.29)*(b-a)
                        box(X,H,Z,.43,2.1,.48,"#736959","flue")
                        box(X,H+2.10,Z,.62,.095,.64,"#534e47","cowl")
                    if s==1:
                        box(x,H-.10,b+.329,wing+.14,.20,.63,stone,"soffit")
                f=face(x,z,0,s)
                if stage>=4:
                    cuts=sorted(wing*(k*.189-.064*s*sign) for k in (-1,1))
                    for left,right in ((-wing/2,cuts[0]-.845),(cuts[0]+.845,cuts[1]-.845),(cuts[1]+.845,wing/2)):
                        if right>left+.04:
                            f((left+right)/2,.39,.166,right-left,H-.46,.36,warm,"buttress")
                    f(-sign*s*wing*.064,.39,.367,.12,H-.46,.11,"#aaa897","rainwater pipe")
                for k in (-1,1):
                    u=wing*(k*.189-.064*s*sign)
                    f(u,.4,.046,1.67,H-.41,.12,"#d4d1c5","recess")
                    for i in range(n):
                        if stage>=3 and i==0 and s==1 and sign<0:continue
                        y=i*pitch+1.19
                        pane(f,u,y,1.26,t=.122)
                        if stage>=3:
                            f(u,y+1.5,.27,1.48,.21,.23,cream,"shutter box")
                            code=(i*5+k*3+sign+s+1)%11
                            if changes and code<changes*4:
                                drop=(.45,.76,1.35,1.51)[code%4]
                                f(u,y+1.5-drop,.343,1.34,drop,.074,"#d4d3cd","blind")
                            if changes and i and code in (1,5,9):
                                f(u-.21,y-.62,.32,.78,.47,.44,"#c6c7bd","condenser")
                                for j in range(5):f(u-.2,y-.57+j*.082,.562,.47,.033,.039,"#68655e","grille")
            if (sign<0 and m==0) or (sign>0 and m==count-1):
                f=face(sign*w/2,(front+back)/2,sign,0)
                length=front-back
                if stage==2:f(0,.14,.12,length*.342,h-.55,.245,green,"side rib")
                bays=max(6,round(length/3.82))
                cell=length/bays
                for j in range(bays):
                    u=(j+.5-bays/2)*cell
                    if stage>=3:
                        t=.64 if abs(u)<length*.19 else .18
                        f(u,.14,t/2,cell-.01,h-.44,t,green if t>.5 else warm,"side rib")
                        if stage>=4:
                            f(u,h-.34,t/2,cell,.22,t+.63,trim,"eaves")
                            if j%3==1:
                                f(u+cell*(.5 if stage==5 else .462),.14,t+.09,.096,h-.51,.174,trim,"downpipe")
                            if j==bays//2:
                                f(u,0,t+.21,cell-.24,3.04,.46,trim,"portal")
                                pane(f,u,.17,cell-.53,2.48,t+.446)
                                f(u,2.92,t+1.03,cell,.19,2.19,trim,"canopy")
                                f(u,.0,t+.79,cell,.16,1.75,stone,"step")
                                f(u,2.86,t+1.21,.61,.077,.22,"#ffe7bb","light")
                                if stage==5:
                                    for k in (-1,1):
                                        f(u+k*.14,1,t+.673,.042,.56,.11,cream,"handle")
                                        f(u+k*(cell*.5-.11),.16,t+1.02,.16,2.76,1.52,stone,"reveal")
                                    f(u,.0,t+1.95,cell,.085,.58,stone,"step")
                    for i in range(n):
                        y=i*pitch+.38
                        if stage>=3:
                            if stage>=4 and not i and j==bays//2:continue
                            if i and j%3==1:
                                loggia(f,pane,u,y,min(cell-.12,3.23),t,sign,j,i,n,changes,cream,trim,stage)
                            else:pane(f,u,y+.95,1.33,t=t)
                            continue
                        if i and j%3==1:
                            bw=min(cell-.12,3.2)
                            f(u,y,.79,bw,.17,1.58,cream,"slab")
                            pane(f,u,y+.24,bw-.37,2.18,.25)
                            f(u,y+.19,1.5,bw,.86,.12,green,"balcony panel")
                        else:pane(f,u,y+.95,1.39,t=.25)
        box(cx,h,0,gap+2.55,1.62,5.58,stone,"lift room")
        box(cx,h+1.62,0,gap+2.86,.19,5.89,"#958f84","lift cap")
        if stage>=4:
            for q in (-1,1):
                box(cx+q*(gap/2+1.36),h+1.81,0,.14,.15,5.85,trim,"curb")
                box(cx,h+1.81,q*2.88,gap+2.83,.15,.13,trim,"curb")
            box(cx-.68,h+1.8,.65,.64,.73,.68,stone,"fan box")
            box(cx-.68,h+2.53,.65,.79,.087,.83,trim,"fan cover")
    if stage>=3:annex(box,face,w,d,stage)
    else:
        length=min(w*.62,13)
        x=-w/2+length/2-.45
        z=.49*d
        box(x,0,z+2,length,3.17,4.1,"#4c403b","shop")
        box(x,3.17,z+2,length+.4,.25,4.5,"#694d49","shop roof")
        pane(face(x,z+4.05,0,1),0,.76,length-.38,1.92)
    rows.append([0,0,0,1,1,1,warm,"roofMesh",0,0,0,mesh])
    return rows
def loggia(f,pane,u,y,bw,t,sign,j,i,n,changes,cream,trim,stage):
    rail="#435448"
    code=(j*7+i*3+sign)%13
    enclosed=changes and (code<changes*2 or (sign<0 and i==3))
    reach=1.09+.13*((j+sign)%3)
    lip=t+reach
    f(u,y,t+reach*.5,bw,.17,reach+.04,cream,"slab")
    pane(f,u-.51,y+.245,.87,2.14,t)
    pane(f,u+.48,y+.95,.98,1.43,t)
    f(u,y+.17,lip-.056,bw,.24,.125,trim,"fascia")
    if enclosed:
        f(u,y+.41,lip-.06,bw,.48,.12,cream,"infill")
        pane(f,u,y+.96,bw-.18,1.72,lip-.142)
        for k in (-1,1):
            f(u+k*(bw/2-.05),y+.17,t+reach/2,.095,.72,reach,cream,"side closure")
            f(u+k*(bw/2-.05),y+.89,t+reach/2,.095,1.96,reach,"#70818c","pane","clear")
            f(u+k*(bw/2-.05),y+.89,lip-.02,.088,1.94,.09,cream,"post")
        if code%2==0:f(u,y+1.53,lip+.067,bw-.19,1.12,.066,"#d1cfbf","blind")
    else:
        f(u,y+1.12,lip-.04,bw,.072,.077,rail,"rail","alloy")
        for p in range(-5,6):f(u+p*bw/11,y+.41,lip-.046,.036,.71,.041,rail,"picket","alloy")
        for k in (-1,1):
            f(u+k*(bw/2-.057),y+1.12,t+reach/2,.068,.07,reach,rail,"rail","alloy")
            for p in range(5):f(u+k*(bw/2-.057),y+.17,t+reach*(p+.5)/5,.047,.96,.04,rail,"picket","alloy")
        if changes and code%3==0:
            f(u,y+.93,lip+.051,bw*.66,.23,.23,"#8d5843","planter")
    if stage==5:
        if not enclosed and code%4==1:
            f(u,y+.41,lip-.085,bw-.18,.66,.065,"#72846e","screen")
        if changes and not enclosed and code in (2,7):
            f(u,y+2.42,t+.49,bw-.17,.13,.98,"#baac90","shade")
            f(u,y+2.11,t+.96,bw-.17,.33,.06,"#e1d3b6","valance")
        for k in (-1,1):
            f(u+k*(bw/2-.31),y-.145,t+.35,.105,.15,.72,trim,"bracket")
    if i==n-1:
        f(u,y+2.69,t+reach*.5,bw+.13,.167,reach+.26,trim,"hood")


def annex(box,face,w,d,stage):
    span=min(w*.79,15.2)
    x=-w/2+span/2-.36
    z=.49*d
    frame="#393432"
    box(x,0,z+2,span,3.16,4.1,frame,"shop")
    box(x,3.16,z+2,span+.56,.24,4.59,"#704944","shop roof")
    if stage==5:
        for edge in (-1,1):
            box(x,3.39,z+2+edge*2.23,span+.56,.12,.15,frame,"coping")
            box(x+edge*(span/2+.18),3.39,z+2,.16,.12,4.4,frame,"coping")
        box(x-span/2+.81,3.4,z+1,.92,.75,.73,"#bda87c","extractor")
        box(x-span/2+.81,3.66,z+2.24,.57,.36,2.03,"#aba897","duct")
    for f,length,front in [(face(x,z+4.05,0,1),span,True),(face(x-span/2,z+2,-1,0),4.1,False),
                           (face(x+span/2,z+2,1,0),4.1,False)]:
        count=max(3,round(length/1.53))
        cell=length/count
        for j in range(count):
            u=(j+.5-count/2)*cell
            door=front and j==count//2
            sill=.11 if door else .94
            f(u,sill,.059,cell-.079,2.74-sill,.11,"#334347","pane","clear")
            if door:
                f(u,0,.29,cell,.106,.64,"#9f9e94","step")
                f(u-.37,1,.146,.043,.66,.067,"#b5b2a1","handle")
                if stage==5:
                    for i in (-1,1):
                        f(u+i*(cell/2-.13),.11,.22,.072,2.51,.34,"#805c46","jamb")
                        f(u+i*(cell/2-.05),.11,.51,.069,.83,.056,frame,"rail")
                        f(u+i*(cell/2-.05),.94,.34,.069,.069,.45,frame,"rail")
                    f(u,.0,.78,cell,.053,.36,"#9f9e94","step")
            else:f(u,.06,.044,cell,.86,.117,"#946e5b" if front else "#564b47","plinth")
        if stage>=4:
            for j in range(count+1):
                f(length*(j/count-.5),0,.131,.094,3.15,.152,frame,"post")
            f(0,2.48,.126,length,.083,.086,frame,"transom")
            if front:
                for j in range(count):
                    u=(j+.5-count/2)*cell
                    if j==count//2:
                        f(u,2.62,.65,cell-.09,.103,1.42,frame,"shop canopy")
                        f(u,2.55,.65,.65,.07,.17,"#ffe7cc","light")
                        continue
                    for row in range(5):
                        pieces=4 if row%2 else 3
                        for q in range(pieces):
                            col=("#8d634f","#b38775","#865846","#a97964")[(j*3+row+q*7)%4]
                            f(u+cell*((q+.5)/pieces-.5),.091+row*.16,.132,cell/pieces-.023,.14,.064,col,"brick")
        for j in range(3):
            f(0,2.98-.097*j,.103+.146*j,length-.06,.106,.17,"#d3c7ac","awning")
        f(0,2.61,.457,length-.06,.19,.075,"#c9b99a","valance")
