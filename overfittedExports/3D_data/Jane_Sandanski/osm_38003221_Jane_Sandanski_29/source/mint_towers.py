"""Paired green residential towers. Survey coordinates, metres, -Z street."""
import math

PLANS={27:("osm_38003218",20.9,17.6,8,34.7),
       29:("osm_38003221",18.65,17.95,8,38.0)}

def build(number,width=None,depth=None,levels=None,changes=2,stage=3):
    _,W,D,N,_=PLANS[number]
    w,d,n=width or W,depth or D,levels or N
    if not (15<=w<=48 and 15<=d<=40 and 5<=n<=24 and 0<=changes<=4 and stage in (0,1,2,3,4)):
        raise ValueError("outside tower recipe range")
    rows=[]
    white,green,dark,steel,stone="#ecece2","#b5cc9d","#688162","#69716e","#c9cabe"
    pitch=2.86
    h=(n-1)*pitch+.42
    def box(x,y,z,a,b,c,color,tag="wall",finish=None):
        assert min(a,b,c)>0,(a,b,c,tag)
        row=[round(v,5) for v in (x,y+b/2,z,a,b,c)]+[color,tag,0,0,0]
        if finish:row.append({"finish":finish})
        rows.append(row)
    def face(x,z,nx,nz):
        def f(u,y,t,a,b,c,col,tag="wall",finish=None,tilt=0):
            box(x+u*nz+t*nx,y,z-u*nx+t*nz,a if nz else c,b,c if nz else a,col,tag,finish)
            if tilt:rows[-1][9]=nx*tilt
        return f
    def window(f,u,y,a,b=1.48,t=0):
        f(u,y-.065,t+.055,a+.13,b+.13,.14,white,"frame")
        shade="#6e808a"
        if stage>=3:
            shade="#424f58" if b>2.1 else "#819199" if b>1.5 else "#708089"
        f(u,y,t+.14,a,b,.065,shade,"pane","clear")
        if stage>=2:
            leaves=max(2,round(a/.68))
            for k in range(1,leaves):
                f(u+a*(k/leaves-.5),y,t+.19,.058,b,.045,white,"mullion")
            f(u,y-.1,t+.14,a+.23,.07,.29,stone,"sill")
    if stage>=2:
        green="#c0d8a9" if number==27 else "#b8d29f"
    if stage==0:
        box(0,0,0,w,h+pitch,d,white)
        for s in (-1,1):
            for f,length in [(face(0,s*d/2,0,s),w),(face(s*w/2,0,s,0),d)]:
                count=round(length/3.5)
                for i in range(count):
                    for j in range(n):window(f,length*((i+.5)/count-.5),j*pitch+1,1.71)
        return rows
    modules=max(1,round(w/19.6))
    span=w/modules
    box(0,0,0,w,h,d,green,"body")
    box(0,0,0,w+.12,.49,d+.12,stone,"plinth")
    for m in range(modules):
        x=span*(m+.5-modules/2)
        core=min(6.6,span*.36)
        bw=min(3.43,span*.188)
        if stage>=3:
            core=min(6.78,span*(.336 if number==27 else .354))
            bw=min(3.62,span*(.169 if number==27 else .183))
        for s in (-1,1):
            f=face(x,s*d/2,0,s)
            f(0,.49,.09,core+2*bw,h-.49,.22,white,"central field")
            f(0,h-.19,.21,span,.26,.49,dark,"eave")
            if stage>=2:
                elevation(f,window,number,span,core,bw,n,h,pitch,s,changes,white,dark,steel,stage)
                continue
            for j in range(n-1):
                y=.42+j*pitch
                for k in (-1,1):
                    u=k*core/4
                    window(f,u,y+.94,min(2.07,core*.33),t=.19)
                    bx=k*(core+bw)/2
                    f(bx,y,.85,bw,.18,1.55,stone,"slab")
                    window(f,bx,y+.22,bw-.37,2.24,.19)
                    f(bx,y+.19,1.49,bw,.92,.16,white,"parapet")
            f(0,h,.08,core,pitch,.92,dark,"attic front")
            for k in (-1,1):window(f,k*core*.32,h+.81,core*.21,1.33,.55)
        if stage>=2:
            if stage>=3:stepped_roof(box,face,window,x,h,d,span,core,pitch,number,stage)
            else:roof(box,x,h,d,span,core,pitch,number,stage)
            continue
        box(x,h,0,core,pitch,d,dark,"attic")
        box(x,h+pitch,0,core+.43,.23,d+1.5,stone,"attic cap")
    for s in (-1,1):
        f=face(s*w/2,0,s,0)
        if stage>=2:
            side(f,window,d,n,h,pitch,s,number,changes,white,dark,steel,stage)
            continue
        f(0,.48,.12,d*.31,h-.48,.26,white,"stair")
        count=round(d/4)
        for i in range(count):
            for j in range(n-1):
                window(f,d*((i+.5)/count-.5),.42+j*pitch+.86,1.38,t=.25 if abs(i+.5-count/2)<1 else 0)
    return rows


# (address, observer's left/right), floor index measured from ground.
CLOSED={(27,-1):{0,2,5,6},(27,1):{0},(29,-1):{0,2,5},(29,1):{0,1}}
BLINDS={(27,-1):{2,3},(27,1):{1,3,6},(29,-1):{2,5},(29,1):{3,4,6}}


def cooler(f,u,y,t):
    f(u,y,t+.237,.69,.49,.48,"#dedbcf","condenser")
    f(u-.068,y+.08,t+.49,.36,.33,.041,"#565d5d","grille","alloy")
    for k in (-1,1):f(u+k*.22,y-.08,t+.24,.06,.085,.48,"#535658","bracket")


def balcony(f,window,x,y,w,t,reach,pitch,closed,shade,rail,white,dark,refined=False):
    edge=t+reach
    f(x,y,t+reach*.5,w,.173,reach+.04,white,"slab")
    f(x,y,edge,w,.19,.1,dark,"fascia")
    if refined and w>=2.6 and not closed:
        # Split the full-height door from the adjacent kitchen window.
        leaf=.97
        window(f,x-(w-leaf)/2+.15,y+.24,leaf,2.24,t)
        window(f,x+(leaf+.16)/2,y+.97,w-leaf-.52,1.51,t)
    else:window(f,x,y+.24,w-.32,2.24,t)
    if closed:
        f(x,y+.17,edge-.065,w,.83,.14,white,"infill")
        window(f,x,y+1.1,w-.18,1.51,edge-.17)
        f(x,y+pitch-.15,t+reach*.5,w,.15,reach,white,"head")
        for k in (-1,1):
            u=x+k*(w/2-.063)
            f(u,y+.17,t+reach*.5,.13,.86,reach,white,"return")
            f(u,y+1.03,t+reach*.5,.075,1.68,reach-.15,"#869397","pane","clear")
            for z in (t+.09,edge-.07):f(u,y+1,z,.12,1.76,.12,white,"side frame")
    else:
        f(x,y+1.14,edge,w,.073,.087,white,"rail","alloy")
        f(x,y+.27,edge,w,.074,.071,white,"rail","alloy")
        posts=3 if rail else 16
        for i in range(posts+1):
            f(x+(w-.09)*(i/posts-.5),y+.17,edge,.055,1,.061,white,"baluster")
        if rail:
            for i in (-1,0,1):
                f(x+i*w/3,y+.32,edge-.034,w/3-.07,.77,.038,"#697f7e","rail panel","clear")
        for k in (-1,1):
            u=x+k*(w/2-.038)
            f(u,y+1.14,t+reach*.5,.068,.07,reach,white,"rail","alloy")
            for j in range(6):f(u,y+.18,t+reach*(j+.5)/6,.045,.98,.038,white,"baluster")
        if shade:
            f(x,y+1.17,edge-.19,w-.18,1.63,.068,"#cd572e","orange shade")
            for j in range(7):f(x+(j-3)*w*.12,y+1.2,edge-.14,.052,1.58,.075,"#b64d29","fold")


def elevation(f,window,num,span,core,bw,n,h,pitch,s,c,white,dark,steel,stage):
    street=s<0
    if num==27:
        wing=span/2-core/2-bw
        for j in (2,4):
            for k in (-1,1):
                f(k*(span-wing)/2,.42+j*pitch,.07,wing,.1,.19,"#a4b79a","wall break")
    if stage>=3:
        f(0,.48,.21,.23,h-.49,.14,"#d1d6c6","spine")
    if street and num==29:
        bx=(core+bw)/2
        f(bx,3.16,1.19,bw+.57,.14,2.38,dark,"garden canopy")
        for k in (-1,1):f(bx+k*bw*.4,2.99,1.15,.095,.17,2.26,steel,"bracket")
    for j in range(n-1):
        y=.42+j*pitch
        for k in (-1,1):
            x=k*core*.25
            a=min(2.07,core*.32)
            window(f,x,y+.92,a,1.45,.19)
            seed=(num+5*j+k+2*s)%13
            if (street and j in BLINDS[num,k] and c>=2) or seed<c:
                drop=(.44,.85,1.35)[seed%3]
                f(x,y+2.42-drop,.425,a+.09,drop,.055,"#d1d1c9","shutter")
            if c and (seed%5<c or (street and k==(-1 if num==27 else 1) and j in [2,4,5])):
                cooler(f,x+k*(a/2-.25),y+.19,.21)
            bx=k*(core+bw)/2
            closed=(j in CLOSED[num,k] if street and j<7 else seed<3) if c==2 else seed<2*c
            orange=street and num==29 and k==1 and j==3 and c>=2
            reach=(1.58 if k>0 else 1.42) if street else 1.26
            if stage>=3:
                # A continuous stack has a consistent cantilever. The glazed
                # fronts stop short of the drip edge. Side and rear stacks
                # have their own load lines.
                reach=({27:(1.39,1.63),29:(1.51,1.44)}[num][int(k>0)]
                       if street else (1.19 if k<0 else 1.33))
                if not j and street:
                    garden(f,window,bx,bw,num,k,white,dark,stage)
                else:
                    stack(f,window,bx,y,bw,.21,reach,pitch,closed and not orange,orange,
                          seed%3!=0 and not orange,white,dark)
            else:
                balcony(f,window,bx,y,bw,.22,reach,pitch,closed and not orange,orange,
                        seed%3!=0,white,dark)
            if stage==4 and j and street:
                edge=.21+reach
                if closed and not orange:
                    f(bx,y+2.12,edge-.05,bw-.18,.064,.21,white,"glazing divider")
                elif not orange:
                    # The street photo at 27 shows deep dark guard panels.
                    if num==27 and k>0 and j in (2,4,5):
                        for t in (-1,1):
                            f(bx+t*bw*.24,y+.31,edge,bw*.455,.66,.095,"#495852","guard insert")
                    if c and ((num==29 and k<0 and j in (1,4)) or (num==27 and k>0 and j==3)):
                        f(bx,y+2.52,.21+reach*.56,bw,.102,reach*1.14,"#aaa484","awning")
                        f(bx,y+2.29,edge+.09,bw,.25,.075,"#9d967d","valance")
                if orange:
                    f(bx,y+pitch-.19,edge-.08,bw,.155,.195,"#754936","roller housing")
            if stage>=3 and j and street and not closed and not orange and c and seed in (2,4,7):
                f(bx,y+1.18,.21+reach-.14,bw*.49,.16,.22,"#83614e","planter")
                f(bx,y+1.34,.21+reach-.14,bw*.47,.11,.21,"#556945","planting")
            if j==n-2:
                f(bx,h-.1,.22+reach/2,bw+.13,.14,reach+.12,
                  "#685747" if street and ((num==29)==(k<0)) else dark,"shade hood")
            if not j and not street and k==1:
                f(bx,2.82,1,bw,.13,1.73,dark,"porch hood")
    if stage>=3:
        crown(f,window,num,core,h,pitch,street,c,white,dark,steel)
        return
    # The green upper volume projects forward of the lower wall.
    f(0,h,.61,core,pitch,1.24,dark,"penthouse")
    f(0,h-.13,.68,core+.14,.14,1.51,steel,"soffit")
    for k in (-1,1):
        window(f,k*core*.33,h+.86,core*.2,1.2,1.24)
        if num==29:f(k*core*.33,h+1.47,1.47,core*.2+.1,.67,.062,"#c6c5bd","blind")
    top=core*.31
    balcony(f,window,0,h,top,1.24,.89,pitch,False,False,num==27,white,dark)
    if num==29:
        f(0,h+2.57,1.81,top+.3,.118,1.48,white,"top awning")
        for k in (-1,1):f(k*top*.44,h+2.42,1.79,.075,.15,1.39,steel,"bracket")
    elif c>=2:cooler(f,core*.34,h+.26,1.25)
    f(0,h+pitch,1,core+.34,.23,1.76,steel,"penthouse lip")
    for k in (-1,1):
        f(k*(span/2-.14),h-.37,.06,.17,.88,.18,white,"stop")
        f(k*(core/2-.08),h+pitch-.17,1.27,.14,.67,.15,white,"stop")


def side(f,window,d,n,h,pitch,s,num,c,white,dark,steel,stage):
    if stage>=3:
        return side_return(f,window,d,n,h,pitch,s,num,c,white,dark,steel,stage)
    core=min(5.58,d*.32)
    f(0,0,.51,core,h+.26,1.08,white,"stair bay")
    f(0,h+.26,.56,core+.35,.22,1.54,dark,"stair cap")
    count=max(2,round((d-core)/6.7))
    a=(d-core)/2/count
    for k in (-1,1):
        field=(d-core)/2
        u=k*(core/2+field/2)
        f(u,.49,.036,field,2*pitch-.07,.084,"#bdc9b3","base render")
        f(u,.42+2*pitch,.083,field,.12,.19,white,"string course")
        if num==27:
            f(u,.42+4*pitch,.083,field,.11,.21,white,"string course")
        f(k*(core/2+.065),.5,.34,.15,h-.5,.82,white,"shaft edge")
        f(k*(d/2-.16),.46,.064,.083,h-.46,.14,steel,"drain","alloy")
    for j in range(n-1):
        y=.42+j*pitch
        for k in (-1,1):
            for i in range(count):
                x=k*(core/2+(i+.5)*a)
                window(f,x,y+.92,min(1.38,a-.43),t=.082 if j<2 else 0)
                if (i+j*3+k+num)%5<c:f(x,y+1.31,.32 if j<2 else .24,min(1.47,a-.28),1.13,.061,"#d4d7cc","shutter")
        if j:
            window(f,-core*.26,y+.69,1.22,1.61,1.06)
            balcony(f,window,core*.19,y,core*.39,1.05,1.01,pitch,
                    (j+num+s)%7<c,False,False,white,dark)
    f(0,0,1.18,2.38,2.85,.29,steel,"door")
    for k in (-1,1):
        f(k*.55,.36,1.36,.98,2.11,.11,"#566968","pane","clear")
        f(k*.13,.91,1.47,.05,.54,.093,white,"pull")
    f(0,2.86,1.74,3.54,.18,1.76,dark,"entry canopy")
    for i in range(3):f(0,0,1.53+.31*i,2.91,.36-.12*i,.32,steel,"step")


def roof(box,x,h,d,span,core,pitch,num,stage=3):
    colors=("#aca594","#9a9892","#c6bdab","#b8b2a1") if num==27 else (
        "#9a8980","#88776f","#bdab99","#cfc5b2")
    for k in (-1,1):
        outer=(span-core)/2
        xx=x+k*(span+core)/4
        for j in range(3):
            z=d*(j-1)/3
            top=h+(.17,.61,.32)[j]+(.26 if k==1 and num==29 else 0)
            box(xx,h,z,outer,top-h,d/3,colors[(j+k)%4],"terrace roof")
            for sign in (-1,1):
                box(xx,top,z+sign*(d/6-.065),outer,.24,.13,"#dbd6c7","curb")
            box(xx+k*(outer/2-.063),top,z,.135,.29,d/3,"#d8d6ca","curb")
            if k==-1 and j!=1:
                box(xx,top+.03,z,outer*.73,.12,d*.22,"#797a74","terrace deck")
    box(x,h,0,core,pitch,d,"#718569","attic")
    for j in range(3):
        z=d*(j-1)/3
        top=h+pitch+(.36 if j==1 else .23)
        box(x,h+pitch,z,core+.28,top-h-pitch,d/3,colors[(j+1)%4],"attic cap")
        for k in (-1,1):
            box(x+k*core/2,top,z,.17,.19,d/3,"#dcd7ca","coping")
            if j!=1:
                box(x+k*core*.21,top,z,.39,.61,.45,"#776f62","vent")
                box(x+k*core*.21,top+.61,z,.53,.09,.59,"#525453","cap")
    for k in (-1,1):
        box(x,h+pitch+.21,k*d/2,core+.21,.13,.15,"#5b635e","flashing","alloy")
        box(x,h+pitch+.32,k*d/6,core+.21,.13,.13,"#686b61","flashing","alloy")
        box(x,h+pitch+.12,k*(d/2+.58),core+.12,.14,1.25,"#bdbdb0","cap return")
    if num==29:
        box(x,h+pitch+.36,0,core*.78,.32,2.41,"#767873","roof light")
        for j in (-1,0,1):
            box(x+j*core*.24,h+pitch+.68,0,.083,.05,2.43,"#c0b9ab","rib")


def stack(f,window,u,y,w,t,reach,pitch,enclosed,orange,panel,white,dark):
    # The outer edge remains fixed even where residents glazed the balcony.
    inset=.115 if enclosed else .025
    balcony(f,window,u,y,w,t,reach-inset,pitch,enclosed,orange,panel,white,dark,True)
    f(u,y-.033,t+reach-.038,w+.025,.097,.152,dark,"drip","alloy")
    f(u,y-.04,t+reach/2,w-.13,.061,reach-.04,"#d9d8c6","soffit")
    if enclosed:
        f(u,y+1,t+reach-.09,w+.03,.061,.17,white,"glazing sill")
        for k in (-1,1):
            f(u+k*(w/2-.063),y+1,t+reach*.49,.105,1.72,.054,white,"return mullion")
    else:
        f(u,y+.19,t+reach*.36,.18,.032,.18,"#a9a293","drain cover")
        if orange:
            f(u,y+2.72,t+reach-.24,w,.12,.19,"#7e5142","roller")
            for k in (-1,1):
                f(u+k*(w/2-.09),y+1.14,t+reach-.22,.048,1.62,.052,white,"shade guide")


def garden(f,window,u,w,num,k,white,dark,stage):
    f(u,0,.37,w,.47,.47,"#aaa993","threshold")
    f(u,.44,.28,w,2.77,.16,white,"garden frame")
    window(f,u,.55,w-.29,2.39,.38)
    f(u,2.61,.59,w-.15,.063,.071,white,"transom")
    f(u-.19,1.32,.605 if stage==4 else .62,.041,.44,.125 if stage==4 else .09,dark,"pull")
    if num==27 or k<0:
        f(u,3.13,.91,w+.16,.11,1.54,dark,"ground hood")


def crown(f,window,num,w,h,pitch,street,c,white,dark,steel):
    projection=({27:1.55,29:1.28}[num] if street else .63)
    paint="#70855f" if num==27 else "#647650"
    f(0,h,projection/2,w,pitch,projection,paint,"penthouse")
    f(0,h-.19,projection/2,w+.14,.2,projection+.21,"#818372","overhang")
    top=w*(.303 if num==27 else .292)
    for k in (-1,1):
        window(f,k*w*.33,h+.86,w*.2,1.23,projection)
        if num==29 or not street:
            f(k*w*.33,h+1.52,projection+.225,w*.2+.083,.64,.055,"#c6c5bd","blind")
        f(k*(w/2-.054),h,projection+.015,.102,pitch+.57,.17,paint,"end fin")
        f(k*(w/2-.19),h+.12,projection+.083,.067,pitch-.2,.11,steel,"drain","alloy")
    reach=.93 if num==27 else .77
    stack(f,window,0,h,top,projection,reach,pitch,False,False,num==27,
          "#69726a" if num==27 else white,dark)
    if num==29:
        f(0,h+2.62,projection+.58,top+.41,.102,1.4,white,"top awning")
        for k in (-1,1):
            f(k*top*.44,h+2.49,projection+.52,.075,.13,1.21,steel,"bracket")
    elif c>=2:cooler(f,w*.34,h+.25,projection)
    f(0,h+pitch,projection/2,w+.32,.23,projection+.34,steel,"penthouse lip")
    f(0,h+pitch+.19,projection+.16,w+.39,.079,.13,"#454b47","coping","alloy")


def stepped_roof(box,face,window,x,h,d,span,core,pitch,num,stage=3):
    # Break points measured in local roof coordinates. Heights remain inferred.
    breaks={27:[(-.5,-.21,.145,.5),(-.5,-.175,.17,.5),(-.5,-.146,.193,.5)],
            29:[(-.5,-.185,.127,.5),(-.5,-.13,.124,.5),(-.5,-.196,.109,.5)]}[num]
    heights={27:((.14,1.04,.38),(.39,.21,.31),(.49,.24,.68)),
             29:((.35,.86,.18),(.22,.51,.28),(.42,.71,.24))}[num]
    paints={27:(("#686969","#a6a4a0","#767677"),("#95948c","#aa9e8e","#c5bca9"),
                ("#a6a29a","#d3c7b1","#b5aa9a")),
            29:(("#69696b","#968b88","#696565"),("#938881","#8b7973","#c2b8a1"),
                ("#967776","#aa9181","#aa9e91"))}[num]
    cap="#e2dfd2"
    for i,k in enumerate((-1,0,1)):
        width=core if not k else (span-core)/2
        center=x+k*(core+width)/2
        for j in range(3):
            start,end=[v*d for v in breaks[i][j:j+2]]
            length=end-start
            z=(start+end)/2
            shade=paints[i][j]
            rise=heights[i][j]
            if not k:
                # The low central link is narrower than either apartment.
                body=width-(.89 if num==27 else .52) if j==1 else width
                level=h+pitch-(.61 if j==1 and num==27 else .12 if j==1 else 0)
                box(x,h,z,body,level-h,length,"#809070","attic" if j==0 else "attic return")
                top=level+rise
                box(x,level,z,body+.2,rise,length,shade,"attic cap")
                for side_sign in (-1,1):
                    box(x+side_sign*body/2,top,z,.135,.17,length,cap,"coping")
                    wall=face(x+side_sign*body/2,z,side_sign,0)
                    if j!=1:
                        window(wall,0,h+1.23,min(1.47,length*.35),1.04)
                        box(x+side_sign*core*.19,top,z,.38,.55,.44,"#746c60","vent")
                        box(x+side_sign*core*.19,top+.55,z,.55,.09,.59,"#50504c","cap")
                    elif num==29:
                        box(x,top,z+side_sign*length*.31,body*.72,.16,.13,"#555859","roof curb")
                if j==1 and num==29:
                    box(x,top,z,body*.72,.16,length*.6,"#657075","roof light")
                    for a in range(4):
                        box(x+(a-1.5)*body*.18,top+.16,z,.055,.065,length*.61,cap,"rib")
                for sign in (-1,1):
                    box(x,top,z+sign*(length/2-.055),body,.09,.11,"#635e55","flashing","alloy")
            else:
                top=h+rise
                box(center,h,z,width,rise,length,shade,"terrace roof")
                for sign in (-1,1):
                    box(center,top,z+sign*(length/2-.075),width,.22,.15,cap,"curb")
                box(center+k*(width/2-.08),top,z,.16,.33,length,cap,"curb")
                if stage==4 and k>0:
                    # Pale rim and shallow drain along each terrace. The darker
                    # middle patch on 29 has an independent raised service cap.
                    box(center,top,z,width-.28,.077,.14,"#7f7970","valley cover")
                    if j==(1 if num==29 else 0):
                        box(center,top,z,width*.52,.24,length*.28,"#88837e","service plinth")
                        box(center,top+.24,z,width*.54,.086,length*.29,cap,"service hood")
                if k<0 and j!=1:
                    # Dark strips in both tiles run alongside a pale raised cover.
                    box(center-width*.255,top,z,width*.39,.41,length-.45,
                        "#aaa9a1" if j==2 else "#888783","terrace cover")
                    for a in range(4):
                        box(center-width*(.105+a*.1),top+.41,z,.041,.045,length-.42,cap,"seam")
                if j==1:
                    box(center+k*width*.24,top,z,.34,.52,.49,"#817c74","flue")
                    box(center+k*width*.24,top+.52,z,.47,.073,.58,"#565550","flue cap")


def side_return(f,window,d,n,h,pitch,s,num,c,white,dark,steel,stage):
    core=min(5.5,d*.32)
    center=s*(.38 if num==27 else -.26)
    depth=1.13 if num==27 else .87
    f(center,0,depth/2,core,h+.26,depth,white,"stair bay")
    f(center,h+.26,depth*.49,core+.35,.22,depth+.53,dark,"stair cap")
    f(center,h+.48,depth/2,core-.29,.15,depth+.09,"#8c8d85","stair flashing")
    for k in (-1,1):
        field=(d-core)/2-k*center
        u=center+k*(core+field)/2
        count=max(2,round(field/3.1))
        step=field/count
        base=2 if num==27 else 1
        f(u,.49,.038,field,base*pitch-.07,.084,"#c0c6b6","base render")
        f(u,.42+base*pitch,.083,field,.12,.19,white,"string course")
        if num==27:
            f(u,.42+4*pitch,.083,field,.11,.21,white,"string course")
        f(center+k*(core/2-.065),.5,depth,.14,h-.5,.2,white,"shaft edge")
        f(k*(d/2-.16),.46,.096,.083,h-.46,.14,steel,"drain","alloy")
        for j in range(n-1):
            y=.42+j*pitch
            for i in range(count):
                pos=u+step*(i+.5-count/2)
                t=.086 if j<base else 0
                a=min(1.32 if num==29 else 1.48,step-.41)
                window(f,pos,y+.93,a,1.43,t)
                if (i+j*3+k+num)%5<c:
                    f(pos,y+1.31,t+.23,a+.08,1.1,.059,"#dedcd0","shutter")
    for j in range(1,n-1):
        y=.42+j*pitch
        window(f,center-core*.263,y+.42,1.23,1.64,depth)
        f(center-core*.263,y+.23,depth+.054,core*.4,.12,.17,"#d1d2cb","landing")
        stack(f,window,center+core*.184,y,core*.407,depth,1.15 if num==29 else 1.03,
              pitch,(j+num+s)%7<c,False,False,white,dark)
    entry(f,center,depth,num,white,steel,dark,stage)


def entry(f,u,t,num,white,steel,dark,stage):
    # The hedge masks the ground. Keep the vestibule inside the stair width.
    w=3.56 if num==27 else 3.28
    if num==27:
        for i in range(5):f(u,3.055+i*.009,t+1.66-i*.33,w+.36,.055,.35,"#829283","canopy seam")
    else:
        for k in (-1,1):
            f(u+k*(w/2+.065),.09,t+1.07,.23,1,.12,steel,"kick plate")
    f(u,0,t+.061,w,2.88,.16,"#465052","door")
    for k in (-1,1):
        f(u+k*.47,.45,t+.16,.89,2.14,.11,"#53666a","pane","clear")
        f(u+k*.13,1.06,t+(.268 if stage==4 else .285),.048,.64,.14,white,"pull")
        f(u+k*(w/4+.48),.67,t+.15,w/2-1.14,1.86,.11,"#738281","pane","clear")
        f(u+k*(w/2+.065),0,t+.47,.21,2.86,1.04,"#b3bbaa","portal")
        f(u+k*(w/2-.11),2.69,t+.96,.093,.17,1.94,steel,"canopy arm","alloy")
    f(u,2.67,t+.18,2.43,.17,.096,"#809597","pane","clear")
    f(u+w/2+.052,1.33,t+1.014,.14,.35,.07,steel,"intercom")
    f(u,2.86,t+.96,w+.68,.21,2.17,dark,"entry canopy")
    f(u,2.81,t+1.39,1.09,.046,.16,"#fff4d6","light")
    f(u,0,t+.81,w+.28,.42,1.41,"#a6a89e","landing")
    for i in range(3):
        f(u,0,t+1.68+.327*i,w+.27,.42-.14*i,.33,steel,"step")
    for k in (-1,1):
        for j in (0,1):
            f(u+k*w*.48,.42-j*.28,t+1.69+j*.65,.06,1.01,.06,steel,"post","alloy")
        f(u+k*w*.48,1.25,t+2.015,.071,.074,.85,steel,"handrail","alloy",-math.atan2(.28,.65))
