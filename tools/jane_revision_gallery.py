"""Build a local-only, address-indexed review from the rendered contact sheets."""
from tools.family_cycle import base, family, address
from tools.jane_revision_review import models
from html import escape

def gallery():
    entries=[]
    for f in (17,18,19,11,12,13,14,15,16):
        for num in family(f).PLANS:
            entries.append((address(f,num),f'family{f}_{num}_5.jpg',f'family{f}_{num}_4.jpg'))
    for num,folder,build,stage,_ in models():
        if folder.parent.name=='fourth':
            entries.append(('Jane Sandanski '+num,f'fourth_{num}.jpg',None))
        else:
            label='Jane Sandanski ' if num in ('67','59') else 'ASNOM '
            entries.append((label+num,f'legacyf_{num}_{stage}.jpg',f'legacyf_{num}_4.jpg' if stage==5 else None))
    assert len(entries)==49
    page=['''<!doctype html><meta charset="utf-8"><title>Jane Sandanski | Revision four</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
body{background:#0d1724;color:#ecf0f3;font:16px/1.5 system-ui;margin:auto;max-width:1400px;padding:12px}
a{color:#8edbcf}nav{background:#152337;position:sticky;top:0;padding:8px;display:flex;gap:12px;flex-wrap:wrap}
select,button{padding:7px;background:#f0f3f6;color:#17283d;border:0;border-radius:4px}img{width:100%;display:block}
h1{font-size:23px;margin:6px 0}article{scroll-margin:80px}h2{font-size:20px;margin-top:24px}
</style><h1>Jane Sandanski / Fourth revision</h1>
<p>12 candidates and 37 revisions to previously exported sites. The models are isolated at approximate survey poses.
Trees and nearer buildings can conceal the target in the photograph. Lower floors and unseen sides remain estimates.</p>
<nav><select onchange="location.hash=this.value"><option value="">Jump to a building</option>''']
    for i,(label,_,_) in enumerate(entries):
        page.append(f'<option value="b{i}">{i+1} / {escape(label)}</option>')
    page.append('</select><a href="next12_5_rounds.jpg">Facade progression</a> <a href="next12_5_roof_rounds.jpg">Roof progression</a> <a href="family14_assembly_5.jpg">113A complex</a></nav>')
    for i,(label,img,prior) in enumerate(entries):
        assert (base/img).is_file()
        page.append(f'<article id="b{i}"><h2>{i+1:02} / {escape(label)}</h2>')
        if prior:
            assert (base/prior).is_file()
            page.append(f'<button onclick="document.getElementById(\'im{i}\').src=\'{prior}\'">Earlier</button> <button onclick="document.getElementById(\'im{i}\').src=\'{img}\'">Revised</button> ')
        page.append(f'<a href="{img}">Full resolution</a><img id="im{i}" loading="lazy" src="{img}" alt="{escape(label)}"></article>')
    (base/'revision_four.html').write_text(''.join(page),encoding='utf8')

if __name__=='__main__':gallery()
