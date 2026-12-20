"""Star Aerodrom 142. Metre-based, with local X/Z plan and Y up."""
import math

K7,H,T23,T17,V3,V7,V4,S20=39301463,1462026880,284742264,284742270,39301458,39301460,39301491,39301465
PLANS={K7:("osm_39301463",16.89,24.41,8,32.01),H:("osm_1462026880",13.98,26.22,2,28.39),
       T23:("osm_284742264",30.50,12.70,2,-58.63),T17:("osm_284742270",28.31,11.63,2,-46.68),
       V3:("osm_39301458",35.22,9.94,2,77.13),V7:("osm_39301460",35.24,9.94,2,80.54),
       V4:("osm_39301491",33.09,11.62,1,-57.32),S20:("osm_39301465",24.26,14.36,9,31.37)}
LABELS={K7:"Kosta Novakovic 7",H:"Church grounds hall",T23:"Treta Makedonska Brigada 23",
        T17:"Treta Makedonska Brigada 17",V3:"Vangel Todorovski 3",V7:"Vangel Todorovski 7",
        V4:"Vangel Todorovski 4",S20:"Metodija Satorov Sarlo 20"}
LIMITS={K7:((14,29),(18,39),(4,13)),H:((11,24),(21,42),(2,3)),
        T23:((23,52),(10,22),(1,3)),T17:((22,51),(9,20),(1,3)),
        V3:((24,52),(8,16),(1,3)),V7:((24,52),(8,16),(1,3)),V4:((24,53),(9,19),(1,2)),
        S20:((20,43),(12,26),(4,14))}
VIEWS={39301463:[4,7,10],1462026880:[2,7,3],284742264:[2,4,0],284742270:[0,5,4],39301458:[0,2,7],39301460:[2,8,3],39301491:[2,4,0],39301465:[5,3,1]}
CREAM,PALE,BLUE,DARK,GLASS="#ede9df","#d7cabb","#64818a","#434044","#64737d"
SAND,COCOA,STONE,BRICK,GOLD="#d6b89a","#745141","#ada195","#a95449","#d09634"
P=2.927

def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,D,N,_=PLANS[number]
    w=W if width is None else width
    d=D if depth is None else depth
    n=N if levels is None else levels
    if not (all(lo<=v<=hi for v,(lo,hi) in zip((w,d,n),LIMITS[number]))
            and n==int(n) and changes in range(5) and stage in range(1,7)):
        raise ValueError("outside family 142 limits")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    pitch={H:3.691,T23:2.81,T17:2.777,V3:2.653,V7:2.64,V4:3.044}.get(number,P)
    base={K7:.582,H:.319,T23:.432,T17:.627,V3:.203,V7:.249,V4:.27,S20:1.021}[number]
    wall={K7:"#d9bf92",H:"#f1ebde",T23:"#c5b7a3",T17:"#d9d1c5",
          V3:"#b8a693",V7:"#bdb29f",V4:"#e9e7da",S20:"#e0c88f"}[number]
    h=n*pitch+base

    def basis(x,z,theta=0):
        c,s=math.cos(theta),math.sin(theta)
        def f(u,y,t,a,b,q,color,tag="wall",finish=None):
            assert min(a,b,q)>0,(a,b,q,tag)
            rows.append([round(v,5) for v in (x+c*u+s*t,y+b/2,z-s*u+c*t,a,b,q)]
                        +[color,tag,0,0,theta]+([{"finish":finish}] if finish else []))
        def offset(u,t,turn=0):
            return basis(x+c*u+s*t,z-s*u+c*t,theta+turn)
        f.offset=offset
        f.point=lambda u,y,t:(x+c*u+s*t,y,z-s*u+c*t)
        return f

    def pane(f,u,y,a,b=1.5,t=0,paint=CREAM):
        f(u,y-.04,t+.038,a+.124,b+.113,.108,paint,"frame")
        f(u,y,t+.098,a,b,.059,GLASS,"pane","clear")
        f(u,y,t+.128,.056,b,.048,paint,"mullion")

    def tri(a,b,c,paint):
        for p in (a,b,c):mesh["xyz"].extend(p)
        mesh["colors"].append(paint)

    def quad(a,b,c,d,paint):
        tri(a,b,c,paint)
        tri(a,c,d,paint)

    def roof_field(f,L,D,y,rise,paint,hip):
        # Four eaves in the local frame with an optional hipped end.
        l,r=-L/2,L/2
        a,b=-D/2,D/2
        p=f.point
        A,B,C,E=p(l,y,a),p(l,y,b),p(r,y,b),p(r,y,a)
        tip=min(hip,L*.399)
        U,V=p(l+tip,y+rise,0),p(r-tip,y+rise,0)
        quad(A,U,V,E,paint)
        quad(B,C,V,U,paint)
        tri(A,B,U,paint if hip else wall)
        tri(E,V,C,paint if hip else wall)
        f(0,y+rise-.044,0,L-2*tip+0,.118,.181,paint,"ridge")


    def entrance(f,u,span,paint):
        y=.116
        if stage>=5 and number in (K7,S20):
            lift=.456 if number==K7 else .799
            for k in range(4):
                f(u,0,.491+.265*k,span+.415,lift*(4-k)/4,.991,STONE,"step")
            y=lift
        b=min(3.92,span-.082)
        f(u,0,.131,b,2.89,.291,DARK,"portal")
        f(u,y,.278,b-.266,2.605-y,.083,GLASS,"pane","clear")
        f(u,y,.328,.078,2.607-y,.115,CREAM,"mullion")
        f(u,2.694,.711,b+.116,.203,1.553,paint,"canopy")
        if stage>=5 and number in (K7,S20):
            if number==K7:lunette(f,u,2.878,1.152,.736,1.442,CREAM)
            else:
                mono(f.offset(u+span/2+1.681,.523,math.pi/2),1.03,3.415,0,.644,STONE)
        else:f(u,0,.616,b+.144,y,1.296,STONE,"step")
        if stage>=5:
            f(u,2.191,.323,b-.141,.092,.11,paint,"transom")
            f(u,2.651,.948,b*.473,.051,.172,CREAM,"light")
        for s in (-1,1):
            f(u+s*(b/2-.097),0,.315,.161,2.794,.62,paint,"jamb")
            f(u+s*.161,.877+y,.377,.048,.522,.129,CREAM,"pull")

    def faces(f,L,D):
        for j,(x,z) in enumerate(((0,D/2),(L/2,0),(0,-D/2),(-L/2,0))):
            yield f.offset(x,z,j*math.pi/2),j,(D if j%2 else L)

    def resident(g,x,y,t,L):
        key=(round(x*37)+round(y*31)+round(x*y)+number)%131
        if not changes:return
        if key%17<changes*3:
            drop=(key%4)*.277+.332
            g(x,y+1.341-drop,t+.148,L+.044,drop,.074,CREAM if key%3 else PALE,"blind")
        if key%13<changes:
            u=x+.154*L
            g(u,y-.691,t+.151,.734,.482,.343,PALE,"condenser")
            g(u-.124,y-.658,t+.333,.411,.436,.059,STONE,"grille")
            for sign in (-1,1):g(u+sign*.252,y-.749,t+.166,.059,.079,.369,DARK,"bracket")





    def cap(g,x,z,y,B,D,rise,paint):
        g(x,y,z,B,rise,D,STONE,"room")
        g(x,y+rise-.041,z,B+.179,.141,D+.191,paint,"cap")
        for sign in (-1,1):
            g(x+sign*(B*.5-.062),y+rise+.08,z,.127,.141,D+.091,paint,"coping")
            g(x,y+rise+.08,z+sign*(D*.5-.055),B,.139,.118,paint,"coping")

    def mono(g,B,D,y,rise,paint):
        # A closed slant on the local Z axis. A negative rise reverses the rake.
        x,z=B/2,D/2
        p=g.point
        a,b=y+max(rise,0)+.176,y+max(-rise,0)+.176
        top=[p(-x,a,-z),p(-x,b,z),p(x,b,z),p(x,a,-z)]
        low=[(u,y,v) for u,_,v in top]
        quad(*top,paint)
        quad(*reversed(low),wall)
        for k in range(4):quad(top[k-1],low[k-1],low[k],top[k],wall)
        for sign,t in ((-1,a),(1,b)):g(0,t-.038,z*sign,B+.074,.098,.153,paint,"flashing")

    def vent(g,x,z,y,rise):
        g(x,y,z,.462,rise,.497,STONE,"flue")
        g(x,y+rise-.041,z,.571,.091,.564,DARK,"vent")
        g(x,y+rise+.041,z,.591,.085,.597,PALE,"cap")


    def opening(g,x,y,L,b=1.381):
        pane(g,x,y,L,b)
        if stage>=5:
            g(x,y-.088,.092,L+.204,.092,.225,STONE,"sill")
            if number in (K7,S20,T17,T23) and b>1.3:resident(g,x,y,0,L)
            if number in (V3,V7,V4) and L>1.301:
                g(x,y+b*.718,.132,L,.045,.089,PALE,"transom")
                if changes and (abs(round(23*x+y))+number)%11<changes:
                    g(x,y,.155,L,b,.078,COCOA,"blind")

    def lunette(g,u,y,b,rise,depth,paint):
        for i in range(20):
            a,A=math.pi*i/20,math.pi*(i+1)/20
            x,Y=u+b*math.cos(a),y+rise*math.sin(a)
            X,Z=u+b*math.cos(A),y+rise*math.sin(A)
            p=g.point
            tri(p(u,y,depth),p(x,Y,depth),p(X,Z,depth),paint)
            quad(p(x,Y,depth),p(x,Y,-.016),p(X,Z,-.016),p(X,Z,depth),PALE)
        g(u,y-.068,depth/2,b*2+.055,.087,depth+.093,PALE,"archbase")
        g(u,y,depth,.063,rise,.063,PALE,"divider")

    def structure(f):
        f(0,0,0,w*.811 if number==H and stage>=3 else w,base,d,STONE,"plinth")
        if number in (V3,V7,V4,T17,T23):barrack(f)
        elif number==H:hall(f)
        else:apartments(f)

    def barrack(f):
        gallery=number in (T17,T23)
        wing=number==V4
        depth=d*(.71 if wing else 1)
        core=f.offset(0,(d-depth)*.5)
        core(0,base,0,w,h-base,depth,wall)
        rise=depth*(.119 if gallery else .094)
        paint={V3:"#776d64",V7:"#655e5a",V4:"#695848",T17:"#77645a",T23:"#786e6b"}[number]
        core(0,h,0,w+.61,.159,depth+.733,COCOA,"eaves")
        roof_field(core,w+.65,depth+.788,h+.154,rise,paint,0)
        if wing:
            shed=f.offset(0,-depth*.5)
            shed(0,base,0,w,h-base,d-depth,wall)
            mono(shed,w+.389,d-depth+.234,h,-.259,paint)
            opening(core.offset(-w/2,0,-math.pi/2),-.134*depth,base+.984,1.429)
            opening(shed.offset(-w/2,0,-math.pi/2),0,base+1.084,1.93)
        if stage>=3:
            if gallery:
                g=f.offset(0,-d/2,math.pi)
                g(0,h-.168,.94,w+.511,.156,2.112,COCOA,"eaves")
                mono(g.offset(0,.957),w+.512,2.065,h-.015,.421,"#8a5741")
            if number==V7:
                lean=f.offset(.331*w,d/2+.786)
                lean(0,0,0,.338*w,base+pitch-.237,1.572,wall)
                mono(lean,.338*w+.216,1.799,base+pitch-.24,.399,paint)
                if stage>=5:
                    entry=lean.offset(0,.786)
                    entry(.091*w,0,.022,1.223,2.11,.144,COCOA,"door")
                    opening(entry,-.061*w,.988,1.922,.996)
            if stage>=5 and wing:
                end=core.offset(-w/2,0,-math.pi/2)
                for i in range(4):end(0,.28+.19*i,.044,depth,.022,.091,PALE,"course")
                end(-.134*depth,base+.979,.172,1.489,1.399,.053,DARK,"blind")
            if not gallery:
                for s in (-1,1):
                    end=core.offset(s*(w/2+.322),0,s*math.pi/2)
                    for k in range(-30,31):
                        u=k*depth/62
                        end(u,h+.141,0,depth/61.9,rise*(1-abs(u)*2/(depth+.786)),.067,COCOA,"gable")
        if stage>=4:
            if stage>=5 and not wing:
                g=f.offset(0,-d/2,math.pi)
                g(0,0,.621,w,base,1.415,STONE,"porch")
                for k in range(3):g(0,0,1.409+k*.257,2.617,base*(3-k)/4,.353,STONE,"step")
                g(0,h-.196,1.275,w,.23,.197,COCOA,"beam")
                for s in (-1,1):
                    g(s*(w/2-.078),0,.017,.106,h,.205,DARK,"rainpipe")
            if gallery:
                # Seven alternating short stacks on 17 and a red side extension at 23.
                count=round(w/(3.883 if number==T17 else 3.415))
                for k in range(count):
                    vent(core,((k+.5)/count-.5)*w,(-1)**k*.048*d,h,rise+.798)
                if number==T23:
                    end=f.offset(-w/2, .241*d,-math.pi/2)
                    end(0,0,1.061,.406*d,base+pitch-.137,2.164,wall)
                    mono(end.offset(0,1.061),.406*d+.319,2.373,base+pitch-.14,.558,BRICK)
                    if stage>=5:
                        end(0,0,2.152,1.662,2.274,.082,COCOA,"door")
                        end(0,1.612,2.207,1.374,.42,.074,DARK,"screen")
            elif not wing:
                # Shed roof over the dowel-supported circulation gallery.
                g=f.offset(0,-d/2,math.pi)
                mono(g.offset(0,.776),w+.537,1.946,h-.096,.369,paint)
                count=round(w/4.32)
                for k in range(count):
                    x=((k+.5)/count-.5)*w
                    for t in ((-.311,.147) if (k+number)%3==0 else (-.311,)):
                        vent(core,x,t*d,h,rise*(1-2*abs(t))+.528)
        for g,j,L in faces(f,w,d):
            if j%2:continue
            count=round(w/(3.74 if gallery else 3.19))
            step=w/count
            for i in range(n):
                y=base+i*pitch
                for k in range(count):
                    x=-L/2+(k+.5)*step
                    if stage>=5 and j==2 and (gallery or (not wing and k%3==number%3)):
                        u=x-step*(.273 if gallery else .285)
                        g(u,y,.096,.93,.124,.324,STONE,"threshold")
                        g(u,y+.123,.128,.86,1.11,.059,"#b19b7c" if gallery else COCOA,"panel")
                        g(u+.302,y+.926,.176,.143,.044,.093,PALE,"latch")
                    if stage>=4 and j==2 and not gallery and not wing and k%3==number%3:
                        pane(g,x-step*.285,y+.081,.822,2.18,0,COCOA)
                        opening(g,x+.176*step,y+1.201,step*.417,.973)
                        continue
                    if stage>=4 and wing and j==0 and k==count//2 and not i:
                        entrance(g,x,2.261,COCOA)
                        continue
                    if stage>=3:
                        if j==2 and gallery:
                            pane(g,x-step*.273,y+.11,.932,2.169,0,COCOA)
                            opening(g,x+.144*step,y+.991,.363*step)
                            continue
                        if number==V7 and j==0 and i==0 and x>.123*L:continue
                    opening(g,x,y+(.962 if gallery else 1.226),step*(.488 if gallery else .582),
                            1.353 if gallery else .932)
                if i and j==2:
                    g(0,y-.197,.663,L,.202,1.422,STONE,"gallery")
                    if stage>=3:
                        g(0,y+.972,1.268,L,.078,.075,DARK,"rail")
                        g(0,y+.116,1.268,L,.058,.075,DARK,"rail")
                        for k in range(count*17):g((k+.5)*step/17-L/2,y,1.268,.038,1,.038,DARK,"picket")
                if stage>=3 and j==2 and not wing:
                    for k in range(count+1):
                        x=k*(L-.16)/count-L/2+.08
                        g(x,y,1.275,.153,pitch,.17,STONE,"support")

    def hall(f):
        f(0,base,0,w*.811,h-base,d,wall)
        for s in (-1,1):
            wing=f.offset(s*.411*w,-.069*d)
            if stage>=3:wing(0,0,0,.178*w,base,d*.232,STONE,"plinth")
            wing(0,base,0,.178*w,h-base,d*.232,PALE)
            for i in range(n):
                for a in (-1,1):
                    opening(wing.offset(0,a*d*.116,math.pi if a<0 else 0),0,base+i*pitch+1.13,.728)
        q=f.offset(.206*w,.356*d)
        q(0,base+pitch,0,.588*w,h-base-pitch,d*.288,wall if stage<3 else "#ede0c6")
        if stage>=3:
            q(0,base+pitch+.004,.568,.588*w,h-base-pitch,.288*d, "#ede0c6")
            q(0,h,.568,.588*w+1.148,.168,d*.288+1.205,COCOA,"eaves")
        for g,j,L in faces(f,.811*w,d):
            for i in range(n):
                y=base+i*pitch
                if j==0:
                    if i:
                        for k in (-.187,-.099,.185,.273):
                            opening(f.offset(0,d/2+(.568 if stage>=3 and k>0 else 0)),k*w,y+1.538,.609,1.235)
                elif j==2:
                    for k in (-.32,0,.32):opening(g,k*L,y+1.114,1.46)
                else:
                    for k in (-.423,-.318,-.23,-.163,.086,.162,.247,.322,.394,.463):
                        if stage>=4 and (k==-.163 or (j==3 and k==.162 and not i)):continue
                        if j==1 and k>.211 and not i:continue
                        side=g.offset(0,.0945*w if j==1 and k>.211 else 0)
                        opening(side,-k*L if j==1 else k*L,y+1.212,.972,1.445)
        if stage>=5:
            for i in range(2):
                front=f.offset(-.336*w,d/2)
                front(0,.263+.784*i,.167,.89,.639,.382,PALE,"condenser")
                front(-.103,.31+.784*i,.359,.552,.54,.094,STONE,"grille")
            for sign in (-1,1):
                f(sign*.403*w,0,-.501*d,.147,h,.125,COCOA,"rainpipe")
                f(sign*.408*w,0,.062*d,.155,h,.164,COCOA,"rainpipe")
        if stage>=4:
            c=q.offset(-.117*w,.568)
            c(0,h,0,.856*w,.421,.288*d+.736,"#e8d7bf","attic")
            roof_field(c,.923*w,.288*d+1.276,h+.41,1.867,"#ac594c",.239*w)
            for s in (-1,1):
                roof_field(f.offset(.303*w*s,-.069*d),.472*w,.232*d+.682,h+.162,1.447,"#b55343",.11*w)
            entrance(f.offset(-.4055*w,.162*d,-math.pi/2),0,2.21,STONE)
        f(0,h,0,.811*w+.972,.172,d+1.078,COCOA,"eaves")
        roof_field(f.offset(0,0,math.pi/2),d+1.131,.811*w+1.023,h+.165,2.426,BRICK,w*.352)
        q(0,h,0,.588*w+.717,.158,d*.288+.743,COCOA,"eaves")
        for s in (-1,1):f(s*.411*w,h,-.069*d,.178*w+.498,.17,d*.232+.644,COCOA,"eaves")

    def bow(g,x,y,span):
        # A straight front with quarter-ellipse corners.
        c=g.offset(x,0)
        p=c.point
        depth=1.48 if number==S20 else 1.065
        level=round((y-base)/pitch)
        if stage>=6 and number==S20 and x<0 and level==1 and changes:
            mono(c.offset(0,.847),span+.186,1.763,y+2.219,.292,"#566860")
            c(0,y+2.172,1.685,span+.214,.261,.125,"#495952","valance")
        path=[]
        for sign in (-1,1):
            for i in range(6):
                a=(i if sign<0 else 5-i)*math.pi/10
                path.append((sign*span*(.273+.227*math.cos(a)),depth*math.sin(a)))
        for (u,v),(U,V) in zip(path,path[1:]):
            m=c.offset((u+U)/2,(v+V)/2,math.atan2(v-V,U-u))
            b=math.hypot(u-U,v-V)
            m(0,y-.211,0,b+.045,.956,.139,wall,"parapet")
            m(0,y+.947,0,b+.025,.053,.066,PALE,"rail")
            m(0,y+.719,0,.041,.242,.051,PALE,"post")
            if stage>=5:
                key=(round(x*19)+round(y*47)+number)%17
                for s in (-1,1):m(s*b*.36,y+.719,0,.031,.25,.045,PALE,"picket")
                if stage>=6 and number==S20:
                    if x<0 and level in (1,4):key=15 if level==1 else 0
                    elif 0<x<.1*w:key=0 if level==2 else 16
                if changes and key<changes*2 and y<h-pitch-.02:
                    m(0,y+.728,0,b+.029,pitch-.894,.067,GLASS,"pane","clear")
                    m(0,y+.742,.023,.052,pitch-.868,.078,CREAM,"mullion")
                elif changes and key==5:
                    m(0,y+.19,.057,b+.042,.527,.049,"#8aaba4","screen")
            tri(p(0,y+.012,0),p(u,y+.012,v),p(U,y+.012,V),STONE)
            tri(p(0,y-.198,0),p(U,y-.198,V),p(u,y-.198,v),CREAM)
        pane(c,0,y+.118,span*.605,2.127)

    def long_side(selface,L):
        g=selface
        mid=(.104 if stage>=5 and g.point(0,0,0)[0]>0 else -.104)*L
        span=min(3.21,L*.119)
        for i in range(n):
            y=base+i*pitch
            for sign in (-1,1):
                x=mid+sign*.136*L
                if i:bow(g,x,y,span)
                else:opening(g,x,y+.926,1.52)
                if i:opening(g,mid+sign*.034*L,y+.912,1.05)
                a,b=(mid+.21*L,L/2-1.6) if sign>0 else (-L/2+1.6,mid-.21*L)
                count=max(1,round((b-a)/1.873))
                for k in range(count):
                    opening(g,a+(k+.5)*(b-a)/count,y+.872,min(.95,(b-a)/count*.611))

    def sarlo(selface,L):
        g=selface
        for i in range(n):
            y=base+i*pitch
            for u in (-.351,.044,.417):
                if i or u!=.044:bow(g,u*L,y,min(3.445,L*.134))
            for u in (-.462,-.232,.189,.301):
                opening(g,u*L,y+.94,min(L*.052,1.32))
            for u in (-.126,-.061):
                pane(g,u*L,y+.004,.043*L,pitch-.126,0,STONE)
        if stage>=6:
            for x in (-.162,-.028):
                g(x*L,base,.251,.023*L,h-base,.531,"#d4ba82","stairReveal")
            g(-.093*L,0,.097,.113*L,base,.223,"#887769","base")
        g(-.093*L,base,.173,.021*L,h-base,.399,wall,"fin")

    def apartments(f):
        kosta=number==K7
        cut=1.54 if kosta else 1.222
        f(0,base,0,w,h-base,d-2*cut,wall)
        for g,j,L in faces(f,w,d):
            if j==1 and not kosta:continue
            if stage>=3 and kosta and j%2:
                long_side(g,L)
            elif j%2:
                count=round((L-2*cut)/3.2)
                for k in range(count):
                    x=((k+.5)/count-.5)*(L-2*cut)
                    for i in range(n):opening(g,x,base+i*pitch+.903,1.58)
            elif kosta:
                inner=g.offset(0,-cut)
                if stage>=6:
                    inner(0,base,.004,.164*w,h-base,.032,"#b09a82","recess")
                    g(0,h-.154,0,w+.341,.132,d*.022,PALE,"cornice")
                for s in (-1,1):
                    g(s*.228*w,base,-.5*cut,.293*w,h-base,cut,wall)
                    for i in range(n):
                        y=base+i*pitch
                        opening(inner,s*.047*w,y+1.147,.652,.935)
                        opening(g,s*.184*w,y+.911,1.016)
                        opening(inner,s*.437*w,y+.225,1.621,2.122)
                        g(s*.437*w,y-.107,-cut*.5,.126*w,.183,cut+.162,wall,"balcony")
                        if stage>=3:
                            r=s*.437*w
                            if stage>=6 and s==1 and i==n-2 and changes:
                                mono(g.offset(r,.421),.126*w+.037,.928,y+2.256,.254,CREAM)
                                g(r,y+2.232,.877,.126*w+.061,.269,.079,PALE,"valance")
                                for side in (-1,1):
                                    g(r+side*.056*w,y+2.214,-.348,.056,.079,2.489,PALE,"batten")
                            elif stage>=5 and changes and (number+i*7+s)%9<changes:
                                pane(g,r,y+.676,w*.116,pitch-.727,-.147)
                            if stage>=5 and changes and (number+i*17+s)%7<(changes+2 if stage>=6 else changes):
                                g(s*.254*w,y+1.617,.174,.722,.463,.411,PALE,"condenser")
                                g(s*.254*w,y+1.638,.386,.402,.411,.043,STONE,"grille")
                            g(r,y,-.041,.126*w,.61,.143,wall,"parapet")
                            for a in range(3):g(r,y+.59+a*.194,.016,.126*w,.057,.086,PALE,"rail")
                            for sign in (-1,1):
                                g(r+sign*.057*w,y+.492,.014,.061,.551,.075,PALE,"post")
                            g(s*(.5*w-.053),y,-cut/2,.11,.953,cut,wall,"return")
            elif stage>=3:
                g(0,base,-cut*.5,L,h-base,cut,wall)
                sarlo(g,L)
            else:
                g(0,base,-cut*.5,L,h-base,cut,wall)
                for x in (-.414,-.23,-.077,.042,.192,.301,.422):
                    for i in range(n):opening(g,x*L,base+i*pitch+.918,1.251)
        if stage>=4:
            if kosta:
                # The transverse gable steps above the longitudinal ridge.
                roof_field(f.offset(0,0,math.pi/2),d+.472,w+.583,h,2.111,BRICK,0)
                c=f.offset(0,-.104*d)
                L=min(.466*d,13.43)
                c(0,h-.03,0,w+.384,.432,L,"#d4b989","attic")
                roof_field(c,w+.697,L+.225,h+.383,2.131,"#a84f42",0)
                for k,s in enumerate((-.393,-.282,-.023,.113,.248)):
                    vent(f,(-1 if k%2 else 1)*w*.114,d*s,h,2.823)
                for s in (-1,1):
                    vent(f,-.318*w,s*.203*d,h,2.112)
                if stage>=5:
                    for s in (-1,1):
                        lunette(f.offset(0,s*(d/2+.236),0 if s>0 else math.pi),0,h+.317,1.246,.816,.048,DARK)
                        lunette(f.offset(s*(w/2+.3485),-.104*d,s*math.pi/2),0,h+.616,1.473,.729,.047,DARK)
                g=f.offset(w/2,-.104*d,math.pi/2)
                entrance(g,0,2.389,PALE)
            else:
                cap(f,.082*w,-.112*d,h,.124*w,.775*d,2.521,"#b7b2ac")
                roof_field(f,w,d+.248,h,2.253,BRICK,d*.39)
                for u,v in ((-.267,.186),(-.081,-.178),(-.221,-.256),(.233,-.133),(.226,.14),(.363,-.187)):
                    vent(f,u*w,v*d,h,2.618-.5*abs(v))
                entrance(f.offset(0,-d/2,math.pi),.044*w,2.897,STONE)
        elif kosta:roof_field(f.offset(0,0,math.pi/2),d+.472,w+.583,h,2.111,BRICK,0)
        else:roof_field(f,w,d+.248,h,2.253,BRICK,d*.39)
        f(0,h-.154,0,w,.158,d,wall,"band")

    f=basis(0,0)
    if stage>=2:structure(f)
    else:
        f(0,0,0,w,h,d,wall)
        f(0,h,0,w,.156,d,DARK,"roof")
        for j in range(4):
            span=d if j%2 else w
            side=f.offset(*[(0,d/2),(w/2,0),(0,-d/2),(-w/2,0)][j],j*math.pi/2)
            bays=max(1,round(span/3.11))
            for a in range(bays):
                u=span*((a+.5)/bays-.5)
                for i in range(n):
                    pane(side,u,base+.871+i*pitch,1.52)
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,PALE,"roofMesh",0,0,0,mesh])
    return rows





def closeups(number,w,d,n):
    t=number not in (H,V4)
    z=(-1 if t else 1)*(d/2+13)
    h=n*(3.69 if number==H else P)
    views=[[0,1.882,z,180 if t else 0,2,47],[0,h*.577,z,180 if t else 0,1,39],
           [.222*w,h+18,.436*d+16,-18,-38,57],[-.244*w,h+16,-.479*d-14,153,-34,54]]
    if number==K7:views[:2]=[[w/2+14,1.8,-.104*d,-90,3,44],[0,h*.5,d/2+14,0,3,44]]
    if number==V4:views[1]=[-w/2-14,1.85,0,90,3,44]
    if number==H:views[1]=[w/2+15,2,0,-90,5,55]
    return views
