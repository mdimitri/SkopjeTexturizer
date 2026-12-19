from layouts import *
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor,Color
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image
for i,f in zip('RBM',['arial','arialbd','consola']):fm.registerFont(TTFont(i,'C:/Windows/Fonts/'+f+'.ttf'))
out=Path('output/pdf/Novo_Lisice_93_R03.pdf');out.parent.mkdir(exist_ok=True,parents=True)
W,H=1190,842
c=Canvas(str(out),pagesize=(W,H),pageCompression=1)
c.setTitle('Novo Lisice   /   93 building studies in Skopje');c.setAuthor('Skopje Texturizer')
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
def label(x,y,s):tx(x,y,s,13,'M',blue)
def diagram(projections,plan,x,y,w,h):
 (l,b,r,t),ps=projections[int(plan)];ww=r-l;hh=t-b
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
 u=5 if s<14 else 2 if s<32 else 1
 rect(x+12,y+9,u*s,2,ink);tx(x+16+u*s,y+6,str(u)+' m',10,'M')
from PIL import ImageOps
palette=['#216473','#BD543A','#357D7A','#AF653B','#3C687E','#A23F2B','#496554','#79648E','#916628']
sheet=[4,7,4,5,5,7,6,6,7]
families=['Stepped wings and stair slots','Brick bars and metal crowns','Balcony screens and pale infill','Brick returns and shopfronts','Offset wings and recessed stairs','Brick cores and paired terraces','Attics and low court blocks','Portals and forecourt roofs','Connected classroom wings']
examples=[(16,19),(24,27),(34,33),(48,46),(54,59),(66,67),(71,72),(95,91),(99,96)]
about=[
'The roof steps above paired balcony stacks at 18. Blue panels stop at projecting pale wings. At 24 a similar rhythm fits a shorter wall, but the openings are inferred. Numbers 2 and 4 use a different solution, a deep entrance slot between buff walls.',
'Brick returns tie 34 and 36 together. Towers 38, 40 and 42 use a different system. The central bay changes from a projecting core to a dark stair slit to paired terraces. Metal-clad rooms overhang the upper decks.',
'The taller perimeter alternates pale concrete, coloured wall panels and projecting decks. The blue crown at 54 contrasts with the lower 52. Repeating the full crown in the court would overwhelm its short elevations.',
'The return at 7 borrows the brick palette and stacked terraces visible at 9. On 3 and 5, a continuous shop canopy marks the change from wide ground-floor glazing to small windows above. At 51 and 55 the shops sit below deeper offsets.',
'At 15 the centre recedes between projecting end stacks. At 25 the same shift spreads across several shorter roof runs. Number 23 is an exception to the lower court profile. The model retains nine mapped levels and the ochre treatment seen at 21.',
'The three towers share a brick service core and paired concrete bays. The middle tower, 41, rises above its neighbours. Balcony closures and the glazing below 43 differentiate the elevations. The roofs are inferred.',
'Nine perimeter blocks enclose seven lower buildings. At 65, red upper rooms step back. The model of 67 retains the paired returns but drops from eight mapped levels to four, matching its six court neighbours. Its height still needs a street check. The annex on page 85 is included by proximity.',
'Paired red portals link the glazed shopfronts. The same colour traces a thin edge around the open forecourt roofs. Compare the supports below the canopy with the continuous wall at Kiper. The police station uses a separate two-storey window rhythm. The small church is inferred.',
'The school links a central hall to returning wings. Repeated classroom bays face the open ground. The kindergarten instead turns diagonally around a court. Roof junctions are clearer in the tiles than the openings below them.']
def link(num,x,y,w,h):
 c.linkRect('',f'p{num}',(x,y,x+w,y+h),relative=0,thickness=0)
def img(im,x,y,w,h,cover=False):
 if isinstance(im,Path):im=Image.open(im)
 if cover:im=ImageOps.fit(im,(round(w*2),round(h*2)))
 else:
    ratio=min(w/im.width,h/im.height)
    x+=(w-im.width*ratio)/2;y+=(h-im.height*ratio)/2;w,h=im.width*ratio,im.height*ratio
 im.thumbnail((round(w*2.15),round(h*2.15)),Image.Resampling.LANCZOS)
 from io import BytesIO
 buf=BytesIO();im.convert('RGB').save(buf,'JPEG',quality=93)
 c.drawImage(ImageReader(buf),x,y,w,h)
def view(stem,*args):img(viewer/(stem+'.jpg'),*args)
def mapview(ss,x,y,w,h,whole=False):
 rect(x,y,w,h,'#EAF0ED')
 l,b,r,t=bounds(ss)
 sc=min((w-55)/(r-l),(h-80)/(t-b))
 def xy(i,j):return x+w/2+(i-(l+r)/2)*sc,y+h/2+(j-(b+t)/2)*sc
 c.saveState();clip=c.beginPath();clip.rect(x,y,w,h);c.clipPath(clip,stroke=0)
 for wid,pts in roads(ss):
    c.setLineWidth(max(.5,wid*sc));c.setStrokeColor(col('#CDD8D7' if wid>=3.5 else '#DBE4E1'))
    c.setLineCap(1);c.setLineJoin(1)
    p=c.beginPath();p.moveTo(*xy(*pts[0]))
    for pt in pts[1:]:p.lineTo(*xy(*pt))
    c.drawPath(p)
 for s in sites:
    if s not in ss:poly([xy(*v)for v in s['ring']],'#D5DEDB','#C1CDCA',.6)
 for s in ss:
    poly([xy(*v)for v in s['ring']],palette[group(s)],white,.65)
    if not whole:
        for ps in roof(s):poly([xy(*p) for p in ps],palette[group(s)],'#C6D9D7',.38)
 c.restoreState()
 if not whole:
    placed=[]
    for s in ss:
        u,v=xy(*s['mapped'][:2]);a,z=u,v
        for radius in range(0,200,4):
            for j in range(16):
                a=u+math.cos(j*math.pi/8)*radius;z=v+math.sin(j*math.pi/8)*radius
                if x+14<a<x+w-14 and y+14<z<y+h-14 and all(math.hypot(a-i,z-k)>26 for i,k in placed):break
            else:continue
            break
        placed.append((a,z))
        c.setStrokeColor(col(ink));c.setLineWidth(.9);c.line(u,v,a,z)
        c.setStrokeColor(col(white));c.setFillColor(col(ink));c.circle(a,z,11.8,stroke=1,fill=1)
        tx(a-2.75*len(s['code']),z-3.5,s['code'],10,'M',white)
        link(s['page'],a-12,z-12,24,24)
 u=next(i for i in [100,50,25,10,5,2,1] if i*sc<w*.25)
 rect(x+12,y+13,sc*u,2,ink);tx(x+17+sc*u,y+10,str(u)+' m',11,'M')
 tx(x+w-16,y+h-21,'N',12,'B',ink,True);rect(x+w-21,y+h-44,1,18,ink)
 poly([(x+w-24,y+h-32),(x+w-20.5,y+h-24),(x+w-17,y+h-32)],ink)
def span(g):return f"{g[0]['page']:02}–{g[-1]['page']:02}"
c.bookmarkPage('p1');c.addOutlineEntry('Novo Lisice', 'p1')
rect(0,0,W,H,ink)
view('aerial',0,34,W,578)
rect(0,0,W,34,ink)
tx(45,12,'SURVEY 3D    /    OBLIQUE VIEW                                      MAP DATA © OPENSTREETMAP CONTRIBUTORS',12,'M',white)
tx(46,786,'SKOPJE TEXTURIZER     /     DISTRICT STUDY                                      REVISION 03          •     01 / 100',15,'M','#9FCAC8')
tx(41,682,'Novo Lisice',94,'B',white)
tx(47,635,'93 buildings and structures in Skopje',24,'R',white)
tx(1140,639,'OPEN THE DISTRICT PLAN    >',16,'M','#FFAD83',True);link(3,878,624,275,45)
end()
page('District analysis','Two residential belts around a green spine',f"{len(sites)} MODELS    /    {sum(s['triangles'] for s in sites):,} TRIANGLES")
view('satellite-view',45,265,580,420)
view('north',643,405,380,275)
for j,(n,k) in enumerate([(37,'ASNOM'),(40,'BATO'),(16,'OTHER')]):
 tx(1046,635-88*j,str(n),30,'B',blue);label(1046,615-88*j,k)
view('focus',643,269,154,122);view('street',807,269,154,122)
label(45,241,'FROM THE SOUTHWEST    /    MODEL OVER SATELLITE')
label(643,241,'NORTH UP ABOVE    /    ASNOM 40 BELOW')
for j,(heading,body) in enumerate([
('ASNOM  /  northern edge','Two courts occupy most of the frontage. Taller wings follow the boulevard. Behind them the roofs step down around open ground. The three towers between the courts break that long horizontal line.'),
('Bato  /  southern edge','The frontage alternates between brick blocks and pale housing with shops. Two courts turn around a central group of towers. Lowering Bato 67 restores the height contrast inside the eastern court.'),
('Western edge and schools','Low retail roofs follow the western road. The school wings and diagonal kindergarten enclose smaller spaces beside the green spine. A canopy and a classroom wing can share a similar footprint but have very different enclosed volumes.')]):
 x=45+j*372;tx(x,205,heading,18,'B');wrap(x,179,340,body,14,ink)
tx(45,61,'PROJECT STREET CAPTURES AND CACHED SATELLITE IMAGERY     /     MAP DATA © OPENSTREETMAP CONTRIBUTORS     /     openstreetmap.org/copyright',11,'M',mut)
end()
page('District drawing','Index of the nine study areas','00    /    MAPPED FOOTPRINTS')
mapview(sites,45,68,634,627,True)
label(709,677,'AREA     /     SELECT A PLAN                         PAGES')
for i,g in enumerate(groups):
 y=630-i*45;rect(709,y-6,29,27,palette[i]);tx(718,y+1,g[0]['key'],14,'B',white)
 tx(752,y,titles[i],16,'B');tx(1140,y,span(g),14,'M',blue,True);link(sheet[i],705,y-9,440,36)
wrap(709,213,435,'Plan areas follow location. The pairs below each plan compare related forms or contrast two types within the same area. Select a number to open a building and its area code to return.',15)
wrap(709,135,432,'DXF plans share an east–north grid in metres from 42° N, 21.43° E. Street lines come from OSM. Model roof edges and dimensions are estimates for visual review.',14)
end()
for page_id,idx in enumerate([[0,2],[3,4],[6,7],[1,5,8]],4):
 page('Neighbourhood drawings',['The two ASNOM courts','Bato frontage and western court','Eastern court and western services','Towers and education buildings'][page_id-4],'RETURN TO INDEX   /   03')
 link(3,903,778,242,40)
 w=(1100-18*(len(idx)-1))/len(idx)
 for j,i in enumerate(idx):
    x=45+j*(w+18);g=groups[i]
    tx(x,675,g[0]['key']+'   /   '+titles[i],19,'B',palette[i])
    label(x,649,f'{len(g)} OBJECTS    /    PAGES '+span(g))
    mapview(g,x,345,w,288)
    tx(x,316,families[i],16,'B',palette[i])
    for q,num in enumerate(examples[i]):
        obj=sites[num-8];xx=x+q*w/2
        img(source(obj)/'oblique.jpg',xx,201,w/2-5,106)
        tx(xx,186,obj['name']+'   /   '+str(num),11,'M',mut)
        link(num,xx,182,w/2-5,125)
    assert wrap(x,165,w-9,about[i],13.5,ink,16)>53,i
 
 end()
def splitpic(f,suffix):
 im=Image.open(f/(f.name+suffix+'.jpg'))
 h={1604:481,1504:453,1024:594}[im.width]
 return [im.crop((j*im.width//2+1,32,(j+1)*im.width//2-1,h-1))for j in range(2)]
def building(s):
 f=source(s);g=group(s);key=s['key'];n=s['page'];pr=loadproj(s)
 assert n==c.getPageNumber()
 inferred='inferred' in s['uncertainty'][:25]
 tower=g==5
 if tower:
    images=splitpic(f,'-street')+[Image.open(f/'oblique.jpg'),Image.open(f/'overhead.jpg')]
    caps=['STREET CAPTURE','CAMERA VIEW','OBLIQUE VIEW','INFERRED ROOF']
 else:
    images=splitpic(f,'-both-sides' if inferred else '-street')+splitpic(f,'-roof')
    caps=(['INFERRED FRONT','INFERRED REVERSE'] if inferred else ['STREET CAPTURE','CAMERA VIEW'])+['SATELLITE','MODEL ROOF']
 page(key+'    /    '+titles[g]+'      <   BACK TO PLAN',s['name'],'osm_'+s['id']+'    /    '+format(s['triangles'],',')+' TRIANGLES')
 link(sheet[g],45,778,637,42)
 for j,(im,cap) in enumerate(zip(images,caps)):
    x=45+j*278
    label(x,683,cap)
    rect(x,517,266,155,'#DFE8ED')
    img(im,x,517,266,155)
 diagram(pr,False,45,208,544,292);diagram(pr,True,601,208,544,292)
 tx(45,176,'Architectural reading',18,'B');tx(685,176,families[g],13,'M',blue,True)
 y=wrap(45,149,645,s['description'],15,ink)
 assert y>49,(n,y)
 rect(710,70,1,112,rule)
 x,z,a=s['mapped']
 label(732,176,'MODEL ORIGIN    /    EAST AND NORTH')
 tx(732,150,f'{x:,.1f} m     {z:,.1f} m     {math.degrees(a):+.1f}°',16,'M')
 wrap(732,124,411,('The elevation is inferred from context. No complete street view confirms this layout.' if inferred else 'Street evidence is partial. Concealed walls, balcony closures and roof slopes remain estimates.'),13.5)
 tx(732,65,'LOCAL X ANGLE FROM EAST    /    STUDY DIMENSIONS',11,'M',mut)
 end()
for s in sites:building(s)
c.save()
from pypdf import PdfReader
pdf=PdfReader(out)
assert len(pdf.pages)==100
texts=[p.extract_text() for p in pdf.pages]
assert all(texts)
for s in sites:
 text=texts[s['page']-1]
 assert s['name'] in text and 'osm_'+s['id'] in text,(s['name'],text[:100])
links=[len(p.get('/Annots',[])) for p in pdf.pages]
assert sum(links[3:7])==115 and all(l==1 for l in links[7:])
print('validated',len(pdf.pages),sum(links),out.stat().st_size)
