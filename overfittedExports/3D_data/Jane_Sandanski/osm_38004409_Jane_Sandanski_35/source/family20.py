"""Jane Sandanski blocks 25, 23, 21 and 35. Local coordinates in metres."""
import math

STREET="Jane Sandanski"
PLANS={25:("osm_38003215",68.35,21.86,8,-54.94),
       23:("osm_284497929",42.8,18.74,4,-54.0),
       21:("osm_38003209",99.54,13.16,4,36.67),
       35:("osm_38004409",122.88,26.28,8,218)}
VIEWS={25:[5,13,7],23:[0,1,2],21:[3,17,2],35:[0,3,5]}
WHITE="#e9e9df"
MINT="#b1c2a8"
CREAM="#dfdfd1"
STONE="#a9a9a0"
PINE="#647268"
DARK="#4b514a"
GLASS="#637781"


def closeups(num,w,d,n):
    entry={35:.22,25:8.54,23:0,21:0}[num]
    # Extra orbit beyond the end wall. The unchanged capture row 3 grazes that face.
    diagnostic=[[.4611*w+8.2,2.4,.546*d+15.2,-34,24,90]] if num==35 else []
    return [[entry,2.2,d*.5+9,0,1.8,34],
            [entry+6,n*1.68,d*.5+11,-12,0,37],
            [entry+11,n*2.9+21,18,-32,-48,52],
            [entry-13,n*2.9+21,-18,146,-48,52]]+diagnostic


def build(number,width=None,depth=None,levels=None,changes=2,stage=6):
    _,W,D,N,_=PLANS[number]
    w=W if width is None else width
    d=D if depth is None else depth
    n=N if levels is None else levels
    if not (19<=w<=155 and 11<=d<=36 and 3<=n<=20 and int(n)==n and 0<=changes<=4 and (stage in (1,2,3,4,5,6) or stage==7 and number==35)):
        raise ValueError("outside family 20 bounds")
    traced=stage==7
    if traced:stage=6
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    p=2.86
    h=p*n+.48

    def box(x,y,z,L,H,T,col=WHITE,tag="wall",finish=None):
        assert min(L,H,T)>0,(L,H,T,tag)
        row=[round(q,5) for q in (x,y+H/2,z,L,H,T)]+[col,tag,0,0,0]
        if finish:row.append({"finish":finish})
        rows.append(row)

    def facing(x,z,s,end=False):
        def f(u,y,v,L,H,T,col=WHITE,tag="wall",finish=None):
            if end:box(x+s*v,y,z+u,T,H,L,col,tag,finish)
            else:box(x+u,y,z+s*v,L,H,T,col,tag,finish)
        return f

    def pane(f,u,y,L,H=1.48,v=0):
        f(u,y-.065,v+.052,L+.12,H+.126,.117,WHITE,"frame")
        f(u,y,v+.136,L,H,.063,GLASS,"pane","clear")
        f(u,y,v+.18,.052,H,.057,WHITE,"mullion")

    def block(x,z,L,T,j,total):
        box(x,0,z,L,h,T,MINT if j%2 else CREAM)
        box(x,h,z,L,.22,T,STONE,"cap")
        for t in (-1,1):
            f=facing(x,z+t*T/2,t)
            bays=max(2,round(L/3.2))
            for i in range(bays):
                u=(i+.5-bays/2)*L/bays
                for k in range(n):pane(f,u,1.31+k*p,1.62)
            if j==(0 if t<0 else total-1):
                e=facing(x+t*L/2,z,t,True)
                for k in range(n):pane(e,0,1.4+k*p,.94)
    def quad(A,B,C,D,color):
        for pt in (A,B,C,A,C,D):mesh['xyz'].extend(pt)
        mesh['colors'].extend((color,color))

    def plane(x,L,z1,z2,H,rise,col):
        a,b=x-L/2,x+L/2
        l,r=sorted((z1,z2))
        A,B,C,D=(a,H,l),(b,H,l),(b,H,r),(a,H,r)
        y0,y1=H+.16+(rise if z1==l else 0),H+.16+(rise if z1==r else 0)
        E,F,G,J=(a,y0,l),(b,y0,l),(b,y1,r),(a,y1,r)
        for points,tint in [((E,J,G,F),col),((A,B,C,D),STONE),
                            ((A,E,F,B),WHITE),((D,C,G,J),WHITE),
                            ((A,D,J,E),CREAM),((B,F,G,C),CREAM)]:
            quad(*points,tint)
        box(x,H+.021,z2,L,.168,.135,DARK,"fascia")

    def roof_color(j,side,t,count):
        cells={25:("ddgggbss","dggggsss"),23:("sssssS","sssrrr"),
               21:("rscscrrrrdccss","rccrrssrrdddss"),
               35:("ssdggsssssgs","ssrdcsscssss")}[number][int(t>0)]
        k=round((j*2+(side>0))*(len(cells)-1)/(2*count-1))
        return {"r":"#a56257","g":"#789083","b":"#455666","d":"#626b72",
                "s":"#ada69b","S":"#b9b2a1","c":"#c2bbac"}[cells[k]]

    def entry(f,L,large):
        width=min(L*.686,2.14)
        pane(f,0,.225,width,2.327)
        if stage>=5:
            f(0,2.609,.93,.544,.092,.331,"#f2e7c2","light")
            for sign in (-1,1):
                u=sign*(L/2-.078)
                f(u,.119,1.151,.06,.923,.071,DARK,"post")
                f(u,1.009,.579,.072,.062,1.205,DARK,"rail")
                f(sign*.226*width,.29,.198,.407*width,.223,.071,PINE,"kick")
                if number in (23,25):
                    f(u,2.658,.866,.14,.173,1.749,DARK,"verge")
            if number==23:
                f(0,2.81,.89,L+.12,.146,1.652,"#aa6553","hood")
        f(0,2.191,.191,width,.084,.085,DARK,"transom")
        for sign in (-1,1):
            f(sign*(width/2+.102),.14,.127,.148,2.511,.284,STONE,"jamb")
            f(sign*.11,1.05,.198,.043,.623,.136,DARK,"pull")
            f(sign*width*.441,2.537,.723,.112,.166,1.511,DARK,"bracket")
        f(0,.01,.675,L,.112,1.431,STONE,"step")
        f(0,.116,.402,L-.073,.101,.834,CREAM,"step")
        f(0,2.683,.79,L+.14,.147,1.715,PINE,"canopy")
        if large:
            f(0,2.651,1.601,L+.14,.638,.123,WHITE,"hood")
            f(0,3.271,1.601,L+.18,.083,.167,PINE,"cap")
        f(width/2+.102,1.142,.268,.108,.283,.111,DARK,"intercom")

    def fixtures(f,u,y,size,key):
        f(u,y+.836,.131,size+.197,.106,.315,WHITE,"sill")
        f(u,y+2.462,.1,size+.186,.124,.236,CREAM,"roller")
        if changes and key%9<changes*2:
            reach=.383+.257*(key%5)
            f(u,y+2.487-reach,.202,size+.068,reach,.067,"#d4d6ca","blind")
            f(u,y+2.463-reach,.22,size+.081,.042,.084,PINE,"hem")
        if changes and key%19<changes and size>.85:
            f(u,y+.193,.184,.731,.441,.392,WHITE,"condenser")
            for sign in (-1,1):
                f(u+.232*sign,y+.127,.163,.048,.077,.411,DARK,"bracket")
            for i in range(5):f(u,y+.248+.074*i,.389,.512,.041,.039,DARK,"grille")

    def section(x,z,L,T,j,total):
        core=min(3.28,L*.231)
        if stage>=4 and number==35:core=min(6.26,L*.368)
        wing=(L-core)/2
        inset=min(T*.14,1.58)
        tower=number==35
        start=(1.34 if stage>=4 else .72) if tower else -.77
        exposed=traced and w>=78 and .33<x/w+.5389<.88
        if exposed:
            start=(1.61,1.1,1.49,1.27)[j%4]
        box(x,0,z,core,h,T+2*start,WHITE if tower else MINT)
        if stage>=5:
            for t in (-1,1):
                q=facing(x,z+t*(T/2+start),t)
                for k in range(n):
                    q(0,k*p+.374,.031,core,.083,.086,STONE,"joint")
                if tower:
                    for side in (-1,1):
                        u=side*core*.296
                        q(u,.153,.332,.066,h-.161,.112,PINE,"leader")
                        for k in range(n):
                            q(u,k*p+.724,.277,.139,.058,.241,DARK,"clamp")
                    q(0,h-.253,.302,core+.141,.244,.837,PINE,"coping")
                elif number==25:
                    for side in (-1,1):
                        q(side*(core/2-.111),.46,.116,.169,h-.46,.249,WHITE,"rib")
        if stage<3:box(x,h,z,core,.27,T+2*start+.16,STONE,"core roof")
        else:
            box(x,h,z,core,.19,T+2*start+.17,STONE,"core roof")
            if tower or number==25:
                s=1 if tower or j%2 else -1
                rz=z+s*(T/2+start-1.6)
                H=1.84 if tower else 1.18
                length=core
                if exposed:
                    length=core*(.78,.93,.87,.96)[j%4]
                    rz-=(1.16,.19,.52,.33)[j%4]
                    H=(1.64,1.98,1.83,1.68)[j%4]
                    box(x,h+.19,rz-2.28,.68*length,.84,1.41,STONE,"service")
                    box(x,h+1.03,rz-2.28,.68*length+.15,.12,1.56,PINE,"cap")
                box(x,h+.19,rz,length,H,3.2,WHITE,"lift")
                box(x,h+.19+H,rz,length+.27,.14,3.52,PINE,"hood")
                for q in range(3):
                    box(x,h+H-.4+.154*q,rz+s*1.63,core*.57,.076,.124,DARK,"vent")
            else:
                plane(x,core,z,z+(T/2+start),h+.19,.42,"#a39588")
                plane(x,core,z,z-(T/2+start),h+.19,.42,"#9d9685")
        for t in (-1,1):
            main=facing(x,z+t*(T/2+start),t)
            if exposed and t>0:
                for sign in (-1,1):
                    main(core*.24*sign,p+.48,.435,core*.068,h-p-.48,.91,WHITE,"blade")
                    main(core*.485*sign,p+.48,.292,core*.03,h-p-.48,.62,WHITE,"blade")
                for k in range(1,n):
                    main(0,.48+k*p,.398,.48*core,.158,.82,WHITE,"sill")
                main(0,h-.176,.421,.56*core,.189,.913,WHITE,"lintel")
            for k in range(n):
                y=.48+p*k
                if stage>=4 and not k:
                    entry(main,min(3.84,core),tower)
                elif stage>=4 and tower:
                    for sign in (-1,1):
                        pane(main,core*.147*sign,y+.81,core*.139,1.52)
                        pane(main,core*.405*sign,y+.51,core*.088,1.94)
                        main(core*.296*sign,y-.48,.147,.152,p,.321,CREAM,"blade")
                elif k:
                    for side in (-1,1):pane(main,core*.247*side,y+.69,core*.267,1.67)
                else:pane(main,0,.24,core*.663,2.38)
        for side in (-1,1):
            u=x+side*(wing+core)/2
            passage=(stage>=4 and tower and w>=78 and abs((x+side*L/2)/w-.0706)<.002)
            gap=min(1.59,wing*.39) if passage else 0
            if stage==6:
                if passage:
                    # Move the passage to the left without increasing its width.
                    gap=min(wing*.492,1.59+side*.852)
                inset=min(T*.173,1.73 if tower else 1.48)
                if number==21:
                    inset=min(T*.17,(1.31,1.58,1.19,1.53)[(j+side)%4])
                if number==23:inset=min(T*.14,1.31 if j==0 else 1.54)
            well=stage==6 and number==25 and 0<j<total-1
            recess=min(1.47,T*.104) if well else 0
            if passage:
                box(u-side*gap/2,0,z,wing-gap,2.77,T-2*inset,CREAM)
                box(u,2.77,z,wing,h-2.77,T-2*inset,CREAM)
                box(u+side*(wing-gap)/2,.01,z,gap,.102,T,STONE,"walk")
                if stage>=5:
                    line=u+side*(wing/2-gap+.029)
                    box(line,.112,z,.068,2.659,T,"#696d66","lining")
                    box(line+side*(gap/2-.029),2.697,z,gap,.078,T,DARK,"soffit")
                    for t in (-1,1):
                        box(line+side*.382,2.661,z+t*T*.32,.321,.061,.55,"#e2d59a","light")
            elif well:
                # The satellite shows dark slots between two opposed rows of roof pitches.
                run=T/2-inset-recess
                for t in (-1,1):
                    box(u,0,z+t*(recess+run/2),wing,h,run,CREAM)
                    box(u,h-.148,z+t*recess,wing,.163,.161,DARK,"coping")
                box(u,0,z,wing,h-2*p,recess*2,CREAM)
                box(u,h-2*p,z,wing,.148,recess*2,"#696f68","lower roof")
                box(u,h-2*p+.14,z,wing,.043,.144,DARK,"channel")
            else:box(u,0,z,wing,h,T-2*inset,CREAM)
            for t in (-1,1):
                tone=MINT if tower or number==25 else CREAM
                L1=min(wing*.441,2.89)
                if stage>=3 and tower:L1=min(wing*.28,1.71)
                if exposed and t>0:
                    L1=min(wing*.343,2.24)
                room=wing-L1
                hand=side if stage<3 or not tower else -side
                mid=u-hand*L1/2
                bay=u+hand*room/2
                paint=(MINT if stage>=3 and tower else WHITE) if tower else tone
                if stage>=4 and number==25:paint=WHITE if (j+side+t)%3 else MINT
                if passage:
                    box(mid,2.77,z+t*(T-inset)/2,room,h-2.77,inset,paint)
                    box(mid-side*gap/2,0,z+t*(T-inset)/2,room-gap,2.77,inset,paint)
                else:box(mid,0,z+t*(T-inset)/2,room,h,inset,paint)
                f=facing(mid,z+t*T/2,t)
                g=facing(bay,z+t*(T/2-inset),t)
                if stage==6 and number==23 and not j and side<0 and t>0:
                    # Narrow projection below the first floor slab line.
                    Lporch=min(3.83,room+.63)
                    f(0,.01,1.19,Lporch,.148,2.52,STONE,"paving")
                    for sign in (-1,1):
                        f(sign*(Lporch/2-.117),.15,2.271,.124,2.709,.145,WHITE,"post")
                        f(sign*(Lporch/2-.117),2.735,1.141,.124,.168,2.368,PINE,"bearer")
                    f(0,2.883,1.253,Lporch+.095,.174,2.586,"#c4b8a2","porch roof")
                    f(0,2.812,2.497,Lporch+.126,.24,.135,CREAM,"fascia")
                for k in range(n):
                    y=.48+p*k
                    cnt=max(1,round(room/2.5))
                    if not passage or k:
                        if stage>=5 and tower:cnt=max(1,round(room/3.62))
                        for i in range(cnt):
                            q=(i+.5-cnt/2)*room/cnt
                            size=min(1.46,room/cnt*.5)
                            if stage>=5:
                                if tower:q-=side*room/cnt*.097
                                fixtures(f,q,y,size,number+5*j+t+side*7+k*3+i)
                            pane(f,q,y+.94,size)
                    if stage>=5:
                        if tower:
                            if not passage or k:f(side*(room*.5-.057),y-.33,.052,.109,p,.125,"#ced8c3","joint")
                            if y>1:
                                for sign in (-1,1):
                                    v=sign*(L1/2-.063)
                                    g(v,y-.117,.292,.109,.133,.613,STONE,"bracket")
                        if number==21:
                            f(0,y+.016,.041,room,.097,.097,"#c9b89f","belt")
                        if number==25:
                            f(.44*room*side,y-.423,.054,.121,p,.129,WHITE,"joint")
                    if stage==6 and number==21:
                        pane(g,-L1*.183,y+.23,L1*.333,2.18)
                        pane(g,L1*.204,y+.89,L1*.31,1.52)
                        if j in (total//2,total//2+1):
                            g(0,y+.063,inset,L1,.116,.094,"#b7b1a3","nose")
                    else:pane(g,0,y+.23,L1*.681,2.19)
                    g(0,y,inset/2,L1,.17,inset,WHITE,"slab")
                    if stage<3:
                        g(0,y+.17,inset-.069,L1,.896,.127,tone,"parapet")
                    else:
                        code=(j*7+side*2+t+number+3*k)%13
                        if stage>=4 and changes and (code<changes or k==0 and not tower):
                            g(0,y+.18,inset-.084,L1-.095,.875,.121,CREAM,"infill")
                            pane(g,0,y+1.116,L1-.188,1.547,inset-.192)
                            g(0,y+2.722,inset-.078,L1,.153,.187,WHITE,"head")
                            for sign in (-1,1):
                                g(sign*(L1/2-.056),y+.79,inset/2,.095,1.949,inset,GLASS,"pane","clear")
                                g(sign*(L1/2-.056),y+.78,inset-.044,.088,1.97,.086,WHITE,"jamb")
                            continue
                        if stage>=5 and changes and code%5<changes:
                            g(0,y+.972,inset+.014,L1*.624,.196,.231,"#a5765d","planter")
                            for sign in (-1,1):
                                g(sign*L1*.233,y+.932,inset-.056,.046,.179,.251,PINE,"hook")
                        if stage>=5 and changes and code in (4,8):
                            for sign in (-1,1):
                                g(sign*(L1/2-.079),y+2.773,inset/2,.095,.073,inset,DARK,"stay")
                            g(0,y+2.676,inset-.131,L1-.082,.147,.219,CREAM,"roller")
                            g(0,y+2.094,inset-.071,L1-.124,.612,.07,"#8b9784" if number!=23 else "#ac8b70","shade")
                        g(0,y+.17,inset-.061,L1,.207,.122,tone,"toe")
                        g(0,y+1.123,inset-.061,L1,.061,.083,DARK,"rail")
                        qty=max(5,round(L1/.189))
                        for q in range(qty):
                            g((q/(qty-1)-.5)*(L1-.1),y+.32,inset-.061,.036,.82,.039,DARK,"picket")
                        for sign in (-1,1):
                            v=sign*(L1/2-.06)
                            g(v,y+.17,inset/2,.117,.62,inset,tone,"return")
                            g(v,y+1.123,inset/2,.063,.061,inset,DARK,"rail")
                            for q in range(4):g(v,y+.73,inset*(q+.5)/4,.03,.42,.032,DARK,"picket")
            if stage<3:box(u,h,z,wing,.18,T+.186,STONE,"roof")
            else:
                ridge=z+(.044*T if number==23 else 0)
                for t in (-1,1):
                    reach=z+t*(T*.5+.186)
                    rise=min(1.34,T*.066) if not tower else .41
                    col=roof_color(j,side,t,total)
                    if well:ridge=z+t*recess
                    if stage>=5 and number==25 and j in (1,2):
                        # Secondary folded planes on the darker green strips.
                        folds=3
                        for q in range(folds):
                            mid=u+wing*((q+.5)/folds-.5)
                            diff=(.146 if q==1 else 0)
                            plane(mid,wing/folds,ridge,reach,h,rise+diff,col)
                            box(mid,h+rise+diff+.141,ridge,wing/folds,.064,.125,PINE,"rib")
                    else:plane(u,wing,ridge,reach,h,rise,col)
                    if stage>=5:
                        # Eave and downpipe stay adjacent to the solid room.
                        pos=u-side*(wing*.5-.146) if not tower else u+side*.211*wing
                        box(u,h-.037,reach,wing,.128,.198,PINE,"gutter")
                        if not tower:
                            box(pos,.133,reach-t*.126,.092,h-.144,.128,PINE,"downpipe")
                            for k in range(n):
                                box(pos,k*p+.418,reach-t*.131,.127,.066,.171,DARK,"clamp")
                        if number in (21,23):
                            for sign in (-1,1):
                                q=u+sign*wing*.436
                                A=(q-.028,h+rise+.174,ridge)
                                B=(q+.028,h+rise+.174,ridge)
                                C=(q+.028,h+.174,reach)
                                E=(q-.028,h+.174,reach)
                                quad(*((A,E,C,B) if t>0 else (A,B,C,E)),"#897a70")
                if stage>=4:
                    for t in (-1,1):
                        xpipe=u+side*wing*.183
                        reach=z+t*(T*.5+.186)
                        if well:ridge=z+t*recess
                        zv=ridge+(reach-ridge)*.341
                        top=h+.16+rise*.659
                        box(xpipe,top-.187,zv,.423,.872,.443,STONE,"flue")
                        box(xpipe,top-.088,zv,.621,.156,.651,DARK,"collar")
                        box(xpipe,top+.675,zv,.562,.118,.582,PINE,"cap")
                if well:
                    for t in (-1,1):
                        box(u,h+rise+.118,z+t*recess,wing,.124,.173,PINE,"ridge")
                else:box(u,h+rise+.118,ridge,wing,.124,.173,PINE,"ridge")
            if j==(0 if side<0 else total-1):
                e=facing(x+side*L/2,z,side,True)
                for k in range(n):
                    pane(e,0,1.41+k*p,.88)
                    if stage>=5:
                        e(0,k*p+1.295,.131,1.06,.099,.321,STONE,"sill")
                        if not tower:
                            for t in (-1,1):
                                q=t*(T/2-inset-.121)
                                e(q,k*p+.286,.081,.162,p,.178,WHITE,"pilaster")
                                if number in (25,23):
                                    pane(e,t*T*.193,k*p+1.47,.772,1.233)
                    if stage>=4 and tower:
                        for t in (-1,1):
                            v=t*T*.254
                            if stage==6:
                                v=t*T*(.247 if t>0 else .19)
                                if t<0 and k<n-2:
                                    pane(e,v,1.41+k*p,.853,1.39)
                                    e(v,1.293+k*p,.128,1.017,.087,.293,STONE,"sill")
                                    continue
                                if t>0:
                                    e(v-1.024,.423+k*p,.107,.116,p,.253,PINE,"rib")
                                    if changes and k in (2,4):
                                        pane(e,v,1.749+k*p,1.411,1.402,.697)
                                        for q in (-1,1):
                                            e(v+q*.757,1.738+k*p,.436,.084,1.53,.843,GLASS,"pane","clear")
                            pane(e,v,.794+k*p,1.25,2.117)
                            e(v,.49+k*p,.435,1.59,.138,.895,CREAM,"slab")
                            e(v,1.63+k*p,.831,1.59,.067,.06,DARK,"rail")
                            for q in range(-4,5):e(v+q*.178,.612+k*p,.831,.041,1.036,.051,DARK,"picket")
                            for q in (-1,1):
                                e(v+q*.766,1.62+k*p,.413,.061,.079,.871,DARK,"rail")
                                if stage>=5:
                                    for m in range(4):e(v+q*.766,.612+k*p,.128+m*.206,.047,1.047,.042,DARK,"picket")
                            if stage>=5 and k==n-1:
                                e(v,h-.16,.44,1.74,.146,.961,PINE,"hood")
    if stage==1:
        count=max(1,round(w/20))
        for j in range(count):
            block((j+.5-count/2)*w/count,0,w/count,d,j,count)
    else:
        count=max(1,round(w/{25:17,23:14,21:14.25,35:20.48}[number]))
        if stage>=3 and number==35 and w>=78:
            # Three actual OSM intervals along X. Each divided by its own width.
            widths=[]
            for frac in (.334,.551,.115):
                qty=max(1,round(w*frac/18.0))
                widths.extend([w*frac/qty]*qty)
            count=len(widths)
        for j in range(count):
            L=w/count
            x=(j+.5-count/2)*L
            v=(j+.5)/count
            if number==35:
                x-=w*.0389
                if stage>=3 and w>=78:
                    L=widths[j]
                    x=sum(widths[:j])+L/2-w*.5389
                    v=x/w+.5389
                back=-d*(.45 if .33<v<.88 else .201)
                front=d*(.546 if v>.88 else .325)
                z,T=(front+back)/2,front-back
            elif number==21:
                z=(.229 if .56<v<.862 else -.034)*d
                T=d*.947
            elif number==23:
                z=0
                T=d*(.945 if j%2==0 else .914)
            else:
                z=(-.116 if j==0 else .063)*d
                T=d*(.958 if j==0 else .821)
            section(x,z,L,T,j,count)
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
    return rows
