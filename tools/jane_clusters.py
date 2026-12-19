"""Local comparison sheets for Jane Sandanski reviews 14 to 16."""
from PIL import Image,ImageDraw,ImageFont
from tools.family_cycle import base,site_record,family,location,paste,address


def sheets(ids=(14,15,16)):
    font=ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf",21)
    rows=[(fid,number) for fid in ids for number in family(fid).PLANS]
    for mode,title in (('street','Photograph   /   Matched camera   /   Model in isolation'),
                       ('roof','Satellite   /   Roof plan   /   Oblique'),
                       ('rounds','Study 01   /   Study 02   /   Study 03'),
                       ('details','Residential bays   /   Side or party wall   /   Rear')):
        out=Image.new("RGB",(1728,360*len(rows)),'#152337')
        for j,(fid,num) in enumerate(rows):
            m=family(fid)
            key,w,d,n,deg=m.PLANS[num]
            root=location(fid,num)
            views=site_record(m,num)['views']
            count=len(views)
            idx=m.VIEWS[num][0]
            def frame(index,stage=3):
                return root/f'{stage}_{index}.jpg'
            def extra(index,stage=3):
                return frame(count+index,stage)
            note={34:'Partly hidden, inferred elevation',36:'Behind utility building, inferred elevation',
                  110:('Low section on right, height disputed' if mode=='street' else 'Five-level hypothesis')}.get(num,'')
            if mode=='street':
                matched=frame(idx)
                if fid==14:
                    matched=base/'family14'/'assembly'/f'3_{3*list(m.PLANS).index(num)}.jpg'
                    note='Combined view, then individual section'
                items=[views[idx][0],matched,extra(2 if num==763789585 else 1)]
            elif mode=='roof':
                tile=Image.open(root/'satellite.jpg').rotate(deg,resample=Image.Resampling.BICUBIC)
                x,z=[min(251,int(size*2.7+16)) for size in (w,d)]
                items=[tile.crop((255-x,255-z,255+x,255+z)),extra(3),extra(4)]
            elif mode=='rounds':
                items=[extra(2 if num==763789585 else 1,s) for s in (1,2,3)]
            else:
                items=[extra(i) for i in (6,5,2)]
            text=address(fid,num)+'    |    '+title
            if note:text+='    |    '+note
            ImageDraw.Draw(out).text((12,j*360+5),text,font=font,fill="white")
            for k,src in enumerate(items):
                paste(out,src,576*k,j*360+34,575,324)
        out.save(base/f'clusters_{mode}.jpg',quality=95)
        for group,filename in [([14],'113A'),([15,16],'ASNOM')]:
            indices=[j for j,(fid,num) in enumerate(rows) if fid in group]
            if indices:
                out.crop((0,360*min(indices),1728,360*(max(indices)+1))).save(
                    base/f'clusters_{filename}_{mode}.jpg',quality=95)
        print(mode,flush=True)


if __name__=="__main__":
    sheets()
