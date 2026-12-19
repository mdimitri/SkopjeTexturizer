"""Local contact sheets for the coordinated review of Jane Sandanski 10-13."""
from PIL import Image, ImageDraw, ImageFont
from tools.family_cycle import base, data, family, location, paste
from tools.review_paired_towers import PLANS, views

def sites():
    for num, plan in PLANS.items():
        yield 10,num,plan,views[num],base/f'pair{num}',5
    for fid in (11,12,13):
        model=family(fid)
        for num, plan in model.PLANS.items():
            yield fid,num,plan,model.VIEWS[num],location(fid,num),4


def crop(im, scale):
    x,y=[round(s*(1-scale)/2) for s in im.size]
    return im.crop((x,y,im.width-x,im.height-y))


def panels(row,mode):
    fid,num,(key,w,d,n,deg),indices,root,current=row
    cameras=data[key]['views']
    count=len(cameras)
    def frame(i,s=current,diagnostic=True):
        return Image.open(root/f"{s}_{i+(count if diagnostic else 0)}.jpg")
    if mode in ('street','side'):
        idx=indices[int(mode=='side')]
        return [Image.open(cameras[idx][0]),frame(idx,current-1,False),frame(idx,current,False)]
    if mode=='roof':
        tile=Image.open(root/'satellite.jpg').rotate(deg,resample=Image.Resampling.BICUBIC)
        x,z=[min(250,int(size*2.7+16)) for size in (w,d)]
        plan=.56 if fid==11 else 1
        return [tile.crop((255-x,255-z,255+x,255+z)),crop(frame(3,current-1),plan),
                crop(frame(3),plan),crop(frame(0 if fid==10 else 4),.75 if fid==11 else 1)]
    if mode=='detail':
        return [frame(i) for i in ((7,6,8) if fid==10 else (8,9,10))]
    if mode=='changes':
        return [frame(i,s) for i in ((6,8) if fid==10 else (6,4)) for s in (current-1,current)]
    raise ValueError(mode)


def assemble():
    font=ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf",21)
    rows=list(sites())
    for mode,title in [('street','Photograph     /     Previous     /     Refined'),
                       ('side','Alternate camera     /     Previous     /     Refined'),
                       ('roof','Satellite     /     Prior plan     /     Refined plan     /     Aerial'),
                       ('detail','Entrance     /     Residential bays     /     Roof junctions'),
                       ('changes','Residential bays before and after     /     Roof before and after')]:
        cols=4 if mode in ('roof','changes') else 3
        sheet=Image.new("RGB",(576*cols,362*len(rows)),"#122137")
        draw=ImageDraw.Draw(sheet)
        for j,row in enumerate(rows):
            fid,num=row[:2]
            label=f'Jane Sandanski {num}    |    Family {fid}    |    '+title
            if num==103:label+='     |     Elevations largely inferred'
            draw.text((13,j*362+5),label,font=font,fill="white")
            for k,im in enumerate(panels(row,mode)):
                paste(sheet,im,k*576,j*362+35,575,324)
        out=base/f'jane_nine_{mode}.jpg'
        sheet.save(out,quality=95)
        print(out,flush=True)

if __name__=="__main__":
    assemble()
