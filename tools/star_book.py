"""Build a local district atlas from the checked Star Aerodrom register."""
from tools.family_cycle import family, location, site_record, address, star_data, review_stage
from pathlib import Path
from tools.approved_stages import approved_stage
import math
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image
from tools.jane_roof_check import tile_local

# Explicitly recorded cases where the selected frame cannot verify the facade.
CONTEXT = {1115010653,136172827,136174339,475231125,958633148,1115010638,38003582,
           489593265,489593263,136172826,1176332294,38003585,474533809}


def book(preview=False):
    data=star_data()
    register=Path('photogrammetry/surveys/star_aerodrom/register.md').read_text('utf8')
    ids=set()
    for line in register.splitlines():
        if line.startswith('|osm_'):
            status=line.split('|')[-2].split()
            if status[0]=='Review':
                ids.add(int(status[1]))
            elif status[0]=='Exported':
                ids.add(int(status[3]))
    rows=[]
    for f in sorted(ids):
        m=family(f)
        for num,(key,w,d,n,a) in m.PLANS.items():
            r=site_record(m,num)
            if key=="osm_476196405":w,d=28.38,18.05
            rows.append((key,f,address(f,num),w,d,n,a,location(f,num),approved_stage(f,num),m.VIEWS[num][0],r))
    assert len(rows)==len(set(t[0] for t in rows))
    if not preview:
        assert len(rows)==382 and set(data)=={t[0] for t in rows}
    rows.sort(key=lambda t:t[-1]['center'][1])
    out=Path('output/pdf/Star_Aerodrom_382.pdf')
    if preview:out=out.with_name("star_preview.pdf")
    out.parent.mkdir(exist_ok=True,parents=True)
    for k,name in zip('RBM',['arial','arialbd','consola']):
        pdfmetrics.registerFont(TTFont(k,'C:/Windows/Fonts/'+name+'.ttf'))
    c=Canvas(str(out.with_suffix(".building.pdf")),pagesize=(1190,842),pageCompression=1)
    c.setTitle('Star Aerodrom / 382 architectural studies')
    ink,blue,mut,red='#142D39','#196C77','#465F68','#B44321'
    def rect(x,y,w,h,color):
        c.setFillColor(HexColor(color));c.rect(x,y,w,h,fill=1,stroke=0)
    def tx(x,y,s,size=14,font='R',color=ink,width=1070):
        s=str(s)
        c.setFont(font,min(size,size*width/max(1,pdfmetrics.stringWidth(s,font,size))))
        c.setFillColor(HexColor(color));c.drawString(x,y,s)
    def start(section,title):
        page=c.getPageNumber()
        rect(0,0,1190,842,'#FAF9F4')
        tx(48,795,'SKOPJE   /   STAR AERODROM      +      '+section,14,'M',blue)
        tx(1085,795,f'{page:03} / 100',12,'M')
        tx(48,738,title,36,'B')
        rect(48,716,1094,1,blue)
        tx(48,24,'SKOPJE TEXTURIZER     /     ARCHITECTURAL SURVEY      +      STUDY MODELS     /     DIMENSIONS IN METRES',11,'M',mut)
        c.bookmarkPage(str(page));c.addOutlineEntry(title,str(page))
    def pic(im,x,y,w,h):
        if isinstance(im,Path):im=str(im)
        if isinstance(im,str):c.drawImage(im,x,y,w,h,preserveAspectRatio=True)
        else:c.drawInlineImage(im,x,y,w,h,preserveAspectRatio=True)
    def plan(keys,x,y,w,h,overview=False):
        polys={k:[(lon*82727,lat*111319) for lat,lon in v['polygon']] for k,v in data.items() if overview or k in keys}
        xx,yy=zip(*(pt for poly in polys.values() for pt in poly))
        scale=min((w-18)/(max(xx)-min(xx)),(h-24)/(max(yy)-min(yy)))
        dx=x+w/2-(min(xx)+max(xx))*scale/2
        dy=y+h/2-(min(yy)+max(yy))*scale/2
        rect(x,y,w,h,'#EAF0ED')
        for k,poly in polys.items():
            path=c.beginPath()
            for j,(a,b) in enumerate(poly):
                (path.lineTo if j else path.moveTo)(dx+a*scale,dy+b*scale)
            path.close()
            c.setFillColor(HexColor(blue if k in keys else '#CDD8D7'))
            c.setStrokeColor(HexColor('#FFFFFF'));c.setLineWidth(.55);c.drawPath(path,fill=1)
        tx(x+8,y+7,'N ^',10,'M')
        metres=max(m for m in (.1,.5,1,2,5,10,20,50,100,200) if m*scale<w*.28)
        rect(x+w-12-metres*scale,y+9,metres*scale,2,ink)
        tx(x+w-50,y+15,str(metres)+' m',10,'M')

    def photo(src,x,y,w,h):
        with Image.open(src) as im:
            im.thumbnail((680,420))
            pic(im.convert('RGB'),x,y,w,h)

    cuts=[0,77,154,230,306,382]
    sectors=['Western edge','West central','Central','East central','Eastern edge']
    batches=[]
    for j in range(5):
        zone=rows[cuts[j]:cuts[j+1]]
        zone.sort(key=lambda t:-t[-1]['center'][0])
        count=18 if j==4 else 19
        for b in range(count):
            batches.append((sectors[j],zone[b*len(zone)//count:(b+1)*len(zone)//count]))
    for j in range(-1,5):
        zone=rows if j<0 else rows[cuts[j]:cuts[j+1]]
        start('DISTRICT' if j<0 else 'SURVEY SECTOR', 'Star Aerodrom   /   Architectural inventory' if j<0 else sectors[j])
        plan({t[0] for t in zone},48,155,745,530,True)
        tx(817,650,f'{len(zone)} sites',24,'B')
        tx(817,615,f'{sum(len(data[t[0]]["views"]) for t in zone)} assigned views',15,'M',blue)
        tx(817,590,f'{sum(t[8]==6 for t in zone)} extra revisions',15,'M',blue)
        tx(817,555,'Model levels',16,'B')
        for k,(lo,hi) in enumerate([(0,2),(3,5),(6,9),(10,100)]):
            total=sum(lo<=t[5]<=hi for t in zone)
            tx(817,526-k*30,f'{lo}–{hi}' if hi<100 else '10+',12,'M')
            rect(877,526-k*30,190*total/max(1,len(zone)),10,blue)
            tx(1080,526-k*30,total,12,'M')
        lines=['Reading the plates','Sectors follow longitude bands.','Each runs from north to south.','Footprints use mapped outlines.','Dimensions describe model envelopes.','Tree cover and nearby blocks can hide','walls even in assigned photographs.','Hidden elevations are hypotheses.']
        if j>=0 and zone:
            longest=max(zone,key=lambda t:max(t[3],t[4]))
            tall=max(zone,key=lambda t:t[5])
            thin=sum(max(t[3],t[4])>=3*min(t[3],t[4]) for t in zone)
            sparse=sum(len(data[t[0]]["views"])<5 for t in zone)
            lines=['Form and coverage',f'{thin} envelopes have a long side at least','three times the short side.',
                   f'Longest span in plan   /   {max(longest[3:5]):.1f} m',longest[2],
                   f'Highest level count   /   {tall[5]}',tall[2],f'{sparse} sites have under five assigned views.']
        for k,line in enumerate(lines):
            tx(817,365-k*24,line,14,'R' if k else 'B',mut,322)
        tx(48,100,'Catalogue   /   '+('pages 7–100' if j<0 else f'pages {7+j*19}–{min(100,25+j*19)}'),16,'B')
        c.showPage()
    for b,(sector,group) in enumerate(batches):
        if preview and b>1:break
        start('SITE CATALOGUE',sector+'    /    '+str(b+1).zfill(2))
        for col,label in enumerate(['Survey frame','Camera model','Satellite','Roof plan','Aerial model','OSM']):
            tx(48+col*200,694,label,12,'B')
        pitch=637/len(group)
        for j,(key,f,title,w,d,n,a,root,s,i,r) in enumerate(group):
            y=671-j*pitch
            cnt=len(r['views'])
            tx(48,y,title,13,'B',blue,380)
            tx(440,y,f'{key}   F{f} / {s}    {w:.1f} × {d:.1f} m    {n} model levels    {len(data[key]["views"])} assigned views',12,'M',mut,550)
            if f==157 or int(key.split('_')[-1]) in CONTEXT or not data[key]['views']:
                tx(997,y,'Inferred facade',11,'B',red,140)
            elif i>=len(data[key]['views']):
                tx(997,y,'Adjacent camera',11,'B',red,140)
            h=min(110,pitch-27)
            size=round(max(w,d*1.7)*2.65+18)
            for col,src in enumerate([r['views'][i][0],root/f'{s}_{i}.jpg',None,root/f'{s}_{cnt+3}.jpg',root/f'{s}_{cnt+4}.jpg']):
                x=48+col*200
                if src is None:pic(tile_local(*r['center'],a,size,round(.5625*size)),x,y-h-7,195,h)
                else:photo(src,x,y-h-7,195,h)
            plan({key},1048,y-h-7,94,h)
        c.showPage()
    assert preview or c.getPageNumber()==101
    c.save()
    out.with_suffix(".building.pdf").replace(out)

if __name__=='__main__':
    book()
