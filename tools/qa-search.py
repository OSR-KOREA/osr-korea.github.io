"""Research library and integrated search browser regression (local, isolated)."""
import http.server, threading
from playwright.sync_api import sync_playwright, expect
class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=http.server.ThreadingHTTPServer(("127.0.0.1",0),Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f"http://127.0.0.1:{server.server_port}"
with sync_playwright() as p:
    browser=p.chromium.launch()
    for width in (390,1440):
        page=browser.new_page(viewport={"width":width,"height":900})
        page.route("**/*",lambda r:r.continue_() if r.request.url.startswith(base+"/") else r.abort())
        page.goto(base+"/library/")
        rows=page.locator(".osr-pub-item:visible")
        expect(rows).to_have_count(6)
        query=page.locator("#library-search input[name=query]")
        query.fill("2022 기후재난")
        expect(rows).to_have_count(1)
        expect(rows.first).to_have_attribute("id","climate-2022")
        page.locator("#library-search select").select_option(label="연구보고서")
        expect(rows).to_have_count(0)
        expect(page.locator("#library-count")).to_contain_text("검색 결과 0종")
        page.locator("#library-search button[type=reset]").click()
        expect(rows).to_have_count(6)
        print("PASS library_filter",width)
        for id in ("thesis-2012","climate-2022","welfare-2021","forest-2020","north-korea-2020","orange-2015"):
            page.goto(base+"/library/#"+id)
            expect(page.locator("#"+id+" details")).to_have_attribute("open","")
            expect(page.locator("#"+id)).to_be_visible()
        print("PASS library_deep_links",width)
        page.goto(base+"/search/?q=2022%20기후재난")
        link=page.locator("#portal-search-results a[href='/library/#climate-2022']")
        expect(link).to_be_visible(timeout=30000)
        link.click()
        expect(page.locator("#climate-2022 details")).to_have_attribute("open","")
        print("PASS integrated_search",width)
        page.close()
    browser.close()
server.shutdown()
