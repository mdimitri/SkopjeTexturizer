"""Plot local roof projections against the cached overhead imagery without fitting a shift."""
import json
import math
import sys
import numpy as np
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from shapely.geometry import Polygon
from shapely.ops import unary_union
from tools.family_cycle import base, data, family, location, address, paste
from tools.novo_lighting import unpack


def plan(path):
    doc,raw=unpack(path.read_bytes())
    pos=doc["meshes"][0]["primitives"][0]["attributes"]["POSITION"]
    acc=doc["accessors"][pos]
    buf=doc["bufferViews"][acc["bufferView"]]
    pts=np.frombuffer(raw,"<f4",count=acc["count"]*3,
                      offset=buf.get("byteOffset",0)+acc.get("byteOffset",0)).reshape(-1,3)
    # Use the actual indexed triangles so rolled or rotated additions are included.
    polygons=[]
    for primitive in doc["meshes"][0]["primitives"]:
        idx=doc["accessors"][primitive["indices"]]
        view=doc["bufferViews"][idx["bufferView"]]
        indices=np.frombuffer(raw,{5125:"<u4",5123:"<u2"}[idx["componentType"]],
                              count=idx["count"],offset=view.get("byteOffset",0)+idx.get("byteOffset",0))
        triangles=pts[indices].reshape(-1,3,3)
        xy=triangles[:,:,::2]
        v=xy[:,1]-xy[:,0]
        u=xy[:,2]-xy[:,0]
        upward=v[:,1]*u[:,0]-v[:,0]*u[:,1]
        for t in xy[(upward>.005)&(triangles[:,:,1].mean(axis=1)>2.5)]:
            polygons.append(Polygon(t))
    return unary_union(polygons)


def tile_local(lat,lon,deg,x,y):
    # Rotate a padded window so long blocks and their returns remain in frame.
    root=Path('satellite/tiles')
    meta=json.loads(next(root.glob('mosaic*.json')).read_bytes())
    gx,gy=meta['origin_global_px']
    scale=(2**meta['zoom'])*meta['tile_size']
    # L0 stores multiple source tiles in each JPEG.
    with Image.open(next((root/'L0').glob('*.jpg'))) as sample:size=sample.width
    cx=round((180+lon)/360*scale-gx)
    cy=round((1-math.asinh(math.tan(math.radians(lat)))/math.pi)*scale/2-gy)
    pad=math.ceil(math.hypot(x,y))+4
    src=Image.new("RGB",(2*pad,2*pad),"#152337")
    for j in range((cy-pad)//size,(cy+pad)//size+1):
        for i in range((cx-pad)//size,(cx+pad)//size+1):
            path=root/f'L0/{j}_{i}.jpg'
            if not path.exists():raise FileNotFoundError(path)
            else:
                with Image.open(path) as piece:
                    src.paste(piece,(i*size-cx+pad,j*size-cy+pad))
    return src.rotate(deg,resample=Image.Resampling.BICUBIC).crop((pad-x,pad-y,pad+x,pad+y))


def sheet(fid,stage):
    model=family(fid)
    meta=json.loads(next(Path('satellite/tiles').glob('mosaic*.json')).read_bytes())
    scale=2**meta['zoom']*meta['tile_size']
    font=ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf",17)
    out=Image.new('RGB',(1260,len(model.PLANS)*332),'#152337')
    for j,(num,(key,w,d,n,deg)) in enumerate(model.PLANS.items()):
        root=location(fid,num)
        footprint=plan(root/f'pass{stage}.glb')
        lat,lon=data[key]['center']
        t=math.radians(deg)
        ppm=scale/(2*math.pi*6378137*math.cos(math.radians(lat)))
        def local(a,b):
            e,north=(b-lon)*82727,(a-lat)*111319
            return math.cos(t)*e-math.sin(t)*north,-math.sin(t)*e-math.cos(t)*north
        osm=Polygon([local(a,b) for a,b in data[key]['polygon']])
        x=round(max(w,d*1.41)*ppm*.65+16)
        y=round(.71*x)
        tile=tile_local(lat,lon,deg,x,y).resize((418,296),Image.Resampling.LANCZOS)
        def line(target,shape,color):
            draw=ImageDraw.Draw(target)
            for polygon in getattr(shape,'geoms',[shape]):
                if polygon.area<.3:continue
                for loop in [polygon.exterior,*polygon.interiors]:
                    pts=[(209+u*ppm*209/x,148+v*ppm*148/y) for u,v in loop.coords]
                    draw.line(pts,fill='#112132',width=4)
                    draw.line(pts,fill=color,width=2)
        labeled=tile.copy()
        line(labeled,osm,'#ffb841')
        line(labeled,footprint,'#66fff0')
        caption=address(fid,num)+'    /    Satellite                          OSM (gold) and mesh (cyan) at surveyed origin                      Rendered plan'
        ImageDraw.Draw(out).text((8,j*332+4),caption,font=font,fill='white')
        out.paste(tile,(0,j*332+30))
        out.paste(labeled,(420,j*332+30))
        count=len(data[key]['views'])+len(getattr(model,'EXTRA_VIEWS',{}).get(num,[]))
        paste(out,root/f'{stage}_{count+3}.jpg',840,j*332+30,420,296)
        print(num,round(footprint.area,1),round(osm.area,1),flush=True)
    out.save(base/f'footprint{fid}_{stage}.jpg',quality=95)


if __name__=="__main__":
    sheet(*map(int,sys.argv[1:]))
