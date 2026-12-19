"""The boulevard commercial group. Local +Z faces the boulevard."""
import math
from .frame_blocks import ridge

PLANS={"111":("osm_38004667",54.7,20.9,4,36.98),
       "109A":("osm_38004666",58.8,18.3,4,36.8),
       "113":("osm_38004668",40.2,24.1,3,37.28)}
stone,trim,iron,brick,blue="#b6a997","#e2ddd0","#45413b","#98543e","#386880"

def build(number,width=None,depth=None,levels=None,changes=2,stage=2):
    _,W,D,N,_=PLANS[number]
    w,d,n=width or W,depth or D,levels or N
    if not (32<=w<=95 and 16<=d<=36 and 3<=n<=12 and 0<=changes<=4 and stage in (0,1,2)):
        raise ValueError("outside commercial recipe range")
    rows=[]
    mesh=dict(xyz=[],colors=[])
    def box(x,y,z,a,h,b,col,tag="wall",roll=0,yaw=0):
        assert min(a,h,b)>0,(a,h,b,tag)
        rows.append([round(v,5) for v in (x,y+h/2,z,a,h,b)]+[col,tag,0,roll,yaw])
    def face(x,z,rot):
        co,si=math.cos(rot),math.sin(rot)
        def f(u,y,t,a,h,b,c,tag="wall",angle=0):
            box(x+co*u+si*t,y,z-si*u+co*t,a,h,b,c,tag,0,rot+angle)
        return f
    def glass(f,u,y,t,a,h,col="#60717a",frame=trim):
        f(u,y-.065,t+.04,a+.13,h+.13,.12,frame,"frame")
        f(u,y,t+.11,a,h,.068,col,"pane")
        if stage==2:
            count=math.ceil(a/1.26)
            for i in range(1,count):f(u+a*(i/count-.5),y,t+.17,.061,h,.065,frame,"mullion")
    pitch={"111":4.05,"109A":3.86,"113":3.49}[number]
    h=n*pitch+(.98 if number=="111" else .45)
    color={"111":stone,"109A":"#c7c3b4","113":brick}[number]
    box(0,0,0,w,h,d,color,"body")
    for s in (-1,1):
        for end in (False,True):
            f=face(s*w/2,0,s*math.pi/2) if end else face(0,s*d/2,0 if s==1 else math.pi)
            length=d if end else w
            if not stage:
                cells=round(length/3.6)
                for i in range(cells):
                    for j in range(n):glass(f,length*((i+.5)/cells-.5),j*pitch+1,0,1.98,1.86)
                continue
            if stage==2:
                if number=="111":market(f,length,h,n,s,end,changes)
                elif number=="109A":office(f,length,h,n,s,end,changes,glass)
                else:institute(f,length,h,n,s,end,changes,glass)
                continue
            if number=="111":
                count=3 if end else max(5,2*round(w/17)+1)
                for i in range(count):
                    u=(length-4)*(i/(count-1)-.5)
                    a=3.78 if i in (0,count-1) else 3.28
                    f(u,4,.58,a,h-4,1.24,iron,"glass bay")
                    for j in range(n-1):glass(f,u,4.3+j*pitch,1.2,a-.18,pitch-.15,"#5e6462",iron)
                    f(u,h-.54,.74,a+.42,1.07,1.73,stone,"crown")
                if s<0 and not end:
                    f(0,0,3.38,4.85,h+1.93,6.8,stone,"tower")
                    glass(f,0,.61,6.8,4.31,h+.96,"#56616b",iron)
                cells=round(length/7)
                for i in range(cells):glass(f,length*((i+.5)/cells-.5),1.25,0,length/cells-.48,2.52,"#474e4c",iron)
            elif number=="109A":
                if not end and s==1:
                    a=w*.51
                    f(0,3.56,1.1,a,h-3.1,2.26,blue,"curtain")
                    for j in range(n-1):glass(f,0,3.76+j*pitch,2.23,a-.1,pitch-.15,blue)
                cells=round(length/3.12)
                for j in range(n):
                    for i in range(cells):
                        u=length*((i+.5)/cells-.5)
                        if j and not end and s==1 and abs(u)<w*.26:continue
                        glass(f,u,j*pitch+.83,.02,length/cells-.82,2.24,blue)
            else:
                cells=round(length/5.4)
                a=length/cells
                for j in range(n):
                    f(0,.39+j*pitch,.15,length,.52,.32,trim,"band")
                    for i in range(1,cells-1):
                        u=a*(i+.5-cells/2)
                        glass(f,u,1.23+j*pitch,0,a-.46,1.85,"#555954",iron)
                for i in range(cells+1):f(a*(i-cells/2),0,.22,.33,h,.49,trim,"pier")
            f(0,h-.31,.19,length,.51,.51,trim if number!="111" else stone,"cornice")
    if stage:
        if number=="111":
            box(0,h,0,w,.19,d,"#b8aea5","deck")
            if stage==1:box(0,h+.19,0,w*.35,.72,4.35,"#65686c","roof light")
            else:
                skylight(box,0,h+.2,w*.35,4.35,False)
                for k in (-1,1):
                    box(0,h+.19,k*d/2,w,.47,.21,trim,"parapet")
                    box(k*w/2,h+.19,0,.21,.47,d,trim,"parapet")
                for i in range(5):
                    x=-w*.15+i*1.72
                    box(x,h+.19,d*.32,1.43,.95,1.66,stone,"rooftop plant")
                    box(x,h+1.14,d*.32,1.16,.06,1.16,iron,"fan")
                ramp(box,w,d)

        else:
            ridge(mesh,box,-w/2,w/2,-d/2,d/2,h,1.36 if number=="113" else .92,
                  "#a56054" if number=="113" else "#bdb8ae",color)
            if stage==2:
                if number=="113":
                    skylight(box,w*.067,h+1.07,w*.36,d*.29,True)
                    box(-w*.21,h,0,.61,2.1,.61,brick,"flue")
                    box(-w*.21,h+2.1,0,.78,.14,.78,iron,"cap")
                    for i in range(1,round(w/1.26)):
                        for k in (-1,1):
                            box(-w/2+i*w/round(w/1.26),h+.75,k*d/4,
                                math.hypot(d/2,1.2),.052,.068,"#874b45","seam",
                                -k*math.atan2(1.2,d/2),-math.pi/2)
                else:
                    for side in (-1,1):
                        box(side*w*.25,h+.88,0,.57,1.34,.57,stone,"exhaust")
                    box(0,h+.91,0,w,.09,.24,iron,"ridge cover")
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,trim,"roofMesh",0,0,0,mesh])
    return rows


def angled(f,u,t,angle):
    co,si=math.cos(angle),math.sin(angle)
    def g(x,y,z,w,h,d,c,tag="wall",yaw=0):
        f(u+co*x+si*z,y,t-si*x+co*z,w,h,d,c,tag,angle+yaw)
    return g


def ribbon(f,u,y,t,w,h,panes,rows,color,edge):
    f(u,y,t,w,h,.14,edge,"curtain grid")
    for j in range(rows):
        for i in range(panes):
            q=u+w*((i+.5)/panes-.5)
            shade=color[(i+j//3)%len(color)]
            f(q,y+h*j/rows+.045,t+.084,w/panes-.078,h/rows-.09,.066,shade,"pane")


def condenser(f,u,y,t):
    f(u,y,t+.27,.83,.57,.53,"#aca99f","AC")
    f(u-.09,y+.09,t+.55,.41,.38,.04,"#5b5c5b","grille")
    for k in (-1,1):f(u+k*.28,y-.08,t+.26,.068,.09,.56,iron,"bracket")


def door(f,u,y,t,w):
    f(u,y,t,w,2.88,.18,iron,"entrance")
    for k in (-1,1):
        f(u+k*w*.25,y+.11,t+.11,w*.5-.12,2.25,.076,"#485961","pane")
        f(u+k*.12,y+.83,t+.21,.06,.65,.14,trim,"handle")
    f(u,y+2.49,t+.12,w-.12,.31,.06,"#657779","pane")


def skylight(box,x,h,w,d,light):
    cells=round(w/(1.55 if light else 1.24))
    box(x,h,0,w,.46,d,stone,"lantern base")
    for s in (-1,1):
        a=math.atan2(.58,d/2)
        for i in range(cells):
            box(x+w*((i+.5)/cells-.5),h+.69,s*d/4,math.hypot(.58,d/2),.12,w/cells-.06,
                "#e1dac6" if light else "#676972","lantern panel",-s*a,-math.pi/2)
        for i in range(cells+1):
            box(x+w*(i/cells-.5),h+.70,s*d/4,math.hypot(.58,d/2),.17,.094,
                "#988f84","rib",-s*a,-math.pi/2)
    box(x,h+1,0,w,.14,.22,trim,"ridge bar")


def ramp(box,w,d):
    red="#8f2530"
    length=d*.82
    # Land at the west door, with stepped concrete beneath the inclined finish.
    for j in range(40):
        y=.12+1.16*(j+.5)/40
        box(-w/2-3,0,d*.09+length*((j+.5)/40-.5),2.28,y,length/40+.002,trim,"ramp base")
    angle=math.atan2(1.16,length)
    for y,width,c in [(.65,2.32,stone),(1.33,.08,red),(1.66,.08,red)]:
        box(-w/2-3-(1.09 if width<1 else 0),y,d*.09,math.hypot(length,1.16),
            .095,width,c,"ramp finish" if width>1 else "handrail",angle,-math.pi/2)
    for j in range(13):
        box(-w/2-4.09,.12+1.16*j/12,d*.09+length*(j/12-.5),.084,1.08,.084,red,"post")
    box(-w/2-.94,0,0,1.88,1.29,d,trim,"landing")
    for j in range(8):
        box(-w/2-1.11,0,d/2+.16+j*.32,2.22,1.28-.16*j,.33,stone,"entry tread")


def market(f,L,h,n,s,end,changes):
    colors=["#787a75","#767972","#81817c","#7c817e"]
    count=3 if end else max(5,2*round(L/17)+1)
    rear=not end and s<0
    west=end and s<0
    for j in range(1,n):
        f(0,4.16+j*4.05,.05,L,.11,.15,"#d1c5b4","joint")
    cells=max(3,round(L/7))
    for j in range(cells):
        a=L/cells
        u=a*(j+.5-cells/2)
        ribbon(f,u,1.28,.14,a-.39,2.73,5,2,colors,iron)
        f(u,.12,.08,a-.48,.55,.18,"#686460","basement")
        f(u,1.13,.28,a,.17,.63,trim,"sill")
    for j in range(count):
        central=j==count//2
        if rear and central:continue
        u=(L-4.2)*(j/(count-1)-.5)
        width=4.07 if j in (0,count-1) else 3.38
        top=h+(1.15 if central else 0)
        reach=1.69 if central else 1.06
        if central and end:
            # Faceted return to the recessed corner bays.
            half=L*.24
            f(0,4,.72,half*2,top-4,1.44,stone,"end projection")
            for k in (-1,1):
                g=angled(f,k*(half+.64),.72,k*.84)
                g(0,4,0,1.95,top-4,.18,stone,"chamfer")
                g(0,top-.24,0,2.1,.62,.34,stone,"bevel trim")
            f(0,top-.06,.82,half*2,.46,1.88,stone,"end cap")
            reach=3.0
        f(u,4.08,reach*.36,width,top-4.08,reach*.76,iron,"glass bay")
        for k in (-1,1):
            g=angled(f,u+k*width*.25,reach*.86,k*.16)
            ribbon(g,0,4.1,0,width*.512,top-4.35,2,3*(n-1),colors,iron)
            g(0,top-.26,.04,width*.53,1.04,.42,stone,"faceted crown")
            ribbon(angled(f,u+k*(width/2),reach*.385,k*math.pi/2),0,4.1,0,
                   reach*.78,top-4.35,1,3*(n-1),colors,iron)
        f(u,top-.27,reach*.42,width+.16,1.03,reach*.91,stone,"crown")
        if changes and rear and j not in (0,count-1):
            for floor in range(1,n):
                if (floor+j)%4<changes:condenser(f,u+width*.5+.52,4.8+4.05*(floor-1),0)
    f(0,h-.32,.17,L,.84,.42,stone,"fascia")
    if rear:
        f(0,0,2.68,5.04,h+1.55,5.38,stone,"tower")
        for k in (-1,1):
            g=angled(f,1.26*k,5.79,k*.34)
            ribbon(g,0,.05,0,2.68,h+1.41,2,3*n+1,colors,iron)
            g(0,h+1.46,0,2.84,.85,.39,stone,"hood")
        f(0,h+1.49,2.85,5.23,.81,5.86,stone,"tower roof")
        door(f,0,.08,6.32,2.54)
    if west or (s>0 and not end):
        u=(L-4.2)*(.25 if west else -.414)
        f(u,4.19,1.62 if west else .21,2.57,h-4.86,.19,"#912f32","red fascia")
        if west:
            f(0,h+1.97,.22,7.36,1.21,.17,"#9f3c3a","roof sign")
            for k in (-1,1):f(k*2.7,h+.13,.16,.12,2.15,.12,iron,"sign support")
            ribbon(f,0,1.31,.45,L*.81,2.68,12,2,["#763c35","#78453c"],"#9e3534")
            door(f,0,1.3,.65,2.5)
            f(0,4,.83,L*.89,.21,1.71,trim,"entry hood")
            for k in (-1,1):f(k*3.23,1.28,1.48,.29,2.74,.29,trim,"entry column")
        else:
            f(L*.21,4.16,1.54,L*.33,1.54,.18,"#476378","blue fascia")


def office(f,L,h,n,s,end,changes,glass):
    front=not end and s==1
    count=max(5,round(L/3.15))
    bay=L/count
    f(0,0,.07,L,3.98,.17,"#9f8977","base")
    for j in range(count):
        u=bay*(j+.5-count/2)
        if not end and j%5==2:door(f,u,.17,.27,min(2.27,bay-.34))
        else:
            ribbon(f,u,.38,.28,bay-.31,2.38,3,2,["#5b635e","#625e58"],trim)
        f(u,2.91,.37,bay-.26,.63,.24,["#60634c","#7e4145","#2b5180","#9e8766"][j%4],"sign")
        if front and abs(u)<L*.32:continue
        for floor in range(1,n-1):
            y=4.05+(floor-1)*3.86
            glass(f,u,y+.69,0,bay*.7,2.46,"#496982")
            f(u,y+1.31,.17,bay*.72,.075,.09,trim,"bar")
            if (j*7+floor)%8<changes:condenser(f,u,y+.05,.03)
        ribbon(f,u,h-2.95,.11,bay-.14,2.21,3,2,["#4a6d8c","#497898"],trim)
    f(0,h-.51,.32,L+.63,.67,.95,trim,"roof lip")
    f(0,3.72,.8,L,.22,1.77,stone,"canopy")
    if not end and s<0:
        f(-L*.23,3.55,1.52,L*.54,.23,3.14,"#7e7566","shop awning")
        for i in range(5):f(-L*.23+L*.13*(i-2),0,2.84,.18,3.57,.18,iron,"column")
    if not front:return
    # Shallow concave bank of glass between two cylindrical stairs.
    radius=min(3.21,L*.063)
    center=L*.253
    extent=center-radius*.86
    cells=2*round(extent/1.26)
    def curve(u):return 1.07+1.52*(u/extent)**2
    for j in range(cells):
        a,b=[extent*(2*i/cells-1) for i in (j,j+1)]
        angle=-math.atan2(curve(b)-curve(a),b-a)
        width=math.hypot(b-a,curve(b)-curve(a))
        g=angled(f,(a+b)/2,(curve(a)+curve(b))/2,angle)
        ribbon(g,0,3.93,0,width+.02,h-3.52,1,3*(n-1),
               ["#326393","#366a97","#3974a0","#2d6188"],"#7795ab")
        g(0,h+.41,0,width+.03,.17,.24,iron,"curved coping")
        g(0,h,-curve((a+b)/2)/2,width+.04,.29,curve((a+b)/2)+.32,stone,"curtain top")
        if j%5==2 and changes:
            g(0,h-4.39,.17,width-.13,1.31,.23,"#6792aa","vent sash")
    for k in (-1,1):
        cx=k*center
        for i in range(13):
            angle=math.pi*(i-6)/13
            panel=2*radius*math.tan(math.pi/26)
            g=angled(f,cx+radius*math.sin(angle),radius*math.cos(angle),angle)
            g(0,3.85,-.13,panel+.04,h-3.11,.34,trim,"stair drum")
            if i%2==1:ribbon(g,0,4.35,.09,panel-.09,h-4.45,1,3*(n-1),[blue,"#446f95"],trim)
            g(0,h+.73,-radius/2,panel+.1,.22,radius+.24,trim,"drum cap")
        f(cx,3.73,1.63,radius*2+.54,.32,3.64,stone,"drum base")
        f(cx,h+.95,.41,.81,1.35,.87,iron,"vent")
    door(f,0,.05,.69,3.24)
    f(0,3.34,2.06,5.25,.25,4.28,trim,"main canopy")
    for k in (-1,1):
        for i in range(10):
            a=2.65+i*(center-2.65)/10
            step=(center-2.65)/10
            length=3.42+1.52*((a+step/2)/center)**2
            f(k*(a+step/2),3.37,length/2,step+.014,.21,length,stone,"curved awning")
        f(k*(center+3.46),3.35,1.91,7,.25,3.95,stone,"wing canopy")
        f(k*(center+3.46),3.6,3.75,7,.16,.17,iron,"awning edge")
        for i in (0,1):
            f(k*(center+.5+i*5.8),0,3.55,.14,3.39,.14,iron,"canopy support")
    for i in range(cells+1):
        u=extent*(2*i/cells-1)
        f(u,3.95,curve(u)+.14,.055,h-3.54,.069,"#8d9da2","curtain mullion")


def institute(f,L,h,n,s,end,changes,glass):
    cells=max(4,round(L/5))
    for k in (-1,1):
        f(k*(L/2-.37),.24,.49,.108,h-.42,.12,"#817c68","downpipe")
    a=L/cells
    f(0,0,.14,L,1.02,.36,"#aea491","plinth")
    for j in range(n):
        y=.46+j*3.49
        f(0,y,.18,L,.48,.4,trim,"band")
        for i in range(1,cells-1):
            u=a*(i+.5-cells/2)
            if s<0 and not end and i==cells//2 and j==0:continue
            f(u,y+.45,.05,a-.22,2.98,.12,"#c6c1af" if (i+j)%3 else "#b1a99a","infill")
            ribbon(f,u,y+1.05,.17,a-.47,1.88,4,1,
                   ["#6e746e","#737e7f","#576465","#676d68"],iron)
            if (i+j*2)%6<changes:
                f(u+.09*a,y+2.47,.31,a*.49,.43,.09,"#aaa79e","blind")
            f(u,y+.88,.22,a-.37,.15,.46,trim,"sill")
            if (i+j*3)%7<changes:condenser(f,u+a*.29,y+.39,.17)
    for i in range(cells+1):f(a*(i-cells/2),0,.29,.43,h,.62,trim,"pier")
    f(0,h-.26,.24,L+.42,.64,.76,trim,"roof lip")
    if s<0 and not end:
        u=a*.49
        f(u,0,1.38,5.4,3.61,2.79,brick,"rear porch")
        door(f,u,.21,2.86,3.1)
        f(u,3.54,1.91,5.84,.31,4.14,trim,"porch roof")
        f(u,0,3.19,4.36,.2,1.12,stone,"step")
