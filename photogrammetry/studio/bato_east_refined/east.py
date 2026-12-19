from group import *
import random,math
from pathlib import Path
def rgb(col,inc):
 return ''.join(f'{max(0,min(255,c+inc)):02x}' for c in bytes.fromhex(col))
def build(n):
 cfg=read(d/f'fit{n}.json')
 center,angle,_=layout(n)
 runs=cfg['runs'];kind=cfg['family'];X,F,B,_,_=cfg['tiles']
 tile=cv2.imread(str(d/f'sat{n}.jpg'))[:,:,::-1]
 rng=random.Random(n)
 rows=[];tri=[];colors=[]
 def box(x,y,z,w,h,depth,c,tag='wall'):
    if min(w,h,depth)<=.001:return
    rows.append([round(x,4),round(y+h/2,4),round(z,4),round(w,4),round(h,4),round(depth,4),'#'+c,tag,face])
 def quad(a,b,c,e,color,axis,direction):
    pts=np.array([a,b,c,e])
    if np.cross(pts[1]-pts[0],pts[2]-pts[0])[axis]*direction<0:pts=pts[::-1]
    tri.extend(pts[[0,1,2,0,2,3]].round(4).ravel().tolist());colors.extend(['#'+color]*2)
 def sample(x,y):
    px=tile[int(y)-9:int(y)+10,int(x)-9:int(x)+10]
    return bytes(np.clip(np.median(px,axis=(0,1)),77,209).astype('uint8')).hex()
 def win(x,y,z,w,h,parts=2,shade=0):
    col=rng.choice(['6b757d','4c5461','626d75','858886','424a51'])
    box(x,y,z,w,h,.067,col,'pane')
    for j in range(parts+1):box(x+w*(j/parts-.5),y,z+side*.052,.064,h,.082,trim,'mullion')
    for v in [y,y+h-.062]:box(x,v,z+side*.06,w,.065,.09,trim,'frame')
    box(x,y-.04,z+side*.09,w+.14,.072,.235,'c5bfb3','sill')
    if shade:box(x,y+h*(1-shade),z+side*.11,w-.08,h*shade,.046,'d4cfc5','shutter')
 def ac(x,y,z):
    box(x,y,z+side*.17,.73,.52,.37,'ddd9ce','AC')
    for t in range(5):box(x,y+.07+t*.086,z+side*.37,.45,.045,.02,'78766c','vent')
 def planter(x,y,z,w):
    for q in range(max(1,round(w*1.6))):
        box(x+rng.uniform(-.42,.42)*w,y,z,.46,rng.uniform(.09,.38),.25,rng.choice(['58623a','475334','607443','877b43']),'plant')
 def lights(x,w,z,levels,brick=False):
    for j in range(levels):
        y=g+j*p
        box(x,y,z,w,p-.04,.085,'b2a398' if not brick else 'a46954','spandrel')
        win(x,y+.99,z+side*.085,w-.13,1.4,2,rng.choice([0,0,.26,.7,.95]))
 def vertical(x,w,z,bw,pattern):
    depth=(2.02 if bw>4 else 1.65) if kind=='slab' else (1.36 if kind=='tower' else 1.73)
    if kind in ('twin','bridge','court'):
        for sg in (-1,1):
            box(x+sg*(bw*.5+.09),g-.16,z+side*.36,.18,soff-g+.16,.79,'cfc7bc','loggia cheek')
    rim=z+side*depth
    box(x,g,z-side*.18,bw+.24,soff-g,.37,'8c8275')
    for j in range(k-2):
        y=g+j*p
        mode=pattern[j%len(pattern)]
        col=rng.choice(paints)
        if mode=='r':col='b85839'
        win(x-bw*.19,y+.18,z+side*.067,min(1.78,bw*.41),2.26,2)
        box(x,y+p-.21,rim-side*depth*.47,bw,.22,depth+.13,'a69c89','balcony soffit')
        win(x+bw*.258,y+1,z+side*.066,bw*.27,1.44,1)
        box(x,y,rim-side*depth*.5,bw,.18,depth+.2,'cfc7b8','deck')
        for sg in (-1,1):
            box(x+sg*(bw/2-.14),y-.23,rim-side*.69,.25,.52,1.68,'beb3a2','corbel')
            box(x+sg*(bw/2-.055),y+.15,rim-side*depth/2,.12,.87,depth,wall,'return')
        box(x,y+.17,rim,bw+.08,.39,.29,rgb(col,-13),'planter')
        for sg in (-1,1):
            box(x+sg*(bw*.5-.13),y+.17,rim-side*.37,.28,.46,.91,col,'planter return')
            box(x+sg*(bw*.5-.065),y+1.09,rim-side*depth*.54,.054,.06,depth*.84,'514e47','side rail')
        if bw>4:
            box(x,y+.18,rim+side*.157,.064,.45,.05,'755d50','panel joint')
        box(x,y+.55,rim,bw+.09,.052,.33,rgb(col,12),'lip')
        box(x,y+1.09,rim-side*.2,bw,.051,.056,'524d46','rail')
        for u in np.linspace(-bw*.46,bw*.46,9):
            box(x+u,y+.56,rim-side*.2,.044,.54,.05,'605951','picket')
        if mode in 'opfa':
            for sg in (-1,1):
                box(x+sg*(bw*.5-.1),y+1,rim-side*.15,.15,p-1,.24,'d6c9b6','post')
            box(x,y+.23,rim-side*.34,bw-.24,.56,.11,'665e54','inner rail')
        if mode in 'opfa':
            for t in [.86,1.0]:
                box(x,y+t,rim-side*.2,bw,.03,.04,'544e45','rail')
        if mode in 'grt':
            for sg in (-1,1):box(x+sg*bw*.482,y+1,rim-side*depth/2,.092,p-1,depth-.06,'7e8383','enclosure')
            panel=(.24 if mode=='g' else .38) if bw>4 else .16
            extent=panel*bw
            sign=1 if (idx+j)%2 else -1
            box(x+sign*(bw-extent)/2,y+.68,rim-side*.16,extent,p-.86,.156,'c8c0ae' if mode!='r' else 'af6347','opaque infill')
            win(x-sign*extent/2,y+.72,rim-side*.18,bw-extent-.14,p-1.03,3 if bw>3 else 2,.89 if mode=='t' else .21)
        if mode in 'pf' or (mode=='o' and j%2):
            planter(x,y+.65,rim+side*.11,bw)
            if mode=='p':planter(x,y+.8,rim+side*.13,bw*.65)
        if mode in 'grt':box(x,y+p-.31,rim-side*.17,bw,.34,.17,'d3cbbb','lintel')
        if mode in 'af':
            box(x,y+p-.43,rim,bw,.09,1.55,'a24d3c' if mode=='a' else '706e60','awning')
            box(x,y+p-.68,rim+side*.72,bw,.28,.09,'a24d3c' if mode=='a' else '706e60','valance')
        if (j+idx)%3==1:ac(x-bw/2-.49,y+1.22,z+side*.66)
        for sg in (-1,1):
            box(x+sg*(bw/2-.095),y-.26,rim+side*.09,.24,.63,.36,'c1b6a4','buttress')
            box(x+sg*(bw/2-.095),y-.36,rim-side*.29,.22,.21,.65,'aa9e89','support')
 def pediment(l,r,z,h,col):
    # Sloped lower apron, shallow sheet roof, seams, dormers and closed gable returns.
    t=h-2.67
    ridge=z-side*4.75
    def surf(x1,x2,za,zb,ya,yb,c,axis=1):
        quad([x1,ya,za],[x2,ya,za],[x2,yb,zb],[x1,yb,zb],c,axis,side if axis==2 else 1)
    for j in range(9):
        a,b=j/9,(j+1)/9
        surf(l,r,z-side*1.64*a,z-side*1.64*b,t+2.67*a,t+2.67*b,rgb(clad,rng.randrange(-8,8)),2)
    box((l+r)/2,t-.1,z-side*.89,r-l,.13,1.97,'aba49a','soffit')
    box((l+r)/2,t,z-side*1.84,r-l,2.65,.43,clad,'apron back')
    surf(l,r,z-side*1.64,ridge,h,h+.64,col)
    for u in np.arange(l+.65,r,1.05):
        surf(u-.018,u+.018,z-side*1.64,ridge,h+.02,h+.66,rgb(col,-28))
    for x,sg in [(l,-1),(r,1)]:
        quad([x,t,z],[x,h,z-side*1.64],[x,h+.64,ridge],[x,t,ridge],clad,0,sg)
    for u in [.22,.74]:
        x=l+(r-l)*u
        box(x,h+.5,ridge,.45,.82,.59,'aa9782','chimney')
        box(x,h+1.3,ridge,.61,.09,.75,'635b55','cap')
 def dormer(x,z,bw,mode):
    y=soff
    if kind in ('twin','bridge'):
        box(x,y+.22,z-side*.33,bw+.3,2.24,1.12,clad,'roof reveal')
        win(x,y+.76,z+side*.255,bw-.37,1.35,3,.32 if mode=='t' else 0)
        box(x,y+2.18,z-side*.32,bw+.5,.14,1.7,'474543','flashing')
        return
    for sg in (-1,1):
        box(x+sg*(bw/2-.06),y,z-side*1.17,.145,2.9,2.5,clad,'dormer side')
    box(x,y,z-side*.91,bw,.21,2.45,wall,'deck')
    box(x,y+.14,z,bw,.66,.29,paints[-1],'parapet')
    box(x,y+2.78,z-side*.92,bw+.29,.15,2.92,'494844','dormer cap')
    win(x,y+.86,z+side*.085,bw-.18,1.86,4 if bw>3 else 2,.65 if mode=='t' else 0)
    if mode=='p':planter(x,y+.82,z+side*.17,bw)
 wall='e2ded1';trim='e8e4da'
 paints=['bd886b','c69978','ae6f54','d4a681','af755a']
 clad='854f42'
 for idx,(l,r,f,b,k,H) in enumerate(runs):
    w=r-l;mid=(l+r)/2;face=faces[n]
    soff=H-2.67;g=3.12;p=(soff-g)/(k-2)
    ridge=(b+f)/2
    def hip(x,z,wid,deep,y,rise,col):
        def loop(a,b,h):return [[x+i*a/2,h,z+j*b/2] for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        a=loop(wid+.46,deep+.46,y);b0=loop(wid-.95,deep-.95,y+rise*.64)
        c=loop(max(.32,wid-deep*.78),max(.31,deep-wid*.78),y+rise)
        for t in range(4):
            q=(t+1)%4
            quad(a[t],a[q],b0[q],b0[t],clad,1,1)
            finish=col
            if kind=='court':
                finish=sample(544+x*8,208+8*(z+[-.26,0,.26,0][t]*deep))
            quad(b0[t],b0[q],c[q],c[t],finish,1,1)
        quad(*c,col,1,1)
        box(x,y-.15,z,wid+.46,.17,deep+.46,'645f58','eaves')
    if kind=='court':
        paints=['ca977d','b7775e','c28768','b28472']
        clad='865446' if n in (63,67,81) else '746e66'
        soff=H+(.94 if n==71 else 0);H=soff;g=4.57 if n==71 else 3.08;k+=1;p=(soff-g)/(k-2)
        box(mid,0,ridge,w,soff,f-b,wall)
        tone=sample((X[idx]+X[idx+1])/2,(F[idx]+B[idx])/2)
        if n==71:
            hip(mid,-9.6,w,8.8,H,1.4,'706966')
            hip(mid,.4,w,11.2,H,1.21,'a99482')
        else:
            hip(mid,ridge,w,f-b,H,1.48 if n!=67 else 1.99,tone)
        if n in (73,79) and idx in (1,4):
            span=w*.65
            box(mid,0,b-.92,span,H,2.14,wall,'rear return')
            hip(mid,b-.75,span,2.96,H,.94,tone)
            side=-1
            for j in range(k-1):win(mid,1+j*p,b-2.04,1.78,1.37)
        if n in (63,67) and idx in (0,4):
            x=mid+(.22 if idx==0 else -.22)*w
            box(x,0,b-1.6,w*.44,H,3.54,wall,'court corner')
            hip(x,b-1.42,w*.44,4.0,H,1.08,clad)
            side=-1
            for j in range(k-1):win(x,1+j*p,b-3.42,1.76,1.42)
        for q in range(max(1,round(w/7))):
            x=l+(q+.55)*w/max(1,round(w/7))
            box(x,H-.1,ridge-.58,.54,2.4,.62,'aa9987','vent')
            box(x,H+2.29,ridge-.58,.66,.095,.75,'575451','cap')
        for side in [1,-1]:
            face=faces[n] if side==1 else (faces[n]+2)%4
            z=f if side>0 else b
            if side<0 and ((n in (73,79) and idx in (1,4)) or (n in (63,67) and idx in (0,4))):
                for sg in (-1,1):
                    u=mid+sg*w*.403
                    if n in (63,67) and sg==(1 if idx==0 else -1):continue
                    lights(u,1.51,b-.054,k-2)
                continue
            count=max(1,round(w/9))
            step=w/count
            for j in range(count):
                x=l+step*(j+.5)
                if step>6.8:
                    bw=min(3.43,step*.394)
                    vertical(x,w,z,bw,['popotg','pogfpo','gppofo'][(n+j+idx+side)%3])
                    for sg in (-1,1):
                        lights(x+sg*step*.352,step*.196,z+side*.05,k-2)
                        u=x+sg*step*.46
                        box(u,0,z+side*.12,.58,H,.27,'cdc8bc','pier')
                        for a in range(4):box(u-.22+.144*a,.08,z+side*.26,.066,H-.08,.09,'eee9da','flute')
                    box(x,H-.1,z+side*.86,bw+.3,.18,2.04,'aca393','balcony hood')
                else:
                    lights(x,1.77,z+side*.06,k-2)
                if n==71 and side==1:continue
                if j==0 and (idx+side)%2:
                    win(x,.09,z+side*.11,2.56,2.49,3)
                    box(x,2.71,z+side*.97,3.8,.17,2.39,'86796a','entrance')
                    for a in range(3):box(x,.09*a,z+side*(1.9-.33*a),2.88,.1,.76,'afa796','step')
                else:win(x,.87,z+side*.11,2.27,1.59,3)
        for sg,edge in [(-1,l),(1,r)]:
            if idx+sg in range(len(runs)):continue
            for j in range(k-1):
                for off in [-2.4,2.4]:
                    box(edge+sg*.06,j*p+1.01,ridge+off,.16,1.4,1.74,'616565','side window')
                    box(edge+sg*.16,j*p+1.01,ridge+off,.09,1.4,.07,trim,'mullion')
                    box(edge+sg*.15,j*p+.94,ridge+off,.29,.08,1.92,trim,'sill')
        if n==71:
            box(mid,0,10,w,3.36,8.2,'b7b1a6','low hall')
            hip(mid,10,w,8.2,3.36,.74,'978e83')
            side=1
            for off in [-4,0,4]:win(mid+off,.25,14.18,3.64,2.72,4)
        continue
    if kind=='tower':
        clad='54535a';paints=['bd9079','d1a588','c99b7c']
        box(mid,0,ridge,13,H,13,wall)
        hip(mid,ridge,13,13,H,.78,'80786c')
        box(mid-1,H+.49,ridge+.25,4.2,1.08,4.8,'978e84','headhouse')
        hip(mid-1,ridge+.25,4.22,4.82,H+1.57,.38,'766e63')
        for q in [-1,1]:
            box(mid+q*3.1,H+.36,ridge+q*2.7,.48,1.12,.52,'897e72','vent')
            box(mid+q*3.1,H+1.47,ridge+q*2.7,.65,.09,.69,'504942','cap')
        for side in [1,-1]:
            face=faces[n] if side==1 else (faces[n]+2)%4
            x=mid-side*3.1;z=(f if side==1 else b)-side*1.6
            h=H-(.35 if side==1 else 1.1);soff=h-2.67;p=(soff-g)/(k-2)
            box(x,0,z-side*4,11.6,soff,8,wall)
            hip(x,z-side*4,11.6,8,soff,3.2 if side<0 else 2.64,sample(X[0]+(X[1]-X[0])*(.39 if side>0 else .61),F[0]-37 if side>0 else B[0]+36))
            vertical(x-side*3.4,11,z,3.34,'pgotoog' if n==91 else 'gopgtpo')
            for offset in [4,1.4]:lights(x+side*offset,1.8,z+side*.04,k-2)
            dormer(x-side*3.4,z+side*.2,3.24,'g')
            win(x,.13,z+side*.07,2.4,2.53,3)
            box(x,2.7,z+side*.71,3.4,.15,1.73,'908b7e','canopy')
            xx=mid+side*(w/2-3.85);zz=ridge+side*3.3
            box(xx,0,zz,7.7,soff,10.6,wall)
            hip(xx,zz,7.7,10.6,soff,2.96 if side==1 else 2.38,'877b71')
            box(xx,soff+(2.86 if side==1 else 2.28),zz,1.24,.17,2.48,'716759','ridge cap')
            edge=xx+side*3.85
            for level in range(k-1):
                box(xx-side*.47,level*p+1.02,zz-side*5.34,1.61,1.4,.15,'697177','return light')
                box(xx-side*.47,level*p+.93,zz-side*5.4,1.85,.09,.31,'dedbd1','sill')
            box(edge,0,zz,.14,soff,1.54,'ae9180','stair')
            for j in range(k-1):
                box(edge+side*.075,j*p+.85,zz,.12,1.53,.81,'50565b','stair light')
            start=len(rows)
            vertical(0,4,0,3.05,'goppotp' if n==89 else 'poopgto')
            for item in rows[start:]:
                item[0],item[2]=round(edge+item[2],4),round(zz+side*3.46-item[0],4)
                item[3],item[5]=item[5],item[3]
            box(edge+side*.85,soff,zz+side*3.46,2.1,.19,3.4,'716962','side hood')
            vertical(xx-side*1.6,7.7,zz+side*5.34,3.2,'opgroop' if n==89 else 'ptpoogg')
            lights(xx+side*1.6,1.72,zz+side*5.34,k-2)
            for sg in (-1,1):
                box(xx+sg*2.4,soff-.12,zz,.54,3.42,.62,'93857a','flue')
        continue
    if kind in ('twin','bridge'):
        short=kind=='bridge'
        wine=n in (61,65)
        clad={61:'706965',65:'635c5b',83:'656570',87:'71605a',69:'504f55'}[n]
        paints=['d4aa96','cf9b84','cf9e8a','d7af95'] if not short else ['cbada1','bc9884','d8b7a1']
        if wine:
            H-=2.55;k-=1;soff=H-2.67;p=(soff-g)/(k-2)
        depth=(f-b)*.389
        links=[mid] if short else ([l+w*.34,l+w*.79] if w>32 else [l+w*(.51 if idx==1 else .58)])
        if n==69:links=[mid-2.7,mid+2.7]
        for x in links:
            box(x,0,ridge,7.02,H-1.6,f-b-2*depth+.4,'d4cbbd','stair bridge')
            hip(x,ridge,7.09,f-b-2*depth+.47,H-1.6,.59,'aa9f90')
            box(x+.88,H-1.22,ridge,.65,.82,.73,'79736c','landing vent')
            for sg in (-1,1):
                for j in range(k-1):box(x+sg*3.52,j*p+.57,ridge,.09,1.76,2.07,'6b7172','landing light')
        for side in (1,-1):
            face=faces[n] if side==1 else (faces[n]+2)%4
            z=f if side==1 else b
            front=z-side*1.73;end=z-side*depth
            centerz=(front+end)/2
            box(mid,0,centerz,w,soff,depth-1.73,wall)
            for x in np.arange(l+2,r-1,3.5):lights(x,1.4,end-side*.04,k-2)
            col=sample((X[idx]+X[idx+1])/2,F[idx]-33 if side==1 else B[idx]+33)
            if side<0 and not wine:
                spans=2 if w<26 else 3
                for m in range(spans):
                    u=l+(m+.5)*w/spans
                    tone=sample(X[idx]+(X[idx+1]-X[idx])*(m+.5)/spans,B[idx]+29)
                    hip(u,centerz,w/spans-.34,depth-1.27,soff,3.12-(m%2)*.34,tone)
                    box(u-.94,H-.14,centerz,.55,.88,.62,'91877a','chimney')
            else:
                pediment(l,r,z,H,col)
                box(mid,soff-.02,centerz,w,2.68,depth-1.76,clad,'attic')
                box(mid,H-.02,(end+z-side*4.75)/2,w,.66,depth-4.72,col,'roof')
            if not short and side==1:
                raised={87:[(.49,.85),(.6,.58),(.29,.38)],83:[(.68,.47),(.47,.64),(.5,.8)]}
                pos,frac=raised[n][idx]
                cen=l+pos*w
                box(cen,H-.04,centerz,w*frac,1.84,depth-2.37,('925c4b' if idx==0 and n==87 else clad),'clerestory')
                hip(cen,centerz,w*frac,depth-2.25,H+1.79,.49,col)
                for sg in (-1,1):
                    edge=cen+sg*(w*frac*.5-.7)
                    box(edge,H+1.68,centerz,.53,.9,.66,'797367','roof flue')
                for t in np.linspace(-.37,.37,4):win(cen+t*w*frac,H+.33,centerz+(depth-2.31)/2,1.78,1.13)
            if wine:
                cx=mid+(-1 if n==61 else 1)*1.3
                box(cx,H,centerz,w*.55,2.71,depth-2.15,'873e3a','setback')
                for t in np.arange(-w*.27,w*.27,.26):
                    box(cx+t,H,centerz+side*(depth-2.15)/2,.048,2.65,.085,'713335','seam')
                for t in [-.19,-.06,.06,.19]:win(cx+w*t,H+.95,centerz+side*(depth-2.05)/2,1.53,1.32)
                hip(cx,centerz,w*.55,depth-2.05,H+2.7,.45,col)
                for dx in [-.18,.13]:
                    box(cx+w*dx,H+3,centerz,.49,.59,.65,'837968','penthouse vent')
            if side==1 and not short:
                u=l+w*(.59 if n==83 else .32)
                box(u,soff-4.1,front+.18,2.1,4.14,.42,clad,'metal shaft')
                for v in range(13):box(u-.95+v*.154,soff-4.1,front+.42,.043,4.14,.083,rgb(clad,19),'rib')
            count=2 if w<26 else 3
            step=w/count
            for j in range(count):
                x=l+step*(j+.5)
                bw=min(3.55,step*(.29 if short else .308))
                if n==87 and idx==2:x+=(-.4,.15,-.6)[j]
                if n==83 and idx==0:x+=(.4,-.17,.23)[j]
                vertical(x,w,front,bw,patterns.get((n,idx,j),'pogotp' if (j+idx)%2 else 'opopog'))
                for sg in [-1,1]:
                    u=x+sg*step*.327
                    for a in range(k-2):win(u,g+a*p+.93,front+side*.058,1.67,1.49,2,rng.choice([0,0,.32,.88]))
                    u=x+sg*step*.456
                    box(u,0,front+side*.12,.72,soff,.29,'d5cabc','pier')
                    for t in range(5):box(u-.29+t*.144,.06,front+side*.29,.074,soff-.06,.085,'eee7db','flute')
                dormer(x,z,bw+.26,'g' if j%2 else 't')
                if j==count//2 or (n==83 and idx==0):
                    win(x,.14,front+side*.095,step*.48,2.45,4)
                else:
                    for offset in [-1.4,1.4]:win(x+offset,.93,front+side*.075,1.87,1.44,2)
                box(x,2.67,front+side*.96,step*.61,.17,2.33,'a24933' if n==83 and idx==0 else 'aaa296','canopy')
        continue
    # Rear comb of independently capped wings, separated by open slots
    rear=b+6.05
    box(mid,0,(rear+f-2.12)/2,w,soff,f-2.12-rear,wall)
    box(mid,soff-.04,(rear+f-1.92)/2,w,2.69,f-1.92-rear,clad,'attic')
    tone=sample((X[idx]+X[idx+1])/2,(F[idx]+B[idx])/2)
    hip(mid,(rear+f-4.75)/2,w,f-4.75-rear,H-.02,.71,tone)
    for side in [1,-1]:
        face=faces[n] if side==1 else (faces[n]+2)%4
        z=f if side==1 else b
        if side==-1:
            for j,(u0,u1) in enumerate([(0,.275),(.375,.665),(.735,1)]):
                u=l+w*(u0+u1)/2;span=w*(u1-u0)
                reach=[.5,-.36,1.1][(j+idx+(n==77))%3]
                end=b+reach
                deep=rear-end+.48
                box(u,0,end+deep/2,span,soff,deep,wall,'rear wing')
                hip(u,end+deep/2,span,deep,soff,3.04,sample(X[idx]+(X[idx+1]-X[idx])*(u0+u1)/2,B[idx]+27))
                if j==1:
                    vertical(u,w,end,3.54,'popgopt')
                    win(u,.16,end-.09,2.15,2.46)
                    dormer(u,end-.24,3.22,'p')
                else:
                    for sg in (-1,1):
                        lights(u+sg*span*.237,1.85,end-.052,k-2)
                        win(u+sg*span*.237,.94,end-.07,1.64,1.42)
                    box(u,0,end-.065,.73,soff,.21,'cac1ae','service pier')
            for frac in [.325,.7]:
                lights(l+w*frac,1.29,rear-.056,k-2)
            continue
        roof=sample((X[idx]+X[idx+1])/2,F[idx]-38 if side==1 else B[idx]+35)
        pediment(l,r,z,H,roof)
        front=z-side*2.15
        # Mirrored apartment pairs have different stair and shaft locations.
        mirror=1 if idx%2==0 else -1
        def at(frac):return mid+mirror*w*(frac-.5)
        for u in [.035,.318,.556,.693,.962]:
            x=at(u)
            box(x,.04,front+side*.27,1.52,soff-.04,.59,'d4cdbc','pier')
            for v in range(11):box(x-.68+v*.136,.13,front+side*.61,.061,soff-.15,.063,'ebe5d7','flute')
            for j in range(1,k-1):box(x,g+(j-1)*p,front+side*.63,1.51,.036,.048,'aba69d','joint')
        for u in [.282,.381,.621,.935]:
            lights(at(u),1.48,front+side*.05,k-2)
        for j,(u,bw) in enumerate([(.174,5.25),(.469,2.98),(.82,5.18)]):
            x=at(u)
            pattern=patterns.get((n,idx,j)) if side==1 else None
            vertical(x,w,front,bw,pattern or ['popgootfo','toapogoop','rgfopopoo'][(idx+j+side)%3])
            dormer(x,z,bw,rng.choice('ptg'))
            if j==1:win(x,.36,front+side*.15,bw-.4,2.35,4)
            else:
                for sg in [-1,1]:win(x+sg*1.23,.99,front+side*.11,1.87,1.35)
        win(at(.62),.1,front+side*.15,2.48,2.59,3)
        box(at(.62),2.75,front+side*1.03,4.54,.15,2.48,'888274','entrance')
        for step in range(3):box(at(.62),step*.1,front+side*(1.9-step*.3),3.15,.11,1.04,'a79f95','step')
    for sg,x in [(-1,l),(1,r)]:
        if (idx==0 and sg<0) or (idx==len(runs)-1 and sg>0):
            box(x,0,ridge,.24,soff,1.62,'9a6353','end strip')
            for j in range(k-1):box(x+sg*.12,j*p+1.14,ridge,.123,1.13,.53,'525452','end window')
 rows.append([0,0,0,0,0,0,'#888888','roofMesh',0,0,0,dict(xyz=tri,colors=colors)])
 return dict(osm=ids[n],center=center.tolist(),angle=angle,boxes=rows,studio=dict(address=n,fit=cfg))
patterns={(77,1,2):'rgootapgp',(77,2,0):'rogtppo',(77,1,1):'tpoopofap',(87,2,2):'opoppo',(87,2,0):'poppgo',(87,2,1):'oppgfo',(83,0,1):'gppofo',(65,0,0):'ptgo',(61,2,1):'gopp',(69,0,1):'pgaa',(75,2,0):'opgoppfgp',(75,2,1):'gpooprtop',(75,2,2):'rpooptgtp',(75,3,0):'gtopgrg',(75,3,1):'atgppog',(75,3,2):'proggtg'}
