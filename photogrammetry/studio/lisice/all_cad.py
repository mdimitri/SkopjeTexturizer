from all_sites import *
import gzip
import ezdxf
from concurrent.futures import ProcessPoolExecutor
def save(n):
 f=source(n);m=read(f/(f.name+'.json'));path=dest/'Buildings'/(f.name+'.dxf')
 data=[]
 doc=ezdxf.new('R2010');doc.units=6;s=doc.modelspace()
 for name,c in zip(['GLAZING','ROOF','TERRACE','ENVELOPE','NOTES','OSM'],[4,3,30,7,2,1]):doc.layers.add(name,color=c)
 def txt(x,y,l,h=.6):s.add_text(l,dxfattribs={'height':h,'layer':'NOTES'}).set_placement((x,y))
 y0=0
 for plan in [False,True]:
    (l,b,r,t),polys=project(m,plan)
    data.append(((l,b,r,t),polys))
    def draw(p,k):s.add_lwpolyline([(x-l,y-b+y0) for x,y in p],close=True,dxfattribs={'layer':k})
    for p,c,tag in polys:draw(p,layer(tag))
    if plan:draw([(x,-z) for x,z in local(n)],'OSM')
    txt(0,y0-3,('ROOF PLAN   /   +Z DOWN' if plan else 'ELEVATION   /   FROM +Z')+f'    {r-l:.2f} x {t-b:.2f} m')
    for x in (0,r-l):s.add_line((x,y0-.4),(x,y0-1.6),dxfattribs={'layer':'NOTES'})
    s.add_line((0,y0-1),(r-l,y0-1),dxfattribs={'layer':'NOTES'})
    y0+=t-b+10
 txt(0,y0-4,n['name']+'  /  osm_'+n['id'],1)
 txt(0,y0-6,'LOCAL METRES   /   PROJECTED EDGES INCLUDING HIDDEN LINES   /   STUDY ONLY')
 doc.saveas(path)
 check=ezdxf.readfile(path)
 audit=check.audit()
 assert not audit.errors and not audit.fixes and check.units==6
 (tmp/(n['id']+'.gz')).write_bytes(gzip.compress(json.dumps(data).encode(),2))
 return (n['id'],len(check.modelspace()))
if __name__=='__main__':
 with ProcessPoolExecutor(5) as pool:
    rows=list(pool.map(save,sites))
 (dest/'drawings.json').write_text(json.dumps(rows))
 print(len(rows),sum(v for k,v in rows))
