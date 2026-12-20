"""Review the approved-to-candidate transition without changing production packages."""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
from tools.family_cycle import address, family, location, review_stage, site_record
from tools.family_review import variants, test_model, check_survey_frames
from tools.jane_roof_check import tile_local

ROOT=Path("overfittedExports/renders/review_priorities/pass7")
RANKS=[
    (155,354570873),(17,89),(152,476196405),(155,1174843243),
    (20,35),(155,284468249),(146,284663587),(21,81),
    (21,79),(153,136174336),(154,38001275),(148,958603638),
    (23,41),(147,37977905),(16,116),(23,37),
]

def audit(rank):
    f,num=RANKS[rank-1]
    m=family(f)
    root=location(f,num)
    old=6 if 20<=f<=22 else review_stage(f,num)
    jobs=[(num,s,{}) for s in (old,7)]
    jobs.extend((num,7,dict(width=w,depth=d,levels=n,changes=c)) for w,d,n,c in variants(f,num))
    rows=[test_model(j,m.build,root) for j in jobs]
    assert len(rows)==18 and rows[0]['sha256']!=rows[1]['sha256'],rank
    assert all(r['channels']>0 for r in rows),rank
    check_survey_frames(f,m,rows,7)
    (ROOT/f'{rank:02}_checks.json').write_text(json.dumps(rows,indent=2))
    print(rank,rows[0]['triangles'],rows[1]['triangles'],rows[1]['channels'],flush=True)

def board(rank):
    f,num=RANKS[rank-1]
    m=family(f)
    key,w,d,n,a=m.PLANS[num]
    views=site_record(m,num)['views']
    count=len(views)
    camera=11 if rank==16 else m.VIEWS[num][0]
    old=6 if 20<=f<=22 else review_stage(f,num)
    root=location(f,num)
    def frame(s,i):return root/f'{s}_{i}.jpg'
    x=round(max(w,d*1.72)*2.65+18)
    tile=tile_local(*site_record(m,num)['center'],a,x,round(.5625*x))
    rows=[('Survey frame',views[camera][0],camera),('Satellite',tile,count+3),
          ('Survey frame',views[camera][0],count),('Satellite',tile,count+4)]
    sheet=Image.new('RGB',(1920,4*404),'#122535')
    draw=ImageDraw.Draw(sheet)
    font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',21)
    for j,(label,src,i) in enumerate(rows):
        for k,img in enumerate([src,frame(old,i),frame(7,i)]):
            xx,yy=640*k,404*j
            if k==0:title=f'{rank:02}   {address(f,num)}   /   {label}'
            else:title=('Approved' if k==1 else 'Candidate')+'   /   '+[f'Camera {camera:02}','Roof plan','Isolated elevation','Aerial'][j]
            draw.text((xx+14,yy+9),title,font=font,fill='#79e5cb' if k==2 else 'white')
            source=img if isinstance(img,Image.Image) else Image.open(img)
            sheet.paste(ImageOps.pad(source.convert('RGB'),(638,359),color='#122535'),(xx,yy+43))
    sheet.save(ROOT/f'{rank:02}.jpg',quality=95)
    return sheet

def main():
    ROOT.mkdir(exist_ok=True,parents=True)
    if '--render' in sys.argv:
        from tools.family_cycle import configure_renderer, rc, render_models
        configure_renderer()
        with rc.renderer() as page:
            for f,num in RANKS:
                m=family(f)
                plans=m.PLANS
                try:
                    m.PLANS={num:plans[num]}
                    render_models(f,7,m,page)
                finally:
                    m.PLANS=plans
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(audit,range(1,17)))
    comparisons()

def comparisons():
    for start in range(1,17,4):
        sheets=[board(i) for i in range(start,start+4)]
        for label,offset in [('camera',0),('overview',808)]:
            out=Image.new('RGB',(1920,3232))
            for j,sheet in enumerate(sheets):
                out.paste(sheet.crop((0,offset,1920,offset+808)),(0,808*j))
            out.save(ROOT/f'{start:02}_{label}.jpg',quality=94)
    log=['# Candidate review | Pass 7','','Each sheet shows source, approved and revised views. The last two rows use isolated views for inspection. Hidden walls remain inferred.','','| Rank | Building | Approved triangles | Candidate triangles | Glazing channels |','|---:|---|---:|---:|---:|']
    for rank,(f,num) in enumerate(RANKS,1):
        a,b,*_=json.loads((ROOT/f'{rank:02}_checks.json').read_bytes())
        log.append(f'|{rank}|[{address(f,num)}]({rank:02}.jpg)|{a["triangles"]:,}|{b["triangles"]:,}|{b["channels"]:,}|')
    (ROOT/'index.md').write_text('\n'.join(log)+'\n','utf8')

if __name__=='__main__':
    main()
