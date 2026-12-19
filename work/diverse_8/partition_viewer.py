from evaluate import out,store
from backend.facade_atlas import multiview as mv,survey
import json,base64,math
from pathlib import Path
from contextlib import closing
from playwright.sync_api import sync_playwright
root=store.home()/"multi"/str(store.latest(store.connect())["id"])
info=mv.read(root/"current.json")
path=root/info["version"]
solutions=mv.read(path/"solution.json")
co=mv.read(out/"cohorts.json")
old=set(co["old"])|set(co["pilot"])
ways=survey.scene(lambda p:(store.ROOT/p).read_bytes(),lambda x:None)
planned=set(co["planned"])
buildings=[]
for k in sorted(planned|solutions.keys()):
 if k not in ways:continue
 pts,typ,height,source=ways[k]
 p=solutions.get(k)
 rec=dict(id=k,ring=pts,height=height,use=typ,old=k in old,planned=k in planned)
 rec["status"]="shell"
 if p:
  rec["status"]=p.get("support") or ("inferred" if p.get("inferred") else "direct")
  rec["model"]=dict(center=p["center"],angle=p["angle"],boxes=mv.read(path/(k+".json"))["boxes"])
  rec["views"]=len(p["train"])
 buildings.append(rec)
def module(rel):
 text=(store.ROOT/"frontend"/rel).read_text(encoding="utf-8").replace("'./three.core.js'","'three-core'")
 return "data:text/javascript;base64,"+base64.b64encode(text.encode()).decode()
modules=dict(imports={k:module(rel) for k,rel in {"three":"vendor/three.module.js","three-core":"vendor/three.core.js","orbit":"vendor/OrbitControls.js","atlas":"grammar/multiview.js"}.items()})
html=(out/"combined.template").read_text(encoding="utf-8").replace("@modules",json.dumps(modules)).replace("@buildings",json.dumps(buildings,separators=(',',':')))
out=out/"partition"
file=out/"neighborhood.html"
file.write_text(html,encoding="utf-8")
with sync_playwright() as pw:
 browser=pw.chromium.launch(channel="chrome",headless=True,args=["--force_high_performance_gpu"])
 page=browser.new_page(viewport={"width":1600,"height":1000})
 page.on("pageerror",lambda e:print(str(e)[:200]))
 page.goto(file.as_uri(),timeout=90000)
 page.wait_for_function("window.ready===true",timeout=60000)
 for i in [0,1]:
  if i:page.click("#evidence")
  page.wait_for_timeout(800)
  page.screenshot(path=str(out/("overview"+str(i)+".jpg")),quality=95)
 print(page.inner_text("header"))
 browser.close()
