"""Jane Sandanski 61/63/65. Stage zero is the OSM envelope hypothesis."""
import math
# way, width along entrance, transverse depth, storeys, local bearing correction
PLANS={65:("osm_38003228",29.1,22.7,15,38),
       63:("osm_38003227",29.7,24.5,15,38),
       61:("osm_38003224",26.3,28.6,18,128)}

def build(number,width=None,depth=None,levels=None,changes=2,stage=2):
    _,w,d,n,_=PLANS[number]
    w,d,n=width or w,depth or d,levels or n
    if not (20<=w<=48 and 19<=d<=40 and 7<=n<=27 and stage in (0,1,2) and 0<=changes<=4):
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
