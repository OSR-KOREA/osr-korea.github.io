"""Run from repo root: pip install playwright; playwright install chromium; python tools/qa-browser.py"""
import http.server, threading, json, runpy, re
from copy import deepcopy
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright
# Fail before browser launch if the public data and static display disagree.
runpy.run_path(str(Path(__file__).with_name('qa-activity-data.py')))['check_repository']()
# Validate the numeric refresh tool in preview mode, including isolated mutation tests.
import subprocess, sys
subprocess.run([sys.executable, str(Path(__file__).with_name("refresh-activity-pages.py"))], check=True)
subprocess.run([sys.executable, str(Path(__file__).with_name("review-activity-changes.py")), "--self-test"], check=True)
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
            if route in ("/","/history/","/events/"):
                chart=page.locator(".osr-action-chart")
                if chart.count()!=1:
                    errors.append(f"{route} {width}: missing activity action graph")
                else:
                    labels=chart.locator(".osr-action-controls>label").evaluate_all("(xs)=>xs.map(x=>{const r=x.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,right:r.right}})")
                    if len(labels)!=4 or any(x["w"]<=0 or x["h"]<44 or x["right"]>width+1 for x in labels):
                        errors.append(f"{route} {width}: graph control bounds")
                    else:
                        groups=4 if width>700 else 2
                        for i in range(0,4,groups):
                            row=labels[i:i+groups]
                            if any(abs(x["y"]-row[0]["y"])>2 for x in row) or any(row[j]["x"]>=row[j+1]["x"] for j in range(len(row)-1)):
                                errors.append(f"{route} {width}: graph controls not horizontal")
                        if width<=700 and labels[2]["y"]<=labels[0]["y"]:
                            errors.append(f"{route} {width}: graph controls second row missing")
                    if route=="/" and not page.evaluate("Boolean(document.querySelector('.home-menu').compareDocumentPosition(document.querySelector('.osr-action-home')) & Node.DOCUMENT_POSITION_FOLLOWING)"):
                        errors.append(f"{route} {width}: main menu must precede activity chart")
                    if route=="/events/" and chart.locator("h2").inner_text()!="실적 현황":
                        errors.append(f"{route} {width}: activity heading mismatch")
                    source=json.loads(Path("events/activity-records.json").read_text(encoding="utf-8"))["records"]
                    years=sorted({r['year'] for r in source})
                    for metric in ("people","count"):
                        chart.locator(f"input[value='{metric}']").check()
                        panel=chart.locator(f"[data-series='{metric}']")
                        bars=panel.locator("a.osr-action-year")
                        maximum=int(re.search(r"0~([\d,]+)",panel.locator(".osr-action-scale").inner_text())[1].replace(",",""))
                        expected=[sum((r["people"] or 0) if metric=="people" else 1 for r in source if r["year"]==y) for y in years]
                        if not panel.is_visible() or bars.count()!=len(years):
                            errors.append(f"{route} {width}: metric switch failed {metric}")
                        else:
                            for i,bar in enumerate(bars.all()):
                                info=bar.evaluate("""el=>{const t=el.querySelector('.osr-action-track').getBoundingClientRect(),f=el.querySelector('.osr-action-fill').getBoundingClientRect();return {value:Number(el.dataset.value),ratio:innerWidth<=700||el.closest('.osr-action-bars-extended')?f.width/t.width:f.height/t.height,href:el.getAttribute('href')}}""")
                                if info["value"]!=expected[i] or abs(info["ratio"]-expected[i]/maximum)>0.006 or info["href"]!=f"/events/?year={years[i]}#activity-posts":
                                    errors.append(f"{route} {width}: chart data/geometry/link mismatch {metric} {i}")
                    for metric in ("people","count"):
                        chart.locator(f"input[value='theme-{metric}']").check()
                        panel=chart.locator(f"[data-series='theme-{metric}']")
                        payload=json.loads(Path("events/activity-records.json").read_text(encoding="utf-8"))
                        topics=[t["id"] for t in payload["themes"]]
                        expected=[sum((r["people"] or 0) if metric=="people" else 1 for r in source if r["theme"]==t) for t in topics]
                        maximum=int(panel.get_attribute("data-maximum"))
                        bars=panel.locator("a.osr-topic-link")
                        if not panel.is_visible() or bars.count()!=len(topics) or sum(expected)!=(sum(r["people"] or 0 for r in source) if metric=="people" else len(source)):
                            errors.append(f"{route} {width}: topic chart coverage {metric}")
                        else:
                            for i,bar in enumerate(bars.all()):
                                info=bar.evaluate("""el=>{const t=el.querySelector('.osr-topic-track').getBoundingClientRect(),f=el.querySelector('.osr-topic-fill').getBoundingClientRect();return {value:Number(el.dataset.value),ratio:f.width/t.width,href:el.getAttribute('href'),theme:el.dataset.theme}}""")
                                if info["theme"]!=topics[i] or info["value"]!=expected[i] or abs(info["ratio"]-expected[i]/maximum)>0.008 or info["href"]!=f"/events/?year=all&theme={topics[i]}#activity-posts":
                                    errors.append(f"{route} {width}: topic chart data/geometry/link mismatch {metric} {i}")
                    chart.locator("input[value='people']").check()
                    if page.evaluate("document.documentElement.scrollWidth>innerWidth+1"):
                        errors.append(f"{route} {width}: graph overflow")
            if route=="/events/":
                bars=page.locator(".activity-bars li")
                expected=[977,590,1425,2413,4041,2340,3764,2637]
                if bars.count()!=8 or bars.evaluate_all("(xs)=>xs.map(x=>Number(x.dataset.value))")!=expected:
                    errors.append(f"{route} {width}: annual chart values mismatch")
                for i,bar in enumerate(bars.all()):
                    layout=bar.evaluate("""el=>{const track=el.querySelector('.activity-track'),fill=el.querySelector('.activity-bar'),value=el.querySelector('.activity-value');return {ratio:fill.getBoundingClientRect().width/track.getBoundingClientRect().width,text:value.textContent,visible:value.getBoundingClientRect().right<=innerWidth}}""")
                    if i>=len(expected) or abs(layout["ratio"]-expected[i]/4500)>0.005 or layout["text"]!=f"{expected[i]:,}" or not layout["visible"]:
                        errors.append(f"{route} {width}: incorrect chart geometry {i}")
                if page.locator(".activity-theme").count()!=len(years) or page.locator("#public-activity .activity-source-card").count()!=5:
                    errors.append(f"{route} {width}: public/annual section count")
                if "연구소의 단독 주최·주관 실적을 의미하지 않습니다" not in page.locator("#education-records").inner_text():
                    errors.append(f"{route} {width}: missing attribution qualification")
                latest_count=sum(r["year"]==years[-1] for r in source)
                if page.locator("#activity-register-body tr").count()!=min(25,latest_count) or f"검색 결과 {latest_count:,}개" not in page.locator("#activity-register-status").inner_text():
                    errors.append(f"{route} {width}: latest register default mismatch")
                page.locator("#activity-year-filter").select_option("2019")
                first_rows=[r for r in source if r["year"]==2019]
                if page.locator("#activity-register-body tr").count()!=min(25,len(first_rows)) or f"{sum(r['people'] or 0 for r in first_rows):,}명" not in page.locator("#activity-result-people").inner_text():
                    errors.append(f"{route} {width}: 2019 register count or total mismatch")
                page.locator("#activity-year-filter").select_option("all")
                if f"검색 결과 {len(source):,}개" not in page.locator("#activity-register-status").inner_text() or f"{sum(r['people'] or 0 for r in source):,}명" not in page.locator("#activity-result-people").inner_text():
                    errors.append(f"{route} {width}: all-year register totals mismatch")
                page.locator("#activity-next").click()
                if not page.locator("#activity-page-info").inner_text().startswith("2 /"):
                    errors.append(f"{route} {width}: activity pagination failure")
                page.locator("#activity-query-filter").fill("없는검색어XYZ")
                if "검색 결과 0개" not in page.locator("#activity-register-status").inner_text():
                    errors.append(f"{route} {width}: activity keyword filter failure")
                if page.evaluate("document.documentElement.scrollWidth>innerWidth+1"):
                    errors.append(f"{route} {width}: activity table overflow")
                if page.evaluate("(window.OSR_EVENTS||[]).some(x=>String(x.id).startsWith('education-record-')||x.source_name==='제공 교육·활동 기록')"):
                    errors.append(f"{route} {width}: nonpublic record in public JS")
                if page.locator(".education-record-body, .education-record-date").count():
                    errors.append(f"{route} {width}: nonpublic detailed archive")
                if not page.evaluate("document.querySelector('#education-records').compareDocumentPosition(document.querySelector('#public-activity')) & Node.DOCUMENT_POSITION_FOLLOWING"):
                    errors.append(f"{route} {width}: dashboard must precede public activities")
            photo_expectations={"/": ["disaster-classroom","instructor-seminar"],"/fields/outdoor/":["summit-yarigatake"],"/fields/disaster/":["disaster-classroom"],"/fields/education/":["instructor-seminar"],"/history/":["summit-yarigatake"]}
            if route in photo_expectations:
                for photo in photo_expectations[route]:
                    images=page.locator(f".osr-field-photo img[src='/assets/photos/{photo}.webp']")
                    if images.count()!=1:
                        errors.append(f"{route} {width}: missing field photo {photo}")
                    else:
                        images.first.scroll_into_view_if_needed()
                        if not images.first.evaluate("(img)=>img.complete && img.naturalWidth>0"):
                            page.wait_for_function("(src)=>{const img=document.querySelector('img[src=\\\"'+src+'\\\"]');return img&&img.complete&&img.naturalWidth>0}",arg=f"/assets/photos/{photo}.webp")
                if route=="/" and page.locator(".hero img").get_attribute("src")!="/assets/photos/geumgang-sejonbong.webp":
                    errors.append(f"{route} {width}: original Sejonbong hero changed")
            if route=="/history/":
                links=page.locator("#education-timeline [data-education-year] a").evaluate_all("(items)=>items.map(el=>el.getAttribute('href'))")
                if links!=[f"/events/?year={year}#activity-posts" for year in years] or page.locator("#education-timeline .osr-annual-examples li").count()!=16:
                    errors.append(f"{route} {width}: education timeline links mismatch")
                if page.locator(".history-phase").count()!=5 or page.locator("[data-history-record]").count()!=121 or page.locator("[data-history-publication]").count()!=7:
                    errors.append(f"{route} {width}: thematic history coverage mismatch")
                details=page.locator(".history-theme-detail").first
                details.locator("summary").click()
                if details.get_attribute("open") is None or not details.locator(".history-records li").first.is_visible():
                    errors.append(f"{route} {width}: thematic history disclosure failed")
                if page.evaluate("document.documentElement.scrollWidth>innerWidth+1"):
                    errors.append(f"{route} {width}: expanded history overflow")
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
    # Isolated official-event fixtures: no records, remote failure, and future published record.
    for mode in ("empty","failure","published"):
        page=browser.new_page(viewport={"width":390,"height":900})
        page.route("**/events/events-data.js?*",lambda route:route.fulfill(content_type="application/javascript",body="window.OSR_EVENTS=[];"))
        fixture='window.OSRCMS={publicRows:async()=>[]};' if mode=="empty" else 'window.OSRCMS={publicRows:async()=>{throw Error("offline");}};' if mode=="failure" else 'window.OSRCMS={publicRows:async()=>[{id:"qa-published",title:"QA fixture",event_date:"2026-01-01",status:"published",category:"QA",body:"QA fixture"}]};'
        page.route("**/cms/api.js?*",lambda route:route.fulfill(content_type="application/javascript",body=fixture))
        page.goto(base+"/events/",wait_until="networkidle")
        status=page.locator("#official-posts-status")
        form=page.locator("#filters")
        if mode=="published":
            if not form.is_visible() or status.is_visible() or page.locator("#list .event").count()!=1:
                errors.append("official event fixture: published search missing")
            page.locator("#query").fill("no matching item")
            if not form.is_visible() or page.locator("#list .empty").count()!=1:
                errors.append("official event fixture: filtered empty state")
            page.locator("#query").fill("")
            if page.locator("#list a[href='/post/?kind=event&id=qa-published']").count()!=1:
                errors.append("official event fixture: detail link missing")
        else:
            expected="조회에 실패" if mode=="failure" else "게시물이 없습니다"
            if form.is_visible() or not status.is_visible() or expected not in status.inner_text() or page.locator("#list .empty").count():
                errors.append(f"official event fixture: redundant empty board or wrong status {mode}")
        if not page.locator("#activity-register-filter").is_visible():
            errors.append(f"official event fixture: primary archive unavailable {mode}")
        page.close()
    # Render generated future-year HTML without changing any repository files.
    generator=runpy.run_path(str(Path(__file__).with_name("refresh-activity-pages.py")))
    fixture=json.loads(Path("events/activity-records.json").read_text(encoding="utf-8"))
    future_year=max(max(r["year"] for r in fixture["records"]),date.fromisoformat(fixture["sourceDate"]).year)+1
    fixture["sourceDate"]=f"{future_year}-01-02"
    fixture["records"].append({"id":f"{future_year}-999999999","year":future_year,"period":"01.02.","institution":"QA fixture","title":"QA fixture","people":12345,"theme":"disaster"})
    generated=generator["refresh"](fixture,{p:Path(p).read_text(encoding="utf-8") for p in generator["PAGES"]})
    for width in (320,390,768,1440):
        for route,path in (("/","index.html"),("/events/","events/index.html"),("/history/","history/index.html")):
            page=browser.new_page(viewport={"width":width,"height":900})
            page.route(base+route,lambda route:route.fulfill(content_type="text/html; charset=utf-8",body=generated[path]))
            page.route("**/events/activity-records.json?*",lambda route:route.fulfill(content_type="application/json",body=json.dumps(fixture,ensure_ascii=False)))
            page.goto(base+route,wait_until="networkidle")
            graph=page.locator(".osr-action-chart")
            anchor=graph.locator(f"[data-series='people'] a[data-year='{future_year}']")
            if not anchor.is_visible() or anchor.get_attribute("data-value")!="12345" or anchor.get_attribute("href")!=f"/events/?year={future_year}#activity-posts":
                errors.append(f"generated future year {route} {width}: missing bar/link")
            if page.evaluate("document.documentElement.scrollWidth>innerWidth+1"):
                errors.append(f"generated future year {route} {width}: overflow")
            if route=="/history/" and page.locator(f"#additional-education-years [data-education-year='{future_year}']").count()!=1:
                errors.append("generated future history card missing")
            if route=="/events/" and page.locator(f"#education-{future_year}").count()!=1:
                errors.append("generated future event card missing")
            page.close()
    # Home news strip: media only, including remote success and failure.
    for width in (320,768,1440):
        for mode in ("media","failure"):
            page=browser.new_page(viewport={"width":width,"height":900})
            requests=[]
            def home_api(route):
                body="window.OSRCMS={safe:v=>v||null,publicRows:async k=>{window.qaKinds=(window.qaKinds||[]).concat(k);"+("throw Error('offline');" if mode=="failure" else "return [1,2,3].map(i=>({id:'qa-'+i,kind:'media',title:'QA media '+i,event_date:'2026-01-0'+i,status:'published',organizer:'QA '+i,source_url:'https://example.invalid/'}));")+"}};"
                route.fulfill(content_type="application/javascript",body=body)
            page.route("**/cms/api.js?*",home_api)
            page.goto(base+"/",wait_until="networkidle")
            strip=page.locator("#cms-home")
            if strip.locator(":scope > section").count()!=1 or strip.locator("h2").inner_text()!="언론에 비친 OSR" or page.evaluate("window.qaKinds")!=["media"]:
                errors.append(f"home media-only {width} {mode}: section or fetch mismatch")
            if strip.locator("a[href='/media/']").count()!=1 or strip.locator(".cms-card").count()!=(3 if mode=="media" else 0):
                errors.append(f"home media-only {width} {mode}: cards or link mismatch")
            if mode=="media":
                grid=strip.locator(".home-media-grid")
                columns=grid.evaluate("el=>getComputedStyle(el).gridTemplateColumns.split(' ').length")
                if columns!=(3 if width>900 else 2 if width>600 else 1):
                    errors.append(f"home media-only {width}: columns")
            if page.evaluate("document.documentElement.scrollWidth>innerWidth+1"):
                errors.append(f"home media-only {width} {mode}: overflow")
            page.close()
    browser.close()
server.shutdown()
print(json.dumps({"checks":len(paths)*5,"errors":errors},ensure_ascii=False,indent=2))
raise SystemExit(bool(errors))
