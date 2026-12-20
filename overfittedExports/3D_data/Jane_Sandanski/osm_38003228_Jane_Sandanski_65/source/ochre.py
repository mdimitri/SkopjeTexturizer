"""Jane Sandanski 61/63/65. Stage zero is the OSM envelope hypothesis."""
import math
# way, width along entrance, transverse depth, storeys, local bearing correction
PLANS={65:("osm_38003228",29.1,22.7,15,38),
       63:("osm_38003227",29.7,24.5,15,38),
       61:("osm_38003224",26.3,28.6,18,128)}

def build(number,width=None,depth=None,levels=None,changes=2,stage=2):
    _,w,d,n,_=PLANS[number]
    w,d,n=width or w,depth or d,levels or n
    if not (20<=w<=48 and 19<=d<=40 and 7<=n<=27 and stage in (0,1,2,3,4) and 0<=changes<=4):
        raise ValueError("outside family limits")
    rows=[]
    def box(x,y,z,a,h,b,c,tag="wall",roll=0,yaw=0):
        assert min(a,h,b)>0
        rows.append([round(v,5) for v in (x,y+h/2,z,a,h,b)]+[c,tag,0,roll,yaw])
    def face(x,z,nx,nz):
        def f(u,y,t,a,h,b,c,tag="wall"):
            box(x+u*nz+t*nx,y,z-u*nx+t*nz,a if nz else b,h,b if nz else a,c,tag)
        return f
    white="#ede8d9"
    pale={61:"#e9e4ca",63:"#e8e4d5",65:"#e0d9b8"}[number]
    ochre={61:"#c99f61",63:"#d1ae71",65:"#d9ad64"}[number]
    orange="#b97143"
    brick={61:"#8a5143",63:"#935849",65:"#8e5240"}[number]
    grey,glass,iron="#b1ada1","#596674","#4b4340"
    def window(f,u,y,a,h=1.42,t=0,c=glass):
        f(u,y-.074,t+.04,a+.13,h+.148,.105,white,"frame")
        f(u,y,t+.11,a,h,.058,c,"pane")
        if stage:
            f(u,y-.12,t+.14,a+.21,.09,.35,grey,"sill")
            for j in range(1,round(a/.83)):
                f(u-a/2+j*a/round(a/.83),y,t+.151,.055,h,.04,white,"mullion")
    X,Z=w/2,d/2
    pitch=2.86
    top=4+(n-1)*pitch
    if stage>=3:
        sculpt(number,n,changes,rows,box,face,window,X,Z,top,pitch,(white,pale,ochre,orange,brick,grey,glass,iron),stage)
        return rows
    if not stage:
        box(0,0,0,w,top,d,pale)
        for k in (-1,1):
            for f,length in [(face(0,k*Z,0,k),w),(face(k*X,0,k,0),d)]:
                count=round(length/3)
                for i in range(n):
                    for j in range(count):window(f,length*((j+.5)/count-.5),1+i*pitch,1.52)
        box(0,top,0,w+.3,.28,d+.3,grey,"roof")
        return rows
    # Keep a continuous spine. Four wall runs on each face project from it.
    box(0,0,0,w-6,top-2.9,d-6,white)
    box(0,0,0,w-2.8,4,d-2.8,grey,"plinth")
    for s in (1,-1):
        for side in (False,True):
            extent=X if side else Z
            half=Z-2.98 if side else X
            m=half*.115
            left=-half*.71
            right=half*.72
            if stage==2 and side:
                right=half*.53
                left=-half*.66
            cuts=[-half,left,-m,m,right,half]
            runs=[brick,ochre,orange,pale,white] if not side else [white,pale,white,ochre,brick]
            if stage==2 and number==63 and side:runs[3]="#d8c49a"
            offsets=[1.54,.48,1.78,.22,1.31] if not side else [.85,.27,1.62,.39,.12]
            for i,(l,r) in enumerate(zip(cuts,cuts[1:])):
                u=(r+l)/2
                a=r-l
                if stage==2:
                    offsets=[1.1,.84,2.4,.57,1.66] if not side else [1.32,.37,1.14,.42,.09]
                plane=extent-offsets[i]
                f=face(s*plane,0,s,0) if side else face(0,s*plane,0,s)
                h=top+([.15,1.4,.74,-.7,-1.62] if not side else [-1.62,-.52,.83,.33,1.61])[i]
                mass=plane-extent+3.06
                f(u,4,-mass/2,a,h-4,mass,runs[i])
                f(u,h,.04,a+.22,.19,.52,iron,"cornice")
                f(u,h,-mass/2,a,.14,mass,grey,"coping")
                if stage==2:
                    f(u,h+.165,.09,a+.29,.09,.65,grey,"cap")
                    if runs[i]==brick:
                        f(u-.19*a,4,.28,.29,h-4,.58,brick,"buttress")
                    if i==2 and not side:
                        for k in (-1,1):
                            f(u+k*(a/2-.16),4,.11,.14,h-4,.25,brick,"pier")
                for level in range(1,n):
                    y=4+(level-1)*pitch
                    if y+2.32>=h:continue
                    if stage==2 and level==1:
                        window(f,u,y+.88,min(a*.68,2.87),1.46)
                        f(u,y,.14,a,.26,.32,grey,"belt")
                        continue
                    if i==2:
                        if not stage==2 or side:
                            window(f,u,y+.97,min(.85,a*.45),.84)
                        elif level%4==0:
                            f(u,y+1.6,.03,.24,.21,.08,iron,"vent")
                    elif i in (0,4):
                        if runs[i]==brick:
                            px=u+(-.17 if side else .17)*a
                            f(px,y,.032,.8,pitch,.08,iron,"stair slot")
                            window(f,px,y+.85,.59,1.12,.08)
                        elif not side:
                            window(f,l+.59,y+.98,.73,1.17)
                    else:
                        toward=1 if i==1 else -1
                        bw=min(3.43,a*.48)
                        bx=u+toward*(a*.5-bw*.5-.17)
                        free=a-bw-.23
                        cnt=max(1,round(free/(4.2 if stage==2 and not side else 3)))
                        for j in range(cnt):
                            wx=u-toward*(a*.5-free*(j+.5)/cnt)
                            window(f,wx,y+.87,min(1.59,free/cnt*.6))
                        if stage==2:
                            seed=(level*7+i*13+number*2+s*11+int(side)*6)%19
                            enclosed=seed<changes*4
                            if not side and s==1 and number==65:
                                enclosed=level in ([3,5,7,8,11,13] if i==3 else [3,6,9,10,12])
                            window(f,bx,y+.21,bw*.80,2.12)
                            if changes and seed%5<changes:
                                f(wx,y+.26,.215,.74,.46,.44,grey,"condenser")
                                f(wx,y+.33,.446,.49,.32,.045,iron,"grill")
                                for j in (-1,1):f(wx+j*.26,y+.16,.23,.07,.1,.49,iron,"bracket")
                            if changes and seed%4==0:
                                f(wx,y+1.66,.19,min(1.59,free/cnt*.6),.61,.075,"#c9bfb1","blind")
                            if enclosed:
                                f(bx,y-.08,.61,bw,.22,1.33,white,"slab")
                                f(bx,y+.12,1.16,bw,.73,.18,runs[i],"enclosure")
                                window(f,bx,y+.93,bw-.18,1.56,1.13,"#687689" if seed%2 else "#495865")
                                f(bx,y+2.55,.59,bw,.23,1.32,grey,"lintel")
                                for k in (-1,1):f(bx+k*(bw/2-.06),y+.08,.6,.12,2.56,1.23,runs[i],"cheek")
                                continue
                            if changes and seed%3==0:
                                f(bx,y+1.04,1.06,bw*.82,.23,.27,"#935840","trough")
                                for j in range(6):
                                    f(bx+(j-2.5)*bw*.129,y+1.27,1.09,bw*.14,.12+.07*((seed+j)%4),.33,"#576439","foliage")
                        else:window(f,bx,y+.23,bw*.82,2.1)
                        f(bx,y-.08,.59,bw,.18,1.31,white,"slab")
                        f(bx,y+.09,1.18,bw,.89,.14,runs[i],"parapet")
                        f(bx,y+.98,1.18,bw,.067,.18,iron,"rail")
                        for k in (-1,1):f(bx+k*(bw/2-.06),y+.09,.59,.12,.89,1.18,runs[i],"return")
            g=face(s*(X-1.4),0,s,0) if side else face(0,s*(Z-1.4),0,s)
            if stage==2:
                entrance(g,half,number,s,side,window,white,grey,iron,brick)
                continue
            count=round((half-1.5)/2.6)
            for k in [-1,1]:
                for j in range(count):
                    span=(half-1.5)/count
                    window(g,k*(1.5+(j+.5)*span),.55,span-.32,2.32)
            window(g,0,.39,2.56,2.5)
            g(0,3.04,.83,3.68,.22,1.85,iron,"canopy")
    if stage==2:
        roof(number,X,Z,top,box,grey,iron,rows)
        return rows
    for k in [-1,1]:
        box(k*X*.4,top-2.9,0,X*.8,3.31,d-6,"#995849" if number!=65 else "#958c83","roof")
    return rows

def entrance(f,half,num,s,side,window,white,grey,iron,brick):
    extent=half if side else half-1.4
    main=not side and s==1
    if side:
        cells=max(3,round(extent*.65))
        a=2*extent/cells
        for j in range(cells):
            x=-extent+(j+.5)*a
            f(x,0,.07,a,.92,.16,grey,"base")
            window(f,x,1.22,a*.59,1.46)
            f(x+a*.45,0,.25,.21,4,.54,grey,"column")
        return
    height=(1.02 if num==65 else .68) if main else .34
    n=round(height/.17)
    f(0,0,.54,3.8,height,1.14,grey,"landing")
    window(f,0,height+.09,2.95,2.16,c="#373938")
    f(0,height+.06,.21,.115,2.25,.17,iron,"stile")
    f(0,3.48,.46,4.52,.41,1.7,grey,"lintel")
    f(0,3.8,.82,4.59,.18,1.72,grey,"header")
    for k in (-1,1):
        f(k*.23,height+.77,.24,.05,.43,.13,white,"handle")
        f(k*1.83,0,.39,.39,4.06,1.15,"#8d8276","pier")
        cells=max(2,round((extent-2)/2.85))
        span=(extent-2)/cells
        for j in range(cells):
            x=k*(2+(j+.5)*span)
            f(x,0,.05,span,1.02,.16,"#827569" if j%2 else grey,"base")
            window(f,x,1.1,span-.36,1.77)
            f(x,2.53,.21,span-.29,.09,.08,white,"transom")
            f(x,3,.12,span,.84,.29,"#93897e","fascia")
            if main and j==0:
                for t in range(6):f(x,1.16+t*.27,.24,span-.36,.035,.06,iron,"grille")
            f(x+k*(span/2-.14),0,.23,.33,4,.54,grey,"column")
    for j in range(n):
        f(0,0,1.25+j*.315,3.33,height-j*.17,.32,"#948d80","step")
        for k in (-1,1):
            f(k*1.71,0,1.25+j*.315,.13,height+.19-j*.17,.32,grey,"curb")

def roof(num,X,Z,top,box,grey,iron,rows):
    mesh=dict(xyz=[],colors=[])
    # Ordered left-to-right patches. Heights are relative to the upper storey.
    x,z=X-3,Z-3
    split={65:(-.42,.08,.56),63:(-.55,-.03,.43),61:(-.47,.04,.5)}[num]
    xs=[-x,*[x*q for q in split],x]
    bands={65:[[-.67,.04,.63],[-.6,.12,.52],[-.41,.2,.7],[-.65,.12,.55]],
           63:[[-.52,.08,.56],[-.43,.04,.55],[-.54,.22,.59],[-.47,-.15,.42]],
           61:[[-.64,-.12,.54],[-.41,.14,.5],[-.46,.2,.76],[-.64,-.05,.51]]}[num]
    red="#995e53"
    shades=[red,"#a96859","#8c514a","#bcafa1","#d0c6b5","#827975"]
    maps={65:["5543","5544","3443","5534"],63:["0214","0104","2014","0123"],61:["4002","1213","0100","3120"]}
    for i,(l,r) in enumerate(zip(xs,xs[1:])):
        limits=[-z,*[z*q for q in bands[i]],z]
        for j,(a,b) in enumerate(zip(limits,limits[1:])):
            u,v=(l+r)/2,(a+b)/2
            h=top+([.85,1.24,.81,-.42][i] if j!=3 else [-.46,.55,.31,-.54][i])
            h+=.27*((num+i*3+j)%4)-.5
            w,d=r-l,b-a
            box(u,top-2.91,v,w,h-top+2.91,d,"#b7aa9c","attic")
            pitch=math.radians([6,9,7,5][i])*(-1 if j<2 else 1)
            if maps[num][i][j] in "34":pitch=0
            rise=abs(math.tan(pitch))*d/2
            # A solid triangular return closes both sides of each sloping cap.
            color=shades[int(maps[num][i][j])]
            box(u,h+rise-.095,v,d/math.cos(pitch)+.12,.19,w+.11,color,"roof",pitch,-math.pi/2)
            if rise:
                low,high=(a,b) if pitch>0 else (b,a)
                for x0 in (l,r):
                    tri=[(x0,h,low),(x0,h,high),(x0,h+2*rise,high)]
                    if (x0==r)==(high>low):tri.reverse()
                    for point in tri:mesh["xyz"].extend(point)
                    mesh["colors"].append(color)
                box(u,h,high-math.copysign(.04,pitch),w,2*rise,.08,color,"fascia")
            else:
                for s in (-1,1):
                    box(u,h+.09,v+s*(d/2-.06),w,.23,.13,grey,"parapet")
            if (i,j) in [(1,0),(2,2),(0,1),(3,2)]:
                for k in (-1,1):
                    box(u+k*w*.21,h-.1,v,.48,2*rise+.76,.52,grey,"flue")
                    box(u+k*w*.21,h+2*rise+.66,v,.62,.08,.64,iron,"cap")
    rows.append([0,0,0,1,1,1,grey,"roofMesh",0,0,0,mesh])

# Local percent plans traced in entrance-up coordinate axes (+Z towards street).
# Each N-S section starts at its own rear wall. Each stop describes the next
# roof boundary, relative eave, finish and direction of fall. Shared boundaries
# are exact, even when width and depth change independently.
SECTIONS={
    65:[
        (15,39,[(65,-.6,5,0),(91,.45,5,1)]),
        (42,31,[(51,1.1,5,1),(70,.32,4,0),(89,1.36,5,-1),(98,-2.66,4,0)]),
        (55,6,[(29,1.66,5,1),(56,1.46,4,0),(86,.52,3,-1)]),
        (79,0,[(29,1.66,6,1),(56,1.46,4,0),(94,.02,3,-1)]),
        (94,19,[(42,-.45,3,0),(64,.17,4,0),(100,-2.62,4,0)]),
        (100,33,[(62,1.29,5,-1),(90,-2.62,4,0)])],
    63:[
        (18,16,[(44,-1.0,5,0),(67,1.0,0,1),(83,.1,2,-1),(93,-2.62,4,0)]),
        (44,24,[(34,-2.62,5,0),(67,1.0,0,1),(97,1.03,1,-1)]),
        (57,2,[(29,1.65,2,0),(58,1.9,1,1),(88,.56,3,0)]),
        (81,0,[(29,1.65,0,-1),(58,1.9,1,1),(93,.04,2,-1)]),
        (100,5,[(29,1.31,1,1),(52,1.43,0,1),(82,.12,2,-1),(96,-2.63,4,0)])],
    61:[
        (16,8,[(33,.15,0,1),(66,-.42,5,0),(97,.29,2,-1)]),
        (39,2,[(32,1.46,2,1),(65,1.86,0,1),(94,1.21,0,-1)]),
        (51,3,[(32,1.46,2,1),(57,1.86,0,1),(78,-2.73,5,0)]),
        (68,0,[(32,1.46,1,1),(65,1.86,0,1),(85,.35,1,-1),(100,-2.63,4,0)]),
        (84,5,[(32,1.1,2,1),(58,-1.82,4,0),(95,-.13,0,-1)]),
        (100,10,[(34,-2.59,4,0),(62,-2.59,4,0),(89,.19,1,-1)])]
}
# Address-specific ordering of the painted stair, balcony and return walls.
FRONTS={65:[4,2,3,1,0,0],63:[4,2,3,1,0],61:[4,2,3,1,1,0]}

def sculpt(num,n,changes,rows,box,face,window,X,Z,top,pitch,colors,stage=3):
    white,pale,ochre,orange,brick,grey,glass,iron=colors
    mesh=dict(xyz=[],colors=[])
    roofpaint=["#9b554b","#b97460","#90483f","#b49687","#d1c5ae","#837b76","#846960"]
    def quad(a,b,c,d,paint):
        for v in [a,b,c,a,c,d]:
            mesh["xyz"].extend(v)
        mesh["colors"].extend([paint,paint])
    def cap(x0,x1,z0,z1,h,finish,fall):
        # The lower cap is seated on the same volume that carries the windows.
        w,d=x1-x0,z1-z0
        rise=min(1.13,d*{61:.128,63:.141,65:.096}[num])*abs(fall)
        y0=h+.16+(rise if fall<0 else 0)
        y1=h+.16+(rise if fall>0 else 0)
        a,b,c,e=(x0,h,z0),(x1,h,z0),(x1,h,z1),(x0,h,z1)
        A,B,C,E=(x0,y0,z0),(x1,y0,z0),(x1,y1,z1),(x0,y1,z1)
        quad(A,E,C,B,roofpaint[finish])
        if stage==4:
            for z,y in ((z0,y0),(z1,y1)):
                box((x0+x1)/2,y-.054,z,w,.135,.112,iron,"end flashing")
            if w>2.65 and finish!=4:
                seams=max(2,round(w/(1.04 if num==65 else 1.36)))
                for i in range(1,seams):
                    box(x0+i*w/seams,(y0+y1)/2-.01,(z0+z1)/2,math.hypot(d,rise),
                        .055,.058,"#817467","standing seam",math.atan2(y1-y0,d),-math.pi/2)
        quad(a,b,c,e,grey)
        quad(a,A,B,b,iron)
        quad(e,c,C,E,iron)
        quad(a,e,E,A,grey)
        quad(b,B,C,c,grey)
        for x in [x0+.055,x1-.055]:
            box(x,(y0+y1)/2-.035,(z0+z1)/2,math.hypot(d,rise),.125,.105,iron,
                "flashing",math.atan2(y1-y0,d),-math.pi/2)
        return y0,y1

    sections=[]
    l=-X
    for i,(right,start,stops) in enumerate(SECTIONS[num]):
        r=(right/50-1)*X
        z=(start/50-1)*Z
        sections.append([])
        for j,(end,dh,color,fall) in enumerate(stops):
            v=(end/50-1)*Z
            h=top+dh
            x=(l+r)/2
            # Recess the ground-level entrance lobby independently from the flats.
            paint=colors[FRONTS[num][i]] if j==len(stops)-1 else pale
            box(x,4,(z+v)/2,r-l,h-4,v-z,paint,"structural volume")
            inset=min(.87,(v-z)*.29) if j==len(stops)-1 else 0
            box(x,0,(z+v-inset)/2,r-l,4,v-z-inset,grey,"base")
            low,high=cap(l,r,z,v,h,color,fall)
            sections[-1].append((l,r,z,v,h,low,high))
            if dh<-1.5:
                for k in (-1,1):
                    if (k>0 and j==len(stops)-1) or (k<0 and j==0):
                        box(x,h+.16,(z+v)/2+k*((v-z)/2-.1),r-l,.53,.19,white,"terrace curb")
                        box(x,h+.69,(z+v)/2+k*((v-z)/2-.1),r-l,.42,.09,grey,"guard")
                    box(x+k*((r-l)/2-.09),h+.16,(z+v)/2,.18,.53,v-z,white,"terrace curb")
            if (i,j) in {61:[(2,0),(2,2),(4,1)],63:[(2,0),(2,2)],65:[(2,0),(1,1)]}[num]:
                for k in (-1,1):
                    t=(z+v)/2+k*min(.75,(v-z)*.19)
                    box(x,h,t,.62,max(low,high)-h+.54,.61,grey,"flue")
                    box(x,max(low,high)+.54,t,.81,.115,.81,iron,"hood")
            z=v
        l=r
    rows.append([0,0,0,1,1,1,grey,"roofMesh",0,0,0,mesh])

    def bays(f,u,a,h,paint,role,idx,side=False):
        f(u,4,.034,a,h-4,.085,paint,"cladding")
        f(u,h-.14,.13,a+.08,.18,.32,iron,"cornice")
        if role=="shaft":
            f(u-a*.13,4,.21,.23,h-4,.44,brick,"fin")
        for floor in range(1,n):
            y=4+(floor-1)*pitch
            if y+2.42>h:break
            if role=="shaft":
                p=u+a*.07
                f(p,y,.095,.8,min(pitch,h-y),.06,iron,"slot")
                window(f,p,y+.94,.57,1.05,.13)
            elif role=="spine":
                for k in [-1,1]:
                    window(f,u+k*(a/2-.49),y+.98,.65,.95,.08)
                f(u,y+1.49,.09,.16,.13,.06,iron,"vent")
            elif role=="balcony" and a>=3.1 and floor>1:
                b=min(3.41,a*.56)
                s=1 if paint==ochre else -1
                bx=u+s*(a/2-b/2-.16)
                free=a-b-.27
                count=max(1,round(free/3.3))
                for j in range(count):
                    px=u-s*(a/2-free*(j+.5)/count)
                    window(f,px,y+.85,min(1.48,free/count*.64),t=.08)
                seed=(floor*7+idx*11+num*5)%23
                closed=seed<changes*5
                if num==65 and not side and changes:
                    closed=floor in ([3,6,9,10,12] if s==1 else [3,5,7,8,11,13])
                window(f,bx,y+.2,b*.83,2.13,.08)
                f(bx,y-.09,.58,b,.17,1.24,white,"slab")
                f(bx,y+.08,1.12,b,.82,.16,paint,"parapet")
                for k in (-1,1):
                    f(bx+k*(b/2-.06),y+.08,.59,.12,2.56 if closed else .83,1.14,paint,"return")
                if closed:
                    window(f,bx,y+.98,b-.18,1.53,1.07,glass if seed%2 else "#768894")
                    f(bx,y+2.58,.59,b,.17,1.22,paint,"lintel")
                else:
                    f(bx,y+.9,1.12,b,.07,.17,iron,"rail")
                    if seed%5<changes:
                        f(bx,y+.96,1.05,b*.72,.21,.28,"#687446","planter")
                if stage==4:
                    if closed:
                        f(bx,y+2.17,1.228,b-.14,.065,.09,white,"transom")
                        if changes and seed%4==0:
                            f(bx,y+2.21,1.24,b-.15,.32,.11,"#cabba9","blind")
                    else:
                        for k in (-1,1):
                            f(bx+k*(b/2-.06),y+.9,.59,.12,.085,1.16,iron,"side rail")
                        if changes and (seed+num)%4==1:
                            f(bx,y+2.52,.75,b,.13,1.56,"#c0ab88" if num==65 else "#abab98","shade")
                            f(bx,y+2.29,1.48,b,.25,.085,"#987f60","valance")
                if seed%6<changes:
                    f(px,y+.22,.27,.68,.44,.44,grey,"condenser")
                    for k in [-1,1]:f(px+k*.24,y+.12,.29,.07,.10,.46,iron,"bracket")
            else:
                count=max(1,round(a/3.52))
                for j in range(count):
                    loc=u+a*((j+.5)/count-.5)
                    size=min(a/count*.54,1.65)
                    window(f,loc,y+.86,size,1.42,.08)
                    if stage==4 and changes and (floor*7+idx+j*3+num)%13<changes:
                        drop=.39+((floor+num)%4)*.21
                        f(loc,y+2.29-drop,.255,size+.055,drop,.094,"#cecabe","roller blind")

    # Model the revealed walls of the deep cuts only. Suppress openings where
    # another wing blocks the view, and trim projections at shared corners.
    for i,strip in enumerate(sections):
        l,r,z,v,h,_,_=strip[-1]
        a=r-l
        u=(l+r)/2
        f=face(0,v,0,1)
        role={4:"shaft",2:"balcony",1:"balcony",3:"spine",0:"plain"}[FRONTS[num][i]]
        bays(f,u,a,h,colors[FRONTS[num][i]],role,i)
        if i==2:
            portal(num,face(0,v-min(.87,(v-z)*.29),0,1),u,a,window,white,grey,iron,stage)
        else:
            g=face(0,v-min(.87,(v-z)*.29),0,1)
            count=max(1,round(a/2.87))
            for j in range(count):
                p=u+a*((j+.5)/count-.5)
                sill=.98 if num==65 else (1.29 if num==63 else .56)
                window(g,p,sill,a/count-.34,2.95-sill,c="#4a545c" if (j+i)%2 else glass)
                if num==65 or (i+j)%3==0:
                    for k in range(5):g(p,sill+.16+k*.32,.18 if stage==4 else .24,a/count-.36,.034,.09,iron,"grille")
                g(p,0,.064,a/count,sill-.08,.15,grey if num==65 else "#998579","skirt")
            g(u,3.54,.35,a,.46,.88,grey,"beam")
            for k in (-1,1):g(u+k*(a/2-.16),0,.29,.32,4,.65,grey,"support")
        z=strip[0][2]
        g=face(0,z,0,-1)
        bays(g,-u,a,strip[0][4],pale if i%2 else white,"balcony" if i==1 else "plain",i+9,True)
        window(g,-u,1.2,min(a-.33,2.4),1.25)
        for k in (-1,1):
            ii=i+k
            # At plan edges, a full side wall. At inner returns expose only
            # the portions outside the adjacent section's depth interval.
            exterior=not 0<=ii<len(sections)
            side=face(r if k>0 else l,0,k,0)
            for j,(_,_,start,end,h,_,_) in enumerate(strip):
                cuts=[(start,end)]
                if not exterior:
                    near=sections[ii]
                    cuts=[(start,min(end,near[0][2])),(max(start,near[-1][3]),end)]
                for b,c in cuts:
                    if c-b<.25:continue
                    p=-k*(b+c)/2
                    if not exterior or c-b<1.6:
                        side(p,4,.03,c-b,h-4,.07,brick if j==0 else pale,"reveal")
                        continue
                    paint=(brick if k==1 else white) if j==0 else (white if k==1 else brick) if j==len(strip)-1 else pale
                    if k==1 and j==1:paint=ochre if num!=63 else "#d2ae76"
                    kind="shaft" if paint==brick else ("balcony" if j==1 else "plain")
                    bays(side,p,c-b,h,paint,kind,14+j+k,True)
                    window(side,p,1.1,min(c-b-.45,2.21),1.53)
    # Recessed doors on exposed high walls above the lower walk-out roofs.
    for i,strip in enumerate(sections):
        for lower,upper in zip(strip,strip[1:]):
            if abs(lower[4]-upper[4])<2.32:continue
            s=1 if lower[4]>upper[4] else -1
            floor=upper if s==1 else lower
            threshold=floor[5 if s==1 else 6]
            head=max(lower[4],upper[4])
            if head-threshold<2.04:continue
            door=face(0,lower[3],0,s)
            center=s*(floor[0]+floor[1])/2
            window(door,center,threshold+.12,min(1.95,(floor[1]-floor[0])*.65),1.81,.06)
            door(center,threshold+1.98,.2,1.87,.08,.51,grey,"drip")
    # A continuous service enclosure spans the seam between the two tall
    # middle bays. Its base descends through the roofing into the support.
    i=1 if num==61 else 2
    left,right=sections[i][1],sections[i+1][1]
    z=(max(left[2],right[2])+min(left[3],right[3]))/2
    a=(right[1]-left[0])*.65
    x=left[1]
    h=max(*left[5:],*right[5:])
    base=min(left[4],right[4])-.02
    box(x,base,z,a,h-base+.64,1.84,grey,"service bridge")
    box(x,h+.64,z,a+.29,.14,2.09,roofpaint[5 if num==65 else 0],"service roof")
    for j in (-1,0,1):
        box(x+j*a*.29,h+.09,z+.94,a*.19,.39,.09,iron,"louvre")

def portal(num,f,u,a,window,white,grey,iron,stage):
    # Recess ground doors behind the upper bay. Keep the head of the stair
    # clear and vary the reveal, steps and canopy with the observed frontage.
    n={65:6,63:4,61:3}[num]
    h=n*.163
    w=min(3.35,a-.15)
    stone="#938270" if num==65 else "#ada698"
    f(u,0,.62,w,h,1.28,stone,"landing")
    for k in [-1,1]:
        x=u+k*w*.21
        window(f,x,h+.13,w*.38,1.96,.03,"#35434a")
        f(x,h+.47,.24,w*.4,.11,.08,iron,"kick rail")
        f(u+k*.145,h+.82,.23 if stage==4 else .27,.04,.48,.20 if stage==4 else .13,white,"handle")
        f(u+k*(w/2-.1),0,.41,.21,4,.91,stone,"jamb")
        for j in range(6):
            f(u+k*(w/2-.1),.6+j*.56,.88,.22,.025,.06,grey,"joint")
    f(u,h+2.25,.25,w-.24,.16,.53,iron,"lintel")
    f(u,3.45,.49,a,.54,1.18,stone,"beam")
    f(u,3.34,.83,w+.19,.12,1.87,iron,"hood")
    f(u,3.27,.68,w*.59,.07,.17,"#f1deb2","light")
    steel="#684032" if num==65 else "#61594c"
    for j in (-1,1):
        f(u+j*w*.193,h+.08,.239,.094,2.1,.09,steel,"door surround")
        f(u+j*w*.342,h+.96,.212,w*.105,.61,.077,"#a09c83","notice panel")
        f(u+j*w*.089,h+.22,.236,w*.163,.21,.08,steel,"kick plate")
        f(u+j*(w/2-.1),h+1.12,.91 if stage==4 else .956,.15,.28,.11,iron,"intercom")
    f(u,h+.11,.2,.08,2.13,.14,steel,"door surround")
    if num==61:
        # Project a shallow entrance hood into the exceptionally deep return.
        f(u,3.16,1.64,w-.18,.13,3.33,"#9d9687","porch")
        for j in (-1,1):f(u+j*(w/2-.17),0,3.12,.15,3.16,.19,stone,"porch support")
    for j in range(n):
        y=h-j*.163
        f(u,0,1.41+j*.315,w-.26,y,.318,stone,"step")
        f(u,y-.04,1.56+j*.315,w-.26,.05,.066,grey,"nosing")
        for k in [-1,1]:
            f(u+k*(w/2-.07),0,1.41+j*.315,.14,y+.17,.32,grey,"curb")
