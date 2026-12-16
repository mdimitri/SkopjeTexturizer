"""Randomized, spatially stratified Commons reference sample. Keeps research thumbnails outside assets."""

import csv
import hashlib
import io
import json
import random
import time
from pathlib import Path
from urllib.parse import quote

import requests
from PIL import Image, ImageOps

ROOT = Path("cache/skopje-references")
UA = "SkopjeTexturizer/0.1 (architectural research; local desktop; contact via Wikimedia Commons)"
SEED = 16122026
session = requests.Session()
session.headers.update({"User-Agent": UA})


def fetch(url, **params):
    for attempt in range(4):
        time.sleep(0.25)
        try:
            response = session.get(url, params=params, timeout=16)
            if response.status_code in (429, 503):
                time.sleep(max(int(response.headers.get("Retry-After", 5)), 5 * (attempt + 1)))
                continue
            response.raise_for_status()
            return response.content
        except requests.RequestException as error:
            print(error, flush=True)
            if getattr(error.response, "status_code", None) in (403, 404):
                break
    return None


def candidates():
    rng = random.Random(SEED)
    groups = []
    seen = set()
    for y in range(5):
        for x in range(9):
            lat, lon = 41.966 + y * 0.015, 21.326 + x * 0.024
            path = ROOT / f"grid-{x}-{y}.json"
            if not path.exists() or b'"query"' not in path.read_bytes():
                raw = fetch(
                    "https://commons.wikimedia.org/w/api.php",
                    action="query",
                    format="json",
                    list="geosearch",
                    gscoord=f"{lat:.5f}|{lon:.5f}",
                    gsradius=1400,
                    gsnamespace=6,
                    gslimit=500,
                )
                if not raw:
                    continue
                path.write_bytes(raw)
            rows = json.loads(path.read_bytes()).get("query", {}).get("geosearch", [])
            group = []
            for row in rows:
                name = row["title"][5:].replace(" ", "_")
                if not name.lower().endswith((".jpg", ".jpeg")) or name in seen:
                    continue
                seen.add(name)
                digest = hashlib.md5(name.encode()).hexdigest()
                link = f"https://upload.wikimedia.org/wikipedia/commons/thumb/{digest[0]}/{digest[:2]}/{quote(name)}/250px-{quote(name)}"
                group.append([row["pageid"], row["lat"], row["lon"], name, link])
            rng.shuffle(group)
            groups.append(group)
    rng.shuffle(groups)
    print("pool", len(seen), flush=True)
    while any(groups):
        for group in groups:
            if group:
                yield group.pop()


def sheets(files):
    for page in range(0, len(files), 100):
        sheet = Image.new("RGB", (1100, 770))
        for i, path in enumerate(files[page : page + 100]):
            with Image.open(path) as image:
                sheet.paste(ImageOps.fit(image.convert("RGB"), (109, 76)), (110 * (i % 10), 77 * (i // 10)))
        sheet.save(ROOT / f"review-{page // 100:02}.jpg", quality=89)


def pull(row):
    path = ROOT / f"{row[0]}.jpg"
    return row, path, path.read_bytes() if path.exists() else fetch(row[-1])


def main():
    from concurrent.futures import ThreadPoolExecutor
    from itertools import islice

    def batches():
        pool = candidates()
        with ThreadPoolExecutor(max_workers=2) as workers:
            while group := list(islice(pool, 24)):
                yield from workers.map(pull, group)

    ROOT.mkdir(exist_ok=True, parents=True)
    seen, files = set(), []
    with (ROOT / "references.csv").open("w", newline="", encoding="utf-8-sig") as out:
        writer = csv.writer(out)
        writer.writerow(["pageid", "lat", "lon", "title", "thumbnail", "source", "sha256"])
        for row, path, data in batches():
            if not data:
                continue
            sha = hashlib.sha256(data).hexdigest()
            if sha in seen:
                continue
            try:
                Image.open(io.BytesIO(data)).verify()
            except (OSError, ValueError):
                continue
            seen.add(sha)
            path.write_bytes(data)
            writer.writerow([*row, f"https://commons.wikimedia.org/?curid={row[0]}", sha])
            files.append(path)
            if len(files) % 50 == 0:
                out.flush()
                print(len(files), flush=True)
                sheets(files)
            if len(files) >= 1000:
                break
    sheets(files)


if __name__ == "__main__":
    main()
