"""Compare a nonblocking critical-CSS homepage preview to the currently published layout.

This script does not change production HTML. It asserts first-screen visual
parity with full CSS blocked, then full-load visual parity, plus no-JS fallback.
"""
from __future__ import annotations
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
from threading import Thread
import json
import re

from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"
CRITICAL = ROOT / "assets/home-critical.css"
PREVIEW = ROOT / "__home_critical_preview__.html"
ORIGINAL_LINK = '<link rel="stylesheet" href="/assets/home-bundle.css?v=20261206-grid1">'
LOADER = (
    '<style id="osr-home-critical">\n' + CRITICAL.read_text(encoding="utf-8") + '\n</style>'
    '<link rel="preload" as="style" href="/assets/home-bundle.css?v=20261206-grid1" fetchpriority="low">'
    '<link rel="stylesheet" href="/assets/home-bundle.css?v=20261206-grid1" media="print" onload="this.media=\'all\'">'
    '<noscript><link rel="stylesheet" href="/assets/home-bundle.css?v=20261206-grid1"></noscript>'
)
original = INDEX.read_text(encoding="utf-8")
if 'id="osr-home-critical"' in original:
    # Production has been activated. Compare synthetic original at /__preview with live candidate at /.
    if original.count(LOADER) != 1:
        raise SystemExit("Production critical CSS does not exactly match the pinned generated candidate")
    PREVIEW.write_text(original.replace(LOADER, ORIGINAL_LINK), encoding="utf-8")
    BASELINE_PATH = "/__home_critical_preview__.html"
    CANDIDATE_PATH = "/"
else:
    # Before activation, leave production untouched and compare a synthetic candidate.
    if original.count(ORIGINAL_LINK) != 1:
        raise SystemExit("Unexpected current homepage CSS delivery scheme")
    PREVIEW.write_text(original.replace(ORIGINAL_LINK, LOADER), encoding="utf-8")
    BASELINE_PATH = "/"
    CANDIDATE_PATH = "/__home_critical_preview__.html"

class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass

server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(ROOT)))
Thread(target=server.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{server.server_port}"
RESULTS = []

def shot(browser, path, width, height, *, critical_only=False, javascript=True):
    context = browser.new_context(
        viewport={"width": width, "height": height},
        device_scale_factor=1, service_workers="block", java_script_enabled=javascript
    )
    def route_request(route):
        url = route.request.url
        if not url.startswith(BASE + "/"):
            return route.abort()
        if critical_only and re.search(r"/assets/home-bundle\.css(?:\?|$)", url):
            return route.abort()
        return route.continue_()
    context.route("**/*", route_request)
    page = context.new_page()
    try:
        response = page.goto(BASE + path, wait_until="load", timeout=45000)
        if not response or response.status != 200:
            raise AssertionError(f"Unavailable {path}: {response.status if response else None}")
        if javascript:
            page.wait_for_function(
                "() => {const x=document.querySelector('.hero.osr-photo-surface>img');return x?.complete && x.naturalWidth>0}",
                timeout=20000
            )
            if not critical_only and path == CANDIDATE_PATH:
                page.wait_for_function(
                    "() => document.querySelector('link[media=all][onload]')!==null",
                    timeout=15000
                )
        page.evaluate("document.fonts.ready") if javascript else None
        img = Image.open(BytesIO(page.screenshot(type="png"))).convert("RGB")
        info = page.evaluate("""() => {
          const hero = document.querySelector('.hero');
          const menu = document.querySelector('.osr-site-header');
          return {
            menuHeight:Math.round(menu.getBoundingClientRect().height),
            heroHeight:Math.round(hero.getBoundingClientRect().height),
            overflow:document.documentElement.scrollWidth>window.innerWidth+1,
            bundleFetches:performance.getEntriesByType('resource').filter(x=>x.name.includes('/assets/home-bundle.css')).length
          };
        }""") if javascript else {}
        return img, info
    finally:
        context.close()

def compare(a, b, width, label, limit=0.025):
    if a.size != b.size:
        raise AssertionError(f"Screenshot dimensions differ: {label}")
    diff = ImageChops.difference(a, b)
    mean = sum(ImageStat.Stat(diff).mean)/3
    changed = sum(1 for rgb in diff.getdata() if max(rgb)>24) / (a.width*a.height)
    RESULTS.append({"width": width, "case": label, "changed_percent": round(changed*100,3), "mean_absolute_error": round(mean,3)})
    if changed>limit or mean>2.25:
        raise AssertionError(f"Critical CSS visual mismatch {label} at {width}px: {changed*100:.2f}% pixels, MAE {mean:.3f}")

try:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            for width,height in [(320,800),(390,844),(768,900),(1440,900)]:
                baseline, rect0=shot(browser,BASELINE_PATH,width,height)
                critical, rect1=shot(browser,CANDIDATE_PATH,width,height,critical_only=True)
                compare(baseline,critical,width,"critical-css-alone")
                if abs(rect0["menuHeight"]-rect1["menuHeight"])>1 or abs(rect0["heroHeight"]-rect1["heroHeight"])>1:
                    raise AssertionError(f"First fold geometry changed at {width}px: {rect0} vs {rect1}")
                completed, rect2=shot(browser,CANDIDATE_PATH,width,height)
                compare(baseline,completed,width,"deferred-css-loaded",limit=0.002)
                if rect2["overflow"]:
                    raise AssertionError(f"Horizontal overflow with deferred CSS: {width}px")
                if rect2["bundleFetches"] != 1:
                    raise AssertionError(f"Full CSS must be fetched exactly once at {width}px, got {rect2['bundleFetches']}")
            base_noscript,_=shot(browser,BASELINE_PATH,390,844,javascript=False)
            candidate_noscript,_=shot(browser,CANDIDATE_PATH,390,844,javascript=False)
            compare(base_noscript,candidate_noscript,390,"noscript-fallback",limit=0.002)
        finally:
            browser.close()
finally:
    server.shutdown()
    PREVIEW.unlink(missing_ok=True)

print(json.dumps({"status":"PASS","visual_comparison":RESULTS},ensure_ascii=False))
