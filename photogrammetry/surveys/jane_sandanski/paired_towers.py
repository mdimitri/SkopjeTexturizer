"""Jane Sandanski 53, 49 and 45. Local +Z faces the boulevard."""
PLANS={53:("osm_127328380",20.8,23.1,11,35.6),
       49:("osm_127328372",18.1,24.3,11,34.9),
       45:("osm_127328368",20.6,22.7,11,34.3)}


def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w,d,n=W if width is None else width,D if depth is None else depth,N if levels is None else levels
    if not (16<=w<=48 and 18<=d<=40 and 5<=n<=25 and 0<=changes<=4 and stage in (0,1,2,3,4,5)):
        raise ValueError("outside paired tower limits")
    if stage>=2:
        if number==53:
            from .pair53 import build as generate
        elif number==49:
            from .pair49 import build as generate
        else:
            from .pair45 import build as generate
        return generate(width=w,depth=d,levels=n,changes=changes,stage=stage)
    rows=[]
    ivory,green,trim="#e6e5d8","#a0b384","#526257"
    pitch=2.86
    h=pitch*n+.45
    def box(x,y,z,a,b,c,color,tag="wall",finish=None):
        assert min(a,b,c)>0,(a,b,c,tag)
        row=[round(v,5) for v in (x,y+b/2,z,a,b,c)]+[color,tag,0,0,0]
        if finish:row.append({"finish":finish})
        rows.append(row)
    def face(x,z,nx,nz):
        def f(u,y,t,a,b,c,col,tag="wall",finish=None):
            box(x+u*nz+t*nx,y,z-u*nx+t*nz,a if nz else c,b,c if nz else a,col,tag,finish)
        return f
    def window(f,u,y,a,b=1.44,t=0):
        f(u,y-.055,t+.05,a+.12,b+.12,.12,"#f4f2e7","frame")
        f(u,y,t+.13,a,b,.065,"#6e8087","pane","clear")
    if not stage:
        box(0,0,0,w,h,d,ivory)
        for k in (-1,1):
            for f,length in [(face(0,k*d/2,0,k),w),(face(k*w/2,0,k,0),d)]:
                count=round(length/3.5)
                for i in range(count):
                    for j in range(n):window(f,length*((i+.5)/count-.5),j*pitch+1,1.58)
        return rows
    gap=2.56
    wing=(w-gap)/2
    box(0,0,0,gap,h,d*.62,green,"link")
    for k in (-1,1):
        cx=k*(gap+wing)/2
        box(cx,0,0,wing,h,d,ivory,"wing")
        box(cx,h,0,wing+.54,.31,d+.64,trim,"cornice")
        for s in (-1,1):
            f=face(cx,s*d/2,0,s)
            for i in range(n):
                for j in (-1,1):
                    window(f,j*wing*.183,i*pitch+1,1.49)
            g=face(0,s*d*.31,0,s)
            if k>0:
                for i in range(n):window(g,0,i*pitch+.58,gap-.4,1.96)
        side=face(k*w/2,0,k,0)
        side(0,0,.085,d*.29,h,.18,green,"vertical")
        for j in range(6):
            u=d*((j+.5)/6-.5)
            for i in range(n):
                y=i*pitch+.42
                if j in (1,4) and i:
                    side(u,y,.73,3.04,.17,1.48,ivory,"slab")
                    window(side,u,y+.21,2.4,2.25,.18)
                    side(u,y+.17,1.4,3.04,.89,.12,green,"parapet")
                else:window(side,u,y+.96,1.58,t=.18)
    return rows
