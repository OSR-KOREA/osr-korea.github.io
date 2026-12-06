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
            if route=="/events/":
                records=page.locator("#education-records .education-record")
                if records.count()!=8 or records.locator(".education-record-body li").count()!=24:
                    errors.append(f"{route} {width}: education archive count mismatch")
                if records.evaluate_all("(items)=>items.map(el=>el.id)")!=[f"education-{year}" for year in range(2026,2018,-1)]:
                    errors.append(f"{route} {width}: education archive order mismatch")
                if "연구소의 단독 주최·주관 실적을 의미하지 않습니다" not in page.locator("#education-records").inner_text():
                    errors.append(f"{route} {width}: missing attribution qualification")
                if page.evaluate("(window.OSR_EVENTS||[]).filter(x=>x.id.startsWith('education-record-')).length")!=24:
                    errors.append(f"{route} {width}: searchable event records mismatch")
                page.locator("#year").select_option("2026")
                if page.locator("#list .event").count()!=3:
                    errors.append(f"{route} {width}: 2026 archive filter mismatch")
                page.locator("#year").select_option("")
                first=records.first
                if first.get_attribute("open") is None:
                    errors.append(f"{route} {width}: latest year should be open")
                last=records.last
                last.locator("summary").click()
                if last.get_attribute("open") is None or not last.locator(".education-record-body").is_visible():
                    errors.append(f"{route} {width}: archive expansion failed")
            if route=="/history/":
                links=page.locator("#education-timeline a").evaluate_all("(items)=>items.map(el=>el.getAttribute('href'))")
                if links!=[f"/events/#education-{year}" for year in range(2019,2027)]:
                    errors.append(f"{route} {width}: education timeline links mismatch")
            if route=="/members/jo/":
                for section,count in (("career",20),("qualifications",24),("publications",2),("honors",8)):
                    if page.locator("#"+section+" .expert-records li").count()!=count:
                        errors.append(f"{route} {width}: incorrect profile records {section}")
                if page.locator("#activities .portal-card").count()!=6:
                    errors.append(f"{route} {width}: incomplete expedition records")
            if route=="/partners/":
                cards=page.locator(".network-core-card")
                names=cards.locator(".network-core-top > h3.network-core-name")
                expected=["라이프라인 코리아","더프라미스","터치포굿","원피크","플레이아웃사이드교육협동조합","홀릭스터디카페 구로점","국립등산학교","서울특별시산악연맹","산울림청소년센터"]
                if names.all_text_contents()!=expected or cards.count()!=9:
                    errors.append(f"{route} {width}: Korean partner names or order changed")
                if page.locator(".network-core-en, .network-core-body h3").count():
                    errors.append(f"{route} {width}: legacy or duplicate partner title")
                for name in names.all():
                    layout=name.evaluate("""el=>{const r=el.getBoundingClientRect(),p=el.parentElement.getBoundingClientRect();return {fits:r.left>=p.left&&r.right<=p.right+1&&r.top>=p.top&&r.bottom<=p.bottom+1,white:getComputedStyle(el).color==='rgb(255, 255, 255)',overflow:el.scrollWidth>el.clientWidth+1}}""")
                    if not layout["fits"] or not layout["white"] or layout["overflow"]:
                        errors.append(f"{route} {width}: partner heading layout {name.text_content()}")
            if route=="/":
                # Equal-width navigation is a separate contract from page overflow.
                # Check card geometry rather than merely counting grid tracks.
                layout=page.locator(".home-menu-card").evaluate_all("""cards => cards.map(card => {
                    const r=card.getBoundingClientRect();
                    const arrow=card.querySelector(".arr").getBoundingClientRect();
                    return {x:r.x,y:r.y,w:r.width,h:r.height,right:r.right,arrowRight:arrow.right};
                })""")
                cols=3 if width>980 else 2 if width>640 else 1
                if len(layout)!=9:
                    errors.append(f"/ {width}: expected 9 menu cards, got {len(layout)}")
                else:
                    if max(r["w"] for r in layout)-min(r["w"] for r in layout)>1:
                        errors.append(f"/ {width}: unequal menu column widths")
                    for start in range(0,len(layout),cols):
                        row=layout[start:start+cols]
                        if max(r["y"] for r in row)-min(r["y"] for r in row)>1:
                            errors.append(f"/ {width}: menu row misaligned {start}")
                        if start and row[0]["y"]<=layout[start-cols]["y"]+1:
                            errors.append(f"/ {width}: unexpected menu row position {start}")
                        for j,card in enumerate(row):
                            if abs(card["x"]-layout[j]["x"])>1:
                                errors.append(f"/ {width}: menu column misaligned {start+j}")
                            if card["arrowRight"]>card["right"]+1:
                                errors.append(f"/ {width}: arrow outside menu card {start+j}")
                order=page.evaluate("document.querySelector('.home-menu').compareDocumentPosition(document.querySelector('.home-feature')) & Node.DOCUMENT_POSITION_FOLLOWING")
                if not order: errors.append(f"{route}: feature order")
            page.close()
    browser.close()
server.shutdown()
print(json.dumps({"checks":len(paths)*5,"errors":errors},ensure_ascii=False,indent=2))
raise SystemExit(bool(errors))
