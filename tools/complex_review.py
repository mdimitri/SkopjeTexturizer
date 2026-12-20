"""Single-worker review of three mixed-use complexes. No production writes."""
from pathlib import Path
import json,sys
from types import SimpleNamespace
from PIL import Image,ImageOps,ImageDraw,ImageFont
from photogrammetry.surveys.star_aerodrom.complex_detail import IDS,FAMILIES,BASE,refine
from tools.family_cycle import family,site_record,address,location,configure_renderer,rc,render_models
from tools.family_review import variants,test_model,check_survey_frames
from tools.jane_roof_check import tile_local

def final(j):
    return 9 if 7<=j<=9 else 8

ROOT=Path("overfittedExports/renders/biser_detail")

def build(number,width=None,depth=None,levels=None,changes=2,stage=8):
    j=IDS.index(number)
    m=family(FAMILIES[j])
    boxes=m.build(number,width=width,depth=depth,levels=levels,changes=changes,stage=BASE[j] if stage==8 else stage)
    return refine(number,boxes,changes) if stage in (8,9) else boxes

def render(selected):
    configure_renderer()
    with rc.renderer() as page:
        for j in selected:
            n,f=IDS[j],FAMILIES[j]
            m=family(f)
            proxy=SimpleNamespace(**vars(m))
            proxy.PLANS={n:m.PLANS[n]}
            proxy.build=build
            render_models(f,final(j),proxy,page)

def check(j):
    f,n=FAMILIES[j],IDS[j]
    m=family(f)
    jobs=[(n,s,{}) for s in (8 if final(j)==9 else BASE[j],final(j))]
    jobs.extend((n,final(j),dict(width=w,depth=d,levels=l,changes=c)) for w,d,l,c in variants(f,n))
    rows=[test_model(job,build,location(f,n)) for job in jobs]
    assert len(rows)==18 and rows[1]['channels']==rows[0]['channels']
    check_survey_frames(f,m,rows,final(j))
    (ROOT/f'{n}.json').write_text(json.dumps(rows,indent=2))
    print(n,rows[0]['triangles'],rows[1]['triangles'],flush=True)

def sheet(j):
    f,n,s=FAMILIES[j],IDS[j],BASE[j]
    if final(j)==9:s=8
    m=family(f)
    r=site_record(m,n)
    v=r['views']
    _,w,d,_,a=m.PLANS[n]
    x=round(max(w,d*1.72)*2.65+18)
    tile=tile_local(*r['center'],a,x,round(.5625*x))
    p=location(f,n)
    rows=[(v[i][0],i,'Survey '+str(i)) for i in m.VIEWS[n][:2]]
    rows.extend([(tile,len(v)+3,'Plan'),(tile,len(v)+4,'Aerial'),(v[m.VIEWS[n][-1]][0],len(v)+1,'Isolated oblique')])
    im=Image.new('RGB',(1920,2000),'#132b38')
    draw=ImageDraw.Draw(im)
    for k,(src,i,label) in enumerate(rows):
        for c,item in enumerate((src,p/f'{s}_{i}.jpg',p/f'{final(j)}_{i}.jpg')):
            a=item if isinstance(item,Image.Image) else Image.open(item)
            im.paste(ImageOps.pad(a.convert('RGB'),(638,359)),(640*c,k*400+40))
            text=[f'{address(f,n)}   /   {label}',"Previous","Detailed"][c]
            draw.text((640*c+8,k*400+6),text,font=ImageFont.truetype('arialbd.ttf',21),fill='#9ce1d7' if c==2 else 'white')
    im.save(ROOT/f'{n}.jpg',quality=95)
    return im

def catalogue():
    lines=['# Tri Biseri, Skopjanka and Biser | Detail review','','Survey and satellite evidence at left, approved model in the middle and latest pass at right. The oblique row shows an isolated model.','','|Building|Approved triangles|Detailed triangles|Glazing channels|','|---|---:|---:|---:|']
    for j,n in enumerate(IDS):
        sheet(j)
        old,new,*_=json.loads((ROOT/f'{n}.json').read_bytes())
        lines.append(f'|[{address(FAMILIES[j],n)} · {n}]({n}.jpg)|{old["triangles"]:,}|{new["triangles"]:,}|{new["channels"]}|')
    (ROOT/'index.md').write_text('\n'.join(lines)+'\n','utf8')
    for label,group in [('Tri_Biseri',[1,2,3]),('Skopjanka',[7,8,9]),('Biser',[10,11,12]),('Retail',[13,14])]:
        out=Image.new('RGB',(1920,800*len(group)))
        close=Image.new('RGB',out.size,'#132b38')
        draw=ImageDraw.Draw(close)
        for i,j in enumerate(group):
            f,n=FAMILIES[j],IDS[j]
            count=len(site_record(family(f),n)['views'])
            for row,stage in enumerate([8 if final(j)==9 else BASE[j],final(j)]):
                for col,index in enumerate([9,10,11]):
                    x,y=640*col,800*i+400*row
                    with Image.open(location(f,n)/f'{stage}_{count+index}.jpg') as frame:
                        close.paste(frame.resize((638,359)),(x,y+40))
                    text=[address(f,n),'Roof junction','Return'][col]
                    draw.text((x+10,y+6),text+('  /  Detailed' if row else '  /  Previous'),font=ImageFont.truetype('arialbd.ttf',21),fill='#9ce1d7' if row else 'white')
            with Image.open(ROOT/f'{IDS[j]}.jpg') as im:
                out.paste(im.crop((0,0,1920,400)),(0,800*i))
                out.paste(im.crop((0,1200,1920,1600)),(0,800*i+400))
        out.save(ROOT/f'{label}.jpg',quality=95)
        close.save(ROOT/f'{label}_details.jpg',quality=95)

if __name__=='__main__':
    ROOT.mkdir(exist_ok=True,parents=True)
    selected=list(map(int,sys.argv[2:])) or list(range(len(IDS)))
    if sys.argv[1]=='render':render(selected)
    elif sys.argv[1]=='catalogue':catalogue()
    elif sys.argv[1]=='audit':
        for j in selected:check(j)
    elif sys.argv[1]=='boards':
        for j in selected:sheet(j)
