import pathlib, subprocess, sys
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parents[1]
class Parser(HTMLParser):
    def __init__(self): super().__init__(); self.h1=0; self.links=[]
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag=='h1': self.h1+=1
        if tag in ('a','link','script','img'):
            u=a.get('href') or a.get('src')
            if u: self.links.append(u)
pages=[p for p in ROOT.rglob('*.html') if '.git' not in p.parts and 'RECARE' not in p.parts and not any(x.startswith('.') for x in p.relative_to(ROOT).parts)]
errors=[]
for p in pages:
    raw=p.read_text(encoding='utf-8'); parser=Parser(); parser.feed(raw)
    if 'osr-site-menu' not in raw: continue
    if parser.h1!=1: errors.append(str(p)+': h1 count '+str(parser.h1))
    for url in parser.links:
        u=urlsplit(url)
        if u.scheme or u.netloc or not u.path or not u.path.startswith('/') or u.path.startswith('/RECARE/'): continue
        target=ROOT/unquote(u.path.lstrip('/'))
        if not target.exists(): errors.append(str(p.relative_to(ROOT))+': '+url)
for p in [*ROOT.glob('portal/*.js'),*ROOT.glob('cms/*.js'),*ROOT.glob('supabase/functions/*/index.js'),ROOT/'site-nav.js']:
    result=subprocess.run(['node','--check',str(p)],capture_output=True,text=True)
    if result.returncode: errors.append(str(p)+': '+result.stderr)
routes=['/','/events/','/media/','/notices/','/contact/','/admin/','/library/','/members/','/fields/','/sitemap/','/safety/','/partners/','/faq/','/privacy/','/search/','/post/','/members/sim/','/members/jeong/','/members/jo/','/members/gwon/','/fields/outdoor/','/fields/education/','/fields/disaster/','/fields/digital/','/photos/','/about/','/greeting/','/roadmap/','/members/nodeul-kim/','/projects/','/usage/']
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    for width in (320,768,1440):
        ctx=browser.new_context(viewport={'width':width,'height':900})
        for route in routes:
            p=ctx.new_page(); js_errors=[]; p.on('pageerror',lambda e:js_errors.append(str(e)))
            try:
                response=p.goto('http://127.0.0.1:8765'+route,wait_until='load',timeout=15000)
                if response.status!=200: errors.append(f'{route} {width}: HTTP {response.status}')
                if p.locator('h1').count()!=1: errors.append(f'{route} {width}: missing/duplicate h1')
                if p.evaluate('document.documentElement.scrollWidth>innerWidth+2'): errors.append(f'{route} {width}: horizontal overflow')
                if js_errors: errors.append(f'{route} {width}: {js_errors}')
                if p.locator('#osr-site-menu').count() and p.locator('#osr-site-menu > a[href="/partners/"]').count()!=1: errors.append(f'{route} {width}: network navigation missing or duplicated')
                if route=='/':
                    html=p.content().lower()
                    if '#126037' in html or '#163c2c' in html: errors.append(f'{route} {width}: legacy dark green remains')

                    root_colors=p.evaluate("()=>{const s=getComputedStyle(document.documentElement);return [s.getPropertyValue('--deep').trim(),s.getPropertyValue('--forest').trim(),s.getPropertyValue('--green').trim(),s.getPropertyValue('--green-soft').trim()]}")
                    if len(set(root_colors))!=4: errors.append(f'{route} {width}: global green hierarchy missing')
                    cards=p.locator('.home-menu-card')
                    boxes=[card.bounding_box() for card in cards.all()]
                    cols=3 if width>980 else 2 if width>640 else 1
                    if len(boxes)!=9 or not all(boxes):
                        errors.append(f'{route} {width}: missing menu cards')
                    else:
                        if max(b['width'] for b in boxes)-min(b['width'] for b in boxes)>1:
                            errors.append(f'{route} {width}: unequal menu widths')
                        for start in range(0,len(boxes),cols):
                            row=boxes[start:start+cols]
                            if max(b['y'] for b in row)-min(b['y'] for b in row)>1 or any(abs(b['x']-boxes[j]['x'])>1 for j,b in enumerate(row)):
                                errors.append(f'{route} {width}: misaligned menu grid')
                            if start and row[0]['y']<=boxes[start-cols]['y']+1:
                                errors.append(f'{route} {width}: missing menu row')
                    if width==1440 and cards.first.evaluate("el=>getComputedStyle(el).borderRadius")!='0px': errors.append(f'{route} {width}: repeated card styling still active')
                if route=='/about/':
                    about_text=p.locator('main').inner_text()
                    if 'GitHub' in about_text or '개발 공간' in about_text: errors.append(f'{route} {width}: public GitHub branding exposed')
                    if p.locator('main a[href*="github.com/OSR-KOREA"]').count(): errors.append(f'{route} {width}: public GitHub organization link exposed')
                if route=='/members/nodeul-kim/':
                    for section in ('expertise','mountaineering','career','qualifications','publications','honors'):
                        if p.locator('#'+section).count()!=1: errors.append(f'{route} {width}: missing director section {section}')
                    if p.locator('.osr-key-quals article').count()!=9: errors.append(f'{route} {width}: key qualification count incorrect')
                    if p.locator('.osr-key-quals .qual-icon svg').count()!=9: errors.append(f'{route} {width}: qualification pictogram count incorrect')
                    if p.locator('.osr-key-quals article[class^="q-"]').count()!=9: errors.append(f'{route} {width}: qualification accent class missing')
                    if '소사청소년센터' in p.locator('main').inner_text(): errors.append(f'{route} {width}: current workplace exposed')
                if route=='/members/':
                    if p.locator('.member-role').filter(has_text='강사').count(): errors.append(f'{route} {width}: legacy instructor role label')
                if route in ('/members/jo/','/members/gwon/'):
                    for section in ('expertise','career','education','qualifications','activities'):
                        if p.locator('#'+section).count()!=1: errors.append(f'{route} {width}: missing profile section {section}')
                    if p.locator('.expert-intro strong').count()!=1 or '전문위원' not in p.locator('.expert-intro strong').inner_text(): errors.append(f'{route} {width}: expert role missing')
                    if p.locator('.expert-intro img.expert-avatar').count()!=1: errors.append(f'{route} {width}: expert character image missing')
                if route=='/members/jo/':
                    for section,count in (('career',20),('qualifications',24),('publications',2),('honors',8)):
                        if p.locator('#'+section+' .expert-records li').count()!=count:
                            errors.append(f'{route} {width}: incorrect record count {section}')
                    if p.locator('#activities .portal-card').count()!=6:
                        errors.append(f'{route} {width}: expedition count incorrect')
                    if p.locator('.expert-nav a').count()!=7:
                        errors.append(f'{route} {width}: profile navigation count incorrect')
                    if '야리가다케(3,180m)' not in p.locator('#activities').inner_text():
                        errors.append(f'{route} {width}: latest expedition missing')
                    if '2026년 3월 10일' not in p.locator('main').inner_text():
                        errors.append(f'{route} {width}: profile source date missing')
                    if p.locator('main a[href^="tel:"], main a[href^="mailto:"]').count():
                        errors.append(f'{route} {width}: unexpected personal contact link')
                if route=='/partners/':
                    for section in ('institutions','people','activities','join'):
                        if p.locator('#'+section).count()!=1: errors.append(f'{route} {width}: missing network section {section}')
                    if p.locator('.network-core-card .network-core-top > h3.network-core-name').all_text_contents()!=['라이프라인 코리아','더프라미스','터치포굿','원피크','플레이아웃사이드교육협동조합','홀릭스터디카페 구로점','국립등산학교','서울특별시산악연맹','산울림청소년센터']: errors.append(f'{route} {width}: core partner order or count incorrect')
                    if p.locator('.network-core-en, .network-core-body h3').count(): errors.append(f'{route} {width}: duplicate or legacy partner label')
                    if p.locator('.network-history .network-institution').count()!=13: errors.append(f'{route} {width}: historical institution count incorrect')
                if route in ('/','/about/','/greeting/','/roadmap/','/fields/','/fields/outdoor/','/fields/education/','/library/','/members/nodeul-kim/'):
                    imgs=p.locator('main img[src^="/assets/photos/"]')
                    if imgs.count()==0: errors.append(f'{route} {width}: missing integrated photos')
                    if p.locator('main .osr-photo-grid, main a[href="/photos/"]').count(): errors.append(f'{route} {width}: unexpected gallery navigation')
                    for im in imgs.all():
                        im.scroll_into_view_if_needed()
                        try:
                            p.wait_for_function("(src)=>Array.from(document.images).some(i=>i.getAttribute('src')===src&&i.complete&&i.naturalWidth>0)",arg=im.get_attribute('src'),timeout=10000)
                            if im.get_attribute('alt') is None: errors.append(f'{route}: missing image alt attribute')
                        except Exception as exc: errors.append(f'{route} {width}: image load {im.get_attribute("src")} {exc}')
                if route=='/contact/':
                    contact_form=p.locator('#contact-form')
                    contact_fields=p.locator('#contact-fields')
                    if contact_form.is_visible() or contact_form.get_attribute('hidden') is None or contact_fields.get_attribute('disabled') is None:
                        errors.append('contact not fail-closed')
                    if not p.locator('#contact-email').get_attribute('href').startswith('mailto:'): errors.append('optional default email link missing')
                    if p.locator('#contact-naver').get_attribute('href')!='https://mail.naver.com/': errors.append('Naver mail link missing')
                    if not p.locator('#contact-gmail').get_attribute('href').startswith('https://mail.google.com/mail/?'): errors.append('Gmail link missing')
                    if not p.locator('#contact-address').get_attribute('value') or not p.locator('#copy-email').is_visible(): errors.append('copy address control missing')
                if p.locator('.osr-footer-info').count() and p.locator('.osr-footer-info a.osr-contact-email').count()!=1: errors.append(f'{route} {width}: footer email missing or duplicated')
                if route=='/admin/':
                    if not p.locator('#cms-login').is_visible() or p.locator('#cms-admin').is_visible():
                        errors.append('admin initial login state incorrect')
                if route=='/search/':
                    p.locator('[name=q]').fill('재난'); p.locator('#portal-search button[type=submit]').click()
                    p.wait_for_function("document.querySelectorAll('#portal-search-results article').length>0")
                if route=='/library/':
                    p.locator('#library-search [name=type]').select_option('학위논문')
                    if p.locator('.osr-pub-item:visible').count()!=1: errors.append('library filter incorrect')
                if route=='/post/':
                    if p.locator('#post-content').is_visible(): errors.append('invalid post displayed')
            except Exception as exc: errors.append(f'{route} {width}: {exc}')
            finally: p.close()
        ctx.close()
    browser.close()
print('Checked',len(routes)*3,'browser route/width combinations and',len(pages),'HTML files')
for error in errors: print('ERROR',error)
sys.exit(bool(errors))
