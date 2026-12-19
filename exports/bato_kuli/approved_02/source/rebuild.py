"""Reproduce the approved GLBs from saved camera fits without a new optimization."""
from pathlib import Path
import hashlib,json,sys
from bato_design import build
from tower_asset import export

src=Path(__file__).resolve().parent
dest=Path(sys.argv[1]) if len(sys.argv)>1 else src.parent/'rebuilt'
dest.mkdir(exist_ok=True,parents=True)
items=[]
for number,osm in [(39,'osm_38004599'),(41,'osm_38004600'),(43,'osm_38004601')]:
    pose=json.loads((src/f'bato_review/{number}-pose.json').read_bytes())
    assert pose['osm']==osm
    model=build(pose,number)
    stem=f'{osm}_Vidoe_Smilevski_Bato_{number}'
    path=dest/(stem+'.glb')
    item=export(path,model['boxes'])
    item.update(osm=osm,address=f'Bul. Vidoe Smilevski Bato {number}, Skopje',sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                description='Stepped concrete residential tower with paired recessed balconies, brick service core, stair glazing and capped terrace bays. '+
                {39:'Antenna above roof. Lower bays heavily obscured by trees.',41:'Tall central tower with mixed balcony closures and coloured shades.',43:'Lower tower with glazed commercial frontage.'}[number],
                units='metres',up='Y',origin='building centre at grade',material='Linear vertex colours with opaque nonmetallic PBR, roughness 0.85',
                uncertainty='Roof details and obscured openings are inferred. Estimated face indices are in studio.estimatedFaces.',
                attribution='© OpenStreetMap contributors, https://www.openstreetmap.org/copyright')
    (dest/(stem+'.json')).write_text(json.dumps(dict(asset=item,**model),allow_nan=False),encoding='utf8')
    items.append(item)
    print(path.name,item['triangles'])
(dest/'manifest.json').write_text(json.dumps(items,indent=2),encoding='utf8')
