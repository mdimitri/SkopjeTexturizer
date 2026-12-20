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
        x=min(254,round(max(w,d*1.41)*ppm*.73+16))
        y=round(.71*x)
        tile=Image.open(root/'satellite.jpg').rotate(deg,resample=Image.Resampling.BICUBIC)
        tile=tile.crop((255-x,255-y,255+x,255+y)).resize((418,296),Image.Resampling.LANCZOS)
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
