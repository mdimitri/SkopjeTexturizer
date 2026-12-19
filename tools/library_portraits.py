"""Bake the library's default family portraits using the editor renderer.

Run with the library server running and Playwright Chromium installed.
"""
import argparse
import base64
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parents[1] / "frontend/grammar/portraits"
SETUP = """
async () => {
  const {familyRenderer} = await import('/static/grammar/portraits.js');
  const render = await familyRenderer();
  const {planGroups,neighbourhoodExample} = await import('/static/grammar/plan_groups.js');
  const lib = await (await fetch('/api/grammar/library')).json();
  const items = new Map(lib.types.map(t=>[t.id,[t.id,"types"]]));
  for (const kind of ["districts","plans"]) {
    let index=0;
    for (const [key,layouts] of planGroups(lib,kind)) {
      const id = kind==="districts" ? neighbourhoodExample(lib,key,layouts) : layouts[(index++ * 7) % layouts.length][0];
      items.set(kind+"-"+key,[id,kind]);
    }
  }
  const {bakedOptions} = await import('/static/grammar/option_views.js');
  for(const [kind,ids] of Object.entries(bakedOptions(lib))){
    for(const id of ids)items.set("option-"+kind+"-"+(id||"default"),[id,kind]);
  }
  window.portrait = async key => (await render(...items.get(key))).split(',')[1];
  return [...items.keys()];
}
"""

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8011")
    parser.add_argument("--chromium")
    parser.add_argument("--missing", action="store_true")
    parser.add_argument("--plans-only", action="store_true")
    parser.add_argument("--options-only", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.chromium, args=["--enable-unsafe-swiftshader"])
        page = browser.new_page()
        html = """<script type="importmap">{"imports":{"three":"/static/vendor/three.module.js","three/addons/":"/static/vendor/"}}</script><div style="width:256px;height:256px"><canvas></canvas></div>"""
        page.route("**/portrait-studio", lambda route: route.fulfill(content_type="text/html", body=html))
        page.goto(args.url + "/portrait-studio")
        ids = page.evaluate(SETUP)
        for i, key in enumerate(ids, 1):
            if args.options_only and not key.startswith("option-"):
                continue
            if args.plans_only and not key.startswith(("districts-", "plans-")):
                continue
            path = OUT / (key + ".webp")
            if args.missing and path.exists():
                continue
            print(i, key, flush=True)
            data = page.evaluate("id=>window.portrait(id)", key)
            path.write_bytes(base64.b64decode(data))
        browser.close()


if __name__ == "__main__":
    main()
