from pathlib import Path
import os
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from functools import partial
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parent.parent
server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(root)))
Thread(target=server.serve_forever, daemon=True).start()
try:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for width in (320, 390, 1440):
            page = browser.new_page(viewport={"width": width, "height": 900})
            page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(f"http://127.0.0.1:{server.server_port}/") else route.abort())
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            page.set_content('<main id="fixture"></main>')
            page.evaluate("""async () => {
                const {mountMfaPanel}=await import('/tools/mfa-panel.mjs');
                window.result=[];
                window.panel=mountMfaPanel(document.querySelector('#fixture'),{
                  enroll:async()=>({id:'fixture',totp:{secret:'FAKE-TEST-KEY-'+('A'.repeat(80)),qr_code:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2 2"><rect x="0" y="0" width="2" height="2" fill="#000"/></svg>'}}),
                  verify:async(id,code)=>{if(code!=='012345')throw Error('fixture');}
                },{onVerified:()=>result.push('verified'),onCancel:()=>result.push('cancel')});
            }""")
            page.get_by_role("button", name="인증 앱 등록").click()
            expect(page.get_by_text("FAKE-TEST-KEY")).to_be_visible()
            expect(page.get_by_role("img", name="인증 앱 등록용 QR코드")).to_be_visible()
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), f"mobile horizontal overflow at {width}px"
            axe_script = Path(os.environ["RUNNER_TEMP"]) / "osr-mfa-a11y" / "node_modules" / "axe-core" / "axe.min.js"
            page.add_script_tag(path=str(axe_script))
            violations = page.evaluate("""async () => {
                const result = await axe.run(document.querySelector('#fixture'), {
                  runOnly: {type:'tag', values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}
                });
                return result.violations.map(v=>({id:v.id, targets:v.nodes.map(n=>n.target.join(','))}));
            }""")
            assert not violations, f"MFA WCAG violations {width}px: {violations}"
            otp=page.get_by_label("6자리 인증번호")
            otp.fill("999999")
            page.get_by_role("button",name="인증 확인").click()
            expect(page.get_by_role("status")).to_contain_text("실패")
            expect(otp).to_have_value("")
            otp.fill("012345")
            page.get_by_role("button",name="인증 확인").click()
            expect(page.locator("#fixture")).to_be_empty()
            assert page.evaluate("result") == ["verified"]
            page.evaluate("panel.challenge('fixture')")
            expect(page.locator("#fixture")).to_be_empty()
            page.evaluate("""async () => {
                const {mountMfaPanel}=await import('/tools/mfa-panel.mjs');
                window.result=[];
                window.cleanupCalls=[];
                window.panel=mountMfaPanel(document.querySelector('#fixture'),{
                  discardUnverified:async id=>{
                    cleanupCalls.push(id);
                    await new Promise(resolve=>window.finishCleanup=resolve);
                  },
                  enroll:()=>new Promise(resolve=>window.finishEnrollment=resolve),
                  verify:async()=>{}
                },{onCancel:()=>result.push('cancel')});
            }""")
            page.get_by_role("button",name="인증 앱 등록").click()
            page.get_by_role("button",name="취소").click()
            expect(page.get_by_role("status")).to_contain_text("등록 취소 중")
            assert page.evaluate("result") == []
            page.evaluate("finishEnrollment({id:'fixture',totp:{secret:'FAKE-LATE-KEY'}})")
            page.wait_for_function("window.cleanupCalls.length===1")
            assert page.evaluate("cleanupCalls") == ["fixture"]
            assert page.evaluate("result") == [], "CMS session ended before factor cleanup"
            page.evaluate("finishCleanup()")
            page.wait_for_function("window.result.length===1")
            expect(page.locator("#fixture")).to_be_empty()
            assert page.evaluate("result") == ["cancel"]
            page.evaluate("""async () => {
                const {mountMfaPanel}=await import('/tools/mfa-panel.mjs');
                window.result=[];window.cleanupCalls=[];
                window.panel=mountMfaPanel(document.querySelector('#fixture'),{
                  enroll:async()=>({id:'unsafe-test',totp:{secret:'FAKE-MANUAL',qr_code:'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'}}),
                  discardUnverified:async id=>{cleanupCalls.push(id);throw Error('fixture');}
                },{onCancel:()=>result.push('cancel'),onCleanupError:()=>result.push('cleanup-error')});
            }""")
            page.get_by_role("button",name="인증 앱 등록").click()
            expect(page.get_by_text("FAKE-MANUAL")).to_be_visible()
            assert page.get_by_role("img",name="인증 앱 등록용 QR코드").count() == 0
            page.get_by_role("button",name="취소").click()
            page.wait_for_function("window.result.length===2")
            assert page.evaluate("result") == ["cleanup-error","cancel"]
            assert page.evaluate("cleanupCalls") == ["unsafe-test"]
            page.evaluate("""async () => {
                const {mountMfaPanel}=await import('/tools/mfa-panel.mjs');
                window.result=[];window.cleanupCalls=[];
                window.panel=mountMfaPanel(document.querySelector('#fixture'),{
                  enroll:async()=>({id:'ambiguous-factor',totp:{secret:'FAKE-AMBI' }}),
                  verify:async()=>{throw Error('ambiguous response')},
                  discardUnverified:async id=>cleanupCalls.push(id)
                },{onCancel:()=>result.push('cancel'),onCleanupError:message=>result.push(message)});
            }""")
            page.get_by_role("button",name="인증 앱 등록").click()
            otp=page.get_by_label("6자리 인증번호")
            otp.fill("012345")
            page.get_by_role("button",name="인증 확인").click()
            expect(page.get_by_role("status")).to_contain_text("실패")
            page.get_by_role("button",name="취소").click()
            page.wait_for_function("window.result.length===2")
            assert page.evaluate("cleanupCalls") == []
            assert page.evaluate("result")[0] == "인증 결과 확인 후 수동 정리 필요"
            page.evaluate("""async () => {
                const {startMfaGate}=await import('/tools/mfa-gate.mjs');
                window.ready=[];window.blocked=[];
                await startMfaGate(document.querySelector('#fixture'),{
                  assurance:async()=>({currentLevel:'aal1',nextLevel:'aal2'}),
                  factors:async()=>({totp:[{id:'verified-factor',status:'verified'}]}),
                  verify:async(id,code)=>{if(id!=='verified-factor'||code!=='012345')throw Error('fixture')}
                },{onReady:state=>ready.push(state),onBlocked:reason=>blocked.push(reason)});
            }""")
            assert page.get_by_role("button",name="인증 앱 등록").count() == 0
            otp=page.get_by_label("6자리 인증번호")
            otp.fill("012345")
            page.get_by_role("button",name="인증 확인").click()
            expect(page.locator("#fixture")).to_be_empty()
            assert page.evaluate("ready") == [{"level":"aal2","mfa":True}]
            assert page.evaluate("blocked") == []
            page.evaluate("""async () => {
                const {startMfaGate}=await import('/tools/mfa-gate.mjs');
                window.ready=[];window.blocked=[];
                await startMfaGate(document.querySelector('#fixture'),{
                  assurance:async()=>({currentLevel:'aal1',nextLevel:'aal2'}),
                  factors:async()=>({totp:[]})
                },{onReady:state=>ready.push(state),onBlocked:reason=>blocked.push(reason)});
            }""")
            expect(page.get_by_role("alert")).to_contain_text("인증 상태를 확인하지 못했습니다")
            assert page.evaluate("ready") == []
            assert page.evaluate("blocked") == ["registered-factor-unavailable"]
            page.evaluate("""async () => {
                const {startMfaGate}=await import('/tools/mfa-gate.mjs');
                window.ready=[];window.blocked=[];
                await startMfaGate(document.querySelector('#fixture'),{
                  assurance:async()=>({currentLevel:'aal1',nextLevel:'aal1'})
                },{onReady:state=>ready.push(state),onBlocked:reason=>blocked.push(reason)});
            }""")
            expect(page.locator("#fixture")).to_be_empty()
            assert page.evaluate("ready") == [{"level":"aal1","mfa":False}]
            page.evaluate("""async () => {
                const {mountMfaPanel}=await import('/tools/mfa-panel.mjs');
                window.cleanupCalls=[];
                window.panel=mountMfaPanel(document.querySelector('#fixture'),{
                  enroll:async()=>({id:'timeout-fixture',totp:{secret:'FAKE-TIMEOUT'}}),
                  discardUnverified:async id=>cleanupCalls.push(id)
                });
            }""")
            page.get_by_role("button",name="인증 앱 등록").click()
            expect(page.get_by_text("FAKE-TIMEOUT")).to_be_visible()
            page.evaluate("panel.dispose()")
            expect(page.locator("#fixture")).to_be_empty()
            page.wait_for_function("window.cleanupCalls.length===1")
            page.evaluate("panel.dispose()")
            assert page.evaluate("cleanupCalls") == ["timeout-fixture"]
            page.evaluate("""async () => {
                const {mountMfaPanel}=await import('/tools/mfa-panel.mjs');
                window.cleanupCalls=[];
                window.panel=mountMfaPanel(document.querySelector('#fixture'),{
                  discardUnverified:async id=>cleanupCalls.push(id)
                });
                window.panel.challenge('previously-verified-fixture');
                window.panel.dispose();
            }""")
            assert page.evaluate("cleanupCalls") == []
            expect(page.locator("#fixture")).to_be_empty()
            page.evaluate("""async () => {
                const {startMfaGate}=await import('/tools/mfa-gate.mjs');
                window.ready=[];window.cleanupCalls=[];
                window.abortCtrl=new AbortController();
                await startMfaGate(document.querySelector('#fixture'),{
                  assurance:async()=>({currentLevel:'aal1',nextLevel:'aal2'}),
                  factors:async()=>({totp:[{id:'existing',status:'verified'}]}),
                  discardUnverified:async id=>cleanupCalls.push(id)
                },{signal:abortCtrl.signal,onReady:state=>ready.push(state)});
            }""")
            expect(page.get_by_label("6자리 인증번호")).to_be_visible()
            page.evaluate("abortCtrl.abort()")
            expect(page.locator("#fixture")).to_be_empty()
            assert page.evaluate("ready") == []
            assert page.evaluate("cleanupCalls") == []
            page.evaluate("""async () => {
                const {startMfaGate}=await import('/tools/mfa-gate.mjs');
                window.ready=[];window.blocked=[];
                window.abortCtrl=new AbortController();
                window.pendingPreflight=startMfaGate(document.querySelector('#fixture'),{
                  assurance:()=>new Promise(resolve=>window.finishAssurance=resolve)
                },{signal:abortCtrl.signal,onReady:state=>ready.push(state),onBlocked:reason=>blocked.push(reason)});
            }""")
            page.evaluate("""async () => {
                abortCtrl.abort();
                finishAssurance({currentLevel:'aal2',nextLevel:'aal2'});
                await pendingPreflight;
            }""")
            expect(page.locator("#fixture")).to_be_empty()
            assert page.evaluate("ready") == []
            assert page.evaluate("blocked") == []
            print(f"PASS MFA abort during active and pending sessions {width}")
            page.evaluate("""async () => {
                const {createCmsRestMfaFlow}=await import('/tools/mfa-rest-flow.mjs');
                const {startMfaGate}=await import('/tools/mfa-gate.mjs');
                const id='22222222-2222-4222-8222-222222222222';
                window.restReady=[];window.restCalls=[];
                const state={level:'aal1',generation:1};
                const cms={
                  sessionLevel:()=>state.level,sessionGeneration:()=>state.generation,
                  request:async(path,{method='GET',data,auth}={})=>{
                    restCalls.push({path,method,auth,data});
                    if(!auth)throw Error('unauthorized test request');
                    if(path==='/auth/v1/user')return {factors:[{id,status:'verified',factor_type:'totp'}]};
                    if(path.endsWith('/challenge'))return {id:'test-challenge'};
                    if(path.endsWith('/verify'))return {access_token:'FAKE-AAL2',expires_in:3600};
                    throw Error('unexpected path '+path);
                  },
                  adoptMfaSession:async(session,{expectedGeneration})=>{
                    if(expectedGeneration!==state.generation||session.access_token!=='FAKE-AAL2')throw Error('invalid handoff');
                    state.level='aal2';state.generation++;return {level:'aal2'};
                  }
                };
                window.restState=state;
                await startMfaGate(document.querySelector('#fixture'),createCmsRestMfaFlow(cms),{
                  onReady:result=>restReady.push(result)
                });
            }""")
            page.get_by_label("6자리 인증번호").fill("012345")
            page.get_by_role("button",name="인증 확인").click()
            expect(page.locator("#fixture")).to_be_empty()
            assert page.evaluate("restState.level") == "aal2"
            assert page.evaluate("restReady") == [{"level":"aal2","mfa":True}]
            assert page.evaluate("restCalls.filter(c=>c.method==='POST').map(c=>c.path)") == [
                "/auth/v1/factors/22222222-2222-4222-8222-222222222222/challenge",
                "/auth/v1/factors/22222222-2222-4222-8222-222222222222/verify"
            ]
            print(f"PASS MFA single-session GoTrue REST browser integration {width}")
            page.evaluate("""async () => {
                const {showBackupEnrollment}=await import('/cms/mfa-backup.mjs');
                const original='11111111-1111-4111-8111-111111111111';
                const backup='22222222-2222-4222-8222-222222222222';
                const state={level:'aal2',generation:1,owner:true,factors:[{id:original,status:'verified',factor_type:'totp'}]};
                window.backupState=state;window.backupEvents=[];window.backupRequests=[];
                window.backupCms={
                  sessionLevel:()=>state.level,sessionGeneration:()=>state.generation,
                  request:async(path,{method='GET',data,auth}={})=>{
                    backupRequests.push({path,method});
                    if(!auth)throw Error('Invalid unauthenticated call');
                    if(path==='/rest/v1/osr_admins?select=role&role=eq.owner&limit=1')
                      return state.owner?[{role:'owner'}]:[];
                    if(path==='/auth/v1/user')return {factors:state.factors};
                    if(path==='/auth/v1/factors'&&method==='POST'){
                      state.factors.push({id:backup,status:'unverified',factor_type:'totp'});
                      return {id:backup,type:'totp',totp:{secret:'FAKE-SECOND-APP-SECRET'}};
                    }
                    if(path.endsWith('/challenge'))return {id:'backup-challenge'};
                    if(path.endsWith('/verify')){
                      if(data?.code!=='012345'||data?.challenge_id!=='backup-challenge')throw Error('incorrect mock OTP');
                      const f=state.factors.find(f=>f.id===backup);
                      f.status='verified';return {access_token:'TEST-AAL2',expires_in:3600};
                    }
                    if(path.endsWith('/'+backup)&&method==='DELETE'){
                      state.factors=state.factors.filter(f=>f.id!==backup);return {id:backup};
                    }
                    throw Error('Unexpected request '+path);
                  },
                  adoptMfaSession:async(session,{expectedGeneration}={})=>{
                    if(session.access_token!=='TEST-AAL2'||expectedGeneration!==state.generation)throw Error('wrong session');
                    state.level='aal2';state.generation++;return {level:'aal2'};
                  }
                };
                await showBackupEnrollment({
                  cms:backupCms,host:document.querySelector('#fixture'),
                  onComplete:count=>backupEvents.push(['complete',count]),
                  onReturn:()=>backupEvents.push(['return'])
                });
            }""")
            expect(page.get_by_text("현재 인증 앱 1개가 확인됐습니다.",exact=False)).to_be_visible()
            page.get_by_role("button",name="예비 인증 앱 등록 시작").click()
            expect(page.get_by_text("FAKE-SECOND-APP-SECRET")).to_be_visible()
            page.get_by_label("6자리 인증번호").fill("012345")
            page.get_by_role("button",name="인증 확인").click()
            expect(page.locator("#fixture")).to_be_empty()
            assert page.evaluate("backupEvents")==[["complete",2]]
            assert page.evaluate("backupState.factors.map(x=>x.status)")==["verified","verified"]
            assert not page.evaluate("backupRequests.some(x=>x.method==='DELETE')")
            page.evaluate("""async () => {
                const {showBackupEnrollment}=await import('/cms/mfa-backup.mjs');
                backupState.level='aal1';
                try{
                  await showBackupEnrollment({cms:backupCms,host:document.querySelector('#fixture')});
                  backupEvents.push(['unexpected']);
                }catch{
                  backupEvents.push(['rejected-aal1']);
                }
            }""")
            assert page.evaluate("backupEvents")[-1]==["rejected-aal1"]
            expect(page.locator("#fixture")).to_be_empty()
            print(f"PASS MFA owner backup enrollment, original factor preservation and AAL2 gate {width}")
            page.evaluate("""async () => {
                const {showBackupEnrollment}=await import('/cms/mfa-backup.mjs');
                backupState.level='aal1';backupState.generation=1;backupState.factors=[];
                window.backupEvents=[];
                await showBackupEnrollment({cms:backupCms,mode:'initial',
                  host:document.querySelector('#fixture'),
                  onComplete:count=>backupEvents.push(['complete-initial',count])});
            }""")
            expect(page.get_by_text("현재 인증 앱이 등록되지 않았습니다.",exact=False)).to_be_visible()
            page.get_by_role("button",name="첫 인증 앱 등록 시작").click()
            expect(page.get_by_text("FAKE-SECOND-APP-SECRET")).to_be_visible()
            page.get_by_label("6자리 인증번호").fill("012345")
            page.get_by_role("button",name="인증 확인").click()
            expect(page.locator("#fixture")).to_be_empty()
            assert page.evaluate("backupEvents")==[["complete-initial",1]]
            assert page.evaluate("backupState.level")=="aal2"
            assert page.evaluate("backupState.factors.map(x=>x.status)")==["verified"]
            print(f"PASS MFA owner first-factor onboarding and AAL2 upgrade {width}")
            page.evaluate("""async () => {
                const {showBackupEnrollment}=await import('/cms/mfa-backup.mjs');
                backupState.level='aal2';backupState.generation=1;backupState.owner=false;
                const previous=backupRequests.length;
                window.deniedBackup={blocked:false,hadEnrollment:false};
                try{
                  await showBackupEnrollment({cms:backupCms,mode:'backup',
                    host:document.querySelector('#fixture')});
                }catch(err){
                  deniedBackup.blocked=String(err.message).includes('최고관리자');
                }
                deniedBackup.hadEnrollment=backupRequests.slice(previous).some(
                  req=>req.path==='/auth/v1/factors'&&req.method==='POST'
                );
            }""")
            assert page.evaluate("deniedBackup.blocked") is True
            assert page.evaluate("deniedBackup.hadEnrollment") is False
            expect(page.locator("#fixture")).to_be_empty()
            page.evaluate("""async () => {
                const {showBackupEnrollment}=await import('/cms/mfa-backup.mjs');
                backupState.level='aal1';backupState.generation=1;backupState.owner=false;
                const previous=backupRequests.length;
                window.deniedFirst={blocked:false,hadEnrollment:false};
                backupState.factors=[];
                try{
                  await showBackupEnrollment({cms:backupCms,mode:'initial',
                    host:document.querySelector('#fixture')});
                }catch(err){
                  deniedFirst.blocked=String(err.message).includes('최고관리자');
                }
                deniedFirst.hadEnrollment=backupRequests.slice(previous).some(
                  req=>req.path==='/auth/v1/factors'&&req.method==='POST'
                );
            }""")
            assert page.evaluate("deniedFirst.blocked") is True
            assert page.evaluate("deniedFirst.hadEnrollment") is False
            expect(page.locator("#fixture")).to_be_empty()
            print(f"PASS direct-import MFA enrollment blocks non-owner for initial and backup {width}")
            page.evaluate("""async () => {
                const {showBackupEnrollment}=await import('/cms/mfa-backup.mjs');
                backupState.level='aal2';backupState.generation=1;backupState.owner=true;
                backupState.factors=[{id:'11111111-1111-4111-8111-111111111111',
                    status:'verified',factor_type:'totp'}];
                window.revokedView=await showBackupEnrollment({
                  cms:backupCms,host:document.querySelector('#fixture')});
                window.enrollBeforeRevoke=backupRequests.filter(
                  x=>x.path==='/auth/v1/factors'&&x.method==='POST').length;
                backupState.owner=false;
            }""")
            page.get_by_role("button",name="예비 인증 앱 등록 시작").click()
            expect(page.get_by_role("status")).to_contain_text("등록에 실패")
            assert page.evaluate("""backupRequests.filter(
                x=>x.path==='/auth/v1/factors'&&x.method==='POST').length""") == page.evaluate("enrollBeforeRevoke")
            page.evaluate("revokedView.dispose()")
            expect(page.locator("#fixture")).to_be_empty()
            page.evaluate("""async () => {
                const {showBackupEnrollment}=await import('/cms/mfa-backup.mjs');
                backupState.level='aal1';backupState.generation=1;backupState.owner=true;
                backupState.factors=[];
                window.revokedView=await showBackupEnrollment({
                  cms:backupCms,mode:'initial',host:document.querySelector('#fixture')});
                window.enrollBeforeRevoke=backupRequests.filter(
                  x=>x.path==='/auth/v1/factors'&&x.method==='POST').length;
                backupState.owner=false;
            }""")
            page.get_by_role("button",name="첫 인증 앱 등록 시작").click()
            expect(page.get_by_role("status")).to_contain_text("등록에 실패")
            assert page.evaluate("""backupRequests.filter(
                x=>x.path==='/auth/v1/factors'&&x.method==='POST').length""") == page.evaluate("enrollBeforeRevoke")
            page.evaluate("revokedView.dispose()")
            expect(page.locator("#fixture")).to_be_empty()
            print(f"PASS first and backup MFA enrollment blocked after owner-role revocation {width}")
            print(f"PASS MFA external session cleanup, verified-factor preservation {width}")
            print(f"PASS MFA preflight challenge, no-bypass and legacy selection {width}")
            page.evaluate("""async () => {
                const {startMfaGate}=await import('/tools/mfa-gate.mjs');
                window.backupCalls=[];window.ready=[];
                await startMfaGate(document.querySelector('#fixture'),{
                  assurance:async()=>({currentLevel:'aal1',nextLevel:'aal2'}),
                  factors:async()=>({totp:[
                    {id:'primary-factor',status:'verified',factor_type:'totp'},
                    {id:'backup-factor',status:'verified',factor_type:'totp'}
                  ]}),
                  verify:async(id,code)=>{
                    backupCalls.push({id,code});
                    if(id!=='backup-factor'||code!=='012345')throw Error('Wrong factor');
                  }
                },{onReady:state=>ready.push(state)});
            }""")
            assert page.get_by_label("6자리 인증번호").count() == 0
            assert page.get_by_role("button",name="인증 앱 1",exact=True).count() == 1
            assert page.get_by_role("button",name="인증 앱 2",exact=True).count() == 1
            violations = page.evaluate("""async () => {
                const result = await axe.run(document.querySelector('#fixture'),{
                  runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}
                });
                return result.violations.map(v=>v.id);
            }""")
            assert not violations, f"Backup MFA selector accessibility violations: {violations}"
            page.get_by_role("button",name="인증 앱 1",exact=True).click()
            expect(page.get_by_label("6자리 인증번호")).to_be_visible()
            page.get_by_role("button",name="다른 인증 앱 선택",exact=True).click()
            page.get_by_role("button",name="인증 앱 2",exact=True).click()
            page.get_by_label("6자리 인증번호").fill("012345")
            page.get_by_role("button",name="인증 확인").click()
            expect(page.locator("#fixture")).to_be_empty()
            assert page.evaluate("backupCalls") == [{"id":"backup-factor","code":"012345"}]
            assert page.evaluate("ready") == [{"level":"aal2","mfa":True}]
            print(f"PASS MFA lost-primary backup selection and WCAG {width}")
            print(f"PASS MFA QR safety, cleanup and uncertain-verification hold {width}")
            page.close()
        browser.close()
finally:
    server.shutdown()
