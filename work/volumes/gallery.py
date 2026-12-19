from pathlib import Path
import cv2,numpy as np,json,csv
root=Path('work/volumes/bench')
pictures=json.loads((root/'sample.json').read_bytes())['images']
methods={'native':'Current app','cmp':'Xpitfire tiled','recipe':'Marco CMP default','joint':'Grounded SAM 2 joint','marco':'Marco CMP tiled','grounded':'Grounded SAM 2 separate'}
out=[]
for i,r in enumerate(pictures):
 f=root/('%02d'%(i+1))
 valid=cv2.imread(str(f/'use.png'),0)>0
 img=cv2.imread(str(f/'input.png'))
 img[~valid]=(29,19,13)
 cv2.imwrite(str(f/'view.png'),img)
 for k in methods:
    a=cv2.imread(str(f/(k+'.png')),0)
    assert a.shape==valid.shape and not a[~valid].any()
    assert (f/(k+'-color.png')).exists()
    groups=([3,8],[7],[4,12]) if k in ['native','cmp'] else (([2],[4],[3]) if k in ['marco','recipe'] else ([1],[2],[3]))
    rates=[round(float(np.isin(a[valid],g).mean()*100),2) for g in groups]
    out.append(dict(sample=i+1,frame=r['name'],model=k,glass_pct=rates[0],balcony_pct=rates[1],entry_pct=rates[2]))
 for k,b in [('joint','joint'),('grounded','instances')]:
    inst=json.loads((f/(b+'.json')).read_bytes())
    masks=np.load(f/('joint.npz' if k=='joint' else 'masks.npz'))['packed']
    assert len(inst)==len(masks)
    for item,m in zip(inst,masks):assert item['pixels']==np.unpackbits(m).sum()
with (root/'coverage.csv').open('w',newline='') as fp:
 wr=csv.DictWriter(fp,fieldnames=out[0].keys());wr.writeheader();wr.writerows(out)
for key in methods:
 data=[r for r in out if r['model']==key]
 print(key,'mean %',np.round(np.mean([[r[n] for n in ('glass_pct','balcony_pct','entry_pct')] for r in data],axis=0),2),'no window',sum(r['glass_pct']==0 for r in data))
doc="""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Skopje · Façade segmentation</title>
<style>
*{box-sizing:border-box}body{background:#0d131d;color:#eef3ff;margin:0;font:15px system-ui}header{position:sticky;top:0;background:#131d2b;padding:12px 2vw;z-index:3;box-shadow:0 3px 15px #0005}h1{font-size:20px;margin:0 0 8px}button,select{margin-right:5px;background:#283849;color:inherit;padding:5px 10px;border:1px solid #53677d;border-radius:4px}input{vertical-align:middle;accent-color:#2ed1ff}p{color:#b4c6de;margin:10px 0}main{padding:10px 2vw}b{margin-right:17px}a{color:#b0dfff}.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:10px}figure{margin:0}figure a{display:block;position:relative}img{width:100%;display:block;object-fit:contain;max-height:66vh}img+img{position:absolute;inset:0;opacity:var(--opacity,.8)}figure:hover img+img{opacity:0}h2{font-size:17px;border-top:1px solid #435063;padding-top:12px}figcaption{text-align:center;padding:5px}small{display:block;color:#a7bbd0;margin-top:3px}@media(max-width:850px){.grid{grid-template-columns:repeat(2,1fr)}}
</style><header><h1>Skopje · 10 random wall observations</h1>
<label>Mask opacity <input id="alpha" type="range" min="0" max="100" value="80"></label>
<label> Xpitfire <select id="x"><option value="native">App</option><option value="cmp">Tiled</option></select></label>
<label> Marco CMP <select id="m"><option value="recipe">Default</option><option value="marco">Tiled</option></select></label>
<label> Grounded SAM 2 <select id="g"><option value="joint">Joint prompt</option><option value="grounded">Separate prompts</option></select></label>
<p><b style="color:#2ed1ff">Window</b><b style="color:#ff9026">Balcony</b><b style="color:#a6ef62">Door / shop</b><b style="color:#a27fff">Blind</b><b style="color:#ee68b5">Trim / pillar</b> Gray = wall or unassigned · dark = background or excluded</p></header>
<main><p>Hover to reveal the photograph. Click for full resolution. Percentages show the fraction of visible pixels labeled by each model, including blinds with windows. They do not measure accuracy.</p>
<p>A = 120750 · B = 152913 · Seed 20261218 · <a href="sample.json">Draw</a> · <a href="coverage.csv">Coverage CSV</a> · <a href="comparison.jpg">Separate prompts</a> · <a href="second-pass.jpg">Joint prompt</a></p>
<div id="items"></div></main><script>
const rows=ROWS, rates=RATES, methods=METHODS;
function display(){document.querySelector('#items').innerHTML=rows.map((r,i)=>{
const dir=String(i+1).padStart(2,'0')+'/';
return '<h2>'+(i+1)+' · '+r.name+' · '+r.osm+' / '+r.face+' · '+Math.round(r.coverage*100)+'% wall coverage</h2><div class="grid">'+['view',x.value,m.value,g.value].map(k=>{
const c=rates.find(a=>a.sample===i+1&&a.model===k);
let url=dir+(c?k+'-color.png':'view.png');
return '<figure><figcaption>'+(methods[k]||'Rectified wall')+'<small>'+(c?'W '+c.glass_pct+'% · B '+c.balcony_pct+'% · D '+c.entry_pct+'%':'Same support in all masks')+'</small></figcaption><a href="'+url+'"><img src="'+dir+'view.png">'+(c?'<img src="'+url+'">':'')+'</a></figure>'}).join('')+'</div>'}).join('')}
for(const el of document.querySelectorAll('select'))el.onchange=display;
alpha.oninput=()=>document.body.style.setProperty('--opacity',alpha.value/100);
display()</script>"""
(root/'index.html').write_text(doc.replace('ROWS',json.dumps(pictures)).replace('RATES',json.dumps(out)).replace('METHODS',json.dumps(methods)),encoding='utf-8')
