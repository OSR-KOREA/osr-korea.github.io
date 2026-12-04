"""Isolated browser auth regression: no real credentials or production writes."""
import http.server, threading, json, csv
from pathlib import Path
from playwright.sync_api import sync_playwright
class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=http.server.ThreadingHTTPServer(("127.0.0.1",0),Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f"http://127.0.0.1:{server.server_port}"
with sync_playwright() as p:
    browser=p.chromium.launch()
    for scenario in ("logout_failure","unauthorized","expiry","idle","warning","purge_history","editor_no_purge","analytics","contact","invalid_credentials","no_admin_role","invalid_session","editor_contact_denied"):
        page=browser.new_page()
        state={"reject":False}
        def mock(route):
            url=route.request.url
            if "/auth/v1/token?" in url:
                if scenario=="invalid_credentials": return route.fulfill(status=400,body="mock rejected")
                data={"access_token":"mock-only","expires_in":0 if scenario=="invalid_session" else 3600,"user":{"id":"00000000-0000-4000-8000-000000000001"}}
            elif "/auth/v1/logout" in url:
                return route.fulfill(status=503,body="mock unavailable")
            elif "/rest/v1/osr_admins" in url:
                data=[] if scenario=="no_admin_role" else [{"role":"editor" if scenario in ("editor_no_purge","editor_contact_denied") else "owner"}]
            elif "/rest/v1/osr_purge_log" in url:
                data=[{"run_at":"2026-12-04T00:00:00Z","purged_count":3}]
            elif "/rest/v1/osr_daily_views" in url:
                data=[{"day":__import__("datetime").datetime.now(__import__("datetime").timezone(__import__("datetime").timedelta(hours=9))).date().isoformat(),"path":"/","views":12}]
            elif "/rest/v1/osr_inquiries" in url:
                data=[{"id":"mock","receipt":"TEST-001","status":"new","title":"Mock inquiry","created_at":"2020-01-01T00:00:00Z"}]
            elif "/rest/v1/osr_posts" in url:
                data=[]
            elif "/rest/v1/osr_audit" in url and state["reject"]:
                return route.fulfill(status=401,body="mock expired")
            else:
                data=[]
            route.fulfill(status=200,content_type="application/json",body=json.dumps(data))
        page.route("https://*.supabase.co/**",mock)
        if scenario in ("analytics","contact","editor_contact_denied"):
            def test_config(route):
                response=route.fetch()
                source=response.text().replace("analyticsEnabled:false","analyticsEnabled:true").replace("contactEnabled:false","contactEnabled:true")
                route.fulfill(response=response,body=source)
            page.route("**/cms/config.js*",test_config)
        page.goto(base+"/admin/")
        page.locator("#cms-login input[name=email]").fill("mock@example.invalid")
        page.locator("#cms-login input[name=password]").fill("mock-only")
        page.locator("#cms-login").evaluate("(f)=>f.requestSubmit()")
        if scenario in ("invalid_credentials","no_admin_role","invalid_session"):
            page.get_by_text("로그인 또는 권한 확인 실패. 승인된 계정을 확인하세요.",exact=True).wait_for()
            assert page.locator("#cms-admin").is_hidden()
            assert page.locator("#cms-admin").inner_html()==""
            assert page.locator("#cms-login input[name=password]").input_value()==""
            assert page.evaluate("OSRCMS.sessionExpiresAt()")==0
            print("PASS",scenario)
            page.close()
            continue
        page.locator("#cms-admin").wait_for(state="visible")
        page.get_by_role("button",name="로그아웃",exact=True).wait_for()
        if scenario in ("purge_history","editor_no_purge"):
            button=page.get_by_role("button",name="개인정보 파기 이력 조회",exact=True)
            if scenario=="purge_history":
                button.click()
                page.get_by_text("3건 파기",exact=False).wait_for()
            else:
                assert button.count()==0
            print("PASS",scenario)
            page.close()
            continue
        if scenario=="analytics":
            page.get_by_role("button",name="이용통계",exact=True).click()
            page.get_by_text("기록된 조회수",exact=False).wait_for()
            assert page.locator("meter").count()>=7
            page.get_by_text("기록된 조회수 12회",exact=False).wait_for()
            with page.expect_download() as download:
                page.get_by_role("button",name="일자별 CSV 다운로드").click()
            with Path(download.value.path()).open(encoding="utf-8-sig",newline="") as f:
                records=list(csv.DictReader(f))
            assert len(records)>=7 and sum(int(row["views"]) for row in records)==12
            assert set(records[0])=={"date","views"}
            print("PASS",scenario)
            page.close()
            continue
        if scenario in ("contact","editor_contact_denied"):
            page.get_by_role("button",name="문의 관리",exact=True).click()
            if scenario=="editor_contact_denied":
                page.get_by_text("문의 열람 권한이 없습니다.",exact=True).wait_for()
                assert page.get_by_text("TEST-001",exact=False).count()==0
            else:
                page.get_by_text("TEST-001",exact=False).click()
                page.get_by_text("접수 후 7일 이상 미종결",exact=False).wait_for()
                assert page.get_by_role("button",name="다음 30건").is_disabled()
                assert page.get_by_role("button",name="이전 30건").is_disabled()
            print("PASS",scenario)
            page.close()
            continue
        if scenario=="logout_failure":
            page.get_by_role("button",name="로그아웃",exact=True).click()
        elif scenario=="unauthorized":
            state["reject"]=True
            page.get_by_role("button",name="변경이력 조회",exact=True).click()
        elif scenario=="warning":
            page.evaluate("()=>{const now=Date.now;Date.now=()=>now()+1740000}")
            page.get_by_text("관리자 세션이 곧 종료됩니다. 작성 내용을 저장하세요.",exact=True).wait_for(state="visible")
            assert page.locator("#cms-admin").is_visible()
            print("PASS",scenario)
            page.close()
            continue
        else:
            page.evaluate("(ms)=>{const now=Date.now;Date.now=()=>now()+ms}", 3601000 if scenario=="expiry" else 1801000)
        page.locator("#cms-login").wait_for(state="visible")
        assert page.locator("#cms-admin").is_hidden(),scenario
        assert page.locator("#cms-admin").inner_html()=="",scenario
        assert page.locator("#cms-login input[name=password]").input_value()=="",scenario
        print("PASS",scenario)
        page.close()
    browser.close()
server.shutdown()
