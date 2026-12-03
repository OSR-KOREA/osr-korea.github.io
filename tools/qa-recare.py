"""RE:CARE regression using pinned unmodified HTML, isolated real Chromium storage and synthetic data only."""
import functools,http.server,threading,json,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path("qa-recare").resolve()
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Quiet,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start()
BASE=f"http://127.0.0.1:{server.server_port}/"
KEY="osr.recare.training.v1.2"
OUT=Path("qa-deep-results");OUT.mkdir(exist_ok=True)
def act(p,a,v=None):
    s=f'[data-act="{a}"]'+(f'[data-val="{v}"]' if v is not None else '')
    p.locator(s).first.click()
def nav(p,key):
    p.evaluate("(k)=>staffNav(k)",key)
def staff(p):
    p.locator("#tab-staff").click()
def state(p):
    return p.evaluate("JSON.parse(localStorage.getItem('osr.recare.training.v1.2'))")
def js(p,code):
    assert p.evaluate(code) is True,"application invariant failed"
def fill_person(p,i,name,relation,grade):
    p.locator(f'[name="name_{i}"]').fill(name)
    p.locator(f'[name="relation_{i}"]').select_option(relation)
    p.locator(f'[name="birth_{i}"]').fill("2000-01-01" if i==0 else "2015-01-01")
    p.locator(f'[name="sex_{i}"]').select_option("미확인")
    p.locator(f'[name="grade_{i}"]').select_option(grade)
    p.locator(f'[name="phoneState_{i}"]').select_option("없음·미확인")
def login(p):
    p.locator('#resident-login [name="rid"]').fill("A-0001")
    p.locator('#resident-login button').click()
    assert p.locator(".resident-bottom button").count()==5
def registration(p):
    p.goto(BASE+"#register");p.locator("#demographic-form").wait_for()
    fill_person(p,0,"QA-FICTITIOUS-ADULT","본인","해당 없음")
    p.locator("#add-person").click()
    fill_person(p,1,"QA-FICTITIOUS-CHILD","자녀","초등학교 5학년")
    p.locator("#pet-add").click()
    p.locator('[name^="pet_name_"]').fill("QA-FICTITIOUS-PET")
    act(p,"v12-draft")
    assert p.evaluate("JSON.parse(sessionStorage.getItem('osr-v12-draft')).people.length")==2
    p.reload();p.locator("#demographic-form").wait_for()
    assert p.locator('[name="name_1"]').input_value()=="QA-FICTITIOUS-CHILD"
    act(p,"v12-nextstep")
    assert p.locator(".steps12 .current").inner_text().startswith("2.")
    act(p,"v12-nextstep")
    assert p.locator(".steps12 .current").inner_text().startswith("3.")
    p.locator('#demographic-form button:not([type])').click()
    db=state(p);people=[r for r in db["residents"] if r["alias"].startswith("QA-FICTITIOUS")]
    assert len(people)==2 and people[0]["group"]==people[1]["group"]
    assert people[1]["grade"]=="초등학교 5학년"
    assert len([r for r in db["extra"]["pets"] if r["name"]=="QA-FICTITIOUS-PET"])==1
    assert p.evaluate("sessionStorage.getItem('osr-v12-draft')") is None
    p.reload()
    assert len(state(p)["residents"])==5
def resident_ui(p):
    login(p)
    for key in ("service12","identity","family","notices","home"):
        p.locator(f'.resident-bottom [data-val="{key}"]').click()
        assert p.locator("#app").inner_text().strip()
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1"),key
    act(p,"v12-contrast")
    assert state(p)["extra"]["contrast12"]
    act(p,"x-large")
    assert state(p)["extra"]["large"]
def migration(p):
    js(p,"""()=>{let old=seed();old.event='QA-MIGRATION';localStorage.setItem('osr.recare.training.v1.1.4',JSON.stringify(old));localStorage.removeItem(NEWKEY);return true}""")
    p.reload()
    assert state(p)["event"]=="QA-MIGRATION"
    assert p.evaluate("JSON.parse(localStorage.getItem('osr.recare.training.v1.1.4')).event")=="QA-MIGRATION"
def legacy(p):
    js(p,"""()=>{syncWork12();let before=I().tickets.length;syncWork12();return before===I().tickets.length&&db.requests.filter(openReq).every(q=>I().tickets.filter(t=>t.request===q.id).length===1)&&!I().tickets.some(t=>t.request==='R-DEMO-2')}""")
def queue(p):
    staff(p)
    js(p,"""()=>{let r=getResident('A-0001'),s=service('FOOD'),t=newTicket(r,s),same=newTicket(r,s);if(same.id!==t.id)return false;let bad=false;try{setQ(t,'완료')}catch{bad=true}if(!bad)return false;setQ(t,'호출');setQ(t,'시작');setQ(t,'완료');return t.state==='완료'&&requestFor(t).status==='완료'&&db.records.some(x=>x.request===t.request)}""")
def guardian(p):
    staff(p)
    js(p,"""()=>{let a=newTicket(getResident('A-0001'),service('FOOD')),b=newTicket(getResident('A-0002'),service('MED'));b.guardian='A-0001';setQ(a,'호출');let rejected=false;try{setQ(b,'호출')}catch{rejected=true}setQ(a,'보류');setQ(b,'호출');return rejected&&b.state==='호출'}""")
def cancel(p):
    staff(p)
    js(p,"""()=>{let t=newTicket(getResident('A-0001'),service('FOOD'));setQ(t,'취소');return t.state==='취소'&&requestFor(t).cancelled===true&&!openReq(requestFor(t))&&!db.records.some(x=>x.request===t.request)}""")
def resources(p):
    staff(p)
    js(p,"""()=>{let s=service('KIT');s.stock=1;let a=newTicket(getResident('A-0001'),s),b=newTicket(getResident('A-0002'),s);let z=I().spaces.find(z=>z.id==='A');z.capacity=1;let t=newTicket(getResident('A-0001'),service('REST'));if(allocateSpace(t,'A'))return false;z.capacity=2;return allocateSpace(t,'A')&&spaceUsed('A')===2&&a.state==='수령 가능'&&b.state==='재고 대기'&&qtyAvailable(s)===0}""")
def evac(p):
    staff(p);nav(p,"safety12");act(p,"v12-evacstart")
    assert len(state(p)["extra"]["evac12"]["people"])==2
    act(p,"v12-evaccheck","A-0001");act(p,"v12-evacend")
    e=state(p)["extra"]["evac12"];assert e["closed"] and sum(x["safe"] for x in e["people"])==1
def backup(p):
    staff(p);nav(p,"settings")
    js(p,"""()=>{let x=JSON.parse(JSON.stringify(db));let bad=JSON.parse(JSON.stringify(x));bad.residents.push(bad.residents[0]);return validBackup(x)&&!validBackup(bad)}""")
    with p.expect_download() as d: act(p,"export-json")
    with tempfile.TemporaryDirectory() as tmp:
        fp=Path(tmp)/"qa.json";d.value.save_as(fp)
        obj=json.loads(fp.read_text());assert obj["version"]==1 and len(obj["residents"])==3
        obj["event"]="QA-BACKUP-RESTORE";fp.write_text(json.dumps(obj),encoding="utf-8")
        p.locator("#restore-file").set_input_files(fp);act(p,"x-restore")
        p.wait_for_function("JSON.parse(localStorage.getItem('osr.recare.training.v1.2')).event==='QA-BACKUP-RESTORE'")
    with p.expect_download() as d:act(p,"export-csv")
    assert d.value.suggested_filename.endswith(".csv")
    js(p,"""()=>csvCell('=1+1').startsWith('"\\'')""")
def staff_views(p):
    staff(p)
    keys=p.evaluate("V12GROUPS.flatMap(x=>x[1])")
    assert len(keys)>=20
    for key in keys:
        nav(p,key);assert p.locator("#app").inner_text().strip(),key
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1"),key
cases=[("registration_family_pet_draft_storage_UI",registration),("resident_tabs_contrast_large_text_UI",resident_ui),("legacy_storage_migration",migration),("legacy_request_deduplication",legacy),("queue_lifecycle_and_invalid_transition",queue),("guardian_conflict",guardian),("cancel_not_complete",cancel),("kit_and_space_capacity",resources),("evacuation_UI",evac),("backup_export_restore_csv_UI",backup),("staff_menu_render_and_overflow",staff_views)]
results=[]
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    for name,test in cases:
        ctx=browser.new_context(viewport={"width":390,"height":844},accept_downloads=True)
        # No network to actual public service; no real information supplied.
        ctx.route("**/*",lambda route:route.continue_() if route.request.url.startswith(BASE) else route.abort())
        p=ctx.new_page();p.set_default_timeout(7000);errs=[]
        p.on("pageerror",lambda e:errs.append(str(e)))
        p.on("dialog",lambda d:d.accept())
        try:
            p.goto(BASE,wait_until="domcontentloaded");test(p)
            assert not errs,"JavaScript errors: "+str(errs)
            row={"case":name,"status":"PASS"}
        except Exception as e:
            row={"case":name,"status":"FAIL","detail":str(e)[:600],"page_errors":errs[:3]}
        results.append(row);print(json.dumps(row,ensure_ascii=False));ctx.close()
    browser.close()
server.shutdown()
summary={"total":len(results),"passed":sum(r["status"]=="PASS" for r in results),"failed":sum(r["status"]=="FAIL" for r in results)}
(OUT/"recare.json").write_text(json.dumps({"summary":summary,"results":results},ensure_ascii=False,indent=2),encoding="utf-8")
print("RECARE_SUMMARY "+json.dumps(summary))
raise SystemExit(bool(summary["failed"]))
