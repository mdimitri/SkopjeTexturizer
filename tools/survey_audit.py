"""Write evidence records without copying images or editing released packages."""
from pathlib import Path
import collections, csv, hashlib, json, struct, subprocess

ROOT=Path("overfittedExports/3D_data")
OUT=Path("photogrammetry/surveys/novo_lisice")
def read(p):
    return json.loads(p.read_bytes())
def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()
def block(value):
    return "\n\n```json\n"+json.dumps(value,ensure_ascii=False,indent=2)+"\n```\n"
def main():
    OUT.mkdir(exist_ok=True,parents=True)
    views=collections.defaultdict(list)
    for f in sorted(Path('captures').glob('skopje_region_*/manifest.csv')):
        with f.open(encoding='utf-8-sig') as file:
            for v in csv.DictReader(file):
                views[v['osm_building_id']].append([f.parent.name,*[v.get(k) for k in ('idx','file','pano_lat','pano_lng','pano_heading','pano_pitch','pano_fov','is_street_view')]])
    tracked=set(subprocess.check_output(['git','ls-files',ROOT.as_posix()],text=True).splitlines())
    index=['# Novo Lisiče · package register','', 'See the [procedure](README.md) for what the checks establish. Targets include repeated or unusable frames.','',
           '|Building|OSM way|Recipe family|Inferred flag|Levels|Triangles|Light targets|Manifest rows|',
           '|---|---|---|---|---:|---:|---:|---:|']
    families=set()
    totals=collections.Counter()
    ids=set()
    for f in sorted(ROOT.glob('*/library.json'),key=lambda x: read(x)['order']):
        p=f.parent
        lib=read(f)
        spec=lib['spec']
        families.add(spec['family'])
        m,=read(p/'manifest.json')
        key=m['osm']
        assert key not in ids and key=='osm_'+str(spec['osm'])
        ids.add(key)
        glb=p/m['name']
        assert sha(glb)==m['sha256'] and glb.stat().st_size==m['bytes']
        with glb.open('rb') as binary:
            header=binary.read(20)
            data=json.loads(binary.read(struct.unpack_from('<I',header,12)[0]))
        assert not data.get('images') and data['accessors'][4]['count']==m['triangles']*3
        model=read(p/(p.name+'.json'))
        prefix='../../../'+p.as_posix()+'/'
        files=[x for x in sorted(p.rglob('*')) if x.as_posix() in tracked]
        assert all(x.as_posix() in tracked for x in [glb,p/'source/rebuild.py',p/'recipe.json',p/(p.name+'.dxf')])
        count=m['nightLighting']['count']
        totals.update(triangles=m['triangles'],targets=count,files=len(files),rows=len(views[key]))
        address=spec['address']
        index.append(f"|[{address}]({key}.md)|{key}|{spec['family']}|{spec['inferred']}|{spec['levels']}|{m['triangles']}|{count}|{len(views[key])}|")
        lines=[f"# {address} · {key}",'','[Register](index.md) · [Package notes]('+prefix+'README.md) · [Exact ordered geometry and studio state]('+prefix+p.name+'.json)',
               '',m['description'],'',m['uncertainty'],'','## Placement, release validation, projection and lighting',block(m),
               '## Library identity and finishes',block(lib),'## Adjustment rules and architectural parameters',block(read(p/'recipe.json')),
               '## Stored fit frame and studio fields',block({k:model[k] for k in ('center','angle','studio') if k in model}),
               '## Geometry row counts by tag',block(dict(sorted(collections.Counter(x[7] for x in model['boxes']).items())))]
        for source in sorted((p/'source').glob('*.json')):
            lines+=['## '+source.name,block(read(source)) if source.stat().st_size<65000 else '[Full record]('+prefix+'source/'+source.name+')']
        lines+=['## Candidate frames','', 'Local manifest rows keyed by target. The original accepted and rejected view list is unknown unless separately recorded in the source files. Empty arrays mean no target match. Columns are survey, index, filename, panorama latitude, longitude, heading, pitch, FOV and street flag.',block(views[key]),
                '## Tracked release dependencies','', '|File|Bytes|SHA-256|','|---|---:|---|']
        for x in files:
            rel=x.relative_to(p).as_posix()
            lines.append(f'|[{rel}]({prefix}{rel})|{x.stat().st_size}|{sha(x)}|')
        lines+=['','## Isolated rebuild','', '```powershell',f'python {p.as_posix()}/source/rebuild.py tmp/rebuild/{key}',f'Get-FileHash tmp/rebuild/{key}/{glb.name}', '```','Compare with the release SHA-256 above. This uses frozen inputs. It does not rerun visual decisions.']
        (OUT/(key+'.md')).write_text('\n'.join(lines)+'\n','utf8')
    assert len(ids)==93
    index+=['',f'{len(ids)} packages across {len(families)} recipe families.',block(dict(totals))]
    (OUT/'index.md').write_text('\n'.join(index),'utf8')
    print(index[-2:])
if __name__=='__main__':main()
