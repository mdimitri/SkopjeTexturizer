from drawing import *
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor,Color
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image
for i,f in zip('RBM',['arial','arialbd','consola']):fm.registerFont(TTFont(i,'C:/Windows/Fonts/'+f+'.ttf'))
out=Path('output/pdf/Novo_Lisice.pdf');out.parent.mkdir(exist_ok=True,parents=True)
W,H=1190,842
c=Canvas(str(out),pagesize=(W,H),pageCompression=1)
c.setTitle('Novo Lisice   /   44 building studies in Skopje');c.setAuthor('Skopje Texturizer')
ink='#142D39';mut='#465F68';paper='#FAF9F4';blue='#196C77';red='#B44321';rule='#C7D2D1';white='#FFFFFF'
def col(x):return HexColor(x) if isinstance(x,str) else x
def rect(x,y,w,h,k):
 c.setFillColor(col(k));c.rect(x,y,w,h,fill=1,stroke=0)
def tx(x,y,s,size=14,font='R',k=ink,right=False):
 c.setFont(font,size);c.setFillColor(col(k))
 (c.drawRightString if right else c.drawString)(x,y,str(s))
def wrap(x,y,w,s,size=16,k=mut,lead=None):
 l='';lead=lead or size*1.35
 for a in s.split():
    if fm.stringWidth(l+' '+a,'R',size)>w:
        tx(x,y,l,size,'R',k);y-=lead;l=''
    l=(l+' '+a).strip()
 tx(x,y,l,size,'R',k);return y-lead
def pic(name,x,y,w,h=None):
 p=str(d/(name+'.jpg')) if isinstance(name,str) else ImageReader(name)
 c.drawImage(p,x,y,w,h or w*9/16)
def poly(p,fill,line=ink,weight=.28):
 q=c.beginPath();q.moveTo(*p[0])
 for a in p[1:]:q.lineTo(*a)
 q.close();c.setStrokeColor(col(line));c.setLineWidth(weight);c.setFillColor(col(fill));c.drawPath(q,stroke=1,fill=1)
def page(section,title,key=''):
 num=c.getPageNumber();mk='p'+str(num)
 c.bookmarkPage(mk);c.addOutlineEntry(title,mk)
 rect(0,0,W,H,paper);rect(45,792,16,16,red)
 tx(73,795,'NOVO LISICE   /   '+section.upper(),13,'M',blue);tx(1145,795,key,13,'M',mut,True)
 tx(45,734,title,40,'B');rect(45,713,1100,1,rule)
 rect(45,44,1100,1,rule);tx(45,20,'SKOPJE TEXTURIZER     /     ARCHITECTURAL RECONSTRUCTION                                      STUDY MODEL    ·    LOCAL METRES',11,'M',mut)
 tx(1145,20,f'{num:03}   /   100',12,'M',red,True)
end=c.showPage
def name(n):return obj[n]['title']
def cfg(n):return read(d/f'fit{n}.json')
def mode(n):
 if n in [110,116]:return 'OVERHEAD ONLY'
 if n in [6,7,30,105,106,111] or max([v['pixels'] for v in cfg(n)['views'].values()] or [0])<=6500:return 'INFERRED'
 if n in [2,9,12,14,20,28,32,34,36,51,55,115]:return 'PARTIAL'
 return 'STREET'
def plates(n):return 7+order.index(n)*2
def label(x,y,s):tx(x,y,s,13,'M',blue)
def pair(n,i=0):
 im=Image.open(d/f'{n}.jpg');return [im.crop((j*802+1,i*481+31,j*802+801,i*481+481)) for j in range(2)]
def diagram(m,plan,x,y,w,h):
 (l,b,r,t),ps=project(m,plan);ww=r-l;hh=t-b
 s=min((w-52)/ww,(h-62)/hh)
 rect(x,y,w,h,white)
 x0=x+(w-s*ww)/2;y0=y+26+(h-62-s*hh)/2
 for p,co,tag in ps:
    k=HexColor(co);a=.85 if tag in ('pane','stair glazing') else (.57 if plan else .35)
    k=Color(*[1-a+a*f for f in (k.red,k.green,k.blue)])
    poly([(x0+(u-l)*s,y0+(v-b)*s) for u,v in p],k,'#334954',.25)
 label(x+12,y+h-20,'02   ROOF PLAN   /   +Z DOWN' if plan else '01   ELEVATION   /   FROM +Z')
 tx(x+w-14,y+h-20,f'{ww:.2f} × {hh:.2f} m',12,'M',red,True)
 rect(x0,y0-7,ww*s,.65,mut)
 for a in (x0,x0+ww*s):rect(a,y0-10,.6,6,mut)
 tx(x0+ww*s/2-22,y0-20,f'{ww:.2f} m',10,'M',ink)
 u=5 if s<18 else 2
 rect(x+12,y+9,u*s,2,ink);tx(x+16+u*s,y+6,str(u)+' m',10,'M')
def plate(n):
 m=model(n);a=cfg(n);v=a['views'];title=name(n);subject=obj[n]['id'];data=m['asset']
 page('Field comparison    /    '+mode(n),title,subject+'    /    '+a['family'].upper())
 if v and max(r['pixels'] for r in v.values())>6500:
    ims=pair(n);key=next(iter(v));rec=v[key]
    labs=['SURVEY   /   '+str(int(key)%10000)+('    ·    CONTEXT ONLY' if mode(n)=='INFERRED' else ''),'ISOLATED MODEL   /   '+('LANDMARK ADJUSTMENT' if 'marks' in rec else 'SURVEY POSE')]
 else:ims=['step2_'+str(n),'reverse'+str(n)];labs=['INFERRED ELEVATION','REVERSE   /   INFERRED']
 for j in range(2):
    x=45+j*556;label(x,688,labs[j]);pic(ims[j],x,369,544)
 wrap(45,339,1086,notes[n][0],17,ink)
 for j,cap in enumerate(['00    INITIAL FORM','01    ASSEMBLIES','02    REFINED MODEL']):
    x=45+371*j;label(x,267,cap);pic('step'+str(j)+'_'+str(n),x,57,358)
 end()
 page('Metric study    /    '+mode(n),title+'    /    Geometry',subject+'    /    '+format(data['triangles'],',')+' TRIANGLES')
 diagram(m,False,45,392,660,307);diagram(m,True,45,73,660,305)
 label(722,686,'SATELLITE');label(940,686,'MODEL ROOF')
 pic('sat'+str(n),722,559,205);pic('roof'+str(n),940,559,205)
 label(722,532,'DETAIL    /    OBLIQUE');pic('detail'+str(n),722,282,423)
 tx(722,249,'What to check',19,'B');wrap(722,223,420,notes[n][1],15)
 tx(722,102,'WALL',12,'M');tx(914,102,'ACCENT',12,'M')
 for x,k in [(722,'wall'),(914,'accent')]:
    rect(x,69,32,23,'#'+a[k]);tx(x+40,74,'#'+a[k].upper(),13,'M')
 end()

def essay(x,y,w,title,body):
 tx(x,y,title,21,'B');return wrap(x,y-30,w,body,16)
def index(ns,title):
 page('Object register',title,'SELECT A ROW TO OPEN ITS PLATES')
 xs=[45,118,346,512,679,810,918,1025]
 for x,a in zip(xs,['PAGE','OBJECT','OSM ID','EVIDENCE','POSITIONS','MPX','LEVELS','REFERENCE']):label(x,683,a)
 for j,n in enumerate(ns):
    y=657-j*(21 if len(ns)>20 else 32);a=cfg(n);r=a['context']
    if j%2==0:rect(41,y-5,1104,20,'#EAF0EE')
    for i,(x,s) in enumerate(zip(xs,[f'{plates(n):03}',name(n),obj[n]['id'][4:],mode(n),len(rank[n]),f'{coverage(n)/1e6:.3f}',a['runs'][0][4],name(r).split('/')[0] if r in obj else ('ASNOM 56' if r==56 else '—')])):
        tx(x,y,s,12.7,'B' if i==1 else 'M',red if i==0 else ink)
    c.linkRect('',f'p{plates(n)}',(43,y-4,1145,y+15),relative=0,thickness=0)
 if len(ns)<20:wrap(45,133,1030,'The school occupies four separately mapped volumes. The fuel canopies are separate objects from the shops. Levels describe the model. The police station follows two rows of openings visible in the capture despite an older one-level map tag.',15)
 end()
rect(0,0,W,H,ink)
pic('detail18',0,0,W,669.38)
rect(0,546,W,296,ink)
rect(52,773,32,8,'#EF764D');tx(101,772,'SKOPJE TEXTURIZER     /     ARCHITECTURAL STUDIES                                          01    /    100',15,'M',white)
tx(45,642,'Novo Lisice',104,'B',white);tx(52,582,'Reconstructing 44 buildings and structures in Skopje',29,'R',white)
rect(0,0,W,47,ink);tx(52,17,'ASNOM 18/136     /     MODEL DETAIL                                         STREET VIEWS     ·     ROOF PLANS     ·     CAD',13,'M',white)
end()
page('District survey','Where the models sit','NORTH UP    /    LOCAL PROJECTION')
def xy(pt):return pt[1]*82750,pt[0]*111150
X,Y=zip(*(xy(p) for n in order for p in obj[n]['points']))
s=min(1050/(max(X)-min(X)),396/(max(Y)-min(Y)))
rect(45,253,1100,443,'#E8EEEB')
for n in order:
 p=[(595+(x-(max(X)+min(X))/2)*s,475+(y-(max(Y)+min(Y))/2)*s)for x,y in map(xy,obj[n]['points'])]
 poly(p,blue if n<100 and n%2==0 else red if n<100 else ink,white,.7)
rect(65,274,s*100,3,ink);tx(66,284,'100 m',11,'M')
for j,(color,lab) in enumerate([(blue,'ASNOM    /    21'),(red,'BATO    /    07'),(ink,'PUBLIC, RETAIL AND OTHER    /    16')]):
 x=45+j*355;rect(x,215,13,13,color);tx(x+21,216,lab,14,'M')
essay(45,171,515,'What is included','The study adds the lower ASNOM numbers, seven Bato addresses and sixteen other structures. The map shows only this release. Spaces between sites include buildings covered by earlier exports.')
essay(602,171,542,'How to read the boundary','The local footprint check used centres inside the hull of the new and previous sites. This is a working area. Buildings outside the hull and objects absent from the source map may still be missing.')
end()
index(order[:28],'Residential buildings')
index(order[28:],'Public buildings, shops and other structures')
page('Method','Selecting the reference building','01    /    EVIDENCE')
for j,n in enumerate([18,8]):
 x=45+556*j;label(x,684,name(n).upper()+'    /    '+str(len(rank[n]))+' POSITIONS');pic(pair(n)[0],x,362,544)
 tx(x,322,f'{coverage(n)/1e6:.3f} million projected pixels',22,'B',blue)
essay(45,263,512,'Why 18 comes first','Projected wall area is summed after grouping cameras at rounded metre positions and keeping the largest projection at each position. Number 8 has more positions, but 18 offers more projected area. This measure ranks opportunities. Trees, neighbouring walls and repeated angles can inflate the apparent coverage.')
essay(602,263,538,'Which views made the cut','The two surveys supply 606 object and position pairs. Up to two views per object were retained for close comparison. Twelve primary views use approximate landmarks to adjust horizontal position, pitch, yaw and field of view within bounds. A pose correction can improve alignment while leaving the underlying geometry uncertain.')
end()
page('Method','How to read the reconstruction','02    /    INTERPRETATION')
for j,cap in enumerate(['00    INITIAL FORM','01    ASSEMBLIES','02    REFINED MODEL']):
 x=45+371*j;label(x,680,cap);pic('step'+str(j)+'_34',x,459,358)
essay(45,414,516,'From footprint to facade','A local axis follows a long mapped edge. Each residential run has its own width, front and rear offsets, storey count and eave height. The first pass instantiates openings, balcony decks and end walls. The second resolves the roof breaks, cladding and exceptions suggested by individual views.')
essay(602,414,530,'Where the rules change','A forecourt needs a thin canopy on supports. A school needs connected wings. The civic models use dedicated forms. Family and colour choices are manual interpretations. The reference column records the neighbouring design considered for context. It does not imply a measured match.')
essay(45,218,516,'Reading the evidence labels','Street means the image supports a major feature. Partial means an oblique angle or obstruction hides much of it. Inferred means the design relies mainly on context. Overhead only means no assigned street view. All reverse views contain assumptions.')
essay(602,218,530,'Reading the drawings','The elevation looks along the local negative Z axis. The roof plan puts positive Z at the bottom. Each has its own scale. The vectors simplify small fittings. The DXF keeps hidden edges and a separate mapped outline. Neither drawing establishes internal rooms or structural capacity.')
end()
for n in order:plate(n)

def compare(title,rows):
 page('Comparative studies',title,'DETAIL    /    REVERSE VIEW    /    INTERPRETATION')
 for j,(n,s) in enumerate(rows):
    y=491-211*j
    pic('detail'+str(n),45,y,345);pic('reverse'+str(n),401,y,345)
    tx(772,y+170,name(n),21,'B')
    wrap(772,y+139,366,s,15)
    tx(772,y+10,f'SEE PLATES  {plates(n):03} – {plates(n)+1:03}',12,'M',red)
 end()
compare('The central bay changes the tower',[
(38,'The street face projects in the middle. Twin window strips climb the core, while balconies sit to either side. The covered entrance moves out to the face of the core. The dark head is the strongest cue to check in another photograph.'),
(40,'A glazed shaft interrupts pale precast panels. Horizontal transoms keep the dark strip from reading as a solid void. The view leans steeply upward and the render sits too far left. The apparent depth is particularly sensitive to camera pose.'),
(42,'The recessed pair of terraces remains here. The blue crown projects over two outer bays. The number of enclosed balconies and the distribution of shutters on the reverse are illustrative.')])
compare('A shared palette across unequal wings',[
(18,'Five roof runs give the middle block a higher eave. Cooler panels separate the pale towers. The reverse shows the consequences of repeating the balcony pattern into the court. A rear photograph could disprove that repetition.'),
(16,'The blue cladding is stronger here. A lower roof in each recess keeps the foreground stacks legible. The patchwork of small rooftop surfaces in the tile is richer than the model.'),
(24,'The short court building borrows the pale walls and repeated decks at a smaller scale. The roof breaks constrain the width of the groups. There is too little street evidence to confirm the proposed terrace stacks.')])
compare('Brick returns and the shopfront line',[
(34,'Horizontal courses continue behind a contrasting concrete rib. The light panel at the end is a separate surface. Its return depth will matter more at a grazing angle than in the frontal view.'),
(36,'A matching material family is plausible. Dense trees weaken the evidence for individual openings. The long ridge is more defensible than the exact arrangement of balconies beneath it.'),
(3,'Here the important transition is vertical. The ground level becomes broad glazing beneath a continuous projecting shade. Above it, the two residential volumes move in plan. The storefront partitions are provisional.')])
compare('The western service edge',[
(102,'A red entrance portal cuts through dark glazing and projects past the roof edge. The sign panels keep the dominant colour blocks. The model omits lettering and products behind glass.'),
(103,'The portal shifts to the opposite end. Reading the two frontages together is a useful check on the shared boundary. A future alignment should compare both silhouettes in one camera.'),
(107,'The roof narrows through the link and expands again over the pumps. The footprint supports that change. Column centres and pump positions are much less certain. The adjacent restaurant still needs a clearer view.')])
compare('Courtyard, hall and diagonal wing',[
(111,'The school is organised around a central hall. Projecting wings break up the long classroom fronts. The perimeter is better supported than the roof intersections, where small hips and valleys remain simplified.'),
(112,'A grid on the link roof is visible from above. Its panels are separate model components. Their purpose cannot be established from the tile. The inferred classroom windows should be checked from inside the court.'),
(115,'The kindergarten turns diagonally at the end of the courtyard. The blue entrance hood helps orient the long elevation. Trees obscure the junction between the entrance and the angled wing.')])
page('Release record','Rebuilding and checking the assets','44 PACKAGES    /    44 METRIC DRAWINGS')
audit=read(root/'drawings.json')
valid=read(root/'validation.json')
assert len(audit)==len(valid)==44 and not any(a or b for _,a,b in valid)
for j,(a,b) in enumerate([('44','GLB FILES'),(format(sum(model(n)['asset']['triangles'] for n in order),','),'TRIANGLES'),(format(sum(v for k,v in audit),','),'DXF ENTITIES')]):
 x=45+j*367;tx(x,637,a,44,'B',blue);label(x,607,b)
essay(45,547,511,'Rebuild an individual asset','Open its folder and run python source/rebuild.py with NumPy, OpenCV and Shapely installed. The rebuilt GLB goes into rebuilt/. The saved fit and settings describe the local frame. The studio scripts need the original workspace to repeat calibration.')
essay(602,547,533,'Validation results','All 44 GLBs matched their rebuilt SHA-256 digests. The glTF validator returned zero errors and warnings. Every DXF reopened in metre units with no audit repairs. These tests establish file integrity. They cannot establish architectural accuracy.')
essay(45,350,511,'Use in a scene','The GLBs use metres, Y up, hard edges and vertex colours with opaque materials. Glazing is represented by colour. The models have no fitted interiors. Review the triangle count and create distance levels before streaming the entire district.')
essay(602,350,533,'Where further capture matters','Start with the unobserved church and annex, followed by the school courtyard and forecourt restaurant. For the towers, a level photograph of each end wall would help separate errors in the camera pose from errors in wing depth.')
rect(45,182,1100,1,rule)
tx(45,151,'Sources and attribution',17,'B')
wrap(45,125,1098,'Footprints and map tags © OpenStreetMap contributors   /   https://www.openstreetmap.org/copyright. Street photographs from the project’s Google Street View captures. Overhead images from the local satellite tile cache. Check imagery permissions before public distribution.',14)
tx(45,68,'SURVEYS   /   skopje_region_20261218_120750_345353    +    skopje_region_20261218_152913_324959',12,'M',blue)
assert c.getPageNumber()==100
end();c.save()
from pypdf import PdfReader
pdf=PdfReader(out)
assert len(pdf.pages)==100 and all(p.extract_text().strip() for p in pdf.pages)
print(out,out.stat().st_size,collections.Counter(mode(n) for n in order))
