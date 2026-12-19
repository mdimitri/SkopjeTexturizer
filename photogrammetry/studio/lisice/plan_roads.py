from all_sites import *
import numpy as np
from backend.geometry import LocalProjection
sys.path.append('work/learning-500/vendor')
import osmium as osm
proj=LocalProjection(42,21.43)
B=read(viewer/'index.json')['bounds']
ways=[]
for w in osm.FileProcessor('work/learning-500/macedonia.osm.pbf').with_locations().with_filter(osm.filter.EntityFilter(osm.osm.WAY)).with_filter(osm.filter.KeyFilter('highway','landuse','leisure','amenity','natural','area:highway')):
 if len(w.nodes)<2 or not w.nodes[0].location.valid():continue
 node=w.nodes[0]
 if abs(node.lat-42)>0.05 or abs(node.lon-21.48)>.05:continue
 p=np.array([proj.to_local(n.lat,n.lon)for n in w.nodes if n.location.valid()])
 if len(p)<2 or (p.max(0)<B[:2]).any() or (p.min(0)>B[2:]).any():continue
 q=p.round(3).tolist()
 tags=dict(w.tags);h=tags.get('highway')
 if h:
    width={'primary':8,'secondary':7.4,'tertiary':7,'residential':5.7,'unclassified':5,'service':3.7,'footway':1.65,'steps':1.7,'cycleway':2.1,'path':1.4,'pedestrian':3.1,'living_street':4}.get(h,3.8)
    ways.append((width,q))

(tmp/'roads.json').write_text(json.dumps(ways))