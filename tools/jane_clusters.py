"""Local comparison sheets for Jane Sandanski reviews 14 to 31."""
from PIL import Image,ImageDraw,ImageFont
from tools.family_cycle import review_stage,review_base,site_record,family,location,paste,address


def sheets(ids=(14,15,16),stage=4):
    star=ids[0]>=101
    base=review_base(ids[0])
    newer=star or tuple(ids) in ((23,24,25),(26,27,28),(29,30,31))
    latest=newer or tuple(ids)==(20,21,22)
    if stage==6 and not latest:raise ValueError("Stage 6 needs GHI")
    if stage not in (3,4,5,6):raise ValueError("Expected pass 3, 4 or 5")
    if stage==5 and not latest and tuple(ids)!=(17,18,19):raise ValueError("Use stage 5 for groups D to I")
    prefix='clusters' if stage==3 else 'clusters_refined'
    batch=latest or tuple(ids)==(17,18,19)
    if batch:prefix=("groups_GHI_" if latest else "next12_")+str(stage)
    letters={23:"JKL",26:"MNO",29:"PQR"}.get(ids[0])
    if star:letters=list(map(str,ids))
    if newer:prefix=f"groups_{letters}_{stage}"
    if star:prefix=f"star_{ids[0]}_{stage}"
    font=ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf",21)
    rows=[(fid,number) for fid in ids for number in family(fid).PLANS]
    modes=[('street','Photograph   /   Matched camera   /   Model in isolation'),
           ('roof','Satellite   /   Roof plan   /   Oblique'),
           ('rounds','Study 01   /   Study 02   /   Study 03'),
           ('details','Residential bays   /   Side or party wall   /   Rear')]
    if batch and stage>=4:
        modes=[("street","Photograph   /   Survey camera   /   Isolated model"),
               ("roof","Satellite   /   Roof plan   /   Oblique"),
               ("rounds","Initial model   /   Revision 1   /   Revision 2   /   Revision 3"+("   /   Revision 4" if stage==5 else "   /   Revision 4   /   Revision 5" if stage==6 else "")),
               ("roof_rounds","Initial roof   /   Revision 1   /   Revision 2   /   Revision 3"+("   /   Revision 4" if stage==5 else "   /   Revision 4   /   Revision 5" if stage==6 else "")),
               ("changes","Earlier oblique   /   Revised   /   Earlier roof   /   Revised"),
               ("entries","Earlier entrance   /   Revised   /   Earlier balconies   /   Revised"),
               ("details","Entrance   /   Residential bays   /   Roof junctions"),
               ("other","Alternate camera   /   Render   /   Rear oblique")]
    if batch and stage==3:
        modes.extend([("focus","Entry area   /   Balcony bays   /   Roof junctions"),
                      ("other","Alternate camera   /   Render   /   Rear oblique")])
    if stage>=4 and not batch:
        modes=[('street','Photograph   /   Earlier model   /   Refined model'),
               ('roof','Satellite   /   Previous plan   /   Refined plan   /   Aerial'),
               ('details','Ground floor   /   Residential bays   /   Roof junctions'),
               ('entries','Original ground floor   /   Revised   /   Original balconies   /   Revised'),
               ('changes','Earlier oblique   /   Revised   /   Earlier roof   /   Revised'),
               ('rear','Elevation   /   Rear   /   Upper storeys')]
    for mode,title in modes:
        cols=stage if stage>=5 and mode in ("rounds","roof_rounds") else 4 if stage>=4 and (mode in ('entries','changes','rounds','roof_rounds') or (mode=='roof' and not batch)) else 3
        out=Image.new("RGB",(576*cols,360*len(rows)),'#152337')
        for j,(fid,num) in enumerate(rows):
            m=family(fid)
            key,w,d,n,deg=m.PLANS[num]
            root=location(fid,num)
            views=site_record(m,num)['views']
            count=len(views)
            idx=m.VIEWS[num][0]
            current=review_stage(fid,num) if star and stage==5 else stage
            def frame(index,version=current):
                return root/f'{version}_{index}.jpg'
            def extra(index,version=current):
                return frame(count+index,version)
            def street(version):
                if fid==14:
                    return base/'family14'/'assembly'/f'{version}_{3*list(m.PLANS).index(num)}.jpg'
                return frame(idx,version)
            note={34:'Partly hidden, inferred elevation',36:'Behind utility building, inferred elevation',
                  110:('Low section on right, height disputed' if mode=='street' else 'Five-level hypothesis')}.get(num,'')
            oblique=2 if num==763789585 or (fid==26 and num==69) or (fid==28 and num in (52,56)) else 1
            if star:
                note=getattr(m,"NOTES",{}).get(num,"")
                if current>stage and mode not in ("rounds","roof_rounds"):note+="  Additional pass 6"
            elif newer:
                note={127328367:"Inferred, no direct views",179484771:"Inferred frontage",28:"Inferred from 26 and roof",38:"Inferred",40:"Inferred",109:"Estimated ten floors above ground at centre",95:"Mostly obscured",37:"Partial",39:"Partial",41:"Inferred",43:"Inferred, osm_284497930",84:"Mostly hidden",88:"No direct views, borrowed cameras only"}.get(num,"Contextual" if fid==25 else "")
            elif latest:
                note=getattr(m,"NOTES",{}).get(num,{
                    25:"Partial views, check foreground",
                    23:"Occluded by taller neighbours",21:"Mostly hidden",35:"Partial facade evidence",
                    83:"Heavy tree cover",81:"Partial views",79:"Partial views",790:"Street facade visible",
                    104:"Heavy tree cover",106:"Partial end views",108:"11 levels inferred, map says 5",
                    114:"Mostly hidden"}[num])
            elif batch:
                note={17:"Partial visibility" if num==85 else "Occluded, inferred elevation",
                      18:"Mostly hidden, inferred elevation" if num==50 else "Partial street evidence",
                      19:"Heavy tree cover"}[fid]
            if mode=='street':
                if fid==14:note='Assembled complex' if stage>=4 else 'Combined view, then individual section'
                items=[views[idx][0],street(current if batch else 3),street(4) if stage>=4 and not batch else extra(oblique)]
            elif mode=='roof':
                tile=Image.open(root/'satellite.jpg').rotate(deg,resample=Image.Resampling.BICUBIC)
                x,z=[min(251,int(size*2.7+16)) for size in (w,d)]
                if fid==17:z=max(z,115)
                if latest:z=max(z,round(x*.55))
                if latest:
                    from tools.jane_roof_check import tile_local
                    x=round(max(w,d*1.7)*2.65+18)
                    photo=tile_local(*site_record(m,num)['center'],deg,x,round(.5625*x))
                else:photo=tile.crop((255-x,255-z,255+x,255+z))
                items=[photo,extra(3,current if batch else 3)]
                if stage>=4 and not batch:items.append(extra(3))
                items.append(extra(4))
            elif mode in ('rounds','roof_rounds'):
                items=[extra(3 if mode=='roof_rounds' else oblique,s) for s in range(1,stage+1)]
            elif mode=='focus':
                items=[extra(i) for i in (8,9,10)]
            elif mode=='other':
                other=m.VIEWS[num][1]
                items=[views[other][0],frame(other),extra(2)]
            elif mode=='entries':
                items=[extra(i,s) for i in (8,9) for s in (current-1,current)]
            elif mode=='changes':
                items=[extra(i,s) for i in (oblique,10) for s in (current-1,current)]
            elif mode=='rear':
                items=[extra(i) for i in (0,2,11)]
            else:
                items=[extra(i) for i in ((8,9,10) if stage>=4 else (6,5,2))]
            text=address(fid,num)+'    |    '+title
            if note:text+='    |    '+note
            ImageDraw.Draw(out).text((12,j*360+5),text,font=font,fill="white")
            for k,src in enumerate(items):
                paste(out,src,576*k,j*360+34,575,324)
        out.save(base/f'{prefix}_{mode}.jpg',quality=95)
        groups=[([14],'113A'),([15,16],'ASNOM')]
        if batch:groups=[([17],'D'),([18],'E'),([19],'F'),([18,19],'EF')]
        if latest:groups=[([20],"G"),([21],"H"),([22],"I")]
        if newer:groups=[([fid],letter) for fid,letter in zip(ids,letters)]
        for group,filename in groups:
            indices=[j for j,(fid,num) in enumerate(rows) if fid in group]
            if indices:
                out.crop((0,360*min(indices),576*cols,360*(max(indices)+1))).save(
                    base/f'{prefix}_{filename}_{mode}.jpg',quality=95)
        print(mode,flush=True)


if __name__=="__main__":
    import sys
    if sys.argv[1:2]==["star"]:
        sheets(tuple(map(int,sys.argv[2:])),5)
    elif sys.argv[1:2] in (["JKL"],["MNO"],["PQR"]):
        sheets({"JKL":(23,24,25),"MNO":(26,27,28),"PQR":(29,30,31)}[sys.argv[1]],5)
    elif sys.argv[1:2]==["GHI"]:
        sheets((20,21,22),int(sys.argv[2]) if len(sys.argv)>2 else 5)
    elif sys.argv[1:2]==["next12"]:
        sheets((17,18,19),int(sys.argv[2]) if len(sys.argv)>2 else 4)
    else:
        sheets(stage=int(sys.argv[1]) if len(sys.argv)>1 else 4)
