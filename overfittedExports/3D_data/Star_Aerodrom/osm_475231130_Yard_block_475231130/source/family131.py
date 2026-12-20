"""Star Aerodrom, mixed-height sites. Inventory centres in metres."""
import math

STREET="Star Aerodrom"
A,B,C,D,E,F,G=477572508,284663573,475231130,475231132,1115010647,1115010656,475231127
LABELS={A:"Long shed 477572508",B:"Venijamin Macukovski 15",C:"Yard block 475231130",
        D:"Anastas Mitrev 4",E:"Abandoned house 1115010647",F:"Anastas Mitrev 7",G:"Yard block 475231127"}
PLANS={A:("osm_477572508",49.03,11.26,1,-50.72),
       B:("osm_284663573",24.58,19.22,5,-58.04),
       C:("osm_475231130",21.36,13.2,2,-57.13),
       D:("osm_475231132",18.51,16.56,5,31.47),
       E:("osm_1115010647",11.49,10.91,2,30.85),
       F:("osm_1115010656",11.38,9.87,2,32.22),
       G:("osm_475231127",18.32,8.36,2,39.63)}
LIMITS={A:((18,85),(8,18),(1,3)),B:((18,58),(14,39),(4,16)),
        C:((16,55),(10,32),(1,5)),D:((15,48),(12,32),(4,16)),
        E:((9,29),(8,25),(1,4)),F:((9,27),(8,21),(1,5)),
        G:((13,42),(7,17),(1,4))}
VIEWS={A:[0,5,2],B:[2,4,6],C:[1,3,7],D:[2,0,6],E:[3,0,5],F:[3,6,2],G:[3,0,2]}
WHITE="#e9e9df"
MINT="#b1c2a8"
CREAM="#dfdfd1"
STONE="#a9a9a0"
PINE="#647268"
DARK="#4b514a"
GLASS="#637781"


def build(number,width=None,depth=None,levels=None,changes=2,stage=5):
    _,W,T0,N,_=PLANS[number]
    w=W if width is None else width
    d=T0 if depth is None else depth
    n=N if levels is None else levels
    if not (all(lo<=value<=hi for (lo,hi),value in zip(LIMITS[number],(w,d,n))) and
            int(n)==n and 0<=changes<=4 and stage in (1,2,3,4,5)):
        raise ValueError("outside family 131 bounds")
    n=int(n)
    rows=[]
    mesh=dict(xyz=[],colors=[])
    p=2.96
    h=p*n+.82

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
        if number==E:
            f(u,y,.014,L,H,.063,"#211f1a","empty")
            return
        f(u,y-.065,v+.052,L+.12,H+.126,.117,WHITE,"frame")
        f(u,y,v+.136,L,H,.063,GLASS,"pane","clear")
        f(u,y,v+.18,.052,H,.057,WHITE,"mullion")

    def block(x,z,L,T,j,total):
        box(x,0,z,L,h,T,CREAM)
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

    def hip(x,z,L,T,H,rise,col):
        a,b=x-L/2-.24,x+L/2+.24
        c,e=z-T/2-.24,z+T/2+.24
        setback=min(T*.34,L*.22)
        box(x,H,z,L+.48,.163,T+.48,trim,"fascia")
        y=H+.16
        corners=[(a,y,c),(a,y,e),(b,y,e),(b,y,c)]
        r1,r2=(a+setback,y+rise,z),(b-setback,y+rise,z)
        quad(corners[1],corners[2],r2,r1,col)
        quad(corners[3],corners[0],r1,r2,col)
        for pts in ((corners[0],corners[1],r1),(corners[2],corners[3],r2)):
            for point in pts:mesh["xyz"].extend(point)
            mesh["colors"].append(col)
        box(x,y+rise-.077,z,b-a-2*setback,.139,.166,col,"ridge")



    wall={A:"#d3c8ac",B:"#efe0b7",C:"#dedacf",D:"#e8e7e2",E:"#b39769",F:"#ccbaa0",G:"#c2af8a"}[number]
    trim={A:"#635e52",B:"#8e5651",C:"#8b6457",D:"#636775",E:"#695343",F:"#846656",G:"#77634e"}[number]
    sheet={A:"#838176",B:"#9a5554",C:"#a66053",D:"#e7e5df",E:"#945e44",F:"#955e4c",G:"#945540"}[number]
    H=h
    rise=min(2.58,d*{A:.084,B:.102,C:.13,D:.018,E:.212,F:.192,G:.201}[number])

    def roof():
        if number in (E,F,G):
            hip(0,0,w,d,H,rise,sheet)
        elif number==D:
            for t in (-1,1):
                plane(t*w*.25,w*.5,-d/2-.24,d/2+.24,H,rise,sheet)
        else:
            for s in (-1,1):
                plane(0,w+.54,0,s*(d/2+.38),H,rise,sheet)


    def entrance(f,u,L):
        size=min(1.69,L*.72)
        f(u,.02,.095,L-.041,3.54,.249,trim,"entrance")
        pane(f,u,.17,size,2.38,.207)
        f(u,2.19,.406,size,.063,.078,WHITE,"transom")
        for t in (-1,1):
            f(u+t*.116,.89,.417,.045,.67,.085,DARK,"pull")
            f(u+t*(size*.5+.09),.126,.336,.14,2.62,.341,wall,"jamb")
        f(u,2.71,.766,L-.037,.166,1.614,trim,"canopy")
        f(u,.016,.765,L,.12,1.569,STONE,"threshold")


    def advanced_roof():
        if number==D:
            for t in (-1,1):
                plane(t*(w+2.86)*.25,(w+2.86)*.5,-d/2-1.153,d/2+1.153,H,rise,sheet)
                box(t*(w*.5+1.322),H-.263,0,.224,.512,d+2.326,WHITE,"eave")
        elif number==B:
            for t in (-1,1):
                for i in (-1,1):
                    plane(i*(w+2.69)*.25,(w+2.69)*.5,0,t*(d*.5+1.313),H,rise,
                          sheet if i<0 else "#79433d")
                box(t*(w/2+1.22),H-.218,0,.202,.391,d+2.62,trim,"fascia")
        elif number==C:
            r=w*.314
            plane(-w/2+r/2,r+.49,d/2+.24,-d/2-.24,H-p*(n-1),.533,STONE)
            hip(r/2,0,w-r,d,H,rise,sheet)
        elif number==A:
            for t in (-1,1):
                plane(0,w+.56,0,t*(d/2+.55),H,rise,sheet)
            box(0,H+rise+.12,0,w+.56,.114,.277,trim,"ridge")
        else:
            roof()
            for t in (-1,1):
                box(0,H-.166,t*(d/2+.104),w+.454,.198,.136,trim,"gutter")

    def hollow(f,L,u,y,step,L1):
        for t in (-1,1):
            f(u+t*(L1+step)/4,y-.71,-.102,(step-L1)/2,p,.205,wall)
            f(u+t*L1/2,y-.71,-.115,.067,p,.283,trim,"reveal")
        f(u,y-.71,-.102,L1,.823,.209,wall)
        f(u,y+2.25,-.102,L1,.069,.209,wall)
        f(u,y+.08,-.28,L1+.084,2.214,.073,"#221e1a","empty")

    def deck(f,u,y,L,v,dep):
        f(u,y,v+dep*.5,L,.17,dep+.04,STONE,"slab")
        guard=DARK if number==D else wall
        if stage>=5 and number in (B,D):
            f(u,y+.169,v+dep-.064,L,.087,.12,guard,"parapet")
            for m in range(1,14):
                f(u+(m/14-.5)*L,y+.244,v+dep-.064,.042,.784,.063,trim,"picket")
        else:f(u,y+.169,v+dep-.064,L,.854,.12,guard,"parapet")
        for t in (-1,1):
            f(u+t*(L/2-.063),y+.169,v+dep*.5,.117,.854,dep-.021,guard,"side")
        f(u,y+1.018,v+dep-.064,L,.054,.141,trim,"rail")


    def details():
        if number==A:
            for i in range(round(w/.328)):
                x=(i+.5-round(w/.328)*.5)*w/round(w/.328)
                for t in (-1,1):
                    box(x,H+.029,t*(d/2+.563),.126,.196,.136,STONE,"corrugation")
            for t in (-1,1):
                box(w*.163*t,H-.17,d*.17,1.172,rise+1.031,1.165,trim,"vent")
                box(w*.163*t,H+rise+.824,d*.17,1.426,.136,1.399,STONE,"cap")
            return
        if number==D:
            for t in (-1,1):
                box(t*(w*.5+1.378),H-.076,0,.15,.69,d+2.244,WHITE,"coping")
                box(0,H-.079,t*(d*.5+1.097),w+2.667,.688,.18,WHITE,"coping")
            box(0,H-.031,0,w*.158,1.23,d*.48,STONE,"stair head")
            box(0,H+1.19,0,w*.158+.38,.187,d*.48+.35,WHITE,"cap")
            return
        for t in ((-1,1) if number in (B,F,G) else (1,)):
            x=w*.225*t if number!=C else w*.219
            z=d*.083*t
            box(x,H-.28,z,.71,rise+.878,.723,trim,"flue")
            box(x,H+rise+.576,z,.85,.138,.895,DARK,"cap")
        if number==E:
            f=facing(0,d*.5,1)
            f(.004,0,.051,.172,H,.143,STONE,"division")
            if n>1:f(0,p+.538,.56,w*.414,.181,1.17,"#9c7d52","link")
        if number==G:
            for t in (-1,1):
                f=facing(0,t*d*.5,t)
                f(-w*.26,0,.053,.104,H,.154,STONE,"drain")
                f(-w*.26,H-.138,.123,.175,.162,.254,trim,"outlet")

    def bow(f,u,y,L,v):
        # Three separately glazed facets supported by a projecting sill.
        for t in (-1,0,1):
            shift=.184 if t==0 else .023
            f(u+t*L*.344,y-.074,v+shift*.5,L*.346,1.59,shift+.077,wall,"bay")
            pane(f,u+t*L*.344,y,L*.317,1.341,v+shift)
            f(u+t*L*.344,y-.139,v+shift*.5+.068,L*.356,.147,shift+.42,trim,"sill")
    def alterations(f,u,y,size,key):
        if not changes:return
        if key%11<changes*2:
            drop=.152+.198*(key%7)
            f(u,y+2.037-drop,.181,size+.068,drop,.071,CREAM,"blind")
            f(u,y+2.018-drop,.208,size+.084,.038,.057,STONE,"hem")
        if key%17<changes and number!=D:
            f(u,y+.104,.182,.765,.437,.384,WHITE,"condenser")
            for t in (-1,1):f(u+t*.254,y+.028,.177,.065,.09,.423,DARK,"bracket")
            for i in range(4):f(u,y+.155+i*.102,.371,.523,.036,.055,STONE,"grille")


    def street(f,L,end,s):
        if number==A and end:return
        if number==E and end and s>0:return
        if number==F and end and s>0:return
        mod={A:4,B:5,C:4,D:5,E:2,F:3,G:3}[number]
        count=max(1,round(L/{A:11,B:22,C:13,D:19,E:12,F:12,G:10}[number]))
        step=L/(mod*count)
        for i in range(count*mod):
            j=i%mod
            u=(i+.5-count*mod/2)*step
            if stage>=4 and end and s>0 and number==D:j=4-j
            if stage>=4 and number==G and j==1:
                f(u,0,.243,step*.792,H,.493,"#beaa8c")
                def proj(a,b,c,*args):f(a,b,c+.484,*args)
                for k in range(n):
                    if stage>=5 and k==0:
                        proj(u,H-.123,.184,step*.852,.154,.456,trim,"hood")
                    if k:pane(proj,u,1.21+k*p,.94,1.33)
                    else:entrance(proj,u,min(step*.68,2.21))
                continue
            if stage>=4 and number==C and not end and u<-L*.186:continue
            if number==D and not end:
                if j%2==0:
                    f(u,3.54,.431,step,H-3.54,.896,wall)
                    continue
                f(u,0,.056,step,H-.23,.156,trim,"strip")
            if number==D and end and j==0:
                f(u,3.54,.524,step,H-3.54,1.08,"#b8b8b5")
                continue
            for k in range(n):
                y=.71+p*k
                L1=min(step*.689,2.184)
                if stage>=4 and number==E:
                    if end and j==0:f(u,p*k,-.106,step,p,.211,wall)
                    else:
                        hollow(f,L,u,y,step,L1)
                        if k>0 and (end or s>0):deck(f,u,y,step*.73,0,1.154)
                    continue
                if stage>=4 and not k and ((number in (D,B) and j==2) or
                        (number==F and not end and j==2 and s>0) or
                        (number==C and end and s==1 and j==1)):
                    entrance(f,u,min(step,2.43))
                    continue
                if number==A:
                    if j==0 and k==0:f(u,.06,.021,1.09,2.45,.114,"#50463a","door")
                    elif j!=2:
                        pane(f,u,y+.397,L1,1.425)
                        if stage>=4:
                            for m in (-2,-1,1,2):f(u+m*L1*.183,y+.351,.21,.044,1.53,.056,DARK,"bar")
                            for m in (.398,1.817):f(u,y+m,.217,L1+.1,.061,.071,DARK,"frame")
                elif number in (B,D):
                    terrace=(j==2 or (number==D and end and j==4)) and k>0
                    if number==D and not end:
                        pane(f,u,y+.281,.866,1.81,.131)
                    elif terrace:
                        pane(f,u,y+.208,L1,2.34)
                        deck(f,u,y,step*.94,0,1.34)
                    elif not k and j==2:
                        f(u,0,.049,L1,2.616,.121,trim,"entry")
                    else:
                        v=1.04 if k>0 else 0
                        if v:f(u,y-.163,v*.5,step,p,v,wall)
                        if stage>=5 and number==B and k:
                            bow(f,u,y+.673,L1,v)
                            if k==n-1:
                                for t in (-1,1):
                                    f(u+t*(step/2-.117),y-.157,v+.044,.188,p,.141,trim,"cheek")
                        else:
                            pane(f,u,y+.673,L1,1.32,v)
                            if stage>=5 and k:
                                def raised(a,b,c,*args):f(a,b,c+v,*args)
                                alterations(raised,u,y,L1,13*i+7*k+s)
                                if number==D and j==1 and changes:
                                    f(u,y+.041,v+.17,.793,.501,.412,WHITE,"condenser")
                                    for m in range(5):f(u,y+.112+m*.077,v+.367,.52,.039,.037,STONE,"grille")
                elif number==C:
                    if end and s<0 and k>0:continue
                    pane(f,u,y+.54,L1,1.553)
                    if stage>=5:
                        f(u,y+.48,.131,L1+.253,.091,.341,STONE,"sill")
                        f(u,y+1.58,.184,L1,.055,.059,trim,"transom")
                        if end and s<0:f(u,y+2.42,.235,step,.244,.512,DARK,"canopy")
                elif number==E:
                    if j==0 and end:continue
                    pane(f,u,y+.116,L1,2.14)
                    if k>0 and (end or s>0):deck(f,u,y,step*.73,0,1.154)
                elif number==F:
                    if j==1 and not end and s>0:
                        pane(f,u,y+.197,L1,2.129)
                        deck(f,u,y,step*.906,0,1.247)
                        if stage>=5:
                            f(u,y+1.017,1.189,step*.914,.128,.21,CREAM,"lip")
                            if k==n-1:f(u,y+2.56,.637,step*.941,.208,1.335,wall,"hood")
                    elif j==2 and not end:pane(f,u,y-.236,1.087,1.873)
                    else:
                        pane(f,u,y+.618,L1,1.236)
                        if stage>=5:alterations(f,u,y,L1,7*k+13*i+s)
                else:
                    if k or j==1:pane(f,u,y+.447,.868 if j==1 else L1,1.32)
                    else:f(u,y+.354,.036,L1,1.515,.113,STONE,"blocked")

    def elevation(f,L,end,s):
        if stage>=3:return street(f,L,end,s)
        bays=max(2,round(L/3.3))
        for i in range(bays):
            u=(i+.5-bays/2)*L/bays
            for k in range(n):pane(f,u,1.31+k*p,1.57)
    if stage==1:
        count=max(1,round(w/20))
        for j in range(count):
            block((j+.5-count/2)*w/count,0,w/count,d,j,count)
    else:
        if stage>=4 and number==C:
            box(0,0,0,w,H-p*(n-1),d,wall)
            if n>1:box(w*.157,H-p*(n-1),0,w*.686,p*(n-1),d,wall)
        elif stage>=4 and number==E:
            box(0,0,0,w,.107,d,STONE,"base")
            box(0,n*p,0,w,H-n*p,d,wall)
            box(w/2-.112,0,0,.224,H,d,wall)
            for k in range(1,n):box(0,k*p,0,w-.21,.124,d-.21,STONE,"floor")
        else:box(0,0,0,w,H,d,wall)
        if stage>=4:advanced_roof()
        else:roof()
        if number==D:box(0,0,0,w+.043,3.54,d+.04,trim,"base")
        for t in (-1,1):
            elevation(facing(0,t*d/2,t),w,False,t)
            elevation(facing(t*w/2,0,t,True),d,True,t)
    if stage>=5:details()
    if mesh["xyz"]:rows.append([0,0,0,1,1,1,WHITE,"roofMesh",0,0,0,mesh])
    return rows
