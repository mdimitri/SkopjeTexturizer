"""Package Capitol for review or publish approved Jane Sandanski district towers."""
from pathlib import Path
import math, json, shutil, hashlib, subprocess, sys
from tempfile import TemporaryDirectory
from concurrent.futures import ThreadPoolExecutor
from photogrammetry.surveys.jane_sandanski import capitol
from backend.facade_atlas import tower_asset
from tools.novo_lighting import verify

stem="osm_279717410_Jane_Sandanski_71A"
folder=Path(capitol.__file__).parent
out=folder/"review"/stem

def write(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2)+"\n","utf8")

def drawing(boxes, out=out, stem=stem):
    # Use the actual transformed GLB vertices for inclined rails, ramp and roof wedges.
    from tools.novo_lighting import unpack
    import numpy as np
    from shapely.geometry import MultiPoint
    doc,payload=unpack((out/(stem+'.glb')).read_bytes())
    pos=doc["meshes"][0]["primitives"][0]["attributes"]["POSITION"]
    acc=doc["accessors"][pos]
    vertices=np.frombuffer(payload,"<f4",count=acc["count"]*3,
        offset=doc["bufferViews"][acc["bufferView"]]["byteOffset"]).reshape(-1,3)
    count=sum(row[7]!="roofMesh" for row in boxes)
    solids=vertices[:24*count].reshape(-1,24,3)
    triangles=vertices[24*count:].reshape(-1,3,3)
    lines=['0','SECTION','2','HEADER','9','$INSUNITS','70','6','0','ENDSEC','0','SECTION','2','ENTITIES']
    for plane,(a,b,offset) in {'PLAN':(0,2,0),'FRONT':(0,1,80),'SIDE':(2,1,130)}.items():
        for group in (solids,triangles):
            for points3d in group:
                pts=points3d[:,[a,b]].astype(float)
                pts[:,1]=offset+pts[:,1]*(-1 if plane=='PLAN' else 1)
                hull=MultiPoint(pts).convex_hull
                if hull.geom_type=="Point":continue
                points=list(hull.exterior.coords if hull.geom_type=="Polygon" else hull.coords)
                for p,q in zip(points,points[1:]):
                    lines.extend(['0','LINE','8',plane,'10',str(round(p[0],5)),'20',str(round(p[1],5)),'11',str(round(q[0],5)),'21',str(round(q[1],5))])
    (out/(stem+'.dxf')).write_text('\n'.join(lines+['0','ENDSEC','0','EOF'])+'\n','ascii')

def variant(case, build=capitol.build):
    w,d,n,c=case
    rows=build(width=w,depth=d,levels=n,changes=c)
    with TemporaryDirectory() as t:
        f=Path(t)/'check.glb'
        meta=tower_asset.export(f,rows)
        info=verify(f.read_bytes(),dict(asset=meta,boxes=rows))
    return dict(width=w,depth=d,levels=n,changes=c,triangles=meta['triangles'],windows=info['windows'])

def district_fields(meta):
    site=meta['site']
    meta['district']='Jane Sandanski'
    site.update(id=meta['osm'].split('_')[1],name=meta['address'],
                mapped=[site['x'],site['north'],site['angle']],triangles=meta['triangles'],
                description=meta['status'],uncertainty=meta['uncertainty'])


def main(number=None, *, jane=False, revision=False, destination=None):
    from functools import partial
    from photogrammetry.surveys.jane_sandanski import brick_towers
    from photogrammetry.surveys.jane_sandanski import ochre, frame_blocks, gallery_blocks, boulevard, mint_towers, split_blocks, core_blocks
    stage=3
    if jane:
        from photogrammetry.surveys.jane_sandanski import paired_towers, family11, family12, family13, family14, family15, family16, family17, family18, family19
        generator,=[g for g in (paired_towers,family11,family12,family13,family14,family15,family16,family17,family18,family19) if number in g.PLANS]
        key,w,d,n,bearing=generator.PLANS[number]
        stage=5 if revision or generator in (paired_towers,family17,family18,family19) else 4
        label=f"Jane Sandanski {number}"
        if generator is family14:
            label="Jane Sandanski 113A"+{113:"",763789586:" adjoining front",763789585:" adjoining rear",763789584:" adjoining west"}[number]
        elif generator in (family15,family16,family18,family19):
            label=f"ASNOM {number}"
        stem=key+"_"+label.replace(" ","_")
        out=Path("overfittedExports/3D_data/Jane_Sandanski")/stem
        build=partial(generator.build,number,stage=stage)
        print(f"Packaging {stem} pass {stage}",flush=True)
    elif str(number) in boulevard.PLANS:
        number=str(number)
        generator=boulevard
        key,w,d,n,bearing=generator.PLANS[number]
        stem=f"{key}_Jane_Sandanski_{number}"
        out=Path("overfittedExports/3D_data/Jane_Sandanski")/stem
        build=partial(generator.build,number,stage=3)
    elif number in mint_towers.PLANS or number in split_blocks.PLANS:
        generator=split_blocks if number in split_blocks.PLANS else mint_towers
        key,w,d,n,bearing=generator.PLANS[number]
        stem=f'{key}_Jane_Sandanski_{number}'
        out=Path('overfittedExports/3D_data/Jane_Sandanski')/stem
        build=partial(generator.build,number,stage=3)
    elif number in frame_blocks.PLANS or number in core_blocks.PLANS:
        generator=core_blocks if number in core_blocks.PLANS else frame_blocks
        key,w,d,n,bearing=generator.PLANS[number]
        stem=f"{key}_ASNOM_{number}"
        out=Path("overfittedExports/3D_data/Jane_Sandanski")/stem
        build=partial(generator.build,number,stage=3)
    elif number in ochre.PLANS or number in gallery_blocks.PLANS:
        generator=gallery_blocks if number in gallery_blocks.PLANS else ochre
        key,w,d,n,bearing=generator.PLANS[number]
        stem=f"{key}_Jane_Sandanski_{number}"
        out=Path("overfittedExports/3D_data/Jane_Sandanski")/stem
        build=partial(generator.build,number,stage=3)
    elif number:
        from tools.review_asnom import ids
        key=ids[number]
        stem=key+"_ASNOM_"+str(number)
        out=Path("overfittedExports/3D_data/Jane_Sandanski")/stem
        generator=brick_towers
        build=partial(generator.build,number,stage=3)
    else:
        key="osm_279717410"
        stem="osm_279717410_Jane_Sandanski_71A"
        out=Path("overfittedExports/3D_data/Jane_Sandanski")/stem
        generator=capitol
        build=generator.build
    if revision or (jane and generator in (family17,family18,family19)):
        stage=5 if jane or generator is brick_towers else 4
        build=partial(generator.build,*([number] if number else []),stage=stage)
    if destination is not None:out=Path(destination)/stem
    source=out/'source'
    source.mkdir(parents=True,exist_ok=True)
    for module in (generator,tower_asset):shutil.copyfile(module.__file__,source/Path(module.__file__).name)
    if jane:
        if generator is paired_towers:
            snapshot=source/"paired_towers.py"
            snapshot.write_text(snapshot.read_text().replace("from .pair","from pair"))
            shutil.copyfile(folder/f"pair{number}.py",source/f"pair{number}.py")
            notes=folder/f"PAIR{number}.md"
        else:
            notes=folder/(Path(generator.__file__).stem.upper()+".md")
        shutil.copyfile(notes,source/"review.md")
    if generator in (gallery_blocks,boulevard,split_blocks,core_blocks):
        shutil.copyfile(frame_blocks.__file__,source/'frame_blocks.py')
        snapshot=source/Path(generator.__file__).name
        snapshot.write_text(snapshot.read_text().replace("from .frame_blocks import","from frame_blocks import"))
    settings=dict(width=74,depth=56,levels=8,stage=stage,changes=1)
    if number:
        if generator is brick_towers:w,d,n,_=generator.plans[number]
        settings=dict(number=number,width=w,depth=d,levels=n,stage=stage,changes=2)
    write(out/'recipe.json',settings)
    if revision:
        record="FOURTH_REVISION.md"
        if jane and generator in (family14,family15,family16,family17):record="REVISION_D_14_17.md"
        elif jane and generator in (family11,family12,family13,family18):record="REVISION_E_11_13_18.md"
        elif jane or generator in (core_blocks,frame_blocks,brick_towers,gallery_blocks):record="REVISION_F_legacy.md"
        shutil.copyfile(folder/record,source/"revision.md")
    r=json.loads((folder/'inventory.json').read_bytes())['buildings'][key]
    if jane:
        extra=getattr(generator,"EXTRA_VIEWS",{}).get(number,[])
        if extra:
            inventory=json.loads((folder/'inventory.json').read_bytes())['buildings']
            r["additionalViews"]=[dict(source=k,index=i,view=inventory[k]["views"][i]) for k,i in extra]
    write(source/'evidence.json',r)
    (source/'rebuild.py').write_text("""from pathlib import Path
import json,sys
from capitol import build
from tower_asset import export
p=Path(__file__).resolve().parents[1]
dst=Path(sys.argv[1]) if len(sys.argv)>1 else p/'rebuilt'
dst.mkdir(exist_ok=True,parents=True)
export(dst/(p.name+'.glb'),build(**json.loads((p/'recipe.json').read_bytes())))
""".replace("from capitol import", "from "+Path(generator.__file__).stem+" import"),'utf8')
    f=out/(stem+'.glb')
    boxes=generator.build(**settings)
    meta=tower_asset.export(f,boxes)
    def xy(pt):
        a,b=pt
        return [math.radians(b-21.43)*6378137*math.cos(math.radians(42)),math.radians(a-42)*6378137]
    x,north=xy(r['center'])
    p,q=map(xy,r['polygon'][1:3])
    angle=math.atan2(q[1]-p[1],q[0]-p[0])
    if number:
        angle=math.radians(-35.87+(90 if number==72 else 0))
    if jane or generator in (ochre,frame_blocks,gallery_blocks,boulevard,mint_towers,split_blocks,core_blocks):angle=math.radians(-bearing)
    address=f"Jane Sandanski {number}" if jane or generator in (ochre,gallery_blocks,boulevard,mint_towers,split_blocks) else f"ASNOM {number}" if number else "Jane Sandanski 71A"
    if jane:address=label
    meta.update(osm=key,address=address,
        status=f'approved pass {stage:02}' if number else 'visual review approved',
        site=dict(stem=stem,x=x,north=north,angle=angle,ring=list(map(xy,r['polygon']))),
        projection=dict(originLat=42,originLon=21.43,radius=6378137,axes=['east','north','yawRadians']),
        sha256=hashlib.sha256(f.read_bytes()).hexdigest(),units='metres, Y up',
        material='opaque linear vertex colours, roughness 0.85',
        uncertainty='Approximate camera poses, occluded faces, balcony infill, roof tiers and service equipment.' if number else 'Approximate dimensions, registration, shop bays, rear loading doors, vents, roof heights and signage.',
        attribution='© OpenStreetMap contributors, https://www.openstreetmap.org/copyright')
    if jane or generator in (boulevard,mint_towers,split_blocks,core_blocks):
        meta.update(material="Opaque vertex colors and separate PBR primitives for glass, metal and masonry. Use each index accessor offset.",
                    uncertainty="Approximate camera alignment, entrances, unseen sides, roof edges and service equipment. No advertising.")
    if jane:
        meta["material"]="Opaque linear vertex colors. Read all GLB material primitives and index accessor offsets."
        if generator is family14:
            meta["assembly"]={"group":"Jane Sandanski 113A","members":[v[0] for v in generator.PLANS.values()]}
            if number!=113:meta["uncertainty"]+=" Section label relative to 113A, no mapped street number. Shared party walls."
        if number in (34,36):meta["uncertainty"]+=" Most elevations inferred from ASNOM 32 and satellite roof pattern."
        if number==110:meta["uncertainty"]+=" Five levels inferred from adjoining views despite eleven mapped levels."
        if generator is family17 and number!=85:meta["uncertainty"]+=" Facades inferred from family context. Roof based on overhead imagery."
        if generator is family19 or (generator is family18 and number==50):meta["uncertainty"]+=" Tree cover limits lower floor and entrance evidence."
        if number==103:meta["uncertainty"]+=" Most elevations inferred from 101 due to tree cover."
    meta['nightLighting']=verify(f.read_bytes(),dict(asset=meta,boxes=boxes))
    district_fields(meta)
    write(out/'manifest.json',[meta])
    (out/(stem+'.json')).write_text(json.dumps(dict(asset=meta,boxes=boxes,center=[x,north],angle=angle,studio=settings),allow_nan=False)+'\n','utf8')
    drawing(boxes,out,stem)
    with TemporaryDirectory() as t:
        subprocess.run([sys.executable,"-B",str(source/'rebuild.py'),t],check=True)
        assert f.read_bytes()==(Path(t)/f.name).read_bytes()
    bounds=([16,52],[17,44],[6,30]) if number else ([54,128],[44,88],[6,15])
    if generator is ochre:bounds=([20,48],[19,40],[7,27])
    if generator is core_blocks:bounds=([42,124],[18,30],[4,14])
    if generator is frame_blocks:bounds=([45,135],[19,42],[5,19])
    if generator is gallery_blocks:bounds=([32,110],[16,36],[5,18])
    if generator is split_blocks:bounds=([34,80],[19,34],[5,18])
    if generator is mint_towers:bounds=([15,48],[15,40],[5,24])
    if generator is boulevard:bounds=([32,95],[16,36],[3,12])
    if jane:
        bounds={paired_towers:((16,48),(18,40),(5,25)),family11:((48,140),(16,36),(5,25)),
                family12:((14,48),(14,40),(3,18)),family13:((16,70),(14,45),(4,30)),
                family14:((14,54),(10,38),(3,20)),family15:((19,130),(13,36),(3,20)),
                family16:((14,48),(14,40),(4,25)),family17:((20,130),(14,36),(3,20)),
                family18:((14,48),(14,40),(4,25)),family19:((16,52),(16,42),(4,24))}[generator]
    with ThreadPoolExecutor(3) as pool:
        write(out/'checks.json',list(pool.map(partial(variant,build=build),[(w,d,n,c) for w in bounds[0] for d in bounds[1] for n in bounds[2] for c in [0,4]])))
    print(meta['sha256'],flush=True)
    return out
if __name__=='__main__':
    jane=sys.argv[1:2]==['--jane']
    args=sys.argv[2:] if jane else sys.argv[1:]
    if jane and not args:raise SystemExit("Specify approved Jane Sandanski addresses")
    for number in args or [None]:main(int(number) if number and number.isdigit() else number,jane=jane)
