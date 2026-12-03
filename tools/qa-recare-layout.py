"""Diagnostic only: compare pinned RE:CARE baseline and CSS candidate; never alter deployment."""
import functools,http.server,threading,json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path("qa-recare").resolve()
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Quiet,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start()
BASE=f"http://127.0.0.1:{server.server_port}/"
CSS="""@media(max-width:700px){.layout{grid-template-columns:minmax(0,1fr)}.layout>*{min-width:0;max-width:100%}.card,.formgrid>*,.tablewrap{min-width:0;max-width:100%}.tablewrap{overflow-x:auto}}"""
out=Path("qa-layout-results");out.mkdir(exist_ok=True)
rows=[]
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    for width in (320,390,768,1440):
        ctx=browser.new_context(viewport={"width":width,"height":900})
        ctx.route("**/*",lambda r:r.continue_() if r.request.url.startswith(BASE) else r.abort())
        page=ctx.new_page();errs=[];page.on("pageerror",lambda e:errs.append(str(e)))
        page.goto(BASE,wait_until="domcontentloaded");page.locator("#tab-staff").click()
        keys=page.evaluate("V12GROUPS.flatMap(x=>x[1])")
        for variant in ("baseline","candidate"):
            if variant=="candidate":page.add_style_tag(content=CSS)
            for key in keys:
                try:
                    page.evaluate("(k)=>staffNav(k)",key)
                    d=page.evaluate("""()=>({viewport:innerWidth,document:document.documentElement.scrollWidth,main:document.querySelector('.layout>div')?.getBoundingClientRect().width||null,table_wrappers:[...document.querySelectorAll('.tablewrap')].map(e=>({width:Math.round(e.getBoundingClientRect().width),scroll:e.scrollWidth})),offenders:[...document.querySelectorAll('body *')].filter(e=>!e.closest('.tablewrap')&&e.getBoundingClientRect().width>0&&e.getBoundingClientRect().right>innerWidth+1).slice(0,6).map(e=>({tag:e.tagName,cls:typeof e.className==='string'?e.className:'',right:Math.round(e.getBoundingClientRect().right)}))})""")
                    status="PASS" if d["document"]<=width+1 and page.locator("#app").inner_text().strip() else "FAIL"
                    rows.append(dict(width=width,variant=variant,view=key,status=status,**d))
                except Exception as e:rows.append(dict(width=width,variant=variant,view=key,status="ERROR",detail=str(e)[:300]))
        ctx.close()
    browser.close()
server.shutdown()
summary={}
for variant in ("baseline","candidate"):
    rs=[r for r in rows if r["variant"]==variant]
    summary[variant]={"total":len(rs),"pass":sum(r["status"]=="PASS" for r in rs),"fail":sum(r["status"]!="PASS" for r in rs)}
failures=[r for r in rows if r["status"]!="PASS"]
print("LAYOUT_SUMMARY "+json.dumps(summary,ensure_ascii=False))
print("LAYOUT_FAILURES "+json.dumps(failures,ensure_ascii=False))
(out/"layout.json").write_text(json.dumps({"candidate_css":CSS,"summary":summary,"detail":rows},ensure_ascii=False,indent=2),encoding="utf-8")
raise SystemExit(bool(summary["baseline"]["fail"] or summary["candidate"]["fail"]))
