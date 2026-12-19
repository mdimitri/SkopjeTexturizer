"""Run one address independently so concurrent reviews cannot overwrite one another."""
from tools.review_paired_towers import PLANS,views,review,base,data
from PIL import Image,ImageDraw,ImageFont
import sys


def contact(num,stage):
    key,_,_,_,deg=PLANS[num]
    root=base/('pair'+str(num))
    v=data[key]['views']
    count=len(v)
    def frame(i):
        return root/f"{stage}_{i}.jpg"
    out=Image.new("RGB",(1440,7*291),"#162137")
    font=ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf",17)
    def row(j,label,images):
        ImageDraw.Draw(out).text((9,j*291+3),f"{num}    /    {stage:02}    /    {label}",font=font,fill="white")
        for m,item in enumerate(images):
            im=item if isinstance(item,Image.Image) else Image.open(item)
            im.thumbnail((480,270))
            out.paste(im,(480*m+(480-im.width)//2,291*j+21+(270-im.height)//2))
    for j,i in enumerate(views[num]):
        row(j,f"Camera {i:02}    /    source, last pass, current",
            [v[i][0],root/f"{stage-1}_{i}.jpg",frame(i)])
    tile=Image.open(root/'satellite.jpg').rotate(deg,resample=Image.Resampling.BICUBIC)
    row(3,"Tile in local axes, plan, aerial",[tile.crop((172,159,338,351)).resize((235,270)),frame(count+3),frame(count)])
    for j,(label,indices) in enumerate([("Front, oblique, rear",(4,1,2)),("Side, ground, cornice",(6,7,5)),("Roof and previous front",(8,9))]):
        images=[frame(count+i) for i in indices]
        if len(images)==2:images.append(root/f"{stage-1}_{count+4}.jpg")
        row(j+4,label,images)
    dst=base/f'cycle{num}_{stage}.jpg'
    out.save(dst,quality=95)
    print(dst,flush=True)


if __name__=="__main__":
    num,stage=map(int,sys.argv[1:])
    if num not in PLANS or stage not in (2,3,4,5):
        raise SystemExit("Use address 53, 49 or 45 and pass 2, 3, 4 or 5")
    review([stage],only=num)
    contact(num,stage)
