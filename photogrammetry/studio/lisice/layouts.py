from all_sites import *
from shapely.geometry import LineString,Polygon,box
import ezdxf, csv,zipfile
from ezdxf.enums import TextEntityAlignment
def roof(s):
 (_,polys)=loadproj(s)[1]
 for p,c,t in polys:
    if t not in ('roofMesh','roof','structure','wall','ridge','drum','diagonal roof','stair head','attic','stair','roof slab','solar module','canopy'):continue
    if Polygon(p).area<(1.0 if t=='ridge' else 4):continue
    yield [transform(s,x,y) for x,y in p]
def roads(ss):
 l,b,r,t=bounds(ss);region=box(l-18,b-18,r+18,t+18)
 for w,ps in read(tmp/'roads.json'):
    x=LineString(ps).intersection(region)
    if x.is_empty:continue
    for p in getattr(x,'geoms',[x]):
        if p.geom_type=='LineString':yield w,list(p.coords)
def make(ss,key,title):
 doc=ezdxf.new('R2010');doc.units=6;ms=doc.modelspace()
 for name,c in zip(['SITE','ROOF','STREET','WALK','OSM_ID','PAGE','NAME','NOTES','ORIGIN'],[7,4,8,9,30,2,3,7,1]):
    layer=doc.layers.add(name,color=c)
    if name in ['OSM_ID','ORIGIN']:layer.off()
 def txt(x,y,text,k,h):ms.add_text(text,dxfattribs={'height':h,'layer':k}).set_placement((x,y),align=TextEntityAlignment.MIDDLE_CENTER)
 def line(p,k,loop=False):ms.add_lwpolyline(p,close=loop,dxfattribs={'layer':k})
 for w,p in roads(ss):line(p,'STREET' if w>=3.5 else 'WALK')
 for s in ss:
    x,y,a=s['mapped']
    for p in roof(s):line(p,'ROOF',True)
    line(s['ring'][:-1],'SITE',True)
    ms.add_point((x,y),dxfattribs={'layer':'ORIGIN'})
    txt(x,y+2.6,'P'+s['code'],'PAGE',1.9)
    txt(x,y-.8,s['name'],'NAME',1.3)
    txt(x,y-3.4,'osm_'+s['id'],'OSM_ID',1.25)
 l,b,r,t=bounds(ss)
 h=3 if key!='00' else 7
 txt((l+r)/2,t+26+2*h,'NOVO LISICE   /   '+title.replace('–','-').upper()+'   /   '+str(len(ss))+' OBJECTS','NOTES',h)
 txt((l+r)/2,t+25,'EAST / NORTH   +Y NORTH   |   METRES FROM 42 N 21.43 E   |   STUDY   |   (c) OpenStreetMap contributors','NOTES',h*.46)
 length=100 if key=='00' else 25
 line([(l,b-22),(l+length,b-22)],'NOTES')
 for x in (l,l+length):line([(x,b-21),(x,b-23)],'NOTES')
 txt(l+length*.5,b-23-h,str(length)+' m','NOTES',h*.72)
 p=dest/'Plans'/(key+'_'+re.sub('[^a-zA-Z0-9]+','_',title)+'.dxf')
 from ezdxf import zoom
 zoom.extents(ms)
 doc.saveas(p)
 dxf=ezdxf.readfile(p);audit=dxf.audit()
 assert not audit.errors and not audit.fixes and dxf.units==6
 assert len(dxf.modelspace().query('LWPOLYLINE[layer=="SITE"]'))==len(ss)
if __name__=='__main__':
 assert {x[0]for x in read(dest/'drawings.json')}=={s['id'] for s in sites}
 make(sites,'00','District')
 for title,g in zip(titles,groups):make(g,g[0]['key'],title)
 with (dest/'Register.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['page','plan','name','osm','easting_m','northing_m','angle_deg_ccw_from_east','triangles','file'])
    for s in sites:
        x,y,a=s['mapped'];w.writerow([s['page'],s['key'],s['name'],'osm_'+s['id'],x,y,math.degrees(a),s['triangles'],s['stem']+'.dxf'])
 (dest/'README.txt').write_text("""NOVO LISICE   /   93 buildings and structures
Plans contains the district and nine study areas at the mapped positions in Survey 3D. Overlay in model space at 0,0 with scale 1. Units are metres. X east, Y north from 42 N and 21.43 E. Local equirectangular projection. See Register.csv for each model origin and the angle from east to its local positive X axis.
SITE is the OSM outline. ROOF contains selected projected mass and roof edges, including mesh triangulation and hidden lines. STREET and WALK are mapped centrelines. The OSM_ID and ORIGIN layers start hidden. P numbers refer to pages of the complete study.
Buildings contains local elevations and roof projections. These sheets are arranged in local drawing coordinates. Use Plans for assembled geometry. Thin fittings are simplified. Projections may overlap. No interior layout or construction dimensions are implied.
Map data (c) OpenStreetMap contributors. https://www.openstreetmap.org/copyright
""")
 out=dest.with_suffix('.zip')
 with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
    for p in dest.rglob('*'):
        if p.is_file():z.write(p,p.relative_to(dest))
 with zipfile.ZipFile(out)as z:
    assert z.testzip() is None and len([n for n in z.namelist() if n.endswith('.dxf')])==103
 print(out,out.stat().st_size)
