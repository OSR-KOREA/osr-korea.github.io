"""Run from repo root: pip install playwright; playwright install chromium; python tools/qa-browser.py"""
import http.server, threading, json
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright
class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=http.server.ThreadingHTTPServer(("127.0.0.1",0),Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f"http://127.0.0.1:{server.server_port}"
ns={"s":"http://www.sitemaps.org/schemas/sitemap/0.9"}
root=ET.parse(Path(__file__).resolve().parent.parent/"sitemap.xml")
paths=[]
for loc in root.findall("s:url/s:loc",ns):
    url=urlsplit(loc.text or "")
    if url.scheme!="https" or url.hostname!="osr.co.kr":
        raise ValueError(f"Unexpected sitemap URL: {loc.text}")
    paths.append(url.path or "/")
if not paths: raise ValueError("Empty sitemap")
paths=list(dict.fromkeys(paths+["/404.html"]))
errors=[]
with sync_playwright() as p:
    browser=p.chromium.launch()
    for route in paths:
        for width in (320,390,768,1024,1440):
            page=browser.new_page(viewport={"width":width,"height":900})
            page.on("pageerror",lambda e:errors.append(str(e)))
            res=page.goto(base+route,wait_until="networkidle")
            if not res or res.status!=200: errors.append(f"{route}: status")
            dims=page.evaluate("({w:innerWidth,s:document.documentElement.scrollWidth})")
            if dims["s"]>dims["w"]+1: errors.append(f"{route} {width}: overflow {dims}")
            page.locator("img").evaluate_all("(xs)=>xs.forEach(x=>x.loading='eager')")
            page.locator("img").evaluate_all("(xs)=>Promise.all(xs.map(x=>x.decode().catch(()=>{})))")
            broken=page.locator("img").evaluate_all("(xs)=>xs.filter(x=>x.complete&&!x.naturalWidth).map(x=>x.src)")
            if broken: errors.append(f"{route}: broken images {broken}")
            if width<=980:
                toggle=page.locator(".osr-menu-toggle")
                if toggle.count():
                    toggle.click()
                    if toggle.get_attribute("aria-expanded")!="true": errors.append(f"{route}: menu")
                    page.keyboard.press("Escape")
                    if toggle.get_attribute("aria-expanded")!="false": errors.append(f"{route}: Escape")
            if route=="/":
                order=page.evaluate("document.querySelector('.home-menu').compareDocumentPosition(document.querySelector('.home-feature')) & Node.DOCUMENT_POSITION_FOLLOWING")
                if not order: errors.append(f"{route}: feature order")
            page.close()
    browser.close()
server.shutdown()
print(json.dumps({"checks":len(paths)*5,"errors":errors},ensure_ascii=False,indent=2))
raise SystemExit(bool(errors))
