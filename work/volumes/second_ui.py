import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0,".")
from tools.library_rtx import create_app
import uvicorn,threading,time
from playwright.sync_api import sync_playwright
s=uvicorn.Server(uvicorn.Config(create_app(),host="127.0.0.1",port=8189,log_level="error"))
threading.Thread(target=s.run,daemon=True).start()
while not s.started:time.sleep(.1)
with sync_playwright() as pw:
 b=pw.chromium.launch(channel="chrome",headless=True,args=["--force_high_performance_gpu"])
 p=b.new_page(viewport={"width":1600,"height":960})
 p.on("pageerror",lambda e:print(str(e)[:250]))
 p.goto("http://127.0.0.1:8189/static/grammar/explorer.html?atlas")
 p.select_option("#ax-reviews","Skopje-194-Surfaces")
 p.wait_for_selector("#survey-city")
 p.wait_for_function('document.querySelector("#survey-city [data-k=status]").innerText.includes("194/194")',timeout=90000)
 print(p.locator("#survey-city footer").inner_text())
 p.screenshot(path="work/volumes/round2/review/app.jpg")
 p.locator("#survey-city form input").fill("38004443")
 p.locator("#survey-city form input").press("Enter")
 p.check("#survey-city [data-k=isolate]")
 p.uncheck("#survey-city [data-k=rays]")
 for mode in ["multi","blind","saved","evidence"]:
  p.select_option("#survey-city [data-k=mode]",mode)
  p.wait_for_timeout(1700)
  if mode=="multi":
   p.locator("#survey-city [data-k=elements] summary").click()
   p.wait_for_function('document.querySelector("#survey-city [data-k=checks]").textContent.includes("Satellite")')
   url=p.locator("#survey-city [data-k=checks] a").evaluate("a=>a.href")
   assert p.request.get(url).ok
   print("top comparison",url)
   print("assembly panel",p.locator("#survey-city [data-k=checks]").inner_text()[:250])
  print(mode,p.locator("#survey-city [data-k=note]").inner_text()[:145])
  p.screenshot(path="work/volumes/round2/review/"+mode+".jpg")
 p.click("#survey-city [data-k=open]")
 p.wait_for_function('document.querySelector("dialog:last-of-type img").naturalWidth>1000')
 p.screenshot(path="work/volumes/round2/review/compare.jpg")
 b.close()
s.should_exit=True
