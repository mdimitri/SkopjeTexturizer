"""Jane Sandanski inner court blocks. Local +Z points away from the park."""
import math

STREET="Jane Sandanski"
PLANS={85:("osm_127328379",50.52,23.61,4,126.97),
       87:("osm_127328381",53.66,23.04,4,126.26),
       89:("osm_127329253",79.53,22.66,4,36.01),
       91:("osm_127328382",79.10,18.54,4,37.45),
       93:("osm_127328375",50.09,22.27,4,-53.74)}
# Most inventory photos here show the intervening row, not the target.
EXTRA_VIEWS={87:[("osm_127328378",7)],91:[("osm_488866604",4)],
             93:[("osm_127328385",6)]}
VIEWS={85:[8,7,0],87:[4,5,9],89:[3,6,2],91:[8,4,9],93:[9,0,10]}

WARM="#e8e1cf"
STONE="#cac8be"
IVORY="#f4f1e8"
PINE="#667668"
GLASS="#637580"
METAL="#464845"


def build(number,width=None,depth=None,levels=None,changes=2,stage=4):
    _,W,D,N,_=PLANS[number]
    w=W if width is None else width
    d=D if depth is None else depth
    n=N if levels is None else levels
    if not (20<=w<=130 and 14<=d<=36 and 3<=n<=20 and int(n)==n and 0<=changes<=4 and (stage in (1,2,3,4,5) or stage==7 and number==89)):
        raise ValueError("outside family 17 bounds")
    traced=stage==7
    if traced:stage=5
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    p=2.91
    h=p*n+.43
    count=max(1,round(w/26))
    span=w/count
    slot=min(3.21,span*.115)
    wing=(span-slot)/2
    accent={85:"#ddc6a9",87:"#c9b0a3",89:"#d7c7ae",91:"#cabca9",93:"#d9c4a4"}[number]

    def box(x,y,z,L,H,T,col=WARM,tag="wall",finish=None):
        assert min(L,H,T)>0,(L,H,T,tag)
        row=[round(q,5) for q in (x,y+H/2,z,L,H,T)]+[col,tag,0,0,0]
        if finish:row.append({"finish":finish})
        rows.append(row)

    def facing(x,z,s,end=False):
        def f(u,y,v,L,H,T,col=WARM,tag="wall",finish=None):
            if end:box(x+s*v,y,z+u,T,H,L,col,tag,finish)
            else:box(x+u,y,z+s*v,L,H,T,col,tag,finish)
        return f

    def pane(f,u,y,L,H=1.48,v=0):
        f(u,y-.065,v+.052,L+.12,H+.126,.117,IVORY,"frame")
        f(u,y,v+.136,L,H,.063,GLASS,"pane","clear")
        f(u,y,v+.18,.052,H,.057,IVORY,"mullion")

    def roof(x,z,L,T,H,r0,r1,color):
        # End elevations at 85 reveal opposed pitches separated at the landing.
        a,b=x-L/2,x+L/2
        l,r=z-T/2,z+T/2
        A,B,C,D=(a,H,l),(b,H,l),(b,H,r),(a,H,r)
        E,F,G,J=(a,H+r0,l),(b,H+r0,l),(b,H+r1,r),(a,H+r1,r)
        for points,tint in [((E,J,G,F),color),((A,B,C,D),STONE),
                            ((A,E,F,B),IVORY),((D,C,G,J),IVORY),
                            ((A,D,J,E),IVORY),((B,F,G,C),IVORY)]:
            v1,v2,v3,v4=points
            for v in (v1,v2,v3,v1,v3,v4):mesh["xyz"].extend(v)
            mesh["colors"].extend([tint,tint])
        for edge,rise in ((l,r0),(r,r1)):
            box(x,H+rise-.155,edge,L,.174,.146,METAL,"fascia")

    def tint(j,s,face,outside):
        # Finished red metal patches mapped in local axes. Separate small aprons.
        key=2*j+(s>0)
        if stage==5:
            if number==91 and key==4 and face>0 and not outside:return "#94736b"
            if number==93 and key==2 and face<0:return "#a75c57"
        red=(number==93 and (key==3 or key==2 and face>0)
             or number==87 and (key==0 and face>0 or key==1 and outside and face>0
                or key==2 and face<0 or key==3 and (not outside or face>0))
             or number==89 and j==2 and (s*face<0 or s<0 and outside)
             or number==91 and (key==2 and face<0 and outside or key==4 and face>0))
        return ("#a6645e" if red else "#a29e94") if outside else ("#9b5550" if red else "#908d83")

    def balcony(f,L,T,key):
        for k in range(n):
            y=.43+k*p
            if not k:
                pane(f,0,y+.87,L*.58)
                continue
            pane(f,-L*.2,y+.238,L*.314,2.14)
            pane(f,L*.176,y+.89,L*.355,1.49)
            f(0,y,T*.5,L,.167,T,IVORY,"slab")
            f(0,y+.17,T-.075,L,.866,.119,STONE,"apron")
            for side in (-1,1):
                f(side*(L/2-.056),y+.167,T/2,.11,1.04,T,STONE,"return")
                f(side*L*.417,y+.906,T-.05,.055,.321,.061,METAL,"post")
            f(0,y+1.191,T-.056,L,.068,.071,METAL,"rail")

            if stage>=3:
                code=(key+7*k)%19
                if changes and code<changes*2:
                    pane(f,0,y+1.069,L-.172,1.687,T-.186)
                    f(0,y+2.79,T-.112,L,.132,.179,IVORY,"head")
                    for side in (-1,1):
                        f(side*.247*L,y+1.04,T-.01,.063,1.78,.061,IVORY,"frame")
                        f(side*(L/2-.048),y+1.17,T*.5,.091,1.64,T,GLASS,"pane","clear")
                elif changes and code%5<changes:
                    f(0,y+.984,T+.057,L*.61,.264,.296,"#975f49","planter")
                    for side in (-1,1):f(side*L*.236,y+.964,T-.05,.045,.243,.279,METAL,"bracket")
                elif changes and code%3==0:
                    f(0,y+2.78,T-.124,L-.075,.156,.246,STONE,"roller")
                    for sign in (-1,1):f(sign*.41*L,y+2.8,T/2,.078,.073,T,METAL,"bracket")
                    f(0,y+2.22,T-.09,L-.136,.601,.087,"#b8a376","shade")
                if stage>=4:
                    if changes and code>=changes*2 and code%4 in (0,1):
                        finish={85:"#91a799",87:"#c9b9ac",89:"#d5ccad",91:"#9b9891",93:"#b89a84"}[number]
                        f(0,y+.245,T-.013,L-.164,.648,.069,finish,"infill")
                        for sign in (-1,1):f(sign*.166*L,y+.244,T+.021,.04,.65,.05,IVORY,"trim")
                    for sign in (-1,1):
                        f(sign*(L/2-.063),y+1.18,T/2,.075,.077,T,METAL,"rail")
                f(0,y+.034,T,L,.123,.089,PINE,"slab nose")
                for q in range(-4,5):f(q*L*.09,y+1.032,T-.073,.032,.17,.047,METAL,"picket")

    def stepped(x,z,L,T,j,s):
        end=(j==0 and s<0) or (j==count-1 and s>0)
        # Longitudinal service strip, then two shorter end roofs flanking a recess.
        edge=x+s*L/2
        void=min(2.42,L*.28) if not end and number in (85,87,93) else L*.426
        court=not end and number in (85,87,93)
        if stage>=4 and court:
            void=L*{85:.458,87:.435,93:.469}[number]
        if traced:
            void=L*({(0,1):.396,(1,-1):.363,(1,1):.391,(2,-1):.477,(2,1):.481}.get((j,s),.43))
        rib=L-void
        inner=x-s*void/2
        bz=min(1.42,L*.15)
        slotZ=min(4.14,T*.261)
        if traced and not end:
            slotZ=min(T*.31,5.06 if (j,s)==(2,-1) else 4.19)
        box(inner,0,z,rib,h,T-2*bz,accent)
        if stage>=4:
            box(inner,h+min(1.04,T*.047)+.268,z,rib,.081,.31,"#696966","ridge")
            if court:
                # Close part of each return beneath a sloping service cap. Leave the centre open.
                neck=min(void*.57,2.77)
                rx=edge-s*(void-neck/2)
                box(rx,0,z,neck,h-.65,slotZ,STONE)
                cover="#9d5853" if number==93 and s<0 or number==87 and s>0 else "#938c80"
                roof(rx,z,neck,slotZ,h-.65,.24,.43,cover)
                gap=void-neck
                box(edge-s*gap/2,.01,z,gap,.104,slotZ,"#88867e","paving")
                box(edge-s*(gap-.102),.114,z,.202,.048,slotZ,METAL,"channel")
                for t in (-1,1):
                    box(edge-s*(gap-.08),.15,z+t*(slotZ/2-.102),.13,h-.65,.135,METAL,"drain")

        for t in (-1,1):
            mid=z+t*(T*.25+.16)
            height=.28+min(1.04,T*.047)
            r0,r1=(height,.19) if t==1 else (.19,height)
            roof(inner,mid,rib,T*.5+.32,h,r0,r1,tint(j,s,t,False))
            # The outer part of each main strip remains open in front of the glazing.
            width=min(3.35,rib*.57)
            q=rib-width
            room=inner-s*width/2
            bay=inner+s*q/2
            roomwall=facing(room,z+t*T/2,t)
            box(room,0,z+t*(T-bz)/2,q,h,bz,accent)
            for k in range(n):
                pane(roomwall,0,k*p+1.27,min(1.46,q*.55))
                if stage>=3:resident(roomwall,0,k*p+1.27,min(1.46,q*.55),number+5*k+j+3*s+t)
            if stage>=3:
                roomwall(-s*(q/2-.117),.1,.045,.089,h-.09,.118,"#817c74","drain")
                roomwall(0,.01,.025,q,.61,.079,STONE,"base")
                ridge=height-(height-.19)*.57
                stack(inner-.072*s*rib,h+ridge,z+t*T*.284)
                for k in range(1,5):
                    u=inner+rib*(k/5-.5)
                    lo=z
                    hi=z+t*(T*.5+.32)
                    A=(u-.026,h+height+.008,lo)
                    B=(u+.026,h+height+.008,lo)
                    C=(u+.026,h+.198,hi)
                    D=(u-.026,h+.198,hi)
                    points=(A,D,C,A,C,B) if t>0 else (A,B,C,A,C,D)
                    for pt in points:mesh["xyz"].extend(pt)
                    mesh["colors"].extend(["#87847c","#87847c"])
            balcony(facing(bay,z+t*(T/2-bz),t),width,bz,number+j*11+3*s+t)
            # No windows into the tight internal light wells.
            # The near shoulders stop short on alternate sides of each connection.
            # Only the narrow central part of the junction carries across the stagger.
            setback=0.
            if traced:
                setback=T*{(0,-1,-1):.086,(0,1,1):.121,(1,-1,-1):.113,
                           (1,1,1):.133,(1,1,-1):.04,(2,-1,-1):.059,
                           (2,-1,1):.124,(2,1,-1):.073}.get((j,s,t),0.)
            cut=(T-slotZ)/2-.38-setback
            center=z+t*(slotZ+cut)*.5
            tip=x+s*rib/2
            box(tip,0,center,void,h-.26,cut,WARM)
            if stage>=4:
                # The narrow apron falls separately from the upper field.
                col=tint(j,s,t,True)
                if number==87 and j==1 and s>0:col="#aba292"
                if number==93 and j==1:col="#a65c58"
                if number==91 and j==2 and s<0:col="#989182"
                if number==85 and j==0 and s<0 and t<0:col="#cac3b7"
                a=min(cut*.22,1.52)
                run=cut+.338-a
                rise=.19+(height-.19)*a/(cut+.338)
                roof(tip,center-t*a/2,void,run,h-.26,
                     *((height,rise) if t>0 else (rise,height)),col)
                lip="#a6625b" if (number,j,s,t) in ((85,0,1,1),(89,1,1,-1),(87,0,1,1)) else col
                roof(tip,center+t*run/2,void,a,h-.26,
                     *((rise-.066,.16) if t>0 else (.16,rise-.066)),lip)
                if stage==5:
                    if (number,j,s,t) in ((85,0,1,1),(87,0,1,1),(89,2,-1,1),(93,0,1,-1)):
                        # Short local extensions visible just beyond the main eaves.
                        L=.86*void
                        apron=1.28 if number==85 else .97
                        rz=z+t*(T*.5-.38-setback+apron*.5)
                        roof(tip,rz,L,apron,h-.47,*((.24,.125) if t>0 else (.125,.24)),"#a16c64")
                        for sign in (-1,1):
                            box(tip+sign*L*.388,h-.552,rz,.084,.093,apron+.074,METAL,"stay")
                    if not end and not court and (t<0)!=bool(j%2):
                        # Blind party faces remain blank. Cap the exposed joint only.
                        box(edge-.072*s,h-.244,center,.146,.231,cut,STONE,"curb")
                if not end and not court and (t<0)==bool(j%2):
                    # Only the protruding part of a stagger is clear of its neighbour.
                    outside=facing(edge,center,s,True)
                    for k in range(n):
                        pane(outside,t*cut*.193,k*p+1.28,1.06,1.36)
                        outside(t*cut*.193,k*p+1.17,.109,1.24,.088,.272,STONE,"sill")
            else:
                roof(tip,center,void,cut+.338,h-.26,r0,r1,tint(j,s,t,True))
            f=facing(tip,z+t*(T/2-.38-setback),t)
            for i in range(max(1,round(void/4))):
                size=void/max(1,round(void/4))
                u=(i+.5)*size-void/2
                for k in range(n):
                    pane(f,u,k*p+1.2,min(1.37,size*.54))
                    if stage>=3:resident(f,u,k*p+1.2,min(1.37,size*.54),number+4*k+j+3*t+i)
            if stage>=3:
                f(0,.03,.021,void,.601,.06,STONE,"base")
                f(s*(void/2-.115),.56,.061,.16,h-.82,.144,IVORY,"pilaster")
                if j%2==0 and s==1:
                    f(0,p+.42,.148,void,.146,.36,PINE,"sill")
            if end:
                f=facing(edge,center,s,True)
                if stage>=3:
                    f(0,.012,.024,cut,.576,.06,STONE,"base")
                    f(0,2*p+.31,.051,cut,.098,.145,STONE,"belt")
                    f(-t*(cut*.5-.093),.12,.049,.112,h-.39,.12,"#909087","drain")
                steps=max(1,round(cut/8.4))
                for i in range(steps):
                    u=(i+.5-steps/2)*cut/steps-t*.092*cut/steps
                    for k in range(n):
                        if stage>=3 and number==85 and s<0 and t<0 and k==0:continue
                        pane(f,u,k*p+1.28,.78,1.39)
                        if stage>=4:
                            f(u,k*p+1.159,.115,.998,.102,.292,STONE,"sill")
                            if changes and (k+j+number+s+2*t)%6<changes:
                                f(u,k*p+2.61,.12,.934,.123,.27,STONE,"roller")
                                f(u,k*p+2.248,.206,.838,.409,.064,"#cacabd","blind")
        if end:
            balcony(facing(edge-s*void,z,s,True),slotZ-.11,min(void-.12,1.61),number+j)
            if stage>=4:
                depth=min(void-.12,1.61)
                if number==85 and s<0 and changes:
                    g=facing(edge-s*void,z,s,True)
                    g(0,h-.467,depth-.061,slotZ-.186,.17,.137,"#8daca0","valance")
                    for sign in (-1,1):
                        g(sign*(slotZ/2-.137),h-.405,depth/2,.086,.102,depth,METAL,"bracket")
                for t in (-1,1):
                    box(edge-s*void/2,h-.155,z+t*(slotZ/2-.033),void,.215,.11,METAL,"flashing")
            box(edge-s*void*.5,h-.25,z,void,.17,slotZ,accent,"hood")
            if stage>=3:
                # The narrow eave sits below both flanking pitches.
                box(edge-s*void*.5,h-.08,z,void,.081,slotZ,"#74584c","hood cap")
                box(edge,h-.25,z,.13,.234,slotZ,METAL,"gutter")
                if number==85 and s<0:
                    endwall=facing(edge,z-T*.25,s,True)
                    L=min(T*.235,4.52)
                    endwall(0,0,.98,L,3.02,2.0,IVORY,"porch")
                    endwall(0,3.01,1.05,L+.17,.171,2.19,PINE,"roof")
                    pane(endwall,0,.29,L*.422,2.33,1.977)

    def resident(f,u,y,L,key):
        f(u,y+1.543,.135,L+.22,.133,.28,"#c6c4b8","roller")
        f(u,y-.112,.124,L+.24,.088,.339,STONE,"sill")
        if changes and key%9<changes*2:
            drop=min(1.48,.296+(key%5)*.291)
            f(u,y+1.57-drop,.218,L+.07,drop,.055,"#d3d1c7","blind")
            f(u,y+1.535-drop,.232,L+.09,.053,.069,METAL,"hem")
        if changes and key%13<changes:
            f(u,y-.68,.18,.79,.447,.42,IVORY,"condenser")
            for sign in (-1,1):
                f(u+sign*.283,y-.733,.202,.048,.077,.46,METAL,"bracket")
            for q in range(5):f(u,y-.62+q*.079,.399,.52,.034,.048,METAL,"grille")

    def entry(f):
        pane(f,0,.25,slot*.694,2.4)
        f(0,2.34,.182,slot*.726,.086,.084,METAL,"transom")
        for sign in (-1,1):
            u=sign*slot*.394
            f(u,.186,.101,.143,2.606,.227,STONE,"jamb")
            f(sign*.12,1.02,.198,.047,.62,.124,IVORY,"pull")
            f(u,2.67,.837,.109,.133,1.729,METAL,"bracket")
            f(sign*slot*.446,.16,.53,.056,.97,.071,METAL,"post")
            f(sign*slot*.446,1.1,.397,.067,.067,.861,METAL,"rail")
        f(0,2.78,.856,slot-.02,.13,1.84,PINE,"canopy")
        f(0,2.68,.78,.62,.115,.314,"#fff4c9","light")
        f(slot*.39,1.23,.243,.132,.307,.106,METAL,"intercom")
        f(0,.01,.711,slot,.126,1.56,STONE,"step")
        f(0,.133,.411,slot,.104,.936,"#b2b1ab","step")

    def stack(x,y,z):
        box(x,y-.182,z,.49,1.038,.48,"#858379","flue")
        box(x,y-.093,z,.71,.207,.71,"#6a6862","collar")
        box(x,y+.856,z,.697,.103,.681,METAL,"cap")

    def street(f,L,s,j):
        bays=max(1,round(L/5.75))
        step=L/bays
        for i in range(bays):
            u=(i+.5-bays/2)*step
            for k in range(n):
                y=.43+k*p
                pane(f,u,y+.81,min(1.68,step*.315))

    def core(x,z,T,j):
        box(x,0,z,slot,h-.16,T,STONE)
        if stage==5 and number in (87,93) and j%2:
            box(x,h-.16,z,slot,.17,T+.41,"#a25854","roof")
            for sign in (-1,1):
                box(x+sign*(slot*.5-.057),h,z,.11,.082,T+.41,"#794f46","flashing")
                box(x,h,z+sign*T*.265,slot,.07,.092,"#794f46","seam")
        else:box(x,h-.16,z,slot,.17,T+.41,"#918578","roof")
        for s in (-1,1):
            f=facing(x,z+s*T/2,s)
            for k in range(n):
                if stage>=3 and k==0:
                    entry(f)
                    if stage==5:
                        for sign in (-1,1):
                            f(sign*slot*.227,.399,.198,slot*.203,.18,.093,METAL,"kick")
                        f(0,2.894,1.719,slot,.089,.148,IVORY,"edge")
                        if number in (89,91) and j%2:
                            f(0,2.63,1.689,slot-.03,.21,.071,"#977660" if number==89 else "#7c7870","fascia")
                            f(0,2.812,1.69,slot-.03,.092,.084,METAL,"trim")
                else:
                    pane(f,0,k*p+.26,slot*.67,2.38)
                    if stage>=3:
                        f(0,k*p+.642,.181,slot*.68,.066,.071,IVORY,"rail")
                        f(0,k*p+.118,.116,slot*.74,.099,.321,STONE,"sill")

    def mass(x,z,L,T,j,s):
        box(x,0,z,L,h,T,accent if s<0 else WARM)
        box(x,h,z,L,.22,T+.36,"#a19a90","roof")
        for face in (-1,1):
            street(facing(x,z+face*T/2,face),L,s,j)
        if (j==0 and s<0) or (j==count-1 and s>0):
            end=facing(x+s*L/2,z,s,True)
            for k in range(n):
                for sign in (-1,1):
                    pane(end,sign*T*.304,.43+k*p+.86,.81)

    for j in range(count):
        x=(j+.5-count/2)*span
        if stage==1:
            z=0
            T=d-1.6
            core(x,z,T-3.48,j)
            for s in (-1,1):mass(x+s*(slot+wing)/2,z,wing,T,j,s)
        else:
            long=number in (89,91)
            T=d*.88 if number!=91 else d
            # A park-facing centre, flanked by deep staggered sections.
            if long:
                shift=min(T*(.55 if stage>=3 else .51),10.43)
                z=.127*T-(shift if j%2 else 0)
                if traced and j==2:z+=.068*T
                offset=.0
            else:
                z=0
                offset=min(1.59,T*.083)*(1 if j%2==0 else -1)
            core(x,z,T-4.1,j)
            if stage>=3:
                for t in (-1,1):box(x,h+.01,z+t*(T/2-2.05),slot,.126,.14,METAL,'gutter')
            for s in (-1,1):
                delta=0.
                if traced:
                    delta=T*{(0,1):.024,(1,-1):-.015,(1,1):.011,
                             (2,-1):.039,(2,1):-.032}.get((j,s),0.)
                stepped(x+s*(slot+wing)/2,z+offset*s+delta,wing,T,j,s)
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,IVORY,"roofMesh",0,0,0,mesh])
    return rows
