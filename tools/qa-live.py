"""Read-only smoke test for the publicly deployed OSR website and RE:CARE."""
import json, struct, time, xml.etree.ElementTree as ET
from html.parser import HTMLParser
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse
from playwright.sync_api import sync_playwright

BASE="https://osr-korea.github.io/"
UA="OSR-Public-QA/1.0"
EXPECTED={"/","/about/","/greeting/","/history/","/roadmap/","/members/","/members/nodeul-kim/","/fields/","/projects/","/events/","/library/","/communication/","/notices/","/usage/","/sitemap/"}
class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta={}; self.canonical=[]; self.href=[]; self.refs=[]; self.h1=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="h1":self.h1+=1
        if tag=="meta":self.meta[a.get("property") or a.get("name","")]=a.get("content","")
        if tag=="link" and a.get("rel")=="canonical":self.canonical.append(a.get("href",""))
        if tag=="a" and a.get("href"):self.href.append(a["href"])
        if tag in ("img","script","link"):
            u=a.get("src") or a.get("href")
            if u:self.refs.append(u)
def get(url,expected=200):
    for n in range(3):
        try:
            with urlopen(Request(url,headers={"User-Agent":UA}),timeout=20) as r:
                status=r.status; data=r.read(8*1024*1024+1); typ=r.headers.get_content_type()
        except HTTPError as e:
            status=e.code; data=e.read(8*1024*1024+1); typ=e.headers.get_content_type()
        except (URLError,TimeoutError):
            if n==2:raise
            time.sleep(3*(n+1));continue
        if status==expected:
            assert len(data)<=8*1024*1024,"response too large"
            return data,typ
        if n<2 and status in (429,500,502,503,504):
            time.sleep(3*(n+1));continue
        raise AssertionError(f"{url}: HTTP {status}, expected {expected}")
def html(url,expected=200):
    b,t=get(url,expected); assert t=="text/html",(url,t)
    p=Page();p.feed(b.decode("utf-8"));return p,b
robots,_=get(BASE+"robots.txt")
assert "Sitemap: "+BASE+"sitemap.xml" in robots.decode("utf-8")
xml,_=get(BASE+"sitemap.xml")
ns={"s":"http://www.sitemaps.org/schemas/sitemap/0.9"}
locs=[e.text for e in ET.fromstring(xml).findall("s:url/s:loc",ns)]
assert len(locs)==len(set(locs)) and set(locs)=={urljoin(BASE,r) for r in EXPECTED}
refs=set()
for url in sorted(locs):
    p,b=html(url)
    assert p.canonical==[url],(url,"canonical")
    assert p.meta.get("og:url")==url,(url,"OG URL")
    assert p.meta.get("og:image")==BASE+"assets/osr-share-v152.png",(url,"OG image")
    assert p.meta.get("robots")=="index,follow",(url,"robots")
    assert p.h1==1,(url,"H1",p.h1)
    for u in p.href+p.refs:
        if u.startswith(("#","data:","mailto:","tel:","javascript:")):continue
        full=urljoin(url,u).split("#")[0]
        if urlparse(full).netloc==urlparse(BASE).netloc:refs.add(full)
for url in sorted(refs-set(locs)):
    get(url)
image,mime=get(BASE+"assets/osr-share-v152.png")
assert mime=="image/png" and image[:8]==b"\x89PNG\r\n\x1a\n"
assert struct.unpack(">II",image[16:24])==(1200,630)
missing=BASE+"__osr_qa_missing_page_404__/"
p,_=html(missing,404)
assert p.meta.get("robots")=="noindex,follow" and "/" in p.href
p,b=html(BASE+"RECARE/")
assert "RE:CARE" in b.decode("utf-8")
print(json.dumps({"public_sitemap_pages":len(locs),"same_origin_urls":len(refs),"og_png":"1200x630","404":"passed","recare_http":"passed"}))
# Public browser smoke: no form submission, login, storage mutation, or actual user data.
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    for width in (390,768,1440):
        ctx=browser.new_context(viewport={"width":width,"height":900})
        page=ctx.new_page()
        errors=[]
        page.on("pageerror",lambda e:errors.append("JavaScript error"))
        for route in ("/","/events/","/library/","/notices/","/usage/","/sitemap/"):
            res=page.goto(urljoin(BASE,route),wait_until="domcontentloaded",timeout=30000)
            assert res and res.ok,(route,"HTTP")
            page.locator("img").evaluate_all("(xs)=>xs.forEach(x=>x.loading='eager')")
            page.locator("img").evaluate_all("(xs)=>Promise.all(xs.map(x=>x.decode().catch(()=>{})))")
            assert not page.locator("img").evaluate_all("(xs)=>xs.some(x=>!x.naturalWidth)"),(route,"image")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"),(route,width,"overflow")
            assert page.locator("h1").count()==1,(route,"H1")
        res=page.goto(missing,wait_until="domcontentloaded")
        assert res and res.status==404
        page.get_by_role("link",name="홈페이지로 돌아가기").click()
        assert page.url==BASE
        res=page.goto(BASE+"RECARE/",wait_until="domcontentloaded")
        assert res and res.ok and "RE:CARE" in page.title()
        assert not errors,(width,errors)
        ctx.close()
    browser.close()
print("Public Chromium smoke passed at 390, 768 and 1440px; RE:CARE loading only.")
