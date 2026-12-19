from group import *
from fit import traces
# Street-aligned tile coordinates for visible housings and seams along the spine.
housings={11:[(255,157,36,49),(488,216,49,47),(674,215,53,56)],13:[(206,196,39,49),(365,196,39,49),(551,125,32,51)],15:[(259,199,75,43),(442,201,64,43)],17:[(268,193,65,41),(445,175,65,41)],19:[(174,198,66,42),(310,199,65,43),(455,204,62,43),(620,207,66,42)],21:[(390,245,101,34)],35:[(240,150,56,41),(370,145,54,41),(554,208,55,43)],37:[(200,177,52,54),(333,178,47,54),(519,182,46,57),(638,178,37,48)]}
import math,random
def tint(color,v):
 return ''.join(f'{max(0,min(255,c+v)):02x}' for c in bytes.fromhex(color))
def build(n):
 reg=read(d/f'fit{n}.json')
 center,angle,_=layout(n)
 runs=reg['runs'];p=reg['pitch'];s=reg['slope']
 rows=[];tri=[];colors=[]
 sat=cv2.imread(str(d/f'sat{n}.jpg'))[:,:,::-1]
 def sample(u,v):
    pixels=sat[int(v)-12:int(v)+13,int(u)-12:int(u)+13].reshape(-1,3)
    rgb=np.median(pixels,axis=0)
    return bytes(np.clip(rgb*.88+9,72,211).astype('uint8')).hex()
 rng=random.Random(n)
 def box(x,y,z,w,h,depth,c,tag='wall'):
    if min(w,h,depth)<=.001:return
    rows.append([round(x,4),round(y+h/2,4),round(z,4),round(w,4),round(h,4),round(depth,4),'#'+c,tag,face])
 def quad(a,b,c,e,color,axis,direction=1):
    pts=np.array([a,b,c,e])
    if np.cross(pts[1]-pts[0],pts[2]-pts[0])[axis]*(side if axis==2 else direction)<0:pts=pts[::-1]
    tri.extend(pts[[0,1,2,0,2,3]].round(4).ravel().tolist());colors.extend(['#'+color]*2)
 wall='e2ddcf';trim='e4e0d4';glass='52616a';metal='544f49'
 accent={23:'cc9248',21:'c48742',13:'d2bcb3',37:'c7a097',11:'ceada6'}.get(n,'d3a89d')
 def win(x,y,z,w,h,count=3,shade=False):
    col=rng.choice(['57636a','495458','687279','626566','777871','44484b'])
    box(x,y,z,w,h,.066,col,'pane')
    for j in range(count+1):box(x-w/2+w*j/count,y,z+side*.05,.058,h,.08,trim,'frame')
    for yy in (y,y+h-.064):box(x,yy,z+side*.05,w,.065,.09,trim,'frame')
    box(x,y-.05,z+side*.08,w+.1,.061,.23,'bcb8af','sill')
    if shade:box(x,y+h*.38,z+side*.108,w-.06,h*.62,.045,'d5d0bf','blind')
 def ac(x,y,z):
    box(x,y,z+side*.19,.73,.5,.38,'dedbcf','condenser')
    for j in range(5):box(x,y+.09+j*.076,z+side*.39,.46,.037,.03,'716f6b','vent')
 def balcony(x,y,z,w,j,t):
    depth=1.55 if n not in (21,23) else 2.03
    if n in [15,19] and side==1:
        depth+=.28 if (idx+sign)%3 else -.18
    if n in (21,23):depth+=.34 if sign==1 else -.05
    rim=z+side*depth
    box(x,y,z+side*depth/2,w,.17,depth+.14,'d1cabd','balcony')
    for edgeSign in (-1,1):
        box(x+edgeSign*(w/2-.055),y+.14,z+side*depth/2,.12,1.02,depth,t,'return')
    if side==1 and n==37 and idx==2 and sign==-1:
        box(x,y+.28,rim-.08,w-.12,.7,.14,'686746','planter')
        for q in range(10):
            box(x-w*.4+q*w*.09,y+.97,rim-.08,.21,.08+.08*(q%3),.24,'576343','plant')
    box(x,y+.14,rim,w,.16,.09,t,'base')
    box(x,y+1.12,rim,w,.056,.076,metal,'rail')
    for u in np.linspace(-w/2+.11,w/2-.11,17):box(x+u,y+.26,rim,.026,.87,.035,metal,'picket')
    if side==1 and n==11 and idx==1 and sign==1 and lev==2:
        box(x,y+.96,rim-.06,w,1.6,.06,'446a64','screen')
    if side==1 and n==35 and idx==2 and sign==-1 and lev==0:
        box(x,y+1.32,rim,w,.11,1.55,'b4919a','awning')
    modes={(15,1,-1):'ogooat',(15,1,1):'gooogo',(19,1,-1):'gsooga',(19,2,1):'goaoso',(19,3,-1):'oogoso',(19,3,1):'oogaos',(17,0,1):'aosoog',(35,2,-1):'soo',(37,2,1):'goo',(13,0,1):'oao'}
    pattern=modes.get((n,idx,sign),'') if side==1 else ''
    mode=pattern[lev] if lev<len(pattern) else ''
    if mode=='t':box(x,y+1.12,rim-side*.08,w,1.08,.06,'477367','shade')
    if mode=='a':
        for q in range(10):
            box(x+w*((q+.5)/10-.5),y+spacing-.43,rim,w*.1,.081,1.36,'a07963' if q%2 else 'e6d9c7','awning')
    if mode=='g':
        for e in (-1,1):
            box(x+e*(w/2-.06),y+1.12,(z+rim)/2,.1,spacing-1.11,depth,'6f7776','enclosure')
    if mode=='s' or (not mode and j%7 in (1,4)):box(x,y+.29,rim-side*.04,w-.12,.75,.045,['b6ac92','958379','95998f'][j%3],'screen')
    if mode=='g' or (not mode and j%11==3 and n not in (21,23)):win(x,y+1.15,rim-side*.06,w-.1,spacing-1.19,4)
    if not mode and j%13==7:box(x,y+p-.43,rim,w,.07,1.22,'567469','awning')
 def crown(l,r,z,h,base,hand,col,variant):
    short=side==1 and (n,idx,j) in [(37,1,1),(35,1,0),(13,1,0),(11,1,1),(17,0,1)]
    if short and k>4:
        base+=p*.84
        win((l+r)*.5,base-1.94,z-side*1.41,3.3,1.52,3)
    # Sloping shingle strips stop at the two punched openings.
    w=r-l
    def edge(y):return z-side*s*(y-base)/(h-base)
    def plate(x1,x2,y1,y2):
        if x2-x1<.01:return
        strips=max(1,round((y2-y1)/.32))
        for a,b in zip(np.linspace(y1,y2,strips+1),np.linspace(y1,y2,strips+1)[1:]):
            # Stagger projecting cladding joints and retain localized weathering.
            pitch=.66 if n in [35,37] else 1.1
            cuts=[x1]+list(np.arange(x1+pitch*(.5 if round(a/.32)%2 else 1),x2-.03,pitch))+[x2]
            for u,v in zip(cuts,cuts[1:]):
                stain=-17 if n in (35,37) and rng.random()<.14 else 0
                quad([u,a,edge(a)],[v,a,edge(a)],[v,b,edge(b)],[u,b,edge(b)],tint(col,rng.randrange(-9,10)+stain),2)
            box((x1+x2)/2,a,edge(a),x2-x1,.023,.04,tint(col,-22),'tile seam')
    inner=z-side*1.52
    box((l+r)/2,base,inner-side*.21,w,h-base,.44,'8f8980','attic')
    box((l+r)/2,base,z-side*.84,w,.135,1.77,'d2cabe','soffit')
    box((l+r)/2,h-.05,edge(h),w+.08,.12,.19,'555459','flashing')
    for x in (l+.045,r-.045):
        box(x,base,z-side*1.14,.09,h-base,1.29,wall,'cheek')
        quad([x,base,z],[x,h,edge(h)],[x,h,inner],[x,base,inner],wall,0)
        quad([x,base,inner],[x,h,inner],[x,h,edge(h)],[x,base,z],wall,0,-1)
    bottom=base
    for level,(a,b) in enumerate([(h-2.08,h-.65)] if short or k<=4 else [(base+1.02,base+2.55),(h-1.99,h-.67)]):
        if a<bottom:continue
        ww=min(w*.69,4.35 if not level else 3.52)
        if side==1 and n in (35,37,13) and j==1:ww*=.68 if not level else .77
        if side==1 and n==37 and idx==2 and j==1:ww=2.03
        if side==1 and n==35 and idx==2 and j==0:ww=4.33
        mid=(l+r)/2+hand*(w-ww)*.28
        x1=mid-ww/2;x2=mid+ww/2
        plate(l,r,bottom,a);plate(l,x1,a,b);plate(x2,r,a,b)
        zz=edge(a)
        box(mid,a,(zz+inner)/2,ww,.105,abs(zz-inner)+.18,'c4bcb0','reveal')
        for x in [x1,x2]:box(x,a,(edge(b)+inner)/2,.095,b-a,abs(edge(b)-inner),col,'reveal')
        win(mid,a+.08,inner+side*.06,ww-.12,b-a-.1,4,variant%6==2)
        box(mid,b-.06,edge(b)-side*.34,ww+.12,.09,1.02 if variant%3 else 1.65,'797875','hood')
        if not level:
            box(mid,a+.26,zz,ww,.052,.07,metal,'rail')
            if variant%4==0:box(mid,a+.34,zz,ww,.82,.055,'474748','awning')
        bottom=b
    plate(l,r,bottom,h)
 for idx,(l,r,f,b,k,cl,roof) in enumerate(runs):
    h=k*p+reg['dh']+.32+reg.get('dh_by_run',[0]*len(runs))[idx]
    base=h-(1.77 if k>4 else 1.07)*p
    floors=k-3 if k>4 else k-2
    ground=min(3.53,base-floors*p+.12)
    spacing=(base-ground)/floors
    if k==4:accent={25:'be977f',27:'d3aaa3',29:'c3a490',31:'c5a79c',33:'c2a095'}[n]
    L,R,F,B,*_=(reg['trace'] if 'trace' in reg else traces[n])[idx]
    X,Y,W,D=(reg['service'] if 'service' in reg else housings[n])[idx]
    def tx(u):return l+(r-l)*(u-L)/(R-L)
    def tz(v):return b+(f-b)*(v-B)/(F-B)
    width=r-l;mid=(l+r)/2
    face=0;side=1
    box(mid,0,(f+b)/2,width,base,f-b-4.9,wall)
    box(mid,base,(f+b)/2,width,h-base-.18,f-b-3,wall,'upper mass')
    # Individual front and rear falls draining away from the raised central service strip.
    roofcolor=dict(tan='a39181',rose='af8878',light='b2b6b7',grey='8d8888')[roof]
    ridge=tz(Y)
    if k==4:ridge=min(f-4.1,max(b+4.1,ridge))
    for side in [1,-1]:
        face=faces[n] if side==1 else (faces[n]+len(layout(n)[2])//2)%len(layout(n)[2])
        z=f if side==1 else b
        eave=z-side*s
        core=ridge+side*2.35
        for part in range(2):
            left=l+part*width/2;right=left+width/2
            color=sample(L+(part+.5)*(R-L)/2, (F-28 if side==1 else B+26))
            for splice in (left+.06,right-.06):
                for a1,a2 in zip(np.linspace(0,1,7),np.linspace(0,1,7)[1:]):
                    box(splice,h+.54*a1+.015,eave+(core-eave)*(a1+a2)/2,.098,.105,abs(core-eave)/6+.04,tint(color,-28),'standing seam')
            quad([left,h,eave],[right,h,eave],[right,h+.54,core],[left,h+.54,core],color,1)
            for x in [left,right]:
                if x==r:quad([x,h-.24,eave],[x,h-.24,core],[x,h+.54,core],[x,h,eave],wall,0)
                if x==l:quad([x,h,eave],[x,h+.54,core],[x,h-.24,core],[x,h-.24,eave],wall,0,-1)
            for xx in [left+width*.13]:
                box(xx,h+.25,(core+eave)/2,.47,.74,.58,'b3ab9f','flue')
                box(xx,h+.98,(core+eave)/2,.59,.09,.69,'57565a','cap')
        skin=dict(silver='a1a5a9',grey='807e80',blue='646977',sand='aa9d89')[cl]
        front=z-side*1.82
        box(mid,0,front-side*.46,width,base,.94,wall)
        # Paired balcony verticals flanking a blank blade. The ochre block has a wider corner strip.
        margin=.16 if n in (21,23) else .045
        for j,sign in enumerate([-1,1]):
            orient=-sign
            u=mid+sign*width*(.26 if k==4 else .23 if n not in (21,23) else .12)
            a=mid+sign*width*.084;v=mid+sign*width*(.5-margin)
            crown(min(a,v),max(a,v),z,h,base,orient,skin,idx*2+j+n+(side<0))
            bx=u+sign*.25
            wx=bx+orient*(min(2.46,width*.172) if k==4 else 2.46)
            if n in (21,23):wx=bx+sign*2.46
            bw=min(2.94,width*.153)
            for lev in range(floors):
                y=ground+lev*spacing
                code=lev+idx*3+j*5+n+int(side<0)
                box(wx,y,front+side*.055,1.98,spacing,.092,accent if n not in (37,13) else 'd8cfc0','infill')
                win(wx,y+.88,front+side*.135,1.86,1.44,2,code%6==1)
                win(bx,y+.19,front+side*.1,bw-.18,2.29,3)
                balcony(bx,y,front+.11*side,bw,code,accent)
                if code%3==0:ac(bx-sign*(bw*.5+.48),y+1.4,front)
            if n in (21,23):
                cx=mid+sign*width*.429
                for lev in range(floors+1):
                    y=ground+lev*spacing
                    box(cx,y,z-side*.93,2.56,spacing,1.76,'a25642','brick')
                    for course in range(8):
                        box(cx,y+.1+course*.108,z-side*.034,2.53,.014,.026,'714637','mortar')
                    box(cx,y+.87,z+side*.08,2.61,.12,.43,trim,'corner sill')
                    box(cx,y+2.55,z+side*.08,2.61,.18,.43,trim,'lintel')
                    win(cx,y+1,z,2.39,1.52,3)
                    for e in [-1,1]:box(cx+e*1.33,y,z,.18,spacing,.38,trim,'fin')
            win(bx, .21 if k>4 else .75,front+side*.07,3.8 if k>4 else 2.42,ground-.49 if k>4 else 1.65,4 if k>4 else 3)
            box(bx,ground-.24,front+side*.63,4.52 if k>4 else 2.85,.14,1.42 if k>4 else .54,'686765','canopy')
        box(mid,base,z-side*1.24,width*.17,h-base,.68,wall)
        box(mid,h-p*.82,z-side*.79,width*.17,p*.79,.42,skin,'link')
        win(mid,.12,front+side*.09,2.24,2.49,2)
        box(mid,2.66,front+side*.81,3.76,.13,1.85,'864638' if n==13 else '76716a','entrance')
        for q in range(3):box(mid,.12*q,front+side*(1-q*.17),3.49,.12,1.86-q*.34,'bfbab2','step')
    box(mid,h-.2,ridge,width,.75,4.74,'918b85','ridge')
    for q in range(3):
        box(l+(q+.5)*width/3,h+.54,ridge,width/3,.1,4.82,sample(L+(q+.5)*(R-L)/3,Y),'roof')
    x=tx(X);ww=W/8;dd=D/8
    box(x,h+.22,ridge,ww,1.72,dd,'aba9a4','stair')
    box(x,h+1.94,ridge,ww+.27,.17,dd+.21,sample(X,Y),'roof')
    for j in [-1,1]:
        box(x+ww*.27*j,h+2.11,ridge,.8,.24,.84,'c2c0af','hatch')
        box(x+ww*.49*j,h+.64,ridge+.25,.32,1.66,1.05,'585958','exhaust')
        box(x+ww*.49*j,h+2.3,ridge+.25,.46,.08,1.2,'a6a599','cap')
    if n in (21,23):
        for j in [-1,1]:
            box(mid+j*width*.44,h-.1,ridge,width*.12,.81,4.66,'55555a','recess')
    for sign,x in [(-1,l),(1,r)]:
        for zz,ss in [(b,-1),(f,1)]:
            # Close the overhang outside the two tiled bays.
            capwidth=width*(.16 if n in (21,23) else .045)
            box(x-sign*capwidth/2,h-.27,zz-ss*1.07,capwidth,.27,1.04,'c2bfb5','eave')
        if (sign==-1 and idx==0) or (sign==1 and idx==len(runs)-1):
            for lev in range(floors+2):
                y=ground+lev*spacing
                if y+2.06>h:continue
                if y+2.06>h:continue
                box(x+sign*.06,y+.91,f-3.41,.14,1.12,.87,'636a6a','end window')
                box(x+sign*.105,y+.87,f-3.41,.21,.08,1.02,'e1dfd5','sill')
            if n in (21,23):
                for offset in (-4.65,4.65):
                    box(x+sign*.54,ground,ridge+offset,1.15,h-ground-.35,4.91,wall,'projecting end wing')
                    for storey in range(floors):
                        box(x+sign*1.14,ground+storey*spacing+.92,ridge+offset,.12,1.39,1.14,glass,'return glazing')
                    box(x+sign*.55,h-.35,ridge+offset,1.29,.17,5.04,'6b7176','return cap')
            else:box(x,0,ridge,.33,h-.2,1.8,'c5bdb1','end spine')
            for lev in range(floors+1):
                y=ground+lev*spacing
                if y+2.48>h:continue
                if y+2.48>h:continue
                box(x+sign*.065,y+.32,b+4.08,.14,2.16,2.55,glass,'end glazing')
                if n in [11,13,35,37,27,29,31,33]:
                    box(x+sign*.73,y,ridge,1.61,.17,2.84,trim,'end slab')
                    box(x+sign*1.48,y+.17,ridge,.15,.86,2.84,accent,'end parapet')
                    for e in [-1,1]:box(x+sign*.73,y+.17,ridge+e*1.34,1.58,.85,.14,accent,'return')
                    box(x+sign*.28,y+.17,ridge,.24,2.25,2.23,glass,'end glazing')
                    box(x+sign*1.43,y+1.13,ridge,.07,.07,2.84,metal,'end rail')
                else:box(x+sign*.15,y+.18,ridge,.11,1.13,.97,'686763','landing')
            if n in (21,23):
                box(x-sign*1.68,0,f-1,2.4,ground,1.9,glass,'shop')
                for du in [-1,0,1]:box(x-sign*1.68+du,0,f-.025,.1,ground,.11,trim,'mullion')
    if idx:
        ll,rr,ff,bb,kk,*_=runs[idx-1]
        low=min(h,kk*p+reg['dh']+.32)-.95
        F=min(ff,f)-2.84;B=max(bb,b)+2.84
        if k==4 and F-B<3:F=min(ff,f)-1.9;B=max(bb,b)+1.9
        x=(rr+l)/2;gap=l-rr
        if gap>.05:
            if n==13 and idx==1:
                side=1
                box(x,.02,F+.39,gap,2.87,.62,'98372d','shop')
                for edge in (-1,1):
                    box(x+edge*1.27,.33,F+.78,.65,2.18,.09,'524644','display')
                    box(x+edge*1.27,.5,F+.845,.5,1.81,.06,'a48966','poster')
                    for dt in range(3):box(x+edge*1.27,.95+.36*dt,F+.89,.37,.036,.035,trim,'lettering')
                    win(x+edge*2.85,.36,F+2.31,1.5,1.99,2)
                    box(x+edge*2.85,.1,F+1.99,1.8,2.71,.56,'a13227','red fascia')
                for dt in range(5):
                    box(x,.14*dt,F+3.89-.4*dt,3.8,.14,.56,'b3b0a7','entry stair')
                    for edge in (-1,1):
                        box(x+edge*1.82,.14*dt,F+3.89-.4*dt,.051,.99,.051,'8b3126','post')
                        box(x+edge*1.82,.14*dt+.94,F+3.89-.4*dt,.072,.076,.52,'8b3126','handrail')
                win(x, .18,F+.89,1.78,2.47,2)
                box(x,2.81,F+.93,5.1,.29,2.19,'862821','shop sign')
                box(x,.54,F+1.64,3.8,.16,1.5,'bcb8ac','landing')
                for u in [-1,1]:box(x+u*1.54,.02,F+1.31,.1,2.82,.12,'852d2b','post')
            box(x,0,(F+B)/2,gap+.04,low,F-B,'bbafa4','stair core')
            box(x,low,(F+B)/2,gap+.1,.18,F-B+.1,'858383','roof')
            if k==4:
                for edge in (-1,1):
                    box(x+edge*gap*.44,low+.18,(F+B)/2,.105,.29,F-B,'aca697','party wall')
                box(x,low+.18,(F+B)/2,gap*.64,.21,min(2.2,(F-B)*.65),'606973','stair light')
            for side,z in [(1,F),(-1,B)]:
                for q in range(min(k,kk)-1):
                    if q==0 and n==13 and idx==1 and side==1:continue
                    y=.34+q*p
                    box(x,y,z+side*.1,gap,.85,.16,'ac7660','brick')
                    if gap>1:win(x,y+.9,z+side*.14,gap*.87,1.48,3)
                    box(x,y+.05,z+side*.43,gap,.13,.98,'b3aaa0','landing')
                    box(x,y+1,z+side*.86,gap,.047,.07,metal,'rail')
 rows.append([0,0,0,0,0,0,'#888888','roofMesh',0,0,0,dict(xyz=tri,colors=colors)])
 return dict(osm=ids[n],center=center.tolist(),angle=angle,boxes=rows,studio=dict(address=n,fit=reg))
