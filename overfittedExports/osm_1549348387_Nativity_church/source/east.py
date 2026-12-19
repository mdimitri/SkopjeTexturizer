from group import *
import random,math
from pathlib import Path
def rgb(col,inc):
 return ''.join(f'{max(0,min(255,c+inc)):02x}' for c in bytes.fromhex(col))
def build(n):
 cfg=read(d/f'fit{n}.json')
 center,angle,_=layout(n)
 runs=cfg['runs'];kind=cfg['family']
 tile=cv2.imread(str(d/f'sat{n}.jpg'))[:,:,::-1]
 rng=random.Random(n)
 rows=[];tri=[];colors=[]
 def box(x,y,z,w,h,depth,c,tag='wall'):
    if min(w,h,depth)<=.001:return
    rows.append([*[round(float(a),4) for a in (x,y+h/2,z,w,h,depth)],'#'+c,tag,face])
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
    g=3.12;k=floors+1;soff=H;p=(soff-g)/max(1,k-2)
    st=cfg['stage'];wall=cfg['wall'];accent=cfg['accent'];D=f-b
    paint='d0b38b' if kind=='wing' else 'cfc4b0'
    paints=[paint,rgb(paint,-20),rgb(paint,9)]
    side=1
    if n>=100:
        if st and kind in ('school','nursery','fuel'):
            from shapely.geometry import Polygon
            from shapely.ops import triangulate
            outline=np.array(cfg['outline'])
            pol=Polygon(outline).buffer(0)
            for tr in triangulate(pol):
                if not pol.covers(tr):continue
                pts=np.array(tr.exterior.coords[:3])
                for y,sg in [(H,1),(H-.36,-1)]:
                    a=np.array([[x,y,z] for x,z in pts])
                    if np.cross(a[1]-a[0],a[2]-a[0])[1]*sg<0:a=a[::-1]
                    tri.extend(a.round(5).ravel().tolist());colors.append('#b6afa1')
            for j,(u,v) in enumerate(outline):
                a,b1=outline[(j+1)%len(outline)]
                length=np.hypot(a-u,b1-v)
                if length<.1:continue
                angle=math.atan2(v-b1,a-u);start=len(rows)
                if kind!='fuel':
                    box(0,0,0,length,H,.24,wall)
                    bays=max(1,int(length/3.5))
                    if length>2.9:
                        for level in range(floors):
                            for q in range(bays):
                                win(length*((q+.5)/bays-.5),level*cfg['pitch']+1,.16,2.21,1.67,3)
                box(0,H-.57,0,length+.18,.61,.41,accent,'fascia')
                for row in rows[start:]:
                    x,z=row[0],row[2]
                    row[0]=(u+a)/2+x*math.cos(angle)+z*math.sin(angle)
                    row[2]=(v+b1)/2-x*math.sin(angle)+z*math.cos(angle)
                    row.extend([0,angle])
            if kind=='fuel':
                for x in np.arange(l+4,r,7.8):
                    for z in [b+4,f-4]:
                        if pol.contains(__import__('shapely').Point(x,z)):
                            box(x,0,z,.69,H,.74,'deddd7','column')
                            box(x+.97,0,z,1.19,1.81,.65,'524f50','pump')
                            box(x+.97,1,z+.33,.85,.58,.04,'ccd1d0','display')
            if st==2:
                side=1
                if kind=='fuel':
                    for x in np.arange(l+2,r,3):
                        if pol.contains(__import__('shapely').Point(x,0)):
                            box(x,H-.41,0,1.52,.11,.44,'faf3cf','light')
                else:
                    zones={111:[(-31,-8,11,26),(30,-7,11,26),(0,-2,61,12),(0,5,32,25),(0,-15,16,10)],
                    112:[(0,0,27,15)],114:[(0,1,20,8),(0,13,20,8),(0,-4,5.3,25)],
                    115:[(-17,13,43,13),(-24,-16,30,13),(-32,-2,13,20),(14,14,20,13)]}
                    for xx,zz,ww,dd in zones[n]:
                        for sg in (-1,1):
                            slope(xx,zz+sg*dd/4,ww,dd/2,H+.03,min(ww,dd)*.104,-sg,'b6aa99',1)
                        box(xx,H+min(ww,dd)*.104,zz,ww,.1,.18,'827b71','ridge')
                    if n==112:
                        for j in range(12):
                            for q in range(3):box(-10.2+j*1.78,H+1.66,1.21+q*1.61,1.69,.13,1.54,'4f5c69','solar module')
                    if n==115:
                        box(1,2.95,21.44,7.36,.42,3.8,accent,'blue canopy')
                        for u in (-2,4):box(u,0,22.69,.17,3.01,.17,'576684','post')
                        win(1,.12,20.42,3.6,2.7,4)
                        box(24,H-.02,3.4,28,.41,13.43,'ad9f88','diagonal roof')
                        rows[-1].extend([0,math.pi/4])
            continue
        box(mid,0,ridge,w,H,D,wall)
        slope(mid,ridge,w+.26,D+.3,H,.26,1,'b6b0a7',1)
        if st:
            for side in [1,-1]:
                z=f if side>0 else b
                if kind in ('retail','wash','station'):
                    bays=round(w/(3.8 if kind=='station' else 3.19))
                    for j in range(bays):
                        x=l+(j+.5)*w/bays
                        for q in range(floors):
                            win(x,q*cfg['pitch']+(.9 if n==101 else .24),z+.11*side,1.55 if n==101 else w/bays-.24,1.58 if n==101 else cfg['pitch']-.73,2)
                    box(mid,H-.45,z+side*.24,w,.56,.58,accent,'fascia')
                elif kind=='market':
                    box(mid+w*.26,H-1.92,z+side*.09,4,1.2,.22,accent,'sign')
                if side<0 and kind not in ('station','chapel'):canopy(mid,z)
            side=1
            if kind=='chapel':
                for s in [-1,1]:
                    slope(mid,ridge+s*D/4,w+.77,D/2+.44,H,2.06,-s,'945639',1)
                canopy(mid,f)
                for x in [-3.44,3.44]:win(x,1,f+.07,1.03,2.51,1)
            if kind=='hall':
                for u in np.arange(l+2,r-1,3.9):win(u,H-2.48,f+.08,2.54,1.44,3)
        if st==2:
            if kind=='chapel':
                box(mid,H,ridge,3.68,3.36,3.68,'dcb986','drum')
                for j in range(16):
                    a=j*math.pi/8;aa=(j+1)*math.pi/8
                    def dome(u,t):return [mid+2.67*math.cos(u)*math.cos(t),H+3.36+2.67*math.sin(t),ridge+2.67*math.sin(u)*math.cos(t)]
                    for v in range(8):
                        t=v*.195;quad(dome(a,t),dome(aa,t),dome(aa,t+.195),dome(a,t+.195),'bf9854',1,1)
                box(mid,H+5.9,ridge,.16,1.68,.17,'745d38','cross')
                box(mid,H+6.9,ridge,1,.16,.17,'745d38','cross')
            elif kind=='station':
                for y in [H*.5,H]:
                    box(mid,y-.12,f+.22,w,.24,.68,'a49d90','course')
                for u in [l+.11,r-.11,mid-6]:
                    box(u,H,ridge,.36,.52,D,'d6cdb9','parapet')
                for z in [b,f]:box(mid,H,z,w,.53,.29,'ddd6ca','edge')
                for u in np.arange(l+3,r-1,5):box(u,H+.25,ridge,.8,.42,1.55,'989893','outlet')
            elif kind in ('retail','market','wash'):
                for z in [b,f]:
                    box(mid,H-.09,z,w,.49,.28,'a7a5a1','roof edge')
                if n in (102,103):
                    x=mid+(.31 if n==102 else -.32)*w
                    box(x,0,f+.39,3.61,H+1.15,1.39,accent,'portal')
                    box(x,H,ridge,3.6,.53,D,accent,'red strip')
                    for j in range(7):
                        box(l+.42+j*(w-.84)/6,0,f+.24,.14,H,.17,'31373c','mullion')
                    for j in range(4):box(l+1.65+j*3,1,f+.32,2.64,1.91,.067,accent if n==102 else '445153','display')
                if n==106:
                    box(mid,H-1.15,f+.52,w,.94,1.16,'ba302a','red band')
                    for j in range(5):box(l+1.61+j*3.1,2.51,f+1.09,2.98,.16,2.43,'b6332e','awning')
                if n==108:
                    for side in (-1,1):
                        start=len(rows)
                        for h1 in np.arange(.3,H-.45,.14):box(0,h1,.14,D-.6,.078,.19,'adb2b8','corrugation')
                        box(0,H-.5,.2,D,.22,.38,accent,'stripe')
                        rotate(start,side,mid+side*w/2,ridge)
                    for j in range(33):box(mid,.12*j,f+.095,w-.44,.071,.19,'adb2b8','corrugation')
                if n==104:
                    for u in [mid,mid+4]:ac(u,1.62,f)
                for j in range(3):box(mid-2+j*2,H+.24,ridge,1.42,.51,1,'8d908f','condenser')
            else:
                for sg in [-1,1]:slope(mid,ridge+sg*D/4,w+.31,D/2+.24,H+.18,1.17,-sg,'b6aa98',1)
                for j in range(6 if n==113 else 0):box(mid-4+j*1.41,H+1.32,ridge,1.34,.16,2.76,'556171','solar module')
        continue
    front=f-1.53;rear=b+1.49
    box(mid,0,(front+rear)/2,w,H,front-rear,wall)
    wide=kind in ('wing','cream','low','brick','shop')
    count=max(1,round(w/10)) if wide else 1
    for side in [1,-1]:
        t=front if side>0 else rear
        if not st:
            for x in np.arange(l+1.65,r-.6,3.54):strip(x,t+side*.08,1.71,wall)
            continue
        if kind in ('gate','split') and idx==1:
            strip(mid,t+.12*side,2.22,accent);canopy(mid,t);continue
        if st==2 and kind=='tower' and side==1 and n in (38,40):
            if idx==1:
                if n==38:
                    box(mid,g,t+1.24,w-.5,H-g,2.52,wall,'projecting core')
                    for sg in (-1,1):strip(mid+sg*1.72,t+2.55,1.92,wall)
                    box(mid,H-2.85,t+2.13,w,3.54,3.45,accent,'upper oriel')
                    win(mid,H-2.11,t+3.89,4.38,1.51,3)
                    canopy(mid,t+2.5)
                else:
                    box(mid,0,t+.34,3.58,H,.71,'394553','stair glazing')
                    for j in range(floors):box(mid,j*p+.32,t+.73,3.58,.13,.14,'b7b3aa','transom')
                    for sg in (-1,1):strip(mid+sg*2.88,t+.12,1.55,wall,1)
                    canopy(mid,t+.69)
            else:
                sg=idx-1
                if n==38:
                    terrace(mid-sg*w*.26,t+.08,w*.41,'ogogpgoop')
                    strip(mid+sg*w*.37,t+.14,w*.21,accent,1)
                else:
                    strip(mid-sg*w*.37,t+.16,1.42,wall,1)
                    strip(mid+sg*w*.37,t+.17,1.62,accent,1)
                u=mid+sg*w*(.108 if n==38 else 0)
                wd=w*(.32 if n==38 else .49)
                for j in range(floors):
                    for h in [-1,1]:box(u+h*wd*.25,j*H/floors,t+.52,wd*.5-.035,H/floors-.04,1.08,wall,'precast panel')
            continue
        if st==2 and kind=='tower' and idx==1 and side==1:
            for sg in (-1,1):
                terrace(mid+sg*2.39,t+.11,2.99,'opgoptopo')
            canopy(mid,t);continue
        for j in range(count):
            step=w/count;u=l+(j+.5)*step
            sg=1 if (idx+j)%2==0 else -1
            if kind=='tower':sg=-1 if idx==0 else 1
            bw=min(3.54,step*.398)
            if kind=='gate' and side>0:
                box(u,0,t+side*.14,step*.58,H,.32,wall,'blade')
                strip(u-sg*1.35,t+side*.37,2.64,wall)
                strip(u+sg*3.48,t+side*.16,1.32,accent,1)
            else:
                x=u+sg*.221*step
                if st==2 and ((kind=='wing' and idx%2 and j%2==0) or (n in (1,3,5) and (j+idx)%2==0 and side==1)):
                    strip(x,t+side*.125,bw*.82,wall)
                else:terrace(x,t+side*.11,bw,['poogootpg','ogpopgoao','gopogpoop'][(n+j+idx)%3])
                strip(u-sg*.221*step,t+side*.09,min(step*.32,2.46),accent if kind in ('cream','shop') else wall)
            if kind=='shop':
                win(u,.16,t+side*.11,step-.73,2.46,5)
                box(u,2.73,t+side*.68,step,.28,1.47,accent,'shop shade')
            elif j==0 and idx%2==0:canopy(u,t)
            else:win(u,.76,t+side*.09,2.15,1.67)
    if st:
        for sg,edge in [(-1,l),(1,r)]:
            if idx+sg in range(len(runs)):continue
            start=len(rows);side=1
            if n in (34,36):
                box(0,2.91,.15,6.53,H-5.01,.36,'d8d0bc','end render')
                for u in [-6,6]:strip(u,.1,1.58,wall)
            else:
                for z0 in np.arange(-D*.3,D*.37,4.2):strip(z0,.08,1.81,wall)
            rotate(start,sg,edge,ridge)
    roof='a4644c' if kind=='brick' else '89877f'
    if st<2:
        slope(mid,ridge,w+.3,D,H,.36,1,roof,1)
        continue
    # Folded metal and clay caps, with independent eaves at vertical joints
    tilt=1.88 if kind in ('wing','gate','brick','split') else 1.12
    if kind=='tower':tilt=.67
    if kind=='shop':tilt=.93;roof='a79a89' if n!=3 else '676363'
    if kind=='low':roof=('aa6955' if (n,idx) in [(6,0),(24,0),(26,3)] else ['938783','b2a596','877f79'][(n+idx)%3])
    if kind=='wing':roof={8:'7b7374',16:'84858c',18:'a49889'}.get(n,'999088')
    crest=ridge+D*(.09 if idx%2 else -.08)
    for side in (-1,1):
        outside=f+.58 if side>0 else b-.58
        length=abs(crest-outside)
        slope(mid,(crest+outside)/2,w+.49,length,H,tilt,-side,roof,1)
        for u in np.arange(l+.43,r,.91):
            quad([u,H+.02,outside],[u+.038,H+.02,outside],[u+.038,H+tilt+.02,crest],[u,H+tilt+.02,crest],rgb(roof,-26),1,1)
        box(mid,H-.21,outside,w+.54,.21,.21,'67615b','gutter')
        t=front if side>0 else rear
        if kind in ('wing','tower'):
            levels=2+(1 if kind=='tower' or n==16 and idx==1 else 0)
            start=H-levels*p
            if idx%2 or kind=='tower' or n==12:
                for j in range(10*levels):
                    box(mid,start+j*p/10,t+side*.102,w,p/10-.014,.143,accent,'sheet')
            else:
                x=mid+(-1 if idx==0 else 1)*w*.36
                box(x,start,t+side*.082,w*.26,levels*p,.115,accent,'return cladding')
                slope(mid, t+side*.82,w+.44,3.56,H+.01,1.52,1 if idx else -1,'998363')
            if kind=='tower':
                for sign in (-1,1):
                    box(mid+sign*(w*.5-.19),.08,t+side*.55,.36,H+.73,1.35,'c2c1bb','tower blade')
                if side==1 and idx!=1:
                    sg=idx-1
                    u=mid+sg*w*(.108 if n==38 else 0)
                    wd=w*(.49 if n==38 else .57)
                    for j in range(26):box(u,H-2.6*p+j*p/10,t+1.04,wd,p/10-.014,2.07,accent,'metal crown')
                    for j in range(2):win(u,H-(j+.76)*p,t+2.13,wd*.54,1.41,2)
                if idx==1 and (side<0 or n==42):
                    box(mid,0,t+side*.34,1.29,H+1,.75,'525d65','stair slit')
                    for j in range(floors):box(mid,j*p+.32,t+side*.8,1.36,.15,.25,'bfbbb0','slit joint')
            if kind=='wing' and idx%2:
                for sg in (-1,1):
                    box(mid+sg*w*.433,.12,t+side*.19,.14,H,.22,'8c8881','pipe')
        if kind=='brick':
            for j in range(1,int(H/.23)):
                box(mid,j*.23,t+side*.012,w,.014,.026,rgb(wall,23),'brick course')
            for j in range(count):
                x=l+(j+.5)*w/count
                box(x,.02,t+side*.22,.57,H-.05,.5,'d4c6b5','concrete rib')
                if n in (34,36):
                    slope(x,t+side*.91,3.54,2.77,H+.15,.93,1 if j else -1,'9e543b')
        if kind=='shop':
            for j in range(count):
                x=l+(j+.5)*w/count
                box(x,2.87,t+side*.26,w/count-.3,.55,.42,['873432','4d5852','c8c0ab'][(j+n)%3],'shop sign')
                for sign in (-1,1):box(x+sign*(w/count*.5-.22),0,t+side*.38,.35,3.12,.74,'9d9180','shop pier')
            if n in (3,5):
                box(mid,H-2.31,t+side*.42,4.52,2.41,.84,'b1a289','attic bay')
                win(mid,H-1.89,t+side*.94,3.61,1.3,3)
        if kind in ('low','cream') and idx%2==0:
            box(mid,H-.47,t+side*.63,4.9,.56,2.4,accent,'attic brow')
            slope(mid,t+side*.74,5.08,2.83,H+.07,.56,-side,roof,1)
        if kind in ('gate','split') and idx!=1:
            sign=-1 if idx==0 else 1
            box(mid+sign*w*.349,0,t+side*.17,w*.298,H,.25,'bdb7aa','outer return')
            for y in np.arange(g,H,p):box(mid+sign*w*.349,y,t+side*.33,w*.298,.06,.105,'8e8981','joint')
            slope(mid,t+.55*side,w+.81,3.51,H+.16,1.48,-sign,'895c49')
    box(mid,H+tilt-.04,crest,w+.49,.18,.23,rgb(roof,-18),'ridge')
    for u in [-.24,.24]:vent(mid+w*u,crest-.89,H+tilt)
    if idx%2 or kind=='tower':
        box(mid,H,crest,3.47,tilt+.54,3.19,'b7aa97','stair head')
        slope(mid,crest,3.76,3.38,H+tilt+.52,.35,1,'786f68')

 rows.append([0,0,0,0,0,0,'#888888','roofMesh',0,0,0,dict(xyz=tri,colors=colors)])
 return dict(osm=ids[n],center=center.tolist(),angle=layout(n)[1],boxes=rows,studio=dict(address=n,fit=cfg))
