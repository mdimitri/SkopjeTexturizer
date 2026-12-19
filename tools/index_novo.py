"""Compile family membership and per-address measurements. Never import code from an asset."""
import json, math, re, hashlib
from pathlib import Path
from PIL import Image,ImageChops
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'backend/grammar/novo'
HOME=ROOT/'overfittedExports'/'3D_data'
ENGINES={'ASNOM 8/122': 'block', 'ASNOM 12/120': 'block', 'ASNOM 14/118': 'block', 'ASNOM 16/134': 'block', 'ASNOM 18/136': 'block', 'ASNOM 20/148': 'block', 'ASNOM 2/126': 'block', 'ASNOM 4/124': 'block', 'ASNOM 6/128': 'block', 'ASNOM 10/130': 'block', 'ASNOM 22/132': 'block', 'ASNOM 24/138': 'block', 'ASNOM 26/140': 'block', 'ASNOM 28/146': 'block', 'ASNOM 30/142': 'block', 'ASNOM 32/144': 'block', 'ASNOM 46/162': 'low', 'ASNOM 50/166': 'low', 'ASNOM 52/168': 'low', 'ASNOM 62/178': 'low', 'ASNOM 66/182': 'low', 'ASNOM 70/186': 'low', 'ASNOM 34/152': 'block', 'ASNOM 36/150': 'block', 'Bato 1': 'block', 'Bato 7': 'block', 'Bato 9': 'block', 'ASNOM 38/154': 'tower', 'ASNOM 40/156': 'tower', 'ASNOM 42/158': 'tower', 'ASNOM 44/160': 'screen', 'ASNOM 48/164': 'screen', 'ASNOM 54/170': 'screen', 'ASNOM 56/172': 'screen', 'ASNOM 58/174': 'screen', 'ASNOM 60/176': 'screen', 'ASNOM 64/180': 'screen', 'ASNOM 68/184': 'screen', 'ASNOM 72/188': 'screen', 'ASNOM 74/190': 'screen', 'Bato 3': 'block', 'Bato 5': 'block', 'Bato 51': 'block', 'Bato 55': 'block', 'Bato 11': 'west', 'Bato 13': 'west', 'Bato 15': 'west', 'Bato 17': 'west', 'Bato 19': 'west', 'Bato 21': 'west', 'Bato 23': 'west', 'Bato 35': 'west', 'Bato 37': 'west', 'Bato 25': 'west', 'Bato 27': 'west', 'Bato 29': 'west', 'Bato 31': 'west', 'Bato 33': 'west', 'Bato 63': 'east', 'Bato 67': 'east', 'Bato 71': 'east', 'Bato 73': 'east', 'Bato 79': 'east', 'Bato 81': 'east', 'Bato 85': 'east', 'Bato 39': 'bato', 'Bato 41': 'bato', 'Bato 43': 'bato', 'Bato 61': 'east', 'Bato 65': 'east', 'Bato 69': 'east', 'Bato 75': 'east', 'Bato 77': 'east', 'Bato 83': 'east', 'Bato 87': 'east', 'Bato 89': 'east', 'Bato 91': 'east'}
FAMILIES=[
 ('asnom_wings','Stepped wings · ASNOM',18,[18,14]),
 ('asnom_long','Long stepped slabs · ASNOM',8,[8,16]),
 ('asnom_pair','Twin bays · ASNOM',12,[12,20]),
 ('slot','Recessed yellow entrance',4,[4,2]),
 ('asnom_court','Compact stepped court',28,[28]),
 ('tile_end','Tile roof end wings',6,[6,24,26]),
 ('low_link','Linked low wings',10,[10,22]),
 ('long_court','Long courtyard slab',30,[30,32]),
 ('grey_court','Grey roof terraces',50,[50,46]),
 ('linear_court','Shallow courtyard bar',52,[52,66]),
 ('red_court','Red roof terraces',62,[62,70]),
 ('brick','Brick and concrete balconies',34,[34,36]),
 ('brick_point','Brick point tower',"B1",["B1"]),
 ('brick_slab','Brick gallery slab',"B7",["B7","B9"]),
 ('metal_tower','Tall metal crown',40,[40]),
 ('silver','Stepped metal towers',42,[42,38]),
 ('green','Green screened balconies',48,[48,44]),
 ('screen','Blue screened wings',54,[54,56,58]),
 ('red_screen','Brick end screens',60,[60,64,68]),
 ('square','Square corner balconies',72,[72,74]),
 ('shops','Shopfront apartments',"B3",["B3"]),
 ('notch','Notched shopfront wings',"B5",["B5","B51"]),
 ('shop_point','Compact shopfront tower',"B55",["B55"]),
 ('offset','Offset wings · Bato',"B11",["B11","B13"]),
 ('blue_roof','Twin attic wings',"B15",["B15","B17"]),
 ('offset_long','Recessed balcony slab',"B19",["B19"]),
 ('bay_point','Brick bay towers',"B21",["B21","B23"]),
 ('link_low','Staggered mid-rise wings',"B35",["B35","B37"]),
 ('long_low','Low gallery wings',"B25",["B25"]),
 ('court_west','Short linked courtyard',"B27",["B27","B33"]),
 ('court_end','Offset courtyard pair',"B29",["B29","B31"]),
 ('court','Red attic courtyard',"B67",["B67","B63","B81"]),
 ('terrace','Deep terrace block',"B71",["B71"]),
 ('court_east','Pale attic courtyard',"B73",["B73","B79","B85"]),
 ('core','Brick core high-rise',"B41",["B41"]),
 ('core_light','Pale core towers',"B39",["B39","B43"]),
 ('attic','Setback attics · Bato',"B65",["B65","B61"]),
 ('dark_attic','Dark attic cap',"B69",["B69"]),
 ('high_attic','Long high attic wings',"B75",["B75","B77"]),
 ('linked','Linked wings · Bato',"B83",["B83","B87"]),
 ('compact','Compact towers · Bato',"B89",["B89","B91"]),
 ('portal','Glazed retail portals',"Tehnomarket",["Tehnomarket","Pnevmatik"]),
 ('restaurant','Low retail canopy',"KFC",["KFC"]),
 ('market','Single-storey shops',"Kiper market",["Kiper market","Lukoil shop"]),
 ('wash','Glazed service bays',"OKTA wash",["OKTA wash"]),
 ('fuel','Filling station canopies',"OKTA canopy",["OKTA canopy","Lukoil canopy"]),
 ('campus','School campus',"School main",["School main"]),
 ('classroom','Classroom wings',"School wing",["School wing","School link"]),
 ('nursery','Kindergarten court',"Kindergarten",["Kindergarten"]),
 ('hall','Low halls and annexes',"School annex",["School annex","Neighbourhood annex"]),
 ('station','Police station',"Police station",["Police station"]),
 ('chapel','Nativity church',"Nativity church",["Nativity church"])]
def key(name):
 if name.startswith('ASNOM'):return int(name.split()[1].split('/')[0])
 return name.replace('Bato ','B')
def main():
 # This compiler only owns the original district. Other surveys supply
 # their own family definitions and must survive an index rebuild.
 data=[]
 for p in HOME.glob('osm_*/manifest.json'):
    entry=p.parent/'library.json'
    if not entry.is_file():continue
    existing=json.loads(entry.read_bytes())
    if existing.get('spec',{}).get('neighbourhood','Novo Lisice')!='Novo Lisice':continue
    data.append(json.loads(p.read_bytes())[0]['site'])
 src={key(s['name']):s for s in data}
 catalog={}
 for i,(slug,title,primary,members) in enumerate(FAMILIES):
    family='nl_'+slug
    for member in members:
        s=src[member];f=HOME/s['stem']
        a=json.loads((f/(f.name+'.json')).read_bytes())
        cfg=a['studio'].get('fit',{})
        levels=max(r[4] for r in cfg['runs']) if cfg else a['studio']['levels']
        anchor=s['name'].split('/')[0]
        id=family if member==primary else family+'_'+s['id']
        residential=type(member)==int or str(member).startswith('B')
        x=[];z=[];h=[]
        for r in a['boxes']:
            if r[7]=='roofMesh':
                v=r[11]['xyz'];x+=v[0::3];z+=v[2::3];h+=v[1::3];continue
            u,y,v,w,dy,d=r[:6];yaw=r[10] if len(r)>10 else 0
            c,t=abs(math.cos(yaw)),abs(math.sin(yaw))
            x.extend([u-(w*c+d*t)/2,u+(w*c+d*t)/2]);z.extend([v-(w*t+d*c)/2,v+(w*t+d*c)/2]);h.append(y+dy/2)
        dims=[max(x)-min(x),max(z)-min(z)]
        kind=ENGINES.get(s['name'],'fixed')
        catalog[id]=dict(family=family,title=title,number=i+1,address=s['name'],osm=s['id'],stem=s['stem'],levels=levels,
           native=dims,centre=[(max(x)+min(x))/2,(max(z)+min(z))/2],size=[max(4,min(k,round(q)))for k,q in zip([140,80],dims)],
           height=max(h),kind=kind,residential=residential,note=s['description'],inferred='inferred' in s['uncertainty'][:25])
        image=HOME.parent/'renders'/s['stem']/'oblique.jpg'
        if member==primary and image.is_file():
            (ROOT/'frontend/grammar/portraits').mkdir(exist_ok=True)
            im=Image.open(image).convert('RGB')
            im=im.crop(ImageChops.difference(im,Image.new('RGB',im.size,im.getpixel((0,0)))).convert('L').point(lambda i:255 if i>25 else 0).getbbox())
            im.thumbnail((284,280));pic=Image.new('RGB',(310,310),(220,230,237));pic.paste(im,((310-im.width)//2,(310-im.height)//2))
            pic.save(ROOT/'frontend/grammar/portraits'/(family+'.webp'),quality=92)
 assert len(catalog)==len({s['osm']for s in catalog.values()})==len(data)==93
 for i,(id,spec) in enumerate(catalog.items()):
    path=HOME/spec['stem']/'library.json'
    data=json.loads(path.read_bytes())
    data.update(key=id,order=i,spec=spec)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':main()
