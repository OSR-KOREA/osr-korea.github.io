"""Isolated browser auth regression: no real credentials or production writes."""
import http.server, threading, json, csv, base64, time, hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=http.server.ThreadingHTTPServer(("127.0.0.1",0),Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f"http://127.0.0.1:{server.server_port}"
with sync_playwright() as p:
    browser=p.chromium.launch()
    for scenario in ("activity_owner","activity_editor","logout_failure","logout_pending","unauthorized","expiry","idle","warning","purge_history","editor_no_purge","analytics","contact","invalid_credentials","no_admin_role","invalid_session","editor_contact_denied","mfa_legacy","mfa_verified","mfa_blocked","mfa_enroll_cancel","mfa_enroll_pending_cancel","mfa_backup","mfa_editor_no_backup","mfa_first","mfa_editor_no_first"):
        page=browser.new_page()
        state={"reject":False,"factor_ops":[],"role_calls":0}
        factor_id="22222222-2222-4222-8222-222222222222"
        backup_id="33333333-3333-4333-8333-333333333333"
        state["factors"]=[{"id":factor_id,"status":"verified","factor_type":"totp"}] if scenario in ("mfa_backup","mfa_editor_no_backup") else []
        def encoded(payload):
            return base64.urlsafe_b64encode(json.dumps(payload,separators=(",",":")).encode()).decode().rstrip("=")
        aal2_token=encoded({"alg":"HS256"})+"."+encoded({"sub":"00000000-0000-4000-8000-000000000001","aal":"aal2","exp":int(time.time())+3600})+".MOCK"

        def mock(route):
            url=route.request.url
            if "/auth/v1/token?" in url:
                if scenario=="invalid_credentials": return route.fulfill(status=400,body="mock rejected")
                data={"access_token":"mock-only","expires_in":0 if scenario=="invalid_session" else 3600,"user":{"id":"00000000-0000-4000-8000-000000000001"}}
            elif "/auth/v1/logout" in url:
                if scenario=="logout_pending":
                    state["pending_logout"]=route
                    return
                return route.fulfill(status=503,body="mock unavailable")
            elif "/auth/v1/user" in url:
                data={"id":"00000000-0000-4000-8000-000000000001",
                      "factors":state["factors"] if scenario in ("mfa_backup","mfa_editor_no_backup","mfa_first","mfa_editor_no_first") else (
                         [{"id":factor_id,"status":"verified","factor_type":"totp" if scenario=="mfa_verified" else "phone"}]
                         if scenario in ("mfa_verified","mfa_blocked") else [])}
            elif "/auth/v1/factors" in url:
                state["factor_ops"].append((route.request.method,url))
                if url.endswith("/factors") and route.request.method=="POST":
                    new_id=backup_id if scenario=="mfa_backup" else factor_id
                    if scenario in ("mfa_backup","mfa_first"):
                        state["factors"].append({"id":new_id,"status":"unverified","factor_type":"totp"})
                    data={"id":new_id,"type":"totp","totp":{"secret":"FAKE-SECOND-SECRET" if scenario=="mfa_backup" else "FAKE-ENROLL-SECRET","qr_code":"<svg xmlns='http://www.w3.org/2000/svg'><rect x='0' y='0' width='2' height='2'/></svg>"}}
                    if scenario=="mfa_enroll_pending_cancel":
                        state["pending_enrollment"]=(route,data)
                        return
                elif route.request.method=="DELETE":
                    data={"id":factor_id}
                    if scenario=="mfa_enroll_pending_cancel":
                        state["pending_deletion"]=(route,data)
                        return
                elif url.endswith("/challenge"):
                    data={"id":"mock-challenge"}
                elif url.endswith("/verify"):
                    body=json.loads(route.request.post_data)
                    assert body=={"challenge_id":"mock-challenge","code":"012345"}
                    if scenario in ("mfa_backup","mfa_first"):
                        for f in state["factors"]:
                            if url.endswith(f["id"]+"/verify"): f["status"]="verified"
                    data={"access_token":aal2_token,"expires_in":3600}
                else:
                    raise AssertionError("Unexpected MFA route "+url)
            elif "/rest/v1/osr_admins" in url:
                state["role_calls"]+=1
                if scenario in ("mfa_verified","mfa_backup","mfa_editor_no_backup") and route.request.headers.get("authorization")!="Bearer "+aal2_token:
                    return route.fulfill(status=403,body="AAL2 required")
                data=[] if scenario=="no_admin_role" else [{"role":"editor" if scenario in ("activity_editor","editor_no_purge","editor_contact_denied","mfa_editor_no_backup","mfa_editor_no_first") else "owner"}]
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
        def guard_mock(route):
            if scenario in ("activity_owner","activity_editor") and "/rest/v1/" in route.request.url:
                assert route.request.method=="GET","Unexpected activity write"
            mock(route)
        page.route("https://*.supabase.co/**",guard_mock)
        if scenario in ("analytics","contact","editor_contact_denied","mfa_legacy","mfa_verified","mfa_blocked","mfa_enroll_cancel","mfa_backup","mfa_editor_no_backup","mfa_first","mfa_editor_no_first"):
            def test_config(route):
                response=route.fetch()
                source=response.text()
                if scenario in ("analytics","contact","editor_contact_denied"):
                    source=source.replace("analyticsEnabled:false","analyticsEnabled:true").replace("contactEnabled:false","contactEnabled:true")
                if scenario.startswith("mfa_"):
                    source=source.replace("mfaEnabled:false","mfaEnabled:true")
                if scenario in ("mfa_enroll_cancel","mfa_enroll_pending_cancel"):
                    source=source.replace("mfaEnrollmentRequired:false","mfaEnrollmentRequired:true")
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
        if scenario in ("mfa_verified","mfa_blocked","mfa_enroll_cancel","mfa_backup","mfa_editor_no_backup"):
            if scenario in ("mfa_verified","mfa_backup","mfa_editor_no_backup"):
                otp=page.get_by_label("6자리 인증번호")
                otp.wait_for(state="visible")
                assert page.locator("#cms-admin").is_hidden()
                assert state["role_calls"]==0
                otp.fill("012345")
                page.get_by_role("button",name="인증 확인").click()
                page.locator("#cms-admin").wait_for(state="visible")
                assert page.evaluate("OSRCMS.sessionLevel()")=="aal2"
                assert state["role_calls"]==1
                assert any(url.endswith("/challenge") for method,url in state["factor_ops"])
                assert any(url.endswith("/verify") for method,url in state["factor_ops"])
                if scenario=="mfa_editor_no_backup":
                    assert page.get_by_role("button",name="예비 인증 앱 등록").count()==0
                elif scenario=="mfa_backup":
                    page.get_by_role("button",name="예비 인증 앱 등록").click()
                    page.get_by_text("현재 인증 앱 1개가 확인됐습니다.",exact=False).wait_for()
                    page.get_by_role("button",name="예비 인증 앱 등록 시작").click()
                    page.get_by_text("FAKE-SECOND-SECRET").wait_for()
                    page.get_by_label("6자리 인증번호").fill("012345")
                    page.get_by_role("button",name="인증 확인").click()
                    page.get_by_text("등록된 인증 앱 2개",exact=False).wait_for()
                    assert sorted(f["status"] for f in state["factors"])==["verified","verified"]
                    assert not any(method=="DELETE" for method,url in state["factor_ops"])
            elif scenario=="mfa_blocked":
                page.get_by_text("로그인 또는 권한 확인 실패. 승인된 계정을 확인하세요.",exact=True).wait_for()
                assert page.locator("#cms-admin").is_hidden()
                assert state["role_calls"]==0
            elif scenario=="mfa_enroll_pending_cancel":
                page.get_by_role("button",name="인증 앱 등록").click()
                for _ in range(60):
                    if state.get("pending_enrollment"): break
                    page.wait_for_timeout(50)
                assert state.get("pending_enrollment") is not None
                page.get_by_role("button",name="취소").click()
                page.get_by_role("status").filter(has_text="등록 취소 중").wait_for()
                assert page.locator("#cms-login").is_hidden()
                assert page.evaluate("OSRCMS.sessionLevel()")=="aal1"
                assert state["role_calls"]==0
                route,data=state["pending_enrollment"]
                route.fulfill(status=200,content_type="application/json",body=json.dumps(data))
                for _ in range(60):
                    if state.get("pending_deletion"): break
                    page.wait_for_timeout(50)
                assert state.get("pending_deletion") is not None
                assert page.locator("#cms-login").is_hidden()
                assert page.evaluate("OSRCMS.sessionLevel()")=="aal1"
                route,data=state["pending_deletion"]
                route.fulfill(status=200,content_type="application/json",body=json.dumps(data))
                page.get_by_text("로그인 또는 권한 확인 실패. 승인된 계정을 확인하세요.",exact=True).wait_for()
                assert page.locator("#cms-login").is_visible()
                assert page.evaluate("OSRCMS.sessionLevel()") is None
                assert state["role_calls"]==0
                assert state["factor_ops"][-1][0]=="DELETE"
            else:
                page.get_by_role("button",name="인증 앱 등록").click()
                page.get_by_text("FAKE-ENROLL-SECRET").wait_for()
                assert state["role_calls"]==0
                page.get_by_role("button",name="취소").click()
                page.get_by_text("로그인 또는 권한 확인 실패. 승인된 계정을 확인하세요.",exact=True).wait_for()
                assert state["role_calls"]==0
                for _ in range(30):
                    if any(method=="DELETE" and url.endswith(factor_id) for method,url in state["factor_ops"]):
                        break
                    time.sleep(0.1)
                assert any(method=="DELETE" and url.endswith(factor_id) for method,url in state["factor_ops"])
            print("PASS",scenario)
            page.close()
            continue
        if scenario in ("mfa_legacy","mfa_first","mfa_editor_no_first"):
            page.locator("#cms-admin").wait_for(state="visible")
            assert page.evaluate("OSRCMS.sessionLevel()")=="aal1"
            assert state["role_calls"]==1
            assert page.get_by_role("button",name="예비 인증 앱 등록").count()==0
            if scenario=="mfa_editor_no_first":
                assert page.get_by_role("button",name="첫 인증 앱 등록").count()==0
            if scenario=="mfa_first":
                page.get_by_role("button",name="첫 인증 앱 등록",exact=True).click()
                page.get_by_role("button",name="첫 인증 앱 등록 시작").click()
                page.get_by_text("FAKE-ENROLL-SECRET").wait_for()
                page.get_by_label("6자리 인증번호").fill("012345")
                page.get_by_role("button",name="인증 확인").click()
                page.get_by_text("등록된 인증 앱 1개",exact=False).wait_for()
                assert page.evaluate("OSRCMS.sessionLevel()")=="aal2"
                assert state["factors"]==[{"id":factor_id,"status":"verified","factor_type":"totp"}]
                assert page.get_by_role("button",name="예비 인증 앱 등록").count()==1
            print("PASS",scenario)
            page.close()
            continue
        page.locator("#cms-admin").wait_for(state="visible")
        page.get_by_role("button",name="로그아웃",exact=True).wait_for()
        if scenario in ("activity_owner","activity_editor"):
            backup=page.get_by_role("button",name="공개 실적 백업·복구 검토",exact=True)
            if scenario=="activity_editor":
                assert backup.count()==0
            else:
                raw_snapshot=Path("events/activity-records.json").read_bytes()
                backup.click()
                bp=page.locator("#activity-backup-panel")
                bp.wait_for()
                with page.expect_download() as dl:
                    bp.get_by_role("button",name="공개 실적 백업 JSON 저장",exact=True).click()
                snapshot=json.loads(Path(dl.value.path()).read_text(encoding="utf-8"))
                assert snapshot["format"]=="osr-public-activity-snapshot-v1"
                assert base64.b64decode(snapshot["payloadBase64"])==raw_snapshot
                assert snapshot["sourceSha256"]==hashlib.sha256(raw_snapshot).hexdigest()
                def compare_snapshot(pack):
                    bp.locator("#activity-backup-file").set_input_files({"name":"qa-snapshot.json","mimeType":"application/json","buffer":json.dumps(pack).encode()})
                    bp.get_by_role("button",name="무결성 검사 및 복구 영향 비교",exact=True).click()
                compare_snapshot(snapshot)
                bp.get_by_text("현재 원본과 바이트 동일",exact=True).wait_for()
                assert "추가 0개 · 제외 0개 · 수정 0개" in bp.locator("#activity-backup-result").inner_text()
                altered=json.loads(raw_snapshot)
                first=next(r for r in altered["records"] if r["people"] is not None)
                first["people"]+=1
                raw_alt=json.dumps(altered,ensure_ascii=False).encode()
                compare_snapshot({**snapshot,"payloadBase64":base64.b64encode(raw_alt).decode(),"sourceSha256":hashlib.sha256(raw_alt).hexdigest()})
                bp.get_by_text("현재 원본과 바이트 다름",exact=True).wait_for()
                assert "추가 0개 · 제외 0개 · 수정 1개" in bp.locator("#activity-backup-result").inner_text()
                compare_snapshot({**snapshot,"sourceSha256":"0"*64})
                bp.get_by_text("검토 실패: 백업 무결성 오류: SHA-256 불일치",exact=True).wait_for()
                assert bp.locator("#activity-backup-result").inner_text()==""
                bp.get_by_role("button",name="콘텐츠 관리로 돌아가기",exact=True).click()
                assert Path("events/activity-records.json").read_bytes()==raw_snapshot
            raw=Path("events/activity-records.json").read_bytes()
            payload=json.loads(raw)
            first=next(r for r in payload["records"] if r["people"] is not None)
            page.get_by_role("button",name="공개 실적 변경 검토",exact=True).click()
            panel=page.locator("#activity-admin-panel")
            panel.wait_for()
            form=panel.locator("form")
            form.locator("[name=op]").select_option("update")
            form.locator("[name=search]").fill(first["id"])
            form.locator("[name=target]").select_option(first["id"])
            assert form.locator("[name=id]").input_value()==first["id"]
            assert form.locator("[name=id]").get_attribute("readonly") is not None
            form.locator("[name=people]").fill(str(first["people"]+1))
            panel.get_by_role("button",name="변경 후보 추가",exact=True).click()
            panel.get_by_text("변경 요청 1건",exact=False).wait_for()
            panel.get_by_role("button",name="변경 후보 추가",exact=True).click()
            panel.get_by_text("대상 선택 또는 후보 중복 확인",exact=True).wait_for()
            form.locator("[name=confirmed]").check()
            with page.expect_download() as download:
                panel.get_by_role("button",name="검토 요청 JSON 저장",exact=True).click()
            manifest=json.loads(Path(download.value.path()).read_text(encoding="utf-8"))
            assert manifest=={"baseSha256":hashlib.sha256(raw).hexdigest(),"sourceDate":payload["sourceDate"],"changes":[{"op":"update","id":first["id"],"record":{**first,"people":first["people"]+1}}]}
            assert Path("events/activity-records.json").read_bytes()==raw
            page.evaluate("()=>{const now=Date.now;Date.now=()=>now()+3601000}")
            page.locator("#cms-login").wait_for(state="visible")
            assert page.locator("#cms-admin").inner_html()==""
            print("PASS",scenario)
            page.close()
            continue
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
        if scenario=="logout_pending":
            page.get_by_role("button",name="로그아웃",exact=True).click()
            for _ in range(20):
                if state.get("pending_logout"): break
                page.wait_for_timeout(50)
            assert state.get("pending_logout") is not None
            assert page.locator("#cms-admin").is_hidden()
            assert page.locator("#cms-admin").inner_html()==""
            assert page.locator("#cms-login").is_visible()
            assert page.locator("#cms-login input[name=password]").input_value()==""
            assert page.evaluate("OSRCMS.sessionLevel()") is None
            state["pending_logout"].fulfill(status=204,body="")
            page.get_by_text("로그아웃했습니다.",exact=True).wait_for()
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
