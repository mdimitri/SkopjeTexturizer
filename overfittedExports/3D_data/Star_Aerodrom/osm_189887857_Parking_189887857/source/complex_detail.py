"""Stage 8. Add fitted assemblies to the approved complex geometry, in local metres."""
from math import ceil, hypot, sin, cos
from collections import defaultdict

TRI=(38002606,38002607,38002608,38002609,38002610,38002611,44660204)
SKOP=(284497927,250274769,250274955)
BISER=(136173361,136173362,136173363,189887862,189887857,1499931512,1576221216)
IDS=TRI+SKOP+BISER
FAMILIES=(136,126,144,132,139,139,144,102,110,102,105,108,108,114,120,153,153)
BASE=(6,5,6,6,6,6,6,5,5,5,5,5,5,5,6,5,5)
STONE='#e7e1d3'
ZINC='#656566'
SHADE='#41484b'
RUST='#9b4c39'

def folded_edges(rows, spacing, metal):
    # Clip standing seams against actual triangles. A shared diagonal in a
    # coplanar quad is not a ridge. Work in metres to preserve rib spacing.
    mesh={'xyz':[],'colors':[]}
    def triangle(a,b,c,tint):
        mesh['xyz'].extend(a+b+c)
        mesh['colors'].append(tint)
    def bead(p,q,r,tint):
        dx,dy,dz=[b-a for a,b in zip(p,q)]
        l=hypot(dx,dz)
        if l<.14:return
        u,v=-dz*r/l,dx*r/l
        a,b,c,d=[(x+k*u,y-.014,z+k*v) for x,y,z in (p,q) for k in (-1,1)]
        h=(p[0],p[1]+1.5*r,p[2]);i=(q[0],q[1]+1.5*r,q[2])
        for x,y,z in [(a,h,i),(a,i,c),(h,b,d),(h,d,i),(a,b,h),(c,i,d),(a,c,d),(a,d,b)]:
            triangle(x,y,z,tint)
    for row in rows:
        if row[7]!='roofMesh':continue
        xyz=row[11]['xyz']
        edges=defaultdict(list)
        for t in range(0,len(xyz),9):
            pts=[tuple(xyz[j:j+3]) for j in range(t,t+9,3)]
            p,q,r=pts
            a,b,c=[q[k]-p[k] for k in range(3)]
            d,e,f=[r[k]-p[k] for k in range(3)]
            area=c*d-a*f
            if area<.22:continue
            sx,sz=(b*f-c*e)/area,(a*e-b*d)/area
            if hypot(sx,sz)>2.5:continue
            axis=2 if abs(sx)>abs(sz) else 0
            pairs=list(zip(pts,pts[1:]+pts[:1]))
            for p,q in pairs:edges[tuple(sorted((p,q)))].append((round(sx,4),round(sz,4)))
            if area<3:continue
            first,last=min(p[axis] for p in pts),max(p[axis] for p in pts)
            for k in range(ceil(first/spacing),ceil(last/spacing)):
                s=spacing*k
                points=[]
                for p,q in pairs:
                    if min(p[axis],q[axis])<=s<max(p[axis],q[axis]):
                        u=(s-p[axis])/(q[axis]-p[axis])
                        points.append(tuple(p[m]+u*(q[m]-p[m]) for m in range(3)))
                if len(points)==2:bead(*points,.028,metal)
        for (p,q),slopes in edges.items():
            if len(slopes)==1 or len(set(slopes))>1:bead(p,q,.076,metal)
    if mesh['xyz']:rows.append([0,0,0,1,1,1,metal,'roofMesh',0,0,0,mesh])

def refine(num,rows,changes=2):
    j=IDS.index(num)
    existing=list(rows)
    def box(x,y,z,w,h,d,c,tag):
        if min(w,h,d)>.009:rows.append([x,y,z,w,h,d,c,tag,0,0,0])
    def at(t,u,y,out,w,h,d,c,tag):
        x,_,z,a,_,b=t[:6]
        side=b>a
        s=1 if (x if side else z)>0 else -1
        if side:box(x+s*out,y,z+u,d,h,w,c,tag)
        else:box(x+u,y,z+s*out,w,h,d,c,tag)
    def cap(x,y,z,w,d,c):
        box(x,y+.059,z,w+.14,.14,d+.14,c,'coping')
        for s in (-1,1):
            box(x+s*w/2,y-.09,z,.09,.22,d,c,'drip')
            box(x,y-.09,z+s*d/2,w,.22,.09,c,'drip')
    def grille(x,y,z,w,h,d):
        for s in (-1,1):
            box(x,y,z+s*d/2,w*.78,h*.68,.09,SHADE,'louvre well')
            for k in range(6):
                box(x,y+(k-2.5)*h*.1,z+s*(d/2+.065),w*.8,.04,.12,'#ada99e','blade')
        cap(x,y+h/2,z,w,d,'#98968e')
    def curb(x,y,z,w,d):
        for s in (-1,1):
            box(x+s*w/2,y+.115,z,.105,.25,d+.105,ZINC,'upstand')
            box(x,y+.115,z+s*d/2,w,.25,.105,ZINC,'upstand')
    def hip(x,y,z,w,d,rise,tint):
        # Five facets share the same exact eave and ridge endpoints.
        l,r=x-w/2,x+w/2
        b,f=z-d/2,z+d/2
        a,c,e,g=(l,y,b),(l,y,f),(r,y,f),(r,y,b)
        p,q=(x-w*.11,y+rise,z),(x+w*.11,y+rise,z)
        triangles=[(a,c,p),(c,e,q),(c,q,p),(e,g,q),(g,a,p),(g,p,q)]
        surface={'xyz':[v for t in triangles for pt in t for v in pt],'colors':[tint]*6}
        rows.append([0,0,0,1,1,1,tint,'roofMesh',0,0,0,surface])
        box(x,y-.07,z,w,.16,d,'#867b70','hip plate')
    retail=j in (3,6,8,13,14,15,16)
    towers=j in (1,2,10,11,12)
    sk=j in (7,9)
    for i,t in enumerate(existing):
        x,y,z,w,h,d,col,kind=t[:8]
        if j==13 and kind in ('awning','fascia') and w>2:
            theta=t[10]
            def local(u,Y,v,a,b,c,color,tag):
                box(x+cos(theta)*u+sin(theta)*v,Y,z-sin(theta)*u+cos(theta)*v,a,b,c,color,tag)
                rows[-1][10]=theta
            if kind=='awning':
                local(0,y-.107,d/2,w,.235,.092,col,'scallop band')
                for sign in (-1,1):
                    local(w*sign*.43,y-.092,0,.089,.147,d,'#786d62','awning arm')
            elif d>2:
                local(0,y-.19,d*.43,w,.19,.272,STONE,'gallery soffit')
                local(0,y+.275,d*.44,w,.31,.16,'#b13230','perimeter rail')
                for k in range(ceil(w/2.6)):
                    local(w*((k+.5)/ceil(w/2.6)-.5),y-.069,0,.101,.19,d,'#c7c2b9','pergola beam')
        if j in (1,2) and kind=='wall' and h>8 and abs(x)>6 and (w<5.6 or d<5):
            # Bleached concrete strips bound the red returns, with the
            # brick revealed on the neighbouring perpendicular face.
            side=1 if x>0 else -1
            if j==1 and w<2.8:
                sign=1 if z>0 else -1
                box(x+side*(w/2+.058),y+.24,z-sign*d*.245,.18,h+.48,d*.51,STONE,'shield')
            elif j==2:
                for sign in (-1,1):
                    box(x-side*w*.384,y+.39,z+sign*d/2,w*.224,h+.78,.29,STONE,'shield')
        if j==2 and kind=='lift':
            # Large square inner patch is distinct from the surrounding
            # red pitches. Keep the existing lift and perimeter ridges.
            hip(x,y+h/2+.2,z,w*1.41,d*1.02,.87,'#825c50')
        if sk and kind=='wall' and h>9 and w>5 and d>6:
            # The two ends step around courts. Form smaller hips inside
            # the footprint at a return instead of one unbroken ridge.
            if abs(x)>max(abs(r[0]) for r in existing if r[7]=='wall')*.65:
                X=x+w*.14
                Z=z-d*.19
                size=min(6.6,w*.58)
                depth=min(6.9,d*.44)
                level=y+h/2+min(1.43,d*.042)+.44
                box(X,(level+y+h/2)/2,Z,size,level-y-h/2,depth,'#847465','roof shoulder')
                hip(X,level+.055,Z,size+.24,depth+.22,.83,'#b09a84' if j==7 else '#836056')
        if sk and kind=='crown' and w>8:
            # Three broad pale verticals at the plaza face. Thin joints
            # fall on the edge of the projecting room, outside its glass.
            for sign in (-1,1):
                X=x+sign*(w/2-.133)
                bottom=max(.5,(y+h/2)*.2)
                top=y-h/2
                if top>bottom+.5:
                    box(X,(bottom+top)/2,z+d/2-.23,.278,top-bottom,.62,'#d7cdb5','end return')
                    box(X,(bottom+top)/2,z+d/2+.104,.112,top-bottom,.078,'#927d63','end fold')
        if j in (10,11,12) and kind=='roof' and h<.4 and d>6 and w>3:
            # Recessed top of the service core, differentiated by tower.
            curb(x,y+h/2,z,w-.25,d-.25)
            if j==11:
                box(x-.17*w,y+h/2+.14,z-.23*d,1.18,.29,1.05,'#c4c0af','tank base')
                for k in range(8):
                    box(x-.17*w,y+h/2+.47,z-.23*d,.88,.51,.36,'#eee9df','tank')
                    rows[-1][10]=k*.3926990817
            if j==10:
                hip(x,y+h/2+.08,z,w-.44,d-.44,.53,'#aca598')
        if j in (10,11,12) and kind=='canopy' and w>2:
            sign=1 if z>0 else -1
            box(x,y-.137,z+sign*d/2,w+.11,.311,.197,'#864d3f','porch lintel')
            for side in (-1,1):
                box(x+side*w*.424,y-.163,z,.162,.237,d,STONE,'porch rib')
            for k in range(1,ceil(w/.55)):
                box(x+w*(k/ceil(w/.55)-.5),y+h/2+.033,z,.045,.086,d,ZINC,'porch seam')
        if kind=='roofMesh' or any(t[9:11]):continue
        span=max(w,d)
        if kind=='frame' and min(w,d)<.32 and h>1.0 and span>.76:
            # Outer reveals, a recessed head and an operable light within the
            # original frame. No second pane or duplicate night channel.
            depth=.19 if retail else .124 if sk or towers else .098
            trim='#d4cebf' if sk else '#beb9ab' if towers else '#c6c2b8' if not retail else '#444e51'
            for s in (-1,1):
                at(t,s*(span-.064)/2,y,depth*.44,.065,h,depth+.045,trim,'reveal')
            at(t,0,y+h/2-.022,depth*.48,span+.08,.087,depth+.096,trim,'hood')
            at(t,0,y-h/2+.025,depth*.52,span+.09,.07,depth+.11,'#aba597','drip')
            if span>1.45:
                at(t,0,y+h*.235,.089,span-.08,.043,.066,col,'transom')
                if span>2.65:
                    n=ceil(span/1.26)
                    for k in range(1,n):at(t,span*(k/n-.5),y,.085,.044,h-.04,.068,col,'sash')
            seed=(round(abs(x)*10)+round(abs(z)*10)+round(y*3)+j)%17
            if not retail and y>4 and seed<changes and h<2.6:
                q=h*(.18+.09*(i%3))
                at(t,0,y+h*.5-q*.5,.135,span-.13,q,.046,'#cac6b6','blind')
                at(t,0,y+h*.5-q,.137,span-.12,.056,.075,ZINC,'blind foot')
            if sk and h<1.96 and 4<y and span<2.6 and d<w:
                # The photo shows deep vertical window strips with a cast
                # return around each pair, rather than a flush wall grid.
                for sign in (-1,1):
                    at(t,sign*(w*.5+.036),y,.223,.149,h+.33,.53,'#bfaa89','bay cheek')
                at(t,0,y+h*.5+.11,.207,w+.23,.175,.61,STONE,'bay soffit')
                at(t,0,y-h*.5-.12,.199,w+.23,.191,.58,'#aa9679','spandrel')
                if changes and seed<3:
                    at(t,0,y-h*.5-.39,.14,min(.79,w*.72),.42,.34,'#c7c4b8','cooler')
                    for k in range(4):
                        at(t,0,y-h*.5-.51+k*.071,.314,min(.62,w*.61),.033,.055,ZINC,'cooler vent')
        if sk and kind=='mansard':
            # Each original mansard has its own window. Keep its opening
            # clear and fold the cheeks back to the existing raised wall.
            sign=1 if z>0 else -1
            front=z+sign*d*.5
            top=y+h*.5
            box(x,top-.11,front+sign*.24,w,.235,.65,'#645b55','folded cornice')
            box(x,y-h*.5,front+sign*.19,w,.18,.59,'#b4a58c','soffit')
            for side in (-1,1):
                length=max(.16,(w-min(3.12,w*.514))*.5-.14)
                axis=x+side*(w-length)*.5
                box(axis,y,front+sign*.195,length,h,.43,col,'attic return')
                for k in range(ceil(length/.52)):
                    box(axis+length*((k+.5)/ceil(length/.52)-.5),y,front+sign*.407,.066,h,.095,'#514c49','standing joint')
        if sk and kind=='vent' and h>1:
            # Staggered twin flues share an existing penetration.
            for sign in (-1,1):
                X=x+sign*w*.26
                height=.42 if sign>0 else .69
                box(X,y+h*.5+height*.5,z,w*.34,height,d*.48,'#aaa095','stack')
                box(X,y+h*.5+height,z,w*.44,.088,d*.62,SHADE,'cowl')
        if j==13 and kind=='skylight':
            curb(x,y+h/2,z,w,d)
            for k in range(-4,5):box(x+w*k/10,y+h*.5+.043,z,.09,.11,d,'#89908a','glazing rib')
            for k in range(-6,7):box(x,y+h*.5+.062,z+d*k/14,w,.148,.085,ZINC,'cross rail')
        if j==14 and kind=='field' and d>w and h>1.7:
            # Glazed block service screen on both open gable ends.
            for k in range(1,ceil(d/.34)):
                at(t,d*(k/ceil(d/.34)-.5),y,w/2,.037,h,.072,STONE,'block joint')
            for k in range(1,ceil(h/.34)):
                at(t,0,y+h*(k/ceil(h/.34)-.5),w/2,d,.037,.072,STONE,'block joint')
        if j==8 and kind=='screen' and w>d:
            at(t,0,y+h*.5,.92,w+.18,.155,.39,'#c9cac4','fold return')
            for side in (-1,1):
                at(t,side*(w-.065)/2,y,.94,.13,h,.38,'#a4a8a6','fold edge')
        if towers and kind=='slab' and y>2 and span>2 and min(w,d)>.75:
            # Vary open guards and lightweight closures using the slab's
            # own orientation. No load-bearing posts on the balcony edge.
            depth=min(w,d)
            edge=depth/2-.088
            at(t,0,y+1.12,edge,span,.063,.098,'#766858','handrail')
            for end in (-1,1):
                at(t,end*(span/2-.08),y+1.12,0,.065,.063,depth,'#766858','rail return')
                at(t,end*(span/2-.08),y+.56,edge,.055,1.12,.055,ZINC,'rail stanchion')
            if changes and (round(y*1.3)+round(x)+round(z))%10<changes:
                size=span*.43
                at(t,span*.216,y+1.32,edge,size,.38,.064,'#bea783','privacy screen')
                at(t,span*.216,y+1.52,edge,size,.07,.092,STONE,'screen edge')
        if towers and j>=10 and kind=='spine' and h>8:
            s=1 if x>0 else -1
            box(x+s*w/2,y,z,.22,h,.31,'#b3a68e','spine nose')
            cap(x,y+h/2,z,w+.25,d+.11,STONE)
        if towers and j>=10 and kind=='fascia' and w>4 and d>6 and h<.28:
            # Fold the pale edge over the upper loggias. Different eave
            # offsets follow the widths and setbacks of the two wings.
            for s in (-1,1):
                Z=z+s*d/2
                box(x,y-.137,Z,w+.35,.38,.55,STONE,'folded eave')
                box(x,y-.31,Z,w+.41,.105,.628,'#776d61','gutter')
                for end in (-1,1):
                    box(x+end*(w/2-.19),y-.71,Z-s*.22,.37,1.42,.86,STONE,'eave cheek')
        if j in (1,2) and kind=='wall' and h>7 and abs(x)>6 and (w<5.6 or d<5):
            # White return at the sides of the brick stack, visible beyond
            # the terrace ends and carried past the roof line.
            if j==1 and w<2.8:
                q=1 if z>0 else -1
                Z=z-q*(d/2-.15)
                box(x,y+.51,Z,w+.31,h+1.02,.52,STONE,'gallery wing')
                cap(x,y+h/2+1.02,Z,w+.31,.52,'#938879')
            elif j==2:
                for q in (-1,1):
                    X=x+(1 if x>0 else -1)*(w/2-.64)
                    Z=z+q*(d/2-3.23)
                    box(X,y+.67,Z,1.78,h+1.34,.49,STONE,'gallery wing')
                    cap(X,y+h/2+1.34,Z,1.78,.49,'#938879')
        if kind=='slab' and min(w,d)>.58 and span>1.4 and h<.45 and y>2.3:
            at(t,0,y,min(w,d)*.5,span+.026,h+.06,.106,STONE if j!=13 else '#c8b7a0','slab nose')
            at(t,0,y-h*.5,min(w,d)*.5-.026,span,.06,.105,SHADE,'shadow joint')
            if not retail and span>2.5:
                for s in (-1,1):
                    at(t,s*(span-.18)/2,y-h*.5-.06,0,.135,.158,min(w,d)*.92,'#afa99b','corbel')
        if kind=='parapet' and h>.42 and span>1.1 and min(w,d)<.26:
            at(t,0,y+h/2,0,span+.036,.074,min(w,d)+.083,STONE,'saddle')
            if sk or towers:
                count=max(2,round(span/.94))
                for k in range(1,count):at(t,span*(k/count-.5),y,min(w,d)*.5,.034,h-.055,.047,'#796f63','joint')
        if kind in ('headhouse','plant','core','shaft','lift','room') and 1<h<4 and w>1.7 and d>1.5 and y>7:
            grille(x,y,z,w,h,d)
        if kind=='rooflight' and w>2 and d>2:
            curb(x,y+h/2,z,w,d)
            for k in range(1,ceil(w/1.1)):
                box(x+w*(k/ceil(w/1.1)-.5),y+h/2+.047,z,.072,.118,d,ZINC,'glazing bar')
            for k in (-1,0,1):box(x,y+h/2+.053,z+d*k*.25,w,.13,.076,ZINC,'purlin')
        if kind=='wall' and j in (1,2) and h>7 and abs(x)>6 and (w<5.6 or d<5):
            # Paired projecting pale cheeks and the exposed vertical brick edge.
            s=1 if x>0 else -1
            q=1 if z>=0 else -1
            faces=(-1,1) if d>10 else (q,)
            for sign in faces:
                X=x-s*(w/2-.19)
                Z=z+sign*(d/2+.15)
                box(X,y+.29,Z,.39,h+.58,.42,STONE,'blade')
                box(X-s*.202,y+.25,Z,.055,h+.5,.39,'#b3ab9c','blade reveal')
                cap(X,y+h/2+.58,Z,.39,.42,'#87796e')
                box(x,y+h/2+.21,z+sign*(d/2-.06),w,.48,.22,STONE,'crown return')
        if towers and j>=10 and kind=='wall' and h>10 and abs(x)>3:
            for sign in (-1,1):
                X=x+(1 if x>0 else -1)*(w/2-.115)
                Z=z+sign*(d/2-.22)
                box(X,y,Z,.36,h,.47,STONE,'corner fold')
                box(X,y,Z-sign*.29,.32,h,.095,'#998777','vertical joint')
        if sk and kind=='crown' and w>3:
            # Folded metal upper storey and the deep soffit visible from the plaza.
            box(x,y-h/2,z,w+.32,.215,d+.39,'#bca98c','cantilever')
            box(x,y+h/2,z,w+.23,.155,d+.33,'#72675e','apron')
            for sign in (-1,1):
                for k in range(ceil(d/.52)):
                    box(x+sign*w/2,y,z-d/2+(k+.5)*d/ceil(d/.52),.085,h,.05,'#625952','fold')
        if sk and kind=='step' and w>3 and d>2 and h<1.2:
            cap(x,y+h/2,z,w,d,'#827970')
        if j==13 and kind=='fascia' and span>5 and h>.15 and min(w,d)<3:
            at(t,0,y+h*.46,0,span,.096,min(w,d)+.15,'#af3333','red coping')
        if j==14 and kind=='roof' and w>12:
            curb(x,y+h/2,z,w-.3,d-.3)
            for k in range(-4,5):box(x+k*w*.104,y+h/2+.013,z,.055,.038,d-.35,'#9b998f','deck joint')
        if j in (15,16) and kind=='roof' and w>12:
            cap(x,y+h/2,z,w,d,'#897b68')
            for k in range(1,ceil(w/.72)):
                box(x+w*(k/ceil(w/.72)-.5),y+h/2+.17,z,.036,.078,d,'#a29785','seam')
    folded_edges(rows,.64 if sk or retail else .94,'#938c82' if sk else '#afa99d' if retail else '#827668')
    return rows
