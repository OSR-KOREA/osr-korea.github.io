from pathlib import Path
from urllib.parse import urlparse, unquote
from html.parser import HTMLParser
from xml.etree import ElementTree as ET
import http.server, functools, socketserver, threading, json, re, sys
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parent.parent
ROUTES=["/","/about/","/greeting/","/history/","/roadmap/","/members/","/members/nodeul-kim/","/fields/","/projects/","/events/","/library/","/communication/","/notices/"]
class Page(HTMLParser):
    def __init__(self): super().__init__(); self.refs=[]; self.ids=[]; self.og=[]; self.imgs=[]; self.h1=0; self.footer=0
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag=="h1":self.h1+=1
        if tag=="footer" and "osr-footer-v152" in a.get("class","").split():self.footer+=1
        if "id" in a:self.ids.append(a["id"])
        if tag in ("a","link","script","img"):
            u=a.get("href") or a.get("src")
            if u:self.refs.append((tag,u))
        if tag=="meta" and a.get("property")=="og:image":self.og.append(a.get("content",""))
        if tag=="img":self.imgs.append(a)
errors=[]
ns={"s":"http://www.sitemaps.org/schemas/sitemap/0.9"}
sitemap=ET.parse(ROOT/"sitemap.xml")
STATIC_ROUTES=list(dict.fromkeys([urlparse(loc.text).path or "/" for loc in sitemap.findall("s:url/s:loc",ns)]+["/404.html"]))
for r in STATIC_ROUTES:
    p=ROOT/"404.html" if r=="/404.html" else ROOT/r.strip("/")/"index.html"
    a=Page();a.feed(p.read_text(encoding="utf-8"))
    if a.h1!=1:errors.append(f"{r} expected one H1, found {a.h1}")
    if a.footer!=1:errors.append(f"{r} expected common footer")
    if len(a.ids)!=len(set(a.ids)):errors.append(f"{r} duplicate IDs")
    if len(a.og)!=1:errors.append(f"{r} missing OG image")
    for im in a.imgs:
        if "alt" not in im:errors.append(f"{r} image missing alt")
    for tag,u in a.refs+[("og:image",v) for v in a.og]:
        if u.startswith(("data:","mailto:","tel:","javascript:")):continue
        parsed=urlparse(u)
        if parsed.netloc and parsed.netloc.lower() not in ("osr-korea.github.io","osr.co.kr","www.osr.co.kr"):continue
        if parsed.path.startswith("/RECARE/") or parsed.path=="RECARE/":continue
        target=(ROOT/unquote(parsed.path.lstrip("/"))) if parsed.path.startswith("/") else (p.parent/unquote(parsed.path))
        if not parsed.path:target=p
        if target.is_dir():target=target/"index.html"
        if not target.is_file():errors.append(f"{r}: missing {u}");continue
        if parsed.fragment and target.suffix==".html":
            t=Page();t.feed(target.read_text(encoding="utf-8"))
            if parsed.fragment not in t.ids:errors.append(f"{r}: missing anchor {u}")
assert not errors,"\n".join(errors)
print("Static checks passed for",len(STATIC_ROUTES),"pages")
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT))
srv=socketserver.ThreadingTCPServer(("127.0.0.1",0),handler)
threading.Thread(target=srv.serve_forever,daemon=True).start()
base="http://127.0.0.1:"+str(srv.server_address[1])
out=ROOT/"qa-screenshots";out.mkdir(exist_ok=True)
with sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True)
    for w in (320,390,768,1024,1440):
        page=browser.new_page(viewport={"width":w,"height":900})
        js_errors=[]
        page.on("pageerror",lambda e:js_errors.append(str(e)))
        for r in ROUTES:
            res=page.goto(base+r,wait_until="networkidle")
            assert res and res.ok,(w,r,"HTTP")
            # Eagerly load lazy images in the isolated test.
            page.locator("img").evaluate_all("(imgs)=>imgs.forEach(i=>i.loading='eager')")
            page.wait_for_function("Array.from(document.images).every(i=>i.complete)")
            bad=page.locator("img").evaluate_all("(imgs)=>imgs.filter(i=>!i.naturalWidth).map(i=>i.src)")
            assert not bad,(w,r,bad)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"),(w,r,"overflow")
            assert page.locator('#osr-site-menu [aria-current="page"]').count()==1,(w,r,"active menu")
            if w<=980:
                nav=page.locator("#osr-site-menu")
                toggle=page.locator(".osr-menu-toggle")
                assert not nav.is_visible(),(w,r,"menu default")
                toggle.click()
                assert nav.is_visible()
                group=nav.locator("details").last
                group.locator("summary").click()
                assert group.locator('a[href="/notices/"]').is_visible()
                page.keyboard.press("Escape")
                assert not group.evaluate("e=>e.open")
                page.keyboard.press("Escape")
                assert not nav.is_visible()
            if r in ("/","/members/nodeul-kim/","/notices/") and w in (390,768,1440):
                page.screenshot(path=str(out/(str(w)+"-"+(r.strip("/").replace("/","-") or "home")+".png")),full_page=True)
        assert not js_errors,js_errors
        page.close()
        print("Responsive checks passed:",w)
    page=browser.new_page(viewport={"width":390,"height":844})
    page.goto(base+"/notices/",wait_until="networkidle")
    assert "전체 0건" in page.locator("#notice-count").inner_text()
    # Test fixture only, not stored in the public data file.
    fixture=[{"id":"qa-test","title":"검증용 공지","category":"테스트","date":"2026-01-01","body":"검색 검증 문장","status":"published"},{"id":"qa-draft","title":"비공개 초안","category":"테스트","date":"2026-01-01","body":"표시 금지","status":"draft"}]
    page.route("**/notices/notices.json",lambda route:route.fulfill(status=200,content_type="application/json",body=json.dumps(fixture,ensure_ascii=False)))
    page.goto(base+"/notices/?id=qa-test",wait_until="networkidle")
    assert "전체 1건" in page.locator("#notice-count").inner_text()
    assert page.locator("#notice-qa-test").evaluate("e=>e.open")
    assert page.locator("#notice-qa-draft").count()==0
    page.locator("#notice-query").fill("없는 검색어")
    assert "검색 결과 0건" in page.locator("#notice-count").inner_text()
    page.locator("#notice-reset").click()
    assert "검색 결과 1건" in page.locator("#notice-count").inner_text()
    page.goto(base+"/communication/",wait_until="networkidle")
    page.locator("#fb-text").fill("QA 가상 의견")
    page.locator("#osr-feedback-form button[type=submit]").click()
    assert "QA 가상 의견" in page.locator("#fb-result").input_value()
    event_fixture=[
        {"id":"qa-event","title":"검증용 행사","date":"2026-01-01","category":"모의훈련","summary":"가상 기록","photos":[None,{"src":"javascript:alert(1)"}],"links":[None,{"href":"javascript:alert(1)"}]},
        {"id":"qa-invalid","title":"잘못된 날짜","date":"2026-02-31"},
        {"id":"education-record-qa","title":"비공개 검증 기록","date":"2026-01-01"},
        {"id":"qa-reference","title":"비공개 참고 기록","date":"2026-01-01","source_name":"제공 교육·활동 기록"},
        {"id":"qa-event","title":"중복 행사","date":"2026-01-02"}
    ]
    page.route(lambda url: urlparse(url).path=="/events/events-data.js",lambda route:route.fulfill(status=200,content_type="application/javascript",body="window.OSR_EVENTS="+json.dumps(event_fixture,ensure_ascii=False)+";"))
    page.goto(base+"/events/",wait_until="networkidle")
    assert "전체 1건" in page.locator("#count").inner_text()
    assert page.locator("details.event").count()==1
    page.locator("#query").fill("없는 검색어")
    assert "검색 결과 0건" in page.locator("#count").inner_text()
    print("Event data validation and filter checks passed; fixture only.")
    browser.close()
srv.shutdown()
print("Notice and feedback functional checks passed; no real data submitted.")
