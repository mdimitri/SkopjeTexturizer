"""ASNOM tower family, axes run from each elevation toward its outward normal."""
import math,random
def tower(m):
    n=m['studio']['address'];cfg=m['studio']['fit'];runs=cfg['runs']
    X=runs[-1][1];Z=runs[0][2];levels=runs[0][4];H=runs[0][5];G=3.12;P=(H-G)/(levels-1)
    rng=random.Random(n)
    rows=[];xyz=[];colors=[]
    wall={38:'d9d4c6',40:'d6d3ca',42:'e1dcd1'}[n]
    metal={38:'919fa1',40:'576d80',42:'8295a1'}[n]
    dark='465661';trim='e4e0d4'
    def pt(x,y,z):
        return [(x,z,-x,-z)[k],y,(z,-x,-z,x)[k]]
    def box(x,y,z,w,h,d,c,tag):
        if min(w,h,d)<.002:return
        rows.append([*[round(q,4)for q in (*pt(x,y+h/2,z),w,h,d)],'#'+c,tag,k,0,k*math.pi/2])
    def tri(a,b,c,col):
        for v in (a,b,c):xyz.extend(round(q,4)for q in pt(*v))
        colors.append('#'+col)
    def roof(x,z,w,d,y,rise,col):
        # Four individual hips with closed soffit, metal edge and short ridge.
        l=x-w/2;r=x+w/2;f=z+d/2;b=z-d/2
        a=(l,y,b);e=(r,y,b);g=(r,y,f);j=(l,y,f)
        u=(x-w*.19,y+rise,z);v=(x+w*.19,y+rise,z)
        for t in [(a,j,u),(j,g,v),(j,v,u),(g,e,v),(e,a,u),(e,u,v)]:tri(*t,col)
        box(x,y-.18,z,w,.18,d,'666c70','eaves')
        box(x,y+rise-.02,z,w*.39,.085,.134,'6b7072','ridge')
        for q in (-1,1):
            box(x,y-.1,z+q*d/2,w,.17,.12,'757a79','gutter')
    def window(x,y,z,w,h,panes=2,shade=True):
        box(x,y-.06,z+.05,w+.21,h+.14,.12,'716e66','reveal')
        box(x,y,z+.12,w,h,.066,rng.choice(['57636d','45515d','66727c','79848b']),'pane')
        for i in range(panes+1):box(x+w*(i/panes-.5),y,z+.174,.067,h,.1,trim,'mullion')
        for j in (0,h-.065):box(x,y+j,z+.164,w+.09,.07,.12,trim,'frame')
        box(x,y-.081,z+.164,w+.24,.084,.34,'c0bbae','sill')
        if shade and rng.random()<.33:
            q=rng.choice([.24,.44,.86])*h
            box(x,y+h-q,z+.227,w-.07,q,.071,'c5c0b6','shutter')
    def clad(x,z,y,w,h,depth,c):
        box(x,y,z-depth/2,w,h,depth,c,'metal crown')
        count=max(1,round(w/.33))
        for i in range(count):
            box(x-w/2+(i+.5)*w/count,y,z+.022,.031,h,.054,'89969d' if n==40 else 'aab5b6','fold')
        for j in range(1,round(h/P)):box(x,y+j*P,z+.033,w,.056,.076,dark,'joint')
        box(x,y-.14,z-depth/2,w+.1,.15,depth+.08,dark,'soffit')
    def terrace(x,z,w,y,j,depth,closed):
        lip=z+depth
        box(x,y-.06,z+depth/2,w,.18,depth+.17,'c6bfb1','deck')
        box(x,y-.1,lip,w+.06,.15,.28,'e4dfd3','fascia')
        if not closed or n==42:
            box(x,y+.13,lip+.095,w+.04,.29,.12,'798e9b' if n!=38 else 'b2a898','spandrel')
            box(x,y+.42,lip+.096,w+.05,.065,.14,trim,'drip')
        window(x,y+.13,z,w*.76,P-.46,3,False)
        if closed:
            box(x,y+.11,lip-.1,w-.04,.81,.21,rng.choice(['acb1af','97a2a3','b7ad9c','808890']),'infill')
            window(x,y+.95,lip-.17,w-.2,P-1.11,4)
        else:
            box(x,y+.13,lip,w,.33,.2,rng.choice(['b6afa1','949da0','d1c8b3']),'planter')
            for i in range(11):box(x+w*(i-5)/10,y+.46,lip,.035,.61,.039,'454c51','picket')
            for t in (.51,1.05):box(x,y+t,lip,w+.06,.057,.086,'444b50','rail')
            for sign in (-1,1):
                box(x+sign*(w/2-.055),y+.15,lip-depth*.46,.103,.89,depth*.94,'bcb8ad','return')
                box(x+sign*(w/2-.14),y-.33,lip-.45,.22,.29,.88,'b0a99b','corbel')
            if rng.random()<.13:box(x,y+P-.47,lip-.1,w,.28,.67,'934d40','awning')
    k=0
    # Inset base with a structural core. Four unequal arms and recessed corner bays.
    box(0,0,0,2*X-5.8,H-.52,2*Z-5.8,wall,'structure')
    box(0,H-.57,0,2*X-12.65,.53,2*Z-12.65,'a39e93','roof')
    for sx in (-1,1):
        for sz in (-1,1):
            box(sx*(X-3.57),0,sz*(Z-3.57),4.76,H-1.45,4.76,wall,'corner mass')
            roof(sx*(X-3.57),sz*(Z-3.57),5.03,5.04,H-1.45,.49,'94918a')
    for k in range(4):
        R,L=(Z,X) if k%2==0 else (X,Z)
        service=k%2==(1 if n==42 else 0)
        slit=service and (n!=38 or k==2)
        top=H+([1.62,0,-.32,.56] if n==38 else [1,.41,.53,-.42] if n==40 else [.84,1.32,-.34,.33])[k]
        count={38:1,40:3,42:2}[n];start=H-count*P
        base=R-2.67
        box(0,0,base-1.48,2*L-2.9,H-.41,3,wall,'wing')
        box(0,.01,base-.12,2*L-2.36,G-.08,.27,'aaa59c','plinth')
        # Corner returns carry an opaque precast strip and a thin ribbon of light.
        for sg in (-1,1):
            corner=L-3.6
            box(sg*corner,0,R-1.42,4.84,H-1.48,.61,wall,'corner blade')
            if service:
                box(sg*(L-3.18),0,R-1.088,3.54,start,.23,'8e8982','joint bed')
                for edge in (1.42,4.97):
                    box(sg*(L-edge),0,R-.84,.18,start+.23,.55,trim,'end rib')
            else:
                # The outer loggias have their own slab line outside the double centre stack.
                for j in range(1,levels-count):
                    terrace(sg*(L-3.24),R-.963,2.38,G+(j-1)*P,j,1.19,(j+k+sg)%5!=1)
                box(sg*(L-4.58),.12,R-.39,.18,start-.14,1.76,trim,'outer blade')
                box(sg*(L-1.95),.12,R-.4,.16,start-.14,1.62,wall,'outer blade')
            for j in range(levels-count):
                y=G+(j-1)*P if j else 0
                height=P if j else G
                for i in range(2):
                    box(sg*(L-3.73+i*1.23),y,R-1.035,1.192,height-.046,.196,wall,'precast panel')
                if not service or n==38:window(sg*(L-5.26),y+.85,R-1.1,1.08,1.43,1)
                else:box(sg*(L-5.26),y,R-1.03,1.31,height-.034,.19,wall,'precast panel')
                if j%4==2:
                    box(sg*(L-5.14),y+.19,R-.77,.76,.49,.5,'b5b3aa','AC')
                box(sg*(L-1.96),y,R-1.08,1.32,height-.025,.22,metal,'end ribbon')
                if service:window(sg*(L-1.96),y+.8,R-.96,1.04,1.46,1)
            box(sg*(L-1.3),.15,R-1.01,.26,start-.15,.32,metal,'corner seam')
            if service:
                clad(sg*corner,R-.18,start,4.91,top-start-.35,1.81,metal)
            else:
                clad(sg*corner,R+.21,start,4.94,top-start-.35,2.1,metal)
                for j in range(count):
                    for i in (-1,1):window(sg*corner+i*1.02,start+j*P+.74,R+.23,1.42,1.36,2,False)
            roof(sg*corner,R-3.54,5.16,7.77,top-.24,.54,'9e9c94' if k%2 else '918e87')
        if service:
            span=L-6
            core=2.74 if slit else 2.98
            for sg in (-1,1):
                w=span-core
                for j in range(1,levels):
                    if slit:
                        y=G+(j-1)*P
                        box(sg*(core+w/2),y,base+.56,w-.08,P-.024,1.14,wall,'recessed shaft')
                        window(sg*(core+.72),y+.86,base+1.15,1.06,1.28,1)
                    else:terrace(sg*(core+w/2),base+.023,w-.14,G+(j-1)*P,j,1.49,(j+k+sg+n)%5 in (1,3))
                box(sg*(span-.11),G,base+.95,.22,H-G,2.13,wall,'balcony cheek')
                box(sg*(core+w/2),H-.61,R-3.98,w,.55,6.26,metal,'attic return')
                roof(sg*(core+w/2),R-3.98,w+.14,6.59,H,.46,'aaa8a1')
            if slit:
                for sg in (-1,1):
                    box(sg*1.52,0,R-1.02,.16,H+.47,3.55,dark,'shaft fin')
                    box(sg*2.15,top-.12,R+.16,1.66,1.04,1.68,metal,'stair crest')
                    box(sg*2.15,top+.91,R+.16,1.84,.12,1.87,'48535d','coping')
                box(0,0,base+.067,3.54,top,.16,'394652','stair glazing')
                for i in range(-2,3):box(i*.71,.1,base+.19,.058,top,.13,'778187','mullion')
                for j in range(levels*2):box(0,j*P/2+.24,base+.2,3.46,.103,.18,'939490','transom')
                for sg in (-1,1):
                    box(2.15*sg,0,R-1.49,1.41,top,2.71,wall,'stair blade')
                    clad(2.15*sg,R+1.18,start-P,1.59,top-start+P+.24,2.87,metal)
                    for j in range(1,levels):
                        y=G+(j-1)*P
                        window(2.15*sg,y+.81,R+(1.2 if j>=levels-count-1 else -.117),.88,1.29,1,False)
            else:
                box(0,0,R-1.12,6,top,3.36,wall,'projecting core')
                for sg in (-1,1):
                    box(sg*2.94,G,R+.54,.31,H-G,1.08,trim,'core rib')
                    box(sg*.19,G,R+.57,.17,H-G,.69,'c0b9ab','core rib')
                    for j in range(1,levels):window(sg*1.44,G+(j-1)*P+.74,R+.57,1.53,1.49)
                clad(0,R+1.66,H-.18,6.4,top-H+.34,3.65,metal)
                for sg in (-1,1):window(sg*1.45,H+.26,R+1.68,1.22,.81,2,False)
            door=base+.23 if slit else R+.58
            window(0,.1,door,3.44,2.55,4,False)
            box(0,2.78,door+1.31,5.44,.2,2.82,'797b77','canopy')
            for j in range(3):box(0,j*.06,door+1.48-j*.35,4.3,.07,2.88-j*.68,'adaaa4','steps')
            box(0,H-.54,R-3.17,5.96,top-H+.76,8.52,metal,'roof bridge')
            roof(0,R-3.17,6.09,9.82,top+.31,.64,'aca89f')
        else:
            # Double loggia and two narrow returns, stepped back from the projecting upper rooms.
            for sg in (-1,1):
                end=L-6;w=end-3.16
                box(sg*(3.16+w/2),0,base+.68,w,H,1.56,wall,'window blade')
                for j in range(1,levels):
                    y=G+(j-1)*P
                    if j>=levels-count:
                        clad(sg*(3.16+w/2),R+.56,y,w-.02,P,1.99,metal)
                        window(sg*(3.16+w/2),y+.78,R+.57,min(w-.47,2.1),1.38)
                    else:
                        window(sg*(3.16+w/2),y+.77,base+1.49,min(w-.44,1.72),1.42)
                        box(sg*3.25,y,base+1.61,.14,P-.02,.53,trim,'fin')
                    terrace(sg*1.56,base+.03,2.96,y,j,2.15,(j+sg+k)%7 in (0,3))
                box(sg*3.09,G,base+1.19,.18,H-G,2.56,trim,'party fin')
                roof(sg*(3.16+w/2),R-3.17,w+.18,7.88,H+.21,.45,'948f89')
            window(0,.1,base+.08,5.9,2.68,6,False)
            box(0,G-.28,R-.88,9.1,.19,3.86,'6d7374','shop shade')
            box(0,H-.38,R-.93,6.1,.41,4.02,dark,'attic brow')
            box(0,H-.48,R-4.62,5.98,top-H+1.47,5.1,metal,'roof bridge')
            clad(0,R+1.03,H,6.1,max(.55,top-H+.91),3.49,metal)
            for sg in (-1,1):window(sg*1.34,H+.17,R+1.06,1.72,max(.29,top-H+.47),2,False)
            roof(0,R-3.47,6.35,9.34,top+1.13,.61,'a5a098')
    k=0
    roof(0,0,2*X-13,2*Z-13,H+.11,.72,'918d87')
    box(0,H-.16,0,5.36,2.21,6.3,metal,'stair head')
    roof(0,0,5.82,6.72,H+2.17,.54,'aaa8a3')
    for sign in (-1,1):
        for j in range(5):box(0,H+.77+j*.15,sign*3.17,3.3,.07,.1,dark,'grille')
        for x in (-X*.64,X*.66):
            box(x,H-.34,sign*Z*.59,.78,2.52,.88,'99988e','flue')
            box(x,H+2.19,sign*Z*.59,.96,.135,1.02,'626662','cap')
    rows.append([0,0,0,0,0,0,'#888888','roofMesh',0,0,0,dict(xyz=xyz,colors=colors)])
    return rows
