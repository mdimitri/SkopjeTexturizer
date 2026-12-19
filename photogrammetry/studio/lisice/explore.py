from playwright.sync_api import sync_playwright
from pathlib import Path
import cv2
out=Path('overfittedExports/Novo_Lisice_3D')
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True,args=['--force_high_performance_gpu','--disable-background-networking'])
 p=b.new_page(viewport={'width':1900,'height':1510},device_scale_factor=1.5)
 p.on('pageerror',lambda e:print('ERROR',e))
 p.on('console',lambda msg:print(msg.text[:240]) if msg.type=='error' else None)
 p.goto('http://127.0.0.1:8175/static/grammar/explorer.html?city=novo-lisice',wait_until='domcontentloaded')
 c=p.locator('#survey-city canvas')
 f=lambda k:p.locator('#survey-city [data-k="'+k+'"]')
 try:
    p.wait_for_function("""()=>document.querySelector('#survey-city [data-k=status]')?.textContent.includes('Ready')""",timeout=35000)
 except:
    print(p.locator('body').inner_text()[:750]);raise
 print(f('count').inner_text(),c.evaluate("""c=>{let gl=c.getContext('webgl2');return gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL)}"""),flush=True)
 def shot(name,full=False):
    p.wait_for_timeout(650)
    (p if full else c).screenshot(path=out/(name+'.jpg'),quality=96)
    im=cv2.imread(str(out/(name+'.jpg')))
    cv2.imwrite(str(Path(__file__).parent/(name+'.jpg')),cv2.resize(im,(900,round(im.shape[0]*900/im.shape[1])),interpolation=cv2.INTER_AREA))
 shot('viewer',True)
 p.add_style_tag(content='#survey-city .city-key{display:none}')
 shot('aerial')
 f('top').click();shot('north')
 f('ground').select_option('satellite');f('outline').check();f('models').uncheck();shot('audit')
 f('models').check();f('outline').uncheck();f('all').click();shot('satellite-view');f('ground').select_option('map')
 f('jump').select_option('38004420');shot('focus',True)
 f('street').click();f('solo').check();shot('street',True)
 p.keyboard.down("w");p.wait_for_timeout(200);p.keyboard.up("w")
 f('placement').select_option('saved');f('all').click()
 f('exit').click()
 p.locator('#ax-lisice').click(timeout=4000)
 c.wait_for();f('exit').click()
 b.close()
