"""Public search and post-detail resilience using synthetic fixture content only.
No production Supabase or external service requests.
"""
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlparse, parse_qs

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parent.parent
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(ROOT)))
Thread(target=server.serve_forever,daemon=True).start()
base=f"http://127.0.0.1:{server.server_port}"
events=[{
 "id":"fixture-event","title":"QA가상행사","date":"2024-04-05",
 "category":"가상교육","summary":"검증용 실습 행사","photos":[],"links":[]
}, {"id":"education-record-fixture","title":"비공개교육검증","date":"2024-04-05","source_name":"제공 교육·활동 기록"},
{"id":"fixture-reference","title":"참고전용검증","date":"2024-04-05","source_name":"제공 교육·활동 기록"}]
notices=[
 {"id":"fixture-notice","title":"과거공개안내","date":"2024-03-01",
  "status":"published","category":"가상공지","body":"검증 전용 자료"},
 {"id":"fixture-future","title":"미래공개비밀","date":"2099-01-01",
  "status":"published","category":"가상공지","body":"공개 이전"},
 {"id":"fixture-draft","title":"초안비밀","date":"2024-03-01",
  "status":"draft","category":"가상공지","body":"미공개 문서"}
]
remote_future={
 "id":"remote-future","kind":"notice","title":"원격미래비밀",
 "status":"published","event_date":"2099-01-01","category":"가상공지",
 "body":"공개 전 원격 자료"
}

def isolated(counts,offline=False):
    def route(request):
        url=request.request.url
        if url.startswith(base+"/"):
            path=urlparse(url).path
            if path=="/events/events-data.js":
                request.fulfill(status=200,content_type="text/javascript",
                                body="window.OSR_EVENTS = "+json.dumps(events,ensure_ascii=False)+";")
            elif path=="/notices/notices.json":
                counts["notices"]+=1
                request.fulfill(status=200,content_type="application/json",
                                body=json.dumps(notices,ensure_ascii=False))
            else:
                request.continue_()
        elif url.startswith("https://syohgtdbntagcrazvrda.supabase.co/"):
            counts["rest"]+=1
            if offline:
                request.abort()
            else:
                q=parse_qs(urlparse(url).query)
                kind=(q.get("kind") or [""])[0]
                result=[remote_future] if kind=="eq.notice" else []
                request.fulfill(status=200,content_type="application/json",
                                body=json.dumps(result,ensure_ascii=False))
        else:
            request.abort()
    return route

try:
    with sync_playwright() as p:
        browser=p.chromium.launch()
        for width in (320,390,1440):
            counters={"notices":0,"rest":0}
            page=browser.new_page(viewport={"width":width,"height":900})
            page.route("**/*",isolated(counters))
            page.goto(base+"/search/",wait_until="domcontentloaded")
            query=page.locator("#portal-search input[name=q]")
            query.fill("QA가상행사")
            page.locator("#portal-search button[type=submit]").click()
            expected=page.locator("#portal-search-results a[href='/post/?kind=event&id=fixture-event']")
            expect(expected).to_be_visible()
            assert parse_qs(urlparse(page.url).query).get("q")==["QA가상행사"]
            assert counters["notices"]==1
            assert counters["rest"]==3
            category=page.locator("#portal-search select[name=type]")
            expect(page.locator("#portal-search-results .portal-result-type")).to_have_text(["행사"])
            category.select_option("library")
            expect(page.locator("#portal-search-status")).to_contain_text("검색 결과 0건")
            assert parse_qs(urlparse(page.url).query).get("type")==["library"]
            category.select_option("event")
            expect(expected).to_be_visible()
            assert parse_qs(urlparse(page.url).query).get("type")==["event"]
            page.locator("#portal-search button[type=reset]").click()
            expect(page.locator("#portal-search-status")).to_have_text("검색어를 입력하세요.")
            assert "q" not in parse_qs(urlparse(page.url).query)
            assert "type" not in parse_qs(urlparse(page.url).query)
            query.fill("QA가상행사")
            page.locator("#portal-search button[type=submit]").click()
            expect(expected).to_be_visible()
            assert counters["notices"]==1 and counters["rest"]==3
            for term in ("비공개교육검증","참고전용검증"):
                query.fill(term)
                page.locator("#portal-search button[type=submit]").click()
                expect(page.locator("#portal-search-status")).to_contain_text("검색 결과 0건")
            query.fill("미래공개비밀")
            page.locator("#portal-search button[type=submit]").click()
            expect(page.locator("#portal-search-status")).to_contain_text("검색 결과 0건")
            expect(page.locator(".portal-search-empty")).to_be_visible()
            query.fill("원격미래비밀")
            page.locator("#portal-search button[type=submit]").click()
            expect(page.locator("#portal-search-status")).to_contain_text("검색 결과 0건")
            query.fill("초안비밀")
            page.locator("#portal-search button[type=submit]").click()
            expect(page.locator("#portal-search-status")).to_contain_text("검색 결과 0건")
            query.fill("과거공개안내")
            page.locator("#portal-search button[type=submit]").click()
            expect(page.locator("#portal-search-results a[href='/post/?kind=notice&id=fixture-notice']")).to_be_visible()
            assert counters["notices"]==1 and counters["rest"]==3, "Repeated network search instead of one public corpus"
            assert page.locator("#portal-search select[name=type]").input_value()==""
            print("PASS category navigation, shareable filters, cached search and future/draft exclusion",width,flush=True)
            page.close()

            offline_counts={"notices":0,"rest":0}
            page=browser.new_page(viewport={"width":width,"height":900})
            page.route("**/*",isolated(offline_counts,offline=True))
            page.goto(base+"/post/?kind=event&id=fixture-event")
            expect(page.locator("#post-content h2")).to_have_text("QA가상행사")
            expect(page.locator("#post-status")).to_have_text("공개 게시물")
            assert offline_counts["rest"]==0, "Local event detail attempted unnecessary remote fetch"
            page.evaluate("""() => Object.defineProperty(navigator,'clipboard',{
                configurable:true,value:{writeText:async text=>{window.copiedPost=text}}
            })""")
            page.locator("#post-share").click()
            expect(page.locator("#post-status")).to_contain_text("링크를 복사")
            assert page.evaluate("copiedPost").endswith("/post/?kind=event&id=fixture-event")
            page.goto(base+"/post/?kind=event&id=education-record-fixture")
            expect(page.locator("#post-content")).to_be_hidden()
            expect(page.locator("#post-status")).to_contain_text("개별 공개가 확인되지 않은 교육기록")
            assert offline_counts["rest"]==0
            page.goto(base+"/post/?kind=notice&id=fixture-notice")
            expect(page.locator("#post-content h2")).to_have_text("과거공개안내")
            assert offline_counts["rest"]==0, "Local notice detail attempted unnecessary remote fetch"
            page.goto(base+"/post/?kind=notice&id=fixture-future")
            expect(page.locator("#post-content")).to_be_hidden()
            expect(page.locator("#post-status")).to_contain_text("일부 온라인 자료 조회")
            page.goto(base+"/post/?kind=event&id=%3Cbad%3E")
            expect(page.locator("#post-status")).to_contain_text("올바른 게시물 주소")
            print("PASS offline event/notice detail, share and invalid/future route",width,flush=True)
            page.close()

            page=browser.new_page(viewport={"width":width,"height":900})
            page.route("**/*",isolated({"notices":0,"rest":0}))
            page.goto(base+"/post/?kind=notice&id=remote-future")
            expect(page.locator("#post-status")).to_contain_text("공개 게시물을 찾을 수 없습니다")
            expect(page.locator("#post-content")).to_be_hidden()
            print("PASS remote future-published notice cannot render early",width,flush=True)
            page.close()
        browser.close()
    print("PASS 9 public search and detail regression groups",flush=True)
finally:
    server.shutdown()
