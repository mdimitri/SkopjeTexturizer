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
    depth=1.48 if n in (44,48,72,74) else 1.73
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
        box(x,y+.17,rim,bw+.08,.26 if n in (54,56,58,60) else .32,.23,rgb(col,-3),'planter')
        if n in (44,48,64,68):
            box(x,y+.11,rim+side*.09,bw+.17,.115,.41,'ded9c8','projecting sill')
            for endSign in (-1,1):
                box(x+endSign*bw*.405,y-.14,rim-side*.22,.19,.32,.45,'bbb8a9','bracket')
        for sg in (-1,1):
            box(x+sg*(bw*.5-.13),y+.17,rim-side*.37,.28,.46,.91,col,'planter return')
            box(x+sg*(bw*.5-.065),y+1.09,rim-side*depth*.54,.054,.06,depth*.84,'514e47','side rail')
        if bw>4:
            box(x,y+.18,rim+side*.157,.064,.45,.05,'755d50','panel joint')
        box(x,y+.49,rim,bw+.09,.052,.33,rgb(col,12),'lip')
        box(x,y+1.09,rim-side*.2,bw,.051,.056,'524d46','rail')
        for u in np.linspace(-bw*.46,bw*.46,13):
            box(x+u,y+.56,rim-side*.2,.044,.54,.05,'605951','picket')
        if mode in 'opfa':
            box(x,y+.37,rim-side*.27,bw-.24,.12,.09,'85796c','inner rail')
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
        if (j+idx)%3==1 and n not in (72,74):ac(x-bw/2-.49,y+1.22,z)
        for sg in (-1,1):
            box(x+sg*(bw/2-.095),y-.26,rim+side*.09,.24,.63,.36,'c1b6a4','buttress')
            box(x+sg*(bw/2-.095),y-.36,rim-side*.29,.22,.21,.65,'aa9e89','support')
 wall='e6e2d5';trim='e8e4da';clad='89847b'
 paints=['d6cdb9','c4b9a2','dbd3c4','c8c0aa']
 def slope(x,z,w,d,y,rise,sg,color,axis=0):
    # Closed inclined concrete roof with an overhanging two-layer fascia.
    pts=[(x+u*w*.5,z+v*d*.5) for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    top=[[u,y+rise*(.5+sg*((u-x)/w if axis==0 else (v-z)/d)),v] for u,v in pts]
    quad(*top,color,1,1)
    quad(*[[u,y-.18,v] for u,v in pts],'985039' if n==68 else 'aca899',1,-1)
    for j in range(4):
        a,b=top[j],top[(j+1)%4];dim=2 if j%2==0 else 0;dr=-1 if j in [0,3] else 1
        fill='985039' if n==68 and rise>1.5 and dim==0 else 'c8bfaa'
        quad(a,b,[b[0],y-.18,b[2]],[a[0],y-.18,a[2]],fill,dim,dr)
        if rise>1:
            edge=[[u,y+rise*(.5+sg*((u-x)/w if axis==0 else (v-z)/d))+.065,v] for u,v in [(a[0],a[2]),(b[0],b[2])]]
            for pt in edge:pt[dim]+=dr*.042
            quad(*edge,*[[u,h-.39,v] for u,h,v in edge[::-1]],'e1d8c2',dim,dr)
        quad([a[0],a[1]+.06,a[2]],[b[0],b[1]+.06,b[2]],b,a,'55514b',dim,dr)
 def strip(x,z,width,color,parts=2):
    for j in range(k-2):
        y=g+j*p
        box(x,y,z,width,p-.025,.124,color,'infill')
        win(x,y+.91,z+side*.112,width-.21,1.43,parts,rng.choice([0,0,.1,.4,.92]))
        if rng.random()<.14:ac(x+.18,y+.21,z)
 def rotate(start,sg,cx,cz):
    for row in rows[start:]:
        row[0],row[2]=round(cx+sg*row[2],4),round(cz-sg*row[0],4)
        row[3],row[5]=row[5],row[3]
 def canopy(x,z):
    win(x,.08,z+side*.11,2.77,2.58,3)
    box(x,2.66,z+side*1.04,4.52,.17,2.4,'70675d','canopy')
    for j in range(3):box(x,.09*j,z+side*(1.73-.33*j),3.2,.1,.89,'a6a197','steps')
 def terrace(x,z,width,seq):
    vertical(x,width,z,width,seq)
    box(x,soff-.12,z+side*.84,width+.23,.17,2.09,'ddd6c3','hood')
 def vent(x,z,y):
    box(x,y-.8,z,.61,1.7,.74,'9c9081','flue')
    box(x,y+.89,z,.77,.1,.91,'5c574f','cap')
 for idx,(l,r,f,b,floors,H) in enumerate(runs):
    w=r-l;mid=(l+r)/2;face=faces[n];ridge=(b+f)/2
    g=3.12;k=floors+1;soff=H;p=(soff-g)/(k-2)
    if kind=='court':
        green=n in (46,50);slate=n in (52,62)
        wall={46:'d7dbc7',50:'e1dfc9',52:'e5dece',62:'e2dacf',66:'e2c594',70:'e0c89d'}[n]
        paints=['c7b790','d9c8ac','d7c09a'] if not green else ['cdd1bd','dfdccc','c6c6b3']
        tone=cfg['tones'][idx]
        accent=('a8ba88' if idx%2 else 'b2bc98') if green else ('657f92' if slate else 'c79765')
        box(mid,0,ridge,w,H,f-b,wall)
        # Offset ridge and asymmetrical metal roofs, with separate eaves above balconies.
        crest=ridge+(.86 if idx%2 else -.56)
        rise=1.02 if n in (46,70) else .76
        for side in [1,-1]:
            z=f if side>0 else b
            dz=abs(crest-z)+.41
            finish=tone if side==1 or n in (46,66,70) else rgb(tone,37)
            slope(mid,crest+side*dz/2,w+.17,dz,H,rise,-side,finish,1)
            for x in np.arange(l+.65,r-.2,1.05):
                a=z+side*.41
                quad([x-.02,H+.018,a],[x+.02,H+.018,a],[x+.02,H+rise+.018,crest],[x-.02,H+rise+.018,crest],rgb(tone,-23),1,1)
            box(mid,H-.21,z+side*.37,w+.23,.22,.21,'ccc4b4','eave')
            count=max(1,round(w/9.6));step=w/count
            for j in range(count):
                x=l+step*(j+.5)
                sign=1 if (idx+j+side)%2 else -1
                u=x+sign*.17*step
                if side==1 or (idx+j)%2:
                    bw=min(3.54,step*.39)
                    terrace(u,z+.14*side,bw,['poo','ogp','foo','gpp'][(idx+j+n)%4])
                    slope(u,z+side*.99,bw+.42,2.31,H-.04,.32,-side,rgb(tone,6),1)
                    win(u,.94,z+side*.107,2.2,1.47,3)
                else:
                    strip(u,z+side*.08,2.39,wall,3)
                    win(u,.15,z+side*.12,2.48,2.51,3)
                v=x-sign*.245*step
                box(v,0,z,step*.396,H,.18,accent if not slate else wall,'bay')
                if slate:
                    box(v,H-p,z+side*.12,step*.398,p,.15,accent,'blue cladding')
                    for t in range(11):box(v,H-p+t*p/11,z+side*.201,step*.394,.03,.046,'4e6574','panel seam')
                for t in range(k-2):win(v,g+t*p+.91,z+side*.26,step*.249,1.46,2,rng.choice([.08,.21,.65]))
                if (idx+j)%2==0:canopy(v,z+side*.15)
                else:win(v,.84,z+side*.17,1.91,1.56)
        box(mid,H+rise-.02,crest,w+.12,.1,.18,rgb(tone,-25),'ridge')
        counts={46:[2,2,1,3],50:[2,1,2,1,3],52:[1,2,2,4,3],62:[1,2,2,2,4],66:[1,2,1,2,1,2],70:[1,2,2,1,2,1]}
        count=counts[n][idx]
        for q in range(count):
            u=l+w*(q+.35+.18*((idx+q)%2))/count
            vent(u,crest+(-1 if (q+idx)%2 else 1)*1.41,H+rise)
            if (idx+q)%3==1:
                box(u+.74,H+.21,crest-.8,.36,1.22,.31,'878077','flue')
        if n==70 and idx==len(runs)-1:
            side=1
            box(mid,H+.24,ridge,w-.82,1.09,4.52,'cab5a0','setback')
            win(mid,H+.8,ridge+2.32,3.54,.48,4)
            slope(mid,ridge,w-.22,5.12,H+1.29,.34,-1,'92766a',1)
        if n in [52,62] and idx>0:
            box(mid,H-.02,b+1.05,w-.22,.68,2.38,'b4a893','rear step')
            slope(mid,b+1.05,w-.18,2.52,H+.64,.18,1,'c3b39f',1)
        for sg,edge in [(-1,l),(1,r)]:
            if idx+sg in range(len(runs)):continue
            start=len(rows);side=1
            for dx in [-2.26,2.26]:
                strip(dx,.06,2.21,wall)
                win(dx,.96,.08,1.92,1.36)
            rotate(start,sg,edge,ridge)
        continue
    if n in [72,74]:
        if n==74:k+=1;H+=cfg['pitch'];soff=H;p=(soff-g)/(k-2)
        wall='dfbd85' if n==72 else 'd7b681';paints=['cbab78','dcb87c','d0ac72']
        box(0,0,0,18.3,H,19.8,wall)
        box(0,0,0,18.42,2.89,19.94,'b99c76','plinth')
        for side in [1,-1]:
            z=side*9.9
            box(0,0,z,6.12,H,.74,'c89e70','shaft')
            for x in (-5.85,5.85):
                win(x,.67,z+side*.15,2.66,1.66,3)
                for j in range(1,4):ac(x,g+j*p-.61,z)
            for sg in (-1,1):
                strip(sg*1.33,z+side*.41,2.13,'c29868')
                box(sg*2.72,0,z+side*.53,.32,H,.46,'e6c690','blade')
                for t in (4.39,7.53):strip(sg*t,z+side*.043,1.91,wall)
                terrace(sg*10.08,z-side*1.7,2.4,'pogptop')
                box(sg*9.95,0,z-side*3,2.52,H,2.76,wall)
            canopy(0,z+side*.49)
            start=len(rows);side0=side;side=1
            for sg in [-1,1]:
                box(sg*5.04,0,.92,4.55,H+.41,2.04,'e5c185','projecting room')
                strip(sg*5.04,1.98,3.54,'deba80',3)
                strip(sg*1.3,.07,1.73,'cda377')
                box(sg*5.04,H+.4,.91,4.7,.16,2.24,'a4947e','coping')
            canopy(0,.15)
            rotate(start,side0,side0*9.15,0);side=side0
        for sg in (-1,1):
            slope(0,sg*5.17,18.64,10.43,H+.14,.48,sg,'b6ac98',1)
            box(0,H+.48,sg*10.31,18.67,.35,.21,'dfd6bf','parapet')
            for j in [-1,1]:
                box(j*9.15,H+.16,sg*5.17,.23,.69,10.28,'ded2ba','coping')
            box(sg*4.52,H,sg*1.5,6.02,1.02,5.08,'c6b190','roof plant')
            box(sg*2.43,H,-sg*4,2.14,1.26,6.13,'b6aa94','service spine')
            slope(sg*2.43,-sg*4,2.44,6.34,H+1.25,.25,sg,'918877',1)
            for s in [-1,1]:
                box(sg*8.01,H+.23,s*5.2,2.61,.71,7.61,'b4a480','stepped roof edge')
            slope(sg*4.52,sg*1.5,6.34,5.37,H+1,.32,sg,'a39b8d')
            vent(sg*3.1,sg*1.8,H+1.23)
            for s in [-1,1]:
                slope(sg*10,s*6.37,2.5,4.19,H+.52,.23,s,'82776b')
                box(sg*7.9,H+.25,s*5.2,3.8,.77,4.9,'c4ae8a','parapet return')
                slope(sg*7.9,s*5.2,3.95,5.08,H+1,.32,s,'c3b9a5')
        continue
    if n in (54,56,58,60):
        high=n in (56,58)
        wing=idx!=1;sg=-1 if idx==0 else 1
        blue={54:'506981',56:'526c85',58:'4b6579',60:'85a5b3'}[n]
        wall='e4e3d9' if n!=60 else ('aa715c' if wing else 'c59773')
        paints=['dfc18d','d0ad73','dabc87']
        z=f-1.72;end=b+1.34
        box(mid,0,(z+end)/2,w,H,z-end,wall)
        def band(u,t,span,levels,glazing=0):
            low=H-p*levels
            box(u,low,t+side*.15,span,p*levels,.19,blue,'blue cladding')
            for j in range(levels*11):
                box(u,low+j*p/11,t+side*.253,span,.025,.025,rgb(blue,-28),'panel seam')
            if glazing:
                for j in range(levels):
                    win(u,low+j*p+1.02,t+side*.32,glazing,1.31,1 if glazing<1.6 else 3,rng.choice([.12,.42,0]))
        for side in [1,-1]:
            t=z if side>0 else end
            if wing:
                terrace(mid-sg*w*.285,t+.29*side,3.98,'gopptpgogo' if sg<0 else 'opoggtpop')
                strip(mid+sg*.52,t+side*.12,1.15,wall,1)
                if high:
                    band(mid+sg*w*.325,t,w*.35,4 if n==58 else 3)
                    terrace(mid+sg*w*.332,t+.34*side,3.18,'ogopogpt')
                else:
                    strip(mid+sg*w*.314,t+side*.14,2.89,'ddccb4',3)
                    band(mid+sg*.52,t,4.52,3 if n==60 else 2,1.02)
                    if n==60:band(mid-sg*w*.285,t,3.95,3)
                for j in range(k-2):
                    y=g+j*p
                    box(mid-sg*w*.285,y+.015,t+side*2.1,4.16,.19,.32,'ccaf72','ochre fascia')
                canopy(mid-sg*2.53,t)
            else:
                levels=2 if high else 1
                band(mid,t,w,levels)
                for s in [-1,1]:
                    for j in range(k-2):
                        y=g+j*p
                        for dx,span,col,parts in [(7.31,3.55,'c7b9a2',3),(4.21,1.34,wall,1)]:
                            u=mid+s*dx
                            if j<k-2-levels:
                                box(u,y,t+side*.065,span,p-.036,.138,col,'window band')
                            win(u,y+.93,t+side*(.32 if j>=k-2-levels else .19),span-.19,1.43,parts,rng.choice([.07,0,.32,.82]))
                if high:
                    # Independent landings and exterior stair flights in the central recess.
                    for j in range(k-2):
                        y=g+j*p
                        win(mid,y+.22,t+side*.33,3.67,2.32,4)
                        box(mid,y,t+side*1.1,4.18,.16,1.91,'636e74','landing')
                        box(mid,y+.22,t+side*2.04,4.18,.51,.15,blue if j>=k-4 else '9bafae','landing screen')
                        box(mid,y+1.12,t+side*2.07,4.28,.074,.09,'38444d','rail')
                        for step in range(14):
                            u=mid+(-1 if j%2 else 1)*(step-6.5)*.136
                            yy=y+step*p/14
                            box(u,yy,t+side*2.47,.19,.096,.89,'545553','stair tread')
                            box(u,yy,t+side*2.88,.038,.96,.04,'434948','stair rail')
                            box(u,yy+.93,t+side*2.88,.19,.065,.067,'535654','handrail')
                    for sign in [-1,1]:
                        box(mid+sign*.99,g,t+side*2.39,.085,H-g,.82,'4c545b','stair stringer')
                    box(mid,H,t+side*1.72,2.36,.21,2.83,'4a5255','stair cover')
                else:
                    terrace(mid,t+side*.32,4.18,'ogpgtopop')
                canopy(mid,t)
        if wing:
            start=len(rows);side=1
            for u in (-4.2,0,4.2):
                strip(u,.1,2.11,wall)
                if high or n==54:band(u,.07,4.19,2,1.72)
            rotate(start,sg,mid+sg*w/2,ridge)
            # Independent cantilevered end caps and segmented rear slopes
            slope(mid-sg*1.41,f-3.54,w-1.77,8.73,H+.06,1.58,sg if high else -sg,'a99782')
            slope(mid,ridge-2,w+.38,f-b-6,H,.68,-sg,'a16953' if (n==58 or (n==56 and idx==2)) else ('788199' if n==54 and idx==0 else 'aaa090'),1)
            slope(mid+sg*w*.34,f-3.3,4.3,7.36,H-.12,.51,-sg,'777975')
            if high:
                slope(mid,b+4.41,w-.27,8.48,H+.87,.28,sg,'a16657' if n==58 or idx==2 else 'bcb4a7')
            for off in (-1.36,1.36):vent(mid+off,b+4.73,H+(1.13 if high else .42))
            if high:
                for a in range(1,10):
                    box(l+w*a/10,H+.86+.28*(.5+sg*(a/10-.5)),b+4.4,.039,.044,7.8,'8f8176','sheet joint')
        else:
            slope(mid,ridge,w+.47,f-b-.12,H,.58,1,'a89885',1)
            if not high:slope(mid-2,ridge,7.8,f-b-.07,H+.09,.61,1,'a26755',1)
            box(mid,H,ridge,4.76,.86,4.41,blue,'stair cap')
            slope(mid,ridge,5,4.63,H+.85,.39,1,'827b6e')
            for off in [-6.1,6.1]:vent(mid+off,ridge,H+.42)
            if high:
                box(mid,H-.45,z+1.29,6.08,.83,3.29,blue,'stair head')
                slope(mid,z+1.32,6.38,3.64,H+.36,.28,1,'726e66',1)
        continue
    green=n in (44,48)
    if green:
        k-=1;H-=2.02;soff=H;p=(soff-g)/(k-2)
    wall='d9ddcb' if green else 'e2c491'
    accent=('b2bf82' if (idx%2==0)==(n==44) else 'b7c8aa') if green else ('c17d47' if n==68 else 'cea562')
    paints=['e1dccc','d0cbbb','c5bfac','d7d2c3']
    for side in [1,-1]:
        t=f-1.6 if side==1 else b+1.6
        depth=(f-b)*(.30 if green else .31)
        cz=t-side*depth/2
        box(mid,0,cz,w,H,depth,wall)
        if green:
            box(mid+w*.295,0,t,w*.41,H,.2,accent,'coloured wall')
            box(mid+w*.179,0,t+side*.36,.85,H,.92,'dfddcb','shaft')
            for sg in [-1,1]:box(mid+w*.179+sg*.52,0,t+side*.57,.105,H,.14,'645e57','downpipe')
            locations=[.156,.514,.818]
            if n==44 and idx==3 and side==1:
                locations=[.35,.806]
                strip(l+w*.12,t+.16,1.8,'b8c482')
                strip(l+w*.51,t+.16,1.97,'d9ddcb')
                box(l+w*.137,0,t,w*.274,H,.19,'b8c482','paint')
            for u in [.298,.411,.633,.933]:
                strip(l+w*u,t+side*.17,1.58 if u<.5 else 2.4,wall if u<.55 else accent)
        else:
            locations=[.195,.799]
            for u in [.075,.33,.673,.929]:strip(l+w*u,t+side*.115,2.38,accent if u<.25 else wall)
            box(mid,0,t+side*.36,3.8,H,.95,'dfc99e' if n==64 else 'c68148','stair wall')
        for j,u in enumerate(locations):
            x=l+w*u;bw=2.79 if green else 2.91
            terrace(x,t+side*.15,bw,['ppogooo','opoogtp','gtopopg'][(idx+j)%3])
            if green and (idx+j)%2==0:
                box(x,H+.12,t+side*1.1,3.12,.13,2.37,'61594b','terrace shade')
                for sg in (-1,1):box(x+sg*1.32,H-.62,t+side*1.95,.062,.77,.062,'575147','shade frame')
            if green and idx==2 and j==1 and side==1:
                box(x,0,t+1.21,6.12,3.09,2.51,'d4c6ae','extension')
                win(x,1.03,t+2.53,4.87,1.62,4)
                box(x,4.69,t+1.65,6.65,.17,3.63,'534b43','pergola')
                for s in (-1,1):box(x+s*2.65,4.49,t+1.55,.18,.21,3.3,'474841','canopy bracket')
                planter(x,3.09,t+2.6,6)
                for j in range(21):box(x+(.28*j-2.8),3.29+.08*(j%3),t+2.76,.18,.13,.21,'ad4637','flowers')
            else:win(x,.87,t+side*.19,2.29,1.61)
        canopy(mid-3.63 if green else mid,t+side*(.21 if green else .88))
        tilt=(3.07 if side<0 else 1.74) if n==68 else (1.36 if n==64 else .58)
        if n==68 and side<0:
            box(mid,H,cz,w+.27,.73,depth,'99563d','high end wall')
        if not green and n!=68:
            box(mid,H-.21,cz,w+.97,.23,depth+.85,'dcd5c3','deep cornice')
        slope(mid,cz,w+(.29 if n==68 else 1.02),depth+.66,H+(.73 if n==68 and side<0 else 0),tilt,-side,('b6ad98' if n==64 else '77767a') if side>0 else ('76757a' if n==64 else 'c2b9a5'),1)
        for u in [-.28,.25]:vent(mid+w*u,cz,H+.52*tilt+(.73 if n==68 and side<0 else 0))
        if not green:
            for j in range(1,16):
                u=l+w*j/16
                ya=H+(.73 if n==68 and side<0 else 0)+.017
                za=cz+side*(depth+.66)/2
                zb=cz-side*(depth+.66)/2
                quad([u-.024,ya,za],[u+.024,ya,za],[u+.024,ya+tilt,zb],[u-.024,ya+tilt,zb],'69635c',1,1)
            for s in [-1,1]:
                x=mid+s*w*.32
                box(x,H,cz,3.74,tilt*.57+.45,3.08,'948678','vent housing')
                slope(x,cz,3.9,3.24,H+tilt*.57+.45,.42,-side,'b2a898',1)
        if green:
            box(mid,H,cz,w*.79,1.96,depth*.62,'c8c6b7','setback attic')
            slope(mid,cz,w*.79+.52,depth*.62+.61,H+1.91,.37,-side,('b6ad98' if n==64 else '77767a') if side>0 else ('76757a' if n==64 else 'c2b9a5'),1)
            for u in [.22,.44,.67,.81]:
                win(l+u*w,H+.56,cz+side*(depth*.31+.06),2.5,1.14,3)
            for u in locations:
                box(l+w*u,H-.13,t+side*.59,3.33,.23,2.6,'bfb9a9','brow')
        if idx==0 or idx==len(runs)-1:
            edge=l if idx==0 else r
            box(edge,0,cz,.27,H,depth,'99563d' if not green else accent,'end wall')
    coreDepth=f-b-2*(depth+1.59)
    for u in ([.21,.78] if green else [.5]):
        cx=l+w*u
        box(cx,0,ridge,6.2 if green else 13.42,H-.37,coreDepth+.38,'ada595','landing')
        slope(cx,ridge,6.43 if green else 13.68,coreDepth+.39,H-.38,.32,1,'948e81')
        if not green:
            box(cx,H-.27,ridge,3.2,1.31,coreDepth+.46,'b1a699','lift overrun')
            slope(cx,ridge,3.47,coreDepth+.68,H+1,.32,1,'b6aa98')
    if n in [64,68]:
        for sg,edge in [(-1,l),(1,r)]:
            if sg<0 and idx>0 or sg>0 and idx<len(runs)-1:continue
            start=len(rows);side=1
            box(0,0,-1.23,coreDepth+.69,H-.31,2.7,'bdb299','end stair')
            for j in range(k-2):box(0,g+j*p-.06,.32,coreDepth+.82,.15,.46,'e5dac9','stair landing')
            for u in [-.92,.92]:strip(u,.18,1.49,'bbb4a5',1)
            for u in [-1.81,0,1.81]:box(u,0,.37,.13,H,.28,'e2d9c0','stair rib')
            rotate(start,sg,edge, ridge)
 rows.append([0,0,0,0,0,0,'#888888','roofMesh',0,0,0,dict(xyz=tri,colors=colors)])
 return dict(osm=ids[n],center=center.tolist(),angle=angle,boxes=rows,studio=dict(address=n,fit=cfg))
