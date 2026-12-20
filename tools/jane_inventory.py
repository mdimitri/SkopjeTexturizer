"""Reconcile local Overpass ways and survey cameras. Run from repository root."""
from pathlib import Path
import csv, json, math, collections, hashlib
from shapely.geometry import Polygon

OUT = Path('photogrammetry/surveys/jane_sandanski')
def inventory(region="jane-sandanski-full",out=OUT,source="skopje_region_*",include=()):
    out.mkdir(parents=True,exist_ok=True)
    boundary = json.loads(Path(f'work/regions/{region}.json').read_bytes())['bounds']['polygon']
    area = Polygon(boundary)
    rows, conflicts = {}, set()
    for f in sorted(Path('cache/osm').glob('osm_buildings*.json')):
        elements = json.loads(f.read_bytes())['elements']
        nodes = {a['id']:[a['lat'],a['lon']] for a in elements if a['type']=='node'}
        for e in elements:
            tags=e.get('tags',{})
            if e['type']!='way' or not tags.get('building') or tags['building']=='no':
                continue
            pts=[nodes.get(i) for i in e['nodes']]
            if None in pts or len(pts)<4 or pts[0]!=pts[-1]:
                continue
            shape=Polygon(pts)
            if not shape.intersects(area) and "osm_"+str(e["id"]) not in include:
                continue
            key='osm_'+str(e['id'])
            if key in rows and pts!=rows[key]['polygon']:
                conflicts.add(key)
            rows[key]=dict(polygon=pts,tags=tags,source=f.name,
                scope='inside' if area.covers(shape.centroid) else 'edge',
                center=list(shape.centroid.coords[0]),views=[])
    for f in sorted(Path('captures').glob(f'{source}/manifest.csv')):
        for v in csv.DictReader(f.open(encoding='utf-8-sig')):
            r=rows.get(v['osm_building_id'])
            if not r or v['is_street_view'].lower()!='true':continue
            img=f.parent/v['file']
            if not img.exists():img=f.parent/'images'/v['file']
            if not img.exists():continue
            lat,lon=[float(v['pano_'+k] or v[k2]) for k,k2 in [('lat','lat'),('lng','lon')]]
            bearing=math.degrees(math.atan2((lon-r['center'][1])*.743,lat-r['center'][0]))%360
            r['views'].append([img.as_posix(),lat,lon,round(bearing,1),*[v['pano_'+k] or v[k] for k in ('heading','pitch','fov')]])
    for k,r in rows.items():
        r['sectors']=len({int(v[3]//45) for v in r['views']})
        r['conflict']=k in conflicts
    rows=dict(sorted(rows.items(),key=lambda x:(x[1]['scope']!='inside',-x[1]['sectors'],-len(x[1]['views']),x[0])))
    (out/'inventory.json').write_text(json.dumps(dict(boundary=boundary,buildings=rows),ensure_ascii=False,indent=1)+'\n','utf8')
    print(collections.Counter((r['scope'],bool(r['views'])) for r in rows.values()),len(conflicts))
    for k,r in list(rows.items())[:14]:print(k,r['sectors'],len(r['views']),r['tags'])
    return rows
if __name__=='__main__':inventory()
