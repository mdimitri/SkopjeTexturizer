"""
Street View capture for Skopje.

Opens Google Street View in real Google Chrome (with a persistent profile, so
your Google login is remembered), points the camera at a location you give it,
and saves a PNG screenshot.

Usage examples (run from a terminal):
    python streetview_capture.py "41.9961,21.4317" --heading 90 --pitch 0
    python streetview_capture.py "Stone Bridge" --heading 180 --fov 75
    python streetview_capture.py "Kale Fortress" -H 45 -p 10 --clean -o kale.png
    python streetview_capture.py            # interactive mode, asks for input

Arguments:
    place       "lat,lng" or a place name (searched inside Skopje)
    --heading   compass direction 0-360 (0 = north, 90 = east)
    --pitch     up/down angle, -90 (down) to 90 (up)
    --fov       zoom / field of view, 90-129 degrees (smaller = more zoom)
    --clean     hide Google's buttons and overlays, keep only the picture
    --out       output file (default: captures/<place>_<timestamp>.png)
    --size      window size, e.g. 1920x1080
"""

import argparse
import csv
import json
import math
import random
import re
import io
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from queue import Empty, Queue
import time
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

from PIL import Image
from playwright.sync_api import sync_playwright, Error as PlaywrightError
if __package__:
    from .capture_metadata import (MAX_CAPTURE_HFOV, MIN_CAPTURE_HFOV, embed_pose, inspect_capture_image,
                                   is_google_street_view_url, maps_viewport_angle, matches_image_pose,
                                   non_google_street_view_reason, resolved_capture_pose, screenshot_horizontal_fov)
else:
    from capture_metadata import (MAX_CAPTURE_HFOV, MIN_CAPTURE_HFOV, embed_pose, inspect_capture_image,
                                  is_google_street_view_url, maps_viewport_angle, matches_image_pose,
                                  non_google_street_view_reason, resolved_capture_pose, screenshot_horizontal_fov)

# Chrome refuses automation on your *everyday* profile folder, so the app keeps
# its own Chrome profile here. Log in to Google in it once; it stays logged in.
PROFILE_DIR = Path.home() / ".streetview_chrome_profile"
CAPTURE_DIR = Path(__file__).resolve().parent / "captures"

# Skopje bounding box (lon_min, lat_max, lon_max, lat_min) for place search.
SKOPJE_VIEWBOX = "21.25,42.08,21.62,41.92"


def geocode(name: str) -> tuple[float, float, str]:
    """Look up a place name in Skopje using OpenStreetMap's free Nominatim service."""
    params = urllib.parse.urlencode({
        "q": name,
        "format": "json",
        "limit": 1,
        "viewbox": SKOPJE_VIEWBOX,
        "bounded": 1,
    })
    req = urllib.request.Request(
        f"https://nominatim.openstreetmap.org/search?{params}",
        headers={"User-Agent": "streetview-capture/1.0"},
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        results = json.load(r)
    if not results:
        raise SystemExit(f"Could not find '{name}' in Skopje. Try other words or use lat,lng.")
    hit = results[0]
    return float(hit["lat"]), float(hit["lon"]), hit.get("display_name", name)


def parse_place(place: str) -> tuple[float, float, str]:
    m = re.fullmatch(r"\s*(-?\d+(?:\.\d+)?)\s*[, ]\s*(-?\d+(?:\.\d+)?)\s*", place)
    if m:
        return float(m.group(1)), float(m.group(2)), place
    return geocode(place)


def street_view_url(lat, lng, heading, pitch, fov) -> str:
    # Official Google Maps URL format for opening Street View.
    q = urllib.parse.urlencode({
        "api": 1,
        "map_action": "pano",
        "viewpoint": f"{lat},{lng}",
        "heading": heading,
        "pitch": pitch,
        "fov": fov,
    })
    return f"https://www.google.com/maps/@?{q}"


# Hides everything on the page except the Street View picture (the largest canvas).
HIDE_UI_JS = """
() => {
  const canvases = [...document.querySelectorAll('canvas')];
  if (!canvases.length) return false;
  const big = canvases.reduce((a, b) =>
      (a.clientWidth * a.clientHeight >= b.clientWidth * b.clientHeight) ? a : b);
  const keep = new Set();
  for (let el = big; el; el = el.parentElement) keep.add(el);
  for (const el of document.body.querySelectorAll('*')) {
    if (!keep.has(el) && !big.contains(el)) el.style.setProperty('visibility', 'hidden', 'important');
  }
  return true;
}
"""


# Language-independent DOM check: Google Maps only renders /maps/contrib/ links on user-submitted Photo Spheres.
IS_USER_SUBMITTED_JS = """
() => Boolean(document.querySelector('a[href*="/maps/contrib/"]'))
"""


def output_path(place, heading, pitch, out):
    if out is None:
        slug = re.sub(r"[^A-Za-z0-9]+", "_", place).strip("_")[:40] or "place"
        out = CAPTURE_DIR / f"{slug}_h{heading:g}_p{pitch:g}_{datetime.now():%Y%m%d_%H%M%S}.png"
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    return out


def open_browser(p, size, worker=0):
    w, h = (int(x) for x in size.lower().split("x"))
    profile = PROFILE_DIR if not worker else PROFILE_DIR.with_name(f"{PROFILE_DIR.name}_{worker+1}")
    profile.mkdir(parents=True, exist_ok=True)
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=str(profile),
        channel="chrome",            # use your installed Google Chrome
        headless=False,
        viewport={"width": w, "height": h},
        device_scale_factor=1,
        args=["--lang=en-US"],
    )
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    return ctx, page


class BlackCaptureError(RuntimeError):
    def __init__(self, final_url):
        super().__init__("Street View remained nearly black after three attempts; this view can be retried.")
        self.final_url = final_url


class NonGoogleStreetViewError(RuntimeError):
    def __init__(self, final_url, reason):
        super().__init__(f"Skipped non-Google Street View imagery: {reason}")
        self.final_url = final_url
        self.reason = reason


def wait_for_pose(page, control_cb=None, polls=226):
    """Require 400 ms of stable metadata, with 45 s of active polling."""
    previous = None
    samples = 0
    for tick in range(polls):
        if tick:
            page.wait_for_timeout(200)
        if control_cb and control_cb():
            raise RuntimeError("Capture stopped by user")
        pose = resolved_capture_pose(page.url)
        samples = samples + 1 if pose and pose == previous else 1
        if pose and samples >= 3:
            return pose
        previous = pose
    raise TimeoutError("Maps did not supply a stable panorama position, heading, pitch and FOV. Resume to retry.")


def shoot(page, lat, lng, heading, pitch, fov, out, clean, wait, control_cb=None):
    """Request horizontal degrees and verify the actual screenshot before writing."""
    viewport = page.viewport_size
    width, height = viewport["width"], viewport["height"]
    target = max(MIN_CAPTURE_HFOV, min(MAX_CAPTURE_HFOV, fov))
    # Maps rounds the returned angle to tenths. Leave room above the cutoff.
    angle = max(maps_viewport_angle(target, width, height),
                maps_viewport_angle(MIN_CAPTURE_HFOV, width, height) + 0.2)
    try:
        return _shoot_once(page, lat, lng, heading, pitch, round(min(100, angle), 3),
                           out, clean, wait, control_cb)
    except NarrowViewError:
        if control_cb and control_cb():
            raise RuntimeError("Capture stopped by user")
        return _shoot_once(page, lat, lng, heading, pitch, 100, out, clean, wait, control_cb)


class NarrowViewError(ValueError):
    pass


def _shoot_once(page, lat, lng, heading, pitch, fov, out, clean, wait, control_cb):
    url = street_view_url(lat, lng, heading, pitch, fov)
    page.goto(url, wait_until="domcontentloaded", timeout=60_000)

    # Cookie consent / sign-in screens: let the user handle them in the window.
    if "consent.google" in page.url or "accounts.google" in page.url:
        print("Google is showing a consent or sign-in page. Finish it in the Chrome window...")
        deadline = time.monotonic() + 300
        while "consent.google" in page.url or "accounts.google" in page.url:
            if control_cb and control_cb():
                raise RuntimeError("Capture stopped by user")
            if time.monotonic() >= deadline:
                raise TimeoutError("Timed out waiting for Google consent or sign-in")
            page.wait_for_timeout(250)
        page.goto(url, wait_until="domcontentloaded", timeout=60_000)

    deadline = time.monotonic() + 45
    while True:
        if control_cb and control_cb():
            raise RuntimeError("Capture stopped by user")
        try:
            page.wait_for_selector("canvas", state="visible", timeout=250)
            break
        except PlaywrightError:
            if page.is_closed():
                raise RuntimeError("The Street View Chrome window was closed. Completed images are saved; start capture again to resume.")
            if time.monotonic() >= deadline:
                raise TimeoutError("Street View canvas did not appear.")
    remaining = wait
    while remaining > 0:
        if control_cb and control_cb():
            raise RuntimeError("Capture stopped by user")
        interval = min(0.2, remaining)
        page.wait_for_timeout(interval * 1000)
        remaining -= interval

    if clean:
        page.evaluate(HIDE_UI_JS)
        page.wait_for_timeout(500)

    for attempt in range(3):
        pose = wait_for_pose(page, control_cb)
        reason = non_google_street_view_reason(page.url)
        if reason:
            raise NonGoogleStreetViewError(page.url, reason)
        if page.evaluate(IS_USER_SUBMITTED_JS) is True:
            raise NonGoogleStreetViewError(page.url, "user-submitted contributor attribution in Maps UI")
        kind = "jpeg" if out.suffix.lower() in (".jpg", ".jpeg") else "png"
        data = page.screenshot(type=kind, **({"quality": 90} if kind == "jpeg" else {}))
        final = page.url
        if resolved_capture_pose(final) != pose:
            if attempt == 2:
                raise TimeoutError("Panorama pose changed during capture. Resume to retry.")
            continue
        reason = non_google_street_view_reason(final)
        if reason:
            raise NonGoogleStreetViewError(final, reason)
        with Image.open(io.BytesIO(data)) as shot:
            actual = screenshot_horizontal_fov(pose["pano_fov"], *shot.size)
        if actual < MIN_CAPTURE_HFOV:
            raise NarrowViewError(f"Maps returned {actual:.2f}° horizontal FOV. Minimum is {MIN_CAPTURE_HFOV:g}°.")
        out.write_bytes(embed_pose(data, pose))
        image = inspect_capture_image(out)
        if image and not image[2]:
            return url, final
        if attempt == 2:
            raise BlackCaptureError(page.url)
        print("  Screenshot is nearly black; waiting for imagery and retrying...")
        for _ in range(15):
            if control_cb and control_cb():
                raise RuntimeError("Capture stopped by user")
            page.wait_for_timeout(200)


def capture(place, heading, pitch, fov, out, clean, size, wait):
    lat, lng, label = parse_place(place)
    print(f"Location: {label}  ({lat:.6f}, {lng:.6f})")
    out = output_path(place, heading, pitch, out)
    with sync_playwright() as p:
        ctx, page = open_browser(p, size)
        url, final = shoot(page, lat, lng, heading, pitch, fov, out, clean, wait)
        print(f"Saved: {out}")
        print(f"Final Google URL: {final}")
        ctx.close()
    return out


def bearing(lat1, lon1, lat2, lon2):
    """Compass bearing in degrees from point 1 to point 2."""
    import math
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dl = math.radians(lon2 - lon1)
    x = math.sin(dl) * math.cos(p2)
    y = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return (math.degrees(math.atan2(x, y)) + 360) % 360


def angle_diff(a, b):
    return abs((a - b + 180) % 360 - 180)


def capture_delay_seconds(delay):
    """Choose a whole number of milliseconds when a delay range is given."""
    if isinstance(delay, tuple):
        return random.randint(round(delay[0] * 1000), round(delay[1] * 1000)) / 1000.0
    return delay


def batch(
    json_path, clean, size, wait, delay, start, limit, out_dir,
    aim=True, aim_tol=8.0,
    progress_cb: Optional[Callable[[int, int, str, Optional[dict]], None]] = None,
    control_cb: Optional[Callable[[], bool]] = None,
    include_indices=None,
    recapture_indices=(),
    workers=1,
    shuffle=False,
):
    """Capture every point in a JSON file (format: {"area":..., "points":[{idx,lat,lon,heading,pitch,fov,...}]})."""
    data = json.loads(Path(json_path).read_text(encoding="utf-8"))
    points = data["points"] if isinstance(data, dict) else data
    points = [
        point for point in points
        if point.get("enabled", True) and point.get("in_capture_limit", True)
        and (include_indices is None or point.get("idx") in include_indices)
    ]
    points = points[start:start + limit] if limit else points[start:]
    if any(pt.get("facade_mid") and not pt.get("manual_orientation") for pt in points):
        if __package__:
            from .capture_planner import frame_facade
        else:
            sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
            from backend.capture_planner import frame_facade
    area = data.get("area", Path(json_path).stem) if isinstance(data, dict) else Path(json_path).stem
    folder = Path(out_dir) if out_dir else CAPTURE_DIR / re.sub(r"[^A-Za-z0-9]+", "_", Path(json_path).stem).strip("_")
    folder.mkdir(parents=True, exist_ok=True)
    manifest = folder / "manifest.csv"
    new_manifest = not manifest.exists() or manifest.stat().st_size == 0
    completed_files = set()
    if manifest.exists():
        with manifest.open(newline="", encoding="utf-8-sig") as old_mf:
            rows = {row["file"]: row for row in csv.DictReader(old_mf)}
        for filename, row in rows.items():
            pose = resolved_capture_pose(row.get("final_url"))
            if (pose and is_google_street_view_url(row.get("final_url"))
                    and matches_image_pose(folder / filename, pose)
                    and (row.get("is_street_view") or "").lower() in ("1", "true", "yes")):
                image = inspect_capture_image(folder / filename)
                if (image and not image[2] and screenshot_horizontal_fov(
                        pose["pano_fov"], *image[:2]) >= MIN_CAPTURE_HFOV):
                    completed_files.add(filename)

    delay_label = f"{delay[0]:g}–{delay[1]:g}" if isinstance(delay, tuple) else f"{delay:g}"
    print(f"{area}: {len(points)} points -> {folder}  (pause {delay_label}s between views)")
    if not 1 <= workers <= 12:
        raise ValueError("Chrome processes must be between 1 and 12.")
    pending = []
    abort = threading.Event()
    publish = threading.RLock()
    finished = 0

    def stopped():
        return abort.is_set() or (control_cb is not None and control_cb())

    def report(message, record=None):
        nonlocal finished
        with publish:
            finished += 1
            if progress_cb:
                progress_cb(finished, len(points), message, record)

    seen = set()
    for pos, pt in enumerate(points, start):
        idx = int(pt.get("idx", pos))
        if idx in seen:
            raise ValueError(f"Duplicate capture index {idx}")
        seen.add(idx)
        bid = pt.get("osm_building_id", "")
        basename = f"{idx:04d}_{bid}" if bid else f"{idx:04d}"
        png = folder / f"{basename}.png"
        out = png if png.is_file() else folder / f"{basename}.jpg"
        saved = out.name in completed_files
        if saved and idx not in recapture_indices:
            report(f"Already captured {out.name}")
        else:
            existing = inspect_capture_image(out)
            pending.append((pt, idx, bid, out, bool(existing and not existing[2])))

    # Plans list cameras building by building. Shuffling spreads a partial run over the whole area.
    if shuffle:
        random.shuffle(pending)
    jobs = Queue()
    for job in pending:
        jobs.put(job)

    count = min(workers, jobs.qsize())
    if not count or stopped():
        return
    with tempfile.TemporaryDirectory(dir=folder) as temporary, manifest.open("a", newline="", encoding="utf-8") as mf:
        w = csv.writer(mf)
        if new_manifest:
            w.writerow(["idx", "file", "lat", "lon", "heading", "pitch", "fov", "osm_building_id",
                        "pano_lat", "pano_lng", "pano_heading", "pano_pitch", "pano_fov",
                        "is_street_view", "final_url", "captured_at"])
            mf.flush()

        def capture_one(page, pt, idx, bid, out, has_good_image):
            staged = Path(temporary) / out.name
            lat, lng = float(pt["lat"]), float(pt.get("lon", pt.get("lng")))
            heading = float(pt.get("heading", 0))
            pitch = float(pt.get("pitch", 0))
            fov = max(MIN_CAPTURE_HFOV, float(pt.get("fov", 90)))
            print(f"idx {idx}: {lat:.6f},{lng:.6f} h={heading:g} p={pitch:g} fov={fov:g}")
            width, height = map(int, size.lower().split("x"))

            black = False
            try:
                _, final = shoot(page, lat, lng, heading, pitch, fov, staged, clean, wait, stopped)
            except BlackCaptureError as exc:
                black, final = True, exc.final_url
            except NonGoogleStreetViewError as exc:
                # Try nearby ~10m road offsets in case a user Photo Sphere sits on a sidewalk beside a Google Street View car pano.
                recovered = False
                final = exc.final_url
                for dlat, dlng in ((0.00009, 0.0), (-0.00009, 0.0), (0.0, 0.00012), (0.0, -0.00012)):
                    if stopped():
                        return
                    try:
                        _, final = shoot(page, lat + dlat, lng + dlng, heading, pitch, fov, staged, clean, wait, stopped)
                        recovered = True
                        break
                    except NonGoogleStreetViewError as retry_exc:
                        final = retry_exc.final_url
                    except BlackCaptureError as retry_exc:
                        black, final = True, retry_exc.final_url
                        recovered = True
                        break
                    except Exception:
                        continue
                if not recovered:
                    print(f"  {exc}")
                    report(f"Skipped non-Google panorama for {bid or idx}: {exc.reason}", {"replacement_failed": True})
                    return
            except Exception as e:
                if page.is_closed() or "has been closed" in str(e):
                    raise RuntimeError("The Street View Chrome window was closed. Completed images are saved; start capture again to resume.") from e
                if stopped():
                    return
                print(f"  Failed: {e}")
                report(f"Capture failed for {bid or idx}: {e}", {"replacement_failed": True})
                return
            pano = resolved_capture_pose(final)
            # Google snaps to the nearest panorama, which can be metres away from
            # the requested point, so the camera may miss the facade. Re-aim at it.
            fm = pt.get("facade_mid")
            if aim and pano and fm and not black and not pt.get("manual_orientation"):
                want = bearing(pano["pano_lat"], pano["pano_lng"], float(fm["lat"]), float(fm["lon"]))
                want_pitch, want_fov = pitch, fov
                if pt.get("building_height_m") and pt.get("facade_width_m"):
                    dlat = math.radians(float(fm["lat"]) - pano["pano_lat"])
                    dlon = math.radians(float(fm["lon"]) - pano["pano_lng"])
                    mean_lat = math.radians((float(fm["lat"]) + pano["pano_lat"]) / 2.0)
                    distance = 6371000.0 * math.hypot(dlat, dlon * math.cos(mean_lat))
                    frame = frame_facade(distance, float(pt["facade_width_m"]), float(pt["building_height_m"]))
                    want_pitch, want_fov = frame["pitch"], frame["fov"]
                observed_fov = screenshot_horizontal_fov(pano["pano_fov"], width, height)
                if (angle_diff(want, pano["pano_heading"]) > aim_tol
                        or abs(want_pitch - pano["pano_pitch"]) > 2
                        or abs(want_fov - observed_fov) > 3):
                    print(f"  Panorama is off the requested point; re-aiming heading {heading:g} -> {want:.1f}")
                    remaining = capture_delay_seconds(delay) if isinstance(delay, tuple) else delay / 2
                    while remaining > 0:
                        if stopped():
                            return
                        interval = min(0.2, remaining)
                        time.sleep(interval)
                        remaining -= interval
                    try:
                        _, final = shoot(page, pano["pano_lat"], pano["pano_lng"], want, want_pitch, want_fov, staged, clean, wait, stopped)
                    except BlackCaptureError as exc:
                        black, final = True, exc.final_url
                    except NonGoogleStreetViewError as exc:
                        print(f"  Re-aim hit non-Google imagery: {exc}")
                        report(f"Skipped non-Google panorama for {out.name}: {exc.reason}", {"replacement_failed": True})
                        return
                    except Exception as e:
                        if stopped():
                            return
                        if page.is_closed() or "has been closed" in str(e):
                            raise RuntimeError("The Street View Chrome window was closed. Completed images are saved; start capture again to resume.") from e
                        report(f"Re-aim failed for {out.name}: {e}", {"replacement_failed": True})
                        return
                    pano = resolved_capture_pose(final)
            street_view = pano is not None and is_google_street_view_url(final)
            if not black and not street_view:
                report(f"Missing panorama pose for {out.name}. Resume to retry.", {"replacement_failed": True})
                return
            if has_good_image and (black or not street_view):
                report(f"Recapture failed for {out.name}. Kept the saved image.", {"replacement_failed": True})
                return
            if not staged.is_file():
                report(f"No image for {out.name}")
                return
            # Publish each replacement and its metadata together. The callback
            # reloads the CSV, so another worker must not append during that read.
            with publish:
                staged.replace(out)
                pv = pano or {}
                w.writerow([idx, out.name, lat, lng, heading, pitch, fov, bid,
                            pv.get("pano_lat"), pv.get("pano_lng"), pv.get("pano_heading"),
                            pv.get("pano_pitch"), pv.get("pano_fov"), street_view,
                            final, datetime.now().isoformat(timespec="seconds")])
                mf.flush()
                report(("Black capture " if black else "Captured ") + out.name, {
                        "idx": idx, "file": out.name, "image_path": str(out),
                        "lat": lat, "lon": lng, "heading": heading, "pitch": pitch, "fov": fov,
                        "osm_building_id": bid,
                        "pano_lat": pv.get("pano_lat"), "pano_lng": pv.get("pano_lng"),
                        "pano_heading": pv.get("pano_heading"), "pano_pitch": pv.get("pano_pitch"),
                        "pano_fov": pv.get("pano_fov"), "is_street_view": street_view,
                        "width": width, "height": height,
                    })

        def worker(number):
            # Playwright's sync API and its browser belong to this thread.
            try:
                with sync_playwright() as p:
                    ctx, page = open_browser(p, size, number)
                    try:
                        first = True
                        while not stopped():
                            try:
                                job = jobs.get_nowait()
                            except Empty:
                                break
                            remaining = 0 if first else capture_delay_seconds(delay)
                            first = False
                            while remaining > 0:
                                if stopped():
                                    return
                                interval = min(.2, remaining)
                                time.sleep(interval)
                                remaining -= interval
                            if not stopped():
                                capture_one(page, *job)
                    finally:
                        ctx.close()
            except Exception:
                abort.set()
                raise

        with ThreadPoolExecutor(max_workers=count, thread_name_prefix="capture") as pool:
            futures = [pool.submit(worker, i) for i in range(count)]
            for future in futures:
                future.result()
    print(f"Done. Images and manifest.csv are in {folder}")


def main():
    ap = argparse.ArgumentParser(description="Save a Google Street View image of a place in Skopje.")
    ap.add_argument("place", nargs="?", help='"lat,lng" or a place name in Skopje')
    ap.add_argument("-H", "--heading", type=float, default=0.0)
    ap.add_argument("-p", "--pitch", type=float, default=0.0)
    ap.add_argument("-f", "--fov", type=float, default=90.0)
    ap.add_argument("-o", "--out", default=None)
    ap.add_argument("--clean", action="store_true", help="hide Google's UI overlays")
    ap.add_argument("--size", default="720x1280")
    ap.add_argument("--wait", type=float, default=6.0, help="seconds to wait for imagery to load")
    ap.add_argument("--login", action="store_true", help="just open Chrome so you can sign in to Google")
    ap.add_argument("--batch", metavar="JSON", help="capture every point in a JSON file")
    ap.add_argument("--delay", type=float, default=8.0, help="batch: seconds to pause between views")
    ap.add_argument("--start", type=int, default=0, help="batch: skip the first N points")
    ap.add_argument("--limit", type=int, default=0, help="batch: only do N points (0 = all)")
    ap.add_argument("--no-aim", action="store_true",
                    help="batch: don't re-aim the camera at facade_mid when Google snaps to a nearby panorama")
    a = ap.parse_args()

    if a.batch:
        batch(a.batch, a.clean, a.size, a.wait, a.delay, a.start, a.limit, a.out, aim=not a.no_aim)
        return

    if a.login:
        PROFILE_DIR.mkdir(parents=True, exist_ok=True)
        with sync_playwright() as p:
            ctx = p.chromium.launch_persistent_context(str(PROFILE_DIR), channel="chrome", headless=False, no_viewport=True)
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.goto("https://accounts.google.com/")
            input("Sign in to Google in the Chrome window, then press Enter here to close it... ")
            ctx.close()
        return

    if a.place is None:  # interactive mode
        while True:
            place = input("\nPlace or lat,lng in Skopje (empty to quit): ").strip()
            if not place:
                return
            heading = float(input("Heading 0-360 [0]: ") or 0)
            pitch = float(input("Pitch -90..90 [0]: ") or 0)
            fov = float(input("FOV 90-129 [105]: ") or 105)
            clean = (input("Hide Google UI? y/N: ").strip().lower() == "y")
            capture(place, heading, pitch, fov, None, clean, a.size, a.wait)

    capture(a.place, a.heading, a.pitch, a.fov, a.out, a.clean, a.size, a.wait)


if __name__ == "__main__":
    sys.exit(main())
