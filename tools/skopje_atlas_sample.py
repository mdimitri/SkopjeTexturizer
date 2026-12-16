"""Sample from MARH's Skopje tag and Panoramax. Archive artwork stays outside game content."""

import csv
import hashlib
import html
import io
import json
import random
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlparse

import requests
from PIL import Image, ImageOps

source = sys.argv[1]
root = Path("cache/skopje-references") / source
root.mkdir(exist_ok=True, parents=True)
rng = random.Random(16122026)
headers = {"User-Agent": "SkopjeTexturizer/0.1 (architectural reference study)"}


def api(key, url, **params):
    path = root / f"{key}.json"
    if not path.exists():
        r = requests.get(url, params=params, timeout=40, headers=headers)
        r.raise_for_status()
        path.write_bytes(r.content)
        time.sleep(0.6)
    return json.loads(path.read_bytes())


def photos():
    if source == "street":
        result = api(0, "https://api.panoramax.xyz/api/search", bbox="21.32,41.94,21.54,42.04", limit=1000)
        for f in result["features"]:
            yield (
                f["assets"]["thumb"]["href"],
                next(l["href"] for l in f["links"] if l["rel"] == "self"),
                str(f["bbox"][:2]),
            )
    else:
        for page in range(1, 8):
            posts = api(
                page,
                "https://marh.mk/wp-json/wp/v2/posts",
                tags=61,
                per_page=50,
                page=page,
                _fields="link,title,content",
            )
            for post in posts:
                title = html.unescape(post["title"]["rendered"])
                for img in re.findall("<img [^>]+>", post["content"]["rendered"]):
                    choices = re.findall(r'(https://marh.mk/wp-content/[^, "]+) (\d+)w', img)
                    if choices:
                        url = min(choices, key=lambda p: abs(int(p[1]) - 410))[0]
                    else:
                        m = re.search('src="(https://marh.mk/wp-content/[^"]+)"', img)
                        if not m:
                            continue
                        url = m[1]
                    if urlparse(url).path.lower().endswith((".jpg", ".jpeg", ".webp", ".png")):
                        yield html.unescape(url), post["link"], title


def pull(entry):
    url = entry[0]
    path = root / (hashlib.sha256(url.encode()).hexdigest()[:20] + ".jpg")
    if not path.exists():
        try:
            time.sleep(0.35)
            with requests.get(url, headers=headers, timeout=12, stream=True) as response:
                if response.status_code == 429:
                    time.sleep(int(response.headers.get("Retry-After", 60)))
                    return
                response.raise_for_status()
                if int(response.headers.get("Content-Length", 0)) > 4500000:
                    return
                im = Image.open(io.BytesIO(response.content))
                im.thumbnail((400, 400))
                im.convert("RGB").save(path, quality=88)
        except (requests.RequestException, OSError, ValueError):
            return
    return path, hashlib.sha256(path.read_bytes()).hexdigest()


def review(files):
    for j in range(0, len(files), 100):
        page = files[j : j + 100]
        sheet = Image.new("RGB", (1100, 800))
        for i, path in enumerate(page):
            sheet.paste(ImageOps.fit(Image.open(path), (109, 79)), (i % 10 * 110, i // 10 * 80))
        sheet.save(root / f"review-{j // 100}.jpg", quality=89)


entries = list(dict.fromkeys(photos()))
rng.shuffle(entries)
print(len(entries), flush=True)
files, seen = [], set()
with (
    ThreadPoolExecutor(max_workers=3) as pool,
    (root / "manifest.csv").open("w", encoding="utf-8-sig", newline="") as out,
):
    writer = csv.writer(out)
    writer.writerow(["filename", "image", "source", "context", "sha256"])
    for j in range(0, len(entries), 15):
        batch = entries[j : j + 15]
        for entry, result in zip(batch, pool.map(pull, batch)):
            if not result or result[1] in seen:
                continue
            path, sha = result
            seen.add(sha)
            writer.writerow([path.name, *entry, sha])
            files.append(path)
        out.flush()
        print(len(files), flush=True)
        if len(files) >= 1050:
            break
        if j % 105 == 0:
            review(files)
review(files)
