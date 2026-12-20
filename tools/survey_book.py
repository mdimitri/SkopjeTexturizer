"""Local-only architectural review. Generate from verified family frames."""
from tools.family_cycle import base, family, location, site_record, address, data
from tools.jane_fourth import sites
from tools.review_legacy_f import brick,core,frame,gallery
from tools import review_paired_towers as pair
from pathlib import Path
from tools.approved_stages import approved_stage
import math
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image
from tools.jane_roof_check import tile_local

def entries():
    for num,key,w,d,n,deg,_,_,views,r in sites():
        yield 1,'Jane Sandanski '+num,key,w,d,n,deg,base/'fourth'/num,4,views[0],r
    for i,src in enumerate([brick,core,frame,gallery,pair],2):
        plans=src.PLANS if src!=brick else {k:(src.ids[k],w,d,n,35.87-(90 if k==72 else 0)) for k,(w,d,n,c) in src.plans.items()}
        for num,(key,w,d,n,deg) in plans.items():
            idx={68:2,70:3,72:1}[num] if src==brick else src.views[num][0]
            root=base/('pair'+str(num)) if src==pair else base/'legacyf'/str(num)
            title=('Jane Sandanski ' if str(num) in ('67','59') or src==pair else 'ASNOM ')+str(num)
            yield i,title,key,w,d,n,deg,root,5 if src in (brick,pair) else 4,idx,src.data[key]
    for fid in range(11,32):
        m=family(fid)
        for num,(key,w,d,n,deg) in m.PLANS.items():
            yield fid,address(fid,num),key,w,d,n,deg,location(fid,num),approved_stage(fid,num),m.VIEWS[num][0],site_record(m,num)

def book():
    rows=list(entries())
    assert len(rows)==len(set(r[2] for r in rows))==101
    status={r.split('|')[2]:r.split('|')[-2] for r in Path('photogrammetry/surveys/jane_sandanski/register.md').read_text('utf8').splitlines() if '|osm_' in r}
    out=Path('output/pdf/Jane_Sandanski_101.pdf')
    out.parent.mkdir(exist_ok=True,parents=True)
    for k,name in zip('RBM',['arial','arialbd','consola']):
        pdfmetrics.registerFont(TTFont(k,'C:/Windows/Fonts/'+name+'.ttf'))
    c=Canvas(str(out.with_suffix(".building.pdf")),pagesize=(1190,842),pageCompression=1)
    c.setTitle('Jane Sandanski / 101 architectural studies')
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
        tx(48,795,'SKOPJE   /   JANE SANDANSKI      +      '+section,14,'M',blue)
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
        metres=max(m for m in (1,2,5,10,20,50,100,200) if m*scale<w*.28)
        rect(x+w-12-metres*scale,y+9,metres*scale,2,ink)
        tx(x+w-50,y+15,str(metres)+' m',10,'M')
    groups=[('District morphology','101 building studies across two boulevards','The map includes two shared records in grey. The catalogue counts each model once.',rows),
            ('Towers and connecting wings','Tall cores alternate with low residential links.','At 109 the central volume rises above the shoulders. The height is a reading of the visible storeys.',[r for r in rows if r[5]>=9]),
            ('Courtyard housing','Openings distinguish linked blocks from solid slabs.','At 79 and 81 the dark openings in the overhead source guide the inner walls. Their elevations remain inferred.',[r for r in rows if r[0] in (20,21,23)]),
            ('ASNOM residential bands','Parallel blocks turn at the ends of the street.','The footprints at 40 and 42 are shallower in the reconstructed roof study than in the mapped outlines.',[r for r in rows if r[0] in (24,25,27,28)]),
            ('Schools and public buildings','Long teaching wings enclose outdoor spaces.','The sports hall has a continuous roof despite its pitch tag. The school model retains two open courts.',[r for r in rows if r[0]==29]),
            ('Shops and workplaces','Glazing, canopies and changes in roof scale','Commercial surfaces use neutral panels. Shop names and advertising are omitted.',[r for r in rows if r[0]==30 or r[1].split()[-1] in ('71A','111','109A','113','79A')]),
            ('Evidence and interpretation','A camera assignment does not guarantee visibility.','The highlighted sites have fewer than eight assigned images. Neighbours, trees and camera offsets can hide a facade.',[r for r in rows if len(data[r[2]]['views'])<8])]
    for i,(title,sub,note,group) in enumerate(groups):
        start('DISTRICT' if not i else 'NEIGHBOURHOOD STUDY',title if i else 'Jane Sandanski   /   Skopje')
        plan({r[2] for r in group},48,166,685,530,True)
        tx(48,128,sub,24,'B')
        tx(48,93,note,16)
        tx(48,59,f'{len(group)} selected buildings    /    Mapped footprints    /    North up    /    Street views are isolated reconstructions',13,'M',blue)
        for j,r in enumerate([group[0],group[-1]]):
            h=412-j*261
            pic(r[7]/f"{r[8]}_{len(r[-1]['views'])+4-j*3}.jpg",758,h+35,384,215)
            tx(758,h+13,r[1],14,'B',width=380)
        c.showPage()
    pairs={3,4,5,11,12,13,24,27}
    batches=[]
    for r in rows:
        if r[0] in pairs and batches and batches[-1][0][0]==r[0] and len(batches[-1])==1 and sum(b[0][0]==r[0] for b in batches)==1:batches[-1].append(r)
        else:batches.append([r])
    assert len(batches)==93
    for batch in batches:
        start('BUILDING STUDY','   /   '.join(r[1] for r in batch))
        for j,(f,t,k,w,d,n,a,root,s,i,r) in enumerate(batch):
            v=r['views'];cnt=len(v)
            y=663-j*322
            label='Published' if status[k].startswith('Exported') else 'Review model'
            tx(48,y,f'{t}    /    {k}    /    {label}    /    Stage {s:02}    /    {len(data[k]["views"])} indexed views',15,'M',blue)
            for col,(src,caption) in enumerate([(v[i][0],'01   Survey photograph'),(root/f'{s}_{i}.jpg','02   Isolated camera render'),(root/f'{s}_{cnt+1}.jpg','03   Architectural massing')]):
                x=48+col*368
                pic(src,x,y-217,357,201)
                tx(x,y-240,caption,13,'B')
            tx(48,y-273,f'Local design envelope   {w:.1f} x {d:.1f} m      /      Orientation parameter   {a:.1f} deg      /      Map levels   '+str(data[k]['tags'].get('building:levels','unknown')),13,'M',mut)
            if len(batch)==1:
                radius=round(max(w,d*1.6)*3.1+24)
                tile=tile_local(*r['center'],a,radius,round(.6*radius))
                for col,(src,caption) in enumerate([(tile,'04   Satellite in model axes'),(root/f'{s}_{cnt+3}.jpg','05   Roof plan'),(root/f'{s}_{cnt+4}.jpg','06   Aerial model')]):
                    x=48+col*368
                    pic(src,x,165,357,207);tx(x,143,caption,13,'B')
                inferred=f==25 or k in ('osm_127328367','osm_179484771') or t.split()[-1] in ('21','23','41','43','84','95','28','38','40','114')
                note='Elevation inferred from nearby architecture and roof evidence.' if inferred else 'Street evidence is partial. Concealed openings and rear materials are estimates.'
                tx(48,93,note,17,'B',red if inferred else blue,width=790)
                tx(48,64,'Mapped outline at right. Roof parallax and overhangs can displace the apparent edges.',14,'R',mut,width=790)
                plan({k},878,47,264,83)
        c.showPage()
        if c.getPageNumber()%10==0:print(c.getPageNumber(),flush=True)
    c.save()
    out.with_suffix(".building.pdf").replace(out)
    print(out)
if __name__=='__main__':book()
