"""Public-site WCAG automated audit and controlled browser lab measurements."""
import json, os, statistics, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
BASE="https://osr-korea.github.io"
ROUTES=["/","/about/","/greeting/","/history/","/roadmap/","/members/","/members/nodeul-kim/","/fields/","/projects/","/events/","/library/","/communication/","/notices/","/usage/","/sitemap/","/404.html"]
OUT=Path("qa-deep-results"); OUT.mkdir(exist_ok=True)
def report(name,result):
    (OUT/(name+".json")).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False))
def check_accessibility(browser):
    axe=os.environ["AXE_PATH"]; results=[]
    for width in (390,1440):
        ctx=browser.new_context(viewport={"width":width,"height":900})
        page=ctx.new_page()
        for path in ROUTES:
            page.goto(BASE+path,wait_until="networkidle",timeout=45000)
            page.add_script_tag(path=axe)
            def audit(state):
                result=page.evaluate("""async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})""")
                results.append({"path":path,"width":width,"state":state,"passed_rules":len(result["passes"]),"incomplete_rules":[x["id"] for x in result["incomplete"]],"violations":[{"id":v["id"],"impact":v["impact"],"nodes":len(v["nodes"]),"targets":[n["target"] for n in v["nodes"]]} for v in result["violations"]]})
            audit("initial")
            if width==390 and path=="/":
                page.locator(".osr-menu-toggle").click()
                audit("menu-open")
                page.keyboard.press("Escape")
        ctx.close()
    from collections import Counter
    totals=Counter(); impacts=Counter()
    for row in results:
        for v in row["violations"]: totals[v["id"]]+=v["nodes"]; impacts[v["impact"]]+=v["nodes"]
    summary={"audits":len(results),"affected_audits":sum(bool(r["violations"]) for r in results),"rule_node_occurrences":dict(totals),"impact_occurrences":dict(impacts),"incomplete_audits":sum(bool(r["incomplete_rules"]) for r in results)}
    report("accessibility",{"summary":summary,"detail":results})
    print("ACCESSIBILITY_SUMMARY "+json.dumps(summary))
    return bool(totals)
def performance(browser):
    data=[]
    init="""()=>{window.__osrVitals={lcp:0,cls:0,longTasks:0,tbt:0};let w=window.__osrVitals;for(const [type,cb] of [['largest-contentful-paint',es=>{for(const e of es)w.lcp=e.startTime}],['layout-shift',es=>{for(const e of es)if(!e.hadRecentInput)w.cls+=e.value}],['longtask',es=>{for(const e of es){w.longTasks++;w.tbt+=Math.max(0,e.duration-50)}}]]){try{new PerformanceObserver(l=>cb(l.getEntries())).observe({type,buffered:true})}catch{}}}"""
    for path in ("/","/members/nodeul-kim/","/library/","/events/","/notices/"):
        for rep in range(3 if path=="/" else 1):
            ctx=browser.new_context(viewport={"width":390,"height":844},device_scale_factor=1,is_mobile=True,has_touch=True)
            page=ctx.new_page(); cdp=ctx.new_cdp_session(page)
            cdp.send("Network.enable"); cdp.send("Network.setCacheDisabled",{"cacheDisabled":True})
            cdp.send("Network.emulateNetworkConditions",{"offline":False,"latency":150,"downloadThroughput":200000,"uploadThroughput":93750})
            cdp.send("Emulation.setCPUThrottlingRate",{"rate":4})
            page.add_init_script("("+init+")()")
            response=page.goto(BASE+path,wait_until="load",timeout=60000)
            assert response and response.ok,(path,"HTTP")
            page.wait_for_timeout(2500)
            result=page.evaluate("""()=>{let n=performance.getEntriesByType('navigation')[0],r=performance.getEntriesByType('resource'),p=performance.getEntriesByName('first-contentful-paint')[0];return {ttfb_ms:Math.round(n.responseStart),fcp_ms:p?Math.round(p.startTime):null,lcp_ms:window.__osrVitals.lcp?Math.round(window.__osrVitals.lcp):null,cls_observed:+window.__osrVitals.cls.toFixed(4),load_ms:Math.round(n.loadEventEnd),long_task_excess_ms:Math.round(window.__osrVitals.tbt),requests:r.length+1,transfer_bytes:n.transferSize+r.reduce((s,x)=>s+x.transferSize,0)}}""")
            result.update(path=path,repeat=rep+1);data.append(result);ctx.close()
    keys=["ttfb_ms","fcp_ms","lcp_ms","cls_observed","load_ms","long_task_excess_ms","requests","transfer_bytes"]
    summary=[]
    for path in dict.fromkeys(r["path"] for r in data):
        rows=[r for r in data if r["path"]==path]
        summary.append({"path":path,"runs":len(rows),**{k:statistics.median([r[k] for r in rows if r[k] is not None]) if any(r[k] is not None for r in rows) else None for k in keys}})
    report("performance",{"conditions":"Chromium lab: 390x844, 4x CPU, 150ms latency, 1.6Mbps download, cold cache, 2.5s post-load observation. CLS observed sum; long-task excess is not Lighthouse TBT. No field INP.","summary":summary,"samples":data})
    print("PERFORMANCE_SUMMARY "+json.dumps(summary))
    return False
if __name__=="__main__":
    with sync_playwright() as p:
        b=p.chromium.launch()
        failed=check_accessibility(b) if sys.argv[1]=="a11y" else performance(b)
        b.close()
    raise SystemExit(failed)
