from all_sites import *
import zipfile,shutil,hashlib
from PIL import Image,ImageDraw
backup=Path('work/novo93_before03')
stage=Path('work/novo93_refine')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
summary=['# Novo Lisice | Revision 03','','The district map uses the mapped transforms. Open the GLBs in Survey 3D for assembled placement. The camera comparisons use their original fit frames. Dimensions, hidden walls, balcony enclosures and roof shapes remain estimates.','','| Page | Building | File | Drawing | Triangles |','|---|---|---|---|---|']
for s in sites:
 f=source(s);k=f.name
 if not (f/(k+'.dxf')).is_file() or sha(f/(k+'.dxf'))!=sha(dest/'Buildings'/(k+'.dxf')):shutil.copy(dest/'Buildings'/(k+'.dxf'),f)
 a=read(f/'manifest.json')[0]
 assert sha(f/(k+'.glb'))==a['sha256']==sha(Path('tmp/pdfs/rebuild93')/(k+'.glb'))
 assert a['triangles']==s['triangles'] and a['description']==s['description']
 summary.append(f"| {s['page']} | [{s['name']}]({k}/README.md) | [osm_{s['id']}]({k}/{k}.glb) | [DXF]({k}/{k}.dxf) | {a['triangles']:,} |")
 if s['page'] in (66,67,68):
    for suf in ('','-extra'):
        old=f/(k+suf+'.jpg');src=Image.open(f/(k+'-street.jpg'));j=0 if not suf else 2
        src.crop((0,j*481,1604,min(j+2,src.height//481)*481)).save(old,quality=95)
    for name in ['lineup','reverse','roofs']:
        im=Image.new('RGB',(1920,395),'#162c35')
        for i,b in enumerate(groups[5]):
            folder=source(b)
            if name=='reverse':pic=Image.open(folder/(folder.name+'-both-sides.jpg')).crop((752,31,1504,453))
            else:pic=Image.open(folder/('cycle3.jpg' if name=='lineup' else 'oblique.jpg'))
            im.paste(pic.resize((640,360)),(i*640,35));ImageDraw.Draw(im).text((i*640+12,10),b['name']+' / '+name+' / 03')
        im.save(f/'cluster_views'/(name+'.jpg'),quality=94)
(home/'Novo_Lisice.md').write_text('\n'.join(summary),encoding='utf8')
for p in home.glob('Bato_61-91.md'):
 text=p.read_text(encoding='utf8').replace('Eight OSM levels. Height unconfirmed. Twin courtyard wings with mixed roof finishes.',sites[64]['description']).replace('context and OSM storeys','context and OSM storeys, with a four-level contextual override at 67')
 p.write_text(text,encoding='utf8')
for n in [26,27,28,72]:
 shutil.copy(d/f'new{n}.jpg',viewer/f'change-{n}.jpg')
shutil.copy(d/'now.jpg',viewer/'tower-comparison.jpg')
shutil.copy(stage/'validation.json',viewer/'validation03.json')
for j in range(4):shutil.copy(d/f'sweep{j}.jpg',viewer/f'group-{j+1}.jpg')
def bundle(name,ss,other):
 out=home/(name+'.zip');pending=out.with_suffix('.partial')
 with zipfile.ZipFile(pending,'w',zipfile.ZIP_DEFLATED,compresslevel=2)as z:
    for folder in [source(s) for s in ss]+other:
        for p in (folder.rglob('*') if folder.is_dir() else [folder]):
            if p.is_file()and '__pycache__' not in p.parts:z.write(p,p.relative_to(home))
 with zipfile.ZipFile(pending)as z:
    assert z.testzip()==None and len([n for n in z.namelist() if n.endswith('.glb')])==len(ss)
 pending.replace(out);print(out,len(ss),out.stat().st_size,flush=True)
bundle('Novo_Lisice_93_R03',sites,[viewer,home/'Novo_Lisice.md'])
for name,g,md in [('ASNOM_44-74',groups[2],'ASNOM_44-74'),('Vidoe_Smilevski_Bato_11-37',groups[4],'Bato_11-37'),('Vidoe_Smilevski_Bato_61-91',groups[6][:-1],'Bato_61-91')]:
 bundle(name,g,[home/(md+'.md')])
bundle('Novo_Lisice_44',[s for s in sites if group(s) in [0,1,3,7,8] or s['page']==85],[])
