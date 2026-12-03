"""Read-only public RECARE release verification with isolated synthetic browser sessions."""
import hashlib,json,time
from pathlib import Path
from urllib.request import Request,urlopen
from playwright.sync_api import sync_playwright
BASE="https://osr-korea.github.io/RECARE/"
expected=Path("qa-recare/index.html").read_bytes()
for attempt in range(8):
    with urlopen(Request(BASE,headers={"Cache-Control":"no-cache","User-Agent":"OSR-RECARE-release-QA"}),timeout=25) as r:
        public=r.read(); status=r.status
    if public==expected:break
    time.sleep(10)
assert status==200 and public==expected,"Public response does not match pinned release bytes"
rows=[]; errors=[]
with sync_playwright() as pw:
    b=pw.chromium.launch()
    for width in (320,390,768,1440):
        ctx=b.new_context(viewport={"width":width,"height":900})
        ctx.route("**/*",lambda route:route.continue_() if route.request.method=="GET" and route.request.url.startswith(BASE) else route.abort())
        p=ctx.new_page(); p.on("pageerror",lambda e:errors.append("JavaScript runtime error"))
        response=p.goto(BASE,wait_until="domcontentloaded")
        assert response and response.ok
        assert p.locator(".osr-version").inner_text()=="V1.2.1 · TRAINING"
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        p.locator("#tab-staff").click()
        for key in ("residents","consult","support","reports"):
            # Navigate through the real menu, opening the group if necessary.
            item=p.locator('.side [data-act="staff-nav"][data-val="'+key+'"]')
            item.evaluate("(e)=>{let d=e.closest('details');if(d)d.open=true}")
            item.click()
            dims=p.evaluate("({viewport:innerWidth,document:document.documentElement.scrollWidth,tables:[...document.querySelectorAll('.tablewrap')].map(e=>({width:e.clientWidth,scroll:e.scrollWidth}))})")
            assert dims["document"]<=width+1,(key,width,dims)
            assert p.locator("#app").inner_text().strip()
            rows.append({"width":width,"view":key,"status":"PASS",**dims})
        ctx.close()
    b.close()
assert not errors,errors
summary={"public_http":status,"exact_release_bytes":True,"sha256":hashlib.sha256(public).hexdigest(),"version":"V1.2.1","affected_views_checks":len(rows),"errors":len(errors)}
out=Path("qa-release-results");out.mkdir(exist_ok=True)
(out/"public-release.json").write_text(json.dumps({"summary":summary,"detail":rows},ensure_ascii=False,indent=2),encoding="utf-8")
print("PUBLIC_RECARE_SUMMARY "+json.dumps(summary))
