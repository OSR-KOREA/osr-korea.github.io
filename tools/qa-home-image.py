"""Check responsive hero srcset/preload selection in real isolated Chromium."""
from __future__ import annotations
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "index.html"
IMG_NAMES = ("geumgang-sejonbong-960.webp", "geumgang-sejonbong-1280.webp", "geumgang-sejonbong.webp")
with_source = SOURCE.read_text(encoding="utf-8")
assert 'imagesrcset=' in with_source and 'imagesizes="100vw"' in with_source
assert 'srcset=' in with_source and 'sizes="100vw"' in with_source
for name in IMG_NAMES:
    assert name in with_source, name
    binary = (ROOT / "assets/photos" / name).read_bytes()
    assert binary[:4] == b"RIFF" and binary[8:12] == b"WEBP", name

class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass

server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(ROOT)))
Thread(target=server.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{server.server_port}"
cases = [
    ("mobile-2x", 390, 2, "geumgang-sejonbong-960.webp"),
    ("mobile-3x", 390, 3, "geumgang-sejonbong-1280.webp"),
    ("tablet-2x", 768, 2, "geumgang-sejonbong.webp"),
    ("desktop-1x", 1440, 1, "geumgang-sejonbong.webp"),
]
results = []
try:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            for name, width, dpr, expected in cases:
                context = browser.new_context(viewport={"width": width, "height": 844}, device_scale_factor=dpr, is_mobile=width<1000, has_touch=width<1000, service_workers="block")
                context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(BASE+"/") else route.abort())
                page = context.new_page()
                resp = page.goto(BASE + "/", wait_until="load", timeout=45000)
                assert resp and resp.status == 200
                page.wait_for_function("() => {const img=document.querySelector('.hero.osr-photo-surface > img.osr-design-image'); return img && img.complete && img.naturalWidth>0}", timeout=20000)
                result = page.evaluate("""() => {
                  const image = document.querySelector('.hero.osr-photo-surface > img.osr-design-image');
                  const preload = document.querySelector('link[rel="preload"][as="image"][imagesrcset]');
                  const requests = performance.getEntriesByType('resource').filter(x=>/geumgang-sejonbong(?:-960|-1280)?\\.webp/.test(x.name)).map(x=>new URL(x.name).pathname);
                  return {
                    selected: new URL(image.currentSrc).pathname.split('/').pop(),
                    naturalWidth: image.naturalWidth,
                    dpr: devicePixelRatio,
                    preloadMatches: Boolean(preload && preload.getAttribute('imagesrcset')===image.getAttribute('srcset') && preload.getAttribute('imagesizes')===image.getAttribute('sizes')),
                    fetched: requests,
                    overflow: document.documentElement.scrollWidth > innerWidth + 1
                  };
                }""")
                assert result["selected"] == expected, f"{name}: selected {result['selected']}, expected {expected}"
                assert result["preloadMatches"], f"{name}: preload/srcset mismatch"
                assert not result["overflow"], f"{name}: horizontal overflow"
                assert len(result["fetched"]) == 1, f"{name}: duplicate or missing hero image fetches: {result['fetched']}"
                results.append({"scenario": name, **result})
                context.close()
        finally:
            browser.close()
finally:
    server.shutdown()
print(json.dumps({"status":"PASS", "cases":results},ensure_ascii=False))
